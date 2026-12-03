package server

import (
	"bytes"
	"encoding/json"
	"testing"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/stretchr/testify/require"
)

func TestStructuralEditorRichReadHTTPClosedShape(t *testing.T) {
	input := space.StructuralEditorRichReadRequest{Contract: space.StructuralEditorCompleteRichReadContract, ObjectID: "object", EpochCID: ""}
	raw, err := json.Marshal(input)
	require.NoError(t, err)
	var decoded space.StructuralEditorRichReadRequest
	require.NoError(t, structuralDecode(raw, &decoded))
	require.Equal(t, input, decoded)
	for _, bad := range [][]byte{
		bytes.Replace(raw, []byte(`,"EpochCID":""`), nil, 1),
		bytes.Replace(raw, []byte(`"EpochCID":""`), []byte(`"EpochCID":null`), 1),
		bytes.Replace(raw, []byte(`"ObjectID":"object"`), []byte(`"objectID":"object"`), 1),
		bytes.Replace(raw, []byte(`"ObjectID":"object"`), []byte(`"ObjectID":"object","ObjectID":"other"`), 1),
		bytes.Replace(raw, []byte(`"EpochCID":""`), []byte(`"EpochCID":"","unknown":true`), 1),
		append(bytes.Clone(raw), []byte(`{}`)...),
	} {
		require.Error(t, structuralDecode(bad, &decoded))
	}
	require.True(t, structuralHTTPRoute("/v1"+structuralHTTPPrefix+"/complete-rich/read"))
	require.False(t, structuralHTTPRoute("/v1"+structuralHTTPPrefix+"/complete-rich/read/unknown"))
	// The new DTO does not add keys to the old complete Window. A zero-row
	// observation and supported/unsupported styles have distinct JSON values.
	value := space.StructuralEditorRichRead{Contract: space.StructuralEditorCompleteRichReadContract,
		StyleContract: space.StructuralEditorRichStyleContract, Styles: []space.StructuralEditorRichBlockStyle{}}
	b, err := json.Marshal(value)
	require.NoError(t, err)
	require.Contains(t, string(b), `"Styles":[]`)
	value.Styles = append(value.Styles, space.StructuralEditorRichBlockStyle{Supported: true, Style: json.RawMessage(`{}`)}, space.StructuralEditorRichBlockStyle{})
	b, err = json.Marshal(value)
	require.NoError(t, err)
	require.Contains(t, string(b), `"Supported":true,"Style":{}`)
	require.Contains(t, string(b), `"Supported":false,"Style":null`)
}
