package spaceobjects

import (
	"bytes"
	"context"
	"path/filepath"
	"testing"
	"time"

	anystore "github.com/anyproto/any-store"
	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync/commonspace/object/accountdata"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/acl/recordverifier"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/commonspace/object/tree/treestorage"
	"github.com/anyproto/any-sync/commonspace/spacepayloads"
	"github.com/anyproto/any-sync/commonspace/spacestorage"
	"github.com/anyproto/any-sync/util/crypto"
	"github.com/stretchr/testify/require"
)

// Real signed trees and independent persistent stores exercise the wire/ACL
// boundary. This is not an authenticated app or network acceptance test.
func TestManagedDocumentSignedWireRoundtrip(t *testing.T) {
	for _, managed := range []bool{true, false} {
		name, changeType := "managed", ManagedDocumentChangeType
		if !managed {
			name, changeType = "ordinary-encrypted", "object"
		}
		t.Run(name, func(t *testing.T) {
			ctx := context.Background()
			require.NoError(t, validateEncryptionClass(changeType, managed))
			keys, err := accountdata.NewRandom()
			require.NoError(t, err)
			master, _, err := crypto.GenerateRandomEd25519KeyPair()
			require.NoError(t, err)
			metadata, _, err := crypto.GenerateRandomEd25519KeyPair()
			require.NoError(t, err)
			payload, err := spacepayloads.StoragePayloadForSpaceCreate(spacepayloads.SpaceCreatePayload{
				SigningKey: keys.SignKey, SpaceType: "space", ReplicationKey: 10,
				MasterKey: master, ReadKey: crypto.NewAES(), MetadataKey: metadata,
				Metadata: []byte("synthetic managed document acceptance"),
			})
			require.NoError(t, err)
			open := func(file string) spacestorage.SpaceStorage {
				db, err := anystore.Open(ctx, filepath.Join(t.TempDir(), file), &anystore.Config{ReadConnections: 2})
				require.NoError(t, err)
				t.Cleanup(func() { require.NoError(t, db.Close()) })
				sp, err := spacestorage.Create(ctx, db, payload)
				require.NoError(t, err)
				return sp
			}
			writerSpace, receiverSpace := open("writer.db"), open("receiver.db")
			aclStorage, err := writerSpace.AclStorage()
			require.NoError(t, err)
			acl, err := list.BuildAclListWithIdentity(keys, aclStorage, recordverifier.NewValidateFull())
			require.NoError(t, err)
			root, err := objecttree.CreateObjectTreeRoot(objecttree.ObjectTreeCreatePayload{
				PrivKey: keys.SignKey, ChangeType: changeType, SpaceId: writerSpace.Id(),
				IsEncrypted: !managed, Seed: bytes.Repeat([]byte{7}, 32), Timestamp: time.Now().Unix(),
			}, acl)
			require.NoError(t, err)
			verifiedRoot, err := parseVerifiedRoot(root)
			require.NoError(t, err)
			require.Equal(t, changeType, verifiedRoot.ChangeType)
			require.False(t, verifiedRoot.IsDerived)
			create := func(sp spacestorage.SpaceStorage) objecttree.ObjectTree {
				st, err := sp.CreateTreeStorage(ctx, treestorage.TreeStorageCreatePayload{
					RootRawChange: root, Heads: []string{root.Id},
				})
				require.NoError(t, err)
				tree, err := objecttree.BuildObjectTree(st, acl)
				require.NoError(t, err)
				return tree
			}
			writer, receiver := create(writerSpace), create(receiverSpace)
			t.Cleanup(func() { require.NoError(t, writer.Close()) })
			t.Cleanup(func() { require.NoError(t, receiver.Close()) })
			a := &anyenc.Arena{}
			content := "שלום **Notebook ↔ Pinkha**\n|תא|value|"
			encoded, err := object.NewCodec().Encode(&crdt.Change{
				Dataset: "editor_blocks", DataVersion: "test-v1",
				Records: []crdt.RecordChange{{Id: "paragraph", Upsert: true,
					Ops: []crdt.Op{{Type: crdt.OpSet, Path: []string{"text"}, Payload: a.NewString(content)}}}},
			})
			require.NoError(t, err)
			writer.Lock()
			added, err := writer.AddContent(ctx, objecttree.SignableChangeContent{
				Key: keys.SignKey, Data: encoded, DataType: "editor_blocks", ShouldBeEncrypted: !managed,
			})
			writer.Unlock()
			require.NoError(t, err)
			require.Len(t, added.Added, 1)
			raw := added.Added[0].RawTreeChangeWithId()
			wire, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), root).Unmarshall(raw, true)
			require.NoError(t, err)
			require.Equal(t, keys.SignKey.GetPublic().Account(), wire.Identity.Account())
			require.NotEmpty(t, wire.Signature)
			if managed {
				require.Empty(t, wire.ReadKeyId)
				require.Equal(t, encoded, wire.Data, "node-readable payload must need no content key")
				decoded, err := object.NewCodec().Decode(wire.Data)
				require.NoError(t, err)
				require.Equal(t, content, decoded.Records[0].Ops[0].Payload.GetString())
			} else {
				require.NotEmpty(t, wire.ReadKeyId)
				require.NotEqual(t, encoded, wire.Data, "ordinary document must stay encrypted")
			}
			receive := func(raw *treechangeproto.RawTreeChangeWithId) error {
				receiver.Lock()
				defer receiver.Unlock()
				_, err := receiver.AddRawChanges(ctx, objecttree.RawChangesPayload{
					NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw},
				})
				return err
			}
			require.NoError(t, receive(raw))
			require.NoError(t, receive(raw), "replayed signed change must be idempotent")
			has, err := receiver.Storage().Has(ctx, raw.Id)
			require.NoError(t, err)
			require.True(t, has)
			foreign, err := accountdata.NewRandom()
			require.NoError(t, err)
			acl.RLock()
			aclHead := acl.Head().Id
			acl.RUnlock()
			_, forged, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), root).Build(objecttree.BuilderContent{
				TreeHeadIds: []string{raw.Id}, AclHeadId: aclHead, SnapshotBaseId: root.Id,
				PrivKey: foreign.SignKey, Content: encoded, DataType: "editor_blocks",
				Timestamp: time.Now().Unix(), Unencrypted: true,
			})
			require.NoError(t, err)
			require.Error(t, receive(forged), "foreign signed identity must not write either document class")
			has, err = receiver.Storage().Has(ctx, forged.Id)
			require.NoError(t, err)
			require.False(t, has, "rejected account must not enter persisted history")
		})
	}
}
