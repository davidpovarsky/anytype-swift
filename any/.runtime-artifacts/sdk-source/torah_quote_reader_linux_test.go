//go:build linux

package anysyncsdk

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
	"unicode/utf16"

	"github.com/anyproto/any-sync-sdk/auth"
	"github.com/anyproto/any-sync-sdk/config"
	"github.com/anyproto/any-sync-sdk/handler"
	"github.com/anyproto/any-sync-sdk/index"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any-sync/commonspace/object/accountdata"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
)

// This declared SDK fixture handler supplies the ORIGINAL detached replay
// interface. It is not an ANY editor-handler or renderer qualification. The
// separate migrationnative Store method uses the actual ANY catalog.
type torahReaderFixtureEditor struct{ handler.DefaultHandler }

func (torahReaderFixtureEditor) NewStructuralLegacyReplayHandler() handler.Handler {
	return torahReaderFixtureEditor{}
}

func torahReaderDigest(raw []byte) string {
	sum := sha256.Sum256(raw)
	return hex.EncodeToString(sum[:])
}

func torahReaderSharedRead(t *testing.T, value *space.TorahQuoteAssociationRead) []byte {
	t.Helper()
	require.NotNil(t, value)
	require.NotNil(t, value.Editor)
	copyValue := *value
	copyEditor := *value.Editor
	copyEditor.LocalAddSeq, copyEditor.LocalApplySeq = 0, 0
	copyValue.Editor = &copyEditor
	body, err := json.Marshal(copyValue)
	require.NoError(t, err)
	return body
}

type torahPublicVectorFile struct {
	Role   string `json:"role"`
	Path   string `json:"path"`
	Bytes  int    `json:"bytes"`
	SHA256 string `json:"sha256"`
}

// Optional only for ordinary local invocation. The reviewed qualifier supplies
// BOTH paths and binds this public DATA packet to its immutable source/input
// receipt. It never exports native envelopes, a DB, provider keys or config.
// A successful test body emits the manifest; only the external actual result
// can qualify it. Partial public files remain in place on any failure.
func torahPublicVectorWriter(t *testing.T, networkID string) func(string, any) {
	t.Helper()
	root := os.Getenv("PINKHA_TORAH_QUOTE_PUBLIC_VECTOR_ROOT")
	inputPath := os.Getenv("PINKHA_TORAH_QUOTE_PUBLIC_VECTOR_INPUT")
	if root == "" && inputPath == "" {
		return func(string, any) {}
	}
	const parent = "/mnt/development/projects/evidence/pro02-torah-atomic-native-20261202"
	require.NotEmpty(t, root)
	require.NotEmpty(t, inputPath)
	require.True(t, filepath.IsAbs(root))
	require.Equal(t, filepath.Clean(root), root)
	relative, err := filepath.Rel(parent, root)
	require.NoError(t, err)
	require.False(t, relative == "." || relative == ".." || strings.HasPrefix(relative, ".."+string(filepath.Separator)))
	physical, err := filepath.EvalSymlinks(filepath.Dir(root))
	require.NoError(t, err)
	require.Equal(t, filepath.Dir(root), physical)
	require.Equal(t, filepath.Join(filepath.Dir(root), "public-vector-input.json"), inputPath)
	info, err := os.Lstat(inputPath)
	require.NoError(t, err)
	require.True(t, info.Mode().IsRegular())
	require.LessOrEqual(t, info.Size(), int64(4096))
	encoded, err := os.ReadFile(inputPath)
	require.NoError(t, err)
	var input struct {
		Contract        string   `json:"contract"`
		SourceCommit    string   `json:"sourceCommit"`
		GateInputSHA256 string   `json:"gateInputSHA256"`
		Selection       []string `json:"selection"`
	}
	decoder := json.NewDecoder(bytes.NewReader(encoded))
	decoder.DisallowUnknownFields()
	require.NoError(t, decoder.Decode(&input))
	var trailing any
	require.ErrorIs(t, decoder.Decode(&trailing), io.EOF)
	require.Equal(t, "pinkha-torah-swift-native-vector-input-v1", input.Contract)
	for _, item := range []struct {
		value string
		bytes int
	}{{input.SourceCommit, 20}, {input.GateInputSHA256, 32}} {
		raw, decodeErr := hex.DecodeString(item.value)
		require.NoError(t, decodeErr)
		require.Len(t, raw, item.bytes)
		require.Equal(t, hex.EncodeToString(raw), item.value)
	}
	require.Equal(t, []string{"TestTorahQuoteNativeSourceReaderDowngradeAndRevocation"}, input.Selection)
	require.NotEmpty(t, networkID)
	require.NoError(t, os.Mkdir(root, 0700), "the actual qualifier must supply a fresh owned export directory")
	var files []torahPublicVectorFile
	write := func(name string, body []byte) {
		require.LessOrEqual(t, len(body), 12<<20)
		file, writeErr := os.OpenFile(filepath.Join(root, name), os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
		require.NoError(t, writeErr)
		n, writeErr := file.Write(body)
		syncErr := file.Sync()
		closeErr := file.Close()
		require.NoError(t, writeErr)
		require.Equal(t, len(body), n)
		require.NoError(t, syncErr)
		require.NoError(t, closeErr)
	}
	t.Cleanup(func() {
		if t.Failed() {
			return
		}
		require.Len(t, files, 7)
		manifest := struct {
			Contract        string                  `json:"contract"`
			SourceCommit    string                  `json:"sourceCommit"`
			GateInputSHA256 string                  `json:"gateInputSHA256"`
			Selection       []string                `json:"selection"`
			NetworkID       string                  `json:"networkID"`
			Files           []torahPublicVectorFile `json:"files"`
		}{"pinkha-torah-swift-native-vectors-v1", input.SourceCommit, input.GateInputSHA256, input.Selection, networkID, files}
		body, marshalErr := json.Marshal(manifest)
		require.NoError(t, marshalErr)
		write("manifest.json", body)
	})
	return func(role string, value any) {
		var allowed bool
		switch role {
		case "beforeRead":
			_, allowed = value.(*space.StructuralEditorRead)
		case "captureRequest":
			_, allowed = value.(space.TorahQuoteInsertionCapture)
		case "capture":
			_, allowed = value.(*space.TorahQuoteInsertionPreparationSource)
		case "prepared", "stored":
			_, allowed = value.(*space.TorahQuoteInsertionObservation)
		case "read", "collisionRead":
			_, allowed = value.(*space.TorahQuoteAssociationRead)
		}
		require.True(t, allowed, "only the seven explicitly approved original public DTO roles may be exported")
		for _, prior := range files {
			require.NotEqual(t, role, prior.Role)
		}
		body, marshalErr := json.Marshal(value)
		require.NoError(t, marshalErr)
		name := role + ".json"
		write(name, body)
		files = append(files, torahPublicVectorFile{role, name, len(body), torahReaderDigest(body)})
	}
}

func TestTorahQuoteNativeSourceReaderDowngradeAndRevocation(t *testing.T) {
	ctx, cancel := context.WithTimeout(context.Background(), 4*time.Minute)
	defer cancel()
	account, _, err := crypto.GenerateRandomEd25519KeyPair()
	require.NoError(t, err)
	device, _, err := crypto.GenerateRandomEd25519KeyPair()
	require.NoError(t, err)
	accountRaw, err := account.Raw()
	require.NoError(t, err)
	deviceRaw, err := device.Raw()
	require.NoError(t, err)
	provider, err := auth.NewKeyProvider(auth.KeyConfig{AccountKey: accountRaw, DeviceKey: deviceRaw})
	require.NoError(t, err)
	clear(accountRaw)
	clear(deviceRaw)
	networkKey, _, err := crypto.GenerateRandomEd25519KeyPair()
	require.NoError(t, err)
	otherOwner, err := accountdata.NewRandom()
	require.NoError(t, err)
	configuration := fmt.Sprintf("id: torah-source-reader-fixture\nnetworkId: %s\nfileNetworkId: %s\nnodes:\n- peerId: %s\n  addresses: [127.0.0.1:1]\n  types: [coordinator, tree, consensus]\ncreationTime: '2026-12-02T00:00:00Z'\n",
		networkKey.GetPublic().Network(), networkKey.GetPublic().Network(), otherOwner.PeerId)
	disabled := false
	cfg := config.Config{
		Storage: config.Storage{DataDir: filepath.Join(t.TempDir(), "sdk"), Topology: config.StorageShared},
		Network: config.Network{NodeConfYAML: []byte(configuration)}, Headless: true,
		P2P: config.P2P{Enabled: &disabled, LocalDiscovery: &disabled, Global: config.GlobalP2P{Enabled: &disabled}},
		// This is the original public static-part/module declaration. The
		// source writer must prove actual canonical editor ownership; a plain
		// same-named dataset cannot substitute for that schema precondition.
		Types: []handler.Type{{Id: "page", Parts: []handler.Part{{Key: "body",
			Datasets: []handler.PartDataset{{Module: "editor"}}}}}},
		Modules: []handler.Module{{Name: "editor", Canonical: "editor_blocks",
			DataVersion: "editor_blocks-v1", HandlerVersion: 1,
			New: func(handler.ModuleInstance) handler.Dataset {
				return handler.Dataset{Handler: torahReaderFixtureEditor{}, Schema: handler.Schema{Dynamic: true}}
			}}},
	}
	// Reuse ONLY the existing authentic signed-ACL helpers. Its encrypted CAR
	// constructor, controlled fetcher, environment fixture and old tests do not
	// run. The original network acceptor and full author validators both run.
	f := &freshFilesFixture{ctx: ctx, networkKey: networkKey, localID: account.GetPublic().Account()}
	open := func() {
		var openErr error
		f.sdk, openErr = Open(ctx, cfg, provider)
		require.NoError(t, openErr)
		require.False(t, f.sdk.app.P2PEnabled())
		require.False(t, f.sdk.app.GlobalP2PEnabled())
		require.Equal(t, f.localID, f.sdk.app.AccountKeys().SignKey.GetPublic().Account())
	}
	closeSDK := func() {
		require.NotNil(t, f.sdk)
		require.NoError(t, f.sdk.Close())
		f.sdk = nil
	}
	t.Cleanup(func() {
		if f.sdk != nil {
			require.NoError(t, f.sdk.Close())
		}
	})
	open()
	writeVector := torahPublicVectorWriter(t, f.sdk.app.NetworkId())
	f.space, err = f.sdk.Spaces().Create(ctx, space.CreateRequest{Name: "new source reader quote fixture"})
	require.NoError(t, err)
	spaceID := f.space.Id()
	f.sdk.app.MarkSpaceLocalOnly(spaceID)
	require.NoError(t, f.sdk.app.EvictSpace(ctx, spaceID))
	loadACL := func() {
		handle, loadErr := f.sdk.app.GetSpace(ctx, spaceID)
		require.NoError(t, loadErr)
		f.localACL = handle.Inner().Acl()
		require.NotNil(t, f.localACL)
	}
	loadACL()
	input := space.ManagedSourceInput{Source: space.ManagedSourceKey{
		ProviderID: "synthetic.original.source", WorkspaceID: "מרחב/é/e\u0301",
		SourceNamespace: "reader-fixture", SourceID: uuid.NewString()},
		OperationID: "original-source-operation/" + uuid.NewString(),
		PayloadHash: torahReaderDigest([]byte("original payload")), SourceHash: torahReaderDigest([]byte("original source")),
		Title: "מקור", Paragraph: "שָׁלוֹם 🧭 e\u0301"}
	created, err := space.CommitManagedSource(ctx, f.space, input)
	require.NoError(t, err)
	require.Equal(t, "signedLocalCommit", created.Acknowledgement)
	require.Equal(t, "ready", created.CurrentState)
	require.NotNil(t, created.CurrentReference)
	require.Equal(t, f.localID, created.Identity.Scope.AccountID)
	require.Equal(t, networkKey.GetPublic().Network(), created.Identity.Scope.NetworkID)
	require.Equal(t, input.Source, created.Identity.Scope.Key)
	objectID := created.Reference.ObjectID
	blockID := created.Reference.ProjectionID
	require.NotEmpty(t, objectID)
	require.NotEmpty(t, blockID)

	// Read the original public editor snapshot sequence, including tombstones,
	// exactly as the original ANY ListWithSeq helper does. IfVersion retains
	// this actual source revision; the native conditional guard uses sequence.
	rows, err := f.space.Query(objectID, "editor_blocks").Projection(space.ProjectionOpts{IncludeDeleted: true}).All(ctx)
	require.NoError(t, err)
	require.Len(t, rows, 1)
	var sequence uint64
	for _, row := range rows {
		sequence = max(sequence, uint64(row.GetInt(index.ApplySeqField)))
	}
	assetBytes := []byte{0, 0xff, 0x80, 1, 0x0a, 7}
	assetInput := space.ManagedAssetUpload{MutationID: uuid.NewString(), Name: "מקור.bin", Mime: "application/octet-stream",
		Size: int64(len(assetBytes)), SHA256: torahReaderDigest(assetBytes), IfVersion: created.Reference.Revision, Consent: true}
	assets, ok := f.space.(space.ManagedDocumentAssets)
	require.True(t, ok)
	asset, err := assets.AttachManagedAsset(ctx, objectID, assetInput, assetBytes, &sequence)
	require.NoError(t, err)
	activation, ok := f.space.Objects().(space.StructuralActivationRecordService)
	require.True(t, ok)
	seedCapture, err := activation.CaptureStructuralActivation(ctx, space.StructuralActivationCapture{
		Contract: space.StructuralActivationRecordServiceContract, ObjectID: objectID,
		OperationID: torahReaderDigest([]byte("reader-seed"))})
	require.NoError(t, err)
	seedInput := space.StructuralActivationInput{Contract: space.StructuralActivationRecordServiceContract,
		Binding: seedCapture.Binding, ExpectedSeedSHA256: seedCapture.SeedSHA256}
	seedPrepared, err := activation.PrepareStructuralActivation(ctx, seedInput)
	require.NoError(t, err)
	seed, err := activation.CommitStructuralActivation(ctx, seedInput)
	require.NoError(t, err)
	require.Equal(t, seedPrepared.ChangeID, seed.ChangeID)
	structuralAPI, ok := f.space.Objects().(space.StructuralEditorService)
	require.True(t, ok)
	epochBinding := seedCapture.Binding
	epochBinding.OperationID = torahReaderDigest([]byte("reader-epoch"))
	epochInput := space.StructuralEditorEpochInput{Contract: space.StructuralEditorServiceContract,
		Binding: epochBinding, SeedActivationCID: seed.ChangeID, ExpectedSeedSHA256: seed.SeedSHA256}
	_, err = structuralAPI.PrepareStructuralEditorEpoch(ctx, epochInput)
	require.NoError(t, err)
	epoch, err := structuralAPI.CommitStructuralEditorEpoch(ctx, epochInput)
	require.NoError(t, err)
	beforeRead, err := structuralAPI.ReadStructuralEditor(ctx, space.StructuralEditorReadRequest{
		Contract: space.StructuralEditorServiceContract, ObjectID: objectID, EpochCID: epoch.ChangeID})
	require.NoError(t, err)
	quoteAPI := func() space.TorahQuoteInsertionService {
		api, present := f.space.Objects().(space.TorahQuoteInsertionService)
		require.True(t, present)
		return api
	}
	readRequest := space.TorahQuoteInsertionReadRequest{Contract: space.TorahQuoteInsertionContract, ObjectID: objectID}
	capture := func(label string, snapshot *space.StructuralEditorRead) (space.TorahQuoteInsertionInput, space.TorahQuoteInsertionCapture, *space.TorahQuoteInsertionPreparationSource) {
		if snapshot == nil {
			view, readErr := quoteAPI().ReadTorahQuoteInsertions(ctx, readRequest)
			require.NoError(t, readErr)
			snapshot = view.Editor
		}
		var selected *space.StructuralEditorBlock
		for i := range snapshot.Blocks {
			if snapshot.Blocks[i].ID == blockID {
				selected = &snapshot.Blocks[i]
			}
		}
		require.NotNil(t, selected)
		request := space.TorahQuoteInsertionCapture{
			Contract: space.TorahQuoteInsertionContract, ObjectID: objectID, EpochCID: epoch.ChangeID,
			OperationID: torahReaderDigest([]byte(label)), ExpectedSeedActivationCID: snapshot.SeedActivationCID,
			ExpectedSeedSHA256: snapshot.SeedSHA256, ExpectedProjectionSHA256: snapshot.ProjectionSHA256,
			ExpectedNativeParents: append([]string(nil), snapshot.NativeFrontier...),
			Selection: space.TorahQuoteSelection{BlockID: blockID, StateWriter: selected.StateWriter,
				ContentSHA256: selected.ContentSHA256, StartUTF16: len(utf16.Encode([]rune(selected.DisplayText)))},
			Placement: space.TorahQuoteAfterLastVisible, QuoteUTF8: []byte("ציטוט 🧭"), QuoteInlineUTF8: []byte("ציטוט 🧭"),
			QuoteDirection: space.TorahQuoteDirectionRightToLeft,
			Source: space.TorahQuoteSourceCapture{Contract: space.TorahQuoteSourceCaptureContract,
				ProviderID: "synthetic-original-provider", Encoding: space.TorahQuoteOtzariaActionRef,
				OriginalCarrier:       []byte(`{"opaque":true,"futureVersion":99,"original":"é/e\u0301"}`),
				OriginalAnchorCapture: []byte{0, 0xff, 7}}}
		proposal, captureErr := quoteAPI().CaptureTorahQuoteInsertion(ctx, request)
		require.NoError(t, captureErr)
		return space.TorahQuoteInsertionInput{Contract: space.TorahQuoteInsertionContract, Binding: proposal.Binding, Compound: proposal.Compound}, request, proposal
	}
	// The first capture uses the exact exported ORIGINAL public v2 read.
	// Later captures use the new complete grammar after signed quote input.
	operation, captureRequest, captureResult := capture("reader-committed-quote", beforeRead)
	require.Equal(t, beforeRead.ProjectionSHA256, captureResult.Compound.Baseline.ProjectionSHA256)
	require.Equal(t, beforeRead.NativeFrontier, captureResult.Compound.Baseline.NativeParents)
	prepared, err := quoteAPI().PrepareTorahQuoteInsertion(ctx, operation)
	require.NoError(t, err)
	committed, err := quoteAPI().CommitTorahQuoteInsertion(ctx, operation)
	require.NoError(t, err)
	require.NotNil(t, committed)
	require.NotNil(t, committed.Receipt)
	require.NotNil(t, committed.Receipt.Record)
	require.True(t, committed.Receipt.Record.NativeRecordObserved)
	require.Equal(t, "ready", committed.CurrentState)
	require.Equal(t, prepared.Receipt.Record.ChangeID, committed.Receipt.Record.ChangeID)
	require.Equal(t, prepared.Receipt.Record.RawSHA256, committed.Receipt.Record.RawSHA256)
	require.Len(t, committed.Receipt.Record.NativeRecordIDs, 2)
	require.Equal(t, committed.Receipt.Record.NativeRecordIDs[1], committed.Receipt.FinalBlockID)
	singleRead, err := quoteAPI().ReadTorahQuoteInsertions(ctx, readRequest)
	require.NoError(t, err)
	require.True(t, singleRead.CompleteOperationClosureVerified)
	require.Len(t, singleRead.Effects, 1)
	require.Equal(t, operation.Binding.OperationID, singleRead.Effects[0].OperationID)
	require.Equal(t, committed.Receipt.Record.ChangeID, singleRead.Effects[0].ChangeID)
	require.Equal(t, committed.Receipt.InputSHA256, singleRead.Effects[0].InputSHA256)
	require.Equal(t, committed.Receipt.SourceSHA256, singleRead.Effects[0].SourceSHA256)
	require.Equal(t, operation.Compound.Source, singleRead.Effects[0].Source)
	require.Equal(t, structural.Applied, singleRead.Effects[0].CurrentOutcome.Status)
	require.Equal(t, space.TorahQuoteTargetActive, singleRead.Effects[0].CurrentTargetState)
	writeVector("beforeRead", beforeRead)
	writeVector("captureRequest", captureRequest)
	writeVector("capture", captureResult)
	writeVector("prepared", prepared)
	writeVector("stored", committed)
	writeVector("read", singleRead)

	// The SAME real SDK object now receives original signed remote-input
	// candidates. This exercises its actual public mapper and produces the
	// complete multi-variant wire vector; it is not a P2P transport claim or a
	// composition of unrelated Object effects with another public Editor.
	tree, err := f.sdk.spaces.GetTree(ctx, spaceID, objectID)
	require.NoError(t, err)
	func() {
		tree.Lock()
		defer tree.Unlock()
		storedRaw, readErr := tree.Storage().Get(ctx, committed.Receipt.Record.ChangeID)
		require.NoError(t, readErr)
		builder := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), tree.Header())
		original, decodeErr := builder.Unmarshall(storedRaw.RawTreeChangeWithId(), true)
		require.NoError(t, decodeErr)
		f.localACL.RLock()
		aclHead := f.localACL.Head().Id
		f.localACL.RUnlock()
		for i := 0; i < 2; i++ {
			variant := operation.Compound
			if i == 1 {
				variant.Source.OriginalCarrier = []byte(`{"otherOriginalCapturedBytes":true,"version":98}`)
			}
			records, encodeErr := structural.EncodeTorahQuoteRecords(structural.Scope{
				SpaceID: spaceID, ObjectID: objectID, Dataset: "editor_blocks"}, variant, structural.DefaultLimits())
			require.NoError(t, encodeErr)
			body, encodeErr := object.NewCodec().Encode(&crdt.Change{Dataset: "editor_blocks",
				DataVersion: structural.TorahQuoteDataVersion, Records: records})
			require.NoError(t, encodeErr)
			_, raw, signErr := builder.Build(objecttree.BuilderContent{TreeHeadIds: append([]string(nil), operation.Compound.Baseline.NativeParents...),
				AclHeadId: aclHead, SnapshotBaseId: objectID, PrivKey: f.sdk.app.AccountKeys().SignKey,
				Unencrypted: true, Content: body, Timestamp: original.Timestamp + int64(i) + 1, DataType: structural.TorahQuoteNativeDataType})
			require.NoError(t, signErr)
			heads := append(append([]string(nil), tree.Heads()...), raw.Id)
			_, addErr := tree.AddRawChanges(ctx, objecttree.RawChangesPayload{NewHeads: heads,
				RawChanges: []*treechangeproto.RawTreeChangeWithId{raw}})
			require.NoError(t, addErr)
			nativeRecord, readErr := tree.Storage().Get(ctx, raw.Id)
			require.NoError(t, readErr)
			require.Equal(t, raw.RawChange, nativeRecord.RawChange)
			require.NotEmpty(t, nativeRecord.OrderId)
			require.NotZero(t, nativeRecord.AddSeq)
		}
	}()
	retained, err := quoteAPI().ReadTorahQuoteInsertions(ctx, readRequest)
	require.NoError(t, err)
	require.Len(t, retained.Effects, 3)
	require.Len(t, retained.Editor.Blocks, 1)
	for _, effect := range retained.Effects {
		require.Equal(t, operation.Binding.OperationID, effect.OperationID)
		require.Equal(t, structural.Conflict, effect.CurrentOutcome.Status)
		require.Equal(t, structural.TorahQuoteOperationCollision, effect.CurrentOutcome.Code)
		require.Equal(t, space.TorahQuoteTargetUnborn, effect.CurrentTargetState)
	}
	writeVector("collisionRead", retained)
	historical, err := quoteAPI().TorahQuoteInsertionStatus(ctx, operation)
	require.NoError(t, err)
	require.True(t, historical.Receipt.Record.NativeRecordObserved)
	require.Equal(t, committed.Receipt.Record.ChangeID, historical.Receipt.Record.ChangeID)
	require.Equal(t, "ready", historical.CurrentState)
	require.Equal(t, structural.Conflict, historical.Current.Outcome.Status)
	require.False(t, historical.Current.FinalTargetReachable)
	retainedBytes := torahReaderSharedRead(t, retained)
	pending, _, _ := capture("reader-pending-before-downgrade", nil)
	pendingReceipt, err := quoteAPI().PrepareTorahQuoteInsertion(ctx, pending)
	require.NoError(t, err)
	require.False(t, pendingReceipt.Receipt.Record.NativeRecordObserved)
	afterPreparation, err := quoteAPI().ReadTorahQuoteInsertions(ctx, readRequest)
	require.NoError(t, err)
	require.Equal(t, retainedBytes, torahReaderSharedRead(t, afterPreparation), "preparation must not append or publish a birth")

	// The ORIGINAL signed ownership transfer changes only the Space role; the
	// managed source-origin account and all document identities stay exact.
	full := f.fullIdentity(t, f.sdk.app.AccountKeys())
	raw, err := full.RecordBuilder().BuildAccountsAdd(list.AccountsAddPayload{Additions: []list.AccountAdd{{
		Identity: otherOwner.SignKey.GetPublic(), Permissions: list.AclPermissionsWriter, Metadata: []byte("new fixture owner")}}})
	require.NoError(t, err)
	f.apply(t, full, raw)
	raw, err = full.RecordBuilder().BuildOwnershipChange(list.OwnershipChangePayload{
		NewOwner: otherOwner.SignKey.GetPublic(), OldOwnerPermissions: list.AclPermissionsReader})
	require.NoError(t, err)
	f.apply(t, full, raw)
	f.ownerACL = f.fullIdentity(t, otherOwner)
	f.requireLocalPermission(t, list.AclPermissionsReader)

	readAsReader := func() {
		inspection, readErr := space.InspectManagedSource(ctx, f.space, objectID)
		require.NoError(t, readErr, "public class admission must work for the actual same-origin Reader")
		require.Equal(t, created.Identity, inspection.Identity)
		require.Equal(t, "unavailable", inspection.CurrentState)
		require.Nil(t, inspection.CurrentReference)
		require.Empty(t, inspection.Acknowledgement)
		modeAPI, present := f.space.Objects().(space.ManagedDocumentEditorModeService)
		require.True(t, present)
		mode, modeErr := modeAPI.ObserveManagedDocumentEditorMode(ctx, objectID)
		require.NoError(t, modeErr)
		require.Equal(t, space.ManagedDocumentEditorModeStructuralRequired, mode.Mode)
		require.True(t, mode.CurrentReaderCheckedAtObservation)
		require.Equal(t, retained.Editor.NativeFrontier, mode.NativeFrontier)
		current, quoteErr := quoteAPI().ReadTorahQuoteInsertions(ctx, readRequest)
		require.NoError(t, quoteErr)
		require.Equal(t, retainedBytes, torahReaderSharedRead(t, current))
		currentAssets := f.space.(space.ManagedDocumentAssets)
		page, listErr := currentAssets.ListManagedAssets(ctx, objectID, "", 1)
		require.NoError(t, listErr)
		require.Equal(t, []space.ManagedAssetReference{asset}, page.Assets)
		require.Nil(t, page.NextAfterID)
		ref, body, assetErr := currentAssets.ReadManagedAsset(ctx, objectID, asset.FileID)
		require.NoError(t, assetErr)
		require.Equal(t, asset, ref)
		require.Equal(t, assetBytes, body)
	}
	readAsReader()
	denied, err := quoteAPI().CommitTorahQuoteInsertion(ctx, pending)
	require.ErrorIs(t, err, list.ErrInsufficientPermissions)
	require.Nil(t, denied, "a retained prepared envelope is not a current writer lease")
	_, err = quoteAPI().PrepareTorahQuoteInsertion(ctx, pending)
	require.ErrorIs(t, err, list.ErrInsufficientPermissions)
	newSource := input
	newSource.OperationID = "reader-must-not-import/" + uuid.NewString()
	newSource.Previous = created.CurrentReference
	result, err := space.CommitManagedSource(ctx, f.space, newSource)
	require.ErrorIs(t, err, list.ErrInsufficientPermissions)
	require.Empty(t, result.ChangeID)
	require.Empty(t, result.Acknowledgement)
	_, err = f.space.(space.ManagedDocumentAssets).AttachManagedAsset(ctx, objectID, assetInput, assetBytes, nil)
	require.ErrorIs(t, err, list.ErrInsufficientPermissions, "historical writer reconciliation remains on its original strict entry")
	readAsReader()

	closeSDK()
	open()
	f.sdk.app.MarkSpaceLocalOnly(spaceID)
	f.space, err = f.sdk.Spaces().Get(ctx, spaceID)
	require.NoError(t, err)
	loadACL()
	f.requireLocalPermission(t, list.AclPermissionsReader)
	f.ownerACL = f.fullIdentity(t, otherOwner)
	readAsReader()

	f.revoke(t)
	inspection, err := space.InspectManagedSource(ctx, f.space, objectID)
	require.ErrorIs(t, err, list.ErrInsufficientPermissions)
	require.Empty(t, inspection.Acknowledgement)
	_, err = f.space.Objects().(space.ManagedDocumentEditorModeService).ObserveManagedDocumentEditorMode(ctx, objectID)
	require.ErrorIs(t, err, list.ErrInsufficientPermissions)
	_, err = quoteAPI().ReadTorahQuoteInsertions(ctx, readRequest)
	require.ErrorIs(t, err, list.ErrInsufficientPermissions)
	_, err = f.space.(space.ManagedDocumentAssets).ListManagedAssets(ctx, objectID, "", 1)
	require.ErrorIs(t, err, list.ErrInsufficientPermissions)
	_, _, err = f.space.(space.ManagedDocumentAssets).ReadManagedAsset(ctx, objectID, asset.FileID)
	require.ErrorIs(t, err, list.ErrInsufficientPermissions)
	closeSDK()
	// No operation is retried, permission state is never installed by a fake
	// provider, and these original local ACL transitions are not live consensus
	// distribution, remote delivery or an external provider-currentness claim.
}
