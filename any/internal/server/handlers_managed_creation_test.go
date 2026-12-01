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
	"github.com/stretchr/testify/require"
)

// Real authenticated HTTP + native engine + both native stores. The deliberate
// connection drop loses the whole creation ACK; recovery uses only the original
// logical UUID, including after the SDK is closed and its database reopened.
func TestManagedCreationLogicalHTTPRecovery(t *testing.T) {
	d := newUnauthorizedDeps(t)
	d.cfg.Mode = config.ModeManaged
	d.cfg.Network.NodeconfPath = ""
	d.cfg.Network.Nodeconf = string(config.NodeconfPlaceholder())
	d.controlToken = strings.Repeat("a", 64)
	router := buildEcho(d)
	var loseACK atomic.Bool
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Method == http.MethodPost && strings.HasSuffix(r.URL.Path, "/managed-documents/creations") && loseACK.CompareAndSwap(true, false) {
			recorder := httptest.NewRecorder()
			router.ServeHTTP(recorder, r)
			if recorder.Code != http.StatusCreated {
				t.Errorf("injected lost ACK: native create status %d", recorder.Code)
			}
			connection, _, err := w.(http.Hijacker).Hijack()
			if err == nil {
				connection.Close()
			}
			return
		}
		router.ServeHTTP(w, r)
	}))
	defer server.Close()
	client := server.Client()
	client.Timeout = 45 * time.Second
	var binding api.EngineBindingResponse
	perform := func(method, path string, value any) ([]byte, int, error) {
		encoded, err := json.Marshal(value)
		if err != nil {
			return nil, 0, err
		}
		if value == nil {
			encoded = nil
		}
		req, err := http.NewRequest(method, server.URL+path, bytes.NewReader(encoded))
		if err != nil {
			return nil, 0, err
		}
		req.Header.Set("Content-Type", "application/json")
		req.Header.Set(api.ControlTokenHeader, d.controlToken)
		if binding.RunId != "" {
			req.Header.Set(api.ExpectedAccountHeader, binding.AccountId)
			req.Header.Set(api.ExpectedRunHeader, binding.RunId)
		}
		response, err := client.Do(req)
		if err != nil {
			return nil, 0, err
		}
		defer response.Body.Close()
		data, err := io.ReadAll(io.LimitReader(response.Body, 4<<20))
		return data, response.StatusCode, err
	}
	call := func(method, path string, value any, want int) []byte {
		t.Helper()
		data, status, err := perform(method, path, value)
		require.NoError(t, err)
		if status != want {
			var fail api.ErrorEnvelope
			_ = json.Unmarshal(data, &fail)
			t.Fatalf("%s %s status=%d want=%d code=%s", method, path, status, want, fail.Error.Code)
		}
		return data
	}
	var auth api.AuthResponse
	require.NoError(t, json.Unmarshal(call("POST", "/v1/auth", map[string]any{}, 200), &auth))
	require.NoError(t, json.Unmarshal(call("GET", "/v1/auth/engine-binding", nil, 200), &binding))
	var caps map[string]any
	require.NoError(t, json.Unmarshal(call("GET", "/v1/pinkha/capabilities", nil, 200), &caps))
	require.Equal(t, float64(2), caps["managedDocumentCreation"])
	require.Equal(t, float64(1), caps["managedDocumentCreationResume"])
	var sp api.SpaceInfo
	require.NoError(t, json.Unmarshal(call("POST", "/v1/spaces", map[string]any{"name": "Disposable logical creation acceptance"}, 201), &sp))
	base := "/v1/pinkha/bound/spaces/" + sp.Id + "/managed-documents"
	decode := func(raw []byte) space.ManagedDocumentCreation {
		t.Helper()
		var out space.ManagedDocumentCreation
		require.NoError(t, json.Unmarshal(raw, &out))
		return out
	}
	read := func(id string) space.ManagedDocumentCreation {
		return decode(call("GET", base+"/creations/"+id, nil, 200))
	}
	firstID := "78b321d1-95f0-43ae-86e1-4ebd9d01df06"
	input := map[string]any{"managedPlaintext": true, "logicalId": firstID, "title": "מסמך יציב", "initialParagraph": "תוכן מקורי"}
	require.Equal(t, "absent", read(firstID).State)
	call("POST", base+"/creations/"+firstID+"/resume", input, 409)
	require.Equal(t, "absent", read(firstID).State)
	for _, invalid := range []map[string]any{
		{"managedPlaintext": false, "logicalId": firstID, "title": "title"},
		{"managedPlaintext": true, "logicalId": "../other", "title": "title"},
		{"managedPlaintext": true, "logicalId": strings.ToUpper(firstID), "title": "title"},
		{"managedPlaintext": true, "logicalId": firstID, "title": strings.Repeat("x", 513)},
		{"managedPlaintext": true, "logicalId": firstID, "title": "title", "initialParagraph": strings.Repeat("x", 65537)},
		{"managedPlaintext": true, "logicalId": firstID, "title": "title", "fingerprint": strings.Repeat("0", 64)},
	} {
		call("POST", base+"/creations", invalid, 400)
	}
	require.Equal(t, "absent", read(firstID).State)
	loseACK.Store(true)
	_, _, err := perform("POST", base+"/creations", input)
	require.Error(t, err)
	recovered := read(firstID)
	require.Equal(t, "complete", recovered.State)
	require.NotEmpty(t, recovered.ObjectID)
	require.NotEmpty(t, recovered.FirstParagraphID)
	require.Len(t, recovered.Fingerprint, 64)
	var identity space.ManagedDocumentIdentity
	require.NoError(t, json.Unmarshal(call("GET", base+"/"+recovered.ObjectID+"/identity", nil, 200), &identity))
	require.Equal(t, firstID, identity.LogicalID)
	require.Equal(t, recovered.Fingerprint, identity.Fingerprint)
	markdown := func(id string) api.MarkdownDocument {
		t.Helper()
		var result api.MarkdownDocument
		require.NoError(t, json.Unmarshal(call("GET", base+"/"+id+"/editor/editor_blocks/markdown", nil, 200), &result))
		return result
	}
	before := markdown(recovered.ObjectID)
	require.Contains(t, before.Content, "תוכן מקורי")
	repeated := decode(call("POST", base+"/creations", input, 201))
	require.Equal(t, recovered, repeated)
	resumedKnown := decode(call("POST", base+"/creations/"+firstID+"/resume", input, 201))
	require.Equal(t, recovered, resumedKnown)
	require.Equal(t, before, markdown(recovered.ObjectID), "known success must not append")
	conflicting := map[string]any{"managedPlaintext": true, "logicalId": firstID, "title": "changed", "initialParagraph": "must not append"}
	call("POST", base+"/creations", conflicting, 409)
	call("POST", base+"/creations/"+firstID+"/resume", conflicting, 409)
	require.Equal(t, before, markdown(recovered.ObjectID))
	// Six concurrent requests allocate exactly one native root and paragraph.
	concurrentID := "78b321d1-95f0-43ae-86e1-4ebd9d01df07"
	concurrent := map[string]any{"managedPlaintext": true, "logicalId": concurrentID, "title": "Concurrent", "initialParagraph": "one paragraph"}
	type answer struct {
		result space.ManagedDocumentCreation
		err    error
	}
	answers := make(chan answer, 6)
	var group sync.WaitGroup
	for range 6 {
		group.Add(1)
		go func() {
			defer group.Done()
			data, status, err := perform("POST", base+"/creations", concurrent)
			var result space.ManagedDocumentCreation
			if err == nil && status != 201 {
				err = fmt.Errorf("concurrent status %d", status)
			}
			if err == nil {
				err = json.Unmarshal(data, &result)
			}
			answers <- answer{result, err}
		}()
	}
	group.Wait()
	close(answers)
	winner := read(concurrentID)
	require.Equal(t, "complete", winner.State)
	for result := range answers {
		require.NoError(t, result.err)
		require.Equal(t, winner, result.result)
	}
	var page managedWorkspacePage
	require.NoError(t, json.Unmarshal(call("POST", base+"/query", map[string]any{"limit": 100}, 200), &page))
	require.Len(t, page.Documents, 2, "each stable UUID must have exactly one discoverable root")
	// Reopen the same real SDK database after sign-out/engine teardown.
	oldRun := binding.RunId
	call("DELETE", "/v1/auth", nil, 204)
	call("POST", "/v1/auth", map[string]any{"mnemonic": auth.Mnemonic}, 200)
	call("GET", base+"/creations/"+firstID, nil, 409)
	require.NoError(t, json.Unmarshal(call("GET", "/v1/auth/engine-binding", nil, 200), &binding))
	require.NotEqual(t, oldRun, binding.RunId)
	require.Equal(t, recovered, read(firstID))
	require.Equal(t, winner, read(concurrentID))
	require.Equal(t, recovered, decode(call("POST", base+"/creations", input, 201)))
	require.Equal(t, before, markdown(recovered.ObjectID))
	// A later paragraph edit is retained when the original creation is retried.
	legacy := "/v1/spaces/" + sp.Id + "/objects/" + recovered.ObjectID + "/editor/editor_blocks/blocks/" + recovered.FirstParagraphID
	call("PATCH", legacy, map[string]any{"set": map[string]any{"text": "later edit"}}, 200)
	edited := markdown(recovered.ObjectID)
	require.Contains(t, edited.Content, "later edit")
	modified := decode(call("POST", base+"/creations", input, 201))
	require.Equal(t, "complete-modified", modified.State)
	require.Equal(t, recovered.FirstParagraphID, modified.FirstParagraphID)
	require.Equal(t, edited, markdown(recovered.ObjectID))
	// Root deletion remains a permanent refusal, not a recipe for resurrection.
	native, err := d.sdk.Spaces().Get(context.Background(), sp.Id)
	require.NoError(t, err)
	_, err = native.Modify(context.Background(), space.ModifyBatch{ObjectId: recovered.ObjectID, Dataset: "editor_blocks", Records: []space.RecordModify{{Id: recovered.FirstParagraphID, Ops: []space.Op{{Type: space.OpDelete}}}}})
	require.NoError(t, err)
	require.Equal(t, "complete-deleted", read(firstID).State)
	deletedParagraph := markdown(recovered.ObjectID)
	call("POST", base+"/creations", input, 409)
	call("POST", base+"/creations/"+firstID+"/resume", input, 409)
	require.Equal(t, deletedParagraph, markdown(recovered.ObjectID), "original first paragraph must never be resurrected")
	require.NoError(t, native.Objects().Delete(context.Background(), winner.ObjectID))
	require.Equal(t, "deleted", read(concurrentID).State)
	call("POST", base+"/creations", concurrent, 409)
	require.Equal(t, "deleted", read(concurrentID).State)
	t.Log("PASS actual authenticated HTTP: full lost ACK, stable signed identity, different-input refusal, concurrent one-root create, database reopen, later-edit preservation, tombstone refusal")
}
