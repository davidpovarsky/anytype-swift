package object

import (
	"bytes"
	"context"
	"errors"
	"reflect"
	"testing"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/stretchr/testify/require"
)

// New controls for exact owned guard input and Store-facing intent copying.
// The real signed native/DB fixture still uses its explicitly synthetic editor
// handler; the separate migrationnative controls own the real ANY Store route.
// No full envelope, private plaintext or key is printed by a failed assertion.
func TestStructuralEditorGroupSourceOwnsEveryCellAndNeedsNoLocalWriter(t *testing.T) {
	f, request, _ := editorPreparedGroupFixture(t, "owned-current-guard")
	_, data := editorGroupNativeData(t, f, request.EpochCID)
	row := structuralMaterializeRow(t, data.fold.Checked.Projection.Rows, f.seedRecordID)
	expected := structuralMaterializeGuard(row)
	before := f.storage.appends
	heads := append([]string(nil), f.obj.Tree().Heads()...)
	position := editorPreparedGroupPosition(t, f)
	ids := []string{f.seedRecordID}
	got, err := f.obj.CaptureStructuralEditorGroupSource(f.ctx, request.EpochCID, ids,
		request.HistoryLimits, request.SeedLimits, request.Limits)
	require.NoError(t, err)
	require.Equal(t, StructuralEditorGroupSourceContract, got.Contract)
	require.Len(t, got.Guards, 1)
	require.True(t, reflect.DeepEqual(expected, got.Guards[0]),
		"the complete current row, state writer, field writers, presence and canonical bytes are retained")
	require.Equal(t, request.ExpectedProjectionSHA256, got.Read.ProjectionSHA256)
	require.Positive(t, got.GuardLogicalBytes)
	require.True(t, got.Read.CurrentSignedFrontierVerified)
	require.True(t, got.Read.WholeGroupSemanticsVerified)
	require.True(t, got.Read.AtomicallyPublished)
	require.True(t, got.Read.Provisional)
	require.False(t, got.Read.CurrentWriterLeaseGranted)
	require.Equal(t, before, f.storage.appends)
	require.Equal(t, heads, f.obj.Tree().Heads())
	require.Equal(t, position, editorPreparedGroupPosition(t, f))

	// Caller changes every mutable result shape; the actual state and next
	// read must remain independent. The fixture never mutates a native row.
	ids[0] = "caller-replaced-id"
	got.Guards[0].ID = "caller-replaced-id"
	got.Guards[0].StateWriter = "caller-replaced-writer"
	for i := range got.Guards[0].Fields {
		got.Guards[0].Fields[i].Writer = "caller-replaced-field-writer"
		if len(got.Guards[0].Fields[i].Value) > 0 {
			got.Guards[0].Fields[i].Value[0] ^= 0xff
		}
	}
	got.Read.NativeFrontier[0] = "caller-replaced-head"
	require.NotEmpty(t, got.Read.Blocks[0].CanonicalContent)
	got.Read.Blocks[0].CanonicalContent[0] ^= 0xff
	again, err := f.obj.CaptureStructuralEditorGroupSource(f.ctx, request.EpochCID, []string{f.seedRecordID},
		request.HistoryLimits, request.SeedLimits, request.Limits)
	require.NoError(t, err)
	require.True(t, reflect.DeepEqual(expected, again.Guards[0]), "returned guard bytes do not alias the cached/native source")
	require.Equal(t, request.ExpectedProjectionSHA256, again.Read.ProjectionSHA256)
	require.Equal(t, heads, again.Read.NativeFrontier)

	// A real independently reconstructed Object has no local sign key and a
	// denying writer callback. Its historical read must never invoke that gate.
	cold, err := activationReplayCold(t, f, true)
	require.NoError(t, err)
	require.Nil(t, cold.obj.signKey)
	require.Zero(t, cold.writeChecks)
	reader, err := cold.obj.CaptureStructuralEditorGroupSource(f.ctx, request.EpochCID, []string{f.seedRecordID},
		request.HistoryLimits, request.SeedLimits, request.Limits)
	require.NoError(t, err)
	require.True(t, reflect.DeepEqual(expected, reader.Guards[0]))
	require.Equal(t, again.Read.Blocks, reader.Read.Blocks)
	require.Equal(t, again.Read.Bindings, reader.Read.Bindings)
	require.Zero(t, cold.writeChecks, "guard read does not borrow a local writer or private preparation journal")
	require.Equal(t, before, f.storage.appends)
}

func TestStructuralEditorGroupSourceRejectsInvalidOrUnavailableRows(t *testing.T) {
	for _, mode := range []string{"empty", "duplicate", "missing", "over-cap", "cancelled", "consumed", "permanent"} {
		t.Run(mode, func(t *testing.T) {
			f, request, _ := editorPreparedGroupFixture(t, "guard-refusal-"+mode)
			ids := []string{f.seedRecordID}
			ctx := f.ctx
			expected := ErrStructuralEditorGroupSource
			switch mode {
			case "empty":
				ids = nil
			case "duplicate":
				ids = append(ids, f.seedRecordID)
			case "missing":
				ids = []string{"unborn-native-row"}
			case "over-cap":
				ids = make([]string, request.Limits.Records+1)
				expected = structural.ErrLimit
			case "cancelled":
				cancelled, cancel := context.WithCancel(f.ctx)
				cancel()
				ctx = cancelled
				expected = context.Canceled
			case "consumed":
				epoch, data := editorGroupNativeData(t, f, request.EpochCID)
				row := structuralMaterializeRow(t, data.fold.Checked.Projection.Rows, f.seedRecordID)
				editorGroupNativeAppend(t, f, epoch.seed.cells.checkpoint.Scope, structural.Group{
					Epoch: request.EpochCID, Kind: structural.Structural,
					Guards: []structural.Guard{structuralMaterializeGuard(row)}, Consumes: []string{row.ID},
				})
				view := editorEpochNativeRead(t, f, request.EpochCID)
				require.Empty(t, view.Blocks)
				require.False(t, view.Lineage[0].Active)
				require.False(t, view.Lineage[0].PermanentlyDeleted)
			case "permanent":
				deleted, err := f.obj.LocalWriteCurrentWriter(f.ctx, crdt.Change{
					Dataset: "editor_blocks", DataVersion: "editor_blocks-v1",
					Records: []crdt.RecordChange{{Id: f.seedRecordID, Ops: []crdt.Op{{Type: crdt.OpDelete}}}},
				})
				require.NoError(t, err)
				require.Empty(t, deleted.Rejections)
				view := editorEpochNativeRead(t, f, request.EpochCID)
				require.Empty(t, view.Blocks)
				require.True(t, view.Lineage[0].PermanentlyDeleted)
			}
			before := f.storage.appends
			heads := append([]string(nil), f.obj.Tree().Heads()...)
			ordinary := editorEpochNativeRows(t, f)
			position := editorPreparedGroupPosition(t, f)
			got, err := f.obj.CaptureStructuralEditorGroupSource(ctx, request.EpochCID, ids,
				request.HistoryLimits, request.SeedLimits, request.Limits)
			require.ErrorIs(t, err, expected)
			require.Nil(t, got)
			require.Equal(t, before, f.storage.appends)
			require.Equal(t, heads, f.obj.Tree().Heads())
			require.Equal(t, ordinary, editorEpochNativeRows(t, f))
			require.Equal(t, position, editorPreparedGroupPosition(t, f))
		})
	}
}

func TestStructuralEditorOwnedRequestCopiesNestedIntentBeforeStoreIO(t *testing.T) {
	f, request, marker := editorPreparedGroupFixture(t, "owned-request-before-io")
	// Valid closed DATA grammar with every mutable family, including a birth
	// target pointer. Semantic/native admission is deliberately not claimed for
	// this extra birth; this test covers the pure ownership boundary only.
	request.Group.Births = []structural.Birth{{Fields: []structural.Value{{
		Name: "fixture-owned-value", Present: true, Bytes: []byte("owned birth bytes"),
	}}}}
	birthIndex := 0
	request.Group.Moves[0].After = append(request.Group.Moves[0].After, structural.Target{Birth: &birthIndex})
	owned, err := OwnStructuralEditorGroupRequest(request)
	require.NoError(t, err)
	require.True(t, reflect.DeepEqual(request, owned), "owning a valid request preserves every original field")
	pristine, err := OwnStructuralEditorGroupRequest(request)
	require.NoError(t, err)
	before := f.storage.appends
	request.ExpectedNativeParents[0] = "changed-parent"
	request.Group.Guards[0].StateWriter = "changed-state-writer"
	request.Group.Guards[0].Fields[0].Name = "changed-field"
	for i := range request.Group.Guards[0].Fields {
		if len(request.Group.Guards[0].Fields[i].Value) > 0 {
			request.Group.Guards[0].Fields[i].Value[0] ^= 0xff
		}
	}
	request.Group.Writes[0].Value[0] ^= 0xff
	request.Group.Births[0].Fields[0].Bytes[0] ^= 0xff
	request.Group.Moves[0].Marker = "changed-marker"
	*request.Group.Moves[0].After[1].Birth = 29
	require.True(t, reflect.DeepEqual(pristine, owned), "all nested bytes, slices and target pointers are independently owned")
	require.Equal(t, marker, owned.Group.Moves[0].Marker)
	require.Zero(t, *owned.Group.Moves[0].After[1].Birth)
	require.Equal(t, before, f.storage.appends)
	_, err = f.journal.LoadStructuralEditorGroup(f.ctx, owned.Binding)
	require.ErrorIs(t, err, migrationintent.ErrNotFound, "copying DATA does not reserve an operation")
}

func TestStructuralEditorOwnedRequestRejectsBoundsBeforeNativeEffects(t *testing.T) {
	f, request, _ := editorPreparedGroupFixture(t, "owned-intent-cap")
	request.Group.Writes[0].Value = make([]byte, request.Limits.ValueBytes+1)
	before := f.storage.appends
	owned, err := OwnStructuralEditorGroupRequest(request)
	require.Error(t, err)
	require.True(t, reflect.DeepEqual(StructuralEditorGroupRequest{}, owned))
	require.Equal(t, before, f.storage.appends)
	_, err = f.journal.LoadStructuralEditorGroup(f.ctx, request.Binding)
	require.ErrorIs(t, err, migrationintent.ErrNotFound)
}

func TestStructuralEditorGroupFutureTotalBytesRefusesOtherwiseValidNativeIntent(t *testing.T) {
	f, request, _ := editorPreparedGroupFixture(t, "future-total-byte-only")
	// A real full-budget prepare proves the exact group can reach native
	// signing/validation. It remains unappended and is retained separately.
	first := editorPreparedGroupPrepare(t, f, request)
	retained, err := f.journal.LoadStructuralEditorGroup(f.ctx, request.Binding)
	require.NoError(t, err)
	require.Equal(t, first.ChangeID, retained.ChangeID)
	firstBinding := request.Binding

	// Discover the actual current read's smallest admitted TotalBytes through
	// the real native API. This does not reimplement its byte/digest formula.
	// Every other history/seed/fold cap remains the original default.
	low, high := 1, request.HistoryLimits.TotalBytes
	for low < high {
		middle := low + (high-low)/2
		limits := request.HistoryLimits
		limits.TotalBytes = middle
		view, readErr := f.obj.ReadStructuralEditorProjection(f.ctx, request.EpochCID,
			limits, request.SeedLimits, request.Limits)
		if readErr == nil {
			require.NotNil(t, view)
			require.Equal(t, request.ExpectedProjectionSHA256, view.ProjectionSHA256)
			high = middle
		} else {
			require.True(t, errors.Is(readErr, ErrStructuralHistoryBound),
				"only the varied current native TotalBytes gate may fail while locating its boundary")
			require.Nil(t, view)
			low = middle + 1
		}
	}
	require.Greater(t, low, 1)
	require.Less(t, low, DefaultStructuralHistoryLimits().TotalBytes)
	request.HistoryLimits.TotalBytes = low
	current, err := f.obj.ReadStructuralEditorProjection(f.ctx, request.EpochCID,
		request.HistoryLimits, request.SeedLimits, request.Limits)
	require.NoError(t, err, "the complete existing signed capture and canonical digest fit")
	require.Equal(t, request.ExpectedProjectionSHA256, current.ProjectionSHA256)
	require.Equal(t, DefaultStructuralHistoryLimits().Nodes, request.HistoryLimits.Nodes)
	require.Equal(t, structural.DefaultLimits(), request.Limits)
	request.Binding.OperationID = migrationintent.Digest([]byte("same-valid-intent-future-total-byte-refusal"))
	before := f.storage.appends
	heads := append([]string(nil), f.obj.Tree().Heads()...)
	position := editorPreparedGroupPosition(t, f)
	got, err := f.obj.PrepareStructuralEditorGroup(f.ctx, f.journal, request)
	require.ErrorIs(t, err, ErrStructuralHistoryBound,
		"only the future raw/logical/codec/canonical-digest total crosses this otherwise admitted current window")
	require.Nil(t, got)
	require.Equal(t, before, f.storage.appends)
	require.Equal(t, heads, f.obj.Tree().Heads())
	require.Equal(t, position, editorPreparedGroupPosition(t, f))
	_, err = f.journal.LoadStructuralEditorGroup(f.ctx, request.Binding)
	require.ErrorIs(t, err, migrationintent.ErrNotFound, "future byte refusal precedes reservation")
	unchanged, err := f.journal.LoadStructuralEditorGroup(f.ctx, firstBinding)
	require.NoError(t, err)
	require.True(t, reflect.DeepEqual(retained, unchanged), "the independent original reservation remains exact")
	require.True(t, bytes.Equal(retained.Raw, unchanged.Raw))
}
