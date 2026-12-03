package spaceimpl

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/internal/schema"
	"github.com/anyproto/any-sync-sdk/space"
)

var _ space.StructuralRelationValueService = (*objectService)(nil)

func (o *objectService) structuralRelationOwner(ctx context.Context, contract string) error {
	if contract != space.StructuralRelationValueContract {
		return space.ErrStructuralEditorProtocol
	}
	return o.structuralEditorOwner(ctx, space.StructuralEditorServiceContract)
}

func (o *objectService) structuralRelationResolver(ctx context.Context, op space.StructuralRelationValueOperation, validator space.StructuralRelationValueValidator) object.StructuralRelationDefinitionResolver {
	return func() (space.PropertyDef, string, error) {
		bad := func(err error) (space.PropertyDef, string, error) {
			return space.PropertyDef{}, "", errors.Join(object.ErrStructuralRelationValue, err)
		}
		if validator == nil {
			return bad(nil)
		}
		valuesRaw, err := json.Marshal(op.Values)
		if err != nil {
			return bad(err)
		}
		var values any
		if err = json.Unmarshal(valuesRaw, &values); err != nil {
			return bad(err)
		}
		patch := map[string]any{op.PropertyID: values}
		route, props, err := resolveRoute(o.parent.store.Registry(), op.OwnerID, patch)
		if err != nil || route != schema.ScopeSynced {
			return bad(err)
		}
		if err = validateRoutedPatch(op.OwnerID, patch, props, route); err != nil {
			return bad(err)
		}
		defs, err := o.parent.types.Properties(ctx, op.OwnerID)
		if err != nil {
			return bad(err)
		}
		var selected space.PropertyDef
		found := 0
		for _, definition := range defs {
			if definition.Id == op.PropertyID {
				selected = definition
				found++
			}
		}
		if found != 1 || selected.Kind != space.PropertyKindArray || (selected.Items != nil && selected.Items.Kind != space.PropertyKindString) || selected.Scope != space.ScopeSynced || selected.XFormat["type"] != "relation" {
			return bad(nil)
		}
		definitionRaw, err := json.Marshal(selected)
		if err != nil || len(definitionRaw) > 65536 {
			return bad(err)
		}
		var callbackDefinition space.PropertyDef
		if err = json.Unmarshal(definitionRaw, &callbackDefinition); err != nil {
			return bad(err)
		}
		callbackValues := append([]string{}, op.Values...)
		if err = validator(callbackDefinition, callbackValues); err != nil {
			return bad(err)
		}
		// A compiled validator checks rather than rewriting either input.
		afterDefinition, err := json.Marshal(callbackDefinition)
		if err != nil || !bytes.Equal(afterDefinition, definitionRaw) {
			return bad(err)
		}
		afterValues, err := json.Marshal(callbackValues)
		if err != nil || !bytes.Equal(afterValues, valuesRaw) {
			return bad(err)
		}
		version, err := dataVersionForType(ctx, o.parent.store.Registry(), op.OwnerID)
		if err != nil {
			return bad(err)
		}
		return selected, version, nil
	}
}

func (o *objectService) CaptureStructuralRelationValue(ctx context.Context, in space.StructuralRelationValueCapture, validator space.StructuralRelationValueValidator) (*space.StructuralRelationValueProposal, error) {
	if err := o.structuralRelationOwner(ctx, in.Contract); err != nil {
		return nil, err
	}
	owned, err := object.OwnStructuralRelationCapture(in)
	if err != nil || validator == nil {
		return nil, errors.Join(space.ErrStructuralEditorProtocol, err)
	}
	return o.parent.store.CaptureStructuralRelationValue(ctx, owned, o.structuralRelationResolver(ctx, owned.Operation, validator))
}

func structuralRelationOut(value *object.StructuralEditorGroupReceipt, in space.StructuralRelationValueInput, callError error) (*space.StructuralRelationValueResult, error) {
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
	b := in.Binding
	if !value.StructuralRelationRecordEvidence() || value.Binding.StoreID != b.StoreID || value.Binding.AccountID != b.AccountID || value.Binding.SpaceID != b.SpaceID || value.Binding.ObjectID != b.ObjectID || value.Binding.OperationID != b.OperationID || value.EpochCID != in.EpochCID || value.SeedActivationCID != in.SeedActivationCID || value.SeedSHA256 != in.ExpectedSeedSHA256 || value.ExpectedProjectionSHA256 != in.ExpectedProjectionSHA256 || len(value.NativeRecordIDs) != 1 || value.NativeRecordIDs[0] != b.ObjectID || value.CurrentWriterLeaseGranted || value.ProjectionQualified || value.GlobalConflictAcceptanceFinal {
		return nil, errors.Join(space.ErrStructuralEditorUnavailable, callError)
	}
	record := &space.StructuralEditorGroupReceipt{Contract: space.StructuralEditorServiceContract, Grammar: value.Grammar, Binding: b, EpochCID: value.EpochCID, SeedActivationCID: value.SeedActivationCID, SeedSHA256: value.SeedSHA256, ExpectedProjectionSHA256: value.ExpectedProjectionSHA256, ChangeID: value.ChangeID, RawSHA256: value.RawSHA256, PayloadSHA256: value.PayloadSHA256, NativeParents: append([]string(nil), value.NativeParents...), NativeRecordIDs: append([]string(nil), value.NativeRecordIDs...), State: value.State, NativeRecordObserved: value.NativeRecordObserved, CurrentWriterCheckedAtAdmission: value.CurrentWriterCheckedAtAdmission, CandidateSemanticsCheckedAtAdmission: value.CandidateSemanticsCheckedAtAdmission, CurrentWriterLeaseGranted: false, ProjectionQualified: false, GlobalConflictAcceptanceFinal: false}
	return &space.StructuralRelationValueResult{Contract: space.StructuralRelationValueContract, Record: record}, callError
}

func (o *objectService) PrepareStructuralRelationValue(ctx context.Context, in space.StructuralRelationValueInput, validator space.StructuralRelationValueValidator) (*space.StructuralRelationValueResult, error) {
	if err := o.structuralRelationOwner(ctx, in.Contract); err != nil {
		return nil, err
	}
	owned, _, err := object.OwnStructuralRelationInput(in)
	if err != nil || validator == nil {
		return nil, errors.Join(space.ErrStructuralEditorProtocol, err)
	}
	value, err := o.parent.store.PrepareStructuralRelationValue(ctx, owned, o.structuralRelationResolver(ctx, owned.Operation, validator))
	return structuralRelationOut(value, owned, err)
}
func (o *objectService) CommitStructuralRelationValue(ctx context.Context, in space.StructuralRelationValueInput, validator space.StructuralRelationValueValidator) (*space.StructuralRelationValueResult, error) {
	if err := o.structuralRelationOwner(ctx, in.Contract); err != nil {
		return nil, err
	}
	owned, _, err := object.OwnStructuralRelationInput(in)
	if err != nil || validator == nil {
		return nil, errors.Join(space.ErrStructuralEditorProtocol, err)
	}
	value, err := o.parent.store.CommitStructuralRelationValue(ctx, owned, o.structuralRelationResolver(ctx, owned.Operation, validator))
	return structuralRelationOut(value, owned, err)
}
func (o *objectService) StructuralRelationValueStatus(ctx context.Context, in space.StructuralRelationValueInput, validator space.StructuralRelationValueValidator) (*space.StructuralRelationValueResult, error) {
	if err := o.structuralRelationOwner(ctx, in.Contract); err != nil {
		return nil, err
	}
	owned, _, err := object.OwnStructuralRelationInput(in)
	if err != nil || validator == nil {
		return nil, errors.Join(space.ErrStructuralEditorProtocol, err)
	}
	value, err := o.parent.store.StructuralRelationValueStatus(ctx, owned, o.structuralRelationResolver(ctx, owned.Operation, validator))
	return structuralRelationOut(value, owned, err)
}
