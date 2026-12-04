//go:build pinkha_loaded_account_witness

package table

import (
	"context"
	"crypto/sha256"
	"encoding/hex"

	"github.com/anyproto/anytype-heart/core/block/editor/state"
	"github.com/anyproto/anytype-heart/pkg/lib/pb/model"
	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
)

// CaptureManagedTableSnapshot is called under the original object lock. It
// reads only RootId and Pick. In particular NewTable, NewState, Normalize, Get,
// Iterate and Copy must not be substituted here: some mutate or skip holes.
// Returned protobuf bytes describe known native model fields, not unknown
// future wire fields and not a second canonical table representation.
func CaptureManagedTableSnapshot(ctx context.Context, doc state.Doc, tableID string) (contract.Snapshot, error) {
	result := contract.Snapshot{TableID: tableID, Blocks: []contract.NativeBlock{}}
	if ctx == nil || doc == nil || !contract.ValidIdentifier(tableID) {
		return result, contract.ErrTopology
	}
	result.RootBlockID = doc.RootId()
	if !contract.ValidIdentifier(result.RootBlockID) {
		return result, contract.ErrTopology
	}
	type pending struct {
		id, parent string
		depth      int
	}
	stack := []pending{{id: result.RootBlockID}}
	models := make(map[string]*model.Block)
	modelBytes := 0
	for len(stack) != 0 {
		if err := ctx.Err(); err != nil {
			return contract.Snapshot{}, err
		}
		next := stack[len(stack)-1]
		stack = stack[:len(stack)-1]
		if next.depth > contract.MaximumDepth || len(models) >= contract.MaximumNodes {
			return contract.Snapshot{}, contract.ErrBounds
		}
		if !contract.ValidIdentifier(next.id) {
			return contract.Snapshot{}, contract.ErrTopology
		}
		if _, exists := models[next.id]; exists {
			// Both cycles and multiple-parent ownership are rejected.
			return contract.Snapshot{}, contract.ErrTopology
		}
		block := doc.Pick(next.id)
		if block == nil || block.Model() == nil || block.Model().Id != next.id {
			return contract.Snapshot{}, contract.ErrTopology
		}
		native := block.Model()
		if len(native.ChildrenIds) > contract.MaximumNodes ||
			native.Size() > contract.MaximumBlockBytes {
			return contract.Snapshot{}, contract.ErrBounds
		}
		raw, err := native.Marshal()
		if err != nil {
			return contract.Snapshot{}, err
		}
		if len(raw) > contract.MaximumBlockBytes || modelBytes > contract.MaximumModelBytes-len(raw) {
			return contract.Snapshot{}, contract.ErrBounds
		}
		modelBytes += len(raw)
		digest := sha256.Sum256(raw)
		result.Blocks = append(result.Blocks, contract.NativeBlock{
			ID: next.id, ParentID: next.parent,
			ChildrenIDs: append([]string{}, native.ChildrenIds...),
			ModelProto:  raw, ModelSHA256: hex.EncodeToString(digest[:]),
		})
		models[next.id] = native
		if len(stack)+len(native.ChildrenIds) > contract.MaximumNodes {
			return contract.Snapshot{}, contract.ErrBounds
		}
		for i := len(native.ChildrenIds) - 1; i >= 0; i-- {
			stack = append(stack, pending{id: native.ChildrenIds[i], parent: next.id, depth: next.depth + 1})
		}
	}
	target := models[tableID]
	if target == nil {
		return contract.Snapshot{}, contract.ErrTopology
	}
	topology, reason, err := managedTableTopology(target, models)
	if err != nil {
		return contract.Snapshot{}, err
	}
	result.Topology, result.UnsupportedReason = topology, reason
	result.Supported = topology != nil
	return result, nil
}

func managedTableTopology(target *model.Block, models map[string]*model.Block) (*contract.Topology, string, error) {
	if target.GetTable() == nil || len(target.ChildrenIds) != 2 {
		return nil, "table-layout-not-supported", nil
	}
	columns := models[target.ChildrenIds[0]]
	rows := models[target.ChildrenIds[1]]
	if columns == nil || rows == nil {
		return nil, "", contract.ErrTopology
	}
	if columns.GetLayout() == nil || columns.GetLayout().GetStyle() != model.BlockContentLayout_TableColumns ||
		rows.GetLayout() == nil || rows.GetLayout().GetStyle() != model.BlockContentLayout_TableRows {
		return nil, "table-layout-not-supported", nil
	}
	result := &contract.Topology{
		ColumnsLayoutID: columns.Id, RowsLayoutID: rows.Id,
		ColumnIDs: append([]string{}, columns.ChildrenIds...), Rows: []contract.Row{},
	}
	columnSet := make(map[string]bool, len(columns.ChildrenIds))
	for _, id := range columns.ChildrenIds {
		column := models[id]
		if column == nil {
			return nil, "", contract.ErrTopology
		}
		if column.GetTableColumn() == nil || len(column.ChildrenIds) != 0 {
			return nil, "column-shape-not-supported", nil
		}
		columnSet[id] = true
	}
	for _, id := range rows.ChildrenIds {
		row := models[id]
		if row == nil {
			return nil, "", contract.ErrTopology
		}
		if row.GetTableRow() == nil {
			return nil, "row-shape-not-supported", nil
		}
		observed := contract.Row{ID: id, IsHeader: row.GetTableRow().GetIsHeader(), Cells: []contract.Cell{}}
		for _, cellID := range row.ChildrenIds {
			cell := models[cellID]
			if cell == nil {
				return nil, "", contract.ErrTopology
			}
			rowID, columnID, err := ParseCellID(cellID)
			if err != nil || rowID != id || !columnSet[columnID] || MakeCellID(rowID, columnID) != cellID {
				return nil, "", contract.ErrTopology
			}
			if cell.GetText() == nil || len(cell.ChildrenIds) != 0 {
				return nil, "cell-content-not-supported", nil
			}
			observed.Cells = append(observed.Cells, contract.Cell{ID: cellID, ColumnID: columnID})
		}
		result.Rows = append(result.Rows, observed)
	}
	return result, "", nil
}
