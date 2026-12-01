package spaceimpl

import (
	"context"
	"encoding/json"
	"errors"
	"maps"
	"slices"
	"strings"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/internal/properties"
	"github.com/anyproto/any-sync-sdk/internal/schema"
	"github.com/anyproto/any-sync-sdk/space"
)

var _ space.PreparedImmutableRecordService = (*objectService)(nil)

func (o *objectService) MigrationImmutableRecordCapabilities(ctx context.Context) (space.MigrationImmutableRecordCapabilities, error) {
	j, err := o.parent.store.MigrationJournal(ctx)
	if err != nil {
		return space.MigrationImmutableRecordCapabilities{}, err
	}
	id := j.Identity()
	return space.MigrationImmutableRecordCapabilities{Contract: space.PreparedImmutableRecordContract, StoreID: id.StoreID, AccountID: id.AccountID, SpaceID: id.SpaceID, ImmutableRecord: 1, MaxFields: 128, NetworkVerified: false}, nil
}

// These are enforced native declarations, not descriptive x-format claims.
// Mutability/delete/id policy are pinned by the original runtime dataset
// handler. Derived creator/time stamps remain native-only and cannot be input.
func immutableRecordDeclaration(decl schema.Dataset) bool {
	decl = decl.Normalized()
	if decl.Dynamic || decl.DeleteBy != schema.DeleteByNone || decl.IdRule != schema.IdAuto || len(decl.Fields) == 0 || len(decl.Fields) > 128 {
		return false
	}
	seen := map[string]bool{}
	for _, f := range decl.Fields {
		if f.Id == "" || len(f.Id) > 256 || strings.ContainsAny(f.Id, ".\x00") || seen[f.Id] || f.Additive || f.MutableBy != schema.MutableNever || f.Schema == nil {
			return false
		}
		seen[f.Id] = true
		switch f.Stamp {
		case schema.StampNone:
			if f.Scope != schema.ScopeSynced {
				return false
			}
		case schema.StampCreator, schema.StampCreateTime:
			if f.Scope != schema.ScopeDerived || f.Required {
				return false
			}
		default:
			return false
		}
	}
	return true
}

func (o *objectService) immutableDataset(owner, dataset string) (schema.Dataset, []byte, error) {
	if owner == "" || len(owner) > 256 || strings.ContainsAny(owner, ".\x00") || properties.IsMetaType(owner) ||
		len(dataset) > 512 || !strings.HasPrefix(dataset, owner+"_") {
		return schema.Dataset{}, nil, migrationintent.ErrScope
	}
	for _, named := range o.parent.store.Schemas() {
		if named.Name != dataset {
			continue
		}
		decl := named.Schema.Normalized()
		if named.Module != space.RecordsModule || named.Shared || len(named.Owners) != 1 || named.Owners[0] != owner || !immutableRecordDeclaration(decl) {
			return schema.Dataset{}, nil, migrationintent.ErrScope
		}
		raw, err := json.Marshal(decl)
		return decl, raw, err
	}
	return schema.Dataset{}, nil, migrationintent.ErrNotFound
}

func (o *objectService) MigrationImmutableRecordSchema(ctx context.Context, owner, dataset string) (space.MigrationImmutableRecordSchema, error) {
	if _, err := o.parent.types.Get(ctx, owner); err != nil {
		return space.MigrationImmutableRecordSchema{}, err
	}
	_, raw, err := o.immutableDataset(owner, dataset)
	if err != nil {
		return space.MigrationImmutableRecordSchema{}, err
	}
	return space.MigrationImmutableRecordSchema{Contract: space.PreparedImmutableRecordContract, OwnerTypeID: owner, Dataset: dataset, SchemaSHA256: migrationintent.Digest(raw), Schema: raw}, nil
}

func validImmutableRecordSpec(s space.MigrationImmutableRecordSpec) bool {
	if s.ObjectID == "" || len(s.ObjectID) > 256 || strings.ContainsRune(s.ObjectID, '\x00') ||
		!migrationintent.ValidID(s.SchemaSHA256) || len(s.Values) == 0 || len(s.Values) > 128 {
		return false
	}
	for key := range s.Values {
		if key == "" || len(key) > 256 || strings.ContainsAny(key, ".\x00") {
			return false
		}
	}
	return true
}

func immutableRecordSpec(e *migrationintent.Prepared) (space.MigrationImmutableRecordSpec, error) {
	var spec space.MigrationImmutableRecordSpec
	if e == nil || e.Kind != migrationintent.ImmutableRecord || e.Stage != migrationintent.ImmutableRecordStage ||
		decodeMigrationSpec(e.Spec, &spec) != nil || !validImmutableRecordSpec(spec) {
		return spec, migrationintent.ErrCorrupt
	}
	return spec, nil
}

func immutableRecordValues(decl schema.Dataset, values map[string]any) bool {
	fields := map[string]schema.Field{}
	for _, f := range decl.Fields {
		fields[f.Id] = f
		if f.Required {
			if _, present := values[f.Id]; !present {
				return false
			}
		}
	}
	for key := range values {
		f, exists := fields[key]
		if !exists || f.Scope != schema.ScopeSynced || f.Stamp != schema.StampNone {
			return false
		}
	}
	return true
}

func (o *objectService) immutableRecordChange(ctx context.Context, spec space.MigrationImmutableRecordSpec, e *migrationintent.Prepared) (crdt.Change, error) {
	if !validImmutableRecordSpec(spec) {
		return crdt.Change{}, crdt.ErrValidation
	}
	validate := func() error {
		decl, raw, err := o.immutableDataset(spec.OwnerTypeID, spec.Dataset)
		if err != nil {
			return err
		}
		if migrationintent.Digest(raw) != spec.SchemaSHA256 {
			return migrationintent.ErrObsolete
		}
		if !immutableRecordValues(decl, spec.Values) {
			return crdt.ErrValidation
		}
		return nil
	}
	if err := validate(); err != nil {
		return crdt.Change{}, err
	}
	if err := o.parent.checkDatasetMembership(ctx, spec.ObjectID, spec.Dataset); err != nil {
		return crdt.Change{}, err
	}
	version, err := o.parent.store.DataVersionFor(ctx, spec.Dataset)
	if err != nil {
		return crdt.Change{}, err
	}
	var ch crdt.Change
	if e != nil {
		if e.ObjectID != spec.ObjectID || e.Kind != migrationintent.ImmutableRecord {
			return crdt.Change{}, migrationintent.ErrCorrupt
		}
		// Reuse the exact originally signed map order and timestamp; never
		// allocate a new change while reconciling a lost acknowledgement.
		ch, err = object.NewCodec().Decode(e.Payload)
		if err != nil {
			return crdt.Change{}, err
		}
		if ch.Dataset != spec.Dataset || ch.DataVersion != version {
			return crdt.Change{}, migrationintent.ErrObsolete
		}
		if len(ch.Records) != 1 || ch.Records[0].Id != "" || !ch.Records[0].Upsert || len(ch.Records[0].Ops) != 1 ||
			ch.Records[0].Ops[0].Type != crdt.OpSet || len(ch.Records[0].Ops[0].Path) != 0 {
			return crdt.Change{}, migrationintent.ErrCorrupt
		}
	} else {
		arena := &anyenc.Arena{}
		value := arena.NewObject()
		for _, key := range slices.Sorted(maps.Keys(spec.Values)) {
			v, err := goToAnyenc(arena, spec.Values[key])
			if err != nil {
				return crdt.Change{}, err
			}
			value.Set(key, v)
		}
		ch = crdt.Change{Dataset: spec.Dataset, DataVersion: version, Records: []crdt.RecordChange{{Upsert: true, Ops: []crdt.Op{{Type: crdt.OpSet, Payload: value}}}}}
	}
	ch.NativeObjectPolicy = true
	ch.NativeDefinitionOwners = []string{spec.OwnerTypeID}
	// The actual native local-write lock catches up the object, membership and
	// owner tree before calling this validation and preparing/committing bytes.
	ch.NativeDefinitionValidation = validate
	return ch, nil
}

func immutableRecordReceipt(e *migrationintent.Prepared, outcome string) space.MigrationReceipt {
	stage := "immutable-record-prepared"
	if strings.HasPrefix(outcome, "committed") {
		stage = "complete"
	}
	r := receipt(e, stage, outcome)
	r.Contract = space.PreparedImmutableRecordContract
	return r
}

func (o *objectService) PrepareMigrationImmutableRecord(ctx context.Context, in space.MigrationInput, spec space.MigrationImmutableRecordSpec) (space.MigrationReceipt, error) {
	unlock := o.parent.store.LockMigration()
	defer unlock()
	if in.Contract != space.PreparedImmutableRecordContract || !validImmutableRecordSpec(spec) {
		return space.MigrationReceipt{}, migrationintent.ErrScope
	}
	j, err := o.parent.store.MigrationJournal(ctx)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	// The shared private ledger keeps cross-contract plan/entity/intent
	// collisions closed. The distinct native kind is in its fingerprint.
	in.Contract = migrationintent.Contract
	e, err := prepareEntry(j, in, migrationintent.ImmutableRecord, migrationintent.ImmutableRecordStage, spec)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	if old, err := j.Load(ctx, in.IntentID, migrationintent.ImmutableRecordStage); err == nil {
		if old.Binding != e.Binding || old.Fingerprint != e.Fingerprint {
			return space.MigrationReceipt{}, migrationintent.ErrCollision
		}
		return o.immutableRecordStatus(ctx, old)
	} else if !errors.Is(err, migrationintent.ErrNotFound) {
		return space.MigrationReceipt{}, err
	}
	normalized, err := immutableRecordSpec(e)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	ch, err := o.immutableRecordChange(ctx, normalized, nil)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	o.parent.store.EnsureDatasetRegistered(ctx, spec.ObjectID, spec.Dataset)
	obj, err := o.parent.store.Get(ctx, spec.ObjectID)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	e, err = obj.PrepareMigration(ctx, ch, e, j)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	return immutableRecordReceipt(e, "prepared"), nil
}

func (o *objectService) MigrationImmutableRecordStatus(ctx context.Context, intentID string) (space.MigrationReceipt, error) {
	unlock := o.parent.store.LockMigration()
	defer unlock()
	j, err := o.parent.store.MigrationJournal(ctx)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	e, err := j.Load(ctx, intentID, migrationintent.ImmutableRecordStage)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	return o.immutableRecordStatus(ctx, e)
}

func (o *objectService) immutableRecordStatus(ctx context.Context, e *migrationintent.Prepared) (space.MigrationReceipt, error) {
	spec, err := immutableRecordSpec(e)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	head, err := o.parent.store.TreeEntry(ctx, e.ObjectID)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	if head.Deleted {
		return immutableRecordReceipt(e, "obsolete"), nil
	}
	if _, err = o.immutableRecordChange(ctx, spec, e); err != nil {
		if errors.Is(err, migrationintent.ErrObsolete) {
			return immutableRecordReceipt(e, "obsolete"), nil
		}
		return space.MigrationReceipt{}, err
	}
	o.parent.store.EnsureDatasetRegistered(ctx, spec.ObjectID, spec.Dataset)
	obj, err := o.parent.store.Get(ctx, e.ObjectID)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	_, outcome, err := obj.MigrationStatus(ctx, e)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	return immutableRecordReceipt(e, outcome), nil
}

func (o *objectService) CommitMigrationImmutableRecord(ctx context.Context, in space.MigrationCommit) (space.MigrationReceipt, error) {
	unlock := o.parent.store.LockMigration()
	defer unlock()
	j, err := o.parent.store.MigrationJournal(ctx)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	e, err := j.Load(ctx, in.IntentID, migrationintent.ImmutableRecordStage)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	if in.Contract != space.PreparedImmutableRecordContract || in.StoreID != e.Binding.StoreID || in.PlanID != e.Binding.PlanID ||
		in.PlanSHA256 != e.Binding.PlanSHA256 || in.Fingerprint != e.Fingerprint {
		return space.MigrationReceipt{}, migrationintent.ErrCollision
	}
	status, err := o.immutableRecordStatus(ctx, e)
	if err != nil || status.Outcome != "prepared" {
		return status, err
	}
	if err = j.EnsureDurable(ctx); err != nil {
		return space.MigrationReceipt{}, err
	}
	spec, err := immutableRecordSpec(e)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	ch, err := o.immutableRecordChange(ctx, spec, e)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	obj, err := o.parent.store.Get(ctx, e.ObjectID)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	_, outcome, err := obj.CommitMigration(ctx, ch, e)
	if errors.Is(err, migrationintent.ErrObsolete) || outcome == "obsolete" {
		return immutableRecordReceipt(e, "obsolete"), nil
	}
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	return o.immutableRecordStatus(ctx, e)
}
