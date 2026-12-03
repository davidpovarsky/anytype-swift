package spaceobjects

import (
	"context"
	"errors"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

type StructuralEditorCompletePreparationSource struct {
	Binding                            migrationintent.StructuralEditorGroupBinding
	Source                             *object.StructuralEditorCompleteSource
	CurrentStoreWriterCheckedAtCapture bool
}

func (s *Store) CaptureStructuralEditorCompletePreparation(ctx context.Context, objectID, epochCID, operationID string,
	rowIDs []string) (*StructuralEditorCompletePreparationSource, error) {
	if ctx == nil || s == nil || !structuralActivationStoreID(objectID) || !structuralActivationStoreID(epochCID) ||
		!migrationintent.ValidID(operationID) {
		return nil, ErrStructuralEditorStore
	}
	owned, err := structuralEditorOwnedRowIDs(rowIDs)
	if err != nil {
		return nil, err
	}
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
	source, err := native.CaptureStructuralEditorCompleteSource(ctx, epochCID, owned,
		object.DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	if err != nil {
		return nil, err
	}
	if source == nil || source.Window == nil || !source.Window.CompleteOperationClosureVerified ||
		!structuralEditorReadMatchesGrammar(source.Window.Editor, s.spaceId, objectID, epochCID, structural.TorahQuoteDataVersion) {
		return nil, ErrStructuralEditorStore
	}
	// As for quote capture, unavailable native input refuses before opening
	// the existing private journal. Capture creates no operation reservation.
	journal, err := s.structuralActivationStoreJournal(ctx)
	if err != nil {
		return nil, err
	}
	identity := journal.Identity()
	binding := migrationintent.StructuralEditorGroupBinding{StoreID: identity.StoreID, AccountID: identity.AccountID,
		SpaceID: identity.SpaceID, ObjectID: objectID, OperationID: operationID}
	if err = journal.CheckStructuralEditorGroupBinding(binding); err != nil {
		return nil, err
	}
	if err = s.structuralActivationStoreOwner(ctx); err != nil {
		return nil, err
	}
	return &StructuralEditorCompletePreparationSource{Binding: binding, Source: source, CurrentStoreWriterCheckedAtCapture: true}, nil
}

// Reuse the original Store lock, journal, Object and prepare/commit/status
// worker. Only immutable admission/whole-window preflight are selected here.
func (s *Store) withStructuralEditorComplete(ctx context.Context, request object.StructuralEditorGroupRequest,
	action func(*object.Object, *migrationintent.Store, object.StructuralEditorGroupRequest) (*object.StructuralEditorGroupReceipt, error)) (*object.StructuralEditorGroupReceipt, error) {
	return s.withStructuralEditorCompleteAdmission(ctx, request, nil, nil, nil, action)
}

// Closed additive operation mode; both callers use this original lock/journal/worker path.
func (s *Store) withStructuralEditorCompleteAdmission(ctx context.Context, request object.StructuralEditorGroupRequest,
	rich *structural.CompleteRichOperation, table *structural.CompleteTableOperation, validator structural.TableSourceValidator,
	action func(*object.Object, *migrationintent.Store, object.StructuralEditorGroupRequest) (*object.StructuralEditorGroupReceipt, error)) (*object.StructuralEditorGroupReceipt, error) {
	if ctx == nil || s == nil || action == nil || !structuralEditorStoreBudgets(request.HistoryLimits, request.SeedLimits, request.Limits) {
		return nil, ErrStructuralEditorStore
	}
	var owned object.StructuralEditorGroupRequest
	var err error
	if table != nil {
		if rich != nil { return nil, ErrStructuralEditorStore }; owned, err = object.OwnStructuralEditorTableGroupRequest(request, *table, validator)
	} else if rich == nil { owned, err = object.OwnStructuralEditorCompleteGroupRequest(request) } else { owned, err = object.OwnStructuralEditorRichGroupRequest(request, *rich) }
	if err != nil {
		return nil, err
	}
	binding := owned.Binding
	unlock := s.LockMigration()
	defer unlock()
	journal, err := s.structuralActivationStoreJournal(ctx)
	if err != nil {
		return nil, err
	}
	if err = journal.CheckStructuralEditorGroupBinding(binding); err != nil {
		return nil, err
	}
	native, err := s.Get(ctx, binding.ObjectID)
	if err != nil {
		return nil, err
	}
	if native == nil || native.Id() != binding.ObjectID {
		return nil, ErrStructuralEditorStore
	}
	value, callError := action(native, journal, owned)
	if value != nil {
		admitted := value.CompleteWindowRecordEvidence()
		if rich != nil { admitted = value.CompleteRichRecordEvidence() }
		if table != nil { admitted = value.CompleteTableRecordEvidence() }
		if !admitted || value.Binding != binding || value.EpochCID != owned.EpochCID ||
			value.SeedActivationCID != owned.SeedActivationCID || value.SeedSHA256 != owned.ExpectedSeedSHA256 ||
			value.ExpectedProjectionSHA256 != owned.ExpectedProjectionSHA256 || value.ProjectionQualified ||
			value.CurrentWriterLeaseGranted || value.GlobalConflictAcceptanceFinal {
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

func (s *Store) PrepareStructuralEditorCompleteGroup(ctx context.Context, request object.StructuralEditorGroupRequest) (*object.StructuralEditorGroupReceipt, error) {
	return s.withStructuralEditorComplete(ctx, request, func(native *object.Object, journal *migrationintent.Store, owned object.StructuralEditorGroupRequest) (*object.StructuralEditorGroupReceipt, error) {
		return native.PrepareStructuralEditorGroup(ctx, journal, owned)
	})
}

func (s *Store) CommitStructuralEditorCompleteGroup(ctx context.Context, request object.StructuralEditorGroupRequest) (*object.StructuralEditorGroupReceipt, error) {
	return s.withStructuralEditorComplete(ctx, request, func(native *object.Object, journal *migrationintent.Store, owned object.StructuralEditorGroupRequest) (*object.StructuralEditorGroupReceipt, error) {
		return native.CommitStructuralEditorGroup(ctx, journal, owned)
	})
}

func (s *Store) StructuralEditorCompleteGroupStatus(ctx context.Context, request object.StructuralEditorGroupRequest) (*object.StructuralEditorGroupReceipt, error) {
	return s.withStructuralEditorComplete(ctx, request, func(native *object.Object, journal *migrationintent.Store, owned object.StructuralEditorGroupRequest) (*object.StructuralEditorGroupReceipt, error) {
		return native.StructuralEditorGroupStatus(ctx, journal, owned)
	})
}
