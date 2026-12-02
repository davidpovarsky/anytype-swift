package spaceobjects

import (
	"context"
	"errors"

	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/space"
)

// ObserveManagedSourceEditorMode binds the source-specific DATA observation to
// this Store's actual importing account, network and Space both before and
// after the native proof. It does not grant a lease or choose an editor epoch.
func (s *Store) ObserveManagedSourceEditorMode(ctx context.Context, objectID string) (space.ManagedDocumentEditorModeObservation, error) {
	result, err := s.observeManagedSourceEditorModeOnce(ctx, objectID)
	if errors.Is(err, object.ErrClosed) {
		return s.observeManagedSourceEditorModeOnce(ctx, objectID)
	}
	return result, err
}

func (s *Store) observeManagedSourceEditorModeOnce(ctx context.Context, objectID string) (space.ManagedDocumentEditorModeObservation, error) {
	var empty space.ManagedDocumentEditorModeObservation
	if objectID == "" {
		return empty, managedsource.ErrInvalid
	}
	obj, err := s.Get(ctx, objectID)
	if err != nil {
		return empty, err
	}
	if obj.Tree() == nil || obj.Tree().ChangeInfo() == nil {
		return empty, managedsource.ErrUnknown
	}
	if obj.Tree().ChangeInfo().ChangeType != managedsource.ChangeType {
		return empty, managedsource.ErrNotDocument
	}
	identity, err := managedsource.VerifyRoot(obj.Tree().Header())
	if err != nil {
		return empty, err
	}
	aclHead, err := s.CheckManagedSourceReaderAtHead(ctx, identity, "")
	if err != nil {
		return empty, err
	}
	result, err := obj.ObserveManagedSourceEditorMode(ctx)
	if err != nil {
		return empty, err
	}
	if result.ObjectID != objectID || result.SpaceID != identity.Scope.SpaceID ||
		result.Contract != space.ManagedDocumentEditorModeContract {
		return empty, managedsource.ErrScope
	}
	if _, err = s.CheckManagedSourceReaderAtHead(ctx, identity, aclHead); err != nil {
		return empty, err
	}
	if err = ctx.Err(); err != nil {
		return empty, err
	}
	return result, nil
}
