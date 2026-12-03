package object

import (
	"bytes"
	"encoding/json"
	"errors"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/stretchr/testify/require"
	"strings"
	"testing"
)

func TestStructuralEditorTableIntentAndGuards(t *testing.T) {
	limits := structural.DefaultLimits()
	old := "| e\u0301 | 🌱 |\r\n|:---|---:|\r\n| a | b |\r\n"
	next := "| é | 🌱 |\r\n|:---|---:|\r\n| changed | b |\r\n"
	op := structural.CompleteTableOperation{Kind: "replace-source", BlockID: "table", SourceMarkdown: old, ReplacementMarkdown: next}
	owned, intent, err := OwnStructuralEditorTableOperation(op)
	require.NoError(t, err)
	decoded, err := structuralTableIntentOperation(intent)
	require.NoError(t, err)
	require.Equal(t, owned, decoded)
	_, err = structuralTableIntentOperation(bytes.Replace(intent, []byte(`"Kind"`), []byte(`"unknown"`), 1))
	require.Error(t, err)
	for _, invalid := range []string{strings.Repeat("x", 65536), string([]byte{0xff}), "| [x](pinkha-anchor://v1/x/y/z) |"} {
		bad := op
		bad.ReplacementMarkdown = invalid
		_, _, err = OwnStructuralEditorTableOperation(bad)
		require.Error(t, err, "raw and encoded byte bounds and reserved markers are native constraints")
	}
	text, err := structuralRichString(old, limits)
	require.NoError(t, err)
	opaque, err := structuralRichString("unknown e\u0301", limits)
	require.NoError(t, err)
	row := structural.Row{ID: "table", OriginID: "table", BirthCID: "seed", StateWriter: "seed", Active: true,
		Fields: map[string]structural.Field{structuralRichField("value", "text"): {Present: true, Value: text, Writer: "seed"},
			structuralRichField("value", "future-key"): {Present: true, Value: opaque, Writer: "unknown-writer"}}}
	data := &structuralEditorLifecycleData{materialization: &structuralEditorMaterialization{blocks: []structuralNativeEditorBlock{{ID: "table", Type: "table", Text: structuralEditorInline{Raw: old}}}}}
	data.fold.Checked.FinalStateAccepted = true
	data.fold.Checked.Projection.Rows = []structural.Row{row}
	before, err := json.Marshal(data.fold.Checked.Projection.Rows)
	require.NoError(t, err)
	calls := []string{}
	validator := func(source string) error { calls = append(calls, source); return nil } // DATA test; actual Store uses the original ANY parser.
	group, err := structuralTableGroup(data, nil, "epoch", op, validator, limits)
	require.NoError(t, err)
	require.Equal(t, []string{old, next}, calls)
	require.Len(t, group.Writes, 1)
	require.Len(t, group.Guards, 1)
	require.True(t, group.Guards[0].Whole)
	require.Len(t, group.Guards[0].Fields, 2)
	replacement, err := structuralRichString(next, limits)
	require.NoError(t, err)
	require.Equal(t, replacement, group.Writes[0].Value)
	after, err := json.Marshal(data.fold.Checked.Projection.Rows)
	require.NoError(t, err)
	require.Equal(t, before, after, "native capture must not modify the current opaque cells")
	_, err = structuralTableGroup(data, nil, "epoch", op, nil, limits)
	require.Error(t, err)
	_, err = structuralTableGroup(data, nil, "epoch", op, func(string) error { return errors.New("original parser refuses") }, limits)
	require.ErrorContains(t, err, "original parser refuses")
	bad := op
	bad.SourceMarkdown += "x"
	_, err = structuralTableGroup(data, nil, "epoch", bad, validator, limits)
	require.Error(t, err)
	data.materialization.blocks = append(data.materialization.blocks, structuralNativeEditorBlock{ID: "cell", Type: "paragraph", ParentID: "table"})
	_, err = structuralTableGroup(data, nil, "epoch", op, validator, limits)
	require.Error(t, err, "a Heart/cell topology may not be flattened")
	data.materialization.blocks = data.materialization.blocks[:1]
	data.materialization.blocks[0].Type = "future-table"
	_, err = structuralTableGroup(data, nil, "epoch", op, validator, limits)
	require.Error(t, err)
	data.materialization.blocks[0].Type = "table"
	data.materialization.blocks[0].ParentID = "quote"
	data.materialization.blocks = append(data.materialization.blocks, structuralNativeEditorBlock{ID: "quote", Type: "quote"})
	data.fold.Checked.Projection.Rows = append(data.fold.Checked.Projection.Rows, structural.Row{ID: "quote", OriginID: "quote", BirthCID: "quote-cid", Active: true})
	_, err = structuralTableGroup(data, []structural.TorahQuoteEffect{{FinalBlockID: "quote", ChangeID: "quote-cid", CurrentTargetState: structural.TorahQuoteTargetActive}}, "epoch", op, validator, limits)
	require.Error(t, err, "an effect-owned ancestor protects descendants as well as its own row")
}
