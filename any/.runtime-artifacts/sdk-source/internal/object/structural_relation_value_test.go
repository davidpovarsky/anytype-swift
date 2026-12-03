package object

import (
	"bytes"
	"encoding/json"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/stretchr/testify/require"
	"strings"
	"testing"
)

func TestStructuralRelationClosedPayloadAndComparison(t *testing.T) {
	digest := strings.Repeat("a", 64)
	definition := []byte(`{"Id":"property","Meta":{"retain":"e\u0301"}}`)
	in := space.StructuralRelationValueInput{Contract: space.StructuralRelationValueContract, Binding: space.StructuralEditorBinding{StoreID: digest, AccountID: "account", SpaceID: "space", ObjectID: "object", OperationID: digest}, EpochCID: "epoch", SeedActivationCID: "activation", ExpectedSeedSHA256: digest, ExpectedProjectionSHA256: digest, ExpectedNativeParents: []string{"parent"}, Operation: space.StructuralRelationValueOperation{Kind: "set-relation-values", OwnerID: "owner", PropertyID: "property", Values: []string{"any://target", "any://target"}}, Comparison: space.StructuralRelationValueComparison{ObjectRowSHA256: digest, OwnerKind: "collection", DefinitionCanonicalJSON: definition, DefinitionSHA256: migrationintent.Digest(definition), DefinitionHeads: map[string][]string{"owner": {"owner-head"}}, ValuePresent: false, ValueCanonical: nil}}
	owned, intent, err := OwnStructuralRelationInput(in)
	require.NoError(t, err)
	require.Equal(t, in, owned)
	in.Operation.Values[0] = "changed"
	in.Comparison.DefinitionCanonicalJSON[0] = '!'
	in.Comparison.DefinitionHeads["owner"][0] = "changed"
	require.Equal(t, "any://target", owned.Operation.Values[0])
	require.Equal(t, byte('{'), owned.Comparison.DefinitionCanonicalJSON[0])
	require.Equal(t, "owner-head", owned.Comparison.DefinitionHeads["owner"][0])
	restored, err := structuralRelationIntent(intent)
	require.NoError(t, err)
	require.Equal(t, owned, restored)
	ch, err := structuralRelationChange(owned.Binding.ObjectID, owned.Operation, "original-owner-data-version")
	require.NoError(t, err)
	payload, err := NewCodec().Encode(&ch)
	require.NoError(t, err)
	decoded, err := structuralRelationPayloadMatches(owned, payload)
	require.NoError(t, err)
	require.Equal(t, "objects", decoded.Dataset)
	require.Equal(t, "original-owner-data-version", decoded.DataVersion)
	require.Len(t, decoded.Records, 1)
	require.False(t, decoded.Records[0].Upsert)
	require.Len(t, decoded.Records[0].Ops, 1)
	require.Equal(t, crdt.OpSet, decoded.Records[0].Ops[0].Type)
	for _, alter := range []func(*crdt.Change){func(c *crdt.Change) { c.DataVersion = space.StructuralRelationValueContract }, func(c *crdt.Change) { c.Records[0].Upsert = true }, func(c *crdt.Change) { c.Records[0].Id = "foreign" }, func(c *crdt.Change) { c.Records[0].Ops[0].Type = crdt.OpUnset }, func(c *crdt.Change) { c.Records = append(c.Records, c.Records[0]) }} {
		c, e := NewCodec().Decode(payload)
		require.NoError(t, e)
		alter(&c)
		bad, e := NewCodec().Encode(&c)
		require.NoError(t, e)
		_, e = structuralRelationPayloadMatches(owned, bad)
		require.Error(t, e)
	}
	for _, alter := range []func(*space.StructuralRelationValueInput){func(v *space.StructuralRelationValueInput) { v.Operation.Values = nil }, func(v *space.StructuralRelationValueInput) { v.Operation.OwnerID = "any" }, func(v *space.StructuralRelationValueInput) { v.Operation.PropertyID = "nested.path" }, func(v *space.StructuralRelationValueInput) { v.Comparison.ValuePresent = true }, func(v *space.StructuralRelationValueInput) { v.Comparison.DefinitionHeads = nil }, func(v *space.StructuralRelationValueInput) {
		v.Comparison.DefinitionHeads["object"] = []string{"parent"}
	}, func(v *space.StructuralRelationValueInput) {
		v.Comparison.DefinitionCanonicalJSON = bytes.Repeat([]byte("a"), 65537)
	}, func(v *space.StructuralRelationValueInput) { v.Operation.Values = []string{strings.Repeat("x", 65536)} }} {
		var v space.StructuralRelationValueInput
		require.NoError(t, json.Unmarshal(intent, &v))
		alter(&v)
		_, _, e := OwnStructuralRelationInput(v)
		require.Error(t, e)
	}
	clear := owned
	clear.Operation.Values = []string{}
	_, raw, err := OwnStructuralRelationInput(clear)
	require.NoError(t, err)
	require.Contains(t, string(raw), `"Values":[]`)
	require.Contains(t, string(raw), `"ValueCanonical":null`)
}

// The native-only dynamic proof is not supplied by a request. This exercises
// the precise compatibility boundary independently of the pure HTTP validator.
func TestStructuralRelationDynamicItemsEligibility(t *testing.T) {
	require.False(t, structuralRelationItemsSupported(nil, false), "registered null must refuse")
	require.True(t, structuralRelationItemsSupported(nil, true), "actual dynamic null retains its native representation")
	for _, dynamic := range []bool{false, true} {
		require.True(t, structuralRelationItemsSupported(&space.PropertyDef{Kind: space.PropertyKindString}, dynamic))
		for _, kind := range []space.PropertyKind{space.PropertyKindNumber, space.PropertyKindArray, space.PropertyKindObject, space.PropertyKindBoolean} {
			require.False(t, structuralRelationItemsSupported(&space.PropertyDef{Kind: kind}, dynamic))
		}
	}
}
