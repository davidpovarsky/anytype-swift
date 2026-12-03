package server

import (
	"bytes"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/stretchr/testify/require"
	"io"
	"net/http/httptest"
	"testing"
)

func TestStructuralManagedAssetHTTPBoundedBinaryAndClosedJSON(t *testing.T) {
	data := []byte("asset bytes")
	hash := sha256.Sum256(data)
	input := space.StructuralManagedAssetAppendInput{Contract: space.StructuralManagedAssetAppendContract, Upload: space.ManagedAssetUpload{MutationID: "4d2a229b-e6a6-4c3a-99de-18ee98f06cba", Name: "file.bin", Mime: "application/octet-stream", Size: int64(len(data)), SHA256: hex.EncodeToString(hash[:]), Consent: true, IfVersion: "projection"}, ExpectedNativeParents: []string{"parent"}}
	body, err := json.Marshal(input)
	require.NoError(t, err)
	for _, mode := range []string{"exact", "duplicate-header", "newline-base64", "unknown-json", "query", "extra-body", "short-body", "mime", "wrong-digest", "oversize-header"} {
		t.Run(mode, func(t *testing.T) {
			req := httptest.NewRequest("POST", "/", bytes.NewReader(data))
			req.Header.Set("Content-Type", "application/octet-stream")
			encoded := base64.StdEncoding.EncodeToString(body)
			req.Header.Set(structuralAssetInputHeader, encoded)
			switch mode {
			case "duplicate-header":
				req.Header.Add(structuralAssetInputHeader, encoded)
			case "newline-base64":
				req.Header.Set(structuralAssetInputHeader, encoded+"\n")
			case "unknown-json":
				req.Header.Set(structuralAssetInputHeader, base64.StdEncoding.EncodeToString(append([]byte(`{"unknown":true,`), body[1:]...)))
			case "query":
				req.URL.RawQuery = "x=1"
			case "extra-body":
				req.ContentLength = -1
				req.Body = io.NopCloser(bytes.NewReader(append(bytes.Clone(data), 'x')))
			case "short-body":
				req.ContentLength = -1
				req.Body = io.NopCloser(bytes.NewReader(data[:len(data)-1]))
			case "mime":
				req.Header.Set("Content-Type", "multipart/form-data")
			case "wrong-digest":
				req.Body = io.NopCloser(bytes.NewReader(bytes.Repeat([]byte("x"), len(data))))
			case "oversize-header":
				req.Header.Set(structuralAssetInputHeader, string(bytes.Repeat([]byte("A"), 65537)))
			}
			got, content, err := structuralAssetBinaryInput(req)
			if mode == "exact" {
				require.NoError(t, err)
				require.Equal(t, input, got)
				require.Equal(t, data, content)
			} else {
				require.Error(t, err)
				require.Nil(t, content)
			}
		})
	}
	reference := space.StructuralManagedAssetReferenceOperation{Kind: "remove-reference", Remove: &space.StructuralManagedAssetReferenceRemove{BlockID: "block"}}
	raw, err := json.Marshal(reference)
	require.NoError(t, err)
	var decoded space.StructuralManagedAssetReferenceOperation
	require.NoError(t, structuralDecode(raw, &decoded))
	for _, bad := range [][]byte{bytes.Replace(raw, []byte(`"Insert":null,`), nil, 1), bytes.Replace(raw, []byte(`"BlockID":"block"`), []byte(`"BlockID":"block","BlockID":"other"`), 1), bytes.Replace(raw, []byte(`"BlockID":"block"`), []byte(`"blockID":"block"`), 1)} {
		require.Error(t, structuralDecode(bad, &decoded))
	}
	for _, role := range []string{"capture", "prepare", "commit", "status", "reference/capture", "reference/prepare", "reference/commit", "reference/status", "reference/read"} {
		require.True(t, structuralHTTPRoute("/v1"+structuralAssetHTTPPrefix+"/"+role))
	}
	require.False(t, structuralHTTPRoute("/v1"+structuralAssetHTTPPrefix+"/delete"))
}
