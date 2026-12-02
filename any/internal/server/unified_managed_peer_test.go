package server

// The raw managed-root authorization and retained transport changed after the
// original acceptance. Select the explicit per-SDK V1 policy for this affected
// cohort; all existing mutations, assertions, peer owners and discovery remain.

// This targeted successor reuses the original ec3aba18 loopback discovery
// harness. Only discovery is injected: signed history and the 4 MiB native
// asset must transfer through actual SDK peers. HTTP authentication is
// independently qualified by TestUnifiedManagedNativeLifecycle; the helpers
// below invoke the same original bound handler with actual SDK account scope.

import (
	"bytes"
	"context"
	"crypto/ed25519"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"net"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"regexp"
	"strconv"
	"sync"
	"testing"
	"time"

	sdk "github.com/anyproto/any-sync-sdk"
	sdkconfig "github.com/anyproto/any-sync-sdk/config"
	"github.com/anyproto/any-sync-sdk/p2p"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/markdown"
	"github.com/google/uuid"
	"github.com/labstack/echo/v4"
	"github.com/stretchr/testify/require"
)

type unifiedPeerDiscovery struct{ peers sync.Map }

func (d *unifiedPeerDiscovery) Announce(ctx context.Context, a p2p.Announcement) error {
	d.peers.Store(a.PeerId, a.Port)
	<-ctx.Done()
	d.peers.CompareAndDelete(a.PeerId, a.Port)
	return nil
}
func (d *unifiedPeerDiscovery) Browse(ctx context.Context, _ string, found func(p2p.DiscoveredPeer), lost func(string)) error {
	tick := time.NewTicker(100 * time.Millisecond)
	defer tick.Stop()
	seen := map[string]int{}
	for {
		select {
		case <-ctx.Done():
			return nil
		case <-tick.C:
			current := map[string]int{}
			d.peers.Range(func(key, value any) bool {
				id, port := key.(string), value.(int)
				current[id] = port
				if seen[id] != port {
					found(p2p.DiscoveredPeer{PeerId: id, Addrs: []string{net.JoinHostPort("127.0.0.1", strconv.Itoa(port))}})
				}
				return true
			})
			for id := range seen {
				if _, ok := current[id]; !ok {
					lost(id)
				}
			}
			seen = current
		}
	}
}

type unifiedPeerIdentity struct{ account, device []byte }

func (i unifiedPeerIdentity) AccountKey(context.Context) ([]byte, error) { return i.account, nil }
func (i unifiedPeerIdentity) DeviceKey(context.Context) ([]byte, error)  { return i.device, nil }

func TestUnifiedSignedReceiptsAndLargeAssetsAcrossPeers(t *testing.T) {
	discovery := new(unifiedPeerDiscovery)
	p2p.SetDriverFactory(func() p2p.Driver { return discovery })
	t.Cleanup(func() { p2p.SetDriverFactory(nil) })
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Minute)
	defer cancel()
	nodeConfig, err := os.ReadFile(filepath.Join("..", "..", ".runtime-artifacts", "sdk-source", "e2e", "local.yml"))
	require.NoError(t, err)
	nodeConfig = regexp.MustCompile("127\\.0\\.0\\.1:[0-9]+").ReplaceAll(nodeConfig, []byte("127.0.0.1:1"))
	key := func() []byte {
		_, private, err := ed25519.GenerateKey(rand.Reader)
		require.NoError(t, err)
		return private
	}
	open := func(folder string, identity unifiedPeerIdentity) *sdk.SDK {
		owner, err := sdk.Open(ctx, sdkconfig.Config{
			Storage: sdkconfig.Storage{DataDir: folder, Topology: sdkconfig.StorageShared},
			Network: sdkconfig.Network{NodeConfYAML: nodeConfig, ManagedReadPolicy: sdkconfig.ManagedReadPolicyV1},
			Types:   serverTypes(), Collections: serverCollections(), Modules: serverModules(),
		}, identity)
		require.NoError(t, err)
		return owner
	}
	aIdentity := unifiedPeerIdentity{key(), key()}
	bIdentity := unifiedPeerIdentity{aIdentity.account, key()}
	a := open(t.TempDir(), aIdentity)
	defer a.Close()
	spA, err := a.Spaces().Create(ctx, space.CreateRequest{Name: "PRO02 synthetic signed receipt and asset peers"})
	require.NoError(t, err)
	created, err := space.CreateManagedDocument(ctx, spA, space.ManagedDocumentCreateInput{
		LogicalID: uuid.NewString(), Title: "רשת מקורית", InitialParagraph: "מקור e\u0301",
	})
	require.NoError(t, err)
	require.Equal(t, "complete", created.State)
	bDir := t.TempDir()
	b := open(bDir, bIdentity)
	defer func() {
		if b != nil {
			_ = b.Close()
		}
	}()
	require.Equal(t, a.Account().Id(), b.Account().Id())
	require.NotEqual(t, a.P2PStatus().PeerId, b.P2PStatus().PeerId)
	spaceOn := func(peer *sdk.SDK) space.Space {
		var result space.Space
		require.Eventually(t, func() bool {
			_ = peer.Spaces().SyncSpaceList(ctx)
			entries, err := peer.Spaces().List(ctx)
			if err != nil {
				return false
			}
			for _, entry := range entries {
				if entry.Id == spA.Id() {
					result, err = peer.Spaces().Get(ctx, entry.Id)
					return err == nil
				}
			}
			return false
		}, 45*time.Second, 250*time.Millisecond, "original peer connection must deliver the private Space")
		return result
	}
	current := func(sp space.Space, want string) (string, uint64) {
		var version string
		var sequence uint64
		require.Eventually(t, func() bool {
			_ = sp.SyncHeads(ctx)
			identity, err := space.ReadManagedDocumentIdentity(ctx, sp, created.ObjectID)
			if err != nil || identity.LogicalID != created.LogicalID || identity.Fingerprint != created.Fingerprint {
				return false
			}
			doc, seq, err := markdown.GetWithSequence(ctx, sp, created.ObjectID, "editor_blocks")
			if err != nil || !bytes.Contains([]byte(doc.Content), []byte(want)) {
				return false
			}
			version, sequence = doc.Version, seq
			return true
		}, 45*time.Second, 250*time.Millisecond, "signed identity and exact UTF-8 projection must transfer")
		return version, sequence
	}
	bootA, bootB := time.Now().UTC(), time.Now().UTC().Add(time.Millisecond)
	mutate := func(peer *sdk.SDK, sp space.Space, boot time.Time, input unifiedManagedMutation) (unifiedManagedReceipt, int) {
		t.Helper()
		raw, err := json.Marshal(input)
		require.NoError(t, err)
		req := httptest.NewRequest(http.MethodPost, "/synthetic-bound-native-mutation", bytes.NewReader(raw))
		req.Header.Set(echo.HeaderContentType, echo.MIMEApplicationJSON)
		req = req.WithContext(context.WithValue(ctx, engineBindingContextKey{}, &engine{sdk: peer, account: peer.Account().Id(), ctx: ctx}))
		recorder := httptest.NewRecorder()
		c := echo.New().NewContext(req, recorder)
		c.SetParamNames("spaceId", "objectId")
		c.SetParamValues(sp.Id(), created.ObjectID)
		d := &deps{sdk: peer, startedAt: boot}
		require.NoError(t, d.unifiedManagedMutate(c))
		var receipt unifiedManagedReceipt
		if recorder.Code == 200 {
			require.NoError(t, json.Unmarshal(recorder.Body.Bytes(), &receipt))
		}
		return receipt, recorder.Code
	}
	// _addSeq is the original local materialization sequence. The signed
	// change CID, immutable intent fingerprint, all user fields, _ver and
	// traces must agree; local arrival order is not portable document data.
	assertReplicaRecord := func(one, two json.RawMessage) {
		t.Helper()
		decode := func(raw json.RawMessage) map[string]any {
			decoder := json.NewDecoder(bytes.NewReader(raw))
			decoder.UseNumber()
			var value map[string]any
			require.NoError(t, decoder.Decode(&value))
			require.NotNil(t, value["_addSeq"])
			delete(value, "_addSeq")
			return value
		}
		require.Equal(t, decode(one), decode(two))
	}
	makeText := func(sp space.Space, boot time.Time, text string) unifiedManagedMutation {
		t.Helper()
		doc, _, err := markdown.GetWithSequence(ctx, sp, created.ObjectID, "editor_blocks")
		require.NoError(t, err)
		return unifiedManagedMutation{OperationID: uuid.NewString(), LogicalID: created.LogicalID, Action: "text",
			IfStartedAt: boot.Format(time.RFC3339Nano), IfVersion: doc.Version, BlockID: created.FirstParagraphID, Text: &text}
	}
	spB := spaceOn(b)
	current(spB, "מקור e\u0301")
	original := makeText(spA, bootA, "שינוי חתום e\u0301")
	committed, status := mutate(a, spA, bootA, original)
	require.Equal(t, 200, status)
	require.NotEmpty(t, committed.ChangeID)
	current(spB, *original.Text)
	original.ReconcileOnly = true
	recovered, status := mutate(b, spB, bootB, original)
	require.Equal(t, 200, status)
	require.True(t, recovered.Replayed)
	require.Equal(t, committed.ChangeID, recovered.ChangeID)
	require.Equal(t, committed.Fingerprint, recovered.Fingerprint)
	assertReplicaRecord(committed.Record, recovered.Record)

	// A genuinely newer peer edit must remain current while the historical
	// acknowledgement for the original operation can still be recovered.
	later := makeText(spB, bootB, "עריכת peer שני")
	_, status = mutate(b, spB, bootB, later)
	require.Equal(t, 200, status)
	current(spA, *later.Text)
	recovered, status = mutate(a, spA, bootA, original)
	require.Equal(t, 200, status)
	require.Equal(t, committed.ChangeID, recovered.ChangeID)
	require.JSONEq(t, string(committed.Record), string(recovered.Record))

	// The receiver is fully stopped before a new large asset and signed text
	// operation. Reopening its existing DB must receive both through P2P.
	require.NoError(t, b.Close())
	b = nil
	assetBytes := make([]byte, space.ManagedAssetMaximumBytes)
	_, err = rand.Read(assetBytes)
	require.NoError(t, err)
	digest := sha256.Sum256(assetBytes)
	version, seq := current(spA, *later.Text)
	upload := space.ManagedAssetUpload{MutationID: uuid.NewString(), Name: "עברית.bin", Mime: "application/octet-stream",
		Size: int64(len(assetBytes)), SHA256: hex.EncodeToString(digest[:]), IfVersion: version, Consent: true}
	assetsA, ok := spA.(space.ManagedDocumentAssets)
	require.True(t, ok)
	asset, err := assetsA.AttachManagedAsset(ctx, created.ObjectID, upload, assetBytes, &seq)
	require.NoError(t, err)
	offline := makeText(spA, bootA, "שינוי לא מקוון עם קובץ")
	offlineReceipt, status := mutate(a, spA, bootA, offline)
	require.Equal(t, 200, status)
	b = open(bDir, bIdentity)
	spB = spaceOn(b)
	current(spB, *offline.Text)
	assetsB, ok := spB.(space.ManagedDocumentAssets)
	require.True(t, ok)
	var readback space.ManagedAssetReference
	require.Eventually(t, func() bool {
		_ = spB.SyncHeads(ctx)
		ref, data, readErr := assetsB.ReadManagedAsset(ctx, created.ObjectID, asset.FileID)
		if readErr != nil || !bytes.Equal(data, assetBytes) {
			return false
		}
		readback = ref
		return true
	}, 60*time.Second, 250*time.Millisecond, "full 4 MiB asset must transfer and survive receiver restart")
	require.Equal(t, asset, readback)
	exactRetry, err := assetsB.AttachManagedAsset(ctx, created.ObjectID, upload, assetBytes, nil)
	require.NoError(t, err)
	require.Equal(t, asset, exactRetry)
	page, err := assetsB.ListManagedAssets(ctx, created.ObjectID, "", 40)
	require.NoError(t, err)
	require.Len(t, page.Assets, 1, "cross-peer exact retry must not append another asset")
	require.Nil(t, page.NextAfterID)
	offline.ReconcileOnly = true
	recovered, status = mutate(b, spB, bootB.Add(time.Second), offline)
	require.Equal(t, 200, status)
	require.Equal(t, offlineReceipt.ChangeID, recovered.ChangeID)
	require.Equal(t, offlineReceipt.Fingerprint, recovered.Fingerprint)
	unknown := makeText(spB, bootB, "never dispatched")
	unknown.ReconcileOnly = true
	_, status = mutate(b, spB, bootB, unknown)
	require.Equal(t, 409, status, "peer visibility cannot manufacture a commit for an absent operation")
	require.Zero(t, a.Spaces().Status(spA.Id()).NetworkPeers)
	require.GreaterOrEqual(t, a.Spaces().Status(spA.Id()).LocalPeers, 1)
	t.Log("PASS actual signed P2P: unified history receipt recovered on other peer, later edit preserved, stopped/reopened receiver, exact 4 MiB asset readback, original asset retry no duplicate, absent operation remains unresolved; no global/remote ACK claim")
}
