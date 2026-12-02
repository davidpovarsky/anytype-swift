package spaceimpl

import (
	"context"
	"errors"

	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync-sdk/space"
)

var _ space.TorahQuoteInsertionService = (*objectService)(nil)

func (o *objectService) torahQuoteOwner(ctx context.Context, contract string) error {
	if contract != space.TorahQuoteInsertionContract {
		return space.ErrStructuralEditorProtocol
	}
	return o.structuralEditorOwner(ctx, space.StructuralEditorServiceContract)
}

func (o *objectService) CaptureTorahQuoteInsertion(ctx context.Context, input space.TorahQuoteInsertionCapture) (*space.TorahQuoteInsertionPreparationSource, error) {
	if err := o.torahQuoteOwner(ctx, input.Contract); err != nil {
		return nil, err
	}
	value, err := o.parent.store.CaptureTorahQuotePreparation(ctx, input)
	if err != nil {
		return nil, err
	}
	if value == nil || !value.CurrentStoreWriterCheckedAtCapture || value.Binding.ObjectID != input.ObjectID ||
		value.Binding.OperationID != input.OperationID || value.Compound.OperationID != input.OperationID {
		return nil, space.ErrStructuralEditorUnavailable
	}
	return &space.TorahQuoteInsertionPreparationSource{Contract: space.TorahQuoteInsertionContract,
		Binding: structuralEditorBindingOut(value.Binding), Compound: value.Compound,
		CurrentStoreWriterCheckedAtCapture: true, CurrentWriterLeaseGranted: false}, nil
}

func (o *objectService) ReadTorahQuoteInsertions(ctx context.Context, input space.TorahQuoteInsertionReadRequest) (*space.TorahQuoteAssociationRead, error) {
	if err := o.torahQuoteOwner(ctx, input.Contract); err != nil {
		return nil, err
	}
	value, err := o.parent.store.ReadTorahQuoteInsertions(ctx, input.ObjectID, input.EpochCID)
	if err != nil {
		return nil, err
	}
	if value == nil || value.Editor == nil || !value.CompleteOperationClosureVerified {
		return nil, space.ErrStructuralEditorUnavailable
	}
	read, err := structuralEditorReadOutGrammar(value.Editor, input.ObjectID, value.Editor.EpochCID, structural.TorahQuoteDataVersion)
	if err != nil {
		return nil, err
	}
	return &space.TorahQuoteAssociationRead{Contract: space.TorahQuoteInsertionContract, Editor: read,
		Effects: value.Effects, CompleteOperationClosureVerified: true}, nil
}

func torahQuoteRecordOut(value *object.StructuralEditorGroupReceipt, input space.TorahQuoteInsertionInput) (*space.TorahQuoteInsertionReceipt, error) {
	if value == nil {
		return nil, space.ErrStructuralEditorUnavailable
	}
	binding := structuralEditorBindingIn(input.Binding)
	q := input.Compound
	inputSHA, sourceSHA, finalID, proof := value.TorahQuoteRecordEvidence()
	if value.Contract != space.TorahQuoteInsertionContract || value.Grammar != space.TorahQuoteEditorGrammar ||
		value.Binding != binding || binding.OperationID != q.OperationID || value.EpochCID != q.Group.Epoch ||
		value.SeedActivationCID != q.Baseline.SeedActivationCID || value.SeedSHA256 != q.Baseline.SeedSHA256 ||
		value.ExpectedProjectionSHA256 != q.Baseline.ProjectionSHA256 || value.ProjectionQualified ||
		value.CurrentWriterLeaseGranted || value.GlobalConflictAcceptanceFinal || !proof ||
		!migrationintent.ValidID(inputSHA) || !migrationintent.ValidID(sourceSHA) ||
		len(value.NativeRecordIDs) != 2 || value.NativeRecordIDs[1] != finalID {
		return nil, space.ErrStructuralEditorUnavailable
	}
	switch value.State {
	case "prepared", "obsolete", "outcome-pending", "stored-awaiting-current-read":
	default:
		return nil, space.ErrStructuralEditorUnavailable
	}
	record := &space.StructuralEditorGroupReceipt{Contract: space.TorahQuoteInsertionContract, Grammar: space.TorahQuoteEditorGrammar,
		Binding: structuralEditorBindingOut(value.Binding), EpochCID: value.EpochCID, SeedActivationCID: value.SeedActivationCID,
		SeedSHA256: value.SeedSHA256, ExpectedProjectionSHA256: value.ExpectedProjectionSHA256,
		ChangeID: value.ChangeID, RawSHA256: value.RawSHA256, PayloadSHA256: value.PayloadSHA256,
		NativeParents: append([]string(nil), value.NativeParents...), NativeRecordIDs: append([]string(nil), value.NativeRecordIDs...),
		State: value.State, NativeRecordObserved: value.NativeRecordObserved, CurrentWriterCheckedAtAdmission: value.CurrentWriterCheckedAtAdmission,
		CandidateSemanticsCheckedAtAdmission: value.CandidateSemanticsCheckedAtAdmission,
		CurrentWriterLeaseGranted:            false, ProjectionQualified: false, GlobalConflictAcceptanceFinal: false}
	return &space.TorahQuoteInsertionReceipt{Contract: space.TorahQuoteInsertionContract, Record: record,
		InputSHA256: inputSHA, SourceSHA256: sourceSHA, BirthOrdinal: 0, FinalBlockID: finalID}, nil
}

func torahQuoteCurrentOut(receipt *space.TorahQuoteInsertionReceipt, read *space.TorahQuoteAssociationRead) (*space.TorahQuoteInsertionCurrent, error) {
	if receipt == nil || receipt.Record == nil || !receipt.Record.NativeRecordObserved || read == nil ||
		read.Contract != space.TorahQuoteInsertionContract || !read.CompleteOperationClosureVerified || read.Editor == nil {
		return nil, space.ErrStructuralEditorUnavailable
	}
	record, editor := receipt.Record, read.Editor
	if editor.Grammar != space.TorahQuoteEditorGrammar || editor.ObjectID != record.Binding.ObjectID || editor.SpaceID != record.Binding.SpaceID ||
		editor.EpochCID != record.EpochCID || editor.SeedActivationCID != record.SeedActivationCID || editor.SeedSHA256 != record.SeedSHA256 ||
		!editor.CurrentSignedFrontierVerified || !editor.WholeGroupSemanticsVerified || !editor.AtomicallyPublished ||
		!editor.Provisional || editor.CurrentWriterLeaseGranted {
		return nil, space.ErrStructuralEditorUnavailable
	}
	var matched *structural.TorahQuoteEffect
	for i := range read.Effects {
		effect := &read.Effects[i]
		if effect.ChangeID != record.ChangeID {
			continue
		}
		if matched != nil || effect.OperationID != record.Binding.OperationID || effect.Creator != record.Binding.AccountID ||
			effect.InputSHA256 != receipt.InputSHA256 || effect.SourceSHA256 != receipt.SourceSHA256 ||
			effect.FinalBlockID != receipt.FinalBlockID || effect.BirthOrdinal != receipt.BirthOrdinal {
			return nil, space.ErrStructuralEditorUnavailable
		}
		matched = effect
	}
	if matched == nil {
		return nil, space.ErrStructuralEditorUnavailable
	}
	reachable := false
	for _, block := range editor.Blocks {
		if block.ID == receipt.FinalBlockID {
			if reachable {
				return nil, space.ErrStructuralEditorUnavailable
			}
			reachable = true
		}
	}
	if (matched.CurrentTargetState == structural.TorahQuoteTargetActive) != reachable {
		return nil, space.ErrStructuralEditorUnavailable
	}
	return &space.TorahQuoteInsertionCurrent{EpochCID: editor.EpochCID, SeedActivationCID: editor.SeedActivationCID, SeedSHA256: editor.SeedSHA256,
		HistorySHA256: editor.HistorySHA256, ProjectionSHA256: editor.ProjectionSHA256, NativeFrontier: append([]string(nil), editor.NativeFrontier...),
		Outcome: matched.CurrentOutcome, FinalTargetState: matched.CurrentTargetState, FinalTargetReachable: reachable,
		CurrentSignedFrontierVerified: true, WholeGroupSemanticsVerified: true, AtomicallyPublished: true, Provisional: true,
		CurrentWriterLeaseGranted: false, GlobalConflictAcceptanceFinal: false}, nil
}

// The native receipt is joined before a separate current read. Failure of that
// read cannot reprepare/reappend or replace a historical signed receipt. No
// complete editor/source body is placed in the protected ACK journal result.
func (o *objectService) torahQuoteObservation(ctx context.Context, input space.TorahQuoteInsertionInput,
	value *object.StructuralEditorGroupReceipt, callError error) (*space.TorahQuoteInsertionObservation, error) {
	var conflict *object.StructuralEditorGroupConflict
	if errors.As(callError, &conflict) {
		callError = errors.Join(callError, &space.StructuralEditorConflict{ChangeID: conflict.ChangeID, Status: string(conflict.Status), Code: string(conflict.Code)})
	}
	if value == nil {
		if callError == nil {
			callError = space.ErrStructuralEditorUnavailable
		}
		return nil, callError
	}
	receipt, err := torahQuoteRecordOut(value, input)
	if err != nil {
		return nil, errors.Join(err, callError)
	}
	out := &space.TorahQuoteInsertionObservation{Contract: space.TorahQuoteInsertionContract, Receipt: receipt, CurrentState: "unavailable"}
	if callError != nil || value.State == "outcome-pending" {
		out.CurrentState = "unknown"
		return out, callError
	}
	if !value.NativeRecordObserved {
		return out, nil
	}
	read, readErr := o.ReadTorahQuoteInsertions(ctx, space.TorahQuoteInsertionReadRequest{Contract: space.TorahQuoteInsertionContract, ObjectID: input.Binding.ObjectID, EpochCID: input.Compound.Group.Epoch})
	if readErr != nil {
		if errors.Is(readErr, context.Canceled) || errors.Is(readErr, context.DeadlineExceeded) {
			out.CurrentState = "unknown"
		}
		return out, nil
	}
	current, err := torahQuoteCurrentOut(receipt, read)
	if err != nil {
		return out, nil
	}
	out.CurrentState = "ready"
	out.Current = current
	return out, nil
}

func (o *objectService) PrepareTorahQuoteInsertion(ctx context.Context, input space.TorahQuoteInsertionInput) (*space.TorahQuoteInsertionObservation, error) {
	if err := o.torahQuoteOwner(ctx, input.Contract); err != nil {
		return nil, err
	}
	owned, ownErr := object.OwnTorahQuoteInput(input)
	if ownErr != nil {
		return nil, ownErr
	}
	input = owned
	value, err := o.parent.store.PrepareTorahQuoteInsertion(ctx, structuralEditorBindingIn(input.Binding), input.Compound)
	return o.torahQuoteObservation(ctx, input, value, err)
}
func (o *objectService) CommitTorahQuoteInsertion(ctx context.Context, input space.TorahQuoteInsertionInput) (*space.TorahQuoteInsertionObservation, error) {
	if err := o.torahQuoteOwner(ctx, input.Contract); err != nil {
		return nil, err
	}
	owned, ownErr := object.OwnTorahQuoteInput(input)
	if ownErr != nil {
		return nil, ownErr
	}
	input = owned
	value, err := o.parent.store.CommitTorahQuoteInsertion(ctx, structuralEditorBindingIn(input.Binding), input.Compound)
	return o.torahQuoteObservation(ctx, input, value, err)
}
func (o *objectService) TorahQuoteInsertionStatus(ctx context.Context, input space.TorahQuoteInsertionInput) (*space.TorahQuoteInsertionObservation, error) {
	if err := o.torahQuoteOwner(ctx, input.Contract); err != nil {
		return nil, err
	}
	owned, ownErr := object.OwnTorahQuoteInput(input)
	if ownErr != nil {
		return nil, ownErr
	}
	input = owned
	value, err := o.parent.store.TorahQuoteInsertionStatus(ctx, structuralEditorBindingIn(input.Binding), input.Compound)
	return o.torahQuoteObservation(ctx, input, value, err)
}
