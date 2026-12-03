package migrationnative

import (
	"bytes"
	"context"
	"encoding/json"
	"os"
	"testing"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/stretchr/testify/require"
)

// Only the new read join is exercised here. The original actual creation-v2
// Store/ACL/seed/epoch and one c13 rich insertion supply its real source.
// No full rich lifecycle, Apple build, HTTP runtime or UI acceptance is replayed.
func TestStructuralEditorRichReadActualANYStoreSnapshot(t *testing.T) {
	f, _ := managedStructuralStorePlain(t)
	f.epochInput = managedStructuralStoreSeed(t, f, "rich-read-snapshot")
	_, err := f.api.PrepareStructuralEditorEpoch(f.ctx, f.epochInput)
	require.NoError(t, err)
	f.epoch, err = f.api.CommitStructuralEditorEpoch(f.ctx, f.epochInput)
	require.NoError(t, err)
	proposal := richStoreCapture(t, f, "rich-read-heading", space.StructuralEditorRichOperation{Kind: "insert", Insert: &space.StructuralEditorRichInsert{
		TargetID: f.blockID, Placement: "after", Type: "heading", InlineMarkdown: "כותרת **raw** 🌱",
		Style: map[string]json.RawMessage{"level": json.RawMessage("3"), "pinkhaWritingDirection": json.RawMessage(`"rightToLeft"`)},
	}})
	stored := richStoreCommit(t, f, proposal.Input)
	require.Len(t, stored.NativeRecordIDs, 2)
	headingID := stored.NativeRecordIDs[1]
	before := torahStoreRead(t, f)
	beforeShared := torahStoreSharedRead(t, before)
	service, ok := f.sp.Objects().(space.StructuralEditorCompleteRichReadService)
	require.True(t, ok)
	input := space.StructuralEditorRichReadRequest{Contract: space.StructuralEditorCompleteRichReadContract, ObjectID: f.objectID}
	read, err := service.ReadStructuralEditorRich(f.ctx, input)
	require.NoError(t, err)
	require.NotNil(t, read)
	require.Equal(t, space.StructuralEditorCompleteRichReadContract, read.Contract)
	require.Equal(t, space.StructuralEditorRichStyleContract, read.StyleContract)
	require.Equal(t, beforeShared, torahStoreSharedRead(t, read.Window))
	require.Len(t, read.Styles, len(read.Window.Editor.Blocks))
	require.Len(t, read.Styles, 2)
	var headingStyle json.RawMessage
	for i, style := range read.Styles {
		block := read.Window.Editor.Blocks[i]
		require.Equal(t, block.ID, style.BlockID)
		require.Equal(t, block.Type, style.Type)
		require.Equal(t, block.ContentSHA256, style.ContentSHA256)
		if block.ID == headingID {
			require.True(t, style.Supported)
			require.JSONEq(t, `{"level":3,"pinkhaWritingDirection":"rightToLeft"}`, string(style.Style))
			require.Nil(t, block.Style, "the old paragraph-style DTO still refuses a heading level")
			headingStyle = style.Style
		} else {
			require.Equal(t, f.blockID, block.ID)
			require.False(t, style.Supported, "the original fixture's unknown nested style remains opaque")
			require.Nil(t, style.Style)
		}
	}
	require.NotNil(t, headingStyle)
	// Optional test-only evidence export retains the actual native DTO, before
	// any DATA mutation. It is not a synthetic substitute for a runtime read.
	if path := os.Getenv("PRO02_RICH_READ_FIXTURE_PATH"); path != "" {
		raw, err := json.MarshalIndent(read, "", "  ")
		require.NoError(t, err)
		require.Less(t, len(raw), 1<<20)
		out, err := os.OpenFile(path, os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
		require.NoError(t, err)
		_, err = out.Write(append(raw, '\n'))
		closeErr := out.Close()
		require.NoError(t, err)
		require.NoError(t, closeErr)
	}
	canonical := bytes.Clone(torahStoreBlock(t, read.Window.Editor, headingID).CanonicalContent)
	headingStyle[0] ^= 1
	require.Equal(t, canonical, torahStoreBlock(t, read.Window.Editor, headingID).CanonicalContent)
	after := torahStoreRead(t, f)
	require.Equal(t, beforeShared, torahStoreSharedRead(t, after), "read adds no signed record, effect, frontier or source mutation")
	require.Equal(t, before.Effects, after.Effects)
	input.EpochCID = f.epoch.ChangeID
	again, err := service.ReadStructuralEditorRich(f.ctx, input)
	require.NoError(t, err)
	require.Equal(t, beforeShared, torahStoreSharedRead(t, again.Window))
	input.Contract = space.StructuralEditorCompleteWindowContract
	_, err = service.ReadStructuralEditorRich(f.ctx, input)
	require.ErrorIs(t, err, space.ErrStructuralEditorProtocol)
	input.Contract = space.StructuralEditorCompleteRichReadContract
	cancelled, cancel := context.WithCancel(f.ctx)
	cancel()
	_, err = service.ReadStructuralEditorRich(cancelled, input)
	require.Error(t, err)
	// The original read may refresh a derived projection cache. These checks
	// concern signed/native state, not a claim of zero physical SQLite writes.
	f.close()
}
