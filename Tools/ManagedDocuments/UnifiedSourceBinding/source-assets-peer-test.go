package server

// New acceptance for source-class assets only. Original signed-root assets,
// deterministic-source peer acceptance and unchanged component suites are reused.

import (
	"bytes"
	"context"
	"crypto/ed25519"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"os"
	"path/filepath"
	"regexp"
	"testing"
	"time"

	sdk "github.com/anyproto/any-sync-sdk"
	sdkconfig "github.com/anyproto/any-sync-sdk/config"
	"github.com/anyproto/any-sync-sdk/p2p"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/markdown"
	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
)

func TestUnifiedManagedSourceAssetsAcrossPeers(t *testing.T) {
	shared := new(unifiedPeerDiscovery)
	p2p.SetDriverFactory(func() p2p.Driver { return shared })
	t.Cleanup(func() { p2p.SetDriverFactory(nil) })
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Minute)
	defer cancel()
	nodeConfig, err := os.ReadFile(filepath.Join("..", "..", ".runtime-artifacts", "sdk-source", "e2e", "local.yml"))
	require.NoError(t, err)
	nodeConfig = regexp.MustCompile("127\\.0\\.0\\.1:[0-9]+").ReplaceAll(nodeConfig, []byte("127.0.0.1:1"))
	key := func() []byte {
		_, private, err := ed25519.GenerateKey(rand.Reader)
		require.NoError(t, err)
		return private
	}
	account := key()
	identities := []unifiedPeerIdentity{{account, key()}, {account, key()}}
	folders := []string{t.TempDir(), t.TempDir()}
	owners := make([]*sdk.SDK, 2)
	open := func(index int) {
		t.Helper()
		require.Nil(t, owners[index])
		owner, err := sdk.Open(ctx, sdkconfig.Config{Storage: sdkconfig.Storage{DataDir: folders[index], Topology: sdkconfig.StorageShared},
			Network: sdkconfig.Network{NodeConfYAML: nodeConfig}, Types: serverTypes(), Collections: serverCollections(), Modules: serverModules()}, identities[index])
		require.NoError(t, err)
		owners[index] = owner
	}
	closeOwner := func(index int) {
		t.Helper()
		if owners[index] != nil {
			require.NoError(t, owners[index].Close())
			owners[index] = nil
		}
	}
	defer func() {
		for _, owner := range owners {
			if owner != nil {
				_ = owner.Close()
			}
		}
	}()
	hash := func(data []byte) string { sum := sha256.Sum256(data); return hex.EncodeToString(sum[:]) }
	input := space.ManagedSourceInput{Source: space.ManagedSourceKey{ProviderID: "notebook.apple-notes.original",
		WorkspaceID: "synthetic-shared-workspace", SourceNamespace: "native-source-assets", SourceID: "exact-native-source"},
		OperationID: uuid.NewString(), PayloadHash: hash([]byte("complete original operation")), SourceHash: hash([]byte("original source")),
		Title: "מסמך וקובץ מקור", Paragraph: "מקור מקורי הניתן לעריכה"}
	open(0)
	spA, err := owners[0].Spaces().Create(ctx, space.CreateRequest{Name: "PRO02 source assets actual peers"})
	require.NoError(t, err)
	spaceID := spA.Id()
	created, err := space.CommitManagedSource(ctx, spA, input)
	require.NoError(t, err)
	require.Equal(t, "signedLocalCommit", created.Acknowledgement)
	require.NotEmpty(t, created.ChangeID)
	inspected, err := space.InspectManagedSource(ctx, spA, created.Reference.ObjectID)
	require.NoError(t, err)
	require.Equal(t, "inspected", inspected.State)
	require.Empty(t, inspected.Acknowledgement)
	require.Equal(t, owners[0].Account().Id(), inspected.Identity.Scope.AccountID)
	assetsA, ok := spA.(space.ManagedDocumentAssets)
	require.True(t, ok)
	data := make([]byte, space.ManagedAssetMaximumBytes)
	_, err = rand.Read(data)
	require.NoError(t, err)
	document, sequence, err := markdown.GetWithSequence(ctx, spA, created.Reference.ObjectID, "editor_blocks")
	require.NoError(t, err)
	upload := space.ManagedAssetUpload{MutationID: uuid.NewString(), Name: "קובץ-מקור.bin", Mime: "application/octet-stream",
		Size: int64(len(data)), SHA256: hash(data), IfVersion: document.Version, Consent: true}
	asset, err := assetsA.AttachManagedAsset(ctx, created.Reference.ObjectID, upload, data, &sequence)
	require.NoError(t, err)
	require.Equal(t, created.Reference.ObjectID, asset.ObjectID)
	require.Equal(t, space.ManagedAssetMaximumBytes, int(asset.Size))

	open(1)
	var spB space.Space
	require.Eventually(t, func() bool {
		_ = owners[1].Spaces().SyncSpaceList(ctx)
		entries, listErr := owners[1].Spaces().List(ctx)
		if listErr != nil {
			return false
		}
		for _, entry := range entries {
			if entry.Id == spaceID {
				spB, listErr = owners[1].Spaces().Get(ctx, spaceID)
				return listErr == nil
			}
		}
		return false
	}, 45*time.Second, 250*time.Millisecond, "the actual account Space must reach the second SDK peer")
	assetsB, ok := spB.(space.ManagedDocumentAssets)
	require.True(t, ok)
	require.Eventually(t, func() bool {
		_ = spB.SyncHeads(ctx)
		proof, proofErr := space.InspectManagedSource(ctx, spB, created.Reference.ObjectID)
		if proofErr != nil || proof.Identity != created.Identity {
			return false
		}
		ref, body, readErr := assetsB.ReadManagedAsset(ctx, created.Reference.ObjectID, asset.FileID)
		return readErr == nil && ref == asset && bytes.Equal(body, data)
	}, 60*time.Second, 250*time.Millisecond, "source identity and the actual4MiB binary must transfer through original P2P")
	require.NotEqual(t, owners[0].P2PStatus().PeerId, owners[1].P2PStatus().PeerId)
	require.GreaterOrEqual(t, owners[1].Spaces().Status(spaceID).LocalPeers, 1)
	require.Zero(t, owners[1].Spaces().Status(spaceID).NetworkPeers)

	before, err := space.InspectManagedSource(ctx, spB, created.Reference.ObjectID)
	require.NoError(t, err)
	retried, err := assetsB.AttachManagedAsset(ctx, created.Reference.ObjectID, upload, data, nil)
	require.NoError(t, err)
	require.Equal(t, asset, retried)
	after, err := space.InspectManagedSource(ctx, spB, created.Reference.ObjectID)
	require.NoError(t, err)
	require.Equal(t, before.Reference, after.Reference, "exact cross-peer retry must not append")
	page, err := assetsB.ListManagedAssets(ctx, created.Reference.ObjectID, "", 40)
	require.NoError(t, err)
	require.Len(t, page.Assets, 1)
	changed := bytes.Clone(data)
	changed[0] ^= 1
	collision := upload
	collision.SHA256 = hash(changed)
	_, err = assetsB.AttachManagedAsset(ctx, created.Reference.ObjectID, collision, changed, nil)
	require.ErrorIs(t, err, space.ErrManagedAssetConflict)
	after, err = space.InspectManagedSource(ctx, spB, created.Reference.ObjectID)
	require.NoError(t, err)
	require.Equal(t, before.Reference, after.Reference)

	// Close both real runtimes, then reopen only the receiving DB with isolated
	// discovery. This read cannot be satisfied by a live original sender.
	stale := assetsB
	closeOwner(1)
	closeOwner(0)
	_, released, err := stale.ReadManagedAsset(ctx, created.Reference.ObjectID, asset.FileID)
	require.Error(t, err, "retired original account/Space authority cannot release cached content")
	require.Empty(t, released)
	p2p.SetDriverFactory(func() p2p.Driver { return new(unifiedPeerDiscovery) })
	open(1)
	spB, err = owners[1].Spaces().Get(ctx, spaceID)
	require.NoError(t, err)
	assetsB, ok = spB.(space.ManagedDocumentAssets)
	require.True(t, ok)
	restored, body, err := assetsB.ReadManagedAsset(ctx, created.Reference.ObjectID, asset.FileID)
	require.NoError(t, err)
	require.Equal(t, asset, restored)
	require.Equal(t, len(data), len(body))
	require.True(t, bytes.Equal(data, body), "the full original native asset bytes must match")
	require.Zero(t, owners[1].Spaces().Status(spaceID).NetworkPeers)

	// Genuine native structural editing can replace the importer's paragraph.
	// Identity and attachments stay usable; source text import remains refused.
	_, err = spB.Modify(ctx, space.ModifyBatch{ObjectId: created.Reference.ObjectID, Dataset: "editor_blocks",
		Records: []space.RecordModify{
			{Id: created.Reference.ProjectionID, Ops: []space.Op{{Type: space.OpDelete}}},
			{Id: "", Upsert: true, Ops: []space.Op{{Type: space.OpSet, Value: map[string]any{
				"type": "paragraph", "text": "עריכה מקורית אחרי החלפת הפסקה", "nav": map[string]any{"parentId": "", "pos": "O"}}}}},
		}})
	require.NoError(t, err)
	structural, err := space.InspectManagedSource(ctx, spB, created.Reference.ObjectID)
	require.NoError(t, err)
	require.Equal(t, created.Identity, structural.Identity)
	require.Equal(t, "unavailable", structural.CurrentState)
	require.Equal(t, created.Reference.ObjectID, structural.Reference.ObjectID)
	_, err = space.ResolveManagedSource(ctx, spB, input.Source)
	require.ErrorIs(t, err, space.ErrManagedSourceConflict)
	restored, body, err = assetsB.ReadManagedAsset(ctx, created.Reference.ObjectID, asset.FileID)
	require.NoError(t, err)
	require.Equal(t, asset, restored)
	require.Equal(t, len(data), len(body))
	require.True(t, bytes.Equal(data, body), "the full original native asset bytes must match")
	retried, err = assetsB.AttachManagedAsset(ctx, created.Reference.ObjectID, upload, data, nil)
	require.NoError(t, err)
	require.Equal(t, asset, retried, "old exact asset replay survives later structural editing")

	document, sequence, err = markdown.GetWithSequence(ctx, spB, created.Reference.ObjectID, "editor_blocks")
	require.NoError(t, err)
	small := []byte("קובץ נוסף אחרי עריכה מקורית")
	next := space.ManagedAssetUpload{MutationID: uuid.NewString(), Name: "אחרי-עריכה.txt", Mime: "text/plain",
		Size: int64(len(small)), SHA256: hash(small), IfVersion: document.Version, Consent: true}
	smallRef, err := assetsB.AttachManagedAsset(ctx, created.Reference.ObjectID, next, small, &sequence)
	require.NoError(t, err)
	gotSmall, smallBytes, err := assetsB.ReadManagedAsset(ctx, created.Reference.ObjectID, smallRef.FileID)
	require.NoError(t, err)
	require.Equal(t, smallRef, gotSmall)
	require.Equal(t, small, smallBytes)

	// Three incompressible assets fit the bounded original proof. The actual
	// signed envelope that would cross32MiB must be refused before native AddAll.
	for _, name := range []string{"capacity-two.bin", "capacity-three.bin"} {
		next = upload
		next.MutationID = uuid.NewString()
		next.Name = name
		next.IfVersion = document.Version
		_, err = assetsB.AttachManagedAsset(ctx, created.Reference.ObjectID, next, data, &sequence)
		require.NoError(t, err)
	}
	before, err = space.InspectManagedSource(ctx, spB, created.Reference.ObjectID)
	require.NoError(t, err)
	page, err = assetsB.ListManagedAssets(ctx, created.Reference.ObjectID, "", 40)
	require.NoError(t, err)
	require.Len(t, page.Assets, 4)
	crossing := upload
	crossing.MutationID = uuid.NewString()
	crossing.Name = "capacity-crossing.bin"
	crossing.IfVersion = document.Version
	_, err = assetsB.AttachManagedAsset(ctx, created.Reference.ObjectID, crossing, data, &sequence)
	require.ErrorIs(t, err, space.ErrManagedSourceCapacity)
	after, err = space.InspectManagedSource(ctx, spB, created.Reference.ObjectID)
	require.NoError(t, err)
	require.Equal(t, before.Reference, after.Reference, "capacity refusal must precede the actual native append")
	currentAssets, err := assetsB.ListManagedAssets(ctx, created.Reference.ObjectID, "", 40)
	require.NoError(t, err)
	require.Equal(t, page, currentAssets)
	restored, body, err = assetsB.ReadManagedAsset(ctx, created.Reference.ObjectID, asset.FileID)
	require.NoError(t, err)
	require.Equal(t, asset, restored)
	require.Equal(t, len(data), len(body))
	require.True(t, bytes.Equal(data, body), "the full original native asset bytes must match")

	// Real native capability omission leaves only the deterministic unsigned
	// root: the original native page policy refuses its editor bootstrap. No
	// signature, ACL or type gate is disabled to create this negative case.
	restrictedTypes := serverTypes()
	removed := false
	for i := range restrictedTypes {
		if restrictedTypes[i].Id == "page" {
			restrictedTypes[i].Parts = nil
			removed = true
		}
	}
	require.True(t, removed)
	foreign, err := sdk.Open(ctx, sdkconfig.Config{Storage: sdkconfig.Storage{DataDir: t.TempDir(), Topology: sdkconfig.StorageShared},
		Network: sdkconfig.Network{NodeConfYAML: nodeConfig}, Types: restrictedTypes, Collections: serverCollections(), Modules: serverModules()},
		unifiedPeerIdentity{key(), key()})
	require.NoError(t, err)
	defer foreign.Close()
	restricted, err := foreign.Spaces().Create(ctx, space.CreateRequest{Name: "synthetic missing native editor capability"})
	require.NoError(t, err)
	incomplete, err := space.CommitManagedSource(ctx, restricted, input)
	require.Error(t, err)
	require.NotEmpty(t, incomplete.Reference.ObjectID)
	require.NotEqual(t, created.Reference.ObjectID, incomplete.Reference.ObjectID)
	require.NotEqual(t, created.Identity.Scope.AccountID, incomplete.Identity.Scope.AccountID)
	_, err = space.InspectManagedSource(ctx, restricted, incomplete.Reference.ObjectID)
	require.ErrorIs(t, err, space.ErrManagedSourceUnknown)
	blocked, ok := restricted.(space.ManagedDocumentAssets)
	require.True(t, ok)
	rootHeads := func() []string {
		t.Helper()
		entries, headErr := restricted.TreeHeads(ctx)
		require.NoError(t, headErr)
		for _, entry := range entries {
			if entry.TreeId == incomplete.Reference.ObjectID {
				return append([]string(nil), entry.Heads...)
			}
		}
		t.Fatal("deterministic native root was not retained")
		return nil
	}
	beforeDenied := rootHeads()
	blockedUpload := space.ManagedAssetUpload{MutationID: uuid.NewString(), Name: "not-authorized.txt", Mime: "text/plain",
		Size: int64(len(small)), SHA256: hash(small), IfVersion: "captured-native-version", Consent: true}
	require.NoError(t, blockedUpload.Validate())
	require.NoError(t, blockedUpload.ValidateContent(small))
	_, err = blocked.AttachManagedAsset(ctx, incomplete.Reference.ObjectID, blockedUpload, small, &sequence)
	require.ErrorIs(t, err, space.ErrManagedSourceUnknown, "an incomplete native bootstrap is insufficient asset authority")
	require.Equal(t, beforeDenied, rootHeads(), "rejected attachment must not append to the unsigned/incomplete source")
	t.Log("PASS actual source assets: signed source identity, original4MiB P2P binary, cold offline reopen, exact replay/no duplicate, conflicting intent refusal, retired scope refusal, native structural edit preservation, append capacity fence with readable prior history, missing signed bootstrap refused")
}
