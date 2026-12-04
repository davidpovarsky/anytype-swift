package managedtablecontract

import (
	"bytes"
	"math"
	"slices"
	"testing"

	"github.com/gogo/protobuf/proto"
	"github.com/gogo/protobuf/types"
	"github.com/stretchr/testify/require"
	"google.golang.org/protobuf/encoding/protowire"
	"google.golang.org/protobuf/reflect/protoreflect"

	"github.com/anyproto/anytype-heart/pb"
	"github.com/anyproto/anytype-heart/pkg/lib/bundle"
	"github.com/anyproto/anytype-heart/pkg/lib/pb/model"
)

// This is the original full Change/Snapshot model, including a real Page
// root, repeated native blocks, block fields, details and snapshot map entries.
// It is component coverage of the compatibility veto, not a signed-history or
// loaded-account fixture. The TableEditor test separately uses original State
// and RowSetHeader on a map-bearing Page/table with stable native identifiers.
func originalMapPageChange(t *testing.T) (*pb.Change, []byte) {
	t.Helper()
	fields := &types.Struct{Fields: map[string]*types.Value{
		"preserved": {Kind: &types.Value_StringValue{StringValue: "exact native field"}},
		"nested": {Kind: &types.Value_StructValue{StructValue: &types.Struct{Fields: map[string]*types.Value{
			"count": {Kind: &types.Value_NumberValue{NumberValue: 19}},
			"flag": {Kind: &types.Value_BoolValue{BoolValue: true}},
		}}}},
	}}
	change := &pb.Change{Timestamp: 1796332800, Version: 1,
		Snapshot: &pb.ChangeSnapshot{LogHeads: map[string]string{"native-a": "head-a", "native-b": "head-b"},
			Data: &model.SmartBlockSnapshotBase{
				Blocks: []*model.Block{
					{Id: "page", Fields: fields, ChildrenIds: []string{"body"}},
					{Id: "body", Fields: proto.Clone(fields).(*types.Struct), Content: &model.BlockContentOfText{Text: &model.BlockContentText{Text: "Original page \u05e9\u05dc\u05d5\u05dd \U0001f331"}}},
				},
				Details: &types.Struct{Fields: map[string]*types.Value{
					"name": {Kind: &types.Value_StringValue{StringValue: "Original Page"}},
					"description": {Kind: &types.Value_StringValue{StringValue: "retained detail"}},
				}},
				ObjectTypes: []string{string(bundle.TypeKeyPage)},
			},
		},
	}
	raw, err := proto.Marshal(change)
	require.NoError(t, err)
	return change, raw
}

type originalWireFixtureField struct { number protowire.Number; occurrence int }

// Test-only framing edits retain every other original byte. This does not
// produce an editor State or substitute for the production protobuf decoder.
func editOriginalWireFixture(t *testing.T, raw []byte, path []originalWireFixtureField, edit func([]byte) []byte) []byte {
	t.Helper()
	if len(path) == 0 { return edit(bytes.Clone(raw)) }
	var result []byte
	seen, changed := 0, false
	for len(raw) != 0 {
		number, kind, tag := protowire.ConsumeTag(raw)
		require.Positive(t, tag)
		n := protowire.ConsumeFieldValue(number, kind, raw[tag:])
		require.GreaterOrEqual(t, n, 0)
		frame := raw[:tag+n]
		if number == path[0].number {
			if seen == path[0].occurrence {
				require.Equal(t, protowire.BytesType, kind)
				body, count := protowire.ConsumeBytes(raw[tag:])
				require.Equal(t, n, count)
				replacement := editOriginalWireFixture(t, body, path[1:], edit)
				frame = protowire.AppendBytes(protowire.AppendTag(nil, number, kind), replacement)
				changed = true
			}
			seen++
		}
		result = append(result, frame...)
		raw = raw[tag+n:]
	}
	require.True(t, changed, "original field %d[%d] must exist", path[0].number, path[0].occurrence)
	return result
}

func originalFixtureFrames(t *testing.T, raw []byte) [][]byte {
	t.Helper()
	var frames [][]byte
	for len(raw) != 0 {
		number, kind, tag := protowire.ConsumeTag(raw)
		require.Positive(t, tag)
		n := protowire.ConsumeFieldValue(number, kind, raw[tag:])
		require.GreaterOrEqual(t, n, 0)
		frames = append(frames, bytes.Clone(raw[:tag+n]))
		raw = raw[tag+n:]
	}
	return frames
}

func TestOriginalFullChangeCompatibilityPreservesMapPageAndSignedBytes(t *testing.T) {
	want, raw := originalMapPageChange(t)
	retained := bytes.Clone(raw)
	// Reverse the two actual original details-map entries. Both wire orderings
	// represent the same original model; neither ordering is a new canonical
	// history. The retained input must not be replaced by re-marshaled bytes.
	reordered := editOriginalWireFixture(t, raw, []originalWireFixtureField{{4, 0}, {2, 0}, {2, 0}}, func(details []byte) []byte {
		frames := originalFixtureFrames(t, details)
		require.Len(t, frames, 2)
		slices.Reverse(frames)
		return bytes.Join(frames, nil)
	})
	require.NotEqual(t, raw, reordered)
	for _, input := range [][]byte{raw, reordered} {
		before := bytes.Clone(input)
		require.NoError(t, ValidateOriginalChangeWire(input))
		decoded := &pb.Change{}
		require.NoError(t, proto.Unmarshal(input, decoded))
		require.True(t, proto.Equal(want, decoded))
		require.NoError(t, RequireOriginalChangeCompatibility(input, decoded))
		require.Equal(t, before, input)
	}
	require.Equal(t, retained, raw)
}

func TestOriginalFullChangeRefusesLossyNestedWireBeforeDecode(t *testing.T) {
	_, original := originalMapPageChange(t)
	textPath := []originalWireFixtureField{{4, 0}, {2, 0}, {1, 1}, {14, 0}}
	detailsPath := []originalWireFixtureField{{4, 0}, {2, 0}, {2, 0}}
	mapEntryPath := append(slices.Clone(detailsPath), originalWireFixtureField{1, 0})
	varint := func(number protowire.Number, value uint64) []byte { return protowire.AppendVarint(protowire.AppendTag(nil, number, protowire.VarintType), value) }
	length := func(number protowire.Number, value []byte) []byte { return protowire.AppendBytes(protowire.AppendTag(nil, number, protowire.BytesType), value) }
	cases := []struct {
		name string
		path []originalWireFixtureField
		edit func(*testing.T, []byte) []byte
	}{
		{"duplicate-map-key", detailsPath, func(t *testing.T, b []byte) []byte { return append(b, originalFixtureFrames(t, b)[0]...) }},
		{"unknown-map-entry-field", mapEntryPath, func(t *testing.T, b []byte) []byte { return append(b, varint(99, 1)...) }},
		{"unknown-enum-in-repeated-block", textPath, func(t *testing.T, b []byte) []byte { return append(b, varint(2, 999)...) }},
		{"duplicate-singular", textPath, func(t *testing.T, b []byte) []byte { return append(b, length(1, []byte("second text"))...) }},
		{"duplicate-oneof", []originalWireFixtureField{{4, 0}, {2, 0}, {1, 1}}, func(t *testing.T, b []byte) []byte { return append(b, length(16, nil)...) }},
		{"wrong-wire-type", textPath, func(t *testing.T, b []byte) []byte { return append(b, length(2, []byte{0})...) }},
		{"nonboolean", textPath, func(t *testing.T, b []byte) []byte { return append(b, varint(4, 2)...) }},
		{"invalid-utf8", textPath, func(t *testing.T, b []byte) []byte { return append(b, length(5, []byte{0xff})...) }},
		{"noncanonical-varint", textPath, func(t *testing.T, b []byte) []byte { return append(append(b, protowire.AppendTag(nil, 4, protowire.VarintType)...), 0x80, 0) }},
		{"varint-overflow", textPath, func(t *testing.T, b []byte) []byte { return append(append(b, protowire.AppendTag(nil, 4, protowire.VarintType)...), bytes.Repeat([]byte{0xff}, 11)...) }},
		{"uint32-overflow", nil, func(t *testing.T, b []byte) []byte {
			// Use the original model with version absent so overflow, not a
			// duplicate existing version, is the first incompatible field.
			change := &pb.Change{}; require.NoError(t, proto.Unmarshal(b, change)); change.Version = 0
			raw, err := proto.Marshal(change); require.NoError(t, err)
			return append(raw, varint(8, uint64(1)<<32)...)
		}},
		{"unknown-nested-null-enum", append(slices.Clone(mapEntryPath), originalWireFixtureField{2, 0}), func(_ *testing.T, _ []byte) []byte { return varint(1, 7) }},
		{"nonfinite-native-number", append(slices.Clone(mapEntryPath), originalWireFixtureField{2, 0}), func(_ *testing.T, _ []byte) []byte { return protowire.AppendFixed64(protowire.AppendTag(nil, 2, protowire.Fixed64Type), math.Float64bits(math.Inf(1))) }},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			input := editOriginalWireFixture(t, original, tc.path, func(b []byte) []byte { return tc.edit(t, b) })
			retained := bytes.Clone(input)
			require.ErrorIs(t, ValidateOriginalChangeWire(input), ErrCompatibility)
			require.Equal(t, retained, input, "refusal must preserve the original raw bytes")
		})
	}
}

func TestOriginalDescriptorGuardKeepsNoSnapshotTagFourOmitted(t *testing.T) {
	files, err := originalCompatibilityFiles()
	require.NoError(t, err)
	full, err := files.FindDescriptorByName("anytype.Change")
	require.NoError(t, err)
	omitted, err := files.FindDescriptorByName("anytype.ChangeNoSnapshot")
	require.NoError(t, err)
	require.NotNil(t, full.(protoreflect.MessageDescriptor).Fields().ByNumber(4))
	require.Nil(t, omitted.(protoreflect.MessageDescriptor).Fields().ByNumber(4))
	// Gogo flattens the Go name; the original descriptor retains its nested
	// Object.ChangePayload name. A real Page root must reach that descriptor.
	root := &model.ObjectChangePayload{SmartBlockType: model.SmartBlockType_Page, Key: "preserved", Data: []byte{1, 2}}
	rootRaw, err := proto.Marshal(root)
	require.NoError(t, err)
	retainedRoot := bytes.Clone(rootRaw)
	require.NoError(t, ValidateOriginalRootPayload(rootRaw))
	require.Equal(t, retainedRoot, rootRaw)
	root.SmartBlockType = model.SmartBlockType(1 << 30)
	unknownRoot, err := proto.Marshal(root)
	require.NoError(t, err)
	require.ErrorIs(t, ValidateOriginalRootPayload(unknownRoot), ErrCompatibility)
	_, raw := originalMapPageChange(t)
	require.NoError(t, ValidateOriginalChangeWire(raw))
	// The application compatibility path intentionally uses only full Change.
	// Its omitted-tag sibling remains the original reduced read API; this
	// source neither copies an unknown buffer nor decodes history through it.
}
