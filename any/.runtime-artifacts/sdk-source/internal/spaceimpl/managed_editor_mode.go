package spaceimpl

import (
	"context"

	"github.com/anyproto/any-sync-sdk/internal/files/readguard"
	"github.com/anyproto/any-sync-sdk/space"
)

var _ space.ManagedDocumentEditorModeService = (*objectService)(nil)

// The original readguard retains the materialized observation privately until
// the same signed ACL and captured account/Space lifetimes are current again.
// The source Store already owns its single read-only ErrClosed reacquisition;
// this wrapper adds no retry, CAS refresh, journal allocation or cached mode.
func (o *objectService) ObserveManagedDocumentEditorMode(ctx context.Context, objectID string) (space.ManagedDocumentEditorModeObservation, error) {
	return readguard.Value(ctx, o.parent.fileReadACL, func() (space.ManagedDocumentEditorModeObservation, error) {
		return o.parent.store.ObserveManagedDocumentEditorMode(ctx, objectID)
	})
}
