package table

import (
	"testing"

	"github.com/gogo/protobuf/proto"
	"github.com/stretchr/testify/require"

	"github.com/anyproto/anytype-heart/core/block/editor/state"
	"github.com/anyproto/anytype-heart/core/domain"
	"github.com/anyproto/anytype-heart/pb"
	"github.com/anyproto/anytype-heart/pkg/lib/bundle"
	"github.com/anyproto/anytype-heart/pkg/lib/pb/model"
	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
)

func originalManagedRowHeaderRecord(t *testing.T) (*state.State, contract.IntentCapture, *pb.Change) {
	t.Helper()
	document, capture, _ := managedRowHeaderPage(t)
	capture.SpaceID = "space"
	comparisons, err := state.CaptureManagedTableModelComparisons(document); require.NoError(t, err)
	capture.ModelComparisons = comparisons
	effect, err := state.CaptureManagedTableRowHeaderEffect(document, capture); require.NoError(t, err)
	candidate := document.NewState()
	require.NoError(t, (&editor{}).RowSetHeader(candidate, pb.RpcBlockTableRowSetHeaderRequest{TargetId: "rTwo", IsHeader: true}))
	require.NoError(t, effect.CheckOriginalCommand(candidate))
	candidate.SetLocalDetail(bundle.RelationKeySnippet, domain.String(candidate.Snippet()))
	require.NoError(t, effect.PrepareOriginalApply(candidate))
	_, _, err = state.ApplyManagedTableRowHeaderState("space", candidate, true, effect); require.NoError(t, err)
	change := proto.Clone(&pb.Change{Content: candidate.GetChanges(), ChangeType: domain.ChangeTypeUserChange.Raw()}).(*pb.Change)
	return document, capture, change
}

func TestManagedTableRecordEffectUsesOriginalOrderedChange(t *testing.T) {
	document, capture, change := originalManagedRowHeaderRecord(t)
	beforeRecord := proto.Clone(change)
	beforeModels, err := state.CaptureManagedTableModelComparisons(document); require.NoError(t, err)
	effect, err := state.VerifyManagedTableRecordEffect(capture, change); require.NoError(t, err)
	require.True(t, effect.MatchesCurrentModels(document))
	afterModels, err := state.CaptureManagedTableModelComparisons(document); require.NoError(t, err)
	// Maps may have different protobuf spelling on a fresh encode; compare the
	// complete native model values and exact retained record, never normalize it.
	before, err := contract.DecodeOriginalModelComparisons(beforeModels); require.NoError(t, err)
	after, err := contract.DecodeOriginalModelComparisons(afterModels); require.NoError(t, err)
	require.Len(t, after, len(before))
	for i := range before { require.Equal(t, before[i].ID, after[i].ID); require.True(t, proto.Equal(before[i].Model, after[i].Model)) }
	require.True(t, proto.Equal(beforeRecord, change))
	// A later unrelated native edit makes current effect false without
	// invalidating the earlier independently proved record effect.
	document.Pick("tail").Model().GetText().Text = "later change"
	require.False(t, effect.MatchesCurrentModels(document))
	_, err = state.VerifyManagedTableRecordEffect(capture, change); require.NoError(t, err)
}

func TestManagedTableRecordEffectRefusesTagOnlyAndWrongMoves(t *testing.T) {
	document, capture, original := originalManagedRowHeaderRecord(t)
	for _, fault := range []string{"tag-only", "missing-moves", "wrong-order", "extra-unrelated-row", "snapshot", "file-keys", "integration"} {
		t.Run(fault, func(t *testing.T) {
			change := proto.Clone(original).(*pb.Change)
			switch fault {
			case "tag-only": change.Content = nil
			case "missing-moves":
				var kept []*pb.ChangeContent
				for _, content := range change.Content { if content.GetBlockMove() == nil { kept = append(kept, content) } }
				change.Content = kept
			case "wrong-order":
				changed := false
				for _, content := range change.Content { if move := content.GetBlockMove(); move != nil { move.TargetId = "rHeader"; move.Position = model.Block_Top; changed = true; break } }
				require.True(t, changed, "original fixture must contain its actual native ordering change")
			case "extra-unrelated-row":
				for _, content := range change.Content { if update := content.GetBlockUpdate(); update != nil { update.Events[0].GetBlockSetTableRow().Id = "rOne"; break } }
			case "snapshot": change.Snapshot = &pb.ChangeSnapshot{}
			case "file-keys": change.FileKeys = []*pb.ChangeFileKeys{{}}
			case "integration": change.IntegrationName = "unrelated API key"
			}
			_, err := state.VerifyManagedTableRecordEffect(capture, change)
			require.Error(t, err, "today's already-correct row/order cannot prove this different record")
			require.True(t, document.Pick("rTwo").Model().GetTableRow().IsHeader)
			require.Equal(t, []string{"rHeader", "rTwo", "rOne"}, document.Pick("rows").Model().ChildrenIds)
		})
	}
}
