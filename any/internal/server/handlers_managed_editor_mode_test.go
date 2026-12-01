package server

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"strings"
	"testing"
	"time"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/api"
	"github.com/anyproto/any/internal/config"
	"github.com/anyproto/any/internal/markdown"
	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
)

// Actual embedded gateway + original SDK/Store/activation journal. Mode is
// observed through HTTP; the seed is produced only by the existing public
// native activation API, never by hand-constructing a control record.
func TestManagedEditorModeBoundNativeTransition(t *testing.T) {
	if !pinkhaMobileBuild {
		t.Skip("requires the original embedded mobile gateway; run with -tags mobile")
	}
	d := newUnauthorizedDeps(t)
	d.cfg.Mode = config.ModeManaged
	d.cfg.Network.NodeconfPath = ""
	d.cfg.Network.Nodeconf = string(config.NodeconfPlaceholder())
	d.controlToken = strings.Repeat("d", 64)
	server := httptest.NewServer(buildEcho(d))
	defer server.Close()
	client := server.Client()
	client.Timeout = 30 * time.Second
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Minute)
	defer cancel()
	var binding api.EngineBindingResponse

	request := func(method, path string, body any, owner api.EngineBindingResponse, want int) ([]byte, http.Header) {
		t.Helper()
		var rawBody []byte
		var err error
		if body != nil {
			rawBody, err = json.Marshal(body)
			require.NoError(t, err)
		}
		req, err := http.NewRequestWithContext(ctx, method, server.URL+path, bytes.NewReader(rawBody))
		require.NoError(t, err)
		req.Header.Set("Content-Type", "application/json")
		req.Header.Set(api.ControlTokenHeader, d.controlToken)
		if owner.RunId != "" {
			req.Header.Set(api.ExpectedAccountHeader, owner.AccountId)
			req.Header.Set(api.ExpectedRunHeader, owner.RunId)
		}
		resp, err := client.Do(req)
		require.NoError(t, err)
		defer resp.Body.Close()
		raw, err := io.ReadAll(io.LimitReader(resp.Body, 1<<20))
		require.NoError(t, err)
		var failure api.ErrorEnvelope
		if resp.StatusCode != want {
			_ = json.Unmarshal(raw, &failure)
		}
		require.Equal(t, want, resp.StatusCode, "%s %s error=%s reason=%s",
			method, path, failure.Error.Code, failure.Error.Message)
		return raw, resp.Header
	}
	call := func(method, path string, body any, want int) []byte {
		t.Helper()
		raw, _ := request(method, path, body, binding, want)
		return raw
	}
	call("POST", "/v1/auth", map[string]any{}, 200)
	require.NoError(t, json.Unmarshal(call("GET", "/v1/auth/engine-binding", nil, 200), &binding))
	var info api.SpaceInfo
	require.NoError(t, json.Unmarshal(call("POST", "/v1/spaces",
		map[string]any{"name": "Synthetic native editor mode acceptance"}, 201), &info))
	base := "/v1/pinkha/bound/spaces/" + info.Id + "/managed-documents"
	for _, path := range []string{"/v1/pinkha/capabilities", base + "/capabilities"} {
		var capabilities map[string]json.RawMessage
		require.NoError(t, json.Unmarshal(call("GET", path, nil, 200), &capabilities))
		var modeVersion int
		require.NoError(t, json.Unmarshal(capabilities["managedDocumentEditorMode"], &modeVersion))
		require.Equal(t, 1, modeVersion)
	}
	native, err := d.sdk.Spaces().Get(ctx, info.Id)
	require.NoError(t, err)

	// Old P1 class-only roots keep their original read/edit mode. Observation
	// cannot assign them a new logical identity.
	var old api.ObjectsCreateResponse
	require.NoError(t, json.Unmarshal(call("POST", base, map[string]any{
		"type": "page", "managedPlaintext": true,
		"initialProperties": map[string]any{"any": map[string]any{"name": "Original P1 class only"}},
	}, 201), &old))
	var oldMode space.ManagedDocumentEditorModeObservation
	require.NoError(t, json.Unmarshal(call("GET", base+"/"+old.ObjectId+"/editor-mode", nil, 200), &oldMode))
	require.Equal(t, space.ManagedDocumentEditorModeLegacy, oldMode.Mode)
	_, err = space.ReadManagedDocumentIdentity(ctx, native, old.ObjectId)
	require.ErrorIs(t, err, space.ErrManagedLogicalIdentityAbsent)

	var created space.ManagedDocumentCreation
	require.NoError(t, json.Unmarshal(call("POST", base+"/creations", map[string]any{
		"managedPlaintext": true, "logicalId": uuid.NewString(),
		"title": "מסמך מקורי", "initialParagraph": "שָׁלוֹם e\u0301",
	}, 201), &created))
	object := base + "/" + created.ObjectID
	readMode := func() (space.ManagedDocumentEditorModeObservation, []byte) {
		t.Helper()
		raw, headers := request("GET", object+"/editor-mode", nil, binding, 200)
		require.Equal(t, binding.AccountId, headers.Get(api.BoundAccountHeader))
		require.Equal(t, binding.RunId, headers.Get(api.BoundRunHeader))
		var value space.ManagedDocumentEditorModeObservation
		require.NoError(t, json.Unmarshal(raw, &value))
		require.Equal(t, space.ManagedDocumentEditorModeContract, value.Contract)
		require.Equal(t, info.Id, value.SpaceID)
		require.Equal(t, created.ObjectID, value.ObjectID)
		require.True(t, value.CurrentReaderCheckedAtObservation)
		require.NotEmpty(t, value.NativeFrontier)
		return value, raw
	}
	before, beforeRaw := readMode()
	require.Equal(t, space.ManagedDocumentEditorModeLegacy, before.Mode)
	require.False(t, before.HasStructuralControls)
	request("GET", object+"/editor-mode", nil, api.EngineBindingResponse{}, 400)
	stale := binding
	if strings.HasPrefix(stale.RunId, "0") {
		stale.RunId = "1" + stale.RunId[1:]
	} else {
		stale.RunId = "0" + stale.RunId[1:]
	}
	request("GET", object+"/editor-mode", nil, stale, 409)
	call("GET", object+"/editor-mode?legacy=true", nil, 400)
	call("GET", object+"/editor-mode", map[string]any{"mode": "legacy"}, 400)

	var doc api.MarkdownDocument
	require.NoError(t, json.Unmarshal(call("GET", object+"/editor/editor_blocks/markdown", nil, 200), &doc))
	text := "נִקּוּד e\u0301 — original historical receipt"
	intent := unifiedManagedMutation{OperationID: uuid.NewString(), LogicalID: created.LogicalID,
		Action: "text", IfStartedAt: d.startedAt.Format(time.RFC3339Nano), IfVersion: doc.Version,
		BlockID: created.FirstParagraphID, Text: &text}
	var original unifiedManagedReceipt
	require.NoError(t, json.Unmarshal(call("POST", object+"/mutations", intent, 200), &original))
	require.NotEmpty(t, original.ChangeID)

	// The immutable asset comes from the original native API. Its listing and
	// bytes remain readable through the same bound HTTP routes after activation.
	assetBody := []byte{0, 1, 0x80, 0xff, 0, 0x21, 0x0a}
	current, sequence, err := markdown.GetWithSequence(ctx, native, created.ObjectID, "editor_blocks")
	require.NoError(t, err)
	digest := sha256.Sum256(assetBody)
	assets, ok := native.(space.ManagedDocumentAssets)
	require.True(t, ok)
	asset, err := assets.AttachManagedAsset(ctx, created.ObjectID, space.ManagedAssetUpload{
		MutationID: uuid.NewString(), Name: "מקור-e\u0301.bin", Mime: "application/octet-stream",
		Size: int64(len(assetBody)), SHA256: hex.EncodeToString(digest[:]), IfVersion: current.Version, Consent: true,
	}, assetBody, &sequence)
	require.NoError(t, err)

	activation, ok := native.Objects().(space.StructuralActivationRecordService)
	require.True(t, ok)
	operation := sha256.Sum256([]byte("managed-http-editor-mode-seed-" + created.ObjectID))
	source, err := activation.CaptureStructuralActivation(ctx, space.StructuralActivationCapture{
		Contract: space.StructuralActivationRecordServiceContract, ObjectID: created.ObjectID,
		OperationID: hex.EncodeToString(operation[:]),
	})
	require.NoError(t, err)
	input := space.StructuralActivationInput{Contract: space.StructuralActivationRecordServiceContract,
		Binding: source.Binding, ExpectedSeedSHA256: source.SeedSHA256}
	prepared, err := activation.PrepareStructuralActivation(ctx, input)
	require.NoError(t, err)
	committed, err := activation.CommitStructuralActivation(ctx, input)
	require.NoError(t, err)
	require.True(t, committed.NativeRecordObserved)
	require.Equal(t, prepared.ChangeID, committed.ChangeID)
	require.Equal(t, prepared.RawSHA256, committed.RawSHA256)
	require.False(t, committed.ProjectionQualified)
	after, afterRaw := readMode()
	require.Equal(t, space.ManagedDocumentEditorModeStructuralRequired, after.Mode)
	require.True(t, after.HasStructuralControls)

	// Current row/Markdown paths must not return their unchanged legacy rows as
	// today's editable document. The native core independently fences appends.
	for _, path := range []string{object + "/object", object + "/editor/editor_blocks/markdown"} {
		var failure api.ErrorEnvelope
		require.NoError(t, json.Unmarshal(call("GET", path, nil, 409), &failure))
		require.Equal(t, "managed_document.structural_editor_required", failure.Error.Code)
	}
	query := map[string]any{"objectId": created.ObjectID, "dataset": "editor_blocks",
		"limit": 10001, "includeTotal": true, "sort": []string{"nav.pos", "id"}}
	call("POST", object+"/query", query, 409)
	call("POST", object+"/editor/editor_blocks/blocks", map[string]any{"type": "paragraph", "text": "must not append"}, 409)
	call("PATCH", object+"/editor/editor_blocks/blocks/"+created.FirstParagraphID,
		map[string]any{"set": map[string]any{"text": "must not append"},
			"ifVersion": current.Version, "ifStartedAt": d.startedAt.Format(time.RFC3339Nano)}, 409)
	newIntent := intent
	newIntent.OperationID = uuid.NewString()
	newIntent.IfVersion = current.Version
	call("POST", object+"/mutations", newIntent, 409)

	// Exact reconciliation must precede the NEW-write mode fence.
	intent.ReconcileOnly = true
	var recovered unifiedManagedReceipt
	require.NoError(t, json.Unmarshal(call("POST", object+"/mutations", intent, 200), &recovered))
	require.True(t, recovered.Replayed)
	require.Equal(t, original.ChangeID, recovered.ChangeID)
	require.Equal(t, original.Record, recovered.Record)
	var identity space.ManagedDocumentIdentity
	require.NoError(t, json.Unmarshal(call("GET", object+"/identity", nil, 200), &identity))
	require.Equal(t, created.LogicalID, identity.LogicalID)
	require.Equal(t, created.ObjectID, identity.ObjectID)
	call("POST", object+"/history/query", map[string]any{"limit": 100}, 200)
	view := call("POST", object+"/history/view",
		map[string]any{"version": original.ChangeID, "dataset": "editor_blocks"}, 200)
	require.Contains(t, string(view), "original historical receipt")
	call("GET", object+"/assets", nil, 200)
	require.Equal(t, assetBody, call("GET", object+"/assets/"+asset.FileID+"/content", nil, 200))

	// Optional exact wire handoff contains native mode responses only. No token,
	// phrase, private key or fabricated acknowledgement enters this artifact.
	if path := os.Getenv("PRO02_MODE_WIRE_PATH"); path != "" {
		raw, err := json.MarshalIndent(map[string]json.RawMessage{
			"legacy": beforeRaw, "structuralRequired": afterRaw,
		}, "", "  ")
		require.NoError(t, err)
		require.NoError(t, os.WriteFile(path, append(raw, '\n'), 0600))
	}
	call("DELETE", "/v1/auth", nil, 204)
	request("GET", object+"/editor-mode", nil, binding, 401)
}
