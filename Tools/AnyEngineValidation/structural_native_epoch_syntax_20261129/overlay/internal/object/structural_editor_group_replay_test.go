package object

import (
	"bytes"
	"strings"
	"testing"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/klauspost/compress/s2"
	"github.com/stretchr/testify/require"
)

// Actual signed/encrypted native envelopes use the original prepared guard.
// The fixture append intentionally bypasses the unqualified production group
// prepare/commit/status API. The editor remains the synthetic DefaultHandler
// clone. No public ANY/Space/HTTP feature is activated by these controls.
func editorGroupNativeFixture(t *testing.T, label string) (
	*activationNativeFixture, StructuralEditorEpochRequest, *StructuralEditorEpochReceipt) {
	t.Helper()
	f, request := editorEpochNativeFixture(t, label)
	epoch := editorEpochNativeCommit(t, f, request)
	require.NoError(t, f.obj.ColdRestore(f.ctx))
	_ = editorEpochNativeRead(t, f, epoch.ChangeID)
	return f, request, epoch
}

func editorGroupNativeData(t *testing.T, f *activationNativeFixture, epochCID string) (
	*structuralVerifiedEditorEpoch, *structuralEditorLifecycleData) {
	t.Helper()
	tree := f.obj.Tree()
	tree.Lock()
	defer tree.Unlock()
	require.NoError(t, f.obj.GuardReadyLocked(f.ctx))
	epoch, err := f.obj.verifyStructuralEditorEpochAtTreeLocked(f.ctx, tree, epochCID,
		DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	require.NoError(t, err)
	data, _, err := structuralEditorVerifiedBatch(epoch, crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	require.NoError(t, err)
	require.True(t, data.requiresCurrentNativeAdmission)
	return epoch, data
}

func editorGroupNativePayload(t *testing.T, scope structural.Scope, group structural.Group) []byte {
	t.Helper()
	records, err := structural.EncodeEditorLifecycleRecords(scope, group, structural.DefaultLimits())
	require.NoError(t, err)
	body, err := NewCodec().Encode(&crdt.Change{
		Dataset: scope.Dataset, DataVersion: structural.EditorLifecycleDataVersion, Records: records,
	})
	require.NoError(t, err)
	return body
}

func editorGroupNativeAppend(t *testing.T, f *activationNativeFixture,
	scope structural.Scope, group structural.Group) string {
	t.Helper()
	body := editorGroupNativePayload(t, scope, group)
	raw := activationReplayAppend(t, f, body, structural.EditorLifecycleNativeDataType)
	require.NoError(t, f.obj.ColdRestore(f.ctx))
	return raw.Id
}

func editorGroupNativeOutcome(t *testing.T, data *structuralEditorLifecycleData,
	id string, status structural.Status, code structural.Code) {
	t.Helper()
	structuralCheckedOutcome(t, data.fold.Checked.Projection, id, status, code)
}

func TestStructuralEditorNativeGroupsKeepSemanticLineageThroughInverse(t *testing.T) {
	f, _, stored := editorGroupNativeFixture(t, "native-group-lineage")
	ordinaryBefore := editorEpochNativeRows(t, f)
	epoch, initial := editorGroupNativeData(t, f, stored.ChangeID)
	require.True(t, initial.fold.Checked.FinalStateAccepted)
	base := epoch.seed.cells.checkpoint
	marker := structuralEditorFixtureMarker(base.Scope.SpaceID, base.Scope.ObjectID)
	row := structuralMaterializeRow(t, initial.fold.Checked.Projection.Rows, f.seedRecordID)
	first := editorGroupNativeAppend(t, f, base.Scope, structuralLifecycleCapture(t, base, row, marker))
	_, one := editorGroupNativeData(t, f, stored.ChangeID)
	editorGroupNativeOutcome(t, one, first, structural.Applied, "")
	captured := editorEpochNativeRead(t, f, stored.ChangeID)
	require.Len(t, captured.Bindings, 1)
	require.Equal(t, marker, captured.Bindings[0].Marker)
	require.Equal(t, []string{f.seedRecordID}, captured.Bindings[0].Targets)
	require.Equal(t, first, captured.Bindings[0].Writer)

	undoCapture, err := structural.InverseEditorLifecycle(one.fold, first, structural.Undo)
	require.NoError(t, err)
	second := editorGroupNativeAppend(t, f, base.Scope, undoCapture)
	_, two := editorGroupNativeData(t, f, stored.ChangeID)
	editorGroupNativeOutcome(t, two, second, structural.Applied, "")
	uncaptured := editorEpochNativeRead(t, f, stored.ChangeID)
	require.Equal(t, []string{marker}, uncaptured.RetiredMarkers)
	require.Empty(t, uncaptured.Bindings[0].Targets)
	require.Equal(t, second, uncaptured.Bindings[0].Writer)
	require.Equal(t, "שלום 🌱", uncaptured.Blocks[0].RawText)

	redoCapture, err := structural.InverseEditorLifecycle(two.fold, second, structural.Redo)
	require.NoError(t, err)
	third := editorGroupNativeAppend(t, f, base.Scope, redoCapture)
	_, three := editorGroupNativeData(t, f, stored.ChangeID)
	editorGroupNativeOutcome(t, three, third, structural.Applied, "")
	active := structuralLifecycleBinding(t, three.fold, marker)
	row = structuralMaterializeRow(t, three.fold.Checked.Projection.Rows, f.seedRecordID)
	consume := structural.Group{Epoch: base.Activation, Kind: structural.Structural,
		Guards: []structural.Guard{structuralMaterializeGuard(row)}, Consumes: []string{row.ID},
		Moves: []structural.Move{{Marker: marker, BeforeWriter: active.Writer,
			Before: append([]string(nil), active.Targets...)}},
	}
	fourth := editorGroupNativeAppend(t, f, base.Scope, consume)
	_, four := editorGroupNativeData(t, f, stored.ChangeID)
	editorGroupNativeOutcome(t, four, fourth, structural.Applied, "")
	consumed := editorEpochNativeRead(t, f, stored.ChangeID)
	require.Empty(t, consumed.Blocks)
	require.Equal(t, []string{marker}, consumed.RetiredMarkers)

	restore, err := structural.InverseEditorLifecycle(four.fold, fourth, structural.Undo)
	require.NoError(t, err)
	fifth := editorGroupNativeAppend(t, f, base.Scope, restore)
	verified, five := editorGroupNativeData(t, f, stored.ChangeID)
	editorGroupNativeOutcome(t, five, fifth, structural.Applied, "")
	var ids []string
	for _, record := range verified.prefix.history.Records {
		if record.Node.ChangeID == fifth {
			require.NotNil(t, record.Node.Editor)
			ids, err = crdt.ResolveRecordIds(*record.Node.Editor)
			require.NoError(t, err)
		}
	}
	require.Len(t, ids, 2, "fresh IDs come from the actual signed native record vector")
	freshID := ids[1]
	require.NotEqual(t, f.seedRecordID, freshID)
	restored := editorEpochNativeRead(t, f, stored.ChangeID)
	require.Len(t, restored.Blocks, 1)
	require.Equal(t, freshID, restored.Blocks[0].ID)
	require.Equal(t, f.seedRecordID, restored.Blocks[0].OriginID)
	require.Equal(t, []string{freshID}, restored.Bindings[0].Targets)
	require.Equal(t, marker, restored.Bindings[0].Marker)
	value, err := (&anyenc.Parser{}).Parse(restored.Blocks[0].CanonicalContent)
	require.NoError(t, err)
	require.True(t, value.GetBool("unknownFixtureField", "retain"))

	repeated := editorGroupNativeAppend(t, f, base.Scope, restore)
	_, six := editorGroupNativeData(t, f, stored.ChangeID)
	editorGroupNativeOutcome(t, six, repeated, structural.Conflict, structural.InvalidInverse)
	afterRepeat := editorEpochNativeRead(t, f, stored.ChangeID)
	require.Len(t, afterRepeat.Blocks, 1)
	require.Equal(t, freshID, afterRepeat.Blocks[0].ID,
		"an already-consumed inverse receipt cannot mint another semantic lineage")
	redoConsume, err := structural.InverseEditorLifecycle(six.fold, fifth, structural.Redo)
	require.NoError(t, err)
	seventh := editorGroupNativeAppend(t, f, base.Scope, redoConsume)
	_, seven := editorGroupNativeData(t, f, stored.ChangeID)
	editorGroupNativeOutcome(t, seven, seventh, structural.Applied, "")
	redone := editorEpochNativeRead(t, f, stored.ChangeID)
	require.Empty(t, redone.Blocks)
	require.Equal(t, []string{marker}, redone.RetiredMarkers)
	require.Equal(t, ordinaryBefore, editorEpochNativeRows(t, f),
		"semantic retirement and fresh lineage do not rewrite ordinary physical rows")
}

func TestStructuralEditorNativeSemanticVetoRejectsWholeSignedGroup(t *testing.T) {
	f, _, stored := editorGroupNativeFixture(t, "native-whole-veto")
	epoch, original := editorGroupNativeData(t, f, stored.ChangeID)
	base := epoch.seed.cells.checkpoint
	row := structuralMaterializeRow(t, original.fold.Checked.Projection.Rows, f.seedRecordID)
	before := editorEpochNativeRead(t, f, stored.ChangeID)
	ordinary := editorEpochNativeRows(t, f)
	group := structural.Group{Epoch: stored.ChangeID, Kind: structural.Structural,
		Guards: []structural.Guard{structuralMaterializeGuard(row)},
		Writes: []structural.Write{
			{ID: row.ID, Field: structuralMaterializeField(t, "text"), Present: true,
				Value: structuralMaterializeString(t, "valid text in a rejected whole group")},
			{ID: row.ID, Field: structuralMaterializeField(t, "nav", "pos"), Present: true,
				Value: structuralMaterializeString(t, "")},
		},
	}
	id := editorGroupNativeAppend(t, f, base.Scope, group)
	_, projected := editorGroupNativeData(t, f, stored.ChangeID)
	editorGroupNativeOutcome(t, projected, id, structural.Conflict, structural.SemanticProjection)
	after := editorEpochNativeRead(t, f, stored.ChangeID)
	require.Len(t, after.Blocks, 1)
	require.True(t, bytes.Equal(before.Blocks[0].CanonicalContent, after.Blocks[0].CanonicalContent))
	require.Equal(t, before.Blocks[0].RawText, after.Blocks[0].RawText)
	require.Equal(t, before.Blocks[0].Position, after.Blocks[0].Position)
	require.Greater(t, after.Position.AddSeq, before.Position.AddSeq,
		"the retained conflict is acknowledged without publishing a partial edit")
	require.Equal(t, ordinary, editorEpochNativeRows(t, f))
}

func TestStructuralEditorNativeHeaderBodyAndEpochMustAgree(t *testing.T) {
	for _, mode := range []string{"legacy-header", "foreign-header", "wrong-grammar", "wrong-epoch"} {
		t.Run(mode, func(t *testing.T) {
			f, request, stored := editorGroupNativeFixture(t, "native-header-"+mode)
			epoch, beforeData := editorGroupNativeData(t, f, stored.ChangeID)
			base := epoch.seed.cells.checkpoint
			row := structuralMaterializeRow(t, beforeData.fold.Checked.Projection.Rows, f.seedRecordID)
			group := structural.Group{Epoch: stored.ChangeID, Kind: structural.Edit,
				Guards: []structural.Guard{structuralMaterializeGuard(row)},
				Writes: []structural.Write{{ID: row.ID, Field: structuralMaterializeField(t, "text"),
					Present: true, Value: structuralMaterializeString(t, "wrong-header edit")}},
			}
			dataType := structural.EditorLifecycleNativeDataType
			version := structural.EditorLifecycleDataVersion
			switch mode {
			case "legacy-header":
				dataType = "editor_blocks"
			case "foreign-header":
				dataType = "unrelated-native-control"
			case "wrong-grammar":
				version = "editor_blocks-v1"
			case "wrong-epoch":
				group.Epoch = request.SeedActivationCID
			}
			records, err := structural.EncodeEditorLifecycleRecords(base.Scope, group, structural.DefaultLimits())
			require.NoError(t, err)
			body, err := NewCodec().Encode(&crdt.Change{Dataset: "editor_blocks", DataVersion: version, Records: records})
			require.NoError(t, err)
			position := f.obj.Controller().StructuralProjectionPosition()
			ordinary := editorEpochNativeRows(t, f)
			raw := activationReplayAppend(t, f, body, dataType)
			err = f.obj.ColdRestore(f.ctx)
			require.ErrorIs(t, err, ErrStructuralEditorReplay)
			require.Equal(t, position, f.obj.Controller().StructuralProjectionPosition())
			require.True(t, f.obj.applyGap)
			tree := f.obj.Tree()
			tree.Lock()
			_, historyErr := f.obj.verifyStructuralEditorEpochAtTreeLocked(f.ctx, tree, stored.ChangeID,
				request.HistoryLimits, request.SeedLimits, request.Limits)
			tree.Unlock()
			require.Error(t, historyErr, "complete current history must not certify the mismatched signed body")
			view, readErr := f.obj.ReadStructuralEditorProjection(f.ctx, stored.ChangeID,
				request.HistoryLimits, request.SeedLimits, request.Limits)
			require.Error(t, readErr)
			require.Nil(t, view)
			require.Equal(t, ordinary, editorEpochNativeRows(t, f))
			has, hasErr := tree.Storage().Has(f.ctx, raw.Id)
			require.NoError(t, hasErr)
			require.True(t, has, "refusal retains the original signed encrypted record")
		})
	}
}

func TestStructuralEditorNativeCompressedGroupRefusesBeforeCodec(t *testing.T) {
	f, request, stored := editorGroupNativeFixture(t, "native-compressed-bound")
	// This is a real native Codec encoding with the v2 DataVersion and a
	// deliberately oversized body. No complete large decode is attempted by
	// the test. The fixed new signed DataType selects the predecode guard.
	body, err := NewCodec().Encode(&crdt.Change{Dataset: "editor_blocks",
		DataVersion: structural.EditorLifecycleDataVersion,
		Records: []crdt.RecordChange{{Upsert: true, Ops: []crdt.Op{{
			Type: crdt.OpSet, Path: []string{"structuralEditorEventV2"},
			Payload: (&anyenc.Arena{}).NewString(strings.Repeat("oversized-v2-body-", 131072)),
		}}}},
	})
	require.NoError(t, err)
	require.Less(t, len(body), 1<<20)
	require.Equal(t, byte(anyenc.TypeCompressedObjectS2), body[0])
	decodedLength, err := s2.DecodedLen(body[5:])
	require.NoError(t, err)
	require.Greater(t, decodedLength, 1<<20)
	position := f.obj.Controller().StructuralProjectionPosition()
	raw := activationReplayAppend(t, f, body, structural.EditorLifecycleNativeDataType)
	err = f.obj.ColdRestore(f.ctx)
	require.ErrorIs(t, err, ErrStructuralHistoryBound)
	require.Equal(t, position, f.obj.Controller().StructuralProjectionPosition())
	require.True(t, f.obj.applyGap)
	tree := f.obj.Tree()
	tree.Lock()
	_, historyErr := f.obj.verifyStructuralEditorEpochAtTreeLocked(f.ctx, tree, stored.ChangeID,
		request.HistoryLimits, request.SeedLimits, request.Limits)
	tree.Unlock()
	require.ErrorIs(t, historyErr, ErrStructuralHistoryBound)
	view, readErr := f.obj.ReadStructuralEditorProjection(f.ctx, stored.ChangeID,
		request.HistoryLimits, request.SeedLimits, request.Limits)
	require.ErrorIs(t, readErr, ErrStructuralHistoryBound)
	require.Nil(t, view)
	has, err := tree.Storage().Has(f.ctx, raw.Id)
	require.NoError(t, err)
	require.True(t, has)
}

func TestStructuralEditorNativePermanentDeleteStillWins(t *testing.T) {
	f, request, stored := editorGroupNativeFixture(t, "native-permanent-delete")
	epoch, original := editorGroupNativeData(t, f, stored.ChangeID)
	base := epoch.seed.cells.checkpoint
	marker := structuralEditorFixtureMarker(base.Scope.SpaceID, base.Scope.ObjectID)
	row := structuralMaterializeRow(t, original.fold.Checked.Projection.Rows, f.seedRecordID)
	capturedID := editorGroupNativeAppend(t, f, base.Scope, structuralLifecycleCapture(t, base, row, marker))
	_, captured := editorGroupNativeData(t, f, stored.ChangeID)
	capturedRow := structuralMaterializeRow(t, captured.fold.Checked.Projection.Rows, f.seedRecordID)
	undo, err := structural.InverseEditorLifecycle(captured.fold, capturedID, structural.Undo)
	require.NoError(t, err)
	deleted, err := f.obj.LocalWriteCurrentWriter(f.ctx, crdt.Change{
		Dataset: "editor_blocks", DataVersion: "editor_blocks-v1",
		Records: []crdt.RecordChange{{Id: f.seedRecordID, Ops: []crdt.Op{{Type: crdt.OpDelete}}}},
	})
	require.NoError(t, err)
	require.Empty(t, deleted.Rejections)
	rows := editorEpochNativeRows(t, f)
	require.Len(t, rows, 1)
	require.True(t, rows[0].PermanentlyDeleted)
	view, err := f.obj.ReadStructuralEditorProjection(f.ctx, stored.ChangeID,
		request.HistoryLimits, request.SeedLimits, request.Limits)
	require.NoError(t, err)
	require.NotNil(t, view)
	require.True(t, view.CurrentSignedFrontierVerified)
	require.True(t, view.Provisional)
	require.False(t, view.CurrentWriterLeaseGranted)
	require.Equal(t, []StructuralEditorProjectionLineage{{
		ID: capturedRow.ID, OriginID: capturedRow.OriginID,
		BirthCID: capturedRow.BirthCID, StateWriter: capturedRow.StateWriter,
		Active: false, PermanentlyDeleted: true,
	}}, view.Lineage)
	deletedLineage := append([]StructuralEditorProjectionLineage(nil), view.Lineage...)
	require.Empty(t, view.Blocks, "deleting the only block leaves valid empty topology")
	require.Contains(t, view.UnavailableMarkers, marker)
	require.NotContains(t, view.RetiredMarkers, marker,
		"ordinary deletion is not an authorized semantic retirement")
	require.Len(t, view.Bindings, 1)
	require.Equal(t, marker, view.Bindings[0].Marker)
	require.Equal(t, capturedID, view.Bindings[0].Writer)
	require.Equal(t, []string{f.seedRecordID}, view.Bindings[0].Targets,
		"the unavailable association retains its exact historical target")
	_, afterDelete := editorGroupNativeData(t, f, stored.ChangeID)
	require.True(t, afterDelete.fold.Checked.FinalStateAccepted)
	require.Contains(t, afterDelete.fold.Checked.Projection.PermanentIDs, f.seedRecordID)
	require.Contains(t, afterDelete.fold.Checked.Projection.UnavailableMarkers, marker)

	attempt := editorGroupNativeAppend(t, f, base.Scope, undo)
	_, refused := editorGroupNativeData(t, f, stored.ChangeID)
	editorGroupNativeOutcome(t, refused, attempt, structural.Conflict, structural.Permanent)
	require.True(t, refused.fold.Checked.FinalStateAccepted)
	finalRows := editorEpochNativeRows(t, f)
	require.Equal(t, rows, finalRows, "a v2 inverse cannot undo an ordinary permanent native tombstone")
	view, err = f.obj.ReadStructuralEditorProjection(f.ctx, stored.ChangeID,
		request.HistoryLimits, request.SeedLimits, request.Limits)
	require.NoError(t, err)
	require.NotNil(t, view)
	require.False(t, view.CurrentWriterLeaseGranted)
	require.Equal(t, deletedLineage, view.Lineage)
	require.Empty(t, view.Blocks)
	require.Contains(t, view.UnavailableMarkers, marker)
	require.NotContains(t, view.RetiredMarkers, marker)
	require.Len(t, view.Bindings, 1)
	require.Equal(t, marker, view.Bindings[0].Marker)
	require.Equal(t, capturedID, view.Bindings[0].Writer)
	require.Equal(t, []string{f.seedRecordID}, view.Bindings[0].Targets)
}
