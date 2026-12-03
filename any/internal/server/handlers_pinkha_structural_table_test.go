package server

import (
	"bytes"
	"encoding/json"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/markdown"
	"github.com/stretchr/testify/require"
	"testing"
)

func TestStructuralEditorTableHTTPAndOriginalParser(t *testing.T) {
	for _, source := range []string{"| a | b |", "|a|b|\r\n|---|---|\r\n|é|e\u0301|\r\n", "   | a |\nnot a cell grammar"} {
		require.NoError(t, markdown.ValidateStructuralTableSource(source))
	}
	for _, source := range []string{"", "paragraph", "| a |\n\nparagraph", "\n| a |", "```\n| a |\n```", "<table>html</table>"} {
		require.Error(t, markdown.ValidateStructuralTableSource(source))
	}
	in := space.StructuralEditorTableCapture{Contract: space.StructuralEditorCompleteTableContract, ObjectID: "object", EpochCID: "epoch", OperationID: "operation", ExpectedProjectionSHA256: "projection", ExpectedNativeParents: []string{"parent"},
		Operation: space.StructuralEditorTableOperation{Kind: "replace-source", BlockID: "block", SourceMarkdown: "| old |", ReplacementMarkdown: "| new |"}}
	raw, err := json.Marshal(in)
	require.NoError(t, err)
	var decoded space.StructuralEditorTableCapture
	require.NoError(t, structuralDecode(raw, &decoded))
	require.Equal(t, in, decoded)
	for _, bad := range [][]byte{
		bytes.Replace(raw, []byte(`"SourceMarkdown":"| old |",`), nil, 1),
		bytes.Replace(raw, []byte(`"BlockID":"block"`), []byte(`"blockID":"block"`), 1),
		bytes.Replace(raw, []byte(`"BlockID":"block"`), []byte(`"BlockID":"block","BlockID":"other"`), 1),
		bytes.Replace(raw, []byte(`"SourceMarkdown":"| old |"`), []byte(`"SourceMarkdown":null`), 1),
		bytes.Replace(raw, []byte(`"Kind":"replace-source"`), []byte(`"Kind":"replace-source","Cell":0`), 1),
	} {
		require.Error(t, structuralDecode(bad, &decoded))
	}
	for _, role := range []string{"capture", "prepare", "commit", "status"} {
		require.True(t, structuralHTTPRoute("/v1"+structuralHTTPPrefix+"/complete-table/"+role))
	}
	require.False(t, structuralHTTPRoute("/v1"+structuralHTTPPrefix+"/complete-table/read"))
}
