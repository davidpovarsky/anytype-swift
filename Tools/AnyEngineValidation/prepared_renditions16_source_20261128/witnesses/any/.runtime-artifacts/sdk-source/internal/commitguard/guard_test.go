package commitguard

import (
	"context"
	"errors"
	"path/filepath"
	"testing"

	anystore "github.com/anyproto/any-store"
	"github.com/anyproto/any-sync/commonspace/object/accountdata"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/acl/recordverifier"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treestorage"
	"github.com/anyproto/any-sync/commonspace/spacepayloads"
	"github.com/anyproto/any-sync/commonspace/spacestorage"
	"github.com/anyproto/any-sync/consensus/consensusproto"
	"github.com/anyproto/any-sync/util/cidutil"
	"github.com/anyproto/any-sync/util/crypto"
	"github.com/stretchr/testify/require"
)

// The fence tests use real signed ACL records, real encrypted native tree
// changes and real AnyStore transactions. They do not replace permission maps
// or simulate a durable append with an in-memory record collection.
type fixture struct {
	keys  *accountdata.AccountKeys
	db    anystore.DB
	space spacestorage.SpaceStorage
	acl   list.AclList
	tree  objecttree.ObjectTree
}

func newFixture(t *testing.T) *fixture {
	t.Helper()
	ctx := context.Background()
	keys, err := accountdata.NewRandom()
	require.NoError(t, err)
	master, _, err := crypto.GenerateRandomEd25519KeyPair()
	require.NoError(t, err)
	metadata, _, err := crypto.GenerateRandomEd25519KeyPair()
	require.NoError(t, err)
	payload, err := spacepayloads.StoragePayloadForSpaceCreate(spacepayloads.SpaceCreatePayload{
		SigningKey: keys.SignKey, SpaceType: "space", ReplicationKey: 10, MasterKey: master,
		ReadKey: crypto.NewAES(), MetadataKey: metadata, Metadata: []byte("disposable native commit fence")})
	require.NoError(t, err)
	db, err := anystore.Open(ctx, filepath.Join(t.TempDir(), "native.db"), &anystore.Config{ReadConnections: 2})
	require.NoError(t, err)
	t.Cleanup(func() { require.NoError(t, db.Close()) })
	sp, err := spacestorage.Create(ctx, db, payload)
	require.NoError(t, err)
	as, err := sp.AclStorage()
	require.NoError(t, err)
	acl, err := list.BuildAclListWithIdentity(keys, as, recordverifier.NewValidateFull())
	require.NoError(t, err)
	root, err := objecttree.DeriveObjectTreeRoot(objecttree.ObjectTreeDerivePayload{SpaceId: sp.Id(), ChangeType: "pinkha-fence-test", ChangePayload: []byte("canonical-test-carrier"), IsEncrypted: true}, nil)
	require.NoError(t, err)
	storage, err := sp.CreateTreeStorage(ctx, treestorage.TreeStorageCreatePayload{RootRawChange: root, Heads: []string{root.Id}})
	require.NoError(t, err)
	tree, err := Builder(nil)(storage, acl)
	require.NoError(t, err)
	tree.Lock()
	t.Cleanup(func() { tree.Unlock(); require.NoError(t, tree.Close()) })
	return &fixture{keys: keys, db: db, space: sp, acl: acl, tree: tree}
}

func aclRecord(t *testing.T, acl list.AclList, build func() (*consensusproto.RawRecord, error)) {
	t.Helper()
	acl.Lock()
	defer acl.Unlock()
	rec, err := build()
	require.NoError(t, err)
	raw, err := rec.MarshalVT()
	require.NoError(t, err)
	id, err := cidutil.NewCidFromBytes(raw)
	require.NoError(t, err)
	require.NoError(t, acl.AddRawRecord(&consensusproto.RawRecordWithId{Id: id, Payload: raw}))
}

func (f *fixture) addWriter(t *testing.T) crypto.PrivKey {
	t.Helper()
	member, err := accountdata.NewRandom()
	require.NoError(t, err)
	aclRecord(t, f.acl, func() (*consensusproto.RawRecord, error) {
		return f.acl.RecordBuilder().BuildAccountsAdd(list.AccountsAddPayload{Additions: []list.AccountAdd{{Identity: member.SignKey.GetPublic(), Permissions: list.AclPermissionsWriter, Metadata: []byte("synthetic writer")}}})
	})
	return member.SignKey
}

func (f *fixture) remove(t *testing.T, key crypto.PrivKey) {
	t.Helper()
	metadata, _, err := crypto.GenerateRandomEd25519KeyPair()
	require.NoError(t, err)
	aclRecord(t, f.acl, func() (*consensusproto.RawRecord, error) {
		return f.acl.RecordBuilder().BuildAccountRemove(list.AccountRemovePayload{Identities: []crypto.PubKey{key.GetPublic()}, Change: list.ReadKeyChangePayload{MetadataKey: metadata, ReadKey: crypto.NewAES()}})
	})
}

func TestActualACLFinalCommitFence(t *testing.T) {
	for _, mode := range []string{"revocation", "head advance", "cancellation"} {
		t.Run(mode, func(t *testing.T) {
			f := newFixture(t)
			writer := f.addWriter(t)
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			guarded, guard, err := Context(ctx, f.tree, writer.GetPublic())
			require.NoError(t, err)
			var prepared string
			_, err = f.tree.AddContentWithValidator(guarded, objecttree.SignableChangeContent{Key: writer, Data: []byte("valid encrypted synthetic operation"), ShouldBeEncrypted: true}, func(change objecttree.StorageChange) error {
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
			require.NotEmpty(t, prepared)
			require.Nil(t, guard.committed)
			has, readErr := f.tree.Storage().Has(context.Background(), prepared)
			require.NoError(t, readErr)
			require.False(t, has)
		})
	}
}

type observingStorage struct {
	objecttree.Storage
	before, after func()
}

func (s *observingStorage) AddAll(ctx context.Context, ch []objecttree.StorageChange, heads []string, snapshot string) error {
	s.before()
	err := s.Storage.AddAll(ctx, ch, heads, snapshot)
	s.after()
	return err
}

func aclUnlocked(t *testing.T, acl list.AclList) bool {
	t.Helper()
	locker, ok := acl.(interface{ TryLock() bool })
	require.True(t, ok)
	if locker.TryLock() {
		acl.Unlock()
		return true
	}
	return false
}

func TestACLHeldThroughRealCommitAndReleasedAfter(t *testing.T) {
	f := newFixture(t)
	storage, err := boundNativeCommitStorage(f.tree)
	require.NoError(t, err)
	before, after := false, false
	storage.Storage = &observingStorage{Storage: storage.Storage, before: func() { before = true; require.False(t, aclUnlocked(t, f.acl)) }, after: func() { after = true; require.False(t, aclUnlocked(t, f.acl)) }}
	ctx, guard, err := Context(context.Background(), f.tree, f.keys.SignKey.GetPublic())
	require.NoError(t, err)
	result, err := f.tree.AddContent(ctx, objecttree.SignableChangeContent{Key: f.keys.SignKey, Data: []byte("signed and durable"), ShouldBeEncrypted: true})
	require.NoError(t, err)
	require.True(t, before && after)
	require.True(t, aclUnlocked(t, f.acl))
	require.NotNil(t, guard.committed)
	require.Len(t, result.Added, 1)
	stored, err := storage.Get(context.Background(), result.Added[0].Id)
	require.NoError(t, err)
	require.Equal(t, guard.committed.RawChange, stored.RawChange)
	_, err = f.tree.AddContent(ctx, objecttree.SignableChangeContent{Key: f.keys.SignKey, Data: []byte("token reuse"), ShouldBeEncrypted: true})
	require.ErrorIs(t, err, ErrNativeCommitGuard)
}

func TestExactRetryRequiresCurrentWriter(t *testing.T) {
	f := newFixture(t)
	writer := f.addWriter(t)
	require.NoError(t, CheckCurrentWrite(context.Background(), f.tree, writer.GetPublic()))
	f.remove(t, writer)
	require.ErrorIs(t, CheckCurrentWrite(context.Background(), f.tree, writer.GetPublic()), list.ErrInsufficientPermissions)
	f.acl.RLock()
	hadRead := f.acl.AclState().HadReadPermissions(writer.GetPublic())
	f.acl.RUnlock()
	require.True(t, hadRead)
}

func TestHistoricalReplaySurvivesLaterRevocation(t *testing.T) {
	f := newFixture(t)
	writer := f.addWriter(t)
	ctx, _, err := Context(context.Background(), f.tree, writer.GetPublic())
	require.NoError(t, err)
	result, err := f.tree.AddContent(ctx, objecttree.SignableChangeContent{Key: writer, Data: []byte("authorized historical operation"), ShouldBeEncrypted: true})
	require.NoError(t, err)
	require.Len(t, result.Added, 1)
	raw := result.Added[0].RawTreeChangeWithId()
	f.remove(t, writer)
	// Rebuild from the actual signed history against the advanced ACL. The
	// native verifier uses the signed historical head, not current permissions.
	storage, err := boundNativeCommitStorage(f.tree)
	require.NoError(t, err)
	rebuilt, err := Builder(nil)(storage.Storage, f.acl)
	require.NoError(t, err)
	rebuilt.Lock()
	defer rebuilt.Unlock()
	ch, err := rebuilt.GetChange(raw.Id)
	require.NoError(t, err)
	require.True(t, ch.Identity.Equals(writer.GetPublic()))
	require.NotEqual(t, f.acl.Head().Id, ch.AclHeadId)
}

func TestIntrinsicValidatorRejectsBeforeNativeStorage(t *testing.T) {
	f := newFixture(t)
	storage, err := boundNativeCommitStorage(f.tree)
	require.NoError(t, err)
	rejected := errors.New("synthetic native intrinsic refusal")
	tree, err := Builder(func(ch *objecttree.Change, _ list.AclList) error {
		if ch.Id == f.tree.Header().Id {
			return nil
		}
		return rejected
	})(storage.Storage, f.acl)
	require.NoError(t, err)
	tree.Lock()
	defer tree.Unlock()
	ctx, guard, err := Context(context.Background(), tree, f.keys.SignKey.GetPublic())
	require.NoError(t, err)
	_, err = tree.AddContent(ctx, objecttree.SignableChangeContent{Key: f.keys.SignKey, Data: []byte("rejected before history"), ShouldBeEncrypted: true})
	require.ErrorIs(t, err, rejected)
	require.Nil(t, guard.committed)
}
