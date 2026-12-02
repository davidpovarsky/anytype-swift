//go:build linux && mobile && pinkha_managed_live_acl_acceptance && pinkha_torah_quote_http_acceptance && pinkha_structural_complete_http_acceptance

package server

// One original bound gateway/SDK owner at a time. The response fault holds the
// real Write INSIDE the admitted handler, then drops that actual socket. It
// never constructs a gate holder, native receipt, capability or second engine.

import (
	"bytes"
	"context"
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"
	"unicode/utf16"

	"github.com/anyproto/any-store/v2/anyenc"
	sdkconfig "github.com/anyproto/any-sync-sdk/config"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/api"
	"github.com/anyproto/any/internal/config"
	"github.com/anyproto/any/internal/editor"
	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
)

type completeHTTPBody struct {
	Role     string `json:"role"`
	Path     string `json:"path"`
	Bytes    int    `json:"bytes"`
	SHA256   string `json:"sha256"`
	Delivery string `json:"delivery"`
}

// Only these public fields can reach the packet. In particular the original
// or replacement run binding, auth response and control token are absent.
type completeHTTPProof struct {
	Contract                 string             `json:"contract"`
	Selection                string             `json:"selection"`
	Status                   string             `json:"status"`
	Phase                    string             `json:"phase"`
	StartedAt                time.Time          `json:"startedAt"`
	FinishedAt               time.Time          `json:"finishedAt"`
	DeploymentSHA256         string             `json:"deploymentSHA256"`
	ClientSHA256             string             `json:"clientSHA256"`
	DeploymentNativeSource   string             `json:"deploymentNativeSource"`
	Bodies                   []completeHTTPBody `json:"bodies"`
	Assertions               map[string]bool    `json:"assertions"`
	RouteCounts              map[string]int     `json:"routeCounts"`
	OperationID              string             `json:"operationID,omitempty"`
	ChangeID                 string             `json:"changeID,omitempty"`
	PrivateStateRetained     bool               `json:"privateStateRetained"`
	SwiftACKCustodyQualified bool               `json:"swiftACKCustodyQualified"`
}

type completeHTTPPublicPacket struct {
	proof   completeHTTPProof
	bodies  map[string][]byte
	secrets []string // RAM only; never JSON encoded or logged, including on failure.
}

func completeHTTPNoError(t *testing.T, err error, phase string) {
	t.Helper()
	if err != nil {
		t.Fatalf("%s: error type=%T", phase, err)
	}
}

func (p *completeHTTPPublicPacket) body(t *testing.T, role, delivery string, raw []byte) {
	t.Helper()
	allowed := map[string]bool{
		"capabilitiesBefore": true, "beforeRead": true, "keyboardRequest": true,
		"proposalResponse": true, "preparedResponse": true, "droppedCommitResponse": true,
		"readWhileCommitHeld": true, "capabilitiesAfterReopen": true,
		"statusAfterReopenResponse": true, "readAfterRecovery": true,
		"replayedResponse": true, "readAfterReplay": true,
	}
	require.True(t, allowed[role], "only explicitly public complete HTTP roles may be retained")
	require.True(t, p.bodies[role] == nil, "duplicate public response role")
	require.LessOrEqual(t, len(raw), 12<<20)
	total := len(raw)
	for _, body := range p.bodies {
		total += len(body)
	}
	require.LessOrEqual(t, total, 64<<20)
	for _, secret := range p.secrets {
		if secret != "" {
			require.False(t, bytes.Contains(raw, []byte(secret)), "private binding or credential appeared in a public body")
		}
	}
	if role == "droppedCommitResponse" {
		require.Equal(t, "native-produced-not-client-delivered", delivery)
	} else if role == "keyboardRequest" {
		require.Equal(t, "original-public-request", delivery)
	} else {
		require.Equal(t, "client-delivered", delivery)
	}
	p.bodies[role] = bytes.Clone(raw)
	p.proof.Bodies = append(p.proof.Bodies, completeHTTPBody{role, role + ".json", len(raw), managedLiveACLHash(raw), delivery})
}

// Uses the qualified harness's original transport, but NEVER its run-ID-valued
// assertion diagnostics. Binding headers are compared in memory as booleans.
func completeHTTPCall(t *testing.T, h *torahHTTPHarness, method, path string, input any, want int, result any) []byte {
	t.Helper()
	raw, headers, status, err := h.perform(method, path, torahHTTPEncode(t, input), nil)
	completeHTTPNoError(t, err, "original-complete-http-request")
	require.Equal(t, want, status, "unexpected original HTTP status; bodySHA256=%s", managedLiveACLHash(raw))
	if status == http.StatusOK && strings.HasPrefix(path, "/v1/pinkha/bound/") {
		require.True(t, headers.Get(api.BindingContractHeader) == api.EngineBindingContract, "actual binding contract differs")
		require.True(t, headers.Get(api.BoundAccountHeader) == h.binding.AccountId, "actual bound account differs")
		require.True(t, headers.Get(api.BoundRunHeader) == h.binding.RunId, "actual bound generation differs")
	}
	if result != nil {
		completeHTTPNoError(t, json.Unmarshal(raw, result), "original-complete-http-decode")
	}
	return raw
}

func completeHTTPStructural(t *testing.T, h *torahHTTPHarness, base, role string, input, result any) []byte {
	t.Helper()
	raw := completeHTTPCall(t, h, http.MethodPost, base+"/"+role, input, http.StatusOK, nil)
	var envelope torahHTTPEnvelope
	completeHTTPNoError(t, json.Unmarshal(raw, &envelope), "original-complete-envelope")
	require.True(t, envelope.Contract == structuralHTTPContract && envelope.Error == nil, "original native operation failed")
	require.True(t, len(envelope.Result) != 0 && string(envelope.Result) != "null", "native success result is missing")
	completeHTTPNoError(t, json.Unmarshal(envelope.Result, result), "original-complete-result")
	return raw
}

func completeHTTPRead(t *testing.T, h *torahHTTPHarness, base, objectID string) (space.TorahQuoteAssociationRead, []byte) {
	t.Helper()
	var value space.TorahQuoteAssociationRead
	raw := completeHTTPStructural(t, h, base, "torah-quote/read", space.TorahQuoteInsertionReadRequest{
		Contract: space.TorahQuoteInsertionContract, ObjectID: objectID}, &value)
	require.Equal(t, space.TorahQuoteInsertionContract, value.Contract)
	require.True(t, value.CompleteOperationClosureVerified)
	require.NotNil(t, value.Editor)
	require.Equal(t, space.TorahQuoteEditorGrammar, value.Editor.Grammar)
	require.True(t, value.Editor.CurrentSignedFrontierVerified && value.Editor.WholeGroupSemanticsVerified && value.Editor.AtomicallyPublished)
	require.False(t, value.Editor.CurrentWriterLeaseGranted)
	return value, raw
}

func completeHTTPRecordEqual(a, b *space.StructuralEditorGroupReceipt) bool {
	return a != nil && b != nil && a.Contract == b.Contract && a.Grammar == b.Grammar && a.Binding == b.Binding &&
		a.EpochCID == b.EpochCID && a.SeedActivationCID == b.SeedActivationCID && a.SeedSHA256 == b.SeedSHA256 &&
		a.ExpectedProjectionSHA256 == b.ExpectedProjectionSHA256 && a.ChangeID == b.ChangeID &&
		a.RawSHA256 == b.RawSHA256 && a.PayloadSHA256 == b.PayloadSHA256 &&
		reflect.DeepEqual(a.NativeParents, b.NativeParents) && reflect.DeepEqual(a.NativeRecordIDs, b.NativeRecordIDs)
}

type completeHTTPHeldACK struct {
	account, run string // Actual private binding; never copied to public evidence.
	prepared     *space.StructuralEditorGroupReceipt
	ready        chan struct{}
	release      chan struct{}
	finished     chan struct{}
	releaseOnce  sync.Once
	writeOnce    atomic.Bool
	mu           sync.Mutex
	body         []byte
	failure      string // Closed constant diagnostic, never a raw response/error.
	dropped      bool
}

func (h *completeHTTPHeldACK) unblock() { h.releaseOnce.Do(func() { close(h.release) }) }

type completeHTTPHeldWriter struct {
	http.ResponseWriter
	hold   *completeHTTPHeldACK
	status int
}

// Preserve the original response controller's engine-cancellation deadline.
func (w *completeHTTPHeldWriter) Unwrap() http.ResponseWriter { return w.ResponseWriter }

func (w *completeHTTPHeldWriter) WriteHeader(status int) {
	w.status = status
	w.ResponseWriter.WriteHeader(status)
}

func (w *completeHTTPHeldWriter) Write(body []byte) (int, error) {
	if !w.hold.writeOnce.CompareAndSwap(false, true) {
		return w.ResponseWriter.Write(body)
	}
	var envelope struct {
		Contract string
		Result   *space.StructuralEditorCompleteGroupReceipt
		Error    *structuralHTTPError
	}
	err := json.Unmarshal(body, &envelope)
	valid := len(body) < 64<<10 && w.status == http.StatusOK && err == nil && envelope.Error == nil &&
		envelope.Contract == structuralHTTPContract && envelope.Result != nil &&
		envelope.Result.Contract == space.StructuralEditorCompleteWindowContract && envelope.Result.Record != nil &&
		envelope.Result.Record.Contract == space.StructuralEditorServiceContract &&
		envelope.Result.Record.Grammar == "pinkha-structural-editor-v2" && envelope.Result.Record.NativeRecordObserved &&
		!envelope.Result.Record.ProjectionQualified && !envelope.Result.Record.CurrentWriterLeaseGranted && !envelope.Result.Record.GlobalConflictAcceptanceFinal &&
		completeHTTPRecordEqual(w.hold.prepared, envelope.Result.Record) &&
		w.Header().Get(api.BindingContractHeader) == api.EngineBindingContract &&
		w.Header().Get(api.BoundAccountHeader) == w.hold.account && w.Header().Get(api.BoundRunHeader) == w.hold.run
	w.hold.mu.Lock()
	if valid {
		w.hold.body = bytes.Clone(body)
	} else {
		w.hold.failure = "original-bound-native-ack-not-observed"
	}
	w.hold.mu.Unlock()
	close(w.hold.ready)
	if !valid {
		return w.ResponseWriter.Write(body)
	}
	timer := time.NewTimer(5 * time.Second)
	defer timer.Stop()
	select {
	case <-w.hold.release:
	case <-timer.C:
		w.hold.mu.Lock()
		w.hold.failure = "fixture-write-hold-expired"
		w.hold.mu.Unlock()
		return 0, context.DeadlineExceeded
	}
	hijacker, ok := w.ResponseWriter.(http.Hijacker)
	if !ok {
		w.hold.mu.Lock()
		w.hold.failure = "original-socket-hijack-unavailable"
		w.hold.mu.Unlock()
		return 0, io.ErrClosedPipe
	}
	connection, _, err := hijacker.Hijack()
	if err != nil {
		w.hold.mu.Lock()
		w.hold.failure = "original-socket-hijack-failed"
		w.hold.mu.Unlock()
		return 0, io.ErrClosedPipe
	}
	err = connection.Close()
	w.hold.mu.Lock()
	w.hold.dropped = err == nil
	if err != nil {
		w.hold.failure = "original-socket-close-failed"
	}
	w.hold.mu.Unlock()
	return 0, io.ErrClosedPipe
}

type completeHTTPAsync struct {
	done   chan struct{}
	status int
	err    error
}

func completeHTTPAsyncRequest(h *torahHTTPHarness, method, path string, body []byte) *completeHTTPAsync {
	call := &completeHTTPAsync{done: make(chan struct{})}
	go func() {
		_, _, call.status, call.err = h.perform(method, path, body, nil)
		close(call.done)
	}()
	return call
}

func completeHTTPAwait(t *testing.T, done <-chan struct{}, stage string) {
	t.Helper()
	select {
	case <-done:
	case <-time.After(15 * time.Second):
		t.Fatalf("original complete HTTP lifecycle did not finish: %s", stage)
	}
}

func completeHTTPSharedRead(t *testing.T, value space.TorahQuoteAssociationRead) []byte {
	t.Helper()
	copyValue := value
	copyEditor := *value.Editor
	copyEditor.LocalAddSeq, copyEditor.LocalApplySeq = 0, 0
	copyValue.Editor = &copyEditor
	return torahHTTPEncode(t, copyValue)
}

func completeHTTPOnlyBodyChanged(t *testing.T, before, after space.StructuralEditorBlock) {
	t.Helper()
	require.Equal(t, before.ID, after.ID)
	require.Equal(t, before.OriginID, after.OriginID)
	require.Equal(t, before.BirthCID, after.BirthCID)
	require.Equal(t, before.StateWriter, after.StateWriter)
	a, err := (&anyenc.Parser{}).Parse(before.CanonicalContent)
	completeHTTPNoError(t, err, "original-before-canonical-parser")
	b, err := (&anyenc.Parser{}).Parse(after.CanonicalContent)
	completeHTTPNoError(t, err, "original-after-canonical-parser")
	aa, err := a.Object()
	completeHTTPNoError(t, err, "original-before-canonical-object")
	bb, err := b.Object()
	completeHTTPNoError(t, err, "original-after-canonical-object")
	require.Equal(t, aa.Len(), bb.Len())
	aa.Visit(func(key []byte, value *anyenc.Value) {
		if bytes.Equal(key, []byte("text")) {
			return
		}
		other := b.Get(string(key))
		require.NotNil(t, other)
		require.Equal(t, value.MarshalTo(nil), other.MarshalTo(nil), "unrelated original canonical field changed")
	})
}

func TestStructuralCompleteWindowHTTPOriginalOwnerRecovery(t *testing.T) {
	deployment, conf, nodeYAML, deploymentHash := managedLiveACLPreflight(t)
	evidenceRoot := os.Getenv("PINKHA_STRUCTURAL_COMPLETE_HTTP_EVIDENCE_DIR")
	require.True(t, filepath.IsAbs(evidenceRoot))
	physical, err := filepath.EvalSymlinks(evidenceRoot)
	completeHTTPNoError(t, err, "complete-http-evidence-parent")
	require.Equal(t, filepath.Clean(evidenceRoot), physical)
	runDir, err := os.MkdirTemp(evidenceRoot, "native-complete-http-")
	completeHTTPNoError(t, err, "complete-http-private-directory")
	stateDir := filepath.Join(runDir, "native")
	completeHTTPNoError(t, os.Mkdir(stateDir, 0700), "complete-http-private-native-directory")
	packet := &completeHTTPPublicPacket{bodies: map[string][]byte{}, proof: completeHTTPProof{
		Contract: "pinkha-structural-complete-window-http-native-result-v1", Selection: t.Name(),
		StartedAt: time.Now().UTC(), Phase: "original-owner-open", DeploymentSHA256: deploymentHash,
		ClientSHA256: managedLiveACLHash(nodeYAML), DeploymentNativeSource: deployment.NativeSourceCommit,
		Assertions: map[string]bool{}, PrivateStateRetained: true,
	}}
	var countMu sync.Mutex
	counts := map[string]int{}
	t.Cleanup(func() {
		packet.proof.FinishedAt = time.Now().UTC()
		packet.proof.Status = "failed"
		if !t.Failed() {
			packet.proof.Status = "passed"
		}
		countMu.Lock()
		packet.proof.RouteCounts = make(map[string]int, len(counts))
		for key, value := range counts {
			packet.proof.RouteCounts[key] = value
		}
		countMu.Unlock()
		// Recheck all permitted bodies against both generation values after
		// every original owner cleanup; no header/run/token is serialized.
		for _, entry := range packet.proof.Bodies {
			body := packet.bodies[entry.Role]
			for _, secret := range packet.secrets {
				if secret != "" && bytes.Contains(body, []byte(secret)) {
					t.Error("private value found in complete HTTP public packet; no packet written")
					return
				}
			}
		}
		publicDir := filepath.Join(runDir, "public")
		completeHTTPNoError(t, os.Mkdir(publicDir, 0700), "complete-http-public-directory")
		write := func(name string, raw []byte) {
			file, openErr := os.OpenFile(filepath.Join(publicDir, name), os.O_WRONLY|os.O_CREATE|os.O_EXCL, 0600)
			completeHTTPNoError(t, openErr, "complete-http-exclusive-public-file")
			n, writeErr := file.Write(raw)
			syncErr := file.Sync()
			closeErr := file.Close()
			completeHTTPNoError(t, writeErr, "complete-http-public-write")
			require.Equal(t, len(raw), n)
			completeHTTPNoError(t, syncErr, "complete-http-public-sync")
			completeHTTPNoError(t, closeErr, "complete-http-public-close")
		}
		for _, entry := range packet.proof.Bodies {
			write(entry.Path, packet.bodies[entry.Role])
		}
		raw, encodeErr := json.MarshalIndent(packet.proof, "", "  ")
		completeHTTPNoError(t, encodeErr, "complete-http-result-encode")
		write("RESULT.json", append(raw, '\n'))
		t.Logf("original complete HTTP private state and public packet retained: %s status=%s", runDir, packet.proof.Status)
	})
	ctx, cancel := context.WithTimeout(context.Background(), 6*time.Minute)
	t.Cleanup(cancel)
	off := false
	d := newUnauthorizedDeps(t)
	d.root, d.cfg.DataDir = filepath.Join(stateDir, "writer-http"), filepath.Join(stateDir, "writer-http")
	d.cfg.Mode, d.cfg.Storage.Topology = config.ModeManaged, "shared"
	d.cfg.Network.NodeconfPath, d.cfg.Network.Nodeconf = "", string(nodeYAML)
	d.cfg.Network.ManagedReadPolicy = string(sdkconfig.ManagedReadPolicyV1)
	d.cfg.P2P.Enabled, d.cfg.P2P.LocalDiscovery, d.cfg.P2P.Global.Enabled = &off, &off, &off
	d.controlToken, err = mintControlToken()
	completeHTTPNoError(t, err, "complete-http-control-token")
	packet.secrets = append(packet.secrets, d.controlToken)
	router := buildEcho(d)
	var armed atomic.Bool
	var hold *completeHTTPHeldACK // Published before armed.Store; never changed while armed/request is active.
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		for _, role := range []string{"keyboard", "prepare", "commit", "status"} {
			if r.Method == http.MethodPost && strings.HasSuffix(r.URL.Path, "/complete/"+role) {
				countMu.Lock()
				counts[role]++
				countMu.Unlock()
				break
			}
		}
		if r.Method == http.MethodPost && strings.HasSuffix(r.URL.Path, "/complete/commit") && armed.CompareAndSwap(true, false) {
			defer close(hold.finished)
			router.ServeHTTP(&completeHTTPHeldWriter{ResponseWriter: w, hold: hold}, r)
			return
		}
		router.ServeHTTP(w, r)
	}))
	t.Cleanup(server.Close)
	client := server.Client()
	client.Timeout = 45 * time.Second
	h := &torahHTTPHarness{t: t, ctx: ctx, client: client, baseURL: server.URL, token: d.controlToken}
	var auth api.AuthResponse
	completeHTTPCall(t, h, http.MethodPost, "/v1/auth", api.AuthRequest{}, http.StatusOK, &auth)
	require.True(t, auth.Mnemonic != "", "original auth did not produce synthetic account recovery input")
	packet.secrets = append(packet.secrets, auth.Mnemonic)
	completeHTTPCall(t, h, http.MethodGet, "/v1/auth/engine-binding", nil, http.StatusOK, &h.binding)
	packet.secrets = append(packet.secrets, h.binding.RunId)
	require.True(t, h.binding.AccountId == auth.AccountId && h.binding.NetworkId == conf.NetworkId, "original binding account/network mismatch")
	managedLiveACLCheckConfiguration(t, ctx, d.sdk, conf)
	peerState := d.sdk.P2PStatus()
	require.False(t, peerState.Enabled || peerState.LocalDiscovery || peerState.ListenerStarted || peerState.Global.Enabled)
	for _, tree := range managedLiveACLTreeIDs(conf) {
		managedLiveACLPeer(t, ctx, d.sdk, tree, true)
	}

	var sp api.SpaceInfo
	completeHTTPCall(t, h, http.MethodPost, "/v1/spaces", map[string]any{"name": "synthetic complete-window HTTP"}, http.StatusCreated, &sp)
	sourceInput := space.ManagedSourceInput{Source: space.ManagedSourceKey{ProviderID: "synthetic-original-complete-http",
		WorkspaceID: "מרחב/é/e\u0301", SourceNamespace: "complete-native", SourceID: uuid.NewString()},
		OperationID: "complete-http-source/" + uuid.NewString(), Title: "מקור וציטוט", Paragraph: "מקור 🌱 e\u0301",
		PayloadHash: managedLiveACLHash([]byte("synthetic complete-window full source")), SourceHash: managedLiveACLHash([]byte("מקור 🌱 e\u0301"))}
	var source space.ManagedSourceResult
	completeHTTPCall(t, h, http.MethodPost, "/v1/pinkha/bound/spaces/"+sp.Id+"/managed-sources/commit", unifiedManagedSourceRequest{
		Input: sourceInput, IfStartedAt: d.startedAt.Format(time.RFC3339Nano), ServerReadableConsent: true}, http.StatusOK, &source)
	require.Equal(t, "signedLocalCommit", source.Acknowledgement)
	require.Equal(t, sourceInput.Source, source.Identity.Scope.Key)
	objectID := source.Reference.ObjectID
	base := "/v1/pinkha/bound/spaces/" + sp.Id + "/objects/" + objectID + "/structural"

	capabilities := func(role string) {
		var caps map[string]any
		raw := completeHTTPCall(t, h, http.MethodGet, base+"/capabilities", nil, http.StatusOK, &caps)
		require.Equal(t, space.StructuralEditorCompleteWindowContract, caps["completeWindowContract"])
		require.Equal(t, "pinkha-structural-editor-v2", caps["completeWindowGroupGrammar"])
		require.Equal(t, space.TorahQuoteEditorGrammar, caps["completeWindowReadGrammar"])
		require.Equal(t, true, caps["completeWindowServiceAvailable"])
		for _, key := range []string{"runtimeQualified", "keyboardActivated", "torahQuoteRuntimeQualified", "torahQuoteActivated", "completeWindowRuntimeQualified", "completeWindowActivated"} {
			require.Equal(t, false, caps[key], key)
		}
		packet.body(t, role, "client-delivered", raw)
	}
	capabilities("capabilitiesBefore")
	var activation space.StructuralActivationSource
	completeHTTPStructural(t, h, base, "activation/capture", space.StructuralActivationCapture{
		Contract: space.StructuralActivationRecordServiceContract, ObjectID: objectID, OperationID: managedLiveACLHash([]byte("complete-http-seed/" + objectID))}, &activation)
	seedInput := space.StructuralActivationInput{Contract: space.StructuralActivationRecordServiceContract, Binding: activation.Binding, ExpectedSeedSHA256: activation.SeedSHA256}
	var seedPrepared, seed space.StructuralActivationReceipt
	completeHTTPStructural(t, h, base, "activation/prepare", seedInput, &seedPrepared)
	completeHTTPStructural(t, h, base, "activation/commit", seedInput, &seed)
	require.True(t, seed.NativeRecordObserved)
	require.Equal(t, seedPrepared.ChangeID, seed.ChangeID)
	binding := activation.Binding
	binding.OperationID = managedLiveACLHash([]byte("complete-http-epoch/" + objectID))
	epochInput := space.StructuralEditorEpochInput{Contract: space.StructuralEditorServiceContract, Binding: binding, SeedActivationCID: seed.ChangeID, ExpectedSeedSHA256: seed.SeedSHA256}
	var epochPrepared, epoch space.StructuralEditorEpochReceipt
	completeHTTPStructural(t, h, base, "epoch/prepare", epochInput, &epochPrepared)
	completeHTTPStructural(t, h, base, "epoch/commit", epochInput, &epoch)
	require.True(t, epoch.NativeRecordObserved)
	require.Equal(t, epochPrepared.ChangeID, epoch.ChangeID)
	initial, _ := completeHTTPRead(t, h, base, objectID)
	require.Len(t, initial.Editor.Blocks, 1)
	selected := initial.Editor.Blocks[0]
	quoteBytes := []byte("ציטוט 🧭 e\u0301")
	quoteRequest := space.TorahQuoteInsertionCapture{Contract: space.TorahQuoteInsertionContract, ObjectID: objectID, EpochCID: initial.Editor.EpochCID,
		OperationID: managedLiveACLHash([]byte("complete-http-quote/" + objectID)), ExpectedSeedActivationCID: initial.Editor.SeedActivationCID,
		ExpectedSeedSHA256: initial.Editor.SeedSHA256, ExpectedProjectionSHA256: initial.Editor.ProjectionSHA256,
		ExpectedNativeParents: append([]string(nil), initial.Editor.NativeFrontier...),
		Selection:             space.TorahQuoteSelection{BlockID: selected.ID, StateWriter: selected.StateWriter, ContentSHA256: selected.ContentSHA256, StartUTF16: len(utf16.Encode([]rune(selected.DisplayText)))},
		Placement:             space.TorahQuoteAfterLastVisible, QuoteDirection: space.TorahQuoteDirectionNatural, QuoteUTF8: bytes.Clone(quoteBytes), QuoteInlineUTF8: bytes.Clone(quoteBytes),
		Source: space.TorahQuoteSourceCapture{Contract: space.TorahQuoteSourceCaptureContract, ProviderID: "synthetic.original/é/e\u0301",
			Encoding: space.TorahQuoteOtzariaActionRef, OriginalCarrier: []byte("{\"futureVersion\":97,\"unknown\":\"e\\u0301\"}"), OriginalAnchorCapture: []byte{0xff, 0, 7, 0x80}, OriginalProviderRevision: []byte("catalog=3;data=5;editor=7")}}
	var quoteCapture space.TorahQuoteInsertionPreparationSource
	completeHTTPStructural(t, h, base, "torah-quote/capture", quoteRequest, &quoteCapture)
	quoteInput := space.TorahQuoteInsertionInput{Contract: quoteCapture.Contract, Binding: quoteCapture.Binding, Compound: quoteCapture.Compound}
	var quotePrepared, quoteStored space.TorahQuoteInsertionObservation
	completeHTTPStructural(t, h, base, "torah-quote/prepare", quoteInput, &quotePrepared)
	completeHTTPStructural(t, h, base, "torah-quote/commit", quoteInput, &quoteStored)
	require.NotNil(t, quoteStored.Receipt)
	require.NotNil(t, quoteStored.Receipt.Record)
	require.True(t, quoteStored.Receipt.Record.NativeRecordObserved)
	before, beforeRaw := completeHTTPRead(t, h, base, objectID)
	packet.body(t, "beforeRead", "client-delivered", beforeRaw)
	require.Len(t, before.Effects, 1)
	var quoteBlock *space.StructuralEditorBlock
	for i := range before.Editor.Blocks {
		if before.Editor.Blocks[i].ID == quoteStored.Receipt.FinalBlockID {
			quoteBlock = &before.Editor.Blocks[i]
		}
	}
	require.NotNil(t, quoteBlock)
	request := editor.StructuralKeyboardCompleteRequest{Contract: space.StructuralEditorCompleteWindowContract, Request: editor.StructuralKeyboardRequest{
		Contract: editor.StructuralKeyboardContract, ObjectID: objectID, EpochCID: before.Editor.EpochCID, OperationID: managedLiveACLHash([]byte("complete-http-body/" + objectID)),
		Action: "edit", ExpectedProjectionSHA256: before.Editor.ProjectionSHA256, ExpectedNativeParents: append([]string(nil), before.Editor.NativeFrontier...),
		BlockID: quoteBlock.ID, StateWriter: quoteBlock.StateWriter, ContentSHA256: quoteBlock.ContentSHA256, RawText: quoteBlock.RawText,
		DraftText: "גוף ערוך 🧭 e\u0301", SelectionUTF16: 0, SelectionLengthUTF16: 0}}
	packet.body(t, "keyboardRequest", "original-public-request", torahHTTPEncode(t, request))
	badRequest := request
	badRequest.Contract += "-unknown"
	completeHTTPCall(t, h, http.MethodPost, base+"/complete/keyboard", badRequest, http.StatusBadRequest, nil)
	var proposal editor.StructuralKeyboardCompleteProposal
	raw := completeHTTPStructural(t, h, base, "complete/keyboard", request, &proposal)
	packet.body(t, "proposalResponse", "client-delivered", raw)
	require.Equal(t, request, proposal.Request)
	require.True(t, proposal.CurrentStoreWriterCheckedAtCapture)
	require.False(t, proposal.CurrentWriterLeaseGranted)
	immutableInput := torahHTTPEncode(t, proposal.Input)
	badInput := proposal.Input
	badInput.Input.Binding.AccountID += "-foreign"
	completeHTTPCall(t, h, http.MethodPost, base+"/complete/prepare", badInput, http.StatusBadRequest, nil)
	var prepared space.StructuralEditorCompleteGroupReceipt
	raw = completeHTTPStructural(t, h, base, "complete/prepare", proposal.Input, &prepared)
	packet.body(t, "preparedResponse", "client-delivered", raw)
	require.NotNil(t, prepared.Record)
	require.Equal(t, space.StructuralEditorCompleteWindowContract, prepared.Contract)
	require.Equal(t, space.StructuralEditorServiceContract, prepared.Record.Contract)
	require.False(t, prepared.Record.NativeRecordObserved)
	stillBefore, _ := completeHTTPRead(t, h, base, objectID)
	require.Equal(t, before.Editor.NativeFrontier, stillBefore.Editor.NativeFrontier)
	// The old route cannot adopt the reservation selected by the new outer contract.
	oldRaw := completeHTTPCall(t, h, http.MethodPost, base+"/group/commit", proposal.Input.Input, http.StatusOK, nil)
	var oldRefusal torahHTTPEnvelope
	completeHTTPNoError(t, json.Unmarshal(oldRaw, &oldRefusal), "original-v2-refusal")
	require.True(t, oldRefusal.Error != nil && string(oldRefusal.Result) == "null", "old route adopted complete reservation")

	d.authMu.Lock()
	oldEngine := d.eng
	d.gate.mu.Lock()
	oldGeneration := d.gate.cur
	boundOwner := oldEngine != nil && oldGeneration != nil && oldGeneration.engine == oldEngine &&
		oldEngine.account == h.binding.AccountId && oldEngine.runID == h.binding.RunId
	d.gate.mu.Unlock()
	d.authMu.Unlock()
	require.True(t, boundOwner, "original published owner differs from authenticated binding")
	hold = &completeHTTPHeldACK{account: h.binding.AccountId, run: h.binding.RunId, prepared: prepared.Record,
		ready: make(chan struct{}), release: make(chan struct{}), finished: make(chan struct{})}
	var commitCall, logoutCall *completeHTTPAsync
	t.Cleanup(func() {
		hold.unblock()
		if commitCall != nil {
			completeHTTPAwait(t, commitCall.done, "commit-client-cleanup")
		}
		if logoutCall != nil {
			completeHTTPAwait(t, logoutCall.done, "logout-client-cleanup")
		}
	})
	packet.proof.Phase = "native-ack-held-inside-original-gate"
	armed.Store(true)
	commitCall = completeHTTPAsyncRequest(h, http.MethodPost, base+"/complete/commit", immutableInput)
	completeHTTPAwait(t, hold.ready, "native-ack-write-ready")
	hold.mu.Lock()
	validHeld := hold.failure == "" && len(hold.body) != 0
	droppedBody := bytes.Clone(hold.body)
	hold.mu.Unlock()
	require.True(t, validHeld, "real bound native ACK was not held")
	packet.body(t, "droppedCommitResponse", "native-produced-not-client-delivered", droppedBody)
	d.gate.mu.Lock()
	activeHolder := d.gate.cur == oldGeneration && oldGeneration.n > 0 && !oldGeneration.closed
	d.gate.mu.Unlock()
	require.True(t, activeHolder, "Write hold was outside the original admitted generation")
	heldRead, heldReadRaw := completeHTTPRead(t, h, base, objectID)
	packet.body(t, "readWhileCommitHeld", "client-delivered", heldReadRaw)
	require.Equal(t, before.Effects, heldRead.Effects)
	require.Contains(t, heldRead.Editor.NativeFrontier, prepared.Record.ChangeID)
	var edited *space.StructuralEditorBlock
	for i := range heldRead.Editor.Blocks {
		if heldRead.Editor.Blocks[i].ID == quoteBlock.ID {
			edited = &heldRead.Editor.Blocks[i]
		}
	}
	require.NotNil(t, edited)
	require.Equal(t, request.Request.DraftText, edited.RawText)
	completeHTTPOnlyBodyChanged(t, *quoteBlock, *edited)
	logoutCall = completeHTTPAsyncRequest(h, http.MethodDelete, "/v1/auth", nil)
	completeHTTPAwait(t, oldEngine.ctx.Done(), "original-owner-cancellation")
	var drained <-chan struct{}
	require.Eventually(t, func() bool {
		d.gate.mu.Lock()
		defer d.gate.mu.Unlock()
		if d.gate.cur == oldGeneration && oldGeneration.closed && oldGeneration.n > 0 && oldGeneration.drained != nil {
			drained = oldGeneration.drained
			return true
		}
		return false
	}, time.Second, time.Millisecond, "original closed generation did not retain its real holder")
	select {
	case <-drained:
		t.Fatal("original drain completed before held handler returned")
	default:
	}
	select {
	case <-logoutCall.done:
		t.Fatal("original logout completed before held handler returned")
	default:
	}
	packet.proof.Assertions["nativeACKHeldInsideOriginalGeneration"] = true
	packet.proof.Assertions["originalLogoutWaitedForActualHolder"] = true
	hold.unblock()
	completeHTTPAwait(t, hold.finished, "original-handler-left")
	completeHTTPAwait(t, commitCall.done, "lost-ack-client-return")
	completeHTTPAwait(t, drained, "original-generation-drained")
	completeHTTPAwait(t, logoutCall.done, "original-logout-return")
	require.True(t, commitCall.err != nil, "actual dropped native response unexpectedly reached the client")
	completeHTTPNoError(t, logoutCall.err, "original-logout-http")
	require.Equal(t, http.StatusNoContent, logoutCall.status)
	hold.mu.Lock()
	dropped := hold.dropped && hold.failure == ""
	hold.mu.Unlock()
	require.True(t, dropped, "actual native ACK socket was not closed by the bounded fixture")
	d.authMu.Lock()
	retired := d.eng == nil && d.sdk == nil && !d.ready.Load()
	d.authMu.Unlock()
	d.gate.mu.Lock()
	emptyGeneration := oldGeneration.closed && oldGeneration.n == 0
	d.gate.mu.Unlock()
	require.True(t, retired && emptyGeneration, "original owner teardown did not complete after its drain")
	packet.proof.Assertions["actualSocketLostNativeProducedACK"] = true
	packet.proof.Assertions["originalGenerationDrainedBeforeOwnerReopen"] = true

	packet.proof.Phase = "same-account-database-reopen-readonly-recovery"
	oldBinding := h.binding
	h.binding = api.EngineBindingResponse{}
	completeHTTPCall(t, h, http.MethodPost, "/v1/auth", api.AuthRequest{Mnemonic: auth.Mnemonic}, http.StatusOK, nil)
	completeHTTPCall(t, h, http.MethodGet, "/v1/auth/engine-binding", nil, http.StatusOK, &h.binding)
	packet.secrets = append(packet.secrets, h.binding.RunId)
	require.True(t, h.binding.AccountId == oldBinding.AccountId && h.binding.NetworkId == oldBinding.NetworkId &&
		h.binding.RunId != "" && h.binding.RunId != oldBinding.RunId, "original owner reopen did not retain account/network with a fresh binding")
	managedLiveACLCheckConfiguration(t, ctx, d.sdk, conf)
	capabilities("capabilitiesAfterReopen")
	// An old owner cannot deliver even a read-only status into the new run.
	stale := *h
	stale.binding = oldBinding
	var mismatch api.ErrorEnvelope
	completeHTTPCall(t, &stale, http.MethodPost, base+"/complete/status", proposal.Input, http.StatusConflict, &mismatch)
	require.Equal(t, "auth.binding_mismatch", mismatch.Error.Code)
	countMu.Lock()
	beforeRecoveryCounts := map[string]int{"keyboard": counts["keyboard"], "prepare": counts["prepare"], "commit": counts["commit"]}
	countMu.Unlock()
	var retainedInput space.StructuralEditorCompleteGroupInput
	completeHTTPNoError(t, json.Unmarshal(immutableInput, &retainedInput), "original-retained-input-reopen")
	require.Equal(t, immutableInput, torahHTTPEncode(t, retainedInput))
	var recovered space.StructuralEditorCompleteGroupReceipt
	raw = completeHTTPStructural(t, h, base, "complete/status", retainedInput, &recovered)
	packet.body(t, "statusAfterReopenResponse", "client-delivered", raw)
	require.Less(t, len(raw), 64<<10)
	require.True(t, completeHTTPRecordEqual(prepared.Record, recovered.Record))
	require.True(t, recovered.Record.NativeRecordObserved)
	require.False(t, recovered.Record.ProjectionQualified || recovered.Record.CurrentWriterLeaseGranted || recovered.Record.GlobalConflictAcceptanceFinal)
	countMu.Lock()
	noRecoveryMutation := counts["keyboard"] == beforeRecoveryCounts["keyboard"] && counts["prepare"] == beforeRecoveryCounts["prepare"] && counts["commit"] == 1
	countMu.Unlock()
	require.True(t, noRecoveryMutation, "status recovery dispatched another proposal or commit")
	afterRecovery, recoveryRaw := completeHTTPRead(t, h, base, objectID)
	packet.body(t, "readAfterRecovery", "client-delivered", recoveryRaw)
	require.Equal(t, completeHTTPSharedRead(t, heldRead), completeHTTPSharedRead(t, afterRecovery))
	packet.proof.Assertions["sameAccountAndDatabaseReopenedWithFreshPrivateBinding"] = true
	packet.proof.Assertions["oldBindingRefusedWithoutNativeEffect"] = true
	packet.proof.Assertions["statusRecoveredFirstReceiptBeforeAnyCommitReplay"] = true
	packet.proof.Assertions["fullWindowAndOpaqueSourceSurvivedOwnerReopen"] = true
	packet.proof.Phase = "separately-counted-exact-replay"
	var replayed space.StructuralEditorCompleteGroupReceipt
	raw = completeHTTPStructural(t, h, base, "complete/commit", retainedInput, &replayed)
	packet.body(t, "replayedResponse", "client-delivered", raw)
	require.True(t, completeHTTPRecordEqual(recovered.Record, replayed.Record) && replayed.Record.NativeRecordObserved)
	afterReplay, replayRaw := completeHTTPRead(t, h, base, objectID)
	packet.body(t, "readAfterReplay", "client-delivered", replayRaw)
	// Same reopened owner: retain even the original local counters exactly.
	require.Equal(t, torahHTTPEncode(t, afterRecovery), torahHTTPEncode(t, afterReplay))
	countMu.Lock()
	finalCommitCount := counts["commit"]
	countMu.Unlock()
	require.Equal(t, 2, finalCommitCount, "one lost-response commit, then one explicit replay AFTER recovery")
	packet.proof.OperationID, packet.proof.ChangeID = prepared.Record.Binding.OperationID, prepared.Record.ChangeID
	packet.proof.Assertions["exactReplayAddedNoNativeHeadOrDuplicate"] = true
	packet.proof.Assertions["actualCapabilityQualificationAndActivationStayedFalse"] = true
	packet.proof.Assertions["privateRunBindingsNeverExported"] = true
	require.Len(t, packet.proof.Bodies, 12)
	packet.proof.Phase = "completed-original-complete-http-owner-journey"
	// Original owner/server/request cleanup precedes the final packet callback.
	// The external actual runner result and root review remain the authority.
}
