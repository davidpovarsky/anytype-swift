package migrationnative

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"errors"
	"reflect"
	"strings"
	"testing"
	"time"
	"unicode/utf16"

	"github.com/anyproto/any-store/v2/anyenc"
	anysyncsdk "github.com/anyproto/any-sync-sdk"
	"github.com/anyproto/any-sync-sdk/config"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/editor"
	"github.com/stretchr/testify/require"
)

// This cohort opens the real SDK with the existing nativeConfig catalog,
// including the ACTUAL Any editor handler and its new isolated replay clone.
// It uses only public service inputs and disposable original native/Store DBs.
// No fake Object/Store provider, copied private journal, injected append or
// fabricated native version/authority is used. Runtime remains unqualified
// until this exact new cohort is compiled and executed under its own admission.
type structuralEditorStoreFixture struct {
	t                                                *testing.T
	ctx                                              context.Context
	cfg                                              config.Config
	seeds                                            *seedProvider
	sdk                                              *anysyncsdk.SDK
	sp                                               space.Space
	api                                              space.StructuralEditorService
	activation                                       space.StructuralActivationRecordService
	spaceID, objectID, blockID, originalText, marker string
	epochInput                                       space.StructuralEditorEpochInput
	epoch                                            *space.StructuralEditorEpochReceipt
}

func structuralStoreDigest(text string) string {
	sum := sha256.Sum256([]byte(text))
	return hex.EncodeToString(sum[:])
}

func (f *structuralEditorStoreFixture) open() {
	f.t.Helper()
	var err error
	f.sdk, err = anysyncsdk.Open(f.ctx, f.cfg, f.seeds)
	require.NoError(f.t, err)
	if f.spaceID == "" {
		f.sp, err = f.sdk.Spaces().Create(f.ctx, space.CreateRequest{Name: "disposable structural editor Store"})
		if err == nil {
			f.spaceID = f.sp.Id()
		}
	} else {
		f.sp, err = f.sdk.Spaces().Get(f.ctx, f.spaceID)
	}
	require.NoError(f.t, err)
	var ok bool
	f.api, ok = f.sp.Objects().(space.StructuralEditorService)
	require.True(f.t, ok, "the exact candidate optional interface must exist; no fallback or skip")
	f.activation, ok = f.sp.Objects().(space.StructuralActivationRecordService)
	require.True(f.t, ok)
}

func (f *structuralEditorStoreFixture) close() {
	f.t.Helper()
	require.NotNil(f.t, f.sdk)
	require.NoError(f.t, f.sdk.Close())
	f.sdk = nil
}

func newStructuralEditorStoreFixture(t *testing.T, label string) *structuralEditorStoreFixture {
	t.Helper()
	ctx, cancel := context.WithTimeout(context.Background(), 4*time.Minute)
	f := &structuralEditorStoreFixture{t: t, ctx: ctx,
		cfg: nativeConfig(t.TempDir(), localNetwork(t)), seeds: newSeeds(t),
		originalText: "שָׁלוֹם 🌱 e\u0301",
	}
	t.Cleanup(func() {
		if f.sdk != nil {
			_ = f.sdk.Close()
		}
		cancel()
	})
	f.open()
	owner, err := space.CreateCurrentWriter(ctx, f.sp, space.CreateObjectOpts{Type: "page"})
	require.NoError(t, err)
	f.objectID = owner.ObjectID
	created, err := editor.CreateCurrentWriter(ctx, f.sp, f.objectID, editor.Dataset, editor.CreateInput{
		Type: editor.TypeParagraph, Text: f.originalText, Pos: "m",
		Style: map[string]any{"fixture": map[string]any{"retain": true, "unicode": "é e\u0301"}},
	})
	require.NoError(t, err)
	require.Empty(t, created.Rejections)
	require.Len(t, created.RecordIds, 1)
	f.blockID = created.RecordIds[0]
	ordinary, err := editor.Get(ctx, f.sp, f.objectID, editor.Dataset, f.blockID)
	require.NoError(t, err)
	require.True(t, bytes.Equal([]byte(f.originalText), []byte(ordinary.Text)))
	require.Equal(t, "m", ordinary.Nav.Pos)
	require.NotEmpty(t, ordinary.Ver)

	seedSource, err := f.activation.CaptureStructuralActivation(ctx, space.StructuralActivationCapture{
		Contract: space.StructuralActivationRecordServiceContract, ObjectID: f.objectID,
		OperationID: structuralStoreDigest(label + "-seed"),
	})
	require.NoError(t, err)
	require.True(t, seedSource.CurrentWriterCheckedAtCapture)
	require.False(t, seedSource.ProjectionQualified)
	seedInput := space.StructuralActivationInput{
		Contract: space.StructuralActivationRecordServiceContract,
		Binding:  seedSource.Binding, ExpectedSeedSHA256: seedSource.SeedSHA256,
	}
	prepared, err := f.activation.PrepareStructuralActivation(ctx, seedInput)
	require.NoError(t, err)
	require.Equal(t, "prepared", prepared.State)
	require.False(t, prepared.NativeRecordObserved)
	seed, err := f.activation.CommitStructuralActivation(ctx, seedInput)
	require.NoError(t, err)
	require.Equal(t, prepared.ChangeID, seed.ChangeID)
	require.True(t, seed.NativeRecordObserved)
	require.False(t, seed.ProjectionQualified)

	binding := seedSource.Binding
	binding.OperationID = structuralStoreDigest(label + "-explicit-v2-epoch")
	f.epochInput = space.StructuralEditorEpochInput{
		Contract: space.StructuralEditorServiceContract, Binding: binding,
		SeedActivationCID: seed.ChangeID, ExpectedSeedSHA256: seed.SeedSHA256,
	}
	reserved, err := f.api.PrepareStructuralEditorEpoch(ctx, f.epochInput)
	require.NoError(t, err)
	require.Equal(t, "prepared", reserved.State)
	require.False(t, reserved.ProjectionQualified)
	f.epoch, err = f.api.CommitStructuralEditorEpoch(ctx, f.epochInput)
	require.NoError(t, err)
	require.Equal(t, reserved.ChangeID, f.epoch.ChangeID)
	require.Equal(t, reserved.RawSHA256, f.epoch.RawSHA256)
	require.Equal(t, "stored-awaiting-projection", f.epoch.State)
	require.True(t, f.epoch.NativeRecordObserved)
	require.False(t, f.epoch.ProjectionQualified)
	f.marker = "pinkha-anchor://v1/" + base64.RawURLEncoding.EncodeToString([]byte(f.spaceID)) +
		"/" + base64.RawURLEncoding.EncodeToString([]byte(f.objectID)) + "/00000000-0000-4000-8000-000000000001"
	view := f.read()
	require.Len(t, view.Blocks, 1)
	require.Equal(t, f.blockID, view.Blocks[0].ID)
	require.True(t, bytes.Equal([]byte(f.originalText), []byte(view.Blocks[0].RawText)))
	require.Equal(t, f.originalText, view.Blocks[0].DisplayText)
	require.Empty(t, view.Bindings)
	content, err := (&anyenc.Parser{}).Parse(view.Blocks[0].CanonicalContent)
	require.NoError(t, err)
	require.True(t, content.GetBool("style", "fixture", "retain"),
		"the actual Any handler and native clone retain unknown nested style content")
	require.Equal(t, "é e\u0301", content.GetString("style", "fixture", "unicode"))
	return f
}

func (f *structuralEditorStoreFixture) read() *space.StructuralEditorRead {
	f.t.Helper()
	got, err := f.api.ReadStructuralEditor(f.ctx, space.StructuralEditorReadRequest{
		Contract: space.StructuralEditorServiceContract, ObjectID: f.objectID, EpochCID: f.epoch.ChangeID,
	})
	require.NoError(f.t, err)
	require.NotNil(f.t, got)
	require.Equal(f.t, space.StructuralEditorServiceContract, got.Contract)
	require.Equal(f.t, "pinkha-structural-editor-v2", got.Grammar)
	require.Equal(f.t, f.spaceID, got.SpaceID)
	require.Equal(f.t, f.objectID, got.ObjectID)
	require.Equal(f.t, editor.Dataset, got.Dataset)
	require.Equal(f.t, f.epoch.ChangeID, got.EpochCID)
	require.Equal(f.t, f.epoch.SeedActivationCID, got.SeedActivationCID)
	require.Equal(f.t, f.epoch.SeedSHA256, got.SeedSHA256)
	require.True(f.t, got.CurrentSignedFrontierVerified)
	require.True(f.t, got.WholeGroupSemanticsVerified)
	require.True(f.t, got.AtomicallyPublished)
	require.True(f.t, got.Provisional)
	require.False(f.t, got.CurrentWriterLeaseGranted)
	return got
}

func (f *structuralEditorStoreFixture) source(operation string) *space.StructuralEditorPreparationSource {
	f.t.Helper()
	got, err := f.api.CaptureStructuralEditorPreparation(f.ctx, space.StructuralEditorPreparationCapture{
		Contract: space.StructuralEditorServiceContract, ObjectID: f.objectID, EpochCID: f.epoch.ChangeID,
		OperationID: structuralStoreDigest(operation), RowIDs: []string{f.blockID},
	})
	require.NoError(f.t, err)
	require.Equal(f.t, space.StructuralEditorServiceContract, got.Contract)
	require.True(f.t, got.CurrentStoreWriterCheckedAtCapture)
	require.False(f.t, got.CurrentWriterLeaseGranted)
	require.Equal(f.t, f.epochInput.Binding.StoreID, got.Binding.StoreID)
	require.Equal(f.t, f.epochInput.Binding.AccountID, got.Binding.AccountID)
	require.Equal(f.t, f.spaceID, got.Binding.SpaceID)
	require.Equal(f.t, f.objectID, got.Binding.ObjectID)
	require.Equal(f.t, structuralStoreDigest(operation), got.Binding.OperationID)
	require.Len(f.t, got.Source.Guards, 1)
	require.Equal(f.t, f.blockID, got.Source.Guards[0].ID)
	require.True(f.t, got.Source.Guards[0].Whole)
	return got
}

// This is an independent consumer of the frozen lossless seed-cell DATA
// spelling. The public bridge must preserve the exact returned field identity;
// it must not derive a writer from a local version or infer a missing cell.
func structuralStoreCell(path ...string) string {
	parts := make([]string, len(path))
	for i, part := range path {
		parts[i] = base64.RawURLEncoding.EncodeToString([]byte(part))
	}
	raw, err := json.Marshal(parts)
	if err != nil {
		panic(err)
	}
	return "native-seed-v1/value/" + base64.RawURLEncoding.EncodeToString(raw)
}

func structuralStoreString(value string) []byte {
	arena := &anyenc.Arena{}
	return arena.NewString(value).MarshalTo(nil)
}

func structuralStoreField(t *testing.T, guard space.StructuralEditorGuard, name string) space.StructuralEditorExpectedField {
	t.Helper()
	for _, field := range guard.Fields {
		if field.Name == name {
			return field
		}
	}
	t.Fatal("exact current guard does not contain the required native field")
	return space.StructuralEditorExpectedField{}
}

func structuralStoreInput(source *space.StructuralEditorPreparationSource, group space.StructuralEditorGroup) space.StructuralEditorGroupInput {
	read := source.Source.Read
	return space.StructuralEditorGroupInput{
		Contract: space.StructuralEditorServiceContract, Binding: source.Binding,
		EpochCID: read.EpochCID, SeedActivationCID: read.SeedActivationCID, ExpectedSeedSHA256: read.SeedSHA256,
		ExpectedProjectionSHA256: read.ProjectionSHA256,
		ExpectedNativeParents:    append([]string(nil), read.NativeFrontier...), Group: group,
	}
}

func (f *structuralEditorStoreFixture) captureInput(operation string) space.StructuralEditorGroupInput {
	f.t.Helper()
	source := f.source(operation)
	textField := structuralStoreField(f.t, source.Source.Guards[0], structuralStoreCell("text"))
	require.True(f.t, textField.Present)
	require.True(f.t, bytes.Equal(structuralStoreString(f.originalText), textField.Value))
	group := space.StructuralEditorGroup{Epoch: f.epoch.ChangeID, Kind: space.StructuralEditorStructural,
		Guards: source.Source.Guards,
		Writes: []space.StructuralEditorWrite{{ID: f.blockID, Field: textField.Name, Present: true,
			Value: structuralStoreString("[" + f.originalText + "](" + f.marker + ")")}},
		Moves: []space.StructuralEditorMove{{Marker: f.marker, After: []space.StructuralEditorTarget{{ID: f.blockID}}}},
	}
	return structuralStoreInput(source, group)
}

func structuralStoreCloneInput(t *testing.T, value space.StructuralEditorGroupInput) space.StructuralEditorGroupInput {
	t.Helper()
	raw, err := json.Marshal(value)
	require.NoError(t, err)
	var copy space.StructuralEditorGroupInput
	require.NoError(t, json.Unmarshal(raw, &copy))
	return copy
}

func structuralStoreRecordReceipt(t *testing.T, value *space.StructuralEditorGroupReceipt,
	input space.StructuralEditorGroupInput) {
	t.Helper()
	require.NotNil(t, value)
	require.Equal(t, space.StructuralEditorServiceContract, value.Contract)
	require.Equal(t, "pinkha-structural-editor-v2", value.Grammar)
	require.Equal(t, input.Binding, value.Binding)
	require.Equal(t, input.EpochCID, value.EpochCID)
	require.Equal(t, input.SeedActivationCID, value.SeedActivationCID)
	require.Equal(t, input.ExpectedSeedSHA256, value.SeedSHA256)
	require.Equal(t, input.ExpectedProjectionSHA256, value.ExpectedProjectionSHA256)
	require.NotEmpty(t, value.ChangeID)
	require.Len(t, value.RawSHA256, 64)
	require.Len(t, value.PayloadSHA256, 64)
	require.True(t, value.CurrentWriterCheckedAtAdmission)
	require.False(t, value.CurrentWriterLeaseGranted)
	require.False(t, value.ProjectionQualified)
	require.False(t, value.GlobalConflictAcceptanceFinal)
}

func (f *structuralEditorStoreFixture) commit(input space.StructuralEditorGroupInput) *space.StructuralEditorGroupReceipt {
	f.t.Helper()
	prepared, err := f.api.PrepareStructuralEditorGroup(f.ctx, input)
	require.NoError(f.t, err)
	structuralStoreRecordReceipt(f.t, prepared, input)
	require.Equal(f.t, "prepared", prepared.State)
	require.False(f.t, prepared.NativeRecordObserved)
	require.True(f.t, prepared.CandidateSemanticsCheckedAtAdmission)
	stored, err := f.api.CommitStructuralEditorGroup(f.ctx, input)
	require.NoError(f.t, err)
	structuralStoreRecordReceipt(f.t, stored, input)
	require.Equal(f.t, "stored-awaiting-current-read", stored.State)
	require.True(f.t, stored.NativeRecordObserved)
	require.True(f.t, stored.CandidateSemanticsCheckedAtAdmission)
	require.Equal(f.t, prepared.ChangeID, stored.ChangeID)
	require.Equal(f.t, prepared.RawSHA256, stored.RawSHA256)
	require.Equal(f.t, prepared.PayloadSHA256, stored.PayloadSHA256)
	return stored
}

func structuralStoreCaptureView(t *testing.T, f *structuralEditorStoreFixture,
	view *space.StructuralEditorRead, changeID string) {
	t.Helper()
	require.Len(t, view.Blocks, 1)
	require.Equal(t, f.blockID, view.Blocks[0].ID)
	require.Equal(t, f.originalText, view.Blocks[0].DisplayText)
	require.True(t, bytes.Equal([]byte("["+f.originalText+"]("+f.marker+")"), []byte(view.Blocks[0].RawText)))
	require.Len(t, view.Blocks[0].Marks, 1)
	require.Equal(t, space.StructuralEditorMark{Marker: f.marker, StartUTF16: 0,
		LengthUTF16: len(utf16.Encode([]rune(f.originalText)))}, view.Blocks[0].Marks[0])
	require.Len(t, view.Bindings, 1)
	require.Equal(t, f.marker, view.Bindings[0].Marker)
	require.Equal(t, changeID, view.Bindings[0].Writer)
	require.Equal(t, []string{f.blockID}, view.Bindings[0].Targets)
	require.Empty(t, view.RetiredMarkers)
	require.Empty(t, view.UnavailableMarkers)
	count := 0
	for _, outcome := range view.Outcomes {
		if outcome.ChangeID == changeID {
			count++
			require.Equal(t, "applied-provisionally", string(outcome.Status))
			require.Empty(t, outcome.Code)
		}
	}
	require.Equal(t, 1, count)
}

func TestStructuralEditorServiceActualANYStoreReopensFirstPreparedAndStoredGroup(t *testing.T) {
	f := newStructuralEditorStoreFixture(t, "actual-any-reopen")
	before := f.read()
	ordinary, err := editor.Get(f.ctx, f.sp, f.objectID, editor.Dataset, f.blockID)
	require.NoError(t, err)
	input := f.captureInput("actual-any-first-envelope")
	prepared, err := f.api.PrepareStructuralEditorGroup(f.ctx, input)
	require.NoError(t, err)
	structuralStoreRecordReceipt(t, prepared, input)
	require.Equal(t, "prepared", prepared.State)
	require.False(t, prepared.NativeRecordObserved)
	require.True(t, prepared.CandidateSemanticsCheckedAtAdmission)
	require.Equal(t, before.NativeFrontier, f.read().NativeFrontier,
		"private reservation must not append a native change")

	oldOwner := f.api
	f.close()
	unavailable, err := oldOwner.ReadStructuralEditor(f.ctx, space.StructuralEditorReadRequest{
		Contract: space.StructuralEditorServiceContract, ObjectID: f.objectID, EpochCID: f.epoch.ChangeID,
	})
	require.Error(t, err, "a retained service from the closed SDK must not certify its former view")
	require.Nil(t, unavailable)
	f.open()
	status, err := f.api.StructuralEditorGroupStatus(f.ctx, input)
	require.NoError(t, err)
	require.True(t, reflect.DeepEqual(prepared, status),
		"all prepared fields follow the real durable journal and exact native verification after reopen")
	again, err := f.api.PrepareStructuralEditorGroup(f.ctx, input)
	require.NoError(t, err)
	require.True(t, reflect.DeepEqual(prepared, again), "retry returns the first signed envelope identity")
	require.Equal(t, before.NativeFrontier, f.read().NativeFrontier)

	committed, err := f.api.CommitStructuralEditorGroup(f.ctx, input)
	require.NoError(t, err)
	structuralStoreRecordReceipt(t, committed, input)
	require.Equal(t, "stored-awaiting-current-read", committed.State)
	require.True(t, committed.NativeRecordObserved)
	require.Equal(t, prepared.ChangeID, committed.ChangeID)
	require.Equal(t, prepared.RawSHA256, committed.RawSHA256)
	require.Equal(t, prepared.NativeRecordIDs, committed.NativeRecordIDs)
	current := f.read()
	structuralStoreCaptureView(t, f, current, committed.ChangeID)
	require.NotEqual(t, before.ProjectionSHA256, current.ProjectionSHA256)
	require.NotEqual(t, before.HistorySHA256, current.HistorySHA256)
	ordinaryAfter, err := editor.Get(f.ctx, f.sp, f.objectID, editor.Dataset, f.blockID)
	require.NoError(t, err)
	require.Equal(t, ordinary, ordinaryAfter,
		"protected whole-group publication does not partially rewrite the ordinary CRDT dataset")

	// The caller discards its successful commit reply and closes every actual
	// SDK/Store/native handle. This is orderly cold recovery, not a simulated
	// transport loss, process crash or copy of the private journal.
	f.close()
	f.open()
	cold := f.read()
	require.Equal(t, current.ProjectionSHA256, cold.ProjectionSHA256)
	require.Equal(t, current.NativeFrontier, cold.NativeFrontier)
	require.Equal(t, current.Blocks, cold.Blocks)
	require.Equal(t, current.Bindings, cold.Bindings)
	require.Equal(t, current.Lineage, cold.Lineage)
	structuralStoreCaptureView(t, f, cold, committed.ChangeID)
	recovered, err := f.api.StructuralEditorGroupStatus(f.ctx, input)
	require.NoError(t, err)
	structuralStoreRecordReceipt(t, recovered, input)
	require.True(t, recovered.NativeRecordObserved)
	require.Equal(t, committed.ChangeID, recovered.ChangeID)
	require.Equal(t, committed.RawSHA256, recovered.RawSHA256)
	require.Equal(t, committed.PayloadSHA256, recovered.PayloadSHA256)
	require.Equal(t, committed.NativeRecordIDs, recovered.NativeRecordIDs)
	require.False(t, recovered.CandidateSemanticsCheckedAtAdmission,
		"stored reconciliation is not a fresh candidate preflight")
	repeated, err := f.api.CommitStructuralEditorGroup(f.ctx, input)
	require.NoError(t, err)
	require.True(t, reflect.DeepEqual(recovered, repeated))
	require.Equal(t, cold.NativeFrontier, f.read().NativeFrontier, "retry cannot append a replacement identity")
	epochStatus, err := f.api.StructuralEditorEpochStatus(f.ctx, f.epochInput)
	require.NoError(t, err)
	require.Equal(t, f.epoch.ChangeID, epochStatus.ChangeID)
	require.True(t, epochStatus.NativeRecordObserved)
	require.False(t, epochStatus.ProjectionQualified)
}

func TestStructuralEditorServiceRefusesWrongScopeAndWholeGroupWithoutEffects(t *testing.T) {
	f := newStructuralEditorStoreFixture(t, "actual-any-refusal")
	base := f.captureInput("actual-any-refusal-template")
	before := f.read()
	ordinary, err := editor.Get(f.ctx, f.sp, f.objectID, editor.Dataset, f.blockID)
	require.NoError(t, err)
	for _, mode := range []string{"unsupported-contract", "foreign-store", "wrong-projection", "stale-guard", "malformed-topology", "cancelled"} {
		t.Run(mode, func(t *testing.T) {
			input := structuralStoreCloneInput(t, base)
			input.Binding.OperationID = structuralStoreDigest("actual-any-refuse-" + mode)
			ctx := f.ctx
			switch mode {
			case "unsupported-contract":
				input.Contract = "unsupported-editor-contract"
			case "foreign-store":
				input.Binding.StoreID = strings.Repeat("e", 64)
			case "wrong-projection":
				input.ExpectedProjectionSHA256 = strings.Repeat("f", 64)
			case "stale-guard":
				input.Group.Guards[0].StateWriter = "stale-stable-native-writer"
			case "malformed-topology":
				field := structuralStoreField(t, input.Group.Guards[0], structuralStoreCell("nav", "pos"))
				input.Group.Writes = append(input.Group.Writes, space.StructuralEditorWrite{
					ID: f.blockID, Field: field.Name, Present: true, Value: structuralStoreString("")})
			case "cancelled":
				cancelled, cancel := context.WithCancel(ctx)
				cancel()
				ctx = cancelled
			}
			value, callErr := f.api.PrepareStructuralEditorGroup(ctx, input)
			require.Error(t, callErr)
			require.Nil(t, value)
			if mode == "unsupported-contract" {
				require.ErrorIs(t, callErr, space.ErrStructuralEditorProtocol)
			}
			if mode == "cancelled" {
				require.ErrorIs(t, callErr, context.Canceled)
			}
			if mode == "stale-guard" || mode == "malformed-topology" {
				var conflict *space.StructuralEditorConflict
				require.True(t, errors.As(callErr, &conflict), "the public bridge retains a typed native whole-group conflict")
				require.Equal(t, "conflict", conflict.Status)
				require.NotEmpty(t, conflict.Code)
				require.ErrorIs(t, callErr, space.ErrStructuralEditorRejected)
			}
			after := f.read()
			require.Equal(t, before.NativeFrontier, after.NativeFrontier)
			require.Equal(t, before.ProjectionSHA256, after.ProjectionSHA256)
			require.Equal(t, before.Blocks, after.Blocks)
			require.Equal(t, before.Bindings, after.Bindings)
			unchanged, err := editor.Get(f.ctx, f.sp, f.objectID, editor.Dataset, f.blockID)
			require.NoError(t, err)
			require.Equal(t, ordinary, unchanged)
			// Use the valid original contract and binding with this operation
			// to prove the refused call never reserved an alternative intent.
			lookup := structuralStoreCloneInput(t, base)
			lookup.Binding.OperationID = input.Binding.OperationID
			status, err := f.api.StructuralEditorGroupStatus(f.ctx, lookup)
			require.Error(t, err)
			require.Nil(t, status)
			require.EqualError(t, err, "migration intent: preparation not found",
				"a collision or other failure cannot stand in for an absent reservation")
		})
	}
}

func TestStructuralEditorServiceExactGuardsAndReceiptInverseSurviveColdStore(t *testing.T) {
	f := newStructuralEditorStoreFixture(t, "actual-any-inverse")
	input := f.captureInput("actual-any-capture-inverse")
	originalText := structuralStoreField(t, input.Group.Guards[0], structuralStoreCell("text"))
	first := f.commit(input)
	marked := f.read()
	structuralStoreCaptureView(t, f, marked, first.ChangeID)
	source := f.source("actual-any-exact-undo")
	guard := source.Source.Guards[0]
	currentText := structuralStoreField(t, guard, structuralStoreCell("text"))
	require.Equal(t, first.ChangeID, currentText.Writer,
		"guard field writer is the actual signed GROUP CID, not a peer-local order/apply sequence")
	require.True(t, bytes.Equal(input.Group.Writes[0].Value, currentText.Value))
	require.NotEqual(t, originalText.Writer, currentText.Writer)

	// A caller-owned copy may be edited freely; read again through the public
	// service to prove no returned cell/content byte aliases the actual cache.
	owned := structuralStoreCloneInput(t, structuralStoreInput(source, space.StructuralEditorGroup{
		Epoch: f.epoch.ChangeID, Kind: space.StructuralEditorUndo, InverseOf: first.ChangeID,
		Guards: source.Source.Guards,
		Writes: []space.StructuralEditorWrite{{ID: f.blockID, Field: originalText.Name,
			Present: originalText.Present, Value: bytes.Clone(originalText.Value)}},
		Moves: []space.StructuralEditorMove{{Marker: f.marker, BeforeWriter: first.ChangeID, Before: []string{f.blockID}}},
	}))
	source.Source.Guards[0].Fields[0].Name = "caller-corrupted-field"
	for i := range source.Source.Guards[0].Fields {
		if len(source.Source.Guards[0].Fields[i].Value) > 0 {
			source.Source.Guards[0].Fields[i].Value[0] ^= 0xff
		}
	}
	source.Source.Read.NativeFrontier[0] = "caller-corrupted-head"
	source.Source.Read.Blocks[0].CanonicalContent[0] ^= 0xff
	fresh, err := f.api.ReadStructuralEditorSource(f.ctx, space.StructuralEditorSourceRequest{
		Contract: space.StructuralEditorServiceContract, ObjectID: f.objectID,
		EpochCID: f.epoch.ChangeID, RowIDs: []string{f.blockID},
	})
	require.NoError(t, err)
	require.True(t, reflect.DeepEqual(owned.Group.Guards, fresh.Guards))
	require.Equal(t, marked.NativeFrontier, fresh.Read.NativeFrontier)
	require.Equal(t, marked.Blocks, fresh.Read.Blocks)

	second := f.commit(owned)
	retired := f.read()
	require.Equal(t, f.originalText, retired.Blocks[0].RawText)
	require.Equal(t, f.originalText, retired.Blocks[0].DisplayText)
	require.Empty(t, retired.Blocks[0].Marks)
	require.Equal(t, []string{f.marker}, retired.RetiredMarkers)
	require.Empty(t, retired.UnavailableMarkers)
	require.Len(t, retired.Bindings, 1)
	require.Equal(t, f.marker, retired.Bindings[0].Marker)
	require.Equal(t, second.ChangeID, retired.Bindings[0].Writer)
	require.Empty(t, retired.Bindings[0].Targets)

	f.close()
	f.open()
	coldRetired := f.read()
	require.Equal(t, retired.ProjectionSHA256, coldRetired.ProjectionSHA256)
	require.Equal(t, retired.Bindings, coldRetired.Bindings)
	redoSource := f.source("actual-any-exact-redo")
	// The first Undo's complete receipt is reconstructed from native history.
	// Redo targets the same row again; the exact receipt requires that target's
	// complete current guard even though the binding is presently retired.
	redoText := structuralStoreField(t, redoSource.Source.Guards[0], structuralStoreCell("text"))
	redo := structuralStoreInput(redoSource, space.StructuralEditorGroup{
		Epoch: f.epoch.ChangeID, Kind: space.StructuralEditorRedo, InverseOf: second.ChangeID,
		Guards: []space.StructuralEditorGuard{{
			ID: f.blockID, StateWriter: redoSource.Source.Guards[0].StateWriter, Whole: true,
			Fields: redoSource.Source.Guards[0].Fields,
		}},
		Writes: []space.StructuralEditorWrite{{ID: f.blockID, Field: redoText.Name, Present: true,
			Value: bytes.Clone(input.Group.Writes[0].Value)}},
		Moves: []space.StructuralEditorMove{{Marker: f.marker, BeforeWriter: second.ChangeID,
			After: []space.StructuralEditorTarget{{ID: f.blockID}}}},
	})
	third := f.commit(redo)
	active := f.read()
	structuralStoreCaptureView(t, f, active, third.ChangeID)
	require.Equal(t, marked.Blocks, active.Blocks)
	require.Equal(t, marked.Lineage, active.Lineage)

	reusedSource := f.source("actual-any-reused-undo-must-refuse")
	reused := structuralStoreInput(reusedSource, owned.Group)
	reused.Group.Guards = reusedSource.Source.Guards
	before := f.read()
	value, err := f.api.PrepareStructuralEditorGroup(f.ctx, reused)
	require.ErrorIs(t, err, space.ErrStructuralEditorRejected)
	require.Nil(t, value)
	var conflict *space.StructuralEditorConflict
	require.True(t, errors.As(err, &conflict))
	require.Equal(t, "inverse-does-not-match-receipt", conflict.Code)
	after := f.read()
	require.Equal(t, before.NativeFrontier, after.NativeFrontier)
	require.Equal(t, before.ProjectionSHA256, after.ProjectionSHA256)
}

func TestStructuralEditorServiceLegacyEditsCannotCorruptProtectedViewAndPermanentDeleteWins(t *testing.T) {
	f := newStructuralEditorStoreFixture(t, "actual-any-legacy-and-delete")
	input := f.captureInput("actual-any-mark-before-legacy")
	first := f.commit(input)
	marked := f.read()
	structuralStoreCaptureView(t, f, marked, first.ChangeID)
	oldText := "an actual ordinary unsupported post-epoch edit"
	encoded, err := json.Marshal(oldText)
	require.NoError(t, err)
	legacy, err := editor.Patch(f.ctx, f.sp, f.objectID, editor.Dataset, f.blockID, editor.PatchInput{
		Set: map[string]json.RawMessage{"text": encoded},
	})
	require.NoError(t, err)
	require.Empty(t, legacy.Rejections)
	rawView, err := editor.Get(f.ctx, f.sp, f.objectID, editor.Dataset, f.blockID)
	require.NoError(t, err)
	require.Equal(t, oldText, rawView.Text)
	protected := f.read()
	structuralStoreCaptureView(t, f, protected, first.ChangeID)
	require.Equal(t, marked.Blocks, protected.Blocks)
	require.Equal(t, marked.Bindings, protected.Bindings)
	require.NotEqual(t, marked.NativeFrontier, protected.NativeFrontier)
	unsupported := 0
	for _, outcome := range protected.Outcomes {
		if string(outcome.Code) == "unsupported-legacy-edit" {
			unsupported++
			require.Equal(t, "conflict", string(outcome.Status))
		}
	}
	require.Equal(t, 1, unsupported,
		"the real old edit remains raw history/conflict, never a mutation or empty certified new projection")

	deleted, err := editor.Delete(f.ctx, f.sp, f.objectID, editor.Dataset, f.blockID)
	require.NoError(t, err)
	require.Empty(t, deleted.Rejections)
	absent := f.read()
	require.Empty(t, absent.Blocks, "ordinary permanent native tombstones remain authoritative")
	require.Len(t, absent.Lineage, 1)
	require.Equal(t, f.blockID, absent.Lineage[0].ID)
	require.False(t, absent.Lineage[0].Active)
	require.True(t, absent.Lineage[0].PermanentlyDeleted)
	require.Len(t, absent.Bindings, 1)
	require.Equal(t, f.marker, absent.Bindings[0].Marker)
	require.Equal(t, first.ChangeID, absent.Bindings[0].Writer)
	require.Equal(t, []string{f.blockID}, absent.Bindings[0].Targets)
	require.Contains(t, absent.UnavailableMarkers, f.marker)
	require.NotContains(t, absent.RetiredMarkers, f.marker)
	guard, err := f.api.ReadStructuralEditorSource(f.ctx, space.StructuralEditorSourceRequest{
		Contract: space.StructuralEditorServiceContract, ObjectID: f.objectID, EpochCID: f.epoch.ChangeID,
		RowIDs: []string{f.blockID},
	})
	require.Error(t, err)
	require.Nil(t, guard)
	f.close()
	f.open()
	cold := f.read()
	require.Equal(t, absent.ProjectionSHA256, cold.ProjectionSHA256)
	require.Empty(t, cold.Blocks)
	require.Equal(t, absent.Lineage, cold.Lineage)
	require.Equal(t, absent.Bindings, cold.Bindings)
	require.Equal(t, absent.UnavailableMarkers, cold.UnavailableMarkers)
	require.False(t, cold.CurrentWriterLeaseGranted)
}
