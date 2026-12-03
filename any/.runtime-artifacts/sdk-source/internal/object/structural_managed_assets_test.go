package object

import (
	"bytes"
	"encoding/json"
	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/stretchr/testify/require"
	"testing"
)

func TestStructuralManagedAssetPayloadReferenceAndBounds(t *testing.T) {
	data := []byte("original immutable asset bytes e\u0301 🌱")
	input := space.StructuralManagedAssetAppendInput{Contract: space.StructuralManagedAssetAppendContract, Binding: space.StructuralEditorBinding{StoreID: migrationintent.Digest([]byte("store")), AccountID: "account", SpaceID: "space", ObjectID: "object", OperationID: migrationintent.Digest([]byte("op"))}, EpochCID: "epoch", SeedActivationCID: "seed", ExpectedSeedSHA256: migrationintent.Digest([]byte("seed")), ExpectedProjectionSHA256: migrationintent.Digest([]byte("projection")), ExpectedNativeParents: []string{"parent"}, Upload: space.ManagedAssetUpload{MutationID: "4d2a229b-e6a6-4c3a-99de-18ee98f06cba", Name: "data.bin", Mime: "application/octet-stream", Size: int64(len(data)), SHA256: migrationintent.Digest(data), Consent: true}}
	input.Upload.IfVersion = input.ExpectedProjectionSHA256
	input.AssetID = managedAssetID(input.Binding.AccountID, input.Binding.SpaceID, input.Binding.ObjectID, input.Upload.MutationID)
	payload, err := StructuralManagedAssetPayload(input, data)
	require.NoError(t, err)
	parsed, err := structuralAssetPayloadMatches(input, payload)
	require.NoError(t, err)
	require.Equal(t, data, parsed.Data)
	changed := input
	changed.Upload.Name = "different.bin"
	_, err = structuralAssetPayloadMatches(changed, payload)
	require.Error(t, err)
	_, err = StructuralManagedAssetPayload(input, append(bytes.Clone(data), 'x'))
	require.Error(t, err)
	// Small encoded data may still expand beyond the unchanged decoded 1 MiB.
	large := bytes.Repeat([]byte("x"), 2<<20)
	oversized := input
	oversized.Upload.Size = int64(len(large))
	oversized.Upload.SHA256 = migrationintent.Digest(large)
	largePayload, err := StructuralManagedAssetPayload(oversized, large)
	require.NoError(t, err)
	_, err = OwnStructuralManagedAssetGroupRequest(oversized, largePayload)
	require.Error(t, err)
	// Synthetic captured DATA tests parser/closed-witness semantics only; actual
	// native signatures, locks, Store and causal provenance are tested separately.
	raw := []byte("retained-original-raw")
	history := StructuralHistorySnapshot{Scope: structural.Scope{SpaceID: "space", ObjectID: "object"}, Records: []StructuralHistoryRecord{{Node: structural.NativeCausalNode{ChangeID: "asset-cid", Creator: "account", ACLHeadID: "acl", DataType: commitguard.ManagedAssetDataset, RawSHA256: structuralHistoryDigest(raw), PayloadSHA256: structuralHistoryDigest(payload)}, Raw: raw, Decrypted: payload}}}
	index, err := structuralAssetHistoryIndex(history)
	require.NoError(t, err)
	record := index["asset-cid"]
	require.True(t, structuralAssetWitnessMatches(index, record))
	ref := structural.ManagedAssetReferenceValue{Contract: structural.ManagedAssetReferenceContract, AssetRecord: record, Presentation: "file"}
	body, err := json.Marshal(ref)
	require.NoError(t, err)
	v, err := anyenc.ParseJson(string(body))
	require.NoError(t, err)
	got, err := structuralAssetReferenceValue(v)
	require.NoError(t, err)
	require.Equal(t, &ref, got)
	for _, mutate := range []func(*structural.ManagedAssetRecord){func(r *structural.ManagedAssetRecord) { r.RawSHA256 = migrationintent.Digest([]byte("forged")) }, func(r *structural.ManagedAssetRecord) { r.PayloadSHA256 = migrationintent.Digest([]byte("forged")) }, func(r *structural.ManagedAssetRecord) { r.Asset.Name = "wrong.bin" }, func(r *structural.ManagedAssetRecord) { r.ObjectID = "foreign" }, func(r *structural.ManagedAssetRecord) { r.Asset.Size++ }} {
		bad := record
		mutate(&bad)
		require.False(t, structuralAssetWitnessMatches(index, bad))
	}
	v.Set("unknown", (&anyenc.Arena{}).NewTrue())
	got, err = structuralAssetReferenceValue(v)
	require.NoError(t, err)
	require.Nil(t, got)
	v, err = anyenc.ParseJson(string(body))
	require.NoError(t, err)
	v.Get("AssetRecord", "Asset").Set("size", (&anyenc.Arena{}).NewNumberFloat64(1.5))
	got, err = structuralAssetReferenceValue(v)
	require.NoError(t, err)
	require.Nil(t, got)
	history.Records[0].Decrypted = append(bytes.Clone(payload), 'x')
	_, err = structuralAssetHistoryIndex(history)
	require.Error(t, err, "actual captured history corruption is an error, never unsupported-row downgrade")
	op := structural.ManagedAssetReferenceOperation{Kind: "insert-reference", Insert: &structural.ManagedAssetReferenceInsert{TargetID: "target", Placement: "after", AssetRecord: record, Presentation: "file"}}
	owned, intent, err := OwnStructuralManagedAssetReferenceOperation(op)
	require.NoError(t, err)
	op.Insert.AssetRecord.Asset.Name = "mutated"
	require.Equal(t, record, owned.Insert.AssetRecord)
	again, err := structuralAssetReferenceIntent(intent)
	require.NoError(t, err)
	require.Equal(t, owned, again)
	owned.Move = &structural.ManagedAssetReferenceMove{BlockID: "x", TargetID: "y", Placement: "after"}
	_, _, err = OwnStructuralManagedAssetReferenceOperation(owned)
	require.Error(t, err)
	// Canonical Window stays byte-for-byte owned when a reference is unsupported.
	a := &anyenc.Arena{}
	row := a.NewObject()
	row.Set("id", a.NewString("row"))
	row.Set("type", a.NewString(structural.ManagedAssetBlockType))
	row.Set("managedAsset", v)
	row.Set("future", a.NewString("opaque e\u0301"))
	canonical, err := crdt.CanonicalStructuralSeedValue(row, crdt.DefaultStructuralSeedLimits())
	require.NoError(t, err)
	before := bytes.Clone(canonical)
	got, err = structuralAssetCanonicalReference("row", structural.ManagedAssetBlockType, structuralHistoryDigest(canonical), canonical)
	require.NoError(t, err)
	require.Nil(t, got)
	require.Equal(t, before, canonical)
}
