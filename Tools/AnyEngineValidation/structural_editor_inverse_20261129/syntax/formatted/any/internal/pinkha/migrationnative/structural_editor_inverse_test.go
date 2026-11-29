package migrationnative

import (
	"bytes"
	"encoding/json"
	"errors"
	"testing"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/editor"
	"github.com/stretchr/testify/require"
)

// New methods only. The retained actual SDK/ANY Store fixture is reused as
// construction, not as a selected old cohort. No test supplies an inverse
// receipt, checkpoint, authority token or hand-built inverse Group. The engine
// reconstructs that Group from actual signed history on every source read.
func structuralStoreInverseAPI(t *testing.T, f *structuralEditorStoreFixture) space.StructuralEditorInverseService {
	t.Helper()
	api, ok := f.sp.Objects().(space.StructuralEditorInverseService)
	require.True(t, ok, "the exact candidate inverse extension must exist; no fallback or skip")
	return api
}

func structuralStoreReadInverse(t *testing.T, f *structuralEditorStoreFixture, target string,
	kind space.StructuralEditorInverseKind) *space.StructuralEditorInverseSource {
	t.Helper()
	value, err := structuralStoreInverseAPI(t, f).ReadStructuralEditorInverse(f.ctx, space.StructuralEditorInverseRequest{
		Contract: space.StructuralEditorServiceContract, ObjectID: f.objectID, EpochCID: f.epoch.ChangeID,
		TargetChangeID: target, Kind: kind,
	})
	require.NoError(t, err)
	require.NotNil(t, value)
	require.Equal(t, space.StructuralEditorServiceContract, value.Contract)
	require.Equal(t, target, value.TargetChangeID)
	require.Equal(t, kind, value.Kind)
	require.Equal(t, f.epoch.ChangeID, value.Group.Epoch)
	require.Equal(t, target, value.Group.InverseOf)
	require.Equal(t, kind, value.Group.Kind)
	require.True(t, value.RetainedAppliedReceiptVerified)
	require.False(t, value.CandidateSemanticsCheckedAtCapture)
	require.False(t, value.CurrentWriterLeaseGranted)
	require.True(t, value.Read.CurrentSignedFrontierVerified)
	require.True(t, value.Read.WholeGroupSemanticsVerified)
	require.True(t, value.Read.AtomicallyPublished)
	require.True(t, value.Read.Provisional)
	require.False(t, value.Read.CurrentWriterLeaseGranted)
	return value
}

func structuralStoreCaptureInverse(t *testing.T, f *structuralEditorStoreFixture, target, operation string,
	kind space.StructuralEditorInverseKind) *space.StructuralEditorInversePreparationSource {
	t.Helper()
	value, err := structuralStoreInverseAPI(t, f).CaptureStructuralEditorInversePreparation(f.ctx,
		space.StructuralEditorInversePreparationCapture{
			Contract: space.StructuralEditorServiceContract, ObjectID: f.objectID, EpochCID: f.epoch.ChangeID,
			TargetChangeID: target, OperationID: structuralStoreDigest(operation), Kind: kind,
		})
	require.NoError(t, err)
	require.NotNil(t, value)
	require.Equal(t, space.StructuralEditorServiceContract, value.Contract)
	require.Equal(t, target, value.TargetChangeID)
	require.Equal(t, kind, value.Kind)
	require.True(t, value.RetainedAppliedReceiptVerified)
	require.False(t, value.CandidateSemanticsCheckedAtCapture)
	require.True(t, value.CurrentStoreWriterCheckedAtCapture)
	require.False(t, value.CurrentWriterLeaseGranted)
	require.Equal(t, space.StructuralEditorServiceContract, value.Input.Contract)
	require.Equal(t, f.epochInput.Binding.StoreID, value.Input.Binding.StoreID)
	require.Equal(t, f.epochInput.Binding.AccountID, value.Input.Binding.AccountID)
	require.Equal(t, f.spaceID, value.Input.Binding.SpaceID)
	require.Equal(t, f.objectID, value.Input.Binding.ObjectID)
	require.Equal(t, structuralStoreDigest(operation), value.Input.Binding.OperationID)
	require.Equal(t, value.Read.EpochCID, value.Input.EpochCID)
	require.Equal(t, value.Read.SeedActivationCID, value.Input.SeedActivationCID)
	require.Equal(t, value.Read.SeedSHA256, value.Input.ExpectedSeedSHA256)
	require.Equal(t, value.Read.ProjectionSHA256, value.Input.ExpectedProjectionSHA256)
	require.Equal(t, value.Read.NativeFrontier, value.Input.ExpectedNativeParents)
	require.Equal(t, target, value.Input.Group.InverseOf)
	require.Equal(t, kind, value.Input.Group.Kind)
	return value
}

func structuralStoreInverseNoReservation(t *testing.T, f *structuralEditorStoreFixture,
	input space.StructuralEditorGroupInput) {
	t.Helper()
	got, err := f.api.StructuralEditorGroupStatus(f.ctx, input)
	require.Nil(t, got)
	require.EqualError(t, err, "migration intent: preparation not found",
		"collision or unrelated failures must not count as an absent reservation")
}

func TestStructuralEditorInverseServiceBuildsDurableUndoRedoAcrossColdStore(t *testing.T) {
	f := newStructuralEditorStoreFixture(t, "engine-inverse-cold-store")
	ordinary, err := editor.Get(f.ctx, f.sp, f.objectID, editor.Dataset, f.blockID)
	require.NoError(t, err)
	first := f.commit(f.captureInput("engine-inverse-initial-capture"))
	marked := f.read()
	structuralStoreCaptureView(t, f, marked, first.ChangeID)
	inverse := structuralStoreReadInverse(t, f, first.ChangeID, space.StructuralEditorUndo)
	require.Len(t, inverse.Group.Writes, 1)
	require.True(t, bytes.Equal(structuralStoreString(f.originalText), inverse.Group.Writes[0].Value))
	require.Len(t, inverse.Group.Moves, 1)
	require.Equal(t, first.ChangeID, inverse.Group.Moves[0].BeforeWriter)
	require.Empty(t, inverse.Group.Moves[0].After)
	exactGroup, err := json.Marshal(inverse.Group)
	require.NoError(t, err)
	inverse.Group.Writes[0].Value[0] ^= 0xff
	inverse.Group.Guards[0].Fields[0].Writer = "public-caller-mutated-writer"
	inverse.Group.Moves[0].Before[0] = "public-caller-mutated-target"
	inverse.Read.NativeFrontier[0] = "public-caller-mutated-head"
	inverse.Read.Blocks[0].CanonicalContent[0] ^= 0xff
	again := structuralStoreReadInverse(t, f, first.ChangeID, space.StructuralEditorUndo)
	againGroup, err := json.Marshal(again.Group)
	require.NoError(t, err)
	require.True(t, bytes.Equal(exactGroup, againGroup), "the public inverse owns its complete mutable DATA")
	require.Equal(t, marked.NativeFrontier, again.Read.NativeFrontier)

	capture := structuralStoreCaptureInverse(t, f, first.ChangeID, "engine-built-undo", space.StructuralEditorUndo)
	undoInput := structuralStoreCloneInput(t, capture.Input)
	capture.Read.NativeFrontier[0] = "caller-mutated-source-head"
	require.Equal(t, undoInput.ExpectedNativeParents, capture.Input.ExpectedNativeParents,
		"read observation and ready write input have independent frontier arrays")
	require.Equal(t, marked.NativeFrontier, f.read().NativeFrontier)
	structuralStoreInverseNoReservation(t, f, undoInput)
	prepared, err := f.api.PrepareStructuralEditorGroup(f.ctx, undoInput)
	require.NoError(t, err)
	structuralStoreRecordReceipt(t, prepared, undoInput)
	require.Equal(t, "prepared", prepared.State)
	require.False(t, prepared.NativeRecordObserved)
	require.True(t, prepared.CandidateSemanticsCheckedAtAdmission)
	require.Equal(t, marked.NativeFrontier, f.read().NativeFrontier)

	// Only an orderly successful reply is discarded here. The actual DB is
	// closed/reopened; this does not claim crash or network-ACK injection.
	f.close()
	f.open()
	status, err := f.api.StructuralEditorGroupStatus(f.ctx, undoInput)
	require.NoError(t, err)
	require.Equal(t, prepared, status, "cold status retains the complete first prepared inverse receipt")
	recaptured := structuralStoreCaptureInverse(t, f, first.ChangeID, "engine-built-undo", space.StructuralEditorUndo)
	a, err := json.Marshal(undoInput)
	require.NoError(t, err)
	b, err := json.Marshal(recaptured.Input)
	require.NoError(t, err)
	require.True(t, bytes.Equal(a, b), "unchanged signed frontier and Store generation reconstruct the same intent")
	retry, err := f.api.PrepareStructuralEditorGroup(f.ctx, undoInput)
	require.NoError(t, err)
	require.Equal(t, prepared, retry, "stable operation reuses the first durable signed envelope")
	undone, err := f.api.CommitStructuralEditorGroup(f.ctx, undoInput)
	require.NoError(t, err)
	structuralStoreRecordReceipt(t, undone, undoInput)
	require.Equal(t, prepared.ChangeID, undone.ChangeID)
	require.Equal(t, prepared.RawSHA256, undone.RawSHA256)
	require.Equal(t, "stored-awaiting-current-read", undone.State)
	require.True(t, undone.NativeRecordObserved)
	unmarked := f.read()
	require.Len(t, unmarked.Blocks, 1)
	require.True(t, bytes.Equal([]byte(f.originalText), []byte(unmarked.Blocks[0].RawText)))
	require.Equal(t, f.originalText, unmarked.Blocks[0].DisplayText)
	require.Empty(t, unmarked.Blocks[0].Marks)
	require.Len(t, unmarked.Bindings, 1)
	require.Equal(t, f.marker, unmarked.Bindings[0].Marker)
	require.Equal(t, undone.ChangeID, unmarked.Bindings[0].Writer)
	require.Empty(t, unmarked.Bindings[0].Targets)
	require.Contains(t, unmarked.RetiredMarkers, f.marker)
	require.Empty(t, unmarked.UnavailableMarkers)
	reconciled, err := f.api.CommitStructuralEditorGroup(f.ctx, undoInput)
	require.NoError(t, err)
	require.Equal(t, prepared.ChangeID, reconciled.ChangeID)
	require.Equal(t, prepared.RawSHA256, reconciled.RawSHA256)
	require.False(t, reconciled.CandidateSemanticsCheckedAtAdmission)
	require.Equal(t, unmarked.NativeFrontier, f.read().NativeFrontier)

	f.close()
	f.open()
	require.Equal(t, unmarked.ProjectionSHA256, f.read().ProjectionSHA256)
	redoSource := structuralStoreReadInverse(t, f, undone.ChangeID, space.StructuralEditorRedo)
	require.Equal(t, undone.ChangeID, redoSource.Group.Moves[0].BeforeWriter)
	require.Empty(t, redoSource.Group.Moves[0].Before)
	require.Len(t, redoSource.Group.Moves[0].After, 1)
	require.Equal(t, f.blockID, redoSource.Group.Moves[0].After[0].ID)
	redoCapture := structuralStoreCaptureInverse(t, f, undone.ChangeID, "engine-built-redo", space.StructuralEditorRedo)
	redone := f.commit(redoCapture.Input)
	active := f.read()
	structuralStoreCaptureView(t, f, active, redone.ChangeID)
	require.Equal(t, marked.Blocks, active.Blocks)
	require.Equal(t, marked.Lineage, active.Lineage)
	content, err := (&anyenc.Parser{}).Parse(active.Blocks[0].CanonicalContent)
	require.NoError(t, err)
	require.True(t, content.GetBool("style", "fixture", "retain"))
	require.Equal(t, "é e\u0301", content.GetString("style", "fixture", "unicode"))
	unchanged, err := editor.Get(f.ctx, f.sp, f.objectID, editor.Dataset, f.blockID)
	require.NoError(t, err)
	require.Equal(t, ordinary, unchanged, "inverse groups never rewrite the ordinary native source rows")

	// An already-used operation cannot be rebound to a different inverse.
	// Keep the original full input for uncertain-reply reconciliation.
	collision := structuralStoreCloneInput(t, undoInput)
	collision.Group.InverseOf = redone.ChangeID
	refused, err := f.api.PrepareStructuralEditorGroup(f.ctx, collision)
	require.Error(t, err)
	require.Nil(t, refused)
	require.EqualError(t, err, "structural editor group: immutable operation differs")
	retained, err := f.api.StructuralEditorGroupStatus(f.ctx, undoInput)
	require.NoError(t, err)
	require.Equal(t, prepared.ChangeID, retained.ChangeID)
	require.Equal(t, prepared.RawSHA256, retained.RawSHA256)
	require.Equal(t, prepared.PayloadSHA256, retained.PayloadSHA256)
	require.True(t, retained.NativeRecordObserved)
	require.Equal(t, active.NativeFrontier, f.read().NativeFrontier)

	// Even a fresh operation ID cannot invert an already-consumed receipt
	// for a second time. Historical derivation grants no new admission.
	duplicate := structuralStoreCaptureInverse(t, f, first.ChangeID, "engine-built-undo-again", space.StructuralEditorUndo)
	value, err := f.api.PrepareStructuralEditorGroup(f.ctx, duplicate.Input)
	require.ErrorIs(t, err, space.ErrStructuralEditorRejected)
	require.Nil(t, value)
	var duplicateConflict *space.StructuralEditorConflict
	require.True(t, errors.As(err, &duplicateConflict))
	require.Equal(t, "inverse-does-not-match-receipt", duplicateConflict.Code)
	structuralStoreInverseNoReservation(t, f, duplicate.Input)
	require.Equal(t, active.NativeFrontier, f.read().NativeFrontier)
}

func TestStructuralEditorInverseServiceKeepsReceiptGuardsAndPreservesNewerField(t *testing.T) {
	f := newStructuralEditorStoreFixture(t, "engine-inverse-newer-field")
	first := f.commit(f.captureInput("engine-inverse-before-position"))
	_ = f.read()
	original := structuralStoreReadInverse(t, f, first.ChangeID, space.StructuralEditorUndo)
	originalGroup, err := json.Marshal(original.Group)
	require.NoError(t, err)
	editSource := f.source("engine-inverse-independent-position-edit")
	positionField := structuralStoreField(t, editSource.Source.Guards[0], structuralStoreCell("nav", "pos"))
	require.True(t, bytes.Equal(structuralStoreString("m"), positionField.Value))
	edit := structuralStoreInput(editSource, space.StructuralEditorGroup{
		Epoch: f.epoch.ChangeID, Kind: space.StructuralEditorEdit,
		Guards: editSource.Source.Guards,
		Writes: []space.StructuralEditorWrite{{ID: f.blockID, Field: positionField.Name,
			Present: true, Value: structuralStoreString("n")}},
	})
	changed := f.commit(edit)
	current := f.read()
	require.Equal(t, "n", current.Blocks[0].Position)
	require.NotEqual(t, first.ChangeID, changed.ChangeID)
	capture := structuralStoreCaptureInverse(t, f, first.ChangeID, "engine-inverse-stale-guard", space.StructuralEditorUndo)
	inverseGroup, err := json.Marshal(capture.Input.Group)
	require.NoError(t, err)
	require.True(t, bytes.Equal(originalGroup, inverseGroup),
		"the engine must not refresh an old receipt's guard to make an unsafe Undo succeed")
	oldPosition := structuralStoreField(t, capture.Input.Group.Guards[0], positionField.Name)
	require.True(t, bytes.Equal(structuralStoreString("m"), oldPosition.Value))
	require.Equal(t, "n", capture.Read.Blocks[0].Position)
	value, err := f.api.PrepareStructuralEditorGroup(f.ctx, capture.Input)
	require.ErrorIs(t, err, space.ErrStructuralEditorRejected)
	require.Nil(t, value)
	var conflict *space.StructuralEditorConflict
	require.True(t, errors.As(err, &conflict))
	require.Equal(t, "precondition-changed", conflict.Code)
	structuralStoreInverseNoReservation(t, f, capture.Input)
	after := f.read()
	require.Equal(t, current.NativeFrontier, after.NativeFrontier)
	require.Equal(t, current.ProjectionSHA256, after.ProjectionSHA256)
	require.Equal(t, current.Blocks, after.Blocks)
	require.Equal(t, current.Bindings, after.Bindings)
	require.Equal(t, "n", after.Blocks[0].Position)
}

func TestStructuralEditorInverseServiceCannotRestorePermanentNativeTarget(t *testing.T) {
	f := newStructuralEditorStoreFixture(t, "engine-inverse-permanent")
	first := f.commit(f.captureInput("engine-inverse-before-permanent"))
	_ = f.read()
	deleted, err := editor.Delete(f.ctx, f.sp, f.objectID, editor.Dataset, f.blockID)
	require.NoError(t, err)
	require.Empty(t, deleted.Rejections)
	absent := f.read()
	require.Empty(t, absent.Blocks)
	require.Contains(t, absent.UnavailableMarkers, f.marker)
	require.NotContains(t, absent.RetiredMarkers, f.marker)
	require.Len(t, absent.Lineage, 1)
	require.True(t, absent.Lineage[0].PermanentlyDeleted)

	// Retention of a historical applied receipt does not assert that its
	// inverse can now be admitted. The current read explicitly reports death.
	source := structuralStoreReadInverse(t, f, first.ChangeID, space.StructuralEditorUndo)
	require.Empty(t, source.Read.Blocks)
	require.Contains(t, source.Read.UnavailableMarkers, f.marker)
	require.False(t, source.CandidateSemanticsCheckedAtCapture)
	capture := structuralStoreCaptureInverse(t, f, first.ChangeID, "engine-inverse-must-not-resurrect", space.StructuralEditorUndo)
	value, err := f.api.PrepareStructuralEditorGroup(f.ctx, capture.Input)
	require.ErrorIs(t, err, space.ErrStructuralEditorRejected)
	require.Nil(t, value)
	var conflict *space.StructuralEditorConflict
	require.True(t, errors.As(err, &conflict))
	require.Equal(t, "permanent-tombstone", conflict.Code)
	structuralStoreInverseNoReservation(t, f, capture.Input)
	after := f.read()
	require.Equal(t, absent.NativeFrontier, after.NativeFrontier)
	require.Equal(t, absent.ProjectionSHA256, after.ProjectionSHA256)
	require.Equal(t, absent.Lineage, after.Lineage)
	require.Equal(t, absent.Bindings, after.Bindings)
	require.Empty(t, after.Blocks)

	missing, err := structuralStoreInverseAPI(t, f).ReadStructuralEditorInverse(f.ctx,
		space.StructuralEditorInverseRequest{Contract: space.StructuralEditorServiceContract,
			ObjectID: f.objectID, EpochCID: f.epoch.ChangeID, TargetChangeID: "missing-native-receipt",
			Kind: space.StructuralEditorUndo})
	require.ErrorIs(t, err, space.ErrStructuralEditorInverseUnavailable)
	require.Nil(t, missing)
	f.close()
	f.open()
	cold := f.read()
	require.Empty(t, cold.Blocks)
	require.Equal(t, after.Lineage, cold.Lineage)
	require.Equal(t, after.Bindings, cold.Bindings)
	require.Equal(t, after.UnavailableMarkers, cold.UnavailableMarkers)
}
