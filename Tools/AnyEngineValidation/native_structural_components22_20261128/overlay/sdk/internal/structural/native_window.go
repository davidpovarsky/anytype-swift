package structural

import (
	"encoding/json"
	"errors"
	"sort"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
)

var ErrIncompleteNativeWindow = errors.New("structural: incomplete native causal window")

// NativeCausalNode is DATA from one native object, not an authentication token.
// The Object adapter verifies the real raw CID/signature, ACL-at-record and
// decrypted envelope before constructing it. A detached caller can construct
// this value but obtains no native authority by doing so.
//
// Foreign datasets retain their actual native parents and payload digests.
// Editor must be non-nil exactly when DataType equals the selected editor
// dataset; an editor payload cannot be hidden behind an opaque placeholder.
type NativeCausalNode struct {
	ChangeID, Creator, ACLHeadID, DataType string
	RawSHA256, PayloadSHA256 string
	Parents []string
	Editor *crdt.Change
}

// ProjectNativeWindow is the closed-ancestry adapter to the exact frozen v2
// reducer. The original Project entry point and fifteen controls are unchanged.
// Other datasets participate in causal order only, never as invented editor
// changes. A missing node, head, envelope join or bounded prefix refuses the
// whole result. The output still describes a provisional frontier, not global
// finality, current-reader authority, or a native commit.
func ProjectNativeWindow(base Checkpoint, nodes []NativeCausalNode, nativeFrontier []string,
	limits Limits) (Projection, error) {
	s, covered, events, foreign, work, err := admitNativeWindow(base, nodes, nativeFrontier, limits)
	if err != nil { return Projection{}, err }
	graph, err := orderEvents(base.Activation, covered, events, &work)
	if err != nil { return Projection{}, err }
	for _, id := range graph.order {
		if !graph.ready[id] { return Projection{}, ErrIncompleteNativeWindow }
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
	if !sameNativeIDs(p.Frontier, nativeFrontier) {
		return Projection{}, ErrIncompleteNativeWindow
	}
	return p, nil
}

func admitNativeWindow(base Checkpoint, nodes []NativeCausalNode, frontier []string, l Limits) (
	state, map[string]bool, map[string]decoded, map[string]bool, Work, error) {
	bad := func(err error) (state, map[string]bool, map[string]decoded, map[string]bool, Work, error) {
		return state{}, nil, nil, nil, Work{}, err
	}
	if !l.valid() || len(nodes) > l.Events || len(frontier) == 0 || len(frontier) > l.Parents {
		return bad(ErrLimit)
	}
	s, covered, total, err := checkpoint(base, l)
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
		if node.DataType == base.Scope.Dataset {
			if node.Editor == nil { return bad(ErrInput) }
			ch := *node.Editor
			if ch.ChangeId != node.ChangeID || ch.Creator != node.Creator || ch.ACLHeadId != node.ACLHeadID ||
				ch.Dataset != node.DataType || !sameNativeOrderedIDs(ch.PrevIds, node.Parents) {
				return bad(ErrInput)
			}
			var used int
			e, used, err = decode(base.Scope, ch, l)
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

func nativeDigest(s string) bool {
	if len(s) != 64 { return false }
	for _, b := range []byte(s) {
		if b < '0' || b > '9' {
			if b < 'a' || b > 'f' { return false }
		}
	}
	return true
}

func sameNativeOrderedIDs(a, b []string) bool {
	if len(a) != len(b) { return false }
	for i := range a { if a[i] != b[i] { return false } }
	return true
}

func sameNativeIDs(a, b []string) bool {
	if len(a) != len(b) { return false }
	aa, bb := append([]string(nil), a...), append([]string(nil), b...)
	sort.Strings(aa)
	sort.Strings(bb)
	return sameNativeOrderedIDs(aa, bb)
}

// BuildNativeCausalProjectionBatch encodes only a freshly recomputed closed
// window. The checkpoint and node data must still be admitted by the native
// Object owner. No caller-supplied Projection or completion receipt is accepted.
func BuildNativeCausalProjectionBatch(base Checkpoint, nodes []NativeCausalNode,
	nativeFrontier []string, limits Limits) (Projection, crdt.StructuralProjectionBatch, error) {
	p, err := ProjectNativeWindow(base, nodes, nativeFrontier, limits)
	if err != nil { return Projection{}, crdt.StructuralProjectionBatch{}, err }
	checkpointBytes, err := json.Marshal(base)
	if err != nil { return Projection{}, crdt.StructuralProjectionBatch{}, err }
	batch := crdt.StructuralProjectionBatch{
		SpaceID:base.Scope.SpaceID, ObjectID:base.Scope.ObjectID, Dataset:base.Scope.Dataset,
		Epoch:base.Activation, CheckpointSHA256:projectionDigest(checkpointBytes),
		NativeFrontier:append([]string(nil), nativeFrontier...),
	}
	inputs := make(map[string]bool, len(base.Ancestors)+len(nodes))
	for _, id := range base.Ancestors { inputs[id] = true }
	for _, node := range nodes { inputs[node.ChangeID] = true }
	for id := range inputs { batch.NativeInputIDs = append(batch.NativeInputIDs, id) }
	sort.Strings(batch.NativeInputIDs)
	sort.Strings(batch.NativeFrontier)
	batch.Documents = append(batch.Documents, crdt.StructuralProjectionDocument{
		Kind:"checkpoint", ID:base.Activation, Body:checkpointBytes,
	})
	add := func(kind, id string, value any) error {
		raw, err := json.Marshal(value)
		if err != nil { return err }
		batch.Documents = append(batch.Documents, crdt.StructuralProjectionDocument{Kind:kind, ID:id, Body:raw})
		return nil
	}
	for _, row := range p.Rows {
		if err = add("row", row.ID, row); err != nil { return Projection{}, crdt.StructuralProjectionBatch{}, err }
	}
	for _, binding := range p.Bindings {
		if err = add("binding", binding.Marker, binding); err != nil { return Projection{}, crdt.StructuralProjectionBatch{}, err }
	}
	for _, outcome := range p.Outcomes {
		if err = add("outcome", outcome.ChangeID, outcome); err != nil { return Projection{}, crdt.StructuralProjectionBatch{}, err }
	}
	for _, id := range p.PermanentIDs {
		value := struct{ ID string; Permanent bool }{id,true}
		if err = add("permanent", id, value); err != nil { return Projection{}, crdt.StructuralProjectionBatch{}, err }
	}
	for _, id := range sortedKeys(p.receipts) {
		r := p.receipts[id]
		value := struct {
			ChangeID string; Group Group; Before map[string]Row; After map[string]Row
			BeforeBindings map[string]Binding; AfterBindings map[string]Binding; BirthIDs []string
		}{r.id,r.group,r.before,r.after,r.beforeBindings,r.afterBindings,r.birthIDs}
		if err = add("receipt", id, value); err != nil { return Projection{}, crdt.StructuralProjectionBatch{}, err }
	}
	return p,batch,nil
}
