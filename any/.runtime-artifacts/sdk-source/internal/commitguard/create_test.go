package commitguard

import (
	"context"
	"errors"
	"testing"

	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/commonspace/object/tree/treestorage"
	"github.com/anyproto/any-sync/commonspace/spacestorage"
	"github.com/anyproto/any-sync/util/crypto"
	"github.com/stretchr/testify/require"
)

func ordinaryRoot(t *testing.T, f *fixture, writer crypto.PrivKey, spaceID string) treestorage.TreeStorageCreatePayload {
	t.Helper()
	raw, err := objecttree.CreateObjectTreeRoot(objecttree.ObjectTreeCreatePayload{PrivKey: writer, SpaceId: spaceID, ChangeType: "object", Seed: []byte(t.Name()), Timestamp: 1}, f.acl)
	require.NoError(t, err)
	return treestorage.TreeStorageCreatePayload{RootRawChange: raw, Changes: []*treechangeproto.RawTreeChangeWithId{raw}, Heads: []string{raw.Id}}
}

func TestNativeCurrentWriterRootRefusesAfterSigning(t *testing.T) {
	for _, mode := range []string{"revocation", "head advance", "cancellation"} {
		t.Run(mode, func(t *testing.T) {
			f := newFixture(t)
			writer := f.addWriter(t)
			payload := ordinaryRoot(t, f, writer, f.space.Id())
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			switch mode {
			case "revocation":
				f.remove(t, writer)
			case "head advance":
				_ = f.addWriter(t)
			case "cancellation":
				cancel()
			}
			_, attempted, err := StoreCurrentRoot(ctx, f.space, f.acl, writer.GetPublic(), payload)
			require.False(t, attempted)
			switch mode {
			case "revocation":
				require.ErrorIs(t, err, list.ErrInsufficientPermissions)
			case "head advance":
				require.ErrorIs(t, err, ErrNativeACLChanged)
			case "cancellation":
				require.ErrorIs(t, err, context.Canceled)
			}
			_, err = f.space.TreeStorage(context.Background(), payload.RootRawChange.Id)
			require.Error(t, err, "refused root must not exist")
		})
	}
}

type observingRootStorage struct {
	spacestorage.SpaceStorage
	before, after func()
	afterError    error
}

func (s *observingRootStorage) CreateTreeStorage(ctx context.Context, payload treestorage.TreeStorageCreatePayload) (objecttree.Storage, error) {
	s.before()
	stored, err := s.SpaceStorage.CreateTreeStorage(ctx, payload)
	s.after()
	if err == nil && s.afterError != nil {
		return stored, s.afterError
	}
	return stored, err
}

func TestNativeCurrentWriterRootHoldsACLThroughActualStorage(t *testing.T) {
	f := newFixture(t)
	payload := ordinaryRoot(t, f, f.keys.SignKey, f.space.Id())
	before, after := false, false
	storage := &observingRootStorage{SpaceStorage: f.space, before: func() { before = true; require.False(t, aclUnlocked(t, f.acl)) }, after: func() { after = true; require.False(t, aclUnlocked(t, f.acl)) }}
	tree, attempted, err := StoreCurrentRoot(context.Background(), storage, f.acl, f.keys.SignKey.GetPublic(), payload)
	require.NoError(t, err)
	require.True(t, attempted && before && after)
	require.True(t, aclUnlocked(t, f.acl))
	require.Equal(t, payload.RootRawChange.Id, tree.Id())
	stored, err := f.space.TreeStorage(context.Background(), payload.RootRawChange.Id)
	require.NoError(t, err)
	root, err := stored.Root(context.Background())
	require.NoError(t, err)
	require.Equal(t, payload.RootRawChange.RawChange, root.RawChange)
}

func TestNativeCurrentWriterRootPreservesUncertainStoredID(t *testing.T) {
	f := newFixture(t)
	payload := ordinaryRoot(t, f, f.keys.SignKey, f.space.Id())
	failed := errors.New("synthetic failure after actual durable root")
	storage := &observingRootStorage{SpaceStorage: f.space, before: func() {}, after: func() {}, afterError: failed}
	_, attempted, err := StoreCurrentRoot(context.Background(), storage, f.acl, f.keys.SignKey.GetPublic(), payload)
	require.ErrorIs(t, err, failed)
	require.True(t, attempted)
	stored, err := f.space.TreeStorage(context.Background(), payload.RootRawChange.Id)
	require.NoError(t, err)
	require.Equal(t, payload.RootRawChange.Id, stored.Id())
}

func TestNativeCurrentWriterRootRejectsForgedScopeAndEnvelope(t *testing.T) {
	for _, mode := range []string{"foreign space", "different author", "wrong CID", "wrong heads", "extra change", "derived"} {
		t.Run(mode, func(t *testing.T) {
			f := newFixture(t)
			writer := f.keys.SignKey
			payload := ordinaryRoot(t, f, writer, f.space.Id())
			author := writer.GetPublic()
			switch mode {
			case "foreign space":
				payload = ordinaryRoot(t, f, writer, "foreign-space")
			case "different author":
				other, _, err := crypto.GenerateRandomEd25519KeyPair()
				require.NoError(t, err)
				author = other.GetPublic()
			case "wrong CID":
				payload.RootRawChange.RawChange = append(payload.RootRawChange.RawChange, 0)
			case "wrong heads":
				payload.Heads = []string{"foreign"}
			case "extra change":
				payload.Changes = append(payload.Changes, payload.RootRawChange)
			case "derived":
				root, err := objecttree.DeriveObjectTreeRoot(objecttree.ObjectTreeDerivePayload{SpaceId: f.space.Id(), ChangeType: "object"}, nil)
				require.NoError(t, err)
				payload = treestorage.TreeStorageCreatePayload{RootRawChange: root, Heads: []string{root.Id}, Changes: []*treechangeproto.RawTreeChangeWithId{root}}
			}
			_, attempted, err := StoreCurrentRoot(context.Background(), f.space, f.acl, author, payload)
			require.Error(t, err)
			require.False(t, attempted)
		})
	}
}
