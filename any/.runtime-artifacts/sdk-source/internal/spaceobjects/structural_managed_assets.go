package spaceobjects

import (
	"bytes"
	"context"
	"errors"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync-sdk/space"
)

type StructuralManagedAssetPreparationSource struct {
	Binding migrationintent.StructuralEditorGroupBinding
	Source  *object.StructuralManagedAssetSource
}
type StructuralManagedAssetReferencePreparationSource struct {
	Binding migrationintent.StructuralEditorGroupBinding
	Source  *object.StructuralManagedAssetReferenceSource
}

func (s *Store) structuralManagedAssetCaptureBinding(ctx context.Context, objectID, operationID string) (migrationintent.StructuralEditorGroupBinding, error) {
	journal, err := s.structuralActivationStoreJournal(ctx)
	if err != nil {
		return migrationintent.StructuralEditorGroupBinding{}, err
	}
	id := journal.Identity()
	binding := migrationintent.StructuralEditorGroupBinding{StoreID: id.StoreID, AccountID: id.AccountID, SpaceID: id.SpaceID, ObjectID: objectID, OperationID: operationID}
	if err = journal.CheckStructuralEditorGroupBinding(binding); err != nil {
		return binding, err
	}
	return binding, s.structuralActivationStoreOwner(ctx)
}
func (s *Store) CaptureStructuralManagedAsset(ctx context.Context, in space.StructuralManagedAssetAppendCapture) (*StructuralManagedAssetPreparationSource, error) {
	owned, err := object.OwnStructuralManagedAssetCapture(in)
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
	source, err := native.CaptureStructuralManagedAssetSource(ctx, owned)
	if err != nil {
		return nil, err
	}
	if source == nil || source.Window == nil || !source.Window.CompleteOperationClosureVerified || !structuralEditorReadMatchesGrammar(source.Window.Editor, s.spaceId, owned.ObjectID, owned.EpochCID, structural.TorahQuoteDataVersion) {
		return nil, ErrStructuralEditorStore
	}
	binding, err := s.structuralManagedAssetCaptureBinding(ctx, owned.ObjectID, owned.OperationID)
	if err != nil {
		return nil, err
	}
	return &StructuralManagedAssetPreparationSource{binding, source}, nil
}
func (s *Store) CaptureStructuralManagedAssetReference(ctx context.Context, in space.StructuralManagedAssetReferenceCapture) (*StructuralManagedAssetReferencePreparationSource, error) {
	if ctx == nil || s == nil || in.Contract != space.StructuralManagedAssetReferenceContract || !structuralActivationStoreID(in.ObjectID) || !structuralActivationStoreID(in.EpochCID) || !migrationintent.ValidID(in.OperationID) || !migrationintent.ValidID(in.ExpectedProjectionSHA256) || len(in.ExpectedNativeParents) == 0 || len(in.ExpectedNativeParents) > 32 {
		return nil, ErrStructuralEditorStore
	}
	op, _, err := object.OwnStructuralManagedAssetReferenceOperation(in.Operation)
	if err != nil {
		return nil, err
	}
	parents := append([]string(nil), in.ExpectedNativeParents...)
	unlock := s.LockMigration()
	defer unlock()
	if err = s.structuralActivationStoreOwner(ctx); err != nil {
		return nil, err
	}
	native, err := s.Get(ctx, in.ObjectID)
	if err != nil {
		return nil, err
	}
	if native == nil || native.Id() != in.ObjectID {
		return nil, ErrStructuralEditorStore
	}
	source, err := native.CaptureStructuralManagedAssetReferenceSource(ctx, in.EpochCID, in.ExpectedProjectionSHA256, parents, op)
	if err != nil {
		return nil, err
	}
	if source == nil || source.Window == nil || !source.Window.CompleteOperationClosureVerified || !structuralEditorReadMatchesGrammar(source.Window.Editor, s.spaceId, in.ObjectID, in.EpochCID, structural.TorahQuoteDataVersion) {
		return nil, ErrStructuralEditorStore
	}
	binding, err := s.structuralManagedAssetCaptureBinding(ctx, in.ObjectID, in.OperationID)
	if err != nil {
		return nil, err
	}
	return &StructuralManagedAssetReferencePreparationSource{binding, source}, nil
}

// Closed admission to the ORIGINAL Store lock, journal and signed append worker.
// Status/commit recover the original payload before any current CAS reconstruction.
func (s *Store) withStructuralManagedAsset(ctx context.Context, in space.StructuralManagedAssetAppendInput, data []byte, phase string) (*object.StructuralEditorGroupReceipt, error) {
	owned, intent, err := object.OwnStructuralManagedAssetInput(in)
	if err != nil {
		return nil, err
	}
	if ctx == nil || s == nil || (phase != "prepare" && phase != "commit" && phase != "status") {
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
	var payload []byte
	if phase == "prepare" {
		payload, err = object.StructuralManagedAssetPayload(owned, data)
	} else {
		var entry *migrationintent.PreparedStructuralEditorGroup
		entry, err = journal.LoadStructuralManagedAsset(ctx, false, binding)
		if err == nil {
			if entry == nil {
				return nil, migrationintent.ErrStructuralEditorGroupJournal
			}
			if !bytes.Equal(entry.Intent, intent) {
				return nil, migrationintent.ErrStructuralEditorGroupCollision
			}
			payload = entry.Payload
		}
	}
	if err != nil {
		return nil, err
	}
	request, err := object.OwnStructuralManagedAssetGroupRequest(owned, payload)
	if err != nil {
		return nil, err
	}
	native, err := s.Get(ctx, binding.ObjectID)
	if err != nil {
		return nil, err
	}
	if native == nil || native.Id() != binding.ObjectID {
		return nil, ErrStructuralEditorStore
	}
	var value *object.StructuralEditorGroupReceipt
	switch phase {
	case "prepare":
		value, err = native.PrepareStructuralEditorGroup(ctx, journal, request)
	case "commit":
		value, err = native.CommitStructuralEditorGroup(ctx, journal, request)
	case "status":
		value, err = native.StructuralEditorGroupStatus(ctx, journal, request)
	}
	return s.structuralManagedAssetReceipt(ctx, value, request, false, err)
}
func (s *Store) structuralManagedAssetReceipt(ctx context.Context, value *object.StructuralEditorGroupReceipt, request object.StructuralEditorGroupRequest, reference bool, callError error) (*object.StructuralEditorGroupReceipt, error) {
	if value != nil {
		admitted := value.ManagedAssetReferenceRecordEvidence()
		if !reference {
			_, err := object.StructuralManagedAssetResult(value)
			admitted = err == nil
		}
		if !admitted || value.Binding != request.Binding || value.EpochCID != request.EpochCID || value.SeedActivationCID != request.SeedActivationCID || value.SeedSHA256 != request.ExpectedSeedSHA256 || value.ExpectedProjectionSHA256 != request.ExpectedProjectionSHA256 || value.ProjectionQualified || value.CurrentWriterLeaseGranted || value.GlobalConflictAcceptanceFinal {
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
	if err := s.structuralActivationStoreOwner(ctx); err != nil {
		return value, err
	}
	return value, nil
}
func (s *Store) PrepareStructuralManagedAsset(ctx context.Context, in space.StructuralManagedAssetAppendInput, data []byte) (*object.StructuralEditorGroupReceipt, error) {
	return s.withStructuralManagedAsset(ctx, in, data, "prepare")
}
func (s *Store) CommitStructuralManagedAsset(ctx context.Context, in space.StructuralManagedAssetAppendInput) (*object.StructuralEditorGroupReceipt, error) {
	return s.withStructuralManagedAsset(ctx, in, nil, "commit")
}
func (s *Store) StructuralManagedAssetStatus(ctx context.Context, in space.StructuralManagedAssetAppendInput) (*object.StructuralEditorGroupReceipt, error) {
	return s.withStructuralManagedAsset(ctx, in, nil, "status")
}
func (s *Store) withStructuralManagedAssetReference(ctx context.Context, request object.StructuralEditorGroupRequest, op structural.ManagedAssetReferenceOperation, phase string) (*object.StructuralEditorGroupReceipt, error) {
	if ctx == nil || s == nil || !structuralEditorStoreBudgets(request.HistoryLimits, request.SeedLimits, request.Limits) || (phase != "prepare" && phase != "commit" && phase != "status") {
		return nil, ErrStructuralEditorStore
	}
	owned, err := object.OwnStructuralManagedAssetReferenceRequest(request, op)
	if err != nil {
		return nil, err
	}
	unlock := s.LockMigration()
	defer unlock()
	journal, err := s.structuralActivationStoreJournal(ctx)
	if err != nil {
		return nil, err
	}
	if err = journal.CheckStructuralEditorGroupBinding(owned.Binding); err != nil {
		return nil, err
	}
	native, err := s.Get(ctx, owned.Binding.ObjectID)
	if err != nil {
		return nil, err
	}
	if native == nil || native.Id() != owned.Binding.ObjectID {
		return nil, ErrStructuralEditorStore
	}
	var value *object.StructuralEditorGroupReceipt
	switch phase {
	case "prepare":
		value, err = native.PrepareStructuralEditorGroup(ctx, journal, owned)
	case "commit":
		value, err = native.CommitStructuralEditorGroup(ctx, journal, owned)
	case "status":
		value, err = native.StructuralEditorGroupStatus(ctx, journal, owned)
	}
	return s.structuralManagedAssetReceipt(ctx, value, owned, true, err)
}
func (s *Store) PrepareStructuralManagedAssetReference(ctx context.Context, r object.StructuralEditorGroupRequest, op structural.ManagedAssetReferenceOperation) (*object.StructuralEditorGroupReceipt, error) {
	return s.withStructuralManagedAssetReference(ctx, r, op, "prepare")
}
func (s *Store) CommitStructuralManagedAssetReference(ctx context.Context, r object.StructuralEditorGroupRequest, op structural.ManagedAssetReferenceOperation) (*object.StructuralEditorGroupReceipt, error) {
	return s.withStructuralManagedAssetReference(ctx, r, op, "commit")
}
func (s *Store) StructuralManagedAssetReferenceStatus(ctx context.Context, r object.StructuralEditorGroupRequest, op structural.ManagedAssetReferenceOperation) (*object.StructuralEditorGroupReceipt, error) {
	return s.withStructuralManagedAssetReference(ctx, r, op, "status")
}
func (s *Store) ReadStructuralManagedAssetReferences(ctx context.Context, objectID, epoch string) (*object.StructuralManagedAssetReferenceRead, error) {
	if !structuralActivationStoreID(objectID) || !structuralActivationStoreID(epoch) {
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
	value, err := native.ReadStructuralManagedAssetReferences(ctx, epoch)
	if err != nil {
		return nil, err
	}
	if value == nil || value.Window == nil || !value.Window.CompleteOperationClosureVerified || !structuralEditorReadMatchesGrammar(value.Window.Editor, s.spaceId, objectID, epoch, structural.TorahQuoteDataVersion) {
		return nil, ErrStructuralEditorStore
	}
	if err = s.structuralEditorReadOwner(ctx); err != nil {
		return nil, err
	}
	return value, nil
}
