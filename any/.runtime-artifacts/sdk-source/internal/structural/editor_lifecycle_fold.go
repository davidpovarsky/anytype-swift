package structural

import (
	"bytes"
	"encoding/json"
)

// Every native-row precondition and effect below is inherited unchanged from
// the original reducer, except the explicit v2 binding-table transitions.
// In particular Write+Consume of the same row remains rejected by decode,
// consume targets remain active existing whole-guarded rows, permanent native
// tombstones dominate, and an applied receipt has only one inverse successor.
// No local VersionId/AddSeq participates in replicated order.

func editorLifecycleBindingRoom(s state,e decoded,l Limits) bool {
	count:=len(s.bindings)
	for _,move:=range e.group.Moves {
		if _,exists:=s.bindings[move.Marker];!exists && move.BeforeWriter=="" { count++ }
		if count>l.Bindings { return false }
	}
	return true
}

// This prepares payload DATA from the exact applied v2 receipt. Reactivation
// keeps the marker and requires the original inverse chain. Neither this
// helper nor its private grammar tag is native authentication or authorization.
func InverseEditorLifecycle(p EditorLifecycleProjection,changeID string,kind Kind)(Group,error) {
	if p.version!=EditorLifecycleDataVersion || !p.Checked.FinalStateAccepted {
		return Group{},ErrUnsupportedInverse
	}
	return Inverse(p.Checked.Projection,changeID,kind)
}

func checkpointEditorLifecycle(base Checkpoint, l Limits) (state, map[string]bool, int, error) {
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
			len(b.Targets) > l.Targets { return bad() } // Empty means retained retired identity in v2 only.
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

func applyEditorLifecycleGroup(s state, e decoded, covered, ancestors map[string]bool, dead map[string]bool,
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
	newBindings:=0
	for _, move := range g.Moves {
		b, exists := s.bindings[move.Marker]
		if move.BeforeWriter=="" {
			if exists || len(move.Before)!=0 || g.Kind!=Structural { return empty,noReceipt,Precondition }
			newBindings++
		} else {
			if !exists || b.Writer!=move.BeforeWriter || !knownWriter(move.BeforeWriter) ||
				!sameStrings(b.Targets,move.Before) { return empty,noReceipt,Precondition }
			if len(b.Targets)==0 && g.Kind!=Undo && g.Kind!=Redo {
				return empty,noReceipt,InvalidInverse
			}
		}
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
	if len(s.bindings)+newBindings>l.Bindings { return empty,noReceipt,Precondition }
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

func admitEditorLifecycleWindow(base Checkpoint, nodes []NativeCausalNode, frontier []string, l Limits) (
	state, map[string]bool, map[string]decoded, map[string]bool, Work, error) {
	return admitEditorLifecycleWindowWithTorah(base,nodes,frontier,l,nil)
}

// The closed optional extension changes neither original v2 decoding nor its
// semantics. A nil extension explicitly refuses the new carrier; it cannot
// become a transparent foreign dataset in a successful v2 projection.
func admitEditorLifecycleWindowWithTorah(base Checkpoint, nodes []NativeCausalNode, frontier []string, l Limits,
	quotes *torahQuoteWindow) (state, map[string]bool, map[string]decoded, map[string]bool, Work, error) {
	bad := func(err error) (state, map[string]bool, map[string]decoded, map[string]bool, Work, error) {
		return state{}, nil, nil, nil, Work{}, err
	}
	if !l.valid() || len(nodes) > l.Events || len(frontier) == 0 || len(frontier) > l.Parents {
		return bad(ErrLimit)
	}
	s, covered, total, err := checkpointEditorLifecycle(base, l)
	if err != nil { return bad(err) }
	events := make(map[string]decoded, len(nodes))
	foreign := make(map[string]bool, len(nodes))
	for _, node := range nodes {
		if !validID(node.ChangeID) || !validID(node.Creator) || !validID(node.ACLHeadID) ||
			(node.DataType != "" && !validID(node.DataType)) ||
			!nativeDigest(node.RawSHA256) || !nativeDigest(node.PayloadSHA256) ||
			len(node.Parents) == 0 || len(node.Parents) > l.Parents {
			return bad(ErrInput)
		}
		if covered[node.ChangeID] { return bad(ErrInput) }
		if _, duplicate := events[node.ChangeID]; duplicate { return bad(ErrCollision) }
		parents := make(map[string]bool, len(node.Parents))
		for _, parent := range node.Parents {
			if !validID(parent) || parent == node.ChangeID || parents[parent] { return bad(ErrInput) }
			parents[parent] = true
			total += len(parent)+32
		}
		total += len(node.ChangeID)+len(node.Creator)+len(node.ACLHeadID)+len(node.DataType)+512
		if total > l.TotalBytes { return bad(ErrLimit) }
		var e decoded
		if node.DataType == TorahQuoteNativeDataType {
			if quotes==nil { return bad(ErrTorahQuoteUnsupported) }
			if node.Editor==nil { return bad(ErrTorahQuoteInput) }
			ch:=*node.Editor
			if ch.ChangeId!=node.ChangeID || ch.Creator!=node.Creator || ch.ACLHeadId!=node.ACLHeadID ||
				!sameNativeOrderedIDs(ch.PrevIds,node.Parents) { return bad(ErrTorahQuoteInput) }
			var quote torahQuoteDecoded
			var used int
			e,quote,used,err=decodeTorahQuote(base.Scope,ch,l,quotes.preparedID==node.ChangeID)
			if err!=nil { return bad(err) }
			if quote.input.Group.Epoch!=base.Activation { return bad(ErrTorahQuoteInput) }
			if quote.ownedBytes>l.TotalBytes-quotes.ownedBytes { return bad(ErrLimit) }
			quotes.ownedBytes+=quote.ownedBytes
			quotes.inputs[node.ChangeID]=quote
			total+=used+quote.ownedBytes
			if total>l.TotalBytes { return bad(ErrLimit) }
		} else if node.DataType == base.Scope.Dataset || node.DataType == EditorLifecycleNativeDataType {
			if node.Editor == nil { return bad(ErrInput) }
			ch := *node.Editor
			if ch.ChangeId != node.ChangeID || ch.Creator != node.Creator || ch.ACLHeadId != node.ACLHeadID ||
				ch.Dataset != base.Scope.Dataset || !sameNativeOrderedIDs(ch.PrevIds, node.Parents) ||
				(node.DataType == EditorLifecycleNativeDataType && ch.DataVersion != EditorLifecycleDataVersion) {
				return bad(ErrInput)
			}
			var used int
			if quotes != nil && quotes.preparedID == node.ChangeID {
				// Only the closed complete-window candidate builder selects
				// this ORIGINAL unpositioned v2 decoder. Stored rows remain
				// subject to the unchanged native-position decoder.
				e, used, err = decodePreparedEditorLifecycle(base.Scope, ch, l)
			} else {
				e, used, err = decodeEditorLifecycle(base.Scope, ch, l)
			}
			if err != nil { return bad(err) }
			total += used
			if total > l.TotalBytes { return bad(ErrLimit) }
		} else {
			if node.Editor != nil { return bad(ErrInput) }
			foreign[node.ChangeID] = true
			e = decoded{id: node.ChangeID, dataset: node.DataType, creator: node.Creator,
				acl: node.ACLHeadID, parents: append([]string(nil), node.Parents...)}
		}
		events[node.ChangeID] = e
	}
	// Closed to the exact checkpoint and supplied native event set. In
	// particular, filtering another dataset out cannot silently erase a parent.
	for _, e := range events {
		for _, parent := range e.parents {
			if !covered[parent] {
				if _, found := events[parent]; !found { return bad(ErrIncompleteNativeWindow) }
			}
		}
	}
	seen := make(map[string]bool, len(frontier))
	for _, head := range frontier {
		if !validID(head) || seen[head] { return bad(ErrInput) }
		seen[head] = true
		if !covered[head] {
			if _, found := events[head]; !found { return bad(ErrIncompleteNativeWindow) }
		}
	}
	return s, covered, events, foreign, Work{InputChanges:len(nodes), UniqueChanges:len(nodes)}, nil
}

func ProjectEditorLifecycleWindow(checkpoint EditorLifecycleCheckpoint, nodes []NativeCausalNode, nativeFrontier []string,
	limits Limits, validate NativeStateValidator) (EditorLifecycleProjection, error) {
	return projectEditorLifecycleWindowWithTorah(checkpoint,nodes,nativeFrontier,limits,validate,nil)
}

// Both grammars use this SAME original causal ordering, state application,
// fixed semantic validation and atomic group outcome. The extra private DATA
// argument cannot be supplied by a public native writer as authority.
func projectEditorLifecycleWindowWithTorah(checkpoint EditorLifecycleCheckpoint, nodes []NativeCausalNode, nativeFrontier []string,
	limits Limits, validate NativeStateValidator,quotes *torahQuoteWindow) (EditorLifecycleProjection, error) {
	if checkpoint.Version!=EditorLifecycleDataVersion { return EditorLifecycleProjection{},ErrInvalidCheckpoint }
	base:=checkpoint.Base
	if validate==nil { return EditorLifecycleProjection{},ErrMissingNativeValidator }
	checks,copiedRows:=0,0
	check:=func(candidate state)(bool,error){
		view,err:=checkedNativeStateView(candidate,limits)
		if err!=nil { return false,err }
		checks++
		copiedRows+=len(view.Rows)
		return validate(view)==nil,nil
	}
	s, covered, events, foreign, work, err := admitEditorLifecycleWindowWithTorah(base, nodes, nativeFrontier, limits,quotes)
	if err != nil { return EditorLifecycleProjection{}, err }
	graph, err := orderEvents(base.Activation, covered, events, &work)
	if err != nil { return EditorLifecycleProjection{}, err }
	for _, id := range graph.order {
		if !graph.ready[id] { return EditorLifecycleProjection{}, ErrIncompleteNativeWindow }
	}
	if quotes!=nil {
		if err=quotes.classify(events,graph,limits);err!=nil { return EditorLifecycleProjection{},err }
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
				return EditorLifecycleProjection{}, ErrCollision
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
				if len(allPermanent) > limits.Records { return EditorLifecycleProjection{}, ErrLimit }
			}
		}
	}
	dead := map[string]bool{}
	for _, id := range base.PermanentIDs { dead[id] = true }
	applyPermanent(&s, dead)
	accepted,err:=check(s)
	if err!=nil { return EditorLifecycleProjection{},err }
	if !accepted { return EditorLifecycleProjection{},ErrInvalidCheckpoint }
	retainedReceiptBytes := 0
	if quotes!=nil { retainedReceiptBytes=quotes.ownedBytes }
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
			if len(dead) > limits.Records { return EditorLifecycleProjection{}, ErrLimit }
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
		if quotes!=nil {
			if code,related:=quotes.refusal(e,p.receipts);code!="" {
				p.Outcomes=append(p.Outcomes,Outcome{id,Conflict,code,related})
				continue
			}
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
			return EditorLifecycleProjection{}, ErrLimit
		}
		if !editorLifecycleBindingRoom(s,e,limits) { return EditorLifecycleProjection{},ErrLimit }
		receiptBytes := receiptSize(s, e)
		if receiptBytes > limits.TotalBytes-retainedReceiptBytes {
			return EditorLifecycleProjection{}, ErrLimit
		}
		next, rec, code := applyEditorLifecycleGroup(s, e, covered, graph.ancestors[id], concurrentDeletes(e, events, graph, dead), p.receipts, limits)
		if code != "" {
			p.Outcomes = append(p.Outcomes, Outcome{id, Conflict, code, nil})
			continue
		}
		accepted,err:=check(next)
		if err!=nil { return EditorLifecycleProjection{},err }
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
		return EditorLifecycleProjection{}, ErrIncompleteNativeWindow
	}
	finalAccepted,err:=check(s)
	if err!=nil { return EditorLifecycleProjection{},err }
	checked:=CheckedNativeProjection{Projection:p,FinalStateAccepted:finalAccepted,
		ValidationCalls:checks,ValidationRowsCopied:copiedRows}
	retired:=make([]string,0)
	for _,binding:=range p.Bindings {
		if len(binding.Targets)==0 { retired=append(retired,binding.Marker) }
	}
	return EditorLifecycleProjection{Checked:checked,RetiredMarkers:retired,
		version:EditorLifecycleDataVersion}, nil
}

