package object

import (
	"context"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
)

// The original native callback supplies the ACTUAL signed envelope before
// Storage.AddAll. Existing history is captured under the same native tree lock.
// Refusing here leaves the previous readable frontier unchanged and does not
// enlarge the original journal or other classes' history limits.
func (o *Object) managedSourceCapacityValidatorLocked(ctx context.Context, ch crdt.Change, payload []byte,
	previous objecttree.ChangeValidator) (objecttree.ChangeValidator, error) {
	identity, err := managedsource.VerifyRoot(o.tree.Header())
	if err != nil {
		return nil, err
	}
	snapshot, err := o.captureManagedSourceLocked(ctx, identity)
	if err != nil {
		return nil, err
	}
	// Every ordinary source LocalWrite reaches this locked pre-append fence.
	// A stale legacy row cannot be edited after native structural authority
	// entered history. Historical reconciliation/readback returns earlier.
	if snapshot.HasStructuralControls {
		return nil, ErrStructuralEditorPreparedRoute
	}
	charge, err := managedSourcePayloadCharge(payload, ch.Dataset)
	if err != nil {
		return nil, err
	}
	return managedSourceAppendCapacity(ctx, snapshot, charge, previous), nil
}

func managedSourceAppendCapacity(ctx context.Context, snapshot ManagedSourceSnapshot, charge int,
	previous objecttree.ChangeValidator) objecttree.ChangeValidator {
	return func(candidate objecttree.StorageChange) error {
		if err := ctx.Err(); err != nil {
			return err
		}
		if !structuralHistorySameSet(candidate.PrevIds, snapshot.Heads) {
			return managedsource.ErrObsolete
		}
		if len(snapshot.seen) >= managedSourceProofNodes ||
			snapshot.ProofBytes+len(candidate.RawChange)+charge > managedSourceProofLimit {
			return managedsource.ErrCapacity
		}
		if previous != nil {
			return previous(candidate)
		}
		return nil
	}
}
