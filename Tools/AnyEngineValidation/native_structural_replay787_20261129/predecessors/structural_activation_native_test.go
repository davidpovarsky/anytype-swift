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
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/schema"
	"github.com/anyproto/any-sync/commonspace/object/accountdata"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/acl/recordverifier"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/synctree/updatelistener"
	"github.com/anyproto/any-sync/commonspace/object/tree/treestorage"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/commonspace/spacepayloads"
	"github.com/anyproto/any-sync/commonspace/spacestorage"
	"github.com/anyproto/any-sync/consensus/consensusproto"
	"github.com/anyproto/any-sync/util/cidutil"
	"github.com/anyproto/any-sync/util/crypto"
	"github.com/stretchr/testify/require"
)

// These controls use real disposable native and projection databases, actual
// signed ACL records, encryption keys, native ObjectTree and commitguard.
// The fixture editor is an explicit stateless DefaultHandler clone. It proves
// native record/ownership behavior, not the ANY editor's Unicode/topology/mark
// semantics, a loaded Space Store, HTTP routing or feature activation.
type activationNativeEditor struct { crdt.DefaultHandler }

func (activationNativeEditor) NewStructuralLegacyReplayHandler() crdt.Handler {
	return activationNativeEditor{}
}

type activationNativeStorage struct {
	objecttree.Storage
	appends int
}

func (s *activationNativeStorage) AddAll(ctx context.Context, changes []objecttree.StorageChange,
	heads []string, snapshot string) error {
	err := s.Storage.AddAll(ctx, changes, heads, snapshot)
	if err == nil { s.appends++ }
	return err
}

type activationNativeFixture struct {
	ctx context.Context
	obj *Object
	journal *migrationintent.Store
	acl list.AclList
	writer crypto.PrivKey
	storage *activationNativeStorage
	seedRecordID string
	gateError error
}

func activationNativeACLRecord(t *testing.T, acl list.AclList,
	build func() (*consensusproto.RawRecord, error)) {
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

func newActivationNativeFixture(t *testing.T, replayClone bool) *activationNativeFixture {
	t.Helper()
	ctx, cancel := context.WithTimeout(context.Background(), 60*time.Second)
	t.Cleanup(cancel)
	owner, err := accountdata.NewRandom()
	require.NoError(t, err)
	member, err := accountdata.NewRandom()
	require.NoError(t, err)
	master, _, err := crypto.GenerateRandomEd25519KeyPair()
	require.NoError(t, err)
	metadata, _, err := crypto.GenerateRandomEd25519KeyPair()
	require.NoError(t, err)
	payload, err := spacepayloads.StoragePayloadForSpaceCreate(spacepayloads.SpaceCreatePayload{
		SigningKey: owner.SignKey, SpaceType: "space", ReplicationKey: 10, MasterKey: master,
		ReadKey: crypto.NewAES(), MetadataKey: metadata, Metadata: []byte("structural activation native fixture"),
	})
	require.NoError(t, err)
	native, err := nativeStore.Open(ctx, filepath.Join(t.TempDir(), "native.db"),
		&nativeStore.Config{ReadConnections: 2})
	require.NoError(t, err)
	t.Cleanup(func() { require.NoError(t, native.Close()) })
	sp, err := spacestorage.Create(ctx, native, payload)
	require.NoError(t, err)
	aclStorage, err := sp.AclStorage()
	require.NoError(t, err)
	acl, err := list.BuildAclListWithIdentity(owner, aclStorage, recordverifier.NewValidateFull())
	require.NoError(t, err)
	activationNativeACLRecord(t, acl, func() (*consensusproto.RawRecord, error) {
		return acl.RecordBuilder().BuildAccountsAdd(list.AccountsAddPayload{
			Additions: []list.AccountAdd{{Identity: member.SignKey.GetPublic(),
				Permissions: list.AclPermissionsWriter, Metadata: []byte("disposable activation writer")}},
		})
	})
	db, err := projectionStore.Open(ctx, filepath.Join(t.TempDir(), "projection.db"),
		&projectionStore.Config{ReadConcurrency: 1, CacheSize: 32,
			Durability: projectionStore.DurabilityConfig{FlushMode: projectionStore.FlushModeCheckpointFull}})
	require.NoError(t, err)
	t.Cleanup(func() { require.NoError(t, db.Close()) })

	acl.RLock()
	aclHead := acl.Head().Id
	acl.RUnlock()
	_, root, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), nil).BuildRoot(
		objecttree.InitialContent{PrivKey: owner.SignKey, AclHeadId: aclHead, SpaceId: sp.Id(),
			ChangeType: "object", Seed: []byte("structural activation signed root")})
	require.NoError(t, err)
	nativeTreeStorage, err := sp.CreateTreeStorage(ctx, treestorage.TreeStorageCreatePayload{
		RootRawChange: root, Heads: []string{root.Id},
	})
	require.NoError(t, err)
	observed := &activationNativeStorage{Storage: nativeTreeStorage}
	f := &activationNativeFixture{ctx: ctx, acl: acl, writer: member.SignKey, storage: observed}
	tree, err := commitguard.Builder(nil)(observed, acl)
	require.NoError(t, err)
	t.Cleanup(func() {
		if f.obj != nil { require.NoError(t, f.obj.Close()) } else { require.NoError(t, tree.Close()) }
	})
	// This is the same actual prepared-append configuration required by the
	// native guard. It does not replace the tree or its storage implementation.
	tree.SetDeferredUpdater(true)
	var editor crdt.Handler = crdt.DefaultHandler{}
	if replayClone { editor = activationNativeEditor{} }
	ctrl, err := crdt.NewController(ctx, root.Id, db, crdt.HandlerReg{
		Name: "editor_blocks", Version: "editor_blocks-v1", Handler: editor,
		Schema: schema.Dataset{Dynamic: true},
	})
	require.NoError(t, err)
	t.Cleanup(func() {
		if f.obj == nil { require.NoError(t, ctrl.CloseOwnedCollections()) }
	})
	ctrl.SetSpaceId(sp.Id())
	ctrl.SetApplySeqAllocator(crdt.NewApplySeqAllocator(nil))
	obj, err := New(Config{SpaceId: sp.Id(), SignKey: member.SignKey, Controller: ctrl,
		WriteGate: func() error { return f.gateError }},
		func(updatelistener.UpdateListener) (objecttree.ObjectTree, error) { return tree, nil })
	require.NoError(t, err)
	f.obj = obj
	f.journal, err = migrationintent.Open(ctx, db, member.SignKey.GetPublic().Account(), sp.Id())
	require.NoError(t, err)
	created, err := obj.LocalWriteCurrentWriter(ctx, crdt.Change{
		Dataset: "editor_blocks", DataVersion: "editor_blocks-v1",
		Records: []crdt.RecordChange{{Id: "", Upsert: true, Ops: []crdt.Op{{
			Type: crdt.OpSet, Payload: anyenc.MustParseJson(
				"{\"type\":\"paragraph\",\"text\":\"שלום 🌱\",\"nav\":{\"parentId\":\"\",\"pos\":\"m\"},\"unknownFixtureField\":{\"retain\":true}}"),
		}}}},
	})
	require.NoError(t, err)
	require.Empty(t, created.Rejections)
	require.Len(t, created.RecordIds, 1)
	f.seedRecordID = created.RecordIds[0]
	return f
}

func (f *activationNativeFixture) request(t *testing.T, operation string) StructuralActivationRecordRequest {
	t.Helper()
	seed, err := f.obj.CaptureStructuralLegacyState(f.ctx,
		DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits())
	require.NoError(t, err, "the positive constructor must reach the real signed-history/strict-row reader")
	require.Len(t, seed.Rows, 1)
	require.Equal(t, f.seedRecordID, seed.Rows[0].ID)
	require.False(t, seed.ActivationVerified)
	require.False(t, seed.CurrentWriterChecked)
	id := f.journal.Identity()
	return StructuralActivationRecordRequest{
		Binding: migrationintent.StructuralActivationBinding{
			StoreID: id.StoreID, AccountID: id.AccountID, SpaceID: id.SpaceID,
			ObjectID: f.obj.Id(), OperationID: migrationintent.Digest([]byte(operation)),
		},
		ExpectedSeedSHA256: seed.StableSeedSHA256,
		HistoryLimits: DefaultStructuralHistoryLimits(), SeedLimits: crdt.DefaultStructuralSeedLimits(),
	}
}

func activationNativePrepared(t *testing.T, f *activationNativeFixture,
	request StructuralActivationRecordRequest) *StructuralActivationRecordReceipt {
	t.Helper()
	before := f.storage.appends
	heads := append([]string(nil), f.obj.Tree().Heads()...)
	receipt, err := f.obj.PrepareStructuralActivationRecord(f.ctx, f.journal, request)
	require.NoError(t, err)
	require.NotNil(t, receipt)
	require.Equal(t, "prepared", receipt.State)
	require.False(t, receipt.NativeRecordObserved)
	require.True(t, receipt.CurrentWriterCheckedAtAdmission)
	require.False(t, receipt.ProjectionQualified)
	require.Equal(t, request.Binding, receipt.Binding)
	require.Equal(t, request.ExpectedSeedSHA256, receipt.SeedSHA256)
	require.Equal(t, before, f.storage.appends, "preparation cannot append native history")
	require.Equal(t, heads, f.obj.Tree().Heads())
	found, err := f.obj.Tree().Storage().Has(f.ctx, receipt.ChangeID)
	require.NoError(t, err)
	require.False(t, found)
	return receipt
}

func (f *activationNativeFixture) edit(t *testing.T, text string) {
	t.Helper()
	arena := &anyenc.Arena{}
	_, err := f.obj.LocalWriteCurrentWriter(f.ctx, crdt.Change{
		Dataset: "editor_blocks", DataVersion: "editor_blocks-v1",
		Records: []crdt.RecordChange{{Id: f.seedRecordID, Ops: []crdt.Op{{
			Type: crdt.OpSet, Path: []string{"text"}, Payload: arena.NewString(text),
		}}}},
	})
	require.NoError(t, err)
}

func TestStructuralActivationNativeSignedReservationAndStoredObservation(t *testing.T) {
	f := newActivationNativeFixture(t, true)
	request := f.request(t, "signed-reservation")
	first := activationNativePrepared(t, f, request)
	entry, err := f.journal.LoadStructuralActivation(f.ctx, request.Binding)
	require.NoError(t, err)
	require.Equal(t, first.ChangeID, entry.ChangeID)
	require.Equal(t, first.RawSHA256, migrationintent.Digest(entry.Raw))
	again := activationNativePrepared(t, f, request)
	require.Equal(t, first, again, "repeat preparation retains the first exact native envelope")
	retained, err := f.journal.LoadStructuralActivation(f.ctx, request.Binding)
	require.NoError(t, err)
	require.Equal(t, entry, retained)

	before := f.storage.appends
	stored, err := f.obj.CommitStructuralActivationRecord(f.ctx, f.journal, request)
	require.NoError(t, err)
	require.Equal(t, "stored-awaiting-projection", stored.State)
	require.True(t, stored.NativeRecordObserved)
	require.False(t, stored.ProjectionQualified)
	require.Equal(t, before+1, f.storage.appends)
	raw, err := f.obj.Tree().Storage().Get(f.ctx, entry.ChangeID)
	require.NoError(t, err)
	require.True(t, bytes.Equal(entry.Raw, raw.RawChange))
	require.NotZero(t, raw.AddSeq)
	require.NotEmpty(t, raw.OrderId)
	status, err := f.obj.StructuralActivationRecordStatus(f.ctx, f.journal, request.Binding)
	require.NoError(t, err)
	require.Equal(t, stored, status)
	repeated, err := f.obj.CommitStructuralActivationRecord(f.ctx, f.journal, request)
	require.NoError(t, err)
	require.Equal(t, stored, repeated)
	require.Equal(t, before+1, f.storage.appends, "stored reconciliation must not append again")

	prefix, err := f.obj.VerifyStructuralActivationPrefix(f.ctx, entry.ChangeID,
		request.HistoryLimits, request.SeedLimits)
	require.NoError(t, err)
	require.True(t, prefix.SignedAncestorPrefixVerified)
	require.Equal(t, request.ExpectedSeedSHA256, prefix.SeedSHA256)
	require.Equal(t, 1, prefix.VerifiedRows)
	require.Empty(t, prefix.UnsupportedLegacyChangeIDs)
	require.False(t, prefix.CurrentProjectionQualified)
	require.False(t, prefix.CurrentWriterLeaseGranted)
}

type activationNativeLostAckTree struct {
	objecttree.ObjectTree
	fail error
}

func (t *activationNativeLostAckTree) AddRawChanges(ctx context.Context,
	payload objecttree.RawChangesPayload) (objecttree.AddResult, error) {
	result, err := t.ObjectTree.AddRawChanges(ctx, payload)
	if err == nil && t.fail != nil {
		lost := t.fail
		t.fail = nil
		return result, lost
	}
	return result, err
}

func TestStructuralActivationNativeLostAppendAcknowledgment(t *testing.T) {
	f := newActivationNativeFixture(t, true)
	request := f.request(t, "lost-native-ack")
	prepared := activationNativePrepared(t, f, request)
	lost := errors.New("fixture: response lost after actual guarded native append")
	f.obj.tree = &activationNativeLostAckTree{ObjectTree: f.obj.tree, fail: lost}
	before := f.storage.appends
	pending, err := f.obj.CommitStructuralActivationRecord(f.ctx, f.journal, request)
	require.ErrorIs(t, err, lost)
	require.ErrorIs(t, err, ErrStructuralActivationPending)
	require.NotNil(t, pending)
	require.Equal(t, prepared.ChangeID, pending.ChangeID)
	require.Equal(t, "outcome-pending", pending.State)
	require.False(t, pending.NativeRecordObserved)
	require.False(t, pending.ProjectionQualified)
	require.Equal(t, before+1, f.storage.appends, "the injected error follows the real native write")
	found, err := f.obj.Tree().Storage().Has(f.ctx, prepared.ChangeID)
	require.NoError(t, err)
	require.True(t, found)
	status, err := f.obj.StructuralActivationRecordStatus(f.ctx, f.journal, request.Binding)
	require.NoError(t, err)
	require.Equal(t, "stored-awaiting-projection", status.State)
	require.True(t, status.NativeRecordObserved)
	require.Equal(t, prepared.ChangeID, status.ChangeID)
	require.False(t, status.ProjectionQualified)
	recovered, err := f.obj.CommitStructuralActivationRecord(f.ctx, f.journal, request)
	require.NoError(t, err)
	require.Equal(t, status, recovered)
	require.Equal(t, before+1, f.storage.appends)
}

func TestStructuralActivationNativeSeedAndHeadRefusal(t *testing.T) {
	for _, mode := range []string{"changed-before-prepare", "changed-after-prepare"} {
		t.Run(mode, func(t *testing.T) {
			f := newActivationNativeFixture(t, true)
			request := f.request(t, mode)
			var prepared *StructuralActivationRecordReceipt
			if mode == "changed-after-prepare" {
				prepared = activationNativePrepared(t, f, request)
			}
			f.edit(t, "ordinary native edit after the reviewed source")
			before := f.storage.appends
			heads := append([]string(nil), f.obj.Tree().Heads()...)
			if prepared == nil {
				result, err := f.obj.PrepareStructuralActivationRecord(f.ctx, f.journal, request)
				require.Nil(t, result)
				require.ErrorIs(t, err, ErrStructuralActivationSeedChanged)
				_, err = f.journal.LoadStructuralActivation(f.ctx, request.Binding)
				require.ErrorIs(t, err, migrationintent.ErrNotFound)
			} else {
				result, err := f.obj.CommitStructuralActivationRecord(f.ctx, f.journal, request)
				require.ErrorIs(t, err, migrationintent.ErrObsolete)
				require.NotNil(t, result)
				require.Equal(t, "obsolete", result.State)
				require.Equal(t, prepared.ChangeID, result.ChangeID)
				require.False(t, result.NativeRecordObserved)
				require.False(t, result.ProjectionQualified)
				found, err := f.obj.Tree().Storage().Has(f.ctx, prepared.ChangeID)
				require.NoError(t, err)
				require.False(t, found)
			}
			require.Equal(t, before, f.storage.appends)
			require.Equal(t, heads, f.obj.Tree().Heads())
		})
	}
}

func TestStructuralActivationNativeSignedWrongPayloadRefusal(t *testing.T) {
	f := newActivationNativeFixture(t, true)
	request := f.request(t, "valid-signature-wrong-payload")
	seed, err := f.obj.CaptureStructuralLegacyState(f.ctx, request.HistoryLimits, request.SeedLimits)
	require.NoError(t, err)
	manifest, err := structuralActivationManifestFromSeed(seed, request.Binding)
	require.NoError(t, err)
	expected, err := structuralActivationEncode(manifest)
	require.NoError(t, err)
	wrong := bytes.Clone(expected)
	wrong[len(wrong)-1] ^= 1
	timestamp := ts(0)
	tree := f.obj.Tree()
	var raw *treechangeproto.RawTreeChangeWithId
	func() {
		tree.Lock()
		defer tree.Unlock()
		raw, err = tree.PrepareChange(objecttree.SignableChangeContent{
			Data: wrong, Key: f.writer, ShouldBeEncrypted: true,
			DataType: migrationintent.StructuralActivationDataset, Timestamp: timestamp,
		})
		if err != nil { return }
		// Prove this is a genuinely signed, current-parent/current-writer
		// envelope admitted by the existing native context constructor.
		_, _, err = commitguard.PreparedContext(f.ctx, tree, f.writer.GetPublic(), raw)
	}()
	require.NoError(t, err)
	entry := &migrationintent.PreparedStructuralActivation{
		Contract: migrationintent.StructuralActivationJournalContract, Binding: request.Binding,
		SeedSHA256: seed.StableSeedSHA256, NativeParents: append([]string(nil), seed.NativeFrontier...),
		ChangeID: raw.Id, Raw: bytes.Clone(raw.RawChange), Payload: bytes.Clone(expected),
		RawSHA256: migrationintent.Digest(raw.RawChange), PayloadSHA256: migrationintent.Digest(expected),
		Timestamp: timestamp,
	}
	entry.Fingerprint, err = f.journal.StructuralActivationFingerprint(
		entry.Binding, entry.SeedSHA256, entry.NativeParents, entry.Payload)
	require.NoError(t, err)
	_, err = f.journal.ReserveStructuralActivation(f.ctx, entry)
	require.NoError(t, err, "private journal admission is data validation, not native operation authority")
	before := f.storage.appends
	result, err := f.obj.PrepareStructuralActivationRecord(f.ctx, f.journal, request)
	require.ErrorIs(t, err, commitguard.ErrNativeCommitGuard)
	require.Nil(t, result)
	require.Equal(t, before, f.storage.appends)
	found, err := tree.Storage().Has(f.ctx, entry.ChangeID)
	require.NoError(t, err)
	require.False(t, found)
}

func TestStructuralActivationNativeAuthorityAndLifetimeRefusals(t *testing.T) {
	for _, mode := range []string{"revoked-writer", "current-write-gate", "cancelled", "closed-object", "foreign-store"} {
		t.Run(mode, func(t *testing.T) {
			f := newActivationNativeFixture(t, true)
			request := f.request(t, mode)
			_ = activationNativePrepared(t, f, request)
			before := f.storage.appends
			ctx := f.ctx
			var expected error
			switch mode {
			case "revoked-writer":
				metadata, _, err := crypto.GenerateRandomEd25519KeyPair()
				require.NoError(t, err)
				activationNativeACLRecord(t, f.acl, func() (*consensusproto.RawRecord, error) {
					return f.acl.RecordBuilder().BuildAccountRemove(list.AccountRemovePayload{
						Identities: []crypto.PubKey{f.writer.GetPublic()},
						Change: list.ReadKeyChangePayload{MetadataKey: metadata, ReadKey: crypto.NewAES()},
					})
				})
				expected = list.ErrInsufficientPermissions
			case "current-write-gate":
				f.gateError = errors.New("fixture: original live Store write gate closed")
				expected = f.gateError
			case "cancelled":
				var cancel context.CancelFunc
				ctx, cancel = context.WithCancel(f.ctx)
				cancel()
				expected = context.Canceled
			case "closed-object":
				require.NoError(t, f.obj.Close())
				expected = ErrClosed
			case "foreign-store":
				request.Binding.StoreID = migrationintent.Digest([]byte("another physical projection generation"))
				expected = migrationintent.ErrStructuralActivationBinding
			}
			result, err := f.obj.CommitStructuralActivationRecord(ctx, f.journal, request)
			require.ErrorIs(t, err, expected)
			require.Nil(t, result)
			require.Equal(t, before, f.storage.appends)
		})
	}
}

func TestStructuralActivationNativeUnsupportedReplayHandler(t *testing.T) {
	f := newActivationNativeFixture(t, false)
	request := f.request(t, "no-native-editor-clone")
	before := f.storage.appends
	result, err := f.obj.PrepareStructuralActivationRecord(f.ctx, f.journal, request)
	require.Nil(t, result)
	require.ErrorIs(t, err, crdt.ErrStructuralPrefixHandler)
	require.Equal(t, before, f.storage.appends)
	_, err = f.journal.LoadStructuralActivation(f.ctx, request.Binding)
	require.ErrorIs(t, err, migrationintent.ErrNotFound)
}
