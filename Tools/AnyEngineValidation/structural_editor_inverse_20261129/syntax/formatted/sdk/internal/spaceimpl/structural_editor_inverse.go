package spaceimpl

import (
	"context"
	"encoding/json"
	"errors"

	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/internal/spaceobjects"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync-sdk/space"
)

var _ space.StructuralEditorInverseService = (*objectService)(nil)

func structuralEditorInversePublicError(err error) error {
	if errors.Is(err, object.ErrStructuralEditorInverseSource) ||
		errors.Is(err, structural.ErrUnsupportedInverse) {
		return errors.Join(err, space.ErrStructuralEditorInverseUnavailable)
	}
	return err
}

func structuralEditorInverseOut(value *object.StructuralEditorInverseSource,
	objectID, epochCID, targetChangeID string, kind structural.Kind) (*space.StructuralEditorInverseSource, error) {
	if value == nil || value.Contract != object.StructuralEditorInverseSourceContract ||
		value.TargetChangeID != targetChangeID || value.Kind != kind ||
		(kind != structural.Undo && kind != structural.Redo) ||
		value.Group.Epoch != epochCID || value.Group.InverseOf != targetChangeID || value.Group.Kind != kind ||
		!value.RetainedAppliedReceiptVerified || value.CandidateSemanticsCheckedAtCapture ||
		value.CurrentWriterLeaseGranted {
		return nil, space.ErrStructuralEditorUnavailable
	}
	read, err := structuralEditorReadOut(value.Read, objectID, epochCID)
	if err != nil {
		return nil, err
	}
	// The private native source has already bounded this group. Recheck the
	// closed DATA grammar before an additional public ownership copy; neither
	// this conversion nor the returned Group grants native write authority.
	limits := structural.DefaultLimits()
	if _, err = structural.EncodeEditorLifecycleRecords(structural.Scope{
		SpaceID: read.SpaceID, ObjectID: objectID, Dataset: "editor_blocks",
	}, value.Group, limits); err != nil {
		return nil, err
	}
	raw, err := json.Marshal(value.Group)
	if err != nil || len(raw) > limits.GroupBytes {
		return nil, space.ErrStructuralEditorUnavailable
	}
	var group space.StructuralEditorGroup
	if err = json.Unmarshal(raw, &group); err != nil {
		return nil, err
	}
	return &space.StructuralEditorInverseSource{
		Contract: space.StructuralEditorServiceContract, Read: read,
		TargetChangeID: targetChangeID, Kind: kind, Group: group,
		RetainedAppliedReceiptVerified: true, CandidateSemanticsCheckedAtCapture: false,
		CurrentWriterLeaseGranted: false,
	}, nil
}

func (o *objectService) ReadStructuralEditorInverse(ctx context.Context,
	request space.StructuralEditorInverseRequest) (*space.StructuralEditorInverseSource, error) {
	if err := o.structuralEditorOwner(ctx, request.Contract); err != nil {
		return nil, err
	}
	value, err := o.parent.store.ReadStructuralEditorInverseSource(ctx, request.ObjectID,
		request.EpochCID, request.TargetChangeID, request.Kind)
	if err != nil {
		return nil, structuralEditorInversePublicError(err)
	}
	return structuralEditorInverseOut(value, request.ObjectID, request.EpochCID, request.TargetChangeID, request.Kind)
}

func (o *objectService) CaptureStructuralEditorInversePreparation(ctx context.Context,
	request space.StructuralEditorInversePreparationCapture) (*space.StructuralEditorInversePreparationSource, error) {
	if err := o.structuralEditorOwner(ctx, request.Contract); err != nil {
		return nil, err
	}
	value, err := o.parent.store.CaptureStructuralEditorInversePreparationSource(ctx, request.ObjectID,
		request.EpochCID, request.TargetChangeID, request.OperationID, request.Kind)
	if err != nil {
		return nil, structuralEditorInversePublicError(err)
	}
	if value == nil || value.Contract != spaceobjects.StructuralEditorInversePreparationContract ||
		value.Binding.ObjectID != request.ObjectID || value.Binding.OperationID != request.OperationID ||
		!value.CurrentStoreWriterCheckedAtCapture || value.CurrentWriterLeaseGranted {
		return nil, space.ErrStructuralEditorUnavailable
	}
	source, err := structuralEditorInverseOut(value.Source, request.ObjectID, request.EpochCID,
		request.TargetChangeID, request.Kind)
	if err != nil {
		return nil, err
	}
	if value.Binding.SpaceID != source.Read.SpaceID {
		return nil, space.ErrStructuralEditorUnavailable
	}
	input := space.StructuralEditorGroupInput{
		Contract: space.StructuralEditorServiceContract, Binding: structuralEditorBindingOut(value.Binding),
		EpochCID: source.Read.EpochCID, SeedActivationCID: source.Read.SeedActivationCID,
		ExpectedSeedSHA256: source.Read.SeedSHA256, ExpectedProjectionSHA256: source.Read.ProjectionSHA256,
		ExpectedNativeParents: append([]string(nil), source.Read.NativeFrontier...), Group: source.Group,
	}
	return &space.StructuralEditorInversePreparationSource{
		Contract: space.StructuralEditorServiceContract, Read: source.Read,
		TargetChangeID: request.TargetChangeID, Kind: request.Kind, Input: input,
		RetainedAppliedReceiptVerified: true, CandidateSemanticsCheckedAtCapture: false,
		CurrentStoreWriterCheckedAtCapture: true, CurrentWriterLeaseGranted: false,
	}, nil
}
