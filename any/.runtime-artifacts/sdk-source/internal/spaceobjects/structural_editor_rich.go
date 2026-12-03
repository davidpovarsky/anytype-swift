package spaceobjects

import (
	"context"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

type StructuralEditorRichPreparationSource struct {
	Binding                            migrationintent.StructuralEditorGroupBinding
	Source                             *object.StructuralEditorRichSource
	CurrentStoreWriterCheckedAtCapture bool
}

func (s *Store) CaptureStructuralEditorRichPreparation(ctx context.Context, objectID, epochCID, operationID, projection string,
	parents []string, op structural.CompleteRichOperation) (*StructuralEditorRichPreparationSource, error) {
	if ctx == nil || s == nil || !structuralActivationStoreID(objectID) || !structuralActivationStoreID(epochCID) || !migrationintent.ValidID(operationID) || !migrationintent.ValidID(projection) || len(parents) == 0 || len(parents) > structural.DefaultLimits().Parents {
		return nil, ErrStructuralEditorStore
	}
	owned, _, err := object.OwnStructuralEditorRichOperation(op)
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
	source, err := native.CaptureStructuralEditorRichSource(ctx, epochCID, projection, ownedParents, owned,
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
	return &StructuralEditorRichPreparationSource{Binding: binding, Source: source, CurrentStoreWriterCheckedAtCapture: true}, nil
}

func (s *Store) PrepareStructuralEditorRichGroup(ctx context.Context, request object.StructuralEditorGroupRequest, op structural.CompleteRichOperation) (*object.StructuralEditorGroupReceipt, error) {
	return s.withStructuralEditorCompleteAdmission(ctx, request, &op, nil, nil, func(native *object.Object, journal *migrationintent.Store, owned object.StructuralEditorGroupRequest) (*object.StructuralEditorGroupReceipt, error) {
		return native.PrepareStructuralEditorGroup(ctx, journal, owned)
	})
}

func (s *Store) CommitStructuralEditorRichGroup(ctx context.Context, request object.StructuralEditorGroupRequest, op structural.CompleteRichOperation) (*object.StructuralEditorGroupReceipt, error) {
	return s.withStructuralEditorCompleteAdmission(ctx, request, &op, nil, nil, func(native *object.Object, journal *migrationintent.Store, owned object.StructuralEditorGroupRequest) (*object.StructuralEditorGroupReceipt, error) {
		return native.CommitStructuralEditorGroup(ctx, journal, owned)
	})
}

func (s *Store) StructuralEditorRichGroupStatus(ctx context.Context, request object.StructuralEditorGroupRequest, op structural.CompleteRichOperation) (*object.StructuralEditorGroupReceipt, error) {
	return s.withStructuralEditorCompleteAdmission(ctx, request, &op, nil, nil, func(native *object.Object, journal *migrationintent.Store, owned object.StructuralEditorGroupRequest) (*object.StructuralEditorGroupReceipt, error) {
		return native.StructuralEditorGroupStatus(ctx, journal, owned)
	})
}
