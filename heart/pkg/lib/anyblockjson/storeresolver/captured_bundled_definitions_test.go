//go:build pinkha_loaded_account_witness

package storeresolver

import (
	"bytes"
	"encoding/json"
	"testing"

	"github.com/gogo/protobuf/jsonpb"
	"github.com/gogo/protobuf/proto"
	"github.com/gogo/protobuf/types"
	"github.com/stretchr/testify/require"

	"github.com/anyproto/anytype-heart/core/domain"
	"github.com/anyproto/anytype-heart/pkg/lib/bundle"
	"github.com/anyproto/anytype-heart/pkg/lib/pb/model"
)

func TestCapturedBundledDefinitionRetainsActualNativeDescriptorBytes(t *testing.T) {
	for _, key := range []string{"analyticsSpaceId", "apiObjectKey", "headerRelationsLayout", "homepage",
		"migrationObjectContext", "orderId", "relationFormatIncludeTime"} {
		t.Run(key, func(t *testing.T) {
			original, err := bundle.GetRelation(domain.RelationKey(key))
			require.NoError(t, err)
			captured, err := currentBundledDefinition("property", key)
			require.NoError(t, err)
			roundTrip := new(model.Relation)
			require.NoError(t, proto.Unmarshal(captured.Protobuf(), roundTrip))
			require.True(t, proto.Equal(original, roundTrip), "actual compiled protobuf fields changed")
			require.Equal(t, "anytype.model.Relation", captured.ProtobufMessage())
			require.Equal(t, "_br"+key, roundTrip.Id)
			verifyCompiledJSONRoundTrip(t, captured, new(model.Relation), original)
			again, err := currentBundledDefinition("property", key)
			require.NoError(t, err)
			require.Equal(t, captured.Receipt(), again.Receipt())
			raw, view := captured.Protobuf(), captured.JSONView()
			raw[0] ^= 1
			view[0] ^= 1
			require.NotEqual(t, raw, captured.Protobuf())
			require.NotEqual(t, view, captured.JSONView())
		})
	}
	original, err := bundle.GetType(domain.TypeKey("page"))
	require.NoError(t, err)
	captured, err := currentBundledDefinition("type", "page")
	require.NoError(t, err)
	roundTrip := new(model.ObjectType)
	require.NoError(t, proto.Unmarshal(captured.Protobuf(), roundTrip))
	require.True(t, proto.Equal(original, roundTrip))
	require.Equal(t, "anytype.model.ObjectType", captured.ProtobufMessage())
	verifyCompiledJSONRoundTrip(t, captured, new(model.ObjectType), original)

	t.Run("absent-explicit-null-and-empty-default-presence", func(t *testing.T) {
		for _, defaultValue := range []*types.Value{
			nil,
			{Kind: &types.Value_NullValue{NullValue: types.NullValue_NULL_VALUE}},
			{Kind: &types.Value_StringValue{StringValue: ""}},
		} {
			value, err := bundle.GetRelation(bundle.RelationKeyName)
			require.NoError(t, err)
			value.DefaultValue = defaultValue
			captured, err := captureBundledDefinition("property", "name", value)
			require.NoError(t, err)
			verifyCompiledJSONRoundTrip(t, captured, new(model.Relation), value)
			var view struct{ Definition map[string]json.RawMessage }
			require.NoError(t, json.Unmarshal(captured.JSONView(), &view))
			_, present := view.Definition["defaultValue"]
			require.Equal(t, defaultValue != nil, present, "native unset and explicit null/default must remain distinct")
		}
	})

	t.Run("original-generated-structured-default-keeps-first-wire-and-full-values", func(t *testing.T) {
		value, err := bundle.GetRelation(bundle.RelationKeyName)
		require.NoError(t, err)
		value.DefaultValue = &types.Value{Kind: &types.Value_StructValue{StructValue: &types.Struct{Fields: map[string]*types.Value{
			"z": {Kind: &types.Value_StringValue{StringValue: "é — עברית"}},
			"a": {Kind: &types.Value_BoolValue{BoolValue: true}},
			"nested": {Kind: &types.Value_StructValue{StructValue: &types.Struct{Fields: map[string]*types.Value{
				"last":  {Kind: &types.Value_NumberValue{NumberValue: 7}},
				"first": {Kind: &types.Value_StringValue{StringValue: ""}},
			}}}},
		}}}}
		page := compiledControlRow("component-page", model.SmartBlockType_Page, "page", nil)
		resolver, err := NewCaptured("component-space", []CapturedRow{page})
		require.NoError(t, err)
		require.NoError(t, resolver.bundledDefinition("property", "name", value))
		originalWire := resolver.bundled["property:name"].Protobuf()
		for i := 0; i < 24; i++ {
			next, err := captureBundledDefinition("property", "name", value)
			require.NoError(t, err)
			verifyCompiledJSONRoundTrip(t, next, new(model.Relation), value)
			require.NoError(t, resolver.bundledDefinition("property", "name", value))
			require.Equal(t, originalWire, resolver.bundled["property:name"].Protobuf())
		}
		_, err = resolver.BundledDefinitions()
		require.ErrorIs(t, err, ErrCapturedResolver, "synthetic changed descriptor must not be admitted as the real compiled registry")
	})
}

func verifyCompiledJSONRoundTrip(t *testing.T, captured *CapturedBundledDefinition, output, original proto.Message) {
	t.Helper()
	var envelope struct {
		Contract, Kind, Key, ProtobufMessage, ProtobufSHA256 string
		ProtobufBytes                                        int
		Definition                                           json.RawMessage
	}
	require.NoError(t, json.Unmarshal(captured.JSONView(), &envelope))
	require.Equal(t, "pinkha-native-bundled-definition-json-v1", envelope.Contract)
	require.Equal(t, captured.Kind(), envelope.Kind)
	require.Equal(t, captured.Key(), envelope.Key)
	require.Equal(t, captured.ProtobufMessage(), envelope.ProtobufMessage)
	require.Equal(t, bundledDefinitionHash(captured.Protobuf()), envelope.ProtobufSHA256)
	require.Equal(t, len(captured.Protobuf()), envelope.ProtobufBytes)
	require.NoError(t, jsonpb.Unmarshal(bytes.NewReader(envelope.Definition), output))
	require.True(t, proto.Equal(original, output), "generated JSON did not preserve the actual native definition")
}

func TestCapturedBundledDefinitionReceiptsRefuseChangedOrAmbiguousIdentity(t *testing.T) {
	original, err := currentBundledDefinition("property", "name")
	require.NoError(t, err)
	good := original.Receipt()
	require.NoError(t, ValidateBundledDefinitionReceipts([]BundledDefinitionReceipt{good}))
	for _, modify := range []func(*BundledDefinitionReceipt){
		func(r *BundledDefinitionReceipt) { r.Kind = "object" },
		func(r *BundledDefinitionReceipt) { r.Key = "not-a-native-bundled-definition" },
		func(r *BundledDefinitionReceipt) { r.ProtobufMessage = "anytype.model.ObjectType" },
		func(r *BundledDefinitionReceipt) { r.ProtobufSHA256 = "" },
		func(r *BundledDefinitionReceipt) { r.JSONViewSHA256 = "" },
		func(r *BundledDefinitionReceipt) { r.ProtobufBytes++ },
		func(r *BundledDefinitionReceipt) { r.JSONViewBytes++ },
	} {
		changed := good
		modify(&changed)
		require.ErrorIs(t, ValidateBundledDefinitionReceipts([]BundledDefinitionReceipt{changed}), ErrCapturedResolver)
	}
	require.ErrorIs(t, ValidateBundledDefinitionReceipts([]BundledDefinitionReceipt{good, good}), ErrCapturedResolver)
	second, err := currentBundledDefinition("property", "description")
	require.NoError(t, err)
	require.ErrorIs(t, ValidateBundledDefinitionReceipts([]BundledDefinitionReceipt{good, second.Receipt()}), ErrCapturedResolver)
	require.NoError(t, ValidateBundledDefinitionReceipts([]BundledDefinitionReceipt{second.Receipt(), good}))
	changedWire := good
	changedWire.raw = append([]byte(nil), good.raw...)
	changedWire.raw[0] ^= 1
	require.ErrorIs(t, ValidateBundledDefinitionReceipts([]BundledDefinitionReceipt{changedWire}), ErrCapturedResolver)
	changedView := good
	changedView.view = append([]byte(nil), good.view...)
	changedView.view[0] ^= 1
	require.ErrorIs(t, ValidateBundledDefinitionReceipts([]BundledDefinitionReceipt{changedView}), ErrCapturedResolver)
}

func compiledControlRow(id string, kind model.SmartBlockType, key string, values map[domain.RelationKey]domain.Value) CapturedRow {
	details := domain.NewDetails()
	for field, value := range values {
		details.Set(field, value)
	}
	return CapturedRow{ID: id, Type: kind, UniqueKey: key, Snapshot: &model.SmartBlockSnapshotBase{Details: details.ToProto()}}
}

func TestCapturedBundledDefinitionFallbackRetainsCensusAndCapturedOverridePriority(t *testing.T) {
	page := compiledControlRow("component-page", model.SmartBlockType_Page, "page", nil)
	page.Snapshot.ObjectTypes = []string{domain.TypeKey("page").URL()}
	page.Snapshot.RelationLinks = []*model.RelationLink{{Key: "name", Format: model.RelationFormat_shorttext}}
	resolver, err := NewCaptured("component-space", []CapturedRow{page})
	require.NoError(t, err)
	captured, err := resolver.BundledDefinitions()
	require.NoError(t, err)
	require.Equal(t, []string{"property:name", "type:page"}, resolver.BundledDefinitionsUsed())
	require.Len(t, captured, 2)
	require.Equal(t, "name", captured[0].Key())
	captured[0].raw[0] ^= 1
	fresh, err := resolver.BundledDefinitions()
	require.NoError(t, err)
	require.NotEqual(t, captured[0].Protobuf(), fresh[0].Protobuf())

	actual, err := bundle.GetRelation(bundle.RelationKeyName)
	require.NoError(t, err)
	actual.Name = "changed native descriptor"
	require.ErrorIs(t, resolver.bundledDefinition("property", "name", actual), ErrCapturedResolver)
	unchanged, err := resolver.BundledDefinitions()
	require.NoError(t, err)
	require.Equal(t, fresh[0].Receipt(), unchanged[0].Receipt())

	page.Snapshot.ObjectTypes = nil
	override := compiledControlRow("captured-name", model.SmartBlockType_STRelation, "rel-name",
		map[domain.RelationKey]domain.Value{bundle.RelationKeyRelationKey: domain.String("name"),
			bundle.RelationKeyRelationFormat: domain.Int64(int64(model.RelationFormat_longtext)),
			bundle.RelationKeyName:           domain.String("captured override")})
	resolver, err = NewCaptured("component-space", []CapturedRow{page, override})
	require.NoError(t, err)
	relation, err := resolver.propertyByKey("name")
	require.NoError(t, err)
	require.Equal(t, "captured override", relation.Name)
	require.Equal(t, model.RelationFormat_longtext, relation.Format)
	require.Empty(t, resolver.BundledDefinitionsUsed())
	duplicate := override
	duplicate.ID = "second-captured-name"
	resolver, err = NewCaptured("component-space", []CapturedRow{page, override, duplicate})
	require.NoError(t, err)
	_, err = resolver.propertyByKey("name")
	require.ErrorIs(t, err, ErrCapturedResolver)
	require.Empty(t, resolver.BundledDefinitionsUsed(), "ambiguous captured identity must not use the compiled fallback")
	require.NotEmpty(t, resolver.Unmapped())
}
