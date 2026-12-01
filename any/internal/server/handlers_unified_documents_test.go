package server

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/api"
	"github.com/anyproto/any/internal/config"
	"github.com/anyproto/any/internal/editor"
	"github.com/google/uuid"
	"github.com/labstack/echo/v4"
	"github.com/stretchr/testify/require"
)

func TestUnifiedManagedNativeLifecycle(t *testing.T) {
	d := newUnauthorizedDeps(t)
	d.cfg.Mode = config.ModeManaged
	d.cfg.Network.NodeconfPath = ""
	d.cfg.Network.Nodeconf = string(config.NodeconfPlaceholder())
	d.controlToken = strings.Repeat("a", 64)
	router := buildEcho(d)
	var loseACK atomic.Bool
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Method == http.MethodPost && strings.HasSuffix(r.URL.Path, "/mutations") && loseACK.CompareAndSwap(true, false) {
			recorder := httptest.NewRecorder()
			router.ServeHTTP(recorder, r)
			if recorder.Code != http.StatusOK {
				t.Errorf("lost-ACK injection native status %d", recorder.Code)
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
	perform := func(method, path string, payload any, bound api.EngineBindingResponse) ([]byte, int, error) {
		var body []byte
		if payload != nil {
			var err error
			body, err = json.Marshal(payload)
			if err != nil {
				return nil, 0, err
			}
		}
		req, err := http.NewRequest(method, server.URL+path, bytes.NewReader(body))
		if err != nil {
			return nil, 0, err
		}
		req.Header.Set("Content-Type", "application/json")
		req.Header.Set(api.ControlTokenHeader, d.controlToken)
		if bound.RunId != "" {
			req.Header.Set(api.ExpectedAccountHeader, bound.AccountId)
			req.Header.Set(api.ExpectedRunHeader, bound.RunId)
		}
		resp, err := client.Do(req)
		if err != nil {
			return nil, 0, err
		}
		defer resp.Body.Close()
		raw, err := io.ReadAll(io.LimitReader(resp.Body, 2<<20))
		return raw, resp.StatusCode, err
	}
	call := func(method, path string, payload any, want int) []byte {
		t.Helper()
		raw, status, err := perform(method, path, payload, binding)
		require.NoError(t, err)
		if status != want {
			var failure api.ErrorEnvelope
			_ = json.Unmarshal(raw, &failure)
			t.Fatalf("%s %s: status=%d want=%d code=%s reason=%s", method, path, status, want, failure.Error.Code, failure.Error.Message)
		}
		return raw
	}
	var auth api.AuthResponse
	require.NoError(t, json.Unmarshal(call("POST", "/v1/auth", map[string]any{}, 200), &auth))
	require.NoError(t, json.Unmarshal(call("GET", "/v1/auth/engine-binding", nil, 200), &binding))
	var info api.SpaceInfo
	require.NoError(t, json.Unmarshal(call("POST", "/v1/spaces", map[string]any{"name": "Synthetic Unified Documents acceptance"}, 201), &info))
	base := "/v1/pinkha/bound/spaces/" + info.Id + "/managed-documents"
	logicalID := uuid.NewString()
	var created space.ManagedDocumentCreation
	require.NoError(t, json.Unmarshal(call("POST", base+"/creations", map[string]any{
		"managedPlaintext": true, "logicalId": logicalID, "title": "מסמך מקורי", "initialParagraph": "הַתְחָלָה"}, 201), &created))
	object := base + "/" + created.ObjectID
	mutationPath := object + "/mutations"
	var capabilities map[string]any
	require.NoError(t, json.Unmarshal(call("GET", base+"/capabilities", nil, 200), &capabilities))
	require.Equal(t, "unified-documents-native-v1", capabilities["contract"])
	require.Equal(t, false, capabilities["remoteAcknowledgement"])
	markdown := func() api.MarkdownDocument {
		t.Helper()
		var doc api.MarkdownDocument
		require.NoError(t, json.Unmarshal(call("GET", object+"/editor/editor_blocks/markdown", nil, 200), &doc))
		return doc
	}
	readObject := func() map[string]json.RawMessage {
		t.Helper()
		var out struct {
			Record map[string]json.RawMessage `json:"record"`
		}
		require.NoError(t, json.Unmarshal(call("GET", object+"/object", nil, 200), &out))
		return out.Record
	}
	makeText := func(text string) unifiedManagedMutation {
		return unifiedManagedMutation{OperationID: uuid.NewString(), LogicalID: logicalID, Action: "text", IfStartedAt: d.startedAt.Format(time.RFC3339Nano), IfVersion: markdown().Version, BlockID: created.FirstParagraphID, Text: &text}
	}
	receipt := func(req unifiedManagedMutation) unifiedManagedReceipt {
		t.Helper()
		var out unifiedManagedReceipt
		require.NoError(t, json.Unmarshal(call("POST", mutationPath, req, 200), &out))
		require.Equal(t, unifiedManagedContract, out.Contract)
		require.Equal(t, req.OperationID, out.OperationID)
		require.Equal(t, logicalID, out.LogicalID)
		require.Equal(t, created.ObjectID, out.ObjectID)
		require.Equal(t, "committed", out.State)
		require.Len(t, out.Fingerprint, 64)
		require.NotEmpty(t, out.ChangeID)
		return out
	}
	objectMutation := func(action string, properties map[string]json.RawMessage) unifiedManagedMutation {
		t.Helper()
		row := readObject()
		var seq uint64
		require.NoError(t, json.Unmarshal(row["_applySeq"], &seq))
		return unifiedManagedMutation{OperationID: uuid.NewString(), LogicalID: logicalID, Action: action, IfStartedAt: d.startedAt.Format(time.RFC3339Nano), IfPropertiesVersion: row["_ver"], IfApplySeq: seq, Properties: properties}
	}

	// Native unknown style data is seeded once, then every public text mutation
	// must leave it intact. The API never rewrites a projected whole document.
	native, err := d.sdk.Spaces().Get(context.Background(), info.Id)
	require.NoError(t, err)
	_, err = native.Modify(context.Background(), space.ModifyBatch{ObjectId: created.ObjectID, Dataset: "editor_blocks", Records: []space.RecordModify{{Id: created.FirstParagraphID, Ops: []space.Op{{Type: space.OpSet, Path: "style.unknown", Value: map[string]any{"kind": "future-table", "native": "נִקּוּד e\u0301"}}}}}})
	require.NoError(t, err)
	first := makeText("נִקּוּד e\u0301 — unchanged opaque blocks")
	_, status, err := perform("POST", mutationPath, first, api.EngineBindingResponse{})
	require.NoError(t, err)
	require.Equal(t, 400, status)
	wrong := binding
	wrong.AccountId = "foreign-account"
	_, status, err = perform("POST", mutationPath, first, wrong)
	require.NoError(t, err)
	require.Equal(t, 400, status, "a malformed account header is rejected before document access")
	bad := first
	bad.LogicalID = uuid.NewString()
	call("POST", mutationPath, bad, 409)
	bad = first
	bad.OperationID = strings.ToUpper(first.OperationID)
	call("POST", mutationPath, bad, 400)
	loseACK.Store(true)
	_, _, err = perform("POST", mutationPath, first, binding)
	require.Error(t, err, "the whole committed response must be lost on the transport")
	first.ReconcileOnly = true
	firstReceipt := receipt(first)
	require.True(t, firstReceipt.Replayed)
	repeated := receipt(first)
	require.Equal(t, firstReceipt.ChangeID, repeated.ChangeID)
	require.True(t, repeated.Replayed)
	var historical map[string]any
	require.NoError(t, json.Unmarshal(firstReceipt.Record, &historical))
	require.Equal(t, *first.Text, historical["text"])
	require.Equal(t, map[string]any{"kind": "future-table", "native": "נִקּוּד e\u0301"}, historical["style"].(map[string]any)["unknown"])
	bad = first
	different := "different"
	bad.Text = &different
	call("POST", mutationPath, bad, 409)
	stale := first
	stale.OperationID = uuid.NewString()
	stale.ReconcileOnly = false
	call("POST", mutationPath, stale, 409)
	second := makeText("עריכה מאוחרת")
	_ = receipt(second)
	first.ReconcileOnly = true
	recovered := receipt(first)
	require.Equal(t, firstReceipt.ChangeID, recovered.ChangeID)
	require.Equal(t, firstReceipt.Record, recovered.Record)
	require.Contains(t, markdown().Content, *second.Text)
	unresolved := makeText("never sent")
	unresolved.ReconcileOnly = true
	call("POST", mutationPath, unresolved, 409)
	var history struct {
		Changes []space.ChangeMeta `json:"changes"`
	}
	require.NoError(t, json.Unmarshal(call("POST", object+"/history/query", map[string]any{"limit": 100}, 200), &history))
	require.GreaterOrEqual(t, len(history.Changes), 4)
	call("POST", object+"/history/view", map[string]any{"version": firstReceipt.ChangeID, "dataset": "managed_assets"}, 400)
	view := call("POST", object+"/history/view", map[string]any{"version": firstReceipt.ChangeID, "dataset": "editor_blocks"}, 200)
	require.Contains(t, string(view), "future-table")

	// Two simultaneous deliveries of the SAME intent yield one signed change.
	concurrent := makeText("אישור יחיד")
	type answer struct {
		body   []byte
		status int
		err    error
	}
	answers := make(chan answer, 2)
	var wg sync.WaitGroup
	for range 2 {
		wg.Add(1)
		go func() {
			defer wg.Done()
			raw, status, err := perform("POST", mutationPath, concurrent, binding)
			answers <- answer{raw, status, err}
		}()
	}
	wg.Wait()
	close(answers)
	var change string
	for a := range answers {
		require.NoError(t, a.err)
		require.Equal(t, 200, a.status, string(a.body))
		var got unifiedManagedReceipt
		require.NoError(t, json.Unmarshal(a.body, &got))
		if change == "" {
			change = got.ChangeID
		}
		require.Equal(t, change, got.ChangeID)
	}

	// A same-account native change with copied operation traces on ANOTHER
	// block cannot ACK a target whose desired text merely already exists.
	other, err := editor.CreateCurrentWriter(context.Background(), native, created.ObjectID, "editor_blocks", editor.CreateInput{Type: "text", Text: "unrelated block"})
	require.NoError(t, err)
	require.Len(t, other.RecordIds, 1)
	poisoned := makeText(*concurrent.Text)
	poisonHash, err := unifiedMutationFingerprint(binding.AccountId, info.Id, created.ObjectID, poisoned)
	require.NoError(t, err)
	poisonResult, err := native.Modify(context.Background(), space.ModifyBatch{ObjectId: created.ObjectID, Dataset: "editor_blocks",
		TraceIds: []string{"unified-document-operation:" + poisoned.OperationID, "unified-document-fingerprint:" + poisonHash},
		Records:  []space.RecordModify{{Id: other.RecordIds[0], Ops: []space.Op{{Type: space.OpSet, Path: "text", Value: "unrelated native write"}}}}})
	require.NoError(t, err)
	require.Empty(t, poisonResult.Rejections)
	poisoned.ReconcileOnly = true
	var poisonError api.ErrorEnvelope
	require.NoError(t, json.Unmarshal(call("POST", mutationPath, poisoned, 409), &poisonError))
	require.Equal(t, "unified_document.invalid_receipt", poisonError.Error.Code)
	require.Contains(t, markdown().Content, *concurrent.Text)

	properties := objectMutation("properties", map[string]json.RawMessage{"name": json.RawMessage(`"כותרת לחיפוש"`), "description": json.RawMessage(`"תיאור משותף"`), "tags": json.RawMessage(`["תורה","משותף"]`)})
	propertiesReceipt := receipt(properties)
	require.Equal(t, "objects", propertiesReceipt.Dataset)
	query := func(input map[string]any) managedWorkspacePage {
		t.Helper()
		var page managedWorkspacePage
		require.NoError(t, json.Unmarshal(call("POST", base+"/query", input, 200), &page))
		return page
	}
	require.Len(t, query(map[string]any{"limit": 100, "search": "לחיפוש", "tags": []string{"תורה"}}).Documents, 1)
	require.Empty(t, query(map[string]any{"limit": 100, "search": "no-match"}).Documents)
	trash := objectMutation("trash", nil)
	trashReceipt := receipt(trash)
	require.Empty(t, query(map[string]any{"limit": 100}).Documents)
	require.Len(t, query(map[string]any{"limit": 100, "state": "trash"}).Documents, 1)
	require.Len(t, query(map[string]any{"limit": 100, "state": "all"}).Documents, 1)
	restore := objectMutation("restore", nil)
	_ = receipt(restore)
	require.Len(t, query(map[string]any{"limit": 100}).Documents, 1)
	trash.ReconcileOnly = true
	require.Equal(t, trashReceipt.ChangeID, receipt(trash).ChangeID)
	require.Len(t, query(map[string]any{"limit": 100}).Documents, 1, "historical trash ACK must not delete restored object again")

	// Reopen the same native database. Old capture is used only for status;
	// header identity is rebound to the current engine. No second store exists.
	oldRun := binding.RunId
	call("DELETE", "/v1/auth", nil, 204)
	call("POST", "/v1/auth", map[string]any{"mnemonic": auth.Mnemonic}, 200)
	call("POST", mutationPath, first, 409)
	require.NoError(t, json.Unmarshal(call("GET", "/v1/auth/engine-binding", nil, 200), &binding))
	require.NotEqual(t, oldRun, binding.RunId)
	require.Equal(t, firstReceipt.ChangeID, receipt(first).ChangeID)
	require.Contains(t, markdown().Content, *concurrent.Text)
	var identity space.ManagedDocumentIdentity
	require.NoError(t, json.Unmarshal(call("GET", object+"/identity", nil, 200), &identity))
	require.Equal(t, logicalID, identity.LogicalID)
	// Real other account cannot read or mutate the former account's Space.
	call("DELETE", "/v1/auth", nil, 204)
	call("POST", "/v1/auth", map[string]any{}, 200)
	require.NoError(t, json.Unmarshal(call("GET", "/v1/auth/engine-binding", nil, 200), &binding))
	require.NotEqual(t, auth.AccountId, binding.AccountId)
	_, status, err = perform("POST", mutationPath, first, binding)
	require.NoError(t, err)
	require.Contains(t, []int{403, 404}, status)
	t.Log("PASS native HTTP: stable identity, Unicode/opaque preservation, CAS, exactly-once local retries, signed lost-ACK reconciliation, concurrent delivery, metadata/search/tags, recoverable bin, history, reopen and foreign-account denial")
}

func TestUnifiedIntentRejectsAmbiguousJSON(t *testing.T) {
	for _, raw := range []string{
		`{"operationId":"one","operationId":"two"}`,
		`{"operationId":"one","OperationId":"two"}`,
		`{"properties":{"name":"one","name":"two"}}`,
		`{} {}`,
		`null`,
		"{\"text\":\"\xff\"}",
	} {
		req := httptest.NewRequest(http.MethodPost, "/", strings.NewReader(raw))
		rec := httptest.NewRecorder()
		_, ok := bindUnifiedBody[unifiedManagedMutation](echo.New().NewContext(req, rec))
		require.False(t, ok)
		require.Equal(t, http.StatusBadRequest, rec.Code)
	}
	valid := unifiedManagedMutation{OperationID: uuid.NewString(), LogicalID: uuid.NewString(), Action: "properties", IfStartedAt: "run", IfApplySeq: 1, IfPropertiesVersion: json.RawMessage(`{"any":{"name":"version"}}`), Properties: map[string]json.RawMessage{"name": json.RawMessage(`null`)}}
	require.False(t, validateUnifiedMutation(valid), "JSON null must not silently become an empty title")
	valid.Properties["name"] = json.RawMessage(`""`)
	require.True(t, validateUnifiedMutation(valid))
}

func TestUnifiedMutationFingerprintPreservesExactText(t *testing.T) {
	base := unifiedManagedMutation{OperationID: uuid.NewString(), LogicalID: uuid.NewString(), Action: "text", IfStartedAt: "run", IfVersion: "version", BlockID: "block"}
	a, b := "é", "e\u0301"
	base.Text = &a
	one, err := unifiedMutationFingerprint("a", "s", "o", base)
	require.NoError(t, err)
	base.ReconcileOnly = true
	retry, err := unifiedMutationFingerprint("a", "s", "o", base)
	require.NoError(t, err)
	require.Equal(t, one, retry)
	base.Text = &b
	two, err := unifiedMutationFingerprint("a", "s", "o", base)
	require.NoError(t, err)
	require.NotEqual(t, one, two)
	for _, scope := range [][3]string{{"other", "s", "o"}, {"a", "other", "o"}, {"a", "s", "other"}} {
		got, err := unifiedMutationFingerprint(scope[0], scope[1], scope[2], base)
		require.NoError(t, err)
		require.NotEqual(t, two, got, fmt.Sprint(scope))
	}
}
