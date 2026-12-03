package object

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/stretchr/testify/require"
	"strings"
	"testing"
	"unicode/utf16"
)

func TestStructuralEditorRichSourceSpliceAndClosedStyles(t *testing.T) {
	raw := "é e\u0301 🌱 **bold** [link](https://example.com)"
	prefix := "é e\u0301 🌱 "
	input := structural.CompleteRichInline{BlockID: "row", SourceInlineMarkdown: raw,
		SourceStartUTF16: len(utf16.Encode([]rune(prefix))), SourceLengthUTF16: 8, ReplacementInlineMarkdown: "*italic*"}
	got, err := structuralRichSplice(raw, input, "paragraph")
	require.NoError(t, err)
	require.Equal(t, prefix+"*italic* [link](https://example.com)", got)
	require.Equal(t, []byte(raw[:len(prefix)]), []byte(got[:len(prefix)]), "NFC/NFD and emoji prefix bytes must remain exact")
	for name, change := range map[string]func(*structural.CompleteRichInline){
		"source-drift": func(v *structural.CompleteRichInline) { v.SourceInlineMarkdown += "x" },
		"split-surrogate": func(v *structural.CompleteRichInline) {
			v.SourceStartUTF16 = len(utf16.Encode([]rune("é e\u0301 "))) + 1
			v.SourceLengthUTF16 = 0
		},
		"unknown-markup": func(v *structural.CompleteRichInline) { v.ReplacementInlineMarkdown = "<u>lost</u>" },
		"new-marker":     func(v *structural.CompleteRichInline) { v.ReplacementInlineMarkdown = "pinkha-anchor://v1/x/y/z" },
		"oversize":       func(v *structural.CompleteRichInline) { v.ReplacementInlineMarkdown = strings.Repeat("x", 65536) },
	} {
		t.Run(name, func(t *testing.T) {
			v := input
			change(&v)
			_, err := structuralRichSplice(raw, v, "paragraph")
			require.Error(t, err)
		})
	}
	markerRaw := "[label](pinkha-anchor://v1/c3BhY2U/b2JqZWN0/00000000-0000-0000-0000-000000000000)"
	_, err = structuralRichSplice(markerRaw, structural.CompleteRichInline{SourceInlineMarkdown: markerRaw, ReplacementInlineMarkdown: "outside"}, "paragraph")
	require.Error(t, err, "all existing reserved-marker blocks remain refused, even an outside insertion")
	unsupported := "<future>preserve</future>"
	_, err = structuralRichSplice(unsupported, structural.CompleteRichInline{SourceInlineMarkdown: unsupported, ReplacementInlineMarkdown: ""}, "paragraph")
	require.Error(t, err)
	got, err = structuralRichSplice(unsupported, structural.CompleteRichInline{SourceInlineMarkdown: unsupported, SourceStartUTF16: len(unsupported), ReplacementInlineMarkdown: "\ncode"}, "code")
	require.NoError(t, err)
	require.Equal(t, unsupported+"\ncode", got)
	for _, raw := range []string{"null", "7", "1.5", "\"1\""} {
		require.Error(t, structuralRichStyleValue("level", json.RawMessage(raw), false))
	}
	require.Error(t, structuralRichStyleValue("unknown", json.RawMessage("null"), true))
	require.Error(t, structuralRichStyleValue("pinkhaTextAlignment", json.RawMessage(`"leading"`), false))
	require.NoError(t, structuralRichStyleValue("pinkhaTextAlignment", json.RawMessage(`"right"`), false))
	row := structural.Row{ID: "row", Fields: map[string]structural.Field{
		structuralRichField("object", "style"):          {Present: true, Value: (&anyenc.Arena{}).NewObject().MarshalTo(nil)},
		structuralRichField("value", "style", "level"):  {Present: true, Value: (&anyenc.Arena{}).NewNumberInt(2).MarshalTo(nil)},
		structuralRichField("value", "style", "opaque"): {Present: true, Value: (&anyenc.Arena{}).NewString("e\u0301").MarshalTo(nil)},
	}}
	before, _ := json.Marshal(row)
	_, err = structuralRichStyleWrites(row, "paragraph", map[string]json.RawMessage{}, crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	require.Error(t, err, "type conversion cannot silently drop incompatible old level")
	writes, err := structuralRichStyleWrites(row, "paragraph", map[string]json.RawMessage{"level": json.RawMessage("null")}, crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	require.NoError(t, err)
	require.Len(t, writes, 1)
	require.False(t, writes[0].Present)
	after, _ := json.Marshal(row)
	require.Equal(t, before, after, "patching DATA never mutates captured cells")
	malformed := structural.Row{ID: "row", Fields: map[string]structural.Field{
		structuralRichField("object", "style"):                    {Present: true, Value: (&anyenc.Arena{}).NewObject().MarshalTo(nil)},
		structuralRichField("object", "style", "level"):           {Present: true, Value: (&anyenc.Arena{}).NewObject().MarshalTo(nil)},
		structuralRichField("value", "style", "level", "unknown"): {Present: true, Value: (&anyenc.Arena{}).NewString("retain").MarshalTo(nil)},
	}}
	_, err = structuralRichStyleWrites(malformed, "heading", map[string]json.RawMessage{"pinkhaTextAlignment": json.RawMessage(`"right"`)}, crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	require.Error(t, err, "known scalar shape must be valid even when a different style key is patched")
	op := structural.CompleteRichOperation{Kind: "remove", Remove: &structural.CompleteRichRemove{BlockID: "row"}}
	owned, intent, err := OwnStructuralEditorRichOperation(op)
	require.NoError(t, err)
	op.Remove.BlockID = "other"
	require.Equal(t, "row", owned.Remove.BlockID)
	decoded, err := structuralRichIntentOperation(intent)
	require.NoError(t, err)
	require.Equal(t, owned, decoded)
	owned.Inline = &input
	_, _, err = OwnStructuralEditorRichOperation(owned)
	require.Error(t, err)
}

func richNativeRequest(t *testing.T, f *activationNativeFixture, epoch, label string, op structural.CompleteRichOperation) StructuralEditorGroupRequest {
	t.Helper()
	read := torahNativeRead(t, f, epoch).Editor
	source, err := f.obj.CaptureStructuralEditorRichSource(f.ctx, epoch, read.ProjectionSHA256, read.NativeFrontier, op,
		DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	require.NoError(t, err)
	id := f.journal.Identity()
	request := StructuralEditorGroupRequest{Binding: migrationintent.StructuralEditorGroupBinding{StoreID: id.StoreID, AccountID: id.AccountID, SpaceID: id.SpaceID, ObjectID: f.obj.Id(), OperationID: migrationintent.Digest([]byte(label))},
		EpochCID: epoch, SeedActivationCID: read.SeedActivationCID, ExpectedSeedSHA256: read.SeedSHA256, ExpectedProjectionSHA256: read.ProjectionSHA256,
		ExpectedNativeParents: append([]string(nil), read.NativeFrontier...), Group: source.Group,
		HistoryLimits: DefaultStructuralHistoryLimits(), SeedLimits: crdt.DefaultStructuralSeedLimits(), Limits: structural.DefaultLimits()}
	request, err = OwnStructuralEditorRichGroupRequest(request, op)
	require.NoError(t, err)
	return request
}

func TestStructuralEditorRichNativeAdmissionAndLineage(t *testing.T) {
	f := newTorahQuoteNativeFixture(t)
	epoch := torahNativeEpoch(t, f, t.Name())
	read := torahNativeRead(t, f, epoch).Editor
	_, err := f.obj.CaptureStructuralEditorRichSource(f.ctx, epoch, read.ProjectionSHA256, read.NativeFrontier,
		structural.CompleteRichOperation{Kind: "remove", Remove: &structural.CompleteRichRemove{BlockID: f.seedRecordID}}, DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	require.Error(t, err, "last block cannot be removed without a root insertion variant")
	quote := torahNativeCapture(t, f, torahNativeCaptureInput(t, f, epoch, "rich-native-quote"))
	storedQuote := torahNativeCommit(t, f, torahNativeRequest(t, f, quote))
	_, _, quoteID, ok := storedQuote.TorahQuoteRecordEvidence()
	require.True(t, ok)
	before := torahNativeRead(t, f, epoch)
	raw := before.Editor.Blocks[0].RawText
	op := structural.CompleteRichOperation{Kind: "set-inline", Inline: &structural.CompleteRichInline{BlockID: f.seedRecordID, SourceInlineMarkdown: raw, SourceStartUTF16: len(utf16.Encode([]rune(raw))), ReplacementInlineMarkdown: " **bold**"}}
	request := richNativeRequest(t, f, epoch, "rich-native-guarded", op)
	appends := f.storage.appends
	for name, change := range map[string]func(*StructuralEditorGroupRequest){
		"forged-extra-field": func(r *StructuralEditorGroupRequest) {
			r.Group.Writes = append(r.Group.Writes, structural.Write{ID: f.seedRecordID, Field: structuralRichField("value", "unknownFixtureField", "retain"), Present: true, Value: (&anyenc.Arena{}).NewFalse().MarshalTo(nil)})
		},
		"forged-position": func(r *StructuralEditorGroupRequest) {
			r.Group.Writes = append(r.Group.Writes, structural.Write{ID: f.seedRecordID, Field: structuralRichField("value", "nav", "pos"), Present: true, Value: (&anyenc.Arena{}).NewString("forged").MarshalTo(nil)})
		},
		"changed-projection": func(r *StructuralEditorGroupRequest) {
			r.ExpectedProjectionSHA256 = migrationintent.Digest([]byte("different"))
		},
		"future-bound": func(r *StructuralEditorGroupRequest) { r.HistoryLimits.Nodes = f.obj.Tree().Len() },
	} {
		t.Run(name, func(t *testing.T) {
			bad := request
			body, e := json.Marshal(request.Group)
			require.NoError(t, e)
			require.NoError(t, json.Unmarshal(body, &bad.Group))
			change(&bad)
			value, e := f.obj.PrepareStructuralEditorGroup(f.ctx, f.journal, bad)
			require.Error(t, e)
			require.Nil(t, value)
			_, e = f.journal.LoadStructuralEditorRich(f.ctx, request.Binding)
			require.ErrorIs(t, e, migrationintent.ErrNotFound)
			require.Equal(t, appends, f.storage.appends)
		})
	}
	// Original current-owner gate remains mandatory before any reservation.
	f.gateError = errors.New("original owner gate refuses")
	_, err = f.obj.PrepareStructuralEditorGroup(f.ctx, f.journal, request)
	require.ErrorIs(t, err, f.gateError)
	f.gateError = nil
	cancelled, cancel := context.WithCancel(f.ctx)
	cancel()
	_, err = f.obj.PrepareStructuralEditorGroup(cancelled, f.journal, request)
	require.ErrorIs(t, err, context.Canceled)
	for _, protected := range []structural.CompleteRichOperation{
		{Kind: "remove", Remove: &structural.CompleteRichRemove{BlockID: quoteID}},
		{Kind: "move", Move: &structural.CompleteRichMove{BlockID: quoteID, TargetID: f.seedRecordID, Placement: "before"}},
		{Kind: "set-style", Style: &structural.CompleteRichStyle{BlockID: quoteID, Patch: map[string]json.RawMessage{"pinkhaTextAlignment": json.RawMessage(`"right"`)}}},
	} {
		_, err = f.obj.CaptureStructuralEditorRichSource(f.ctx, epoch, before.Editor.ProjectionSHA256, before.Editor.NativeFrontier, protected, DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
		require.Error(t, err)
	}
	prepared, err := f.obj.PrepareStructuralEditorGroup(f.ctx, f.journal, request)
	require.NoError(t, err)
	stored, err := f.obj.CommitStructuralEditorGroup(f.ctx, f.journal, request)
	require.NoError(t, err)
	require.Equal(t, prepared.ChangeID, stored.ChangeID)
	require.True(t, stored.CompleteRichRecordEvidence())
	after := torahNativeRead(t, f, epoch)
	require.Equal(t, before.Effects, after.Effects)
	require.Equal(t, raw+" **bold**", after.Editor.Blocks[0].RawText)
	old := completeNativeRequest(t, f, epoch, "legacy-still-refuses-rich", f.seedRecordID, []string{f.seedRecordID})
	old.grammar = completeWindowEditorGroup
	_, err = f.obj.PrepareStructuralEditorGroup(f.ctx, f.journal, old)
	require.ErrorIs(t, err, ErrStructuralEditorCompleteUnsupported)
	status, err := f.obj.StructuralEditorGroupStatus(f.ctx, f.journal, request)
	require.NoError(t, err)
	require.Equal(t, stored.ChangeID, status.ChangeID)
	replay, err := f.obj.CommitStructuralEditorGroup(f.ctx, f.journal, request)
	require.NoError(t, err)
	require.Equal(t, stored.ChangeID, replay.ChangeID)
	require.Equal(t, appends+1, f.storage.appends)
	for _, block := range after.Editor.Blocks {
		if block.ID == quoteID {
			for _, previous := range before.Editor.Blocks {
				if previous.ID == quoteID {
					require.True(t, bytes.Equal(previous.CanonicalContent, block.CanonicalContent))
				}
			}
		}
	}
}

// New style-object/parent-shape edges only; this does not replay the lifecycle
// or the source-splice selectors that have their own retained results.
func TestStructuralEditorRichStyleObjectAndParentEdges(t *testing.T) {
	styleObject := structuralRichField("object", "style")
	row := structural.Row{ID: "row", StateWriter: "seed", Active: true, Fields: map[string]structural.Field{
		styleObject:                            {Present: false, Writer: "old-style-removal"},
		structuralRichField("value", "opaque"): {Present: true, Value: (&anyenc.Arena{}).NewString("retain").MarshalTo(nil), Writer: "seed"},
	}}
	before, err := json.Marshal(row)
	require.NoError(t, err)
	writes, err := structuralRichStyleWrites(row, "heading", map[string]json.RawMessage{"level": json.RawMessage("2")}, crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	require.NoError(t, err)
	require.Len(t, writes, 2)
	foundObject := false
	for _, write := range writes {
		if write.Field == styleObject {
			foundObject = true
			require.True(t, write.Present)
			value, err := structuralEditorCellValue(write.Value, "object", crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
			require.NoError(t, err)
			require.Equal(t, anyenc.TypeObject, value.Type())
		}
	}
	require.True(t, foundObject, "an absent object cell must be restored explicitly before adding its known style leaf")
	after, err := json.Marshal(row)
	require.NoError(t, err)
	require.Equal(t, before, after)
	for _, kind := range []string{"table", "file", "future-parent", "divider"} {
		target := structuralNativeEditorBlock{ID: "target", Type: kind}
		for _, placement := range []string{"first-child", "last-child"} {
			_, _, err := structuralRichPosition([]structuralNativeEditorBlock{target}, target, placement, "")
			require.Error(t, err, "rich text insertion must not gain unknown/table/file parent editing authority")
		}
	}
}
