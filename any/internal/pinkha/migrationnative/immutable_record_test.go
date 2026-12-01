package migrationnative

import (
	"context"
	"strings"
	"testing"
	"time"

	anysyncsdk "github.com/anyproto/any-sync-sdk"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/stretchr/testify/require"
)

func immutableProvenancePart() space.PartDraft {
	return space.PartDraft{Key: "source_provenance", Name: "Original source facts", Datasets: []space.DatasetDraft{{
		Module: space.RecordsModule, Key: "source_provenance", DeleteBy: space.DeleteByNone,
		Fields: []space.DatasetFieldDraft{
			{Key: "sourceObject", Kind: space.PropertyKindString, Required: true},
			{Key: "sourceValue", Kind: space.PropertyKindString, Required: true},
			{Key: "sourceDigest", Kind: space.PropertyKindString, Required: true},
			{Key: "importedBy", Stamp: space.StampCreator},
			{Key: "importedAt", Stamp: space.StampCreateTime},
		},
	}}}
}

func immutableInput(t *testing.T, sp space.Space, source string, spec space.MigrationImmutableRecordSpec) space.MigrationInput {
	t.Helper()
	n := sp.Objects().(space.PreparedMigrationService)
	cap, err := n.MigrationCapabilities(context.Background())
	require.NoError(t, err)
	in := nativeInput(t, cap, source, spec)
	in.Contract = space.PreparedImmutableRecordContract
	return in
}

func TestPreparedImmutableRecordNativeRestartRefusalsAndPinnedMutability(t *testing.T) {
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Minute)
	defer cancel()
	cfg, seeds := nativeConfig(t.TempDir(), localNetwork(t)), newSeeds(t)
	var sdk *anysyncsdk.SDK
	var sp space.Space
	var native space.PreparedImmutableRecordService
	var spaceID string
	open := func() {
		var err error
		sdk, err = anysyncsdk.Open(ctx, cfg, seeds)
		require.NoError(t, err)
		if spaceID == "" {
			sp, err = sdk.Spaces().Create(ctx, space.CreateRequest{Name: "native immutable migration"})
			if err == nil {
				spaceID = sp.Id()
			}
		} else {
			sp, err = sdk.Spaces().Get(ctx, spaceID)
		}
		require.NoError(t, err)
		native = sp.Objects().(space.PreparedImmutableRecordService)
	}
	closeSDK := func() { require.NoError(t, sdk.Close()); sdk = nil }
	t.Cleanup(func() {
		if sdk != nil {
			_ = sdk.Close()
		}
	})
	open()
	owner, err := sp.Types().Create(ctx, space.TypeCreateParams{Name: "imported original type"})
	require.NoError(t, err)
	_, err = sp.Types().AddPart(ctx, owner, immutableProvenancePart())
	require.NoError(t, err)
	datasets, err := sp.Types().Datasets(ctx, owner)
	require.NoError(t, err)
	require.Len(t, datasets, 1)
	dataset := datasets[0].Collection
	require.Equal(t, space.DeleteByNone, datasets[0].DeleteBy)
	for _, f := range datasets[0].Fields {
		require.Equal(t, space.MutableNever, f.MutableBy)
	}
	object, err := space.CreateCurrentWriter(ctx, sp, space.CreateObjectOpts{Type: owner})
	require.NoError(t, err)
	caps, err := native.MigrationImmutableRecordCapabilities(ctx)
	require.NoError(t, err)
	require.Equal(t, 1, caps.ImmutableRecord)
	require.False(t, caps.NetworkVerified)
	schema, err := native.MigrationImmutableRecordSchema(ctx, owner, dataset)
	require.NoError(t, err)
	require.Equal(t, owner, schema.OwnerTypeID)
	require.Equal(t, dataset, schema.Dataset)
	spec := space.MigrationImmutableRecordSpec{ObjectID: object.ObjectID, OwnerTypeID: owner, Dataset: dataset, SchemaSHA256: schema.SchemaSHA256,
		Values: map[string]any{"sourceObject": "original-source-identity", "sourceValue": "מקור immutable value", "sourceDigest": strings.Repeat("c", 64)}}
	in := immutableInput(t, sp, "immutable/source/one", spec)
	prepared, err := native.PrepareMigrationImmutableRecord(ctx, in, spec)
	require.NoError(t, err)
	require.Equal(t, "immutable-record-prepared", prepared.Stage)
	require.Equal(t, "prepared", prepared.Outcome)
	require.Len(t, prepared.RecordIDs, 1)
	before, err := sp.Query(object.ObjectID, dataset).All(ctx)
	require.NoError(t, err)
	require.Empty(t, before, "preparation may not append a provenance row")
	closeSDK()
	open()
	recovered, err := native.MigrationImmutableRecordStatus(ctx, in.IntentID)
	require.NoError(t, err)
	require.Equal(t, prepared, recovered)
	done, err := native.CommitMigrationImmutableRecord(ctx, commitOf(in, prepared))
	require.NoError(t, err)
	require.Equal(t, "committed", done.Outcome)
	require.Equal(t, "complete", done.Stage)
	require.Equal(t, prepared.ChangeID, done.ChangeID)
	require.Equal(t, prepared.RecordIDs, done.RecordIDs)
	closeSDK()
	open()
	retry, err := native.PrepareMigrationImmutableRecord(ctx, in, spec)
	require.NoError(t, err)
	require.Equal(t, done, retry, "lost ACK must reuse the exact native change and record")
	again, err := native.CommitMigrationImmutableRecord(ctx, commitOf(in, prepared))
	require.NoError(t, err)
	require.Equal(t, done, again)
	rows, err := sp.Query(object.ObjectID, dataset).All(ctx)
	require.NoError(t, err)
	require.Len(t, rows, 1)
	require.Equal(t, prepared.RecordIDs[0], rows[0].GetString("id"))
	require.Equal(t, spec.Values["sourceObject"], rows[0].GetString("sourceObject"))
	require.Equal(t, spec.Values["sourceValue"], rows[0].GetString("sourceValue"))
	require.Equal(t, spec.Values["sourceDigest"], rows[0].GetString("sourceDigest"))
	require.NotEmpty(t, rows[0].GetString("importedBy"), "creator is native-derived")
	require.NotNil(t, rows[0].Get("importedAt"), "timestamp is native-derived")

	// Use ordinary native write APIs, outside the migration route. These
	// declarations must enforce immutability independently of the host UI.
	mutated, err := sp.Modify(ctx, space.ModifyBatch{ObjectId: object.ObjectID, Dataset: dataset,
		Records: []space.RecordModify{{Id: prepared.RecordIDs[0], Ops: []space.Op{{Type: space.OpSet, Path: "sourceValue", Value: "overwrite forbidden"}}}}})
	if err == nil {
		require.NotEmpty(t, mutated.Rejections, "ordinary native edit accepted immutable field")
	}
	_, err = sp.Delete(ctx, space.DeleteBatch{ObjectId: object.ObjectID, Dataset: dataset, RecordIds: prepared.RecordIDs})
	require.ErrorIs(t, err, space.ErrDatasetUndeletable)
	rows, err = sp.Query(object.ObjectID, dataset).All(ctx)
	require.NoError(t, err)
	require.Len(t, rows, 1)
	require.Equal(t, spec.Values["sourceValue"], rows[0].GetString("sourceValue"))

	for _, mode := range []string{"derived-stamp", "unknown-field", "missing-required", "wrong-schema", "wrong-owner", "wrong-object-type"} {
		bad := spec
		bad.Values = map[string]any{"sourceObject": "original-source-identity", "sourceValue": "must not append", "sourceDigest": strings.Repeat("c", 64)}
		switch mode {
		case "derived-stamp":
			bad.Values["importedBy"] = "forged-account"
		case "unknown-field":
			bad.Values["extra"] = true
		case "missing-required":
			delete(bad.Values, "sourceObject")
		case "wrong-schema":
			bad.SchemaSHA256 = strings.Repeat("f", 64)
		case "wrong-owner":
			bad.OwnerTypeID = "page"
		case "wrong-object-type":
			page, err := space.CreateCurrentWriter(ctx, sp, space.CreateObjectOpts{Type: "page"})
			require.NoError(t, err)
			bad.ObjectID = page.ObjectID
		}
		bi := immutableInput(t, sp, "immutable/refuse/"+mode, bad)
		_, err = native.PrepareMigrationImmutableRecord(ctx, bi, bad)
		require.Error(t, err, mode)
		_, err = native.MigrationImmutableRecordStatus(ctx, bi.IntentID)
		require.ErrorIs(t, err, space.ErrMigrationNotFound, mode)
	}
	// Owner/type changes after reservation invalidate the exact original
	// envelope. A reissue is never silently signed under a newer definition.
	pending := spec
	pending.Values = map[string]any{"sourceObject": "second-original", "sourceValue": "not committed", "sourceDigest": strings.Repeat("d", 64)}
	pi := immutableInput(t, sp, "immutable/source/stale", pending)
	pr, err := native.PrepareMigrationImmutableRecord(ctx, pi, pending)
	require.NoError(t, err)
	name := "changed native definition"
	require.NoError(t, sp.Types().Patch(ctx, owner, space.TypePatch{Name: &name}))
	stale, err := native.CommitMigrationImmutableRecord(ctx, commitOf(pi, pr))
	require.NoError(t, err)
	require.Equal(t, "obsolete", stale.Outcome)
	count, err := sp.Query(object.ObjectID, dataset).Count(ctx)
	require.NoError(t, err)
	require.Equal(t, 1, count)
	t.Log("immutable_record_native two_sdk_reopens=true original_signed_change_reused=true write_once_and_no_delete_enforced=true derived_stamp_forgery_refused=true stale_native_owner_refused=true network_verified=false whole_space_migration=false")
}
