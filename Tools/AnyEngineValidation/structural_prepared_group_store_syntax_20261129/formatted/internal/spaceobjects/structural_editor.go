package spaceobjects

import (
	"context"
	"errors"
	"sort"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

const StructuralEditorStoreSourceContract = "pinkha-structural-editor-store-source-v2"

var ErrStructuralEditorStore = errors.New("spaceobjects: actual structural editor Store boundary refused")

// This is comparison data from the actual loaded Store and signed current
// Object projection. It exposes no journal, Object, key or raw native envelope.
// CurrentStoreWriterCheckedAtCapture is a momentary Store check, not an Object
// writer lease. The native producer independently checks its full authority.
type StructuralEditorPreparationSource struct {
	Contract                           string
	Binding                            migrationintent.StructuralEditorGroupBinding
	Source                             *object.StructuralEditorGroupSource
	CurrentStoreWriterCheckedAtCapture bool
	CurrentWriterLeaseGranted          bool
}

// Read admission deliberately does not use CheckMigrationWriter,
// structuralActivationStoreOwner, MigrationJournal or a local signing key.
// Get uses the existing cache/loadObject/ColdRestore path; the Object then
// verifies its live tree/deletion fence and complete historical authority.
func (s *Store) structuralEditorReadOwner(ctx context.Context) error {
	if ctx == nil || s == nil || s.app == nil || s.cache == nil || s.db == nil ||
		!structuralActivationStoreID(s.spaceId) {
		return ErrStructuralEditorStore
	}
	return ctx.Err()
}

func structuralEditorReadMatches(value *object.StructuralEditorProjectionRead,
	spaceID, objectID, epochCID string) bool {
	return value != nil && value.Contract == object.StructuralEditorProjectionReadContract &&
		value.Grammar == structural.EditorLifecycleDataVersion &&
		value.Scope.SpaceID == spaceID && value.Scope.ObjectID == objectID &&
		value.Scope.Dataset == "editor_blocks" && value.EpochCID == epochCID &&
		structuralActivationStoreID(value.SeedActivationCID) &&
		migrationintent.ValidID(value.SeedSHA256) &&
		migrationintent.ValidID(value.HistorySHA256) &&
		migrationintent.ValidID(value.ProjectionSHA256) &&
		len(value.NativeFrontier) > 0 &&
		len(value.NativeFrontier) <= object.DefaultStructuralHistoryLimits().Parents &&
		value.CurrentSignedFrontierVerified && value.WholeGroupSemanticsVerified &&
		value.AtomicallyPublished && value.Provisional && !value.CurrentWriterLeaseGranted
}

func structuralEditorOwnedRowIDs(rowIDs []string) ([]string, error) {
	limits := structural.DefaultLimits()
	if len(rowIDs) == 0 {
		return nil, ErrStructuralEditorStore
	}
	if len(rowIDs) > limits.Records {
		return nil, structural.ErrLimit
	}
	size := 0
	for _, id := range rowIDs {
		if !structuralActivationStoreID(id) {
			return nil, ErrStructuralEditorStore
		}
		if len(id) > limits.TotalBytes-size {
			return nil, structural.ErrLimit
		}
		size += len(id)
	}
	owned := append([]string(nil), rowIDs...)
	sort.Strings(owned)
	for i := 1; i < len(owned); i++ {
		if owned[i] == owned[i-1] {
			return nil, ErrStructuralEditorStore
		}
	}
	return owned, nil
}

func structuralEditorSourceMatches(value *object.StructuralEditorGroupSource,
	spaceID, objectID, epochCID string, rowIDs []string) bool {
	if value == nil || value.Contract != object.StructuralEditorGroupSourceContract ||
		!structuralEditorReadMatches(value.Read, spaceID, objectID, epochCID) ||
		len(value.Guards) != len(rowIDs) || value.GuardLogicalBytes < 0 ||
		value.GuardLogicalBytes > structural.DefaultLimits().TotalBytes {
		return false
	}
	for i, id := range rowIDs {
		if value.Guards[i].ID != id || !value.Guards[i].Whole {
			return false
		}
	}
	return true
}

func (s *Store) ReadStructuralEditorProjection(ctx context.Context, objectID, epochCID string) (
	*object.StructuralEditorProjectionRead, error) {
	if !structuralActivationStoreID(objectID) || !structuralActivationStoreID(epochCID) {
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
	value, err := native.ReadStructuralEditorProjection(ctx, epochCID,
		object.DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	if err != nil {
		return nil, err
	}
	if !structuralEditorReadMatches(value, s.spaceId, objectID, epochCID) {
		return nil, ErrStructuralEditorStore
	}
	if err = s.structuralEditorReadOwner(ctx); err != nil {
		return nil, err
	}
	return value, nil
}

func (s *Store) ReadStructuralEditorGroupSource(ctx context.Context, objectID, epochCID string,
	rowIDs []string) (*object.StructuralEditorGroupSource, error) {
	if !structuralActivationStoreID(objectID) || !structuralActivationStoreID(epochCID) {
		return nil, ErrStructuralEditorStore
	}
	owned, err := structuralEditorOwnedRowIDs(rowIDs)
	if err != nil {
		return nil, err
	}
	if err = s.structuralEditorReadOwner(ctx); err != nil {
		return nil, err
	}
	native, err := s.Get(ctx, objectID)
	if err != nil {
		return nil, err
	}
	if native == nil || native.Id() != objectID {
		return nil, ErrStructuralEditorStore
	}
	value, err := native.CaptureStructuralEditorGroupSource(ctx, epochCID, owned,
		object.DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	if err != nil {
		return nil, err
	}
	if !structuralEditorSourceMatches(value, s.spaceId, objectID, epochCID, owned) {
		return nil, ErrStructuralEditorStore
	}
	if err = s.structuralEditorReadOwner(ctx); err != nil {
		return nil, err
	}
	return value, nil
}

// This writer-side capture adds the actual private journal generation and a
// stable operation ID. Read-only projection/guard capture above stays usable
// independently and never opens this journal.
func (s *Store) CaptureStructuralEditorPreparationSource(ctx context.Context, objectID,
	epochCID, operationID string, rowIDs []string) (*StructuralEditorPreparationSource, error) {
	if ctx == nil || s == nil || !structuralActivationStoreID(objectID) ||
		!structuralActivationStoreID(epochCID) || !migrationintent.ValidID(operationID) {
		return nil, ErrStructuralEditorStore
	}
	owned, err := structuralEditorOwnedRowIDs(rowIDs)
	if err != nil {
		return nil, err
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
	value, err := s.ReadStructuralEditorGroupSource(ctx, objectID, epochCID, owned)
	if err != nil {
		return nil, err
	}
	if err = s.structuralActivationStoreOwner(ctx); err != nil {
		return nil, err
	}
	return &StructuralEditorPreparationSource{
		Contract: StructuralEditorStoreSourceContract, Binding: binding, Source: value,
		CurrentStoreWriterCheckedAtCapture: true, CurrentWriterLeaseGranted: false,
	}, nil
}

// The Store-facing candidate API uses the fixed original default budgets.
// Lowered-budget component controls call Object directly. No wrapper silently
// raises or replaces a supplied budget and no caller can enlarge these caps.
func structuralEditorStoreBudgets(history object.StructuralHistoryLimits,
	seed crdt.StructuralSeedLimits, limits structural.Limits) bool {
	return history == object.DefaultStructuralHistoryLimits() &&
		seed == crdt.DefaultStructuralSeedLimits() && limits == structural.DefaultLimits()
}

func (s *Store) withStructuralEditorEpoch(ctx context.Context, request object.StructuralEditorEpochRequest,
	action func(*object.Object, *migrationintent.Store, object.StructuralEditorEpochRequest) (
		*object.StructuralEditorEpochReceipt, error)) (*object.StructuralEditorEpochReceipt, error) {
	binding := request.Binding
	if ctx == nil || s == nil || action == nil ||
		!migrationintent.ValidID(binding.StoreID) || !migrationintent.ValidID(binding.OperationID) ||
		!structuralActivationStoreID(binding.AccountID) || !structuralActivationStoreID(binding.SpaceID) ||
		!structuralActivationStoreID(binding.ObjectID) ||
		!structuralEditorStoreBudgets(request.HistoryLimits, request.SeedLimits, request.Limits) {
		return nil, ErrStructuralEditorStore
	}
	unlock := s.LockMigration()
	defer unlock()
	journal, err := s.structuralActivationStoreJournal(ctx)
	if err != nil {
		return nil, err
	}
	if err = journal.CheckStructuralActivationBinding(binding); err != nil {
		return nil, err
	}
	native, err := s.Get(ctx, binding.ObjectID)
	if err != nil {
		return nil, err
	}
	if native == nil || native.Id() != binding.ObjectID {
		return nil, ErrStructuralEditorStore
	}
	value, callError := action(native, journal, request)
	if value != nil {
		if value.Contract != object.StructuralEditorEpochContract ||
			value.Grammar != structural.EditorLifecycleDataVersion || value.Binding != binding ||
			value.SeedActivationCID != request.SeedActivationCID ||
			value.SeedSHA256 != request.ExpectedSeedSHA256 || value.ProjectionQualified {
			return nil, errors.Join(ErrStructuralEditorStore, callError)
		}
		switch value.State {
		case "prepared", "obsolete", "outcome-pending", "stored-awaiting-projection":
		default:
			return nil, errors.Join(ErrStructuralEditorStore, callError)
		}
	}
	// Keep the actual Object's uncertain-effect receipt and original error.
	// A wrapper never retries native append or converts it into rollback.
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

func (s *Store) PrepareStructuralEditorEpoch(ctx context.Context, request object.StructuralEditorEpochRequest) (
	*object.StructuralEditorEpochReceipt, error) {
	return s.withStructuralEditorEpoch(ctx, request,
		func(native *object.Object, journal *migrationintent.Store, owned object.StructuralEditorEpochRequest) (
			*object.StructuralEditorEpochReceipt, error) {
			return native.PrepareStructuralEditorEpoch(ctx, journal, owned)
		})
}

func (s *Store) CommitStructuralEditorEpoch(ctx context.Context, request object.StructuralEditorEpochRequest) (
	*object.StructuralEditorEpochReceipt, error) {
	return s.withStructuralEditorEpoch(ctx, request,
		func(native *object.Object, journal *migrationintent.Store, owned object.StructuralEditorEpochRequest) (
			*object.StructuralEditorEpochReceipt, error) {
			return native.CommitStructuralEditorEpoch(ctx, journal, owned)
		})
}

func (s *Store) StructuralEditorEpochStatus(ctx context.Context, request object.StructuralEditorEpochRequest) (
	*object.StructuralEditorEpochReceipt, error) {
	return s.withStructuralEditorEpoch(ctx, request,
		func(native *object.Object, journal *migrationintent.Store, owned object.StructuralEditorEpochRequest) (
			*object.StructuralEditorEpochReceipt, error) {
			return native.StructuralEditorEpochStatus(ctx, journal, owned)
		})
}

func (s *Store) withStructuralEditorGroup(ctx context.Context, request object.StructuralEditorGroupRequest,
	action func(*object.Object, *migrationintent.Store, object.StructuralEditorGroupRequest) (
		*object.StructuralEditorGroupReceipt, error)) (*object.StructuralEditorGroupReceipt, error) {
	if ctx == nil || s == nil || action == nil ||
		!structuralEditorStoreBudgets(request.HistoryLimits, request.SeedLimits, request.Limits) {
		return nil, ErrStructuralEditorStore
	}
	// No mutable caller slices survive the first journal/cache I/O. This
	// bounded copy is DATA only and the Object repeats native admission.
	owned, err := object.OwnStructuralEditorGroupRequest(request)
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
		if value.Contract != object.StructuralEditorGroupRecordContract ||
			value.Grammar != structural.EditorLifecycleDataVersion || value.Binding != binding ||
			value.EpochCID != owned.EpochCID || value.SeedActivationCID != owned.SeedActivationCID ||
			value.SeedSHA256 != owned.ExpectedSeedSHA256 ||
			value.ExpectedProjectionSHA256 != owned.ExpectedProjectionSHA256 ||
			value.ProjectionQualified || value.CurrentWriterLeaseGranted ||
			value.GlobalConflictAcceptanceFinal {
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
	// A failure here retains any native observation; it supplies no continuing
	// writer lease and never initiates another append.
	if err = s.structuralActivationStoreOwner(ctx); err != nil {
		return value, err
	}
	return value, nil
}

func (s *Store) PrepareStructuralEditorGroup(ctx context.Context, request object.StructuralEditorGroupRequest) (
	*object.StructuralEditorGroupReceipt, error) {
	return s.withStructuralEditorGroup(ctx, request,
		func(native *object.Object, journal *migrationintent.Store, owned object.StructuralEditorGroupRequest) (
			*object.StructuralEditorGroupReceipt, error) {
			return native.PrepareStructuralEditorGroup(ctx, journal, owned)
		})
}

func (s *Store) CommitStructuralEditorGroup(ctx context.Context, request object.StructuralEditorGroupRequest) (
	*object.StructuralEditorGroupReceipt, error) {
	return s.withStructuralEditorGroup(ctx, request,
		func(native *object.Object, journal *migrationintent.Store, owned object.StructuralEditorGroupRequest) (
			*object.StructuralEditorGroupReceipt, error) {
			return native.CommitStructuralEditorGroup(ctx, journal, owned)
		})
}

func (s *Store) StructuralEditorGroupStatus(ctx context.Context, request object.StructuralEditorGroupRequest) (
	*object.StructuralEditorGroupReceipt, error) {
	return s.withStructuralEditorGroup(ctx, request,
		func(native *object.Object, journal *migrationintent.Store, owned object.StructuralEditorGroupRequest) (
			*object.StructuralEditorGroupReceipt, error) {
			return native.StructuralEditorGroupStatus(ctx, journal, owned)
		})
}
