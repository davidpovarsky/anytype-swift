package server

import (
	"encoding/json"
	"net/http"
	"testing"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/api"
	"github.com/stretchr/testify/require"
)

func TestPreparedDefinitionHTTPNativeTypePropertyAndStrictRefusal(t *testing.T) {
	_, router, sp, _, cap := inlineHTTPFixture(t)
	base := "/v1/spaces/" + sp.Id() + "/pinkha/migration"
	response := doJSON(t, router, http.MethodGet, base+"/definition/capabilities", "")
	require.Equal(t, http.StatusOK, response.Code, response.Body.String())
	var capability space.MigrationDefinitionCapabilities
	require.NoError(t, json.Unmarshal(response.Body.Bytes(), &capability))
	require.Equal(t, space.PreparedDefinitionContract, capability.Contract)
	require.Equal(t, 1, capability.PropertyDefinition)
	cap.Contract = space.PreparedDefinitionContract
	migrate := func(source string, raw []byte) space.MigrationReceipt {
		id, body := inlineHTTPRequest(t, cap, source, raw)
		response := doJSON(t, router, http.MethodPut, base+"/intents/"+id+"/definition/prepare", body)
		require.Equal(t, http.StatusOK, response.Code, response.Body.String())
		var prepared space.MigrationReceipt
		require.NoError(t, json.Unmarshal(response.Body.Bytes(), &prepared))
		commit, err := json.Marshal(space.MigrationCommit{Contract: prepared.Contract, StoreID: prepared.StoreID, PlanID: prepared.PlanID, PlanSHA256: prepared.PlanSHA256, Fingerprint: prepared.Fingerprint})
		require.NoError(t, err)
		var done space.MigrationReceipt
		for range 3 {
			response = doJSON(t, router, http.MethodPost, base+"/intents/"+id+"/definition/commit", string(commit))
			require.Equal(t, http.StatusOK, response.Code, response.Body.String())
			require.NoError(t, json.Unmarshal(response.Body.Bytes(), &done))
		}
		require.Equal(t, "complete", done.Stage)
		require.Equal(t, "committed", done.Outcome)
		response = doJSON(t, router, http.MethodPut, base+"/intents/"+id+"/definition/prepare", body)
		require.Equal(t, http.StatusOK, response.Code, response.Body.String())
		var recovered space.MigrationReceipt
		require.NoError(t, json.Unmarshal(response.Body.Bytes(), &recovered))
		require.Equal(t, done, recovered)
		response = doJSON(t, router, http.MethodGet, base+"/intents/"+id+"/definition", "")
		require.Equal(t, http.StatusOK, response.Code, response.Body.String())
		require.NoError(t, json.Unmarshal(response.Body.Bytes(), &recovered))
		require.Equal(t, done, recovered)
		return done
	}
	typeRaw := []byte(`{"kind":"typeDefinition","type":{"name":"סוג HTTP","xKey":"migrated-http-type","layout":{"type":"page","config":{"visible":true}},"meta":{"count":7}}}`)
	typ := migrate("http/type", typeRaw)
	property := api.MigrationDefinitionSpec{Kind: space.MigrationPropertyDefinition, OwnerObjectID: typ.ObjectID, Property: &api.AddPropertyRequest{Name: "כותרת", Kind: "string", XKey: "source-title", XFormat: json.RawMessage(`{"type":"text","config":{}}`)}}
	propRaw, err := json.Marshal(property)
	require.NoError(t, err)
	prop := migrate("http/property", propRaw)
	response = doJSON(t, router, http.MethodGet, "/v1/spaces/"+sp.Id()+"/types/"+typ.ObjectID+"/properties", "")
	require.Equal(t, http.StatusOK, response.Code, response.Body.String())
	require.Contains(t, response.Body.String(), prop.RecordIDs[0])
	require.Contains(t, response.Body.String(), "source-title")
	for _, raw := range []string{
		`{"kind":"typeDefinition","type":{"name":"first","name":"second","xKey":"dup"}}`,
		`{"kind":"typeDefinition","type":{"Name":"alias","xKey":"bad-case"}}`,
		`{"kind":"typeDefinition","type":{"xKey":"unknown","properties":[]}}`,
		`{"kind":"typeDefinition","type":{"xKey":"precision","meta":{"n":9007199254740993}}}`,
		`{"kind":"propertyDefinition","ownerObjectId":"page","property":{"kind":"string","scope":"derived"}}`,
	} {
		id, body := inlineHTTPRequest(t, cap, "http/refusal/"+raw, []byte(raw))
		response = doJSON(t, router, http.MethodPut, base+"/intents/"+id+"/definition/prepare", body)
		require.Equal(t, http.StatusBadRequest, response.Code, response.Body.String())
	}
	t.Log("definition_http production_router=true native_type_property=true exact_duplicate_case_unknown_number_scope_refusals=true")
}
