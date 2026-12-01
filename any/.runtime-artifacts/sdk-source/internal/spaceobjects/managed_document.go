package spaceobjects

import (
	"context"
	"errors"

	"github.com/anyproto/any-sync-sdk/space"
)

// Classify the immutable verified native root, not an editable property.
func (s *Store) IsManagedPlaintextDocument(ctx context.Context, id string) (bool, error) {
	entry, err := s.TreeEntry(ctx, id)
	if err != nil {
		return false, err
	}
	if entry.Deleted {
		return false, space.ErrObjectDeleted
	}
	if !entry.Present {
		return false, space.ErrObjectNotFound
	}
	handle, err := s.app.GetSpace(ctx, s.spaceId)
	if err != nil {
		return false, err
	}
	storage := handle.Inner().Storage()
	if storage == nil {
		return false, errors.New("spaceobjects: space storage unavailable")
	}
	tree, err := storage.TreeStorage(ctx, id)
	if err != nil {
		return false, err
	}
	change, err := tree.Root(ctx)
	if err != nil {
		return false, err
	}
	root, err := parseVerifiedRoot(change.RawTreeChangeWithId())
	if err != nil {
		return false, err
	}
	if root.SpaceId != s.spaceId || root.IsDerived || root.ParentId != "" {
		return false, nil
	}
	return root.ChangeType == ManagedDocumentChangeType, nil
}
