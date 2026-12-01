package server

import (
	"bytes"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"image/png"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/api"
	"github.com/anyproto/any/internal/config"
	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
)

func TestManagedAssetAuthenticatedHTTP(t *testing.T) {
	d := newUnauthorizedDeps(t)
	d.cfg.Mode = config.ModeManaged
	d.cfg.Network.NodeconfPath = ""
	d.cfg.Network.Nodeconf = string(config.NodeconfPlaceholder())
	d.controlToken = strings.Repeat("a", 64)
	server := httptest.NewServer(buildEcho(d))
	defer server.Close()
	client := server.Client()
	client.Timeout = 45 * time.Second
	var binding api.EngineBindingResponse

	call := func(method, path string, content []byte, metadata string, bound api.EngineBindingResponse, want int) ([]byte, http.Header) {
		t.Helper()
		req, err := http.NewRequest(method, server.URL+path, bytes.NewReader(content))
		require.NoError(t, err)
		req.Header.Set(api.ControlTokenHeader, d.controlToken)
		req.Header.Set("Content-Type", "application/json")
		if metadata != "" {
			req.Header.Set("Content-Type", "application/octet-stream")
			req.Header.Set(managedAssetMetadataHeader, metadata)
		}
		if bound.RunId != "" {
			req.Header.Set(api.ExpectedAccountHeader, bound.AccountId)
			req.Header.Set(api.ExpectedRunHeader, bound.RunId)
		}
		resp, err := client.Do(req)
		require.NoError(t, err)
		defer resp.Body.Close()
		data, err := io.ReadAll(io.LimitReader(resp.Body, 128<<10))
		require.NoError(t, err)
		var failure api.ErrorEnvelope
		if resp.StatusCode != want {
			_ = json.Unmarshal(data, &failure)
		}
		require.Equal(t, want, resp.StatusCode, "%s, error=%s", method, failure.Error.Code)
		if bound.RunId != "" && resp.StatusCode == http.StatusOK {
			require.Equal(t, bound.RunId, resp.Header.Get(api.BoundRunHeader))
			require.Equal(t, bound.AccountId, resp.Header.Get(api.BoundAccountHeader))
		}
		return data, resp.Header
	}
	request := func(method, path string, payload any, want int) []byte {
		t.Helper()
		var data []byte
		if payload != nil {
			var err error
			data, err = json.Marshal(payload)
			require.NoError(t, err)
		}
		data, _ = call(method, path, data, "", binding, want)
		return data
	}

	var auth api.AuthResponse
	require.NoError(t, json.Unmarshal(request("POST", "/v1/auth", map[string]any{}, 200), &auth))
	require.NoError(t, json.Unmarshal(request("GET", "/v1/auth/engine-binding", nil, 200), &binding))
	createSpace := func() string {
		t.Helper()
		var result api.SpaceInfo
		require.NoError(t, json.Unmarshal(request("POST", "/v1/spaces", map[string]any{"name": "Synthetic managed assets"}, 201), &result))
		return result.Id
	}
	spaceID := createSpace()
	otherSpaceID := createSpace()
	managedBase := "/v1/pinkha/bound/spaces/" + spaceID + "/managed-documents"
	createObject := func(managed bool) string {
		t.Helper()
		var result api.ObjectsCreateResponse
		path := managedBase
		if !managed {
			path = "/v1/spaces/" + spaceID + "/pinkha/objects"
		}
		require.NoError(t, json.Unmarshal(request("POST", path, map[string]any{
			"type": "page", "managedPlaintext": managed,
			"initialProperties": map[string]any{"any": map[string]any{"name": "בדיקה"}},
		}, 201), &result))
		return result.ObjectId
	}
	root, otherRoot, ordinary := createObject(true), createObject(true), createObject(false)
	editor := managedBase + "/" + root + "/editor/editor_blocks"
	request("POST", editor+"/blocks", map[string]any{"type": "paragraph", "text": "בדיקה"}, 201)
	version := func() string {
		t.Helper()
		var doc api.MarkdownDocument
		require.NoError(t, json.Unmarshal(request("GET", editor+"/markdown", nil, 200), &doc))
		require.NotEmpty(t, doc.Version)
		return doc.Version
	}
	var added api.ModifyResult
	require.NoError(t, json.Unmarshal(request("POST", editor+"/blocks",
		map[string]any{"type": "paragraph", "text": "לפני"}, 201), &added))
	oldVersion := version()
	data, err := base64.StdEncoding.DecodeString("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGNgKD/zHwAEAQJDQpWkbwAAAABJRU5ErkJggg==")
	require.NoError(t, err)
	_, err = png.Decode(bytes.NewReader(data))
	require.NoError(t, err)
	size, digest := int64(len(data)), sha256.Sum256(data)
	input := managedAssetMetadata{MutationID: uuid.NewString(), Name: "תמונה.png", Mime: "image/png",
		Size: &size, SHA256: hex.EncodeToString(digest[:]), IfVersion: oldVersion,
		IfStartedAt: d.startedAt.Format(time.RFC3339Nano), Consent: true}
	header := func(metadata managedAssetMetadata) string {
		t.Helper()
		payload, err := json.Marshal(metadata)
		require.NoError(t, err)
		return base64.StdEncoding.EncodeToString(payload)
	}
	assets := managedBase + "/" + root + "/assets"
	if pinkhaMobileBuild {
		req, err := http.NewRequest("POST", server.URL+assets, bytes.NewReader(data))
		require.NoError(t, err)
		req.Header.Set(api.ExpectedAccountHeader, binding.AccountId)
		req.Header.Set(api.ExpectedRunHeader, binding.RunId)
		req.Header.Set("Content-Type", "application/octet-stream")
		req.Header.Set(managedAssetMetadataHeader, header(input))
		rejected, err := client.Do(req)
		require.NoError(t, err)
		require.NoError(t, rejected.Body.Close())
		require.Equal(t, http.StatusForbidden, rejected.StatusCode)
	}
	unbound := api.EngineBindingResponse{}
	call("POST", assets, data, header(input), unbound, 400)
	wrongAccount := binding
	wrongAccount.AccountId = "123456789"
	call("POST", assets, data, header(input), wrongAccount, 409)
	wrongRun := binding
	wrongRun.RunId = strings.Repeat("0", 64)
	call("POST", assets, data, header(input), wrongRun, 409)
	call("POST", "/v1/pinkha/bound/spaces/"+otherSpaceID+"/managed-documents/"+root+"/assets",
		data, header(input), binding, 404)
	call("POST", managedBase+"/"+ordinary+"/assets", data, header(input), binding, 409)
	invalid := input
	invalid.Consent = false
	call("POST", assets, data, header(invalid), binding, 400)
	invalid = input
	invalid.SHA256 = strings.Repeat("0", 64)
	call("POST", assets, data, header(invalid), binding, 400)
	invalid = input
	wrongSize := size + 1
	invalid.Size = &wrongSize
	call("POST", assets, data, header(invalid), binding, 400)
	invalid = input
	invalid.IfStartedAt = "2000-01-01T00:00:00Z"
	call("POST", assets, data, header(invalid), binding, 409)
	invalid = input
	invalid.ReconcileOnly = true
	call("POST", assets, data, header(invalid), binding, 409)
	require.JSONEq(t, `{"assets":[],"nextAfterId":null}`, string(request("GET", assets, nil, 200)))

	var ref space.ManagedAssetReference
	payload, _ := call("POST", assets, data, header(input), binding, 200)
	require.NoError(t, json.Unmarshal(payload, &ref))
	require.True(t, space.ValidManagedAssetID(ref.FileID))
	require.Equal(t, root, ref.ObjectID)
	require.Equal(t, input.Name, ref.Name)
	require.Equal(t, input.SHA256, ref.SHA256)
	content := assets + "/" + ref.FileID + "/content"
	actual, response := call("GET", content, nil, "", binding, 200)
	require.Equal(t, data, actual)
	require.Equal(t, input.Mime, response.Get("Content-Type"))
	require.Equal(t, input.SHA256, response.Get(managedAssetDigestHeader))
	require.Equal(t, "no-store", response.Get("Cache-Control"))
	request("GET", managedBase+"/"+otherRoot+"/assets/"+ref.FileID+"/content", nil, 404)
	request("GET", assets+"?limit=1&limit=2", nil, 400)
	request("GET", content+"?variant=other", nil, 400)

	request("PATCH", editor+"/blocks/"+added.RecordIds[0], map[string]any{
		"set": map[string]string{"text": "אחרי"}, "ifVersion": oldVersion, "ifStartedAt": input.IfStartedAt,
	}, 200)
	require.NotEqual(t, oldVersion, version())
	invalid = input
	invalid.MutationID = uuid.NewString()
	call("POST", assets, data, header(invalid), binding, 409)
	invalid = input
	invalid.Name = "altered.png"
	call("POST", assets, data, header(invalid), binding, 409)
	input.ReconcileOnly = true
	duplicate, _ := call("POST", assets, data, header(input), binding, 200)
	require.JSONEq(t, string(payload), string(duplicate))

	next := input
	next.MutationID, next.IfVersion, next.ReconcileOnly = uuid.NewString(), version(), false
	edge := bytes.Repeat([]byte{'A'}, space.ManagedAssetMaximumBytes)
	edgeSize, edgeDigest := int64(len(edge)), sha256.Sum256(edge)
	next.Name, next.Mime, next.Size, next.SHA256 = "edge.bin", "application/octet-stream", &edgeSize, hex.EncodeToString(edgeDigest[:])
	var edgeRef space.ManagedAssetReference
	edgeJSON, _ := call("POST", assets, edge, header(next), binding, 200)
	require.NoError(t, json.Unmarshal(edgeJSON, &edgeRef))
	edgeActual, _ := call("GET", assets+"/"+edgeRef.FileID+"/content", nil, "", binding, 200)
	require.Equal(t, edge, edgeActual)
	oversized := edgeSize + 1
	next.MutationID, next.Size = uuid.NewString(), &oversized
	call("POST", assets, append(edge, 'X'), header(next), binding, 400)
	var page space.ManagedAssetPage
	require.NoError(t, json.Unmarshal(request("GET", assets+"?limit=1", nil, 200), &page))
	require.Len(t, page.Assets, 1)
	require.NotNil(t, page.NextAfterID)
	first := page.Assets[0].FileID
	require.Equal(t, first, *page.NextAfterID)
	require.NoError(t, json.Unmarshal(request("GET", assets+"?limit=1&afterId="+first, nil, 200), &page))
	require.Len(t, page.Assets, 1)
	require.Nil(t, page.NextAfterID)
	require.Greater(t, page.Assets[0].FileID, first)

	oldBinding := binding
	request("DELETE", "/v1/auth", nil, 204)
	binding = api.EngineBindingResponse{}
	request("POST", "/v1/auth", map[string]any{"mnemonic": auth.Mnemonic}, 200)
	require.NoError(t, json.Unmarshal(request("GET", "/v1/auth/engine-binding", nil, 200), &binding))
	require.NotEqual(t, oldBinding.RunId, binding.RunId)
	call("GET", content, nil, "", oldBinding, 409)
	actual, _ = call("GET", content, nil, "", binding, 200)
	require.Equal(t, data, actual)
	input.IfStartedAt = d.startedAt.Format(time.RFC3339Nano)
	duplicate, _ = call("POST", assets, data, header(input), binding, 200)
	require.JSONEq(t, string(payload), string(duplicate))
}
