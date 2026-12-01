//go:build pinkha_structural_http_bridge

package server

import (
	"bytes"
	"context"
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"net/http/httptest"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/api"
	"github.com/anyproto/any/internal/editor"
	"github.com/stretchr/testify/require"
)

const structuralDrainBridgeProtocol = "pinkha-native-structural-drain-http-v1"
const structuralDrainNonceHeader = "X-Pinkha-Structural-Drain-Nonce"

// Only response delivery is held after the original signed group commit.
// This selected fixture adds no production route, journal or capability.
func TestStructuralDrainRealSwiftHTTPBridge(t *testing.T) {
	require.False(t, pinkhaMobileBuild, "original unqualified loopback has no managed authorization")
	handshakePath, resultPath := os.Getenv("PINKHA_STRUCTURAL_DRAIN_HANDSHAKE"), os.Getenv("PINKHA_STRUCTURAL_DRAIN_RESULT")
	require.True(t, filepath.IsAbs(handshakePath) && filepath.IsAbs(resultPath) && handshakePath != resultPath)
	ackPath := handshakePath + ".native-ack.json"
	for _, path := range []string{handshakePath, resultPath, ackPath} {
		_, err := os.Lstat(path)
		require.True(t, os.IsNotExist(err), "stale fixture evidence is never replaced")
	}
	d, router, sp, spaceID, objectID, blockID := structuralHTTPNativeFixture(t)
	base := "/v1/pinkha/bound/spaces/" + spaceID + "/objects/" + objectID + "/structural"
	nonceBytes := make([]byte, 16)
	_, err := rand.Read(nonceBytes)
	require.NoError(t, err)
	nonce := hex.EncodeToString(nonceBytes)
	controlPath := "/__pinkha_structural_drain/" + nonce
	release, stop := make(chan struct{}), make(chan struct{})
	var releaseOnce sync.Once
	var commits atomic.Int32
	var mu sync.Mutex
	var held struct {
		input, response   []byte
		status            int
		phase, failure    string
		released, written bool
	}
	held.phase = "awaiting-commit"
	status := func() map[string]any {
		mu.Lock()
		defer mu.Unlock()
		return map[string]any{"protocol": structuralDrainBridgeProtocol, "nonce": nonce,
			"phase": held.phase, "released": held.released, "responseWritten": held.written,
			"failure": held.failure, "status": held.status, "commitRequests": commits.Load(),
			"input": json.RawMessage(held.input), "response": json.RawMessage(held.response),
			"responseSHA256": inlineHTTPHash(held.response)}
	}
	forward := func(w http.ResponseWriter, rec *httptest.ResponseRecorder) {
		for key, values := range rec.Header() {
			for _, value := range values {
				w.Header().Add(key, value)
			}
		}
		w.WriteHeader(rec.Code)
		_, _ = w.Write(rec.Body.Bytes())
	}
	server := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if strings.HasPrefix(r.URL.Path, "/__pinkha_structural_drain/") {
			if r.Header.Get(structuralDrainNonceHeader) != nonce || r.URL.RawQuery != "" || r.URL.ForceQuery || r.ContentLength != 0 {
				http.NotFound(w, r)
				return
			}
			switch {
			case r.Method == http.MethodGet && r.URL.Path == controlPath+"/status":
				w.Header().Set("Content-Type", "application/json")
				_ = json.NewEncoder(w).Encode(status())
			case r.Method == http.MethodPost && r.URL.Path == controlPath+"/release":
				mu.Lock()
				ready := held.phase == "waiting" || held.released
				if ready && !held.released {
					held.released, held.phase = true, "released"
				}
				mu.Unlock()
				if !ready {
					http.Error(w, "no accepted native response is waiting", http.StatusConflict)
					return
				}
				releaseOnce.Do(func() { close(release) })
				w.WriteHeader(http.StatusNoContent)
			default:
				http.NotFound(w, r)
			}
			return
		}
		if r.Method != http.MethodPost || r.URL.Path != base+"/group/commit" || commits.Add(1) != 1 {
			router.ServeHTTP(w, r)
			return
		}
		// Copy, then replay the identical body to the ORIGINAL strict handler.
		input, readErr := io.ReadAll(io.LimitReader(r.Body, (1<<20)+1))
		_ = r.Body.Close()
		if readErr != nil || len(input) > 1<<20 {
			http.Error(w, "fixture request retention failed", http.StatusBadRequest)
			return
		}
		r.Body = io.NopCloser(bytes.NewReader(input))
		rec := httptest.NewRecorder()
		router.ServeHTTP(rec, r)
		var envelope struct {
			Contract string
			Result   space.StructuralEditorGroupReceipt
			Error    *structuralHTTPError
		}
		decodeErr := json.Unmarshal(rec.Body.Bytes(), &envelope)
		accepted := rec.Code == http.StatusOK && decodeErr == nil && envelope.Contract == structuralHTTPContract &&
			envelope.Error == nil && envelope.Result.NativeRecordObserved && !envelope.Result.ProjectionQualified &&
			!envelope.Result.CurrentWriterLeaseGranted && !envelope.Result.GlobalConflictAcceptanceFinal &&
			envelope.Result.ChangeID != "" && envelope.Result.RawSHA256 != "" &&
			rec.Header().Get(api.BoundAccountHeader) == d.eng.account && rec.Header().Get(api.BoundRunHeader) == d.eng.runID
		if !accepted {
			mu.Lock()
			held.phase, held.failure = "native-refused", "original commit did not produce a stored receipt"
			mu.Unlock()
			forward(w, rec)
			return
		}
		// Preserve this real synthetic ACK even if Swift subsequently fails.
		evidence := map[string]any{"protocol": structuralDrainBridgeProtocol, "nonce": nonce,
			"status": rec.Code, "headers": rec.Header(), "input": json.RawMessage(input),
			"response": json.RawMessage(rec.Body.Bytes()), "responseSHA256": inlineHTTPHash(rec.Body.Bytes())}
		if err := structuralDrainPublish(ackPath, evidence); err != nil {
			mu.Lock()
			held.phase, held.failure = "evidence-refused", "original response evidence could not be retained"
			mu.Unlock()
			forward(w, rec)
			return
		}
		mu.Lock()
		held.input, held.response = append([]byte(nil), input...), append([]byte(nil), rec.Body.Bytes()...)
		held.status, held.phase = rec.Code, "waiting"
		mu.Unlock()
		deadline := time.NewTimer(45 * time.Second)
		defer deadline.Stop()
		select {
		case <-release:
			forward(w, rec)
			if flush, ok := w.(http.Flusher); ok {
				flush.Flush()
			}
			mu.Lock()
			held.written, held.phase = true, "response-written"
			mu.Unlock()
		case <-r.Context().Done():
			mu.Lock()
			held.phase, held.failure = "client-cancelled", "accepted response was not released to its original client"
			mu.Unlock()
		case <-deadline.C:
			mu.Lock()
			held.phase, held.failure = "release-timeout", "owned response deadline elapsed"
			mu.Unlock()
		case <-stop:
		}
	}))
	defer server.Close()
	defer close(stop)
	handshake := map[string]any{"protocol": structuralDrainBridgeProtocol, "nonce": nonce,
		"baseURL": server.URL, "controlPath": controlPath, "accountID": d.eng.account, "networkID": d.eng.networkID,
		"spaceID": spaceID, "objectID": objectID, "blockID": blockID, "runtimeQualified": false, "keyboardActivated": false}
	handshakeBytes, err := json.Marshal(handshake)
	require.NoError(t, err)
	require.LessOrEqual(t, len(handshakeBytes), 8192)
	require.NoError(t, structuralDrainPublish(handshakePath, json.RawMessage(handshakeBytes)))
	t.Log("original structural drain bridge is ready; production flags remain false")

	var client struct {
		Protocol, Nonce, HandshakeSHA256, Phase, JournalPath string
		Completed, ProductionActivation                      bool
		OperationID                                          string
		Acknowledgement, GroupInput, RetainedRequest         json.RawMessage
		ResponseSHA256                                       string
		Projection                                           *space.StructuralEditorRead
		WaitingObservedBeforeRelease, RetiredStoreRefused    bool
		RetiredOperationDidNotDeliver, OriginalOwnerActive   bool
		JournalReopenedWithAcknowledgement                   bool
	}
	deadline := time.NewTimer(5 * time.Minute)
	defer deadline.Stop()
	tick := time.NewTicker(100 * time.Millisecond)
	defer tick.Stop()
wait:
	for {
		select {
		case <-deadline.C:
			t.Fatal("Swift drain fixture timed out; original ACK evidence retained at ", ackPath)
		case <-tick.C:
			info, err := os.Lstat(resultPath)
			if os.IsNotExist(err) {
				continue
			}
			require.NoError(t, err)
			require.True(t, info.Mode().IsRegular() && info.Size() > 0 && info.Size() <= 65536)
			result, err := os.ReadFile(resultPath)
			require.NoError(t, err)
			dec := json.NewDecoder(bytes.NewReader(result))
			dec.DisallowUnknownFields()
			require.NoError(t, dec.Decode(&client))
			require.ErrorIs(t, dec.Decode(new(any)), io.EOF)
			break wait
		}
	}
	require.Equal(t, structuralDrainBridgeProtocol, client.Protocol)
	require.Equal(t, nonce, client.Nonce)
	require.Equal(t, inlineHTTPHash(handshakeBytes), client.HandshakeSHA256)
	require.True(t, client.Completed, "Swift phase=%s journal=%s", client.Phase, client.JournalPath)
	require.False(t, client.ProductionActivation)
	require.True(t, client.WaitingObservedBeforeRelease)
	require.True(t, client.RetiredStoreRefused)
	require.True(t, client.RetiredOperationDidNotDeliver)
	require.True(t, client.OriginalOwnerActive)
	require.True(t, client.JournalReopenedWithAcknowledgement)
	require.EqualValues(t, 1, commits.Load(), "journal recovery must not send a second commit")
	mu.Lock()
	input, response := append([]byte(nil), held.input...), append([]byte(nil), held.response...)
	released, written, failure := held.released, held.written, held.failure
	mu.Unlock()
	require.True(t, released)
	require.True(t, written)
	require.Empty(t, failure)
	require.JSONEq(t, string(input), string(client.GroupInput), "original group input/CAS must survive")
	require.JSONEq(t, string(response), string(client.Acknowledgement), "complete bound ACK must survive")
	require.Equal(t, inlineHTTPHash(response), client.ResponseSHA256)
	var group space.StructuralEditorGroupInput
	require.NoError(t, json.Unmarshal(input, &group))
	require.Equal(t, group.Binding.OperationID, client.OperationID)
	var keyboard editor.StructuralKeyboardRequest
	require.NoError(t, json.Unmarshal(client.RetainedRequest, &keyboard))
	require.Equal(t, editor.StructuralKeyboardContract, keyboard.Contract)
	require.Equal(t, client.OperationID, keyboard.OperationID)
	require.Equal(t, objectID, keyboard.ObjectID)
	require.Equal(t, blockID, keyboard.BlockID)
	require.Equal(t, group.EpochCID, keyboard.EpochCID)
	require.Equal(t, "return", keyboard.Action)
	require.Equal(t, "אב 🌱 tail", keyboard.RawText)
	require.Equal(t, keyboard.RawText, keyboard.DraftText)
	require.Equal(t, 5, keyboard.SelectionUTF16)
	require.Zero(t, keyboard.SelectionLengthUTF16)
	var receipt struct {
		Result space.StructuralEditorGroupReceipt
	}
	require.NoError(t, json.Unmarshal(response, &receipt))
	ctx, cancel := context.WithTimeout(context.Background(), 20*time.Second)
	defer cancel()
	native, ok := sp.Objects().(space.StructuralEditorDiscoveryService)
	require.True(t, ok)
	current, err := native.DiscoverStructuralEditor(ctx, space.StructuralEditorDiscoveryRequest{Contract: space.StructuralEditorDiscoveryContract, ObjectID: objectID})
	require.NoError(t, err)
	require.NotNil(t, current.Read)
	require.NotNil(t, client.Projection)
	require.Equal(t, *current.Read, *client.Projection)
	require.Len(t, current.Read.Blocks, 2)
	require.Equal(t, blockID, current.Read.Blocks[0].ID)
	require.Equal(t, "אב 🌱", current.Read.Blocks[0].RawText)
	require.Equal(t, " tail", current.Read.Blocks[1].RawText)
	seen := 0
	for _, outcome := range current.Read.Outcomes {
		if outcome.ChangeID == receipt.Result.ChangeID {
			seen++
			require.Equal(t, "applied-provisionally", string(outcome.Status))
		}
	}
	require.Equal(t, 1, seen)
	require.True(t, current.Read.CurrentSignedFrontierVerified)
	require.True(t, current.Read.WholeGroupSemanticsVerified)
	require.True(t, current.Read.Provisional)
	require.False(t, current.Read.CurrentWriterLeaseGranted)
	t.Log("qualified Store drain/late ACK retention; not managed-wrapper or UI activation")
}

// Complete private fixture artifact, published once; never product storage.
func structuralDrainPublish(path string, value any) error {
	raw, err := json.Marshal(value)
	if err != nil {
		return err
	}
	if len(raw) == 0 || len(raw) > 65536 {
		return fmt.Errorf("structural drain fixture artifact exceeds its bound")
	}
	file, err := os.CreateTemp(filepath.Dir(path), ".structural-drain-")
	if err != nil {
		return err
	}
	defer os.Remove(file.Name())
	if _, err = file.Write(raw); err != nil {
		_ = file.Close()
		return err
	}
	if err = file.Sync(); err != nil {
		_ = file.Close()
		return err
	}
	if err = file.Close(); err != nil {
		return err
	}
	return os.Link(file.Name(), path)
}
