package spaceimpl

import (
	"context"
	"errors"

	"github.com/anyproto/any-sync-sdk/internal/files/readguard"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/space"
)

func (s *spaceImpl) managedAssetRoot(ctx context.Context, id string) (*object.Object, bool, error) {
	managed, err := s.store.IsManagedPlaintextDocument(ctx, id)
	if err != nil {
		return nil, false, err
	}
	if !managed {
		target, loadErr := s.store.Get(ctx, id)
		if loadErr != nil {
			return nil, false, loadErr
		}
		if target.Tree() == nil || target.Tree().ChangeInfo().ChangeType != managedsource.ChangeType {
			return nil, false, space.ErrUnsupported
		}
		// The new derived class is admitted only by its separate signed proof,
		// actual account/network/Space and current native authority.
		if _, inspectErr := s.objects.InspectManagedSource(ctx, id); inspectErr != nil {
			return nil, true, inspectErr
		}
		// Inspection can cross original cold catch-up's cache eviction.
		// Resolve from that same captured store again instead of returning
		// the earlier, possibly retired resident handle.
		target, loadErr = s.store.Get(ctx, id)
		return target, true, loadErr
	}
	target, err := s.store.Get(ctx, id)
	return target, false, err
}

// A source read may race the original schema/cold-restore Drop. Only that exact
// resident-handle error is retried, once, through the complete authority fence.
// Other classes retain their existing path. No mutation, CAS refresh or sleep
// is performed, and a retired account/Space token can never become current.
func managedSourceAssetRead[T any](ctx context.Context, s *spaceImpl, root string,
	read func(*object.Object) (T, error)) (T, error) {
	source := false
	attempt := func() (T, error) {
		return readguard.Value(ctx, s.fileReadACL, func() (T, error) {
			var zero T
			target, isSource, err := s.managedAssetRoot(ctx, root)
			source = isSource
			if err != nil {
				return zero, err
			}
			return read(target)
		})
	}
	result, err := attempt()
	if source && errors.Is(err, object.ErrClosed) {
		return attempt()
	}
	return result, err
}

func (s *spaceImpl) AttachManagedAsset(ctx context.Context, root string, upload space.ManagedAssetUpload, data []byte, sequence *uint64) (space.ManagedAssetReference, error) {
	return readguard.Value(ctx, s.fileReadACL, func() (space.ManagedAssetReference, error) {
		target, _, err := s.managedAssetRoot(ctx, root)
		if err != nil {
			return space.ManagedAssetReference{}, err
		}
		result, err := target.AttachManagedAsset(ctx, upload, data, sequence)
		return result, wrapSlotErr(err)
	})
}

func (s *spaceImpl) ListManagedAssets(ctx context.Context, root, after string, limit int) (space.ManagedAssetPage, error) {
	return managedSourceAssetRead(ctx, s, root, func(target *object.Object) (space.ManagedAssetPage, error) {
		result, err := target.ListManagedAssets(ctx, after, limit)
		return result, wrapSlotErr(err)
	})
}

func (s *spaceImpl) ReadManagedAsset(ctx context.Context, root, fileID string) (space.ManagedAssetReference, []byte, error) {
	type content struct {
		reference space.ManagedAssetReference
		data      []byte
	}
	result, err := managedSourceAssetRead(ctx, s, root, func(target *object.Object) (content, error) {
		ref, data, err := target.ReadManagedAsset(ctx, fileID)
		return content{ref, data}, wrapSlotErr(err)
	})
	return result.reference, result.data, err
}

var _ space.ManagedDocumentAssets = (*spaceImpl)(nil)
