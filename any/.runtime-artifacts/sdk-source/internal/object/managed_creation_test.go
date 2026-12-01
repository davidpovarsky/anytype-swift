package object

import (
	"bytes"
	"context"
	"errors"
	"path/filepath"
	"testing"
	"time"

	nativeStore "github.com/anyproto/any-store"
	projectionStore "github.com/anyproto/any-store/v2"
	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/managedintent"
	"github.com/anyproto/any-sync-sdk/internal/schema"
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

type managedCreationACLTree struct {
	objecttree.ObjectTree
	acl list.AclList
}

func (t *managedCreationACLTree) AclList() list.AclList { return t.acl }

type managedCreationTestView struct{ o *Object }

func (v managedCreationTestView) Lookup(id, dataset, row string) (*anyenc.Value, error) {
	if id != v.o.Id() {
		return nil, managedintent.ErrScope
	}
	return v.o.ctrl.GuardLookup(context.Background(), dataset, row)
}
func (v managedCreationTestView) Query(id, dataset string, filter any, limit int) ([]*anyenc.Value, error) {
	if id != v.o.Id() {
		return nil, managedintent.ErrScope
	}
	return v.o.ctrl.GuardQuery(context.Background(), dataset, filter, limit)
}
func (v managedCreationTestView) PreparedHeads() map[string][]string {
	return map[string][]string{v.o.Id(): append([]string{}, v.o.tree.Heads()...)}
}

// Dynamic native type/membership policy is exercised by the full HTTP/SDK test.
// This narrow fixture isolates real signed storage, durable preparation and ACL.
func (v managedCreationTestView) ValidateNativeObjectChange(ch *crdt.Change) error { return nil }

type managedCreationIntercept struct {
	objecttree.ObjectTree
	before func(objecttree.StorageChange) error
	lost   bool
	calls  int
}

func (t *managedCreationIntercept) AddContentWithValidator(ctx context.Context, content objecttree.SignableChangeContent, validate objecttree.ChangeValidator) (objecttree.AddResult, error) {
	t.calls++
	result, err := t.ObjectTree.AddContentWithValidator(ctx, content, func(change objecttree.StorageChange) error {
		if validate != nil {
			if err := validate(change); err != nil {
				return err
			}
		}
		if t.before != nil {
			return t.before(change)
		}
		return nil
	})
	if err == nil && t.lost {
		t.lost = false
		return result, errors.New("injected native append acknowledgement loss")
	}
	return result, err
}

type managedCreationFixture struct {
	o       *Object
	journal *managedintent.Store
	root    *managedintent.Prepared
	db      projectionStore.DB
}

func newManagedCreationFixture(t *testing.T) *managedCreationFixture {
	t.Helper()
	ctx := context.Background()
	owner, err := accountdata.NewRandom()
	require.NoError(t, err)
	master, _, err := crypto.GenerateRandomEd25519KeyPair()
	require.NoError(t, err)
	metadata, _, err := crypto.GenerateRandomEd25519KeyPair()
	require.NoError(t, err)
	payload, err := spacepayloads.StoragePayloadForSpaceCreate(spacepayloads.SpaceCreatePayload{
		SigningKey: owner.SignKey, SpaceType: "space", ReplicationKey: 10, MasterKey: master, ReadKey: crypto.NewAES(), MetadataKey: metadata, Metadata: []byte("disposable managed v2 fixture")})
	require.NoError(t, err)
	native, err := nativeStore.Open(ctx, filepath.Join(t.TempDir(), "native.db"), &nativeStore.Config{ReadConnections: 2})
	require.NoError(t, err)
	t.Cleanup(func() { require.NoError(t, native.Close()) })
	sp, err := spacestorage.Create(ctx, native, payload)
	require.NoError(t, err)
	aclStorage, err := sp.AclStorage()
	require.NoError(t, err)
	acl, err := list.BuildAclListWithIdentity(owner, aclStorage, recordverifier.NewValidateFull())
	require.NoError(t, err)
	writer := blockAddWriter(t, &Object{tree: &managedCreationACLTree{acl: acl}})
	binding, err := managedintent.NewBinding(writer.GetPublic().Account(), sp.Id(), managedintent.Input{
		LogicalID: "d140fb4a-35b4-4824-bfb5-9653a906b371", Title: "Initial title", InitialParagraph: "Initial paragraph"})
	require.NoError(t, err)
	db, err := projectionStore.Open(ctx, filepath.Join(t.TempDir(), "sdk.db"), nil)
	require.NoError(t, err)
	t.Cleanup(func() { require.NoError(t, db.Close()) })
	journal, err := managedintent.Open(ctx, db, binding.AccountID, binding.SpaceID, true)
	require.NoError(t, err)
	stamp := time.Now().Unix()
	_, raw, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), nil).BuildRoot(objecttree.InitialContent{
		PrivKey: writer, AclHeadId: acl.Head().Id, SpaceId: sp.Id(), ChangeType: commitguard.ManagedDocumentChangeType,
		ChangePayload: managedintent.RootPayload(binding), Seed: []byte("disposable managed root"), Timestamp: stamp})
	require.NoError(t, err)
	root, err := journal.Reserve(ctx, &managedintent.Prepared{Binding: binding, Stage: "root", ObjectID: raw.Id, ChangeID: raw.Id, Raw: bytes.Clone(raw.RawChange), Timestamp: stamp})
	require.NoError(t, err)
	storage, attempted, err := commitguard.StoreCurrentRoot(ctx, sp, acl, writer.GetPublic(), managedRootFixturePayload(raw))
	require.NoError(t, err)
	require.True(t, attempted)
	tree, err := commitguard.Builder(nil)(storage, acl)
	require.NoError(t, err)
	t.Cleanup(func() { require.NoError(t, tree.Close()) })
	coll, err := db.Collection(ctx, "objects")
	require.NoError(t, err)
	ctrl, err := crdt.NewControllerWithShared(ctx, tree.Id(), db, crdt.SharedCollections{"objects": coll},
		crdt.HandlerReg{Name: "objects", Handler: crdt.DefaultHandler{}, Schema: schema.Dataset{Dynamic: true}},
		crdt.HandlerReg{Name: "editor_blocks", Handler: crdt.DefaultHandler{}, Schema: schema.Dataset{Dynamic: true}})
	require.NoError(t, err)
	ctrl.SetApplySeqAllocator(crdt.NewApplySeqAllocator(nil))
	o := &Object{signKey: writer, codec: NewCodec(), ctrl: ctrl, spaceId: sp.Id(), tree: tree,
		plaintextSpecs: map[string]PlaintextSpec{commitguard.ManagedDocumentChangeType: {Datasets: map[string]struct{}{"objects": {}, "editor_blocks": {}}}}}
	o.lockLocalWrite = func(ctx context.Context, target *Object, ch *crdt.Change) (crdt.LocalReadView, func(), error) {
		target.tree.Lock()
		return managedCreationTestView{target}, target.tree.Unlock, nil
	}
	return &managedCreationFixture{o, journal, root, db}
}
func managedBootstrapChange(f *managedCreationFixture) crdt.Change {
	return crdt.Change{Dataset: "objects", DataVersion: "fixture-v1", NativeObjectPolicy: true,
		Records: []crdt.RecordChange{{Id: f.root.ObjectID, Upsert: true, Ops: []crdt.Op{
			{Type: crdt.OpSet, Path: []string{"any", "name"}, Payload: anyenc.MustParseJson("\"Initial title\"")}}}}}
}
func managedParagraphChange() crdt.Change {
	return crdt.Change{Dataset: "editor_blocks", DataVersion: "fixture-v1", NativeObjectPolicy: true,
		Records: []crdt.RecordChange{{Id: "", Upsert: true, Ops: []crdt.Op{
			{Type: crdt.OpSet, Payload: anyenc.MustParseJson(`{"type":"paragraph","text":"Initial paragraph","nav":{"parentId":"","pos":"m"}}`)}}}}}
}
func TestManagedCreationNativeLostBootstrapAckNeverReappliesTitle(t *testing.T) {
	f := newManagedCreationFixture(t)
	ctx := context.Background()
	trap := &managedCreationIntercept{ObjectTree: f.o.tree, lost: true}
	f.o.tree = trap
	_, _, err := f.o.ManagedCreationWrite(ctx, managedBootstrapChange(f), f.root, "bootstrap", f.root.ObjectID, f.journal)
	require.ErrorContains(t, err, "acknowledgement loss")
	prepared, err := f.journal.Load(ctx, f.root.Binding.LogicalID, "bootstrap")
	require.NoError(t, err)
	stored, err := f.o.tree.Storage().Get(ctx, prepared.ChangeID)
	require.NoError(t, err)
	require.Equal(t, prepared.Raw, stored.RawChange)
	// Reopen the exact private ledger, retaining no native write result.
	reopened, err := managedintent.Open(ctx, f.db, f.root.Binding.AccountID, f.root.Binding.SpaceID, false)
	require.NoError(t, err)
	result, state, err := f.o.ManagedCreationWrite(ctx, managedBootstrapChange(f), f.root, "bootstrap", f.root.ObjectID, reopened)
	require.NoError(t, err)
	require.Equal(t, "committed", state)
	require.Equal(t, prepared.ChangeID, result.ChangeId)
	require.Equal(t, 1, trap.calls)
	_, err = f.o.LocalWriteCurrentWriter(ctx, crdt.Change{Dataset: "objects", DataVersion: "fixture-v1", Records: []crdt.RecordChange{
		{Id: f.root.ObjectID, Ops: []crdt.Op{{Type: crdt.OpSet, Path: []string{"any", "name"}, Payload: anyenc.MustParseJson("\"Later title\"")}}}}})
	require.NoError(t, err)
	heads := append([]string{}, f.o.tree.Heads()...)
	_, state, err = f.o.ManagedCreationWrite(ctx, managedBootstrapChange(f), f.root, "bootstrap", f.root.ObjectID, reopened)
	require.NoError(t, err)
	require.Equal(t, "committed_modified", state)
	require.Equal(t, heads, f.o.tree.Heads())
	require.Equal(t, "Later title", f.o.ctrl.Get(ctx, "objects", f.root.ObjectID).GetString("any", "name"))
}
func TestManagedCreationNativePreparedExactRetry(t *testing.T) {
	f := newManagedCreationFixture(t)
	ctx := context.Background()
	trap := &managedCreationIntercept{ObjectTree: f.o.tree, before: func(objecttree.StorageChange) error { return errors.New("injected pre-storage interruption") }}
	f.o.tree = trap
	_, _, err := f.o.ManagedCreationWrite(ctx, managedBootstrapChange(f), f.root, "bootstrap", f.root.ObjectID, f.journal)
	require.ErrorContains(t, err, "pre-storage")
	prepared, err := f.journal.Load(ctx, f.root.Binding.LogicalID, "bootstrap")
	require.NoError(t, err)
	found, err := f.o.tree.Storage().Has(ctx, prepared.ChangeID)
	require.NoError(t, err)
	require.False(t, found)
	require.Equal(t, []string{f.root.ObjectID}, f.o.tree.Heads())
	_, state, err := f.o.ManagedCreationStatus(ctx, prepared)
	require.NoError(t, err)
	require.Equal(t, "prepared", state)
	trap.before = nil
	result, state, err := f.o.ManagedCreationWrite(ctx, managedBootstrapChange(f), f.root, "bootstrap", f.root.ObjectID, f.journal)
	require.NoError(t, err)
	require.Equal(t, "committed", state)
	require.Equal(t, prepared.ChangeID, result.ChangeId)
	stored, err := f.o.tree.Storage().Get(ctx, prepared.ChangeID)
	require.NoError(t, err)
	require.Equal(t, prepared.Raw, stored.RawChange, "retry must append the exact original signed envelope")
}
func TestManagedCreationNativeParagraphLostAckAndLaterDelete(t *testing.T) {
	f := newManagedCreationFixture(t)
	ctx := context.Background()
	boot, _, err := f.o.ManagedCreationWrite(ctx, managedBootstrapChange(f), f.root, "bootstrap", f.root.ObjectID, f.journal)
	require.NoError(t, err)
	trap := &managedCreationIntercept{ObjectTree: f.o.tree, lost: true}
	f.o.tree = trap
	_, _, err = f.o.ManagedCreationWrite(ctx, managedParagraphChange(), f.root, "paragraph", boot.ChangeId, f.journal)
	require.ErrorContains(t, err, "acknowledgement loss")
	entry, err := f.journal.Load(ctx, f.root.Binding.LogicalID, "paragraph")
	require.NoError(t, err)
	require.Len(t, entry.RecordIDs, 1)
	result, state, err := f.o.ManagedCreationWrite(ctx, managedParagraphChange(), f.root, "paragraph", boot.ChangeId, f.journal)
	require.NoError(t, err)
	require.Equal(t, "committed", state)
	require.Equal(t, entry.RecordIDs, result.RecordIds)
	require.Equal(t, 1, trap.calls)
	_, err = f.o.LocalWriteCurrentWriter(ctx, crdt.Change{Dataset: "editor_blocks", DataVersion: "fixture-v1", Records: []crdt.RecordChange{
		{Id: entry.RecordIDs[0], Ops: []crdt.Op{{Type: crdt.OpDelete}}}}})
	require.NoError(t, err)
	heads := append([]string{}, f.o.tree.Heads()...)
	_, state, err = f.o.ManagedCreationWrite(ctx, managedParagraphChange(), f.root, "paragraph", boot.ChangeId, f.journal)
	require.NoError(t, err)
	require.Equal(t, "committed_deleted", state)
	require.Equal(t, heads, f.o.tree.Heads())
}
func TestManagedCreationNativeFinalAuthorityAfterReservation(t *testing.T) {
	for _, mode := range []string{"revocation", "ACL head", "cancel"} {
		t.Run(mode, func(t *testing.T) {
			f := newManagedCreationFixture(t)
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			trap := &managedCreationIntercept{ObjectTree: f.o.tree, before: func(objecttree.StorageChange) error {
				switch mode {
				case "revocation":
					blockRemoveWriter(t, f.o, f.o.signKey)
				case "ACL head":
					_ = blockAddWriter(t, f.o)
				case "cancel":
					cancel()
				}
				return nil
			}}
			f.o.tree = trap
			_, _, err := f.o.ManagedCreationWrite(ctx, managedBootstrapChange(f), f.root, "bootstrap", f.root.ObjectID, f.journal)
			switch mode {
			case "revocation":
				require.ErrorIs(t, err, list.ErrInsufficientPermissions)
			case "ACL head":
				require.ErrorIs(t, err, commitguard.ErrNativeACLChanged)
			case "cancel":
				require.ErrorIs(t, err, context.Canceled)
			}
			entry, err := f.journal.Load(context.Background(), f.root.Binding.LogicalID, "bootstrap")
			require.NoError(t, err)
			found, err := f.o.tree.Storage().Has(context.Background(), entry.ChangeID)
			require.NoError(t, err)
			require.False(t, found)
			require.Equal(t, []string{f.root.ObjectID}, f.o.tree.Heads())
		})
	}
}
func TestManagedCreationNativeObsoleteParentAndTombstone(t *testing.T) {
	for _, mode := range []string{"parent advanced", "tombstone"} {
		t.Run(mode, func(t *testing.T) {
			f := newManagedCreationFixture(t)
			ctx := context.Background()
			trap := &managedCreationIntercept{ObjectTree: f.o.tree, before: func(objecttree.StorageChange) error { return errors.New("pause after reservation") }}
			f.o.tree = trap
			_, _, err := f.o.ManagedCreationWrite(ctx, managedBootstrapChange(f), f.root, "bootstrap", f.root.ObjectID, f.journal)
			require.Error(t, err)
			entry, err := f.journal.Load(ctx, f.root.Binding.LogicalID, "bootstrap")
			require.NoError(t, err)
			trap.before = nil
			if mode == "tombstone" {
				f.o.tree.Lock()
				err = f.o.tree.Delete()
				f.o.tree.Unlock()
				require.NoError(t, err)
			} else {
				_, err = f.o.LocalWriteCurrentWriter(ctx, crdt.Change{Dataset: "editor_blocks", DataVersion: "fixture-v1", Records: []crdt.RecordChange{
					{Id: "unrelated", Upsert: true, Ops: []crdt.Op{{Type: crdt.OpSet, Path: []string{"text"}, Payload: anyenc.MustParseJson("\"Unrelated edit\"")}}}}})
				require.NoError(t, err)
			}
			heads := append([]string{}, f.o.tree.Heads()...)
			_, _, err = f.o.ManagedCreationWrite(ctx, managedBootstrapChange(f), f.root, "bootstrap", f.root.ObjectID, f.journal)
			require.Error(t, err)
			if mode == "parent advanced" {
				require.ErrorIs(t, err, managedintent.ErrObsolete)
			}
			require.Equal(t, heads, f.o.tree.Heads())
			require.Equal(t, 1, trap.calls, "no managed regeneration after obsolete/deleted state")
			if mode != "tombstone" {
				found, err := f.o.tree.Storage().Has(ctx, entry.ChangeID)
				require.NoError(t, err)
				require.False(t, found)
			}
		})
	}
}

func managedRootFixturePayload(raw *treechangeproto.RawTreeChangeWithId) treestorage.TreeStorageCreatePayload {
	return treestorage.TreeStorageCreatePayload{RootRawChange: raw, Changes: []*treechangeproto.RawTreeChangeWithId{raw}, Heads: []string{raw.Id}}
}

type managedCreationFlushFailure struct {
	projectionStore.DB
	fail  bool
	calls int
}

func (db *managedCreationFlushFailure) Flush(ctx context.Context, idle time.Duration, mode projectionStore.FlushMode) error {
	db.calls++
	if db.fail {
		return errors.New("injected durable checkpoint failure")
	}
	return db.DB.Flush(ctx, idle, mode)
}
func TestManagedCreationNativeCheckpointFailureCannotAppend(t *testing.T) {
	f := newManagedCreationFixture(t)
	ctx := context.Background()
	broken := &managedCreationFlushFailure{DB: f.db, fail: true}
	journal, err := managedintent.Open(ctx, broken, f.root.Binding.AccountID, f.root.Binding.SpaceID, true)
	require.NoError(t, err)
	trap := &managedCreationIntercept{ObjectTree: f.o.tree}
	f.o.tree = trap
	_, _, err = f.o.ManagedCreationWrite(ctx, managedBootstrapChange(f), f.root, "bootstrap", f.root.ObjectID, journal)
	require.ErrorContains(t, err, "checkpoint failure")
	require.Equal(t, 1, broken.calls)
	// Logical DB visibility alone must not authorize a native append.
	entry, err := f.journal.Load(ctx, f.root.Binding.LogicalID, "bootstrap")
	require.NoError(t, err)
	found, err := f.o.tree.Storage().Has(ctx, entry.ChangeID)
	require.NoError(t, err)
	require.False(t, found)
	require.Equal(t, []string{f.root.ObjectID}, f.o.tree.Heads())
	broken.fail = false
	result, state, err := f.o.ManagedCreationWrite(ctx, managedBootstrapChange(f), f.root, "bootstrap", f.root.ObjectID, journal)
	require.NoError(t, err)
	require.Equal(t, "committed", state)
	require.Equal(t, entry.ChangeID, result.ChangeId)
	require.Equal(t, 2, broken.calls, "successful retry must repeat the actual durability barrier")
}
