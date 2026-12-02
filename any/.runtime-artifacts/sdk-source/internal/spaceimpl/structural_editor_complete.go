package spaceimpl

import (
	"context"
	"errors"

	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync-sdk/space"
)

var _ space.StructuralEditorCompleteService = (*objectService)(nil)

func (o *objectService) structuralEditorCompleteOwner(ctx context.Context, contract string) error {
	if contract != space.StructuralEditorCompleteWindowContract {
		return space.ErrStructuralEditorProtocol
	}
	return o.structuralEditorOwner(ctx, space.StructuralEditorServiceContract)
}

func (o *objectService) CaptureStructuralEditorCompletePreparation(ctx context.Context, input space.StructuralEditorCompleteCapture) (*space.StructuralEditorCompletePreparationSource, error) {
	if err := o.structuralEditorCompleteOwner(ctx, input.Contract); err != nil {
		return nil, err
	}
	value, err := o.parent.store.CaptureStructuralEditorCompletePreparation(ctx, input.ObjectID, input.EpochCID, input.OperationID, input.RowIDs)
	if err != nil {
		return nil, err
	}
	if value == nil || value.Source == nil || value.Source.Window == nil || !value.Source.Window.CompleteOperationClosureVerified ||
		!value.CurrentStoreWriterCheckedAtCapture || value.Binding.ObjectID != input.ObjectID || value.Binding.OperationID != input.OperationID {
		return nil, space.ErrStructuralEditorUnavailable
	}
	source := value.Source
	read, err := structuralEditorReadOutGrammar(source.Window.Editor, input.ObjectID, input.EpochCID, structural.TorahQuoteDataVersion)
	if err != nil {
		return nil, err
	}
	return &space.StructuralEditorCompletePreparationSource{Contract: space.StructuralEditorCompleteWindowContract,
		Binding: structuralEditorBindingOut(value.Binding),
		Window: &space.TorahQuoteAssociationRead{Contract: space.TorahQuoteInsertionContract, Editor: read,
			Effects: source.Window.Effects, CompleteOperationClosureVerified: true},
		Guards: source.Guards, GuardLogicalBytes: source.GuardLogicalBytes,
		CurrentStoreWriterCheckedAtCapture: true, CurrentWriterLeaseGranted: false}, nil
}

func structuralEditorCompleteOut(value *object.StructuralEditorGroupReceipt, request object.StructuralEditorGroupRequest,
	callError error) (*space.StructuralEditorCompleteGroupReceipt, error) {
	if value != nil && !value.CompleteWindowRecordEvidence() {
		return nil, errors.Join(space.ErrStructuralEditorUnavailable, callError)
	}
	record, err := structuralEditorGroupOut(value, request, callError)
	if record == nil {
		return nil, err
	}
	return &space.StructuralEditorCompleteGroupReceipt{Contract: space.StructuralEditorCompleteWindowContract, Record: record}, err
}

func (o *objectService) PrepareStructuralEditorCompleteGroup(ctx context.Context, input space.StructuralEditorCompleteGroupInput) (*space.StructuralEditorCompleteGroupReceipt, error) {
	if err := o.structuralEditorCompleteOwner(ctx, input.Contract); err != nil {
		return nil, err
	}
	if input.Input.Contract != space.StructuralEditorServiceContract {
		return nil, space.ErrStructuralEditorProtocol
	}
	request := structuralEditorGroupIn(input.Input)
	value, err := o.parent.store.PrepareStructuralEditorCompleteGroup(ctx, request)
	return structuralEditorCompleteOut(value, request, err)
}

func (o *objectService) CommitStructuralEditorCompleteGroup(ctx context.Context, input space.StructuralEditorCompleteGroupInput) (*space.StructuralEditorCompleteGroupReceipt, error) {
	if err := o.structuralEditorCompleteOwner(ctx, input.Contract); err != nil {
		return nil, err
	}
	if input.Input.Contract != space.StructuralEditorServiceContract {
		return nil, space.ErrStructuralEditorProtocol
	}
	request := structuralEditorGroupIn(input.Input)
	value, err := o.parent.store.CommitStructuralEditorCompleteGroup(ctx, request)
	return structuralEditorCompleteOut(value, request, err)
}

func (o *objectService) StructuralEditorCompleteGroupStatus(ctx context.Context, input space.StructuralEditorCompleteGroupInput) (*space.StructuralEditorCompleteGroupReceipt, error) {
	if err := o.structuralEditorCompleteOwner(ctx, input.Contract); err != nil {
		return nil, err
	}
	if input.Input.Contract != space.StructuralEditorServiceContract {
		return nil, space.ErrStructuralEditorProtocol
	}
	request := structuralEditorGroupIn(input.Input)
	value, err := o.parent.store.StructuralEditorCompleteGroupStatus(ctx, request)
	return structuralEditorCompleteOut(value, request, err)
}
