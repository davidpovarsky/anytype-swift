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

func TestManagedStructuralRelationGuardExactCurrentOwner(t *testing.T) {
	for _, mode := range []string{"append", "revoked", "cancelled"} {
		t.Run(mode, func(t *testing.T) {
			f := newManagedStructuralFixture(t)
			writer := f.addWriter(t)
			payload := []byte("already schema-checked original objects relation payload")
			stamp := time.Now().Unix()
			raw, err := f.tree.PrepareChange(objecttree.SignableChangeContent{Key: writer, Data: payload, DataType: "objects", Timestamp: stamp, ShouldBeEncrypted: false})
			require.NoError(t, err)
			_, _, err = ManagedStructuralPreparedContext(context.Background(), f.tree, writer.GetPublic(), raw, payload, "objects", stamp)
			require.Error(t, err, "old structural constructor cannot acquire relation authority")
			_, _, err = ManagedStructuralAssetPreparedContext(context.Background(), f.tree, writer.GetPublic(), raw, payload, stamp)
			require.Error(t, err, "asset admission cannot acquire objects authority")
			require.Error(t, CheckManagedStructuralRelationPayload(context.Background(), f.tree, writer.GetPublic(), raw, []byte("substitute"), stamp))
			require.Error(t, CheckManagedStructuralRelationPayload(context.Background(), f.tree, writer.GetPublic(), raw, payload, stamp+1))
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			bound, guard, err := ManagedStructuralRelationPreparedContext(ctx, f.tree, writer.GetPublic(), raw, payload, stamp)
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
