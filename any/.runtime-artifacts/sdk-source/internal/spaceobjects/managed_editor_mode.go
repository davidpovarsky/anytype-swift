package spaceobjects

import (
	"context"

	"github.com/anyproto/any-sync-sdk/space"
)

// ObserveManagedDocumentEditorMode dispatches on the original verified native
// root class. Source-v1 must still pass its own complete signed bootstrap and
// actual native account/network/Space admission; it is not admitted by a flag.
func (s *Store) ObserveManagedDocumentEditorMode(ctx context.Context, objectID string) (space.ManagedDocumentEditorModeObservation, error) {
	if err := ctx.Err(); err != nil {
		return space.ManagedDocumentEditorModeObservation{}, err
	}
	managed, err := s.IsManagedPlaintextDocument(ctx, objectID)
	if err != nil {
		return space.ManagedDocumentEditorModeObservation{}, err
	}
	if !managed {
		return s.ObserveManagedSourceEditorMode(ctx, objectID)
	}
	target, err := s.Get(ctx, objectID)
	if err != nil {
		return space.ManagedDocumentEditorModeObservation{}, err
	}
	return target.ObserveManagedDocumentEditorMode(ctx)
}
