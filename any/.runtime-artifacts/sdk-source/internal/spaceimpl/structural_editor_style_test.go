package spaceimpl

import (
	"bytes"
	"encoding/json"
	"testing"

	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/stretchr/testify/require"
)

// DATA copy/serialization only. The separate Object method exercises the real
// signed current-read producer; these explicit DTOs confer no native authority.
func TestStructuralParagraphStylePublicWireOwnsObjectAndNull(t *testing.T) {
	known := json.RawMessage(`{"pinkhaWritingDirection":"rightToLeft","pinkhaTextAlignment":"right","pinkhaAlignmentWasExplicit":true}`)
	input := &object.StructuralEditorProjectionRead{
		Contract: object.StructuralEditorProjectionReadContract, Grammar: structural.EditorLifecycleDataVersion,
		Scope: structural.Scope{SpaceID: "space", ObjectID: "object", Dataset: "editor_blocks"}, EpochCID: "epoch",
		CurrentSignedFrontierVerified: true, WholeGroupSemanticsVerified: true, AtomicallyPublished: true, Provisional: true,
		Blocks: []object.StructuralEditorProjectionBlock{
			{ID: "known", CanonicalContent: []byte("opaque canonical fixture"), StyleProjectionContract: space.StructuralEditorParagraphStyleContract, Style: bytes.Clone(known)},
			{ID: "empty", StyleProjectionContract: space.StructuralEditorParagraphStyleContract, Style: json.RawMessage("{}")},
			{ID: "unavailable", StyleProjectionContract: space.StructuralEditorParagraphStyleContract},
		},
	}
	out, err := structuralEditorReadOut(input, "object", "epoch")
	require.NoError(t, err)
	require.Equal(t, known, out.Blocks[0].Style)
	require.Equal(t, space.StructuralEditorServiceContract, out.Contract)
	require.Equal(t, structural.EditorLifecycleDataVersion, out.Grammar)
	require.False(t, out.CurrentWriterLeaseGranted)
	raw, err := json.Marshal(out)
	require.NoError(t, err)
	var wire struct{ Blocks []map[string]json.RawMessage }
	require.NoError(t, json.Unmarshal(raw, &wire))
	require.Len(t, wire.Blocks, 3)
	for i, block := range wire.Blocks {
		contract, found := block["StyleProjectionContract"]
		require.True(t, found)
		require.Equal(t, `"pinkha-structural-paragraph-style-v1"`, string(contract))
		style, found := block["Style"]
		require.True(t, found, "unavailable style must be explicit null, not omitted")
		switch i {
		case 0:
			require.JSONEq(t, string(known), string(style))
		case 1:
			require.Equal(t, "{}", string(style))
		case 2:
			require.Equal(t, "null", string(style))
		}
	}
	out.Blocks[0].Style[0] ^= 1
	out.Blocks[0].CanonicalContent[0] ^= 1
	require.Equal(t, known, input.Blocks[0].Style)
	require.Equal(t, []byte("opaque canonical fixture"), input.Blocks[0].CanonicalContent)
	again, err := structuralEditorReadOut(input, "object", "epoch")
	require.NoError(t, err)
	require.Equal(t, known, again.Blocks[0].Style)
	require.Nil(t, again.Blocks[2].Style)
}
