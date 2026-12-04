//go:build pinkha_loaded_account_witness

package table

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"reflect"
	"testing"

	"github.com/gogo/protobuf/proto"
	"github.com/gogo/protobuf/types"

	"github.com/anyproto/anytype-heart/core/block/editor/state"
	"github.com/anyproto/anytype-heart/core/block/simple"
	"github.com/anyproto/anytype-heart/core/block/simple/base"
	"github.com/anyproto/anytype-heart/pkg/lib/pb/model"
	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
)

// All unimplemented Doc methods would panic through the nil embedded interface.
// The production path must use only RootId and Pick, even for unrelated blocks.
type managedPickOnlyDoc struct {
	state.Doc
	root   string
	blocks map[string]simple.Block
	picks  int
}

func (d *managedPickOnlyDoc) RootId() string { return d.root }
func (d *managedPickOnlyDoc) Pick(id string) simple.Block {
	d.picks++
	return d.blocks[id]
}

func managedSnapshotFixture() *managedPickOnlyDoc {
	models := []*model.Block{
		{Id: "object", ChildrenIds: []string{"table", "unrelated"}},
		{Id: "table", ChildrenIds: []string{"columns", "rows"}, Content: &model.BlockContentOfTable{Table: &model.BlockContentTable{}}},
		{Id: "columns", ChildrenIds: []string{"c1", "c2"}, Content: &model.BlockContentOfLayout{Layout: &model.BlockContentLayout{Style: model.BlockContentLayout_TableColumns}}},
		{Id: "rows", ChildrenIds: []string{"r1", "r2"}, Content: &model.BlockContentOfLayout{Layout: &model.BlockContentLayout{Style: model.BlockContentLayout_TableRows}}},
		{Id: "c1", Content: &model.BlockContentOfTableColumn{TableColumn: &model.BlockContentTableColumn{}}},
		{Id: "c2", Content: &model.BlockContentOfTableColumn{TableColumn: &model.BlockContentTableColumn{}}},
		{Id: "r1", ChildrenIds: []string{"r1-c2"}, Content: &model.BlockContentOfTableRow{TableRow: &model.BlockContentTableRow{IsHeader: true}}},
		{Id: "r2", Content: &model.BlockContentOfTableRow{TableRow: &model.BlockContentTableRow{}}},
		{Id: "r1-c2", BackgroundColor: "preserved-cell-color", Content: &model.BlockContentOfText{Text: &model.BlockContentText{Text: "original native cell"}}},
		{Id: "unrelated", BackgroundColor: "preserved-unrelated-color", Fields: &types.Struct{Fields: map[string]*types.Value{"opaque-native-key": {Kind: &types.Value_StringValue{StringValue: "keep exactly"}}}}},
	}
	d := &managedPickOnlyDoc{root: "object", blocks: make(map[string]simple.Block)}
	for _, m := range models {
		d.blocks[m.Id] = base.NewBase(m)
	}
	return d
}

func TestManagedTableSnapshotPureSparseCapture(t *testing.T) {
	d := managedSnapshotFixture()
	before := make(map[string]*model.Block)
	for id, b := range d.blocks {
		before[id] = proto.Clone(b.Model()).(*model.Block)
	}
	got, err := CaptureManagedTableSnapshot(context.Background(), d, "table")
	if err != nil || !got.Supported || got.Topology == nil {
		t.Fatalf("original sparse table refused: %+v, %v", got, err)
	}
	if d.picks != len(d.blocks) || len(got.Blocks) != len(d.blocks) {
		t.Fatal("capture did not visit each original reachable block exactly once")
	}
	if !reflect.DeepEqual(got.Topology.ColumnIDs, []string{"c1", "c2"}) ||
		len(got.Topology.Rows) != 2 || !got.Topology.Rows[0].IsHeader ||
		!reflect.DeepEqual(got.Topology.Rows[0].Cells, []contract.Cell{{ID: "r1-c2", ColumnID: "c2"}}) ||
		got.Topology.Rows[1].Cells == nil || len(got.Topology.Rows[1].Cells) != 0 {
		t.Fatal("sparse native topology was filled, reordered or changed:", got.Topology)
	}
	for _, row := range got.Blocks {
		var detached model.Block
		if err := detached.Unmarshal(row.ModelProto); err != nil {
			t.Fatal(err)
		}
		sum := sha256.Sum256(row.ModelProto)
		if row.ModelSHA256 != hex.EncodeToString(sum[:]) || !proto.Equal(&detached, before[row.ID]) {
			t.Fatal("detached native fields changed:", row.ID)
		}
		if !proto.Equal(d.blocks[row.ID].Model(), before[row.ID]) {
			t.Fatal("capture mutated original state:", row.ID)
		}
	}
	// Returned byte and child slices cannot mutate the original model.
	got.Blocks[0].ModelProto[0] ^= 0xff
	got.Blocks[0].ChildrenIDs[0] = "foreign"
	if !proto.Equal(d.blocks["object"].Model(), before["object"]) {
		t.Fatal("response aliases live native state")
	}
}

func TestManagedTableSnapshotRejectsInvalidGraph(t *testing.T) {
	cases := []struct {
		name     string
		mutate   func(*managedPickOnlyDoc)
		expected error
	}{
		{"cycle", func(d *managedPickOnlyDoc) { d.blocks["r1-c2"].Model().ChildrenIds = []string{"object"} }, contract.ErrTopology},
		{"missing", func(d *managedPickOnlyDoc) { delete(d.blocks, "c2") }, contract.ErrTopology},
		{"duplicate-parent", func(d *managedPickOnlyDoc) { d.blocks["r2"].Model().ChildrenIds = []string{"r1-c2"} }, contract.ErrTopology},
		{"wrong-native-id", func(d *managedPickOnlyDoc) { d.blocks["c2"].Model().Id = "other" }, contract.ErrTopology},
		{"wrong-cell-membership", func(d *managedPickOnlyDoc) {
			d.blocks["r2"].Model().ChildrenIds = []string{"r1-c2"}
			d.blocks["r1"].Model().ChildrenIds = nil
		}, contract.ErrTopology},
		{"too-deep", func(d *managedPickOnlyDoc) {
			previous := d.blocks["unrelated"].Model()
			for i := 0; i <= contract.MaximumDepth; i++ {
				id := string(rune('A'+i)) + "-depth"
				next := &model.Block{Id: id}
				previous.ChildrenIds = []string{id}
				d.blocks[id] = base.NewBase(next)
				previous = next
			}
		}, contract.ErrBounds},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			d := managedSnapshotFixture()
			tc.mutate(d)
			if _, err := CaptureManagedTableSnapshot(context.Background(), d, "table"); !errors.Is(err, tc.expected) {
				t.Fatal("invalid graph was accepted:", err)
			}
		})
	}
	canceled, cancel := context.WithCancel(context.Background())
	cancel()
	if _, err := CaptureManagedTableSnapshot(canceled, managedSnapshotFixture(), "table"); !errors.Is(err, context.Canceled) {
		t.Fatal("canceled capture accepted:", err)
	}
}

func TestManagedTableSnapshotPreservesUnsupportedKnownFields(t *testing.T) {
	d := managedSnapshotFixture()
	// An original div layout would be destructured by NewTable. The read keeps
	// the exact graph and declines the typed projection instead.
	d.blocks["rows"].Model().GetLayout().Style = model.BlockContentLayout_Div
	before := proto.Clone(d.blocks["rows"].Model()).(*model.Block)
	got, err := CaptureManagedTableSnapshot(context.Background(), d, "table")
	if err != nil || got.Supported || got.Topology != nil || got.UnsupportedReason != "table-layout-not-supported" {
		t.Fatalf("unsupported valid graph lost its read-only boundary: %+v %v", got, err)
	}
	if len(got.Blocks) != len(d.blocks) || !proto.Equal(before, d.blocks["rows"].Model()) {
		t.Fatal("unsupported native graph was normalized or discarded")
	}
	for _, row := range got.Blocks {
		if row.ID == "unrelated" {
			var decoded model.Block
			if err := decoded.Unmarshal(row.ModelProto); err != nil || !proto.Equal(&decoded, d.blocks[row.ID].Model()) {
				t.Fatal("unrelated known native fields were discarded:", err)
			}
			return
		}
	}
	t.Fatal("unrelated reachable block was not retained")
}
