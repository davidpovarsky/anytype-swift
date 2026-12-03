package spaceobjects

import (
	"context"
	"errors"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/space"
)

// Read-only facet on the ORIGINAL locked view. It does not load an undeclared
// dependency or turn client-supplied comparison JSON into a definition.
func (v lockedReadView) StructuralRelationDefinitionKind(id string) (string, bool, error) {
	kind, err := v.definitionKind(id)
	if err != nil {
		return "", false, err
	}
	// Original definitionKind has already verified the exact held dynamic
	// owner row/id/Space/type-or-collection marker when this is empty.
	dynamic := v.store.staticOwnerKind(id) == "" && v.objects[id] != nil
	return kind, dynamic, nil
}

func (s *Store) CaptureStructuralRelationValue(ctx context.Context, in space.StructuralRelationValueCapture,
	resolve object.StructuralRelationDefinitionResolver) (*space.StructuralRelationValueProposal, error) {
	owned, err := object.OwnStructuralRelationCapture(in)
	if err != nil {
		return nil, err
	}
	if ctx == nil || s == nil || resolve == nil {
		return nil, ErrStructuralEditorStore
	}
	unlock := s.LockMigration()
	defer unlock()
	journal, err := s.structuralActivationStoreJournal(ctx)
	if err != nil {
		return nil, err
	}
	id := journal.Identity()
	binding := migrationintent.StructuralEditorGroupBinding{StoreID: id.StoreID, AccountID: id.AccountID, SpaceID: id.SpaceID, ObjectID: owned.ObjectID, OperationID: owned.OperationID}
	if err = journal.CheckStructuralEditorGroupBinding(binding); err != nil {
		return nil, err
	}
	native, err := s.Get(ctx, owned.ObjectID)
	if err != nil {
		return nil, err
	}
	if native == nil || native.Id() != owned.ObjectID {
		return nil, ErrStructuralEditorStore
	}
	value, err := native.CaptureStructuralRelationValue(ctx, journal, binding, owned, resolve)
	if err != nil {
		return nil, err
	}
	if value == nil || !value.CurrentStoreWriterCheckedAtCapture || value.CurrentWriterLeaseGranted || value.Input.Binding.StoreID != id.StoreID || value.Input.Binding.AccountID != id.AccountID || value.Input.Binding.SpaceID != id.SpaceID || value.Input.Binding.ObjectID != owned.ObjectID || value.Input.Binding.OperationID != owned.OperationID {
		return nil, ErrStructuralEditorStore
	}
	if err = s.structuralActivationStoreOwner(ctx); err != nil {
		return nil, err
	}
	return value, nil
}

// Same Store LockMigration/journal/Object worker as the original editor.
// Only the closed relation admission supplies ordered definition locking.
func (s *Store) withStructuralRelationValue(ctx context.Context, in space.StructuralRelationValueInput,
	resolve object.StructuralRelationDefinitionResolver, prepare bool,
	action func(*object.Object, context.Context, *migrationintent.Store, object.StructuralEditorGroupRequest) (*object.StructuralEditorGroupReceipt, error)) (*object.StructuralEditorGroupReceipt, error) {
	owned, _, err := object.OwnStructuralRelationInput(in)
	if err != nil {
		return nil, err
	}
	if ctx == nil || s == nil || resolve == nil || action == nil {
		return nil, ErrStructuralEditorStore
	}
	unlock := s.LockMigration()
	defer unlock()
	journal, err := s.structuralActivationStoreJournal(ctx)
	if err != nil {
		return nil, err
	}
	b := owned.Binding
	binding := migrationintent.StructuralEditorGroupBinding{StoreID: b.StoreID, AccountID: b.AccountID, SpaceID: b.SpaceID, ObjectID: b.ObjectID, OperationID: b.OperationID}
	if err = journal.CheckStructuralEditorGroupBinding(binding); err != nil {
		return nil, err
	}
	native, err := s.Get(ctx, b.ObjectID)
	if err != nil {
		return nil, err
	}
	if native == nil || native.Id() != b.ObjectID {
		return nil, ErrStructuralEditorStore
	}
	value, callError := native.WithStructuralRelationValue(ctx, journal, owned, resolve, prepare, func(ctx context.Context, journal *migrationintent.Store, request object.StructuralEditorGroupRequest) (*object.StructuralEditorGroupReceipt, error) {
		return action(native, ctx, journal, request)
	})
	if value != nil {
		if !value.StructuralRelationRecordEvidence() || value.Binding != binding || value.EpochCID != owned.EpochCID || value.SeedActivationCID != owned.SeedActivationCID || value.SeedSHA256 != owned.ExpectedSeedSHA256 || value.ExpectedProjectionSHA256 != owned.ExpectedProjectionSHA256 || len(value.NativeRecordIDs) != 1 || value.NativeRecordIDs[0] != b.ObjectID || value.ProjectionQualified || value.CurrentWriterLeaseGranted || value.GlobalConflictAcceptanceFinal {
			return nil, errors.Join(ErrStructuralEditorStore, callError)
		}
		switch value.State {
		case "prepared", "obsolete", "outcome-pending", "stored-awaiting-current-read":
		default:
			return nil, errors.Join(ErrStructuralEditorStore, callError)
		}
	}
	if callError != nil {
		return value, callError
	}
	if value == nil || !value.CurrentWriterCheckedAtAdmission {
		return nil, ErrStructuralEditorStore
	}
	if err = s.structuralActivationStoreOwner(ctx); err != nil {
		return value, err
	}
	return value, nil
}

func (s *Store) PrepareStructuralRelationValue(ctx context.Context, in space.StructuralRelationValueInput, resolve object.StructuralRelationDefinitionResolver) (*object.StructuralEditorGroupReceipt, error) {
	return s.withStructuralRelationValue(ctx, in, resolve, true, func(o *object.Object, ctx context.Context, j *migrationintent.Store, r object.StructuralEditorGroupRequest) (*object.StructuralEditorGroupReceipt, error) {
		return o.PrepareStructuralEditorGroup(ctx, j, r)
	})
}
func (s *Store) CommitStructuralRelationValue(ctx context.Context, in space.StructuralRelationValueInput, resolve object.StructuralRelationDefinitionResolver) (*object.StructuralEditorGroupReceipt, error) {
	return s.withStructuralRelationValue(ctx, in, resolve, false, func(o *object.Object, ctx context.Context, j *migrationintent.Store, r object.StructuralEditorGroupRequest) (*object.StructuralEditorGroupReceipt, error) {
		return o.CommitStructuralEditorGroup(ctx, j, r)
	})
}
func (s *Store) StructuralRelationValueStatus(ctx context.Context, in space.StructuralRelationValueInput, resolve object.StructuralRelationDefinitionResolver) (*object.StructuralEditorGroupReceipt, error) {
	return s.withStructuralRelationValue(ctx, in, resolve, false, func(o *object.Object, ctx context.Context, j *migrationintent.Store, r object.StructuralEditorGroupRequest) (*object.StructuralEditorGroupReceipt, error) {
		return o.StructuralEditorGroupStatus(ctx, j, r)
	})
}
