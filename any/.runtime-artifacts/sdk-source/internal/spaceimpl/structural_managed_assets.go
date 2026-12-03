package spaceimpl

import (
	"context"
	"errors"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync-sdk/space"
)

var _ space.StructuralManagedAssetsService = (*objectService)(nil)

func (o *objectService) structuralManagedAssetOwner(ctx context.Context, contract, expected string) error {
	if contract != expected {
		return space.ErrStructuralEditorProtocol
	}
	return o.structuralEditorOwner(ctx, space.StructuralEditorServiceContract)
}
func (o *objectService) CaptureStructuralManagedAsset(ctx context.Context, in space.StructuralManagedAssetAppendCapture) (*space.StructuralManagedAssetAppendProposal, error) {
	if err := o.structuralManagedAssetOwner(ctx, in.Contract, space.StructuralManagedAssetAppendContract); err != nil {
		return nil, err
	}
	owned, err := object.OwnStructuralManagedAssetCapture(in)
	if err != nil {
		return nil, err
	}
	value, err := o.parent.store.CaptureStructuralManagedAsset(ctx, owned)
	if err != nil {
		return nil, err
	}
	if value == nil || value.Source == nil || value.Source.Window == nil || value.Source.Window.Editor == nil || !value.Source.Window.CompleteOperationClosureVerified || value.Binding.ObjectID != owned.ObjectID || value.Binding.OperationID != owned.OperationID {
		return nil, space.ErrStructuralEditorUnavailable
	}
	read := value.Source.Window.Editor
	input := space.StructuralManagedAssetAppendInput{Contract: space.StructuralManagedAssetAppendContract, Binding: structuralEditorBindingOut(value.Binding), EpochCID: read.EpochCID, SeedActivationCID: read.SeedActivationCID, ExpectedSeedSHA256: read.SeedSHA256, ExpectedProjectionSHA256: read.ProjectionSHA256, ExpectedNativeParents: append([]string(nil), read.NativeFrontier...), Upload: owned.Upload, AssetID: value.Source.AssetID}
	if _, _, err = object.OwnStructuralManagedAssetInput(input); err != nil {
		return nil, err
	}
	return &space.StructuralManagedAssetAppendProposal{Contract: space.StructuralManagedAssetAppendContract, Request: owned, Input: input, CurrentStoreWriterCheckedAtCapture: true}, nil
}
func structuralManagedAssetOut(value *object.StructuralEditorGroupReceipt, callError error) (*space.StructuralManagedAssetAppendResult, error) {
	result, err := object.StructuralManagedAssetResult(value)
	if err != nil {
		return nil, errors.Join(err, callError)
	}
	if result == nil && callError == nil {
		return nil, space.ErrStructuralEditorUnavailable
	}
	return result, callError
}
func (o *objectService) PrepareStructuralManagedAsset(ctx context.Context, in space.StructuralManagedAssetAppendInput, data []byte) (*space.StructuralManagedAssetAppendResult, error) {
	if err := o.structuralManagedAssetOwner(ctx, in.Contract, space.StructuralManagedAssetAppendContract); err != nil {
		return nil, err
	}
	value, err := o.parent.store.PrepareStructuralManagedAsset(ctx, in, data)
	return structuralManagedAssetOut(value, err)
}
func (o *objectService) CommitStructuralManagedAsset(ctx context.Context, in space.StructuralManagedAssetAppendInput) (*space.StructuralManagedAssetAppendResult, error) {
	if err := o.structuralManagedAssetOwner(ctx, in.Contract, space.StructuralManagedAssetAppendContract); err != nil {
		return nil, err
	}
	value, err := o.parent.store.CommitStructuralManagedAsset(ctx, in)
	return structuralManagedAssetOut(value, err)
}
func (o *objectService) StructuralManagedAssetStatus(ctx context.Context, in space.StructuralManagedAssetAppendInput) (*space.StructuralManagedAssetAppendResult, error) {
	if err := o.structuralManagedAssetOwner(ctx, in.Contract, space.StructuralManagedAssetAppendContract); err != nil {
		return nil, err
	}
	value, err := o.parent.store.StructuralManagedAssetStatus(ctx, in)
	return structuralManagedAssetOut(value, err)
}
func (o *objectService) CaptureStructuralManagedAssetReference(ctx context.Context, in space.StructuralManagedAssetReferenceCapture) (*space.StructuralManagedAssetReferenceProposal, error) {
	if err := o.structuralManagedAssetOwner(ctx, in.Contract, space.StructuralManagedAssetReferenceContract); err != nil {
		return nil, err
	}
	op, _, err := object.OwnStructuralManagedAssetReferenceOperation(in.Operation)
	if err != nil {
		return nil, err
	}
	in.Operation = op
	in.ExpectedNativeParents = append([]string(nil), in.ExpectedNativeParents...)
	value, err := o.parent.store.CaptureStructuralManagedAssetReference(ctx, in)
	if err != nil {
		return nil, err
	}
	if value == nil || value.Source == nil || value.Source.Window == nil || value.Source.Window.Editor == nil || !value.Source.Window.CompleteOperationClosureVerified || value.Binding.ObjectID != in.ObjectID || value.Binding.OperationID != in.OperationID {
		return nil, space.ErrStructuralEditorUnavailable
	}
	read := value.Source.Window.Editor
	input := space.StructuralManagedAssetReferenceInput{Contract: space.StructuralManagedAssetReferenceContract, Operation: value.Source.Operation, Input: space.StructuralEditorGroupInput{Contract: space.StructuralEditorServiceContract, Binding: structuralEditorBindingOut(value.Binding), EpochCID: read.EpochCID, SeedActivationCID: read.SeedActivationCID, ExpectedSeedSHA256: read.SeedSHA256, ExpectedProjectionSHA256: read.ProjectionSHA256, ExpectedNativeParents: append([]string(nil), read.NativeFrontier...), Group: value.Source.Group}}
	return &space.StructuralManagedAssetReferenceProposal{Contract: space.StructuralManagedAssetReferenceContract, Request: in, Input: input, FocusID: value.Source.FocusID, FocusBirth: value.Source.FocusBirth, CurrentStoreWriterCheckedAtCapture: true}, nil
}
func structuralManagedAssetReferenceOut(value *object.StructuralEditorGroupReceipt, request object.StructuralEditorGroupRequest, callError error) (*space.StructuralManagedAssetReferenceResult, error) {
	if value != nil && !value.ManagedAssetReferenceRecordEvidence() {
		return nil, errors.Join(space.ErrStructuralEditorUnavailable, callError)
	}
	record, err := structuralEditorGroupOut(value, request, callError)
	if record == nil {
		return nil, err
	}
	return &space.StructuralManagedAssetReferenceResult{Contract: space.StructuralManagedAssetReferenceContract, Record: record}, err
}
func (o *objectService) PrepareStructuralManagedAssetReference(ctx context.Context, in space.StructuralManagedAssetReferenceInput) (*space.StructuralManagedAssetReferenceResult, error) {
	if err := o.structuralManagedAssetOwner(ctx, in.Contract, space.StructuralManagedAssetReferenceContract); err != nil {
		return nil, err
	}
	if in.Input.Contract != space.StructuralEditorServiceContract {
		return nil, space.ErrStructuralEditorProtocol
	}
	request := structuralEditorGroupIn(in.Input)
	value, err := o.parent.store.PrepareStructuralManagedAssetReference(ctx, request, in.Operation)
	return structuralManagedAssetReferenceOut(value, request, err)
}
func (o *objectService) CommitStructuralManagedAssetReference(ctx context.Context, in space.StructuralManagedAssetReferenceInput) (*space.StructuralManagedAssetReferenceResult, error) {
	if err := o.structuralManagedAssetOwner(ctx, in.Contract, space.StructuralManagedAssetReferenceContract); err != nil {
		return nil, err
	}
	if in.Input.Contract != space.StructuralEditorServiceContract {
		return nil, space.ErrStructuralEditorProtocol
	}
	request := structuralEditorGroupIn(in.Input)
	value, err := o.parent.store.CommitStructuralManagedAssetReference(ctx, request, in.Operation)
	return structuralManagedAssetReferenceOut(value, request, err)
}
func (o *objectService) StructuralManagedAssetReferenceStatus(ctx context.Context, in space.StructuralManagedAssetReferenceInput) (*space.StructuralManagedAssetReferenceResult, error) {
	if err := o.structuralManagedAssetOwner(ctx, in.Contract, space.StructuralManagedAssetReferenceContract); err != nil {
		return nil, err
	}
	if in.Input.Contract != space.StructuralEditorServiceContract {
		return nil, space.ErrStructuralEditorProtocol
	}
	request := structuralEditorGroupIn(in.Input)
	value, err := o.parent.store.StructuralManagedAssetReferenceStatus(ctx, request, in.Operation)
	return structuralManagedAssetReferenceOut(value, request, err)
}
func (o *objectService) ReadStructuralManagedAssetReferences(ctx context.Context, in space.StructuralManagedAssetReferenceReadRequest) (*space.StructuralManagedAssetReferenceReadResult, error) {
	if err := o.structuralManagedAssetOwner(ctx, in.Contract, space.StructuralManagedAssetReferenceReadContract); err != nil {
		return nil, err
	}
	value, err := o.parent.store.ReadStructuralManagedAssetReferences(ctx, in.ObjectID, in.EpochCID)
	if err != nil {
		return nil, err
	}
	if value == nil || value.Window == nil || !value.Window.CompleteOperationClosureVerified || value.Window.Editor == nil {
		return nil, space.ErrStructuralEditorUnavailable
	}
	read, err := structuralEditorReadOutGrammar(value.Window.Editor, in.ObjectID, in.EpochCID, structural.TorahQuoteDataVersion)
	if err != nil {
		return nil, err
	}
	return &space.StructuralManagedAssetReferenceReadResult{Contract: space.StructuralManagedAssetReferenceReadContract, Window: &space.TorahQuoteAssociationRead{Contract: space.TorahQuoteInsertionContract, Editor: read, Effects: value.Window.Effects, CompleteOperationClosureVerified: true}, References: value.References}, nil
}
