package object

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"testing"

	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
)

func managedAssetFixture(t *testing.T) *Object {
	t.Helper()
	o := newManagedWriterFixture(t)
	o.plaintextSpecs[commitguard.ManagedDocumentChangeType].Datasets[commitguard.ManagedAssetDataset] = struct{}{}
	require.NoError(t, o.ctrl.RegisterHandler(context.Background(), ManagedAssetRegistration()))
	return o
}

func assetUpload(data []byte) space.ManagedAssetUpload {
	digest := sha256.Sum256(data)
	return space.ManagedAssetUpload{MutationID: uuid.NewString(), Name: "קובץ.png", Mime: "image/png",
		Size: int64(len(data)), SHA256: hex.EncodeToString(digest[:]), IfVersion: "captured-editor-version", Consent: true}
}

func TestManagedAssetWireAndImmutableIntent(t *testing.T) {
	ctx := context.Background()
	o := managedAssetFixture(t)
	seed, err := o.LocalWrite(ctx, conditionalBlockChange(t, "original", true))
	require.NoError(t, err)
	data := []byte("synthetic managed bytes")
	input := assetUpload(data)
	ref, err := o.AttachManagedAsset(ctx, input, data, &seed.ApplySeq)
	require.NoError(t, err)
	head := o.tree.Heads()[0]
	stored, err := o.tree.Storage().Get(ctx, head)
	require.NoError(t, err)
	decoded, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), o.tree.Header()).
		Unmarshall(stored.RawTreeChangeWithId(), true)
	require.NoError(t, err)
	require.Empty(t, decoded.ReadKeyId)
	require.Equal(t, commitguard.ManagedAssetDataset, decoded.DataType)
	change, err := NewCodec().Decode(decoded.Data)
	require.NoError(t, err)
	require.Len(t, change.Records, 1)
	row, err := parseManagedAsset(change.Records[0].Ops[0].Payload.GetStringBytes(),
		change.Records[0].Id, o.spaceId, o.Id(), o.signKey.GetPublic().Account())
	require.NoError(t, err)
	require.Equal(t, ref, row.Ref)
	require.Equal(t, data, row.Data)
	raw := new(treechangeproto.RawTreeChange)
	require.NoError(t, raw.UnmarshalVT(stored.RawTreeChangeWithId().RawChange))
	require.NotEmpty(t, raw.Signature, "asset bytes are server-readable inside a signed change")

	duplicate, err := o.AttachManagedAsset(ctx, input, data, nil)
	require.NoError(t, err)
	require.Equal(t, ref, duplicate)
	require.Equal(t, []string{head}, o.tree.Heads(), "exact retry never appends")
	_, err = o.LocalWrite(ctx, change)
	require.ErrorIs(t, err, crdt.ErrValidation, "generic writer cannot append a managed asset")
	require.Equal(t, []string{head}, o.tree.Heads())

	ordinary := newObjectRowCASFixture(t)
	_, err = ordinary.AttachManagedAsset(ctx, input, data, &seed.ApplySeq)
	require.ErrorIs(t, err, space.ErrUnsupported)
	_, _, err = ordinary.ReadManagedAsset(ctx, ref.FileID)
	require.ErrorIs(t, err, space.ErrUnsupported)
}

func TestManagedAssetStaleCASAndRevokedACLLeaveNoRecord(t *testing.T) {
	ctx := context.Background()
	o := managedAssetFixture(t)
	writer := blockAddWriter(t, o)
	o.signKey = writer
	first, err := o.LocalWrite(ctx, conditionalBlockChange(t, "before", true))
	require.NoError(t, err)
	second, err := o.LocalWrite(ctx, conditionalBlockChange(t, "after", false))
	require.NoError(t, err)
	head := append([]string(nil), o.tree.Heads()...)
	data := []byte("synthetic")
	input := assetUpload(data)
	_, err = o.AttachManagedAsset(ctx, input, data, &first.ApplySeq)
	require.ErrorIs(t, err, space.ErrManagedAssetStale)
	require.Equal(t, head, o.tree.Heads())

	prepared := ""
	o.tree = &blockCommitInterceptor{ObjectTree: o.tree, prepared: func(change objecttree.StorageChange) error {
		prepared = change.Id
		blockRemoveWriter(t, o, writer)
		return nil
	}}
	_, err = o.AttachManagedAsset(ctx, input, data, &second.ApplySeq)
	require.ErrorIs(t, err, list.ErrInsufficientPermissions)
	require.NotEmpty(t, prepared)
	require.Equal(t, head, o.tree.Heads())
	stored, err := o.tree.Storage().Has(ctx, prepared)
	require.NoError(t, err)
	require.False(t, stored)
	page, err := o.ListManagedAssets(ctx, "", 1)
	require.NoError(t, err)
	require.Empty(t, page.Assets)
}
