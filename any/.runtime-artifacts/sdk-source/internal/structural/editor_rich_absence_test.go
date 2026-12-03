package structural

import (
	"bytes"
	"encoding/json"
	"reflect"
	"testing"
)

// This is reducer DATA coverage of the original per-field absence-guard form.
// Actual Store/native authority is covered by the separate rich lifecycle test.
// No reducer or old whole-row grammar is changed by the rich adapter.
func TestStructuralEditorRichAbsenceGuardsPreserveConcurrentOpaqueFields(t *testing.T) {
	base, _ := torahQuoteFixture(t)
	row := baseRow(t, base.Base, "c")
	makeGroup := func(field string, value []byte) Group {
		guard := wholeGuard(row)
		guard.Whole = false
		guard.Fields = append(guard.Fields, ExpectedField{Name: field})
		return Group{Epoch: base.Base.Activation, Kind: Edit, Guards: []Guard{guard}, Writes: []Write{{ID: row.ID, Field: field, Present: true, Value: bytes.Clone(value)}}}
	}
	for _, ids := range [][2]string{{"a-rich", "z-opaque"}, {"z-rich", "a-opaque"}} {
		rich := torahQuoteFixtureV2(t, base, makeGroup("style.new-known", []byte("2")), ids[0], []string{base.Base.Activation}, false)
		opaque := torahQuoteFixtureV2(t, base, makeGroup("future.concurrent", []byte{0, 255, 23}), ids[1], []string{base.Base.Activation}, false)
		var canonical []byte
		for _, nodes := range causalPermutations([]NativeCausalNode{rich, opaque}) {
			out := torahQuoteFixtureProjection(t, base, []string{rich.ChangeID, opaque.ChangeID}, nodes...)
			p := out.Editor.Checked.Projection
			outcome(t, p, rich.ChangeID, Applied, "")
			outcome(t, p, opaque.ChangeID, Applied, "")
			got := projectedRow(t, p, row.ID)
			for name, field := range row.Fields {
				if !reflect.DeepEqual(field, got.Fields[name]) {
					t.Fatalf("captured opaque bytes/writer changed: %s", name)
				}
			}
			if !bytes.Equal(got.Fields["future.concurrent"].Value, []byte{0, 255, 23}) || got.Fields["future.concurrent"].Writer != opaque.ChangeID || string(got.Fields["style.new-known"].Value) != "2" || got.Fields["style.new-known"].Writer != rich.ChangeID {
				t.Fatal("concurrent absent leaves were lost or rebound")
			}
			wire, err := json.Marshal(out)
			if err != nil {
				t.Fatal(err)
			}
			if canonical != nil && !bytes.Equal(canonical, wire) {
				t.Fatal("delivery order changed the complete projection")
			}
			canonical = wire
		}
	}
	// A concurrent writer of the SAME previously absent leaf does not become
	// an unconditional overwrite: only the first matching absence can apply.
	a := torahQuoteFixtureV2(t, base, makeGroup("style.new-known", []byte("2")), "a-rich", []string{base.Base.Activation}, false)
	b := torahQuoteFixtureV2(t, base, makeGroup("style.new-known", []byte("3")), "b-collision", []string{base.Base.Activation}, false)
	for _, nodes := range causalPermutations([]NativeCausalNode{a, b}) {
		out := torahQuoteFixtureProjection(t, base, []string{a.ChangeID, b.ChangeID}, nodes...)
		p := out.Editor.Checked.Projection
		outcome(t, p, a.ChangeID, Applied, "")
		outcome(t, p, b.ChangeID, Conflict, Precondition)
		if string(projectedRow(t, p, row.ID).Fields["style.new-known"].Value) != "2" {
			t.Fatal("absence collision overwrote the first accepted value")
		}
	}
}
