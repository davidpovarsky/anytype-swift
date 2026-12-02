package spaceobjects

import (
	"context"
	"errors"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync-sdk/space"
)

type TorahQuotePreparationSource struct {
	Binding                            migrationintent.StructuralEditorGroupBinding
	Compound                           structural.TorahQuoteGroup
	CurrentStoreWriterCheckedAtCapture bool
}

// Read uses the same loaded native Store/Object. No private write journal is
// opened to discover an epoch or a document's association effects.
func (s *Store) ReadTorahQuoteInsertions(ctx context.Context, objectID, epochCID string) (*object.TorahQuoteAssociationRead, error) {
	if !structuralActivationStoreID(objectID) || (epochCID != "" && !structuralActivationStoreID(epochCID)) {
		return nil, ErrStructuralEditorStore
	}
	if err := s.structuralEditorReadOwner(ctx); err != nil {
		return nil, err
	}
	native, err := s.Get(ctx, objectID)
	if err != nil {
		return nil, err
	}
	if native == nil || native.Id() != objectID {
		return nil, ErrStructuralEditorStore
	}
	value, err := native.ReadTorahQuoteInsertions(ctx, epochCID, object.DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	if err != nil {
		return nil, err
	}
	if value == nil || !value.CompleteOperationClosureVerified || value.Editor == nil ||
		(epochCID != "" && value.Editor.EpochCID != epochCID) ||
		!structuralEditorReadMatchesGrammar(value.Editor, s.spaceId, objectID, value.Editor.EpochCID, structural.TorahQuoteDataVersion) {
		return nil, ErrStructuralEditorStore
	}
	if err = s.structuralEditorReadOwner(ctx); err != nil {
		return nil, err
	}
	return value, nil
}

func (s *Store) CaptureTorahQuotePreparation(ctx context.Context, input space.TorahQuoteInsertionCapture) (*TorahQuotePreparationSource, error) {
	owned, err := object.OwnTorahQuoteCapture(input)
	if err != nil {
		return nil, err
	}
	if ctx == nil || s == nil {
		return nil, ErrStructuralEditorStore
	}
	unlock := s.LockMigration()
	defer unlock()
	if err = s.structuralActivationStoreOwner(ctx); err != nil {
		return nil, err
	}
	native, err := s.Get(ctx, owned.ObjectID)
	if err != nil {
		return nil, err
	}
	if native == nil || native.Id() != owned.ObjectID {
		return nil, ErrStructuralEditorStore
	}
	compound, err := native.CaptureTorahQuoteInsertion(ctx, owned, object.DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	if err != nil {
		return nil, err
	}
	// A partial/unknown native view is refused before opening the existing
	// private journal. The final binding is still the original Store identity.
	journal, err := s.structuralActivationStoreJournal(ctx)
	if err != nil {
		return nil, err
	}
	identity := journal.Identity()
	binding := migrationintent.StructuralEditorGroupBinding{StoreID: identity.StoreID, AccountID: identity.AccountID,
		SpaceID: identity.SpaceID, ObjectID: owned.ObjectID, OperationID: owned.OperationID}
	if err = journal.CheckStructuralEditorGroupBinding(binding); err != nil {
		return nil, err
	}
	if _, err = object.OwnTorahQuoteGroupRequest(binding, compound, object.DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits()); err != nil {
		return nil, err
	}
	if err = s.structuralActivationStoreOwner(ctx); err != nil {
		return nil, err
	}
	return &TorahQuotePreparationSource{Binding: binding, Compound: compound, CurrentStoreWriterCheckedAtCapture: true}, nil
}

// One new closed payload uses the ORIGINAL migration lock, first-operation
// journal key, native Object, exact immutable request and signed append worker.
// Its result is a small record observation; current read is separate and cannot
// erase this receipt if replay, cancellation or a later permission check fails.
func (s *Store) withTorahQuote(ctx context.Context, binding migrationintent.StructuralEditorGroupBinding,
	compound structural.TorahQuoteGroup, action func(*object.Object, *migrationintent.Store, object.StructuralEditorGroupRequest) (*object.StructuralEditorGroupReceipt, error)) (*object.StructuralEditorGroupReceipt, error) {
	if ctx == nil || s == nil || action == nil {
		return nil, ErrStructuralEditorStore
	}
	owned, err := object.OwnTorahQuoteGroupRequest(binding, compound, object.DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	if err != nil {
		return nil, err
	}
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
		inputSHA, sourceSHA, finalID, proof := value.TorahQuoteRecordEvidence()
		if value.Contract != structural.TorahQuoteDataVersion || value.Grammar != structural.TorahQuoteDataVersion ||
			value.Binding != binding || value.EpochCID != owned.EpochCID || value.SeedActivationCID != owned.SeedActivationCID ||
			value.SeedSHA256 != owned.ExpectedSeedSHA256 || value.ExpectedProjectionSHA256 != owned.ExpectedProjectionSHA256 ||
			value.ProjectionQualified || value.CurrentWriterLeaseGranted || value.GlobalConflictAcceptanceFinal || !proof ||
			!migrationintent.ValidID(inputSHA) || !migrationintent.ValidID(sourceSHA) || finalID == "" ||
			len(value.NativeRecordIDs) != 2 || value.NativeRecordIDs[1] != finalID {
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

func (s *Store) PrepareTorahQuoteInsertion(ctx context.Context, binding migrationintent.StructuralEditorGroupBinding, compound structural.TorahQuoteGroup) (*object.StructuralEditorGroupReceipt, error) {
	return s.withTorahQuote(ctx, binding, compound, func(native *object.Object, journal *migrationintent.Store, input object.StructuralEditorGroupRequest) (*object.StructuralEditorGroupReceipt, error) {
		return native.PrepareStructuralEditorGroup(ctx, journal, input)
	})
}
func (s *Store) CommitTorahQuoteInsertion(ctx context.Context, binding migrationintent.StructuralEditorGroupBinding, compound structural.TorahQuoteGroup) (*object.StructuralEditorGroupReceipt, error) {
	return s.withTorahQuote(ctx, binding, compound, func(native *object.Object, journal *migrationintent.Store, input object.StructuralEditorGroupRequest) (*object.StructuralEditorGroupReceipt, error) {
		return native.CommitStructuralEditorGroup(ctx, journal, input)
	})
}
func (s *Store) TorahQuoteInsertionStatus(ctx context.Context, binding migrationintent.StructuralEditorGroupBinding, compound structural.TorahQuoteGroup) (*object.StructuralEditorGroupReceipt, error) {
	return s.withTorahQuote(ctx, binding, compound, func(native *object.Object, journal *migrationintent.Store, input object.StructuralEditorGroupRequest) (*object.StructuralEditorGroupReceipt, error) {
		return native.StructuralEditorGroupStatus(ctx, journal, input)
	})
}
