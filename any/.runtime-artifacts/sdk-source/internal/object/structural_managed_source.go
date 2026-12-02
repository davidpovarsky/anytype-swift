package object

import (
	"bytes"
	"context"
	"errors"
	"sort"

	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
)

// The original source proof is completed under the already-held native tree
// mutex, before any final ACL RLock. The explicit tree is required for original
// Object.New replay, whose Object.tree is deliberately not bound yet.
func (o *Object) structuralManagedSourceWitness(ctx context.Context,tree objecttree.ObjectTree) (commitguard.ManagedSourceStructuralWitness,error) {
    return o.structuralManagedSourceWitnessForAccess(ctx,tree,managedSourceCaptureWriter)
}
func (o *Object) structuralManagedSourceReadWitness(ctx context.Context,tree objecttree.ObjectTree) (commitguard.ManagedSourceStructuralWitness,error) {
    return o.structuralManagedSourceWitnessForAccess(ctx,tree,managedSourceCaptureReader)
}
func (o *Object) structuralManagedSourceWitnessForAccess(ctx context.Context,tree objecttree.ObjectTree,access managedSourceCaptureAccess) (commitguard.ManagedSourceStructuralWitness,error) {
	var empty commitguard.ManagedSourceStructuralWitness
	if ctx == nil || o == nil || tree == nil || o.signKey == nil ||
		!o.structuralReplayOwnsTreeLocked(tree) {
		return empty, ErrManagedStructuralUnavailable
	}
	identity, err := managedsource.VerifyRoot(tree.Header())
	if err != nil {
		return empty, errors.Join(ErrManagedStructuralUnavailable, err)
	}
	var snapshot ManagedSourceSnapshot
    if access==managedSourceCaptureReader {snapshot,err=o.captureManagedSourceAtTreeForReadLocked(ctx,tree,identity)} else if access==managedSourceCaptureWriter {snapshot,err=o.captureManagedSourceAtTreeLocked(ctx,tree,identity)} else {return empty,ErrManagedStructuralUnavailable}
	if err != nil || !snapshot.HasBootstrap || snapshot.IdentityOnly || len(snapshot.PendingOperations) != 0 {
		return empty, errors.Join(ErrManagedStructuralUnavailable, err)
	}
	// Complete capture already rejects competing content, partial operations,
	// unknown/corrupt envelopes and invalid structural control linkage. Choose
	// one original, complete immutable pair deterministically as comparison
	// DATA; the guard independently checks it against actual bound storage.
	var projections []string
	for id, entry := range snapshot.entries {
		if entry.trace["stage"] == "projection" {
			projections = append(projections, id)
		}
	}
	sort.Strings(projections)
	if len(projections) == 0 {
		return empty, ErrManagedStructuralUnavailable
	}
	projection := snapshot.entries[projections[0]]
	if projection == nil || projection.full == nil || len(projection.full.PreviousIds) != 1 {
		return empty, ErrManagedStructuralUnavailable
	}
	bootstrapID := projection.full.PreviousIds[0]
	bootstrap := snapshot.entries[bootstrapID]
	if bootstrap == nil || bootstrap.trace["stage"] != "bootstrap" {
		return empty, ErrManagedStructuralUnavailable
	}
	first, err := tree.Storage().Get(ctx, bootstrapID)
	if err != nil {
		return empty, err
	}
	firstRaw := first.RawTreeChangeWithId()
	firstRaw.RawChange = bytes.Clone(firstRaw.RawChange)
	second, err := tree.Storage().Get(ctx, projection.full.Id)
	if err != nil {
		return empty, err
	}
	secondRaw := second.RawTreeChangeWithId()
	secondRaw.RawChange = bytes.Clone(secondRaw.RawChange)
	return commitguard.ManagedSourceStructuralWitness{Bootstrap: firstRaw,
		Projection: secondRaw, NativeFrontier: append([]string(nil), snapshot.Heads...)}, nil
}
