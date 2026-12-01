package commitguard

import (
	"context"
	"testing"

	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/commonspace/object/tree/treestorage"
	"github.com/anyproto/any-sync/util/crypto"
	"github.com/stretchr/testify/require"
)

func sourcePayload(t *testing.T, f *fixture, owner crypto.PrivKey, source string) treestorage.TreeStorageCreatePayload {
	t.Helper()
	identity, err := managedsource.NewIdentity(owner.GetPublic().Account(), "synthetic-native-network", f.space.Id(),
		managedsource.Key{ProviderID: "pinkha.anytype", WorkspaceID: "synthetic-workspace", SourceNamespace: "synthetic-source", SourceID: source})
	require.NoError(t, err)
	root, err := managedsource.NativeRoot(identity)
	require.NoError(t, err)
	return treestorage.TreeStorageCreatePayload{RootRawChange: root, Changes: []*treechangeproto.RawTreeChangeWithId{root}, Heads: []string{root.Id}}
}
func sourceFixture(t *testing.T) (*fixture, crypto.PrivKey) {
	t.Helper()
	f := newFixture(t)
	owner := f.addWriter(t)
	payload := sourcePayload(t, f, owner, t.Name())
	storage, attempted, err := StoreCurrentSourceRoot(context.Background(), f.space, f.acl, owner.GetPublic(), payload)
	require.NoError(t, err)
	require.True(t, attempted)
	tree, err := Builder(nil)(storage, f.acl)
	require.NoError(t, err)
	tree.Lock()
	t.Cleanup(func() { tree.Unlock(); require.NoError(t, tree.Close()) })
	f.tree = tree
	return f, owner
}
func TestManagedSourceNativeFinalWriterFence(t *testing.T) {
	for _, mode := range []string{"revocation", "head advance", "cancellation"} {
		t.Run(mode, func(t *testing.T) {
			f, owner := sourceFixture(t)
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			bound, guard, err := ManagedSourceDocumentContext(ctx, f.tree, owner.GetPublic())
			require.NoError(t, err)
			prepared := ""
			_, err = f.tree.AddContentWithValidator(bound, objecttree.SignableChangeContent{
				Key: owner, Data: []byte("synthetic source signed envelope"), DataType: "editor_blocks"},
				func(change objecttree.StorageChange) error {
					prepared = change.Id
					switch mode {
					case "revocation":
						f.remove(t, owner)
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
			require.NotEmpty(t, prepared)
			require.Nil(t, guard.committed)
			has, readErr := f.tree.Storage().Has(context.Background(), prepared)
			require.NoError(t, readErr)
			require.False(t, has)
		})
	}
}
func TestManagedSourceForeignSignatureAndUnsignedRootDoNotEstablishOwnership(t *testing.T) {
	f, owner := sourceFixture(t)
	foreign := f.addWriter(t)
	_, _, err := ManagedSourceDocumentContext(context.Background(), f.tree, foreign.GetPublic())
	require.ErrorIs(t, err, ErrNativeCommitGuard)
	_, _, err = ManagedDocumentContext(context.Background(), f.tree, owner.GetPublic())
	require.ErrorIs(t, err, ErrNativeCommitGuard, "new derived class cannot masquerade as old signed class")
	_, _, err = managedsource.VerifyEnvelope(f.tree.Header(), f.tree.Header())
	require.Error(t, err, "deterministic unsigned root is not a signed bootstrap")
	// Construct a real native foreign-author change using the original tree API.
	// The source-specific verifier must reject this otherwise ACL-valid signature.
	rawTree, err := objecttree.BuildObjectTree(f.tree.Storage(), f.acl)
	require.NoError(t, err)
	rawTree.Lock()
	added, err := rawTree.AddContent(context.Background(), objecttree.SignableChangeContent{
		Key: foreign, Data: []byte("forged source bootstrap claim"), DataType: "objects"})
	require.NoError(t, err)
	require.Len(t, added.Added, 1)
	_, _, err = managedsource.VerifyEnvelope(f.tree.Header(), added.Added[0].RawTreeChangeWithId())
	require.ErrorIs(t, err, managedsource.ErrCorrupt)
	rawTree.Unlock()
	require.NoError(t, rawTree.Close())
}
func TestManagedSourceRootUsesActualCurrentACLAndStorageFence(t *testing.T) {
	for _, mode := range []string{"foreign account", "revocation", "cancellation", "accepted"} {
		t.Run(mode, func(t *testing.T) {
			f := newFixture(t)
			owner := f.addWriter(t)
			payload := sourcePayload(t, f, owner, t.Name())
			author := owner.GetPublic()
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			switch mode {
			case "foreign account":
				author = f.keys.SignKey.GetPublic()
			case "revocation":
				f.remove(t, owner)
			case "cancellation":
				cancel()
			}
			before, after := false, false
			storage := &observingRootStorage{SpaceStorage: f.space,
				before: func() { before = true; require.False(t, aclUnlocked(t, f.acl)) },
				after:  func() { after = true; require.False(t, aclUnlocked(t, f.acl)) }}
			_, attempted, err := StoreCurrentSourceRoot(ctx, storage, f.acl, author, payload)
			if mode == "accepted" {
				require.NoError(t, err)
				require.True(t, attempted && before && after)
				require.True(t, aclUnlocked(t, f.acl))
			} else {
				require.Error(t, err)
				require.False(t, attempted || before || after)
				_, readErr := f.space.TreeStorage(context.Background(), payload.RootRawChange.Id)
				require.Error(t, readErr)
			}
		})
	}
}
