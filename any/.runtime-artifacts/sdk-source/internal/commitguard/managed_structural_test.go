package commitguard

import (
	"bytes"
	"context"
	"testing"
	"time"

	"github.com/anyproto/any-sync-sdk/internal/managedintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/commonspace/object/tree/treestorage"
	"github.com/anyproto/any-sync/util/crypto"
	"github.com/stretchr/testify/require"
)

// This is the original signed ACL/native AnyStore fixture with an ORIGINAL
// canonical creation-v2 root, not the legacy class-only managed test root.
func newManagedStructuralFixture(t *testing.T) *fixture {
	t.Helper()
	f := newFixture(t)
	binding, err := managedintent.NewBinding(f.keys.SignKey.GetPublic().Account(), f.space.Id(),
		managedintent.Input{LogicalID: "4d2a229b-e6a6-4c3a-99de-18ee98f06cba", Title: "synthetic structure", InitialParagraph: "שָׁלוֹם"})
	require.NoError(t, err)
	root, err := objecttree.CreateObjectTreeRoot(objecttree.ObjectTreeCreatePayload{
		PrivKey: f.keys.SignKey, SpaceId: f.space.Id(), ChangeType: ManagedDocumentChangeType,
		ChangePayload: managedintent.RootPayload(binding), IsEncrypted: false,
		Seed: bytes.Repeat([]byte{43}, 32), Timestamp: time.Now().Unix(),
	}, f.acl)
	require.NoError(t, err)
	observed, err := InspectManagedStructuralCreationRoot(root)
	require.NoError(t, err)
	require.Equal(t, binding, observed)
	require.Equal(t, "itorah-managed-document-v1", managedintent.ChangeType,
		"the dependency refactor does not change the original wire class")
	storage, err := f.space.CreateTreeStorage(context.Background(),
		treestorage.TreeStorageCreatePayload{RootRawChange: root, Heads: []string{root.Id}})
	require.NoError(t, err)
	tree, err := Builder(nil)(storage, f.acl)
	require.NoError(t, err)
	tree.Lock()
	t.Cleanup(func() { tree.Unlock(); require.NoError(t, tree.Close()) })
	tree.SetDeferredUpdater(true)
	f.tree = tree
	return f
}

func managedStructuralRaw(t *testing.T, f *fixture, signer crypto.PrivKey, payload []byte) (*treechangeproto.RawTreeChangeWithId, int64) {
	t.Helper()
	timestamp := time.Now().Unix()
	raw, err := f.tree.PrepareChange(objecttree.SignableChangeContent{Key: signer, Data: payload,
		DataType: structural.EditorEpochNativeDataType, Timestamp: timestamp, ShouldBeEncrypted: false})
	require.NoError(t, err)
	return raw, timestamp
}

func TestManagedStructuralGuardExactPreparedNativeDurability(t *testing.T) {
	f := newManagedStructuralFixture(t)
	payload := []byte("exact payload previously validated by the original Object grammar")
	raw, timestamp := managedStructuralRaw(t, f, f.keys.SignKey, payload)
	ctx, guard, err := ManagedStructuralPreparedContext(context.Background(), f.tree,
		f.keys.SignKey.GetPublic(), raw, payload, structural.EditorEpochNativeDataType, timestamp)
	require.NoError(t, err)
	storage, err := boundNativeCommitStorage(f.tree)
	require.NoError(t, err)
	before, after := false, false
	storage.Storage = &observingStorage{Storage: storage.Storage,
		before: func() { before = true; require.False(t, aclUnlocked(t, f.acl)) },
		after:  func() { after = true; require.False(t, aclUnlocked(t, f.acl)) }}
	// The guard owns the admitted bytes, independently of the caller's buffer.
	payload[0] ^= 1
	callbacks := 0
	result, err := f.tree.AddRawChangesWithUpdater(ctx, objecttree.RawChangesPayload{
		NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw}},
		func(tree objecttree.ObjectTree, _ objecttree.Mode) error {
			callbacks++
			stored, readErr := tree.Storage().Get(context.Background(), raw.Id)
			require.NoError(t, readErr)
			require.Equal(t, raw.RawChange, stored.RawChange)
			require.NotNil(t, guard.committed)
			return nil
		})
	require.NoError(t, err)
	require.Len(t, result.Added, 1)
	require.Equal(t, 1, callbacks)
	require.True(t, before && after)
	require.True(t, aclUnlocked(t, f.acl))
	_, err = f.tree.AddRawChanges(ctx, objecttree.RawChangesPayload{
		NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw}})
	require.ErrorIs(t, err, ErrNativeCommitGuard, "the original token remains one-use")
}

func TestManagedStructuralGuardRefusesIdentityAndEnvelopeSubstitution(t *testing.T) {
	for _, kind := range []string{"legacy without identity", "encrypted ordinary root"} {
		t.Run(kind, func(t *testing.T) {
			f := newManagedFixture(t)
			if kind == "encrypted ordinary root" {
				f = newFixture(t)
			}
			_, err := InspectManagedStructuralCreationRoot(f.tree.Header())
			require.Error(t, err)
		})
	}
	for _, kind := range []string{"payload", "dataset", "timestamp", "signer", "encrypted", "ordinary prepared mode"} {
		t.Run(kind, func(t *testing.T) {
			f := newManagedStructuralFixture(t)
			payload := []byte("original admitted bounded payload")
			raw, timestamp := managedStructuralRaw(t, f, f.keys.SignKey, payload)
			dataset := structural.EditorEpochNativeDataType
			author := f.keys.SignKey.GetPublic()
			switch kind {
			case "payload":
				payload = []byte("other operation")
			case "dataset":
				dataset = "objects"
			case "timestamp":
				timestamp++
			case "signer":
				author = f.addWriter(t).GetPublic()
			case "encrypted":
				var err error
				raw, err = f.tree.PrepareChange(objecttree.SignableChangeContent{Key: f.keys.SignKey, Data: payload,
					DataType: dataset, Timestamp: timestamp, ShouldBeEncrypted: true})
				require.NoError(t, err)
			}
			var err error
			if kind == "ordinary prepared mode" {
				_, _, err = PreparedContext(context.Background(), f.tree, author, raw)
			} else {
				_, _, err = ManagedStructuralPreparedContext(context.Background(), f.tree, author, raw, payload, dataset, timestamp)
			}
			require.Error(t, err)
			has, readErr := f.tree.Storage().Has(context.Background(), raw.Id)
			require.NoError(t, readErr)
			require.False(t, has)
		})
	}
}

func TestManagedStructuralGuardCurrentACLAndCancellation(t *testing.T) {
	for _, mode := range []string{"revocation", "head advance", "cancellation"} {
		t.Run(mode, func(t *testing.T) {
			f := newManagedStructuralFixture(t)
			writer := f.addWriter(t)
			payload := []byte("exact admitted writer payload")
			raw, timestamp := managedStructuralRaw(t, f, writer, payload)
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			bound, guard, err := ManagedStructuralPreparedContext(ctx, f.tree, writer.GetPublic(), raw,
				payload, structural.EditorEpochNativeDataType, timestamp)
			require.NoError(t, err)
			switch mode {
			case "revocation":
				f.remove(t, writer)
			case "head advance":
				_ = f.addWriter(t)
			case "cancellation":
				cancel()
			}
			before := append([]string(nil), f.tree.Heads()...)
			_, err = f.tree.AddRawChanges(bound, objecttree.RawChangesPayload{
				NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw}})
			switch mode {
			case "revocation":
				require.ErrorIs(t, err, list.ErrInsufficientPermissions)
			case "head advance":
				require.ErrorIs(t, err, ErrNativeACLChanged)
			case "cancellation":
				require.ErrorIs(t, err, context.Canceled)
			}
			require.Nil(t, guard.committed)
			require.Equal(t, before, f.tree.Heads())
			has, readErr := f.tree.Storage().Has(context.Background(), raw.Id)
			require.NoError(t, readErr)
			require.False(t, has)
		})
	}
}

func TestManagedStructuralGuardLostReplyRetainsExactSignedHistory(t *testing.T) {
	f := newManagedStructuralFixture(t)
	writer := f.addWriter(t)
	wrapped := f.tree.(*nativeCommitTree).storage
	wrapped.Storage = lostPreparedAckStorage{wrapped.Storage}
	payload := []byte("exact original structural operation after a lost append reply")
	raw, timestamp := managedStructuralRaw(t, f, writer, payload)
	ctx, _, err := ManagedStructuralPreparedContext(context.Background(), f.tree, writer.GetPublic(), raw,
		payload, structural.EditorEpochNativeDataType, timestamp)
	require.NoError(t, err)
	_, err = f.tree.AddRawChanges(ctx, objecttree.RawChangesPayload{
		NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw}})
	require.ErrorContains(t, err, "lost ACK")
	stored, err := wrapped.Storage.Get(context.Background(), raw.Id)
	require.NoError(t, err)
	require.Equal(t, raw.RawChange, stored.RawChange)
	require.NotZero(t, stored.AddSeq)
	require.Equal(t, []string{raw.Id}, f.tree.Heads())
	require.NoError(t, CheckManagedStructuralPayload(context.Background(), f.tree, writer.GetPublic(), raw,
		payload, structural.EditorEpochNativeDataType, timestamp))
	require.Error(t, CheckManagedStructuralPayload(context.Background(), f.tree, writer.GetPublic(), raw,
		[]byte("same tree but different intent"), structural.EditorEpochNativeDataType, timestamp))
	f.remove(t, writer)
	require.ErrorIs(t, CheckManagedStructuralPayload(context.Background(), f.tree, writer.GetPublic(), raw,
		payload, structural.EditorEpochNativeDataType, timestamp), list.ErrInsufficientPermissions)
}
