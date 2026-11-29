package spaceimpl

import (
	"bytes"
	"context"
	"errors"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/internal/spaceobjects"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync-sdk/space"
)

// Optional fixed-contract service on the ACTUAL loaded objectService. No
// alternate Store loader, callbacks, raw envelopes, authority flags or budget
// overrides are accepted from a caller. No existing interface/HTTP route changes.
var _ space.StructuralEditorService = (*objectService)(nil)

func (o *objectService) structuralEditorOwner(ctx context.Context, contract string) error {
	if contract != space.StructuralEditorServiceContract {
		return space.ErrStructuralEditorProtocol
	}
	if ctx == nil || o == nil || o.parent == nil || o.parent.store == nil {
		return space.ErrStructuralEditorUnavailable
	}
	return ctx.Err()
}

func structuralEditorBindingIn(value space.StructuralEditorBinding) migrationintent.StructuralEditorGroupBinding {
	return migrationintent.StructuralEditorGroupBinding{
		StoreID: value.StoreID, AccountID: value.AccountID, SpaceID: value.SpaceID,
		ObjectID: value.ObjectID, OperationID: value.OperationID,
	}
}
func structuralEditorBindingOut(value migrationintent.StructuralEditorGroupBinding) space.StructuralEditorBinding {
	return space.StructuralEditorBinding{
		StoreID: value.StoreID, AccountID: value.AccountID, SpaceID: value.SpaceID,
		ObjectID: value.ObjectID, OperationID: value.OperationID,
	}
}

func structuralEditorReadOut(value *object.StructuralEditorProjectionRead,
	objectID, epochCID string) (*space.StructuralEditorRead, error) {
	if value == nil || value.Contract != object.StructuralEditorProjectionReadContract ||
		value.Grammar != structural.EditorLifecycleDataVersion || value.Scope.ObjectID != objectID ||
		value.Scope.Dataset != "editor_blocks" || value.EpochCID != epochCID ||
		!value.CurrentSignedFrontierVerified || !value.WholeGroupSemanticsVerified ||
		!value.AtomicallyPublished || !value.Provisional || value.CurrentWriterLeaseGranted {
		return nil, space.ErrStructuralEditorUnavailable
	}
	out := &space.StructuralEditorRead{
		Contract: space.StructuralEditorServiceContract, Grammar: value.Grammar,
		SpaceID: value.Scope.SpaceID, ObjectID: value.Scope.ObjectID, Dataset: value.Scope.Dataset,
		EpochCID: value.EpochCID, SeedActivationCID: value.SeedActivationCID, SeedSHA256: value.SeedSHA256,
		HistorySHA256: value.HistorySHA256, ProjectionSHA256: value.ProjectionSHA256,
		NativeFrontier: append([]string(nil), value.NativeFrontier...),
		LocalAddSeq:    value.Position.AddSeq, LocalApplySeq: value.Position.ApplySeq,
		RetiredMarkers:                append([]string(nil), value.RetiredMarkers...),
		UnavailableMarkers:            append([]string(nil), value.UnavailableMarkers...),
		CurrentSignedFrontierVerified: true, WholeGroupSemanticsVerified: true,
		AtomicallyPublished: true, Provisional: true, CurrentWriterLeaseGranted: false,
	}
	for _, block := range value.Blocks {
		copied := space.StructuralEditorBlock{
			ID: block.ID, OriginID: block.OriginID, BirthCID: block.BirthCID, StateWriter: block.StateWriter,
			Type: block.Type, ParentID: block.ParentID, Position: block.Position,
			RawText: block.RawText, DisplayText: block.DisplayText, Editable: block.Editable, Literal: block.Literal,
			CanonicalContent: bytes.Clone(block.CanonicalContent), ContentSHA256: block.ContentSHA256,
			ParentCapturedID: block.ParentCapturedID, ParentOriginID: block.ParentOriginID,
		}
		for _, mark := range block.Marks {
			copied.Marks = append(copied.Marks, space.StructuralEditorMark{
				Marker: mark.Marker, StartUTF16: mark.StartUTF16, LengthUTF16: mark.LengthUTF16})
		}
		out.Blocks = append(out.Blocks, copied)
	}
	for _, binding := range value.Bindings {
		binding.Targets = append([]string(nil), binding.Targets...)
		out.Bindings = append(out.Bindings, binding)
	}
	for _, row := range value.Lineage {
		out.Lineage = append(out.Lineage, space.StructuralEditorLineage{
			ID: row.ID, OriginID: row.OriginID, BirthCID: row.BirthCID, StateWriter: row.StateWriter,
			Active: row.Active, PermanentlyDeleted: row.PermanentlyDeleted})
	}
	for _, outcome := range value.Outcomes {
		outcome.Related = append([]string(nil), outcome.Related...)
		out.Outcomes = append(out.Outcomes, outcome)
	}
	return out, nil
}

func structuralEditorSourceOut(value *object.StructuralEditorGroupSource,
	objectID, epochCID string) (*space.StructuralEditorSource, error) {
	if value == nil || value.Contract != object.StructuralEditorGroupSourceContract {
		return nil, space.ErrStructuralEditorUnavailable
	}
	read, err := structuralEditorReadOut(value.Read, objectID, epochCID)
	if err != nil {
		return nil, err
	}
	out := &space.StructuralEditorSource{Contract: space.StructuralEditorServiceContract,
		Read: read, GuardLogicalBytes: value.GuardLogicalBytes}
	for _, guard := range value.Guards {
		copied := space.StructuralEditorGuard{ID: guard.ID, StateWriter: guard.StateWriter, Whole: guard.Whole}
		for _, field := range guard.Fields {
			field.Value = bytes.Clone(field.Value)
			copied.Fields = append(copied.Fields, field)
		}
		out.Guards = append(out.Guards, copied)
	}
	return out, nil
}

func (o *objectService) ReadStructuralEditor(ctx context.Context, request space.StructuralEditorReadRequest) (
	*space.StructuralEditorRead, error) {
	if err := o.structuralEditorOwner(ctx, request.Contract); err != nil {
		return nil, err
	}
	value, err := o.parent.store.ReadStructuralEditorProjection(ctx, request.ObjectID, request.EpochCID)
	if err != nil {
		return nil, err
	}
	return structuralEditorReadOut(value, request.ObjectID, request.EpochCID)
}

func (o *objectService) ReadStructuralEditorSource(ctx context.Context, request space.StructuralEditorSourceRequest) (
	*space.StructuralEditorSource, error) {
	if err := o.structuralEditorOwner(ctx, request.Contract); err != nil {
		return nil, err
	}
	value, err := o.parent.store.ReadStructuralEditorGroupSource(ctx, request.ObjectID, request.EpochCID, request.RowIDs)
	if err != nil {
		return nil, err
	}
	return structuralEditorSourceOut(value, request.ObjectID, request.EpochCID)
}

func (o *objectService) CaptureStructuralEditorPreparation(ctx context.Context,
	request space.StructuralEditorPreparationCapture) (*space.StructuralEditorPreparationSource, error) {
	if err := o.structuralEditorOwner(ctx, request.Contract); err != nil {
		return nil, err
	}
	value, err := o.parent.store.CaptureStructuralEditorPreparationSource(ctx, request.ObjectID,
		request.EpochCID, request.OperationID, request.RowIDs)
	if err != nil {
		return nil, err
	}
	if value == nil || value.Contract != spaceobjects.StructuralEditorStoreSourceContract ||
		!value.CurrentStoreWriterCheckedAtCapture || value.CurrentWriterLeaseGranted {
		return nil, space.ErrStructuralEditorUnavailable
	}
	source, err := structuralEditorSourceOut(value.Source, request.ObjectID, request.EpochCID)
	if err != nil {
		return nil, err
	}
	return &space.StructuralEditorPreparationSource{
		Contract: space.StructuralEditorServiceContract, Binding: structuralEditorBindingOut(value.Binding),
		Source: source, CurrentStoreWriterCheckedAtCapture: true, CurrentWriterLeaseGranted: false,
	}, nil
}

func structuralEditorEpochIn(input space.StructuralEditorEpochInput) object.StructuralEditorEpochRequest {
	return object.StructuralEditorEpochRequest{
		Binding: structuralActivationBindingIn(input.Binding), SeedActivationCID: input.SeedActivationCID,
		ExpectedSeedSHA256: input.ExpectedSeedSHA256, HistoryLimits: object.DefaultStructuralHistoryLimits(),
		SeedLimits: crdt.DefaultStructuralSeedLimits(), Limits: structural.DefaultLimits(),
	}
}

func structuralEditorEpochOut(value *object.StructuralEditorEpochReceipt,
	request object.StructuralEditorEpochRequest, callError error) (*space.StructuralEditorEpochReceipt, error) {
	if value == nil {
		if callError == nil {
			callError = space.ErrStructuralEditorUnavailable
		}
		return nil, callError
	}
	if value.Contract != object.StructuralEditorEpochContract ||
		value.Grammar != structural.EditorLifecycleDataVersion || value.Binding != request.Binding ||
		value.SeedActivationCID != request.SeedActivationCID || value.SeedSHA256 != request.ExpectedSeedSHA256 ||
		value.ProjectionQualified {
		return nil, errors.Join(space.ErrStructuralEditorUnavailable, callError)
	}
	switch value.State {
	case "prepared", "obsolete", "outcome-pending", "stored-awaiting-projection":
	default:
		return nil, errors.Join(space.ErrStructuralEditorUnavailable, callError)
	}
	return &space.StructuralEditorEpochReceipt{
		Contract: space.StructuralEditorServiceContract, Grammar: value.Grammar,
		Binding:           structuralActivationBindingOut(value.Binding),
		SeedActivationCID: value.SeedActivationCID, SeedSHA256: value.SeedSHA256,
		SeedCheckpointSHA256: value.SeedCheckpointSHA256, ChangeID: value.ChangeID,
		RawSHA256: value.RawSHA256, PayloadSHA256: value.PayloadSHA256,
		NativeParents: append([]string(nil), value.NativeParents...), State: value.State,
		NativeRecordObserved:            value.NativeRecordObserved,
		CurrentWriterCheckedAtAdmission: value.CurrentWriterCheckedAtAdmission, ProjectionQualified: false,
	}, callError
}

func (o *objectService) PrepareStructuralEditorEpoch(ctx context.Context, input space.StructuralEditorEpochInput) (
	*space.StructuralEditorEpochReceipt, error) {
	if err := o.structuralEditorOwner(ctx, input.Contract); err != nil {
		return nil, err
	}
	request := structuralEditorEpochIn(input)
	value, err := o.parent.store.PrepareStructuralEditorEpoch(ctx, request)
	return structuralEditorEpochOut(value, request, err)
}

func (o *objectService) CommitStructuralEditorEpoch(ctx context.Context, input space.StructuralEditorEpochInput) (
	*space.StructuralEditorEpochReceipt, error) {
	if err := o.structuralEditorOwner(ctx, input.Contract); err != nil {
		return nil, err
	}
	request := structuralEditorEpochIn(input)
	value, err := o.parent.store.CommitStructuralEditorEpoch(ctx, request)
	return structuralEditorEpochOut(value, request, err)
}

func (o *objectService) StructuralEditorEpochStatus(ctx context.Context, input space.StructuralEditorEpochInput) (
	*space.StructuralEditorEpochReceipt, error) {
	if err := o.structuralEditorOwner(ctx, input.Contract); err != nil {
		return nil, err
	}
	request := structuralEditorEpochIn(input)
	value, err := o.parent.store.StructuralEditorEpochStatus(ctx, request)
	return structuralEditorEpochOut(value, request, err)
}

func structuralEditorGroupIn(input space.StructuralEditorGroupInput) object.StructuralEditorGroupRequest {
	return object.StructuralEditorGroupRequest{
		Binding: structuralEditorBindingIn(input.Binding), EpochCID: input.EpochCID,
		SeedActivationCID: input.SeedActivationCID, ExpectedSeedSHA256: input.ExpectedSeedSHA256,
		ExpectedProjectionSHA256: input.ExpectedProjectionSHA256,
		ExpectedNativeParents:    input.ExpectedNativeParents, Group: input.Group,
		HistoryLimits: object.DefaultStructuralHistoryLimits(), SeedLimits: crdt.DefaultStructuralSeedLimits(),
		Limits: structural.DefaultLimits(),
	}
}

func structuralEditorGroupOut(value *object.StructuralEditorGroupReceipt,
	request object.StructuralEditorGroupRequest, callError error) (*space.StructuralEditorGroupReceipt, error) {
	// Preserve the original typed native error and expose its bounded conflict
	// through a public DATA error. Neither one supplies admission authority.
	var conflict *object.StructuralEditorGroupConflict
	if errors.As(callError, &conflict) {
		callError = errors.Join(callError, &space.StructuralEditorConflict{
			ChangeID: conflict.ChangeID, Status: string(conflict.Status), Code: string(conflict.Code)})
	}
	if value == nil {
		if callError == nil {
			callError = space.ErrStructuralEditorUnavailable
		}
		return nil, callError
	}
	if value.Contract != object.StructuralEditorGroupRecordContract ||
		value.Grammar != structural.EditorLifecycleDataVersion || value.Binding != request.Binding ||
		value.EpochCID != request.EpochCID || value.SeedActivationCID != request.SeedActivationCID ||
		value.SeedSHA256 != request.ExpectedSeedSHA256 ||
		value.ExpectedProjectionSHA256 != request.ExpectedProjectionSHA256 ||
		value.ProjectionQualified || value.CurrentWriterLeaseGranted || value.GlobalConflictAcceptanceFinal {
		return nil, errors.Join(space.ErrStructuralEditorUnavailable, callError)
	}
	switch value.State {
	case "prepared", "obsolete", "outcome-pending", "stored-awaiting-current-read":
	default:
		return nil, errors.Join(space.ErrStructuralEditorUnavailable, callError)
	}
	return &space.StructuralEditorGroupReceipt{
		Contract: space.StructuralEditorServiceContract, Grammar: value.Grammar,
		Binding: structuralEditorBindingOut(value.Binding), EpochCID: value.EpochCID,
		SeedActivationCID: value.SeedActivationCID, SeedSHA256: value.SeedSHA256,
		ExpectedProjectionSHA256: value.ExpectedProjectionSHA256, ChangeID: value.ChangeID,
		RawSHA256: value.RawSHA256, PayloadSHA256: value.PayloadSHA256,
		NativeParents:   append([]string(nil), value.NativeParents...),
		NativeRecordIDs: append([]string(nil), value.NativeRecordIDs...), State: value.State,
		NativeRecordObserved:                 value.NativeRecordObserved,
		CurrentWriterCheckedAtAdmission:      value.CurrentWriterCheckedAtAdmission,
		CandidateSemanticsCheckedAtAdmission: value.CandidateSemanticsCheckedAtAdmission,
		CurrentWriterLeaseGranted:            false, ProjectionQualified: false, GlobalConflictAcceptanceFinal: false,
	}, callError
}

func (o *objectService) PrepareStructuralEditorGroup(ctx context.Context, input space.StructuralEditorGroupInput) (
	*space.StructuralEditorGroupReceipt, error) {
	if err := o.structuralEditorOwner(ctx, input.Contract); err != nil {
		return nil, err
	}
	request := structuralEditorGroupIn(input)
	value, err := o.parent.store.PrepareStructuralEditorGroup(ctx, request)
	return structuralEditorGroupOut(value, request, err)
}

func (o *objectService) CommitStructuralEditorGroup(ctx context.Context, input space.StructuralEditorGroupInput) (
	*space.StructuralEditorGroupReceipt, error) {
	if err := o.structuralEditorOwner(ctx, input.Contract); err != nil {
		return nil, err
	}
	request := structuralEditorGroupIn(input)
	value, err := o.parent.store.CommitStructuralEditorGroup(ctx, request)
	return structuralEditorGroupOut(value, request, err)
}

func (o *objectService) StructuralEditorGroupStatus(ctx context.Context, input space.StructuralEditorGroupInput) (
	*space.StructuralEditorGroupReceipt, error) {
	if err := o.structuralEditorOwner(ctx, input.Contract); err != nil {
		return nil, err
	}
	request := structuralEditorGroupIn(input)
	value, err := o.parent.store.StructuralEditorGroupStatus(ctx, request)
	return structuralEditorGroupOut(value, request, err)
}
