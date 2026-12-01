package server

// Source-v1-specific HTTP acceptance. Existing creation-v2, transport and peer
// cohorts retain their receipts; this journey exercises the new class union.
import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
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
	"github.com/anyproto/any/internal/editor"
	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
)

func TestUnifiedManagedSourceHTTPAdmission(t *testing.T) {
	if !pinkhaMobileBuild {
		t.Skip("requires original embedded mobile token gateway; run with -tags mobile")
	}
	d := newUnauthorizedDeps(t)
	d.cfg.Mode = config.ModeManaged
	d.cfg.Network.NodeconfPath = ""
	d.cfg.Network.Nodeconf = string(config.NodeconfPlaceholder())
	d.controlToken = strings.Repeat("b", 64)
	router := buildEcho(d)
	var loseACK atomic.Bool
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Method == "POST" && strings.HasSuffix(r.URL.Path, "/managed-sources/commit") && loseACK.CompareAndSwap(true, false) {
			recorder := httptest.NewRecorder()
			router.ServeHTTP(recorder, r)
			if recorder.Code != http.StatusOK {
				t.Errorf("native source lost-ACK response: %d %s", recorder.Code, recorder.Body.String())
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
	perform := func(method, path string, raw []byte, token string, bound api.EngineBindingResponse) ([]byte, int, error) {
		req, err := http.NewRequest(method, server.URL+path, bytes.NewReader(raw))
		if err != nil {
			return nil, 0, err
		}
		req.Header.Set("Content-Type", "application/json")
		if token != "" {
			req.Header.Set(api.ControlTokenHeader, token)
		}
		if bound.RunId != "" {
			req.Header.Set(api.ExpectedAccountHeader, bound.AccountId)
			req.Header.Set(api.ExpectedRunHeader, bound.RunId)
		}
		response, err := client.Do(req)
		if err != nil {
			return nil, 0, err
		}
		defer response.Body.Close()
		body, err := io.ReadAll(io.LimitReader(response.Body, 2<<20))
		return body, response.StatusCode, err
	}
	encode := func(value any) []byte {
		t.Helper()
		if value == nil {
			return nil
		}
		raw, err := json.Marshal(value)
		require.NoError(t, err)
		return raw
	}
	call := func(method, path string, value any, want int) []byte {
		t.Helper()
		raw, status, err := perform(method, path, encode(value), d.controlToken, binding)
		require.NoError(t, err)
		require.Equal(t, want, status, "%s %s: %s", method, path, string(raw))
		return raw
	}
	var auth api.AuthResponse
	require.NoError(t, json.Unmarshal(call("POST", "/v1/auth", map[string]any{}, 200), &auth))
	require.NoError(t, json.Unmarshal(call("GET", "/v1/auth/engine-binding", nil, 200), &binding))
	var info api.SpaceInfo
	require.NoError(t, json.Unmarshal(call("POST", "/v1/spaces", map[string]any{"name": "Synthetic source-v1 HTTP qualification"}, 201), &info))
	sourceBase := "/v1/pinkha/bound/spaces/" + info.Id + "/managed-sources"
	base := "/v1/pinkha/bound/spaces/" + info.Id + "/managed-documents"
	hash := func(value string) string { sum := sha256.Sum256([]byte(value)); return hex.EncodeToString(sum[:]) }
	input := space.ManagedSourceInput{
		Source:      space.ManagedSourceKey{ProviderID: "apple-notes", WorkspaceID: "shared-workspace", SourceNamespace: "original-account", SourceID: "original-note-אבג"},
		OperationID: "original-batch/" + uuid.NewString(), PayloadHash: hash("full original batch manifest"),
		SourceHash: hash("נִקּוּד e\u0301"), Title: "מסמך מקור משותף", Paragraph: "נִקּוּד e\u0301",
	}
	request := unifiedManagedSourceRequest{Input: input, IfStartedAt: d.startedAt.Format(time.RFC3339Nano), ServerReadableConsent: true}
	_, status, err := perform("POST", sourceBase+"/commit", encode(request), "", binding)
	require.NoError(t, err)
	require.Equal(t, http.StatusForbidden, status)
	_, status, err = perform("POST", sourceBase+"/commit", encode(request), d.controlToken, api.EngineBindingResponse{})
	require.NoError(t, err)
	require.Equal(t, 400, status)
	wrong := binding
	wrong.AccountId = strings.Repeat("1", 54)
	_, status, err = perform("POST", sourceBase+"/commit", encode(request), d.controlToken, wrong)
	require.NoError(t, err)
	require.Equal(t, 409, status)
	noConsent := request
	noConsent.ServerReadableConsent = false
	call("POST", sourceBase+"/commit", noConsent, 400)
	// Unsupported importer attachments/fields cannot be dropped or converted.
	unsupported := map[string]any{"input": input, "ifStartedAt": request.IfStartedAt, "serverReadableConsent": true, "assets": []any{map[string]any{"id": "unhandled"}}}
	call("POST", sourceBase+"/commit", unsupported, 400)
	duplicate := bytes.Replace(encode(request), []byte(`"operationId":`), []byte(`"operationId":"shadow","operationId":`), 1)
	_, status, err = perform("POST", sourceBase+"/commit", duplicate, d.controlToken, binding)
	require.NoError(t, err)
	require.Equal(t, 400, status)
	alias := bytes.Replace(encode(request), []byte(`"input":`), []byte(`"Input":`), 1)
	_, status, err = perform("POST", sourceBase+"/commit", alias, d.controlToken, binding)
	require.NoError(t, err)
	require.Equal(t, 400, status)
	call("POST", sourceBase+"/recover", request, 409)

	// Actual successful native commit, entire HTTP acknowledgement discarded.
	loseACK.Store(true)
	_, _, err = perform("POST", sourceBase+"/commit", encode(request), d.controlToken, binding)
	require.Error(t, err)
	var recovered space.ManagedSourceResult
	require.NoError(t, json.Unmarshal(call("POST", sourceBase+"/recover", request, 200), &recovered))
	require.Equal(t, "committed", recovered.State)
	require.Equal(t, "signedLocalCommit", recovered.Acknowledgement)
	require.True(t, recovered.Replayed)
	require.NotEmpty(t, recovered.ChangeID)
	require.Equal(t, input.OperationID, recovered.OperationID)
	require.Equal(t, binding.AccountId, recovered.Identity.Scope.AccountID)
	require.Equal(t, binding.NetworkId, recovered.Identity.Scope.NetworkID)
	require.Equal(t, info.Id, recovered.Identity.Scope.SpaceID)
	objectID := recovered.Reference.ObjectID
	object := base + "/" + objectID
	logicalID := recovered.Identity.LogicalID

	var sourceIdentity space.ManagedSourceResult
	require.NoError(t, json.Unmarshal(call("GET", object+"/identity", nil, 200), &sourceIdentity))
	require.Equal(t, "inspected", sourceIdentity.State)
	require.Equal(t, recovered.Identity, sourceIdentity.Identity)
	require.Empty(t, sourceIdentity.ChangeID)
	require.Empty(t, sourceIdentity.Acknowledgement)
	require.NotEmpty(t, sourceIdentity.EvidenceChangeID)
	var classification map[string]any
	require.NoError(t, json.Unmarshal(call("GET", object, nil, 200), &classification))
	require.Equal(t, true, classification["managedPlaintext"])
	call("GET", object+"/object", nil, 200)
	markdown := func() api.MarkdownDocument {
		t.Helper()
		var result api.MarkdownDocument
		require.NoError(t, json.Unmarshal(call("GET", object+"/editor/editor_blocks/markdown", nil, 200), &result))
		return result
	}
	require.Contains(t, markdown().Content, input.Paragraph)
	query := func() managedWorkspacePage {
		t.Helper()
		var page managedWorkspacePage
		require.NoError(t, json.Unmarshal(call("POST", base+"/query", map[string]any{"limit": 100}, 200), &page))
		return page
	}
	require.Contains(t, query().Documents, managedWorkspaceDocument{ObjectID: objectID, Title: input.Title})
	native, err := d.sdk.Spaces().Get(context.Background(), info.Id)
	require.NoError(t, err)
	ordinary, err := native.Objects().Create(context.Background(), space.CreateObjectOpts{Type: "page", InitialProperties: map[string]map[string]any{"any": {"name": "ordinary encrypted native document"}}})
	require.NoError(t, err)
	for _, row := range query().Documents {
		require.NotEqual(t, ordinary, row.ObjectID)
	}
	// One affected dispatch check ensures the new union retains the old tagged identity.
	var old space.ManagedDocumentCreation
	oldID := uuid.NewString()
	require.NoError(t, json.Unmarshal(call("POST", base+"/creations", map[string]any{"managedPlaintext": true, "logicalId": oldID, "title": "existing v2 class", "initialParagraph": "original"}, 201), &old))
	var oldIdentity space.ManagedDocumentIdentity
	require.NoError(t, json.Unmarshal(call("GET", base+"/"+old.ObjectID+"/identity", nil, 200), &oldIdentity))
	require.Equal(t, oldID, oldIdentity.LogicalID)

	adoption := request
	adoption.Input.OperationID = "adopt/" + uuid.NewString()
	var observed space.ManagedSourceResult
	require.NoError(t, json.Unmarshal(call("POST", sourceBase+"/commit", adoption, 200), &observed))
	require.Equal(t, "unchanged", observed.State)
	require.Equal(t, "durableLocalReadback", observed.Acknowledgement)
	require.Empty(t, observed.ChangeID)
	require.NotEmpty(t, observed.EvidenceChangeID)
	collision := request
	collision.Input.Paragraph = "must never replace"
	collision.Input.SourceHash = hash(collision.Input.Paragraph)
	call("POST", sourceBase+"/commit", collision, 409)

	// Ordinary shared-editor edits preserve opaque native fields and do not change identity.
	seeded, err := native.Modify(context.Background(), space.ModifyBatch{ObjectId: objectID, Dataset: "editor_blocks", Records: []space.RecordModify{{Id: recovered.Reference.ProjectionID, Ops: []space.Op{{Type: space.OpSet, Path: "style.unknown", Value: map[string]any{"native": "טבלה עתידית", "raw": "e\u0301"}}}}}})
	require.NoError(t, err)
	require.Empty(t, seeded.Rejections)
	text := "עריכה בעורך המשותף"
	edit := unifiedManagedMutation{OperationID: uuid.NewString(), LogicalID: logicalID, Action: "text", IfStartedAt: request.IfStartedAt, IfVersion: markdown().Version, BlockID: recovered.Reference.ProjectionID, Text: &text}
	var editReceipt unifiedManagedReceipt
	require.NoError(t, json.Unmarshal(call("POST", object+"/mutations", edit, 200), &editReceipt))
	require.NotEmpty(t, editReceipt.ChangeID)
	require.Equal(t, logicalID, editReceipt.LogicalID)
	require.Contains(t, string(editReceipt.Record), "style")
	require.Contains(t, markdown().Content, text)
	var oldCommit space.ManagedSourceResult
	require.NoError(t, json.Unmarshal(call("POST", sourceBase+"/recover", request, 200), &oldCommit))
	require.Equal(t, recovered.ChangeID, oldCommit.ChangeID)
	require.Equal(t, recovered.Fingerprint, oldCommit.Fingerprint)
	history := call("POST", object+"/history/query", map[string]any{"limit": 100}, 200)
	require.Contains(t, string(history), editReceipt.ChangeID)
	newImport := request
	newImport.Input.OperationID = "new-import/" + uuid.NewString()
	call("POST", sourceBase+"/commit", newImport, 409)

	// Removing the import-owned paragraph must not destroy the document identity.
	other, err := editor.CreateCurrentWriter(context.Background(), native, objectID, "editor_blocks", editor.CreateInput{Type: "paragraph", Text: "תוכן מקורי נוסף"})
	require.NoError(t, err)
	require.Len(t, other.RecordIds, 1)
	deleted, err := native.Modify(context.Background(), space.ModifyBatch{ObjectId: objectID, Dataset: "editor_blocks", Records: []space.RecordModify{{Id: recovered.Reference.ProjectionID, Ops: []space.Op{{Type: space.OpDelete}}}}})
	require.NoError(t, err)
	require.Empty(t, deleted.Rejections)
	var surviving space.ManagedSourceResult
	require.NoError(t, json.Unmarshal(call("GET", object+"/identity", nil, 200), &surviving))
	require.Equal(t, recovered.Identity, surviving.Identity)
	require.Equal(t, "unavailable", surviving.CurrentState)
	require.Contains(t, markdown().Content, "תוכן מקורי נוסף")
	call("POST", sourceBase+"/resolve", unifiedManagedSourceResolveRequest{Source: input.Source}, 409)
	require.NoError(t, json.Unmarshal(call("POST", sourceBase+"/recover", request, 200), &oldCommit))
	require.Equal(t, recovered.ChangeID, oldCommit.ChangeID)

	// Same original DB is reopened; only the binding headers change for recovery.
	oldRun := binding.RunId
	call("DELETE", "/v1/auth", nil, 204)
	call("POST", "/v1/auth", map[string]any{"mnemonic": auth.Mnemonic}, 200)
	call("POST", sourceBase+"/recover", request, 409)
	require.NoError(t, json.Unmarshal(call("GET", "/v1/auth/engine-binding", nil, 200), &binding))
	require.NotEqual(t, oldRun, binding.RunId)
	require.NoError(t, json.Unmarshal(call("POST", sourceBase+"/recover", request, 200), &oldCommit))
	require.Equal(t, recovered.ChangeID, oldCommit.ChangeID)
	require.Contains(t, markdown().Content, "תוכן מקורי נוסף")
	// Actual other account cannot inspect, resolve or recover the former Space.
	call("DELETE", "/v1/auth", nil, 204)
	call("POST", "/v1/auth", map[string]any{}, 200)
	require.NoError(t, json.Unmarshal(call("GET", "/v1/auth/engine-binding", nil, 200), &binding))
	require.NotEqual(t, auth.AccountId, binding.AccountId)
	for _, path := range []string{sourceBase + "/recover", sourceBase + "/commit"} {
		_, status, err = perform("POST", path, encode(request), d.controlToken, binding)
		require.NoError(t, err)
		require.Contains(t, []int{403, 404}, status)
	}
	_, status, err = perform("GET", object+"/identity", nil, d.controlToken, binding)
	require.NoError(t, err)
	require.Contains(t, []int{403, 404}, status)
	t.Log("PASS source-v1 HTTP: exact auth/intent, actual lost ACK, distinct local adoption, stable verified class union, ordinary encrypted exclusion, existing-v2 identity, opaque text edit/history, structural identity survival, reopen and foreign-account denial")
}
