package server

// This one acceptance uses three clean OS-process exits, not a simulated
// owner restart or a crash. The parent never opens an SDK. Each child borrows
// the original provider interface with keys sent only through its stdin.

import (
	"bytes"
	"context"
	"crypto/ed25519"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"hash"
	"image"
	"image/color"
	"image/png"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"reflect"
	"regexp"
	"testing"
	"time"
	"unicode/utf16"

	"github.com/anyproto/any-store/anyenc"
	sdk "github.com/anyproto/any-sync-sdk"
	sdkconfig "github.com/anyproto/any-sync-sdk/config"
	"github.com/anyproto/any-sync-sdk/p2p"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/editor"
	"github.com/anyproto/any/internal/markdown"
	"github.com/google/uuid"
)

const managedProcessChild = "PINKHA_MANAGED_PROCESS_REOPEN_CHILD"
const managedProcessResultPrefix = "PRO02_MANAGED_PROCESS_PUBLIC_RESULT="
const managedProcessMaximumInput = 2 << 20
const managedProcessMaximumOutput = 8 << 20

// These public comparison bytes are test evidence, never a replacement
// journal or a provider identity store. In particular, the phase-2 status
// must load the ORIGINAL native journal reservation without preparing again.
type managedProcessState struct {
	SpaceID, AccountID, PeerID string
	SourceInput                space.ManagedSourceInput
	Created                    space.ManagedSourceResult
	AssetUpload                space.ManagedAssetUpload
	Asset                      space.ManagedAssetReference
	AssetBytes                 []byte
	LegacyRow                  []byte
	ReadRequest                space.StructuralEditorReadRequest
	Base                       *space.StructuralEditorRead
	CanonicalStyle             []byte
	Tail                       string
	GroupInputJSON             []byte
	Prepared                   *space.StructuralEditorGroupReceipt
	Committed                  *space.StructuralEditorGroupReceipt
	Current                    *space.StructuralEditorRead
}

// This type is stdin-only. It must never be marshalled to a file, result,
// environment variable, command argument or diagnostic.
type managedProcessInput struct {
	Phase                 int
	DataDir               string
	AccountKey, DeviceKey []byte
	State                 managedProcessState
}

// Only this separate, key-free type is emitted or retained as test evidence.
type managedProcessResult struct {
	Phase       int
	PID         int
	Stage       string
	OwnerOpened bool
	OwnerClosed bool
	Success     bool
	State       managedProcessState
}

type managedProcessExit struct {
	Phase, PID, ExitCode       int
	OwnerClosed                bool
	StdoutBytes, StderrBytes   int64
	StdoutSHA256, StderrSHA256 string
	Result                     managedProcessResult
}

type managedProcessOutput struct {
	body   []byte
	size   int64
	digest hash.Hash
}

func (b *managedProcessOutput) Write(p []byte) (int, error) {
	b.size += int64(len(p))
	_, _ = b.digest.Write(p)
	if remaining := managedProcessMaximumOutput - len(b.body); remaining > 0 {
		b.body = append(b.body, p[:min(remaining, len(p))]...)
	}
	return len(p), nil
}

func managedProcessHash(raw []byte) string {
	sum := sha256.Sum256(raw)
	return hex.EncodeToString(sum[:])
}

func managedProcessCheck(t *testing.T, result *managedProcessResult, stage string, ok bool) {
	t.Helper()
	result.Stage = stage
	if !ok {
		// Never print a native error, input, key or owner/provider object.
		t.Fatal("sanitized process-child failure at " + stage)
	}
}

func managedProcessJSON(t *testing.T, value any) []byte {
	t.Helper()
	raw, err := json.Marshal(value)
	if err != nil {
		t.Fatal("public comparison JSON encoding failed")
	}
	return raw
}

func TestUnifiedManagedSourceStructuralProcessReopen(t *testing.T) {
	if marker := os.Getenv(managedProcessChild); marker != "" {
		if marker != "v1" {
			t.Fatal("invalid process-child marker")
		}
		runUnifiedManagedSourceStructuralProcessChild(t)
		return
	}

	// Generate synthetic credentials only in this parent process. It owns no
	// SDK, native store, journal or discovery driver.
	newKey := func() []byte {
		_, private, err := ed25519.GenerateKey(rand.Reader)
		if err != nil {
			t.Fatal("synthetic key generation failed")
		}
		return private
	}
	accountKey, deviceKey := newKey(), newKey()
	defer clear(accountKey)
	defer clear(deviceKey)
	root, err := os.MkdirTemp("", "pro02-managed-process-")
	if err != nil {
		t.Fatal("synthetic native directory creation failed")
	}
	success := false
	defer func() {
		if success {
			if err := os.RemoveAll(root); err != nil {
				t.Error("successful synthetic native directory cleanup failed")
			}
		} else {
			t.Logf("retained public receipt and original native database: %s", root)
		}
	}()
	executable, err := os.Executable()
	if err != nil {
		t.Fatal("test executable lookup failed")
	}
	ctx, cancel := context.WithTimeout(context.Background(), 6*time.Minute)
	defer cancel()
	var state managedProcessState
	var originalGroup []byte
	var exits []managedProcessExit
	seenPIDs := map[int]bool{}
	for phase := 1; phase <= 3; phase++ {
		// The only serialized copy containing credentials is this in-memory
		// stdin buffer. Clear it immediately after the actual child exits.
		input, err := json.Marshal(managedProcessInput{Phase: phase,
			DataDir: filepath.Join(root, "native"), AccountKey: accountKey,
			DeviceKey: deviceKey, State: state})
		if err != nil || len(input) > managedProcessMaximumInput {
			clear(input)
			t.Fatal("stdin input encoding refused")
		}
		childCtx, childCancel := context.WithTimeout(ctx, 110*time.Second)
		cmd := exec.CommandContext(childCtx, executable,
			"-test.run=^TestUnifiedManagedSourceStructuralProcessReopen$",
			"-test.timeout=100s", "-test.v")
		cmd.Env = append(os.Environ(), managedProcessChild+"=v1")
		cmd.Stdin = bytes.NewReader(input)
		out := &managedProcessOutput{digest: sha256.New()}
		errOut := &managedProcessOutput{digest: sha256.New()}
		defer func() { clear(out.body); clear(errOut.body) }()
		cmd.Stdout, cmd.Stderr = out, errOut
		startErr := cmd.Start()
		if startErr != nil {
			clear(input)
			childCancel()
			t.Fatal("child process start failed")
		}
		pid := cmd.Process.Pid
		waitErr := cmd.Wait() // No next child until the OS has reaped this one.
		clear(input)
		childCancel()
		exitCode := -1
		if cmd.ProcessState != nil {
			exitCode = cmd.ProcessState.ExitCode()
		}
		exit := managedProcessExit{Phase: phase, PID: pid, ExitCode: exitCode,
			StdoutBytes: out.size, StderrBytes: errOut.size,
			StdoutSHA256: hex.EncodeToString(out.digest.Sum(nil)),
			StderrSHA256: hex.EncodeToString(errOut.digest.Sum(nil))}
		resultLines := 0
		if out.size <= managedProcessMaximumOutput && errOut.size <= managedProcessMaximumOutput {
			for _, line := range bytes.Split(out.body, []byte{'\n'}) {
				if !bytes.HasPrefix(line, []byte(managedProcessResultPrefix)) {
					continue
				}
				resultLines++
				public := bytes.TrimPrefix(line, []byte(managedProcessResultPrefix))
				decoder := json.NewDecoder(bytes.NewReader(public))
				decoder.DisallowUnknownFields()
				if decoder.Decode(&exit.Result) != nil {
					t.Fatal("public child receipt decoding failed; raw output withheld")
				}
				var extra any
				if decoder.Decode(&extra) != io.EOF {
					t.Fatal("public child receipt trailing data refused")
				}
			}
		}
		exit.OwnerClosed = exit.Result.OwnerClosed
		exits = append(exits, exit)
		// Public evidence is never read as authority by a child; its purpose is
		// retaining the original intent and failure stage for investigation.
		publicEvidence := managedProcessJSON(t, exits)
		if os.WriteFile(filepath.Join(root, "public-process-receipts.json"), publicEvidence, 0600) != nil {
			t.Fatal("public process receipt retention failed")
		}
		t.Logf("phase=%d pid=%d exit=%d sdkClosed=%t stdoutBytes=%d stderrBytes=%d stdoutSHA256=%s stderrSHA256=%s publicReceiptSHA256=%s",
			phase, pid, exit.ExitCode, exit.OwnerClosed, out.size, errOut.size,
			exit.StdoutSHA256, exit.StderrSHA256, managedProcessHash(publicEvidence))
		if waitErr != nil || exit.ExitCode != 0 || resultLines != 1 ||
			exit.Result.Phase != phase || exit.Result.PID != pid ||
			!exit.Result.OwnerOpened || !exit.OwnerClosed || !exit.Result.Success ||
			pid == os.Getpid() || seenPIDs[pid] {
			// The result schema contains no credentials; restrict the printed
			// failure stage as well, even though it is produced by our helper.
			stage := exit.Result.Stage
			if !regexp.MustCompile("^[a-z0-9-]{1,80}$").MatchString(stage) {
				stage = "missing-public-stage"
			}
			t.Fatalf("child did not complete a clean native close: phase=%d stage=%s; raw output withheld", phase, stage)
		}
		seenPIDs[pid] = true
		if phase == 1 {
			originalGroup = bytes.Clone(exit.Result.State.GroupInputJSON)
			if len(originalGroup) == 0 {
				t.Fatal("missing original prepared group input")
			}
		} else if !bytes.Equal(originalGroup, exit.Result.State.GroupInputJSON) {
			t.Fatal("original group input changed across OS processes")
		}
		state = exit.Result.State
	}
	if state.Committed == nil || state.Current == nil {
		t.Fatal("missing completed public native state")
	}
	t.Logf("three-clean-os-exits=true parentPID=%d originalGroupInputSHA256=%s nativeChangeID=%s nativeRawSHA256=%s currentProjectionSHA256=%s",
		os.Getpid(), managedProcessHash(originalGroup), state.Committed.ChangeID,
		state.Committed.RawSHA256, state.Current.ProjectionSHA256)
	success = true
}

func runUnifiedManagedSourceStructuralProcessChild(t *testing.T) {
	t.Helper()
	result := managedProcessResult{PID: os.Getpid(), Stage: "stdin"}
	var owner *sdk.SDK
	var input managedProcessInput
	var stdin []byte
	var cancel context.CancelFunc
	defer func() {
		// SDK.Close must finish successfully BEFORE a success receipt is
		// emitted. Parent separately verifies actual OS Wait/exit zero.
		if owner != nil {
			closeErr := owner.Close()
			result.OwnerClosed = closeErr == nil
			if closeErr != nil {
				result.Stage = "sdk-close"
				t.Error("native SDK close failed; error withheld")
			}
		}
		if cancel != nil {
			cancel()
		}
		clear(input.AccountKey)
		clear(input.DeviceKey)
		clear(stdin)
		result.Success = !t.Failed() && result.OwnerOpened && result.OwnerClosed
		raw := managedProcessJSON(t, result)
		if _, err := os.Stdout.Write(append(append([]byte("\n"+managedProcessResultPrefix), raw...), '\n')); err != nil {
			t.Error("public child receipt emission failed")
		}
	}()
	var err error
	stdin, err = io.ReadAll(io.LimitReader(os.Stdin, managedProcessMaximumInput+1))
	managedProcessCheck(t, &result, "stdin-bounds", err == nil && len(stdin) <= managedProcessMaximumInput)
	decoder := json.NewDecoder(bytes.NewReader(stdin))
	decoder.DisallowUnknownFields()
	managedProcessCheck(t, &result, "stdin-decode", decoder.Decode(&input) == nil)
	var extra any
	managedProcessCheck(t, &result, "stdin-eof", decoder.Decode(&extra) == io.EOF)
	result.Phase = input.Phase
	result.State = input.State
	managedProcessCheck(t, &result, "stdin-fields", input.Phase >= 1 && input.Phase <= 3 &&
		filepath.IsAbs(input.DataDir) && len(input.AccountKey) == ed25519.PrivateKeySize &&
		len(input.DeviceKey) == ed25519.PrivateKeySize)
	nodeConfig, err := os.ReadFile(filepath.Join("..", "..", ".runtime-artifacts", "sdk-source", "e2e", "local.yml"))
	managedProcessCheck(t, &result, "original-config", err == nil)
	nodeConfig = regexp.MustCompile("127\\.0\\.0\\.1:[0-9]+").ReplaceAll(nodeConfig, []byte("127.0.0.1:1"))
	p2p.SetDriverFactory(func() p2p.Driver { return new(unifiedPeerDiscovery) })
	t.Cleanup(func() { p2p.SetDriverFactory(nil) })
	var ctx context.Context
	ctx, cancel = context.WithTimeout(context.Background(), 90*time.Second)
	owner, err = sdk.Open(ctx, sdkconfig.Config{
		Storage: sdkconfig.Storage{DataDir: input.DataDir, Topology: sdkconfig.StorageShared},
		Network: sdkconfig.Network{NodeConfYAML: nodeConfig},
		Types:   serverTypes(), Collections: serverCollections(), Modules: serverModules(),
	}, unifiedPeerIdentity{input.AccountKey, input.DeviceKey})
	managedProcessCheck(t, &result, "original-sdk-open", err == nil && owner != nil)
	result.OwnerOpened = true
	state := &result.State
	var sp space.Space
	if input.Phase == 1 {
		sp, err = owner.Spaces().Create(ctx, space.CreateRequest{Name: "PRO02 clean process persistence"})
		managedProcessCheck(t, &result, "original-space-create", err == nil && sp != nil)
		state.SpaceID, state.AccountID, state.PeerID = sp.Id(), owner.Account().Id(), owner.P2PStatus().PeerId
	} else {
		sp, err = owner.Spaces().Get(ctx, state.SpaceID)
		managedProcessCheck(t, &result, "original-space-reopen", err == nil && sp != nil)
	}
	managedProcessCheck(t, &result, "same-native-owner", owner.Account().Id() == state.AccountID &&
		owner.P2PStatus().PeerId == state.PeerID && sp.Id() == state.SpaceID)
	status := owner.Spaces().Status(state.SpaceID)
	managedProcessCheck(t, &result, "isolated-native-owner", status.LocalPeers == 0 && status.NetworkPeers == 0)
	service, ok := sp.Objects().(space.StructuralEditorService)
	managedProcessCheck(t, &result, "original-structural-service", ok)
	assets, ok := sp.(space.ManagedDocumentAssets)
	managedProcessCheck(t, &result, "original-asset-service", ok)
	if input.Phase == 1 {
		runManagedProcessPrepare(t, ctx, sp, service, assets, &result)
		return
	}
	verifyManagedProcessRetained(t, ctx, sp, service, assets, &result)
	var original space.StructuralEditorGroupInput
	managedProcessCheck(t, &result, "exact-original-input-decode", json.Unmarshal(state.GroupInputJSON, &original) == nil)
	managedProcessCheck(t, &result, "exact-original-input-bytes",
		bytes.Equal(managedProcessJSON(t, original), state.GroupInputJSON))
	managedProcessCheck(t, &result, "exact-original-journal-binding",
		original.Binding == state.Prepared.Binding && original.Binding.AccountID == state.AccountID &&
			original.Binding.SpaceID == state.SpaceID && original.Binding.ObjectID == state.Created.Reference.ObjectID)
	observed, err := service.StructuralEditorGroupStatus(ctx, original)
	managedProcessCheck(t, &result, "original-journal-status", err == nil && observed != nil)
	if input.Phase == 2 {
		// No Prepare call in either reopened child. Losing this journal row
		// must fail here even though all comparison bytes survived in stdin.
		managedProcessCheck(t, &result, "durable-prepared-entry",
			reflect.DeepEqual(state.Prepared, observed) && observed.State == "prepared" && !observed.NativeRecordObserved)
		stored, err := service.CommitStructuralEditorGroup(ctx, original)
		// Retain any returned native observation even if the API reports an
		// uncertain failure. Only the following successful gate may accept it.
		state.Committed = stored
		managedProcessCheck(t, &result, "commit-original-reservation", err == nil && stored != nil)
		verifyManagedProcessEnvelope(t, &result, state.Prepared, stored)
		managedProcessCheck(t, &result, "committed-historical-record",
			stored.NativeRecordObserved && stored.State == "stored-awaiting-current-read")
		state.Current, err = service.ReadStructuralEditor(ctx, state.ReadRequest)
		managedProcessCheck(t, &result, "independent-current-read", err == nil && state.Current != nil)
		verifyManagedProcessCurrent(t, &result, state.Current)
	} else {
		verifyManagedProcessEnvelope(t, &result, state.Committed, observed)
		managedProcessCheck(t, &result, "persisted-historical-record",
			observed.NativeRecordObserved && observed.State == "stored-awaiting-current-read")
		before, err := service.ReadStructuralEditor(ctx, state.ReadRequest)
		managedProcessCheck(t, &result, "replay-before-read", err == nil && before != nil)
		replayed, err := service.CommitStructuralEditorGroup(ctx, original)
		managedProcessCheck(t, &result, "exact-original-group-replay", err == nil && replayed != nil)
		verifyManagedProcessEnvelope(t, &result, state.Committed, replayed)
		managedProcessCheck(t, &result, "replay-retains-record", replayed.NativeRecordObserved)
		recovered, err := space.RecoverManagedSource(ctx, sp, state.SourceInput)
		managedProcessCheck(t, &result, "exact-original-source-recovery", err == nil &&
			recovered.ChangeID == state.Created.ChangeID && recovered.Fingerprint == state.Created.Fingerprint &&
			recovered.Acknowledgement == "signedLocalCommit" && recovered.CurrentState == "unavailable" &&
			recovered.CurrentReference == nil)
		replayedAsset, err := assets.AttachManagedAsset(ctx, state.Created.Reference.ObjectID,
			state.AssetUpload, state.AssetBytes, nil)
		managedProcessCheck(t, &result, "historical-asset-replay", err == nil && replayedAsset == state.Asset)
		after, err := service.ReadStructuralEditor(ctx, state.ReadRequest)
		managedProcessCheck(t, &result, "replays-no-new-head-or-echo",
			err == nil && reflect.DeepEqual(before, after))
		verifyManagedProcessCurrent(t, &result, after)
	}
	managedProcessCheck(t, &result, "original-input-remains-immutable",
		bytes.Equal(managedProcessJSON(t, original), state.GroupInputJSON))
	result.Stage = "native-phase-complete"
}

func runManagedProcessPrepare(t *testing.T, ctx context.Context, sp space.Space,
	service space.StructuralEditorService, assets space.ManagedDocumentAssets, result *managedProcessResult) {
	t.Helper()
	state := &result.State
	text := "מקור שָׁלוֹם 🌱 e\u0301"
	sourceKey := space.ManagedSourceKey{ProviderID: "synthetic-original-process-source",
		WorkspaceID: "מרחב/é/e\u0301", SourceNamespace: "pro02-process-persistence-v1",
		SourceID: "original/source/אָב/e\u0301/" + uuid.NewString()}
	state.SourceInput = space.ManagedSourceInput{Source: sourceKey,
		OperationID: "original-process-import/" + uuid.NewString(),
		PayloadHash: managedProcessHash(managedProcessJSON(t, map[string]any{
			"source": sourceKey, "title": "מסמך בין תהליכים", "paragraph": text})),
		SourceHash: managedProcessHash([]byte(text)), Title: "מסמך בין תהליכים", Paragraph: text}
	created, err := space.CommitManagedSource(ctx, sp, state.SourceInput)
	managedProcessCheck(t, result, "original-source-commit", err == nil &&
		created.Acknowledgement == "signedLocalCommit" && created.ChangeID != "")
	state.Created = created
	managedProcessCheck(t, result, "native-source-scope", created.Identity.Scope.Key == sourceKey &&
		created.Identity.Scope.AccountID == state.AccountID && created.Identity.Scope.SpaceID == state.SpaceID &&
		created.Identity.Scope.NetworkID != "" && created.Reference.LogicalID != "" &&
		created.Reference.ObjectID != "" && created.Reference.ProjectionID != "")
	objectID, blockID := created.Reference.ObjectID, created.Reference.ProjectionID
	picture := image.NewRGBA(image.Rect(0, 0, 2, 2))
	picture.SetRGBA(0, 0, color.RGBA{R: 17, G: 42, B: 91, A: 255})
	picture.SetRGBA(1, 1, color.RGBA{R: 201, G: 33, B: 155, A: 255})
	var pngBytes bytes.Buffer
	managedProcessCheck(t, result, "valid-png-encode", png.Encode(&pngBytes, picture) == nil)
	state.AssetBytes = bytes.Clone(pngBytes.Bytes())
	document, sequence, err := markdown.GetWithSequence(ctx, sp, objectID, editor.Dataset)
	managedProcessCheck(t, result, "original-asset-cas", err == nil)
	state.AssetUpload = space.ManagedAssetUpload{MutationID: uuid.NewString(), Name: "מקור-תהליך.png",
		Mime: "image/png", Size: int64(len(state.AssetBytes)), SHA256: managedProcessHash(state.AssetBytes),
		IfVersion: document.Version, Consent: true}
	state.Asset, err = assets.AttachManagedAsset(ctx, objectID, state.AssetUpload, state.AssetBytes, &sequence)
	managedProcessCheck(t, result, "original-asset-append", err == nil)
	_, sequence, err = editor.ListWithSeq(ctx, sp, objectID, editor.Dataset)
	managedProcessCheck(t, result, "original-style-cas", err == nil)
	unknown := managedProcessJSON(t, map[string]any{"fixture": map[string]any{
		"retain": true, "unicode": "é e\u0301", "future": []any{"opaque", map[string]any{"value": "אב/🌱"}},
	}})
	patched, err := editor.Patch(ctx, sp, objectID, editor.Dataset, blockID,
		editor.PatchInput{Set: map[string]json.RawMessage{"style": unknown}, IfUnchangedSince: &sequence})
	managedProcessCheck(t, result, "original-opaque-style", err == nil && len(patched.Rejections) == 0)
	legacy, err := editor.Get(ctx, sp, objectID, editor.Dataset, blockID)
	managedProcessCheck(t, result, "original-legacy-row", err == nil)
	state.LegacyRow = managedProcessJSON(t, legacy)
	activation, ok := sp.Objects().(space.StructuralActivationRecordService)
	managedProcessCheck(t, result, "original-activation-service", ok)
	captured, err := activation.CaptureStructuralActivation(ctx, space.StructuralActivationCapture{
		Contract: space.StructuralActivationRecordServiceContract, ObjectID: objectID,
		OperationID: managedProcessHash([]byte("process-seed/" + objectID))})
	managedProcessCheck(t, result, "original-seed-capture", err == nil && captured != nil)
	seedInput := space.StructuralActivationInput{Contract: space.StructuralActivationRecordServiceContract,
		Binding: captured.Binding, ExpectedSeedSHA256: captured.SeedSHA256}
	preparedSeed, err := activation.PrepareStructuralActivation(ctx, seedInput)
	managedProcessCheck(t, result, "original-seed-prepare", err == nil && preparedSeed != nil)
	seed, err := activation.CommitStructuralActivation(ctx, seedInput)
	managedProcessCheck(t, result, "original-seed-commit", err == nil && seed != nil &&
		seed.ChangeID == preparedSeed.ChangeID && seed.RawSHA256 == preparedSeed.RawSHA256 &&
		seed.NativeRecordObserved && !seed.ProjectionQualified)
	epochBinding := captured.Binding
	epochBinding.OperationID = managedProcessHash([]byte("process-epoch/" + objectID))
	epochInput := space.StructuralEditorEpochInput{Contract: space.StructuralEditorServiceContract,
		Binding: epochBinding, SeedActivationCID: seed.ChangeID, ExpectedSeedSHA256: seed.SeedSHA256}
	preparedEpoch, err := service.PrepareStructuralEditorEpoch(ctx, epochInput)
	managedProcessCheck(t, result, "original-epoch-prepare", err == nil && preparedEpoch != nil)
	epoch, err := service.CommitStructuralEditorEpoch(ctx, epochInput)
	managedProcessCheck(t, result, "original-epoch-commit", err == nil && epoch != nil &&
		epoch.ChangeID == preparedEpoch.ChangeID && epoch.RawSHA256 == preparedEpoch.RawSHA256 &&
		epoch.NativeRecordObserved && !epoch.ProjectionQualified)
	state.ReadRequest = space.StructuralEditorReadRequest{Contract: space.StructuralEditorServiceContract,
		ObjectID: objectID, EpochCID: epoch.ChangeID}
	state.Base, err = service.ReadStructuralEditor(ctx, state.ReadRequest)
	managedProcessCheck(t, result, "original-base-read", err == nil && state.Base != nil && len(state.Base.Blocks) == 1)
	managedProcessCheck(t, result, "original-base-identity", state.Base.Blocks[0].ID == blockID &&
		state.Base.Blocks[0].RawText == text)
	value, err := (&anyenc.Parser{}).Parse(state.Base.Blocks[0].CanonicalContent)
	managedProcessCheck(t, result, "original-opaque-canonical", err == nil && value.Get("style") != nil)
	state.CanonicalStyle = bytes.Clone(value.Get("style").MarshalTo(nil))
	first := state.Base.Blocks[0]
	state.Tail = " המשך מקורי אחרי פתיחה 🌱"
	proposal, err := editor.CaptureStructuralKeyboard(ctx, service, editor.StructuralKeyboardRequest{
		Contract: editor.StructuralKeyboardContract, ObjectID: objectID, EpochCID: epoch.ChangeID,
		OperationID: managedProcessHash([]byte("process-return/" + objectID)), Action: "return",
		ExpectedProjectionSHA256: state.Base.ProjectionSHA256,
		ExpectedNativeParents:    append([]string(nil), state.Base.NativeFrontier...),
		BlockID:                  first.ID, StateWriter: first.StateWriter, ContentSHA256: first.ContentSHA256,
		RawText: first.RawText, DraftText: first.RawText + state.Tail,
		SelectionUTF16: len(utf16.Encode([]rune(first.RawText))), SelectionLengthUTF16: 0})
	managedProcessCheck(t, result, "original-keyboard-capture", err == nil &&
		proposal.CurrentStoreWriterCheckedAtCapture && !proposal.CurrentWriterLeaseGranted)
	state.GroupInputJSON = managedProcessJSON(t, proposal.Input)
	var original space.StructuralEditorGroupInput
	managedProcessCheck(t, result, "original-group-roundtrip", json.Unmarshal(state.GroupInputJSON, &original) == nil &&
		bytes.Equal(managedProcessJSON(t, original), state.GroupInputJSON))
	state.Prepared, err = service.PrepareStructuralEditorGroup(ctx, original)
	managedProcessCheck(t, result, "original-group-prepare", err == nil && state.Prepared != nil &&
		!state.Prepared.NativeRecordObserved && state.Prepared.State == "prepared" &&
		!state.Prepared.ProjectionQualified && !state.Prepared.CurrentWriterLeaseGranted &&
		!state.Prepared.GlobalConflictAcceptanceFinal)
	unchanged, err := service.ReadStructuralEditor(ctx, state.ReadRequest)
	managedProcessCheck(t, result, "prepare-did-not-append", err == nil && reflect.DeepEqual(state.Base, unchanged))
	verifyManagedProcessRetained(t, ctx, sp, service, assets, result)
	result.Stage = "native-phase-complete"
}

func verifyManagedProcessRetained(t *testing.T, ctx context.Context, sp space.Space,
	service space.StructuralEditorService, assets space.ManagedDocumentAssets, result *managedProcessResult) {
	t.Helper()
	state := &result.State
	identity, err := space.InspectManagedSource(ctx, sp, state.Created.Reference.ObjectID)
	managedProcessCheck(t, result, "retained-source-identity", err == nil &&
		reflect.DeepEqual(identity.Identity, state.Created.Identity) &&
		identity.Reference.LogicalID == state.Created.Reference.LogicalID &&
		identity.Reference.ObjectID == state.Created.Reference.ObjectID &&
		identity.Reference.ProjectionID == state.Created.Reference.ProjectionID &&
		identity.CurrentState == "unavailable" && identity.CurrentReference == nil &&
		identity.Acknowledgement == "" && identity.ChangeID == "")
	asset, body, err := assets.ReadManagedAsset(ctx, state.Created.Reference.ObjectID, state.Asset.FileID)
	managedProcessCheck(t, result, "retained-asset-exact-bytes", err == nil && asset == state.Asset &&
		bytes.Equal(body, state.AssetBytes) && managedProcessHash(body) == state.Asset.SHA256)
	page, err := assets.ListManagedAssets(ctx, state.Created.Reference.ObjectID, "", 40)
	managedProcessCheck(t, result, "retained-asset-single-list", err == nil &&
		len(page.Assets) == 1 && page.Assets[0] == state.Asset && page.NextAfterID == nil)
	legacy, err := editor.Get(ctx, sp, state.Created.Reference.ObjectID, editor.Dataset, state.Created.Reference.ProjectionID)
	managedProcessCheck(t, result, "retained-legacy-row-no-flattening", err == nil &&
		bytes.Equal(state.LegacyRow, managedProcessJSON(t, legacy)))
	current, err := service.ReadStructuralEditor(ctx, state.ReadRequest)
	managedProcessCheck(t, result, "retained-current-read", err == nil && current != nil)
	expected := state.Base
	if state.Committed != nil {
		expected = state.Current
	}
	managedProcessCheck(t, result, "retained-shared-projection",
		expected != nil && bytes.Equal(
			managedProcessJSON(t, managedProcessSharedRead(expected)),
			managedProcessJSON(t, managedProcessSharedRead(current))))
	managedProcessCheck(t, result, "retained-native-read-proof", current.SpaceID == state.SpaceID &&
		current.ObjectID == state.Created.Reference.ObjectID && current.EpochCID == state.ReadRequest.EpochCID &&
		current.CurrentSignedFrontierVerified && current.WholeGroupSemanticsVerified &&
		current.AtomicallyPublished && current.Provisional && !current.CurrentWriterLeaseGranted)
}

func managedProcessSharedRead(value *space.StructuralEditorRead) space.StructuralEditorRead {
	copy := *value
	// These two counters are explicitly native-host-local. Every other field,
	// including style DTO, opaque content, IDs, order, outcomes and frontier,
	// remains an exact comparison across process boundaries using the
	// original public JSON encoding. Native nil RawMessage and wire null
	// have the same JSON representation; opaque anyenc bytes stay exact.
	copy.LocalAddSeq, copy.LocalApplySeq = 0, 0
	return copy
}

func verifyManagedProcessEnvelope(t *testing.T, result *managedProcessResult,
	expected, actual *space.StructuralEditorGroupReceipt) {
	t.Helper()
	managedProcessCheck(t, result, "same-original-signed-envelope", expected != nil && actual != nil &&
		expected.Contract == actual.Contract && expected.Grammar == actual.Grammar &&
		expected.Binding == actual.Binding && expected.EpochCID == actual.EpochCID &&
		expected.SeedActivationCID == actual.SeedActivationCID && expected.SeedSHA256 == actual.SeedSHA256 &&
		expected.ExpectedProjectionSHA256 == actual.ExpectedProjectionSHA256 &&
		expected.ChangeID == actual.ChangeID && expected.RawSHA256 == actual.RawSHA256 &&
		expected.PayloadSHA256 == actual.PayloadSHA256 &&
		reflect.DeepEqual(expected.NativeParents, actual.NativeParents) &&
		reflect.DeepEqual(expected.NativeRecordIDs, actual.NativeRecordIDs) &&
		!actual.ProjectionQualified && !actual.CurrentWriterLeaseGranted && !actual.GlobalConflictAcceptanceFinal)
}

func verifyManagedProcessCurrent(t *testing.T, result *managedProcessResult, view *space.StructuralEditorRead) {
	t.Helper()
	state := &result.State
	managedProcessCheck(t, result, "current-signed-frontier", view != nil && state.Committed != nil &&
		reflect.DeepEqual(view.NativeFrontier, []string{state.Committed.ChangeID}) &&
		view.CurrentSignedFrontierVerified && view.WholeGroupSemanticsVerified &&
		view.AtomicallyPublished && view.Provisional && !view.CurrentWriterLeaseGranted)
	managedProcessCheck(t, result, "current-native-order-and-ids", len(view.Blocks) == 2 &&
		view.Blocks[0].ID == state.Created.Reference.ProjectionID &&
		view.Blocks[0].RawText == state.SourceInput.Paragraph && view.Blocks[1].RawText == state.Tail &&
		view.Blocks[1].ID != view.Blocks[0].ID &&
		bytes.Equal(view.Blocks[0].CanonicalContent, state.Base.Blocks[0].CanonicalContent))
	birthFound := false
	for _, id := range state.Committed.NativeRecordIDs {
		birthFound = birthFound || id == view.Blocks[1].ID
	}
	managedProcessCheck(t, result, "original-native-birth-id", birthFound)
	for _, block := range view.Blocks {
		value, err := (&anyenc.Parser{}).Parse(block.CanonicalContent)
		managedProcessCheck(t, result, "opaque-canonical-preservation", err == nil &&
			value.Get("style") != nil && bytes.Equal(state.CanonicalStyle, value.Get("style").MarshalTo(nil)) &&
			value.Get("_ver") == nil)
		managedProcessCheck(t, result, "unsupported-style-remains-opaque",
			block.StyleProjectionContract == space.StructuralEditorParagraphStyleContract &&
				block.Style == nil)
	}
	outcomes := 0
	for _, outcome := range view.Outcomes {
		if outcome.ChangeID == state.Committed.ChangeID {
			outcomes++
			managedProcessCheck(t, result, "original-provisional-outcome",
				string(outcome.Status) == "applied-provisionally" && outcome.Code == "")
		}
	}
	managedProcessCheck(t, result, "single-group-outcome-no-echo", outcomes == 1)
}
