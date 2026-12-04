package server

import (
	"context"
	"encoding/json"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/api"
	"github.com/anyproto/any/internal/config"
	"github.com/stretchr/testify/require"
)

func TestManagedExperimentalStructuralWriterRunRefusesBeforeRoot(t *testing.T) {
	for _, tc := range []struct{ name, policy, mode, token string }{
		{"unknown", "unknown-experiment", config.ModeManaged, "test-owned-control"},
		{"standalone", config.ManagedExperimentalStructuralWriterV1, config.ModeStandalone, "test-owned-control"},
		{"implicit-mode", config.ManagedExperimentalStructuralWriterV1, "", "test-owned-control"},
		{"no-token-mint", config.ManagedExperimentalStructuralWriterV1, config.ModeManaged, ""},
		{"blank-token", config.ManagedExperimentalStructuralWriterV1, config.ModeManaged, " \t"},
	} {
		t.Run(tc.name, func(t *testing.T) {
			cfg := config.Defaults()
			cfg.DataDir = filepath.Join(t.TempDir(), "uncreated-root")
			cfg.Listen.Addr = "127.0.0.1:0"
			cfg.Mode, cfg.ManagedStructuralWriterPolicy = tc.mode, tc.policy
			ready := false
			err := RunWith(context.Background(), cfg, RunOptions{ControlToken: tc.token, Ready: func(string) { ready = true }})
			require.ErrorContains(t, err, "managedStructuralWriterPolicy")
			require.False(t, ready)
			_, statErr := os.Lstat(cfg.DataDir)
			require.True(t, os.IsNotExist(statErr), "invalid admission created its data root: %v", statErr)
		})
	}
}

func TestStructuralHTTPExperimentalAdmissionActualBoundFixture(t *testing.T) {
	// The original disposable local-network fixture owns the real SDK/Store,
	// account, run and Space. No provider, receipt or capability is fabricated.
	// Test-owned configuration below is experiment selection, not qualification.
	d, _, sp, spaceID, objectID, _ := structuralHTTPNativeFixture(t)
	d.cfg.Mode = config.ModeManaged
	var err error
	d.controlToken, err = mintControlToken()
	require.NoError(t, err)
	router := buildEcho(d)
	path := "/v1/pinkha/bound/spaces/" + spaceID + "/objects/" + objectID + "/structural/capabilities"
	headers := map[string]string{api.ExpectedAccountHeader: d.eng.account,
		api.ExpectedRunHeader: d.eng.runID, api.ControlTokenHeader: d.controlToken}
	read := func() (map[string]json.RawMessage, []string) {
		t.Helper()
		r := doJSONH(t, router, http.MethodGet, path, "", headers)
		require.Equal(t, http.StatusOK, r.Code, r.Body.String())
		require.Equal(t, d.eng.account, r.Header().Get(api.BoundAccountHeader))
		require.Equal(t, d.eng.runID, r.Header().Get(api.BoundRunHeader))
		var value map[string]json.RawMessage
		require.NoError(t, json.Unmarshal(r.Body.Bytes(), &value))
		var contracts []string
		require.NotEqual(t, "null", string(value["managedExperimentalStructuralWriterContracts"]))
		require.NoError(t, json.Unmarshal(value["managedExperimentalStructuralWriterContracts"], &contracts))
		for _, key := range []string{"runtimeQualified", "keyboardActivated", "completeWindowRuntimeQualified", "completeWindowActivated",
			"completeRichRuntimeQualified", "completeRichActivated", "structuralManagedAssetRuntimeQualified", "structuralManagedAssetActivated",
			"completeTableSourceRuntimeQualified", "completeTableSourceActivated", "structuralRelationValueRuntimeQualified", "structuralRelationValueActivated",
			"torahQuoteRuntimeQualified", "torahQuoteActivated", "completeTableSourceHeartTopologyEditing", "structuralManagedAssetCrossDatasetAtomic"} {
			require.Equal(t, "false", string(value[key]), "experiment must not promote %s", key)
		}
		return value, contracts
	}

	value, contracts := read()
	require.Equal(t, `""`, string(value["managedExperimentalStructuralWriterPolicy"]))
	require.Equal(t, "false", string(value["managedExperimentalStructuralWriterAdmitted"]))
	require.Empty(t, contracts)

	d.cfg.ManagedStructuralWriterPolicy = config.ManagedExperimentalStructuralWriterV1
	value, contracts = read()
	require.Equal(t, `"pinkha-managed-experimental-structural-writer-v1"`, string(value["managedExperimentalStructuralWriterPolicy"]))
	require.Equal(t, "true", string(value["managedExperimentalStructuralWriterAdmitted"]))
	want := []string{
		"pinkha-structural-keyboard-capture-v1",
		"pinkha-structural-editor-complete-window-v1",
		"pinkha-structural-editor-complete-rich-v1",
		"pinkha-structural-managed-asset-append-v1",
		"pinkha-structural-managed-asset-reference-v1",
		"pinkha-complete-table-source-v1",
		"pinkha-structural-relation-value-v1",
	}
	require.Equal(t, want, contracts)

	// Availability is checked against those same actual provider interfaces.
	// Removing one interface from the local view cannot admit another family.
	objects := sp.Objects()
	services := &structuralHTTPServiceSet{}
	var ok bool
	services.editor, ok = objects.(space.StructuralEditorService)
	require.True(t, ok)
	services.activation, ok = objects.(space.StructuralActivationRecordService)
	require.True(t, ok)
	services.discovery, ok = objects.(space.StructuralEditorDiscoveryService)
	require.True(t, ok)
	services.complete, ok = objects.(space.StructuralEditorCompleteService)
	require.True(t, ok)
	services.rich, ok = objects.(space.StructuralEditorCompleteRichService)
	require.True(t, ok)
	services.richRead, ok = objects.(space.StructuralEditorCompleteRichReadService)
	require.True(t, ok)
	services.managedAssets, ok = objects.(space.StructuralManagedAssetsService)
	require.True(t, ok)
	services.table, ok = objects.(space.StructuralEditorCompleteTableService)
	require.True(t, ok)
	services.relation, ok = objects.(space.StructuralRelationValueService)
	require.True(t, ok)
	require.Equal(t, want, d.experimentalStructuralWriterAdmission(services).contracts)
	for _, tc := range []struct {
		name   string
		remove func(*structuralHTTPServiceSet)
		absent []string
	}{
		{"complete", func(s *structuralHTTPServiceSet) { s.complete = nil }, want[1:2]},
		{"rich", func(s *structuralHTTPServiceSet) { s.rich = nil }, want[2:3]},
		{"rich-read", func(s *structuralHTTPServiceSet) { s.richRead = nil }, want[2:3]},
		{"assets", func(s *structuralHTTPServiceSet) { s.managedAssets = nil }, want[3:5]},
		{"table", func(s *structuralHTTPServiceSet) { s.table = nil }, want[5:6]},
		{"relation", func(s *structuralHTTPServiceSet) { s.relation = nil }, want[6:7]},
	} {
		t.Run(tc.name, func(t *testing.T) {
			copy := *services
			tc.remove(&copy)
			observed := d.experimentalStructuralWriterAdmission(&copy)
			require.True(t, observed.admitted)
			var expected []string
			for _, contract := range want {
				removed := false
				for _, a := range tc.absent {
					removed = removed || contract == a
				}
				if !removed {
					expected = append(expected, contract)
				}
			}
			require.Equal(t, expected, observed.contracts)
		})
	}
	for _, remove := range []func(*structuralHTTPServiceSet){
		func(s *structuralHTTPServiceSet) { s.editor = nil },
		func(s *structuralHTTPServiceSet) { s.activation = nil },
		func(s *structuralHTTPServiceSet) { s.discovery = nil },
	} {
		copy := *services
		remove(&copy)
		observed := d.experimentalStructuralWriterAdmission(&copy)
		require.False(t, observed.admitted)
		require.Empty(t, observed.contracts)
	}
	for _, field := range []string{api.ExpectedAccountHeader, api.ExpectedRunHeader} {
		bad := map[string]string{}
		for k, v := range headers {
			bad[k] = v
		}
		// Use a different tuple that passes both original syntax validators,
		// so this request reaches the actual account/run mismatch fence.
		bad[field] = strings.Repeat("1", 64)
		require.NotEqual(t, headers[field], bad[field])
		require.True(t, validExpectedAccount(bad[api.ExpectedAccountHeader]))
		require.True(t, validExpectedRun(bad[api.ExpectedRunHeader]))
		r := doJSONH(t, router, http.MethodGet, path, "", bad)
		require.Equal(t, http.StatusConflict, r.Code, r.Body.String())
		require.Contains(t, r.Body.String(), `"code":"auth.binding_mismatch"`)
		require.NotContains(t, r.Body.String(), "managedExperimentalStructuralWriterAdmitted")
	}
	if pinkhaMobileBuild {
		bad := map[string]string{}
		for k, v := range headers {
			bad[k] = v
		}
		bad[api.ControlTokenHeader] = "wrong-test-control"
		r := doJSONH(t, router, http.MethodGet, path, "", bad)
		require.Equal(t, http.StatusForbidden, r.Code, r.Body.String())
		require.Contains(t, r.Body.String(), `"code":"control.forbidden"`)
	}
	d.cancelEngine()
	closed := doJSONH(t, router, http.MethodGet, path, "", headers)
	require.Equal(t, http.StatusUnauthorized, closed.Code, closed.Body.String())
	require.Contains(t, closed.Body.String(), `"code":"auth.required"`)
}
