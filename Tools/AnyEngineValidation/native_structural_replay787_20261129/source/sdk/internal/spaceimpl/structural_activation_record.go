package spaceimpl

import (
	"context"
	"errors"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/internal/spaceobjects"
	"github.com/anyproto/any-sync-sdk/space"
)

// Optional record-only API on the existing loaded objectService. There is no
// alternate Store loader, owner token, key selection, raw-envelope input or
// caller-controlled history budget. No existing API or capability is replaced.
var _ space.StructuralActivationRecordService = (*objectService)(nil)

func (o *objectService) structuralActivationRecordOwner(ctx context.Context, contract string) error {
	if contract != space.StructuralActivationRecordServiceContract {
		return space.ErrStructuralActivationProtocol
	}
	if ctx == nil || o == nil || o.parent == nil || o.parent.store == nil {
		return space.ErrStructuralActivationUnavailable
	}
	return ctx.Err()
}

func structuralActivationBindingIn(value space.StructuralActivationBinding) migrationintent.StructuralActivationBinding {
	return migrationintent.StructuralActivationBinding{
		StoreID: value.StoreID, AccountID: value.AccountID, SpaceID: value.SpaceID,
		ObjectID: value.ObjectID, OperationID: value.OperationID,
	}
}

func structuralActivationBindingOut(value migrationintent.StructuralActivationBinding) space.StructuralActivationBinding {
	return space.StructuralActivationBinding{
		StoreID: value.StoreID, AccountID: value.AccountID, SpaceID: value.SpaceID,
		ObjectID: value.ObjectID, OperationID: value.OperationID,
	}
}

func (o *objectService) CaptureStructuralActivation(ctx context.Context,
	request space.StructuralActivationCapture) (*space.StructuralActivationSource, error) {
	if err := o.structuralActivationRecordOwner(ctx, request.Contract); err != nil { return nil, err }
	captured, err := o.parent.store.CaptureStructuralActivationSource(ctx, request.ObjectID, request.OperationID,
		object.DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits())
	if err != nil { return nil, err }
	if captured == nil || captured.Contract != spaceobjects.StructuralActivationSourceContract ||
		captured.ProjectionQualified || !captured.CurrentWriterCheckedAtCapture {
		return nil, space.ErrStructuralActivationUnavailable
	}
	return &space.StructuralActivationSource{
		Contract: space.StructuralActivationRecordServiceContract,
		Binding: structuralActivationBindingOut(captured.Binding),
		SeedSHA256: captured.SeedSHA256, NativeParents: append([]string(nil), captured.NativeParents...),
		CurrentWriterCheckedAtCapture: captured.CurrentWriterCheckedAtCapture,
		ProjectionQualified: false,
	}, nil
}

func structuralActivationNativeRequest(input space.StructuralActivationInput) object.StructuralActivationRecordRequest {
	return object.StructuralActivationRecordRequest{
		Binding: structuralActivationBindingIn(input.Binding), ExpectedSeedSHA256: input.ExpectedSeedSHA256,
		HistoryLimits: object.DefaultStructuralHistoryLimits(), SeedLimits: crdt.DefaultStructuralSeedLimits(),
	}
}

func structuralActivationPublicReceipt(value *object.StructuralActivationRecordReceipt,
	binding migrationintent.StructuralActivationBinding, callError error) (*space.StructuralActivationReceipt, error) {
	if value == nil {
		if callError == nil { callError = space.ErrStructuralActivationUnavailable }
		return nil, callError
	}
	if value.Contract != object.StructuralActivationRecordContract || value.Binding != binding ||
		value.ProjectionQualified {
		return nil, errors.Join(space.ErrStructuralActivationUnavailable, callError)
	}
	switch value.State {
	case "prepared", "obsolete", "outcome-pending", "stored-awaiting-projection":
	default:
		return nil, errors.Join(space.ErrStructuralActivationUnavailable, callError)
	}
	// Retain the original typed error alongside the observation, including a
	// lost native ACK. Do not convert an uncertain append into success or retry.
	return &space.StructuralActivationReceipt{
		Contract: space.StructuralActivationRecordServiceContract,
		Binding: structuralActivationBindingOut(value.Binding), SeedSHA256: value.SeedSHA256,
		ChangeID: value.ChangeID, RawSHA256: value.RawSHA256, PayloadSHA256: value.PayloadSHA256,
		NativeParents: append([]string(nil), value.NativeParents...), State: value.State,
		NativeRecordObserved: value.NativeRecordObserved,
		CurrentWriterCheckedAtAdmission: value.CurrentWriterCheckedAtAdmission,
		ProjectionQualified: false,
	}, callError
}

func (o *objectService) PrepareStructuralActivation(ctx context.Context,
	input space.StructuralActivationInput) (*space.StructuralActivationReceipt, error) {
	if err := o.structuralActivationRecordOwner(ctx, input.Contract); err != nil { return nil, err }
	request := structuralActivationNativeRequest(input)
	value, err := o.parent.store.PrepareStructuralActivationRecord(ctx, request)
	return structuralActivationPublicReceipt(value, request.Binding, err)
}

func (o *objectService) CommitStructuralActivation(ctx context.Context,
	input space.StructuralActivationInput) (*space.StructuralActivationReceipt, error) {
	if err := o.structuralActivationRecordOwner(ctx, input.Contract); err != nil { return nil, err }
	request := structuralActivationNativeRequest(input)
	value, err := o.parent.store.CommitStructuralActivationRecord(ctx, request)
	return structuralActivationPublicReceipt(value, request.Binding, err)
}

func (o *objectService) StructuralActivationStatus(ctx context.Context,
	request space.StructuralActivationStatusRequest) (*space.StructuralActivationReceipt, error) {
	if err := o.structuralActivationRecordOwner(ctx, request.Contract); err != nil { return nil, err }
	binding := structuralActivationBindingIn(request.Binding)
	value, err := o.parent.store.StructuralActivationRecordStatus(ctx, binding)
	return structuralActivationPublicReceipt(value, binding, err)
}
