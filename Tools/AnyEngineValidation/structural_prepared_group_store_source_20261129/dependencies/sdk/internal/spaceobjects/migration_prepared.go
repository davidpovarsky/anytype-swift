package spaceobjects

import (
	"bytes"
	"context"
	"crypto/rand"
	"errors"
	"slices"
	"time"

	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/commonspace/object/tree/treestorage"
)

func (s *Store) LockMigration() func() { s.migrationMu.Lock(); return s.migrationMu.Unlock }

// Root creation has no carrier yet. Lock its declared Type/collection owners
// in the same native order used by object writes, retaining their heads across
// both root reservation and the actual root storage transaction.
func (s *Store) WithMigrationDefinitions(ctx context.Context, typeID string, collections, owners []string, expected map[string][]string, action func(map[string][]string) error) error {
	if typeID == "" || len(owners) > 2048 {
		return crdt.ErrValidation
	}
	objects := map[string]*object.Object{}
	for _, id := range owners {
		if id == "" {
			return crdt.ErrValidation
		}
		if s.staticOwnerKind(id) != "" || objects[id] != nil {
			continue
		}
		obj, err := s.Get(ctx, id)
		if err != nil {
			return err
		}
		objects[id] = obj
	}
	view, unlock, err := s.lockPreparedNativeObjects(ctx, objects, nil)
	if err != nil {
		return err
	}
	defer unlock()
	native := view.(lockedReadView)
	kind, err := native.definitionKind(typeID)
	if err != nil {
		return err
	}
	if kind != "type" {
		return crdt.ErrValidation
	}
	for _, id := range collections {
		kind, err := native.definitionKind(id)
		if err != nil {
			return err
		}
		if kind != "collection" {
			return crdt.ErrValidation
		}
	}
	for _, id := range owners {
		if _, err := native.definitionKind(id); err != nil {
			return err
		}
	}
	heads := native.PreparedHeads()
	if expected != nil {
		if len(expected) != len(heads) {
			return migrationintent.ErrObsolete
		}
		for id, old := range expected {
			current, ok := heads[id]
			left, right := slices.Clone(old), slices.Clone(current)
			slices.Sort(left)
			slices.Sort(right)
			if !ok || !slices.Equal(left, right) {
				return migrationintent.ErrObsolete
			}
		}
	}
	return action(heads)
}

func (s *Store) MigrationJournal(ctx context.Context) (*migrationintent.Store, error) {
	if err := s.CheckMigrationWriter(ctx); err != nil {
		return nil, err
	}
	return migrationintent.Open(ctx, s.db, s.signKey.GetPublic().Account(), s.spaceId)
}

func (s *Store) CheckMigrationWriter(ctx context.Context) error {
	if s.signKey == nil {
		return commitguard.ErrNativeCommitGuard
	}
	if err := s.CheckWrite(); err != nil {
		return err
	}
	handle, err := s.app.GetSpace(ctx, s.spaceId)
	if err != nil {
		return err
	}
	acl := handle.Inner().Acl()
	acl.RLock()
	defer acl.RUnlock()
	if err := ctx.Err(); err != nil {
		return err
	}
	if !acl.AclState().Permissions(s.signKey.GetPublic()).CanWrite() {
		return list.ErrInsufficientPermissions
	}
	return nil
}

func (s *Store) PrepareMigrationRoot(ctx context.Context, journal *migrationintent.Store, entry *migrationintent.Prepared) (*migrationintent.Prepared, error) {
	if err := s.CheckMigrationWriter(ctx); err != nil {
		return nil, err
	}
	if journal == nil || entry == nil || entry.Kind != "object" || entry.Stage != "root" {
		return nil, migrationintent.ErrScope
	}
	if old, err := journal.Load(ctx, entry.Binding.IntentID, "root"); err == nil {
		if old.Binding != entry.Binding || old.Fingerprint != entry.Fingerprint {
			return nil, migrationintent.ErrCollision
		}
		return old, nil
	} else if !errors.Is(err, migrationintent.ErrNotFound) {
		return nil, err
	}
	handle, err := s.app.GetSpace(ctx, s.spaceId)
	if err != nil {
		return nil, err
	}
	seed := make([]byte, 32)
	if _, err := rand.Read(seed); err != nil {
		return nil, err
	}
	payload, err := handle.Inner().TreeBuilder().CreateTree(ctx, objecttree.ObjectTreeCreatePayload{PrivKey: s.signKey, ChangeType: "object", SpaceId: s.spaceId, IsEncrypted: true, Seed: seed, Timestamp: time.Now().Unix()})
	if err != nil {
		return nil, err
	}
	copy := *entry
	copy.ObjectID, copy.ChangeID, copy.Raw = payload.RootRawChange.Id, payload.RootRawChange.Id, bytes.Clone(payload.RootRawChange.RawChange)
	// No tree registration or append has happened. Reserve includes a required
	// native database checkpoint and must succeed before CommitMigrationRoot.
	return journal.Reserve(ctx, &copy)
}

// MigrationRootState looks up the known immutable ID, never a name or a host
// acknowledgement. A purged/deleted tree always halts; it is not re-created.
func (s *Store) MigrationRootState(ctx context.Context, entry *migrationintent.Prepared) (string, error) {
	if err := s.CheckMigrationWriter(ctx); err != nil {
		return "", err
	}
	head, err := s.TreeEntry(ctx, entry.ObjectID)
	if err != nil {
		return "", err
	}
	if head.Deleted {
		return "deleted", nil
	}
	handle, err := s.app.GetSpace(ctx, s.spaceId)
	if err != nil {
		return "", err
	}
	if !head.Present {
		err := commitguard.CheckPreparedRoot(ctx, handle.Inner().Storage(), handle.Inner().Acl(), s.signKey.GetPublic(), &treechangeproto.RawTreeChangeWithId{Id: entry.ChangeID, RawChange: entry.Raw})
		if errors.Is(err, commitguard.ErrNativeACLChanged) {
			return "obsolete", nil
		}
		if err != nil {
			return "", err
		}
		return "prepared", nil
	}
	storage, err := handle.Inner().Storage().TreeStorage(ctx, entry.ObjectID)
	if err != nil {
		return "", err
	}
	root, err := storage.Root(ctx)
	if err != nil {
		return "", err
	}
	if root.Id != entry.ObjectID || !bytes.Equal(root.RawChange, entry.Raw) {
		return "", migrationintent.ErrCollision
	}
	return "committed", nil
}

func (s *Store) CommitMigrationRoot(ctx context.Context, entry *migrationintent.Prepared) error {
	state, err := s.MigrationRootState(ctx, entry)
	if err != nil {
		return err
	}
	if state == "deleted" || state == "obsolete" {
		return migrationintent.ErrObsolete
	}
	if state == "committed" {
		return nil
	}
	handle, err := s.app.GetSpace(ctx, s.spaceId)
	if err != nil {
		return err
	}
	raw := &treechangeproto.RawTreeChangeWithId{Id: entry.ChangeID, RawChange: bytes.Clone(entry.Raw)}
	_, _, err = commitguard.StoreCurrentRoot(ctx, handle.Inner().Storage(), handle.Inner().Acl(), s.signKey.GetPublic(), treestorage.TreeStorageCreatePayload{RootRawChange: raw, Changes: []*treechangeproto.RawTreeChangeWithId{raw}, Heads: []string{raw.Id}})
	if errors.Is(err, treestorage.ErrTreeExists) {
		state, readErr := s.MigrationRootState(ctx, entry)
		if readErr == nil && state == "committed" {
			return nil
		}
	}
	return err
}
