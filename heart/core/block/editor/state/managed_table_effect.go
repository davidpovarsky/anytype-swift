package state

import (
	"errors"
	"reflect"
	"slices"
	"strings"

	"github.com/gogo/protobuf/proto"
	"github.com/gogo/protobuf/types"

	"github.com/anyproto/anytype-heart/core/block/simple"
	simpletable "github.com/anyproto/anytype-heart/core/block/simple/table"
	"github.com/anyproto/anytype-heart/core/block/undo"
	"github.com/anyproto/anytype-heart/core/domain"
	"github.com/anyproto/anytype-heart/pb"
	"github.com/anyproto/anytype-heart/pkg/lib/pb/model"
	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
)

var ErrManagedTableEffect = errors.New("Heart table: unsupported or changed row-header effects; retain read-only")

// ManagedTableRowHeaderEffect is a comparison-only, single original child
// State fence. It grants no account, session, ACL or persistence authority.
// None of its detached models is ever installed into a State.
type ManagedTableRowHeaderEffect struct {
	parent, candidate *State
	before, expected map[string]*model.Block
	parentMeta managedTableMetadata
	preparedLocal *types.Struct
	rowID, rowsID string
	isHeader bool
	prepared, consumed bool
}

type managedTableMetadata struct {
	root, unique, change, integration, group string
	version uint32
	changeType domain.ChangeType
	created int64
	noObjectType bool
	objectTypes []domain.TypeKey
	details, local, store *types.Struct
	relations *model.SmartBlockSnapshotBase
	changes *pb.Change
}

// CaptureManagedTableRowHeaderEffect must precede NewState and RowSetHeader.
// It uses Pick over the complete original graph, never the mutating NewTable,
// Normalize, State.Copy or the hole-skipping Iterate for admission.
func CaptureManagedTableRowHeaderEffect(parent *State, capture contract.IntentCapture) (*ManagedTableRowHeaderEffect, error) {
	if parent == nil || parent.parent != nil || parent.rootId == "" || parent.rootId != capture.ObjectID || !managedTableOpaqueStateEmpty(parent) {
		return nil, ErrManagedTableEffect
	}
	operation, err := contract.DecodeRowHeaderOperation(capture.OperationBytes)
	if err != nil { return nil, err }
	comparisons, err := contract.DecodeOriginalModelComparisons(capture.ModelComparisons)
	if err != nil { return nil, err }
	models, parents, err := managedTableModels(parent)
	if err != nil { return nil, err }
	if len(parent.blocks) != len(models) || len(comparisons) != len(models) { return nil, ErrManagedTableEffect }
	for _, comparison := range comparisons {
		if parents[comparison.ID] != comparison.ParentID || !proto.Equal(models[comparison.ID], comparison.Model) { return nil, ErrManagedTableEffect }
	}
	table := models[capture.TableID]
	if table == nil || table.GetTable() == nil || len(table.ChildrenIds) != 2 { return nil, ErrManagedTableEffect }
	columns, rows := models[table.ChildrenIds[0]], models[table.ChildrenIds[1]]
	if columns == nil || rows == nil || columns.GetLayout() == nil || rows.GetLayout() == nil ||
		columns.GetLayout().Style != model.BlockContentLayout_TableColumns || rows.GetLayout().Style != model.BlockContentLayout_TableRows ||
		len(columns.ChildrenIds) == 0 || len(rows.ChildrenIds) == 0 { return nil, ErrManagedTableEffect }
	columnSet := map[string]bool{}
	for _, id := range columns.ChildrenIds {
		column := models[id]
		if column == nil || column.GetTableColumn() == nil || len(column.ChildrenIds) != 0 { return nil, ErrManagedTableEffect }
		columnSet[id] = true
	}
	seenRegular, foundRow := false, false
	for _, id := range rows.ChildrenIds {
		row := models[id]
		if row == nil || row.GetTableRow() == nil { return nil, ErrManagedTableEffect }
		if row.GetTableRow().IsHeader && seenRegular { return nil, ErrManagedTableEffect }
		if !row.GetTableRow().IsHeader { seenRegular = true }
		if id == operation.RowID { foundRow = true }
		for _, cellID := range row.ChildrenIds {
			// Original simple/table.TableCellSeparator is "-"; preserve the
			// exact native identifier, including sparse absent cells.
			parts := strings.SplitN(cellID, simpletable.TableCellSeparator, 2)
			cell := models[cellID]
			if len(parts) != 2 || parts[0] != id || !columnSet[parts[1]] || cell == nil || cell.GetText() == nil || len(cell.ChildrenIds) != 0 { return nil, ErrManagedTableEffect }
		}
	}
	if !foundRow || models[operation.RowID].GetTableRow().IsHeader == operation.IsHeader { return nil, ErrManagedTableEffect }
	for _, id := range []string{capture.TableID, rows.Id, operation.RowID} {
		if restrictions := models[id].Restrictions; restrictions != nil && restrictions.Edit { return nil, ErrManagedTableEffect }
	}
	// A header already outside the original root's first position would cause
	// normalizeTree to move unrelated data. Do not attempt that repair here.
	if _, present := models[HeaderLayoutID]; present && (len(models[parent.rootId].ChildrenIds) == 0 || models[parent.rootId].ChildrenIds[0] != HeaderLayoutID) { return nil, ErrManagedTableEffect }
	before, expected := map[string]*model.Block{}, map[string]*model.Block{}
	for id, block := range models {
		before[id] = proto.Clone(block).(*model.Block)
		expected[id] = proto.Clone(block).(*model.Block)
	}
	expected[operation.RowID].GetTableRow().IsHeader = operation.IsHeader
	var headers, regular []string
	for _, id := range rows.ChildrenIds {
		if expected[id].GetTableRow().IsHeader { headers = append(headers, id) } else { regular = append(regular, id) }
	}
	expected[rows.Id].ChildrenIds = append(headers, regular...)
	return &ManagedTableRowHeaderEffect{parent: parent, before: before, expected: expected,
		parentMeta: captureManagedTableMetadata(parent), rowID: operation.RowID, rowsID: rows.Id, isHeader: operation.IsHeader}, nil
}

// CheckOriginalCommand binds only the child changed by the original
// RowSetHeader. Other copied blocks, metadata edits or replacement drafts refuse.
func (effect *ManagedTableRowHeaderEffect) CheckOriginalCommand(candidate *State) error {
	if effect == nil || effect.candidate != nil || candidate == nil || candidate.parent != effect.parent || len(candidate.blocks) != 2 || candidate.blocks[effect.rowID] == nil || candidate.blocks[effect.rowsID] == nil {
		return ErrManagedTableEffect
	}
	effect.candidate = candidate
	if err := effect.requireCandidate(candidate, false); err != nil { return err }
	if !proto.Equal(candidate.LocalDetails().ToProto(), effect.parentMeta.local) { return ErrManagedTableEffect }
	return nil
}

// PrepareOriginalApply is after the original native derived-detail callbacks,
// but before normalize/Diff/merge. The caller has already admitted the exact
// native provider types and the finite permitted local-detail delta.
func (effect *ManagedTableRowHeaderEffect) PrepareOriginalApply(candidate *State) error {
	if effect == nil || effect.prepared || effect.consumed || effect.candidate != candidate { return ErrManagedTableEffect }
	if err := effect.requireCandidate(candidate, false); err != nil { return err }
	effect.preparedLocal = cloneManagedStruct(candidate.LocalDetails().ToProto())
	effect.prepared = true
	return nil
}

func ApplyManagedTableRowHeaderState(spaceID string, candidate *State, withLayouts bool, effect *ManagedTableRowHeaderEffect) ([]simple.EventMessage, undo.Action, error) {
	if effect == nil || effect.consumed || !effect.prepared || effect.candidate != candidate { return nil, undo.Action{}, ErrManagedTableEffect }
	effect.consumed = true
	return candidate.applyWithManagedTableEffect(spaceID, false, false, withLayouts, effect)
}

func (effect *ManagedTableRowHeaderEffect) requireCandidate(candidate *State, changesPrepared bool) error {
	if effect == nil || candidate == nil || candidate != effect.candidate || candidate.parent != effect.parent || candidate.parent.parent != nil ||
		!effect.parentMeta.matches(effect.parent) || !managedTableOpaqueStateEmpty(candidate) ||
		candidate.rootId != effect.parent.rootId || candidate.uniqueKeyInternal != effect.parent.uniqueKeyInternal ||
		candidate.migrationVersion != effect.parent.migrationVersion || candidate.noObjectType != effect.parent.noObjectType ||
		candidate.originalCreatedTimestamp != effect.parent.originalCreatedTimestamp || candidate.changeId != "" || candidate.integrationName != "" || candidate.groupId != "" ||
		candidate.changeType != domain.ChangeTypeUserChange || !slices.Equal(candidate.ObjectTypeKeys(), effect.parent.ObjectTypeKeys()) ||
		!proto.Equal(candidate.Details().ToProto(), effect.parentMeta.details) ||
		!proto.Equal(&model.SmartBlockSnapshotBase{RelationLinks: candidate.PickRelationLinks()}, effect.parentMeta.relations) ||
		(!changesPrepared && len(candidate.changes) != 0) { return ErrManagedTableEffect }
	if effect.prepared && !proto.Equal(candidate.LocalDetails().ToProto(), effect.preparedLocal) { return ErrManagedTableEffect }
	if err := effect.requireModels(effect.parent, effect.before); err != nil { return err }
	return effect.requireModels(candidate, effect.expected)
}

func (effect *ManagedTableRowHeaderEffect) requireModels(document *State, expected map[string]*model.Block) error {
	models, _, err := managedTableModels(document)
	if err != nil || len(models) != len(expected) { return ErrManagedTableEffect }
	for id, block := range models { if !proto.Equal(block, expected[id]) { return ErrManagedTableEffect } }
	for id, block := range document.blocks {
		if block == nil || models[id] == nil || block.Model() != models[id] { return ErrManagedTableEffect }
	}
	return nil
}

// The exact existing Diff methods run on detached original Copy results. This
// prevents Base.Diff's nil-Restrictions initialization from touching live models
// before the veto. Neither copy is ever installed in candidate or parent.
func (effect *ManagedTableRowHeaderEffect) comparisonDiff(spaceID string, original, current simple.Block) ([]simple.EventMessage, error) {
	if original == nil || current == nil { return nil, ErrManagedTableEffect }
	left, right := original.Copy(), current.Copy()
	if left == nil || right == nil || left.Model() == original.Model() || right.Model() == current.Model() ||
		!proto.Equal(left.Model(), original.Model()) || !proto.Equal(right.Model(), current.Model()) { return nil, ErrManagedTableEffect }
	return left.Diff(spaceID, right)
}

func (effect *ManagedTableRowHeaderEffect) beforeMerge(candidate *State, messages []simple.EventMessage) error {
	if err := effect.requireCandidate(candidate, true); err != nil { return err }
	rowEvents, orderEvents := 0, 0
	wantOrder := !slices.Equal(effect.before[effect.rowsID].ChildrenIds, effect.expected[effect.rowsID].ChildrenIds)
	for _, message := range messages {
		if message.Virtual || message.Msg == nil { return ErrManagedTableEffect }
		if row := message.Msg.GetBlockSetTableRow(); row != nil {
			if row.Id != effect.rowID || row.IsHeader == nil || row.IsHeader.Value != effect.isHeader { return ErrManagedTableEffect }
			rowEvents++
		} else if children := message.Msg.GetBlockSetChildrenIds(); children != nil {
			if children.Id != effect.rowsID || !slices.Equal(children.ChildrenIds, effect.expected[effect.rowsID].ChildrenIds) { return ErrManagedTableEffect }
			orderEvents++
		} else { return ErrManagedTableEffect }
	}
	if rowEvents != 1 || (wantOrder && orderEvents != 1) || (!wantOrder && orderEvents != 0) || len(candidate.changes) == 0 || len(candidate.changes) > len(effect.expected)+1 { return ErrManagedTableEffect }
	updates := 0
	for _, change := range candidate.changes {
		if change == nil { return ErrManagedTableEffect }
		if update := change.GetBlockUpdate(); update != nil {
			if len(update.Events) != 1 || update.Events[0] == nil || update.Events[0].GetBlockSetTableRow() == nil ||
				!proto.Equal(update.Events[0].GetBlockSetTableRow(), &pb.EventBlockSetTableRow{Id: effect.rowID, IsHeader: &pb.EventBlockSetTableRowIsHeader{Value: effect.isHeader}}) { return ErrManagedTableEffect }
			updates++
		} else if move := change.GetBlockMove(); move != nil {
			if !wantOrder || len(move.Ids) == 0 || !slices.Contains(effect.before[effect.rowsID].ChildrenIds, move.TargetId) ||
				(move.Position != model.Block_Top && move.Position != model.Block_Bottom) { return ErrManagedTableEffect }
			for _, id := range move.Ids { if !slices.Contains(effect.before[effect.rowsID].ChildrenIds, id) { return ErrManagedTableEffect } }
		} else { return ErrManagedTableEffect }
	}
	if updates != 1 { return ErrManagedTableEffect }
	return nil
}

func managedTableModels(document *State) (map[string]*model.Block, map[string]string, error) {
	if document == nil || document.rootId == "" { return nil, nil, ErrManagedTableEffect }
	type visit struct { id, parent string; depth int }
	stack := []visit{{id: document.rootId}}
	models, parents, total := map[string]*model.Block{}, map[string]string{}, 0
	for len(stack) != 0 {
		next := stack[len(stack)-1]; stack = stack[:len(stack)-1]
		if next.depth > 64 || len(models) >= 4096 || models[next.id] != nil { return nil, nil, ErrManagedTableEffect }
		block := document.Pick(next.id)
		if block == nil || block.Model() == nil || block.Model().Id != next.id || !managedTableOriginalBlock(block) { return nil, nil, ErrManagedTableEffect }
		m := block.Model()
		if m.Size() > 256<<10 || total > (4<<20)-m.Size() || len(m.ChildrenIds) > 4096 { return nil, nil, ErrManagedTableEffect }
		total += m.Size()
		if err := contract.ValidateOriginalBlockModel(m); err != nil { return nil, nil, err }
		if m.GetDataview() != nil || m.GetFile() != nil { return nil, nil, ErrManagedTableEffect }
		if m.GetTableRow() == nil && (m.GetLayout() == nil || (m.GetLayout().Style != model.BlockContentLayout_TableRows && m.GetLayout().Style != model.BlockContentLayout_TableColumns)) && len(m.ChildrenIds) > maxChildrenThreshold { return nil, nil, ErrManagedTableEffect }
		models[next.id], parents[next.id] = m, next.parent
		if len(stack)+len(m.ChildrenIds) > 4096 { return nil, nil, ErrManagedTableEffect }
		for i := len(m.ChildrenIds)-1; i >= 0; i-- { stack = append(stack, visit{id: m.ChildrenIds[i], parent: next.id, depth: next.depth+1}) }
	}
	return models, parents, nil
}

func managedTableOriginalBlock(block simple.Block) bool {
	actual := reflect.TypeOf(block)
	if actual == nil || actual.Kind() != reflect.Pointer || reflect.ValueOf(block).IsNil() { return false }
	actual = actual.Elem()
	switch actual.PkgPath()+"."+actual.Name() {
	case "github.com/anyproto/anytype-heart/core/block/simple/base.Base",
		"github.com/anyproto/anytype-heart/core/block/simple/text.Text",
		"github.com/anyproto/anytype-heart/core/block/simple/text.textDetails",
		"github.com/anyproto/anytype-heart/core/block/simple/table.rowBlock",
		"github.com/anyproto/anytype-heart/core/block/editor/table.block": return true
	default: return false
	}
}

func managedTableOpaqueStateEmpty(s *State) bool {
	return s != nil && len(s.changes) <= 4096 && (&pb.Change{Content: s.changes}).Size() <= 10<<20 && len(s.PickRelationLinks()) <= 4096 &&
		s.Details().Len() <= 4096 && s.LocalDetails().Len() <= 4096 && s.Details().ToProto().Size() <= 4<<20 && s.LocalDetails().ToProto().Size() <= 4<<20 &&
		len(s.newIds) == 0 && s.fileInfo.FileId == "" && len(s.fileInfo.EncryptionKeys) == 0 && len(s.fileKeys) == 0 &&
		len(s.notifications) == 0 && len(s.deviceStore) == 0 && (s.store == nil || proto.Equal(s.store, &types.Struct{})) &&
		len(s.storeKeyRemoved) == 0 && len(s.storeLastChangeIdByPath) == 0 && len(s.changesStructureIgnoreIds) == 0 && s.parentIdx == nil
}

func cloneManagedStruct(value *types.Struct) *types.Struct {
	if value == nil { return nil }
	return proto.Clone(value).(*types.Struct)
}

func captureManagedTableMetadata(s *State) managedTableMetadata {
	return managedTableMetadata{root: s.rootId, unique: s.uniqueKeyInternal, change: s.changeId, integration: s.integrationName, group: s.groupId,
		version: s.migrationVersion, changeType: s.changeType, created: s.originalCreatedTimestamp, noObjectType: s.noObjectType,
		objectTypes: append([]domain.TypeKey(nil), s.ObjectTypeKeys()...), details: cloneManagedStruct(s.Details().ToProto()), local: cloneManagedStruct(s.LocalDetails().ToProto()), store: cloneManagedStruct(s.store),
		relations: proto.Clone(&model.SmartBlockSnapshotBase{RelationLinks: s.PickRelationLinks()}).(*model.SmartBlockSnapshotBase),
		changes: proto.Clone(&pb.Change{Content: s.changes}).(*pb.Change)}
}

func (m managedTableMetadata) matches(s *State) bool {
	return managedTableOpaqueStateEmpty(s) && s.rootId == m.root && s.uniqueKeyInternal == m.unique && s.changeId == m.change && s.integrationName == m.integration && s.groupId == m.group &&
		s.migrationVersion == m.version && s.changeType == m.changeType && s.originalCreatedTimestamp == m.created && s.noObjectType == m.noObjectType && slices.Equal(s.ObjectTypeKeys(), m.objectTypes) &&
		proto.Equal(s.Details().ToProto(), m.details) && proto.Equal(s.LocalDetails().ToProto(), m.local) && proto.Equal(s.store, m.store) &&
		proto.Equal(&model.SmartBlockSnapshotBase{RelationLinks: s.PickRelationLinks()}, m.relations) && proto.Equal(&pb.Change{Content: s.changes}, m.changes)
}

// CaptureManagedTableModelComparisons uses only the existing bounded Pick walk.
// It neither creates a child nor normalizes/copies the live document.
func CaptureManagedTableModelComparisons(document *State) ([]byte, error) {
	if document == nil || document.parent != nil || !managedTableOpaqueStateEmpty(document) { return nil, ErrManagedTableEffect }
	models, parents, err := managedTableModels(document)
	if err != nil { return nil, err }
	if len(document.blocks) != len(models) { return nil, ErrManagedTableEffect }
	return contract.EncodeOriginalModelComparisons(models, parents)
}

// VerifyManagedTableRecordEffect compares ONE signed record with its exact
// retained complete preimage. It uses the original native ApplyChange for the
// ordered row/move semantics on detached original blocks. No model is installed
// in a loaded owner, and no NewState/Normalize/ApplyState/provider is invoked.
// The caller must first validate the signed history, raw wire and exact intent.
func VerifyManagedTableRecordEffect(capture contract.IntentCapture, change *pb.Change) (*ManagedTableRowHeaderEffect, error) {
	if change == nil || change.Snapshot != nil || len(change.FileKeys) != 0 || change.IntegrationName != "" ||
		change.ChangeType != domain.ChangeTypeUserChange.Raw() || len(change.Content) == 0 || len(change.Content) > 4097 { return nil, ErrManagedTableEffect }
	comparisons, err := contract.DecodeOriginalModelComparisons(capture.ModelComparisons)
	if err != nil { return nil, err }
	blocks := make(map[string]simple.Block, len(comparisons))
	for _, comparison := range comparisons {
		// The original constructor must receive the existing nonempty native ID;
		// its missing-ID allocation branch is never eligible here.
		if comparison.Model == nil || comparison.ID == "" || comparison.Model.Id != comparison.ID { return nil, ErrManagedTableEffect }
		blocks[comparison.ID] = simple.New(proto.Clone(comparison.Model).(*model.Block))
	}
	detached, ok := NewDoc(capture.ObjectID, blocks).(*State)
	if !ok { return nil, ErrManagedTableEffect }
	effect, err := CaptureManagedTableRowHeaderEffect(detached, capture)
	if err != nil { return nil, err }
	updates := 0
	wantOrder := !slices.Equal(effect.before[effect.rowsID].ChildrenIds, effect.expected[effect.rowsID].ChildrenIds)
	for _, content := range change.Content {
		if content == nil { return nil, ErrManagedTableEffect }
		if update := content.GetBlockUpdate(); update != nil {
			if len(update.Events) != 1 || update.Events[0] == nil ||
				update.Events[0].SpaceId != capture.SpaceID ||
				!proto.Equal(update.Events[0].GetBlockSetTableRow(), &pb.EventBlockSetTableRow{Id: effect.rowID, IsHeader: &pb.EventBlockSetTableRowIsHeader{Value: effect.isHeader}}) { return nil, ErrManagedTableEffect }
			updates++
		} else if move := content.GetBlockMove(); move != nil {
			if !wantOrder || len(move.Ids) == 0 || !slices.Contains(effect.before[effect.rowsID].ChildrenIds, move.TargetId) ||
				(move.Position != model.Block_Top && move.Position != model.Block_Bottom) { return nil, ErrManagedTableEffect }
			seen := map[string]bool{}
			for _, id := range move.Ids {
				if seen[id] || id == move.TargetId || !slices.Contains(effect.before[effect.rowsID].ChildrenIds, id) { return nil, ErrManagedTableEffect }
				seen[id] = true
			}
		} else { return nil, ErrManagedTableEffect }
	}
	if updates != 1 { return nil, ErrManagedTableEffect }
	// Strict original application returns an error instead of ignoring invalid
	// moves. A valid but wrongly ordered move list also fails full-map equality.
	if err = detached.ApplyChange(change.Content...); err != nil { return nil, err }
	if err = effect.requireModels(detached, effect.expected); err != nil { return nil, err }
	return effect, nil
}

// MatchesCurrentModels is independent of historical record qualification. A
// later edit may make this false without erasing the earlier signed effect.
func (effect *ManagedTableRowHeaderEffect) MatchesCurrentModels(document *State) bool {
	return effect != nil && document != nil && document.parent == nil && effect.requireModels(document, effect.expected) == nil
}
