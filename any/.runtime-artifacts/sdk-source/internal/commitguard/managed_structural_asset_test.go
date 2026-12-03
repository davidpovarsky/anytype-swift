package commitguard

import (
	"context"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/stretchr/testify/require"
	"testing"
	"time"
)

func TestManagedStructuralAssetGuardExactCurrentOwner(t *testing.T) {
	for _, mode := range []string{"append", "revoked", "cancelled"} {
		t.Run(mode, func(t *testing.T) {
			f := newManagedStructuralFixture(t)
			writer := f.addWriter(t)
			payload := []byte("already parsed original managed-asset-v2 payload")
			stamp := time.Now().Unix()
			raw, err := f.tree.PrepareChange(objecttree.SignableChangeContent{Key: writer, Data: payload, DataType: ManagedAssetDataset, Timestamp: stamp, ShouldBeEncrypted: false})
			require.NoError(t, err)
			_, _, err = ManagedStructuralPreparedContext(context.Background(), f.tree, writer.GetPublic(), raw, payload, ManagedAssetDataset, stamp)
			require.Error(t, err, "old structural constructor cannot acquire new asset authority")
			require.Error(t, CheckManagedStructuralAssetPayload(context.Background(), f.tree, writer.GetPublic(), raw, []byte("substitute"), stamp))
			require.Error(t, CheckManagedStructuralAssetPayload(context.Background(), f.tree, writer.GetPublic(), raw, payload, stamp+1))
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			bound, guard, err := ManagedStructuralAssetPreparedContext(ctx, f.tree, writer.GetPublic(), raw, payload, stamp)
			require.NoError(t, err)
			if mode == "revoked" {
				f.remove(t, writer)
			} else if mode == "cancelled" {
				cancel()
			}
			_, err = f.tree.AddRawChanges(bound, objecttree.RawChangesPayload{NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw}})
			if mode == "append" {
				require.NoError(t, err)
				require.NotNil(t, guard.committed)
				stored, err := f.tree.Storage().Get(context.Background(), raw.Id)
				require.NoError(t, err)
				require.Equal(t, raw.RawChange, stored.RawChange)
				_, err = f.tree.AddRawChanges(bound, objecttree.RawChangesPayload{NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw}})
				require.ErrorIs(t, err, ErrNativeCommitGuard)
			} else {
				require.Nil(t, guard.committed)
				if mode == "revoked" {
					require.ErrorIs(t, err, list.ErrInsufficientPermissions)
				} else {
					require.ErrorIs(t, err, context.Canceled)
				}
				has, err := f.tree.Storage().Has(context.Background(), raw.Id)
				require.NoError(t, err)
				require.False(t, has)
			}
		})
	}
}
