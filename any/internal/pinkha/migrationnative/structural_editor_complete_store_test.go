package migrationnative

import (
	"bytes"
	"encoding/json"
	"testing"
	"unicode/utf16"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/editor"
	"github.com/stretchr/testify/require"
)

func completeStoreService(t *testing.T, f *structuralEditorStoreFixture) space.StructuralEditorCompleteService {
	t.Helper()
	service, ok := f.sp.Objects().(space.StructuralEditorCompleteService)
	require.True(t, ok)
	return service
}

func completeStoreProposal(t *testing.T, f *structuralEditorStoreFixture, request editor.StructuralKeyboardRequest) *editor.StructuralKeyboardCompleteProposal {
	t.Helper()
	value, err := editor.CaptureStructuralCompleteKeyboard(f.ctx, completeStoreService(t, f), editor.StructuralKeyboardCompleteRequest{
		Contract: space.StructuralEditorCompleteWindowContract, Request: request})
	require.NoError(t, err)
	require.NotNil(t, value)
	require.Equal(t, request, value.Request.Request)
	require.Equal(t, space.StructuralEditorCompleteWindowContract, value.Input.Contract)
	require.Equal(t, space.StructuralEditorServiceContract, value.Input.Input.Contract)
	require.True(t, value.CurrentStoreWriterCheckedAtCapture)
	require.False(t, value.CurrentWriterLeaseGranted)
	return value
}

func completeStoreCommit(t *testing.T, f *structuralEditorStoreFixture, input space.StructuralEditorCompleteGroupInput, vectors *completeStoreVectorCase) *space.StructuralEditorGroupReceipt {
	t.Helper()
	service := completeStoreService(t, f)
	before := torahStoreSharedRead(t, torahStoreRead(t, f))
	prepared, err := service.PrepareStructuralEditorCompleteGroup(f.ctx, input)
	require.NoError(t, err)
	require.NotNil(t, prepared)
	require.Equal(t, space.StructuralEditorCompleteWindowContract, prepared.Contract)
	require.False(t, prepared.Record.NativeRecordObserved)
	require.Equal(t, "pinkha-structural-editor-v2", prepared.Record.Grammar)
	require.Equal(t, before, torahStoreSharedRead(t, torahStoreRead(t, f)))
	vectors.capture(t, "prepared", prepared)
	stored, err := service.CommitStructuralEditorCompleteGroup(f.ctx, input)
	require.NoError(t, err)
	require.True(t, stored.Record.NativeRecordObserved)
	require.Equal(t, prepared.Record.ChangeID, stored.Record.ChangeID)
	require.Equal(t, prepared.Record.RawSHA256, stored.Record.RawSHA256)
	require.False(t, stored.Record.ProjectionQualified)
	require.False(t, stored.Record.CurrentWriterLeaseGranted)
	require.False(t, stored.Record.GlobalConflictAcceptanceFinal)
	vectors.capture(t, "stored", stored)
	return stored.Record
}

// Compare every original top-level canonical value except the one text field.
// Original anyenc owns decoding; no reduced row DTO can hide unknown content.
func completeOnlyTextChanged(t *testing.T, before, after []byte) {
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
		if bytes.Equal(key, []byte("text")) {
			return
		}
		other := b.Get(string(key))
		require.NotNil(t, other)
		require.Equal(t, value.MarshalTo(nil), other.MarshalTo(nil), "unrelated native field bytes must survive")
	})
}

// Actual original ANY Store/SDK, both managed root authorities, same native
// journal and same complete read. This is not an HTTP/UI/P2P acceptance claim.
func TestStructuralEditorCompleteActualANYStoreEditingAfterQuote(t *testing.T) {
	vectors := newCompleteStoreVectors(t)
	for _, kind := range []string{"creation-v2", "source-v1"} {
		t.Run(kind, func(t *testing.T) {
			var f *structuralEditorStoreFixture
			if kind == "creation-v2" {
				f, _ = managedStructuralStorePlain(t)
			} else {
				f, _, _ = sourceStructuralActualStore(t)
			}
			// Check the same final owner close before the fixture's existing
			// cleanup. The parent exporter runs only after both subtests and
			// all their cleanup have completed without a failure.
			t.Cleanup(func() {
				if f.sdk != nil {
					owner := f.sdk
					f.sdk = nil
					require.NoError(t, owner.Close())
				}
			})
			caseVectors := vectors.newCase(t, kind)
			f.epochInput = managedStructuralStoreSeed(t, f, "complete-"+kind)
			_, err := f.api.PrepareStructuralEditorEpoch(f.ctx, f.epochInput)
			require.NoError(t, err)
			f.epoch, err = f.api.CommitStructuralEditorEpoch(f.ctx, f.epochInput)
			require.NoError(t, err)
			original := f.read()
			firstCapture, err := completeStoreService(t, f).CaptureStructuralEditorCompletePreparation(f.ctx, space.StructuralEditorCompleteCapture{
				Contract: space.StructuralEditorCompleteWindowContract, ObjectID: f.objectID, EpochCID: f.epoch.ChangeID,
				OperationID: structuralStoreDigest("complete-before-quote-" + kind), RowIDs: []string{f.blockID}})
			require.NoError(t, err)
			require.Empty(t, firstCapture.Window.Effects)
			require.Equal(t, original.ProjectionSHA256, firstCapture.Window.Editor.ProjectionSHA256)
			require.Equal(t, original.Blocks, firstCapture.Window.Editor.Blocks)

			quoteRequest := torahStoreCapture(t, f, original, "complete-source-"+kind, space.TorahQuoteAfterLastVisible,
				space.TorahQuoteDirectionNatural, space.TorahQuoteOtzariaActionRef)
			// Plain literal input: original escapeLiteral leaves these bytes exact.
			quoteRequest.QuoteUTF8 = []byte("מקור 🧭 e\u0301")
			quoteRequest.QuoteInlineUTF8 = bytes.Clone(quoteRequest.QuoteUTF8)
			quoteService := torahStoreService(t, f)
			capture, err := quoteService.CaptureTorahQuoteInsertion(f.ctx, quoteRequest)
			require.NoError(t, err)
			quoteInput := torahStoreInput(t, capture)
			_, err = quoteService.PrepareTorahQuoteInsertion(f.ctx, quoteInput)
			require.NoError(t, err)
			quoteStored, err := quoteService.CommitTorahQuoteInsertion(f.ctx, quoteInput)
			require.NoError(t, err)
			quoteReceipt := torahStoreReceipt(t, quoteStored, quoteInput, true)
			window := torahStoreRead(t, f)
			require.Len(t, window.Effects, 1)
			retainedEffects := window.Effects
			_, err = f.api.ReadStructuralEditor(f.ctx, space.StructuralEditorReadRequest{Contract: space.StructuralEditorServiceContract,
				ObjectID: f.objectID, EpochCID: f.epoch.ChangeID})
			require.Error(t, err, "old v2 read must continue refusing a compound frontier")

			paragraphBefore := torahStoreBlock(t, window.Editor, f.blockID)
			edit := completeStoreProposal(t, f, structuralKeyboardRequestFor(t, f, window.Editor, f.blockID,
				"edit", paragraphBefore.RawText+" נוסף", 0, 0, "complete-paragraph-"+kind))
			service := completeStoreService(t, f)
			prepared, err := service.PrepareStructuralEditorCompleteGroup(f.ctx, edit.Input)
			require.NoError(t, err)
			frozen, err := json.Marshal(edit.Input)
			require.NoError(t, err)
			_, err = f.api.PrepareStructuralEditorGroup(f.ctx, edit.Input.Input)
			require.Error(t, err, "old route cannot adopt a complete-window journal reservation")
			f.close()
			f.open()
			service = completeStoreService(t, f)
			var same space.StructuralEditorCompleteGroupInput
			require.NoError(t, json.Unmarshal(frozen, &same))
			status, err := service.StructuralEditorCompleteGroupStatus(f.ctx, same)
			require.NoError(t, err)
			require.Equal(t, prepared, status, "status uses the original first envelope after owner reopen")
			stored, err := service.CommitStructuralEditorCompleteGroup(f.ctx, same)
			require.NoError(t, err)
			require.True(t, stored.Record.NativeRecordObserved)
			require.Equal(t, prepared.Record.ChangeID, stored.Record.ChangeID)
			window = torahStoreRead(t, f)
			require.Equal(t, retainedEffects, window.Effects)
			paragraphAfter := torahStoreBlock(t, window.Editor, f.blockID)
			require.Equal(t, paragraphBefore.RawText+" נוסף", paragraphAfter.RawText)
			completeOnlyTextChanged(t, paragraphBefore.CanonicalContent, paragraphAfter.CanonicalContent)

			// Original paragraph Return and boundary backspace retain original
			// ordering/unknown content while the quote remains the same effect.
			draft := paragraphAfter.RawText + " tail"
			split := completeStoreProposal(t, f, structuralKeyboardRequestFor(t, f, window.Editor, f.blockID,
				"return", draft, len(utf16.Encode([]rune(paragraphAfter.RawText))), 0, "complete-return-"+kind))
			splitRecord := completeStoreCommit(t, f, split.Input, nil)
			require.Len(t, splitRecord.NativeRecordIDs, 2)
			window = torahStoreRead(t, f)
			require.Equal(t, retainedEffects, window.Effects)
			tail := torahStoreBlock(t, window.Editor, splitRecord.NativeRecordIDs[1])
			require.Equal(t, " tail", tail.RawText)
			prior := torahStoreBlock(t, window.Editor, f.blockID)
			joinRequest := structuralKeyboardRequestFor(t, f, window.Editor, tail.ID, "backspace", tail.RawText, 0, 0, "complete-backspace-"+kind)
			joinRequest.PreviousID, joinRequest.PreviousStateWriter = prior.ID, prior.StateWriter
			joinRequest.PreviousContentSHA256, joinRequest.PreviousRawText, joinRequest.PreviousDraftText = prior.ContentSHA256, prior.RawText, prior.RawText
			join := completeStoreProposal(t, f, joinRequest)
			completeStoreCommit(t, f, join.Input, nil)
			window = torahStoreRead(t, f)
			require.Equal(t, retainedEffects, window.Effects)
			require.Equal(t, draft, torahStoreBlock(t, window.Editor, f.blockID).RawText)
			require.Len(t, window.Editor.Blocks, 2)

			quoteBefore := torahStoreBlock(t, window.Editor, quoteReceipt.FinalBlockID)
			caseVectors.capture(t, "beforeRead", window)
			quoteEdit := completeStoreProposal(t, f, structuralKeyboardRequestFor(t, f, window.Editor, quoteBefore.ID,
				"edit", "גוף ערוך 🧭", 0, 0, "complete-quote-body-"+kind))
			// The helper checked this exact public request against the input
			// supplied to the original keyboard capture; no request is rebuilt.
			caseVectors.capture(t, "request", quoteEdit.Request)
			caseVectors.capture(t, "proposal", quoteEdit)
			quoteEditReceipt := completeStoreCommit(t, f, quoteEdit.Input, caseVectors)
			window = torahStoreRead(t, f)
			caseVectors.capture(t, "read", window)
			require.Equal(t, retainedEffects, window.Effects, "captured source/quote and historical outcome are immutable")
			quoteAfter := torahStoreBlock(t, window.Editor, quoteBefore.ID)
			require.Equal(t, "גוף ערוך 🧭", quoteAfter.RawText)
			require.Equal(t, quoteBefore.ID, quoteAfter.ID)
			require.Equal(t, quoteBefore.OriginID, quoteAfter.OriginID)
			require.Equal(t, quoteBefore.BirthCID, quoteAfter.BirthCID)
			require.Equal(t, quoteBefore.StateWriter, quoteAfter.StateWriter)
			completeOnlyTextChanged(t, quoteBefore.CanonicalContent, quoteAfter.CanonicalContent)
			beforeReplay := torahStoreSharedRead(t, window)
			f.close()
			f.open()
			service = completeStoreService(t, f)
			recovered, err := service.StructuralEditorCompleteGroupStatus(f.ctx, quoteEdit.Input)
			require.NoError(t, err)
			require.Equal(t, quoteEditReceipt.ChangeID, recovered.Record.ChangeID)
			caseVectors.capture(t, "statusAfterReopen", recovered)
			replayed, err := service.CommitStructuralEditorCompleteGroup(f.ctx, quoteEdit.Input)
			require.NoError(t, err)
			require.Equal(t, quoteEditReceipt.ChangeID, replayed.Record.ChangeID)
			caseVectors.capture(t, "replayed", replayed)
			replayRead := torahStoreRead(t, f)
			caseVectors.capture(t, "readAfterReopen", replayRead)
			require.Equal(t, beforeReplay, torahStoreSharedRead(t, replayRead), "exact replay/status add no native head or duplicate birth")
			_, err = f.api.CommitStructuralEditorGroup(f.ctx, quoteEdit.Input.Input)
			require.Error(t, err)
			require.Equal(t, beforeReplay, torahStoreSharedRead(t, torahStoreRead(t, f)))
		})
	}
}
