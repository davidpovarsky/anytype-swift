package migrationnative

import (
	"context"
	"encoding/json"
	"testing"
	"time"
	"unicode/utf16"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/editor"
	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
)

// This fixture creates the document through the ORIGINAL public source import
// service in the real native application. The original SourceKey and native
// derived logical/object/projection identities are retained; no creation-v2
// identity is substituted and no second engine or journal is introduced.
func sourceStructuralActualStore(t *testing.T) (*structuralEditorStoreFixture, space.ManagedSourceInput, space.ManagedSourceResult) {
	t.Helper()
	ctx, cancel := context.WithTimeout(context.Background(), 4*time.Minute)
	f := &structuralEditorStoreFixture{t: t, ctx: ctx, cfg: nativeConfig(t.TempDir(), localNetwork(t)),
		seeds: newSeeds(t), originalText: "מקור 🌱 e\u0301 שָׁלוֹם"}
	t.Cleanup(func() {
		if f.sdk != nil {
			_ = f.sdk.Close()
		}
		cancel()
	})
	f.open()
	input := space.ManagedSourceInput{Source: space.ManagedSourceKey{ProviderID: "synthetic-original-source",
		WorkspaceID: "מרחב/é/e\u0301", SourceNamespace: "synthetic-native-store", SourceID: uuid.NewString()},
		OperationID: "opaque-original-operation/" + uuid.NewString(),
		PayloadHash: structuralStoreDigest("synthetic original full payload"),
		SourceHash:  structuralStoreDigest("synthetic original source bytes"),
		Title:       "מקור משותף", Paragraph: f.originalText}
	created, err := space.CommitManagedSource(ctx, f.sp, input)
	require.NoError(t, err)
	require.Equal(t, "signedLocalCommit", created.Acknowledgement)
	require.Equal(t, input.Source, created.Identity.Scope.Key)
	require.Equal(t, "ready", created.CurrentState)
	require.NotNil(t, created.CurrentReference)
	f.objectID, f.blockID = created.Reference.ObjectID, created.Reference.ProjectionID
	require.NotEmpty(t, f.objectID)
	require.NotEmpty(t, f.blockID)
	_, sequence, err := editor.ListWithSeq(ctx, f.sp, f.objectID, editor.Dataset)
	require.NoError(t, err)
	style, err := json.Marshal(map[string]any{"fixture": map[string]any{"retain": true, "unicode": "é e\u0301"}})
	require.NoError(t, err)
	patched, err := editor.Patch(ctx, f.sp, f.objectID, editor.Dataset, f.blockID,
		editor.PatchInput{Set: map[string]json.RawMessage{"style": style}, IfUnchangedSince: &sequence})
	require.NoError(t, err)
	require.Empty(t, patched.Rejections)
	return f, input, created
}

func TestManagedSourceStructuralActualANYStoreLifecycleAndReopen(t *testing.T) {
	f, originalInput, created := sourceStructuralActualStore(t)
	assetBytes := []byte{0, 1, 2, 0xff, 0x80, 0, 0x21, 0x0a}
	upload, asset := managedStructuralStoreAsset(t, f, assetBytes)
	legacy, err := editor.Get(f.ctx, f.sp, f.objectID, editor.Dataset, f.blockID)
	require.NoError(t, err)
	f.epochInput = managedStructuralStoreSeed(t, f, "source-native-lifecycle")

	identity, err := space.InspectManagedSource(f.ctx, f.sp, f.objectID)
	require.NoError(t, err)
	require.Equal(t, created.Identity, identity.Identity)
	require.Equal(t, originalInput.Source, identity.Identity.Scope.Key)
	require.Equal(t, "unavailable", identity.CurrentState)
	require.Nil(t, identity.CurrentReference, "legacy source rows are not an active structural revision")
	for _, text := range []string{f.originalText, "must never edit the stale legacy row"} {
		_, sequence, err := editor.ListWithSeq(f.ctx, f.sp, f.objectID, editor.Dataset)
		require.NoError(t, err)
		body, err := json.Marshal(text)
		require.NoError(t, err)
		_, err = editor.Patch(f.ctx, f.sp, f.objectID, editor.Dataset, f.blockID,
			editor.PatchInput{Set: map[string]json.RawMessage{"text": body}, IfUnchangedSince: &sequence})
		require.Error(t, err)
	}
	assets := f.sp.(space.ManagedDocumentAssets)
	replay, err := assets.AttachManagedAsset(f.ctx, f.objectID, upload, assetBytes, nil)
	require.NoError(t, err, "exact prior immutable attachment remains recoverable")
	require.Equal(t, asset, replay)
	newUpload := upload
	newUpload.MutationID = uuid.NewString()
	_, sequence, err := editor.ListWithSeq(f.ctx, f.sp, f.objectID, editor.Dataset)
	require.NoError(t, err)
	_, err = assets.AttachManagedAsset(f.ctx, f.objectID, newUpload, assetBytes, &sequence)
	require.Error(t, err, "a new generic attachment cannot bypass the structural history boundary")

	reserved, err := f.api.PrepareStructuralEditorEpoch(f.ctx, f.epochInput)
	require.NoError(t, err)
	f.epoch, err = f.api.CommitStructuralEditorEpoch(f.ctx, f.epochInput)
	require.NoError(t, err)
	require.Equal(t, reserved.ChangeID, f.epoch.ChangeID)
	require.True(t, f.epoch.NativeRecordObserved)
	require.False(t, f.epoch.ProjectionQualified, "this test cannot open a renderer distribution gate")
	initial := f.read()
	require.Len(t, initial.Blocks, 1)
	require.Equal(t, created.Reference.ProjectionID, initial.Blocks[0].ID)
	structuralKeyboardUnknownFields(t, initial)

	request := structuralKeyboardRequestFor(t, f, initial, f.blockID, "return", f.originalText+" tail",
		len(utf16.Encode([]rune(f.originalText))), 0, "source-native-return")
	proposal, err := editor.CaptureStructuralKeyboard(f.ctx, f.api, request)
	require.NoError(t, err)
	operation := structuralStoreCloneInput(t, proposal.Input)
	prepared, err := f.api.PrepareStructuralEditorGroup(f.ctx, operation)
	require.NoError(t, err)
	require.False(t, prepared.NativeRecordObserved)
	f.close()
	f.open()
	status, err := f.api.StructuralEditorGroupStatus(f.ctx, operation)
	require.NoError(t, err)
	require.Equal(t, prepared, status, "the original native journal owns the first exact envelope across reopen")
	stored, err := f.api.CommitStructuralEditorGroup(f.ctx, operation)
	require.NoError(t, err)
	require.True(t, stored.NativeRecordObserved)
	require.Equal(t, prepared.ChangeID, stored.ChangeID)
	require.Equal(t, prepared.RawSHA256, stored.RawSHA256)
	split := f.read()
	require.Len(t, split.Blocks, 2)
	require.Equal(t, f.blockID, split.Blocks[0].ID)
	require.Equal(t, " tail", split.Blocks[1].RawText)
	require.Contains(t, stored.NativeRecordIDs, split.Blocks[1].ID)
	structuralKeyboardUnknownFields(t, split)

	// Historical source proof is still the ORIGINAL import, not a structural
	// ACK or a synthesized current source revision from unchanged legacy rows.
	historical, err := space.RecoverManagedSource(f.ctx, f.sp, originalInput)
	require.NoError(t, err)
	require.Equal(t, created.ChangeID, historical.ChangeID)
	require.Equal(t, created.Fingerprint, historical.Fingerprint)
	require.Equal(t, "signedLocalCommit", historical.Acknowledgement)
	require.Equal(t, originalInput.Source, historical.Identity.Scope.Key)
	require.Equal(t, "unavailable", historical.CurrentState)
	require.Nil(t, historical.CurrentReference)
	assets = f.sp.(space.ManagedDocumentAssets)
	readAsset, readBytes, err := assets.ReadManagedAsset(f.ctx, f.objectID, asset.FileID)
	require.NoError(t, err)
	require.Equal(t, asset, readAsset)
	require.Equal(t, assetBytes, readBytes)

	before := append([]string(nil), split.NativeFrontier...)
	f.close()
	f.open()
	resumed := f.read()
	require.Equal(t, before, resumed.NativeFrontier)
	require.Equal(t, split.ProjectionSHA256, resumed.ProjectionSHA256)
	receipt, err := f.api.StructuralEditorGroupStatus(f.ctx, operation)
	require.NoError(t, err)
	require.True(t, receipt.NativeRecordObserved)
	require.Equal(t, stored.ChangeID, receipt.ChangeID)
	require.Equal(t, stored.RawSHA256, receipt.RawSHA256)
	afterLegacy, err := editor.Get(f.ctx, f.sp, f.objectID, editor.Dataset, f.blockID)
	require.NoError(t, err)
	require.Equal(t, legacy, afterLegacy, "structural content is never mirrored into legacy rows or their CAS")
	finalIdentity, err := space.InspectManagedSource(f.ctx, f.sp, f.objectID)
	require.NoError(t, err)
	require.Equal(t, created.Identity, finalIdentity.Identity)
	require.Equal(t, "unavailable", finalIdentity.CurrentState)
	require.Nil(t, finalIdentity.CurrentReference)
}
