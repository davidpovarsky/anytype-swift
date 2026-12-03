package server

import (
	"bytes"
	"encoding/json"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/stretchr/testify/require"
	"testing"
)

func TestStructuralEditorRichHTTPClosedShape(t *testing.T) {
	in := space.StructuralEditorRichCapture{Contract: space.StructuralEditorCompleteRichContract, ObjectID: "object", EpochCID: "epoch", OperationID: "operation",
		ExpectedProjectionSHA256: "projection", ExpectedNativeParents: []string{"parent"}, Operation: space.StructuralEditorRichOperation{Kind: "remove", Remove: &space.StructuralEditorRichRemove{BlockID: "block"}}}
	raw, err := json.Marshal(in)
	require.NoError(t, err)
	var decoded space.StructuralEditorRichCapture
	require.NoError(t, structuralDecode(raw, &decoded))
	require.Equal(t, in, decoded)
	for _, bad := range [][]byte{
		bytes.Replace(raw, []byte(`"Inline":null,`), nil, 1),
		bytes.Replace(raw, []byte(`"BlockID":"block"`), []byte(`"blockID":"block"`), 1),
		bytes.Replace(raw, []byte(`"BlockID":"block"`), []byte(`"BlockID":"block","BlockID":"other"`), 1),
		bytes.Replace(raw, []byte(`"BlockID":"block"`), []byte(`"BlockID":null`), 1),
		bytes.Replace(raw, []byte(`"Kind":"remove"`), []byte(`"Kind":"remove","unknown":true`), 1),
	} {
		require.Error(t, structuralDecode(bad, &decoded))
	}
	for _, role := range []string{"capture", "prepare", "commit", "status"} {
		require.True(t, structuralHTTPRoute("/v1"+structuralHTTPPrefix+"/complete-rich/"+role))
	}
	require.False(t, structuralHTTPRoute("/v1"+structuralHTTPPrefix+"/complete-rich/anything"))
}
