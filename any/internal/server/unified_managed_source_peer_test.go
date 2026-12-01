package server

// New acceptance for the source-derived identity contract only. The original
// signed-root and 4 MiB peer suite is retained, not rerun. This test uses actual
// SDK databases and signed P2P changes; only loopback discovery is injected.
// Local commits while disconnected are not a global consensus or remote ACK.

import (
	"bytes"
	"context"
	"crypto/ed25519"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"errors"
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

func TestUnifiedManagedSourceDeterministicPeers(t *testing.T) {
	shared := new(unifiedPeerDiscovery)
	p2p.SetDriverFactory(func() p2p.Driver { return shared })
	t.Cleanup(func() { p2p.SetDriverFactory(nil) })
	ctx, cancel := context.WithTimeout(context.Background(), 5*time.Minute)
	defer cancel()

	nodeConfig, err := os.ReadFile(filepath.Join("..", "..", ".runtime-artifacts", "sdk-source", "e2e", "local.yml"))
	require.NoError(t, err)
	nodeConfig = regexp.MustCompile("127\\.0\\.0\\.1:[0-9]+").ReplaceAll(nodeConfig, []byte("127.0.0.1:1"))
	newKey := func() []byte {
		_, private, err := ed25519.GenerateKey(rand.Reader)
		require.NoError(t, err)
		return private
	}
	accountKey := newKey()
	identities := []unifiedPeerIdentity{{accountKey, newKey()}, {accountKey, newKey()}}
	folders := []string{t.TempDir(), t.TempDir()}
	owners := make([]*sdk.SDK, 2)
	open := func(index int) {
		t.Helper()
		require.Nil(t, owners[index], "one SDK owner per test process slot")
		owner, err := sdk.Open(ctx, sdkconfig.Config{
			Storage: sdkconfig.Storage{DataDir: folders[index], Topology: sdkconfig.StorageShared},
			Network: sdkconfig.Network{NodeConfYAML: nodeConfig},
			Types:   serverTypes(), Collections: serverCollections(), Modules: serverModules(),
		}, identities[index])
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

	open(0)
	spA, err := owners[0].Spaces().Create(ctx, space.CreateRequest{Name: "PRO02 original source identity peers"})
	require.NoError(t, err)
	spaceID := spA.Id()
	open(1)
	require.Equal(t, owners[0].Account().Id(), owners[1].Account().Id())
	require.NotEqual(t, owners[0].P2PStatus().PeerId, owners[1].P2PStatus().PeerId)
	spaceOn := func(index int) space.Space {
		t.Helper()
		var result space.Space
		require.Eventually(t, func() bool {
			_ = owners[index].Spaces().SyncSpaceList(ctx)
			entries, listErr := owners[index].Spaces().List(ctx)
			if listErr != nil {
				return false
			}
			for _, entry := range entries {
				if entry.Id == spaceID {
					result, listErr = owners[index].Spaces().Get(ctx, spaceID)
					return listErr == nil
				}
			}
			return false
		}, 45*time.Second, 250*time.Millisecond, "original Space must reach the real peer")
		return result
	}
	spB := spaceOn(1)

	// Both original DBs know the same authenticated Space before any source
	// document exists. Reopen each with a separate discovery domain, so neither
	// can see the other import. Existing connections are closed, not merely
	// hidden from future discovery callbacks.
	closeOwner(1)
	closeOwner(0)
	p2p.SetDriverFactory(func() p2p.Driver { return new(unifiedPeerDiscovery) })
	open(0)
	open(1)
	spA, err = owners[0].Spaces().Get(ctx, spaceID)
	require.NoError(t, err)
	spB, err = owners[1].Spaces().Get(ctx, spaceID)
	require.NoError(t, err)

	digest := func(value string) string {
		sum := sha256.Sum256([]byte(value))
		return hex.EncodeToString(sum[:])
	}
	makeInput := func(sourceID, paragraph string) space.ManagedSourceInput {
		return space.ManagedSourceInput{
			Source: space.ManagedSourceKey{
				ProviderID:      "notebook.apple-notes.original",
				WorkspaceID:     "pro02-synthetic-shared-workspace",
				SourceNamespace: "original-notes-test-namespace",
				SourceID:        sourceID,
			},
			OperationID: uuid.NewString(), PayloadHash: digest("complete synthetic import:" + sourceID + ":" + paragraph),
			SourceHash: digest("original source bytes:" + sourceID + ":" + paragraph),
			Title:      "הערת מקור e\u0301", Paragraph: paragraph,
		}
	}
	sameA := makeInput("stable-same-source", "אותו מקור בשני מכשירים e\u0301")
	sameB := sameA
	sameB.OperationID = uuid.NewString()
	createdA, err := space.CommitManagedSource(ctx, spA, sameA)
	require.NoError(t, err)
	require.Equal(t, "committed", createdA.State)
	require.NotEmpty(t, createdA.ChangeID)
	createdB, err := space.CommitManagedSource(ctx, spB, sameB)
	require.NoError(t, err)
	require.Equal(t, "committed", createdB.State)
	require.NotEmpty(t, createdB.ChangeID)
	assertStableIdentity := func(a, b space.ManagedSourceResult) {
		t.Helper()
		require.Equal(t, a.Identity, b.Identity)
		require.Equal(t, a.Reference.ObjectID, b.Reference.ObjectID)
		require.Equal(t, a.Reference.LogicalID, b.Reference.LogicalID)
		require.Equal(t, a.Reference.ProjectionID, b.Reference.ProjectionID)
		require.NotEmpty(t, a.Reference.ObjectID)
		require.NotEmpty(t, a.Reference.LogicalID)
		require.NotEmpty(t, a.Reference.ProjectionID)
	}
	assertStableIdentity(createdA, createdB)
	require.Equal(t, owners[0].Account().Id(), createdA.Identity.Scope.AccountID)
	require.Equal(t, spaceID, createdA.Identity.Scope.SpaceID)
	require.Equal(t, sameA.Source, createdA.Identity.Scope.Key)
	require.NotEmpty(t, createdA.Identity.Scope.NetworkID)
	require.NotEqual(t, createdA.Fingerprint, createdB.Fingerprint, "operation identity is not document identity")

	divergentA := makeInput("stable-divergent-source", "גרסה א")
	divergentB := makeInput("stable-divergent-source", "גרסה ב")
	divergedA, err := space.CommitManagedSource(ctx, spA, divergentA)
	require.NoError(t, err)
	divergedB, err := space.CommitManagedSource(ctx, spB, divergentB)
	require.NoError(t, err)
	assertStableIdentity(divergedA, divergedB)
	require.NotEqual(t, createdA.Reference.ObjectID, divergedA.Reference.ObjectID)
	require.NotEqual(t, divergedA.Fingerprint, divergedB.Fingerprint)

	// Reconnect the same actual DBs through the original peer transport.
	closeOwner(1)
	closeOwner(0)
	shared = new(unifiedPeerDiscovery)
	p2p.SetDriverFactory(func() p2p.Driver { return shared })
	open(0)
	open(1)
	spA = spaceOn(0)
	spB = spaceOn(1)
	var resolvedA, resolvedB space.ManagedSourceResult
	require.Eventually(t, func() bool {
		_ = spA.SyncHeads(ctx)
		_ = spB.SyncHeads(ctx)
		a, aErr := space.ResolveManagedSource(ctx, spA, sameA.Source)
		b, bErr := space.ResolveManagedSource(ctx, spB, sameA.Source)
		if aErr != nil || bErr != nil || a.Reference != b.Reference {
			return false
		}
		resolvedA, resolvedB = a, b
		return owners[0].Spaces().Status(spaceID).LocalPeers >= 1
	}, 60*time.Second, 250*time.Millisecond, "same-content source forks must converge on one native identity/frontier")
	assertStableIdentity(createdA, resolvedA)
	assertStableIdentity(resolvedA, resolvedB)
	require.NotEmpty(t, resolvedA.Reference.Revision)
	doc, _, err := markdown.GetWithSequence(ctx, spA, resolvedA.Reference.ObjectID, "editor_blocks")
	require.NoError(t, err)
	require.Equal(t, 1, bytes.Count([]byte(doc.Content), []byte(sameA.Paragraph)), "deterministic native projection must not be duplicated")

	require.Eventually(t, func() bool {
		_ = spA.SyncHeads(ctx)
		_ = spB.SyncHeads(ctx)
		_, aErr := space.ResolveManagedSource(ctx, spA, divergentA.Source)
		_, bErr := space.ResolveManagedSource(ctx, spB, divergentA.Source)
		return errors.Is(aErr, space.ErrManagedSourceConflict) && errors.Is(bErr, space.ErrManagedSourceConflict)
	}, 60*time.Second, 250*time.Millisecond, "differing offline source bootstraps must remain explicit conflicts after convergence")

	recoveredA, err := space.RecoverManagedSource(ctx, spB, sameA)
	require.NoError(t, err)
	require.True(t, recoveredA.Replayed)
	require.Equal(t, createdA.Fingerprint, recoveredA.Fingerprint)
	require.Equal(t, createdA.ChangeID, recoveredA.ChangeID)
	assertStableIdentity(createdA, recoveredA)
	recoveredB, err := space.RecoverManagedSource(ctx, spA, sameB)
	require.NoError(t, err)
	require.Equal(t, createdB.Fingerprint, recoveredB.Fingerprint)
	require.Equal(t, createdB.ChangeID, recoveredB.ChangeID)

	// A new operation that adopts already matching content creates only a
	// protected LOCAL observation receipt. It must not invent a signed or
	// cross-peer commit, and it must leave the native content frontier intact.
	adoption := sameA
	adoption.OperationID = uuid.NewString()
	adoptionBefore, err := space.ResolveManagedSource(ctx, spA, sameA.Source)
	require.NoError(t, err)
	adopted, err := space.CommitManagedSource(ctx, spA, adoption)
	require.NoError(t, err)
	require.Equal(t, "unchanged", adopted.State)
	require.Equal(t, "durableLocalReadback", adopted.Acknowledgement)
	require.Empty(t, adopted.ChangeID)
	require.NotEmpty(t, adopted.EvidenceChangeID)
	adoptionAfter, err := space.ResolveManagedSource(ctx, spA, sameA.Source)
	require.NoError(t, err)
	require.Equal(t, adoptionBefore.Reference, adoptionAfter.Reference)
	localAdoption, err := space.RecoverManagedSource(ctx, spA, adoption)
	require.NoError(t, err)
	require.True(t, localAdoption.Replayed)
	require.Equal(t, adopted.Reference, localAdoption.Reference)
	require.Equal(t, adopted.Fingerprint, localAdoption.Fingerprint)
	_, err = space.RecoverManagedSource(ctx, spB, adoption)
	require.ErrorIs(t, err, space.ErrManagedSourceUnknown, "a local-only adoption receipt must not become a peer ACK")

	// Unknown recovery is read-only and cannot convert content coincidence
	// into acknowledgement of a never-dispatched operation.
	before, err := space.ResolveManagedSource(ctx, spA, sameA.Source)
	require.NoError(t, err)
	absent := sameA
	absent.OperationID = uuid.NewString()
	_, err = space.RecoverManagedSource(ctx, spA, absent)
	require.ErrorIs(t, err, space.ErrManagedSourceUnknown)
	after, err := space.ResolveManagedSource(ctx, spA, sameA.Source)
	require.NoError(t, err)
	require.Equal(t, before.Reference, after.Reference)

	// Full previous identity and original immutable input remain mandatory.
	badPrevious := before.Reference
	badPrevious.ObjectID = "not-the-derived-native-root"
	wrongScope := makeInput(sameA.Source.SourceID, "must never be written")
	wrongScope.Previous = &badPrevious
	_, err = space.CommitManagedSource(ctx, spA, wrongScope)
	require.ErrorIs(t, err, space.ErrManagedSourceScope)
	collision := sameA
	collision.Paragraph = "different bytes under the exact original operation"
	collision.SourceHash = digest(collision.Paragraph)
	collision.PayloadHash = digest("changed full payload")
	_, err = space.CommitManagedSource(ctx, spA, collision)
	require.ErrorIs(t, err, space.ErrManagedSourceCollision)

	// A later valid source edit uses a fresh native frontier, never a foreign
	// host's AddSeq or a silently refreshed saved intention.
	next := makeInput(sameA.Source.SourceID, "עריכה חדשה לאחר הסנכרון")
	next.Previous = &before.Reference
	updated, err := space.CommitManagedSource(ctx, spA, next)
	require.NoError(t, err)
	require.Equal(t, "committed", updated.State)
	require.NotEmpty(t, updated.ChangeID)
	require.NotEqual(t, before.Reference.Revision, updated.Reference.Revision)
	require.Eventually(t, func() bool {
		_ = spB.SyncHeads(ctx)
		current, readErr := space.ResolveManagedSource(ctx, spB, sameA.Source)
		if readErr != nil || current.Reference.Revision != updated.Reference.Revision {
			return false
		}
		body, _, readErr := markdown.GetWithSequence(ctx, spB, current.Reference.ObjectID, "editor_blocks")
		return readErr == nil && bytes.Count([]byte(body.Content), []byte(next.Paragraph)) == 1
	}, 45*time.Second, 250*time.Millisecond, "new native source edit must replicate")
	stale := makeInput(sameA.Source.SourceID, "stale edit must stay a conflict")
	stale.Previous = &before.Reference
	_, err = space.CommitManagedSource(ctx, spA, stale)
	require.ErrorIs(t, err, space.ErrManagedSourceConflict)

	// Recovery identifies an actual historical operation. It cannot replace
	// another writer's current text, or adopt current bytes as an old receipt.
	oldReceipt, err := space.RecoverManagedSource(ctx, spB, sameA)
	require.NoError(t, err)
	require.Equal(t, createdA.ChangeID, oldReceipt.ChangeID)
	require.Equal(t, createdA.Fingerprint, oldReceipt.Fingerprint)
	doc, _, err = markdown.GetWithSequence(ctx, spB, updated.Reference.ObjectID, "editor_blocks")
	require.NoError(t, err)
	require.Contains(t, doc.Content, next.Paragraph)
	require.NotContains(t, doc.Content, stale.Paragraph)

	oldAdoption, err := space.RecoverManagedSource(ctx, spA, adoption)
	require.NoError(t, err)
	require.Equal(t, "durableLocalReadback", oldAdoption.Acknowledgement)
	require.Empty(t, oldAdoption.ChangeID)
	require.Equal(t, adopted.Reference, oldAdoption.Reference)
	require.Equal(t, adopted.Fingerprint, oldAdoption.Fingerprint)
	require.NotNil(t, oldAdoption.CurrentReference)
	require.Equal(t, updated.Reference, *oldAdoption.CurrentReference)

	closeOwner(1)
	open(1)
	spB = spaceOn(1)
	reopened, err := space.ResolveManagedSource(ctx, spB, sameA.Source)
	require.NoError(t, err)
	assertStableIdentity(updated, reopened)
	reopenedReceipt, err := space.RecoverManagedSource(ctx, spB, next)
	require.NoError(t, err)
	require.Equal(t, updated.ChangeID, reopenedReceipt.ChangeID)
	require.Equal(t, updated.Fingerprint, reopenedReceipt.Fingerprint)
	require.Zero(t, owners[0].Spaces().Status(spaceID).NetworkPeers)
	t.Log("PASS actual original source P2P: deterministic same source/projection, identical offline forks converge, divergent forks remain explicit conflict, exact cross-peer history recovery, absent recovery read-only, wrong previous root/collision/stale revision refused, later edit preserved, existing DB reopen")
}
