package object

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"path/filepath"
	"testing"
	"time"
	"unicode/utf16"

	nativeStore "github.com/anyproto/any-store"
	projectionStore "github.com/anyproto/any-store/v2"
	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/managedintent"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/schema"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any-sync/commonspace/object/accountdata"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/acl/recordverifier"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/synctree/updatelistener"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/commonspace/spacepayloads"
	"github.com/anyproto/any-sync/commonspace/spacestorage"
	"github.com/anyproto/any-sync/consensus/consensusproto"
	"github.com/anyproto/any-sync/util/crypto"
	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
)

// This native component constructor uses the same real DB/ACL/tree/controller
// primitives as newActivationNativeFixture, with the canonical signed
// creation-v2 root instead of an encrypted root. The independently initialized
// DefaultHandler clone is an explicit fixture declaration, not the ANY editor.
// The separate migrationnative method owns actual ANY catalog acceptance.
func newTorahQuoteNativeFixture(t *testing.T) *activationNativeFixture {
	t.Helper()
	ctx, cancel := context.WithTimeout(context.Background(), 4*time.Minute)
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
		ReadKey: crypto.NewAES(), MetadataKey: metadata, Metadata: []byte("new native quote component fixture")})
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
	activationNativeACLRecord(t, acl, func() (*consensusproto.RawRecord, error) {
		return acl.RecordBuilder().BuildAccountsAdd(list.AccountsAddPayload{Additions: []list.AccountAdd{{
			Identity: member.SignKey.GetPublic(), Permissions: list.AclPermissionsWriter, Metadata: []byte("native quote writer")}}})
	})
	db, err := projectionStore.Open(ctx, filepath.Join(t.TempDir(), "projection.db"),
		&projectionStore.Config{ReadConcurrency: 1, CacheSize: 32,
			Durability: projectionStore.DurabilityConfig{FlushMode: projectionStore.FlushModeCheckpointFull}})
	require.NoError(t, err)
	t.Cleanup(func() { require.NoError(t, db.Close()) })
	binding, err := managedintent.NewBinding(member.SignKey.GetPublic().Account(), sp.Id(), managedintent.Input{
		LogicalID: uuid.NewString(), Title: "Original native fixture", InitialParagraph: "שלום 🌱"})
	require.NoError(t, err)
	acl.RLock()
	aclHead := acl.Head().Id
	acl.RUnlock()
	_, root, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), nil).BuildRoot(objecttree.InitialContent{
		PrivKey: member.SignKey, AclHeadId: aclHead, SpaceId: sp.Id(),
		ChangeType: commitguard.ManagedDocumentChangeType, ChangePayload: managedintent.RootPayload(binding),
		Seed: []byte("new signed creation-v2 quote component"), Timestamp: time.Now().Unix()})
	require.NoError(t, err)
	storage, attempted, err := commitguard.StoreCurrentRoot(ctx, sp, acl, member.SignKey.GetPublic(), managedRootFixturePayload(root))
	require.NoError(t, err)
	require.True(t, attempted)
	observed := &activationNativeStorage{Storage: storage}
	f := &activationNativeFixture{ctx: ctx, acl: acl, writer: member.SignKey, storage: observed}
	tree, err := commitguard.Builder(nil)(observed, acl)
	require.NoError(t, err)
	tree.SetDeferredUpdater(true)
	t.Cleanup(func() {
		if f.obj != nil {
			require.NoError(t, f.obj.Close())
		} else {
			require.NoError(t, tree.Close())
		}
	})
	ctrl, err := crdt.NewController(ctx, root.Id, db, crdt.HandlerReg{Name: "editor_blocks", Version: 1,
		Handler: activationNativeEditor{}, Schema: schema.Dataset{Dynamic: true}})
	require.NoError(t, err)
	ctrl.SetSpaceId(sp.Id())
	ctrl.SetApplySeqAllocator(crdt.NewApplySeqAllocator(nil))
	t.Cleanup(func() {
		if f.obj == nil {
			require.NoError(t, ctrl.CloseOwnedCollections())
		}
	})
	f.obj, err = New(Config{SpaceId: sp.Id(), SignKey: member.SignKey, Controller: ctrl,
		PlaintextSpecs: map[string]PlaintextSpec{commitguard.ManagedDocumentChangeType: {
			Datasets: map[string]struct{}{"objects": {}, "editor_blocks": {}}}},
		WriteGate: func() error { return f.gateError }},
		func(updatelistener.UpdateListener) (objecttree.ObjectTree, error) { return tree, nil })
	require.NoError(t, err)
	f.journal, err = migrationintent.Open(ctx, db, member.SignKey.GetPublic().Account(), sp.Id())
	require.NoError(t, err)
	created, err := f.obj.LocalWriteCurrentWriter(ctx, crdt.Change{Dataset: "editor_blocks", DataVersion: "editor_blocks-v1",
		Records: []crdt.RecordChange{{Upsert: true, Ops: []crdt.Op{{Type: crdt.OpSet,
			Payload: anyenc.MustParseJson(`{"type":"paragraph","text":"שלום 🌱","nav":{"parentId":"","pos":"m"},"unknownFixtureField":{"retain":true,"nfd":"e\u0301"}}`)}}}}})
	require.NoError(t, err)
	require.Empty(t, created.Rejections)
	require.Len(t, created.RecordIds, 1)
	f.seedRecordID = created.RecordIds[0]
	return f
}

func torahNativeEpoch(t *testing.T, f *activationNativeFixture, label string) string {
	t.Helper()
	request := f.request(t, label+"-seed")
	_ = activationNativePrepared(t, f, request)
	seed, err := f.obj.CommitStructuralActivationRecord(f.ctx, f.journal, request)
	require.NoError(t, err)
	binding := request.Binding
	binding.OperationID = migrationintent.Digest([]byte(label + "-epoch"))
	stored := editorEpochNativeCommit(t, f, StructuralEditorEpochRequest{Binding: binding,
		SeedActivationCID: seed.ChangeID, ExpectedSeedSHA256: seed.SeedSHA256,
		HistoryLimits: DefaultStructuralHistoryLimits(), SeedLimits: crdt.DefaultStructuralSeedLimits(), Limits: structural.DefaultLimits()})
	before := editorEpochNativeRead(t, f, stored.ChangeID)
	read := torahNativeRead(t, f, stored.ChangeID)
	require.Empty(t, read.Effects)
	require.Equal(t, before.ProjectionSHA256, read.Editor.ProjectionSHA256)
	require.Equal(t, before.Blocks, read.Editor.Blocks)
	return stored.ChangeID
}

func torahNativeRead(t *testing.T, f *activationNativeFixture, epoch string) *TorahQuoteAssociationRead {
	t.Helper()
	value, err := f.obj.ReadTorahQuoteInsertions(f.ctx, epoch,
		DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	require.NoError(t, err)
	require.NotNil(t, value)
	require.True(t, value.CompleteOperationClosureVerified)
	require.Equal(t, structural.TorahQuoteDataVersion, value.Editor.Grammar)
	require.True(t, value.Editor.CurrentSignedFrontierVerified)
	require.True(t, value.Editor.WholeGroupSemanticsVerified)
	require.True(t, value.Editor.AtomicallyPublished)
	return value
}

func torahNativeCaptureInput(t *testing.T, f *activationNativeFixture, epoch, label string) space.TorahQuoteInsertionCapture {
	t.Helper()
	return torahNativeCaptureInputFromRead(t, f, epoch, label, torahNativeRead(t, f, epoch).Editor)
}

// The budget fixture already holds an authenticated whole current read. Reuse
// that exact DATA instead of folding the same prefix a second time.
func torahNativeCaptureInputFromRead(t *testing.T, f *activationNativeFixture, epoch, label string,
	view *StructuralEditorProjectionRead) space.TorahQuoteInsertionCapture {
	t.Helper()
	require.NotNil(t, view)
	at := -1
	for i, block := range view.Blocks {
		if block.ID == f.seedRecordID {
			at = i
		}
	}
	require.NotEqual(t, -1, at)
	selected := view.Blocks[at]
	return space.TorahQuoteInsertionCapture{Contract: space.TorahQuoteInsertionContract,
		ObjectID: f.obj.Id(), EpochCID: epoch, OperationID: migrationintent.Digest([]byte(label)),
		ExpectedSeedActivationCID: view.SeedActivationCID, ExpectedSeedSHA256: view.SeedSHA256,
		ExpectedProjectionSHA256: view.ProjectionSHA256, ExpectedNativeParents: append([]string(nil), view.NativeFrontier...),
		Selection: space.TorahQuoteSelection{BlockID: selected.ID, StateWriter: selected.StateWriter,
			ContentSHA256: selected.ContentSHA256, StartUTF16: len(utf16.Encode([]rune(selected.DisplayText)))},
		Placement: space.TorahQuoteAfterLastVisible, QuoteDirection: space.TorahQuoteDirectionNatural,
		QuoteUTF8: []byte("ציטוט 🧭"), QuoteInlineUTF8: []byte("ציטוט 🧭"),
		Source: space.TorahQuoteSourceCapture{Contract: space.TorahQuoteSourceCaptureContract,
			ProviderID: "synthetic-original-provider", Encoding: space.TorahQuoteOtzariaLocator,
			OriginalCarrier:       []byte(`{"original":"opaque/e\u0301/é","future":99}`),
			OriginalAnchorCapture: []byte{0, 0xff, 0x80, 7}}}
}

func torahNativeCapture(t *testing.T, f *activationNativeFixture, input space.TorahQuoteInsertionCapture) structural.TorahQuoteGroup {
	t.Helper()
	group, err := f.obj.CaptureTorahQuoteInsertion(f.ctx, input,
		DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	require.NoError(t, err)
	return group
}

func torahNativeRequest(t *testing.T, f *activationNativeFixture, input structural.TorahQuoteGroup) StructuralEditorGroupRequest {
	t.Helper()
	id := f.journal.Identity()
	request, err := OwnTorahQuoteGroupRequest(migrationintent.StructuralEditorGroupBinding{
		StoreID: id.StoreID, AccountID: id.AccountID, SpaceID: id.SpaceID, ObjectID: f.obj.Id(), OperationID: input.OperationID},
		input, DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	require.NoError(t, err)
	return request
}

func torahNativeCommit(t *testing.T, f *activationNativeFixture, request StructuralEditorGroupRequest) *StructuralEditorGroupReceipt {
	t.Helper()
	before := f.storage.appends
	heads := append([]string(nil), f.obj.Tree().Heads()...)
	prepared, err := f.obj.PrepareStructuralEditorGroup(f.ctx, f.journal, request)
	require.NoError(t, err)
	require.Equal(t, before, f.storage.appends)
	require.Equal(t, heads, f.obj.Tree().Heads())
	require.False(t, prepared.NativeRecordObserved)
	require.Equal(t, structural.TorahQuoteDataVersion, prepared.Grammar)
	stored, err := f.obj.CommitStructuralEditorGroup(f.ctx, f.journal, request)
	require.NoError(t, err)
	require.True(t, stored.NativeRecordObserved)
	require.Equal(t, prepared.ChangeID, stored.ChangeID)
	require.Equal(t, prepared.RawSHA256, stored.RawSHA256)
	require.Equal(t, before+1, f.storage.appends)
	_, _, finalID, proof := stored.TorahQuoteRecordEvidence()
	require.True(t, proof)
	require.Len(t, stored.NativeRecordIDs, 2)
	require.Equal(t, stored.NativeRecordIDs[1], finalID)
	return stored
}

func torahNativeClone(t *testing.T, input structural.TorahQuoteGroup) structural.TorahQuoteGroup {
	t.Helper()
	raw, err := json.Marshal(input)
	require.NoError(t, err)
	var copied structural.TorahQuoteGroup
	require.NoError(t, json.Unmarshal(raw, &copied))
	return copied
}

// Genuine remote-input fixtures sign with the actual ACL-granted writer and
// original native ChangeBuilder/codec. Original AddRawChanges verifies their
// signature and historical ACL and assigns real OrderId/AddSeq. This is not
// a local append capability, forged prepared receipt or P2P transport claim.
func torahNativeSign(t *testing.T, f *activationNativeFixture, input structural.TorahQuoteGroup,
	parents []string, timestamp int64) *treechangeproto.RawTreeChangeWithId {
	t.Helper()
	records, err := structural.EncodeTorahQuoteRecords(structural.Scope{
		SpaceID: f.obj.spaceId, ObjectID: f.obj.Id(), Dataset: "editor_blocks"}, input, structural.DefaultLimits())
	require.NoError(t, err)
	body, err := NewCodec().Encode(&crdt.Change{Dataset: "editor_blocks", DataVersion: structural.TorahQuoteDataVersion, Records: records})
	require.NoError(t, err)
	f.acl.RLock()
	aclHead := f.acl.Head().Id
	f.acl.RUnlock()
	_, raw, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), f.obj.Tree().Header()).Build(objecttree.BuilderContent{
		TreeHeadIds: append([]string(nil), parents...), AclHeadId: aclHead, SnapshotBaseId: f.obj.Id(),
		PrivKey: f.writer, Unencrypted: true, Content: body, Timestamp: timestamp, DataType: structural.TorahQuoteNativeDataType})
	require.NoError(t, err)
	return raw
}

func torahNativeIngest(t *testing.T, f *activationNativeFixture, raw ...*treechangeproto.RawTreeChangeWithId) {
	t.Helper()
	tree := f.obj.Tree()
	tree.Lock()
	defer tree.Unlock()
	heads := append([]string(nil), tree.Heads()...)
	for _, value := range raw {
		heads = append(heads, value.Id)
	}
	_, err := tree.AddRawChanges(f.ctx, objecttree.RawChangesPayload{NewHeads: heads, RawChanges: raw})
	require.NoError(t, err)
	for _, value := range raw {
		stored, readErr := tree.Storage().Get(f.ctx, value.Id)
		require.NoError(t, readErr)
		require.Equal(t, value.RawChange, stored.RawChange)
		require.NotEmpty(t, stored.OrderId)
		require.NotZero(t, stored.AddSeq)
	}
}

func torahNativeSharedRead(t *testing.T, value *TorahQuoteAssociationRead) []byte {
	t.Helper()
	owned := *value
	editor := *value.Editor
	editor.Position.AddSeq, editor.Position.ApplySeq = 0, 0
	owned.Editor = &editor
	raw, err := json.Marshal(owned)
	require.NoError(t, err)
	return raw
}

// Size-only fixture selection delegates the codec charge to the ORIGINAL
// admission function. It neither parses a Group nor grants native authority.
// Only S2's additional decoded buffer is reported separately; its encoded copy
// remains charged in logicalBytes. The later complete native read and actual
// Prepare are the proof, not this arithmetic over owned signed input bytes.
func torahNativeOriginalBudgetCharge(t *testing.T, raw, decrypted []byte) (logicalBytes, decodedBytes int64) {
	t.Helper()
	codecBytes, err := structuralHistoryPayloadCharge(decrypted, DefaultStructuralHistoryLimits().RawChangeBytes)
	require.NoError(t, err)
	logicalBytes = int64(len(raw) + len(decrypted) + codecBytes + 512)
	if len(decrypted) != 0 && decrypted[0] == byte(anyenc.TypeCompressedObjectS2) {
		decodedBytes = int64(codecBytes - len(decrypted))
		require.Positive(t, decodedBytes)
	}
	return
}

func TestTorahQuoteNativeSemanticPrefixAndCapacityRefusals(t *testing.T) {
	t.Run("exact-capture-and-whole-intent-before-reservation", func(t *testing.T) {
		f := newTorahQuoteNativeFixture(t)
		epoch := torahNativeEpoch(t, f, t.Name())
		good := torahNativeCaptureInput(t, f, epoch, "semantic-base")
		before := torahNativeSharedRead(t, torahNativeRead(t, f, epoch))
		appendCount := f.storage.appends
		cases := []struct {
			name   string
			mutate func(*space.TorahQuoteInsertionCapture)
		}{
			{"visible-byte-mismatch", func(v *space.TorahQuoteInsertionCapture) { v.QuoteUTF8 = []byte("different visible quote") }},
			{"inline-format", func(v *space.TorahQuoteInsertionCapture) {
				v.QuoteUTF8 = []byte("bold")
				v.QuoteInlineUTF8 = []byte("**bold**")
			}},
			{"empty-inline-link", func(v *space.TorahQuoteInsertionCapture) {
				v.QuoteUTF8 = []byte("plain")
				v.QuoteInlineUTF8 = []byte("[](https://example.invalid)plain")
			}},
			{"source-marker", func(v *space.TorahQuoteInsertionCapture) {
				v.QuoteUTF8 = []byte("ציטוט")
				v.QuoteInlineUTF8 = []byte("[ציטוט](" + structuralEditorFixtureMarker(f.obj.spaceId, f.obj.Id()) + ")")
			}},
			{"closed-direction", func(v *space.TorahQuoteInsertionCapture) { v.QuoteDirection = "auto" }},
			{"stale-projection", func(v *space.TorahQuoteInsertionCapture) {
				v.ExpectedProjectionSHA256 = migrationintent.Digest([]byte("stale"))
			}},
			{"selection-splits-surrogate", func(v *space.TorahQuoteInsertionCapture) { v.Selection.StartUTF16 = 6; v.Selection.LengthUTF16 = 0 }},
			{"selection-outside-current", func(v *space.TorahQuoteInsertionCapture) { v.Selection.StartUTF16 = 65536 }},
			{"source-over-limit", func(v *space.TorahQuoteInsertionCapture) {
				v.Source.OriginalCarrier = bytes.Repeat([]byte("x"), structural.TorahQuoteSourceBytes)
			}},
			{"inline-over-limit", func(v *space.TorahQuoteInsertionCapture) {
				v.QuoteInlineUTF8 = bytes.Repeat([]byte("x"), structural.TorahQuoteTextBytes+1)
			}},
		}
		for _, test := range cases {
			t.Run(test.name, func(t *testing.T) {
				input := good
				input.OperationID = migrationintent.Digest([]byte(test.name))
				test.mutate(&input)
				_, err := f.obj.CaptureTorahQuoteInsertion(f.ctx, input,
					DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
				require.Error(t, err)
				require.Equal(t, appendCount, f.storage.appends)
				require.Equal(t, before, torahNativeSharedRead(t, torahNativeRead(t, f, epoch)))
			})
		}
		valid := torahNativeCapture(t, f, good)
		for _, name := range []string{"missing-original-whole-cell", "wrong-placement", "wrong-selected-content"} {
			t.Run(name, func(t *testing.T) {
				input := torahNativeClone(t, valid)
				input.OperationID = migrationintent.Digest([]byte(name))
				switch name {
				case "missing-original-whole-cell":
					input.Group.Guards[0].Fields = input.Group.Guards[0].Fields[1:]
				case "wrong-placement":
					input.Baseline.Placement = structural.TorahQuoteBeforeTarget
				case "wrong-selected-content":
					input.Baseline.Selection.ContentSHA256 = migrationintent.Digest([]byte("different content"))
				}
				request := torahNativeRequest(t, f, input)
				value, err := f.obj.PrepareStructuralEditorGroup(f.ctx, f.journal, request)
				require.Error(t, err)
				require.Nil(t, value)
				_, err = f.journal.LoadTorahQuote(f.ctx, request.Binding)
				require.ErrorIs(t, err, migrationintent.ErrNotFound)
				require.Equal(t, appendCount, f.storage.appends)
				require.Equal(t, before, torahNativeSharedRead(t, torahNativeRead(t, f, epoch)))
			})
		}
		cancelled, cancel := context.WithCancel(f.ctx)
		cancel()
		_, err := f.obj.CaptureTorahQuoteInsertion(cancelled, good,
			DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
		require.ErrorIs(t, err, context.Canceled)
		request := torahNativeRequest(t, f, valid)
		_, err = f.obj.PrepareStructuralEditorGroup(cancelled, f.journal, request)
		require.ErrorIs(t, err, context.Canceled)
		_, err = f.journal.LoadTorahQuote(f.ctx, request.Binding)
		require.ErrorIs(t, err, migrationintent.ErrNotFound)
		require.Equal(t, appendCount, f.storage.appends)
	})

	t.Run("encrypted-root-never-admitted-as-managed-quote", func(t *testing.T) {
		f, _, epoch := editorGroupNativeFixture(t, t.Name())
		_, err := f.obj.ReadTorahQuoteInsertions(f.ctx, epoch.ChangeID,
			DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
		require.ErrorIs(t, err, ErrManagedStructuralUnavailable)
	})

	t.Run("genuine-signed-orphan-is-never-epoch-absent", func(t *testing.T) {
		origin := newTorahQuoteNativeFixture(t)
		epoch := torahNativeEpoch(t, origin, "orphan-origin")
		compound := torahNativeCapture(t, origin, torahNativeCaptureInput(t, origin, epoch, "orphan-input"))
		f := newTorahQuoteNativeFixture(t)
		// This is deliberately a signed but unlinked remote control. It is not
		// presented as a valid seed, successful append API or quote acceptance.
		raw := torahNativeSign(t, f, compound, append([]string(nil), f.obj.Tree().Heads()...), time.Now().Unix())
		torahNativeIngest(t, f, raw)
		value, err := f.obj.DiscoverStructuralEditorProjection(f.ctx,
			DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
		require.Error(t, err)
		require.Nil(t, value, "an authenticated orphan carrier cannot become a legacy/absent observation")
	})

	t.Run("losing-variant-still-needs-complete-historical-semantic-proof", func(t *testing.T) {
		f := newTorahQuoteNativeFixture(t)
		epoch := torahNativeEpoch(t, f, t.Name())
		compound := torahNativeCapture(t, f, torahNativeCaptureInput(t, f, epoch, "losing-variant"))
		request := torahNativeRequest(t, f, compound)
		first := torahNativeCommit(t, f, request)
		valid := torahNativeRead(t, f, epoch)
		require.Len(t, valid.Effects, 1)
		bad := torahNativeClone(t, compound)
		bad.Baseline.Selection.StartUTF16 = 65536 // grammar-valid; impossible in the original signed prefix
		entry, err := f.journal.LoadTorahQuote(f.ctx, request.Binding)
		require.NoError(t, err)
		raw := torahNativeSign(t, f, bad, compound.Baseline.NativeParents, entry.Timestamp+1)
		require.NotEqual(t, first.ChangeID, raw.Id)
		torahNativeIngest(t, f, raw)
		result, err := f.obj.ReadTorahQuoteInsertions(f.ctx, epoch,
			DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
		require.Error(t, err)
		require.Nil(t, result, "operation-collision classification cannot hide an invalid losing semantic prefix")
	})

	t.Run("future-node-bound-before-original-journal", func(t *testing.T) {
		f := newTorahQuoteNativeFixture(t)
		epoch := torahNativeEpoch(t, f, t.Name())
		compound := torahNativeCapture(t, f, torahNativeCaptureInput(t, f, epoch, "future-native-count"))
		request := torahNativeRequest(t, f, compound)
		before := torahNativeSharedRead(t, torahNativeRead(t, f, epoch))
		request.HistoryLimits.Nodes = f.obj.Tree().Len()
		_, err := f.obj.CaptureStructuralHistory(f.ctx, f.obj.Id(), request.HistoryLimits)
		require.NoError(t, err, "the complete current native prefix fits the explicitly reduced original limit")
		appends := f.storage.appends
		value, err := f.obj.PrepareStructuralEditorGroup(f.ctx, f.journal, request)
		require.ErrorIs(t, err, ErrStructuralHistoryBound)
		require.Nil(t, value)
		_, err = f.journal.LoadTorahQuote(f.ctx, request.Binding)
		require.ErrorIs(t, err, migrationintent.ErrNotFound)
		require.Equal(t, appends, f.storage.appends)
		require.Equal(t, before, torahNativeSharedRead(t, torahNativeRead(t, f, epoch)))
	})

	t.Run("aggregate-causal-prefix-budget-includes-prospective-candidate", func(t *testing.T) {
		f := newTorahQuoteNativeFixture(t)
		epoch := torahNativeEpoch(t, f, t.Name())
		initialRead := torahNativeRead(t, f, epoch)
		historyLimits, limits := DefaultStructuralHistoryLimits(), structural.DefaultLimits()
		budget := int64(torahQuotePrefixBytes)

		// The original verifier supplies the actual epoch/seed. This one
		// initial component read is used only to select finite input sizes.
		// All initial native ancestors must be covered by the actual seed;
		// there is no fixture traversal or replacement prefix validator.
		tree := f.obj.Tree()
		tree.Lock()
		verified, verifyErr := f.obj.verifyStructuralEditorEpochAtTreeLocked(f.ctx, tree, epoch,
			historyLimits, crdt.DefaultStructuralSeedLimits(), limits)
		tree.Unlock()
		require.NoError(t, verifyErr)
		require.NotNil(t, verified)
		require.Empty(t, verified.nodes)
		initialIDs := make([]string, 0, len(verified.prefix.history.Records))
		for _, record := range verified.prefix.history.Records {
			initialIDs = append(initialIDs, record.Node.ChangeID)
		}
		require.ElementsMatch(t, verified.seed.cells.checkpoint.Ancestors, initialIDs)
		baseCharge := int64(len(verified.seed.cells.checkpoint.Ancestors)*128 + 1)
		for _, row := range verified.seed.cells.nativeRows {
			baseCharge += int64(len(row.CanonicalValue) + len(row.ID) + 512)
		}
		require.Positive(t, baseCharge)
		require.Less(t, baseCharge, budget)

		// Two bounded sibling layers avoid repeatedly preparing, committing
		// and reading a growing linear prefix. All candidates are genuinely
		// signed with the existing native codec/ACL writer and later ingested
		// by the original AddRawChanges; no OrderId, sequence, journal row or
		// local ACK is constructed by this remote-input component setup.
		largeInput := torahNativeCaptureInputFromRead(t, f, epoch, "budget-large-layer", initialRead.Editor)
		// The original MarshalCompressed keeps high-entropy input plain.
		// Repeat a deterministic valid UTF-8 chunk so that same original
		// codec, without a forced compression frame, can select S2. The
		// 15,000-byte chunk is divisible by three, so the compound JSON's
		// base64 encoding of OriginalCarrier preserves the repetition.
		entropy := make([]byte, 11250)
		for offset := 0; offset < len(entropy); offset += sha256.Size {
			block := sha256.Sum256([]byte(fmt.Sprintf("owned-native-two-layer-prefix/%d", offset)))
			copy(entropy[offset:], block[:])
		}
		carrierChunk := []byte(base64.StdEncoding.EncodeToString(entropy))
		require.Len(t, carrierChunk, 15000)
		largeInput.Source.OriginalCarrier = bytes.Repeat(carrierChunk, 4)
		require.Len(t, largeInput.Source.OriginalCarrier, 60000)
		_, sourceErr := structural.OwnTorahQuoteSourceCapture(largeInput.Source)
		require.NoError(t, sourceErr, "the unchanged large carrier must satisfy the original UTF-8 DATA grammar")
		large := torahNativeCapture(t, f, largeInput)
		chargeSigned := func(raw *treechangeproto.RawTreeChangeWithId) (int64, int64) {
			native, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), tree.Header()).Unmarshall(raw, true)
			require.NoError(t, err)
			require.Equal(t, raw.Id, native.Id)
			require.Empty(t, native.ReadKeyId, "this is the original managed plaintext class")
			return torahNativeOriginalBudgetCharge(t, raw.RawChange, native.Data)
		}
		var largeRaws []*treechangeproto.RawTreeChangeWithId
		largeIDs := []string{}
		largeCharge, largeDecoded := int64(0), int64(0)
		smallCount := 0
		timestamp := time.Now().Unix()
		for n := 1; n <= historyLimits.Parents; n++ {
			raw := torahNativeSign(t, f, large, large.Baseline.NativeParents, timestamp+int64(n))
			charge, decoded := chargeSigned(raw)
			require.Positive(t, decoded, "the actual signed repeated-carrier payload must use the original S2 path")
			largeRaws = append(largeRaws, raw)
			largeIDs = append(largeIDs, raw.Id)
			largeCharge += charge
			largeDecoded += decoded
			// Every large sibling sees only the covered original seed. Every
			// small sibling will see that seed plus ALL large siblings,
			// including the original fold's losing duplicate variants.
			firstCost := int64(n) * baseCharge
			if firstCost >= budget {
				break
			}
			m := int((budget - firstCost) / (baseCharge + largeCharge))
			if m >= 1 && m <= historyLimits.Parents && n+m <= 64 {
				smallCount = m
				break
			}
		}
		require.Positive(t, smallCount, "finite original signed sizes must select a bounded two-layer window")
		require.LessOrEqual(t, len(largeRaws), 32)
		require.LessOrEqual(t, smallCount, 32)
		require.LessOrEqual(t, len(largeRaws)+smallCount, 64)
		require.Positive(t, largeDecoded, "the actual original S2 decoded-buffer charge must be exercised")
		torahNativeIngest(t, f, largeRaws...)
		require.NoError(t, f.obj.ColdRestore(f.ctx))
		firstRead := torahNativeRead(t, f, epoch)
		require.Len(t, firstRead.Effects, len(largeRaws))
		require.ElementsMatch(t, largeIDs, firstRead.Editor.NativeFrontier)
		require.Len(t, firstRead.Editor.Blocks, len(initialRead.Editor.Blocks)+1)

		smallInput := torahNativeCaptureInputFromRead(t, f, epoch, "budget-small-layer", firstRead.Editor)
		small := torahNativeCapture(t, f, smallInput)
		require.ElementsMatch(t, largeIDs, small.Baseline.NativeParents)
		var smallRaws []*treechangeproto.RawTreeChangeWithId
		smallIDs := []string{}
		smallCharge, smallDecoded := int64(0), int64(0)
		for i := 0; i < smallCount; i++ {
			raw := torahNativeSign(t, f, small, small.Baseline.NativeParents, timestamp+64+int64(i))
			charge, decoded := chargeSigned(raw)
			smallRaws = append(smallRaws, raw)
			smallIDs = append(smallIDs, raw.Id)
			smallCharge += charge
			smallDecoded += decoded
		}
		currentCost := int64(len(largeRaws))*baseCharge + int64(smallCount)*(baseCharge+largeCharge)
		futureCost := currentCost + baseCharge + largeCharge + smallCharge
		futureDecoded := int64(smallCount)*largeDecoded + largeDecoded + smallDecoded
		require.LessOrEqual(t, currentCost, budget)
		require.Greater(t, futureCost, budget)
		require.Less(t, futureCost-futureDecoded, budget,
			"removing only actual S2 decoded-buffer charges would miss this prospective limit")
		torahNativeIngest(t, f, smallRaws...)
		require.NoError(t, f.obj.ColdRestore(f.ctx))
		before := torahNativeRead(t, f, epoch)
		require.Len(t, before.Effects, len(largeRaws)+smallCount)
		require.ElementsMatch(t, smallIDs, before.Editor.NativeFrontier)
		require.Len(t, before.Editor.Blocks, len(initialRead.Editor.Blocks)+2)
		applied, duplicates := map[string]int{}, map[string]int{}
		for _, effect := range before.Effects {
			require.Contains(t, []string{large.OperationID, small.OperationID}, effect.OperationID)
			if effect.CurrentOutcome.Status == structural.Applied {
				applied[effect.OperationID]++
				require.Equal(t, structural.TorahQuoteTargetActive, effect.CurrentTargetState)
			} else {
				duplicates[effect.OperationID]++
				require.Equal(t, structural.Conflict, effect.CurrentOutcome.Status)
				require.Equal(t, structural.TorahQuoteDuplicate, effect.CurrentOutcome.Code)
				require.Equal(t, structural.TorahQuoteTargetUnborn, effect.CurrentTargetState)
				for _, block := range before.Editor.Blocks {
					require.NotEqual(t, effect.FinalBlockID, block.ID)
				}
			}
		}
		require.Equal(t, 1, applied[large.OperationID])
		require.Equal(t, 1, applied[small.OperationID])
		require.Equal(t, len(largeRaws)-1, duplicates[large.OperationID])
		require.Equal(t, smallCount-1, duplicates[small.OperationID])

		// Join the selection arithmetic to the actual stored signed bytes.
		// Capture itself retains all original signature/ACL/codec/history
		// checks and the unchanged complete 8 MiB accounting limit.
		history, historyErr := f.obj.CaptureStructuralHistory(f.ctx, epoch, historyLimits)
		require.NoError(t, historyErr)
		rawBytes, actualLarge, actualSmall := 0, int64(0), int64(0)
		actualLargeDecoded, actualSmallDecoded := int64(0), int64(0)
		layer := map[string]int{}
		for _, id := range largeIDs {
			layer[id] = 1
		}
		for _, id := range smallIDs {
			layer[id] = 2
		}
		for _, record := range history.Records {
			rawBytes += len(record.Raw)
			require.LessOrEqual(t, len(record.Node.Parents), 32)
			if layer[record.Node.ChangeID] == 0 {
				continue
			}
			charge, decoded := torahNativeOriginalBudgetCharge(t, record.Raw, record.Decrypted)
			if layer[record.Node.ChangeID] == 1 {
				actualLarge += charge
				actualLargeDecoded += decoded
			} else {
				actualSmall += charge
				actualSmallDecoded += decoded
			}
		}
		require.Equal(t, largeCharge, actualLarge)
		require.Equal(t, smallCharge, actualSmall)
		require.Equal(t, largeDecoded, actualLargeDecoded)
		require.Equal(t, smallDecoded, actualSmallDecoded)
		require.Less(t, rawBytes, historyLimits.TotalBytes)
		require.Less(t, len(history.Records), limits.Events)

		// The sole prospective local Prepare must reach the unchanged
		// aggregate prefix fence before the original journal reservation or
		// any append. Current full native history/read stays usable.
		finalInput := torahNativeCaptureInputFromRead(t, f, epoch, "budget-prospective-refusal", before.Editor)
		request := torahNativeRequest(t, f, torahNativeCapture(t, f, finalInput))
		appends := f.storage.appends
		heads := append([]string(nil), tree.Heads()...)
		value, err := f.obj.PrepareStructuralEditorGroup(f.ctx, f.journal, request)
		require.ErrorIs(t, err, structural.ErrLimit)
		require.Nil(t, value)
		_, loadErr := f.journal.LoadTorahQuote(f.ctx, request.Binding)
		require.ErrorIs(t, loadErr, migrationintent.ErrNotFound)
		require.Equal(t, appends, f.storage.appends)
		require.Equal(t, heads, tree.Heads())
		require.Equal(t, torahNativeSharedRead(t, before), torahNativeSharedRead(t, torahNativeRead(t, f, epoch)))
		require.NoError(t, f.ctx.Err(), "the original four-minute fixture context is unchanged")
		t.Logf("original signed duplicate DAG: large=%d small=%d currentLogicalBytes=%d prospectiveLogicalBytes=%d prospectiveDecodedBytes=%d storedRawBytes=%d records=%d",
			len(largeRaws), smallCount, currentCost, futureCost, futureDecoded, rawBytes, len(history.Records))
	})
}

func TestTorahQuoteNativeOperationClosureHasOneBirth(t *testing.T) {
	for _, changed := range []bool{false, true} {
		t.Run(fmt.Sprintf("changed-intent-%t", changed), func(t *testing.T) {
			f := newTorahQuoteNativeFixture(t)
			epoch := torahNativeEpoch(t, f, t.Name())
			initial := torahNativeRead(t, f, epoch)
			compound := torahNativeCapture(t, f, torahNativeCaptureInput(t, f, epoch, "original-operation"))
			request := torahNativeRequest(t, f, compound)
			first := torahNativeCommit(t, f, request)
			entry, err := f.journal.LoadTorahQuote(f.ctx, request.Binding)
			require.NoError(t, err)
			secondInput := torahNativeClone(t, compound)
			if changed {
				secondInput.Source.OriginalCarrier = []byte(`{"differentOriginalCapturedBytes":true}`)
			}
			second := torahNativeSign(t, f, secondInput, compound.Baseline.NativeParents, entry.Timestamp+1)
			require.NotEqual(t, first.ChangeID, second.Id)
			torahNativeIngest(t, f, second)
			require.NoError(t, f.obj.ColdRestore(f.ctx))
			read := torahNativeRead(t, f, epoch)
			require.Len(t, read.Effects, 2, "the complete read retains both authenticated candidates, including a losing birth")
			require.ElementsMatch(t, []string{first.ChangeID, second.Id}, read.Editor.NativeFrontier)
			applied, refused := 0, 0
			for _, effect := range read.Effects {
				require.Equal(t, compound.OperationID, effect.OperationID)
				require.Equal(t, f.writer.GetPublic().Account(), effect.Creator)
				require.Equal(t, migrationintent.Digest(effect.SourceCaptureBytes), effect.SourceSHA256)
				if effect.CurrentOutcome.Status == structural.Applied {
					applied++
					require.Equal(t, structural.TorahQuoteTargetActive, effect.CurrentTargetState)
				} else {
					refused++
					require.Equal(t, structural.Conflict, effect.CurrentOutcome.Status)
					require.Equal(t, structural.TorahQuoteTargetUnborn, effect.CurrentTargetState)
					if changed {
						require.Equal(t, structural.TorahQuoteOperationCollision, effect.CurrentOutcome.Code)
					} else {
						require.Equal(t, structural.TorahQuoteDuplicate, effect.CurrentOutcome.Code)
					}
					for _, block := range read.Editor.Blocks {
						require.NotEqual(t, effect.FinalBlockID, block.ID)
					}
				}
			}
			if changed {
				require.Zero(t, applied)
				require.Equal(t, 2, refused)
				require.Len(t, read.Editor.Blocks, 1)
				require.NotEqual(t, read.Effects[0].InputSHA256, read.Effects[1].InputSHA256)
			} else {
				require.Equal(t, 1, applied)
				require.Equal(t, 1, refused)
				require.Len(t, read.Editor.Blocks, 2)
				require.Equal(t, read.Effects[0].InputSHA256, read.Effects[1].InputSHA256)
				require.Equal(t, read.Effects[0].SourceCaptureBytes, read.Effects[1].SourceCaptureBytes)
			}
			for _, block := range read.Editor.Blocks {
				if block.ID == f.seedRecordID {
					require.Equal(t, initial.Editor.Blocks[0].CanonicalContent, block.CanonicalContent)
				}
			}
			shared := torahNativeSharedRead(t, read)
			appends := f.storage.appends
			status, err := f.obj.StructuralEditorGroupStatus(f.ctx, f.journal, request)
			require.NoError(t, err)
			require.True(t, status.NativeRecordObserved, "historical local storage proof is separate from CURRENT whole-group conflict")
			require.Equal(t, first.ChangeID, status.ChangeID)
			require.Equal(t, first.RawSHA256, status.RawSHA256)
			retry, err := f.obj.CommitStructuralEditorGroup(f.ctx, f.journal, request)
			require.NoError(t, err)
			require.Equal(t, first.ChangeID, retry.ChangeID)
			require.Equal(t, appends, f.storage.appends)
			require.Equal(t, shared, torahNativeSharedRead(t, torahNativeRead(t, f, epoch)))
			require.NoError(t, f.obj.ColdRestore(f.ctx))
			require.Equal(t, shared, torahNativeSharedRead(t, torahNativeRead(t, f, epoch)))
			_, err = f.obj.ReadStructuralEditorProjection(f.ctx, epoch,
				DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
			require.Error(t, err)
			require.False(t, errors.Is(err, context.Canceled))
		})
	}
}
