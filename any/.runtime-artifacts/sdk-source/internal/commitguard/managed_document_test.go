package commitguard

import (
	"bytes"
	"context"
	"testing"
	"time"

	"github.com/anyproto/any-sync/commonspace/object/accountdata"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treestorage"
	"github.com/anyproto/any-sync/consensus/consensusproto"
	"github.com/stretchr/testify/require"
)

func newManagedFixture(t *testing.T) *fixture {
	t.Helper()
	f := newFixture(t)
	root, err := objecttree.CreateObjectTreeRoot(objecttree.ObjectTreeCreatePayload{
		PrivKey: f.keys.SignKey, SpaceId: f.space.Id(), ChangeType: ManagedDocumentChangeType,
		IsEncrypted: false, Seed: bytes.Repeat([]byte{11}, 32), Timestamp: time.Now().Unix(),
	}, f.acl)
	require.NoError(t, err)
	storage, err := f.space.CreateTreeStorage(context.Background(),
		treestorage.TreeStorageCreatePayload{RootRawChange: root, Heads: []string{root.Id}})
	require.NoError(t, err)
	tree, err := Builder(nil)(storage, f.acl)
	require.NoError(t, err)
	tree.Lock()
	t.Cleanup(func() { tree.Unlock(); require.NoError(t, tree.Close()) })
	f.tree = tree
	return f
}

func TestManagedDocumentCommitGuardBoundaries(t *testing.T) {
	for _, tc := range []struct {
		name, dataset                        string
		encrypted, ordinaryContext, accepted bool
	}{
		{"properties", "objects", false, false, true},
		{"editor", "editor_blocks", false, false, true},
		{"foreign-dataset", "private", false, false, false},
		{"encrypted-managed", "objects", true, false, false},
		{"ordinary-context", "objects", false, true, false},
	} {
		t.Run(tc.name, func(t *testing.T) {
			f := newManagedFixture(t)
			makeContext := ManagedDocumentContext
			if tc.ordinaryContext {
				makeContext = Context
			}
			ctx, guard, err := makeContext(context.Background(), f.tree, f.keys.SignKey.GetPublic())
			require.NoError(t, err)
			result, err := f.tree.AddContent(ctx, objecttree.SignableChangeContent{
				Key: f.keys.SignKey, Data: []byte("synthetic managed payload"),
				DataType: tc.dataset, ShouldBeEncrypted: tc.encrypted})
			if tc.accepted {
				require.NoError(t, err)
				require.Len(t, result.Added, 1)
				require.NotNil(t, guard.committed)
				_, err = f.tree.AddContent(ctx, objecttree.SignableChangeContent{
					Key: f.keys.SignKey, Data: []byte("token reuse"), DataType: tc.dataset})
				require.ErrorIs(t, err, ErrNativeCommitGuard)
			} else {
				require.ErrorIs(t, err, ErrNativeCommitGuard)
				require.Nil(t, guard.committed)
			}
		})
	}
	t.Run("ordinary-root", func(t *testing.T) {
		f := newFixture(t)
		_, _, err := ManagedDocumentContext(context.Background(), f.tree, f.keys.SignKey.GetPublic())
		require.ErrorIs(t, err, ErrNativeCommitGuard)
	})
}

func TestManagedDocumentCurrentACLCommitFence(t *testing.T) {
	for _, mode := range []string{"revocation", "head advance", "cancellation", "readonly"} {
		t.Run(mode, func(t *testing.T) {
			f := newManagedFixture(t)
			writer := f.addWriter(t)
			if mode == "readonly" {
				reader, err := accountdata.NewRandom()
				require.NoError(t, err)
				aclRecord(t, f.acl, func() (*consensusproto.RawRecord, error) {
					return f.acl.RecordBuilder().BuildAccountsAdd(list.AccountsAddPayload{
						Additions: []list.AccountAdd{{Identity: reader.SignKey.GetPublic(),
							Permissions: list.AclPermissionsReader, Metadata: []byte("synthetic reader")}}})
				})
				writer = reader.SignKey
			}
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			bound, guard, err := ManagedDocumentContext(ctx, f.tree, writer.GetPublic())
			require.NoError(t, err)
			var prepared string
			_, err = f.tree.AddContentWithValidator(bound, objecttree.SignableChangeContent{
				Key: writer, Data: []byte("signed managed change"), DataType: "editor_blocks"},
				func(change objecttree.StorageChange) error {
					prepared = change.Id
					switch mode {
					case "revocation":
						f.remove(t, writer)
					case "head advance":
						_ = f.addWriter(t)
					case "cancellation":
						cancel()
					}
					return nil
				})
			switch mode {
			case "cancellation":
				require.ErrorIs(t, err, context.Canceled)
			case "head advance":
				require.ErrorIs(t, err, ErrNativeACLChanged)
			default:
				require.ErrorIs(t, err, list.ErrInsufficientPermissions)
			}
			require.Nil(t, guard.committed)
			if prepared != "" {
				has, readErr := f.tree.Storage().Has(context.Background(), prepared)
				require.NoError(t, readErr)
				require.False(t, has)
			}
		})
	}
}
