package server

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"
	"time"

	"github.com/anyproto/any/internal/api"
	"github.com/anyproto/any/internal/pinkha/claims"
	"github.com/stretchr/testify/require"
)

func pinkhaSetCurrentProperty(t *testing.T, e http.Handler, sid, oid, owner, run string, patch map[string]any) *httptest.ResponseRecorder {
	t.Helper()
	version, captured := pinkhaPropertiesSnapshot(t, e, sid, oid)
	body, err := json.Marshal(map[string]any{"patch": patch, "ifVersion": version, "ifApplySeq": pinkhaCapturedSequence(t, captured), "ifStartedAt": run})
	require.NoError(t, err)
	return doJSON(t, e, http.MethodPost, "/v1/spaces/"+sid+"/pinkha/properties/"+oid+"/set/"+owner, string(body))
}

func pinkhaInstallForPolicy(t *testing.T, e http.Handler, sid string) {
	t.Helper()
	result := doJSON(t, e, http.MethodPost, "/v1/spaces/"+sid+"/pinkha/install", "")
	require.Equal(t, http.StatusOK, result.Code, result.Body.String())
}

func TestPinkhaDocumentPolicyCustomCanonicalTypesAndBodyRetention(t *testing.T) {
	d, teardown := newTestDeps(t)
	defer teardown()
	e := buildEcho(d)
	sp := createSpaceInfo(t, e, "NativeDefinitionPolicy")
	base := "/v1/spaces/" + sp.Id
	pinkhaInstallForPolicy(t, e, sp.Id)
	custom := installModuleType(t, e, sp.Id, "editor")
	plain := plainType(t, e, sp.Id)
	readType := func(id string) claims.DocumentTypeProof {
		result := doJSON(t, e, http.MethodGet, base+"/pinkha/document-types/"+id, "")
		require.Equal(t, 200, result.Code, result.Body.String())
		var proof claims.DocumentTypeProof
		require.NoError(t, json.Unmarshal(result.Body.Bytes(), &proof))
		require.Equal(t, claims.DocumentPolicy, proof.Policy)
		require.Len(t, proof.Readiness.Generation, 64)
		return proof
	}
	require.True(t, readType("page").Eligible)
	require.True(t, readType(custom).Eligible)
	require.False(t, readType(plain).Eligible, "a layout label alone does not create a native editor")
	created := doJSON(t, e, http.MethodPost, base+"/pinkha/objects", `{"type":"`+custom+`","initialProperties":{"any":{"name":"Custom native document","description":"retain this"}}}`)
	require.Equal(t, http.StatusCreated, created.Code, created.Body.String())
	var object api.ObjectsCreateResponse
	require.NoError(t, json.Unmarshal(created.Body.Bytes(), &object))
	block := doJSON(t, e, http.MethodPost, base+"/pinkha/objects/"+object.ObjectId+"/editor/editor_blocks/blocks", `{"type":"paragraph","text":"canonical body","style":{"future":{"untouched":true}}}`)
	require.Equal(t, http.StatusCreated, block.Code, block.Body.String())
	blockID := decodeModifyResult(t, block.Body.Bytes()).RecordIds[0]
	targetPath := base + "/pinkha/document-targets/" + object.ObjectId
	target := doJSON(t, e, http.MethodGet, targetPath, "")
	require.Equal(t, 200, target.Code, target.Body.String())
	var proof claims.DocumentTargetProof
	require.NoError(t, json.Unmarshal(target.Body.Bytes(), &proof))
	require.True(t, proof.Eligible)
	require.True(t, proof.CanWrite)
	require.Equal(t, custom, proof.TypeID)
	scoped := doJSON(t, e, http.MethodGet, base+"/pinkha/objects/"+object.ObjectId+"/claims", "")
	require.Equal(t, 200, scoped.Code, scoped.Body.String())
	require.Contains(t, scoped.Body.String(), `"complete":true`)
	run := d.startedAt.Format(time.RFC3339Nano)
	change := pinkhaSetCurrentProperty(t, e, sp.Id, object.ObjectId, "any", run, map[string]any{"type": "page"})
	require.Equal(t, 200, change.Code, change.Body.String())
	rows := blocksList(t, e, base+"/objects/"+object.ObjectId).Records
	require.Len(t, rows, 1)
	require.Equal(t, blockID, rows[0].Id)
	require.Equal(t, "canonical body", rows[0].Text)
	require.NotNil(t, rows[0].Style["future"])
	_, properties := pinkhaPropertiesSnapshot(t, e, sp.Id, object.ObjectId)
	require.Equal(t, "retain this", properties["any"].(map[string]any)["description"])
	change = pinkhaSetCurrentProperty(t, e, sp.Id, object.ObjectId, "any", run, map[string]any{"type": custom})
	require.Equal(t, 200, change.Code, change.Body.String())
	var datasets api.TypeDatasetsListResponse
	decodeGet(t, e, base+"/types/"+custom+"/datasets", &datasets)
	require.Len(t, datasets.Datasets, 1)
	removed := doJSON(t, e, http.MethodDelete, base+"/types/"+custom+"/datasets/"+datasets.Datasets[0].Id, "")
	require.Equal(t, 204, removed.Code, removed.Body.String())
	require.False(t, readType(custom).Eligible)
	invalid := doJSON(t, e, http.MethodGet, targetPath, "")
	require.Equal(t, 409, invalid.Code, invalid.Body.String())
	require.Contains(t, invalid.Body.String(), "pinkha.document_ineligible")
	invalid = doJSON(t, e, http.MethodGet, base+"/pinkha/objects/"+object.ObjectId+"/claims", "")
	require.GreaterOrEqual(t, invalid.Code, 400)
	require.NotContains(t, invalid.Body.String(), `"records"`)
	invalid = doJSON(t, e, http.MethodPost, base+"/pinkha/objects/"+object.ObjectId+"/editor/editor_blocks/blocks", `{"type":"paragraph","text":"must refuse removed editor"}`)
	require.GreaterOrEqual(t, invalid.Code, 400)
	restore := pinkhaSetCurrentProperty(t, e, sp.Id, object.ObjectId, "any", run, map[string]any{"type": "page"})
	require.Equal(t, 200, restore.Code, restore.Body.String())
	rows = blocksList(t, e, base+"/objects/"+object.ObjectId).Records
	require.Len(t, rows, 1)
	require.Equal(t, blockID, rows[0].Id)
}

func TestPinkhaDefinitionMembershipRefusesWrongSlotsAndDeletedOwners(t *testing.T) {
	d, teardown := newTestDeps(t)
	defer teardown()
	e := buildEcho(d)
	sp := createSpaceInfo(t, e, "NativeDefinitionMembership")
	base := "/v1/spaces/" + sp.Id
	run := d.startedAt.Format(time.RFC3339Nano)
	oid := mustCreateObject(t, e, sp.Id, `{"type":"page","initialProperties":{"any":{"name":"stable"}}}`)
	custom := installModuleType(t, e, sp.Id, "editor")
	collection := mustCreateCollection(t, e, sp.Id, `{"name":"Research","xKey":"native_research"}`)
	attach := pinkhaSetCurrentProperty(t, e, sp.Id, oid, "any", run, map[string]any{"collections": []string{collection}})
	require.Equal(t, 200, attach.Code, attach.Body.String())
	_, before := pinkhaPropertiesSnapshot(t, e, sp.Id, oid)
	for _, patch := range []map[string]any{{"type": collection}, {"collections": []string{custom}}, {"type": "type"}, {"collections": []string{"__type__"}}} {
		result := pinkhaSetCurrentProperty(t, e, sp.Id, oid, "any", run, patch)
		require.GreaterOrEqual(t, result.Code, 400, result.Body.String())
		_, after := pinkhaPropertiesSnapshot(t, e, sp.Id, oid)
		require.Equal(t, before, after)
	}
	removed := doJSON(t, e, http.MethodDelete, base+"/collections/"+collection, "")
	require.Equal(t, 204, removed.Code, removed.Body.String())
	result := pinkhaSetCurrentProperty(t, e, sp.Id, oid, "any", run, map[string]any{"collections": []string{collection}})
	require.GreaterOrEqual(t, result.Code, 400, result.Body.String())
	// An orphan group is retained; an unrelated ordinary value remains editable.
	result = pinkhaSetCurrentProperty(t, e, sp.Id, oid, "any", run, map[string]any{"description": "orphan metadata retained"})
	require.Equal(t, 200, result.Code, result.Body.String())
	_, after := pinkhaPropertiesSnapshot(t, e, sp.Id, oid)
	require.Equal(t, []any{collection}, after["any"].(map[string]any)["collections"])
	result = pinkhaSetCurrentProperty(t, e, sp.Id, oid, "any", run, map[string]any{"collections": []string{}})
	require.Equal(t, 200, result.Code, result.Body.String())
}

func TestPinkhaPresentationRegisteredSchemaAndVisibilityPreservesValues(t *testing.T) {
	d, teardown := newTestDeps(t)
	defer teardown()
	e := buildEcho(d)
	sp := createSpaceInfo(t, e, "NativePropertyPresentation")
	base := "/v1/spaces/" + sp.Id
	owner := claims.PropertyPresentationCollection
	run := d.startedAt.Format(time.RFC3339Nano)
	info := doJSON(t, e, http.MethodGet, base+"/collections/"+owner, "")
	require.Equal(t, 200, info.Code, info.Body.String())
	require.Contains(t, info.Body.String(), `"builtIn":true`)
	require.Contains(t, info.Body.String(), `"hidden":true`)
	var properties api.PropertiesListResponse
	decodeGet(t, e, base+"/collections/"+owner+"/properties", &properties)
	require.Len(t, properties.Properties, 1)
	require.Equal(t, claims.PropertyPresentationHiddenProperty, properties.Properties[0].Id)
	require.Equal(t, "array", properties.Properties[0].Kind)
	require.Equal(t, "synced", properties.Properties[0].Scope)
	oid := mustCreateObject(t, e, sp.Id, `{"type":"page","initialProperties":{"any":{"name":"value stays","description":"also stays"}}}`)
	attached := pinkhaSetCurrentProperty(t, e, sp.Id, oid, "any", run, map[string]any{"collections": []string{owner}})
	require.Equal(t, 200, attached.Code, attached.Body.String())
	keys := []string{"property:v1:3:any:4:name", "derived:v1:pinkha-torah-native-v1:pinkhaSources", "future:v99:opaque:שלום"}
	hidden := pinkhaSetCurrentProperty(t, e, sp.Id, oid, owner, run, map[string]any{claims.PropertyPresentationHiddenProperty: keys})
	require.Equal(t, 200, hidden.Code, hidden.Body.String())
	_, before := pinkhaPropertiesSnapshot(t, e, sp.Id, oid)
	require.Equal(t, "value stays", before["any"].(map[string]any)["name"])
	refused := pinkhaSetCurrentProperty(t, e, sp.Id, oid, owner, run, map[string]any{claims.PropertyPresentationHiddenProperty: []string{keys[0], keys[0]}})
	require.Equal(t, 400, refused.Code, refused.Body.String())
	require.Contains(t, refused.Body.String(), "property.format_violation")
	_, after := pinkhaPropertiesSnapshot(t, e, sp.Id, oid)
	require.Equal(t, before, after)
	shown := pinkhaSetCurrentProperty(t, e, sp.Id, oid, owner, run, map[string]any{claims.PropertyPresentationHiddenProperty: keys[1:]})
	require.Equal(t, 200, shown.Code, shown.Body.String())
	_, after = pinkhaPropertiesSnapshot(t, e, sp.Id, oid)
	require.Equal(t, []any{keys[1], keys[2]}, after[owner].(map[string]any)[claims.PropertyPresentationHiddenProperty])
	require.Equal(t, "value stays", after["any"].(map[string]any)["name"])
	require.Equal(t, "also stays", after["any"].(map[string]any)["description"])
}

func TestPinkhaDefinitionDescriptorChangeRefusesPreparedValue(t *testing.T) {
	d, teardown := newTestDeps(t)
	defer teardown()
	e := buildEcho(d)
	sp := createSpaceInfo(t, e, "NativeDescriptorChange")
	base := "/v1/spaces/" + sp.Id
	custom := installModuleType(t, e, sp.Id, "editor")
	add := doJSON(t, e, http.MethodPost, base+"/types/"+custom+"/properties", `{"xKey":"reference","name":"Reference","kind":"string","xFormat":{"type":"text"}}`)
	require.Equal(t, 201, add.Code, add.Body.String())
	var property api.AddPropertyResponse
	require.NoError(t, json.Unmarshal(add.Body.Bytes(), &property))
	require.NotEmpty(t, property.PropId)
	oid := mustCreateObject(t, e, sp.Id, `{"type":"`+custom+`"}`)
	version, before := pinkhaPropertiesSnapshot(t, e, sp.Id, oid)
	prepared, err := json.Marshal(map[string]any{"patch": map[string]any{property.PropId: "prepared plain text"}, "ifVersion": version, "ifApplySeq": pinkhaCapturedSequence(t, before), "ifStartedAt": d.startedAt.Format(time.RFC3339Nano)})
	require.NoError(t, err)
	changed := doJSON(t, e, http.MethodPatch, base+"/types/"+custom+"/properties/"+property.PropId, `{"set":{"xFormat.type":"url"}}`)
	require.Equal(t, 204, changed.Code, changed.Body.String())
	result := doJSON(t, e, http.MethodPost, base+"/pinkha/properties/"+oid+"/set/"+custom, string(prepared))
	require.Equal(t, 400, result.Code, result.Body.String())
	require.Contains(t, result.Body.String(), "property.format_violation")
	_, after := pinkhaPropertiesSnapshot(t, e, sp.Id, oid)
	require.Equal(t, before, after, "definition changes are distinct from object versions, but must still refuse the stale value before append")
	valid := pinkhaSetCurrentProperty(t, e, sp.Id, oid, custom, d.startedAt.Format(time.RFC3339Nano), map[string]any{property.PropId: "https://example.invalid/source"})
	require.Equal(t, 200, valid.Code, valid.Body.String())
	removed := doJSON(t, e, http.MethodDelete, base+"/types/"+custom+"/properties/"+property.PropId, "")
	require.Equal(t, 204, removed.Code, removed.Body.String())
	_, before = pinkhaPropertiesSnapshot(t, e, sp.Id, oid)
	result = pinkhaSetCurrentProperty(t, e, sp.Id, oid, custom, d.startedAt.Format(time.RFC3339Nano), map[string]any{property.PropId: "https://example.invalid/new"})
	require.GreaterOrEqual(t, result.Code, 400, result.Body.String())
	_, after = pinkhaPropertiesSnapshot(t, e, sp.Id, oid)
	require.Equal(t, before, after, "removed property definitions cannot authorize new native values")
}

func TestPinkhaDefinitionDocumentPickerRefusesRemovedDestinationEditor(t *testing.T) {
	d, teardown := newTestDeps(t)
	defer teardown()
	e := buildEcho(d)
	sp := createSpaceInfo(t, e, "NativeDocumentPickerRace")
	base := "/v1/spaces/" + sp.Id
	pinkhaInstallForPolicy(t, e, sp.Id)
	custom := installModuleType(t, e, sp.Id, "editor")
	oid := mustCreateObject(t, e, sp.Id, `{"type":"page","initialProperties":{"any":{"name":"retain page"}}}`)
	proof := doJSON(t, e, http.MethodGet, base+"/pinkha/document-types/"+custom, "")
	require.Equal(t, 200, proof.Code, proof.Body.String())
	require.Contains(t, proof.Body.String(), `"eligible":true`)
	version, before := pinkhaPropertiesSnapshot(t, e, sp.Id, oid)
	prepared, err := json.Marshal(map[string]any{"patch": map[string]any{"type": custom}, "ifVersion": version, "ifApplySeq": pinkhaCapturedSequence(t, before), "ifStartedAt": d.startedAt.Format(time.RFC3339Nano)})
	require.NoError(t, err)
	var datasets api.TypeDatasetsListResponse
	decodeGet(t, e, base+"/types/"+custom+"/datasets", &datasets)
	require.Len(t, datasets.Datasets, 1)
	removed := doJSON(t, e, http.MethodDelete, base+"/types/"+custom+"/datasets/"+datasets.Datasets[0].Id, "")
	require.Equal(t, 204, removed.Code, removed.Body.String())
	current := doJSON(t, e, http.MethodGet, base+"/types/"+custom, "")
	require.Equal(t, 200, current.Code, current.Body.String(), "the Type itself still exists")
	result := doJSON(t, e, http.MethodPost, base+"/pinkha/properties/"+oid+"/set/any", string(prepared))
	require.Equal(t, 409, result.Code, result.Body.String())
	_, after := pinkhaPropertiesSnapshot(t, e, sp.Id, oid)
	require.Equal(t, before, after)
	// The ordinary SDK/API remains general; only the opted-in document picker
	// carries this additional final native dataset condition.
	ordinary := doJSON(t, e, http.MethodPost, base+"/properties/"+oid+"/type/"+custom, "")
	require.Equal(t, 200, ordinary.Code, ordinary.Body.String())
}
