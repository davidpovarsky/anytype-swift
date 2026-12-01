package server

// The public Swift Host discovers source support on /v1/pinkha/capabilities
// before invoking any bound source route. Bound-only advertisement is insufficient.
import (
	"bytes"
	"encoding/json"
	"io"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"github.com/anyproto/any/internal/api"
	"github.com/anyproto/any/internal/config"
	"github.com/stretchr/testify/require"
)

func TestUnifiedManagedSourceHostCapabilityDiscovery(t *testing.T) {
	if !pinkhaMobileBuild {
		t.Skip("requires the original embedded mobile gateway; run with -tags mobile")
	}
	d := newUnauthorizedDeps(t)
	d.cfg.Mode = config.ModeManaged
	d.cfg.Network.NodeconfPath = ""
	d.cfg.Network.Nodeconf = string(config.NodeconfPlaceholder())
	d.controlToken = strings.Repeat("f", 64)
	server := httptest.NewServer(buildEcho(d))
	defer server.Close()
	client := server.Client()
	client.Timeout = 20 * time.Second
	var binding api.EngineBindingResponse
	request := func(method, path string, body any, want int) ([]byte, http.Header) {
		t.Helper()
		var data []byte
		if body != nil {
			var err error
			data, err = json.Marshal(body)
			require.NoError(t, err)
		}
		req, err := http.NewRequest(method, server.URL+path, bytes.NewReader(data))
		require.NoError(t, err)
		req.Header.Set("Content-Type", "application/json")
		req.Header.Set(api.ControlTokenHeader, d.controlToken)
		if binding.RunId != "" {
			req.Header.Set(api.ExpectedAccountHeader, binding.AccountId)
			req.Header.Set(api.ExpectedRunHeader, binding.RunId)
		}
		response, err := client.Do(req)
		require.NoError(t, err)
		defer response.Body.Close()
		raw, err := io.ReadAll(io.LimitReader(response.Body, 65_537))
		require.NoError(t, err)
		require.LessOrEqual(t, len(raw), 65_536)
		require.Equal(t, want, response.StatusCode, "%s %s", method, path)
		return raw, response.Header
	}
	raw, _ := request("POST", "/v1/auth", map[string]any{}, http.StatusOK)
	var auth api.AuthResponse
	require.NoError(t, json.Unmarshal(raw, &auth))
	raw, _ = request("GET", "/v1/auth/engine-binding", nil, http.StatusOK)
	require.NoError(t, json.Unmarshal(raw, &binding))
	require.Equal(t, auth.AccountId, binding.AccountId)

	// This exact top-level route is the public Host prerequisite, not the
	// separately bound Unified Documents capability endpoint.
	globalBytes, _ := request("GET", "/v1/pinkha/capabilities", nil, http.StatusOK)
	var global map[string]json.RawMessage
	require.NoError(t, json.Unmarshal(globalBytes, &global))
	var spaceInfo api.SpaceInfo
	raw, _ = request("POST", "/v1/spaces", map[string]any{"name": "Synthetic Host source capability discovery"}, http.StatusCreated)
	require.NoError(t, json.Unmarshal(raw, &spaceInfo))
	boundBytes, headers := request("GET", "/v1/pinkha/bound/spaces/"+spaceInfo.Id+"/managed-documents/capabilities", nil, http.StatusOK)
	require.Equal(t, binding.AccountId, headers.Get(api.BoundAccountHeader))
	require.Equal(t, binding.RunId, headers.Get(api.BoundRunHeader))
	var bound map[string]json.RawMessage
	require.NoError(t, json.Unmarshal(boundBytes, &bound))
	for _, key := range []string{"managedSourceBinding", "managedSourceIdentityAdmission", "managedSourceAssets", "managedSourceOverflowReads"} {
		var globalVersion, boundVersion int
		require.NoError(t, json.Unmarshal(global[key], &globalVersion), "Host prerequisite absent at its real route: %s", key)
		require.NoError(t, json.Unmarshal(bound[key], &boundVersion), "bound workspace capability absent: %s", key)
		require.Equal(t, 1, globalVersion)
		require.Equal(t, globalVersion, boundVersion)
	}
}
