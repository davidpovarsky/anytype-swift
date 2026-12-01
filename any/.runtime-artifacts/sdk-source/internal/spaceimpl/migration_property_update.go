package spaceimpl

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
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

var _ space.PreparedPropertyUpdateService = (*objectService)(nil)

func (o *objectService) MigrationPropertyUpdateCapabilities(ctx context.Context) (space.MigrationPropertyUpdateCapabilities, error) {
	j, err := o.parent.store.MigrationJournal(ctx)
	if err != nil {
		return space.MigrationPropertyUpdateCapabilities{}, err
	}
	id := j.Identity()
	return space.MigrationPropertyUpdateCapabilities{Contract: migrationintent.PropertyUpdateContract, StoreID: id.StoreID, AccountID: id.AccountID, SpaceID: id.SpaceID, PropertyUpdate: 1, MaxPatchKeys: 128, NetworkVerified: false}, nil
}
func validPropertyUpdateSpec(s space.MigrationPropertyUpdateSpec) bool {
	if s.ObjectID == "" || len(s.ObjectID) > 256 || s.OwnerID == "" || len(s.OwnerID) > 256 || strings.ContainsAny(s.OwnerID, ".\x00") ||
		(properties.IsMetaType(s.OwnerID) && s.OwnerID != "any") || s.ExpectedApplySeq == 0 || len(s.Patch) == 0 || len(s.Patch) > 128 {
		return false
	}
	for key, val := range s.Patch {
		if key == "" || len(key) > 256 || strings.ContainsAny(key, ".\x00") || val == nil {
			return false
		}
		// Definition membership and source templates belong to separate native
		// creation contracts. A migration field patch cannot change their meaning.
		if s.OwnerID == "any" && (key == "type" || key == "collections" || key == "template") {
			return false
		}
	}
	return true
}
func propertyUpdateSpec(e *migrationintent.Prepared) (space.MigrationPropertyUpdateSpec, error) {
	var spec space.MigrationPropertyUpdateSpec
	if e == nil || e.Kind != migrationintent.PropertyUpdate || json.Unmarshal(e.Spec, &spec) != nil || !validPropertyUpdateSpec(spec) {
		return spec, migrationintent.ErrCorrupt
	}
	return spec, nil
}
func propertyUpdateEntry(j *migrationintent.Store, in space.MigrationInput, spec space.MigrationPropertyUpdateSpec) (*migrationintent.Prepared, error) {
	if in.Contract != migrationintent.PropertyUpdateContract || in.SpecSHA256 != migrationintent.Digest(in.SourceSpec) || !validPropertyUpdateSpec(spec) {
		return nil, migrationintent.ErrScope
	}
	id := j.Identity()
	b := migrationintent.Binding{StoreID: in.StoreID, AccountID: id.AccountID, SpaceID: id.SpaceID, PlanID: in.PlanID, PlanSHA256: in.PlanSHA256, IntentID: in.IntentID, SourceKey: in.SourceKey}
	raw, err := json.Marshal(spec)
	if err != nil {
		return nil, err
	}
	fp, err := j.PropertyUpdateFingerprint(b, raw, in.SourceSpec)
	if err != nil {
		return nil, err
	}
	return &migrationintent.Prepared{Binding: b, Kind: migrationintent.PropertyUpdate, Stage: migrationintent.PropertiesUpdateStage, Spec: raw, SourceSpec: slices.Clone(in.SourceSpec), SpecSHA256: in.SpecSHA256, Fingerprint: fp}, nil
}

func (o *objectService) propertyUpdateChange(ctx context.Context, spec space.MigrationPropertyUpdateSpec, e *migrationintent.Prepared, validate space.MigrationPropertyValidator) (crdt.Change, error) {
	if !validPropertyUpdateSpec(spec) {
		return crdt.Change{}, crdt.ErrValidation
	}
	var ch crdt.Change
	var err error
	if e != nil {
		// Reuse original encoded native operations. Rebuilding maps could change
		// payload order and would break the immutable signed-change identity.
		ch, err = object.NewCodec().Decode(e.Payload)
		if err != nil {
			return ch, err
		}
	} else {
		a := &anyenc.Arena{}
		sets := a.NewObject()
		for _, key := range slices.Sorted(maps.Keys(spec.Patch)) {
			v, err := goToAnyenc(a, spec.Patch[key])
			if err != nil {
				return crdt.Change{}, err
			}
			sets.Set(spec.OwnerID+"."+key, v)
		}
		version, err := dataVersionForType(ctx, o.parent.store.Registry(), spec.OwnerID)
		if err != nil {
			return crdt.Change{}, err
		}
		ch = crdt.Change{Dataset: properties.Dataset, DataVersion: version, Records: []crdt.RecordChange{{Id: spec.ObjectID, Ops: []crdt.Op{{Type: crdt.OpSet, Payload: sets}}}}}
	}
	ch.NativeObjectPolicy = true
	ch.NativeDefinitionOwners = []string{spec.OwnerID}
	ch.NativeDefinitionValidation = func() error {
		// Executed while current native owner + membership trees are locked.
		route, props, err := resolveRoute(o.parent.store.Registry(), spec.OwnerID, spec.Patch)
		if err != nil {
			return fmt.Errorf("%w: property route: %v", crdt.ErrValidation, err)
		}
		if route != schema.ScopeSynced {
			return fmt.Errorf("%w: synced property patch required", crdt.ErrValidation)
		}
		if err = validateRoutedPatch(spec.OwnerID, spec.Patch, props, route); err != nil {
			return fmt.Errorf("%w: property schema: %v", crdt.ErrValidation, err)
		}
		if validate != nil {
			defs, err := o.parent.types.Properties(ctx, spec.OwnerID)
			if err != nil {
				return err
			}
			if err = validate(spec.OwnerID, spec.Patch, defs); err != nil {
				return fmt.Errorf("%w: property descriptor: %v", crdt.ErrValidation, err)
			}
		}
		return nil
	}
	return ch, nil
}
func propertyUpdateReceipt(e *migrationintent.Prepared, outcome string) space.MigrationReceipt {
	stage := "properties-prepared"
	if strings.HasPrefix(outcome, "committed") {
		stage = "complete"
	}
	r := receipt(e, stage, outcome)
	r.Contract = migrationintent.PropertyUpdateContract
	return r
}

func (o *objectService) PrepareMigrationPropertyUpdate(ctx context.Context, in space.MigrationInput, spec space.MigrationPropertyUpdateSpec, validate space.MigrationPropertyValidator) (space.MigrationReceipt, error) {
	unlock := o.parent.store.LockMigration()
	defer unlock()
	j, err := o.parent.store.MigrationJournal(ctx)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	e, err := propertyUpdateEntry(j, in, spec)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	if old, err := j.LoadPropertyUpdate(ctx, in.IntentID); err == nil {
		if old.Binding != e.Binding || old.Fingerprint != e.Fingerprint {
			return space.MigrationReceipt{}, migrationintent.ErrCollision
		}
		return o.propertyUpdateStatus(ctx, j, old, validate)
	} else if !errors.Is(err, migrationintent.ErrNotFound) {
		return space.MigrationReceipt{}, err
	}
	normalized, err := propertyUpdateSpec(e)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	ch, err := o.propertyUpdateChange(ctx, normalized, nil, validate)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	obj, err := o.parent.store.Get(ctx, spec.ObjectID)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	e, err = obj.PrepareMigrationPropertyUpdate(ctx, ch, e, j)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	return o.propertyUpdateStatus(ctx, j, e, validate)
}
func (o *objectService) MigrationPropertyUpdateStatus(ctx context.Context, intent string, validate space.MigrationPropertyValidator) (space.MigrationReceipt, error) {
	unlock := o.parent.store.LockMigration()
	defer unlock()
	j, err := o.parent.store.MigrationJournal(ctx)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	e, err := j.LoadPropertyUpdate(ctx, intent)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	return o.propertyUpdateStatus(ctx, j, e, validate)
}
func (o *objectService) propertyUpdateStatus(ctx context.Context, j *migrationintent.Store, e *migrationintent.Prepared, validate space.MigrationPropertyValidator) (space.MigrationReceipt, error) {
	spec, err := propertyUpdateSpec(e)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	head, err := o.parent.store.TreeEntry(ctx, e.ObjectID)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	outcome := "obsolete"
	if !head.Deleted {
		ch, err := o.propertyUpdateChange(ctx, spec, e, validate)
		if err != nil {
			return space.MigrationReceipt{}, err
		}
		obj, err := o.parent.store.Get(ctx, e.ObjectID)
		if err != nil {
			return space.MigrationReceipt{}, err
		}
		_, outcome, err = obj.MigrationPropertyUpdateStatus(ctx, ch, e)
		if err != nil {
			return space.MigrationReceipt{}, err
		}
	}
	outcome, err = j.PropertyUpdateTerminal(ctx, e, outcome)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	return propertyUpdateReceipt(e, outcome), nil
}
func (o *objectService) CommitMigrationPropertyUpdate(ctx context.Context, in space.MigrationCommit, validate space.MigrationPropertyValidator) (space.MigrationReceipt, error) {
	unlock := o.parent.store.LockMigration()
	defer unlock()
	j, err := o.parent.store.MigrationJournal(ctx)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	e, err := j.LoadPropertyUpdate(ctx, in.IntentID)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	if in.Contract != migrationintent.PropertyUpdateContract || in.StoreID != e.Binding.StoreID || in.PlanID != e.Binding.PlanID || in.PlanSHA256 != e.Binding.PlanSHA256 || in.Fingerprint != e.Fingerprint {
		return space.MigrationReceipt{}, migrationintent.ErrCollision
	}
	status, err := o.propertyUpdateStatus(ctx, j, e, validate)
	if err != nil || status.Outcome != "prepared" {
		return status, err
	}
	if err = j.EnsureDurable(ctx); err != nil {
		return space.MigrationReceipt{}, err
	}
	spec, err := propertyUpdateSpec(e)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	ch, err := o.propertyUpdateChange(ctx, spec, e, validate)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	obj, err := o.parent.store.Get(ctx, e.ObjectID)
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	_, outcome, err := obj.CommitMigrationPropertyUpdate(ctx, ch, e)
	if outcome == "obsolete" || errors.Is(err, migrationintent.ErrObsolete) || errors.Is(err, crdt.ErrPreconditionFailed) {
		outcome, err = j.PropertyUpdateTerminal(ctx, e, "obsolete")
		if err != nil {
			return space.MigrationReceipt{}, err
		}
		return propertyUpdateReceipt(e, outcome), nil
	}
	if err != nil {
		return space.MigrationReceipt{}, err
	}
	return o.propertyUpdateStatus(ctx, j, e, validate)
}
