package spaceobjects

import (
	"context"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

type StructuralEditorTablePreparationSource struct {
	Binding                            migrationintent.StructuralEditorGroupBinding
	Source                             *object.StructuralEditorTableSource
	CurrentStoreWriterCheckedAtCapture bool
}

func (s *Store) CaptureStructuralEditorTablePreparation(ctx context.Context, objectID, epochCID, operationID, projection string,
	parents []string, op structural.CompleteTableOperation, validator structural.TableSourceValidator) (*StructuralEditorTablePreparationSource, error) {
	if ctx == nil || s == nil || !structuralActivationStoreID(objectID) || !structuralActivationStoreID(epochCID) || !migrationintent.ValidID(operationID) || !migrationintent.ValidID(projection) || len(parents) == 0 || len(parents) > structural.DefaultLimits().Parents || validator == nil {
		return nil, ErrStructuralEditorStore
	}
	owned, _, err := object.OwnStructuralEditorTableOperation(op)
	if err != nil {
		return nil, err
	}
	ownedParents := append([]string(nil), parents...)
	unlock := s.LockMigration()
	defer unlock()
	if err = s.structuralActivationStoreOwner(ctx); err != nil {
		return nil, err
	}
	native, err := s.Get(ctx, objectID)
	if err != nil {
		return nil, err
	}
	if native == nil || native.Id() != objectID {
		return nil, ErrStructuralEditorStore
	}
	source, err := native.CaptureStructuralEditorTableSource(ctx, epochCID, projection, ownedParents, owned, validator,
		object.DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	if err != nil {
		return nil, err
	}
	if source == nil || source.Window == nil || !source.Window.CompleteOperationClosureVerified || !structuralEditorReadMatchesGrammar(source.Window.Editor, s.spaceId, objectID, epochCID, structural.TorahQuoteDataVersion) {
		return nil, ErrStructuralEditorStore
	}
	journal, err := s.structuralActivationStoreJournal(ctx)
	if err != nil {
		return nil, err
	}
	identity := journal.Identity()
	binding := migrationintent.StructuralEditorGroupBinding{StoreID: identity.StoreID, AccountID: identity.AccountID, SpaceID: identity.SpaceID, ObjectID: objectID, OperationID: operationID}
	if err = journal.CheckStructuralEditorGroupBinding(binding); err != nil {
		return nil, err
	}
	if err = s.structuralActivationStoreOwner(ctx); err != nil {
		return nil, err
	}
	return &StructuralEditorTablePreparationSource{Binding: binding, Source: source, CurrentStoreWriterCheckedAtCapture: true}, nil
}

func (s *Store) PrepareStructuralEditorTableGroup(ctx context.Context, request object.StructuralEditorGroupRequest, op structural.CompleteTableOperation, validator structural.TableSourceValidator) (*object.StructuralEditorGroupReceipt, error) {
	return s.withStructuralEditorCompleteAdmission(ctx, request, nil, &op, validator, func(native *object.Object, journal *migrationintent.Store, owned object.StructuralEditorGroupRequest) (*object.StructuralEditorGroupReceipt, error) {
		return native.PrepareStructuralEditorGroup(ctx, journal, owned)
	})
}

func (s *Store) CommitStructuralEditorTableGroup(ctx context.Context, request object.StructuralEditorGroupRequest, op structural.CompleteTableOperation, validator structural.TableSourceValidator) (*object.StructuralEditorGroupReceipt, error) {
	return s.withStructuralEditorCompleteAdmission(ctx, request, nil, &op, validator, func(native *object.Object, journal *migrationintent.Store, owned object.StructuralEditorGroupRequest) (*object.StructuralEditorGroupReceipt, error) {
		return native.CommitStructuralEditorGroup(ctx, journal, owned)
	})
}

func (s *Store) StructuralEditorTableGroupStatus(ctx context.Context, request object.StructuralEditorGroupRequest, op structural.CompleteTableOperation, validator structural.TableSourceValidator) (*object.StructuralEditorGroupReceipt, error) {
	return s.withStructuralEditorCompleteAdmission(ctx, request, nil, &op, validator, func(native *object.Object, journal *migrationintent.Store, owned object.StructuralEditorGroupRequest) (*object.StructuralEditorGroupReceipt, error) {
		return native.StructuralEditorGroupStatus(ctx, journal, owned)
	})
}
