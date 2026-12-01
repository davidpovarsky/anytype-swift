package object

import (
	"crypto/rand"
	"encoding/json"
	"testing"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/stretchr/testify/require"
)

func sourceAssetWire(t *testing.T, data []byte) (managedsource.Identity, string, crdt.Change) {
	t.Helper()
	identity, err := managedsource.NewIdentity("synthetic-account", "synthetic-network", "synthetic-space",
		managedsource.Key{ProviderID: "pinkha.anytype", WorkspaceID: "synthetic", SourceNamespace: "source", SourceID: "exact-original-id"})
	require.NoError(t, err)
	root, err := managedsource.NativeRoot(identity)
	require.NoError(t, err)
	upload := assetUpload(data)
	id := managedAssetID(identity.Scope.AccountID, identity.Scope.SpaceID, root.Id, upload.MutationID)
	record := managedAssetRecord{Ref: space.ManagedAssetReference{FileID: id, ObjectID: root.Id,
		Name: upload.Name, Mime: upload.Mime, Size: upload.Size, SHA256: upload.SHA256},
		MutationID: upload.MutationID, AccountID: identity.Scope.AccountID, SpaceID: identity.Scope.SpaceID,
		EditorVersion: upload.IfVersion}
	metadata, err := json.Marshal(record)
	require.NoError(t, err)
	arena := &anyenc.Arena{}
	payload := arena.NewObject()
	payload.Set(managedAssetField, arena.NewStringBytes(metadata))
	payload.Set(managedAssetContentField, arena.NewBinary(data))
	change := crdt.Change{Dataset: commitguard.ManagedAssetDataset, DataVersion: managedAssetVersion,
		Records: []crdt.RecordChange{{Id: id, Upsert: true, Ops: []crdt.Op{{Type: crdt.OpSet, Payload: payload}}}}}
	return identity, root.Id, change
}
func TestManagedSourceAssetCodecUsesOriginalFourMiBBinaryTier(t *testing.T) {
	require.Equal(t, space.ManagedAssetMaximumBytes+(16<<10), managedsource.MaxAssetPayloadBytes)
	require.Equal(t, 2<<20, managedsource.MaxEntryBytes, "asset support must not enlarge immutable intent entries")
	for _, compressible := range []bool{false, true} {
		label := "incompressible"
		if compressible {
			label = "compressed"
		}
		t.Run(label, func(t *testing.T) {
			data := make([]byte, space.ManagedAssetMaximumBytes)
			if !compressible {
				_, err := rand.Read(data)
				require.NoError(t, err)
			}
			identity, root, change := sourceAssetWire(t, data)
			encoded, err := NewCodec().Encode(&change)
			require.NoError(t, err)
			decoded, charge, err := decodeManagedSourcePayload(encoded, commitguard.ManagedAssetDataset)
			require.NoError(t, err)
			require.GreaterOrEqual(t, charge, len(encoded))
			id, fingerprint, err := managedSourceAssetChange(identity, root, decoded)
			require.NoError(t, err)
			require.Equal(t, change.Records[0].Id, id)
			require.True(t, managedsource.ValidHash(fingerprint))
			require.Equal(t, data, decoded.Records[0].Ops[0].Payload.Get(managedAssetContentField).GetBytes())
			_, err = managedSourcePayloadCharge(encoded, "editor_blocks")
			require.ErrorIs(t, err, managedsource.ErrCorrupt, "asset capacity does not widen ordinary source block decoding")
			t.Logf("original binary bytes=%d encoded=%d decode-charge=%d", len(data), len(encoded), charge)
		})
	}
	_, _, oversize := sourceAssetWire(t, make([]byte, managedsource.MaxAssetPayloadBytes+1))
	encoded, err := NewCodec().Encode(&oversize)
	require.NoError(t, err)
	_, err = managedSourcePayloadCharge(encoded, commitguard.ManagedAssetDataset)
	require.ErrorIs(t, err, managedsource.ErrCorrupt, "oversized compressed decoded frame is refused before native codec allocation")
}
func TestManagedSourceAssetProofBindsOriginalIntentMetadataAndBytes(t *testing.T) {
	identity, root, change := sourceAssetWire(t, []byte("synthetic native content"))
	id, original, err := managedSourceAssetChange(identity, root, change)
	require.NoError(t, err)
	payload := change.Records[0].Ops[0].Payload
	record, err := parseManagedAsset(payload.GetStringBytes(managedAssetField), payload.Get(managedAssetContentField),
		id, identity.Scope.SpaceID, root, identity.Scope.AccountID, true)
	require.NoError(t, err)
	arena := &anyenc.Arena{}
	payload.Set(managedAssetContentField, arena.NewBinary([]byte("tampered native content")))
	_, _, err = managedSourceAssetChange(identity, root, change)
	require.Error(t, err)
	payload.Set(managedAssetContentField, arena.NewBinary(record.Data))
	metadata := append([]byte(nil), payload.GetStringBytes(managedAssetField)...)
	var fields map[string]any
	require.NoError(t, json.Unmarshal(metadata, &fields))
	fields["unrecognizedNativeMetadata"] = "preserved opaque value"
	opaque, err := json.Marshal(fields)
	require.NoError(t, err)
	payload.Set(managedAssetField, arena.NewStringBytes(opaque))
	_, different, err := managedSourceAssetChange(identity, root, change)
	require.NoError(t, err)
	require.NotEqual(t, original, different, "opaque signed asset metadata is not dropped from the proof")
	payload.Set(managedAssetField, arena.NewStringBytes(metadata))
	wrong := identity
	wrong.Scope.AccountID = "foreign"
	_, _, err = managedSourceAssetChange(wrong, root, change)
	require.Error(t, err)
}
