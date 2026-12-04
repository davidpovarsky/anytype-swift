package sourceimpl

import (
	"testing"

	"github.com/gogo/protobuf/proto"
	"github.com/gogo/protobuf/types"
	"github.com/stretchr/testify/require"

	"github.com/anyproto/anytype-heart/pb"
	"github.com/anyproto/anytype-heart/pkg/lib/pb/model"
	"github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
)

func TestManagedTableMetadataVetoUsesOriginalNativeCodec(t *testing.T) {
	text := func(v string) *types.Value { return &types.Value{Kind: &types.Value_StringValue{StringValue: v}} }
	list := func(v ...*types.Value) *types.Value { return &types.Value{Kind: &types.Value_ListValue{ListValue: &types.ListValue{Values: v}}} }
	cases := []struct { name string; value *types.Value; supported bool }{
		{"native-string-list", list(text("one"), text("two")), true},
		{"native-map", &types.Value{Kind: &types.Value_StructValue{StructValue: &types.Struct{Fields: map[string]*types.Value{"a": text("one"), "b": list(text("two"))}}}}, true},
		{"mixed-list-would-drop-values", list(text("one"), &types.Value{Kind: &types.Value_NumberValue{NumberValue: 2}}), false},
		{"bool-list-would-coerce", list(&types.Value{Kind: &types.Value_BoolValue{BoolValue: true}}), false},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			for _, change := range []*pb.Change{
				{Snapshot: &pb.ChangeSnapshot{Data: &model.SmartBlockSnapshotBase{Details: &types.Struct{Fields: map[string]*types.Value{"preserved": tc.value}}}}},
				{Content: []*pb.ChangeContent{{Value: &pb.ChangeContentValueOfDetailsSet{DetailsSet: &pb.ChangeDetailsSet{Key: "preserved", Value: tc.value}}}}},
			} {
				before := proto.Clone(change)
				err := requireOriginalMetadataCompatibility(change)
				if tc.supported { require.NoError(t, err) } else { require.ErrorIs(t, err, managedtablecontract.ErrCompatibility) }
				require.True(t, proto.Equal(before, change), "comparison must not repair or overwrite original metadata")
			}
		})
	}
	unknownType := &pb.Change{ChangeType: 1 << 31}
	require.ErrorIs(t, requireOriginalMetadataCompatibility(unknownType), managedtablecontract.ErrCompatibility)
	require.Equal(t, uint32(1 << 31), unknownType.ChangeType)
}
