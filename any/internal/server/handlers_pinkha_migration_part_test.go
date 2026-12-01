package server

import (
	"context"
	"encoding/json"
	"net/http"
	"testing"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/stretchr/testify/require"
)

func TestPreparedPartHTTPNativeAtomicDefinitionAndNestedFieldRefusal(t *testing.T) {
	_, router, sp, _, cap := inlineHTTPFixture(t)
	cap.Contract = space.PreparedDefinitionContract
	owner, err := sp.Types().Create(context.Background(), space.TypeCreateParams{Name: "HTTP part owner", XKey: "http-part-owner"})
	require.NoError(t, err)
	base := "/v1/spaces/" + sp.Id() + "/pinkha/migration"
	raw := []byte(`{"kind":"partDefinition","ownerObjectId":"` + owner + `","part":{"key":"content","name":"תוכן","ui":{"type":"document"},"datasets":[{"module":"editor","key":"editor_blocks"},{"module":"records","key":"notes","fields":[{"key":"title","kind":"string"}]}]}}`)
	id, body := inlineHTTPRequest(t, cap, "http/part", raw)
	response := doJSON(t, router, http.MethodPut, base+"/intents/"+id+"/definition/prepare", body)
	require.Equal(t, http.StatusOK, response.Code, response.Body.String())
	var prepared space.MigrationReceipt
	require.NoError(t, json.Unmarshal(response.Body.Bytes(), &prepared))
	require.Equal(t, "definition-part-prepared", prepared.Stage)
	require.Len(t, prepared.RecordIDs, 4)
	parts, err := sp.Types().Parts(context.Background(), owner)
	require.NoError(t, err)
	require.Empty(t, parts)
	commit, err := json.Marshal(space.MigrationCommit{Contract: prepared.Contract, StoreID: prepared.StoreID, PlanID: prepared.PlanID, PlanSHA256: prepared.PlanSHA256, Fingerprint: prepared.Fingerprint})
	require.NoError(t, err)
	response = doJSON(t, router, http.MethodPost, base+"/intents/"+id+"/definition/commit", string(commit))
	require.Equal(t, http.StatusOK, response.Code, response.Body.String())
	var complete space.MigrationReceipt
	require.NoError(t, json.Unmarshal(response.Body.Bytes(), &complete))
	require.Equal(t, "complete", complete.Stage)
	require.Equal(t, "committed", complete.Outcome)
	require.Equal(t, prepared.RecordIDs, complete.RecordIDs)
	require.Equal(t, prepared.ChangeID, complete.ChangeID)
	response = doJSON(t, router, http.MethodPut, base+"/intents/"+id+"/definition/prepare", body)
	require.Equal(t, http.StatusOK, response.Code, response.Body.String())
	var retry space.MigrationReceipt
	require.NoError(t, json.Unmarshal(response.Body.Bytes(), &retry))
	require.Equal(t, complete, retry)
	parts, err = sp.Types().Parts(context.Background(), owner)
	require.NoError(t, err)
	require.Len(t, parts, 1)
	require.Len(t, parts[0].Datasets, 2)
	for _, badPart := range []string{
		`{"key":"bad","datasets":[{"module":"editor","Key":"editor_blocks"}]}`,
		`{"key":"bad","datasets":[{"module":"records","key":"notes2","fields":[{"Key":"title","kind":"string"}]}]}`,
		`{"key":"bad","datasets":[{"module":"records","key":"notes2","fields":[{"key":"first","key":"second","kind":"string"}]}]}`,
		`{"key":"bad","datasets":[{"module":"records","key":"notes2","fields":[{"key":"title","kind":"string","unrecognized":true}]}]}`,
		`{"key":"bad","datasets":[{"module":"records","key":"notes2","fields":[{"key":"object","kind":"object","shape":{"kind":"object","properties":{"item":{"Kind":"string"}}}}]}]}`,
	} {
		raw := []byte(`{"kind":"partDefinition","ownerObjectId":"` + owner + `","part":` + badPart + `}`)
		id, body := inlineHTTPRequest(t, cap, "http/bad-part/"+badPart, raw)
		response = doJSON(t, router, http.MethodPut, base+"/intents/"+id+"/definition/prepare", body)
		require.Equal(t, http.StatusBadRequest, response.Code, response.Body.String())
	}
	t.Log("part_http production_router=true atomic_part_datasets_fields=true duplicate_and_case_alias_refused_at_nested_array_depth=true")
}
