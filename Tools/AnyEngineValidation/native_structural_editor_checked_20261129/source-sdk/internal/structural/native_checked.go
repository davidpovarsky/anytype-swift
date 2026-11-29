package structural

import "errors"

const SemanticProjection Code = "editor-semantic-projection-refused"

var ErrMissingNativeValidator = errors.New("structural: deterministic native state validator required")

// NativeStateView is an owned DATA copy. A validator cannot mutate the fold or
// its inverse receipts by changing this value. It supplies no authentication,
// current-writer permission, editor capability, or native-current-read proof.
type NativeStateView struct {
	Rows []Row
	Bindings []Binding
}

// A protected editor adapter supplies a fixed, deterministic implementation.
// Callback success is a structural DATA condition, never an authority token.
// The callback must not access clocks, local sequence numbers, mutable external
// state or perform I/O. No generic caller can qualify a native view with it.
type NativeStateValidator func(NativeStateView) error

type CheckedNativeProjection struct {
	Projection Projection
	// Permanent native deletes are never vetoed. They can leave a current
	// editor view unavailable (for example, an orphaned child). The complete
	// folded rows/outcomes remain present even when this flag is false.
	FinalStateAccepted bool
	ValidationCalls, ValidationRowsCopied int
}

func checkedNativeStateView(s state,l Limits)(NativeStateView,error) {
	if !l.valid() || len(s.rows)>l.Records || len(s.bindings)>l.Bindings {
		return NativeStateView{},ErrLimit
	}
	// Bound the additional owned view before cloning. This is a logical byte
	// bound, not an allocator/RSS measurement. Cumulative work is reported;
	// at most Events+2 complete views are validated in this finite window.
	size:=0
	for _,r:=range s.rows {
		if len(r.Fields)>l.Fields { return NativeStateView{},ErrLimit }
		size+=len(r.ID)+len(r.OriginID)+len(r.BirthCID)+len(r.StateWriter)+128
		for name,f:=range r.Fields {
			if len(f.Value)>l.ValueBytes { return NativeStateView{},ErrLimit }
			size+=len(name)+len(f.Value)+len(f.Writer)+128
			if size>l.TotalBytes { return NativeStateView{},ErrLimit }
		}
	}
	for _,b:=range s.bindings {
		if len(b.Targets)>l.Targets { return NativeStateView{},ErrLimit }
		size+=len(b.Marker)+len(b.Writer)+128
		for _,id:=range b.Targets { size+=len(id)+32 }
		if size>l.TotalBytes { return NativeStateView{},ErrLimit }
	}
	if size>l.TotalBytes { return NativeStateView{},ErrLimit }
	out:=NativeStateView{Rows:make([]Row,0,len(s.rows)),Bindings:make([]Binding,0,len(s.bindings))}
	for _,id:=range sortedKeys(s.rows) { out.Rows=append(out.Rows,cloneRow(s.rows[id])) }
	for _,marker:=range sortedKeys(s.bindings) { out.Bindings=append(out.Bindings,cloneBinding(s.bindings[marker])) }
	return out,nil
}

// ProjectNativeWindowChecked retains the exact v1 native envelope/causal,
// guard/inverse, concurrent-edit and permanent-delete rules. It adds one
// deterministic semantic veto BEFORE each tentative whole group installs its
// state or inverse receipt. A later repairing group cannot hide an invalid
// earlier group. The original Project/ProjectNativeWindow bodies stay exact.
// A complete-window result is still provisional; local append is not global
// conflict acceptance. This bounded reference fold is not an incremental
// keystroke engine and does not activate any native handler or public route.
func ProjectNativeWindowChecked(base Checkpoint, nodes []NativeCausalNode, nativeFrontier []string,
	limits Limits, validate NativeStateValidator) (CheckedNativeProjection, error) {
	if validate==nil { return CheckedNativeProjection{},ErrMissingNativeValidator }
	checks,copiedRows:=0,0
	check:=func(candidate state)(bool,error){
		view,err:=checkedNativeStateView(candidate,limits)
		if err!=nil { return false,err }
		checks++
		copiedRows+=len(view.Rows)
		return validate(view)==nil,nil
	}
	s, covered, events, foreign, work, err := admitNativeWindow(base, nodes, nativeFrontier, limits)
	if err != nil { return CheckedNativeProjection{}, err }
	graph, err := orderEvents(base.Activation, covered, events, &work)
	if err != nil { return CheckedNativeProjection{}, err }
	for _, id := range graph.order {
		if !graph.ready[id] { return CheckedNativeProjection{}, ErrIncompleteNativeWindow }
	}
	// Native derived IDs are reserved even when a group's projection conflicts.
	// A collision never falls through to update/upsert an existing physical row.
	reserved := map[string]string{}
	for id := range s.rows { reserved[id] = "checkpoint" }
	for _, id := range graph.order {
		e := events[id]
		if e.group == nil { continue }
		for _, nativeID := range e.nativeIDs {
			if owner, found := reserved[nativeID]; found && owner != id {
				return CheckedNativeProjection{}, ErrCollision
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
				if len(allPermanent) > limits.Records { return CheckedNativeProjection{}, ErrLimit }
			}
		}
	}
	dead := map[string]bool{}
	for _, id := range base.PermanentIDs { dead[id] = true }
	applyPermanent(&s, dead)
	accepted,err:=check(s)
	if err!=nil { return CheckedNativeProjection{},err }
	if !accepted { return CheckedNativeProjection{},ErrInvalidCheckpoint }
	retainedReceiptBytes := 0
	p := Projection{Provisional: true, epoch: base.Activation,
		receipts: make(map[string]receipt), Work: work}
	for _, id := range graph.order {
		e := events[id]
		if foreign[id] { continue } // Causality only; never an editor operation or outcome.
		if !graph.ready[id] {
			code := MissingParent
			if e.missingAncestry { code = MissingAncestry }
			p.Outcomes = append(p.Outcomes, Outcome{id, Pending, code,
				append([]string(nil), graph.missing[id]...)})
			continue
		}
		if e.group == nil {
			for _, recordID := range e.deletes { dead[recordID] = true }
			if len(dead) > limits.Records { return CheckedNativeProjection{}, ErrLimit }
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
			return CheckedNativeProjection{}, ErrLimit
		}
		receiptBytes := receiptSize(s, e)
		if receiptBytes > limits.TotalBytes-retainedReceiptBytes {
			return CheckedNativeProjection{}, ErrLimit
		}
		next, rec, code := applyGroup(s, e, covered, graph.ancestors[id], concurrentDeletes(e, events, graph, dead), p.receipts, limits)
		if code != "" {
			p.Outcomes = append(p.Outcomes, Outcome{id, Conflict, code, nil})
			continue
		}
		accepted,err:=check(next)
		if err!=nil { return CheckedNativeProjection{},err }
		if !accepted {
			p.Outcomes=append(p.Outcomes,Outcome{id,Conflict,SemanticProjection,nil})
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
	if !sameNativeIDs(p.Frontier, nativeFrontier) {
		return CheckedNativeProjection{}, ErrIncompleteNativeWindow
	}
	finalAccepted,err:=check(s)
	if err!=nil { return CheckedNativeProjection{},err }
	return CheckedNativeProjection{Projection:p,FinalStateAccepted:finalAccepted,
		ValidationCalls:checks,ValidationRowsCopied:copiedRows}, nil
}

