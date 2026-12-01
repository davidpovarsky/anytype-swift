package server

import (
	"context"
	"encoding/json"
	"net/http"
	"strings"
	"testing"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/stretchr/testify/require"
)

func TestPreparedPropertyUpdateHTTPNativeCycleAndLockedDescriptorRefusals(t *testing.T) {
	_, router, sp, _, cap := inlineHTTPFixture(t)
	ctx := context.Background()
	base := "/v1/spaces/" + sp.Id() + "/pinkha/migration"
	response := doJSON(t, router, http.MethodGet, base+"/property-update/capabilities", "")
	require.Equal(t, http.StatusOK, response.Code, response.Body.String())
	var capability space.MigrationPropertyUpdateCapabilities
	require.NoError(t, json.Unmarshal(response.Body.Bytes(), &capability))
	require.Equal(t, space.PreparedPropertyUpdateContract, capability.Contract)
	require.Equal(t, 128, capability.MaxPatchKeys)
	cap.Contract = space.PreparedPropertyUpdateContract
	owner, err := sp.Types().Create(ctx, space.TypeCreateParams{Name: "HTTP cyclic type"})
	require.NoError(t, err)
	relation, err := sp.Types().AddProperty(ctx, owner, space.PropertyDraft{Name: "relation", Kind: space.PropertyKindArray, XFormat: map[string]any{"type": "relation", "config": map[string]any{"multiple": true}}})
	require.NoError(t, err)
	ids := make([]string, 2)
	for i := range ids {
		created, err := space.CreateCurrentWriter(ctx, sp, space.CreateObjectOpts{Type: owner})
		require.NoError(t, err)
		ids[i] = created.ObjectID
	}
	readSeq := func(id string) uint64 {
		row, err := sp.Properties().Get(ctx, id)
		require.NoError(t, err)
		require.Positive(t, row.GetInt("_applySeq"))
		return uint64(row.GetInt("_applySeq"))
	}
	spec := space.MigrationPropertyUpdateSpec{ObjectID: ids[0], OwnerID: owner, Patch: map[string]any{relation: []any{"any://" + ids[1]}}, ExpectedApplySeq: readSeq(ids[0])}
	// A formatted relation accepts the actual local object form only. Malformed
	// references must be refused before any native signed update is reserved.
	bad := spec
	bad.Patch = map[string]any{relation: []any{"any://o/" + sp.Id() + "/" + ids[1]}}
	raw, err := json.Marshal(bad)
	require.NoError(t, err)
	badID, badBody := inlineHTTPRequest(t, cap, "property-http/bad-ref", raw)
	response = doJSON(t, router, http.MethodPut, base+"/intents/"+badID+"/property-update/prepare", badBody)
	require.Equal(t, http.StatusBadRequest, response.Code, response.Body.String())
	response = doJSON(t, router, http.MethodGet, base+"/intents/"+badID+"/property-update", "")
	require.Equal(t, http.StatusNotFound, response.Code, response.Body.String())
	var first space.MigrationReceipt
	for i := range ids {
		spec.ObjectID = ids[i]
		spec.Patch = map[string]any{relation: []any{"any://" + ids[1-i]}}
		spec.ExpectedApplySeq = readSeq(ids[i])
		raw, err = json.Marshal(spec)
		require.NoError(t, err)
		id, body := inlineHTTPRequest(t, cap, "property-http/"+ids[i], raw)
		path := base + "/intents/" + id + "/property-update"
		response = doJSON(t, router, http.MethodPut, path+"/prepare", body)
		require.Equal(t, http.StatusOK, response.Code, response.Body.String())
		var p space.MigrationReceipt
		require.NoError(t, json.Unmarshal(response.Body.Bytes(), &p))
		require.Equal(t, "properties-prepared", p.Stage)
		commit, err := json.Marshal(space.MigrationCommit{Contract: p.Contract, StoreID: p.StoreID, PlanID: p.PlanID, PlanSHA256: p.PlanSHA256, Fingerprint: p.Fingerprint})
		require.NoError(t, err)
		response = doJSON(t, router, http.MethodPost, path+"/commit", string(commit))
		require.Equal(t, http.StatusOK, response.Code, response.Body.String())
		var done space.MigrationReceipt
		require.NoError(t, json.Unmarshal(response.Body.Bytes(), &done))
		require.Equal(t, "committed", done.Outcome)
		require.Equal(t, p.ChangeID, done.ChangeID)
		response = doJSON(t, router, http.MethodPut, path+"/prepare", body)
		require.Equal(t, http.StatusOK, response.Code, response.Body.String())
		var retry space.MigrationReceipt
		require.NoError(t, json.Unmarshal(response.Body.Bytes(), &retry))
		require.Equal(t, done, retry)
		response = doJSON(t, router, http.MethodGet, "/v1/spaces/"+sp.Id()+"/properties/"+ids[i], "")
		require.Equal(t, http.StatusOK, response.Code, response.Body.String())
		require.Contains(t, response.Body.String(), "any://"+ids[1-i])
		if i == 0 {
			first = done
		}
	}
	// Status checks the current descriptor under the same native locks. A
	// later descriptor change cannot make an old receipt authorize a rewrite.
	require.NoError(t, sp.Types().PatchProperty(ctx, owner, relation, space.PropertyPatch{Set: map[string]any{"x-format.type": "member"}}))
	response = doJSON(t, router, http.MethodGet, base+"/intents/"+first.IntentID+"/property-update", "")
	require.Equal(t, http.StatusOK, response.Code, response.Body.String())
	var modified space.MigrationReceipt
	require.NoError(t, json.Unmarshal(response.Body.Bytes(), &modified))
	require.Equal(t, "committed_modified", modified.Outcome)
	require.Equal(t, first.ChangeID, modified.ChangeID)
	// Strict JSON admission covers duplicates, unknown case/field and numbers
	// which cannot round-trip losslessly into the native property encoder.
	for _, raw := range []string{
		`{"objectId":"x","objectId":"y","ownerId":"any","patch":{"name":"x"},"expectedApplySeq":1}`,
		`{"ObjectId":"x","ownerId":"any","patch":{"name":"x"},"expectedApplySeq":1}`,
		`{"objectId":"x","ownerId":"any","patch":{"name":"x"},"expectedApplySeq":1,"replace":true}`,
		`{"objectId":"x","ownerId":"any","patch":{"name":9007199254740993},"expectedApplySeq":1}`,
	} {
		id, body := inlineHTTPRequest(t, cap, "property-http/refuse/"+strings.TrimSpace(raw), []byte(raw))
		response = doJSON(t, router, http.MethodPut, base+"/intents/"+id+"/property-update/prepare", body)
		require.Equal(t, http.StatusBadRequest, response.Code, response.Body.String())
	}
	t.Log("property_update_http production_router=true native_cyclic_relations=true locked_descriptor_revalidation=true immutable_retry=true strict_json_refusals=true")
}
