package object

import (
	"bytes"
	"encoding/json"
	"strings"
	"testing"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/stretchr/testify/require"
)

func structuralStyleContentFixture(t *testing.T, style *anyenc.Value) structuralProjectedEditorContent {
	t.Helper()
	a := &anyenc.Arena{}
	row := a.NewObject()
	row.Set("id", a.NewString("original-row"))
	row.Set("type", a.NewString("paragraph"))
	row.Set("text", a.NewString("שָׁלוֹם 🌱"))
	nav := a.NewObject()
	nav.Set("parentId", a.NewString(""))
	nav.Set("pos", a.NewString("m"))
	row.Set("nav", nav)
	row.Set("unknownFuture", a.NewBinary([]byte{0, 255, 7}))
	if style != nil {
		row.Set("style", style)
	}
	raw, err := crdt.CanonicalStructuralSeedValue(row, crdt.DefaultStructuralSeedLimits())
	require.NoError(t, err)
	return structuralProjectedEditorContent{ID: "original-row", CanonicalContent: raw,
		ContentSHA256: structuralHistoryDigest(raw)}
}

func TestStructuralParagraphStyleDisplayProjectionBoundsAndCorruption(t *testing.T) {
	a := &anyenc.Arena{}
	known := a.NewObject()
	known.Set("pinkhaWritingDirection", a.NewString("rightToLeft"))
	known.Set("pinkhaTextAlignment", a.NewString("right"))
	known.Set("pinkhaAlignmentWasExplicit", a.NewTrue())
	unknown := a.NewObject()
	unknown.Set("pinkhaTextAlignment", a.NewString("right"))
	unknown.Set("future", a.NewBinary([]byte{0, 255, 7}))
	escaped := a.NewObject()
	escaped.Set("pinkhaWritingDirection", a.NewString(strings.Repeat("\x00", 64)))
	escaped.Set("pinkhaTextAlignment", a.NewString(strings.Repeat("\x01", 64)))
	escaped.Set("pinkhaAlignmentWasExplicit", a.NewFalse())
	utf8Limit := a.NewObject()
	utf8Limit.Set("pinkhaWritingDirection", a.NewString(strings.Repeat("א", 32)))
	oversize := a.NewObject()
	oversize.Set("pinkhaWritingDirection", a.NewString(strings.Repeat("א", 33)))
	invalidUTF8 := a.NewObject()
	invalidUTF8.Set("pinkhaWritingDirection", a.NewString(string([]byte{0xff})))
	wrongType := a.NewObject()
	wrongType.Set("pinkhaAlignmentWasExplicit", a.NewNumberInt(1))
	four := a.NewObject()
	four.Set("pinkhaWritingDirection", a.NewString("natural"))
	four.Set("pinkhaTextAlignment", a.NewString("left"))
	four.Set("pinkhaAlignmentWasExplicit", a.NewTrue())
	four.Set("future", a.NewTrue())
	for _, test := range []struct {
		name      string
		style     *anyenc.Value
		available bool
	}{
		{"absent", nil, true}, {"empty", a.NewObject(), true}, {"rtl", known, true},
		{"escaped64", escaped, true}, {"utf8Exactly64", utf8Limit, true},
		{"unknownEntireStyle", unknown, false}, {"utf8Over64", oversize, false},
		{"invalidUTF8", invalidUTF8, false}, {"wrongKnownType", wrongType, false},
		{"fourKeys", four, false},
	} {
		t.Run(test.name, func(t *testing.T) {
			row := structuralStyleContentFixture(t, test.style)
			before, digest := bytes.Clone(row.CanonicalContent), row.ContentSHA256
			got, err := structuralEditorParagraphStyleForRead(row)
			require.NoError(t, err)
			require.Equal(t, test.available, got != nil)
			if test.available {
				require.True(t, json.Valid(got))
				require.LessOrEqual(t, len(got), 1024)
				var object map[string]json.RawMessage
				require.NoError(t, json.Unmarshal(got, &object))
				require.NotNil(t, object)
				if test.style == nil {
					require.Equal(t, "{}", string(got))
				}
				got[0] ^= 1
			}
			require.Equal(t, before, row.CanonicalContent)
			require.Equal(t, digest, row.ContentSHA256)
		})
	}
	// Mutate only this negative DATA fixture's encoded key, keeping the
	// original parser/codec. Duplicate keys must not become a reduced object.
	duplicate := structuralStyleContentFixture(t, known)
	duplicate.CanonicalContent = bytes.Replace(duplicate.CanonicalContent,
		[]byte("pinkhaWritingDirection\x00"), []byte("pinkhaTextAlignment\x00"), 1)
	duplicate.ContentSHA256 = structuralHistoryDigest(duplicate.CanonicalContent)
	got, err := structuralEditorParagraphStyleForRead(duplicate)
	require.NoError(t, err)
	require.Nil(t, got)

	for _, name := range []string{"digest", "codec", "identity", "nonobjectStyle", "rowBound"} {
		t.Run(name, func(t *testing.T) {
			row := structuralStyleContentFixture(t, known)
			switch name {
			case "digest":
				row.ContentSHA256 = strings.Repeat("0", 64)
			case "codec":
				row.CanonicalContent = row.CanonicalContent[:len(row.CanonicalContent)-1]
				row.ContentSHA256 = structuralHistoryDigest(row.CanonicalContent)
			case "identity":
				row.ID = "different-row"
			case "nonobjectStyle":
				row = structuralStyleContentFixture(t, a.NewString("not-an-object"))
			case "rowBound":
				row.CanonicalContent = bytes.Repeat([]byte{byte(anyenc.TypeObject)}, crdt.DefaultStructuralSeedLimits().RowBytes+1)
				row.ContentSHA256 = structuralHistoryDigest(row.CanonicalContent)
			}
			value, failure := structuralEditorParagraphStyleForRead(row)
			require.Error(t, failure, "corrupt canonical data must not become display-unavailable")
			require.Nil(t, value)
		})
	}
}

// Uses the original real signed/encrypted tree, ACL, native journal and fixed
// projection. The inherited fixture's editor is its explicit DefaultHandler
// clone; this is current-read DATA acceptance, not a feature/UI grant.
func TestStructuralParagraphStyleReadUsesCurrentNativeContent(t *testing.T) {
	f := newActivationNativeFixture(t, true)
	style := anyenc.MustParseJson(`{"pinkhaWritingDirection":"rightToLeft","pinkhaTextAlignment":"right","pinkhaAlignmentWasExplicit":true}`)
	written, err := f.obj.LocalWriteCurrentWriter(f.ctx, crdt.Change{
		Dataset: "editor_blocks", DataVersion: "editor_blocks-v1",
		Records: []crdt.RecordChange{{Id: f.seedRecordID, Ops: []crdt.Op{{
			Type: crdt.OpSet, Path: []string{"style"}, Payload: style,
		}}}},
	})
	require.NoError(t, err)
	require.Empty(t, written.Rejections)
	ordinary := editorEpochNativeRows(t, f)
	seedRequest := f.request(t, "style-read-seed")
	_ = activationNativePrepared(t, f, seedRequest)
	seed, err := f.obj.CommitStructuralActivationRecord(f.ctx, f.journal, seedRequest)
	require.NoError(t, err)
	require.NoError(t, f.obj.ColdRestore(f.ctx))
	binding := seedRequest.Binding
	binding.OperationID = migrationintent.Digest([]byte("style-read-epoch"))
	epochRequest := StructuralEditorEpochRequest{Binding: binding,
		SeedActivationCID: seed.ChangeID, ExpectedSeedSHA256: seed.SeedSHA256,
		HistoryLimits: DefaultStructuralHistoryLimits(), SeedLimits: crdt.DefaultStructuralSeedLimits(),
		Limits: structural.DefaultLimits()}
	epochReceipt := editorEpochNativeCommit(t, f, epochRequest)
	first := editorEpochNativeRead(t, f, epochReceipt.ChangeID)
	require.Len(t, first.Blocks, 1)
	require.Equal(t, structuralEditorParagraphStyleContract, first.Blocks[0].StyleProjectionContract)
	require.JSONEq(t, `{"pinkhaWritingDirection":"rightToLeft","pinkhaTextAlignment":"right","pinkhaAlignmentWasExplicit":true}`, string(first.Blocks[0].Style))
	canonical, digest := bytes.Clone(first.Blocks[0].CanonicalContent), first.Blocks[0].ContentSHA256
	frontier, projection := append([]string(nil), first.NativeFrontier...), first.ProjectionSHA256
	appends := f.storage.appends
	first.Blocks[0].Style[0] ^= 1
	again := editorEpochNativeRead(t, f, epochReceipt.ChangeID)
	require.Equal(t, canonical, again.Blocks[0].CanonicalContent)
	require.Equal(t, digest, again.Blocks[0].ContentSHA256)
	require.Equal(t, frontier, again.NativeFrontier)
	require.Equal(t, projection, again.ProjectionSHA256)
	require.Equal(t, appends, f.storage.appends)
	require.JSONEq(t, `{"pinkhaWritingDirection":"rightToLeft","pinkhaTextAlignment":"right","pinkhaAlignmentWasExplicit":true}`, string(again.Blocks[0].Style))

	// A real original prepared group changes only the existing style cell.
	// Publication must decode the current canonical row, not its initial seed.
	_, data := editorGroupNativeData(t, f, epochReceipt.ChangeID)
	row := structuralMaterializeRow(t, data.fold.Checked.Projection.Rows, f.seedRecordID)
	identity := f.journal.Identity()
	field, err := structuralSeedCellName("value", []string{"style", "pinkhaTextAlignment"})
	require.NoError(t, err)
	request := StructuralEditorGroupRequest{
		Binding: migrationintent.StructuralEditorGroupBinding{StoreID: identity.StoreID,
			AccountID: identity.AccountID, SpaceID: identity.SpaceID, ObjectID: f.obj.Id(),
			OperationID: migrationintent.Digest([]byte("style-read-current-alignment"))},
		EpochCID: epochReceipt.ChangeID, SeedActivationCID: seed.ChangeID, ExpectedSeedSHA256: seed.SeedSHA256,
		ExpectedProjectionSHA256: again.ProjectionSHA256, ExpectedNativeParents: append([]string(nil), again.NativeFrontier...),
		Group: structural.Group{Epoch: epochReceipt.ChangeID, Kind: structural.Edit,
			Guards: []structural.Guard{structuralMaterializeGuard(row)},
			Writes: []structural.Write{{ID: row.ID, Field: field, Present: true,
				Value: structuralMaterializeString(t, "center")}}},
		HistoryLimits: epochRequest.HistoryLimits, SeedLimits: epochRequest.SeedLimits, Limits: epochRequest.Limits,
	}
	prepared := editorPreparedGroupPrepare(t, f, request)
	stored, err := f.obj.CommitStructuralEditorGroup(f.ctx, f.journal, request)
	require.NoError(t, err)
	require.Equal(t, prepared.ChangeID, stored.ChangeID)
	require.True(t, stored.NativeRecordObserved)
	require.False(t, stored.ProjectionQualified)
	current := editorEpochNativeRead(t, f, epochReceipt.ChangeID)
	require.JSONEq(t, `{"pinkhaWritingDirection":"rightToLeft","pinkhaTextAlignment":"center","pinkhaAlignmentWasExplicit":true}`, string(current.Blocks[0].Style))
	require.NotEqual(t, digest, current.Blocks[0].ContentSHA256)
	require.NotEqual(t, projection, current.ProjectionSHA256)
	require.Equal(t, again.Blocks[0].RawText, current.Blocks[0].RawText)
	require.Equal(t, ordinary, editorEpochNativeRows(t, f), "display publication never replaces ordinary native seed rows")
	value, err := (&anyenc.Parser{}).Parse(current.Blocks[0].CanonicalContent)
	require.NoError(t, err)
	require.Equal(t, "center", value.GetString("style", "pinkhaTextAlignment"))
	require.True(t, value.GetBool("unknownFixtureField", "retain"))
	require.Equal(t, appends+1, f.storage.appends)
}
