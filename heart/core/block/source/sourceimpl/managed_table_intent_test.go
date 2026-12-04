package sourceimpl

import (
	"strings"
	"testing"
	"time"

	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree/mock_objecttree"
	"github.com/gogo/protobuf/proto"
	"github.com/stretchr/testify/require"
	"go.uber.org/mock/gomock"

	"github.com/anyproto/anytype-heart/core/block/editor/state"
	"github.com/anyproto/anytype-heart/core/block/source"
	"github.com/anyproto/anytype-heart/pb"
	"github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
)

func testManagedTableWireIntent() *pb.ManagedTableIntent {
	return &pb.ManagedTableIntent{
		Contract: managedtablecontract.RowHeaderContract, OperationId: strings.Repeat("a", 64),
		RequestSha256: make([]byte, 32), AccountId: "account", SpaceId: "space", ObjectId: "rootId",
		RootId: "rootId", ExpectedHeadIds: []string{"someHead"}, TableId: "table",
		OperationBytes: []byte(`{"kind":"set-existing-row-header","rowID":"row","isHeader":true}`),
	}
}

func TestManagedTableIntentNilWireAndManualConversion(t *testing.T) {
	// Exact pre-tag11 encoding: timestamp7/version3/type2/IntegrationName old.
	old := []byte{0x38, 7, 0x40, 3, 0x48, 2, 0x52, 3, 'o', 'l', 'd'}
	legacy := &pb.Change{Timestamp: 7, Version: 3, ChangeType: 2, IntegrationName: "old"}
	wire, err := legacy.Marshal()
	require.NoError(t, err)
	require.Equal(t, old, wire)
	for _, withSnapshot := range []bool{false, true} {
		change := changeWithSmallTextUpdate()
		if withSnapshot {
			change = changeWithBigSnapshot()
		}
		change.ManagedTableIntent = testManagedTableWireIntent()
		change.IntegrationName = "original integration"
		data, dataType, err := MarshalChange(change)
		require.NoError(t, err)
		for _, needSnapshot := range []bool{false, true} {
			decoded, err := unmarshalChange(&objecttree.Change{DataType: dataType}, data, needSnapshot)
			require.NoError(t, err)
			actual := decoded.(*pb.Change)
			require.True(t, proto.Equal(change.ManagedTableIntent, actual.ManagedTableIntent))
			require.Equal(t, change.IntegrationName, actual.IntegrationName)
			if !needSnapshot {
				require.Nil(t, actual.Snapshot, "tag4 stays deliberately omitted from ChangeNoSnapshot")
			}
		}
	}
	var decoded pb.ChangeNoSnapshot
	require.NoError(t, decoded.Unmarshal(old))
	require.Nil(t, decoded.ManagedTableIntent)
	require.Equal(t, "old", decoded.IntegrationName)
}

func TestManagedTableIntentBuildDoesNotStampLaterSnapshot(t *testing.T) {
	tree := mock_objecttree.NewMockObjectTree(gomock.NewController(t))
	tree.EXPECT().Heads().Return([]string{"someHead"}).AnyTimes()
	tree.EXPECT().Id().Return("rootId").AnyTimes()
	owner := &treeSource{ObjectTree: tree, id: "rootId"}
	st := state.NewDoc("rootId", nil).(*state.State)
	params := source.PushChangeParams{State: st, Changes: changeWithSmallTextUpdate().Content,
		Time: time.Unix(1700000000, 0), IntegrationName: "original", ManagedTableIntent: testManagedTableWireIntent()}
	first := owner.buildChange(params)
	require.True(t, proto.Equal(params.ManagedTableIntent, first.ManagedTableIntent))
	require.Nil(t, first.Snapshot)
	firstIntent := proto.Clone(first.ManagedTableIntent).(*pb.ManagedTableIntent)

	// The later forced snapshot must execute the original retained-key walk.
	// Feed its actual converter and callback both a prior snapshot and the
	// earlier intent-bearing content record; do not suppress IterateRoot.
	snapshotKey := &pb.ChangeFileKeys{Hash: "snapshot-file", Keys: map[string]string{"key": "snapshot-value"}}
	contentKey := &pb.ChangeFileKeys{Hash: "content-file", Keys: map[string]string{"key": "content-value"}}
	priorSnapshot := &pb.Change{Snapshot: &pb.ChangeSnapshot{FileKeys: []*pb.ChangeFileKeys{snapshotKey}}}
	priorContent := proto.Clone(first).(*pb.Change)
	priorContent.FileKeys = []*pb.ChangeFileKeys{contentKey}
	tree.EXPECT().IterateRoot(gomock.Any(), gomock.Any()).DoAndReturn(
		func(convert objecttree.ChangeConvertFunc, iterate objecttree.ChangeIterateFunc) error {
			require.NotNil(t, convert)
			require.NotNil(t, iterate)
			for _, prior := range []*pb.Change{priorSnapshot, priorContent} {
				data, dataType, err := MarshalChange(prior)
				require.NoError(t, err)
				change := &objecttree.Change{Data: data, DataType: dataType}
				change.Model, err = convert(change, data)
				require.NoError(t, err)
				require.True(t, iterate(change))
			}
			return nil
		}).Times(1)
	params.ManagedTableIntent = nil
	params.DoSnapshot = true
	later := owner.buildChange(params)
	require.NotNil(t, later.Snapshot)
	require.Equal(t, []*pb.ChangeFileKeys{snapshotKey, contentKey}, later.Snapshot.FileKeys)
	require.Nil(t, later.ManagedTableIntent)
	require.True(t, proto.Equal(firstIntent, first.ManagedTableIntent))
	require.Equal(t, "original", later.IntegrationName)
}
