package spaceimpl

import (
	"context"
	"fmt"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/object"
	typetype "github.com/anyproto/any-sync-sdk/internal/types/type"
	"github.com/anyproto/any-sync-sdk/space"
)

// A part and all initial dataset heads, fields and indexes ride one native
// change, exactly as the ordinary AddPart path. Random intra-batch IDs are
// generated once before reservation and recovered from its signed payload.
func (o *objectService) definitionPartChange(ctx context.Context, spec space.MigrationDefinitionSpec, entry *migrationintent.Prepared) (crdt.Change, error) {
	if spec.Kind != migrationintent.PartDefinition || !validDefinitionShape(spec) {
		return crdt.Change{}, crdt.ErrValidation
	}
	draft := *spec.Part
	api := newTypesAPI(o.parent)
	if err := api.preflightPart(spec.OwnerObjectID, &draft, nil); err != nil {
		return crdt.Change{}, err
	}
	version, err := o.parent.store.DataVersion(typetype.DatasetDefs)
	if err != nil {
		return crdt.Change{}, err
	}
	var ch crdt.Change
	if entry == nil {
		_, records, err := partRecords(&anyenc.Arena{}, o.parent.store.Modules(), &draft)
		if err != nil {
			return crdt.Change{}, err
		}
		ch = crdt.Change{Dataset: typetype.DatasetDefs, DataVersion: version, Records: records}
	} else {
		if entry.Kind != migrationintent.PartDefinition || entry.Stage != migrationintent.DefinitionPart || entry.ObjectID != spec.OwnerObjectID {
			return crdt.Change{}, migrationintent.ErrCorrupt
		}
		ch, err = object.NewCodec().Decode(entry.Payload)
		if err != nil {
			return crdt.Change{}, err
		}
		if ch.Dataset != typetype.DatasetDefs || ch.DataVersion != version {
			return crdt.Change{}, migrationintent.ErrObsolete
		}
	}
	if len(ch.Records) == 0 || len(ch.Records) > 2048 {
		return crdt.Change{}, crdt.ErrValidation
	}
	ch.NativeDefinitionPolicy = migrationintent.PartDefinition
	ch.NativeDefinitionValidation = func() error {
		// Called only while the actual type tree/dependencies are locked and its
		// projection is caught up, before preparation or exact original append.
		existing, err := api.compiled(ctx, spec.OwnerObjectID)
		if err != nil {
			return err
		}
		if err := api.preflightPart(spec.OwnerObjectID, &draft, existing); err != nil {
			return err
		}
		available := map[string]bool{}
		for _, d := range existing.Datasets {
			if !d.Invalid {
				available[d.Key] = true
			}
		}
		for _, d := range draft.Datasets {
			available[d.Key] = true
		}
		seen := map[string]bool{}
		for _, use := range draft.Uses {
			if use == "" || !available[use] || seen[use] {
				return fmt.Errorf("%w: part uses an absent or duplicate dataset", crdt.ErrValidation)
			}
			seen[use] = true
		}
		return nil
	}
	return ch, nil
}
