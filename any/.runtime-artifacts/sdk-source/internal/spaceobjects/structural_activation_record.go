package spaceobjects

import (
	"context"
	"errors"
	"strings"
	"unicode/utf8"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/object"
)

// These SDK-internal Store methods connect the real loaded Store to the
// signed Object record boundary. They do not register a Space/HTTP capability,
// a new replay handler or a current structural projection. A stored activation
// record remains "stored-awaiting-projection" until those separate gates pass.
const StructuralActivationSourceContract = "pinkha-structural-store-source-v1"

var ErrStructuralActivationStore = errors.New("spaceobjects: structural activation requires the actual loaded native Store")

// StructuralActivationSource contains bounded observation data. It exports no
// journal, Object, key, raw envelope or authorization token. The binding's
// StoreID comes from the same native journal used by prepare/commit/status.
// This capture is not a lease: prepare and commit recapture and compare the
// complete signed seed and frontier under the Object's existing tree lock.
type StructuralActivationSource struct {
	Contract string
	Binding migrationintent.StructuralActivationBinding
	SeedSHA256 string
	NativeParents []string
	CurrentWriterCheckedAtCapture bool
	ProjectionQualified bool
}

func structuralActivationStoreID(id string) bool {
	return id != "" && len(id) <= 1024 && utf8.ValidString(id) &&
		!strings.ContainsRune(id, 0)
}

// The migration mutex is held by the caller. There is no injected owner,
// author, journal or object-loader callback. Store.Close/eviction still uses
// the original cache/Object lifetime; Object refuses a closed or deleted tree.
func (s *Store) structuralActivationStoreOwner(ctx context.Context) error {
	if ctx == nil || s == nil || s.app == nil || s.cache == nil || s.db == nil ||
		s.signKey == nil || !structuralActivationStoreID(s.spaceId) {
		return ErrStructuralActivationStore
	}
	if err := ctx.Err(); err != nil { return err }
	return s.CheckMigrationWriter(ctx)
}

// The journal is a Store-owned collection alias; the original migration Store
// API has no caller-owned Close/lease. Its identity and account/Space must all
// match before any native object operation can run.
func (s *Store) structuralActivationStoreJournal(ctx context.Context) (*migrationintent.Store, error) {
	if err := s.structuralActivationStoreOwner(ctx); err != nil { return nil, err }
	journal, err := s.MigrationJournal(ctx)
	if err != nil { return nil, err }
	if journal == nil { return nil, ErrStructuralActivationStore }
	identity := journal.Identity()
	if !migrationintent.ValidID(identity.StoreID) ||
		identity.AccountID != s.signKey.GetPublic().Account() ||
		identity.SpaceID != s.spaceId {
		return nil, ErrStructuralActivationStore
	}
	return journal, nil
}

func (s *Store) CaptureStructuralActivationSource(ctx context.Context, objectID, operationID string,
	historyLimits object.StructuralHistoryLimits, seedLimits crdt.StructuralSeedLimits) (
	*StructuralActivationSource, error) {
	if ctx == nil || s == nil || !structuralActivationStoreID(objectID) ||
		!migrationintent.ValidID(operationID) || !seedLimits.Valid() {
		return nil, ErrStructuralActivationStore
	}
	unlock := s.LockMigration()
	defer unlock()
	if err := s.structuralActivationStoreOwner(ctx); err != nil { return nil, err }
	native, err := s.Get(ctx, objectID)
	if err != nil { return nil, err }
	if native == nil || native.Id() != objectID { return nil, ErrStructuralActivationStore }
	seed, err := native.CaptureStructuralLegacyState(ctx, historyLimits, seedLimits)
	if err != nil { return nil, err }
	if seed.Contract != object.StructuralLegacySeedContract ||
		seed.Scope.SpaceID != s.spaceId || seed.Scope.ObjectID != objectID ||
		seed.Scope.Dataset != "editor_blocks" || !migrationintent.ValidID(seed.StableSeedSHA256) ||
		seed.ActivationVerified || seed.CurrentWriterChecked {
		return nil, ErrStructuralActivationStore
	}
	journal, err := s.structuralActivationStoreJournal(ctx)
	if err != nil { return nil, err }
	identity := journal.Identity()
	binding := migrationintent.StructuralActivationBinding{
		StoreID: identity.StoreID, AccountID: identity.AccountID, SpaceID: identity.SpaceID,
		ObjectID: objectID, OperationID: operationID,
	}
	if err := journal.CheckStructuralActivationBinding(binding); err != nil { return nil, err }
	// This is only a capture-time writer observation. The native record methods
	// repeat their own exact account/Space/object/ACL/head checks after their
	// last I/O, and never accept this source DTO as authorization.
	if err := s.structuralActivationStoreOwner(ctx); err != nil { return nil, err }
	return &StructuralActivationSource{
		Contract: StructuralActivationSourceContract, Binding: binding,
		SeedSHA256: seed.StableSeedSHA256,
		NativeParents: append([]string(nil), seed.NativeFrontier...),
		CurrentWriterCheckedAtCapture: true, ProjectionQualified: false,
	}, nil
}

// This callback is private and has only the three fixed call sites below.
// A caller cannot replace native authority, native selection or journal input.
func (s *Store) withStructuralActivationRecord(ctx context.Context,
	binding migrationintent.StructuralActivationBinding,
	action func(*object.Object, *migrationintent.Store) (*object.StructuralActivationRecordReceipt, error)) (
	*object.StructuralActivationRecordReceipt, error) {
	if ctx == nil || s == nil || action == nil ||
		!migrationintent.ValidID(binding.StoreID) || !migrationintent.ValidID(binding.OperationID) ||
		!structuralActivationStoreID(binding.AccountID) || !structuralActivationStoreID(binding.SpaceID) ||
		!structuralActivationStoreID(binding.ObjectID) {
		return nil, ErrStructuralActivationStore
	}
	unlock := s.LockMigration()
	defer unlock()
	journal, err := s.structuralActivationStoreJournal(ctx)
	if err != nil { return nil, err }
	if err := journal.CheckStructuralActivationBinding(binding); err != nil { return nil, err }
	native, err := s.Get(ctx, binding.ObjectID)
	if err != nil { return nil, err }
	if native == nil || native.Id() != binding.ObjectID { return nil, ErrStructuralActivationStore }
	receipt, err := action(native, journal)
	// Preserve an Object's typed uncertain-effect receipt and original error.
	// No wrapper retry, inferred rollback or "current projection" promotion.
	if err != nil { return receipt, err }
	if receipt == nil || receipt.Contract != object.StructuralActivationRecordContract ||
		receipt.Binding != binding || receipt.ProjectionQualified {
		return receipt, ErrStructuralActivationStore
	}
	// The Object has already repeated its native tree/current-writer fence.
	// Recheck the Store's live gates as the last fallible operation here.
	// If this fails after a stored record, retain that observation with error.
	if err := s.structuralActivationStoreOwner(ctx); err != nil { return receipt, err }
	return receipt, nil
}

func (s *Store) PrepareStructuralActivationRecord(ctx context.Context,
	request object.StructuralActivationRecordRequest) (*object.StructuralActivationRecordReceipt, error) {
	return s.withStructuralActivationRecord(ctx, request.Binding,
		func(native *object.Object, journal *migrationintent.Store) (*object.StructuralActivationRecordReceipt, error) {
			return native.PrepareStructuralActivationRecord(ctx, journal, request)
		})
}

func (s *Store) CommitStructuralActivationRecord(ctx context.Context,
	request object.StructuralActivationRecordRequest) (*object.StructuralActivationRecordReceipt, error) {
	return s.withStructuralActivationRecord(ctx, request.Binding,
		func(native *object.Object, journal *migrationintent.Store) (*object.StructuralActivationRecordReceipt, error) {
			return native.CommitStructuralActivationRecord(ctx, journal, request)
		})
}

func (s *Store) StructuralActivationRecordStatus(ctx context.Context,
	binding migrationintent.StructuralActivationBinding) (*object.StructuralActivationRecordReceipt, error) {
	return s.withStructuralActivationRecord(ctx, binding,
		func(native *object.Object, journal *migrationintent.Store) (*object.StructuralActivationRecordReceipt, error) {
			return native.StructuralActivationRecordStatus(ctx, journal, binding)
		})
}
