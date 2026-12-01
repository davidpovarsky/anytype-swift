package commitguard

import (
	"context"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/stretchr/testify/require"
	"testing"
)

func TestPreparedDefinitionRootRequiresClosedKindAndCurrentAuthority(t *testing.T) {
	for _, kind := range []string{"type", "collection"} {
		for _, mode := range []string{"current", "wrong-kind", "ordinary-object-route", "foreign-space", "revoked", "head-advanced", "canceled"} {
			t.Run(kind+"/"+mode, func(t *testing.T) {
				f := newFixture(t)
				writer := f.addWriter(t)
				spaceID := f.space.Id()
				if mode == "foreign-space" {
					spaceID = "foreign"
				}
				raw, err := objecttree.CreateObjectTreeRoot(objecttree.ObjectTreeCreatePayload{PrivKey: writer, SpaceId: spaceID, ChangeType: kind, Seed: []byte(t.Name()), Timestamp: 1}, f.acl)
				require.NoError(t, err)
				ctx, cancel := context.WithCancel(context.Background())
				defer cancel()
				expected := kind
				switch mode {
				case "wrong-kind":
					if kind == "type" {
						expected = "collection"
					} else {
						expected = "type"
					}
				case "revoked":
					f.remove(t, writer)
				case "head-advanced":
					_ = f.addWriter(t)
				case "canceled":
					cancel()
				}
				if mode == "ordinary-object-route" {
					err = CheckPreparedRoot(ctx, f.space, f.acl, writer.GetPublic(), raw)
				} else {
					err = CheckPreparedDefinitionRoot(ctx, f.space, f.acl, writer.GetPublic(), raw, expected)
				}
				if mode == "current" {
					require.NoError(t, err)
				} else {
					require.Error(t, err)
				}
				_, err = f.space.TreeStorage(context.Background(), raw.Id)
				require.Error(t, err, "admission alone must never append a native root")
			})
		}
	}
}
