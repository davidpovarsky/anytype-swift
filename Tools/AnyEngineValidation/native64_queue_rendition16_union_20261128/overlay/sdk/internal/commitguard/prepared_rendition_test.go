package commitguard

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"testing"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/payloads"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
	"github.com/ipfs/go-cid"
	"github.com/stretchr/testify/require"
)

// This helper makes actual signed native envelopes and sealed metadata.
// Its synthetic full-tier root is a guard fixture, not an uploaded CAR or
// evidence of full-tier local/network availability.
func renditionGuardBytes(t *testing.T, f *fixture, tree objecttree.ObjectTree,
	author crypto.PrivKey, body []byte, tag, mode string) (*treechangeproto.RawTreeChangeWithId, RenditionEnvelope) {
	t.Helper()
	f.acl.RLock()
	kid := f.acl.AclState().CurrentReadKeyId()
	readKey, err := f.acl.AclState().CurrentReadKey()
	f.acl.RUnlock()
	require.NoError(t, err)
	key, err := payloads.DeriveEncKey(readKey)
	require.NoError(t, err)
	hash := sha256.Sum256(body)
	proof := RenditionEnvelope{InlineFileEnvelope: InlineFileEnvelope{SpaceID: f.space.Id(),
		OwnerID: f.tree.Id(), ReadKeyID: kid, Timestamp: 31},
		OriginalFileID: "exact-original-file", Variant: tag, Name: tag + ".bin", Mime: "image/jpeg",
		ContentSHA256: hex.EncodeToString(hash[:]), Size: int64(len(body))}
	meta := payloads.EncPayload{Name: proof.Name, Mime: proof.Mime, SHA256: hash[:],
		Variant: proof.Variant, VariantOf: proof.OriginalFileID}
	if len(body) < 4096 {
		meta.Inline, proof.InlineContent = bytes.Clone(body), bytes.Clone(body)
	} else {
		root, err := (cid.Prefix{Version: 1, Codec: cid.Raw, MhType: 0x12, MhLength: 32}).Sum([]byte("guard-only full-tier root"))
		require.NoError(t, err)
		proof.RootCID, proof.Key = root.String(), bytes.Repeat([]byte{0x6f}, 32)
		meta.Key = bytes.Clone(proof.Key)
	}
	switch mode {
	case "wrong-variant": meta.Variant = "other"
	case "wrong-original": meta.VariantOf = "another-original"
	case "missing-ancestry": meta.VariantOf = ""
	case "wrong-name": meta.Name = "changed"
	case "wrong-mime": meta.Mime = "changed"
	case "wrong-hash": meta.SHA256 = bytes.Repeat([]byte{0}, 32)
	case "wrong-bytes": meta.Inline = []byte("different")
	case "mixed-tier": meta.Inline = []byte("inline cannot accompany a full-tier key")
	}
	sealed, err := payloads.SealEnc(key, meta)
	require.NoError(t, err)
	if mode == "not-sealed" { sealed = []byte("plaintext is forbidden") }
	a := &anyenc.Arena{}
	enc := a.NewObject()
	enc.Set(payloads.EncKeyId, a.NewString(kid))
	enc.Set(payloads.EncKeyCiphertext, a.NewBinary(sealed))
	row := a.NewObject()
	row.Set(payloads.FieldSize, a.NewNumberFloat64(float64(len(body))))
	row.Set(payloads.FieldObjectId, a.NewString(proof.OwnerID))
	row.Set(payloads.FieldEnc, enc)
	if proof.RootCID != "" { row.Set(payloads.FieldRootCid, a.NewString(proof.RootCID)) }
	if mode == "extra-cleartext" { row.Set("name", a.NewString("forbidden cleartext")) }
	if mode == "wrong-owner" { row.Set(payloads.FieldObjectId, a.NewString("foreign-owner")) }
	if mode == "wrong-size" { row.Set(payloads.FieldSize, a.NewNumberFloat64(float64(len(body)+1))) }
	op := a.NewObject()
	op.Set("t", a.NewString("$set"))
	op.Set("v", row)
	ops := a.NewArray()
	ops.SetArrayItem(0, op)
	record := a.NewObject()
	record.Set("u", a.NewTrue())
	record.Set("o", ops)
	records := a.NewArray()
	records.SetArrayItem(0, record)
	wire := a.NewObject()
	wire.Set("d", a.NewString(payloads.Dataset))
	wire.Set("v", a.NewString(payloads.HandlerVersion))
	wire.Set("r", records)
	proof.Payload = wire.MarshalTo(nil)
	dataset := payloads.Dataset
	if mode == "wrong-dataset" { dataset = "objects" }
	raw, err := tree.PrepareChange(objecttree.SignableChangeContent{Key: author, Data: proof.Payload,
		DataType: dataset, ShouldBeEncrypted: mode == "encrypted", Timestamp: proof.Timestamp})
	require.NoError(t, err)
	return raw, proof
}

func TestPreparedRenditionGuardInlineAndFullDurableStorage(t *testing.T) {
	for _, kind := range []string{"inline-exif", "full-large"} {
		t.Run(kind, func(t *testing.T) {
			f := newFixture(t)
			tree := inlineGuardTree(t, f)
			body, tag := []byte("{\"opaque\":\"not an image despite MIME\"}"), "exif"
			if kind == "full-large" { body, tag = bytes.Repeat([]byte{0x01}, 4096), "large" }
			raw, proof := renditionGuardBytes(t, f, tree, f.keys.SignKey, body, tag, "")
			ctx, guard, err := PreparedRenditionContext(context.Background(), tree, f.keys.SignKey.GetPublic(), raw, proof)
			require.NoError(t, err)
			storage, err := boundNativeCommitStorage(tree)
			require.NoError(t, err)
			writes, callbacks := 0, 0
			storage.Storage = &observingStorage{Storage: storage.Storage,
				before: func() { writes++; require.False(t, aclUnlocked(t, f.acl)) },
				after: func() { require.False(t, aclUnlocked(t, f.acl)) }}
			_, err = tree.AddRawChangesWithUpdater(ctx, objecttree.RawChangesPayload{
				NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw},
			}, func(tr objecttree.ObjectTree, _ objecttree.Mode) error {
				callbacks++
				stored, err := tr.Storage().Get(context.Background(), raw.Id)
				require.NoError(t, err)
				require.Equal(t, raw.RawChange, stored.RawChange)
				require.NotNil(t, guard.committed)
				return nil
			})
			require.NoError(t, err)
			require.Equal(t, 1, writes)
			require.Equal(t, 1, callbacks)
			require.True(t, aclUnlocked(t, f.acl))
			meta, err := CheckPreparedRendition(context.Background(), f.acl, f.keys.SignKey.GetPublic(), tree.Header(), raw, proof, false)
			require.NoError(t, err)
			require.Equal(t, proof.Variant, meta.Variant)
			require.Equal(t, proof.OriginalFileID, meta.VariantOf)
			_, err = CheckPreparedInlineFile(context.Background(), f.acl, f.keys.SignKey.GetPublic(), tree.Header(), raw, proof.InlineFileEnvelope, false)
			require.Error(t, err, "the original inline contract is still closed to variants")
		})
	}
}

func TestPreparedRenditionGuardRejectsMetadataAndTokenConfusion(t *testing.T) {
	for _, mode := range []string{"wrong-variant", "wrong-original", "missing-ancestry", "wrong-name", "wrong-mime",
		"wrong-hash", "wrong-bytes", "mixed-tier", "not-sealed", "extra-cleartext", "wrong-owner", "wrong-size",
		"wrong-dataset", "encrypted", "changed-reserved-payload", "ordinary-token", "original-inline-token", "missing-deferred"} {
		t.Run(mode, func(t *testing.T) {
			f := newFixture(t)
			tree := inlineGuardTree(t, f)
			body := []byte("native exact rendition")
			if mode == "mixed-tier" { body = bytes.Repeat([]byte{0x7a}, 4096) }
			raw, proof := renditionGuardBytes(t, f, tree, f.keys.SignKey, body, "small", mode)
			if mode == "changed-reserved-payload" { proof.Payload = append(bytes.Clone(proof.Payload), byte(0)) }
			ctx, _, err := PreparedRenditionContext(context.Background(), tree, f.keys.SignKey.GetPublic(), raw, proof)
			switch mode {
			case "ordinary-token":
				require.NoError(t, err)
				ctx, _, err = Context(context.Background(), tree, f.keys.SignKey.GetPublic())
				require.NoError(t, err)
				_, err = tree.AddRawChanges(ctx, objecttree.RawChangesPayload{NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw}})
			case "original-inline-token":
				require.NoError(t, err)
				_, _, err = PreparedInlineFileContext(context.Background(), tree, f.keys.SignKey.GetPublic(), raw, proof.InlineFileEnvelope)
			case "missing-deferred":
				require.NoError(t, err)
				tree.SetDeferredUpdater(false)
				_, err = tree.AddRawChanges(ctx, objecttree.RawChangesPayload{NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw}})
			}
			require.Error(t, err)
			has, readErr := tree.Storage().Has(context.Background(), raw.Id)
			require.NoError(t, readErr)
			require.False(t, has, "a refused envelope must not reach durable storage")
		})
	}
}

func TestPreparedRenditionGuardCurrentACLAndCancellationAtStorage(t *testing.T) {
	for _, mode := range []string{"head-advance", "rekey", "revoked-writer", "cancelled"} {
		t.Run(mode, func(t *testing.T) {
			f := newFixture(t)
			writer, other := f.addWriter(t), f.addWriter(t)
			tree := inlineGuardTree(t, f)
			raw, proof := renditionGuardBytes(t, f, tree, writer, []byte("guarded"), "small", "")
			base, cancel := context.WithCancel(context.Background())
			defer cancel()
			ctx, guard, err := PreparedRenditionContext(base, tree, writer.GetPublic(), raw, proof)
			require.NoError(t, err)
			switch mode {
			case "head-advance": _ = f.addWriter(t)
			case "rekey": f.remove(t, other)
			case "revoked-writer": f.remove(t, writer)
			case "cancelled": cancel()
			}
			before := append([]string(nil), tree.Heads()...)
			_, err = tree.AddRawChanges(ctx, objecttree.RawChangesPayload{NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw}})
			switch mode {
			case "revoked-writer": require.ErrorIs(t, err, list.ErrInsufficientPermissions)
			case "cancelled": require.ErrorIs(t, err, context.Canceled)
			default: require.ErrorIs(t, err, ErrNativeACLChanged)
			}
			require.Nil(t, guard.committed)
			require.Equal(t, before, tree.Heads())
			has, err := tree.Storage().Has(context.Background(), raw.Id)
			require.NoError(t, err)
			require.False(t, has)
		})
	}
}

func TestPreparedRenditionGuardLostAckKnownHistoryStillRequiresWriter(t *testing.T) {
	f := newFixture(t)
	writer := f.addWriter(t)
	tree := inlineGuardTree(t, f)
	raw, proof := renditionGuardBytes(t, f, tree, writer, []byte("lost rendition ACK"), "exif", "")
	wrapped, err := boundNativeCommitStorage(tree)
	require.NoError(t, err)
	wrapped.Storage = lostPreparedAckStorage{wrapped.Storage}
	ctx, _, err := PreparedRenditionContext(context.Background(), tree, writer.GetPublic(), raw, proof)
	require.NoError(t, err)
	_, err = tree.AddRawChanges(ctx, objecttree.RawChangesPayload{NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw}})
	require.ErrorContains(t, err, "lost ACK")
	stored, err := wrapped.Storage.Get(context.Background(), raw.Id)
	require.NoError(t, err)
	require.Equal(t, raw.RawChange, stored.RawChange)
	require.NotZero(t, stored.AddSeq)
	_, err = CheckPreparedRendition(context.Background(), f.acl, writer.GetPublic(), tree.Header(), raw, proof, false)
	require.NoError(t, err)
	f.remove(t, writer)
	_, err = CheckPreparedRendition(context.Background(), f.acl, writer.GetPublic(), tree.Header(), raw, proof, false)
	require.ErrorIs(t, err, list.ErrInsufficientPermissions)
}
