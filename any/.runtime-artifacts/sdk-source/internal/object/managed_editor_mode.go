package object

import (
	"context"

	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
)

// ObserveManagedDocumentEditorMode authenticates the original managed class,
// actual Space and current native reader. Legacy P1 class-only roots can report
// their mode without claiming a creation-v2 logical identity. Actual structural
// activation/append separately requires the complete original v2 identity.
// This is header-only DATA; the original epoch/fold remains the rich reader.
func (o *Object) ObserveManagedDocumentEditorMode(ctx context.Context) (space.ManagedDocumentEditorModeObservation, error) {
	var empty space.ManagedDocumentEditorModeObservation
	if o == nil || o.tree == nil || o.signKey == nil {
		return empty, ErrManagedStructuralUnavailable
	}
	o.tree.Lock()
	defer o.tree.Unlock()
	if err := o.GuardReadyLocked(ctx); err != nil {
		return empty, err
	}
	root, err := objecttree.UnmarshallRoot(o.tree.Header())
	if err != nil || root == nil || root.SpaceId != o.spaceId {
		return empty, ErrManagedStructuralUnavailable
	}
	observed, err := commitguard.ObserveManagedDocumentMode(ctx, o.tree, o.signKey.GetPublic())
	if err != nil {
		return empty, err
	}
	mode := space.ManagedDocumentEditorModeLegacy
	if observed.HasStructuralControls {
		mode = space.ManagedDocumentEditorModeStructuralRequired
	}
	return space.ManagedDocumentEditorModeObservation{
		Contract: space.ManagedDocumentEditorModeContract, SpaceID: o.spaceId, ObjectID: o.tree.Id(),
		Mode: mode, NativeFrontier: observed.NativeFrontier, HasStructuralControls: observed.HasStructuralControls,
		CurrentReaderCheckedAtObservation: true,
	}, nil
}

// Caller holds the original native tree lock. This runs after exact historical
// creation reconciliation and immutable asset local checks, but before ordinary
// no-op, CAS or schema preflight can report success. The final private managed
// append context independently repeats the native mode and exact-head fence.
func (o *Object) requireManagedLegacyEditorModeLocked(ctx context.Context) error {
	if o.signKey == nil {
		return commitguard.ErrNativeCommitGuard
	}
	observed, err := commitguard.ObserveManagedDocumentMode(ctx, o.tree, o.signKey.GetPublic())
	if err != nil {
		return err
	}
	if observed.HasStructuralControls {
		return commitguard.ErrManagedStructuralModeRequired
	}
	return nil
}
