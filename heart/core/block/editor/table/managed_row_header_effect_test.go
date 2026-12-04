package table

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"slices"
	"testing"

	"github.com/gogo/protobuf/proto"
	"github.com/gogo/protobuf/types"
	"github.com/stretchr/testify/require"

	"github.com/anyproto/anytype-heart/core/block/editor/state"
	"github.com/anyproto/anytype-heart/core/block/simple"
	_ "github.com/anyproto/anytype-heart/core/block/simple/text"
	"github.com/anyproto/anytype-heart/core/domain"
	"github.com/anyproto/anytype-heart/pb"
	"github.com/anyproto/anytype-heart/pkg/lib/bundle"
	"github.com/anyproto/anytype-heart/pkg/lib/pb/model"
	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
)

// This is original RowSetHeader + State/normalizer/Diff component coverage.
// It is not a full-session admission, signed change ACK or native UI result.
func managedRowHeaderPage(t *testing.T) (*state.State, contract.IntentCapture, map[string]*model.Block) {
	t.Helper()
	fields := func() *types.Struct { return &types.Struct{Fields: map[string]*types.Value{
		"preserved-a": {Kind: &types.Value_StringValue{StringValue: "native map value"}},
		"preserved-b": {Kind: &types.Value_NumberValue{NumberValue: 19}},
	}} }
	models := []*model.Block{
		{Id: "page", ChildrenIds: []string{"table", "tail"}, Fields: fields()},
		{Id: "table", ChildrenIds: []string{"columns", "rows"}, Fields: fields(), Content: &model.BlockContentOfTable{Table: &model.BlockContentTable{}}},
		{Id: "columns", ChildrenIds: []string{"c1", "c2"}, Content: &model.BlockContentOfLayout{Layout: &model.BlockContentLayout{Style: model.BlockContentLayout_TableColumns}}},
		{Id: "rows", ChildrenIds: []string{"rHeader", "rOne", "rTwo"}, Content: &model.BlockContentOfLayout{Layout: &model.BlockContentLayout{Style: model.BlockContentLayout_TableRows}}},
		{Id: "c1", Content: &model.BlockContentOfTableColumn{TableColumn: &model.BlockContentTableColumn{}}},
		{Id: "c2", Content: &model.BlockContentOfTableColumn{TableColumn: &model.BlockContentTableColumn{}}},
		{Id: "rHeader", ChildrenIds: []string{"rHeader-c1"}, Content: &model.BlockContentOfTableRow{TableRow: &model.BlockContentTableRow{IsHeader: true}}},
		{Id: "rOne", ChildrenIds: []string{"rOne-c2"}, Content: &model.BlockContentOfTableRow{TableRow: &model.BlockContentTableRow{}}},
		{Id: "rTwo", ChildrenIds: []string{"rTwo-c1"}, Fields: fields(), Content: &model.BlockContentOfTableRow{TableRow: &model.BlockContentTableRow{}}},
		{Id: "rHeader-c1", Content: &model.BlockContentOfText{Text: &model.BlockContentText{Text: "header"}}},
		{Id: "rOne-c2", Fields: fields(), Content: &model.BlockContentOfText{Text: &model.BlockContentText{Text: "first sparse row"}}},
		{Id: "rTwo-c1", Content: &model.BlockContentOfText{Text: &model.BlockContentText{Text: "second sparse row"}}},
		{Id: "tail", Fields: fields(), Content: &model.BlockContentOfText{Text: &model.BlockContentText{Text: "unrelated exact text"}}},
	}
	blocks, before, parents := map[string]simple.Block{}, map[string]*model.Block{}, map[string]string{}
	for _, m := range models { blocks[m.Id] = simple.New(m); before[m.Id] = proto.Clone(m).(*model.Block); for _, child := range m.ChildrenIds { parents[child] = m.Id } }
	document := state.NewDoc("page", blocks).(*state.State)
	document.SetObjectTypeKeys([]domain.TypeKey{bundle.TypeKeyPage})
	document.SetDetails(domain.NewDetailsFromProto(&types.Struct{Fields: map[string]*types.Value{
		"name": {Kind: &types.Value_StringValue{StringValue: "Native map-bearing page"}},
		"description": {Kind: &types.Value_StringValue{StringValue: "retained exact details"}},
	}}))
	var comparisons []map[string]any
	for _, m := range models {
		raw, err := proto.Marshal(m); require.NoError(t, err)
		digest := sha256.Sum256(raw)
		comparisons = append(comparisons, map[string]any{"id": m.Id, "parentID": parents[m.Id], "childrenIDs": append([]string{}, m.ChildrenIds...), "modelProto": raw, "modelSHA256": hex.EncodeToString(digest[:])})
	}
	rawComparisons, err := json.Marshal(comparisons); require.NoError(t, err)
	operation, err := json.Marshal(map[string]any{"kind": contract.RowHeaderOperation, "rowID": "rTwo", "isHeader": true}); require.NoError(t, err)
	return document, contract.IntentCapture{ObjectID: "page", TableID: "table", OperationBytes: operation, ModelComparisons: rawComparisons}, before
}

func TestManagedRowHeaderOriginalPageKeepsMapsAndStablePartition(t *testing.T) {
	document, capture, before := managedRowHeaderPage(t)
	details := proto.Clone(document.Details().ToProto())
	effect, err := state.CaptureManagedTableRowHeaderEffect(document, capture); require.NoError(t, err)
	candidate := document.NewState()
	require.NoError(t, (&editor{}).RowSetHeader(candidate, pb.RpcBlockTableRowSetHeaderRequest{TargetId: "rTwo", IsHeader: true}))
	require.NoError(t, effect.CheckOriginalCommand(candidate))
	// Exact field prepared by the original SmartBlock derived-details method;
	// the component test does not substitute or qualify that owner/provider.
	candidate.SetLocalDetail(bundle.RelationKeySnippet, domain.String(candidate.Snippet()))
	require.NoError(t, effect.PrepareOriginalApply(candidate))
	messages, action, err := state.ApplyManagedTableRowHeaderState("space", candidate, true, effect)
	require.NoError(t, err)
	rowEvents, orderEvents := 0, 0
	for _, message := range messages {
		switch {
		case message.Msg.GetBlockSetTableRow() != nil: rowEvents++
		case message.Msg.GetBlockSetChildrenIds() != nil: orderEvents++
		default: require.True(t, message.Virtual); require.NotNil(t, message.Msg.GetObjectDetailsAmend())
		}
	}
	require.Equal(t, 1, rowEvents); require.Equal(t, 1, orderEvents)
	require.Len(t, action.Change, 2)
	require.Empty(t, action.Add); require.Empty(t, action.Remove)
	require.Equal(t, []string{"rHeader", "rTwo", "rOne"}, document.Pick("rows").Model().ChildrenIds)
	for id, old := range before {
		want := proto.Clone(old).(*model.Block)
		if id == "rTwo" { want.GetTableRow().IsHeader = true }
		if id == "rows" { want.ChildrenIds = []string{"rHeader", "rTwo", "rOne"} }
		require.True(t, proto.Equal(want, document.Pick(id).Model()), "original model changed: %s", id)
		// Detached Base.Diff must not initialize live nil Restrictions.
		require.Nil(t, document.Pick(id).Model().Restrictions)
	}
	require.True(t, proto.Equal(details, document.Details().ToProto()))
	_, _, err = state.ApplyManagedTableRowHeaderState("space", candidate, true, effect)
	require.ErrorIs(t, err, state.ErrManagedTableEffect)
}

func TestManagedRowHeaderRefusesBeforeOriginalParentMerge(t *testing.T) {
	for _, fault := range []string{"unrelated-body", "canonical-detail", "parent-changed", "extra-active-table-normalizer", "wrong-partition"} {
		t.Run(fault, func(t *testing.T) {
			document, capture, before := managedRowHeaderPage(t)
			effect, err := state.CaptureManagedTableRowHeaderEffect(document, capture); require.NoError(t, err)
			candidate := document.NewState()
			require.NoError(t, (&editor{}).RowSetHeader(candidate, pb.RpcBlockTableRowSetHeaderRequest{TargetId: "rTwo", IsHeader: true}))
			if fault == "extra-active-table-normalizer" { candidate.Get("table") }
			if fault == "wrong-partition" { slices.Reverse(candidate.Get("rows").Model().ChildrenIds) }
			err = effect.CheckOriginalCommand(candidate)
			if fault == "extra-active-table-normalizer" || fault == "wrong-partition" {
				require.ErrorIs(t, err, state.ErrManagedTableEffect)
			} else {
				require.NoError(t, err)
				candidate.SetLocalDetail(bundle.RelationKeySnippet, domain.String(candidate.Snippet()))
				require.NoError(t, effect.PrepareOriginalApply(candidate))
				switch fault {
				case "unrelated-body": candidate.Get("tail").Model().GetText().Text = "not this operation"
				case "canonical-detail": candidate.SetDetail(bundle.RelationKeyName, domain.String("not this operation"))
				case "parent-changed": document.Pick("tail").Model().BackgroundColor = "concurrent original change"
				}
				_, _, err = state.ApplyManagedTableRowHeaderState("space", candidate, true, effect)
				require.ErrorIs(t, err, state.ErrManagedTableEffect)
			}
			for id, old := range before {
				if fault == "parent-changed" && id == "tail" { old = proto.Clone(old).(*model.Block); old.BackgroundColor = "concurrent original change" }
				require.True(t, proto.Equal(old, document.Pick(id).Model()), "refusal changed original %s", id)
			}
			require.Empty(t, document.GetChanges())
		})
	}
}
