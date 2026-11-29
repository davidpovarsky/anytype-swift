package spaceobjects

import (
	"context"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

const StructuralEditorInversePreparationContract = "pinkha-structural-editor-inverse-preparation-v2"

type StructuralEditorInversePreparationSource struct {
	Contract                           string
	Binding                            migrationintent.StructuralEditorGroupBinding
	Source                             *object.StructuralEditorInverseSource
	CurrentStoreWriterCheckedAtCapture bool
	CurrentWriterLeaseGranted          bool
}

func structuralEditorInverseIdentity(objectID, epochCID, targetChangeID string, kind structural.Kind) bool {
	return structuralActivationStoreID(objectID) && structuralActivationStoreID(epochCID) &&
		structuralActivationStoreID(targetChangeID) && (kind == structural.Undo || kind == structural.Redo)
}

func structuralEditorInverseMatches(value *object.StructuralEditorInverseSource,
	spaceID, objectID, epochCID, targetChangeID string, kind structural.Kind) bool {
	return value != nil && value.Contract == object.StructuralEditorInverseSourceContract &&
		structuralEditorReadMatches(value.Read, spaceID, objectID, epochCID) &&
		value.TargetChangeID == targetChangeID && value.Kind == kind &&
		value.Group.Epoch == epochCID && value.Group.InverseOf == targetChangeID && value.Group.Kind == kind &&
		value.RetainedAppliedReceiptVerified && !value.CandidateSemanticsCheckedAtCapture &&
		!value.CurrentWriterLeaseGranted
}

// This route deliberately shares only the existing read owner/Get/native
// deletion fence. It does not require a local signer, private journal or the
// account which originally authored the operation being inspected.
func (s *Store) ReadStructuralEditorInverseSource(ctx context.Context,
	objectID, epochCID, targetChangeID string, kind structural.Kind) (
	*object.StructuralEditorInverseSource, error) {
	if !structuralEditorInverseIdentity(objectID, epochCID, targetChangeID, kind) {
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
	value, err := native.CaptureStructuralEditorInverseSource(ctx, epochCID, targetChangeID, kind,
		object.DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	if err != nil {
		return nil, err
	}
	if !structuralEditorInverseMatches(value, s.spaceId, objectID, epochCID, targetChangeID, kind) {
		return nil, ErrStructuralEditorStore
	}
	if err = s.structuralEditorReadOwner(ctx); err != nil {
		return nil, err
	}
	return value, nil
}

// Writer-side capture adds the actual current private journal generation and
// the caller's stable operation ID, but reserves and appends nothing. Reusing
// this ID with another intent must still fail the original journal collision
// check. The GROUP producer independently rechecks all current authority and
// exact receipt guards; capture is never a continuing writer lease.
func (s *Store) CaptureStructuralEditorInversePreparationSource(ctx context.Context,
	objectID, epochCID, targetChangeID, operationID string, kind structural.Kind) (
	*StructuralEditorInversePreparationSource, error) {
	if ctx == nil || s == nil ||
		!structuralEditorInverseIdentity(objectID, epochCID, targetChangeID, kind) ||
		!migrationintent.ValidID(operationID) {
		return nil, ErrStructuralEditorStore
	}
	unlock := s.LockMigration()
	defer unlock()
	journal, err := s.structuralActivationStoreJournal(ctx)
	if err != nil {
		return nil, err
	}
	identity := journal.Identity()
	binding := migrationintent.StructuralEditorGroupBinding{
		StoreID: identity.StoreID, AccountID: identity.AccountID, SpaceID: identity.SpaceID,
		ObjectID: objectID, OperationID: operationID,
	}
	if err = journal.CheckStructuralEditorGroupBinding(binding); err != nil {
		return nil, err
	}
	value, err := s.ReadStructuralEditorInverseSource(ctx, objectID, epochCID, targetChangeID, kind)
	if err != nil {
		return nil, err
	}
	if err = s.structuralActivationStoreOwner(ctx); err != nil {
		return nil, err
	}
	return &StructuralEditorInversePreparationSource{
		Contract: StructuralEditorInversePreparationContract, Binding: binding, Source: value,
		CurrentStoreWriterCheckedAtCapture: true, CurrentWriterLeaseGranted: false,
	}, nil
}
