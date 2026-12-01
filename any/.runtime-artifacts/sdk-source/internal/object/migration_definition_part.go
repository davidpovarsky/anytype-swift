package object

import (
	"bytes"
	"context"
	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"slices"
)

func (o *Object) preparedPartWriteLocked(ctx context.Context, ch crdt.Change, payload []byte, view crdt.LocalReadView, op *preparedOperation) (WriteResult, error) {
	if !op.definition || op.entry.Kind != migrationintent.PartDefinition {
		return WriteResult{}, crdt.ErrValidation
	}
	if o.signKey == nil || o.plaintextSpecFor(o.tree) != nil {
		return WriteResult{}, commitguard.ErrNativeCommitGuard
	}
	fence, ok := view.(preparedDependencyView)
	if !ok {
		return WriteResult{}, commitguard.ErrNativeCommitGuard
	}
	heads := fence.PreparedHeads()
	if err := o.checkPreparedParent(ctx, ch); err != nil {
		return WriteResult{}, err
	}
	if op.commit {
		if !sameDependencyHeads(heads, op.entry.Dependencies) || !bytes.Equal(payload, op.entry.Payload) {
			op.outcome = "obsolete"
			return WriteResult{}, migrationintent.ErrObsolete
		}
		raw := &treechangeproto.RawTreeChangeWithId{Id: op.entry.ChangeID, RawChange: bytes.Clone(op.entry.Raw)}
		appendCtx, _, err := commitguard.PreparedContext(ctx, o.tree, o.signKey.GetPublic(), raw)
		if err != nil {
			op.outcome = "obsolete"
			return WriteResult{}, err
		}
		_, err = o.tree.AddRawChanges(appendCtx, objecttree.RawChangesPayload{NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw}})
		if err != nil {
			// Native append may have committed before a later callback failed.
			// Mark the gap and reconcile the same CID on the next request.
			o.setApplyGap(true)
			return WriteResult{}, err
		}
		// Production SyncTree's deferred listener normally already replayed.
		// A direct wrapped native tree has no listener, so explicitly catch up
		// from durable storage. The max AddSeq makes this idempotent.
		if err := o.replayLocked(context.WithoutCancel(ctx), o.tree); err != nil {
			o.setApplyGap(true)
			return WriteResult{}, err
		}
		result, found, err := o.reconcilePreparedLocked(ctx, op)
		if !found && err == nil {
			err = migrationintent.ErrCorrupt
		}
		return result, err
	}
	if err := commitguard.CheckCurrentWrite(ctx, o.tree, o.signKey.GetPublic()); err != nil {
		return WriteResult{}, err
	}
	if op.entry.Stage == "bootstrap" {
		for id, original := range op.entry.Dependencies {
			if !slices.Equal(original, heads[id]) {
				return WriteResult{}, migrationintent.ErrObsolete
			}
		}
	}
	raw, err := o.tree.PrepareChange(objecttree.SignableChangeContent{Data: payload, Key: o.signKey, ShouldBeEncrypted: true, DataType: ch.Dataset, Timestamp: ch.Timestamp})
	if err != nil {
		return WriteResult{}, err
	}
	if err := commitguard.CheckPreparedPayload(ctx, o.tree, o.signKey.GetPublic(), raw, payload, ch.Dataset, ch.Timestamp); err != nil {
		return WriteResult{}, err
	}
	ch.ChangeId = raw.Id
	ids, err := crdt.ResolveRecordIds(ch)
	if err != nil || len(ids) != len(ch.Records) || len(ids) == 0 || len(ids) > 2048 {
		return WriteResult{}, crdt.ErrValidation
	}
	// The route only creates records. Even a pre-existing auto-ID collision
	// refuses; it never turns a migration create into an overwrite.
	seen := map[string]bool{}
	for _, id := range ids {
		if id == "" || seen[id] {
			return WriteResult{}, crdt.ErrValidation
		}
		seen[id] = true
		row, err := o.ctrl.GuardLookup(ctx, ch.Dataset, id)
		if err != nil {
			return WriteResult{}, err
		}
		if row != nil {
			return WriteResult{}, migrationintent.ErrCollision
		}
	}
	entry := *op.entry
	entry.ObjectID, entry.ChangeID, entry.Raw = o.tree.Id(), raw.Id, bytes.Clone(raw.RawChange)
	entry.Payload, entry.Timestamp, entry.RecordIDs, entry.Dependencies = bytes.Clone(payload), ch.Timestamp, ids, heads
	var reserved *migrationintent.Prepared
	if op.definition {
		reserved, err = op.journal.ReserveDefinition(ctx, &entry)
	} else {
		reserved, err = op.journal.Reserve(ctx, &entry)
	}
	if err != nil {
		return WriteResult{}, err
	}
	op.entry = reserved
	return WriteResult{ChangeId: reserved.ChangeID, RecordIds: slices.Clone(reserved.RecordIDs)}, nil
}

func (o *Object) reconcilePreparedPartLocked(ctx context.Context, op *preparedOperation) (WriteResult, bool, error) {
	entry := op.entry
	if entry.ObjectID != o.tree.Id() || o.signKey == nil {
		return WriteResult{}, false, migrationintent.ErrScope
	}
	if err := commitguard.CheckCurrentWrite(ctx, o.tree, o.signKey.GetPublic()); err != nil {
		return WriteResult{}, false, err
	}
	if err := o.checkPreparedPayloadLocked(ctx, entry); err != nil {
		return WriteResult{}, false, err
	}
	found, err := o.tree.Storage().Has(ctx, entry.ChangeID)
	if err != nil || !found {
		return WriteResult{}, false, err
	}
	stored, err := o.tree.Storage().Get(ctx, entry.ChangeID)
	if err != nil {
		return WriteResult{}, true, err
	}
	if stored.Id != entry.ChangeID || !bytes.Equal(stored.RawChange, entry.Raw) || stored.AddSeq == 0 {
		return WriteResult{}, true, migrationintent.ErrCorrupt
	}
	decoded, err := o.codec.Decode(entry.Payload)
	if err != nil {
		return WriteResult{}, true, err
	}
	decoded.ChangeId = stored.Id
	ids, err := crdt.ResolveRecordIds(decoded)
	if err != nil || len(ids) != len(decoded.Records) || len(ids) == 0 || len(ids) > 2048 || !slices.Equal(ids, entry.RecordIDs) {
		return WriteResult{}, true, migrationintent.ErrCorrupt
	}
	op.outcome = "committed"
	for i, id := range ids {
		row, err := o.ctrl.GuardLookup(ctx, decoded.Dataset, id)
		if err != nil {
			return WriteResult{}, true, err
		}
		if row == nil || row.Get(crdt.DeletedAtField) != nil {
			op.outcome = "committed_deleted"
			continue
		}
		modified := crdt.GetRecordVersion(row, "id") != crdt.VersionId(stored.OrderId) || !preparedSetsMatch(row, decoded.Records[i].Ops) || row.GetInt(crdt.AddSeqField) <= 0 || uint64(row.GetInt(crdt.AddSeqField)) != stored.AddSeq
		if modified && op.outcome != "committed_deleted" {
			op.outcome = "committed_modified"
		}
	}
	return WriteResult{ChangeId: stored.Id, VersionId: crdt.VersionId(stored.OrderId), RecordIds: ids}, true, nil
}
