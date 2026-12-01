package spaceimpl

import (
	"context"

	"github.com/anyproto/any-sync-sdk/internal/files/readguard"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/space"
)

func (s *spaceImpl) managedAssetRoot(ctx context.Context, id string) (*object.Object, error) {
	managed, err := s.store.IsManagedPlaintextDocument(ctx, id)
	if err != nil {
		return nil, err
	}
	if !managed {
		target, loadErr := s.store.Get(ctx, id)
		if loadErr != nil {
			return nil, loadErr
		}
		if target.Tree() == nil || target.Tree().ChangeInfo().ChangeType != managedsource.ChangeType {
			return nil, space.ErrUnsupported
		}
		// The new derived class is admitted only by its separate signed proof,
		// actual account/network/Space and current native authority.
		if _, inspectErr := s.objects.InspectManagedSource(ctx, id); inspectErr != nil {
			return nil, inspectErr
		}
		return target, nil
	}
	return s.store.Get(ctx, id)
}

func (s *spaceImpl) AttachManagedAsset(ctx context.Context, root string, upload space.ManagedAssetUpload, data []byte, sequence *uint64) (space.ManagedAssetReference, error) {
	return readguard.Value(ctx, s.fileReadACL, func() (space.ManagedAssetReference, error) {
		target, err := s.managedAssetRoot(ctx, root)
		if err != nil {
			return space.ManagedAssetReference{}, err
		}
		result, err := target.AttachManagedAsset(ctx, upload, data, sequence)
		return result, wrapSlotErr(err)
	})
}

func (s *spaceImpl) ListManagedAssets(ctx context.Context, root, after string, limit int) (space.ManagedAssetPage, error) {
	return readguard.Value(ctx, s.fileReadACL, func() (space.ManagedAssetPage, error) {
		target, err := s.managedAssetRoot(ctx, root)
		if err != nil {
			return space.ManagedAssetPage{}, err
		}
		result, err := target.ListManagedAssets(ctx, after, limit)
		return result, wrapSlotErr(err)
	})
}

func (s *spaceImpl) ReadManagedAsset(ctx context.Context, root, fileID string) (space.ManagedAssetReference, []byte, error) {
	type content struct {
		reference space.ManagedAssetReference
		data      []byte
	}
	result, err := readguard.Value(ctx, s.fileReadACL, func() (content, error) {
		target, err := s.managedAssetRoot(ctx, root)
		if err != nil {
			return content{}, err
		}
		ref, data, err := target.ReadManagedAsset(ctx, fileID)
		return content{ref, data}, wrapSlotErr(err)
	})
	return result.reference, result.data, err
}

var _ space.ManagedDocumentAssets = (*spaceImpl)(nil)
