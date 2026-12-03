package object

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"reflect"
	"unicode/utf8"
)

var ErrStructuralEditorTableUnsupported = errors.New("object: complete table source operation unsupported")

func OwnStructuralEditorTableOperation(op structural.CompleteTableOperation) (structural.CompleteTableOperation, []byte, error) {
	if op.Kind != "replace-source" || !structuralHistoryID(op.BlockID) ||
		!utf8.ValidString(op.SourceMarkdown) || !utf8.ValidString(op.ReplacementMarkdown) ||
		len(op.SourceMarkdown) > 65536 || len(op.ReplacementMarkdown) > 65536 ||
		structuralReservedMarker(op.SourceMarkdown) || structuralReservedMarker(op.ReplacementMarkdown) {
		return structural.CompleteTableOperation{}, nil, ErrStructuralEditorTableUnsupported
	}
	for _, source := range []string{op.SourceMarkdown, op.ReplacementMarkdown} {
		if _, err := structuralRichString(source, structural.DefaultLimits()); err != nil {
			return structural.CompleteTableOperation{}, nil, err
		}
	}
	raw, err := json.Marshal(op)
	if err != nil || len(raw) > migrationintent.StructuralEditorRichIntentBytes {
		return structural.CompleteTableOperation{}, nil, structural.ErrLimit
	}
	var value any
	if json.Unmarshal(raw, &value) != nil {
		return structural.CompleteTableOperation{}, nil, ErrStructuralEditorTableUnsupported
	}
	raw, err = json.Marshal(value)
	if err != nil || len(raw) > migrationintent.StructuralEditorRichIntentBytes {
		return structural.CompleteTableOperation{}, nil, structural.ErrLimit
	}
	return op, raw, nil
}

func structuralTableIntentOperation(raw []byte) (structural.CompleteTableOperation, error) {
	var op structural.CompleteTableOperation
	if len(raw) == 0 || len(raw) > migrationintent.StructuralEditorRichIntentBytes || json.Unmarshal(raw, &op) != nil {
		return op, ErrStructuralEditorTableUnsupported
	}
	owned, canonical, err := OwnStructuralEditorTableOperation(op)
	if err != nil || !bytes.Equal(raw, canonical) {
		return op, ErrStructuralEditorTableUnsupported
	}
	return owned, nil
}

type StructuralEditorTableSource struct {
	Window    *TorahQuoteAssociationRead
	Operation structural.CompleteTableOperation
	Group     structural.Group
}

func (o *Object) CaptureStructuralEditorTableSource(ctx context.Context, epochCID, projection string, parents []string,
	op structural.CompleteTableOperation, validator structural.TableSourceValidator, historyLimits StructuralHistoryLimits,
	seedLimits crdt.StructuralSeedLimits, limits structural.Limits) (*StructuralEditorTableSource, error) {
	owned, _, err := OwnStructuralEditorTableOperation(op)
	if err != nil {
		return nil, err
	}
	if validator == nil || !migrationintent.ValidID(projection) || len(parents) == 0 || len(parents) > limits.Parents {
		return nil, ErrStructuralEditorTableUnsupported
	}
	ownedParents := append([]string(nil), parents...)
	for i, id := range ownedParents {
		if !structuralHistoryID(id) || (i > 0 && ownedParents[i-1] >= id) {
			return nil, ErrStructuralEditorGroupChanged
		}
	}
	// The original complete capture owns one native read/ACL/frontier fence.
	captured, err := o.captureStructuralEditorGroupSource(ctx, epochCID, []string{owned.BlockID}, historyLimits, seedLimits, limits, completeRichEditorGroup)
	if err != nil {
		return nil, err
	}
	if captured == nil || captured.window == nil || captured.window.Editor == nil || captured.data == nil ||
		captured.window.Editor.ProjectionSHA256 != projection || !structuralHistorySameSet(captured.window.Editor.NativeFrontier, ownedParents) {
		return nil, ErrStructuralEditorGroupChanged
	}
	group, err := structuralTableGroup(captured.data, captured.window.Effects, epochCID, owned, validator, limits)
	if err != nil {
		return nil, err
	}
	if err = ctx.Err(); err != nil {
		return nil, err
	}
	return &StructuralEditorTableSource{Window: captured.window, Operation: owned, Group: group}, nil
}

func OwnStructuralEditorTableGroupRequest(request StructuralEditorGroupRequest, op structural.CompleteTableOperation,
	validator structural.TableSourceValidator) (StructuralEditorGroupRequest, error) {
	if validator == nil {
		return StructuralEditorGroupRequest{}, ErrStructuralEditorTableUnsupported
	}
	owned, err := OwnStructuralEditorGroupRequest(request)
	if err != nil {
		return StructuralEditorGroupRequest{}, err
	}
	_, intent, err := OwnStructuralEditorTableOperation(op)
	if err != nil {
		return StructuralEditorGroupRequest{}, err
	}
	owned.grammar, owned.richIntent, owned.tableValidator = completeTableEditorGroup, intent, validator
	return owned, nil
}

func (r *StructuralEditorGroupReceipt) CompleteTableRecordEvidence() bool {
	return r != nil && r.journalContract == migrationintent.StructuralEditorTableJournalContract &&
		r.Contract == StructuralEditorGroupRecordContract && r.Grammar == structural.EditorLifecycleDataVersion
}

func structuralTableGroup(data *structuralEditorLifecycleData, effects []structural.TorahQuoteEffect, epoch string,
	op structural.CompleteTableOperation, validator structural.TableSourceValidator, limits structural.Limits) (structural.Group, error) {
	bad := func() (structural.Group, error) { return structural.Group{}, ErrStructuralEditorTableUnsupported }
	if data == nil || data.materialization == nil || !data.fold.Checked.FinalStateAccepted || validator == nil {
		return bad()
	}
	if _, _, err := OwnStructuralEditorTableOperation(op); err != nil {
		return structural.Group{}, err
	}
	rows := data.fold.Checked.Projection.Rows
	protected, err := structuralEditorCompleteQuoteRows(rows, effects)
	if err != nil {
		return structural.Group{}, err
	}
	byBlock := map[string]structuralNativeEditorBlock{}
	for _, block := range data.materialization.blocks {
		byBlock[block.ID] = block
		if block.ParentID == op.BlockID {
			return bad()
		}
	}
	block, exists := byBlock[op.BlockID]
	if !exists || block.Type != "table" || block.Text.Raw != op.SourceMarkdown || len(block.Text.Marks) != 0 {
		return bad()
	}
	marked := map[string]bool{}
	for _, binding := range data.fold.Checked.Projection.Bindings {
		for _, id := range binding.Targets {
			marked[id] = true
		}
	}
	for id, count := block.ID, 0; id != ""; count++ {
		if count >= len(byBlock) {
			return bad()
		}
		ancestor, found := byBlock[id]
		if !found || marked[id] || structuralReservedMarker(ancestor.Text.Raw) || len(ancestor.Text.Marks) != 0 {
			return bad()
		}
		if _, owned := protected[id]; owned {
			return bad()
		}
		id = ancestor.ParentID
	}
	if err = validator(op.SourceMarkdown); err != nil {
		return structural.Group{}, err
	}
	if err = validator(op.ReplacementMarkdown); err != nil {
		return structural.Group{}, err
	}
	var row *structural.Row
	for i := range rows {
		if rows[i].ID == op.BlockID {
			row = &rows[i]
			break
		}
	}
	if row == nil {
		return bad()
	}
	field := structuralRichField("value", "text")
	before, found := row.Fields[field]
	oldRaw, err := structuralRichString(op.SourceMarkdown, limits)
	if err != nil {
		return structural.Group{}, err
	}
	if !found || !before.Present || !bytes.Equal(before.Value, oldRaw) {
		return bad()
	}
	replacement, err := structuralRichString(op.ReplacementMarkdown, limits)
	if err != nil {
		return structural.Group{}, err
	}
	guard, err := structuralRichGuard(*row, limits)
	if err != nil {
		return structural.Group{}, err
	}
	group := structural.Group{Epoch: epoch, Kind: structural.Edit, Guards: []structural.Guard{guard},
		Writes: []structural.Write{{ID: op.BlockID, Field: field, Present: true, Value: replacement}}}
	raw, err := json.Marshal(group)
	if err != nil || len(raw) > limits.GroupBytes {
		return structural.Group{}, structural.ErrLimit
	}
	return group, nil
}

// The new operation owns only one existing text field. Every other current
// row, lineage bit, field byte and writer (including unknown fields) is exact.
func structuralTablePreserves(before, after []structural.Row, group structural.Group, candidate string) bool {
	if len(before) != len(after) || len(group.Writes) != 1 {
		return false
	}
	rows := map[string]structural.Row{}
	for _, row := range after {
		if _, exists := rows[row.ID]; exists {
			return false
		}
		rows[row.ID] = row
	}
	write := group.Writes[0]
	for _, original := range before {
		row, found := rows[original.ID]
		if !found || row.ID != original.ID || row.OriginID != original.OriginID || row.BirthCID != original.BirthCID || row.Active != original.Active ||
			row.PermanentlyDeleted != original.PermanentlyDeleted || row.StateWriter != original.StateWriter || len(row.Fields) != len(original.Fields) {
			return false
		}
		for name, field := range original.Fields {
			actual, exists := row.Fields[name]
			if !exists {
				return false
			}
			if row.ID == write.ID && name == write.Field {
				if !actual.Present || actual.Writer != candidate || !bytes.Equal(actual.Value, write.Value) {
					return false
				}
			} else if actual.Present != field.Present || actual.Writer != field.Writer || !bytes.Equal(actual.Value, field.Value) {
				return false
			}
		}
	}
	return true
}

func structuralEditorTablePreflight(current *structuralEditorGroupCurrent, entry *migrationintent.PreparedStructuralEditorGroup,
	native *structuralEditorPreparedNative, request StructuralEditorGroupRequest) error {
	if current == nil || current.ctx == nil || current.data == nil || current.data.materialization == nil || native == nil || native.node.Editor == nil || request.tableValidator == nil {
		return ErrStructuralEditorGroupRecord
	}
	if err := current.ctx.Err(); err != nil {
		return err
	}
	op, err := structuralTableIntentOperation(entry.Intent)
	if err != nil {
		return err
	}
	epoch := current.epoch
	group, err := structural.ValidatePreparedEditorLifecycleNativeChange(epoch.manifest.Scope, epoch.epochCID, native.node.DataType, *native.node.Editor, request.Limits)
	if err != nil {
		return err
	}
	expected, err := structuralTableGroup(current.data, current.effects, epoch.epochCID, op, request.tableValidator, request.Limits)
	if err != nil {
		return err
	}
	a, err := structural.EncodeEditorLifecycleRecords(epoch.manifest.Scope, expected, request.Limits)
	if err != nil {
		return err
	}
	b, err := structural.EncodeEditorLifecycleRecords(epoch.manifest.Scope, group, request.Limits)
	if err != nil {
		return err
	}
	if !reflect.DeepEqual(a, b) {
		return ErrStructuralEditorTableUnsupported
	}
	future := *epoch
	future.nodes = append(append([]structural.NativeCausalNode(nil), epoch.nodes...), native.node)
	if err = torahQuoteVerifyInputWindow(current.ctx, &future, request.SeedLimits, request.Limits, native.node.ChangeID); err != nil {
		return err
	}
	validate := func(view structural.NativeStateView) error {
		if err := current.ctx.Err(); err != nil {
			return err
		}
		materialized, err := structuralMaterializeEditorData(epoch.seed, view.Rows, request.SeedLimits, request.Limits)
		if err != nil {
			return err
		}
		return structuralEditorLifecycleBindingAgreement(view, materialized, request.Limits)
	}
	fold, _, err := structural.BuildPreparedCompleteEditorProjectionBatch(structural.EditorLifecycleCheckpoint{Version: structural.EditorLifecycleDataVersion, Base: epoch.seed.cells.checkpoint}, epoch.nodes, epoch.prefix.history.Frontier, native.node, request.Limits, validate)
	if err != nil {
		return err
	}
	matched := 0
	for _, outcome := range fold.Editor.Checked.Projection.Outcomes {
		if outcome.ChangeID == entry.ChangeID {
			matched++
			if outcome.Status != structural.Applied || outcome.Code != "" {
				return &StructuralEditorGroupConflict{ChangeID: entry.ChangeID, Status: outcome.Status, Code: outcome.Code}
			}
		}
	}
	if matched != 1 || !fold.Editor.Checked.FinalStateAccepted {
		return ErrStructuralEditorViewUnavailable
	}
	if !reflect.DeepEqual(current.effects, fold.Effects) || !structuralTablePreserves(current.data.fold.Checked.Projection.Rows, fold.Editor.Checked.Projection.Rows, group, native.node.ChangeID) {
		return ErrStructuralEditorTableUnsupported
	}
	return current.ctx.Err()
}
