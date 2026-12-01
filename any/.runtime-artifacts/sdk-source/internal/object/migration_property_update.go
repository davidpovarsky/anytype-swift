package object

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"slices"
	"strings"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-store/v2/anyenc/anyencutil"
	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
)

type propertyUpdateShape struct {
	ObjectID         string                     `json:"objectId"`
	OwnerID          string                     `json:"ownerId"`
	Patch            map[string]json.RawMessage `json:"patch"`
	ExpectedApplySeq uint64                     `json:"expectedApplySeq"`
}

func propertyUpdateOperationValid(ch crdt.Change, e *migrationintent.Prepared) (propertyUpdateShape, error) {
	var spec propertyUpdateShape
	if e == nil || e.Kind != migrationintent.PropertyUpdate || e.Stage != migrationintent.PropertiesUpdateStage ||
		json.Unmarshal(e.Spec, &spec) != nil || spec.ObjectID == "" || spec.OwnerID == "" || spec.ExpectedApplySeq == 0 ||
		len(spec.Patch) == 0 || len(spec.Patch) > 128 || ch.Dataset != "objects" || !ch.NativeObjectPolicy ||
		ch.NativeDefinitionPolicy != "" || ch.NativeConditionalNoop || len(ch.Records) != 1 ||
		ch.Records[0].Id != spec.ObjectID || ch.Records[0].Upsert || len(ch.Records[0].Ops) != 1 {
		return spec, crdt.ErrValidation
	}
	op := ch.Records[0].Ops[0]
	if op.Type != crdt.OpSet || len(op.Path) != 0 || op.Payload == nil {
		return spec, crdt.ErrValidation
	}
	fields, err := op.Payload.Object()
	if err != nil {
		return spec, crdt.ErrValidation
	}
	count := 0
	valid := true
	fields.Visit(func(key []byte, v *anyenc.Value) {
		count++
		name, ok := strings.CutPrefix(string(key), spec.OwnerID+".")
		raw, exists := spec.Patch[name]
		if !ok || !exists || name == "" || strings.Contains(name, ".") || bytes.Equal(bytes.TrimSpace(raw), []byte("null")) {
			valid = false
			return
		}
		expected, err := anyenc.ParseJson(string(raw))
		if err != nil || !anyencutil.Equal(expected, v) {
			valid = false
		}
	})
	if !valid || count != len(spec.Patch) {
		return spec, crdt.ErrValidation
	}
	return spec, nil
}

func (o *Object) PrepareMigrationPropertyUpdate(ctx context.Context, ch crdt.Change, e *migrationintent.Prepared, j *migrationintent.Store) (*migrationintent.Prepared, error) {
	spec, err := propertyUpdateOperationValid(ch, e)
	if err != nil || j == nil || spec.ObjectID != o.Id() {
		return nil, crdt.ErrValidation
	}
	op := &preparedOperation{entry: e, journal: j, propertyUpdate: true}
	_, err = o.localWriteIf(context.WithValue(ctx, migrationContextKey{}, op), ch, nil, &spec.ExpectedApplySeq, true)
	if err != nil {
		return nil, err
	}
	if op.entry.ChangeID == "" || len(op.entry.Raw) == 0 {
		return nil, migrationintent.ErrCorrupt
	}
	return op.entry, nil
}
func (o *Object) CommitMigrationPropertyUpdate(ctx context.Context, ch crdt.Change, e *migrationintent.Prepared) (WriteResult, string, error) {
	spec, err := propertyUpdateOperationValid(ch, e)
	if err != nil || spec.ObjectID != o.Id() {
		return WriteResult{}, "", crdt.ErrValidation
	}
	op := &preparedOperation{entry: e, commit: true, propertyUpdate: true}
	ch.Timestamp = e.Timestamp
	r, err := o.localWriteIf(context.WithValue(ctx, migrationContextKey{}, op), ch, nil, &spec.ExpectedApplySeq, true)
	return r, op.outcome, err
}

// This route updates an existing row. It compares only the explicitly requested
// fields and their native versions, never the creation stamp or the whole-row
// delivery sequence. Later writes to unrelated fields remain independently valid.
func (o *Object) reconcilePreparedPropertyUpdateLocked(ctx context.Context, op *preparedOperation) (WriteResult, bool, error) {
	e := op.entry
	if e.ObjectID != o.tree.Id() || o.signKey == nil {
		return WriteResult{}, false, migrationintent.ErrScope
	}
	if err := commitguard.CheckCurrentWrite(ctx, o.tree, o.signKey.GetPublic()); err != nil {
		return WriteResult{}, false, err
	}
	if err := o.checkPreparedPayloadLocked(ctx, e); err != nil {
		return WriteResult{}, false, err
	}
	found, err := o.tree.Storage().Has(ctx, e.ChangeID)
	if err != nil || !found {
		return WriteResult{}, false, err
	}
	stored, err := o.tree.Storage().Get(ctx, e.ChangeID)
	if err != nil {
		return WriteResult{}, true, err
	}
	if stored.Id != e.ChangeID || !bytes.Equal(stored.RawChange, e.Raw) || stored.AddSeq == 0 {
		return WriteResult{}, true, migrationintent.ErrCorrupt
	}
	ch, err := NewCodec().Decode(e.Payload)
	if err != nil {
		return WriteResult{}, true, err
	}
	ch.NativeObjectPolicy = true
	if _, err = propertyUpdateOperationValid(ch, e); err != nil {
		return WriteResult{}, true, migrationintent.ErrCorrupt
	}
	if !slices.Equal(e.RecordIDs, []string{e.ObjectID}) {
		return WriteResult{}, true, migrationintent.ErrCorrupt
	}
	row, err := o.ctrl.GuardLookup(ctx, ch.Dataset, e.ObjectID)
	if err != nil {
		return WriteResult{}, true, err
	}
	op.outcome = "committed"
	if row == nil || row.Get(crdt.DeletedAtField) != nil {
		op.outcome = "committed_deleted"
	} else if !preparedSetsMatch(row, ch.Records[0].Ops) || !preparedSetVersionsMatch(row, ch.Records[0].Ops, crdt.VersionId(stored.OrderId)) {
		op.outcome = "committed_modified"
	}
	return WriteResult{ChangeId: stored.Id, VersionId: crdt.VersionId(stored.OrderId), RecordIds: slices.Clone(e.RecordIDs)}, true, nil
}

func validatePropertyUpdateCurrent(view crdt.LocalReadView, ch *crdt.Change) error {
	policy, ok := view.(crdt.NativeObjectPolicyView)
	if !ok {
		return commitguard.ErrNativeCommitGuard
	}
	if err := policy.ValidateNativeObjectChange(ch); err != nil {
		return err
	}
	// A known signed update is reconciled before ordinary write preflight.
	// Its old field value can remain as readable orphan data after a type or
	// collection membership change. Recheck the requested namespace against
	// the same locked current object row before reporting it as committed.
	if len(ch.NativeDefinitionOwners) != 1 || len(ch.Records) != 1 {
		return commitguard.ErrNativeCommitGuard
	}
	id := ch.Records[0].Id
	row, err := view.Lookup(id, ch.Dataset, id)
	if err != nil {
		return err
	}
	if row == nil || row.Get(crdt.DeletedAtField) != nil {
		return crdt.ErrValidation
	}
	owner := ch.NativeDefinitionOwners[0]
	if owner == "" {
		return commitguard.ErrNativeCommitGuard
	}
	if owner != "any" && owner != row.GetString("any", "type") {
		member := false
		for _, value := range row.GetArray("any", "collections") {
			if value.Type() == anyenc.TypeString && value.GetString() == owner {
				member = true
				break
			}
		}
		if !member {
			return crdt.ErrValidation
		}
	}
	if ch.NativeDefinitionValidation == nil {
		return commitguard.ErrNativeCommitGuard
	}
	return ch.NativeDefinitionValidation()
}
func reconcilePropertyUpdateCurrent(ctx context.Context, view crdt.LocalReadView, ch *crdt.Change, op *preparedOperation) error {
	if !op.propertyUpdate || op.outcome != "committed" {
		return nil
	}
	if err := validatePropertyUpdateCurrent(view, ch); err != nil {
		if ctx.Err() != nil {
			return ctx.Err()
		}
		if !errors.Is(err, crdt.ErrValidation) {
			return err
		}
		op.outcome = "committed_modified"
	}
	return nil
}

func (o *Object) MigrationPropertyUpdateStatus(ctx context.Context, ch crdt.Change, e *migrationintent.Prepared) (WriteResult, string, error) {
	spec, err := propertyUpdateOperationValid(ch, e)
	if err != nil || spec.ObjectID != o.Id() {
		return WriteResult{}, "", crdt.ErrValidation
	}
	if o.tree == nil || o.lockLocalWrite == nil {
		return WriteResult{}, "", commitguard.ErrNativeCommitGuard
	}
	view, unlock, err := o.lockLocalWrite(ctx, o, &ch)
	if err != nil {
		return WriteResult{}, "", err
	}
	defer unlock()
	if err = o.GuardReadyLocked(ctx); err != nil {
		return WriteResult{}, "", err
	}
	op := &preparedOperation{entry: e, commit: true, propertyUpdate: true}
	r, found, err := o.reconcilePreparedPropertyUpdateLocked(ctx, op)
	if err != nil {
		return r, "", err
	}
	if found {
		if err = reconcilePropertyUpdateCurrent(ctx, view, &ch, op); err != nil {
			return r, "", err
		}
		return r, op.outcome, nil
	}
	if err = o.preparedFenceLocked(ctx, view, op); err != nil {
		if op.outcome == "obsolete" {
			return r, "obsolete", nil
		}
		return r, "", err
	}
	matches, err := o.ctrl.ObjectApplySeqMatches(ctx, spec.ExpectedApplySeq)
	if err != nil {
		return r, "", err
	}
	if !matches {
		return r, "obsolete", nil
	}
	if err = validatePropertyUpdateCurrent(view, &ch); err != nil {
		if ctx.Err() != nil {
			return r, "", ctx.Err()
		}
		if errors.Is(err, crdt.ErrValidation) {
			return r, "obsolete", nil
		}
		return r, "", err
	}
	return r, "prepared", nil
}
