package spaceobjects

import (
	"bytes"
	"context"
	"errors"
	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/commonspace/object/tree/treestorage"
)

func (s *Store) ManagedSourceIdentity(key managedsource.Key) (managedsource.Identity, error) {
	if s.signKey == nil || s.app == nil {
		return managedsource.Identity{}, managedsource.ErrScope
	}
	return managedsource.NewIdentity(s.signKey.GetPublic().Account(), s.app.NetworkId(), s.spaceId, key)
}
func (s *Store) CheckManagedSourceIdentity(ctx context.Context, identity managedsource.Identity) error {
	actual, err := s.ManagedSourceIdentity(identity.Scope.Key)
	if err != nil || actual != identity {
		return managedsource.ErrScope
	}
	return s.CheckManagedCreationWriter(ctx)
}
func (s *Store) ManagedSourceJournal(ctx context.Context, identity managedsource.Identity, create bool) (*managedsource.Store, error) {
	if err := s.CheckManagedSourceIdentity(ctx, identity); err != nil {
		return nil, err
	}
	return managedsource.Open(ctx, s.db, identity.Scope.AccountID, identity.Scope.NetworkID, identity.Scope.SpaceID, create)
}
func (s *Store) ExistingManagedSource(ctx context.Context, identity managedsource.Identity) (*object.Object, bool, error) {
	if err := s.CheckManagedSourceIdentity(ctx, identity); err != nil {
		return nil, false, err
	}
	root, err := managedsource.NativeRoot(identity)
	if err != nil {
		return nil, false, err
	}
	entry, err := s.TreeEntry(ctx, root.Id)
	if err != nil {
		return nil, false, err
	}
	if entry.Deleted {
		return nil, false, managedsource.ErrConflict
	}
	if !entry.Present {
		return nil, false, nil
	}
	obj, err := s.Get(ctx, root.Id)
	return obj, err == nil, err
}
func (s *Store) EnsureManagedSource(ctx context.Context, identity managedsource.Identity) (*object.Object, error) {
	if err := s.CheckManagedSourceIdentity(ctx, identity); err != nil {
		return nil, err
	}
	root, err := managedsource.NativeRoot(identity)
	if err != nil {
		return nil, err
	}
	entry, err := s.TreeEntry(ctx, root.Id)
	if err != nil {
		return nil, err
	}
	if entry.Deleted {
		return nil, managedsource.ErrConflict
	}
	handle, err := s.app.GetSpace(ctx, s.spaceId)
	if err != nil {
		return nil, err
	}
	storage := handle.Inner().Storage()
	if !entry.Present {
		payload := treestorage.TreeStorageCreatePayload{RootRawChange: root, Changes: []*treechangeproto.RawTreeChangeWithId{root}, Heads: []string{root.Id}}
		_, _, err = commitguard.StoreCurrentSourceRoot(ctx, storage, handle.Inner().Acl(), s.signKey.GetPublic(), payload)
		if err != nil && !errors.Is(err, treestorage.ErrTreeExists) {
			return nil, err
		}
	}
	actualTree, err := storage.TreeStorage(ctx, root.Id)
	if err != nil {
		return nil, err
	}
	actual, err := actualTree.Root(ctx)
	if err != nil || actual.Id != root.Id || !bytes.Equal(actual.RawChange, root.RawChange) {
		return nil, managedsource.ErrCorrupt
	}
	return s.Get(ctx, root.Id)
}
