package server

// The raw managed-root authorization and retained transport changed after the
// original acceptance. Select the explicit per-SDK V1 policy for this affected
// cohort; all existing mutations, assertions, peer owners and discovery remain.

// One new real-P2P acceptance for source-v1 structural editing. The original
// source and asset peer cohorts remain unchanged and are not selected here.
// Only discovery is injected; two actual SDK databases, signed native trees,
// original journals and structural services own every mutation and replay.

import (
	"bytes"
	"context"
	"crypto/ed25519"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"os"
	"path/filepath"
	"reflect"
	"regexp"
	"sort"
	"testing"
	"time"
	"unicode/utf16"

	"github.com/anyproto/any-store/anyenc"
	sdk "github.com/anyproto/any-sync-sdk"
	sdkconfig "github.com/anyproto/any-sync-sdk/config"
	"github.com/anyproto/any-sync-sdk/p2p"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/editor"
	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
)

func TestUnifiedManagedSourceStructuralOfflinePeers(t *testing.T) {
	shared := new(unifiedPeerDiscovery)
	p2p.SetDriverFactory(func() p2p.Driver { return shared })
	t.Cleanup(func() { p2p.SetDriverFactory(nil) })
	ctx, cancel := context.WithTimeout(context.Background(), 6*time.Minute)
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
	spaces := make([]space.Space, 2)
	accountID := ""
	open := func(index int) {
		t.Helper()
		require.Nil(t, owners[index], "one original SDK owner per peer slot")
		owner, err := sdk.Open(ctx, sdkconfig.Config{
			Storage: sdkconfig.Storage{DataDir: folders[index], Topology: sdkconfig.StorageShared},
			Network: sdkconfig.Network{NodeConfYAML: nodeConfig, ManagedReadPolicy: sdkconfig.ManagedReadPolicyV1},
			Types:   serverTypes(), Collections: serverCollections(), Modules: serverModules(),
		}, identities[index])
		require.NoError(t, err)
		owners[index] = owner
		if accountID == "" {
			accountID = owner.Account().Id()
		} else {
			require.Equal(t, accountID, owner.Account().Id(), "reopen must retain the original native account")
		}
	}
	closeOwner := func(index int) {
		t.Helper()
		if owners[index] != nil {
			require.NoError(t, owners[index].Close())
			owners[index], spaces[index] = nil, nil
		}
	}
	defer func() {
		for _, owner := range owners {
			if owner != nil {
				_ = owner.Close()
			}
		}
	}()
	digest := func(value string) string {
		sum := sha256.Sum256([]byte(value))
		return hex.EncodeToString(sum[:])
	}
	encode := func(value any) []byte {
		t.Helper()
		raw, err := json.Marshal(value)
		require.NoError(t, err)
		return raw
	}
	open(0)
	spaces[0], err = owners[0].Spaces().Create(ctx, space.CreateRequest{Name: "PRO02 structural source offline peers"})
	require.NoError(t, err)
	spaceID := spaces[0].Id()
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
		}, 45*time.Second, 250*time.Millisecond, "actual authenticated Space must reach the original peer")
		return result
	}
	api := func(index int) space.StructuralEditorService {
		t.Helper()
		service, ok := spaces[index].Objects().(space.StructuralEditorService)
		require.True(t, ok, "the actual original Store must expose its structural service")
		return service
	}
	originalText := "מקור שָׁלוֹם 🌱 e\u0301"
	sourceKey := space.ManagedSourceKey{ProviderID: "synthetic-original-peer-source",
		WorkspaceID: "מרחב/é/e\u0301", SourceNamespace: "pro02-structural-peer-v1",
		SourceID: "original/source/אָב/e\u0301/" + uuid.NewString()}
	originalInput := space.ManagedSourceInput{Source: sourceKey,
		OperationID: "original-peer-import/" + uuid.NewString(),
		PayloadHash: digest(string(encode(map[string]any{"source": sourceKey, "title": "מקור משותף", "paragraph": originalText}))),
		SourceHash:  digest(originalText), Title: "מקור משותף", Paragraph: originalText}
	created, err := space.CommitManagedSource(ctx, spaces[0], originalInput)
	require.NoError(t, err)
	require.Equal(t, "signedLocalCommit", created.Acknowledgement)
	require.Equal(t, sourceKey, created.Identity.Scope.Key)
	require.Equal(t, accountID, created.Identity.Scope.AccountID)
	require.Equal(t, spaceID, created.Identity.Scope.SpaceID)
	require.NotEmpty(t, created.Identity.Scope.NetworkID)
	objectID, blockID := created.Reference.ObjectID, created.Reference.ProjectionID
	require.NotEmpty(t, objectID)
	require.NotEmpty(t, blockID)
	_, sequence, err := editor.ListWithSeq(ctx, spaces[0], objectID, editor.Dataset)
	require.NoError(t, err)
	unknownStyle := encode(map[string]any{"fixture": map[string]any{
		"retain": true, "unicode": "é e\u0301", "future": []any{"opaque", map[string]any{"value": "אב/🌱"}},
	}})
	patched, err := editor.Patch(ctx, spaces[0], objectID, editor.Dataset, blockID,
		editor.PatchInput{Set: map[string]json.RawMessage{"style": unknownStyle}, IfUnchangedSince: &sequence})
	require.NoError(t, err)
	require.Empty(t, patched.Rejections)
	legacyOriginal, err := editor.Get(ctx, spaces[0], objectID, editor.Dataset, blockID)
	require.NoError(t, err)

	activation, ok := spaces[0].Objects().(space.StructuralActivationRecordService)
	require.True(t, ok)
	seedSource, err := activation.CaptureStructuralActivation(ctx, space.StructuralActivationCapture{
		Contract: space.StructuralActivationRecordServiceContract, ObjectID: objectID,
		OperationID: digest("peer-source-seed/" + objectID)})
	require.NoError(t, err)
	seedInput := space.StructuralActivationInput{Contract: space.StructuralActivationRecordServiceContract,
		Binding: seedSource.Binding, ExpectedSeedSHA256: seedSource.SeedSHA256}
	preparedSeed, err := activation.PrepareStructuralActivation(ctx, seedInput)
	require.NoError(t, err)
	seed, err := activation.CommitStructuralActivation(ctx, seedInput)
	require.NoError(t, err)
	require.Equal(t, preparedSeed.ChangeID, seed.ChangeID)
	require.Equal(t, preparedSeed.RawSHA256, seed.RawSHA256)
	require.True(t, seed.NativeRecordObserved)
	require.False(t, seed.ProjectionQualified)
	epochBinding := seedSource.Binding
	epochBinding.OperationID = digest("peer-source-epoch/" + objectID)
	epochInput := space.StructuralEditorEpochInput{Contract: space.StructuralEditorServiceContract,
		Binding: epochBinding, SeedActivationCID: seed.ChangeID, ExpectedSeedSHA256: seed.SeedSHA256}
	preparedEpoch, err := api(0).PrepareStructuralEditorEpoch(ctx, epochInput)
	require.NoError(t, err)
	epoch, err := api(0).CommitStructuralEditorEpoch(ctx, epochInput)
	require.NoError(t, err)
	require.Equal(t, preparedEpoch.ChangeID, epoch.ChangeID)
	require.Equal(t, preparedEpoch.RawSHA256, epoch.RawSHA256)
	require.True(t, epoch.NativeRecordObserved)
	require.False(t, epoch.ProjectionQualified)
	readRequest := space.StructuralEditorReadRequest{Contract: space.StructuralEditorServiceContract,
		ObjectID: objectID, EpochCID: epoch.ChangeID}
	read := func(index int) *space.StructuralEditorRead {
		t.Helper()
		view, err := api(index).ReadStructuralEditor(ctx, readRequest)
		require.NoError(t, err)
		require.NotNil(t, view)
		require.Equal(t, spaceID, view.SpaceID)
		require.Equal(t, objectID, view.ObjectID)
		require.Equal(t, epoch.ChangeID, view.EpochCID)
		require.True(t, view.CurrentSignedFrontierVerified)
		require.True(t, view.WholeGroupSemanticsVerified)
		require.True(t, view.AtomicallyPublished)
		require.True(t, view.Provisional)
		require.False(t, view.CurrentWriterLeaseGranted)
		return view
	}
	// Compare every shared field, including complete canonical bytes, order,
	// lineage, outcomes and frontier. Only the two explicitly host-local
	// counters are excluded; no canonical native field is normalized away.
	sharedView := func(view *space.StructuralEditorRead) space.StructuralEditorRead {
		copy := *view
		copy.LocalAddSeq, copy.LocalApplySeq = 0, 0
		return copy
	}
	assertIdentity := func(index int) {
		t.Helper()
		identity, err := space.InspectManagedSource(ctx, spaces[index], objectID)
		require.NoError(t, err)
		require.Equal(t, created.Identity, identity.Identity)
		require.Equal(t, sourceKey, identity.Identity.Scope.Key)
		require.Equal(t, accountID, identity.Identity.Scope.AccountID)
		require.Equal(t, spaceID, identity.Identity.Scope.SpaceID)
		require.Equal(t, created.Reference.LogicalID, identity.Reference.LogicalID)
		require.Equal(t, objectID, identity.Reference.ObjectID)
		require.Equal(t, blockID, identity.Reference.ProjectionID)
		require.Equal(t, "unavailable", identity.CurrentState)
		require.Nil(t, identity.CurrentReference)
		require.Empty(t, identity.Acknowledgement)
		require.Empty(t, identity.ChangeID)
	}
	base := read(0)
	require.Len(t, base.Blocks, 1)
	require.Equal(t, blockID, base.Blocks[0].ID)
	require.Equal(t, originalText, base.Blocks[0].RawText)
	value, err := (&anyenc.Parser{}).Parse(base.Blocks[0].CanonicalContent)
	require.NoError(t, err)
	require.NotNil(t, value.Get("style"))
	baseStyle := bytes.Clone(value.Get("style").MarshalTo(nil))
	assertUnknownCanonical := func(view *space.StructuralEditorRead) {
		t.Helper()
		require.Equal(t, base.Blocks[0].CanonicalContent, view.Blocks[0].CanonicalContent,
			"the retained original block's complete canonical content remains byte-exact")
		for _, block := range view.Blocks {
			value, err := (&anyenc.Parser{}).Parse(block.CanonicalContent)
			require.NoError(t, err)
			require.NotNil(t, value.Get("style"))
			require.Equal(t, baseStyle, value.Get("style").MarshalTo(nil), "unknown original style is preserved byte-exact")
			require.Nil(t, value.Get("_ver"), "structural content must not invent a legacy version")
		}
	}
	t.Log("stage=initial-source-seed-epoch-committed")
	open(1)
	require.NotEqual(t, owners[0].P2PStatus().PeerId, owners[1].P2PStatus().PeerId)
	spaces[1] = spaceOn(1)
	var initialB *space.StructuralEditorRead
	require.Eventually(t, func() bool {
		_ = spaces[0].SyncHeads(ctx)
		_ = spaces[1].SyncHeads(ctx)
		candidate, readErr := api(1).ReadStructuralEditor(ctx, readRequest)
		if readErr != nil || candidate == nil || !reflect.DeepEqual(sharedView(base), sharedView(candidate)) {
			return false
		}
		initialB = candidate
		return owners[0].Spaces().Status(spaceID).LocalPeers >= 1
	}, 60*time.Second, 250*time.Millisecond, "both peers must verify the same original signed seed, epoch and full projection")
	require.Equal(t, sharedView(base), sharedView(initialB))
	assertIdentity(0)
	assertIdentity(1)
	assertUnknownCanonical(initialB)

	// Closing both SDK owners removes existing connections. A separate
	// discovery domain per reopened owner makes the two writes truly offline.
	closeOwner(1)
	closeOwner(0)
	p2p.SetDriverFactory(func() p2p.Driver { return new(unifiedPeerDiscovery) })
	for index := range owners {
		open(index)
		spaces[index], err = owners[index].Spaces().Get(ctx, spaceID)
		require.NoError(t, err)
		assertIdentity(index)
		require.Equal(t, sharedView(base), sharedView(read(index)))
		require.Zero(t, owners[index].Spaces().Status(spaceID).LocalPeers)
		require.Zero(t, owners[index].Spaces().Status(spaceID).NetworkPeers)
	}
	t.Log("stage=both-actual-databases-reopened-disconnected")
	tails := []string{" עמית א e\u0301", " עמית ב 🌱"}
	inputs := make([]space.StructuralEditorGroupInput, 2)
	inputBytes := make([][]byte, 2)
	receipts := make([]*space.StructuralEditorGroupReceipt, 2)
	localViews := make([]*space.StructuralEditorRead, 2)
	legacyBefore := make([]editor.Block, 2)
	birthIDs := make([]string, 2)
	for index := range owners {
		before := read(index)
		legacyBefore[index], err = editor.Get(ctx, spaces[index], objectID, editor.Dataset, blockID)
		require.NoError(t, err)
		if index == 0 {
			require.Equal(t, legacyOriginal, legacyBefore[index])
		}
		first := before.Blocks[0]
		request := editor.StructuralKeyboardRequest{Contract: editor.StructuralKeyboardContract,
			ObjectID: objectID, EpochCID: epoch.ChangeID,
			OperationID: digest("offline-return/" + objectID + tails[index]), Action: "return",
			ExpectedProjectionSHA256: before.ProjectionSHA256,
			ExpectedNativeParents:    append([]string(nil), before.NativeFrontier...),
			BlockID:                  first.ID, StateWriter: first.StateWriter, ContentSHA256: first.ContentSHA256,
			RawText: first.RawText, DraftText: first.RawText + tails[index],
			SelectionUTF16: len(utf16.Encode([]rune(first.RawText))), SelectionLengthUTF16: 0}
		proposal, err := editor.CaptureStructuralKeyboard(ctx, api(index), request)
		require.NoError(t, err)
		require.True(t, proposal.CurrentStoreWriterCheckedAtCapture)
		require.False(t, proposal.CurrentWriterLeaseGranted)
		inputBytes[index] = encode(proposal.Input)
		require.NoError(t, json.Unmarshal(inputBytes[index], &inputs[index]))
		prepared, err := api(index).PrepareStructuralEditorGroup(ctx, inputs[index])
		require.NoError(t, err)
		require.False(t, prepared.NativeRecordObserved)
		stored, err := api(index).CommitStructuralEditorGroup(ctx, inputs[index])
		require.NoError(t, err)
		require.Equal(t, prepared.ChangeID, stored.ChangeID)
		require.Equal(t, prepared.RawSHA256, stored.RawSHA256)
		require.True(t, stored.NativeRecordObserved)
		require.False(t, stored.ProjectionQualified)
		require.False(t, stored.CurrentWriterLeaseGranted)
		require.False(t, stored.GlobalConflictAcceptanceFinal)
		receipts[index] = stored
		localViews[index] = read(index)
		require.Equal(t, []string{stored.ChangeID}, localViews[index].NativeFrontier)
		require.Len(t, localViews[index].Blocks, 2)
		require.Equal(t, blockID, localViews[index].Blocks[0].ID)
		require.Equal(t, tails[index], localViews[index].Blocks[1].RawText)
		birthIDs[index] = localViews[index].Blocks[1].ID
		require.Contains(t, stored.NativeRecordIDs, birthIDs[index])
		seen := 0
		for _, outcome := range localViews[index].Outcomes {
			if outcome.ChangeID == stored.ChangeID {
				seen++
				require.Equal(t, "applied-provisionally", string(outcome.Status))
				require.Empty(t, outcome.Code)
			}
		}
		require.Equal(t, 1, seen)
		assertUnknownCanonical(localViews[index])
		assertIdentity(index)
	}
	require.NotEqual(t, receipts[0].ChangeID, receipts[1].ChangeID)
	require.NotEqual(t, birthIDs[0], birthIDs[1])
	require.NotEqual(t, inputs[0].Binding.StoreID, inputs[1].Binding.StoreID, "private journals are host-local")
	require.Equal(t, inputs[0].ExpectedNativeParents, inputs[1].ExpectedNativeParents)
	require.Equal(t, inputs[0].ExpectedProjectionSHA256, inputs[1].ExpectedProjectionSHA256)
	t.Log("stage=two-independent-signed-provisional-groups")

	closeOwner(1)
	closeOwner(0)
	shared = new(unifiedPeerDiscovery)
	p2p.SetDriverFactory(func() p2p.Driver { return shared })
	open(0)
	open(1)
	spaces[0], spaces[1] = spaceOn(0), spaceOn(1)
	wantHeads := []string{receipts[0].ChangeID, receipts[1].ChangeID}
	sort.Strings(wantHeads)
	var merged [2]*space.StructuralEditorRead
	require.Eventually(t, func() bool {
		_ = spaces[0].SyncHeads(ctx)
		_ = spaces[1].SyncHeads(ctx)
		a, aErr := api(0).ReadStructuralEditor(ctx, readRequest)
		b, bErr := api(1).ReadStructuralEditor(ctx, readRequest)
		if aErr != nil || bErr != nil || a == nil || b == nil ||
			!reflect.DeepEqual(wantHeads, a.NativeFrontier) ||
			!reflect.DeepEqual(sharedView(a), sharedView(b)) {
			return false
		}
		merged[0], merged[1] = a, b
		return owners[0].Spaces().Status(spaceID).LocalPeers >= 1
	}, 75*time.Second, 250*time.Millisecond, "actual peer union must converge on both signed groups and the same complete native projection")
	require.Equal(t, sharedView(merged[0]), sharedView(merged[1]))
	winner, loser := -1, -1
	for index, receipt := range receipts {
		seen := 0
		for _, outcome := range merged[0].Outcomes {
			if outcome.ChangeID != receipt.ChangeID {
				continue
			}
			seen++
			switch string(outcome.Status) {
			case "applied-provisionally":
				require.Equal(t, -1, winner)
				require.Empty(t, outcome.Code)
				winner = index
			case "conflict":
				require.Equal(t, -1, loser)
				require.Equal(t, "precondition-changed", string(outcome.Code))
				loser = index
			default:
				t.Fatalf("unexpected native structural outcome: %s/%s", outcome.Status, outcome.Code)
			}
		}
		require.Equal(t, 1, seen, "one exact outcome per signed group, with no echo")
	}
	require.NotEqual(t, -1, winner)
	require.NotEqual(t, -1, loser)
	require.NotEqual(t, winner, loser)
	for index := range owners {
		view := read(index)
		require.Equal(t, sharedView(merged[0]), sharedView(view))
		require.Len(t, view.Blocks, 2)
		require.Equal(t, blockID, view.Blocks[0].ID)
		require.Equal(t, birthIDs[winner], view.Blocks[1].ID)
		require.Equal(t, originalText, view.Blocks[0].RawText)
		require.Equal(t, tails[winner], view.Blocks[1].RawText)
		for _, block := range view.Blocks {
			require.NotEqual(t, birthIDs[loser], block.ID, "no partial losing birth enters the active projection")
		}
		for _, lineage := range view.Lineage {
			if lineage.ID == birthIDs[loser] {
				require.False(t, lineage.Active)
			}
		}
		for _, binding := range view.Bindings {
			require.NotContains(t, binding.Targets, birthIDs[loser])
		}
		assertUnknownCanonical(view)
		assertIdentity(index)
	}
	t.Log("stage=actual-p2p-union-converged-with-explicit-whole-group-conflict")

	// Reconciliation/replay uses each peer's ORIGINAL local journal binding.
	// A stored losing envelope remains authentic history; it is not a final
	// successful projection and cannot be reminted under a fresh operation ID.
	for index := range owners {
		require.Equal(t, inputBytes[index], encode(inputs[index]))
		status, err := api(index).StructuralEditorGroupStatus(ctx, inputs[index])
		require.NoError(t, err)
		replay, err := api(index).CommitStructuralEditorGroup(ctx, inputs[index])
		require.NoError(t, err)
		for _, observed := range []*space.StructuralEditorGroupReceipt{status, replay} {
			require.Equal(t, receipts[index].ChangeID, observed.ChangeID)
			require.Equal(t, receipts[index].RawSHA256, observed.RawSHA256)
			require.Equal(t, receipts[index].NativeRecordIDs, observed.NativeRecordIDs)
			require.True(t, observed.NativeRecordObserved)
			require.False(t, observed.ProjectionQualified)
			require.False(t, observed.GlobalConflictAcceptanceFinal)
			require.False(t, observed.CurrentWriterLeaseGranted)
		}
		require.Equal(t, sharedView(merged[0]), sharedView(read(index)), "exact replay never appends a duplicate or overrides the current conflict")
		historical, err := space.RecoverManagedSource(ctx, spaces[index], originalInput)
		require.NoError(t, err)
		require.Equal(t, created.Identity, historical.Identity)
		require.Equal(t, created.ChangeID, historical.ChangeID)
		require.Equal(t, created.Fingerprint, historical.Fingerprint)
		require.Equal(t, "signedLocalCommit", historical.Acknowledgement)
		require.Equal(t, "unavailable", historical.CurrentState)
		require.Nil(t, historical.CurrentReference)
		_, seq, err := editor.ListWithSeq(ctx, spaces[index], objectID, editor.Dataset)
		require.NoError(t, err)
		_, err = editor.Patch(ctx, spaces[index], objectID, editor.Dataset, blockID,
			editor.PatchInput{Set: map[string]json.RawMessage{"text": encode(originalText)}, IfUnchangedSince: &seq})
		require.ErrorContains(t, err, "editor lifecycle requires its prepared native route",
			"even equal legacy text with fresh local sequence must be fenced after structural activation")
		require.Equal(t, sharedView(merged[0]), sharedView(read(index)), "refusal leaves native frontier and structural state intact")
		legacy, err := editor.Get(ctx, spaces[index], objectID, editor.Dataset, blockID)
		require.NoError(t, err)
		require.Equal(t, legacyBefore[index], legacy, "same-peer legacy content and native version remain untouched; structural results are not mirrored")
	}
	for round := 0; round < 3; round++ {
		for index := range owners {
			require.NoError(t, spaces[index].SyncHeads(ctx))
			require.Equal(t, sharedView(merged[0]), sharedView(read(index)), "settled resynchronization cannot echo a structural group")
		}
	}
	t.Log("stage=original-intent-replay-no-duplicate-legacy-write-refused")

	// Cold receiver DB reopen, with the other owner CLOSED and no shared
	// discovery domain. This is actual native owner/database reconstruction
	// within the Go test process; it is not OS-process termination acceptance.
	closeOwner(1)
	closeOwner(0)
	p2p.SetDriverFactory(func() p2p.Driver { return new(unifiedPeerDiscovery) })
	open(1)
	spaces[1], err = owners[1].Spaces().Get(ctx, spaceID)
	require.NoError(t, err)
	assertIdentity(1)
	cold := read(1)
	require.Equal(t, sharedView(merged[0]), sharedView(cold))
	assertUnknownCanonical(cold)
	finalStatus, err := api(1).StructuralEditorGroupStatus(ctx, inputs[1])
	require.NoError(t, err)
	require.True(t, finalStatus.NativeRecordObserved)
	require.Equal(t, receipts[1].ChangeID, finalStatus.ChangeID)
	require.Equal(t, receipts[1].RawSHA256, finalStatus.RawSHA256)
	require.False(t, finalStatus.GlobalConflictAcceptanceFinal)
	require.Zero(t, owners[1].Spaces().Status(spaceID).LocalPeers)
	require.Zero(t, owners[1].Spaces().Status(spaceID).NetworkPeers)
	t.Log("PASS actual source structural P2P: shared signed seed/epoch; independent offline Return groups; complete frontier/projection/outcome convergence; one provisional winner and one whole-group conflict; stable source/block identities and opaque canonical content; exact original local replay without echo; legacy fence; cold receiver DB reopen without a peer")
}
