package migrationnative

import (
	"context"
	"testing"
	"time"

	anysyncsdk "github.com/anyproto/any-sync-sdk"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/editor"
	"github.com/anyproto/any/internal/pinkha/claims"
	"github.com/stretchr/testify/require"
)

func nativeMigrationPart(owner string) space.MigrationDefinitionSpec {
	return space.MigrationDefinitionSpec{Kind: space.MigrationPartDefinition, OwnerObjectID: owner, Part: &space.PartDraft{Key: "content", Name: "תוכן", Pos: "m", UI: map[string]any{"type": "document", "config": map[string]any{}}, Datasets: []space.DatasetDraft{
		{Module: "editor", Key: "editor_blocks"},
		{Module: space.RecordsModule, Key: "notes", DisplayName: "הערות", Fields: []space.DatasetFieldDraft{{Key: "title", Name: "Title", Kind: space.PropertyKindString, Required: true, MutableBy: space.MutableByAnyone}, {Key: "score", Kind: space.PropertyKindNumber, MutableBy: space.MutableByAnyone}}, Indexes: []space.IndexDraft{{Key: "title_index", Fields: []string{"title"}}}},
	}}}
}
func TestPreparedPartNativeAtomicRestartAndEditorUse(t *testing.T) {
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Minute)
	defer cancel()
	cfg, seeds := nativeConfig(t.TempDir(), localNetwork(t)), newSeeds(t)
	var sdk *anysyncsdk.SDK
	var sp space.Space
	var native space.PreparedDefinitionService
	var spaceID string
	open := func() {
		var err error
		sdk, err = anysyncsdk.Open(ctx, cfg, seeds)
		require.NoError(t, err)
		if spaceID == "" {
			sp, err = sdk.Spaces().Create(ctx, space.CreateRequest{Name: "atomic native part"})
			if err == nil {
				spaceID = sp.Id()
			}
		} else {
			sp, err = sdk.Spaces().Get(ctx, spaceID)
		}
		require.NoError(t, err)
		native = sp.Objects().(space.PreparedDefinitionService)
	}
	closeSDK := func() { require.NoError(t, sdk.Close()); sdk = nil }
	t.Cleanup(func() {
		if sdk != nil {
			_ = sdk.Close()
		}
	})
	open()
	caps, err := native.MigrationDefinitionCapabilities(ctx)
	require.NoError(t, err)
	require.Equal(t, 1, caps.PartDefinition)
	typeSpec := space.MigrationDefinitionSpec{Kind: space.MigrationTypeDefinition, Type: &space.TypeCreateParams{Name: "custom native page", XKey: "custom-native-page"}}
	ti := definitionInput(t, sp, "part/type", typeSpec)
	tr, err := native.PrepareMigrationDefinition(ctx, ti, typeSpec)
	require.NoError(t, err)
	finishDefinition(t, ctx, native, ti, tr)
	spec := nativeMigrationPart(tr.ObjectID)
	input := definitionInput(t, sp, "part/content", spec)
	prepared, err := native.PrepareMigrationDefinition(ctx, input, spec)
	require.NoError(t, err)
	require.Equal(t, "definition-part-prepared", prepared.Stage)
	require.Len(t, prepared.RecordIDs, 6)
	parts, err := sp.Types().Parts(ctx, tr.ObjectID)
	require.NoError(t, err)
	require.Empty(t, parts, "no part/head/field/index may append at reservation")
	closeSDK()
	open()
	status, err := native.MigrationDefinitionStatus(ctx, input.IntentID)
	require.NoError(t, err)
	require.Equal(t, prepared, status)
	complete := finishDefinition(t, ctx, native, input, prepared)
	require.Equal(t, prepared.ChangeID, complete.ChangeID)
	require.Equal(t, prepared.RecordIDs, complete.RecordIDs)
	parts, err = sp.Types().Parts(ctx, tr.ObjectID)
	require.NoError(t, err)
	require.Len(t, parts, 1)
	require.Equal(t, prepared.RecordIDs[0], parts[0].Id)
	require.Len(t, parts[0].Datasets, 2)
	var notes space.DatasetDef
	for _, ds := range parts[0].Datasets {
		require.False(t, ds.Invalid, ds.InvalidReason)
		require.Equal(t, prepared.RecordIDs[0], ds.PartId)
		switch ds.Key {
		case "editor_blocks":
			require.Equal(t, prepared.RecordIDs[1], ds.Id)
			require.Equal(t, "editor_blocks", ds.Collection)
		case "notes":
			notes = ds
			require.Equal(t, prepared.RecordIDs[2], ds.Id)
			require.Len(t, ds.Fields, 2)
			require.Len(t, ds.Indexes, 1)
			require.Equal(t, prepared.RecordIDs[5], ds.Indexes[0].Id)
			require.False(t, ds.Indexes[0].Invalid)
		}
	}
	require.NotEmpty(t, notes.Collection)
	// The migrated type's declared editor module is actually usable by the
	// closed prepared block route; this does not reuse the registered page type.
	owner, err := space.CreateCurrentWriter(ctx, sp, space.CreateObjectOpts{Type: tr.ObjectID, InitialProperties: map[string]map[string]any{"any": {"name": "custom migrated document"}}})
	require.NoError(t, err)
	ordinary := sp.Objects().(space.PreparedMigrationService)
	base, err := ordinary.MigrationCapabilities(ctx)
	require.NoError(t, err)
	bs := map[string]any{"objectId": owner.ObjectID, "dataset": "editor_blocks", "type": "paragraph", "text": "שלום migrated custom type", "nav": map[string]any{"parentId": "", "pos": "m"}}
	bi := nativeInput(t, base, "part/block", bs)
	block, err := editor.PrepareMigration(ctx, sp, bi, owner.ObjectID, "editor_blocks", editor.CreateInput{Type: "paragraph", Text: "שלום migrated custom type", Pos: "m"})
	require.NoError(t, err)
	bd, err := ordinary.CommitMigration(ctx, commitOf(bi, block))
	require.NoError(t, err)
	require.Equal(t, "committed", bd.Outcome)
	blocks, err := editor.List(ctx, sp, owner.ObjectID, "editor_blocks")
	require.NoError(t, err)
	require.Len(t, blocks, 1)
	closeSDK()
	open()
	again := finishDefinition(t, ctx, native, input, prepared)
	require.Equal(t, complete, again)
	parts, err = sp.Types().Parts(ctx, tr.ObjectID)
	require.NoError(t, err)
	require.Len(t, parts, 1)
	require.Equal(t, prepared.RecordIDs[0], parts[0].Id)
	t.Log("part_native original_atomic_batch_records=6 sdk_reopens=2 native_editor_on_migrated_custom_type=true dataset_fields_indexes_preserved=true")
}

func TestPreparedPartNativeRefusesObsoleteInvalidAndReservedDefinitions(t *testing.T) {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Minute)
	defer cancel()
	sdk, err := anysyncsdk.Open(ctx, nativeConfig(t.TempDir(), localNetwork(t)), newSeeds(t))
	require.NoError(t, err)
	defer sdk.Close()
	sp, err := sdk.Spaces().Create(ctx, space.CreateRequest{Name: "native part refusal"})
	require.NoError(t, err)
	native := sp.Objects().(space.PreparedDefinitionService)
	owner, err := sp.Types().Create(ctx, space.TypeCreateParams{Name: "owner"})
	require.NoError(t, err)
	for _, mode := range []string{"static-owner", "unknown-module", "missing-use", "duplicate-dataset", "reserved-module", "collection-owner"} {
		spec := nativeMigrationPart(owner)
		switch mode {
		case "static-owner":
			spec.OwnerObjectID = "page"
		case "unknown-module":
			spec.Part.Datasets[0].Module = "not_installed"
		case "missing-use":
			spec.Part.Uses = []string{"absent"}
		case "duplicate-dataset":
			spec.Part.Datasets = append(spec.Part.Datasets, spec.Part.Datasets[0])
		case "reserved-module":
			spec.Part.Datasets[0].Module = claims.ModuleName
			spec.Part.Datasets[0].Key = claims.Dataset
		case "collection-owner":
			spec.OwnerObjectID, err = sp.Collections().Create(ctx, space.CollectionCreateParams{Name: "not a type"})
			require.NoError(t, err)
		}
		in := definitionInput(t, sp, "part/refusal/"+mode, spec)
		_, err = native.PrepareMigrationDefinition(ctx, in, spec)
		require.Error(t, err, mode)
		if mode == "reserved-module" {
			require.ErrorIs(t, err, space.ErrModuleReserved)
		}
		_, err = native.MigrationDefinitionStatus(ctx, in.IntentID)
		require.ErrorIs(t, err, space.ErrMigrationNotFound, mode)
	}
	spec := nativeMigrationPart(owner)
	in := definitionInput(t, sp, "part/stale", spec)
	prepared, err := native.PrepareMigrationDefinition(ctx, in, spec)
	require.NoError(t, err)
	name := "changed owner"
	require.NoError(t, sp.Types().Patch(ctx, owner, space.TypePatch{Name: &name}))
	stale, err := native.CommitMigrationDefinition(ctx, commitOf(in, prepared))
	require.NoError(t, err)
	require.Equal(t, "obsolete", stale.Outcome)
	parts, err := sp.Types().Parts(ctx, owner)
	require.NoError(t, err)
	require.Empty(t, parts)
	freshOwner, err := sp.Types().Create(ctx, space.TypeCreateParams{Name: "fresh"})
	require.NoError(t, err)
	fresh := nativeMigrationPart(freshOwner)
	fi := definitionInput(t, sp, "part/terminal", fresh)
	fp, err := native.PrepareMigrationDefinition(ctx, fi, fresh)
	require.NoError(t, err)
	finishDefinition(t, ctx, native, fi, fp)
	require.NoError(t, sp.Types().PatchPart(ctx, freshOwner, fp.RecordIDs[0], space.DatasetDefPatch{Set: map[string]any{"name": "changed part"}}))
	modified, err := native.CommitMigrationDefinition(ctx, commitOf(fi, fp))
	require.NoError(t, err)
	require.Equal(t, "committed_modified", modified.Outcome)
	require.NoError(t, sp.Types().RemovePart(ctx, freshOwner, fp.RecordIDs[0]))
	deleted, err := native.CommitMigrationDefinition(ctx, commitOf(fi, fp))
	require.NoError(t, err)
	require.Equal(t, "committed_deleted", deleted.Outcome)
}
