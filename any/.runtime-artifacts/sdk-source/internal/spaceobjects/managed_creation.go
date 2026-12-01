package spaceobjects

import (
	"bytes"
	"context"
	"crypto/rand"
	"errors"
	"time"

	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/managedintent"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/commonspace/object/tree/treestorage"
)

func (s *Store) LockManagedCreation() func() {
	s.managedCreationMu.Lock()
	return s.managedCreationMu.Unlock
}
func (s *Store) CheckManagedCreationWriter(ctx context.Context) error {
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
func (s *Store) ManagedCreationBinding(input managedintent.Input) (managedintent.Binding, error) {
	if s.signKey == nil {
		return managedintent.Binding{}, commitguard.ErrNativeCommitGuard
	}
	return managedintent.NewBinding(s.signKey.GetPublic().Account(), s.spaceId, input)
}
func (s *Store) ManagedCreationJournal(ctx context.Context, create bool) (*managedintent.Store, error) {
	if err := s.CheckManagedCreationWriter(ctx); err != nil {
		return nil, err
	}
	return managedintent.Open(ctx, s.db, s.signKey.GetPublic().Account(), s.spaceId, create)
}
func (s *Store) PrepareManagedCreationRoot(ctx context.Context, journal *managedintent.Store, binding managedintent.Binding) (*managedintent.Prepared, error) {
	if err := s.CheckManagedCreationWriter(ctx); err != nil {
		return nil, err
	}
	if journal == nil || journal.Check(binding) != nil {
		return nil, managedintent.ErrScope
	}
	if old, err := journal.Load(ctx, binding.LogicalID, "root"); err == nil {
		if old.Binding != binding {
			return nil, managedintent.ErrCollision
		}
		if _, err = managedintent.VerifyRoot(&treechangeproto.RawTreeChangeWithId{Id: old.ChangeID, RawChange: old.Raw}, binding); err != nil {
			return nil, err
		}
		return old, nil
	} else if !errors.Is(err, managedintent.ErrNotFound) {
		return nil, err
	}
	handle, err := s.app.GetSpace(ctx, s.spaceId)
	if err != nil {
		return nil, err
	}
	seed := make([]byte, 32)
	if _, err = rand.Read(seed); err != nil {
		return nil, err
	}
	timestamp := time.Now().Unix()
	payload, err := handle.Inner().TreeBuilder().CreateTree(ctx, objecttree.ObjectTreeCreatePayload{
		PrivKey: s.signKey, ChangeType: ManagedDocumentChangeType, ChangePayload: managedintent.RootPayload(binding),
		SpaceId: s.spaceId, IsEncrypted: false, Seed: seed, Timestamp: timestamp})
	if err != nil {
		return nil, err
	}
	raw := payload.RootRawChange
	if _, err = managedintent.VerifyRoot(raw, binding); err != nil {
		return nil, err
	}
	return journal.Reserve(ctx, &managedintent.Prepared{Binding: binding, Stage: "root", ObjectID: raw.Id,
		ChangeID: raw.Id, Raw: bytes.Clone(raw.RawChange), Timestamp: timestamp})
}
func (s *Store) ManagedCreationRootState(ctx context.Context, entry *managedintent.Prepared) (string, error) {
	if err := s.CheckManagedCreationWriter(ctx); err != nil {
		return "", err
	}
	if entry == nil || entry.Stage != "root" || entry.Binding.AccountID != s.signKey.GetPublic().Account() ||
		entry.Binding.SpaceID != s.spaceId || entry.ObjectID != entry.ChangeID {
		return "", managedintent.ErrScope
	}
	root, err := managedintent.VerifyRoot(&treechangeproto.RawTreeChangeWithId{Id: entry.ChangeID, RawChange: entry.Raw}, entry.Binding)
	if err != nil {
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
		acl := handle.Inner().Acl()
		acl.RLock()
		defer acl.RUnlock()
		if err := ctx.Err(); err != nil {
			return "", err
		}
		if !acl.AclState().Permissions(s.signKey.GetPublic()).CanWrite() {
			return "", list.ErrInsufficientPermissions
		}
		if root.AclHeadId != acl.Head().Id {
			return "obsolete", nil
		}
		return "root-prepared", nil
	}
	storage, err := handle.Inner().Storage().TreeStorage(ctx, entry.ObjectID)
	if err != nil {
		return "", err
	}
	stored, err := storage.Root(ctx)
	if err != nil {
		return "", err
	}
	if stored.Id != entry.ObjectID || !bytes.Equal(stored.RawChange, entry.Raw) {
		return "", managedintent.ErrCollision
	}
	return "root-stored", nil
}
func (s *Store) CommitManagedCreationRoot(ctx context.Context, journal *managedintent.Store, entry *managedintent.Prepared) error {
	if journal == nil || journal.Check(entry.Binding) != nil {
		return managedintent.ErrScope
	}
	if err := journal.EnsureDurable(ctx); err != nil {
		return err
	}
	state, err := s.ManagedCreationRootState(ctx, entry)
	if err != nil {
		return err
	}
	if state == "deleted" || state == "obsolete" {
		return managedintent.ErrObsolete
	}
	if state == "root-stored" {
		return nil
	}
	handle, err := s.app.GetSpace(ctx, s.spaceId)
	if err != nil {
		return err
	}
	raw := &treechangeproto.RawTreeChangeWithId{Id: entry.ChangeID, RawChange: bytes.Clone(entry.Raw)}
	_, _, err = commitguard.StoreCurrentRoot(ctx, handle.Inner().Storage(), handle.Inner().Acl(), s.signKey.GetPublic(),
		treestorage.TreeStorageCreatePayload{RootRawChange: raw, Changes: []*treechangeproto.RawTreeChangeWithId{raw}, Heads: []string{raw.Id}})
	if errors.Is(err, treestorage.ErrTreeExists) {
		state, readErr := s.ManagedCreationRootState(ctx, entry)
		if readErr == nil && state == "root-stored" {
			return nil
		}
	}
	return err
}
func (s *Store) ManagedDocumentIdentity(ctx context.Context, id string) (space.ManagedDocumentIdentity, error) {
	// Same writer authority as this creation contract. Public reader-only clients
	// can continue using the existing immutable-class and document-read routes.
	if err := s.CheckManagedCreationWriter(ctx); err != nil {
		return space.ManagedDocumentIdentity{}, err
	}
	managed, err := s.IsManagedPlaintextDocument(ctx, id)
	if err != nil {
		return space.ManagedDocumentIdentity{}, err
	}
	if !managed {
		return space.ManagedDocumentIdentity{}, managedintent.ErrInvalid
	}
	handle, err := s.app.GetSpace(ctx, s.spaceId)
	if err != nil {
		return space.ManagedDocumentIdentity{}, err
	}
	tree, err := handle.Inner().Storage().TreeStorage(ctx, id)
	if err != nil {
		return space.ManagedDocumentIdentity{}, err
	}
	raw, err := tree.Root(ctx)
	if err != nil {
		return space.ManagedDocumentIdentity{}, err
	}
	root, err := parseVerifiedRoot(raw.RawTreeChangeWithId())
	if err != nil {
		return space.ManagedDocumentIdentity{}, err
	}
	if len(root.ChangePayload) == 0 {
		return space.ManagedDocumentIdentity{}, managedintent.ErrNoIdentity
	}
	metadata, err := managedintent.ReadMetadata(root.ChangePayload)
	if err != nil {
		return space.ManagedDocumentIdentity{}, err
	}
	return space.ManagedDocumentIdentity{Contract: metadata.Contract, LogicalID: metadata.LogicalID, Fingerprint: metadata.Fingerprint, ObjectID: id}, nil
}
