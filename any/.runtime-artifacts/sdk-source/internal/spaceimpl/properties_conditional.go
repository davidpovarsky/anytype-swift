package spaceimpl

import (
	"context"
	"errors"
	"fmt"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/internal/properties"
	"github.com/anyproto/any-sync-sdk/internal/schema"
	"github.com/anyproto/any-sync-sdk/space"
)

func (p *propertiesAPI) SetConditional(ctx context.Context, objectId, typeId string, patch map[string]any, expectedApplySeq uint64) (space.ModifyResult, error) {
	if len(patch) == 0 {
		return space.ModifyResult{}, fmt.Errorf("%w: nonempty patch required", crdt.ErrValidation)
	}
	return p.SetConditionalValidated(ctx, objectId, typeId, patch, expectedApplySeq, nil)
}

func (p *propertiesAPI) SetConditionalValidated(ctx context.Context, objectId, typeId string, patch map[string]any, expectedApplySeq uint64, validate func([]space.PropertyDef) error, requiredTypeDatasets ...space.TypeDatasetRequirement) (space.ModifyResult, error) {
	if objectId == "" || typeId == "" {
		return space.ModifyResult{}, fmt.Errorf("%w: objectId and ownerId required", crdt.ErrValidation)
	}
	if len(requiredTypeDatasets) > 16 {
		return space.ModifyResult{}, crdt.ErrValidation
	}
	route, _, err := resolveRoute(p.parent.store.Registry(), typeId, patch)
	if err != nil {
		return space.ModifyResult{}, err
	}
	if route != schema.ScopeSynced {
		return space.ModifyResult{}, fmt.Errorf("%w: SetConditional supports synced properties only", crdt.ErrValidation)
	}
	arena := &anyenc.Arena{}
	ops, err := patchOps(arena, typeId, patch)
	if err != nil {
		return space.ModifyResult{}, err
	}
	dataVersion, err := dataVersionForType(ctx, p.parent.store.Registry(), typeId)
	if err != nil {
		return space.ModifyResult{}, err
	}
	obj, err := p.parent.store.Get(ctx, objectId)
	if err != nil {
		return space.ModifyResult{}, err
	}
	ch := crdt.Change{Dataset: properties.Dataset, DataVersion: dataVersion, Records: []crdt.RecordChange{{Id: objectId, Ops: ops}}}
	ch.NativeObjectPolicy = true
	// Only this validated, per-object conditional API admits empty patches.
	// They still acquire current membership/owner definitions and final ACL.
	ch.NativeConditionalNoop = len(patch) == 0
	ch.NativeDefinitionOwners = []string{typeId}
	for _, required := range requiredTypeDatasets {
		if required.Module == "" || required.Dataset == "" {
			return space.ModifyResult{}, crdt.ErrValidation
		}
		ch.NativeTypeDatasets = append(ch.NativeTypeDatasets, crdt.NativeTypeDatasetRequirement{Module: required.Module, Dataset: required.Dataset, Canonical: required.Canonical})
	}
	if validate != nil {
		ch.NativeDefinitionValidation = func() error {
			defs, err := p.parent.types.Properties(ctx, typeId)
			if err != nil {
				return err
			}
			return validate(defs)
		}
	}
	result, err := p.parent.localWriteRetryObjectIf(ctx, obj, objectId, ch, expectedApplySeq)
	if err != nil {
		return space.ModifyResult{}, err
	}
	return modifyResultFromWrite(result), nil
}

func (s *spaceImpl) localWriteRetryObjectIf(ctx context.Context, obj *object.Object, objectId string, ch crdt.Change, seq uint64) (object.WriteResult, error) {
	result, err := obj.LocalWriteIfObject(ctx, ch, seq)
	if !errors.Is(err, object.ErrClosed) {
		return result, wrapSlotErr(err)
	}
	fresh, err := s.store.Get(ctx, objectId)
	if err != nil {
		return object.WriteResult{}, err
	}
	result, err = fresh.LocalWriteIfObject(ctx, ch, seq)
	return result, wrapSlotErr(err)
}

func checkObjectConditionalBatch(batch space.ModifyBatch) error {
	if batch.IfObjectUnchangedSince == nil {
		return nil
	}
	if batch.IfUnchangedSince != nil || (batch.Scope != 0 && batch.Scope != space.ScopeSynced) || batch.Dataset != properties.Dataset || len(batch.Records) != 1 || batch.Records[0].Id != batch.ObjectId || batch.Records[0].Upsert {
		return fmt.Errorf("%w: IfObjectUnchangedSince requires one explicit non-upsert objects row in synced scope and no other precondition", crdt.ErrValidation)
	}
	return nil
}
