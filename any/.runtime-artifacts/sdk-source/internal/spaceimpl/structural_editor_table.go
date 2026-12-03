package spaceimpl

import (
	"context"
	"errors"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/space"
)

var _ space.StructuralEditorCompleteTableService = (*objectService)(nil)

func (o *objectService) structuralEditorTableOwner(ctx context.Context, contract string) error {
	if contract != space.StructuralEditorCompleteTableContract {
		return space.ErrStructuralEditorProtocol
	}
	return o.structuralEditorOwner(ctx, space.StructuralEditorServiceContract)
}

func (o *objectService) CaptureStructuralEditorTable(ctx context.Context, input space.StructuralEditorTableCapture, validator space.StructuralEditorTableSourceValidator) (*space.StructuralEditorTableProposal, error) {
	if err := o.structuralEditorTableOwner(ctx, input.Contract); err != nil {
		return nil, err
	}
	op, _, err := object.OwnStructuralEditorTableOperation(input.Operation)
	if err != nil {
		return nil, err
	}
	if len(input.ExpectedNativeParents) == 0 || len(input.ExpectedNativeParents) > 32 || validator == nil {
		return nil, space.ErrStructuralEditorProtocol
	}
	input.Operation = op
	input.ExpectedNativeParents = append([]string(nil), input.ExpectedNativeParents...)
	value, err := o.parent.store.CaptureStructuralEditorTablePreparation(ctx, input.ObjectID, input.EpochCID, input.OperationID,
		input.ExpectedProjectionSHA256, input.ExpectedNativeParents, op, validator)
	if err != nil {
		return nil, err
	}
	if value == nil || value.Source == nil || value.Source.Window == nil || value.Source.Window.Editor == nil || !value.Source.Window.CompleteOperationClosureVerified || !value.CurrentStoreWriterCheckedAtCapture || value.Binding.ObjectID != input.ObjectID || value.Binding.OperationID != input.OperationID {
		return nil, space.ErrStructuralEditorUnavailable
	}
	read := value.Source.Window.Editor
	return &space.StructuralEditorTableProposal{Contract: space.StructuralEditorCompleteTableContract, Request: input,
		Input: space.StructuralEditorTableInput{Contract: space.StructuralEditorCompleteTableContract, Operation: value.Source.Operation,
			Input: space.StructuralEditorGroupInput{Contract: space.StructuralEditorServiceContract, Binding: structuralEditorBindingOut(value.Binding),
				EpochCID: read.EpochCID, SeedActivationCID: read.SeedActivationCID, ExpectedSeedSHA256: read.SeedSHA256,
				ExpectedProjectionSHA256: read.ProjectionSHA256, ExpectedNativeParents: append([]string(nil), read.NativeFrontier...), Group: value.Source.Group}},
		FocusID: value.Source.Operation.BlockID, CurrentStoreWriterCheckedAtCapture: true, CurrentWriterLeaseGranted: false}, nil
}

func structuralEditorTableOut(value *object.StructuralEditorGroupReceipt, request object.StructuralEditorGroupRequest,
	callError error) (*space.StructuralEditorTableResult, error) {
	if value != nil && !value.CompleteTableRecordEvidence() {
		return nil, errors.Join(space.ErrStructuralEditorUnavailable, callError)
	}
	record, err := structuralEditorGroupOut(value, request, callError)
	if record == nil {
		return nil, err
	}
	return &space.StructuralEditorTableResult{Contract: space.StructuralEditorCompleteTableContract, Record: record}, err
}

func (o *objectService) PrepareStructuralEditorTable(ctx context.Context, input space.StructuralEditorTableInput, validator space.StructuralEditorTableSourceValidator) (*space.StructuralEditorTableResult, error) {
	if err := o.structuralEditorTableOwner(ctx, input.Contract); err != nil {
		return nil, err
	}
	if input.Input.Contract != space.StructuralEditorServiceContract {
		return nil, space.ErrStructuralEditorProtocol
	}
	request := structuralEditorGroupIn(input.Input)
	value, err := o.parent.store.PrepareStructuralEditorTableGroup(ctx, request, input.Operation, validator)
	return structuralEditorTableOut(value, request, err)
}

func (o *objectService) CommitStructuralEditorTable(ctx context.Context, input space.StructuralEditorTableInput, validator space.StructuralEditorTableSourceValidator) (*space.StructuralEditorTableResult, error) {
	if err := o.structuralEditorTableOwner(ctx, input.Contract); err != nil {
		return nil, err
	}
	if input.Input.Contract != space.StructuralEditorServiceContract {
		return nil, space.ErrStructuralEditorProtocol
	}
	request := structuralEditorGroupIn(input.Input)
	value, err := o.parent.store.CommitStructuralEditorTableGroup(ctx, request, input.Operation, validator)
	return structuralEditorTableOut(value, request, err)
}

func (o *objectService) StructuralEditorTableStatus(ctx context.Context, input space.StructuralEditorTableInput, validator space.StructuralEditorTableSourceValidator) (*space.StructuralEditorTableResult, error) {
	if err := o.structuralEditorTableOwner(ctx, input.Contract); err != nil {
		return nil, err
	}
	if input.Input.Contract != space.StructuralEditorServiceContract {
		return nil, space.ErrStructuralEditorProtocol
	}
	request := structuralEditorGroupIn(input.Input)
	value, err := o.parent.store.StructuralEditorTableGroupStatus(ctx, request, input.Operation, validator)
	return structuralEditorTableOut(value, request, err)
}
