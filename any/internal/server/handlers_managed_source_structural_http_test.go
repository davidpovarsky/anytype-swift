package server

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"
	"unicode/utf16"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/api"
	"github.com/anyproto/any/internal/config"
	"github.com/anyproto/any/internal/editor"
	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
)

// One new source-v1 cross-layer journey through the actual embedded gateway,
// original SDK/Store, signed source bootstrap and original structural journal.
// Requires the coherent source structural guard/capacity successor, including
// the early source no-op fence; native061 and the creation-v2-only mode cohort
// are not sufficient inputs. No fabricated control, replacement engine,
// alternate journal or production qualification override enters this fixture.
func TestManagedSourceStructuralHTTPOriginalLifecycle(t *testing.T) {
	if !pinkhaMobileBuild {
		t.Skip("requires the original embedded mobile gateway; run with -tags mobile")
	}
	d := newUnauthorizedDeps(t)
	d.cfg.Mode = config.ModeManaged
	d.cfg.Network.NodeconfPath = ""
	d.cfg.Network.Nodeconf = string(config.NodeconfPlaceholder())
	d.controlToken = strings.Repeat("e", 64)
	server := httptest.NewServer(buildEcho(d))
	defer server.Close()
	client := server.Client()
	client.Timeout = 45 * time.Second
	ctx, cancel := context.WithTimeout(context.Background(), 4*time.Minute)
	defer cancel()
	var binding api.EngineBindingResponse

	encode := func(value any) []byte {
		t.Helper()
		if value == nil {
			return nil
		}
		raw, err := json.Marshal(value)
		require.NoError(t, err)
		return raw
	}
	perform := func(method, path string, body []byte, headers http.Header, want int) []byte {
		t.Helper()
		request, err := http.NewRequestWithContext(ctx, method, server.URL+path, bytes.NewReader(body))
		require.NoError(t, err)
		request.Header.Set("Content-Type", "application/json")
		request.Header.Set(api.ControlTokenHeader, d.controlToken)
		if binding.RunId != "" {
			request.Header.Set(api.ExpectedAccountHeader, binding.AccountId)
			request.Header.Set(api.ExpectedRunHeader, binding.RunId)
		}
		for key, values := range headers {
			request.Header[key] = append([]string(nil), values...)
		}
		response, err := client.Do(request)
		require.NoError(t, err)
		defer response.Body.Close()
		raw, err := io.ReadAll(io.LimitReader(response.Body, structuralHTTPResponseLimit+1))
		require.NoError(t, err)
		require.LessOrEqual(t, len(raw), structuralHTTPResponseLimit)
		var failure api.ErrorEnvelope
		if response.StatusCode != want {
			_ = json.Unmarshal(raw, &failure)
		}
		// Diagnostics retain public error fields, never an authentication body.
		require.Equal(t, want, response.StatusCode, "%s %s error=%s reason=%s",
			method, path, failure.Error.Code, failure.Error.Message)
		if strings.HasPrefix(path, "/v1/pinkha/bound/") {
			require.Equal(t, binding.AccountId, response.Header.Get(api.BoundAccountHeader))
			require.Equal(t, binding.RunId, response.Header.Get(api.BoundRunHeader))
		}
		return raw
	}
	call := func(method, path string, value any, want int) []byte {
		t.Helper()
		return perform(method, path, encode(value), nil, want)
	}
	hash := func(raw []byte) string {
		sum := sha256.Sum256(raw)
		return hex.EncodeToString(sum[:])
	}
	call("POST", "/v1/auth", map[string]any{}, http.StatusOK)
	require.NoError(t, json.Unmarshal(call("GET", "/v1/auth/engine-binding", nil, http.StatusOK), &binding))
	var info api.SpaceInfo
	require.NoError(t, json.Unmarshal(call("POST", "/v1/spaces",
		map[string]any{"name": "Synthetic source structural HTTP lifecycle"}, http.StatusCreated), &info))
	sourceBase := "/v1/pinkha/bound/spaces/" + info.Id + "/managed-sources"
	documentsBase := "/v1/pinkha/bound/spaces/" + info.Id + "/managed-documents"
	originalText := "שָׁלוֹם 🌱 e\u0301 מקור"
	sourceKey := space.ManagedSourceKey{ProviderID: "synthetic-original-source",
		WorkspaceID: "מרחב/é/e\u0301", SourceNamespace: "synthetic-source-structural-http",
		SourceID: "original-note/אָב/e\u0301/" + uuid.NewString()}
	input := space.ManagedSourceInput{Source: sourceKey, OperationID: "original-import/" + uuid.NewString(),
		PayloadHash: hash(encode(map[string]any{"source": sourceKey, "title": "מקור משותף", "paragraph": originalText})),
		SourceHash:  hash([]byte(originalText)), Title: "מקור משותף", Paragraph: originalText}
	sourceRequest := unifiedManagedSourceRequest{Input: input,
		IfStartedAt: d.startedAt.Format(time.RFC3339Nano), ServerReadableConsent: true}
	var created, retry space.ManagedSourceResult
	require.NoError(t, json.Unmarshal(call("POST", sourceBase+"/commit", sourceRequest, http.StatusOK), &created))
	require.Equal(t, "committed", created.State)
	require.Equal(t, "signedLocalCommit", created.Acknowledgement)
	require.NotEmpty(t, created.ChangeID)
	require.Equal(t, sourceKey, created.Identity.Scope.Key)
	require.Equal(t, binding.AccountId, created.Identity.Scope.AccountID)
	require.Equal(t, binding.NetworkId, created.Identity.Scope.NetworkID)
	require.Equal(t, info.Id, created.Identity.Scope.SpaceID)
	require.Equal(t, "ready", created.CurrentState)
	require.NotNil(t, created.CurrentReference)
	require.NoError(t, json.Unmarshal(call("POST", sourceBase+"/commit", sourceRequest, http.StatusOK), &retry))
	require.True(t, retry.Replayed)
	require.Equal(t, created.ChangeID, retry.ChangeID)
	require.Equal(t, created.Fingerprint, retry.Fingerprint)
	require.Equal(t, created.Identity, retry.Identity)

	objectID, blockID := created.Reference.ObjectID, created.Reference.ProjectionID
	require.NotEmpty(t, objectID)
	require.NotEmpty(t, blockID)
	object := documentsBase + "/" + objectID
	structuralBase := "/v1/pinkha/bound/spaces/" + info.Id + "/objects/" + objectID + "/structural"
	structuralCall := func(role string, value any, result any) {
		t.Helper()
		raw := call("POST", structuralBase+"/"+role, value, http.StatusOK)
		var envelope struct {
			Contract string
			Result   json.RawMessage
			Error    *structuralHTTPError
		}
		require.NoError(t, json.Unmarshal(raw, &envelope))
		require.Equal(t, structuralHTTPContract, envelope.Contract)
		// HTTP 200 is delivery only. A native error or missing receipt must not
		// become a successful structural operation in this acceptance test.
		require.Nil(t, envelope.Error)
		require.NotEqual(t, "null", string(envelope.Result))
		require.NoError(t, json.Unmarshal(envelope.Result, result))
	}
	assertInactiveQualification := func() {
		t.Helper()
		var capabilities map[string]any
		require.NoError(t, json.Unmarshal(call("GET", structuralBase+"/capabilities", nil, http.StatusOK), &capabilities))
		require.Equal(t, structuralHTTPContract, capabilities["contract"])
		require.Equal(t, false, capabilities["runtimeQualified"])
		require.Equal(t, false, capabilities["keyboardActivated"])
	}
	mode := func(want string) space.ManagedDocumentEditorModeObservation {
		t.Helper()
		var observed space.ManagedDocumentEditorModeObservation
		require.NoError(t, json.Unmarshal(call("GET", object+"/editor-mode", nil, http.StatusOK), &observed))
		require.Equal(t, space.ManagedDocumentEditorModeContract, observed.Contract)
		require.Equal(t, info.Id, observed.SpaceID)
		require.Equal(t, objectID, observed.ObjectID)
		require.Equal(t, want, observed.Mode)
		require.Equal(t, want == space.ManagedDocumentEditorModeStructuralRequired, observed.HasStructuralControls)
		require.True(t, observed.CurrentReaderCheckedAtObservation)
		require.NotEmpty(t, observed.NativeFrontier)
		return observed
	}
	assertInactiveQualification()
	mode(space.ManagedDocumentEditorModeLegacy)
	var absent space.StructuralEditorDiscovery
	discoveryRequest := space.StructuralEditorDiscoveryRequest{Contract: space.StructuralEditorDiscoveryContract, ObjectID: objectID}
	structuralCall("discover", discoveryRequest, &absent)
	require.True(t, absent.EpochAbsent)
	require.Nil(t, absent.Read)
	var legacy api.MarkdownDocument
	require.NoError(t, json.Unmarshal(call("GET", object+"/editor/editor_blocks/markdown", nil, http.StatusOK), &legacy))
	require.Contains(t, legacy.Content, originalText)

	// Original HTTP asset transport persists its exact metadata and bytes in
	// the source tree. Reconciliation below keeps this original asset CAS.
	assetBytes := []byte{0, 1, 0x80, 0xff, 0, 0x21, 0x0a}
	assetSize := int64(len(assetBytes))
	assetIntent := managedAssetMetadata{MutationID: uuid.NewString(), Name: "מקור-e\u0301.bin",
		Mime: "application/octet-stream", Size: &assetSize, SHA256: hash(assetBytes),
		IfVersion: legacy.Version, IfStartedAt: sourceRequest.IfStartedAt, Consent: true}
	attach := func(intent managedAssetMetadata) space.ManagedAssetReference {
		t.Helper()
		headers := make(http.Header)
		headers.Set("Content-Type", "application/octet-stream")
		headers.Set(managedAssetMetadataHeader, base64.StdEncoding.EncodeToString(encode(intent)))
		var reference space.ManagedAssetReference
		require.NoError(t, json.Unmarshal(perform("POST", object+"/assets", assetBytes, headers, http.StatusOK), &reference))
		return reference
	}
	asset := attach(assetIntent)
	require.Equal(t, objectID, asset.ObjectID)
	require.True(t, space.ValidManagedAssetID(asset.FileID))
	require.Equal(t, assetIntent.Name, asset.Name)
	require.Equal(t, assetIntent.SHA256, asset.SHA256)

	var activation space.StructuralActivationSource
	structuralCall("activation/capture", space.StructuralActivationCapture{
		Contract: space.StructuralActivationRecordServiceContract, ObjectID: objectID,
		OperationID: hash([]byte("source-http-seed/" + objectID))}, &activation)
	seedInput := space.StructuralActivationInput{Contract: space.StructuralActivationRecordServiceContract,
		Binding: activation.Binding, ExpectedSeedSHA256: activation.SeedSHA256}
	var preparedSeed, seed space.StructuralActivationReceipt
	structuralCall("activation/prepare", seedInput, &preparedSeed)
	require.False(t, preparedSeed.NativeRecordObserved)
	structuralCall("activation/commit", seedInput, &seed)
	require.Equal(t, preparedSeed.ChangeID, seed.ChangeID)
	require.Equal(t, preparedSeed.RawSHA256, seed.RawSHA256)
	require.True(t, seed.NativeRecordObserved)
	require.False(t, seed.ProjectionQualified)
	mode(space.ManagedDocumentEditorModeStructuralRequired)

	refuseLegacy := func(method, path string, value any) {
		t.Helper()
		raw := call(method, path, value, http.StatusConflict)
		var failure api.ErrorEnvelope
		require.NoError(t, json.Unmarshal(raw, &failure))
		require.Equal(t, "managed_document.structural_editor_required", failure.Error.Code)
		require.NotContains(t, string(raw), originalText, "a refused current read must not release the old private buffer")
	}
	refuseLegacy("GET", object+"/object", nil)
	refuseLegacy("GET", object+"/editor/editor_blocks/markdown", nil)
	refuseLegacy("POST", object+"/query", map[string]any{"objectId": objectID, "dataset": "editor_blocks",
		"limit": 10001, "includeTotal": true, "sort": []string{"nav.pos", "id"}})
	refuseLegacy("POST", object+"/editor/editor_blocks/blocks", map[string]any{"type": "paragraph", "text": "must not append"})
	for _, text := range []string{originalText, "must not edit a stale legacy row"} {
		refuseLegacy("PATCH", object+"/editor/editor_blocks/blocks/"+blockID,
			map[string]any{"set": map[string]any{"text": text}, "ifVersion": legacy.Version, "ifStartedAt": sourceRequest.IfStartedAt})
	}
	newText := "must not dispatch a new legacy intent"
	refuseLegacy("POST", object+"/mutations", unifiedManagedMutation{OperationID: uuid.NewString(),
		LogicalID: created.Reference.LogicalID, Action: "text", IfStartedAt: sourceRequest.IfStartedAt,
		IfVersion: legacy.Version, BlockID: blockID, Text: &newText})

	epochBinding := activation.Binding
	epochBinding.OperationID = hash([]byte("source-http-epoch/" + objectID))
	epochInput := space.StructuralEditorEpochInput{Contract: space.StructuralEditorServiceContract,
		Binding: epochBinding, SeedActivationCID: seed.ChangeID, ExpectedSeedSHA256: seed.SeedSHA256}
	var preparedEpoch, epoch space.StructuralEditorEpochReceipt
	structuralCall("epoch/prepare", epochInput, &preparedEpoch)
	structuralCall("epoch/commit", epochInput, &epoch)
	require.Equal(t, preparedEpoch.ChangeID, epoch.ChangeID)
	require.Equal(t, preparedEpoch.RawSHA256, epoch.RawSHA256)
	require.True(t, epoch.NativeRecordObserved)
	require.False(t, epoch.ProjectionQualified)
	readInput := space.StructuralEditorReadRequest{Contract: space.StructuralEditorServiceContract, ObjectID: objectID, EpochCID: epoch.ChangeID}
	var initial space.StructuralEditorRead
	structuralCall("read", readInput, &initial)
	require.Len(t, initial.Blocks, 1)
	first := initial.Blocks[0]
	require.Equal(t, blockID, first.ID)
	require.Equal(t, originalText, first.RawText)
	keyboardInput := editor.StructuralKeyboardRequest{Contract: editor.StructuralKeyboardContract, ObjectID: objectID,
		EpochCID: initial.EpochCID, OperationID: hash([]byte("source-http-return/" + objectID)), Action: "return",
		ExpectedProjectionSHA256: initial.ProjectionSHA256, ExpectedNativeParents: append([]string(nil), initial.NativeFrontier...),
		BlockID: first.ID, StateWriter: first.StateWriter, ContentSHA256: first.ContentSHA256,
		RawText: first.RawText, DraftText: first.RawText + " tail",
		SelectionUTF16: len(utf16.Encode([]rune(first.RawText))), SelectionLengthUTF16: 0}
	var proposal editor.StructuralKeyboardProposal
	structuralCall("keyboard/capture", keyboardInput, &proposal)
	require.True(t, proposal.CurrentStoreWriterCheckedAtCapture)
	require.False(t, proposal.CurrentWriterLeaseGranted)
	var preparedGroup, pendingGroup, storedGroup space.StructuralEditorGroupReceipt
	structuralCall("group/prepare", proposal.Input, &preparedGroup)
	require.False(t, preparedGroup.NativeRecordObserved)
	structuralCall("group/status", proposal.Input, &pendingGroup)
	require.Equal(t, preparedGroup.ChangeID, pendingGroup.ChangeID)
	require.Equal(t, preparedGroup.RawSHA256, pendingGroup.RawSHA256)
	require.False(t, pendingGroup.NativeRecordObserved)
	structuralCall("group/commit", proposal.Input, &storedGroup)
	require.Equal(t, preparedGroup.ChangeID, storedGroup.ChangeID)
	require.Equal(t, preparedGroup.RawSHA256, storedGroup.RawSHA256)
	require.True(t, storedGroup.NativeRecordObserved)
	require.False(t, storedGroup.ProjectionQualified)
	require.False(t, storedGroup.CurrentWriterLeaseGranted)
	require.False(t, storedGroup.GlobalConflictAcceptanceFinal)
	var result space.StructuralEditorRead
	structuralCall("read", readInput, &result)
	require.Len(t, result.Blocks, 2)
	require.Equal(t, blockID, result.Blocks[0].ID)
	require.Equal(t, originalText, result.Blocks[0].RawText)
	require.Equal(t, " tail", result.Blocks[1].RawText)
	require.Contains(t, storedGroup.NativeRecordIDs, result.Blocks[1].ID)
	require.True(t, result.CurrentSignedFrontierVerified)
	require.True(t, result.WholeGroupSemanticsVerified)
	require.True(t, result.AtomicallyPublished)
	require.True(t, result.Provisional)
	require.False(t, result.CurrentWriterLeaseGranted)
	observedGroup := 0
	for _, outcome := range result.Outcomes {
		if outcome.ChangeID == storedGroup.ChangeID {
			observedGroup++
			require.Equal(t, "applied-provisionally", string(outcome.Status))
		}
	}
	require.Equal(t, 1, observedGroup, "the original signed group must have one actual native outcome")
	native, err := d.sdk.Spaces().Get(ctx, info.Id)
	require.NoError(t, err)
	service, ok := native.Objects().(space.StructuralEditorService)
	require.True(t, ok)
	independent, err := service.ReadStructuralEditor(ctx, readInput)
	require.NoError(t, err)
	require.Equal(t, result.ProjectionSHA256, independent.ProjectionSHA256)
	require.Equal(t, result.Blocks, independent.Blocks)

	// Recover the original SOURCE receipt. Structural nodes neither replace it
	// nor manufacture a current import CAS from untouched legacy editor rows.
	for _, role := range []string{"recover", "commit"} {
		var historical space.ManagedSourceResult
		require.NoError(t, json.Unmarshal(call("POST", sourceBase+"/"+role, sourceRequest, http.StatusOK), &historical))
		require.Equal(t, "signedLocalCommit", historical.Acknowledgement)
		require.True(t, historical.Replayed)
		require.Equal(t, created.ChangeID, historical.ChangeID)
		require.Equal(t, created.Fingerprint, historical.Fingerprint)
		require.Equal(t, created.Identity, historical.Identity)
		require.Equal(t, created.Reference.LogicalID, historical.Reference.LogicalID)
		require.Equal(t, objectID, historical.Reference.ObjectID)
		require.Equal(t, blockID, historical.Reference.ProjectionID)
		require.Equal(t, "unavailable", historical.CurrentState)
		require.Nil(t, historical.CurrentReference)
	}
	var identity space.ManagedSourceResult
	require.NoError(t, json.Unmarshal(call("GET", object+"/identity", nil, http.StatusOK), &identity))
	require.Equal(t, "inspected", identity.State)
	require.Equal(t, created.Identity, identity.Identity)
	require.Equal(t, sourceKey, identity.Identity.Scope.Key)
	require.Empty(t, identity.ChangeID)
	require.Empty(t, identity.Acknowledgement)
	require.Equal(t, "unavailable", identity.CurrentState)
	require.Nil(t, identity.CurrentReference)
	history := call("POST", object+"/history/query", map[string]any{"limit": 100, "dataset": "editor_blocks"}, http.StatusOK)
	require.Contains(t, string(history), created.ChangeID)
	view := call("POST", object+"/history/view", map[string]any{"version": created.ChangeID, "dataset": "editor_blocks"}, http.StatusOK)
	require.Contains(t, string(view), originalText)
	assetReconcile := assetIntent
	assetReconcile.ReconcileOnly = true
	require.Equal(t, asset, attach(assetReconcile), "exact asset reconciliation retains original bytes and CAS after controls")
	var assets space.ManagedAssetPage
	require.NoError(t, json.Unmarshal(call("GET", object+"/assets", nil, http.StatusOK), &assets))
	require.Len(t, assets.Assets, 1)
	require.Equal(t, asset, assets.Assets[0])
	require.Equal(t, assetBytes, call("GET", object+"/assets/"+asset.FileID+"/content", nil, http.StatusOK))
	var discovered space.StructuralEditorDiscovery
	structuralCall("discover", discoveryRequest, &discovered)
	require.False(t, discovered.EpochAbsent)
	require.NotNil(t, discovered.Read)
	require.Equal(t, result.NativeFrontier, discovered.Read.NativeFrontier)
	require.Equal(t, result.ProjectionSHA256, discovered.Read.ProjectionSHA256)
	var finalStatus space.StructuralEditorGroupReceipt
	structuralCall("group/status", proposal.Input, &finalStatus)
	require.True(t, finalStatus.NativeRecordObserved)
	require.Equal(t, storedGroup.ChangeID, finalStatus.ChangeID)
	require.Equal(t, storedGroup.RawSHA256, finalStatus.RawSHA256)
	mode(space.ManagedDocumentEditorModeStructuralRequired)
	refuseLegacy("GET", object+"/editor/editor_blocks/markdown", nil)
	assertInactiveQualification()
	call("DELETE", "/v1/auth", nil, http.StatusNoContent)
}
