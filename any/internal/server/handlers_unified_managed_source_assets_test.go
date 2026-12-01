package server

// Additional cross-layer acceptance for source-v1 assets on the original bound
// mobile HTTP surface. The separate peer/codec/legacy cohorts are not replayed.
import (
	"bytes"
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"testing"
	"time"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/api"
	"github.com/anyproto/any/internal/config"
	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
)

func TestUnifiedManagedSourceAssetHTTPAdmission(t *testing.T) {
	if !pinkhaMobileBuild {
		t.Skip("requires original embedded mobile gateway; run with -tags mobile")
	}
	d := newUnauthorizedDeps(t)
	d.cfg.Mode = config.ModeManaged
	d.cfg.Network.NodeconfPath = ""
	d.cfg.Network.Nodeconf = string(config.NodeconfPlaceholder())
	d.controlToken = strings.Repeat("c", 64)
	router := buildEcho(d)
	var loseACK atomic.Bool
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Method == "POST" && strings.HasSuffix(r.URL.Path, "/assets") && loseACK.CompareAndSwap(true, false) {
			recorder := httptest.NewRecorder()
			router.ServeHTTP(recorder, r)
			if recorder.Code != http.StatusOK {
				t.Errorf("asset commit before lost HTTP ACK: %d %s", recorder.Code, recorder.Body.String())
			}
			connection, _, err := w.(http.Hijacker).Hijack()
			if err == nil {
				_ = connection.Close()
			}
			return
		}
		router.ServeHTTP(w, r)
	}))
	defer server.Close()
	client := server.Client()
	client.Timeout = 45 * time.Second
	var binding api.EngineBindingResponse
	encode := func(v any) []byte {
		t.Helper()
		if v == nil {
			return nil
		}
		raw, err := json.Marshal(v)
		require.NoError(t, err)
		return raw
	}
	perform := func(method, path string, body []byte, metadata, token string, bound api.EngineBindingResponse) ([]byte, http.Header, int, error) {
		req, err := http.NewRequest(method, server.URL+path, bytes.NewReader(body))
		if err != nil {
			return nil, nil, 0, err
		}
		req.Header.Set("Content-Type", "application/json")
		if metadata != "" {
			req.Header.Set("Content-Type", "application/octet-stream")
			req.Header.Set(managedAssetMetadataHeader, metadata)
		}
		if token != "" {
			req.Header.Set(api.ControlTokenHeader, token)
		}
		if bound.RunId != "" {
			req.Header.Set(api.ExpectedAccountHeader, bound.AccountId)
			req.Header.Set(api.ExpectedRunHeader, bound.RunId)
		}
		response, err := client.Do(req)
		if err != nil {
			return nil, nil, 0, err
		}
		defer response.Body.Close()
		raw, err := io.ReadAll(io.LimitReader(response.Body, space.ManagedAssetMaximumBytes+(64<<10)))
		return raw, response.Header, response.StatusCode, err
	}
	call := func(method, path string, body []byte, metadata string, want int) ([]byte, http.Header) {
		t.Helper()
		raw, headers, status, err := perform(method, path, body, metadata, d.controlToken, binding)
		require.NoError(t, err)
		require.Equal(t, want, status, "%s %s: %s", method, path, string(raw[:min(len(raw), 2048)]))
		if want == 200 && binding.RunId != "" && strings.HasPrefix(path, "/v1/pinkha/bound/") {
			require.Equal(t, binding.RunId, headers.Get(api.BoundRunHeader))
			require.Equal(t, binding.AccountId, headers.Get(api.BoundAccountHeader))
		}
		return raw, headers
	}
	request := func(method, path string, value any, want int) []byte {
		t.Helper()
		raw, _ := call(method, path, encode(value), "", want)
		return raw
	}
	hash := func(raw []byte) string { digest := sha256.Sum256(raw); return hex.EncodeToString(digest[:]) }
	var auth api.AuthResponse
	require.NoError(t, json.Unmarshal(request("POST", "/v1/auth", map[string]any{}, 200), &auth))
	require.NoError(t, json.Unmarshal(request("GET", "/v1/auth/engine-binding", nil, 200), &binding))
	var info api.SpaceInfo
	require.NoError(t, json.Unmarshal(request("POST", "/v1/spaces", map[string]any{"name": "Synthetic source-v1 HTTP assets"}, 201), &info))
	sourceBase := "/v1/pinkha/bound/spaces/" + info.Id + "/managed-sources"
	base := "/v1/pinkha/bound/spaces/" + info.Id + "/managed-documents"
	input := space.ManagedSourceInput{
		Source:      space.ManagedSourceKey{ProviderID: "original-assets-http", WorkspaceID: "shared-workspace", SourceNamespace: "original-source-account", SourceID: "מקור-א"},
		OperationID: "original-batch/" + uuid.NewString(), PayloadHash: hash([]byte("original entire batch")), SourceHash: hash([]byte("תוכן מקור")),
		Title: "מסמך וקבצים משותפים", Paragraph: "תוכן מקור",
	}
	sourceRequest := unifiedManagedSourceRequest{Input: input, IfStartedAt: d.startedAt.Format(time.RFC3339Nano), ServerReadableConsent: true}
	var created space.ManagedSourceResult
	require.NoError(t, json.Unmarshal(request("POST", sourceBase+"/commit", sourceRequest, 200), &created))
	root := created.Reference.ObjectID
	object := base + "/" + root
	assets := object + "/assets"
	version := func() string {
		t.Helper()
		var doc api.MarkdownDocument
		require.NoError(t, json.Unmarshal(request("GET", object+"/editor/editor_blocks/markdown", nil, 200), &doc))
		return doc.Version
	}
	page := func() space.ManagedAssetPage {
		t.Helper()
		var result space.ManagedAssetPage
		require.NoError(t, json.Unmarshal(request("GET", assets, nil, 200), &result))
		return result
	}
	require.Empty(t, page().Assets)
	// New source-class routing must still exclude an ordinary native document.
	native, err := d.sdk.Spaces().Get(context.Background(), info.Id)
	require.NoError(t, err)
	ordinary, err := native.Objects().Create(context.Background(), space.CreateObjectOpts{Type: "page", InitialProperties: map[string]map[string]any{"any": {"name": "ordinary native"}}})
	require.NoError(t, err)
	request("GET", base+"/"+ordinary+"/assets", nil, 409)

	data := make([]byte, space.ManagedAssetMaximumBytes)
	_, err = rand.Read(data)
	require.NoError(t, err)
	size := int64(len(data))
	originalVersion := version()
	upload := managedAssetMetadata{MutationID: uuid.NewString(), Name: "קובץ-מקור.bin", Mime: "application/octet-stream", Size: &size, SHA256: hash(data), IfVersion: originalVersion, IfStartedAt: sourceRequest.IfStartedAt, Consent: true}
	header := func(value managedAssetMetadata) string { return base64.StdEncoding.EncodeToString(encode(value)) }
	_, _, status, err := perform("POST", assets, data, header(upload), "", binding)
	require.NoError(t, err)
	require.Equal(t, 403, status)
	refused := upload
	refused.Consent = false
	call("POST", assets, data, header(refused), 400)
	require.Empty(t, page().Assets)
	loseACK.Store(true)
	_, _, _, err = perform("POST", assets, data, header(upload), d.controlToken, binding)
	require.Error(t, err, "successful original native asset commit must lose its entire HTTP acknowledgement")
	recovery := upload
	recovery.ReconcileOnly = true
	var first space.ManagedAssetReference
	raw, _ := call("POST", assets, data, header(recovery), 200)
	require.NoError(t, json.Unmarshal(raw, &first))
	require.Equal(t, root, first.ObjectID)
	require.Equal(t, upload.Name, first.Name)
	require.Equal(t, upload.SHA256, first.SHA256)
	require.Equal(t, size, first.Size)
	require.Len(t, page().Assets, 1)
	raw, _ = call("POST", assets, data, header(recovery), 200)
	var replay space.ManagedAssetReference
	require.NoError(t, json.Unmarshal(raw, &replay))
	require.Equal(t, first, replay)
	require.Len(t, page().Assets, 1)
	got, headers := call("GET", assets+"/"+first.FileID+"/content", nil, "", 200)
	require.True(t, bytes.Equal(data, got))
	require.Equal(t, upload.SHA256, headers.Get(managedAssetDigestHeader))
	require.Equal(t, "no-store", headers.Get("Cache-Control"))
	require.Equal(t, "nosniff", headers.Get("X-Content-Type-Options"))
	collision := upload
	collision.Name = "שם-אחר.bin"
	collision.ReconcileOnly = true
	call("POST", assets, data, header(collision), 409)

	// Actual source proof admission refuses the fourth incompressible 4 MiB
	// candidate before it can make earlier signed history unreadable.
	// This is the native candidate capacity, not an HTTP request-size error.
	for index := 2; index <= 3; index++ {
		next := upload
		next.MutationID = uuid.NewString()
		next.Name = fmt.Sprintf("מקור-%d.bin", index)
		next.IfVersion = version()
		call("POST", assets, data, header(next), 200)
	}
	require.Len(t, page().Assets, 3)
	beforeRefusal := version()
	fourth := upload
	fourth.MutationID = uuid.NewString()
	fourth.Name = "מקור-4.bin"
	fourth.IfVersion = beforeRefusal
	refusal, _ := call("POST", assets, data, header(fourth), 413)
	var failure api.ErrorEnvelope
	require.NoError(t, json.Unmarshal(refusal, &failure))
	require.Equal(t, "managed_source.capacity", failure.Error.Code)
	require.Equal(t, beforeRefusal, version())
	require.Len(t, page().Assets, 3)
	got, _ = call("GET", assets+"/"+first.FileID+"/content", nil, "", 200)
	require.True(t, bytes.Equal(data, got))
	var identity space.ManagedSourceResult
	require.NoError(t, json.Unmarshal(request("GET", object+"/identity", nil, 200), &identity))
	require.Equal(t, created.Identity, identity.Identity)
	require.Empty(t, identity.Acknowledgement)
	var recovered space.ManagedSourceResult
	require.NoError(t, json.Unmarshal(request("POST", sourceBase+"/recover", sourceRequest, 200), &recovered))
	require.Equal(t, created.ChangeID, recovered.ChangeID, "asset stages must not change the source operation receipt")
	require.Equal(t, created.Fingerprint, recovered.Fingerprint)
	request("DELETE", "/v1/auth", nil, 204)
	request("POST", "/v1/auth", map[string]any{}, 200)
	require.NoError(t, json.Unmarshal(request("GET", "/v1/auth/engine-binding", nil, 200), &binding))
	require.NotEqual(t, auth.AccountId, binding.AccountId)
	_, _, status, err = perform("GET", assets+"/"+first.FileID+"/content", nil, "", d.controlToken, binding)
	require.NoError(t, err)
	require.Contains(t, []int{403, 404}, status)
	t.Log("PASS source-v1 assets over authenticated original HTTP: exact4MiB, lost-ACK original replay/no duplicate, hash/headers, ordinary exclusion, real candidate capacity413/preserved prior state, historical source receipt and foreign-account denial")
}
