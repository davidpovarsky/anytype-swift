//go:build linux && mobile && pinkha_managed_live_acl_acceptance && pinkha_torah_quote_http_acceptance

package server

// This NEW acceptance selector uses the original mobile HTTP gateway and the
// already-running, receipt-pinned original network. The only transport fault
// closes one real socket AFTER the original native commit has returned an ACK.
// No fake native provider, permissions, source row, currentness flag or engine
// is supplied. The original live-ACL fixture is compiled for its helpers only.

import (
	"bufio"
	"bytes"
	"context"
	"crypto/ed25519"
	"crypto/rand"
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"sync/atomic"
	"testing"
	"time"
	"unicode/utf16"

	sdk "github.com/anyproto/any-sync-sdk"
	sdkconfig "github.com/anyproto/any-sync-sdk/config"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any/internal/api"
	"github.com/anyproto/any/internal/config"
	"github.com/anyproto/any/internal/pinkha/claims"
	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
)

type torahHTTPHarness struct {
	t       *testing.T
	ctx     context.Context
	client  *http.Client
	baseURL string
	token   string
	binding api.EngineBindingResponse
}

type torahHTTPEnvelope struct {
	Contract string
	Result   json.RawMessage
	Error    *structuralHTTPError
}

func torahHTTPEncode(t *testing.T, value any) []byte {
	t.Helper()
	if value == nil {
		return nil
	}
	body, err := json.Marshal(value)
	managedLiveACLNoError(t, err, "http-input-encode")
	return body
}

func (h *torahHTTPHarness) perform(method, path string, body []byte, extra http.Header) ([]byte, http.Header, int, error) {
	req, err := http.NewRequestWithContext(h.ctx, method, h.baseURL+path, bytes.NewReader(body))
	if err != nil {
		return nil, nil, 0, err
	}
	req.Header.Set("Content-Type", "application/json")
	req.Header.Set(api.ControlTokenHeader, h.token)
	if h.binding.RunId != "" {
		req.Header.Set(api.ExpectedAccountHeader, h.binding.AccountId)
		req.Header.Set(api.ExpectedRunHeader, h.binding.RunId)
	}
	for key, values := range extra {
		req.Header[key] = append([]string(nil), values...)
	}
	response, err := h.client.Do(req)
	if err != nil {
		return nil, nil, 0, err
	}
	defer response.Body.Close()
	body, err = io.ReadAll(io.LimitReader(response.Body, structuralHTTPResponseLimit+1))
	if err == nil && len(body) > structuralHTTPResponseLimit {
		err = errors.New("original HTTP response exceeded its bound")
	}
	return body, response.Header, response.StatusCode, err
}

func (h *torahHTTPHarness) raw(method, path string, body []byte, extra http.Header, want int) []byte {
	h.t.Helper()
	raw, headers, status, err := h.perform(method, path, body, extra)
	managedLiveACLNoError(h.t, err, "original-http-request")
	require.Equal(h.t, want, status, "%s %s responseSHA256=%s", method, path, managedLiveACLHash(raw))
	if status == http.StatusOK && strings.HasPrefix(path, "/v1/pinkha/bound/") {
		require.Equal(h.t, h.binding.AccountId, headers.Get(api.BoundAccountHeader))
		require.Equal(h.t, h.binding.RunId, headers.Get(api.BoundRunHeader))
	}
	return raw
}

func (h *torahHTTPHarness) call(method, path string, input any, want int, result any) []byte {
	h.t.Helper()
	raw := h.raw(method, path, torahHTTPEncode(h.t, input), nil, want)
	if result != nil {
		managedLiveACLNoError(h.t, json.Unmarshal(raw, result), "original-http-response-decode")
	}
	return raw
}

func (h *torahHTTPHarness) structural(base, role string, input, result any) []byte {
	h.t.Helper()
	raw := h.call(http.MethodPost, base+"/"+role, input, http.StatusOK, nil)
	var envelope torahHTTPEnvelope
	managedLiveACLNoError(h.t, json.Unmarshal(raw, &envelope), "native-structural-envelope")
	require.Equal(h.t, structuralHTTPContract, envelope.Contract)
	require.Nil(h.t, envelope.Error, "HTTP200 is delivery, not a successful native operation")
	require.NotEmpty(h.t, envelope.Result)
	require.NotEqual(h.t, "null", string(envelope.Result))
	managedLiveACLNoError(h.t, json.Unmarshal(envelope.Result, result), "native-structural-result")
	return raw
}

// The Reader write check must fail for the original current permission gate.
// A conflict, stale intent, missing record or deadline is not this assertion.
func (h *torahHTTPHarness) nativeWriterRefused(path string, input any, privateMarkers ...string) {
	h.t.Helper()
	raw := h.call(http.MethodPost, path, input, http.StatusOK, nil)
	var envelope torahHTTPEnvelope
	managedLiveACLNoError(h.t, json.Unmarshal(raw, &envelope), "native-writer-refusal-envelope")
	require.Equal(h.t, structuralHTTPContract, envelope.Contract)
	require.NotNil(h.t, envelope.Error)
	require.Equal(h.t, "native", envelope.Error.Kind)
	require.Contains(h.t, []string{space.ErrReadOnlySpace.Error(), list.ErrInsufficientPermissions.Error()}, envelope.Error.Message)
	require.Nil(h.t, envelope.Error.Conflict)
	require.Equal(h.t, "null", string(envelope.Result), "permission refusal cannot return a successful receipt")
	for _, marker := range privateMarkers {
		require.NotContains(h.t, string(raw), marker, "refusal released source/content bytes")
		require.NotContains(h.t, string(raw), base64.StdEncoding.EncodeToString([]byte(marker)))
	}
}

// These routes reach the original signed current-reader gate. Require its
// exact HTTP code, rather than attributing a generic missing-object response
// to the separately proved signed removal.
func (h *torahHTTPHarness) aclForbidden(method, path string, input any, privateMarkers ...string) {
	h.t.Helper()
	raw := h.call(method, path, input, http.StatusForbidden, nil)
	var envelope api.ErrorEnvelope
	managedLiveACLNoError(h.t, json.Unmarshal(raw, &envelope), "native-acl-refusal-envelope")
	require.Equal(h.t, "acl.forbidden", envelope.Error.Code)
	var fields map[string]json.RawMessage
	managedLiveACLNoError(h.t, json.Unmarshal(raw, &fields), "native-acl-refusal-shape")
	require.Len(h.t, fields, 1)
	require.NotEmpty(h.t, fields["error"])
	for _, marker := range privateMarkers {
		require.NotContains(h.t, string(raw), marker, "refusal released source/content bytes")
		require.NotContains(h.t, string(raw), base64.StdEncoding.EncodeToString([]byte(marker)))
	}
}

type torahHTTPSSEFrame struct {
	event    string
	id       string
	raw      []byte
	snapshot *claims.ObjectSnapshot
	err      error
}

type torahHTTPWatch struct {
	frames <-chan torahHTTPSSEFrame
	done   <-chan struct{}
	cancel context.CancelFunc
	body   io.ReadCloser
}

func (h *torahHTTPHarness) watch(path string) *torahHTTPWatch {
	h.t.Helper()
	ctx, cancel := context.WithCancel(h.ctx)
	req, err := http.NewRequestWithContext(ctx, http.MethodGet, h.baseURL+path, nil)
	managedLiveACLNoError(h.t, err, "original-sse-request")
	req.Header.Set(api.ControlTokenHeader, h.token)
	req.Header.Set(api.ExpectedAccountHeader, h.binding.AccountId)
	req.Header.Set(api.ExpectedRunHeader, h.binding.RunId)
	req.Header.Set("Accept", "text/event-stream")
	// The original httptest transport is retained; only its per-request timeout
	// is absent for this explicitly owned and cancellation-joined stream.
	client := &http.Client{Transport: h.client.Transport}
	response, err := client.Do(req)
	if err != nil {
		cancel()
		managedLiveACLNoError(h.t, err, "original-sse-open")
	}
	// Register transport cleanup before any response assertion can end the test.
	h.t.Cleanup(func() { cancel(); _ = response.Body.Close() })
	require.Equal(h.t, http.StatusOK, response.StatusCode)
	require.Equal(h.t, "text/event-stream", response.Header.Get("Content-Type"))
	frames := make(chan torahHTTPSSEFrame, 16)
	done := make(chan struct{})
	watch := &torahHTTPWatch{frames: frames, done: done, cancel: cancel, body: response.Body}
	h.t.Cleanup(func() { watch.close(h.t) })
	go func() {
		defer close(done)
		defer close(frames)
		defer response.Body.Close()
		publish := func(frame torahHTTPSSEFrame) bool {
			select {
			case frames <- frame:
				return true
			case <-ctx.Done():
				return false
			default:
				return false
			}
		}
		scanner := bufio.NewScanner(response.Body)
		scanner.Buffer(make([]byte, 4096), claims.MaxSnapshotBytes+4096)
		var event, id string
		var data []byte
		for scanner.Scan() {
			line := scanner.Text()
			if line == "" {
				if event == "" && len(data) == 0 {
					continue
				}
				frame := torahHTTPSSEFrame{event: event, id: id, raw: bytes.Clone(data)}
				if event == "snapshot" {
					var snapshot claims.ObjectSnapshot
					frame.err = json.Unmarshal(data, &snapshot)
					frame.snapshot = &snapshot
					if frame.err == nil && id != snapshot.Readiness.Generation {
						frame.err = errors.New("original SSE id and native readiness differ")
					}
				} else if event != "error" {
					frame.err = errors.New("unknown original SSE event")
				}
				if !publish(frame) {
					return
				}
				event, id, data = "", "", nil
				continue
			}
			if strings.HasPrefix(line, ":") {
				continue
			}
			key, value, ok := strings.Cut(line, ":")
			if !ok {
				publish(torahHTTPSSEFrame{err: errors.New("invalid SSE field")})
				return
			}
			value = strings.TrimPrefix(value, " ")
			switch key {
			case "event":
				event = value
			case "id":
				id = value
			case "data":
				if len(data) != 0 {
					data = append(data, '\n')
				}
				data = append(data, value...)
				if len(data) > claims.MaxSnapshotBytes+1024 {
					publish(torahHTTPSSEFrame{err: errors.New("original SSE data bound")})
					return
				}
			default:
				publish(torahHTTPSSEFrame{err: errors.New("unknown SSE field")})
				return
			}
		}
		if err := scanner.Err(); err != nil && ctx.Err() == nil {
			publish(torahHTTPSSEFrame{err: err})
		}
	}()
	return watch
}

func (w *torahHTTPWatch) await(t *testing.T, ctx context.Context, accept func(torahHTTPSSEFrame) bool) torahHTTPSSEFrame {
	t.Helper()
	wait, cancel := context.WithTimeout(ctx, 15*time.Second)
	defer cancel()
	for {
		select {
		case <-wait.Done():
			t.Fatal("original target+carrier SSE did not deliver the required native observation")
		case frame, ok := <-w.frames:
			require.True(t, ok, "original stream ended before its required observation")
			managedLiveACLNoError(t, frame.err, "original-sse-frame")
			if accept(frame) {
				return frame
			}
			require.NotEqual(t, "error", frame.event, "native authority unexpectedly refused the live snapshot")
		}
	}
}

func (w *torahHTTPWatch) close(t *testing.T) {
	t.Helper()
	w.cancel()
	_ = w.body.Close()
	select {
	case <-w.done:
	case <-time.After(5 * time.Second):
		t.Error("owned SSE reader did not drain after cancellation")
	}
}

func torahHTTPRead(t *testing.T, h *torahHTTPHarness, base, objectID string) space.TorahQuoteAssociationRead {
	t.Helper()
	var value space.TorahQuoteAssociationRead
	h.structural(base, "torah-quote/read", space.TorahQuoteInsertionReadRequest{
		Contract: space.TorahQuoteInsertionContract, ObjectID: objectID}, &value)
	require.Equal(t, space.TorahQuoteInsertionContract, value.Contract)
	require.True(t, value.CompleteOperationClosureVerified)
	require.NotNil(t, value.Editor)
	require.Equal(t, space.TorahQuoteEditorGrammar, value.Editor.Grammar)
	require.True(t, value.Editor.CurrentSignedFrontierVerified)
	require.True(t, value.Editor.WholeGroupSemanticsVerified)
	require.True(t, value.Editor.AtomicallyPublished)
	require.False(t, value.Editor.CurrentWriterLeaseGranted)
	return value
}

func torahHTTPCapture(t *testing.T, h *torahHTTPHarness, base, objectID, label string, read space.TorahQuoteAssociationRead) (space.TorahQuoteInsertionCapture, space.TorahQuoteInsertionInput) {
	t.Helper()
	require.NotEmpty(t, read.Editor.Blocks)
	selected := read.Editor.Blocks[0]
	quote := []byte("ציטוט מקור 🌱 e\u0301")
	request := space.TorahQuoteInsertionCapture{
		Contract: space.TorahQuoteInsertionContract, ObjectID: objectID, EpochCID: read.Editor.EpochCID,
		OperationID:               managedLiveACLHash([]byte(label + "/" + objectID)),
		ExpectedSeedActivationCID: read.Editor.SeedActivationCID, ExpectedSeedSHA256: read.Editor.SeedSHA256,
		ExpectedProjectionSHA256: read.Editor.ProjectionSHA256,
		ExpectedNativeParents:    append([]string(nil), read.Editor.NativeFrontier...),
		Selection: space.TorahQuoteSelection{BlockID: selected.ID, StateWriter: selected.StateWriter,
			ContentSHA256: selected.ContentSHA256, StartUTF16: len(utf16.Encode([]rune(selected.DisplayText)))},
		Placement: space.TorahQuoteAfterLastVisible, QuoteDirection: space.TorahQuoteDirectionRightToLeft,
		QuoteUTF8: bytes.Clone(quote), QuoteInlineUTF8: bytes.Clone(quote),
		Source: space.TorahQuoteSourceCapture{
			Contract: space.TorahQuoteSourceCaptureContract, ProviderID: "synthetic.original-http/é/e\u0301",
			Encoding:                 space.TorahQuoteOtzariaActionRef,
			OriginalCarrier:          []byte("{\"futureVersion\":97,\"original\":\"retained opaque e\\u0301 / bytes\"}"),
			OriginalAnchorCapture:    []byte{0xff, 0, 7, 0x80},
			OriginalProviderRevision: []byte("catalog=3;data=5;editor=7"),
		},
	}
	// The native test treats the original provider vectors as opaque DATA.
	// It does not claim a real Otzaria corpus anchor or provider currentness.
	var captured space.TorahQuoteInsertionPreparationSource
	h.structural(base, "torah-quote/capture", request, &captured)
	require.Equal(t, space.TorahQuoteInsertionContract, captured.Contract)
	require.True(t, captured.CurrentStoreWriterCheckedAtCapture)
	require.False(t, captured.CurrentWriterLeaseGranted)
	require.Equal(t, request.Source, captured.Compound.Source)
	return request, space.TorahQuoteInsertionInput{Contract: captured.Contract, Binding: captured.Binding, Compound: captured.Compound}
}

func TestTorahQuoteHTTPOriginalClaimsAndReadObservation(t *testing.T) {
	deployment, conf, nodeYAML, deploymentHash := managedLiveACLPreflight(t)
	evidenceRoot := os.Getenv("PINKHA_TORAH_HTTP_EVIDENCE_DIR")
	require.True(t, filepath.IsAbs(evidenceRoot))
	info, err := os.Stat(evidenceRoot)
	managedLiveACLNoError(t, err, "http-evidence-root")
	require.True(t, info.IsDir())
	runDir, err := os.MkdirTemp(evidenceRoot, "native-torah-http-")
	managedLiveACLNoError(t, err, "http-private-run-directory")
	stateDir := filepath.Join(runDir, "native")
	managedLiveACLNoError(t, os.Mkdir(stateDir, 0700), "http-native-root")
	receipt := managedLiveACLReceipt{
		Contract: "pinkha-torah-quote-http-native-result-v1", Selection: t.Name(),
		Topology: "configured-original-tree-only", StartedAt: time.Now().UTC(), Phase: "original-gateway-open",
		DeploymentSHA256: deploymentHash, ClientSHA256: managedLiveACLHash(nodeYAML),
		Public: map[string]any{"configurationID": conf.Id, "networkID": conf.NetworkId, "epoch": conf.Epoch,
			"deployedOriginalNativeBase": deployment.NativeSourceCommit, "torahQuoteContract": space.TorahQuoteInsertionContract,
			"uiActivated": false, "AppleAcceptance": false, "threeApplicationAcceptance": false},
	}
	t.Cleanup(func() {
		receipt.FinishedAt = time.Now().UTC()
		receipt.Status = "failed"
		receipt.SyntheticStateRetained = true
		if !t.Failed() {
			receipt.Status = "passed"
		}
		raw, encodeErr := json.MarshalIndent(receipt, "", "  ")
		if encodeErr == nil {
			encodeErr = os.WriteFile(filepath.Join(runDir, "RESULT.json"), append(raw, '\n'), 0600)
		}
		if encodeErr != nil {
			t.Errorf("native HTTP evidence write failed: type=%T", encodeErr)
		}
		t.Logf("synthetic original native HTTP evidence retained: %s status=%s", runDir, receipt.Status)
	})
	ctx, cancel := context.WithTimeout(context.Background(), 9*time.Minute)
	t.Cleanup(cancel)
	off := false
	d := newUnauthorizedDeps(t)
	d.root = filepath.Join(stateDir, "writer-http")
	d.cfg.DataDir = d.root
	d.cfg.Mode = config.ModeManaged
	d.cfg.Storage.Topology = "shared"
	d.cfg.Network.NodeconfPath = ""
	d.cfg.Network.Nodeconf = string(nodeYAML)
	d.cfg.Network.ManagedReadPolicy = string(sdkconfig.ManagedReadPolicyV1)
	d.cfg.P2P.Enabled, d.cfg.P2P.LocalDiscovery, d.cfg.P2P.Global.Enabled = &off, &off, &off
	d.controlToken, err = mintControlToken()
	managedLiveACLNoError(t, err, "original-managed-control-token")
	router := buildEcho(d)
	var loseACK atomic.Bool
	var commitCalls, droppedACKs atomic.Int32
	var lostACKSHA atomic.Value
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.Method == http.MethodPost && strings.HasSuffix(r.URL.Path, "/torah-quote/commit") {
			commitCalls.Add(1)
			if loseACK.CompareAndSwap(true, false) {
				recorded := httptest.NewRecorder()
				router.ServeHTTP(recorded, r)
				var envelope struct {
					Result *space.TorahQuoteInsertionObservation
					Error  *structuralHTTPError
				}
				decodeErr := json.Unmarshal(recorded.Body.Bytes(), &envelope)
				if recorded.Code == http.StatusOK && decodeErr == nil && envelope.Error == nil &&
					envelope.Result != nil && envelope.Result.Receipt != nil && envelope.Result.Receipt.Record != nil &&
					envelope.Result.Receipt.Record.NativeRecordObserved {
					if hijacker, ok := w.(http.Hijacker); ok {
						conn, _, closeErr := hijacker.Hijack()
						if closeErr == nil {
							lostACKSHA.Store(managedLiveACLHash(recorded.Body.Bytes()))
							droppedACKs.Add(1)
							_ = conn.Close()
							return
						}
					}
				}
				for name, values := range recorded.Header() {
					w.Header()[name] = append([]string(nil), values...)
				}
				w.WriteHeader(recorded.Code)
				_, _ = w.Write(recorded.Body.Bytes())
				return
			}
		}
		router.ServeHTTP(w, r)
	}))
	t.Cleanup(server.Close)
	client := server.Client()
	client.Timeout = 45 * time.Second
	h := &torahHTTPHarness{t: t, ctx: ctx, client: client, baseURL: server.URL, token: d.controlToken}
	var auth api.AuthResponse
	h.call(http.MethodPost, "/v1/auth", api.AuthRequest{}, http.StatusOK, &auth)
	require.NotEmpty(t, auth.Mnemonic)
	t.Cleanup(func() { auth.Mnemonic = "" })
	h.call(http.MethodGet, "/v1/auth/engine-binding", nil, http.StatusOK, &h.binding)
	require.Equal(t, auth.AccountId, h.binding.AccountId)
	require.Equal(t, conf.NetworkId, h.binding.NetworkId)
	managedLiveACLCheckConfiguration(t, ctx, d.sdk, conf)
	peerState := d.sdk.P2PStatus()
	require.False(t, peerState.Enabled)
	require.False(t, peerState.LocalDiscovery)
	require.False(t, peerState.ListenerStarted)
	require.False(t, peerState.Global.Enabled)
	for _, tree := range managedLiveACLTreeIDs(conf) {
		managedLiveACLPeer(t, ctx, d.sdk, tree, true)
	}
	receipt.Public["writerAccountID"] = h.binding.AccountId

	var spaceInfo api.SpaceInfo
	h.call(http.MethodPost, "/v1/spaces", map[string]any{"name": "PRO02 synthetic Torah HTTP native"}, http.StatusCreated, &spaceInfo)
	sourceBase := "/v1/pinkha/bound/spaces/" + spaceInfo.Id + "/managed-sources"
	originalText := "מקור משותף 🌱 e\u0301"
	sourceInput := space.ManagedSourceInput{
		Source: space.ManagedSourceKey{ProviderID: "pro02.synthetic-original-http",
			WorkspaceID: "מרחב/é/e\u0301", SourceNamespace: "source-account", SourceID: "מקור/" + uuid.NewString()},
		OperationID: "http-native/" + uuid.NewString(), Title: "מקור וציטוט אטומי", Paragraph: originalText,
		PayloadHash: managedLiveACLHash([]byte("synthetic complete HTTP source/" + originalText)),
		SourceHash:  managedLiveACLHash([]byte(originalText)),
	}
	var sourceResult space.ManagedSourceResult
	h.call(http.MethodPost, sourceBase+"/commit", unifiedManagedSourceRequest{
		Input: sourceInput, IfStartedAt: d.startedAt.Format(time.RFC3339Nano), ServerReadableConsent: true},
		http.StatusOK, &sourceResult)
	require.Equal(t, "signedLocalCommit", sourceResult.Acknowledgement)
	require.Equal(t, h.binding.AccountId, sourceResult.Identity.Scope.AccountID)
	objectID := sourceResult.Reference.ObjectID
	document := "/v1/pinkha/bound/spaces/" + spaceInfo.Id + "/managed-documents/" + objectID
	base := "/v1/pinkha/bound/spaces/" + spaceInfo.Id + "/objects/" + objectID + "/structural"
	canonical := "/v1/spaces/" + spaceInfo.Id + "/pinkha"
	receipt.Public["spaceID"], receipt.Public["objectID"] = spaceInfo.Id, objectID
	receipt.Public["sourceChangeID"] = sourceResult.ChangeID

	var legacy api.MarkdownDocument
	h.call(http.MethodGet, document+"/editor/editor_blocks/markdown", nil, http.StatusOK, &legacy)
	assetData := []byte{0, 1, 0x80, 0xff, 0, 0x21, 0x0a}
	assetSize := int64(len(assetData))
	assetInput := managedAssetMetadata{MutationID: uuid.NewString(), Name: "מקור-e\u0301.bin",
		Mime: "application/octet-stream", Size: &assetSize, SHA256: managedLiveACLHash(assetData),
		IfVersion: legacy.Version, IfStartedAt: d.startedAt.Format(time.RFC3339Nano), Consent: true}
	assetHeaders := make(http.Header)
	assetHeaders.Set("Content-Type", "application/octet-stream")
	assetHeaders.Set(managedAssetMetadataHeader, base64.StdEncoding.EncodeToString(torahHTTPEncode(t, assetInput)))
	var asset space.ManagedAssetReference
	managedLiveACLNoError(t, json.Unmarshal(h.raw(http.MethodPost, document+"/assets", assetData, assetHeaders, http.StatusOK), &asset), "original-asset-reference")

	assertPublicReader := func(wantWrite bool) space.TorahQuoteAssociationRead {
		t.Helper()
		var classification map[string]any
		h.call(http.MethodGet, document, nil, http.StatusOK, &classification)
		require.Equal(t, map[string]any{"objectId": objectID, "spaceId": spaceInfo.Id, "managedPlaintext": true}, classification)
		var mode space.ManagedDocumentEditorModeObservation
		h.call(http.MethodGet, document+"/editor-mode", nil, http.StatusOK, &mode)
		require.Equal(t, space.ManagedDocumentEditorModeStructuralRequired, mode.Mode)
		require.True(t, mode.CurrentReaderCheckedAtObservation)
		require.True(t, mode.HasStructuralControls)
		var target claims.DocumentTargetProof
		h.call(http.MethodGet, canonical+"/document-targets/"+objectID, nil, http.StatusOK, &target)
		require.True(t, target.Eligible)
		require.Equal(t, wantWrite, target.CanWrite)
		var page space.ManagedAssetPage
		h.call(http.MethodGet, document+"/assets", nil, http.StatusOK, &page)
		require.Equal(t, []space.ManagedAssetReference{asset}, page.Assets)
		require.Equal(t, assetData, h.call(http.MethodGet, document+"/assets/"+asset.FileID+"/content", nil, http.StatusOK, nil))
		return torahHTTPRead(t, h, base, objectID)
	}
	assertInactive := func() {
		t.Helper()
		var caps map[string]any
		h.call(http.MethodGet, base+"/capabilities", nil, http.StatusOK, &caps)
		for _, key := range []string{"runtimeQualified", "keyboardActivated", "torahQuoteRuntimeQualified", "torahQuoteActivated"} {
			require.Equal(t, false, caps[key], key)
		}
		require.Equal(t, true, caps["torahQuoteServiceAvailable"])
	}

	receipt.Phase = "original-http-seed-and-epoch"
	var activation space.StructuralActivationSource
	h.structural(base, "activation/capture", space.StructuralActivationCapture{
		Contract: space.StructuralActivationRecordServiceContract, ObjectID: objectID,
		OperationID: managedLiveACLHash([]byte("http-seed/" + objectID))}, &activation)
	seedInput := space.StructuralActivationInput{Contract: space.StructuralActivationRecordServiceContract,
		Binding: activation.Binding, ExpectedSeedSHA256: activation.SeedSHA256}
	var seedPrepared, seed space.StructuralActivationReceipt
	h.structural(base, "activation/prepare", seedInput, &seedPrepared)
	h.structural(base, "activation/commit", seedInput, &seed)
	require.True(t, seed.NativeRecordObserved)
	require.Equal(t, seedPrepared.ChangeID, seed.ChangeID)
	epochBinding := activation.Binding
	epochBinding.OperationID = managedLiveACLHash([]byte("http-epoch/" + objectID))
	epochInput := space.StructuralEditorEpochInput{Contract: space.StructuralEditorServiceContract,
		Binding: epochBinding, SeedActivationCID: seed.ChangeID, ExpectedSeedSHA256: seed.SeedSHA256}
	var epochPrepared, epoch space.StructuralEditorEpochReceipt
	h.structural(base, "epoch/prepare", epochInput, &epochPrepared)
	h.structural(base, "epoch/commit", epochInput, &epoch)
	require.True(t, epoch.NativeRecordObserved)
	require.Equal(t, epochPrepared.ChangeID, epoch.ChangeID)
	initial := assertPublicReader(true)
	require.Len(t, initial.Editor.Blocks, 1)
	require.Empty(t, initial.Effects)
	assertInactive()

	var installation struct{ RootObjectID string }
	h.call(http.MethodPost, canonical+"/install", nil, http.StatusOK, &installation)
	require.NotEmpty(t, installation.RootObjectID)
	writeCanonical := func(blockID string) string {
		t.Helper()
		operation := claims.Operation{Version: 1, SpaceID: spaceInfo.Id,
			OperationID: strings.ReplaceAll(uuid.NewString(), "-", ""), AuthorID: h.binding.AccountId, Kind: claims.Add,
			Target: claims.Target{ObjectID: objectID, BlockID: blockID},
			Source: claims.Source{ProviderID: "synthetic-original-canonical", CanonicalRef: "fixture/source/e\u0301"},
			Payload: torahHTTPEncode(t, map[string]any{"version": 2, "records": []any{map[string]any{
				"spaceId": spaceInfo.Id, "objectId": objectID, "item": map[string]any{
					"id": uuid.NewString(), "kind": "ref", "role": "context", "providerID": "synthetic-original-canonical",
					"externalID": "fixture/source/e\u0301", "canonicalKey": "fixture/source/e\u0301"}}}}), Observed: []string{}}
		claim, makeErr := claims.Make(operation)
		managedLiveACLNoError(t, makeErr, "original-canonical-claim")
		raw := h.call(http.MethodPost, "/v1/spaces/"+spaceInfo.Id+"/modify",
			map[string]any{"objectId": installation.RootObjectID, "dataset": claims.Dataset,
				"records": []any{map[string]any{"id": claim.RecordID(), "upsert": true,
					"ops": []any{map[string]any{"type": "$set", "value": claims.EncodeRecord(claim)}}}}},
			http.StatusOK, nil)
		result := decodeModifyResult(t, raw)
		require.Empty(t, result.Rejections)
		require.NotEmpty(t, result.ChangeId)
		return result.ChangeId
	}
	firstCanonical := writeCanonical(initial.Editor.Blocks[0].ID)
	claimsPath := canonical + "/objects/" + objectID + "/claims"
	snapshot := func() claims.ObjectSnapshot {
		t.Helper()
		var value claims.ObjectSnapshot
		h.call(http.MethodGet, claimsPath, nil, http.StatusOK, &value)
		require.True(t, value.Complete)
		require.Equal(t, claims.ObjectSnapshotScope, value.Scope)
		require.Equal(t, objectID, value.TargetObjectID)
		require.Equal(t, installation.RootObjectID, value.RootObjectID)
		require.Len(t, value.Readiness.Generation, 64)
		return value
	}
	before := snapshot()
	require.Len(t, before.Records, 1)
	watch := h.watch(claimsPath + "/subscribe")
	watch.await(t, ctx, func(frame torahHTTPSSEFrame) bool {
		return frame.snapshot != nil && frame.snapshot.Readiness.Generation == before.Readiness.Generation
	})

	receipt.Phase = "five-native-http-roles-and-real-lost-ack"
	capture, input := torahHTTPCapture(t, h, base, objectID, "http-quote-first", initial)
	for _, bad := range []space.TorahQuoteInsertionCapture{
		func() space.TorahQuoteInsertionCapture { x := capture; x.Contract += "-unknown"; return x }(),
		func() space.TorahQuoteInsertionCapture { x := capture; x.ObjectID += "-wrong-path"; return x }(),
	} {
		h.call(http.MethodPost, base+"/torah-quote/capture", bad, http.StatusBadRequest, nil)
	}
	aliased := input
	aliased.Binding.AccountID += "-foreign"
	h.call(http.MethodPost, base+"/torah-quote/prepare", aliased, http.StatusBadRequest, nil)
	unknownRead := space.TorahQuoteInsertionReadRequest{Contract: space.TorahQuoteInsertionContract + "-unknown", ObjectID: objectID}
	h.call(http.MethodPost, base+"/torah-quote/read", unknownRead, http.StatusBadRequest, nil)
	foreignHeader := make(http.Header)
	foreignHeader.Set(api.ExpectedRunHeader, strings.Repeat("0", 64))
	h.raw(http.MethodPost, base+"/torah-quote/prepare", torahHTTPEncode(t, input), foreignHeader, http.StatusConflict)
	require.Equal(t, initial.Editor.NativeFrontier, torahHTTPRead(t, h, base, objectID).Editor.NativeFrontier)

	var prepared, pending space.TorahQuoteInsertionObservation
	h.structural(base, "torah-quote/prepare", input, &prepared)
	h.structural(base, "torah-quote/status", input, &pending)
	require.NotNil(t, prepared.Receipt)
	require.NotNil(t, prepared.Receipt.Record)
	require.False(t, prepared.Receipt.Record.NativeRecordObserved)
	require.Equal(t, prepared.Receipt.Record.ChangeID, pending.Receipt.Record.ChangeID)
	loseACK.Store(true)
	_, _, _, lostErr := h.perform(http.MethodPost, base+"/torah-quote/commit", torahHTTPEncode(t, input), nil)
	require.Error(t, lostErr, "one successful original native ACK must actually be lost on the socket")
	require.EqualValues(t, 1, droppedACKs.Load())
	require.EqualValues(t, 1, commitCalls.Load())
	var stored space.TorahQuoteInsertionObservation
	ack := h.structural(base, "torah-quote/status", input, &stored)
	require.Less(t, len(ack), 64<<10)
	require.NotNil(t, stored.Receipt)
	require.NotNil(t, stored.Receipt.Record)
	require.True(t, stored.Receipt.Record.NativeRecordObserved)
	require.False(t, stored.Receipt.Record.ProjectionQualified)
	require.Equal(t, prepared.Receipt.Record.ChangeID, stored.Receipt.Record.ChangeID)
	require.Equal(t, prepared.Receipt.Record.RawSHA256, stored.Receipt.Record.RawSHA256)
	require.Len(t, stored.Receipt.Record.NativeRecordIDs, 2)
	require.Equal(t, stored.Receipt.Record.NativeRecordIDs[1], stored.Receipt.FinalBlockID)
	require.Equal(t, "ready", stored.CurrentState)
	require.NotNil(t, stored.Current)
	require.False(t, stored.Current.CurrentWriterLeaseGranted)
	require.False(t, stored.Current.GlobalConflictAcceptanceFinal)
	require.EqualValues(t, 1, commitCalls.Load(), "status must not resend the commit")

	afterQuote := assertPublicReader(true)
	require.Len(t, afterQuote.Editor.Blocks, 2)
	require.Len(t, afterQuote.Effects, 1)
	require.Equal(t, capture.Source, afterQuote.Effects[0].Source)
	require.Equal(t, capture.QuoteUTF8, afterQuote.Effects[0].QuoteUTF8)
	require.Equal(t, stored.Receipt.FinalBlockID, afterQuote.Effects[0].FinalBlockID)
	afterTargetChange := snapshot()
	require.Equal(t, before.Records, afterTargetChange.Records)
	require.NotEqual(t, before.Readiness.Generation, afterTargetChange.Readiness.Generation)
	watch.await(t, ctx, func(frame torahHTTPSSEFrame) bool {
		return frame.snapshot != nil && frame.snapshot.Readiness.Generation == afterTargetChange.Readiness.Generation
	})
	receipt.Public["quoteOnlyTargetSSEInvalidation"] = true
	receipt.Public["lostACKRecoveredWithoutCommitResend"] = true
	receipt.Public["lostACKSHA256"] = lostACKSHA.Load()
	receipt.Public["quoteChangeID"] = stored.Receipt.Record.ChangeID

	receipt.Phase = "original-canonical-carrier-after-compound"
	// Canonical-v1 targets its original legacy paragraph. The native complete
	// quote read independently proves the structural birth; no legacy row is mirrored.
	secondCanonical := writeCanonical(initial.Editor.Blocks[0].ID)
	afterCarrierChange := snapshot()
	require.Len(t, afterCarrierChange.Records, 2)
	require.Contains(t, afterCarrierChange.ReachableClaimBlockIDs, initial.Editor.Blocks[0].ID)
	require.NotEqual(t, afterTargetChange.Readiness.Generation, afterCarrierChange.Readiness.Generation)
	watch.await(t, ctx, func(frame torahHTTPSSEFrame) bool {
		return frame.snapshot != nil && frame.snapshot.Readiness.Generation == afterCarrierChange.Readiness.Generation
	})
	afterCanonical := torahHTTPRead(t, h, base, objectID)
	require.Equal(t, afterQuote.Editor.NativeFrontier, afterCanonical.Editor.NativeFrontier)
	require.Equal(t, afterQuote.Effects, afterCanonical.Effects)
	receipt.Public["canonicalOnlyCarrierSSEInvalidation"] = true
	receipt.Public["canonicalChanges"] = []string{firstCanonical, secondCanonical}
	queuedCapture, queuedInput := torahHTTPCapture(t, h, base, objectID, "http-prepared-before-reader-downgrade", afterCanonical)
	var queued space.TorahQuoteInsertionObservation
	h.structural(base, "torah-quote/prepare", queuedInput, &queued)
	require.NotNil(t, queued.Receipt)
	require.False(t, queued.Receipt.Record.NativeRecordObserved)

	receipt.Phase = "original-consensus-admin-join"
	key := func() []byte {
		_, private, keyErr := ed25519.GenerateKey(rand.Reader)
		managedLiveACLNoError(t, keyErr, "synthetic-http-admin-key")
		return private
	}
	adminIdentity := unifiedPeerIdentity{account: key(), device: key()}
	t.Cleanup(func() { clear(adminIdentity.account); clear(adminIdentity.device) })
	admin, err := sdk.Open(ctx, sdkconfig.Config{
		Storage: sdkconfig.Storage{DataDir: filepath.Join(stateDir, "administrator"), Topology: sdkconfig.StorageShared},
		Network: sdkconfig.Network{NodeConfYAML: nodeYAML, ManagedReadPolicy: sdkconfig.ManagedReadPolicyV1},
		P2P:     sdkconfig.P2P{Enabled: &off, LocalDiscovery: &off, Global: sdkconfig.GlobalP2P{Enabled: &off}},
		Types:   serverTypes(), Collections: serverCollections(), Modules: serverModules(),
	}, adminIdentity)
	managedLiveACLNoError(t, err, "original-http-admin-sdk-open")
	t.Cleanup(func() { managedLiveACLNoError(t, admin.Close(), "original-http-admin-close") })
	managedLiveACLCheckConfiguration(t, ctx, admin, conf)
	adminID := admin.Account().Id()
	require.NotEqual(t, h.binding.AccountId, adminID)
	writerSpace, err := d.sdk.Spaces().Get(ctx, spaceInfo.Id)
	managedLiveACLNoError(t, err, "http-writer-space")
	invite, err := writerSpace.ACL().CreateInvite(ctx)
	managedLiveACLNoError(t, err, "original-http-admin-invite")
	inviteToken, err := space.EncodeInvite(invite)
	managedLiveACLNoError(t, err, "original-http-admin-invite-encode")
	joined, joinErr := admin.Spaces().Join(ctx, space.JoinRequest{Invite: inviteToken})
	inviteToken = ""
	require.Nil(t, joined)
	require.ErrorIs(t, joinErr, space.ErrJoinPending)
	var requestID string
	managedLiveACLAwait(t, ctx, "http-original-admin-join-request", func(attempt context.Context) bool {
		_ = writerSpace.SyncHeads(attempt)
		requests, requestErr := writerSpace.Members().JoinRequests(attempt)
		if requestErr != nil {
			return false
		}
		for _, request := range requests {
			if request.Identity == adminID {
				requestID = request.RecordId
				return requestID != ""
			}
		}
		return false
	})
	managedLiveACLNoError(t, writerSpace.ACL().AcceptRequest(ctx, requestID, space.PermissionAdmin), "original-http-admin-grant")
	var adminSpace space.Space
	managedLiveACLAwait(t, ctx, "http-original-admin-space", func(attempt context.Context) bool {
		_ = admin.Spaces().SyncSpaceList(attempt)
		sp, getErr := admin.Spaces().Get(attempt, spaceInfo.Id)
		if getErr != nil {
			return false
		}
		me, readErr := sp.Members().Me(attempt)
		if readErr != nil || me.Identity != adminID || me.Permission != space.PermissionAdmin || me.Status != space.MemberStatusActive {
			return false
		}
		adminSpace = sp
		return true
	})

	receipt.Phase = "signed-owner-to-reader-http-admission"
	managedLiveACLNoError(t, writerSpace.ACL().OwnershipChange(ctx, adminID, space.PermissionReader), "original-http-owner-to-reader")
	me, err := writerSpace.Members().Me(ctx)
	managedLiveACLNoError(t, err, "original-http-reader-permission")
	require.Equal(t, space.PermissionReader, me.Permission)
	require.Equal(t, space.MemberStatusActive, me.Status)
	downgradeHead := managedLiveACLHead(t, ctx, writerSpace, h.binding.AccountId, conf.NetworkId)
	reader := assertPublicReader(false)
	require.Equal(t, afterQuote.Effects, reader.Effects)
	for _, role := range []string{"prepare", "commit"} {
		h.nativeWriterRefused(base+"/torah-quote/"+role, queuedInput, originalText, string(capture.QuoteUTF8))
	}
	queuedCapture.OperationID = managedLiveACLHash([]byte("http-new-capture-as-reader/" + objectID))
	h.nativeWriterRefused(base+"/torah-quote/capture", queuedCapture, originalText, string(capture.QuoteUTF8))
	require.Equal(t, reader.Editor.NativeFrontier, torahHTTPRead(t, h, base, objectID).Editor.NativeFrontier)
	readerSnapshot := snapshot()
	require.NotEqual(t, afterCarrierChange.Readiness.Generation, readerSnapshot.Readiness.Generation)
	watch.await(t, ctx, func(frame torahHTTPSSEFrame) bool {
		return frame.snapshot != nil && frame.snapshot.Readiness.Generation == readerSnapshot.Readiness.Generation
	})
	receipt.Public["downgradeACLHead"] = downgradeHead
	receipt.Public["publicReaderChainAndAssetsAfterSignedDowngrade"] = true
	receipt.Public["queuedWriterCommitDeniedAfterDowngrade"] = true

	receipt.Phase = "same-account-reader-original-gateway-reopen"
	watch.close(t)
	oldBinding := h.binding
	h.call(http.MethodDelete, "/v1/auth", nil, http.StatusNoContent, nil)
	h.binding = api.EngineBindingResponse{}
	h.call(http.MethodPost, "/v1/auth", api.AuthRequest{Mnemonic: auth.Mnemonic}, http.StatusOK, nil)
	h.call(http.MethodGet, "/v1/auth/engine-binding", nil, http.StatusOK, &h.binding)
	require.Equal(t, oldBinding.AccountId, h.binding.AccountId)
	require.NotEqual(t, oldBinding.RunId, h.binding.RunId)
	managedLiveACLCheckConfiguration(t, ctx, d.sdk, conf)
	reopened := assertPublicReader(false)
	require.Equal(t, reader.Editor.NativeFrontier, reopened.Editor.NativeFrontier)
	require.Equal(t, reader.Effects, reopened.Effects)
	writerSpace, err = d.sdk.Spaces().Get(ctx, spaceInfo.Id)
	managedLiveACLNoError(t, err, "reopened-original-reader-space")
	reopenedSnapshot := snapshot()
	reopenedWatch := h.watch(claimsPath + "/subscribe")
	reopenedWatch.await(t, ctx, func(frame torahHTTPSSEFrame) bool {
		return frame.snapshot != nil && frame.snapshot.Readiness.Generation == reopenedSnapshot.Readiness.Generation
	})
	receipt.Public["publicReaderChainAndAssetsAfterOwnerReopen"] = true
	receipt.Public["oldSSEDrainedBeforeNewOwner"] = true

	receipt.Phase = "signed-removal-original-http-and-stream-refusal"
	managedLiveACLAwait(t, ctx, "http-new-owner-authority", func(attempt context.Context) bool {
		_ = adminSpace.SyncHeads(attempt)
		me, readErr := adminSpace.Members().Me(attempt)
		return readErr == nil && me.Identity == adminID && me.Permission == space.PermissionOwner && me.Status == space.MemberStatusActive
	})
	readerAuthority, hasReaderAuthority := writerSpace.(space.CurrentReaderAuthority)
	require.True(t, hasReaderAuthority)
	managedLiveACLNoError(t, readerAuthority.CheckCurrentReader(ctx), "retained-reader-live-before-removal")
	managedLiveACLNoError(t, adminSpace.ACL().RemoveAccounts(ctx, []string{h.binding.AccountId}), "original-http-reader-remove")
	removalHead := managedLiveACLHead(t, ctx, adminSpace, adminID, conf.NetworkId)
	managedLiveACLAwait(t, ctx, "http-retained-reader-applies-signed-removal", func(attempt context.Context) bool {
		_ = writerSpace.SyncHeads(attempt)
		return errors.Is(readerAuthority.CheckCurrentReader(attempt), list.ErrInsufficientPermissions)
	})
	for _, path := range []string{document, document + "/editor-mode", document + "/assets",
		document + "/assets/" + asset.FileID + "/content", canonical + "/document-targets/" + objectID, claimsPath} {
		h.aclForbidden(http.MethodGet, path, nil, originalText, string(capture.QuoteUTF8))
	}
	h.aclForbidden(http.MethodPost, base+"/torah-quote/read",
		space.TorahQuoteInsertionReadRequest{Contract: space.TorahQuoteInsertionContract, ObjectID: objectID},
		originalText, string(capture.QuoteUTF8))
	terminal := reopenedWatch.await(t, ctx, func(frame torahHTTPSSEFrame) bool { return frame.event == "error" })
	require.NotContains(t, string(terminal.raw), originalText)
	require.NotContains(t, string(terminal.raw), string(capture.QuoteUTF8))
	var refusal map[string]any
	managedLiveACLNoError(t, json.Unmarshal(terminal.raw, &refusal), "native-watch-refusal")
	require.Len(t, refusal, 4)
	require.Equal(t, "pinkha.snapshot_unavailable", refusal["code"])
	require.Equal(t, claims.ObjectSnapshotScope, refusal["scope"])
	require.Equal(t, objectID, refusal["targetObjectId"])
	require.Equal(t, false, refusal["complete"])
	select {
	case <-reopenedWatch.done:
	case <-time.After(5 * time.Second):
		t.Fatal("original native SSE did not terminate after its authority refusal")
	}
	receipt.Public["removalACLHead"] = removalHead
	receipt.Public["publicReadsDeniedAfterSignedRemoval"] = true
	receipt.Public["originalSSEClosedAfterSignedRemoval"] = true
	require.EqualValues(t, 2, commitCalls.Load(), "one committed dispatch and one later denied prepared dispatch")
	require.EqualValues(t, 1, droppedACKs.Load())
	receipt.Public["commitDispatchCount"] = commitCalls.Load()
	receipt.Public["droppedACKCount"] = droppedACKs.Load()
	receipt.Public["finalBlockID"] = stored.Receipt.FinalBlockID
	receipt.Phase = "completed-original-http-native-journey"
	// Keys/custody and servers are closed by the original owners in cleanup.
	// The final receipt is written last, after those cleanups have run.
	t.Log(fmt.Sprintf("qualified new original HTTP native path; compound effects=%d", len(reopened.Effects)))
}
