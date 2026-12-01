package migrationnative

import (
	"bytes"
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"testing"
	"time"
	"unicode/utf16"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/editor"
	"github.com/anyproto/any/internal/markdown"
	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
)

// Reuses the ORIGINAL real SDK/nativeConfig, editor handler, Store and public
// structural service fixture. The document is created through the original
// managed creation-v2 API. No alternate engine, tree, journal or fake ACK.
func managedStructuralStorePlain(t *testing.T) (*structuralEditorStoreFixture, space.ManagedDocumentCreation) {
	t.Helper()
	ctx, cancel := context.WithTimeout(context.Background(), 4*time.Minute)
	f := &structuralEditorStoreFixture{t: t, ctx: ctx, cfg: nativeConfig(t.TempDir(), localNetwork(t)),
		seeds: newSeeds(t), originalText: "שָׁלוֹם 🌱 e\u0301"}
	t.Cleanup(func() {
		if f.sdk != nil {
			_ = f.sdk.Close()
		}
		cancel()
	})
	f.open()
	created, err := space.CreateManagedDocument(ctx, f.sp, space.ManagedDocumentCreateInput{
		LogicalID: uuid.NewString(), Title: "מבנה מנוהל", InitialParagraph: f.originalText})
	require.NoError(t, err)
	require.NotEmpty(t, created.ObjectID)
	require.NotEmpty(t, created.FirstParagraphID)
	f.objectID, f.blockID = created.ObjectID, created.FirstParagraphID
	identity, err := space.ReadManagedDocumentIdentity(ctx, f.sp, f.objectID)
	require.NoError(t, err)
	require.Equal(t, created.LogicalID, identity.LogicalID)
	require.Equal(t, created.ObjectID, identity.ObjectID)
	_, sequence, err := editor.ListWithSeq(ctx, f.sp, f.objectID, editor.Dataset)
	require.NoError(t, err)
	style, err := json.Marshal(map[string]any{"fixture": map[string]any{"retain": true, "unicode": "é e\u0301"}})
	require.NoError(t, err)
	patched, err := editor.Patch(ctx, f.sp, f.objectID, editor.Dataset, f.blockID,
		editor.PatchInput{Set: map[string]json.RawMessage{"style": style}, IfUnchangedSince: &sequence})
	require.NoError(t, err)
	require.Empty(t, patched.Rejections)
	return f, created
}

func managedStructuralStoreAsset(t *testing.T, f *structuralEditorStoreFixture, body []byte) (space.ManagedAssetUpload, space.ManagedAssetReference) {
	t.Helper()
	doc, sequence, err := markdown.GetWithSequence(f.ctx, f.sp, f.objectID, editor.Dataset)
	require.NoError(t, err)
	digest := sha256.Sum256(body)
	upload := space.ManagedAssetUpload{MutationID: uuid.NewString(), Name: "מקור.bin", Mime: "application/octet-stream",
		Size: int64(len(body)), SHA256: hex.EncodeToString(digest[:]), IfVersion: doc.Version, Consent: true}
	assets, ok := f.sp.(space.ManagedDocumentAssets)
	require.True(t, ok)
	result, err := assets.AttachManagedAsset(f.ctx, f.objectID, upload, body, &sequence)
	require.NoError(t, err)
	return upload, result
}

func managedStructuralStoreSeed(t *testing.T, f *structuralEditorStoreFixture, label string) space.StructuralEditorEpochInput {
	t.Helper()
	source, err := f.activation.CaptureStructuralActivation(f.ctx, space.StructuralActivationCapture{
		Contract: space.StructuralActivationRecordServiceContract, ObjectID: f.objectID,
		OperationID: structuralStoreDigest(label + "-seed")})
	require.NoError(t, err)
	input := space.StructuralActivationInput{Contract: space.StructuralActivationRecordServiceContract,
		Binding: source.Binding, ExpectedSeedSHA256: source.SeedSHA256}
	prepared, err := f.activation.PrepareStructuralActivation(f.ctx, input)
	require.NoError(t, err)
	require.False(t, prepared.NativeRecordObserved)
	committed, err := f.activation.CommitStructuralActivation(f.ctx, input)
	require.NoError(t, err)
	require.True(t, committed.NativeRecordObserved)
	require.Equal(t, prepared.ChangeID, committed.ChangeID)
	require.Equal(t, prepared.RawSHA256, committed.RawSHA256)
	require.False(t, committed.ProjectionQualified)
	binding := source.Binding
	binding.OperationID = structuralStoreDigest(label + "-epoch")
	return space.StructuralEditorEpochInput{Contract: space.StructuralEditorServiceContract,
		Binding: binding, SeedActivationCID: committed.ChangeID, ExpectedSeedSHA256: committed.SeedSHA256}
}

func TestManagedStructuralActualANYStoreLifecycleAndLegacyFence(t *testing.T) {
	f, created := managedStructuralStorePlain(t)
	body := []byte{0, 1, 2, 0xff, 0x80, 0x00, 0x21, 0x0a}
	upload, asset := managedStructuralStoreAsset(t, f, body)
	ordinary, err := editor.Get(f.ctx, f.sp, f.objectID, editor.Dataset, f.blockID)
	require.NoError(t, err)
	f.epochInput = managedStructuralStoreSeed(t, f, "managed-native-lifecycle")
	// A seed already commits a mode boundary. Existing rows are intentionally
	// unchanged and therefore can no longer serve as generic write authority.
	for _, value := range []string{f.originalText, "must not append against an old projection"} {
		_, seq, err := editor.ListWithSeq(f.ctx, f.sp, f.objectID, editor.Dataset)
		require.NoError(t, err)
		text, err := json.Marshal(value)
		require.NoError(t, err)
		_, err = editor.Patch(f.ctx, f.sp, f.objectID, editor.Dataset, f.blockID,
			editor.PatchInput{Set: map[string]json.RawMessage{"text": text}, IfUnchangedSince: &seq})
		require.ErrorContains(t, err, "structural editor mode required")
	}
	assets := f.sp.(space.ManagedDocumentAssets)
	recovered, err := assets.AttachManagedAsset(f.ctx, f.objectID, upload, body, nil)
	require.NoError(t, err, "exact immutable asset reconciliation precedes the NEW-write mode fence")
	require.Equal(t, asset, recovered)
	newUpload := upload
	newUpload.MutationID = uuid.NewString()
	_, seq, err := editor.ListWithSeq(f.ctx, f.sp, f.objectID, editor.Dataset)
	require.NoError(t, err)
	_, err = assets.AttachManagedAsset(f.ctx, f.objectID, newUpload, body, &seq)
	require.ErrorContains(t, err, "structural editor mode required")
	readRef, readBody, err := assets.ReadManagedAsset(f.ctx, f.objectID, asset.FileID)
	require.NoError(t, err)
	require.Equal(t, asset, readRef)
	require.Equal(t, body, readBody)

	reserved, err := f.api.PrepareStructuralEditorEpoch(f.ctx, f.epochInput)
	require.NoError(t, err)
	f.epoch, err = f.api.CommitStructuralEditorEpoch(f.ctx, f.epochInput)
	require.NoError(t, err)
	require.Equal(t, reserved.ChangeID, f.epoch.ChangeID)
	require.False(t, f.epoch.ProjectionQualified)
	first := f.read()
	require.Len(t, first.Blocks, 1)
	require.Equal(t, f.blockID, first.Blocks[0].ID)
	structuralKeyboardUnknownFields(t, first)

	draft := f.originalText + " tail"
	request := structuralKeyboardRequestFor(t, f, first, f.blockID, "return", draft,
		len(utf16.Encode([]rune(f.originalText))), 0, "managed-native-return")
	proposal, err := editor.CaptureStructuralKeyboard(f.ctx, f.api, request)
	require.NoError(t, err)
	input := structuralStoreCloneInput(t, proposal.Input)
	prepared, err := f.api.PrepareStructuralEditorGroup(f.ctx, input)
	require.NoError(t, err)
	require.False(t, prepared.NativeRecordObserved)
	f.close()
	f.open()
	status, err := f.api.StructuralEditorGroupStatus(f.ctx, input)
	require.NoError(t, err)
	require.Equal(t, prepared, status, "original native journal retains the first signed envelope after close")
	stored, err := f.api.CommitStructuralEditorGroup(f.ctx, input)
	require.NoError(t, err)
	require.True(t, stored.NativeRecordObserved)
	require.Equal(t, prepared.ChangeID, stored.ChangeID)
	split := f.read()
	require.Len(t, split.Blocks, 2)
	require.Equal(t, f.blockID, split.Blocks[0].ID)
	require.Equal(t, " tail", split.Blocks[1].RawText)
	require.Contains(t, stored.NativeRecordIDs, split.Blocks[1].ID)
	structuralKeyboardUnknownFields(t, split)

	stale := structuralStoreCloneInput(t, input)
	stale.Binding.OperationID = structuralStoreDigest("managed-stale-source")
	_, err = f.api.PrepareStructuralEditorGroup(f.ctx, stale)
	require.Error(t, err)
	require.Equal(t, split.NativeFrontier, f.read().NativeFrontier)
	// The engine, not this test, reconstructs the exact original receipt inverse.
	undo := structuralStoreCaptureInverse(t, f, stored.ChangeID, "managed-return-undo", space.StructuralEditorUndo)
	undone := f.commit(undo.Input)
	one := f.read()
	require.Len(t, one.Blocks, 1)
	require.Equal(t, f.blockID, one.Blocks[0].ID)
	require.Equal(t, f.originalText, one.Blocks[0].RawText)
	redo := structuralStoreCaptureInverse(t, f, undone.ChangeID, "managed-return-redo", space.StructuralEditorRedo)
	f.commit(redo.Input)
	reborn := f.read()
	require.Len(t, reborn.Blocks, 2)
	require.NotEqual(t, split.Blocks[1].ID, reborn.Blocks[1].ID, "original redo allocates fresh signed physical lineage")
	join := structuralKeyboardRequestFor(t, f, reborn, reborn.Blocks[1].ID, "backspace", " tail!", 0, 0, "managed-native-join")
	previous := reborn.Blocks[0]
	join.PreviousID, join.PreviousStateWriter = previous.ID, previous.StateWriter
	join.PreviousContentSHA256, join.PreviousRawText, join.PreviousDraftText = previous.ContentSHA256, previous.RawText, previous.RawText
	merge, err := editor.CaptureStructuralKeyboard(f.ctx, f.api, join)
	require.NoError(t, err)
	joined := f.commit(merge.Input)
	final := f.read()
	require.Len(t, final.Blocks, 1)
	require.Equal(t, f.blockID, final.Blocks[0].ID)
	require.Equal(t, draft+"!", final.Blocks[0].RawText)
	structuralKeyboardUnknownFields(t, final)
	f.close()
	f.open()
	cold := f.read()
	require.Equal(t, final.ProjectionSHA256, cold.ProjectionSHA256)
	require.Equal(t, final.NativeFrontier, cold.NativeFrontier)
	receipt, err := f.api.StructuralEditorGroupStatus(f.ctx, merge.Input)
	require.NoError(t, err)
	require.Equal(t, joined.ChangeID, receipt.ChangeID)
	require.Equal(t, joined.RawSHA256, receipt.RawSHA256)
	identity, err := space.ReadManagedDocumentIdentity(f.ctx, f.sp, f.objectID)
	require.NoError(t, err)
	require.Equal(t, created.LogicalID, identity.LogicalID)
	require.Equal(t, created.ObjectID, identity.ObjectID)
	legacy, err := editor.Get(f.ctx, f.sp, f.objectID, editor.Dataset, f.blockID)
	require.NoError(t, err)
	require.Equal(t, ordinary, legacy, "structural projection never fabricates legacy _ver or rewrites old rows")
	assets = f.sp.(space.ManagedDocumentAssets)
	_, readBody, err = assets.ReadManagedAsset(f.ctx, f.objectID, asset.FileID)
	require.NoError(t, err)
	require.Equal(t, body, readBody)
}

func TestManagedStructuralModePreservesOrdinaryLargeAssetsOutsideCaptureBudget(t *testing.T) {
	f, _ := managedStructuralStorePlain(t)
	body := make([]byte, space.ManagedAssetMaximumBytes)
	_, err := rand.Read(body)
	require.NoError(t, err)
	_, first := managedStructuralStoreAsset(t, f, body)
	_, second := managedStructuralStoreAsset(t, f, body)
	require.NotEqual(t, first.FileID, second.FileID)
	// The same original full structural capture still refuses this graph.
	// The header-only generic-mode fence must NOT inherit that smaller budget.
	_, err = f.activation.CaptureStructuralActivation(f.ctx, space.StructuralActivationCapture{
		Contract: space.StructuralActivationRecordServiceContract, ObjectID: f.objectID,
		OperationID: structuralStoreDigest("managed-oversized-structural-capture")})
	require.Error(t, err)
	_, seq, err := editor.ListWithSeq(f.ctx, f.sp, f.objectID, editor.Dataset)
	require.NoError(t, err)
	text, err := json.Marshal("ordinary managed edit after two real 4 MiB assets")
	require.NoError(t, err)
	patched, err := editor.Patch(f.ctx, f.sp, f.objectID, editor.Dataset, f.blockID,
		editor.PatchInput{Set: map[string]json.RawMessage{"text": text}, IfUnchangedSince: &seq})
	require.NoError(t, err)
	require.Empty(t, patched.Rejections)
	assets := f.sp.(space.ManagedDocumentAssets)
	for _, ref := range []space.ManagedAssetReference{first, second} {
		actual, data, readErr := assets.ReadManagedAsset(f.ctx, f.objectID, ref.FileID)
		require.NoError(t, readErr)
		require.Equal(t, ref, actual)
		require.True(t, bytes.Equal(body, data))
	}
}
