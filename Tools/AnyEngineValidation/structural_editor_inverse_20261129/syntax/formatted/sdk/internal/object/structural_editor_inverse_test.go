package object

import (
	"bytes"
	"context"
	"encoding/json"
	"reflect"
	"testing"

	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/stretchr/testify/require"
)

// These controls use real signed native history and disposable projection/
// journal DBs. The inherited Object fixture's editor handler is explicitly
// synthetic; separate migrationnative controls cover actual ANY/SDK Stores.
// No new source authority, old selected method or runtime result is assumed.
func editorInverseCommittedFixture(t *testing.T, label string) (
	*activationNativeFixture, StructuralEditorGroupRequest, *StructuralEditorGroupReceipt, *StructuralEditorProjectionRead) {
	t.Helper()
	f, request, _ := editorPreparedGroupFixture(t, label)
	before := editorEpochNativeRead(t, f, request.EpochCID)
	prepared := editorPreparedGroupPrepare(t, f, request)
	stored, err := f.obj.CommitStructuralEditorGroup(f.ctx, f.journal, request)
	require.NoError(t, err)
	require.NotNil(t, stored)
	require.Equal(t, prepared.ChangeID, stored.ChangeID)
	require.Equal(t, prepared.RawSHA256, stored.RawSHA256)
	require.True(t, stored.NativeRecordObserved)
	require.False(t, stored.ProjectionQualified)
	_ = editorEpochNativeRead(t, f, request.EpochCID)
	return f, request, stored, before
}

func TestStructuralEditorInverseSourceOwnsExactReceiptWithoutLocalWriter(t *testing.T) {
	f, request, stored, before := editorInverseCommittedFixture(t, "inverse-owned-historical")
	appends := f.storage.appends
	heads := append([]string(nil), f.obj.Tree().Heads()...)
	position := editorPreparedGroupPosition(t, f)
	ordinary := editorEpochNativeRows(t, f)
	got, err := f.obj.CaptureStructuralEditorInverseSource(f.ctx, request.EpochCID, stored.ChangeID,
		structural.Undo, request.HistoryLimits, request.SeedLimits, request.Limits)
	require.NoError(t, err)
	require.Equal(t, StructuralEditorInverseSourceContract, got.Contract)
	require.Equal(t, stored.ChangeID, got.TargetChangeID)
	require.Equal(t, structural.Undo, got.Kind)
	require.Equal(t, request.EpochCID, got.Group.Epoch)
	require.Equal(t, stored.ChangeID, got.Group.InverseOf)
	require.True(t, got.RetainedAppliedReceiptVerified)
	require.False(t, got.CandidateSemanticsCheckedAtCapture)
	require.False(t, got.CurrentWriterLeaseGranted)
	require.True(t, got.Read.CurrentSignedFrontierVerified)
	require.True(t, got.Read.WholeGroupSemanticsVerified)
	require.True(t, got.Read.AtomicallyPublished)
	require.False(t, got.Read.CurrentWriterLeaseGranted)
	require.Len(t, got.Group.Writes, 1)
	require.Equal(t, f.seedRecordID, got.Group.Writes[0].ID)
	require.Equal(t, structuralMaterializeField(t, "text"), got.Group.Writes[0].Field)
	require.True(t, bytes.Equal(structuralMaterializeString(t, before.Blocks[0].RawText),
		got.Group.Writes[0].Value), "the receipt restores the exact pre-capture text bytes")
	require.Len(t, got.Group.Guards, 1)
	require.True(t, got.Group.Guards[0].Whole)
	require.Len(t, got.Group.Moves, 1)
	require.Equal(t, stored.ChangeID, got.Group.Moves[0].BeforeWriter)
	require.Equal(t, []string{f.seedRecordID}, got.Group.Moves[0].Before)
	require.Empty(t, got.Group.Moves[0].After)
	require.Empty(t, got.Group.Births)
	require.Empty(t, got.Group.Consumes)
	original, err := json.Marshal(got.Group)
	require.NoError(t, err)
	originalRead := got.Read
	// Result mutation must not alter the next receipt reconstruction.
	got.Group.Writes[0].Value[0] ^= 0xff
	for i := range got.Group.Guards[0].Fields {
		got.Group.Guards[0].Fields[i].Writer = "caller-mutated-writer"
		if len(got.Group.Guards[0].Fields[i].Value) > 0 {
			got.Group.Guards[0].Fields[i].Value[0] ^= 0xff
		}
	}
	got.Group.Moves[0].Before[0] = "caller-mutated-target"
	got.Read.NativeFrontier[0] = "caller-mutated-frontier"
	got.Read.Blocks[0].CanonicalContent[0] ^= 0xff
	again, err := f.obj.CaptureStructuralEditorInverseSource(f.ctx, request.EpochCID, stored.ChangeID,
		structural.Undo, request.HistoryLimits, request.SeedLimits, request.Limits)
	require.NoError(t, err)
	againBytes, err := json.Marshal(again.Group)
	require.NoError(t, err)
	require.True(t, bytes.Equal(original, againBytes), "all returned inverse cells and target arrays are owned")
	require.Equal(t, heads, again.Read.NativeFrontier)
	require.Equal(t, originalRead.ProjectionSHA256, again.Read.ProjectionSHA256)
	require.Equal(t, appends, f.storage.appends)
	require.Equal(t, position, editorPreparedGroupPosition(t, f))
	require.Equal(t, ordinary, editorEpochNativeRows(t, f))

	cold, err := activationReplayCold(t, f, true)
	require.NoError(t, err)
	require.Nil(t, cold.obj.signKey)
	require.Zero(t, cold.writeChecks)
	reader, err := cold.obj.CaptureStructuralEditorInverseSource(f.ctx, request.EpochCID, stored.ChangeID,
		structural.Undo, request.HistoryLimits, request.SeedLimits, request.Limits)
	require.NoError(t, err)
	readerBytes, err := json.Marshal(reader.Group)
	require.NoError(t, err)
	require.True(t, bytes.Equal(original, readerBytes),
		"historical signed receipts reconstruct without the author's local journal or signing key")
	require.True(t, reflect.DeepEqual(again.Read.Blocks, reader.Read.Blocks))
	require.True(t, reflect.DeepEqual(again.Read.Bindings, reader.Read.Bindings))
	require.Equal(t, heads, reader.Read.NativeFrontier)
	require.Zero(t, cold.writeChecks)
	require.Equal(t, appends, f.storage.appends)
}

func TestStructuralEditorInverseSourceRejectsUnsupportedReceiptsWithoutEffects(t *testing.T) {
	f, request, stored, _ := editorInverseCommittedFixture(t, "inverse-read-refusals")
	before := editorEpochNativeRead(t, f, request.EpochCID)
	appends := f.storage.appends
	heads := append([]string(nil), f.obj.Tree().Heads()...)
	position := editorPreparedGroupPosition(t, f)
	ordinary := editorEpochNativeRows(t, f)
	for _, mode := range []string{"missing-receipt", "epoch-is-not-group", "wrong-kind", "redo-of-structural", "cancelled"} {
		t.Run(mode, func(t *testing.T) {
			target, kind, ctx := stored.ChangeID, structural.Undo, f.ctx
			expected := ErrStructuralEditorInverseSource
			switch mode {
			case "missing-receipt":
				target = "missing-native-receipt"
			case "epoch-is-not-group":
				target = request.EpochCID
			case "wrong-kind":
				kind = structural.Edit
			case "redo-of-structural":
				kind = structural.Redo
			case "cancelled":
				cancelled, cancel := context.WithCancel(ctx)
				cancel()
				ctx = cancelled
				expected = context.Canceled
			}
			value, err := f.obj.CaptureStructuralEditorInverseSource(ctx, request.EpochCID, target, kind,
				request.HistoryLimits, request.SeedLimits, request.Limits)
			require.ErrorIs(t, err, expected)
			require.Nil(t, value)
			if mode == "missing-receipt" || mode == "epoch-is-not-group" || mode == "redo-of-structural" {
				require.ErrorIs(t, err, structural.ErrUnsupportedInverse)
			}
			require.Equal(t, appends, f.storage.appends)
			require.Equal(t, heads, f.obj.Tree().Heads())
			require.Equal(t, position, editorPreparedGroupPosition(t, f))
			require.Equal(t, ordinary, editorEpochNativeRows(t, f))
			after := editorEpochNativeRead(t, f, request.EpochCID)
			require.Equal(t, before.ProjectionSHA256, after.ProjectionSHA256)
			require.Equal(t, before.Blocks, after.Blocks)
			require.Equal(t, before.Bindings, after.Bindings)
		})
	}
}
