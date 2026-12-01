package commitguard

import (
	"bytes"
	"context"
	"testing"
	"time"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync-sdk/internal/nativewire"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/commonspace/object/tree/treestorage"
	"github.com/anyproto/any-sync/util/crypto"
	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
)

type sourceStructuralGuardFixture struct {
	*fixture
	signer   crypto.PrivKey
	identity managedsource.Identity
	witness  ManagedSourceStructuralWitness
}

func newSourceStructuralGuardFixture(t *testing.T, bound, pair bool) *sourceStructuralGuardFixture {
	t.Helper()
	f := newFixture(t)
	signer := f.addWriter(t)
	identity, err := managedsource.NewIdentity(signer.GetPublic().Account(), "synthetic-actual-native-network", f.space.Id(),
		managedsource.Key{ProviderID: "native-source-guard", WorkspaceID: "מרחב/e\u0301/é", SourceNamespace: "original-fixture", SourceID: t.Name()})
	require.NoError(t, err)
	root, err := managedsource.NativeRoot(identity)
	require.NoError(t, err)
	storage, attempted, err := StoreCurrentSourceRoot(context.Background(), f.space, f.acl, signer.GetPublic(),
		treestorage.TreeStorageCreatePayload{RootRawChange: root, Changes: []*treechangeproto.RawTreeChangeWithId{root}, Heads: []string{root.Id}})
	require.NoError(t, err)
	require.True(t, attempted)
	build := Builder(nil)
	if bound {
		build = ManagedSourceBoundBuilder(nil, signer.GetPublic().Account(), "synthetic-actual-native-network", f.space.Id())
	}
	tree, err := build(storage, f.acl)
	require.NoError(t, err)
	tree.Lock()
	t.Cleanup(func() { tree.Unlock(); require.NoError(t, tree.Close()) })
	tree.SetDeferredUpdater(true)
	f.tree = tree
	result := &sourceStructuralGuardFixture{fixture: f, signer: signer, identity: identity}
	if !pair {
		result.witness.NativeFrontier = append([]string(nil), tree.Heads()...)
		return result
	}
	input := managedsource.Input{Source: identity.Scope.Key, OperationID: uuid.NewString(),
		PayloadHash: managedsource.Hash("synthetic full input"), SourceHash: managedsource.Hash("synthetic source"),
		Title: "כותרת מקורית", Paragraph: "תוכן 🌱 e\u0301"}
	binding, err := managedsource.NewBinding(identity, input)
	require.NoError(t, err)
	arena := &anyenc.Arena{}
	kind, title := arena.NewObject(), arena.NewObject()
	kind.Set("any.type", arena.NewString("page"))
	title.Set("any.name", arena.NewString(input.Title))
	bootstrap := crdt.Change{Dataset: "objects", DataVersion: "v1", TraceIds: managedsource.TraceIDs(binding, "bootstrap"),
		Records: []crdt.RecordChange{{Id: tree.Id(), Upsert: true, Ops: []crdt.Op{
			{Type: crdt.OpSet, Payload: kind}, {Type: crdt.OpSet, Payload: title}}}}}
	paragraph, nav := arena.NewObject(), arena.NewObject()
	paragraph.Set("type", arena.NewString("paragraph"))
	paragraph.Set("text", arena.NewString(input.Paragraph))
	nav.Set("parentId", arena.NewString(""))
	nav.Set("pos", arena.NewString("O"))
	paragraph.Set("nav", nav)
	projection := crdt.Change{Dataset: "editor_blocks", DataVersion: "v1", TraceIds: managedsource.TraceIDs(binding, "projection"),
		Records: []crdt.RecordChange{{Id: identity.ProjectionID, Upsert: true, Ops: []crdt.Op{{Type: crdt.OpSet, Payload: paragraph}}}}}
	first := result.signChange(t, bootstrap, []string{tree.Id()})
	second := result.signChange(t, projection, []string{first.Id})
	_, err = tree.AddRawChanges(context.Background(), objecttree.RawChangesPayload{
		NewHeads: []string{second.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{first, second}})
	require.NoError(t, err)
	result.witness = ManagedSourceStructuralWitness{Bootstrap: ownedManagedSourceRaw(first), Projection: ownedManagedSourceRaw(second),
		NativeFrontier: append([]string(nil), tree.Heads()...)}
	return result
}

func (f *sourceStructuralGuardFixture) signChange(t *testing.T, input crdt.Change, parents []string) *treechangeproto.RawTreeChangeWithId {
	t.Helper()
	payload, err := nativewire.NewCodec().Encode(&input)
	require.NoError(t, err)
	f.acl.RLock()
	head := f.acl.Head().Id
	f.acl.RUnlock()
	_, raw, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), f.tree.Header()).Build(objecttree.BuilderContent{
		TreeHeadIds: parents, AclHeadId: head, SnapshotBaseId: f.tree.Id(), PrivKey: f.signer,
		Content: payload, DataType: input.Dataset, Timestamp: time.Now().Unix(), Unencrypted: true})
	require.NoError(t, err)
	return raw
}

func sourceGuardPrepared(t *testing.T, f *sourceStructuralGuardFixture) (*treechangeproto.RawTreeChangeWithId, []byte, int64) {
	t.Helper()
	// The Object's separate canonical grammar check is not simulated by this
	// guard test. This exact payload exercises only signature/storage authority.
	payload := []byte("original Object-admitted structural payload")
	raw, timestamp := managedStructuralRaw(t, f.fixture, f.signer, payload)
	return raw, payload, timestamp
}

func TestManagedSourceStructuralGuardExactBoundNativeAppend(t *testing.T) {
	f := newSourceStructuralGuardFixture(t, true, true)
	raw, payload, timestamp := sourceGuardPrepared(t, f)
	ctx, guard, err := ManagedSourceStructuralPreparedContext(context.Background(), f.tree, f.signer.GetPublic(),
		f.witness, raw, payload, structural.EditorEpochNativeDataType, timestamp)
	require.NoError(t, err)
	storage, err := boundNativeCommitStorage(f.tree)
	require.NoError(t, err)
	before, after := false, false
	storage.Storage = &observingStorage{Storage: storage.Storage,
		before: func() { before = true; require.False(t, aclUnlocked(t, f.acl)) },
		after:  func() { after = true; require.False(t, aclUnlocked(t, f.acl)) }}
	// Mutating caller-owned comparisons cannot replace captured native proof.
	f.witness.Bootstrap.RawChange[0] ^= 1
	f.witness.NativeFrontier[0] = "caller-replacement"
	payload[0] ^= 1
	result, err := f.tree.AddRawChanges(ctx, objecttree.RawChangesPayload{
		NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw}})
	require.NoError(t, err)
	require.Len(t, result.Added, 1)
	require.NotNil(t, guard.committed)
	require.True(t, before && after)
	require.True(t, aclUnlocked(t, f.acl))
	stored, err := f.tree.Storage().Get(context.Background(), raw.Id)
	require.NoError(t, err)
	require.Equal(t, raw.RawChange, stored.RawChange)
	_, err = f.tree.AddRawChanges(ctx, objecttree.RawChangesPayload{
		NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw}})
	require.ErrorIs(t, err, ErrNativeCommitGuard)
}

func TestManagedSourceStructuralGuardRefusesMissingScopeAndGenericMode(t *testing.T) {
	for _, mode := range []string{"unbound builder", "bare derived root", "foreign network", "foreign account", "foreign Space",
		"swapped pair", "corrupt pair", "stale frontier", "generic source context", "creation-v2 context"} {
		t.Run(mode, func(t *testing.T) {
			f := newSourceStructuralGuardFixture(t, mode != "unbound builder", mode != "bare derived root")
			raw, payload, timestamp := sourceGuardPrepared(t, f)
			before := append([]string(nil), f.tree.Heads()...)
			var err error
			switch mode {
			case "foreign network", "foreign account", "foreign Space":
				storage, readErr := boundNativeCommitStorage(f.tree)
				require.NoError(t, readErr)
				account, network, space := f.signer.GetPublic().Account(), "synthetic-actual-native-network", f.space.Id()
				if mode == "foreign network" {
					network = "other actual native network"
				}
				if mode == "foreign account" {
					account = f.keys.SignKey.GetPublic().Account()
				}
				if mode == "foreign Space" {
					space = "other native Space"
				}
				_, err = ManagedSourceBoundBuilder(nil, account, network, space)(storage.Storage, f.acl)
			case "generic source context":
				bound, _, contextErr := ManagedSourceDocumentContext(context.Background(), f.tree, f.signer.GetPublic())
				require.NoError(t, contextErr)
				_, err = f.tree.AddContent(bound, objecttree.SignableChangeContent{Key: f.signer, Data: payload,
					DataType: structural.EditorEpochNativeDataType, Timestamp: timestamp, ShouldBeEncrypted: false})
			case "creation-v2 context":
				_, _, err = ManagedStructuralPreparedContext(context.Background(), f.tree, f.signer.GetPublic(), raw,
					payload, structural.EditorEpochNativeDataType, timestamp)
			default:
				if mode == "swapped pair" {
					f.witness.Bootstrap, f.witness.Projection = f.witness.Projection, f.witness.Bootstrap
				}
				if mode == "corrupt pair" {
					f.witness.Projection.RawChange[0] ^= 1
				}
				if mode == "stale frontier" {
					f.witness.NativeFrontier = []string{f.tree.Id()}
				}
				_, _, err = ManagedSourceStructuralPreparedContext(context.Background(), f.tree, f.signer.GetPublic(), f.witness,
					raw, payload, structural.EditorEpochNativeDataType, timestamp)
			}
			require.Error(t, err)
			require.Equal(t, before, f.tree.Heads())
			has, readErr := f.tree.Storage().Has(context.Background(), raw.Id)
			require.NoError(t, readErr)
			require.False(t, has)
		})
	}
}

type sourceStructuralChangedPairStorage struct {
	objecttree.Storage
	pairID string
}

func (s sourceStructuralChangedPairStorage) Get(ctx context.Context, id string) (objecttree.StorageChange, error) {
	change, err := s.Storage.Get(ctx, id)
	if err == nil && id == s.pairID {
		change.RawChange = bytes.Clone(change.RawChange)
		change.RawChange[0] ^= 1
	}
	return change, err
}

func TestManagedSourceStructuralGuardRechecksFinalACLFrontierAndStoredPair(t *testing.T) {
	for _, mode := range []string{"revoked", "ACL advanced", "cancelled", "native frontier advanced", "stored pair changed"} {
		t.Run(mode, func(t *testing.T) {
			f := newSourceStructuralGuardFixture(t, true, true)
			raw, payload, timestamp := sourceGuardPrepared(t, f)
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			bound, guard, err := ManagedSourceStructuralPreparedContext(ctx, f.tree, f.signer.GetPublic(), f.witness,
				raw, payload, structural.EditorEpochNativeDataType, timestamp)
			require.NoError(t, err)
			switch mode {
			case "revoked":
				f.remove(t, f.signer)
			case "ACL advanced":
				_ = f.addWriter(t)
			case "cancelled":
				cancel()
			case "native frontier advanced":
				arena := &anyenc.Arena{}
				change := f.signChange(t, crdt.Change{Dataset: "objects", DataVersion: "v1",
					Records: []crdt.RecordChange{{Id: f.tree.Id(), Ops: []crdt.Op{{Type: crdt.OpSet,
						Path: []string{"description"}, Payload: arena.NewString("concurrent native change")}}}}}, f.tree.Heads())
				_, err = f.tree.AddRawChanges(context.Background(), objecttree.RawChangesPayload{
					NewHeads: []string{change.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{change}})
				require.NoError(t, err)
			case "stored pair changed":
				storage, readErr := boundNativeCommitStorage(f.tree)
				require.NoError(t, readErr)
				storage.Storage = sourceStructuralChangedPairStorage{Storage: storage.Storage, pairID: f.witness.Bootstrap.Id}
			}
			before := append([]string(nil), f.tree.Heads()...)
			_, err = f.tree.AddRawChanges(bound, objecttree.RawChangesPayload{
				NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw}})
			require.Error(t, err)
			if mode == "cancelled" {
				require.ErrorIs(t, err, context.Canceled)
			}
			if mode == "revoked" {
				require.ErrorIs(t, err, list.ErrInsufficientPermissions)
			}
			if mode == "ACL advanced" {
				require.ErrorIs(t, err, ErrNativeACLChanged)
			}
			require.Nil(t, guard.committed)
			require.Equal(t, before, f.tree.Heads())
			has, readErr := f.tree.Storage().Has(context.Background(), raw.Id)
			require.NoError(t, readErr)
			require.False(t, has)
		})
	}
}

func TestManagedSourceStructuralGuardRecoversExactHistoryAfterLostReply(t *testing.T) {
	f := newSourceStructuralGuardFixture(t, true, true)
	raw, payload, timestamp := sourceGuardPrepared(t, f)
	storage, err := boundNativeCommitStorage(f.tree)
	require.NoError(t, err)
	storage.Storage = lostPreparedAckStorage{storage.Storage}
	ctx, _, err := ManagedSourceStructuralPreparedContext(context.Background(), f.tree, f.signer.GetPublic(), f.witness,
		raw, payload, structural.EditorEpochNativeDataType, timestamp)
	require.NoError(t, err)
	_, err = f.tree.AddRawChanges(ctx, objecttree.RawChangesPayload{
		NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw}})
	require.ErrorContains(t, err, "lost ACK")
	stored, err := storage.Get(context.Background(), raw.Id)
	require.NoError(t, err)
	require.Equal(t, raw.RawChange, stored.RawChange)
	f.witness.NativeFrontier = append([]string(nil), f.tree.Heads()...)
	require.NoError(t, CheckManagedSourceStructuralPayload(context.Background(), f.tree, f.signer.GetPublic(), f.witness,
		raw, payload, structural.EditorEpochNativeDataType, timestamp))
	require.Error(t, CheckManagedSourceStructuralPayload(context.Background(), f.tree, f.signer.GetPublic(), f.witness,
		raw, []byte("different intent"), structural.EditorEpochNativeDataType, timestamp))
	f.remove(t, f.signer)
	require.ErrorIs(t, CheckManagedSourceStructuralPayload(context.Background(), f.tree, f.signer.GetPublic(), f.witness,
		raw, payload, structural.EditorEpochNativeDataType, timestamp), list.ErrInsufficientPermissions)
}
