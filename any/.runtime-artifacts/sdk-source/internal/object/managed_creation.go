package object

import (
	"bytes"
	"context"
	"errors"
	"slices"

	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/managedintent"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
)

type managedCreationContextKey struct{}
type managedCreationOperation struct {
	entry   *managedintent.Prepared
	journal *managedintent.Store
	parent  string
	outcome string
}

func managedCreationOperationFrom(ctx context.Context) *managedCreationOperation {
	value, _ := ctx.Value(managedCreationContextKey{}).(*managedCreationOperation)
	return value
}

// This private operation uses the ordinary native policy and managed append
// guard. It never grants raw/prepared-migration admission.
func (o *Object) ManagedCreationWrite(ctx context.Context, ch crdt.Change, root *managedintent.Prepared,
	stage, parent string, journal *managedintent.Store) (WriteResult, string, error) {
	if root == nil || root.Stage != "root" || journal == nil || journal.Check(root.Binding) != nil ||
		!ch.NativeObjectPolicy || ch.NativeDefinitionPolicy != "" || len(ch.Records) != 1 || !ch.Records[0].Upsert ||
		(stage != "bootstrap" && stage != "paragraph") || parent == "" {
		return WriteResult{}, "", managedintent.ErrInvalid
	}
	if (stage == "bootstrap" && (ch.Dataset != "objects" || ch.Records[0].Id != root.ObjectID || parent != root.ObjectID)) ||
		(stage == "paragraph" && (ch.Dataset != "editor_blocks" || ch.Records[0].Id != "")) {
		return WriteResult{}, "", managedintent.ErrInvalid
	}
	entry := &managedintent.Prepared{Binding: root.Binding, Stage: stage, ObjectID: root.ObjectID, ParentID: parent}
	stored, err := journal.Load(ctx, root.Binding.LogicalID, stage)
	if err == nil {
		if stored.Binding != root.Binding || stored.ObjectID != root.ObjectID || stored.ParentID != parent {
			return WriteResult{}, "", managedintent.ErrCollision
		}
		entry = stored
		ch.Timestamp = stored.Timestamp
	} else if !errors.Is(err, managedintent.ErrNotFound) {
		return WriteResult{}, "", err
	}
	op := &managedCreationOperation{entry: entry, journal: journal, parent: parent}
	result, err := o.localWriteIf(context.WithValue(ctx, managedCreationContextKey{}, op), ch, nil, nil, true)
	return result, op.outcome, err
}
func (o *Object) managedCreationRaw(entry *managedintent.Prepared) (*objecttree.Change, error) {
	if entry == nil || entry.ObjectID != o.tree.Id() || o.signKey == nil ||
		entry.Binding.AccountID != o.signKey.GetPublic().Account() || entry.Binding.SpaceID != o.spaceId {
		return nil, managedintent.ErrScope
	}
	if _, err := managedintent.VerifyRoot(o.tree.Header(), entry.Binding); err != nil {
		return nil, err
	}
	raw := &treechangeproto.RawTreeChangeWithId{Id: entry.ChangeID, RawChange: entry.Raw}
	full, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), o.tree.Header()).Unmarshall(raw, true)
	if err != nil {
		return nil, err
	}
	dataset := "objects"
	if entry.Stage == "paragraph" {
		dataset = "editor_blocks"
	} else if entry.Stage != "bootstrap" {
		return nil, managedintent.ErrCorrupt
	}
	if full.Identity == nil || !full.Identity.Equals(o.signKey.GetPublic()) || full.IsDerived || full.IsSnapshot ||
		full.ReadKeyId != "" || full.DataType != dataset || !bytes.Equal(full.Data, entry.Payload) ||
		full.Timestamp != entry.Timestamp || len(full.PreviousIds) != 1 || full.PreviousIds[0] != entry.ParentID {
		return nil, managedintent.ErrCorrupt
	}
	return full, nil
}
func (o *Object) managedCreationFenceLocked(ctx context.Context, view crdt.LocalReadView, entry *managedintent.Prepared) error {
	if o.signKey == nil {
		return commitguard.ErrNativeCommitGuard
	}
	if err := commitguard.CheckCurrentWrite(ctx, o.tree, o.signKey.GetPublic()); err != nil {
		return err
	}
	if _, err := managedintent.VerifyRoot(o.tree.Header(), entry.Binding); err != nil {
		return err
	}
	heads := o.tree.Heads()
	if len(heads) != 1 || heads[0] != entry.ParentID {
		return managedintent.ErrObsolete
	}
	if len(entry.Raw) == 0 {
		return nil
	}
	full, err := o.managedCreationRaw(entry)
	if err != nil {
		return err
	}
	fence, ok := view.(preparedDependencyView)
	if !ok || !sameDependencyHeads(fence.PreparedHeads(), entry.Dependencies) || full.SnapshotId != o.tree.Root().Id {
		return managedintent.ErrObsolete
	}
	acl := o.tree.AclList()
	acl.RLock()
	defer acl.RUnlock()
	if err := ctx.Err(); err != nil {
		return err
	}
	if full.AclHeadId != acl.Head().Id {
		return managedintent.ErrObsolete
	}
	return nil
}

// Reconcile exact durable history BEFORE state-dependent create preflight.
// Existing edits or tombstones are outcomes, never permission to reapply input.
func (o *Object) reconcileManagedCreationLocked(ctx context.Context, op *managedCreationOperation) (WriteResult, bool, error) {
	entry := op.entry
	if o.signKey == nil {
		return WriteResult{}, false, commitguard.ErrNativeCommitGuard
	}
	if err := commitguard.CheckCurrentWrite(ctx, o.tree, o.signKey.GetPublic()); err != nil {
		return WriteResult{}, false, err
	}
	if _, err := managedintent.VerifyRoot(o.tree.Header(), entry.Binding); err != nil {
		return WriteResult{}, false, err
	}
	if len(entry.Raw) == 0 {
		return WriteResult{}, false, nil
	}
	if _, err := o.managedCreationRaw(entry); err != nil {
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
	if stored.Id != entry.ChangeID || stored.AddSeq == 0 || !bytes.Equal(stored.RawChange, entry.Raw) {
		return WriteResult{}, true, managedintent.ErrCorrupt
	}
	decoded, err := o.codec.Decode(entry.Payload)
	if err != nil {
		return WriteResult{}, true, err
	}
	decoded.ChangeId = stored.Id
	ids, err := crdt.ResolveRecordIds(decoded)
	if err != nil || len(ids) != 1 || len(decoded.Records) != 1 || !slices.Equal(ids, entry.RecordIDs) {
		return WriteResult{}, true, managedintent.ErrCorrupt
	}
	row, err := o.ctrl.GuardLookup(ctx, decoded.Dataset, ids[0])
	if err != nil {
		return WriteResult{}, true, err
	}
	op.outcome = "committed"
	if row == nil || row.Get(crdt.DeletedAtField) != nil {
		op.outcome = "committed_deleted"
	} else if !preparedSetsMatch(row, decoded.Records[0].Ops) ||
		(decoded.Dataset == "objects" && !preparedSetVersionsMatch(row, decoded.Records[0].Ops, crdt.VersionId(stored.OrderId))) ||
		(decoded.Dataset != "objects" && (crdt.GetRecordVersion(row, "id") != crdt.VersionId(stored.OrderId) ||
			row.GetInt(crdt.AddSeqField) <= 0 || uint64(row.GetInt(crdt.AddSeqField)) != stored.AddSeq)) {
		op.outcome = "committed_modified"
	}
	return WriteResult{ChangeId: stored.Id, VersionId: crdt.VersionId(stored.OrderId), RecordIds: ids}, true, nil
}
func (o *Object) managedCreationValidatorLocked(ctx context.Context, ch crdt.Change, payload []byte, view crdt.LocalReadView, op *managedCreationOperation) (objecttree.ChangeValidator, error) {
	fence, ok := view.(preparedDependencyView)
	if !ok {
		return nil, commitguard.ErrNativeCommitGuard
	}
	if err := o.managedCreationFenceLocked(ctx, view, op.entry); err != nil {
		return nil, err
	}
	if len(op.entry.Raw) != 0 && (!bytes.Equal(op.entry.Payload, payload) || op.entry.Timestamp != ch.Timestamp) {
		return nil, managedintent.ErrObsolete
	}
	return func(storage objecttree.StorageChange) error {
		if err := ctx.Err(); err != nil {
			return err
		}
		if len(storage.PrevIds) != 1 || storage.PrevIds[0] != op.parent {
			return managedintent.ErrObsolete
		}
		copy := *op.entry
		copy.ChangeID, copy.Raw, copy.Payload = storage.Id, bytes.Clone(storage.RawChange), bytes.Clone(payload)
		copy.Timestamp = ch.Timestamp
		copy.Dependencies = fence.PreparedHeads()
		ch.ChangeId = storage.Id
		ids, err := crdt.ResolveRecordIds(ch)
		if err != nil || len(ids) != 1 {
			return managedintent.ErrCorrupt
		}
		copy.RecordIDs = slices.Clone(ids)
		if _, err = o.managedCreationRaw(&copy); err != nil {
			return err
		}
		row, err := o.ctrl.GuardLookup(ctx, ch.Dataset, ids[0])
		if err != nil {
			return err
		}
		if row != nil {
			return managedintent.ErrCollision
		}
		// Ensure the FIRST prepared envelope remains authoritative. A changed ACL,
		// timestamp, signature, parent or codec representation cannot replace it.
		reserved, err := op.journal.Reserve(ctx, &copy)
		if err != nil {
			return err
		}
		if reserved.ChangeID != copy.ChangeID || !bytes.Equal(reserved.Raw, copy.Raw) {
			return managedintent.ErrObsolete
		}
		op.entry = reserved
		op.outcome = "prepared"
		return nil
	}, nil
}

// ManagedCreationStatus does not reserve or append. Projection repair under
// GuardReady is allowed; only exact stored native history establishes success.
func (o *Object) ManagedCreationStatus(ctx context.Context, entry *managedintent.Prepared) (WriteResult, string, error) {
	if o.tree == nil {
		return WriteResult{}, "", ErrTreeNotSet
	}
	change, err := NewCodec().Decode(entry.Payload)
	if err != nil {
		return WriteResult{}, "", err
	}
	change.NativeObjectPolicy = true
	for id := range entry.Dependencies {
		if id != o.tree.Id() {
			change.NativeDefinitionOwners = append(change.NativeDefinitionOwners, id)
		}
	}
	if o.lockLocalWrite == nil {
		return WriteResult{}, "", commitguard.ErrNativeCommitGuard
	}
	view, unlock, err := o.lockLocalWrite(ctx, o, &change)
	if err != nil {
		return WriteResult{}, "", err
	}
	defer unlock()
	if err = o.GuardReadyLocked(ctx); err != nil {
		return WriteResult{}, "", err
	}
	op := &managedCreationOperation{entry: entry, parent: entry.ParentID}
	result, found, err := o.reconcileManagedCreationLocked(ctx, op)
	if err != nil {
		return result, "", err
	}
	if found {
		return result, op.outcome, nil
	}
	if err = o.managedCreationFenceLocked(ctx, view, entry); err != nil {
		if errors.Is(err, managedintent.ErrObsolete) {
			return result, "obsolete", nil
		}
		return result, "", err
	}
	return result, "prepared", nil
}

func (o *Object) ManagedCreationCanAdvance(ctx context.Context, root *managedintent.Prepared, parent string) (bool, error) {
	if o.tree == nil {
		return false, ErrTreeNotSet
	}
	o.tree.Lock()
	defer o.tree.Unlock()
	if err := o.GuardReadyLocked(ctx); err != nil {
		return false, err
	}
	entry := &managedintent.Prepared{Binding: root.Binding, ObjectID: root.ObjectID, ParentID: parent}
	err := o.managedCreationFenceLocked(ctx, nil, entry)
	if errors.Is(err, managedintent.ErrObsolete) {
		return false, nil
	}
	return err == nil, err
}
