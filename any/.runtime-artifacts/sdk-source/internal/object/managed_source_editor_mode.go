package object

import (
	"context"
	"sort"

	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync-sdk/space"
)

// ObserveManagedSourceEditorMode returns only a mode observation at the
// completely verified native frontier. It never supplies an editor epoch,
// projection, write lease or source-operation acknowledgement. Unlike import
// recovery it does not retain all operation bodies, so ordinary genuine 4 MiB
// assets do not make mode observation depend on structural editor budgets.
func (o *Object) ObserveManagedSourceEditorMode(ctx context.Context) (space.ManagedDocumentEditorModeObservation, error) {
	var empty space.ManagedDocumentEditorModeObservation
	if o.tree == nil {
		return empty, ErrTreeNotSet
	}
	o.tree.Lock()
	defer o.tree.Unlock()
	if err := o.GuardReadyLocked(ctx); err != nil {
		return empty, err
	}
	if o.tree.ChangeInfo() == nil {
		return empty, managedsource.ErrUnknown
	}
	if o.tree.ChangeInfo().ChangeType != managedsource.ChangeType {
		return empty, managedsource.ErrNotDocument
	}
	identity, err := managedsource.VerifyRoot(o.tree.Header())
	if err != nil {
		return empty, err
	}
	// The exact full streaming proof authenticates every native envelope,
	// historical ACL, completed original source bootstrap, control linkage,
	// EOF/count/frontier and final current account/ACL. No blanket overflow or
	// corrupt-data catch is permitted here.
	snapshot, err := o.streamManagedSourceCurrentReaderLocked(ctx, identity, nil)
	if err != nil {
		return empty, err
	}
	if !snapshot.HasBootstrap || len(snapshot.PendingOperations) != 0 {
		return empty, managedsource.ErrUnknown
	}
	if err := ctx.Err(); err != nil {
		return empty, err
	}
	mode := space.ManagedDocumentEditorModeLegacy
	if snapshot.HasStructuralControls {
		mode = space.ManagedDocumentEditorModeStructuralRequired
	}
	frontier := append([]string(nil), snapshot.Heads...)
	sort.Strings(frontier)
	return space.ManagedDocumentEditorModeObservation{
		Contract: space.ManagedDocumentEditorModeContract,
		SpaceID:  identity.Scope.SpaceID, ObjectID: snapshot.ObjectID,
		Mode: mode, NativeFrontier: frontier,
		HasStructuralControls:             snapshot.HasStructuralControls,
		CurrentReaderCheckedAtObservation: true,
	}, nil
}
