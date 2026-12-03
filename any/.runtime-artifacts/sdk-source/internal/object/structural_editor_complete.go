package object

import (
	"bytes"
	"context"
	"errors"
	"reflect"
	"strings"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/editorposition"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

var ErrStructuralEditorCompleteUnsupported = errors.New("object: complete-window editor operation unsupported")

type structuralEditorCapturedSource struct {
	source *StructuralEditorGroupSource
	window *TorahQuoteAssociationRead
	data *structuralEditorLifecycleData
}

type StructuralEditorCompleteSource struct {
	Window            *TorahQuoteAssociationRead
	Guards            []structural.Guard
	GuardLogicalBytes int
}

func (o *Object) CaptureStructuralEditorCompleteSource(ctx context.Context, epochCID string,
	rowIDs []string, historyLimits StructuralHistoryLimits, seedLimits crdt.StructuralSeedLimits,
	limits structural.Limits) (*StructuralEditorCompleteSource, error) {
	value, err := o.captureStructuralEditorGroupSource(ctx, epochCID, rowIDs, historyLimits, seedLimits, limits, completeWindowEditorGroup)
	if err != nil {
		return nil, err
	}
	if value == nil || value.source == nil || value.window == nil || !value.window.CompleteOperationClosureVerified {
		return nil, ErrStructuralEditorGroupSource
	}
	return &StructuralEditorCompleteSource{Window: value.window, Guards: value.source.Guards,
		GuardLogicalBytes: value.source.GuardLogicalBytes}, nil
}

// Admission is recovered from the CLOSED journal pair, never Grammar alone:
// original and complete-window reservations intentionally carry the same v2
// signed payload grammar. A different route cannot adopt the first envelope.
func structuralEditorAdmissionForEntry(entry *migrationintent.PreparedStructuralEditorGroup) (structuralEditorGroupGrammar, error) {
	if entry == nil {
		return originalEditorGroup, ErrStructuralEditorGroupRecord
	}
	for _, mode := range []structuralEditorGroupGrammar{originalEditorGroup, torahQuoteEditorGroup, completeWindowEditorGroup, completeRichEditorGroup, structuralManagedAssetAppend, structuralManagedAssetReference, completeTableEditorGroup, structuralRelationValueGroup} {
		if entry.Contract == mode.journalContract() && entry.Grammar == mode.dataVersion() {
			return mode, nil
		}
	}
	return originalEditorGroup, ErrStructuralEditorGroupRecord
}

// This private native-produced admission observation is DATA only. It is not a
// capability/lease and cannot replace any prepared/final native writer check.
func (r *StructuralEditorGroupReceipt) CompleteWindowRecordEvidence() bool {
	return r != nil && r.journalContract == migrationintent.StructuralEditorCompleteJournalContract &&
		r.Contract == StructuralEditorGroupRecordContract && r.Grammar == structural.EditorLifecycleDataVersion
}

func OwnStructuralEditorCompleteGroupRequest(request StructuralEditorGroupRequest) (StructuralEditorGroupRequest, error) {
	owned, err := OwnStructuralEditorGroupRequest(request)
	if err != nil {
		return StructuralEditorGroupRequest{}, err
	}
	if _, err = structuralEditorCompleteShape(owned.Group, owned.SeedLimits, owned.Limits); err != nil {
		return StructuralEditorGroupRequest{}, err
	}
	owned.grammar = completeWindowEditorGroup
	return owned, nil
}

func structuralEditorCompletePlainText(raw []byte, seedLimits crdt.StructuralSeedLimits,
	limits structural.Limits) (string, error) {
	value, err := structuralEditorCellValue(raw, "value", seedLimits, limits)
	if err != nil || value.Type() != anyenc.TypeString {
		return "", ErrStructuralEditorCompleteUnsupported
	}
	text := value.GetString()
	parsed, err := structuralParseEditorInline(text, false)
	if err != nil || !parsed.Editable || parsed.observedFormat || len(parsed.Marks) != 0 || parsed.Raw != parsed.Display {
		return "", ErrStructuralEditorCompleteUnsupported
	}
	return text, nil
}

// These are the initial native operation shapes, not merely UI restrictions.
// Every direct prepare/commit/status intent passes this same owned DATA check.
// The later native check joins each row/type/birth to the actual complete fold.
func structuralEditorCompleteShape(group structural.Group, seedLimits crdt.StructuralSeedLimits,
	limits structural.Limits) (string, error) {
	bad := func() (string, error) { return "", ErrStructuralEditorCompleteUnsupported }
	textField, err := structuralSeedCellName("value", []string{"text"})
	if err != nil {
		return "", err
	}
	if group.InverseOf != "" || len(group.Moves) != 0 || len(group.Writes) != 1 ||
		group.Writes[0].Field != textField || !group.Writes[0].Present {
		return bad()
	}
	if _, err = structuralEditorCompletePlainText(group.Writes[0].Value, seedLimits, limits); err != nil {
		return "", err
	}
	guardIDs := make(map[string]bool, len(group.Guards))
	for _, guard := range group.Guards {
		if !guard.Whole || guardIDs[guard.ID] {
			return bad()
		}
		guardIDs[guard.ID] = true
	}
	if !guardIDs[group.Writes[0].ID] {
		return bad()
	}
	switch {
	case group.Kind == structural.Edit && len(group.Births) == 0 && len(group.Consumes) == 0 && len(group.Guards) == 1:
		return "edit", nil
	case group.Kind == structural.Structural && len(group.Births) == 1 && len(group.Consumes) == 0 &&
		len(group.Guards) == 1 && group.Births[0].RestoreOf == "":
		return "return", nil
	case group.Kind == structural.Structural && len(group.Births) == 0 && len(group.Consumes) == 1 &&
		len(group.Guards) == 2 && group.Consumes[0] != group.Writes[0].ID && guardIDs[group.Consumes[0]]:
		return "backspace", nil
	default:
		return bad()
	}
}

func structuralEditorCompleteEligible(block structuralNativeEditorBlock) bool {
	return block.Text.Editable && !block.Text.observedFormat && len(block.Text.Marks) == 0 && block.Text.Raw == block.Text.Display
}

// Associate rows through the verified effect's actual birth and the ORIGINAL
// row lineage. Type strings alone cannot hide a quote target or its descendant.
func structuralEditorCompleteQuoteRows(rows []structural.Row, effects []structural.TorahQuoteEffect) (map[string]structural.Row, error) {
	byID := make(map[string]structural.Row, len(rows))
	for _, row := range rows {
		if _, found := byID[row.ID]; found {
			return nil, ErrStructuralEditorViewUnavailable
		}
		byID[row.ID] = row
	}
	origins := make(map[string]bool, len(effects))
	for _, effect := range effects {
		birth, found := byID[effect.FinalBlockID]
		if !found {
			if effect.CurrentTargetState == structural.TorahQuoteTargetActive {
				return nil, ErrStructuralEditorViewUnavailable
			}
			continue // Losing signed variants remain in the complete Effects.
		}
		if birth.ID != birth.OriginID || birth.BirthCID != effect.ChangeID {
			return nil, ErrStructuralEditorViewUnavailable
		}
		origins[birth.OriginID] = true
	}
	protected := make(map[string]structural.Row)
	for _, row := range rows {
		if origins[row.OriginID] {
			protected[row.ID] = row
		}
	}
	return protected, nil
}

func structuralEditorCompleteBirthMatches(row structural.Row, birth structural.Birth, position string,
	seedLimits crdt.StructuralSeedLimits, limits structural.Limits) error {
	textField, err := structuralSeedCellName("value", []string{"text"})
	if err != nil {
		return err
	}
	posField, err := structuralSeedCellName("value", []string{"nav", "pos"})
	if err != nil {
		return err
	}
	seen := make(map[string]bool, len(birth.Fields))
	for _, field := range birth.Fields {
		prior, exists := row.Fields[field.Name]
		if seen[field.Name] || strings.HasPrefix(field.Name, "native-seed-v1/meta/") || !exists {
			return ErrStructuralEditorCompleteUnsupported
		}
		seen[field.Name] = true
		switch field.Name {
		case textField:
			if !field.Present {
				return ErrStructuralEditorCompleteUnsupported
			}
			if _, err = structuralEditorCompletePlainText(field.Bytes, seedLimits, limits); err != nil {
				return err
			}
		case posField:
			if !field.Present {
				return ErrStructuralEditorCompleteUnsupported
			}
			value, parseErr := structuralEditorCellValue(field.Bytes, "value", seedLimits, limits)
			if parseErr != nil || value.Type() != anyenc.TypeString || value.GetString() != position {
				return ErrStructuralEditorCompleteUnsupported
			}
		default:
			if field.Present != prior.Present || !bytes.Equal(field.Bytes, prior.Value) {
				return ErrStructuralEditorCompleteUnsupported
			}
		}
	}
	for name := range row.Fields {
		if !strings.HasPrefix(name, "native-seed-v1/meta/") && !seen[name] {
			return ErrStructuralEditorCompleteUnsupported
		}
	}
	if !seen[textField] || !seen[posField] {
		return ErrStructuralEditorCompleteUnsupported
	}
	return nil
}

func structuralEditorCompleteJoinCompatible(a, b structural.Row) bool {
	textField, _ := structuralSeedCellName("value", []string{"text"})
	posField, _ := structuralSeedCellName("value", []string{"nav", "pos"})
	ignore := func(name string) bool {
		return name == textField || name == posField || strings.HasPrefix(name, "native-seed-v1/meta/")
	}
	for name, field := range a.Fields {
		if ignore(name) {
			continue
		}
		other, found := b.Fields[name]
		if !found || field.Present != other.Present || !bytes.Equal(field.Value, other.Value) {
			return false
		}
	}
	for name := range b.Fields {
		if !ignore(name) {
			if _, found := a.Fields[name]; !found {
				return false
			}
		}
	}
	return true
}

func structuralEditorCompleteNativeShape(current *structuralEditorGroupCurrent, group structural.Group,
	request StructuralEditorGroupRequest) (map[string]structural.Row, error) {
	action, err := structuralEditorCompleteShape(group, request.SeedLimits, request.Limits)
	if err != nil {
		return nil, err
	}
	view := current.data.materialization
	rows := current.data.fold.Checked.Projection.Rows
	protected, err := structuralEditorCompleteQuoteRows(rows, current.effects)
	if err != nil {
		return nil, err
	}
	byID := make(map[string]structural.Row, len(rows))
	for _, row := range rows {
		byID[row.ID] = row
	}
	write := group.Writes[0]
	var block *structuralNativeEditorBlock
	at := -1
	for i := range view.blocks {
		if view.blocks[i].ID == write.ID {
			block = &view.blocks[i]
			at = i
		}
	}
	if block == nil || !structuralEditorCompleteEligible(*block) {
		return nil, ErrStructuralEditorCompleteUnsupported
	}
	_, quoteOwned := protected[write.ID]
	if quoteOwned && (action != "edit" || block.Type != "quote") {
		return nil, ErrStructuralEditorCompleteUnsupported
	}
	if action == "edit" {
		if block.Type != "paragraph" && block.Type != "quote" {
			return nil, ErrStructuralEditorCompleteUnsupported
		}
	} else if block.Type != "paragraph" {
		return nil, ErrStructuralEditorCompleteUnsupported
	}
	for _, binding := range current.data.fold.Checked.Projection.Bindings {
		for _, id := range binding.Targets {
			if id == write.ID || (len(group.Consumes) != 0 && id == group.Consumes[0]) {
				return nil, ErrStructuralEditorCompleteUnsupported
			}
		}
	}
	switch action {
	case "return":
		next := ""
		for i := at + 1; i < len(view.blocks); i++ {
			if view.blocks[i].ParentID == block.ParentID {
				next = view.blocks[i].Position
				break
			}
		}
		positions, err := editorposition.AllocateRun(block.Position, next, 1)
		if err != nil || len(positions) != 1 {
			return nil, ErrStructuralEditorCompleteUnsupported
		}
		if err = structuralEditorCompleteBirthMatches(byID[write.ID], group.Births[0], positions[0], request.SeedLimits, request.Limits); err != nil {
			return nil, err
		}
	case "backspace":
		if _, quoteConsumed := protected[group.Consumes[0]]; quoteConsumed {
			return nil, ErrStructuralEditorCompleteUnsupported
		}
		if at+1 >= len(view.blocks) {
			return nil, ErrStructuralEditorCompleteUnsupported
		}
		consumed := view.blocks[at+1]
		if consumed.ID != group.Consumes[0] || consumed.Type != "paragraph" || consumed.ParentID != block.ParentID ||
			!structuralEditorCompleteEligible(consumed) || !structuralEditorCompleteJoinCompatible(byID[write.ID], byID[consumed.ID]) {
			return nil, ErrStructuralEditorCompleteUnsupported
		}
		for _, child := range view.blocks {
			if child.ParentID == consumed.ID {
				return nil, ErrStructuralEditorCompleteUnsupported
			}
		}
	}
	return protected, current.ctx.Err()
}

func structuralEditorCompletePreservesQuotes(before map[string]structural.Row, effects, afterEffects []structural.TorahQuoteEffect,
	afterRows []structural.Row, group structural.Group, candidateID string) error {
	// Exact original owned effect DATA; no new serialization, external parser,
	// source normalization or association snapshot is introduced by this join.
	if !reflect.DeepEqual(effects, afterEffects) {
		return ErrStructuralEditorCompleteUnsupported
	}
	after := make(map[string]structural.Row, len(afterRows))
	for _, row := range afterRows {
		after[row.ID] = row
	}
	write := group.Writes[0]
	for id, original := range before {
		row, found := after[id]
		if !found || row.ID != original.ID || row.OriginID != original.OriginID || row.BirthCID != original.BirthCID ||
			row.Active != original.Active || row.PermanentlyDeleted != original.PermanentlyDeleted || len(row.Fields) != len(original.Fields) {
			return ErrStructuralEditorCompleteUnsupported
		}
		// Original StateWriter tracks lifecycle, not text-cell writes.
		if row.StateWriter != original.StateWriter {
			return ErrStructuralEditorCompleteUnsupported
		}
		for name, field := range original.Fields {
			actual, exists := row.Fields[name]
			if !exists {
				return ErrStructuralEditorCompleteUnsupported
			}
			if id == write.ID && name == write.Field {
				if !actual.Present || actual.Writer != candidateID || !bytes.Equal(actual.Value, write.Value) {
					return ErrStructuralEditorCompleteUnsupported
				}
			} else if actual.Present != field.Present || actual.Writer != field.Writer || !bytes.Equal(actual.Value, field.Value) {
				return ErrStructuralEditorCompleteUnsupported
			}
		}
	}
	return nil
}

func structuralEditorCompletePreflight(current *structuralEditorGroupCurrent, entry *migrationintent.PreparedStructuralEditorGroup,
	native *structuralEditorPreparedNative, request StructuralEditorGroupRequest) error {
	if current == nil || current.ctx == nil || current.data == nil || current.data.materialization == nil || native == nil || native.node.Editor == nil {
		return ErrStructuralEditorGroupRecord
	}
	if err := current.ctx.Err(); err != nil {
		return err
	}
	epoch := current.epoch
	group, err := structural.ValidatePreparedEditorLifecycleNativeChange(epoch.manifest.Scope, epoch.epochCID,
		native.node.DataType, *native.node.Editor, request.Limits)
	if err != nil {
		return err
	}
	protected, err := structuralEditorCompleteNativeShape(current, group, request)
	if err != nil {
		return err
	}
	future := *epoch
	future.nodes = append(append([]structural.NativeCausalNode(nil), epoch.nodes...), native.node)
	// Same full signed-variant semantic work accounting, including losing
	// inputs and the new candidate. This never trims history to old v2 rows.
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
	fold, _, err := structural.BuildPreparedCompleteEditorProjectionBatch(structural.EditorLifecycleCheckpoint{
		Version: structural.EditorLifecycleDataVersion, Base: epoch.seed.cells.checkpoint}, epoch.nodes,
		epoch.prefix.history.Frontier, native.node, request.Limits, validate)
	if err != nil {
		return err
	}
	if err = current.ctx.Err(); err != nil {
		return err
	}
	matched := 0
	for _, outcome := range fold.Editor.Checked.Projection.Outcomes {
		if outcome.ChangeID != entry.ChangeID {
			continue
		}
		matched++
		if outcome.Status != structural.Applied || outcome.Code != "" {
			return &StructuralEditorGroupConflict{ChangeID: entry.ChangeID, Status: outcome.Status, Code: outcome.Code}
		}
	}
	if matched != 1 || !fold.Editor.Checked.FinalStateAccepted {
		return ErrStructuralEditorViewUnavailable
	}
	if err = structuralEditorCompletePreservesQuotes(protected, current.effects, fold.Effects,
		fold.Editor.Checked.Projection.Rows, group, native.node.ChangeID); err != nil {
		return err
	}
	return current.ctx.Err()
}
