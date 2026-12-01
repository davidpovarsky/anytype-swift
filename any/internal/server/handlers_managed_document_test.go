package server

import (
	"bytes"
	"context"
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/api"
	"github.com/anyproto/any/internal/config"
	"github.com/stretchr/testify/require"
)

// Exercise the real HTTP router and SDK on disposable data without joining a
// network. App editor and multi-device acceptance remain separate.
func TestManagedDocumentAuthenticatedHTTPRoundtrip(t *testing.T) {
	managedDocumentHTTPRoundtrip(t, false)
}

func TestManagedDocumentBoundHTTPRoundtrip(t *testing.T) {
	managedDocumentHTTPRoundtrip(t, true)
}

func managedDocumentHTTPRoundtrip(t *testing.T, bound bool) {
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

	call := func(method, path string, value any, want int) []byte {
		t.Helper()
		var body []byte
		var err error
		if value != nil {
			body, err = json.Marshal(value)
			require.NoError(t, err)
		}
		req, err := http.NewRequest(method, server.URL+path, bytes.NewReader(body))
		require.NoError(t, err)
		req.Header.Set("Content-Type", "application/json")
		req.Header.Set(api.ControlTokenHeader, d.controlToken)
		if bound && binding.RunId != "" {
			req.Header.Set(api.ExpectedAccountHeader, binding.AccountId)
			req.Header.Set(api.ExpectedRunHeader, binding.RunId)
		}
		response, err := client.Do(req)
		require.NoError(t, err)
		defer response.Body.Close()
		data, err := io.ReadAll(io.LimitReader(response.Body, 4<<20))
		require.NoError(t, err)
		var failure api.ErrorEnvelope
		if response.StatusCode != want {
			_ = json.Unmarshal(data, &failure)
		}
		require.Equal(t, want, response.StatusCode, "%s %s error=%s", method, path, failure.Error.Code)
		return data
	}

	if pinkhaMobileBuild {
		for _, token := range []string{"", strings.Repeat("b", 64)} {
			req, err := http.NewRequest(http.MethodGet, server.URL+"/v1/pinkha/capabilities", nil)
			require.NoError(t, err)
			if token != "" {
				req.Header.Set(api.ControlTokenHeader, token)
			}
			res, err := client.Do(req)
			require.NoError(t, err)
			res.Body.Close()
			require.Equal(t, http.StatusForbidden, res.StatusCode)
		}
	}
	call(http.MethodGet, "/v1/pinkha/capabilities", nil, http.StatusUnauthorized)
	var account api.AuthResponse
	require.NoError(t, json.Unmarshal(call(http.MethodPost, "/v1/auth", map[string]any{}, http.StatusOK), &account))
	require.NotEmpty(t, account.AccountId)
	require.NotEmpty(t, account.Mnemonic)
	var auth api.AuthStatusResponse
	require.NoError(t, json.Unmarshal(call(http.MethodGet, "/v1/auth", nil, http.StatusOK), &auth))
	require.True(t, auth.Authorized)
	require.Equal(t, account.AccountId, auth.AccountId)
	if bound {
		require.NoError(t, json.Unmarshal(call(http.MethodGet, "/v1/auth/engine-binding", nil, http.StatusOK), &binding))
	}

	var capabilities map[string]any
	require.NoError(t, json.Unmarshal(call(http.MethodGet, "/v1/pinkha/capabilities", nil, http.StatusOK), &capabilities))
	require.Equal(t, float64(1), capabilities["managedPlaintextDocuments"])
	var sp api.SpaceInfo
	require.NoError(t, json.Unmarshal(call(http.MethodPost, "/v1/spaces", map[string]any{"name": "Synthetic managed acceptance"}, http.StatusCreated), &sp))
	base := "/v1/spaces/" + sp.Id
	managedBase := "/v1/pinkha/bound/spaces/" + sp.Id + "/managed-documents"
	nativeSpace, err := d.sdk.Spaces().Get(context.Background(), sp.Id)
	require.NoError(t, err)
	bootstrap, err := space.CreateCurrentWriter(context.Background(), nativeSpace, space.CreateObjectOpts{Type: "page", ManagedPlaintext: true})
	require.NoError(t, err, "native managed bootstrap")
	create := func(managed bool) string {
		var created api.ObjectsCreateResponse
		createPath := base + "/pinkha/objects"
		if bound && managed {
			createPath = managedBase
		}
		body := map[string]any{"type": "page", "managedPlaintext": managed,
			"initialProperties": map[string]any{"any": map[string]any{"name": "מסמך בדיקה"}}}
		require.NoError(t, json.Unmarshal(call(http.MethodPost, createPath, body, http.StatusCreated), &created))
		require.NotEmpty(t, created.ObjectId)
		return created.ObjectId
	}
	objectID, ordinaryID := create(true), create(false)
	if bound {
		require.Equal(t, float64(1), capabilities["managedDocumentWorkspace"])
		t.Run("managed-only-keyset-discovery", func(t *testing.T) {
			checkManagedWorkspaceDiscovery(t, call, managedBase+"/query", bootstrap.ObjectID, objectID, ordinaryID)
		})
	}
	checkClass := func(id string, expected bool) {
		classPath := base + "/pinkha/managed-documents/" + id
		if bound {
			classPath = managedBase + "/" + id
		}
		var root struct {
			ObjectID string `json:"objectId"`
			SpaceID  string `json:"spaceId"`
			Managed  bool   `json:"managedPlaintext"`
		}
		require.NoError(t, json.Unmarshal(call(http.MethodGet, classPath, nil, http.StatusOK), &root))
		require.Equal(t, id, root.ObjectID)
		require.Equal(t, sp.Id, root.SpaceID)
		require.Equal(t, expected, root.Managed)
	}
	checkClass(objectID, true)
	checkClass(ordinaryID, false)
	objectPath := base + "/objects/" + objectID
	blockPath := base + "/pinkha/objects/" + objectID + "/editor/editor_blocks/blocks"
	if bound {
		objectPath = managedBase + "/" + objectID
		blockPath = objectPath + "/editor/editor_blocks/blocks"
	}
	var added api.ModifyResult
	require.NoError(t, json.Unmarshal(call(http.MethodPost, blockPath,
		map[string]any{"type": "paragraph", "text": "שלום Notebook ↔ Pinkha"}, http.StatusCreated), &added))
	require.Len(t, added.RecordIds, 1)
	require.NotEmpty(t, added.VersionId)
	metadataPath := base + "/objects/" + objectID
	queryPath := base + "/query"
	if bound {
		metadataPath = objectPath + "/object"
		queryPath = objectPath + "/query"
	}
	var metadata map[string]any
	require.NoError(t, json.Unmarshal(call(http.MethodGet, metadataPath, nil, http.StatusOK), &metadata))
	require.Equal(t, objectID, metadata["objectId"])
	var listing struct {
		Records []block `json:"records"`
		Total   int     `json:"total"`
		HasNext bool    `json:"hasNext"`
	}
	query := map[string]any{"objectId": objectID, "dataset": "editor_blocks", "limit": 10001, "includeTotal": true, "sort": []string{"nav.pos", "id"}}
	require.NoError(t, json.Unmarshal(call(http.MethodPost, queryPath, query, http.StatusOK), &listing))
	require.Len(t, listing.Records, 1)
	require.Equal(t, 1, listing.Total)
	require.False(t, listing.HasNext)
	require.Equal(t, added.RecordIds[0], listing.Records[0].Id)
	markdownPath := objectPath + "/editor/editor_blocks/markdown"
	var before api.MarkdownDocument
	require.NoError(t, json.Unmarshal(call(http.MethodGet, markdownPath, nil, http.StatusOK), &before))
	require.Contains(t, before.Content, "שלום Notebook ↔ Pinkha")
	require.NotEmpty(t, before.Version)
	if bound {
		for _, missing := range []map[string]any{
			{"set": map[string]any{"text": "must not commit"}},
			{"set": map[string]any{"text": "must not commit"}, "ifVersion": before.Version},
			{"set": map[string]any{"text": "must not commit"}, "ifStartedAt": d.startedAt.Format(time.RFC3339Nano)},
			{"set": map[string]any{"text": "must not commit"}, "ifVersion": "", "ifStartedAt": ""},
			{"set": map[string]any{}, "ifVersion": "", "ifStartedAt": ""},
		} {
			call(http.MethodPatch, objectPath+"/editor/editor_blocks/blocks/"+added.RecordIds[0], missing, http.StatusBadRequest)
			var unchanged api.MarkdownDocument
			require.NoError(t, json.Unmarshal(call(http.MethodGet, markdownPath, nil, http.StatusOK), &unchanged))
			require.Equal(t, before, unchanged, "missing CAS must leave content and native editor version unchanged")
		}
	}
	// Alternate legacy routes remain available, but every local managed write
	// now uses the immutable class's final native writer fence.
	legacyBlock := base + "/objects/" + objectID + "/editor/editor_blocks/blocks/" + added.RecordIds[0]
	call(http.MethodPatch, legacyBlock, map[string]any{"set": map[string]any{"text": "legacy route with native managed fence"}}, http.StatusOK)
	var legacy api.MarkdownDocument
	require.NoError(t, json.Unmarshal(call(http.MethodGet, markdownPath, nil, http.StatusOK), &legacy))
	require.NotEqual(t, before.Version, legacy.Version)
	require.Contains(t, legacy.Content, "legacy route with native managed fence")
	call(http.MethodPatch, legacyBlock, map[string]any{}, http.StatusOK)
	var noop api.MarkdownDocument
	require.NoError(t, json.Unmarshal(call(http.MethodGet, markdownPath, nil, http.StatusOK), &noop))
	require.Equal(t, legacy, noop, "managed empty patch checks authority without appending")
	before = legacy
	patch := map[string]any{"set": map[string]any{"text": "שינוי מאומת"},
		"ifVersion": before.Version, "ifStartedAt": d.startedAt.Format(time.RFC3339Nano)}
	var changed api.BlockConditionalPatchResponse
	require.NoError(t, json.Unmarshal(call(http.MethodPatch, objectPath+"/editor/editor_blocks/blocks/"+added.RecordIds[0],
		patch, http.StatusOK), &changed))
	require.Equal(t, added.RecordIds, changed.RecordIds)
	require.NotEmpty(t, changed.VersionId)
	require.NotEmpty(t, changed.EditorVersion)
	call(http.MethodPatch, objectPath+"/editor/editor_blocks/blocks/"+added.RecordIds[0], patch, http.StatusConflict)
	var after api.MarkdownDocument
	require.NoError(t, json.Unmarshal(call(http.MethodGet, markdownPath, nil, http.StatusOK), &after))
	require.Contains(t, after.Content, "שינוי מאומת")
	require.Equal(t, changed.EditorVersion, after.Version)

	// Ordinary encrypted roots keep their existing unconditional/no-op API.
	ordinaryPath := base + "/objects/" + ordinaryID
	var ordinaryBlock api.ModifyResult
	require.NoError(t, json.Unmarshal(call(http.MethodPost, base+"/pinkha/objects/"+ordinaryID+"/editor/editor_blocks/blocks",
		map[string]any{"type": "paragraph", "text": "ordinary encrypted before"}, http.StatusCreated), &ordinaryBlock))
	require.Len(t, ordinaryBlock.RecordIds, 1)
	ordinaryPatch := ordinaryPath + "/editor/editor_blocks/blocks/" + ordinaryBlock.RecordIds[0]
	call(http.MethodPatch, ordinaryPatch, map[string]any{"set": map[string]any{"text": "ordinary encrypted after"}}, http.StatusOK)
	var ordinaryBefore, ordinaryAfter api.MarkdownDocument
	require.NoError(t, json.Unmarshal(call(http.MethodGet, ordinaryPath+"/editor/editor_blocks/markdown", nil, http.StatusOK), &ordinaryBefore))
	call(http.MethodPatch, ordinaryPatch, map[string]any{}, http.StatusOK)
	require.NoError(t, json.Unmarshal(call(http.MethodGet, ordinaryPath+"/editor/editor_blocks/markdown", nil, http.StatusOK), &ordinaryAfter))
	require.Equal(t, ordinaryBefore, ordinaryAfter)
	require.Contains(t, ordinaryAfter.Content, "ordinary encrypted after")

	call(http.MethodDelete, "/v1/auth", nil, http.StatusNoContent)
	call(http.MethodGet, markdownPath, nil, http.StatusUnauthorized)
	call(http.MethodPost, "/v1/auth", map[string]any{"mnemonic": account.Mnemonic}, http.StatusOK)
	if bound {
		call(http.MethodGet, markdownPath, nil, http.StatusConflict)
		call(http.MethodPost, managedBase+"/query", map[string]any{"limit": 100}, http.StatusConflict)
		previous := binding.RunId
		require.NoError(t, json.Unmarshal(call(http.MethodGet, "/v1/auth/engine-binding", nil, http.StatusOK), &binding))
		require.NotEqual(t, previous, binding.RunId)
	}
	checkClass(objectID, true)
	checkClass(ordinaryID, false)
	var reopened api.MarkdownDocument
	require.NoError(t, json.Unmarshal(call(http.MethodGet, markdownPath, nil, http.StatusOK), &reopened))
	require.Equal(t, after, reopened, "native engine reopen preserves document identity and editor version")
}

func checkManagedWorkspaceDiscovery(t *testing.T, call func(string, string, any, int) []byte,
	path string, bootstrapID, objectID, ordinaryID string) {
	t.Helper()
	for _, body := range []map[string]any{
		{"limit": 0}, {"limit": 101}, {"limit": 1, "afterId": "../spaces"},
		{"limit": 1, "afterId": "x/y"}, {"limit": 1, "afterId": "x%2fy"},
		{"limit": 1, "afterId": "x?y"}, {"limit": 1, "afterId": "x#y"},
		{"limit": 1, "filter": map[string]any{}},
	} {
		call(http.MethodPost, path, body, http.StatusBadRequest)
	}
	found := map[string]bool{}
	after, emptyPages, pages := "", 0, 0
	for {
		pages++
		require.LessOrEqual(t, pages, 16, "the cursor must make bounded forward progress")
		var page managedWorkspacePage
		require.NoError(t, json.Unmarshal(call(http.MethodPost, path,
			map[string]any{"limit": 1, "afterId": after}, http.StatusOK), &page))
		require.LessOrEqual(t, len(page.Documents), 1)
		if len(page.Documents) == 0 {
			emptyPages++
		}
		for _, doc := range page.Documents {
			require.NotEqual(t, ordinaryID, doc.ObjectID, "ordinary root metadata must never appear")
			require.Greater(t, doc.ObjectID, after)
			require.False(t, found[doc.ObjectID], "duplicate page row")
			found[doc.ObjectID] = true
		}
		if page.NextAfterID == nil {
			break
		}
		require.Greater(t, *page.NextAfterID, after)
		after = *page.NextAfterID
	}
	require.Equal(t, map[string]bool{bootstrapID: true, objectID: true}, found)
	require.Positive(t, emptyPages, "the ordinary object is not returned as a document row")
	var all managedWorkspacePage
	require.NoError(t, json.Unmarshal(call(http.MethodPost, path,
		map[string]any{"limit": 100}, http.StatusOK), &all))
	require.Len(t, all.Documents, 2)
	require.Nil(t, all.NextAfterID)

	t.Run("display-title-bound", func(t *testing.T) {
		createTitle := func(title string) string {
			var made api.ObjectsCreateResponse
			require.NoError(t, json.Unmarshal(call(http.MethodPost, strings.TrimSuffix(path, "/query"),
				map[string]any{"type": "page", "managedPlaintext": true,
					"initialProperties": map[string]any{"any": map[string]any{"name": title}}},
				http.StatusCreated), &made))
			return made.ObjectId
		}
		id := createTitle(strings.Repeat("t", 16384))
		var page managedWorkspacePage
		require.NoError(t, json.Unmarshal(call(http.MethodPost, path,
			map[string]any{"limit": 100}, http.StatusOK), &page))
		found := false
		for _, doc := range page.Documents {
			if doc.ObjectID == id {
				found = true
				require.Len(t, doc.Title, 16384)
			}
		}
		require.True(t, found)
		createTitle(strings.Repeat("t", 16385))
		call(http.MethodPost, path, map[string]any{"limit": 100}, http.StatusRequestEntityTooLarge)
	})
}
