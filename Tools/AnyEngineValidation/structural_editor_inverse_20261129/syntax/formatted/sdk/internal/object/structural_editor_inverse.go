package object

import (
	"context"
	"errors"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

const StructuralEditorInverseSourceContract = "pinkha-structural-editor-inverse-source-v2"

var ErrStructuralEditorInverseSource = errors.New("object: verified editor inverse source unavailable")

// An inverse is derived from the retained applied receipt in a freshly
// authenticated current fold. It preserves the receipt's exact expected
// writers, values, binding identity and RestoreOf lineage. It is DATA only:
// intervening edits, permanent deletes, or an earlier inverse may make the
// proposal conflict. Prepare/Commit must independently check its actual new
// signed envelope and current state. No caller supplies a receipt/checkpoint.
type StructuralEditorInverseSource struct {
	Contract                           string
	Read                               *StructuralEditorProjectionRead
	TargetChangeID                     string
	Kind                               structural.Kind
	Group                              structural.Group
	RetainedAppliedReceiptVerified     bool
	CandidateSemanticsCheckedAtCapture bool
	CurrentWriterLeaseGranted          bool
}

// CaptureStructuralEditorInverseSource is a read operation. The original
// author's private journal and the replaying account's local signing key are
// not consulted. Only applied receipts retained in this bounded epoch window
// can produce an inverse; cross-checkpoint Undo history remains unsupported.
func (o *Object) CaptureStructuralEditorInverseSource(ctx context.Context,
	epochCID, targetChangeID string, kind structural.Kind,
	historyLimits StructuralHistoryLimits, seedLimits crdt.StructuralSeedLimits,
	limits structural.Limits) (*StructuralEditorInverseSource, error) {
	if ctx == nil || o == nil || o.tree == nil ||
		!structuralHistoryID(epochCID) || !structuralHistoryID(targetChangeID) ||
		(kind != structural.Undo && kind != structural.Redo) ||
		!historyLimits.valid() || !seedLimits.Valid() || !structuralSeedCellLimits(limits) {
		return nil, ErrStructuralEditorInverseSource
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	tree := o.tree
	tree.Lock()
	defer tree.Unlock()
	if !o.structuralReplayOwnsTreeLocked(tree) || o.closed || o.deleted {
		return nil, ErrStructuralEditorEpoch
	}
	if err := o.GuardReadyLocked(ctx); err != nil {
		return nil, err
	}
	epoch, err := o.verifyStructuralEditorEpochAtTreeLocked(ctx, tree, epochCID,
		historyLimits, seedLimits, limits)
	if err != nil {
		return nil, err
	}
	data, batch, err := structuralEditorVerifiedBatch(epoch, seedLimits, limits)
	if err != nil {
		return nil, err
	}
	if !data.fold.Checked.FinalStateAccepted || data.materialization == nil {
		return nil, ErrStructuralEditorViewUnavailable
	}
	// The existing inverse implementation owns every mutable field and keeps
	// its original guard. Never replace that guard with today's values merely
	// to make Undo pass: unrelated newer fields must survive or cause refusal.
	group, err := structural.InverseEditorLifecycle(data.fold, targetChangeID, kind)
	if err != nil {
		return nil, errors.Join(ErrStructuralEditorInverseSource, err)
	}
	if group.Epoch != epochCID || group.InverseOf != targetChangeID || group.Kind != kind {
		return nil, ErrStructuralEditorInverseSource
	}
	// Apply the existing closed count/value/canonical grammar to the derived
	// DATA before exposing it. This does not fabricate an envelope identity,
	// local AddSeq or native authority for a not-yet-prepared operation.
	if _, err = structural.EncodeEditorLifecycleRecords(epoch.manifest.Scope, group, limits); err != nil {
		return nil, errors.Join(ErrStructuralEditorInverseSource, err)
	}
	position := o.ctrl.StructuralProjectionPosition()
	snapshot, err := o.structuralEditorRefreshLocked(ctx, batch, position)
	if err != nil {
		return nil, err
	}
	read, err := structuralEditorReadObservation(epoch, data, snapshot)
	if err != nil {
		return nil, err
	}
	if err = ctx.Err(); err != nil {
		return nil, err
	}
	if !o.structuralReplayOwnsTreeLocked(tree) || o.closed || o.deleted ||
		o.ctrl.StructuralProjectionPosition() != position ||
		!structuralHistorySameSet(epoch.prefix.history.Frontier, tree.Heads()) {
		return nil, ErrStructuralEditorEpoch
	}
	return &StructuralEditorInverseSource{
		Contract: StructuralEditorInverseSourceContract, Read: read,
		TargetChangeID: targetChangeID, Kind: kind, Group: group,
		RetainedAppliedReceiptVerified: true, CandidateSemanticsCheckedAtCapture: false,
		CurrentWriterLeaseGranted: false,
	}, nil
}
