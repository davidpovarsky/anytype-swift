package server

import (
	"bytes"
	"encoding/json"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/stretchr/testify/require"
	"testing"
)

func TestStructuralRelationHTTPAndOriginalDescriptor(t *testing.T) {
	definition := space.PropertyDef{Id: "property", Kind: space.PropertyKindArray, Items: &space.PropertyDef{Kind: space.PropertyKindString}, Scope: space.ScopeSynced, XFormat: map[string]any{"type": "relation", "config": map[string]any{"multiple": true}, "vendor": map[string]any{"retain": "e\u0301"}}}
	for _, values := range [][]string{{}, {"any://target"}, {"any://target", "any://target"}, {"any://unresolved-but-syntactically-valid"}} {
		require.NoError(t, ValidateStructuralRelationValue(definition, values))
	}
	for _, values := range [][]string{nil, {"https://example.test/item"}, {"any://o/target"}, {"any://target#fragment"}, {""}} {
		require.Error(t, ValidateStructuralRelationValue(definition, values))
	}
	// Original dynamic definitions have nil Items. Value validation remains
	// identical; native locked owner kind separately decides eligibility.
	definition.Items = nil
	require.NoError(t, ValidateStructuralRelationValue(definition, []string{"any://target"}))
	require.Error(t, ValidateStructuralRelationValue(definition, []string{"https://example.test/item"}))
	require.Error(t, ValidateStructuralRelationValue(definition, []string{"any://target#fragment"}))
	require.Error(t, ValidateStructuralRelationValue(definition, nil))
	definition.Items = &space.PropertyDef{Kind: space.PropertyKindString}
	definition.XFormat["config"] = map[string]any{"multiple": false}
	require.Error(t, ValidateStructuralRelationValue(definition, []string{"any://target", "any://target"}))
	require.NoError(t, ValidateStructuralRelationValue(definition, []string{}))
	definition.Scope = space.ScopeLocal
	require.Error(t, ValidateStructuralRelationValue(definition, []string{"any://target"}))
	definition.Scope = space.ScopeSynced
	definition.Items.Kind = space.PropertyKindNumber
	require.Error(t, ValidateStructuralRelationValue(definition, []string{"any://target"}))
	definition.Items.Kind = space.PropertyKindString
	definition.XFormat["type"] = "unknown-format"
	require.Error(t, ValidateStructuralRelationValue(definition, []string{}))
	definition.XFormat["type"] = "relation"
	definition.XFormat["validate"] = true
	require.Error(t, ValidateStructuralRelationValue(definition, []string{}))
	in := space.StructuralRelationValueCapture{Contract: space.StructuralRelationValueContract, ObjectID: "object", EpochCID: "epoch", OperationID: "operation", ExpectedProjectionSHA256: "projection", ExpectedNativeParents: []string{"parent"}, Operation: space.StructuralRelationValueOperation{Kind: "set-relation-values", OwnerID: "owner", PropertyID: "property", Values: []string{"any://target"}}}
	raw, err := json.Marshal(in)
	require.NoError(t, err)
	var decoded space.StructuralRelationValueCapture
	require.NoError(t, structuralDecode(raw, &decoded))
	require.Equal(t, in, decoded)
	for _, bad := range [][]byte{
		bytes.Replace(raw, []byte(`"OwnerID":"owner",`), nil, 1),
		bytes.Replace(raw, []byte(`"PropertyID":"property"`), []byte(`"propertyID":"property"`), 1),
		bytes.Replace(raw, []byte(`"Kind":"set-relation-values"`), []byte(`"Kind":"set-relation-values","Kind":"other"`), 1),
		bytes.Replace(raw, []byte(`"Kind":"set-relation-values"`), []byte(`"Kind":"set-relation-values","DefinitionApproved":true`), 1),
	} {
		require.Error(t, structuralDecode(bad, &decoded))
	}
	for _, role := range []string{"capture", "prepare", "commit", "status"} {
		require.True(t, structuralHTTPRoute("/v1"+structuralHTTPPrefix+"/relation-value/"+role))
	}
	require.False(t, structuralHTTPRoute("/v1"+structuralHTTPPrefix+"/relation-value/read"))
}
