package object

import (
	"context"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
)

// LocalWriteLocker acquires the carrier and all declared dependency trees in
// stable ID order. It is called before this Object takes its normal tree lock.
type LocalWriteLocker func(context.Context, *Object, *crdt.Change) (crdt.LocalReadView, func(), error)

// GuardReadyLocked checks and catches up a dependency while its tree is held.
// An applied-but-unprojected change must not become a false absence check.
func (o *Object) GuardReadyLocked(ctx context.Context) error {
	if o.tree == nil {
		return ErrTreeNotSet
	}
	if o.closed {
		return ErrClosed
	}
	if o.deleted {
		return ErrDeleted
	}
	// A hook cannot turn an intermediate cohort into a current read or
	// recursively enter replay. Verified internal capture uses the explicit
	// tree path and does not enter this public readiness gate.
	if o.replaying || (o.replayNotifying && o.applyGap) {
		return ErrReplayInProgress
	}
	// SyncTree.Delete completes its underlying native deletion before Store's
	// later MarkDeleted updates this wrapper. GetChange checks the tree's own
	// deletion flag, closing that otherwise observable authority window.
	root := o.tree.Root()
	if root == nil {
		return ErrTreeNotSet
	}
	if _, err := o.tree.GetChange(root.Id); err != nil {
		return err
	}
	if o.applyGap {
		return o.replayLocked(ctx, o.tree)
	}
	return nil
}
