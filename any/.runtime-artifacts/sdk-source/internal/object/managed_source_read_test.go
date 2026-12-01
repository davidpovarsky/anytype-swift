package object

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"path/filepath"
	"testing"
	"time"

	anystore "github.com/anyproto/any-store"
	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any-sync/commonspace/object/accountdata"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/acl/recordverifier"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/commonspace/object/tree/treestorage"
	"github.com/anyproto/any-sync/commonspace/spacepayloads"
	"github.com/anyproto/any-sync/commonspace/spacestorage"
	"github.com/anyproto/any-sync/consensus/consensusproto"
	"github.com/anyproto/any-sync/util/cidutil"
	"github.com/anyproto/any-sync/util/crypto"
	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
)

type sourceReadFixture struct {
	object   *Object
	identity managedsource.Identity
	input    managedsource.Input
	owner    crypto.PrivKey
}

func sourceReadACLRecord(t *testing.T, acl list.AclList, build func() (*consensusproto.RawRecord, error)) {
	t.Helper()
	acl.Lock()
	defer acl.Unlock()
	record, err := build()
	require.NoError(t, err)
	raw, err := record.MarshalVT()
	require.NoError(t, err)
	id, err := cidutil.NewCidFromBytes(raw)
	require.NoError(t, err)
	require.NoError(t, acl.AddRawRecord(&consensusproto.RawRecordWithId{Id: id, Payload: raw}))
}

func newSourceReadFixture(t *testing.T) *sourceReadFixture {
	t.Helper()
	ctx := context.Background()
	admin, err := accountdata.NewRandom()
	require.NoError(t, err)
	writer, err := accountdata.NewRandom()
	require.NoError(t, err)
	master, _, err := crypto.GenerateRandomEd25519KeyPair()
	require.NoError(t, err)
	metadata, _, err := crypto.GenerateRandomEd25519KeyPair()
	require.NoError(t, err)
	payload, err := spacepayloads.StoragePayloadForSpaceCreate(spacepayloads.SpaceCreatePayload{
		SigningKey: admin.SignKey, SpaceType: "space", ReplicationKey: 10, MasterKey: master,
		ReadKey: crypto.NewAES(), MetadataKey: metadata, Metadata: []byte("synthetic source read proof")})
	require.NoError(t, err)
	db, err := anystore.Open(ctx, filepath.Join(t.TempDir(), "native-proof.db"), &anystore.Config{ReadConnections: 2})
	require.NoError(t, err)
	t.Cleanup(func() { require.NoError(t, db.Close()) })
	nativeSpace, err := spacestorage.Create(ctx, db, payload)
	require.NoError(t, err)
	aclStorage, err := nativeSpace.AclStorage()
	require.NoError(t, err)
	acl, err := list.BuildAclListWithIdentity(admin, aclStorage, recordverifier.NewValidateFull())
	require.NoError(t, err)
	sourceReadACLRecord(t, acl, func() (*consensusproto.RawRecord, error) {
		return acl.RecordBuilder().BuildAccountsAdd(list.AccountsAddPayload{Additions: []list.AccountAdd{{
			Identity: writer.SignKey.GetPublic(), Permissions: list.AclPermissionsWriter, Metadata: []byte("synthetic importing account")}}})
	})
	identity, err := managedsource.NewIdentity(writer.SignKey.GetPublic().Account(), "synthetic-native-network", nativeSpace.Id(),
		managedsource.Key{ProviderID: "notebook.original", WorkspaceID: "synthetic", SourceNamespace: "native-proof", SourceID: t.Name()})
	require.NoError(t, err)
	root, err := managedsource.NativeRoot(identity)
	require.NoError(t, err)
	storage, attempted, err := commitguard.StoreCurrentSourceRoot(ctx, nativeSpace, acl, writer.SignKey.GetPublic(),
		treestorage.TreeStorageCreatePayload{RootRawChange: root, Changes: []*treechangeproto.RawTreeChangeWithId{root}, Heads: []string{root.Id}})
	require.NoError(t, err)
	require.True(t, attempted)
	tree, err := commitguard.Builder(nil)(storage, acl)
	require.NoError(t, err)
	t.Cleanup(func() { require.NoError(t, tree.Close()) })
	return &sourceReadFixture{object: &Object{tree: tree, signKey: writer.SignKey, spaceId: nativeSpace.Id()},
		identity: identity, owner: writer.SignKey, input: managedsource.Input{Source: identity.Scope.Key,
			OperationID: uuid.NewString(), PayloadHash: managedsource.Hash("synthetic full operation"),
			SourceHash: managedsource.Hash("synthetic original source"), Title: "כותרת מקורית", Paragraph: "תוכן מקורי"}}
}

func (f *sourceReadFixture) pair(t *testing.T, input managedsource.Input, signer crypto.PrivKey) []*treechangeproto.RawTreeChangeWithId {
	t.Helper()
	binding, err := managedsource.NewBinding(f.identity, input)
	require.NoError(t, err)
	arena := &anyenc.Arena{}
	kind, title := arena.NewObject(), arena.NewObject()
	kind.Set("any.type", arena.NewString("page"))
	title.Set("any.name", arena.NewString(input.Title))
	boot := crdt.Change{Dataset: "objects", DataVersion: "v1", TraceIds: managedsource.TraceIDs(binding, "bootstrap"),
		Records: []crdt.RecordChange{{Id: f.object.Id(), Upsert: true, Ops: []crdt.Op{
			{Type: crdt.OpSet, Payload: kind}, {Type: crdt.OpSet, Payload: title}}}}}
	paragraph := arena.NewObject()
	paragraph.Set("type", arena.NewString("paragraph"))
	paragraph.Set("text", arena.NewString(input.Paragraph))
	nav := arena.NewObject()
	nav.Set("parentId", arena.NewString(""))
	nav.Set("pos", arena.NewString("O"))
	paragraph.Set("nav", nav)
	projection := crdt.Change{Dataset: "editor_blocks", DataVersion: "v1", TraceIds: managedsource.TraceIDs(binding, "projection"),
		Records: []crdt.RecordChange{{Id: f.identity.ProjectionID, Upsert: true,
			Ops: []crdt.Op{{Type: crdt.OpSet, Payload: paragraph}}}}}
	first := f.signed(t, boot, []string{f.object.Id()}, signer)
	second := f.signed(t, projection, []string{first.Id}, signer)
	return []*treechangeproto.RawTreeChangeWithId{first, second}
}

func (f *sourceReadFixture) signed(t *testing.T, change crdt.Change, parents []string, signer crypto.PrivKey) *treechangeproto.RawTreeChangeWithId {
	t.Helper()
	payload, err := NewCodec().Encode(&change)
	require.NoError(t, err)
	acl := f.object.tree.AclList()
	acl.RLock()
	head := acl.Head().Id
	acl.RUnlock()
	_, raw, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), f.object.tree.Header()).Build(objecttree.BuilderContent{
		TreeHeadIds: parents, AclHeadId: head, SnapshotBaseId: f.object.Id(), PrivKey: signer,
		Content: payload, DataType: change.Dataset, Timestamp: time.Now().Unix(), Unencrypted: true})
	require.NoError(t, err)
	return raw
}

func (f *sourceReadFixture) ingest(t *testing.T, raw ...*treechangeproto.RawTreeChangeWithId) {
	t.Helper()
	f.object.tree.Lock()
	defer f.object.tree.Unlock()
	heads := append([]string(nil), f.object.tree.Heads()...)
	heads = append(heads, raw[len(raw)-1].Id)
	_, err := f.object.tree.AddRawChanges(context.Background(), objecttree.RawChangesPayload{NewHeads: heads, RawChanges: raw})
	require.NoError(t, err)
}

func (f *sourceReadFixture) read(ctx context.Context, wanted map[string]bool) (ManagedSourceSnapshot, error) {
	f.object.tree.Lock()
	defer f.object.tree.Unlock()
	return f.object.streamManagedSourceReadLocked(ctx, f.identity, wanted)
}

type sourceReadStorageOverride struct {
	objecttree.Storage
	truncate, corrupt, repeat bool
	visited                   int
	after                     func()
}

func (s *sourceReadStorageOverride) GetAfterOrder(ctx context.Context, order string, iter objecttree.StorageIterator) error {
	count := 0
	err := s.Storage.GetAfterOrder(ctx, order, func(ctx context.Context, change objecttree.StorageChange) (bool, error) {
		count++
		s.visited++
		if s.truncate && count == 2 {
			return false, nil
		}
		if s.corrupt && count == 2 {
			change.RawChange = bytes.Clone(change.RawChange)
			change.RawChange[len(change.RawChange)-1] ^= 1
		}
		cont, err := iter(ctx, change)
		if cont && err == nil && s.repeat && count == 1 {
			return iter(ctx, change)
		}
		return cont, err
	})
	if s.after != nil {
		s.after()
	}
	return err
}

func TestManagedSourceReadStreamNativeSignatureScopeAndCompletion(t *testing.T) {
	for _, mode := range []string{"valid", "truncated", "corrupt", "repeated", "cancelled", "ACL advanced", "revoked", "foreign account"} {
		t.Run(mode, func(t *testing.T) {
			f := newSourceReadFixture(t)
			f.ingest(t, f.pair(t, f.input, f.owner)...)
			original := f.object.tree
			ctx, cancel := context.WithCancel(context.Background())
			defer cancel()
			storage := &sourceReadStorageOverride{Storage: original.Storage()}
			// Install the observer BELOW a fresh original guarded tree, not
			// above its authority-bearing Storage. No guard is replaced.
			observed, buildErr := commitguard.Builder(nil)(storage, original.AclList())
			require.NoError(t, buildErr)
			t.Cleanup(func() { require.NoError(t, observed.Close()) })
			f.object.tree = observed
			storage.visited = 0
			switch mode {
			case "truncated":
				storage.truncate = true
			case "corrupt":
				storage.corrupt = true
			case "repeated":
				storage.repeat = true
			case "cancelled":
				storage.after = cancel
			case "ACL advanced":
				storage.after = func() { _ = blockAddWriter(t, f.object) }
			case "revoked":
				storage.after = func() { blockRemoveWriter(t, f.object, f.owner) }
			case "foreign account":
				f.object.signKey = blockAddWriter(t, f.object)
			}
			before := append([]string(nil), original.Heads()...)
			proof, err := f.read(ctx, nil)
			if mode == "valid" {
				require.NoError(t, err)
				require.True(t, proof.IdentityOnly && proof.HasBootstrap)
				require.Equal(t, f.identity, proof.Identity)
				require.Len(t, proof.Commits, 1)
				require.Equal(t, "projection", proof.Commits[0].Stage)
				require.Nil(t, proof.ObjectRow)
				require.Nil(t, proof.Projection)
				revision, revisionErr := managedsource.Revision(f.identity, f.object.Id(), original.Heads())
				require.NoError(t, revisionErr)
				require.Equal(t, revision, proof.Revision)
			} else {
				require.Error(t, err)
				require.False(t, proof.HasBootstrap, "partial validation must not be delivered as an identity proof")
				require.False(t, errors.Is(err, managedsource.ErrHistoryCapacity), "corruption, truncation and revocation are not capacity")
				require.False(t, errors.Is(err, commitguard.ErrNativeCommitGuard), "the observer must retain the actual native authority-bearing storage")
				switch mode {
				case "cancelled":
					require.ErrorIs(t, err, context.Canceled)
				case "ACL advanced":
					require.ErrorIs(t, err, commitguard.ErrNativeACLChanged)
				case "revoked", "foreign account":
					require.ErrorIs(t, err, managedsource.ErrScope)
				}
			}
			if mode != "foreign account" {
				require.Positive(t, storage.visited, "the selected failure must be reached inside the actual native stream")
			}
			require.Equal(t, before, original.Heads(), "read proof must not alter native content")
		})
	}
}

func TestManagedSourceReadStreamRejectsContradictorySignedBootstrap(t *testing.T) {
	f := newSourceReadFixture(t)
	f.ingest(t, f.pair(t, f.input, f.owner)...)
	other := f.input
	other.OperationID = uuid.NewString()
	other.Title = "כותרת סותרת"
	other.Paragraph = "תוכן אחר"
	f.ingest(t, f.pair(t, other, f.owner)...)
	_, err := f.read(context.Background(), nil)
	require.ErrorIs(t, err, managedsource.ErrConflict)
}

func (f *sourceReadFixture) asset(t *testing.T, upload space.ManagedAssetUpload, data []byte) crdt.Change {
	t.Helper()
	id := managedAssetID(f.identity.Scope.AccountID, f.identity.Scope.SpaceID, f.object.Id(), upload.MutationID)
	record := managedAssetRecord{Ref: space.ManagedAssetReference{FileID: id, ObjectID: f.object.Id(), Name: upload.Name,
		Mime: upload.Mime, Size: upload.Size, SHA256: upload.SHA256}, MutationID: upload.MutationID,
		AccountID: f.identity.Scope.AccountID, SpaceID: f.identity.Scope.SpaceID, EditorVersion: upload.IfVersion}
	metadata, err := json.Marshal(record)
	require.NoError(t, err)
	arena := &anyenc.Arena{}
	payload := arena.NewObject()
	payload.Set(managedAssetField, arena.NewStringBytes(metadata))
	payload.Set(managedAssetContentField, arena.NewBinary(data))
	return crdt.Change{Dataset: commitguard.ManagedAssetDataset, DataVersion: managedAssetVersion,
		Records: []crdt.RecordChange{{Id: id, Upsert: true, Ops: []crdt.Op{{Type: crdt.OpSet, Payload: payload}}}}}
}

func TestManagedSourceReadStreamDoesNotStopAtFirstAssetMatch(t *testing.T) {
	f := newSourceReadFixture(t)
	f.ingest(t, f.pair(t, f.input, f.owner)...)
	firstData, laterData := []byte("first signed original bytes"), []byte("later conflicting signed bytes")
	first := assetUpload(firstData)
	change := f.asset(t, first, firstData)
	id := change.Records[0].Id
	parent := append([]string(nil), f.object.tree.Heads()...)
	f.ingest(t, f.signed(t, change, parent, f.owner))
	proof, err := f.read(context.Background(), map[string]bool{id: true})
	require.NoError(t, err)
	require.NotEmpty(t, proof.AssetProofs[id])
	later := assetUpload(laterData)
	later.MutationID, later.Name, later.Mime, later.IfVersion = first.MutationID, first.Name, first.Mime, first.IfVersion
	// The two otherwise valid native signed claims share the same original
	// parent, as independently offline peers can do. No in-memory fake record
	// is substituted for original native persistence/signature verification.
	f.ingest(t, f.signed(t, f.asset(t, later, laterData), parent, f.owner))
	_, err = f.read(context.Background(), map[string]bool{id: true})
	require.ErrorIs(t, err, managedsource.ErrConflict)
}

func TestManagedSourceReadMetadataBoundDoesNotRetryAsHistoryOverflow(t *testing.T) {
	summary := sourceReadSummary{bytes: managedSourceReadMetadataLimit - 1}
	values := map[string]string{}
	err := summary.remember(values, "new-native-key", "new-native-value", managedsource.ErrConflict)
	require.ErrorIs(t, err, managedsource.ErrReadCapacity)
	require.ErrorIs(t, err, managedsource.ErrUnknown)
	require.False(t, errors.Is(err, managedsource.ErrHistoryCapacity))
	require.Empty(t, values)
}
