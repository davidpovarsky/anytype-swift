package structural

import (
	"bytes"
	"encoding/json"
	"sort"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
)

type state struct {
	rows map[string]Row
	bindings map[string]Binding
}

type causal struct {
	order []string
	ancestors map[string]map[string]bool
	ready, afterEpoch map[string]bool
	missing map[string][]string
}

// Project folds a finite native event set. The caller must already have checked
// native signatures, ACL membership/current writer, complete envelope ancestry,
// and the exact checkpoint. None of those authorities can be supplied as a
// boolean to this function. Its result is always provisional and never a native
// current-read, commit, undo, or completion receipt.
func Project(base Checkpoint, changes []crdt.Change, limits Limits) (Projection, error) {
	if !limits.valid() || len(changes) > limits.Events { return Projection{}, ErrLimit }
	s, covered, size, err := checkpoint(base, limits)
	if err != nil { return Projection{}, err }
	events := make(map[string]decoded, len(changes))
	work := Work{InputChanges: len(changes)}
	for _, ch := range changes {
		e, used, err := decode(base.Scope, ch, limits)
		if err != nil { return Projection{}, err }
		if covered[e.id] { return Projection{}, inputError("covered change supplied again") }
		if prior, found := events[e.id]; found {
			if prior.group == nil || e.group == nil || !bytes.Equal(prior.binding, e.binding) {
				return Projection{}, ErrCollision
			}
			continue
		}
		size += used
		if size > limits.TotalBytes { return Projection{}, ErrLimit }
		events[e.id] = e
	}
	work.UniqueChanges = len(events)
	graph, err := orderEvents(base.Activation, covered, events, &work)
	if err != nil { return Projection{}, err }
	// Native derived IDs are reserved even when a group's projection conflicts.
	// A collision never falls through to update/upsert an existing physical row.
	reserved := map[string]string{}
	for id := range s.rows { reserved[id] = "checkpoint" }
	for _, id := range graph.order {
		e := events[id]
		if e.group == nil { continue }
		for _, nativeID := range e.nativeIDs {
			if owner, found := reserved[nativeID]; found && owner != id {
				return Projection{}, ErrCollision
			}
			reserved[nativeID] = id
		}
	}
	allPermanent := map[string]bool{}
	for _, id := range base.PermanentIDs { allPermanent[id] = true }
	for _, id := range graph.order {
		if graph.ready[id] {
			for _, recordID := range events[id].deletes {
				allPermanent[recordID] = true
				if len(allPermanent) > limits.Records { return Projection{}, ErrLimit }
			}
		}
	}
	dead := map[string]bool{}
	for _, id := range base.PermanentIDs { dead[id] = true }
	applyPermanent(&s, dead)
	retainedReceiptBytes := 0
	p := Projection{Provisional: true, epoch: base.Activation,
		receipts: make(map[string]receipt), Work: work}
	for _, id := range graph.order {
		e := events[id]
		if !graph.ready[id] {
			code := MissingParent
			if e.missingAncestry { code = MissingAncestry }
			p.Outcomes = append(p.Outcomes, Outcome{id, Pending, code,
				append([]string(nil), graph.missing[id]...)})
			continue
		}
		if e.group == nil {
			for _, recordID := range e.deletes { dead[recordID] = true }
			if len(dead) > limits.Records { return Projection{}, ErrLimit }
			applyPermanent(&s, dead)
			if e.legacyWrites {
				p.Outcomes = append(p.Outcomes, Outcome{id, Conflict, Unsupported,
					append([]string(nil), e.deletes...)})
			} else {
				p.Outcomes = append(p.Outcomes, Outcome{id, Tombstone, Permanent,
					append([]string(nil), e.deletes...)})
			}
			continue
		}
		if e.group.Epoch != base.Activation || !graph.afterEpoch[id] {
			p.Outcomes = append(p.Outcomes, Outcome{id, Conflict, WrongEpoch, nil})
			continue
		}
		if e.group.Kind != Edit {
			if other := concurrentEditConflict(e, events, graph); other != "" {
				p.Outcomes = append(p.Outcomes, Outcome{id, Conflict, ConcurrentEdit, []string{other}})
				continue
			}
		}
		if len(s.rows)+len(e.group.Births) > limits.Records {
			return Projection{}, ErrLimit
		}
		receiptBytes := receiptSize(s, e)
		if receiptBytes > limits.TotalBytes-retainedReceiptBytes {
			return Projection{}, ErrLimit
		}
		next, rec, code := applyGroup(s, e, covered, graph.ancestors[id], concurrentDeletes(e, events, graph, dead), p.receipts, limits)
		if code != "" {
			p.Outcomes = append(p.Outcomes, Outcome{id, Conflict, code, nil})
			continue
		}
		s = next
		retainedReceiptBytes += receiptBytes
		p.Work.CandidateRowsCopied += len(s.rows)
		p.receipts[id] = rec
		p.Outcomes = append(p.Outcomes, Outcome{id, Applied, "", nil})
	}
	applyPermanent(&s, dead)
	for _, id := range sortedKeys(s.rows) { p.Rows = append(p.Rows, cloneRow(s.rows[id])) }
	for _, marker := range sortedKeys(s.bindings) {
		binding := cloneBinding(s.bindings[marker])
		p.Bindings = append(p.Bindings, binding)
		for _, id := range binding.Targets {
			r, found := s.rows[id]
			if !found || !r.Active || r.PermanentlyDeleted {
				p.UnavailableMarkers = append(p.UnavailableMarkers, marker)
				break
			}
		}
	}
	p.PermanentIDs = sortedKeys(dead)
	heads := map[string]bool{base.Activation: true}
	for _, id := range graph.order {
		if !graph.ready[id] { continue }
		heads[id] = true
		for _, parent := range events[id].parents { delete(heads, parent) }
	}
	p.Frontier = sortedKeys(heads)
	return p, nil
}

func checkpoint(base Checkpoint, l Limits) (state, map[string]bool, int, error) {
	s := state{rows: map[string]Row{}, bindings: map[string]Binding{}}
	bad := func() (state, map[string]bool, int, error) {
		return state{}, nil, 0, ErrInvalidCheckpoint
	}
	if !validScope(base.Scope) || !validID(base.Activation) ||
		len(base.Ancestors) == 0 || len(base.Ancestors) > l.CheckpointIDs ||
		len(base.Rows) > l.Records || len(base.Bindings) > l.Bindings ||
		len(base.PermanentIDs) > l.Records { return bad() }
	covered := map[string]bool{}
	size := 0
	for _, id := range base.Ancestors {
		if !validID(id) || covered[id] { return bad() }
		covered[id] = true
		size += len(id)
	}
	if !covered[base.Activation] { return bad() }
	for _, r := range base.Rows {
		if !validID(r.ID) || !validID(r.OriginID) || !covered[r.BirthCID] ||
			!covered[r.StateWriter] || len(r.Fields) > l.Fields ||
			(r.PermanentlyDeleted && r.Active) { return bad() }
		if _, duplicate := s.rows[r.ID]; duplicate { return bad() }
		for name, f := range r.Fields {
			if !validID(name) || !covered[f.Writer] || len(f.Value) > l.ValueBytes ||
				(!f.Present && len(f.Value) != 0) { return bad() }
			size += len(name) + len(f.Value) + len(f.Writer) + 128
			if size > l.TotalBytes { return state{}, nil, 0, ErrLimit }
		}
		size += len(r.ID) + len(r.OriginID) + len(r.BirthCID) + len(r.StateWriter) + 128
		if size > l.TotalBytes { return state{}, nil, 0, ErrLimit }
		s.rows[r.ID] = cloneRow(r)
	}
	activeOrigins := map[string]bool{}
	for _, r := range s.rows {
		origin, found := s.rows[r.OriginID]
		if !found || origin.OriginID != origin.ID { return bad() }
		if r.Active {
			if activeOrigins[r.OriginID] { return bad() }
			activeOrigins[r.OriginID] = true
		}
	}
	for _, b := range base.Bindings {
		if !markerBelongs(b.Marker, base.Scope) || !covered[b.Writer] ||
			len(b.Targets) == 0 || len(b.Targets) > l.Targets { return bad() }
		if _, duplicate := s.bindings[b.Marker]; duplicate { return bad() }
		seen := map[string]bool{}
		for _, id := range b.Targets {
			if !validID(id) || seen[id] { return bad() }
			if _, exists := s.rows[id]; !exists { return bad() }
			seen[id] = true
			size += len(id)
		}
		size += len(b.Marker) + len(b.Writer) + 128
		if size > l.TotalBytes { return state{}, nil, 0, ErrLimit }
		s.bindings[b.Marker] = cloneBinding(b)
	}
	dead := map[string]bool{}
	for _, id := range base.PermanentIDs {
		if !validID(id) || dead[id] { return bad() }
		dead[id] = true
		size += len(id)
	}
	if size > l.TotalBytes { return state{}, nil, 0, ErrLimit }
	return s, covered, size, nil
}

func orderEvents(epoch string, covered map[string]bool, events map[string]decoded, work *Work) (causal, error) {
	g := causal{ancestors: map[string]map[string]bool{}, ready: map[string]bool{},
		afterEpoch: map[string]bool{}, missing: map[string][]string{}}
	degree := map[string]int{}
	children := map[string][]string{}
	for id, e := range events {
		degree[id] = 0
		for _, parent := range e.parents {
			work.AncestorEdges++
			if _, exists := events[parent]; exists {
				degree[id]++
				children[parent] = append(children[parent], id)
			} else if !covered[parent] {
				g.missing[id] = append(g.missing[id], parent)
			}
		}
	}
	var queue []string
	for id, n := range degree { if n == 0 { queue = append(queue, id) } }
	sort.Strings(queue)
	for len(queue) > 0 {
		id := queue[0]
		queue = queue[1:]
		e := events[id]
		g.order = append(g.order, id)
		a := map[string]bool{}
		ready := !e.missingAncestry && len(g.missing[id]) == 0
		for _, parent := range e.parents {
			a[parent] = true
			if parent == epoch { g.afterEpoch[id] = true }
			if _, exists := events[parent]; exists {
				for ancestor := range g.ancestors[parent] { a[ancestor] = true }
				if !g.ready[parent] {
					ready = false
					g.missing[id] = append(g.missing[id], parent)
				}
				if g.afterEpoch[parent] { g.afterEpoch[id] = true }
			}
		}
		g.ancestors[id] = a
		g.ready[id] = ready
		sort.Strings(g.missing[id])
		g.missing[id] = unique(g.missing[id])
		for _, child := range children[id] {
			degree[child]--
			if degree[child] == 0 {
				queue = append(queue, child)
				sort.Strings(queue)
			}
		}
	}
	if len(g.order) != len(events) {
		return causal{}, inputError("cyclic native ancestry")
	}
	return g, nil
}

// A syntactically valid concurrent v1 edit touching a structural read witness
// vetoes the WHOLE structural group, regardless of delivery or CID position.
// This is deliberately conservative: a conflicting edit intent can veto even
// if its own eventual precondition also conflicts. It never silently drops one
// half of a structural operation or overwrites a concurrent ordinary edit.
func concurrentEditConflict(e decoded, events map[string]decoded, graph causal) string {
	for _, id := range graph.order {
		other := events[id]
		if id == e.id || !graph.ready[id] || other.group == nil || other.group.Kind != Edit ||
			!graph.afterEpoch[id] || other.group.Epoch != e.group.Epoch ||
			graph.ancestors[e.id][id] || graph.ancestors[id][e.id] {
			continue
		}
		for _, write := range other.group.Writes {
			for _, guard := range e.group.Guards {
				if guard.ID != write.ID { continue }
				if guard.Whole { return id }
				for _, field := range guard.Fields {
					if field.Name == write.Field { return id }
				}
			}
		}
	}
	return ""
}

func applyGroup(s state, e decoded, covered, ancestors map[string]bool, dead map[string]bool,
	receipts map[string]receipt, l Limits) (state, receipt, Code) {
	g := *e.group
	empty := state{}
	noReceipt := receipt{}
	knownWriter := func(id string) bool { return id == "" || covered[id] || ancestors[id] }
	if g.Kind == Undo || g.Kind == Redo {
		target, ok := receipts[g.InverseOf]
		if !ok || !ancestors[g.InverseOf] { return empty, noReceipt, RejectedOrigin }
		// An exact applied receipt has one inverse successor. Reusing the old
		// target after that successor is consumed must not mint another copy
		// of its logical lineage. Undo/Redo continue by inverting the new
		// current receipt, never by replaying an earlier inverse target.
		for _, prior := range receipts {
			if prior.group.InverseOf == g.InverseOf {
				return empty, noReceipt, InvalidInverse
			}
		}
		inverse, err := inverseGroup(target, g.Epoch, g.Kind)
		if err != nil { return empty, noReceipt, InvalidInverse }
		a, _ := json.Marshal(inverse)
		b, _ := json.Marshal(g)
		if !bytes.Equal(a, b) { return empty, noReceipt, InvalidInverse }
	}
	deadOrigin := deadOrigins(s, dead)
	guards := map[string]Guard{}
	for _, guard := range g.Guards {
		r, exists := s.rows[guard.ID]
		if !exists { return empty, noReceipt, AbsentRecord }
		if r.PermanentlyDeleted || dead[r.ID] || deadOrigin[r.OriginID] {
			return empty, noReceipt, Permanent
		}
		if !r.Active { return empty, noReceipt, AbsentRecord }
		if r.StateWriter != guard.StateWriter || !knownWriter(guard.StateWriter) {
			return empty, noReceipt, Precondition
		}
		if guard.Whole && len(guard.Fields) != len(r.Fields) {
			return empty, noReceipt, Precondition
		}
		for _, expected := range guard.Fields {
			if !knownWriter(expected.Writer) {
				return empty, noReceipt, Precondition
			}
			actual := r.Fields[expected.Name]
			if !fieldEqual(actual, Field{expected.Present, expected.Value, expected.Writer}) {
				return empty, noReceipt, Precondition
			}
			if guard.Whole {
				if _, exists := r.Fields[expected.Name]; !exists {
					return empty, noReceipt, Precondition
				}
			}
		}
		guards[guard.ID] = guard
	}
	consumed := map[string]bool{}
	for _, id := range g.Consumes { consumed[id] = true }
	moves := map[string]Move{}
	for _, move := range g.Moves {
		b, exists := s.bindings[move.Marker]
		if !exists || b.Writer != move.BeforeWriter || !knownWriter(move.BeforeWriter) ||
			!sameStrings(b.Targets, move.Before) { return empty, noReceipt, Precondition }
		for _, id := range move.Before {
			if guard, ok := guards[id]; !ok || !guard.Whole {
				return empty, noReceipt, Precondition
			}
		}
		for _, target := range move.After {
			if target.ID != "" {
				if guard, ok := guards[target.ID]; !ok || !guard.Whole {
					return empty, noReceipt, Precondition
				}
			}
		}
		moves[move.Marker] = move
	}
	for marker, binding := range s.bindings {
		for _, id := range binding.Targets {
			if consumed[id] {
				if _, moved := moves[marker]; !moved { return empty, noReceipt, Precondition }
			}
		}
	}
	if len(s.rows)+len(g.Births) > l.Records { return empty, noReceipt, Precondition }
	originsDead := deadOrigins(s, dead)
	activeOrigins := map[string]bool{}
	for id, row := range s.rows {
		if row.Active && !consumed[id] { activeOrigins[row.OriginID] = true }
	}
	for i, birth := range g.Births {
		id := e.birthIDs[i]
		if _, exists := s.rows[id]; exists { return empty, noReceipt, Precondition }
		if dead[id] { return empty, noReceipt, Permanent }
		originID := id
		if birth.RestoreOf != "" {
			origin, exists := s.rows[birth.RestoreOf]
			if !exists || origin.Active { return empty, noReceipt, InvalidInverse }
			if origin.PermanentlyDeleted || originsDead[origin.OriginID] {
				return empty, noReceipt, Permanent
			}
			originID = origin.OriginID
		}
		if activeOrigins[originID] { return empty, noReceipt, InvalidInverse }
		activeOrigins[originID] = true
	}
	next := cloneState(s)
	rec := receipt{id: e.id, group: g, before: map[string]Row{}, after: map[string]Row{},
		beforeBindings: map[string]Binding{}, afterBindings: map[string]Binding{},
		birthIDs: append([]string(nil), e.birthIDs...)}
	for id := range guards { rec.before[id] = cloneRow(s.rows[id]) }
	for _, move := range g.Moves { rec.beforeBindings[move.Marker] = cloneBinding(s.bindings[move.Marker]) }
	for _, write := range g.Writes {
		r := next.rows[write.ID]
		r.Fields[write.Field] = Field{write.Present, bytes.Clone(write.Value), e.id}
		if len(r.Fields) > l.Fields { return empty, noReceipt, Precondition }
		next.rows[write.ID] = r
	}
	for _, id := range g.Consumes {
		r := next.rows[id]
		r.Active, r.StateWriter = false, e.id
		next.rows[id] = r
	}
	for i, birth := range g.Births {
		id := e.birthIDs[i]
		originID := id
		if birth.RestoreOf != "" { originID = s.rows[birth.RestoreOf].OriginID }
		r := Row{ID: id, OriginID: originID, BirthCID: e.id, StateWriter: e.id,
			Active: true, Fields: map[string]Field{}}
		for _, f := range birth.Fields {
			r.Fields[f.Name] = Field{f.Present, bytes.Clone(f.Bytes), e.id}
		}
		next.rows[id] = r
	}
	for _, move := range g.Moves {
		targets := make([]string, len(move.After))
		seen := map[string]bool{}
		for i, target := range move.After {
			id := target.ID
			if target.Birth != nil { id = e.birthIDs[*target.Birth] }
			r, exists := next.rows[id]
			if !exists || !r.Active || r.PermanentlyDeleted || seen[id] {
				return empty, noReceipt, Precondition
			}
			seen[id] = true
			targets[i] = id
		}
		next.bindings[move.Marker] = Binding{move.Marker, e.id, targets}
	}
	for id := range guards { rec.after[id] = cloneRow(next.rows[id]) }
	for _, id := range e.birthIDs { rec.after[id] = cloneRow(next.rows[id]) }
	for _, move := range g.Moves { rec.afterBindings[move.Marker] = cloneBinding(next.bindings[move.Marker]) }
	return next, rec, ""
}

// Inverse prepares the exact inverse payload of an actually applied result in
// this projection. It does not execute it. The returned payload must be signed
// as a NEW native change; births therefore receive new native physical IDs.
// A caller cannot replace a writer witness, omit an effect, or move a marker to
// a different identity and still pass applyGroup's exact inverse comparison.
func Inverse(p Projection, changeID string, kind Kind) (Group, error) {
	target, ok := p.receipts[changeID]
	if !ok { return Group{}, ErrUnsupportedInverse }
	return inverseGroup(target, p.epoch, kind)
}

func inverseGroup(target receipt, epoch string, kind Kind) (Group, error) {
	if kind == Redo && target.group.Kind != Undo ||
		kind == Undo && target.group.Kind == Undo ||
		(kind != Undo && kind != Redo) {
		return Group{}, ErrUnsupportedInverse
	}
	g := Group{Epoch: epoch, Kind: kind, InverseOf: target.id}
	guardMap := map[string]Guard{}
	for _, write := range target.group.Writes {
		before, after := target.before[write.ID], target.after[write.ID]
		guard := guardMap[write.ID]
		guard.ID, guard.StateWriter = write.ID, after.StateWriter
		f := after.Fields[write.Field]
		guard.Fields = append(guard.Fields, ExpectedField{write.Field, f.Writer, f.Present, bytes.Clone(f.Value)})
		guardMap[write.ID] = guard
		old := before.Fields[write.Field]
		g.Writes = append(g.Writes, Write{write.ID, write.Field, old.Present, bytes.Clone(old.Value)})
	}
	for _, id := range target.birthIDs {
		guardMap[id] = wholeGuard(target.after[id])
		g.Consumes = append(g.Consumes, id)
	}
	restored := map[string]int{}
	for _, id := range target.group.Consumes {
		before := target.before[id]
		birth := Birth{RestoreOf: id}
		for _, name := range sortedKeys(before.Fields) {
			f := before.Fields[name]
			birth.Fields = append(birth.Fields, Value{name, f.Present, bytes.Clone(f.Value)})
		}
		restored[id] = len(g.Births)
		g.Births = append(g.Births, birth)
	}
	for _, original := range target.group.Moves {
		before := target.beforeBindings[original.Marker]
		after := target.afterBindings[original.Marker]
		move := Move{Marker: original.Marker, BeforeWriter: after.Writer,
			Before: append([]string(nil), after.Targets...)}
		for _, id := range before.Targets {
			if index, found := restored[id]; found {
				copyIndex := index
				move.After = append(move.After, Target{Birth: &copyIndex})
			} else {
				move.After = append(move.After, Target{ID: id})
			}
		}
		for _, id := range after.Targets {
			if r, exists := target.after[id]; exists { guardMap[id] = wholeGuard(r) }
		}
		for _, t := range move.After {
			if t.ID != "" {
				if r, exists := target.after[t.ID]; exists { guardMap[t.ID] = wholeGuard(r) }
			}
		}
		g.Moves = append(g.Moves, move)
	}
	for _, id := range sortedKeys(guardMap) {
		guard := guardMap[id]
		sort.Slice(guard.Fields, func(i, j int) bool { return guard.Fields[i].Name < guard.Fields[j].Name })
		g.Guards = append(g.Guards, guard)
	}
	return g, nil
}

func wholeGuard(r Row) Guard {
	g := Guard{ID: r.ID, StateWriter: r.StateWriter, Whole: true}
	for _, name := range sortedKeys(r.Fields) {
		f := r.Fields[name]
		g.Fields = append(g.Fields, ExpectedField{name, f.Writer, f.Present, bytes.Clone(f.Value)})
	}
	return g
}

func deadOrigins(s state, dead map[string]bool) map[string]bool {
	out := map[string]bool{}
	for id, r := range s.rows {
		if dead[id] || r.PermanentlyDeleted { out[r.OriginID] = true }
	}
	return out
}

func applyPermanent(s *state, dead map[string]bool) {
	origins := deadOrigins(*s, dead)
	for id, r := range s.rows {
		if dead[id] || origins[r.OriginID] || r.PermanentlyDeleted {
			r.Active, r.PermanentlyDeleted = false, true
			s.rows[id] = r
		}
	}
}

func cloneState(s state) state {
	out := state{rows: make(map[string]Row, len(s.rows)), bindings: make(map[string]Binding, len(s.bindings))}
	for id, r := range s.rows { out.rows[id] = cloneRow(r) }
	for marker, b := range s.bindings { out.bindings[marker] = cloneBinding(b) }
	return out
}

func sameStrings(a, b []string) bool {
	if len(a) != len(b) { return false }
	for i := range a { if a[i] != b[i] { return false } }
	return true
}

func sortedKeys[V any](m map[string]V) []string {
	keys := make([]string, 0, len(m))
	for key := range m { keys = append(keys, key) }
	sort.Strings(keys)
	return keys
}


// receiptSize is a conservative pre-allocation charge for both row snapshots,
// cloned bindings and future write values. It prevents the finite history from
// retaining the entire maximum-sized record on every group without a bound.
func receiptSize(s state, e decoded) int {
	total := 1024
	for _, guard := range e.group.Guards {
		r, exists := s.rows[guard.ID]
		if !exists { continue }
		total += 2*(len(r.ID)+len(r.OriginID)+len(r.BirthCID)+len(r.StateWriter)+128)
		for name, f := range r.Fields {
			total += 2*(len(name)+len(f.Writer)+len(f.Value)+128)
		}
	}
	for _, w := range e.group.Writes { total += 2*(len(w.Field)+len(w.Value)+len(e.id)+128) }
	for _, birth := range e.group.Births {
		total += 512
		for _, f := range birth.Fields { total += 2*(len(f.Name)+len(f.Bytes)+len(e.id)+128) }
	}
	for _, move := range e.group.Moves {
		total += 4*(len(move.Marker)+len(move.BeforeWriter)+len(e.id)+128)
		for _, id := range move.Before { total += 2*(len(id)+64) }
		for _, target := range move.After { total += 2*(len(target.ID)+128) }
	}
	return total
}

// A causally later delete applies later and does not retroactively erase the
// other effects of an earlier group. A concurrent delete wins over every group
// that needs that record/origin. This read-only veto never installs unrelated
// future tombstones ahead of their own canonical fold position.
func concurrentDeletes(e decoded, events map[string]decoded, graph causal, applied map[string]bool) map[string]bool {
	out := make(map[string]bool, len(applied))
	for id := range applied { out[id] = true }
	for _, id := range graph.order {
		if id == e.id || !graph.ready[id] || graph.ancestors[e.id][id] || graph.ancestors[id][e.id] {
			continue
		}
		for _, recordID := range events[id].deletes { out[recordID] = true }
	}
	return out
}
