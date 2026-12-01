package server

import (
	"context"
	"encoding/json"
	"net/http"
	"net/url"
	"strings"
	"testing"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/stretchr/testify/require"
)

func TestPreparedImmutableRecordHTTPNativeCycleAndStrictInput(t *testing.T) {
	_, router, sp, _, cap := inlineHTTPFixture(t)
	ctx := context.Background()
	base := "/v1/spaces/" + sp.Id() + "/pinkha/migration"
	response := doJSON(t, router, http.MethodGet, base+"/immutable-record/capabilities", "")
	require.Equal(t, http.StatusOK, response.Code, response.Body.String())
	var capability space.MigrationImmutableRecordCapabilities
	require.NoError(t, json.Unmarshal(response.Body.Bytes(), &capability))
	require.Equal(t, space.PreparedImmutableRecordContract, capability.Contract)
	require.Equal(t, 1, capability.ImmutableRecord)
	require.False(t, capability.NetworkVerified)
	cap.Contract = space.PreparedImmutableRecordContract
	owner, err := sp.Types().Create(ctx, space.TypeCreateParams{Name: "HTTP immutable source"})
	require.NoError(t, err)
	_, err = sp.Types().AddPart(ctx, owner, space.PartDraft{Key: "source", Datasets: []space.DatasetDraft{{
		Module: space.RecordsModule, Key: "source", DeleteBy: space.DeleteByNone,
		Fields: []space.DatasetFieldDraft{
			{Key: "original", Kind: space.PropertyKindString, Required: true},
			{Key: "importedBy", Stamp: space.StampCreator},
		},
	}}})
	require.NoError(t, err)
	defs, err := sp.Types().Datasets(ctx, owner)
	require.NoError(t, err)
	require.Len(t, defs, 1)
	dataset := defs[0].Collection
	created, err := space.CreateCurrentWriter(ctx, sp, space.CreateObjectOpts{Type: owner})
	require.NoError(t, err)
	response = doJSON(t, router, http.MethodGet, base+"/immutable-record/schema?ownerTypeId="+url.QueryEscape(owner)+"&dataset="+url.QueryEscape(dataset), "")
	require.Equal(t, http.StatusOK, response.Code, response.Body.String())
	var schema space.MigrationImmutableRecordSchema
	require.NoError(t, json.Unmarshal(response.Body.Bytes(), &schema))
	require.Equal(t, owner, schema.OwnerTypeID)
	require.Equal(t, dataset, schema.Dataset)
	spec := space.MigrationImmutableRecordSpec{ObjectID: created.ObjectID, OwnerTypeID: owner, Dataset: dataset, SchemaSHA256: schema.SchemaSHA256, Values: map[string]any{"original": "מקור HTTP"}}
	raw, err := json.Marshal(spec)
	require.NoError(t, err)
	id, body := inlineHTTPRequest(t, cap, "immutable-http/source", raw)
	path := base + "/intents/" + id + "/immutable-record"
	response = doJSON(t, router, http.MethodPut, path+"/prepare", body)
	require.Equal(t, http.StatusOK, response.Code, response.Body.String())
	var p space.MigrationReceipt
	require.NoError(t, json.Unmarshal(response.Body.Bytes(), &p))
	require.Equal(t, "immutable-record-prepared", p.Stage)
	commit, err := json.Marshal(space.MigrationCommit{Contract: p.Contract, StoreID: p.StoreID, PlanID: p.PlanID, PlanSHA256: p.PlanSHA256, Fingerprint: p.Fingerprint})
	require.NoError(t, err)
	response = doJSON(t, router, http.MethodPost, path+"/commit", string(commit))
	require.Equal(t, http.StatusOK, response.Code, response.Body.String())
	var done space.MigrationReceipt
	require.NoError(t, json.Unmarshal(response.Body.Bytes(), &done))
	require.Equal(t, "committed", done.Outcome)
	require.Equal(t, p.ChangeID, done.ChangeID)
	for _, request := range []struct{ method, path, body string }{
		{http.MethodGet, path, ""}, {http.MethodPut, path + "/prepare", body}, {http.MethodPost, path + "/commit", string(commit)},
	} {
		response = doJSON(t, router, request.method, request.path, request.body)
		require.Equal(t, http.StatusOK, response.Code, response.Body.String())
		var retry space.MigrationReceipt
		require.NoError(t, json.Unmarshal(response.Body.Bytes(), &retry))
		require.Equal(t, done, retry)
	}
	rows, err := sp.Query(created.ObjectID, dataset).All(ctx)
	require.NoError(t, err)
	require.Len(t, rows, 1)
	require.Equal(t, "מקור HTTP", rows[0].GetString("original"))
	require.NotEmpty(t, rows[0].GetString("importedBy"))
	// The old object/block route must not adopt the new intent or contract.
	response = doJSON(t, router, http.MethodGet, base+"/intents/"+id, "")
	require.Equal(t, http.StatusNotFound, response.Code, response.Body.String())
	for _, invalid := range []string{
		`{"objectId":"x","objectId":"y","ownerTypeId":"owner","dataset":"owner_source","schemaSHA256":"digest","values":{"original":"x"}}`,
		`{"ObjectId":"x","ownerTypeId":"owner","dataset":"owner_source","schemaSHA256":"digest","values":{"original":"x"}}`,
		`{"objectId":"x","ownerTypeId":"owner","dataset":"owner_source","schemaSHA256":"digest","values":{"original":"x"},"replace":true}`,
		`{"objectId":"x","ownerTypeId":"owner","dataset":"owner_source","schemaSHA256":"digest","values":{"original":9007199254740993}}`,
	} {
		badID, badBody := inlineHTTPRequest(t, cap, "immutable-http/refuse/"+strings.TrimSpace(invalid), []byte(invalid))
		response = doJSON(t, router, http.MethodPut, base+"/intents/"+badID+"/immutable-record/prepare", badBody)
		require.Equal(t, http.StatusBadRequest, response.Code, response.Body.String())
		response = doJSON(t, router, http.MethodGet, base+"/intents/"+badID+"/immutable-record", "")
		require.Equal(t, http.StatusNotFound, response.Code, response.Body.String())
	}
	t.Log("immutable_record_http actual_router=true native_schema_and_row=true replay_same_change=true malformed_input_refused=true legacy_route_isolated=true")
}
