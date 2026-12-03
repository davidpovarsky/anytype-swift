package migrationnative

import (
	"bytes"
	"encoding/json"
	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/stretchr/testify/require"
	"testing"
	"unicode/utf16"
)

func richStoreService(t *testing.T, f *structuralEditorStoreFixture) space.StructuralEditorCompleteRichService {
	t.Helper()
	value, ok := f.sp.Objects().(space.StructuralEditorCompleteRichService)
	require.True(t, ok)
	return value
}

func richStoreCapture(t *testing.T, f *structuralEditorStoreFixture, label string, op space.StructuralEditorRichOperation) *space.StructuralEditorRichProposal {
	t.Helper()
	read := torahStoreRead(t, f).Editor
	input := space.StructuralEditorRichCapture{Contract: space.StructuralEditorCompleteRichContract, ObjectID: f.objectID, EpochCID: f.epoch.ChangeID,
		OperationID: structuralStoreDigest(label), ExpectedProjectionSHA256: read.ProjectionSHA256, ExpectedNativeParents: read.NativeFrontier, Operation: op}
	value, err := richStoreService(t, f).CaptureStructuralEditorRich(f.ctx, input)
	require.NoError(t, err)
	require.NotNil(t, value)
	require.Equal(t, input, value.Request)
	require.Equal(t, input.Operation, value.Input.Operation)
	require.Equal(t, space.StructuralEditorCompleteRichContract, value.Input.Contract)
	require.True(t, value.CurrentStoreWriterCheckedAtCapture)
	require.False(t, value.CurrentWriterLeaseGranted)
	return value
}

func richStoreCommit(t *testing.T, f *structuralEditorStoreFixture, input space.StructuralEditorRichGroupInput) *space.StructuralEditorGroupReceipt {
	t.Helper()
	service := richStoreService(t, f)
	before := torahStoreSharedRead(t, torahStoreRead(t, f))
	prepared, err := service.PrepareStructuralEditorRichGroup(f.ctx, input)
	require.NoError(t, err)
	require.False(t, prepared.Record.NativeRecordObserved)
	require.Equal(t, before, torahStoreSharedRead(t, torahStoreRead(t, f)))
	stored, err := service.CommitStructuralEditorRichGroup(f.ctx, input)
	require.NoError(t, err)
	require.Equal(t, prepared.Record.ChangeID, stored.Record.ChangeID)
	require.Equal(t, prepared.Record.RawSHA256, stored.Record.RawSHA256)
	require.True(t, stored.Record.NativeRecordObserved)
	require.False(t, stored.Record.ProjectionQualified)
	require.False(t, stored.Record.CurrentWriterLeaseGranted)
	require.False(t, stored.Record.GlobalConflictAcceptanceFinal)
	return stored.Record
}

func richStoreUnchangedExcept(t *testing.T, before, after []byte, allowed ...string) {
	t.Helper()
	a, err := (&anyenc.Parser{}).Parse(before)
	require.NoError(t, err)
	b, err := (&anyenc.Parser{}).Parse(after)
	require.NoError(t, err)
	aa, err := a.Object()
	require.NoError(t, err)
	bb, err := b.Object()
	require.NoError(t, err)
	require.Equal(t, aa.Len(), bb.Len())
	aa.Visit(func(key []byte, value *anyenc.Value) {
		for _, name := range allowed {
			if string(key) == name {
				return
			}
		}
		other := b.Get(string(key))
		require.NotNil(t, other)
		require.Equal(t, value.MarshalTo(nil), other.MarshalTo(nil))
	})
}

// New rich selector only. It uses the original actual ANY Store/SDK catalog,
// original two managed root authorities, journal and complete quote worker.
// It is not Apple/HTTP/UI/P2P or activation acceptance.
func TestStructuralEditorRichActualANYStoreLifecycle(t *testing.T) {
	for _, authority := range []string{"creation-v2", "source-v1"} {
		t.Run(authority, func(t *testing.T) {
			var f *structuralEditorStoreFixture
			if authority == "creation-v2" {
				f, _ = managedStructuralStorePlain(t)
			} else {
				f, _, _ = sourceStructuralActualStore(t)
			}
			f.epochInput = managedStructuralStoreSeed(t, f, "rich-"+authority)
			_, err := f.api.PrepareStructuralEditorEpoch(f.ctx, f.epochInput)
			require.NoError(t, err)
			f.epoch, err = f.api.CommitStructuralEditorEpoch(f.ctx, f.epochInput)
			require.NoError(t, err)
			read := torahStoreRead(t, f).Editor
			request := torahStoreCapture(t, f, read, "rich-quote-"+authority, space.TorahQuoteAfterLastVisible, space.TorahQuoteDirectionNatural, space.TorahQuoteOtzariaActionRef)
			quoteCapture, err := torahStoreService(t, f).CaptureTorahQuoteInsertion(f.ctx, request)
			require.NoError(t, err)
			quoteInput := torahStoreInput(t, quoteCapture)
			_, err = torahStoreService(t, f).PrepareTorahQuoteInsertion(f.ctx, quoteInput)
			require.NoError(t, err)
			quoteStored, err := torahStoreService(t, f).CommitTorahQuoteInsertion(f.ctx, quoteInput)
			require.NoError(t, err)
			quoteReceipt := torahStoreReceipt(t, quoteStored, quoteInput, true)
			window := torahStoreRead(t, f)
			effects := window.Effects
			original := torahStoreBlock(t, window.Editor, f.blockID)
			proposal := richStoreCapture(t, f, "rich-inline-"+authority, space.StructuralEditorRichOperation{Kind: "set-inline", Inline: &space.StructuralEditorRichInline{
				BlockID: f.blockID, SourceInlineMarkdown: original.RawText, SourceStartUTF16: len(utf16.Encode([]rune(original.RawText))), ReplacementInlineMarkdown: " **מודגש** *e\u0301* ~~x~~ `raw` [link](https://example.com)"}})
			service := richStoreService(t, f)
			prepared, err := service.PrepareStructuralEditorRichGroup(f.ctx, proposal.Input)
			require.NoError(t, err)
			_, err = completeStoreService(t, f).PrepareStructuralEditorCompleteGroup(f.ctx, space.StructuralEditorCompleteGroupInput{Contract: space.StructuralEditorCompleteWindowContract, Input: proposal.Input.Input})
			require.Error(t, err)
			_, err = f.api.PrepareStructuralEditorGroup(f.ctx, proposal.Input.Input)
			require.Error(t, err)
			frozen, err := json.Marshal(proposal.Input)
			require.NoError(t, err)
			f.close()
			f.open()
			service = richStoreService(t, f)
			var same space.StructuralEditorRichGroupInput
			require.NoError(t, json.Unmarshal(frozen, &same))
			status, err := service.StructuralEditorRichGroupStatus(f.ctx, same)
			require.NoError(t, err)
			require.Equal(t, prepared.Record.ChangeID, status.Record.ChangeID)
			stored, err := service.CommitStructuralEditorRichGroup(f.ctx, same)
			require.NoError(t, err)
			require.Equal(t, prepared.Record.ChangeID, stored.Record.ChangeID)
			window = torahStoreRead(t, f)
			require.Equal(t, effects, window.Effects)
			after := torahStoreBlock(t, window.Editor, f.blockID)
			require.Equal(t, original.RawText+proposal.Input.Operation.Inline.ReplacementInlineMarkdown, after.RawText)
			completeOnlyTextChanged(t, original.CanonicalContent, after.CanonicalContent)
			stale, err := service.CaptureStructuralEditorRich(f.ctx, proposal.Request)
			require.Error(t, err)
			require.Nil(t, stale)
			beforeReplay := torahStoreSharedRead(t, window)
			f.close()
			f.open()
			service = richStoreService(t, f)
			status, err = service.StructuralEditorRichGroupStatus(f.ctx, same)
			require.NoError(t, err)
			require.Equal(t, stored.Record.ChangeID, status.Record.ChangeID)
			replay, err := service.CommitStructuralEditorRichGroup(f.ctx, same)
			require.NoError(t, err)
			require.Equal(t, stored.Record.ChangeID, replay.Record.ChangeID)
			require.Equal(t, beforeReplay, torahStoreSharedRead(t, torahStoreRead(t, f)), "stored replay must not rebase/reconstruct against the advanced projection")
			changed := same
			op := *same.Operation.Inline
			op.ReplacementInlineMarkdown += "different"
			changed.Operation.Inline = &op
			_, err = service.StructuralEditorRichGroupStatus(f.ctx, changed)
			require.Error(t, err, "same operation ID binds the full original operation even after append")
			_, err = service.CommitStructuralEditorRichGroup(f.ctx, changed)
			require.Error(t, err)
			require.Equal(t, beforeReplay, torahStoreSharedRead(t, torahStoreRead(t, f)))

			heading := "heading"
			styled := richStoreCapture(t, f, "rich-style-"+authority, space.StructuralEditorRichOperation{Kind: "set-style", Style: &space.StructuralEditorRichStyle{BlockID: f.blockID, Type: &heading,
				Patch: map[string]json.RawMessage{"level": json.RawMessage("2"), "pinkhaWritingDirection": json.RawMessage(`"rightToLeft"`), "pinkhaTextAlignment": json.RawMessage(`"right"`), "pinkhaAlignmentWasExplicit": json.RawMessage("true")}}})
			richStoreCommit(t, f, styled.Input)
			window = torahStoreRead(t, f)
			h := torahStoreBlock(t, window.Editor, f.blockID)
			require.Equal(t, "heading", h.Type)
			richStoreUnchangedExcept(t, after.CanonicalContent, h.CanonicalContent, "type", "style")
			a, err := (&anyenc.Parser{}).Parse(after.CanonicalContent)
			require.NoError(t, err)
			b, err := (&anyenc.Parser{}).Parse(h.CanonicalContent)
			require.NoError(t, err)
			require.Equal(t, a.Get("style", "fixture").MarshalTo(nil), b.Get("style", "fixture").MarshalTo(nil), "unknown nested style bytes are not rewritten")
			paragraph := "paragraph"
			back := richStoreCapture(t, f, "rich-style-back-"+authority, space.StructuralEditorRichOperation{Kind: "set-style", Style: &space.StructuralEditorRichStyle{BlockID: f.blockID, Type: &paragraph, Patch: map[string]json.RawMessage{"level": json.RawMessage("null")}}})
			richStoreCommit(t, f, back.Input)
			child := richStoreCapture(t, f, "rich-child-"+authority, space.StructuralEditorRichOperation{Kind: "insert", Insert: &space.StructuralEditorRichInsert{TargetID: f.blockID, Placement: "first-child", Type: "paragraph", InlineMarkdown: "child **raw**", Style: map[string]json.RawMessage{}}})
			require.NotNil(t, child.FocusBirth)
			require.Equal(t, 0, *child.FocusBirth)
			require.Empty(t, child.FocusID)
			childRecord := richStoreCommit(t, f, child.Input)
			require.Len(t, childRecord.NativeRecordIDs, 2)
			childID := childRecord.NativeRecordIDs[1]
			window = torahStoreRead(t, f)
			childBefore := torahStoreBlock(t, window.Editor, childID)
			require.Equal(t, f.blockID, childBefore.ParentID)
			for _, refused := range []space.StructuralEditorRichOperation{
				{Kind: "remove", Remove: &space.StructuralEditorRichRemove{BlockID: f.blockID}},
				{Kind: "move", Move: &space.StructuralEditorRichMove{BlockID: f.blockID, TargetID: childID, Placement: "first-child"}},
				{Kind: "remove", Remove: &space.StructuralEditorRichRemove{BlockID: quoteReceipt.FinalBlockID}},
				{Kind: "insert", Insert: &space.StructuralEditorRichInsert{TargetID: "foreign-object-row", Placement: "after", Type: "paragraph", Style: map[string]json.RawMessage{}}},
			} {
				_, err = service.CaptureStructuralEditorRich(f.ctx, space.StructuralEditorRichCapture{Contract: space.StructuralEditorCompleteRichContract, ObjectID: f.objectID, EpochCID: f.epoch.ChangeID, OperationID: structuralStoreDigest("refuse-" + refused.Kind + authority), ExpectedProjectionSHA256: window.Editor.ProjectionSHA256, ExpectedNativeParents: window.Editor.NativeFrontier, Operation: refused})
				require.Error(t, err)
			}
			move := richStoreCapture(t, f, "rich-move-"+authority, space.StructuralEditorRichOperation{Kind: "move", Move: &space.StructuralEditorRichMove{BlockID: childID, TargetID: quoteReceipt.FinalBlockID, Placement: "after"}})
			richStoreCommit(t, f, move.Input)
			window = torahStoreRead(t, f)
			moved := torahStoreBlock(t, window.Editor, childID)
			require.Empty(t, moved.ParentID)
			richStoreUnchangedExcept(t, childBefore.CanonicalContent, moved.CanonicalContent, "nav")
			remove := richStoreCapture(t, f, "rich-remove-"+authority, space.StructuralEditorRichOperation{Kind: "remove", Remove: &space.StructuralEditorRichRemove{BlockID: childID}})
			richStoreCommit(t, f, remove.Input)
			window = torahStoreRead(t, f)
			require.Len(t, window.Editor.Blocks, 2)
			require.Equal(t, effects, window.Effects)
			// Every admitted kind is created through the native birth/position path.
			for _, kind := range []string{"paragraph", "heading", "list_item", "check_list_item", "quote", "code", "divider"} {
				styles := map[string]json.RawMessage{}
				switch kind {
				case "heading":
					styles["level"] = json.RawMessage("3")
				case "list_item":
					styles["ordered"] = json.RawMessage("true")
					styles["number"] = json.RawMessage("4")
				case "check_list_item":
					styles["checked"] = json.RawMessage("true")
				case "code":
					styles["lang"] = json.RawMessage(`"go"`)
				}
				text := "kind e\u0301 🧭"
				if kind == "divider" {
					text = ""
				}
				insert := richStoreCapture(t, f, "rich-kind-"+kind+authority, space.StructuralEditorRichOperation{Kind: "insert", Insert: &space.StructuralEditorRichInsert{TargetID: f.blockID, Placement: "after", Type: kind, InlineMarkdown: text, Style: styles}})
				r := richStoreCommit(t, f, insert.Input)
				require.Len(t, r.NativeRecordIDs, 2)
				current := torahStoreRead(t, f)
				actual := torahStoreBlock(t, current.Editor, r.NativeRecordIDs[1])
				require.Equal(t, kind, actual.Type)
				require.Equal(t, text, actual.RawText)
				del := richStoreCapture(t, f, "rich-kind-remove-"+kind+authority, space.StructuralEditorRichOperation{Kind: "remove", Remove: &space.StructuralEditorRichRemove{BlockID: actual.ID}})
				richStoreCommit(t, f, del.Input)
			}
			window = torahStoreRead(t, f)
			require.Equal(t, effects, window.Effects)
			require.Len(t, window.Editor.Blocks, 2)
			quoteBefore := torahStoreBlock(t, window.Editor, quoteReceipt.FinalBlockID)
			q := richStoreCapture(t, f, "rich-quote-body-"+authority, space.StructuralEditorRichOperation{Kind: "set-inline", Inline: &space.StructuralEditorRichInline{BlockID: quoteBefore.ID, SourceInlineMarkdown: quoteBefore.RawText, SourceStartUTF16: len(utf16.Encode([]rune(quoteBefore.RawText))), ReplacementInlineMarkdown: " **body**"}})
			richStoreCommit(t, f, q.Input)
			window = torahStoreRead(t, f)
			require.Equal(t, effects, window.Effects)
			quoteAfter := torahStoreBlock(t, window.Editor, quoteBefore.ID)
			require.Equal(t, quoteBefore.OriginID, quoteAfter.OriginID)
			require.Equal(t, quoteBefore.BirthCID, quoteAfter.BirthCID)
			require.Equal(t, quoteBefore.StateWriter, quoteAfter.StateWriter)
			completeOnlyTextChanged(t, quoteBefore.CanonicalContent, quoteAfter.CanonicalContent)
			require.True(t, bytes.HasPrefix([]byte(quoteAfter.RawText), []byte(quoteBefore.RawText)))
			f.close()
		})
	}
}
