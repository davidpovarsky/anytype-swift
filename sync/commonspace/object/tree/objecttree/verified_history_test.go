package objecttree

import (
	"bytes"
	"context"
	"sync/atomic"
	"testing"

	"github.com/anyproto/any-sync/commonspace/headsync/headstorage"
	"github.com/anyproto/any-sync/commonspace/object/accountdata"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/cidutil"
	"github.com/anyproto/any-sync/util/crypto"
	"github.com/stretchr/testify/require"
)

func signedVerifiedHistoryRows(t *testing.T) (*treechangeproto.RawTreeChangeWithId, []StorageChange) {
	t.Helper()
	keys, err := accountdata.NewRandom()
	require.NoError(t, err)
	builder := NewChangeBuilder(crypto.NewKeyStorage(), nil)
	_, root, err := builder.BuildRoot(InitialContent{PrivKey: keys.SignKey, AclHeadId: "acl", SpaceId: "space", ChangeType: "object", Timestamp: 1})
	require.NoError(t, err)
	builder = NewChangeBuilder(crypto.NewKeyStorage(), root)
	change, raw, err := builder.Build(BuilderContent{
		TreeHeadIds: []string{root.Id}, AclHeadId: "acl", SnapshotBaseId: root.Id,
		PrivKey: keys.SignKey, Content: []byte("original payload"), Timestamp: 2, Unencrypted: true,
	})
	require.NoError(t, err)
	return root, []StorageChange{
		{Id: root.Id, TreeId: root.Id, RawChange: bytes.Clone(root.RawChange), ChangeSize: len(root.RawChange), SnapshotCounter: 1},
		{Id: raw.Id, TreeId: root.Id, RawChange: bytes.Clone(raw.RawChange), PrevIds: append([]string(nil), change.PreviousIds...), SnapshotId: root.Id, ChangeSize: len(raw.RawChange)},
	}
}

func TestVerifiedHistorySignedRowsAndClosedGraph(t *testing.T) {
	ctx := context.Background()
	root, rows := signedVerifiedHistoryRows(t)
	changes, records, err := decodeVerifiedHistoryRows(ctx, root, rows)
	require.NoError(t, err)
	require.Len(t, records, 2)
	_, err = completeVerifiedHistoryGraph(root.Id, []string{rows[1].Id}, changes)
	require.NoError(t, err)
	rows[1].RawChange[0] ^= 1
	_, _, err = decodeVerifiedHistoryRows(ctx, root, rows)
	require.ErrorIs(t, err, ErrIncorrectCid)
	root, rows = signedVerifiedHistoryRows(t)
	var raw treechangeproto.RawTreeChange
	require.NoError(t, raw.UnmarshalVT(rows[1].RawChange))
	raw.Signature[0] ^= 1
	rows[1].RawChange, err = raw.MarshalVT()
	require.NoError(t, err)
	rows[1].Id, err = cidutil.NewCidFromBytes(rows[1].RawChange)
	require.NoError(t, err)
	rows[1].ChangeSize = len(rows[1].RawChange)
	_, _, err = decodeVerifiedHistoryRows(ctx, root, rows)
	require.ErrorIs(t, err, ErrIncorrectSignature)
	for name, graph := range map[string]map[string]*Change{
		"missing parent":            {"root": {Id: "root", IsSnapshot: true}, "head": {Id: "head", PreviousIds: []string{"missing"}, SnapshotId: "root"}},
		"cycle":                     {"root": {Id: "root", IsSnapshot: true}, "head": {Id: "head", PreviousIds: []string{"other"}, SnapshotId: "root"}, "other": {Id: "other", PreviousIds: []string{"head"}, SnapshotId: "root"}},
		"unreachable stored branch": {"root": {Id: "root", IsSnapshot: true}, "head": {Id: "head", PreviousIds: []string{"root"}, SnapshotId: "root"}, "extra": {Id: "extra", PreviousIds: []string{"root"}, SnapshotId: "root"}},
	} {
		t.Run(name, func(t *testing.T) {
			_, err := completeVerifiedHistoryGraph("root", []string{"head"}, graph)
			require.ErrorIs(t, err, ErrVerifiedHistoryUnavailable)
		})
	}
}

func TestVerifiedHistoryCompleteStorageIncludesZeroSequence(t *testing.T) {
	ctx := context.Background()
	db := newTestStore(t)
	heads, err := headstorage.New(ctx, db)
	require.NoError(t, err)
	root, rows := signedVerifiedHistoryRows(t)
	prior := StorageChangeBuilder
	StorageChangeBuilder = NewChangeBuilder
	t.Cleanup(func() { StorageChangeBuilder = prior })
	original, err := CreateStorage(ctx, root, heads, db)
	require.NoError(t, err)
	store := original.(*storage)
	store.SetAddSeq(&atomic.Uint64{})
	rows[1].OrderId = lexId.Next(store.root.OrderId)
	require.NoError(t, store.AddAll(ctx, rows[1:], []string{rows[1].Id}, root.Id))
	observed, err := store.readCompleteRawHistory(ctx)
	require.NoError(t, err)
	require.Len(t, observed.rows, 2, "the original root with AddSeq zero must not disappear from the completeness proof")
	changes, _, err := decodeVerifiedHistoryRows(ctx, root, observed.rows)
	require.NoError(t, err)
	_, err = completeVerifiedHistoryGraph(root.Id, observed.heads, changes)
	require.NoError(t, err)
	require.NoError(t, db.Close())
	failed, err := store.readCompleteRawHistory(ctx)
	require.Error(t, err)
	require.Empty(t, failed.rows, "a failed original read cannot return partial success")
}
