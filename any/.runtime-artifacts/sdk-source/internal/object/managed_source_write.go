package object

import (
	"bytes"
	"context"
	"errors"
	"slices"

	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
)

type managedSourceContextKey struct{}
type managedSourceOperation struct {
	entry   *managedsource.Prepared
	journal *managedsource.Store
}

func managedSourceOperationFrom(ctx context.Context) *managedSourceOperation {
	value, _ := ctx.Value(managedSourceContextKey{}).(*managedSourceOperation)
	return value
}
func (o *Object) ManagedSourceWrite(ctx context.Context, ch crdt.Change, binding managedsource.Binding,
	stage string, parents []string, journal *managedsource.Store) (WriteResult, error) {
	if journal == nil || journal.Check(binding) != nil || o.tree == nil || !ch.NativeObjectPolicy ||
		ch.NativeDefinitionPolicy != "" || len(ch.Records) != 1 || len(parents) == 0 || len(parents) > 32 {
		return WriteResult{}, managedsource.ErrInvalid
	}
	entry := &managedsource.Prepared{Binding: binding, Stage: stage, ObjectID: o.tree.Id(), Parents: append([]string(nil), parents...)}
	stored, err := journal.LoadPrepared(ctx, binding, stage)
	if err == nil {
		if stored.ObjectID != o.tree.Id() || !structuralHistorySameSet(stored.Parents, parents) {
			return WriteResult{}, managedsource.ErrCollision
		}
		entry = stored
		ch.Timestamp = stored.Timestamp
	} else if !errors.Is(err, managedsource.ErrNotFound) {
		return WriteResult{}, err
	}
	ch.TraceIds = managedsource.TraceIDs(binding, stage)
	op := &managedSourceOperation{entry, journal}
	return o.localWriteIf(context.WithValue(ctx, managedSourceContextKey{}, op), ch, nil, nil, true)
}
func (o *Object) managedSourceRaw(entry *managedsource.Prepared) (*objecttree.Change, error) {
	if entry == nil || entry.Validate() != nil || entry.ObjectID != o.tree.Id() || o.signKey == nil ||
		entry.Binding.Identity.Scope.AccountID != o.signKey.GetPublic().Account() || entry.Binding.Identity.Scope.SpaceID != o.spaceId {
		return nil, managedsource.ErrScope
	}
	identity, full, err := managedsource.VerifyEnvelope(o.tree.Header(), &treechangeproto.RawTreeChangeWithId{Id: entry.ChangeID, RawChange: entry.Raw})
	if err != nil || identity != entry.Binding.Identity {
		return nil, managedsource.ErrCorrupt
	}
	if !bytes.Equal(full.Data, entry.Payload) || full.Timestamp != entry.Timestamp || !slices.Equal(full.PreviousIds, entry.Parents) {
		return nil, managedsource.ErrCorrupt
	}
	change, err := NewCodec().Decode(entry.Payload)
	if err != nil {
		return nil, err
	}
	if !slices.Equal(change.TraceIds, managedsource.TraceIDs(entry.Binding, entry.Stage)) || change.Dataset != full.DataType ||
		len(change.Records) != 1 || change.Records[0].Id != entry.RecordID {
		return nil, managedsource.ErrCorrupt
	}
	trace, err := sourceTraceFields(change.TraceIds)
	if err != nil {
		return nil, err
	}
	value, err := sourceEntryValue(&managedSourceHistoryEntry{trace: trace, full: full, change: change}, o.tree.Id(), identity.ProjectionID)
	if err != nil {
		return nil, err
	}
	expected := entry.Binding.Input.Paragraph
	if entry.Stage == "bootstrap" || entry.Stage == "title" {
		expected = entry.Binding.Input.Title
	}
	if value != expected {
		return nil, managedsource.ErrCorrupt
	}
	return full, nil
}
func (o *Object) reconcileManagedSourceLocked(ctx context.Context, op *managedSourceOperation) (WriteResult, bool, error) {
	snapshot, err := o.captureManagedSourceLocked(ctx, op.entry.Binding.Identity)
	if err != nil {
		return WriteResult{}, false, err
	}
	digest := managedsource.Hash(op.entry.Binding.Input.OperationID)
	var candidate *managedSourceHistoryEntry
	for _, entry := range snapshot.entries {
		if entry.trace["operation"] != digest {
			continue
		}
		if entry.trace["input"] != op.entry.Binding.Fingerprint {
			return WriteResult{}, false, managedsource.ErrCollision
		}
		if entry.trace["stage"] != op.entry.Stage {
			continue
		}
		if !slices.Equal(entry.change.TraceIds, managedsource.TraceIDs(op.entry.Binding, op.entry.Stage)) {
			return WriteResult{}, false, managedsource.ErrCorrupt
		}
		value, readErr := sourceEntryValue(entry, o.tree.Id(), snapshot.Identity.ProjectionID)
		expected := op.entry.Binding.Input.Paragraph
		if op.entry.Stage == "bootstrap" || op.entry.Stage == "title" {
			expected = op.entry.Binding.Input.Title
		}
		if readErr != nil || value != expected {
			return WriteResult{}, false, managedsource.ErrCorrupt
		}
		if candidate == nil || entry.full.Id < candidate.full.Id {
			candidate = entry
		}
	}
	if len(op.entry.Raw) > 0 {
		if _, err = o.managedSourceRaw(op.entry); err != nil {
			return WriteResult{}, false, err
		}
		found, readErr := o.tree.Storage().Has(ctx, op.entry.ChangeID)
		if readErr != nil {
			return WriteResult{}, false, readErr
		}
		if found {
			actual, readErr := o.tree.Storage().Get(ctx, op.entry.ChangeID)
			if readErr != nil || !bytes.Equal(actual.RawChange, op.entry.Raw) || actual.AddSeq == 0 {
				return WriteResult{}, false, managedsource.ErrCorrupt
			}
			candidate = snapshot.entries[op.entry.ChangeID]
			if candidate == nil {
				return WriteResult{}, false, managedsource.ErrUnknown
			}
		}
	}
	if candidate == nil {
		return WriteResult{}, false, nil
	}
	return WriteResult{ChangeId: candidate.full.Id, VersionId: candidate.version, RecordIds: []string{candidate.change.Records[0].Id}}, true, nil
}
func (o *Object) managedSourceFenceLocked(ctx context.Context, view crdt.LocalReadView, entry *managedsource.Prepared) error {
	snapshot, err := o.captureManagedSourceLocked(ctx, entry.Binding.Identity)
	if err != nil {
		return err
	}
	if snapshot.HasOtherPending(entry.Binding) {
		return managedsource.ErrUnknown
	}
	if !structuralHistorySameSet(snapshot.Heads, entry.Parents) {
		return managedsource.ErrObsolete
	}
	input := entry.Binding.Input
	switch entry.Stage {
	case "bootstrap":
		if input.Previous != nil || !slices.Equal(entry.Parents, []string{o.tree.Id()}) || snapshot.ObjectRow != nil || snapshot.Projection != nil {
			return managedsource.ErrConflict
		}
	case "projection":
		if input.Previous != nil || len(entry.Parents) != 1 || snapshot.Projection != nil {
			return managedsource.ErrConflict
		}
		parent := snapshot.entries[entry.Parents[0]]
		if parent == nil || parent.trace["stage"] != "bootstrap" || parent.trace["input"] != entry.Binding.Fingerprint ||
			parent.trace["operation"] != managedsource.Hash(input.OperationID) {
			return managedsource.ErrUnknown
		}
	case "title":
		if input.Previous == nil || !snapshot.HasBootstrap || snapshot.Revision != input.Previous.Revision ||
			!sourceProjectionEditable(snapshot) {
			return managedsource.ErrConflict
		}
	case "update":
		if input.Previous == nil || !snapshot.HasBootstrap || len(entry.Parents) != 1 || !sourceProjectionEditable(snapshot) {
			return managedsource.ErrConflict
		}
		parent := snapshot.entries[entry.Parents[0]]
		if parent == nil || parent.trace["stage"] != "title" || parent.trace["input"] != entry.Binding.Fingerprint ||
			parent.trace["operation"] != managedsource.Hash(input.OperationID) {
			return managedsource.ErrUnknown
		}
	default:
		return managedsource.ErrInvalid
	}
	if len(entry.Raw) > 0 {
		full, readErr := o.managedSourceRaw(entry)
		if readErr != nil {
			return readErr
		}
		fence, ok := view.(preparedDependencyView)
		if !ok || !sameDependencyHeads(fence.PreparedHeads(), entry.Dependencies) {
			return managedsource.ErrObsolete
		}
		acl := o.tree.AclList()
		acl.RLock()
		defer acl.RUnlock()
		if full.AclHeadId != acl.Head().Id {
			return managedsource.ErrObsolete
		}
	}
	return nil
}
func (o *Object) managedSourceValidatorLocked(ctx context.Context, ch crdt.Change, payload []byte, view crdt.LocalReadView, op *managedSourceOperation) (objecttree.ChangeValidator, error) {
	fence, ok := view.(preparedDependencyView)
	if !ok {
		return nil, commitguard.ErrNativeCommitGuard
	}
	if err := o.managedSourceFenceLocked(ctx, view, op.entry); err != nil {
		return nil, err
	}
	if len(op.entry.Raw) > 0 && (!bytes.Equal(op.entry.Payload, payload) || op.entry.Timestamp != ch.Timestamp) {
		return nil, managedsource.ErrObsolete
	}
	return func(storage objecttree.StorageChange) error {
		if err := ctx.Err(); err != nil {
			return err
		}
		if !structuralHistorySameSet(storage.PrevIds, op.entry.Parents) {
			return managedsource.ErrObsolete
		}
		copy := *op.entry
		copy.ChangeID, copy.Raw, copy.Payload = storage.Id, bytes.Clone(storage.RawChange), bytes.Clone(payload)
		copy.Timestamp = ch.Timestamp
		copy.Parents = append([]string(nil), storage.PrevIds...)
		copy.Dependencies = fence.PreparedHeads()
		if len(ch.Records) != 1 || ch.Records[0].Id == "" {
			return managedsource.ErrCorrupt
		}
		copy.RecordID = ch.Records[0].Id
		if _, err := o.managedSourceRaw(&copy); err != nil {
			return err
		}
		if err := op.journal.ReservePrepared(ctx, &copy); err != nil {
			return err
		}
		op.entry = &copy
		return nil
	}, nil
}
