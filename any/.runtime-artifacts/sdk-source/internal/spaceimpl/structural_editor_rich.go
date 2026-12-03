package spaceimpl

import (
	"context"
	"errors"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/space"
)

var _ space.StructuralEditorCompleteRichService = (*objectService)(nil)

func (o *objectService) structuralEditorRichOwner(ctx context.Context, contract string) error {
	if contract != space.StructuralEditorCompleteRichContract {
		return space.ErrStructuralEditorProtocol
	}
	return o.structuralEditorOwner(ctx, space.StructuralEditorServiceContract)
}

func (o *objectService) CaptureStructuralEditorRich(ctx context.Context, input space.StructuralEditorRichCapture) (*space.StructuralEditorRichProposal, error) {
	if err := o.structuralEditorRichOwner(ctx, input.Contract); err != nil {
		return nil, err
	}
	op, _, err := object.OwnStructuralEditorRichOperation(input.Operation)
	if err != nil {
		return nil, err
	}
	if len(input.ExpectedNativeParents) == 0 || len(input.ExpectedNativeParents) > 32 {
		return nil, space.ErrStructuralEditorProtocol
	}
	input.Operation = op
	input.ExpectedNativeParents = append([]string(nil), input.ExpectedNativeParents...)
	value, err := o.parent.store.CaptureStructuralEditorRichPreparation(ctx, input.ObjectID, input.EpochCID, input.OperationID,
		input.ExpectedProjectionSHA256, input.ExpectedNativeParents, op)
	if err != nil {
		return nil, err
	}
	if value == nil || value.Source == nil || value.Source.Window == nil || value.Source.Window.Editor == nil || !value.Source.Window.CompleteOperationClosureVerified || !value.CurrentStoreWriterCheckedAtCapture || value.Binding.ObjectID != input.ObjectID || value.Binding.OperationID != input.OperationID {
		return nil, space.ErrStructuralEditorUnavailable
	}
	read := value.Source.Window.Editor
	return &space.StructuralEditorRichProposal{Contract: space.StructuralEditorCompleteRichContract, Request: input,
		Input: space.StructuralEditorRichGroupInput{Contract: space.StructuralEditorCompleteRichContract, Operation: value.Source.Operation,
			Input: space.StructuralEditorGroupInput{Contract: space.StructuralEditorServiceContract, Binding: structuralEditorBindingOut(value.Binding),
				EpochCID: read.EpochCID, SeedActivationCID: read.SeedActivationCID, ExpectedSeedSHA256: read.SeedSHA256,
				ExpectedProjectionSHA256: read.ProjectionSHA256, ExpectedNativeParents: append([]string(nil), read.NativeFrontier...), Group: value.Source.Group}},
		FocusID: value.Source.FocusID, FocusBirth: value.Source.FocusBirth, CurrentStoreWriterCheckedAtCapture: true, CurrentWriterLeaseGranted: false}, nil
}

func structuralEditorRichOut(value *object.StructuralEditorGroupReceipt, request object.StructuralEditorGroupRequest,
	callError error) (*space.StructuralEditorRichGroupReceipt, error) {
	if value != nil && !value.CompleteRichRecordEvidence() {
		return nil, errors.Join(space.ErrStructuralEditorUnavailable, callError)
	}
	record, err := structuralEditorGroupOut(value, request, callError)
	if record == nil {
		return nil, err
	}
	return &space.StructuralEditorRichGroupReceipt{Contract: space.StructuralEditorCompleteRichContract, Record: record}, err
}

func (o *objectService) PrepareStructuralEditorRichGroup(ctx context.Context, input space.StructuralEditorRichGroupInput) (*space.StructuralEditorRichGroupReceipt, error) {
	if err := o.structuralEditorRichOwner(ctx, input.Contract); err != nil {
		return nil, err
	}
	if input.Input.Contract != space.StructuralEditorServiceContract {
		return nil, space.ErrStructuralEditorProtocol
	}
	request := structuralEditorGroupIn(input.Input)
	value, err := o.parent.store.PrepareStructuralEditorRichGroup(ctx, request, input.Operation)
	return structuralEditorRichOut(value, request, err)
}

func (o *objectService) CommitStructuralEditorRichGroup(ctx context.Context, input space.StructuralEditorRichGroupInput) (*space.StructuralEditorRichGroupReceipt, error) {
	if err := o.structuralEditorRichOwner(ctx, input.Contract); err != nil {
		return nil, err
	}
	if input.Input.Contract != space.StructuralEditorServiceContract {
		return nil, space.ErrStructuralEditorProtocol
	}
	request := structuralEditorGroupIn(input.Input)
	value, err := o.parent.store.CommitStructuralEditorRichGroup(ctx, request, input.Operation)
	return structuralEditorRichOut(value, request, err)
}

func (o *objectService) StructuralEditorRichGroupStatus(ctx context.Context, input space.StructuralEditorRichGroupInput) (*space.StructuralEditorRichGroupReceipt, error) {
	if err := o.structuralEditorRichOwner(ctx, input.Contract); err != nil {
		return nil, err
	}
	if input.Input.Contract != space.StructuralEditorServiceContract {
		return nil, space.ErrStructuralEditorProtocol
	}
	request := structuralEditorGroupIn(input.Input)
	value, err := o.parent.store.StructuralEditorRichGroupStatus(ctx, request, input.Operation)
	return structuralEditorRichOut(value, request, err)
}
