package server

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
	"sort"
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

// This distinct gate exercises an oversized union of individually admissible
// OFFLINE native histories. The accepted single-asset transport and ordinary
// deterministic-source peer tests are not selected again.
func TestUnifiedManagedSourceOfflineUnionRetainsVerifiedReads(t *testing.T) {
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Minute)
	defer cancel()
	p2p.SetDriverFactory(nil)
	t.Cleanup(func() { p2p.SetDriverFactory(nil) })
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
	shared := new(unifiedPeerDiscovery)
	open := func(index int, isolated bool) {
		t.Helper()
		require.Nil(t, owners[index])
		if isolated {
			p2p.SetDriverFactory(func() p2p.Driver { return new(unifiedPeerDiscovery) })
		} else {
			p2p.SetDriverFactory(func() p2p.Driver { return shared })
		}
		owner, openErr := sdk.Open(ctx, sdkconfig.Config{Storage: sdkconfig.Storage{DataDir: folders[index], Topology: sdkconfig.StorageShared},
			Network: sdkconfig.Network{NodeConfYAML: nodeConfig}, Types: serverTypes(), Collections: serverCollections(), Modules: serverModules()}, identities[index])
		require.NoError(t, openErr)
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
	input := space.ManagedSourceInput{Source: space.ManagedSourceKey{ProviderID: "notebook.original",
		WorkspaceID: "synthetic-workspace", SourceNamespace: "offline-union", SourceID: "exact-original-source-id"},
		OperationID: uuid.NewString(), PayloadHash: hash([]byte("complete original operation")),
		SourceHash: hash([]byte("original source")), Title: "מקור עם היסטוריות נפרדות", Paragraph: "התוכן המקורי נשמר"}
	open(0, false)
	spA, err := owners[0].Spaces().Create(ctx, space.CreateRequest{Name: "synthetic source union"})
	require.NoError(t, err)
	spaceID := spA.Id()
	created, err := space.CommitManagedSource(ctx, spA, input)
	require.NoError(t, err)
	open(1, false)
	var spB space.Space
	require.Eventually(t, func() bool {
		_ = owners[1].Spaces().SyncSpaceList(ctx)
		spB, err = owners[1].Spaces().Get(ctx, spaceID)
		if err != nil {
			return false
		}
		_ = spB.SyncHeads(ctx)
		proof, readErr := space.ResolveManagedSource(ctx, spB, input.Source)
		return readErr == nil && proof.Identity == created.Identity
	}, 45*time.Second, 250*time.Millisecond, "the completed signed source bootstrap must reach the other original peer")

	// Both saved peers reopen without a shared discovery service or service
	// node. Each independently appends two original4MiB files, within its own
	// existing native32MiB complete-proof budget.
	closeOwner(1)
	closeOwner(0)
	data := make([]byte, space.ManagedAssetMaximumBytes)
	_, err = rand.Read(data)
	require.NoError(t, err)
	type retainedAsset struct {
		ref space.ManagedAssetReference
	}
	var expected []retainedAsset
	for index := range owners {
		open(index, true)
		sp, getErr := owners[index].Spaces().Get(ctx, spaceID)
		require.NoError(t, getErr)
		proof, readErr := space.InspectManagedSource(ctx, sp, created.Reference.ObjectID)
		require.NoError(t, readErr)
		require.Equal(t, "ready", proof.CurrentState)
		assets, ok := sp.(space.ManagedDocumentAssets)
		require.True(t, ok)
		document, sequence, readErr := markdown.GetWithSequence(ctx, sp, created.Reference.ObjectID, "editor_blocks")
		require.NoError(t, readErr)
		for _, name := range []string{"first.bin", "second.bin"} {
			upload := space.ManagedAssetUpload{MutationID: uuid.NewString(), Name: name, Mime: "application/octet-stream",
				Size: int64(len(data)), SHA256: hash(data), IfVersion: document.Version, Consent: true}
			ref, attachErr := assets.AttachManagedAsset(ctx, created.Reference.ObjectID, upload, data, &sequence)
			require.NoError(t, attachErr)
			expected = append(expected, retainedAsset{ref})
		}
		proof, readErr = space.InspectManagedSource(ctx, sp, created.Reference.ObjectID)
		require.NoError(t, readErr)
		require.Equal(t, "ready", proof.CurrentState)
		require.Zero(t, owners[index].Spaces().Status(spaceID).LocalPeers)
		require.Zero(t, owners[index].Spaces().Status(spaceID).NetworkPeers)
	}
	closeOwner(1)
	closeOwner(0)
	shared = new(unifiedPeerDiscovery)
	open(0, false)
	open(1, false)
	spaces := make([]space.Space, 2)
	for index := range owners {
		spaces[index], err = owners[index].Spaces().Get(ctx, spaceID)
		require.NoError(t, err)
	}
	var references [2]space.ManagedSourceReference
	require.Eventually(t, func() bool {
		for index, sp := range spaces {
			_ = sp.SyncHeads(ctx)
			proof, readErr := space.InspectManagedSource(ctx, sp, created.Reference.ObjectID)
			if readErr != nil || proof.Identity != created.Identity || proof.CurrentState != "unavailable" {
				return false
			}
			page, readErr := sp.(space.ManagedDocumentAssets).ListManagedAssets(ctx, created.Reference.ObjectID, "", 40)
			if readErr != nil || len(page.Assets) != len(expected) {
				return false
			}
			references[index] = proof.Reference
		}
		return references[0] == references[1]
	}, 90*time.Second, 250*time.Millisecond, "oversized native union must retain verified identity and every original asset")

	expectedIDs := make([]string, 0, len(expected))
	for _, retained := range expected {
		expectedIDs = append(expectedIDs, retained.ref.FileID)
	}
	sort.Strings(expectedIDs)
	for _, sp := range spaces {
		identityProof, readErr := space.InspectManagedSource(ctx, sp, created.Reference.ObjectID)
		require.NoError(t, readErr)
		require.Equal(t, "inspected", identityProof.State)
		require.Equal(t, "unavailable", identityProof.CurrentState)
		require.Nil(t, identityProof.CurrentReference)
		require.Empty(t, identityProof.Acknowledgement)
		require.Empty(t, identityProof.ChangeID)
		require.NotEmpty(t, identityProof.EvidenceChangeID)
		require.Len(t, identityProof.Reference.Revision, 64)
		assets := sp.(space.ManagedDocumentAssets)
		var actualIDs []string
		after := ""
		for {
			page, pageErr := assets.ListManagedAssets(ctx, created.Reference.ObjectID, after, 2)
			require.NoError(t, pageErr)
			require.LessOrEqual(t, len(page.Assets), 2)
			for _, ref := range page.Assets {
				actualIDs = append(actualIDs, ref.FileID)
			}
			if page.NextAfterID == nil {
				break
			}
			require.NotEqual(t, after, *page.NextAfterID)
			after = *page.NextAfterID
		}
		require.Equal(t, expectedIDs, actualIDs, "every returned page requires a complete target-ID proof")
		for _, retained := range expected {
			ref, body, assetErr := assets.ReadManagedAsset(ctx, created.Reference.ObjectID, retained.ref.FileID)
			require.NoError(t, assetErr)
			require.Equal(t, retained.ref, ref)
			require.Equal(t, len(data), len(body))
			require.True(t, bytes.Equal(data, body), "actual original binary content must survive the offline union")
		}
		document, sequence, readErr := markdown.GetWithSequence(ctx, sp, created.Reference.ObjectID, "editor_blocks")
		require.NoError(t, readErr)
		require.Contains(t, document.Content, input.Paragraph)
		_, readErr = space.ResolveManagedSource(ctx, sp, input.Source)
		require.ErrorIs(t, readErr, space.ErrManagedSourceHistoryCapacity)
		recovered, recoverErr := space.RecoverManagedSource(ctx, sp, input)
		require.ErrorIs(t, recoverErr, space.ErrManagedSourceHistoryCapacity)
		require.ErrorIs(t, recoverErr, space.ErrManagedSourceUnknown)
		require.Empty(t, recovered.Acknowledgement)
		small := []byte("new attachment cannot claim a complete write proof")
		blocked := space.ManagedAssetUpload{MutationID: uuid.NewString(), Name: "blocked.txt", Mime: "text/plain",
			Size: int64(len(small)), SHA256: hash(small), IfVersion: document.Version, Consent: true}
		_, attachErr := assets.AttachManagedAsset(ctx, created.Reference.ObjectID, blocked, small, &sequence)
		require.ErrorIs(t, attachErr, space.ErrManagedSourceHistoryCapacity)
		afterProof, readErr := space.InspectManagedSource(ctx, sp, created.Reference.ObjectID)
		require.NoError(t, readErr)
		require.Equal(t, identityProof.Reference, afterProof.Reference, "a read-only fallback never authorizes an append")
	}

	// The identity-only proof also survives a genuine cold, offline receiver
	// reopen with the merged history already beyond the complete-proof bound.
	closeOwner(1)
	closeOwner(0)
	open(1, true)
	restoredSpace, err := owners[1].Spaces().Get(ctx, spaceID)
	require.NoError(t, err)
	restored, err := space.InspectManagedSource(ctx, restoredSpace, created.Reference.ObjectID)
	require.NoError(t, err)
	require.Equal(t, references[1], restored.Reference)
	require.Equal(t, "unavailable", restored.CurrentState)
	require.Nil(t, restored.CurrentReference)
	assets := restoredSpace.(space.ManagedDocumentAssets)
	ref, body, err := assets.ReadManagedAsset(ctx, created.Reference.ObjectID, expected[0].ref.FileID)
	require.NoError(t, err)
	require.Equal(t, expected[0].ref, ref)
	require.Equal(t, len(data), len(body))
	require.True(t, bytes.Equal(data, body))
	require.Zero(t, owners[1].Spaces().Status(spaceID).NetworkPeers)
	t.Log("PASS actual offline native union: both local histories fit; merged history exceeds complete-proof capacity; full signed streaming identity and paged asset reads survive; writes/import/recovery remain unresolved; cold receiver read succeeds without a sender")
}
