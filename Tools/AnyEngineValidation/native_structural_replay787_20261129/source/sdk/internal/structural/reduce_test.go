package structural

import (
	"bytes"
	"encoding/base64"
	"encoding/json"
	"errors"
	"reflect"
	"testing"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
)

// These are deterministic component fixtures, not signatures, account grants,
// native capture receipts, database commits, or current-editor certification.
// The envelopes exercise real crdt.Change/ResolveRecordIds, while the native
// authentication and editor topology/Unicode adapters remain unregistered.
func fixture() Checkpoint {
	scope := Scope{"fixture-space", "fixture-object", "editor"}
	marker := "pinkha-anchor://v1/" +
		base64.RawURLEncoding.EncodeToString([]byte(scope.SpaceID)) + "/" +
		base64.RawURLEncoding.EncodeToString([]byte(scope.ObjectID)) +
		"/11111111-2222-3333-4444-555555555555"
	rows := make([]Row, 0, 3)
	for _, id := range []string{"a", "b", "c"} {
		rows = append(rows, Row{ID: id, OriginID: id, BirthCID: "seed", StateWriter: "seed",
			Active: true, Fields: map[string]Field{
				"text": {true, []byte(id), "seed"},
				"style": {true, []byte("plain"), "seed"},
				"future.opaque": {true, []byte{0, 255, 17}, "seed"},
			}})
	}
	return Checkpoint{Scope: scope, Activation: "activation", Ancestors: []string{"seed", "activation"},
		Rows: rows, Bindings: []Binding{{marker, "seed", []string{"a", "b"}}}}
}

func baseRow(t *testing.T, b Checkpoint, id string) Row {
	t.Helper()
	for _, r := range b.Rows { if r.ID == id { return cloneRow(r) } }
	t.Fatalf("missing fixture row %s", id)
	return Row{}
}

func projectedRow(t *testing.T, p Projection, id string) Row {
	t.Helper()
	for _, r := range p.Rows { if r.ID == id { return cloneRow(r) } }
	t.Fatalf("missing projected row %s", id)
	return Row{}
}

func projectedBinding(t *testing.T, p Projection, marker string) Binding {
	t.Helper()
	for _, b := range p.Bindings { if b.Marker == marker { return cloneBinding(b) } }
	t.Fatalf("missing binding %s", marker)
	return Binding{}
}

func partial(r Row, name string) Guard {
	f := r.Fields[name]
	return Guard{ID: r.ID, StateWriter: r.StateWriter,
		Fields: []ExpectedField{{name, f.Writer, f.Present, bytes.Clone(f.Value)}}}
}

func edit(b Checkpoint, r Row, field string, value []byte) Group {
	return Group{Epoch: b.Activation, Kind: Edit, Guards: []Guard{partial(r, field)},
		Writes: []Write{{r.ID, field, true, bytes.Clone(value)}}}
}

func merge(t *testing.T, b Checkpoint) Group {
	t.Helper()
	a, br := baseRow(t, b, "a"), baseRow(t, b, "b")
	return Group{Epoch: b.Activation, Kind: Structural,
		Guards: []Guard{wholeGuard(a), wholeGuard(br)},
		Writes: []Write{{"a", "text", true, []byte("ab")}},
		Consumes: []string{"b"},
		Moves: []Move{{Marker: b.Bindings[0].Marker, BeforeWriter: "seed",
			Before: []string{"a", "b"}, After: []Target{{ID: "a"}}}}}
}

func values(r Row) []Value {
	var out []Value
	for _, name := range sortedKeys(r.Fields) {
		f := r.Fields[name]
		out = append(out, Value{name, f.Present, bytes.Clone(f.Value)})
	}
	return out
}

func split(t *testing.T, b Checkpoint) Group {
	t.Helper()
	a, br := baseRow(t, b, "a"), baseRow(t, b, "b")
	left, right := cloneRow(a), cloneRow(a)
	left.Fields["text"] = Field{true, []byte("left"), "seed"}
	right.Fields["text"] = Field{true, []byte("right"), "seed"}
	zero, one := 0, 1
	return Group{Epoch: b.Activation, Kind: Structural,
		Guards: []Guard{wholeGuard(a), wholeGuard(br)}, Consumes: []string{"a"},
		Births: []Birth{{Fields: values(left)}, {Fields: values(right)}},
		Moves: []Move{{Marker: b.Bindings[0].Marker, BeforeWriter: "seed",
			Before: []string{"a", "b"},
			After: []Target{{Birth: &zero}, {Birth: &one}, {ID: "b"}}}}}
}

func native(t *testing.T, b Checkpoint, id string, parents []string, group Group) crdt.Change {
	t.Helper()
	records, err := EncodeRecords(b.Scope, group, DefaultLimits())
	if err != nil { t.Fatalf("fixture payload construction: %v", err) }
	return crdt.Change{SpaceId: b.Scope.SpaceID, ObjectId: b.Scope.ObjectID, Dataset: b.Scope.Dataset,
		ChangeId: id, PrevIds: parents, VersionId: crdt.VersionId("local-" + id),
		Creator: "fixture-author", ACLHeadId: "fixture-acl", DataVersion: DataVersion, Records: records}
}

func legacy(b Checkpoint, id string, parents []string, record string, deleting bool) crdt.Change {
	var arena anyenc.Arena
	op := crdt.Op{Type: crdt.OpSet, Path: []string{"text"}, Payload: arena.NewString("legacy")}
	if deleting { op = crdt.Op{Type: crdt.OpDelete} }
	return crdt.Change{SpaceId: b.Scope.SpaceID, ObjectId: b.Scope.ObjectID, Dataset: b.Scope.Dataset,
		ChangeId: id, PrevIds: parents, VersionId: "local-legacy",
		Creator: "fixture-author", ACLHeadId: "fixture-acl", DataVersion: "editor_blocks-v1",
		Records: []crdt.RecordChange{{Id: record, Ops: []crdt.Op{op}}}}
}

func project(t *testing.T, b Checkpoint, changes ...crdt.Change) Projection {
	t.Helper()
	p, err := Project(b, changes, DefaultLimits())
	if err != nil { t.Fatalf("project: %v", err) }
	if !p.Provisional { t.Fatal("component must not certify final global acceptance") }
	return p
}

func outcome(t *testing.T, p Projection, id string, status Status, code Code) {
	t.Helper()
	for _, o := range p.Outcomes {
		if o.ChangeID == id {
			if o.Status != status || o.Code != code {
				t.Fatalf("%s outcome = %#v, want %s/%s", id, o, status, code)
			}
			return
		}
	}
	t.Fatalf("missing outcome %s", id)
}

func comparable(p Projection) []byte {
	raw, err := json.Marshal(struct {
		Rows []Row
		Bindings []Binding
		Unavailable, Permanent, Frontier []string
		Outcomes []Outcome
		Provisional bool
	}{p.Rows, p.Bindings, p.UnavailableMarkers, p.PermanentIDs, p.Frontier, p.Outcomes, p.Provisional})
	if err != nil { panic(err) }
	return raw
}

func permutations(in []crdt.Change) [][]crdt.Change {
	var out [][]crdt.Change
	var visit func(int)
	work := append([]crdt.Change(nil), in...)
	visit = func(at int) {
		if at == len(work) { out = append(out, append([]crdt.Change(nil), work...)); return }
		for i := at; i < len(work); i++ {
			work[at], work[i] = work[i], work[at]
			visit(at+1)
			work[at], work[i] = work[i], work[at]
		}
	}
	visit(0)
	return out
}

func requireSame(t *testing.T, a, b Projection) {
	t.Helper()
	if !bytes.Equal(comparable(a), comparable(b)) {
		t.Fatalf("different complete projections:\n%s\n%s", comparable(a), comparable(b))
	}
}

func TestNativeEnvelopeAndBirthVector(t *testing.T) {
	b := fixture()
	ch := native(t, b, "split-native-cid", []string{b.Activation}, split(t, b))
	before := bytes.Clone(ch.Records[0].Ops[0].Payload.GetStringBytes())
	ids, err := crdt.ResolveRecordIds(ch)
	if err != nil || len(ids) != 3 { t.Fatalf("native ID derivation: %v %v", ids, err) }
	p := project(t, b, ch)
	outcome(t, p, ch.ChangeId, Applied, "")
	got := projectedBinding(t, p, b.Bindings[0].Marker)
	if !sameStrings(got.Targets, []string{ids[1], ids[2], "b"}) {
		t.Fatalf("birth vector does not match actual native helper: %v / %v", got.Targets, ids)
	}
	if projectedRow(t, p, "a").Active { t.Fatal("consumed original remained active") }
	for _, id := range ids[1:] {
		r := projectedRow(t, p, id)
		if !r.Active || r.BirthCID != ch.ChangeId || r.OriginID != id ||
			!bytes.Equal(r.Fields["future.opaque"].Value, []byte{0, 255, 17}) {
			t.Fatalf("new native row lost identity/unknown bytes: %#v", r)
		}
	}
	if !bytes.Equal(before, ch.Records[0].Ops[0].Payload.GetStringBytes()) ||
		ch.Records[0].Id != "" || ch.Records[1].Id != "" {
		t.Fatal("projection mutated borrowed native records")
	}
}

func TestAtomicGuardFailurePublishesNoPartialEffect(t *testing.T) {
	b := fixture()
	g := split(t, b)
	g.Writes = []Write{{"c", "text", true, []byte("must-not-appear")}}
	c := baseRow(t, b, "c")
	cg := partial(c, "text")
	cg.Fields[0].Value = []byte("wrong-expected")
	g.Guards = append(g.Guards, cg)
	ch := native(t, b, "rejected-whole-group", []string{b.Activation}, g)
	p := project(t, b, ch)
	outcome(t, p, ch.ChangeId, Conflict, Precondition)
	empty := project(t, b)
	if !reflect.DeepEqual(p.Rows, empty.Rows) || !reflect.DeepEqual(p.Bindings, empty.Bindings) {
		t.Fatal("failed group published a write, birth, consume, or binding")
	}
	if len(p.receipts) != 0 { t.Fatal("failed group acquired an inverse receipt") }
	// This refusal occurs after the private candidate has performed writes
	// and consumption. None of those candidate effects may escape.
	late := merge(t, b)
	late.Moves[0].After = []Target{{ID: "a"}, {ID: "a"}}
	lateChange := native(t, b, "late-effect-refusal", []string{b.Activation}, late)
	lateResult := project(t, b, lateChange)
	outcome(t, lateResult, lateChange.ChangeId, Conflict, Precondition)
	if !reflect.DeepEqual(lateResult.Rows, empty.Rows) ||
		!reflect.DeepEqual(lateResult.Bindings, empty.Bindings) || len(lateResult.receipts) != 0 {
		t.Fatal("late candidate-effect refusal leaked an earlier effect")
	}
}

func TestConcurrentEditVetoIsDeliveryInvariant(t *testing.T) {
	b := fixture()
	group := native(t, b, "a-structural", []string{b.Activation}, merge(t, b))
	insert := native(t, b, "z-late-edit", []string{b.Activation},
		edit(b, baseRow(t, b, "a"), "text", []byte("inserted-before-merge")))
	disjoint := native(t, b, "middle-disjoint", []string{b.Activation},
		edit(b, baseRow(t, b, "c"), "style", []byte("other-style")))
	first := project(t, b, group)
	outcome(t, first, group.ChangeId, Applied, "")
	var reference Projection
	for i, delivery := range permutations([]crdt.Change{group, insert, disjoint}) {
		for j := range delivery {
			delivery[j].VersionId = crdt.VersionId(string(rune('z'-j-i)) + "-peer-local")
			delivery[j].AddSeq, delivery[j].ApplySeq = uint64(i*11+j), uint64(900-i*11-j)
		}
		p := project(t, b, delivery...)
		outcome(t, p, group.ChangeId, Conflict, ConcurrentEdit)
		outcome(t, p, insert.ChangeId, Applied, "")
		outcome(t, p, disjoint.ChangeId, Applied, "")
		if !projectedRow(t, p, "b").Active ||
			string(projectedRow(t, p, "a").Fields["text"].Value) != "inserted-before-merge" {
			t.Fatal("late insertion left partial merge effects")
		}
		if i == 0 { reference = p } else { requireSame(t, reference, p) }
	}
}

func TestConcurrentStructuralConflictAndDisjointCommute(t *testing.T) {
	b := fixture()
	one := native(t, b, "a-merge", []string{b.Activation}, merge(t, b))
	other := native(t, b, "z-split", []string{b.Activation}, split(t, b))
	disjointGroup := Group{Epoch: b.Activation, Kind: Structural,
		Guards: []Guard{partial(baseRow(t, b, "c"), "style")},
		Writes: []Write{{"c", "style", true, []byte("bold")}}}
	disjoint := native(t, b, "b-disjoint", []string{b.Activation}, disjointGroup)
	var reference Projection
	for i, order := range permutations([]crdt.Change{one, other, disjoint}) {
		p := project(t, b, order...)
		outcome(t, p, one.ChangeId, Applied, "")
		outcome(t, p, other.ChangeId, Conflict, Precondition)
		outcome(t, p, disjoint.ChangeId, Applied, "")
		if i == 0 { reference = p } else { requireSame(t, reference, p) }
	}
}

func TestRejectedBirthCannotBeEdited(t *testing.T) {
	b := fixture()
	g := split(t, b)
	g.Guards[0].Fields[0].Value = []byte("wrong")
	parent := native(t, b, "bad-parent", []string{b.Activation}, g)
	ids, err := crdt.ResolveRecordIds(parent)
	if err != nil { t.Fatal(err) }
	phantom := Row{ID: ids[1], StateWriter: parent.ChangeId,
		Fields: map[string]Field{"text": {true, []byte("left"), parent.ChangeId}}}
	child := native(t, b, "dependent-edit", []string{parent.ChangeId},
		edit(b, phantom, "text", []byte("must-not-upsert")))
	p := project(t, b, child, parent)
	outcome(t, p, parent.ChangeId, Conflict, Precondition)
	outcome(t, p, child.ChangeId, Conflict, AbsentRecord)
	for _, r := range p.Rows { if r.ID == ids[1] { t.Fatal("dependent edit created a rejected birth") } }
}

func TestInverseRedoKeepsMarkerAndUsesFreshNativeIDs(t *testing.T) {
	b := fixture()
	m := native(t, b, "merge", []string{b.Activation}, merge(t, b))
	pm := project(t, b, m)
	undo, err := Inverse(pm, m.ChangeId, Undo)
	if err != nil { t.Fatal(err) }
	u := native(t, b, "undo-new-native-cid", []string{m.ChangeId}, undo)
	uids, err := crdt.ResolveRecordIds(u)
	if err != nil || len(uids) != 2 { t.Fatalf("undo native IDs: %v %v", uids, err) }
	pu := project(t, b, u, m)
	outcome(t, pu, u.ChangeId, Applied, "")
	ub := projectedBinding(t, pu, b.Bindings[0].Marker)
	if ub.Marker != b.Bindings[0].Marker || !sameStrings(ub.Targets, []string{"a", uids[1]}) ||
		uids[1] == "b" || projectedRow(t, pu, "b").Active {
		t.Fatal("undo changed marker identity or resurrected old physical ID")
	}
	restored := projectedRow(t, pu, uids[1])
	if restored.OriginID != "b" ||
		!bytes.Equal(restored.Fields["future.opaque"].Value, baseRow(t, b, "b").Fields["future.opaque"].Value) {
		t.Fatal("undo lost exact opaque original fields or origin")
	}
	redo, err := Inverse(pu, u.ChangeId, Redo)
	if err != nil { t.Fatal(err) }
	r := native(t, b, "redo", []string{u.ChangeId}, redo)
	pr := project(t, b, r, m, u)
	outcome(t, pr, r.ChangeId, Applied, "")
	if projectedRow(t, pr, uids[1]).Active ||
		!sameStrings(projectedBinding(t, pr, ub.Marker).Targets, []string{"a"}) {
		t.Fatal("redo did not consume the actual undo birth")
	}
	undoAgain, err := Inverse(pr, r.ChangeId, Undo)
	if err != nil { t.Fatal(err) }
	u2 := native(t, b, "second-undo-new-native-cid", []string{r.ChangeId}, undoAgain)
	u2ids, err := crdt.ResolveRecordIds(u2)
	if err != nil { t.Fatal(err) }
	p2 := project(t, b, u2, r, u, m)
	outcome(t, p2, u2.ChangeId, Applied, "")
	if u2ids[1] == uids[1] || u2ids[1] == "b" ||
		projectedRow(t, p2, u2ids[1]).OriginID != "b" {
		t.Fatal("repeated inverse did not use a fresh native birth with exact origin")
	}
	// Unbound consume-only rows do not gain a guard from a marker move or a
	// surviving text write. They must still have exactly one inverse successor.
	consume := native(t, b, "consume-unbound", []string{b.Activation}, Group{
		Epoch: b.Activation, Kind: Structural,
		Guards: []Guard{wholeGuard(baseRow(t, b, "c"))}, Consumes: []string{"c"},
	})
	pc := project(t, b, consume)
	restore, err := Inverse(pc, consume.ChangeId, Undo)
	if err != nil { t.Fatal(err) }
	first := native(t, b, "a-first-restore", []string{consume.ChangeId}, restore)
	second := native(t, b, "z-second-restore", []string{first.ChangeId}, restore)
	firstIDs, err := crdt.ResolveRecordIds(first)
	if err != nil || len(firstIDs) != 2 { t.Fatalf("restore IDs: %v %v", firstIDs, err) }
	activeCount := func(p Projection) int {
		n := 0
		for _, row := range p.Rows {
			if row.Active && row.OriginID == "c" { n++ }
		}
		return n
	}
	sequential := project(t, b, second, consume, first)
	outcome(t, sequential, first.ChangeId, Applied, "")
	outcome(t, sequential, second.ChangeId, Conflict, InvalidInverse)
	if activeCount(sequential) != 1 { t.Fatal("sequential inverse cloned one lineage") }
	concurrentSecond := native(t, b, "z-concurrent-restore", []string{consume.ChangeId}, restore)
	concurrent := project(t, b, consume, first, concurrentSecond)
	outcome(t, concurrent, first.ChangeId, Applied, "")
	outcome(t, concurrent, concurrentSecond.ChangeId, Conflict, InvalidInverse)
	if activeCount(concurrent) != 1 { t.Fatal("concurrent inverse cloned one lineage") }
	for _, order := range permutations([]crdt.Change{consume, first, concurrentSecond}) {
		requireSame(t, concurrent, project(t, b, order...))
	}
	// Re-delivery of the exact immutable inverse is idempotent, while a
	// distinct native CID targeting that same receipt remains a conflict.
	requireSame(t, concurrent, project(t, b, consume, first, concurrentSecond, first))
	// Retiring the first successor does not make the old inverse target
	// current again. Its new retirement receipt is the only eligible target.
	retire := native(t, b, "retire-restored", []string{first.ChangeId}, Group{
		Epoch: b.Activation, Kind: Structural,
		Guards: []Guard{wholeGuard(projectedRow(t, concurrent, firstIDs[1]))},
		Consumes: []string{firstIDs[1]},
	})
	replay := native(t, b, "replay-old-target", []string{retire.ChangeId}, restore)
	retired := project(t, b, replay, retire, consume, first)
	outcome(t, retired, retire.ChangeId, Applied, "")
	outcome(t, retired, replay.ChangeId, Conflict, InvalidInverse)
	if activeCount(retired) != 0 { t.Fatal("old inverse bypassed later retirement") }
	currentInverse, err := Inverse(retired, retire.ChangeId, Undo)
	if err != nil { t.Fatal(err) }
	current := native(t, b, "undo-current-retirement", []string{replay.ChangeId}, currentInverse)
	currentProjection := project(t, b, current, replay, retire, consume, first)
	outcome(t, currentProjection, current.ChangeId, Applied, "")
	if activeCount(currentProjection) != 1 { t.Fatal("current inverse did not preserve one lineage") }
	badCheckpoint := fixture()
	duplicate := cloneRow(baseRow(t, badCheckpoint, "c"))
	duplicate.ID = "other-active-physical-c"
	badCheckpoint.Rows = append(badCheckpoint.Rows, duplicate)
	if _, err := Project(badCheckpoint, nil, DefaultLimits()); !errors.Is(err, ErrInvalidCheckpoint) {
		t.Fatalf("ambiguous active checkpoint lineage accepted: %v", err)
	}
}

func TestInversePreservesUnrelatedFieldAndRefusesChangedField(t *testing.T) {
	b := fixture()
	g := Group{Epoch: b.Activation, Kind: Structural,
		Guards: []Guard{partial(baseRow(t, b, "a"), "text")},
		Writes: []Write{{"a", "text", true, []byte("changed")}}}
	initial := native(t, b, "initial", []string{b.Activation}, g)
	p0 := project(t, b, initial)
	inverse, err := Inverse(p0, initial.ChangeId, Undo)
	if err != nil { t.Fatal(err) }
	style := native(t, b, "later-style", []string{initial.ChangeId},
		edit(b, projectedRow(t, p0, "a"), "style", []byte("newer-style")))
	undo := native(t, b, "undo-text-only", []string{style.ChangeId}, inverse)
	p := project(t, b, undo, style, initial)
	outcome(t, p, undo.ChangeId, Applied, "")
	a := projectedRow(t, p, "a")
	if string(a.Fields["text"].Value) != "a" || string(a.Fields["style"].Value) != "newer-style" {
		t.Fatal("inverse restored an unrelated newer field")
	}
	text := native(t, b, "later-text", []string{initial.ChangeId},
		edit(b, projectedRow(t, p0, "a"), "text", []byte("newer-text")))
	stale := native(t, b, "stale-undo", []string{text.ChangeId}, inverse)
	refused := project(t, b, stale, text, initial)
	outcome(t, refused, stale.ChangeId, Conflict, Precondition)
	if string(projectedRow(t, refused, "a").Fields["text"].Value) != "newer-text" {
		t.Fatal("stale inverse overwrote a newer write")
	}
}

func TestPermanentDeleteConcurrentAndCausalRules(t *testing.T) {
	b := fixture()
	m := native(t, b, "merge", []string{b.Activation}, merge(t, b))
	concurrentDelete := legacy(b, "z-concurrent-delete", []string{b.Activation}, "b", true)
	var reference Projection
	for i, order := range permutations([]crdt.Change{m, concurrentDelete}) {
		p := project(t, b, order...)
		outcome(t, p, m.ChangeId, Conflict, Permanent)
		outcome(t, p, concurrentDelete.ChangeId, Tombstone, Permanent)
		if string(projectedRow(t, p, "a").Fields["text"].Value) != "a" {
			t.Fatal("concurrent delete left the other half of a merge")
		}
		if len(p.UnavailableMarkers) != 1 || p.UnavailableMarkers[0] != b.Bindings[0].Marker {
			t.Fatal("deleted target was still certified as an available binding")
		}
		if i == 0 { reference = p } else { requireSame(t, reference, p) }
	}
	pm := project(t, b, m)
	inverse, err := Inverse(pm, m.ChangeId, Undo)
	if err != nil { t.Fatal(err) }
	laterDelete := legacy(b, "later-delete", []string{m.ChangeId}, "b", true)
	undo := native(t, b, "undo-after-delete", []string{laterDelete.ChangeId}, inverse)
	p := project(t, b, undo, laterDelete, m)
	outcome(t, p, m.ChangeId, Applied, "")
	outcome(t, p, undo.ChangeId, Conflict, Permanent)
	if string(projectedRow(t, p, "a").Fields["text"].Value) != "ab" {
		t.Fatal("causally later deletion retroactively erased unrelated earlier effects")
	}
	for _, r := range p.Rows {
		if r.OriginID == "b" && r.Active { t.Fatal("fresh-ID alias escaped permanent deletion") }
	}
}

func TestLegacyEpochConflictsNeverMutateProjection(t *testing.T) {
	b := fixture()
	before := legacy(b, "offline-before-learning-epoch", []string{"seed"}, "a", false)
	after := legacy(b, "after-activation", []string{b.Activation}, "b", false)
	p := project(t, b, after, before)
	outcome(t, p, before.ChangeId, Conflict, Unsupported)
	outcome(t, p, after.ChangeId, Conflict, Unsupported)
	empty := project(t, b)
	if !reflect.DeepEqual(p.Rows, empty.Rows) || !reflect.DeepEqual(p.Bindings, empty.Bindings) {
		t.Fatal("old-writer edit mutated protected projection")
	}
	g := merge(t, b)
	g.Epoch = "unobserved-or-wrong-epoch"
	wrong := native(t, b, "wrong-epoch", []string{b.Activation}, g)
	outcome(t, project(t, b, wrong), wrong.ChangeId, Conflict, WrongEpoch)
	noCausalActivation := native(t, b, "claims-epoch-without-causal-parent", []string{"seed"}, merge(t, b))
	outcome(t, project(t, b, noCausalActivation), noCausalActivation.ChangeId, Conflict, WrongEpoch)
}

func TestMissingAncestryPendingAndParentRecovery(t *testing.T) {
	b := fixture()
	missing := native(t, b, "missing-native-parents", nil, merge(t, b))
	outcome(t, project(t, b, missing), missing.ChangeId, Pending, MissingAncestry)
	parent := native(t, b, "parent", []string{b.Activation},
		edit(b, baseRow(t, b, "c"), "text", []byte("parent")))
	child := native(t, b, "child", []string{parent.ChangeId},
		edit(b, baseRow(t, b, "a"), "text", []byte("child")))
	pending := project(t, b, child)
	outcome(t, pending, child.ChangeId, Pending, MissingParent)
	if string(projectedRow(t, pending, "a").Fields["text"].Value) != "a" {
		t.Fatal("missing-parent input guessed an activation/root")
	}
	p := project(t, b, child, parent)
	outcome(t, p, parent.ChangeId, Applied, "")
	outcome(t, p, child.ChangeId, Applied, "")
}

func TestImmutableCIDAndPeerLocalVersionIndependence(t *testing.T) {
	b := fixture()
	ch := native(t, b, "same-native-cid", []string{b.Activation}, merge(t, b))
	copy := ch
	copy.VersionId, copy.AddSeq, copy.ApplySeq, copy.Timestamp = "different-local-order", 9999, 8888, 7
	p := project(t, b, copy, ch)
	if p.Work.UniqueChanges != 1 { t.Fatal("identical immutable native group was not deduplicated") }
	outcome(t, p, ch.ChangeId, Applied, "")
	changed := merge(t, b)
	changed.Writes[0].Value = []byte("different-signed-payload")
	collision := native(t, b, ch.ChangeId, []string{b.Activation}, changed)
	if _, err := Project(b, []crdt.Change{ch, collision}, DefaultLimits()); !errors.Is(err, ErrCollision) {
		t.Fatalf("same CID with different payload: %v", err)
	}
	for _, local := range []bool{false, true} {
		invalid := ch
		invalid.Local, invalid.Injected = local, !local
		if _, err := Project(b, []crdt.Change{invalid}, DefaultLimits()); !errors.Is(err, ErrInput) {
			t.Fatalf("non-DAG input accepted: %v", err)
		}
	}
}

func TestForeignMarkerAndIncompleteMoveRefuse(t *testing.T) {
	b := fixture()
	foreign := merge(t, b)
	foreign.Moves[0].Marker = "pinkha-anchor://v1/Zm9yZWlnbg/b2JqZWN0/11111111-2222-3333-4444-555555555555"
	if _, err := EncodeRecords(b.Scope, foreign, DefaultLimits()); !errors.Is(err, ErrInvalidGroup) {
		t.Fatalf("foreign marker accepted: %v", err)
	}
	omitted := merge(t, b)
	omitted.Moves = nil
	ch := native(t, b, "omitted-binding-move", []string{b.Activation}, omitted)
	p := project(t, b, ch)
	outcome(t, p, ch.ChangeId, Conflict, Precondition)
	if !projectedRow(t, p, "b").Active { t.Fatal("bound row consumed without explicit complete transition") }
}

func TestBoundsAndCheckpointRefuseWithoutTruncation(t *testing.T) {
	b := fixture()
	ch := native(t, b, "one", []string{b.Activation}, merge(t, b))
	other := native(t, b, "two", []string{b.Activation}, split(t, b))
	l := DefaultLimits()
	l.Events = 1
	if _, err := Project(b, []crdt.Change{ch, other}, l); !errors.Is(err, ErrLimit) {
		t.Fatalf("event window silently truncated: %v", err)
	}
	l = DefaultLimits()
	l.TotalBytes = 64
	if _, err := Project(b, nil, l); !errors.Is(err, ErrLimit) {
		t.Fatalf("checkpoint byte limit ignored: %v", err)
	}
	bad := fixture()
	bad.Ancestors = []string{"seed"}
	if _, err := Project(bad, nil, DefaultLimits()); !errors.Is(err, ErrInvalidCheckpoint) {
		t.Fatalf("missing activation accepted: %v", err)
	}
}

func TestCanonicalPayloadAndOwnedInverseBytes(t *testing.T) {
	b := fixture()
	ch := native(t, b, "canonical", []string{b.Activation}, merge(t, b))
	body := bytes.Clone(ch.Records[0].Ops[0].Payload.GetStringBytes())
	var arena anyenc.Arena
	noncanonical := ch
	noncanonical.Records = append([]crdt.RecordChange(nil), ch.Records...)
	noncanonical.Records[0].Ops = append([]crdt.Op(nil), ch.Records[0].Ops...)
	noncanonical.Records[0].Ops[0].Payload = arena.NewString(string(body) + " ")
	if _, err := Project(b, []crdt.Change{noncanonical}, DefaultLimits()); !errors.Is(err, ErrInvalidGroup) {
		t.Fatalf("alternate payload representation accepted: %v", err)
	}
	unknown := ch
	unknown.Records = append([]crdt.RecordChange(nil), ch.Records...)
	unknown.Records[0].Ops = append([]crdt.Op(nil), ch.Records[0].Ops...)
	withUnknown := append([]byte(nil), body[:len(body)-1]...)
	withUnknown = append(withUnknown, []byte(",\"Unknown\":true}")...)
	unknown.Records[0].Ops[0].Payload = arena.NewString(string(withUnknown))
	if _, err := Project(b, []crdt.Change{unknown}, DefaultLimits()); !errors.Is(err, ErrInvalidGroup) {
		t.Fatalf("unknown protocol field accepted: %v", err)
	}
	p := project(t, b, ch)
	inverse1, err := Inverse(p, ch.ChangeId, Undo)
	if err != nil { t.Fatal(err) }
	encoded1, _ := json.Marshal(inverse1)
	p.Rows[0].Fields["text"] = Field{true, []byte("caller-mutation"), "fake"}
	p.Bindings[0].Targets[0] = "caller-rebinding"
	inverse2, err := Inverse(p, ch.ChangeId, Undo)
	if err != nil { t.Fatal(err) }
	encoded2, _ := json.Marshal(inverse2)
	if !bytes.Equal(encoded1, encoded2) { t.Fatal("caller-owned result bytes changed an inverse receipt") }
}

func TestCycleAndCausalWriterWitnessRefuse(t *testing.T) {
	b := fixture()
	a := native(t, b, "cycle-a", []string{"cycle-b"}, merge(t, b))
	c := native(t, b, "cycle-b", []string{"cycle-a"},
		edit(b, baseRow(t, b, "c"), "text", []byte("cycle")))
	if _, err := Project(b, []crdt.Change{a, c}, DefaultLimits()); !errors.Is(err, ErrInput) {
		t.Fatalf("cycle accepted as a causal order: %v", err)
	}
	first := native(t, b, "first", []string{b.Activation},
		edit(b, baseRow(t, b, "c"), "text", []byte("first")))
	firstProjection := project(t, b, first)
	withoutParent := native(t, b, "z-without-first-parent", []string{b.Activation},
		edit(b, projectedRow(t, firstProjection, "c"), "text", []byte("claim")))
	p := project(t, b, withoutParent, first)
	outcome(t, p, first.ChangeId, Applied, "")
	outcome(t, p, withoutParent.ChangeId, Conflict, Precondition)
}

