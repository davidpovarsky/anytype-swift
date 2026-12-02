//go:build linux && mobile && pinkha_managed_live_acl_acceptance && pinkha_torah_quote_http_acceptance && pinkha_structural_complete_http_acceptance && pinkha_structural_complete_swift_bridge

package server

// A separately selected real Go/Swift HTTP bridge. The original managed owner
// creates the operation; Swift only retains its genuine request/proposal and
// calls status/read. Neither transport body nor native authority is fabricated.

import (
	"bytes"
	"context"
	"crypto/rand"
	"crypto/subtle"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"reflect"
	"strings"
	"sync"
	"sync/atomic"
	"syscall"
	"testing"
	"time"
	"unicode/utf16"

	sdkconfig "github.com/anyproto/any-sync-sdk/config"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/api"
	"github.com/anyproto/any/internal/config"
	"github.com/anyproto/any/internal/editor"
	"github.com/google/uuid"
	"github.com/stretchr/testify/require"
)

const completeSwiftProtocol = "pinkha-native-complete-status-drain-http-v1"

type completeSwiftBarrier struct {
	mu sync.Mutex
	// Private, original values remain in RAM/private handshake only.
	account, run, token, nonce string
	expected                   *space.StructuralEditorGroupReceipt
	body                       []byte
	failure                    string
	statusHeld, statusWritten  bool
	healthHeld, healthWritten  bool
	statusRequests             int
	mutationRequests           int
	readRequests               int
	statusRelease              chan struct{}
	healthRelease              chan struct{}
	statusReleaseOnce          sync.Once
	healthReleaseOnce          sync.Once
	statusArmed                atomic.Bool
	healthArmed                atomic.Bool
	handedOff                  atomic.Bool
}

func (b *completeSwiftBarrier) releaseStatus() {
	b.statusReleaseOnce.Do(func() { close(b.statusRelease) })
}

func (b *completeSwiftBarrier) releaseHealth() {
	b.healthReleaseOnce.Do(func() { close(b.healthRelease) })
}

func (b *completeSwiftBarrier) fail(value string) {
	b.mu.Lock()
	if b.failure == "" {
		b.failure = value
	}
	b.mu.Unlock()
}

func (b *completeSwiftBarrier) control(w http.ResponseWriter, r *http.Request) {
	if r.URL.RawQuery != "" ||
		subtle.ConstantTimeCompare([]byte(r.Header.Get(api.ControlTokenHeader)), []byte(b.token)) != 1 ||
		subtle.ConstantTimeCompare([]byte(r.Header.Get("X-Pinkha-Complete-Drain-Nonce")), []byte(b.nonce)) != 1 {
		http.Error(w, "owned control refused", http.StatusForbidden)
		return
	}
	base := "/__pinkha_complete_drain/" + b.nonce
	switch {
	case r.Method == http.MethodPost && r.URL.Path == base+"/release-status":
		b.releaseStatus()
		w.WriteHeader(http.StatusNoContent)
	case r.Method == http.MethodPost && r.URL.Path == base+"/release-postflight":
		b.releaseHealth()
		w.WriteHeader(http.StatusNoContent)
	case r.Method == http.MethodGet && r.URL.Path == base+"/status":
		b.mu.Lock()
		var delivered json.RawMessage
		if b.statusWritten {
			delivered = bytes.Clone(b.body)
		}
		sha := ""
		if len(b.body) != 0 {
			sha = managedLiveACLHash(b.body)
		}
		value := map[string]any{
			"protocol": completeSwiftProtocol, "nonce": b.nonce, "failure": b.failure,
			"statusHeld": b.statusHeld, "statusDelivered": b.statusWritten,
			"postflightHeld": b.healthHeld, "postflightDelivered": b.healthWritten,
			"statusRequests": b.statusRequests, "mutationRequests": b.mutationRequests,
			"readRequests": b.readRequests, "bodySHA256": sha, "bodyBytes": len(b.body),
			// No native response is exposed through control before actual Write.
			"deliveredResponse": delivered,
		}
		b.mu.Unlock()
		w.Header().Set("Content-Type", "application/json")
		if err := json.NewEncoder(w).Encode(value); err != nil {
			b.fail("control-response-write")
		}
	default:
		http.NotFound(w, r)
	}
}

type completeSwiftHeldWriter struct {
	http.ResponseWriter
	ctx     context.Context
	barrier *completeSwiftBarrier
	health  bool
	status  int
	wrote   bool
}

// Keep the original bound handler's response-controller cancellation behavior.
func (w *completeSwiftHeldWriter) Unwrap() http.ResponseWriter { return w.ResponseWriter }

func (w *completeSwiftHeldWriter) WriteHeader(status int) {
	w.status = status
	w.ResponseWriter.WriteHeader(status)
}

func (w *completeSwiftHeldWriter) Write(body []byte) (int, error) {
	if w.wrote {
		w.barrier.fail("unexpected-additional-native-write")
		return 0, errors.New("fixture: unexpected additional native write")
	}
	w.wrote = true
	b := w.barrier
	valid := len(body) > 0 && len(body) <= 64<<10 && w.status == http.StatusOK
	if w.health {
		var actual struct {
			Status, Account, StartedAt string
		}
		err := json.Unmarshal(body, &actual)
		valid = valid && err == nil && actual.Status == "ok" &&
			actual.Account == b.account && actual.StartedAt != ""
	} else {
		var actual struct {
			Contract string
			Result   *space.StructuralEditorCompleteGroupReceipt
			Error    *structuralHTTPError
		}
		err := json.Unmarshal(body, &actual)
		valid = valid && err == nil && actual.Error == nil && actual.Contract == structuralHTTPContract &&
			actual.Result != nil && actual.Result.Contract == space.StructuralEditorCompleteWindowContract &&
			actual.Result.Record != nil && completeHTTPRecordEqual(b.expected, actual.Result.Record) &&
			actual.Result.Record.NativeRecordObserved && !actual.Result.Record.ProjectionQualified &&
			!actual.Result.Record.CurrentWriterLeaseGranted && !actual.Result.Record.GlobalConflictAcceptanceFinal &&
			w.Header().Get(api.BindingContractHeader) == api.EngineBindingContract &&
			w.Header().Get(api.BoundAccountHeader) == b.account && w.Header().Get(api.BoundRunHeader) == b.run
	}
	if !valid {
		b.fail("original-response-validation")
		return w.ResponseWriter.Write(body)
	}
	b.mu.Lock()
	if w.health {
		b.healthHeld = true
	} else {
		b.body = bytes.Clone(body)
		b.statusHeld = true
	}
	b.mu.Unlock()
	release := b.statusRelease
	if w.health {
		release = b.healthRelease
	}
	timer := time.NewTimer(45 * time.Second)
	defer timer.Stop()
	select {
	case <-release:
	case <-timer.C:
		b.fail("owned-response-hold-expired")
		return 0, context.DeadlineExceeded
	case <-w.ctx.Done():
		b.fail("owned-request-cancelled-before-release")
		return 0, w.ctx.Err()
	}
	if !w.health {
		// No other Swift owner operation is issued during this boundary. The
		// next real health endpoint belongs to the original awaited lease
		// validation after its sender synchronously retained this response.
		b.healthArmed.Store(true)
	}
	n, err := w.ResponseWriter.Write(body) // Exact original bytes, no re-encoding.
	b.mu.Lock()
	if err == nil && n == len(body) {
		if w.health {
			b.healthWritten, b.healthHeld = true, false
		} else {
			b.statusWritten, b.statusHeld = true, false
		}
	} else if b.failure == "" {
		b.failure = "original-response-write"
	}
	b.mu.Unlock()
	return n, err
}

func completeSwiftHex(value string, count int) bool {
	if len(value) != count {
		return false
	}
	for _, c := range value {
		if !(c >= '0' && c <= '9' || c >= 'a' && c <= 'f') {
			return false
		}
	}
	return true
}

func completeSwiftPrivateParent(t *testing.T, path string) {
	t.Helper()
	require.True(t, filepath.IsAbs(path), "absolute private path required")
	parent := filepath.Dir(path)
	actual, err := filepath.EvalSymlinks(parent)
	completeHTTPNoError(t, err, "bridge-private-parent")
	require.True(t, actual == filepath.Clean(parent), "private parent must be canonical")
	info, err := os.Lstat(parent)
	completeHTTPNoError(t, err, "bridge-private-parent-stat")
	owner, ok := info.Sys().(*syscall.Stat_t)
	require.True(t, ok && owner.Uid == uint32(os.Geteuid()) &&
		info.IsDir() && info.Mode().Perm()&0077 == 0, "owned private bridge parent required")
	_, err = os.Lstat(path)
	require.True(t, os.IsNotExist(err), "stale bridge output refused")
}

func completeSwiftWriteOnce(t *testing.T, path string, raw []byte) {
	t.Helper()
	require.True(t, len(raw) > 0 && len(raw) <= 1<<20)
	temporary, err := os.CreateTemp(filepath.Dir(path), ".complete-swift-")
	completeHTTPNoError(t, err, "bridge-private-file-create")
	defer os.Remove(temporary.Name())
	n, writeErr := temporary.Write(raw)
	syncErr := temporary.Sync()
	closeErr := temporary.Close()
	completeHTTPNoError(t, writeErr, "bridge-private-file-write")
	require.Equal(t, len(raw), n)
	completeHTTPNoError(t, syncErr, "bridge-private-file-sync")
	completeHTTPNoError(t, closeErr, "bridge-private-file-close")
	completeHTTPNoError(t, os.Link(temporary.Name(), path), "bridge-exclusive-publication")
}

type completeSwiftResult struct {
	Protocol, Nonce, HandshakeSHA256, NativeSourceCommit, GateInputSHA256  string
	Completed, ProductionActivation                                        bool
	Phase, ErrorType, JournalPath, OperationID, ChangeID, StatusBodySHA256 string
	RetainedRequest                                                        editor.StructuralKeyboardCompleteRequest
	RetainedProposal                                                       editor.StructuralKeyboardCompleteProposal
	Acknowledgement                                                        json.RawMessage
	Current                                                                space.TorahQuoteAssociationRead
	WaitingBeforeRelease, AcknowledgementBeforePostflightRelease           bool
	PublicRetirementObserved, RetiredDeliveryRefused, OwnDrainCompleted    bool
	ColdJournalRetainedFirstACK, OriginalOwnerActiveAfterReopen            bool
	StatusOnlyReconciliation                                               bool
}

func completeSwiftWaitResult(t *testing.T, ctx context.Context, path string) completeSwiftResult {
	t.Helper()
	tick := time.NewTicker(100 * time.Millisecond)
	defer tick.Stop()
	for {
		select {
		case <-ctx.Done():
			t.Fatal("owned Swift bridge did not produce a complete result before its deadline")
		case <-tick.C:
			info, err := os.Lstat(path)
			if os.IsNotExist(err) {
				continue
			}
			completeHTTPNoError(t, err, "bridge-result-stat")
			owner, ok := info.Sys().(*syscall.Stat_t)
			require.True(t, ok && owner.Uid == uint32(os.Geteuid()) && info.Mode().IsRegular() &&
				info.Mode().Perm()&0077 == 0 && info.Size() > 0 && info.Size() <= 1<<20,
				"bounded owned result required")
			raw, err := os.ReadFile(path)
			completeHTTPNoError(t, err, "bridge-result-read")
			var result completeSwiftResult
			decoder := json.NewDecoder(bytes.NewReader(raw))
			decoder.DisallowUnknownFields()
			completeHTTPNoError(t, decoder.Decode(&result), "bridge-result-decode")
			var extra any
			require.ErrorIs(t, decoder.Decode(&extra), io.EOF)
			return result
		}
	}
}

func TestStructuralCompleteStatusRealSwiftHTTPBridge(t *testing.T) {
	deployment, conf, nodeYAML, deploymentHash := managedLiveACLPreflight(t)
	handshakePath := os.Getenv("PINKHA_STRUCTURAL_COMPLETE_SWIFT_HANDSHAKE")
	resultPath := os.Getenv("PINKHA_STRUCTURAL_COMPLETE_SWIFT_RESULT")
	evidenceRoot := os.Getenv("PINKHA_STRUCTURAL_COMPLETE_SWIFT_EVIDENCE_DIR")
	nativeSource := os.Getenv("PINKHA_STRUCTURAL_COMPLETE_SWIFT_NATIVE_SOURCE")
	gateInput := os.Getenv("PINKHA_STRUCTURAL_COMPLETE_SWIFT_GATE_INPUT_SHA256")
	require.True(t, completeSwiftHex(nativeSource, 40) && completeSwiftHex(gateInput, 64))
	require.NotEqual(t, handshakePath, resultPath)
	completeSwiftPrivateParent(t, handshakePath)
	completeSwiftPrivateParent(t, resultPath)
	completeSwiftPrivateParent(t, filepath.Join(evidenceRoot, "fresh-parent-witness"))
	runDir, err := os.MkdirTemp(evidenceRoot, "native-complete-swift-")
	completeHTTPNoError(t, err, "bridge-private-native-directory")
	stateDir := filepath.Join(runDir, "native")
	completeHTTPNoError(t, os.Mkdir(stateDir, 0700), "bridge-private-native-state")
	proof := map[string]any{
		"contract": completeSwiftProtocol, "selection": t.Name(), "state": "running",
		"nativeSourceCommit": nativeSource, "gateInputSHA256": gateInput,
		"deploymentSHA256": deploymentHash, "clientConfigSHA256": managedLiveACLHash(nodeYAML),
		"deployedOriginalNativeBase": deployment.NativeSourceCommit,
		"startedAt":                  time.Now().UTC(), "productionActivation": false,
		"privateNativeStateRetained": true, "embeddedArtifactAccepted": false, "UIKitAccepted": false,
	}
	t.Cleanup(func() {
		proof["state"] = "failed"
		if !t.Failed() {
			proof["state"] = "passed"
		}
		proof["endedAt"] = time.Now().UTC()
		raw, encodeErr := json.MarshalIndent(proof, "", "  ")
		if encodeErr != nil {
			t.Error("public bridge proof encoding failed")
			return
		}
		completeSwiftWriteOnce(t, filepath.Join(runDir, "RESULT.json"), append(raw, '\n'))
		t.Logf("owned complete HTTP bridge state retained: %s", runDir)
	})
	ctx, cancel := context.WithTimeout(context.Background(), 6*time.Minute)
	t.Cleanup(cancel)
	off := false
	d := newUnauthorizedDeps(t)
	d.root, d.cfg.DataDir = filepath.Join(stateDir, "writer"), filepath.Join(stateDir, "writer")
	d.cfg.Mode, d.cfg.Storage.Topology = config.ModeManaged, "shared"
	d.cfg.Network.NodeconfPath, d.cfg.Network.Nodeconf = "", string(nodeYAML)
	d.cfg.Network.ManagedReadPolicy = string(sdkconfig.ManagedReadPolicyV1)
	d.cfg.P2P.Enabled, d.cfg.P2P.LocalDiscovery, d.cfg.P2P.Global.Enabled = &off, &off, &off
	d.controlToken, err = mintControlToken()
	completeHTTPNoError(t, err, "bridge-original-control-token")
	nonceBytes := make([]byte, 16)
	_, err = rand.Read(nonceBytes)
	completeHTTPNoError(t, err, "bridge-owned-nonce")
	barrier := &completeSwiftBarrier{token: d.controlToken, nonce: hex.EncodeToString(nonceBytes),
		statusRelease: make(chan struct{}), healthRelease: make(chan struct{})}
	router := buildEcho(d)
	base := "" // Frozen before handedOff.Store; no writer after publication.
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if strings.HasPrefix(r.URL.Path, "/__pinkha_complete_drain/") {
			barrier.control(w, r)
			return
		}
		if barrier.handedOff.Load() {
			// Count every non-control POST after handoff, including a wrongly
			// scoped route; only the exact status and current-read paths qualify.
			if r.Method == http.MethodPost {
				barrier.mu.Lock()
				switch r.URL.Path {
				case base + "/complete/status":
					barrier.statusRequests++
				case base + "/torah-quote/read":
					barrier.readRequests++
				default:
					barrier.mutationRequests++
				}
				barrier.mu.Unlock()
			}
			if r.Method == http.MethodPost && r.URL.Path == base+"/complete/status" &&
				barrier.statusArmed.CompareAndSwap(true, false) {
				router.ServeHTTP(&completeSwiftHeldWriter{ResponseWriter: w, ctx: r.Context(), barrier: barrier}, r)
				return
			}
			if r.Method == http.MethodGet && r.URL.Path == "/v1/health" &&
				barrier.healthArmed.CompareAndSwap(true, false) {
				router.ServeHTTP(&completeSwiftHeldWriter{ResponseWriter: w, ctx: r.Context(), barrier: barrier, health: true}, r)
				return
			}
		}
		router.ServeHTTP(w, r)
	}))
	t.Cleanup(server.Close)
	t.Cleanup(func() { barrier.releaseStatus(); barrier.releaseHealth() })
	client := server.Client()
	client.Timeout = 45 * time.Second
	h := &torahHTTPHarness{t: t, ctx: ctx, client: client, baseURL: server.URL, token: d.controlToken}
	var auth api.AuthResponse
	completeHTTPCall(t, h, http.MethodPost, "/v1/auth", api.AuthRequest{}, http.StatusOK, &auth)
	require.True(t, auth.Mnemonic != "", "original synthetic account recovery input absent")
	t.Cleanup(func() { auth.Mnemonic = "" })
	completeHTTPCall(t, h, http.MethodGet, "/v1/auth/engine-binding", nil, http.StatusOK, &h.binding)
	require.True(t, h.binding.AccountId == auth.AccountId && h.binding.NetworkId == conf.NetworkId,
		"original account/network binding mismatch")
	managedLiveACLCheckConfiguration(t, ctx, d.sdk, conf)
	peer := d.sdk.P2PStatus()
	require.False(t, peer.Enabled || peer.LocalDiscovery || peer.ListenerStarted || peer.Global.Enabled)
	for _, tree := range managedLiveACLTreeIDs(conf) {
		managedLiveACLPeer(t, ctx, d.sdk, tree, true)
	}
	var sp api.SpaceInfo
	completeHTTPCall(t, h, http.MethodPost, "/v1/spaces", map[string]any{"name": "synthetic Swift status drain"}, http.StatusCreated, &sp)
	sourceInput := space.ManagedSourceInput{Source: space.ManagedSourceKey{
		ProviderID: "synthetic.original.complete-swift", WorkspaceID: "owned/é/e\u0301",
		SourceNamespace: "status-drain", SourceID: uuid.NewString()},
		OperationID: "complete-swift-source/" + uuid.NewString(), Title: "מקור וציטוט",
		Paragraph: "מקור 🌱 e\u0301", PayloadHash: managedLiveACLHash([]byte("owned complete status drain")),
		SourceHash: managedLiveACLHash([]byte("מקור 🌱 e\u0301"))}
	var source space.ManagedSourceResult
	completeHTTPCall(t, h, http.MethodPost, "/v1/pinkha/bound/spaces/"+sp.Id+"/managed-sources/commit",
		unifiedManagedSourceRequest{Input: sourceInput, IfStartedAt: d.startedAt.Format(time.RFC3339Nano),
			ServerReadableConsent: true}, http.StatusOK, &source)
	require.True(t, source.Acknowledgement == "signedLocalCommit" && source.Identity.Scope.Key == sourceInput.Source)
	objectID := source.Reference.ObjectID
	base = "/v1/pinkha/bound/spaces/" + sp.Id + "/objects/" + objectID + "/structural"
	var caps map[string]any
	completeHTTPCall(t, h, http.MethodGet, base+"/capabilities", nil, http.StatusOK, &caps)
	require.Equal(t, space.StructuralEditorCompleteWindowContract, caps["completeWindowContract"])
	require.Equal(t, true, caps["completeWindowServiceAvailable"])
	for _, key := range []string{"runtimeQualified", "keyboardActivated", "torahQuoteRuntimeQualified",
		"torahQuoteActivated", "completeWindowRuntimeQualified", "completeWindowActivated"} {
		require.Equal(t, false, caps[key], key)
	}
	var activation space.StructuralActivationSource
	completeHTTPStructural(t, h, base, "activation/capture", space.StructuralActivationCapture{
		Contract: space.StructuralActivationRecordServiceContract, ObjectID: objectID,
		OperationID: managedLiveACLHash([]byte("complete-swift-seed/" + objectID))}, &activation)
	seedInput := space.StructuralActivationInput{Contract: space.StructuralActivationRecordServiceContract,
		Binding: activation.Binding, ExpectedSeedSHA256: activation.SeedSHA256}
	var seedPrepared, seed space.StructuralActivationReceipt
	completeHTTPStructural(t, h, base, "activation/prepare", seedInput, &seedPrepared)
	completeHTTPStructural(t, h, base, "activation/commit", seedInput, &seed)
	require.True(t, seed.NativeRecordObserved && seed.ChangeID == seedPrepared.ChangeID)
	epochBinding := activation.Binding
	epochBinding.OperationID = managedLiveACLHash([]byte("complete-swift-epoch/" + objectID))
	epochInput := space.StructuralEditorEpochInput{Contract: space.StructuralEditorServiceContract,
		Binding: epochBinding, SeedActivationCID: seed.ChangeID, ExpectedSeedSHA256: seed.SeedSHA256}
	var epochPrepared, epoch space.StructuralEditorEpochReceipt
	completeHTTPStructural(t, h, base, "epoch/prepare", epochInput, &epochPrepared)
	completeHTTPStructural(t, h, base, "epoch/commit", epochInput, &epoch)
	require.True(t, epoch.NativeRecordObserved && epoch.ChangeID == epochPrepared.ChangeID)
	initial, _ := completeHTTPRead(t, h, base, objectID)
	require.Len(t, initial.Editor.Blocks, 1)
	selected := initial.Editor.Blocks[0]
	quote := []byte("ציטוט 🧭 e\u0301")
	capture := space.TorahQuoteInsertionCapture{Contract: space.TorahQuoteInsertionContract,
		ObjectID: objectID, EpochCID: initial.Editor.EpochCID,
		OperationID:               managedLiveACLHash([]byte("complete-swift-quote/" + objectID)),
		ExpectedSeedActivationCID: initial.Editor.SeedActivationCID, ExpectedSeedSHA256: initial.Editor.SeedSHA256,
		ExpectedProjectionSHA256: initial.Editor.ProjectionSHA256,
		ExpectedNativeParents:    append([]string(nil), initial.Editor.NativeFrontier...),
		Selection: space.TorahQuoteSelection{BlockID: selected.ID, StateWriter: selected.StateWriter,
			ContentSHA256: selected.ContentSHA256, StartUTF16: len(utf16.Encode([]rune(selected.DisplayText)))},
		Placement: space.TorahQuoteAfterLastVisible, QuoteDirection: space.TorahQuoteDirectionNatural,
		QuoteUTF8: bytes.Clone(quote), QuoteInlineUTF8: bytes.Clone(quote),
		Source: space.TorahQuoteSourceCapture{Contract: space.TorahQuoteSourceCaptureContract,
			ProviderID: "synthetic.original/é/e\u0301", Encoding: space.TorahQuoteOtzariaActionRef,
			OriginalCarrier:       []byte("{\"futureVersion\":97,\"unknown\":\"e\\u0301\"}"),
			OriginalAnchorCapture: []byte{0xff, 0, 7, 0x80}}}
	var quoteCapture space.TorahQuoteInsertionPreparationSource
	completeHTTPStructural(t, h, base, "torah-quote/capture", capture, &quoteCapture)
	quoteInput := space.TorahQuoteInsertionInput{Contract: quoteCapture.Contract,
		Binding: quoteCapture.Binding, Compound: quoteCapture.Compound}
	var quotePrepared, quoteStored space.TorahQuoteInsertionObservation
	completeHTTPStructural(t, h, base, "torah-quote/prepare", quoteInput, &quotePrepared)
	completeHTTPStructural(t, h, base, "torah-quote/commit", quoteInput, &quoteStored)
	require.True(t, quoteStored.Receipt != nil && quoteStored.Receipt.Record != nil &&
		quoteStored.Receipt.Record.NativeRecordObserved)
	before, _ := completeHTTPRead(t, h, base, objectID)
	require.Len(t, before.Effects, 1)
	var quoteBlock *space.StructuralEditorBlock
	for i := range before.Editor.Blocks {
		if before.Editor.Blocks[i].ID == quoteStored.Receipt.FinalBlockID {
			quoteBlock = &before.Editor.Blocks[i]
		}
	}
	require.NotNil(t, quoteBlock)
	request := editor.StructuralKeyboardCompleteRequest{Contract: space.StructuralEditorCompleteWindowContract,
		Request: editor.StructuralKeyboardRequest{Contract: editor.StructuralKeyboardContract,
			ObjectID: objectID, EpochCID: before.Editor.EpochCID,
			OperationID: managedLiveACLHash([]byte("complete-swift-edit/" + objectID)), Action: "edit",
			ExpectedProjectionSHA256: before.Editor.ProjectionSHA256,
			ExpectedNativeParents:    append([]string(nil), before.Editor.NativeFrontier...),
			BlockID:                  quoteBlock.ID, StateWriter: quoteBlock.StateWriter, ContentSHA256: quoteBlock.ContentSHA256,
			RawText: quoteBlock.RawText, DraftText: "גוף ערוך 🧭 e\u0301", SelectionUTF16: 0, SelectionLengthUTF16: 0}}
	var proposal editor.StructuralKeyboardCompleteProposal
	completeHTTPStructural(t, h, base, "complete/keyboard", request, &proposal)
	require.True(t, reflect.DeepEqual(request, proposal.Request) &&
		proposal.CurrentStoreWriterCheckedAtCapture && !proposal.CurrentWriterLeaseGranted)
	var prepared, stored space.StructuralEditorCompleteGroupReceipt
	completeHTTPStructural(t, h, base, "complete/prepare", proposal.Input, &prepared)
	completeHTTPStructural(t, h, base, "complete/commit", proposal.Input, &stored)
	require.True(t, completeHTTPRecordEqual(prepared.Record, stored.Record) &&
		stored.Record.NativeRecordObserved && !stored.Record.ProjectionQualified)
	expected, _ := completeHTTPRead(t, h, base, objectID)
	require.True(t, reflect.DeepEqual(before.Effects, expected.Effects), "historical quote effect changed during body edit")
	barrier.account, barrier.run, barrier.expected = h.binding.AccountId, h.binding.RunId, stored.Record
	handshake := map[string]any{
		"protocol": completeSwiftProtocol, "nonce": barrier.nonce, "baseURL": server.URL,
		"controlPath": "/__pinkha_complete_drain/" + barrier.nonce, "controlToken": d.controlToken,
		"accountID": h.binding.AccountId, "networkID": h.binding.NetworkId, "spaceID": sp.Id,
		"objectID": objectID, "epochCID": before.Editor.EpochCID, "operationID": request.Request.OperationID,
		"nativeSourceCommit": nativeSource, "gateInputSHA256": gateInput,
		"request": request, "proposal": proposal,
	}
	rawHandshake := torahHTTPEncode(t, handshake)
	barrier.statusArmed.Store(true)
	barrier.handedOff.Store(true)
	completeSwiftWriteOnce(t, handshakePath, rawHandshake)
	proof["handshakeSHA256"] = managedLiveACLHash(rawHandshake)
	t.Log("original managed complete-status bridge ready; private handshake contains no receipt")
	swift := completeSwiftWaitResult(t, ctx, resultPath)
	require.True(t, swift.Protocol == completeSwiftProtocol && swift.Nonce == barrier.nonce &&
		swift.HandshakeSHA256 == managedLiveACLHash(rawHandshake) && swift.NativeSourceCommit == nativeSource &&
		swift.GateInputSHA256 == gateInput, "Swift result does not bind this actual native bridge")
	require.True(t, swift.Completed && !swift.ProductionActivation, "Swift did not complete the selected gate")
	require.True(t, swift.WaitingBeforeRelease && swift.AcknowledgementBeforePostflightRelease &&
		swift.PublicRetirementObserved && swift.RetiredDeliveryRefused && swift.OwnDrainCompleted &&
		swift.ColdJournalRetainedFirstACK && swift.OriginalOwnerActiveAfterReopen && swift.StatusOnlyReconciliation,
		"Swift omitted a required actual boundary")
	require.True(t, swift.OperationID == request.Request.OperationID &&
		swift.ChangeID == stored.Record.ChangeID && reflect.DeepEqual(swift.RetainedRequest, request) &&
		reflect.DeepEqual(swift.RetainedProposal, proposal), "Swift changed the original native operation or proposal")
	barrier.mu.Lock()
	firstBody := bytes.Clone(barrier.body)
	statusCount, mutationCount := barrier.statusRequests, barrier.mutationRequests
	statusWritten, healthWritten, failure := barrier.statusWritten, barrier.healthWritten, barrier.failure
	barrier.mu.Unlock()
	require.True(t, failure == "" && statusWritten && healthWritten && statusCount == 2 && mutationCount == 0,
		"actual response barriers or status-only route counts differ")
	require.Equal(t, managedLiveACLHash(firstBody), swift.StatusBodySHA256)
	var nativeACK, swiftACK any
	completeHTTPNoError(t, json.Unmarshal(firstBody, &nativeACK), "bridge-original-delivered-ACK")
	completeHTTPNoError(t, json.Unmarshal(swift.Acknowledgement, &swiftACK), "bridge-retained-Swift-ACK")
	require.True(t, reflect.DeepEqual(nativeACK, swiftACK), "Swift journal did not retain the whole actual native envelope")
	current, _ := completeHTTPRead(t, h, base, objectID)
	require.True(t, bytes.Equal(completeHTTPSharedRead(t, expected), completeHTTPSharedRead(t, current)) &&
		bytes.Equal(completeHTTPSharedRead(t, current), completeHTTPSharedRead(t, swift.Current)),
		"original current native read or immutable quote effect changed during status-only recovery")
	proof["operationID"], proof["changeID"] = swift.OperationID, swift.ChangeID
	proof["statusBodySHA256"], proof["statusRequests"], proof["mutationRequests"] = swift.StatusBodySHA256, statusCount, mutationCount
	proof["actualSwiftStatusDrainCompleted"] = true
	proof["sameProtectedJournalColdReopen"] = true
	proof["actualACKRetainedBeforeAwaitedPostflight"] = true
	proof["originalApplicationOwnerPreservedUntilTestCleanup"] = true
	proof["historicalEffectAndCurrentReadPreserved"] = true
}
