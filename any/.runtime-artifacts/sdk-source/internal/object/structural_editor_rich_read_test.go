package object

import (
	"bytes"
	"encoding/json"
	"strings"
	"testing"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/stretchr/testify/require"
)

func richReadStyleFixture(t *testing.T, kind string, style *anyenc.Value) []byte {
	t.Helper()
	a := &anyenc.Arena{}
	row := a.NewObject()
	row.Set("id", a.NewString("rich-read-row"))
	row.Set("type", a.NewString(kind))
	row.Set("text", a.NewString("שָׁלוֹם **raw** e\u0301 🌱"))
	row.Set("unknownBinary", a.NewBinary([]byte{0, 255, 7}))
	unknown := a.NewObject()
	unknown.Set("retain", a.NewString("opaque e\u0301"))
	row.Set("unknownObject", unknown)
	if style != nil {
		row.Set("style", style)
	}
	raw, err := crdt.CanonicalStructuralSeedValue(row, crdt.DefaultStructuralSeedLimits())
	require.NoError(t, err)
	return raw
}

func TestStructuralEditorRichReadTypedProjection(t *testing.T) {
	for _, test := range []struct{ name, kind, style string }{
		{"heading", "heading", `{"level":3,"pinkhaWritingDirection":"rightToLeft","pinkhaTextAlignment":"right","pinkhaAlignmentWasExplicit":true}`},
		{"list", "list_item", `{"ordered":true,"number":17}`},
		{"check", "check_list_item", `{"checked":false}`},
		{"code", "code", `{"lang":"go"}`},
		{"paragraph", "paragraph", `{"pinkhaTextAlignment":"justified"}`},
		{"quote", "quote", `{"pinkhaWritingDirection":"natural"}`},
		{"divider", "divider", `{"pinkhaAlignmentWasExplicit":false}`},
		{"maximumNumber", "list_item", `{"ordered":false,"number":2147483647}`},
		{"largeIntegerExponent", "list_item", `{"number":1000000}`},
	} {
		t.Run(test.name, func(t *testing.T) {
			raw := richReadStyleFixture(t, test.kind, anyenc.MustParseJson(test.style))
			before := bytes.Clone(raw)
			digest := structuralHistoryDigest(raw)
			style, supported, err := ProjectStructuralEditorRichStyle("rich-read-row", test.kind, digest, raw)
			require.NoError(t, err)
			require.True(t, supported)
			require.JSONEq(t, test.style, string(style))
			var expected, actual map[string]json.RawMessage
			require.NoError(t, json.Unmarshal([]byte(test.style), &expected))
			require.NoError(t, json.Unmarshal(style, &actual))
			for _, key := range []string{"level", "number"} {
				if value, present := expected[key]; present {
					require.Equal(t, string(value), string(actual[key]), "typed integers use exact decimal JSON")
				}
			}
			require.LessOrEqual(t, len(style), 1024)
			style[0] ^= 1
			require.Equal(t, before, raw, "typed display storage cannot alias native source bytes")
			require.Equal(t, digest, structuralHistoryDigest(raw))
		})
	}
	for _, kind := range []string{"paragraph", "heading", "list_item", "check_list_item", "quote", "code", "divider"} {
		for _, style := range []*anyenc.Value{nil, (&anyenc.Arena{}).NewObject()} {
			raw := richReadStyleFixture(t, kind, style)
			got, supported, err := ProjectStructuralEditorRichStyle("rich-read-row", kind, structuralHistoryDigest(raw), raw)
			require.NoError(t, err)
			require.True(t, supported)
			require.Equal(t, "{}", string(got), "no invented defaults for absent known style values")
		}
	}
	for _, test := range []struct{ name, kind, style string }{
		{"unknownNested", "heading", `{"level":3,"future":{"private":"retain"}}`},
		{"incompatibleKnownKey", "paragraph", `{"level":3}`},
		{"headingZero", "heading", `{"level":0}`},
		{"headingSeven", "heading", `{"level":7}`},
		{"headingFraction", "heading", `{"level":1.5}`},
		{"headingString", "heading", `{"level":"3"}`},
		{"numberOverRange", "list_item", `{"number":2147483648}`},
		{"orderedNumber", "list_item", `{"ordered":1}`},
		{"nullChecked", "check_list_item", `{"checked":null}`},
		{"unknownDirection", "paragraph", `{"pinkhaWritingDirection":"rtl"}`},
		{"unknownAlignment", "paragraph", `{"pinkhaTextAlignment":"start"}`},
		{"languageNUL", "code", `{"lang":"a\u0000b"}`},
		{"languageOverBound", "code", `{"lang":"` + strings.Repeat("א", 33) + `"}`},
		{"unsupportedKind", "table", `{}`},
		{"nonObjectStyle", "paragraph", `"opaque"`},
	} {
		t.Run(test.name, func(t *testing.T) {
			raw := richReadStyleFixture(t, test.kind, anyenc.MustParseJson(test.style))
			before := bytes.Clone(raw)
			got, supported, err := ProjectStructuralEditorRichStyle("rich-read-row", test.kind, structuralHistoryDigest(raw), raw)
			require.NoError(t, err)
			require.False(t, supported)
			require.Nil(t, got, "unknown whole style must never leak a supported partial subset")
			require.Equal(t, before, raw)
		})
	}
	a := &anyenc.Arena{}
	opaque := a.NewObject()
	opaque.Set("level", a.NewNumberInt(3))
	opaque.Set("future", a.NewBinary([]byte{0, 255, 7}))
	raw := richReadStyleFixture(t, "heading", opaque)
	before := bytes.Clone(raw)
	got, supported, err := ProjectStructuralEditorRichStyle("rich-read-row", "heading", structuralHistoryDigest(raw), raw)
	require.NoError(t, err)
	require.False(t, supported)
	require.Nil(t, got)
	require.Equal(t, before, raw)
	legacy, err := structuralEditorParagraphStyleForRead(structuralProjectedEditorContent{ID: "rich-read-row", CanonicalContent: raw, ContentSHA256: structuralHistoryDigest(raw)})
	require.NoError(t, err)
	require.Nil(t, legacy, "the original strict paragraph-style grammar remains unchanged")
}

func TestStructuralEditorRichReadCorruptionIsError(t *testing.T) {
	for _, name := range []string{"digest", "identity", "type", "codec", "trailing", "rowBound"} {
		t.Run(name, func(t *testing.T) {
			raw := richReadStyleFixture(t, "heading", anyenc.MustParseJson(`{"level":3}`))
			id, kind, digest := "rich-read-row", "heading", structuralHistoryDigest(raw)
			switch name {
			case "digest":
				digest = strings.Repeat("0", 64)
			case "identity":
				id = "other-row"
			case "type":
				kind = "paragraph"
			case "codec":
				raw = raw[:len(raw)-1]
				digest = structuralHistoryDigest(raw)
			case "trailing":
				raw = append(raw, 0)
				digest = structuralHistoryDigest(raw)
			case "rowBound":
				raw = bytes.Repeat([]byte{byte(anyenc.TypeObject)}, crdt.DefaultStructuralSeedLimits().RowBytes+1)
				digest = structuralHistoryDigest(raw)
			}
			style, supported, err := ProjectStructuralEditorRichStyle(id, kind, digest, raw)
			require.Error(t, err)
			require.Nil(t, style)
			require.False(t, supported)
		})
	}
	// A supported result is a plain JSON object, not raw anyenc or a default.
	raw := richReadStyleFixture(t, "heading", anyenc.MustParseJson(`{"level":6}`))
	style, supported, err := ProjectStructuralEditorRichStyle("rich-read-row", "heading", structuralHistoryDigest(raw), raw)
	require.NoError(t, err)
	require.True(t, supported)
	var typed map[string]json.RawMessage
	require.NoError(t, json.Unmarshal(style, &typed))
	require.Equal(t, json.RawMessage("6"), typed["level"])
}
