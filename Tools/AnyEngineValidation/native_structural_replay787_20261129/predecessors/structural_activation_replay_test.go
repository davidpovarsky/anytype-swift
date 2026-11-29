package object

import (
	"context"
	"errors"
	"path/filepath"
	"testing"

	anystore "github.com/anyproto/any-store/v2"
	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/schema"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/synctree/updatelistener"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/consensus/consensusproto"
	"github.com/anyproto/any-sync/util/crypto"
	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/stretchr/testify/require"
)

// These new controls reuse only the original native fixture helpers. Its six
// old method bodies are not part of this selection. The editor remains the
// explicitly synthetic stateless clone; this is not a full ANY/Space/HTTP run.
type activationReplayColdFixture struct {
	obj *Object
	controller *crdt.Controller
	tree objecttree.ObjectTree
	writeChecks int
}

func activationReplayCommit(t *testing.T, f *activationNativeFixture, label string) *StructuralActivationRecordReceipt {
	t.Helper()
	request := f.request(t, label)
	_ = activationNativePrepared(t, f, request)
	receipt, err := f.obj.CommitStructuralActivationRecord(f.ctx, f.journal, request)
	require.NoError(t, err)
	require.NotNil(t, receipt)
	require.True(t, receipt.NativeRecordObserved)
	require.False(t, receipt.ProjectionQualified)
	return receipt
}

// A separate empty projection DB and rebuilt real native tree exercise replay
// before New binds o.tree. No source journal or sign key is passed to this
// reader. The real ACL contains the root owner's read keys; the record author
// is the distinct writer account used by newActivationNativeFixture.
func activationReplayCold(t *testing.T, f *activationNativeFixture, clone bool) (*activationReplayColdFixture, error) {
	t.Helper()
	spaceID, objectID := f.obj.spaceId, f.obj.Id()
	if err := f.obj.Close(); err != nil { return nil, err }
	db, err := anystore.Open(f.ctx, filepath.Join(t.TempDir(), "cold-projection.db"),
		&anystore.Config{ReadConcurrency: 1, CacheSize: 32,
			Durability: anystore.DurabilityConfig{FlushMode: anystore.FlushModeCheckpointFull}})
	require.NoError(t, err)
	t.Cleanup(func() { require.NoError(t, db.Close()) })
	tree, err := commitguard.Builder(nil)(f.storage, f.acl)
	require.NoError(t, err)
	tree.SetDeferredUpdater(true)
	cold := &activationReplayColdFixture{tree: tree}
	t.Cleanup(func() {
		if cold.obj != nil {
			require.NoError(t, cold.obj.Close())
		} else {
			if cold.controller != nil { require.NoError(t, cold.controller.CloseOwnedCollections()) }
			require.NoError(t, tree.Close())
		}
	})
	var editor crdt.Handler = crdt.DefaultHandler{}
	if clone { editor = activationNativeEditor{} }
	ctrl, err := crdt.NewController(f.ctx, objectID, db, crdt.HandlerReg{
		Name: "editor_blocks", Version: "editor_blocks-v1", Handler: editor,
		Schema: schema.Dataset{Dynamic: true},
	})
	require.NoError(t, err)
	cold.controller = ctrl
	ctrl.SetSpaceId(spaceID)
	ctrl.SetApplySeqAllocator(crdt.NewApplySeqAllocator(nil))
	obj, err := New(Config{SpaceId: spaceID, Controller: ctrl, SignKey: nil,
		WriteGate: func() error {
			cold.writeChecks++
			return errors.New("fixture: read-only receiver has no current write permission")
		}},
		func(listener updatelistener.UpdateListener) (objecttree.ObjectTree, error) {
			if err := listener.Rebuild(tree); err != nil { return nil, err }
			return tree, nil
		})
	cold.obj = obj
	return cold, err
}

func activationReplayRead(t *testing.T, obj *Object) *crdt.StructuralActivationReplayObservation {
	t.Helper()
	tree := obj.Tree()
	tree.Lock()
	observed, err := obj.Controller().ReadStructuralActivationReplay(context.Background())
	tree.Unlock()
	require.NoError(t, err)
	require.NotNil(t, observed)
	require.False(t, observed.ProjectionQualified)
	return observed
}

// Append an actually signed/encrypted current-parent record through the
// original prepared guard. The test deliberately does NOT call the structural
// producer; the replay verifier must independently reject a false manifest.
func activationReplayAppend(t *testing.T, f *activationNativeFixture, payload []byte,
	dataType string) *treechangeproto.RawTreeChangeWithId {
	t.Helper()
	tree := f.obj.Tree()
	var raw *treechangeproto.RawTreeChangeWithId
	var err error
	func() {
		tree.Lock()
		defer tree.Unlock()
		raw, err = tree.PrepareChange(objecttree.SignableChangeContent{
			Data: payload, Key: f.writer, ShouldBeEncrypted: true,
			DataType: dataType, Timestamp: ts(0),
		})
		if err != nil { return }
		appendCtx, _, contextErr := commitguard.PreparedContext(f.ctx, tree, f.writer.GetPublic(), raw)
		if contextErr != nil { err = contextErr; return }
		_, err = tree.AddRawChanges(appendCtx, objecttree.RawChangesPayload{
			NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw},
		})
	}()
	require.NoError(t, err)
	require.NotNil(t, raw)
	stored, err := tree.Storage().Has(f.ctx, raw.Id)
	require.NoError(t, err)
	require.True(t, stored, "the negative must reach real native storage, not fail before replay")
	return raw
}

func activationReplayManifest(t *testing.T, f *activationNativeFixture, label string) structuralActivationManifest {
	t.Helper()
	request := f.request(t, label)
	seed, err := f.obj.CaptureStructuralLegacyState(f.ctx, request.HistoryLimits, request.SeedLimits)
	require.NoError(t, err)
	manifest, err := structuralActivationManifestFromSeed(seed, request.Binding)
	require.NoError(t, err)
	return manifest
}

func TestStructuralActivationReplayColdReaderBeforeBinding(t *testing.T) {
	f := newActivationNativeFixture(t, true)
	receipt := activationReplayCommit(t, f, "cold-reader-before-binding")
	// Historical validity survives removal of the originating writer. The
	// replaying reader never calls that writer's current authorization gate.
	metadata, _, err := crypto.GenerateRandomEd25519KeyPair()
	require.NoError(t, err)
	activationNativeACLRecord(t, f.acl, func() (*consensusproto.RawRecord, error) {
		return f.acl.RecordBuilder().BuildAccountRemove(list.AccountRemovePayload{
			Identities: []crypto.PubKey{f.writer.GetPublic()},
			Change: list.ReadKeyChangePayload{MetadataKey: metadata, ReadKey: crypto.NewAES()},
		})
	})
	before := f.storage.appends
	cold, err := activationReplayCold(t, f, true)
	require.NoError(t, err)
	require.NotNil(t, cold.obj)
	require.Nil(t, cold.obj.signKey)
	require.Zero(t, cold.writeChecks)
	require.False(t, cold.obj.buildingTree)
	observed := activationReplayRead(t, cold.obj)
	require.Equal(t, receipt.ChangeID, observed.Record.ChangeID)
	require.Equal(t, f.writer.GetPublic().Account(), observed.Record.AuthorAccountID)
	require.Equal(t, receipt.SeedSHA256, observed.Record.SeedSHA256)
	require.Equal(t, observed.MaxAddSeq, cold.controller.MaxAddSeq())
	verification, err := cold.obj.VerifyStructuralActivationPrefix(f.ctx, receipt.ChangeID,
		DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits())
	require.NoError(t, err)
	require.True(t, verification.SignedAncestorPrefixVerified)
	require.False(t, verification.CurrentProjectionQualified)
	require.False(t, verification.CurrentWriterLeaseGranted)
	require.NoError(t, cold.obj.ColdRestore(f.ctx))
	require.Equal(t, before, f.storage.appends, "cold replay does not append a replacement record")
	require.Zero(t, cold.writeChecks)
}

func TestStructuralActivationReplayHotObservationHasNoEditorEvent(t *testing.T) {
	f := newActivationNativeFixture(t, true)
	receipt := activationReplayCommit(t, f, "hot-observation")
	beforeSeq, beforeAppends := f.obj.Controller().MaxAddSeq(), f.storage.appends
	applyEvents, replayEvents := 0, 0
	f.obj.afterApply = func(context.Context, *Object, *crdt.Change, *crdt.ApplyResult) { applyEvents++ }
	f.obj.afterReplay = func(context.Context, *Object) { replayEvents++ }
	require.NoError(t, f.obj.ColdRestore(f.ctx))
	observed := activationReplayRead(t, f.obj)
	require.Equal(t, receipt.ChangeID, observed.Record.ChangeID)
	require.Greater(t, observed.MaxAddSeq, beforeSeq)
	require.Equal(t, observed.MaxAddSeq, f.obj.Controller().MaxAddSeq())
	require.Zero(t, applyEvents)
	require.Zero(t, replayEvents)
	require.NoError(t, f.obj.ColdRestore(f.ctx))
	require.Equal(t, beforeAppends, f.storage.appends)
}

func TestStructuralActivationReplaySignedAuthorMismatchRefuses(t *testing.T) {
	f := newActivationNativeFixture(t, true)
	manifest := activationReplayManifest(t, f, "false-signed-manifest-author")
	_, foreign, err := crypto.GenerateRandomEd25519KeyPair()
	require.NoError(t, err)
	manifest.AccountID = foreign.Account()
	payload, err := structuralActivationEncode(manifest)
	require.NoError(t, err)
	_, err = structuralActivationParsePayload(payload)
	require.NoError(t, err, "closed payload constructor must pass before native-author refusal")
	beforeSeq := f.obj.Controller().MaxAddSeq()
	_ = activationReplayAppend(t, f, payload, migrationintent.StructuralActivationDataset)
	err = f.obj.ColdRestore(f.ctx)
	require.ErrorIs(t, err, ErrStructuralActivationPrefix)
	require.ErrorIs(t, err, ErrStructuralActivationReplay)
	require.Equal(t, beforeSeq, f.obj.Controller().MaxAddSeq())
	require.True(t, f.obj.applyGap)
	f.obj.Tree().Lock()
	observed, readErr := f.obj.Controller().ReadStructuralActivationReplay(f.ctx)
	f.obj.Tree().Unlock()
	require.Error(t, readErr)
	require.Nil(t, observed)
}

func TestStructuralActivationReplaySignedDataTypeCannotHideControl(t *testing.T) {
	f := newActivationNativeFixture(t, true)
	manifest := activationReplayManifest(t, f, "hidden-control-dataset")
	payload, err := structuralActivationEncode(manifest)
	require.NoError(t, err)
	beforeSeq := f.obj.Controller().MaxAddSeq()
	_ = activationReplayAppend(t, f, payload, "unrelated-native-control")
	err = f.obj.ColdRestore(f.ctx)
	require.ErrorIs(t, err, ErrStructuralActivationReplay)
	require.Equal(t, beforeSeq, f.obj.Controller().MaxAddSeq())
	require.True(t, f.obj.applyGap)
}

func TestStructuralActivationReplayUnsupportedCloneKeepsGap(t *testing.T) {
	f := newActivationNativeFixture(t, true)
	receipt := activationReplayCommit(t, f, "cold-unsupported-clone")
	before := f.storage.appends
	cold, err := activationReplayCold(t, f, false)
	require.ErrorIs(t, err, crdt.ErrStructuralPrefixHandler)
	require.ErrorIs(t, err, ErrStructuralActivationReplay)
	require.Nil(t, cold.obj)
	require.Zero(t, cold.writeChecks)
	cold.tree.Lock()
	observed, readErr := cold.controller.ReadStructuralActivationReplay(f.ctx)
	cold.tree.Unlock()
	require.Error(t, readErr)
	require.Nil(t, observed)
	stored, err := f.storage.Has(f.ctx, receipt.ChangeID)
	require.NoError(t, err)
	require.True(t, stored)
	require.Equal(t, before, f.storage.appends)
}

func TestStructuralActivationReplayLaterLegacyEditIsNotCurrentProjection(t *testing.T) {
	f := newActivationNativeFixture(t, true)
	receipt := activationReplayCommit(t, f, "later-legacy-conflict")
	require.NoError(t, f.obj.ColdRestore(f.ctx))
	first := activationReplayRead(t, f.obj)
	write, err := f.obj.LocalWriteCurrentWriter(f.ctx, crdt.Change{
		Dataset: "editor_blocks", DataVersion: "editor_blocks-v1",
		Records: []crdt.RecordChange{{Id: f.seedRecordID, Ops: []crdt.Op{{
			Type: crdt.OpSet, Path: []string{"text"}, Payload: (&anyenc.Arena{}).NewString("ordinary later edit"),
		}}}},
	})
	require.NoError(t, err)
	require.Empty(t, write.Rejections)
	verified, err := f.obj.VerifyStructuralActivationPrefix(f.ctx, receipt.ChangeID,
		DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits())
	require.NoError(t, err)
	require.True(t, verified.SignedAncestorPrefixVerified)
	require.False(t, verified.CurrentProjectionQualified)
	require.False(t, verified.CurrentWriterLeaseGranted)
	require.Len(t, verified.UnsupportedLegacyChangeIDs, 1)
	require.NoError(t, f.obj.ColdRestore(f.ctx))
	after := activationReplayRead(t, f.obj)
	require.Equal(t, first.Record.PayloadSHA256, after.Record.PayloadSHA256)
	require.Equal(t, first.Record.ChangeID, after.Record.ChangeID)
	require.False(t, after.ProjectionQualified)
}
