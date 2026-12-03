package migrationnative

import (
	"encoding/json"
	"errors"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/editor"
	"github.com/anyproto/any/internal/markdown"
	"github.com/stretchr/testify/require"
	"testing"
)

func tableStoreService(t *testing.T, f *structuralEditorStoreFixture) space.StructuralEditorCompleteTableService {
	t.Helper()
	service, ok := f.sp.Objects().(space.StructuralEditorCompleteTableService)
	require.True(t, ok)
	return service
}

// One new operation in each original authority fixture. No rich lifecycle,
// asset append, old suite replay, Apple or consumer acceptance is claimed.
func TestStructuralEditorTableActualANYStoreSourceLifecycle(t *testing.T) {
	for _, authority := range []string{"creation-v2", "source-v1"} {
		t.Run(authority, func(t *testing.T) {
			var f *structuralEditorStoreFixture
			if authority == "creation-v2" {
				f, _ = managedStructuralStorePlain(t)
			} else {
				f, _, _ = sourceStructuralActualStore(t)
			}
			original := "| e\u0301 | 🌱 |\r\n|:---|---:|\r\n| a | b |\r\n"
			replacement := "| e\u0301 | 🌱 |\r\n|:---|---:|\r\n| **edited** | b |\r\n"
			_, sequence, err := editor.ListWithSeq(f.ctx, f.sp, f.objectID, editor.Dataset)
			require.NoError(t, err)
			text, err := json.Marshal(original)
			require.NoError(t, err)
			changed, err := editor.Patch(f.ctx, f.sp, f.objectID, editor.Dataset, f.blockID, editor.PatchInput{Set: map[string]json.RawMessage{"type": json.RawMessage(`"table"`), "text": text}, IfUnchangedSince: &sequence})
			require.NoError(t, err)
			require.Empty(t, changed.Rejections)
			f.epochInput = managedStructuralStoreSeed(t, f, "table-"+authority)
			_, err = f.api.PrepareStructuralEditorEpoch(f.ctx, f.epochInput)
			require.NoError(t, err)
			f.epoch, err = f.api.CommitStructuralEditorEpoch(f.ctx, f.epochInput)
			require.NoError(t, err)
			before := torahStoreRead(t, f)
			block := torahStoreBlock(t, before.Editor, f.blockID)
			require.Equal(t, "table", block.Type)
			require.Equal(t, original, block.RawText)
			capture := space.StructuralEditorTableCapture{Contract: space.StructuralEditorCompleteTableContract, ObjectID: f.objectID, EpochCID: f.epoch.ChangeID, OperationID: structuralStoreDigest("table-raw-" + authority), ExpectedProjectionSHA256: before.Editor.ProjectionSHA256, ExpectedNativeParents: before.Editor.NativeFrontier,
				Operation: space.StructuralEditorTableOperation{Kind: "replace-source", BlockID: f.blockID, SourceMarkdown: original, ReplacementMarkdown: replacement}}
			service := tableStoreService(t, f)
			_, err = service.CaptureStructuralEditorTable(f.ctx, capture, nil)
			require.Error(t, err)
			proposal, err := service.CaptureStructuralEditorTable(f.ctx, capture, markdown.ValidateStructuralTableSource)
			require.NoError(t, err)
			require.Equal(t, capture, proposal.Request)
			require.Equal(t, f.blockID, proposal.FocusID)
			require.True(t, proposal.CurrentStoreWriterCheckedAtCapture)
			require.False(t, proposal.CurrentWriterLeaseGranted)
			// Caller Group fields cannot be smuggled into the native-derived one-text-write shape.
			bad := proposal.Input
			bad.Input = structuralStoreCloneInput(t, proposal.Input.Input)
			bad.Input.Group.Writes = append(bad.Input.Group.Writes, bad.Input.Group.Writes[0])
			bad.Input.Group.Writes[1].Field = "forged-canonical-field"
			_, err = service.PrepareStructuralEditorTable(f.ctx, bad, markdown.ValidateStructuralTableSource)
			require.Error(t, err)
			_, err = service.StructuralEditorTableStatus(f.ctx, proposal.Input, markdown.ValidateStructuralTableSource)
			require.Error(t, err, "no failed admission may create a journal reservation")
			prepared, err := service.PrepareStructuralEditorTable(f.ctx, proposal.Input, markdown.ValidateStructuralTableSource)
			require.NoError(t, err)
			require.False(t, prepared.Record.NativeRecordObserved)
			require.Equal(t, before.Editor.NativeFrontier, torahStoreRead(t, f).Editor.NativeFrontier)
			f.close()
			f.open()
			service = tableStoreService(t, f)
			status, err := service.StructuralEditorTableStatus(f.ctx, proposal.Input, markdown.ValidateStructuralTableSource)
			require.NoError(t, err)
			require.Equal(t, prepared.Record.ChangeID, status.Record.ChangeID)
			stored, err := service.CommitStructuralEditorTable(f.ctx, proposal.Input, markdown.ValidateStructuralTableSource)
			require.NoError(t, err)
			require.True(t, stored.Record.NativeRecordObserved)
			require.Equal(t, prepared.Record.ChangeID, stored.Record.ChangeID)
			require.Equal(t, prepared.Record.RawSHA256, stored.Record.RawSHA256)
			require.Equal(t, prepared.Record.PayloadSHA256, stored.Record.PayloadSHA256)
			after := torahStoreRead(t, f)
			afterBlock := torahStoreBlock(t, after.Editor, f.blockID)
			require.Equal(t, replacement, afterBlock.RawText, "raw CRLF/NFD/Markdown bytes must never be re-rendered")
			require.Equal(t, block.ID, afterBlock.ID)
			require.Equal(t, block.OriginID, afterBlock.OriginID)
			require.Equal(t, block.BirthCID, afterBlock.BirthCID)
			require.Equal(t, block.StateWriter, afterBlock.StateWriter)
			completeOnlyTextChanged(t, block.CanonicalContent, afterBlock.CanonicalContent)
			require.Equal(t, before.Effects, after.Effects)
			// Stored status/prepare/commit must return the retained first envelope,
			// before re-running the old source/parser against the now-edited block.
			f.close()
			f.open()
			service = tableStoreService(t, f)
			neverCalled := func(string) error {
				t.Error("stored replay recaptured table input")
				return errors.New("must not call")
			}
			for _, call := range []func() (*space.StructuralEditorTableResult, error){
				func() (*space.StructuralEditorTableResult, error) {
					return service.StructuralEditorTableStatus(f.ctx, proposal.Input, neverCalled)
				},
				func() (*space.StructuralEditorTableResult, error) {
					return service.PrepareStructuralEditorTable(f.ctx, proposal.Input, neverCalled)
				},
				func() (*space.StructuralEditorTableResult, error) {
					return service.CommitStructuralEditorTable(f.ctx, proposal.Input, neverCalled)
				},
			} {
				result, e := call()
				require.NoError(t, e)
				require.Equal(t, stored.Record.ChangeID, result.Record.ChangeID)
				require.Equal(t, stored.Record.RawSHA256, result.Record.RawSHA256)
				require.Equal(t, stored.Record.PayloadSHA256, result.Record.PayloadSHA256)
			}
			stale := proposal.Input
			stale.Input.Binding.OperationID = structuralStoreDigest("new-but-stale-table-" + authority)
			_, err = service.PrepareStructuralEditorTable(f.ctx, stale, markdown.ValidateStructuralTableSource)
			require.Error(t, err)
			collision := proposal.Input
			collision.Operation.ReplacementMarkdown += "different"
			_, err = service.PrepareStructuralEditorTable(f.ctx, collision, markdown.ValidateStructuralTableSource)
			require.Error(t, err)
			legacy := f.sp.Objects().(space.StructuralEditorCompleteService)
			_, err = legacy.StructuralEditorCompleteGroupStatus(f.ctx, space.StructuralEditorCompleteGroupInput{Contract: space.StructuralEditorCompleteWindowContract, Input: proposal.Input.Input})
			require.Error(t, err, "same operation key cannot cross journal contracts")
			_, sequence, err = editor.ListWithSeq(f.ctx, f.sp, f.objectID, editor.Dataset)
			require.NoError(t, err)
			_, err = editor.Patch(f.ctx, f.sp, f.objectID, editor.Dataset, f.blockID, editor.PatchInput{Set: map[string]json.RawMessage{"text": text}, IfUnchangedSince: &sequence})
			require.Error(t, err, "original generic mode fence stays closed")
			require.Equal(t, after.Editor.NativeFrontier, torahStoreRead(t, f).Editor.NativeFrontier)
		})
	}
}
