package structural

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"sort"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
)

// A signed but UNAPPENDED candidate has no local OrderId/AddSeq. Do not invent
// either to pass a replay decoder. This separate DATA preflight requires both
// to be empty/zero and uses the exact same whole-window algorithm, with that
// sole candidate's decoder selected explicitly. Actual Object authenticates
// the prepared native bytes and supplies the complete current prefix/window.
// The result is a provisional preview, never a stored/current certificate.
func PreflightPreparedEditorLifecycleWindow(checkpoint EditorLifecycleCheckpoint,
	nodes []NativeCausalNode, currentFrontier []string, candidate NativeCausalNode,
	limits Limits, validate NativeStateValidator) (EditorLifecycleProjection, error) {
	if !limits.valid() || len(nodes) >= limits.Events ||
		len(currentFrontier) > limits.Parents || len(candidate.Parents) > limits.Parents {
		return EditorLifecycleProjection{}, ErrLimit
	}
	if len(currentFrontier) == 0 || candidate.DataType != EditorLifecycleNativeDataType ||
		candidate.Editor == nil || candidate.Editor.DataVersion != EditorLifecycleDataVersion ||
		candidate.Editor.VersionId != "" || candidate.Editor.AddSeq != 0 ||
		!validID(candidate.ChangeID) || !sameNativeIDs(candidate.Parents, currentFrontier) {
		return EditorLifecycleProjection{}, ErrInput
	}
	// Copy only the bounded node vector; each decoder owns its group data.
	// The caller retains the immutable captured payload arenas through return.
	all := make([]NativeCausalNode, 0, len(nodes)+1)
	all = append(all, nodes...)
	all = append(all, candidate)
	return projectPreparedEditorLifecycleWindow(checkpoint, all, []string{candidate.ChangeID},
		limits, validate, candidate.ChangeID)
}

// ValidatePreparedEditorLifecycleNativeChange accepts only an unpositioned,
// already-authenticated native candidate as DATA. It supplies no native proof.
func ValidatePreparedEditorLifecycleNativeChange(scope Scope, epoch, nativeDataType string,
	change crdt.Change, limits Limits) (Group, error) {
	if !limits.valid() || !validScope(scope) || !validID(epoch) ||
		nativeDataType != EditorLifecycleNativeDataType ||
		change.Dataset != scope.Dataset || change.DataVersion != EditorLifecycleDataVersion {
		return Group{}, ErrScope
	}
	decoded, _, err := decodePreparedEditorLifecycle(scope, change, limits)
	if err != nil {
		return Group{}, err
	}
	if decoded.group == nil || decoded.group.Epoch != epoch {
		return Group{}, ErrInvalidGroup
	}
	return *decoded.group, nil
}

func decodePreparedEditorLifecycle(scope Scope, ch crdt.Change, limits Limits) (decoded, int, error) {
	if ch.SpaceId != scope.SpaceID || ch.ObjectId != scope.ObjectID || ch.Dataset != scope.Dataset {
		return decoded{}, 0, ErrScope
	}
	if ch.Local || ch.Injected || !validID(ch.ChangeId) || ch.VersionId != "" || ch.AddSeq != 0 ||
		!validID(ch.Creator) || !validID(ch.ACLHeadId) || ch.DataVersion != EditorLifecycleDataVersion {
		return decoded{}, 0, inputError("prepared native envelope is incomplete, already positioned or local-only")
	}
	if len(ch.PrevIds) > limits.Parents || len(ch.Records) > limits.Records || len(ch.TraceIds) > limits.Fields {
		return decoded{}, 0, ErrLimit
	}
	e := decoded{id: ch.ChangeId, dataset: ch.Dataset, creator: ch.Creator,
		acl: ch.ACLHeadId, localVersion: ch.VersionId,
		parents:         append([]string(nil), ch.PrevIds...),
		missingAncestry: ch.PrevIds == nil || len(ch.PrevIds) == 0}
	seen := make(map[string]bool, len(e.parents))
	for _, parent := range e.parents {
		if !validID(parent) || parent == e.id || seen[parent] {
			return decoded{}, 0, inputError("invalid or duplicate native parent")
		}
		seen[parent] = true
	}
	ids, err := crdt.ResolveRecordIds(ch)
	if err != nil {
		return decoded{}, 0, fmt.Errorf("%w: %v", ErrInput, err)
	}
	for _, id := range ids {
		if !validID(id) {
			return decoded{}, 0, inputError("invalid native record identity")
		}
	}
	e.nativeIDs = append([]string(nil), ids...)
	metadataBytes := len(ch.SpaceId) + len(ch.ObjectId) + len(ch.Dataset) + len(ch.ChangeId) +
		len(ch.Creator) + len(ch.ACLHeadId) + len(ch.DataVersion)
	for _, parent := range ch.PrevIds {
		metadataBytes += len(parent) + 32
	}
	for _, trace := range ch.TraceIds {
		if len(trace) > 1024 {
			return decoded{}, 0, ErrLimit
		}
		metadataBytes += len(trace) + 32
	}
	for _, id := range ids {
		metadataBytes += len(id) + 32
	}
	if metadataBytes > limits.TotalBytes {
		return decoded{}, 0, ErrLimit
	}
	if ch.DataVersion != EditorLifecycleDataVersion {
		// Unsupported non-delete operations are retained conflicts. Ordinary
		// permanent delete still wins, including a delete racing before create.
		for i, record := range ch.Records {
			if len(record.Ops) > limits.Fields {
				return decoded{}, 0, ErrLimit
			}
			for _, op := range record.Ops {
				if op.Type == crdt.OpDelete {
					e.deletes = append(e.deletes, ids[i])
				} else {
					e.legacyWrites = true
				}
			}
		}
		if len(e.deletes) == 0 {
			e.legacyWrites = true
		}
		sort.Strings(e.deletes)
		e.deletes = unique(e.deletes)
		// We deliberately do not interpret arbitrary legacy payloads. Duplicate
		// legacy IDs in a supplied window are refused rather than certifying
		// unexamined payload equality.
		return e, metadataBytes, nil
	}
	if len(ch.Records) == 0 {
		return decoded{}, 0, ErrInvalidGroup
	}
	body, err := nativeString(ch.Records[0], editorLifecycleEventField, limits.GroupBytes)
	if err != nil {
		return decoded{}, 0, err
	}
	var g Group
	dec := json.NewDecoder(bytes.NewReader(body))
	dec.DisallowUnknownFields()
	if err := dec.Decode(&g); err != nil {
		return decoded{}, 0, ErrInvalidGroup
	}
	var extra any
	if err := dec.Decode(&extra); err != io.EOF {
		return decoded{}, 0, ErrInvalidGroup
	}
	canonical, err := json.Marshal(g)
	if err != nil || !bytes.Equal(canonical, body) {
		return decoded{}, 0, fmt.Errorf("%w: noncanonical or duplicate payload keys", ErrInvalidGroup)
	}
	if err := validateEditorLifecycleGroup(scope, g, limits); err != nil {
		return decoded{}, 0, err
	}
	if len(ch.Records) != 1+len(g.Births) {
		return decoded{}, 0, ErrInvalidGroup
	}
	size := len(body)
	for i, birth := range g.Births {
		expected, err := json.Marshal(birth)
		if err != nil {
			return decoded{}, 0, err
		}
		actual, err := nativeString(ch.Records[i+1], editorLifecycleBirthField, limits.GroupBytes)
		if err != nil || !bytes.Equal(actual, expected) {
			return decoded{}, 0, ErrInvalidGroup
		}
		size += len(actual)
	}
	// Envelope binding excludes AddSeq, ApplySeq, Timestamp and VersionId.
	// Those are local/advisory values, not replicated identities or order.
	header, err := json.Marshal(struct {
		Scope             Scope
		ID, Creator, ACL  string
		Parents, TraceIDs []string
		Body              []byte
	}{scope, e.id, e.creator, e.acl, e.parents, ch.TraceIds, body})
	if err != nil {
		return decoded{}, 0, err
	}
	e.binding = header
	e.group = &g
	e.birthIDs = append([]string(nil), ids[1:]...)
	return e, size + len(header) + metadataBytes, nil
}

func admitPreparedEditorLifecycleWindow(base Checkpoint, nodes []NativeCausalNode, frontier []string, l Limits, preparedID string) (
	state, map[string]bool, map[string]decoded, map[string]bool, Work, error) {
	bad := func(err error) (state, map[string]bool, map[string]decoded, map[string]bool, Work, error) {
		return state{}, nil, nil, nil, Work{}, err
	}
	if !l.valid() || len(nodes) > l.Events || len(frontier) == 0 || len(frontier) > l.Parents {
		return bad(ErrLimit)
	}
	s, covered, total, err := checkpointEditorLifecycle(base, l)
	if err != nil {
		return bad(err)
	}
	events := make(map[string]decoded, len(nodes))
	foreign := make(map[string]bool, len(nodes))
	for _, node := range nodes {
		if !validID(node.ChangeID) || !validID(node.Creator) || !validID(node.ACLHeadID) ||
			(node.DataType != "" && !validID(node.DataType)) ||
			!nativeDigest(node.RawSHA256) || !nativeDigest(node.PayloadSHA256) ||
			len(node.Parents) == 0 || len(node.Parents) > l.Parents {
			return bad(ErrInput)
		}
		if covered[node.ChangeID] {
			return bad(ErrInput)
		}
		if _, duplicate := events[node.ChangeID]; duplicate {
			return bad(ErrCollision)
		}
		parents := make(map[string]bool, len(node.Parents))
		for _, parent := range node.Parents {
			if !validID(parent) || parent == node.ChangeID || parents[parent] {
				return bad(ErrInput)
			}
			parents[parent] = true
			total += len(parent) + 32
		}
		total += len(node.ChangeID) + len(node.Creator) + len(node.ACLHeadID) + len(node.DataType) + 512
		if total > l.TotalBytes {
			return bad(ErrLimit)
		}
		var e decoded
		if node.DataType == base.Scope.Dataset || node.DataType == EditorLifecycleNativeDataType {
			if node.Editor == nil {
				return bad(ErrInput)
			}
			ch := *node.Editor
			if ch.ChangeId != node.ChangeID || ch.Creator != node.Creator || ch.ACLHeadId != node.ACLHeadID ||
				ch.Dataset != base.Scope.Dataset || !sameNativeOrderedIDs(ch.PrevIds, node.Parents) ||
				(node.DataType == EditorLifecycleNativeDataType && ch.DataVersion != EditorLifecycleDataVersion) {
				return bad(ErrInput)
			}
			var used int
			if node.ChangeID == preparedID {
				e, used, err = decodePreparedEditorLifecycle(base.Scope, ch, l)
			} else {
				e, used, err = decodeEditorLifecycle(base.Scope, ch, l)
			}
			if err != nil {
				return bad(err)
			}
			total += used
			if total > l.TotalBytes {
				return bad(ErrLimit)
			}
		} else {
			if node.Editor != nil {
				return bad(ErrInput)
			}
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
				if _, found := events[parent]; !found {
					return bad(ErrIncompleteNativeWindow)
				}
			}
		}
	}
	seen := make(map[string]bool, len(frontier))
	for _, head := range frontier {
		if !validID(head) || seen[head] {
			return bad(ErrInput)
		}
		seen[head] = true
		if !covered[head] {
			if _, found := events[head]; !found {
				return bad(ErrIncompleteNativeWindow)
			}
		}
	}
	return s, covered, events, foreign, Work{InputChanges: len(nodes), UniqueChanges: len(nodes)}, nil
}

func projectPreparedEditorLifecycleWindow(checkpoint EditorLifecycleCheckpoint, nodes []NativeCausalNode, nativeFrontier []string,
	limits Limits, validate NativeStateValidator, preparedID string) (EditorLifecycleProjection, error) {
	if checkpoint.Version != EditorLifecycleDataVersion {
		return EditorLifecycleProjection{}, ErrInvalidCheckpoint
	}
	base := checkpoint.Base
	if validate == nil {
		return EditorLifecycleProjection{}, ErrMissingNativeValidator
	}
	checks, copiedRows := 0, 0
	check := func(candidate state) (bool, error) {
		view, err := checkedNativeStateView(candidate, limits)
		if err != nil {
			return false, err
		}
		checks++
		copiedRows += len(view.Rows)
		return validate(view) == nil, nil
	}
	s, covered, events, foreign, work, err := admitPreparedEditorLifecycleWindow(base, nodes, nativeFrontier, limits, preparedID)
	if err != nil {
		return EditorLifecycleProjection{}, err
	}
	graph, err := orderEvents(base.Activation, covered, events, &work)
	if err != nil {
		return EditorLifecycleProjection{}, err
	}
	for _, id := range graph.order {
		if !graph.ready[id] {
			return EditorLifecycleProjection{}, ErrIncompleteNativeWindow
		}
	}
	// Native derived IDs are reserved even when a group's projection conflicts.
	// A collision never falls through to update/upsert an existing physical row.
	reserved := map[string]string{}
	for id := range s.rows {
		reserved[id] = "checkpoint"
	}
	for _, id := range graph.order {
		e := events[id]
		if e.group == nil {
			continue
		}
		for _, nativeID := range e.nativeIDs {
			if owner, found := reserved[nativeID]; found && owner != id {
				return EditorLifecycleProjection{}, ErrCollision
			}
			reserved[nativeID] = id
		}
	}
	allPermanent := map[string]bool{}
	for _, id := range base.PermanentIDs {
		allPermanent[id] = true
	}
	for _, id := range graph.order {
		if graph.ready[id] {
			for _, recordID := range events[id].deletes {
				allPermanent[recordID] = true
				if len(allPermanent) > limits.Records {
					return EditorLifecycleProjection{}, ErrLimit
				}
			}
		}
	}
	dead := map[string]bool{}
	for _, id := range base.PermanentIDs {
		dead[id] = true
	}
	applyPermanent(&s, dead)
	accepted, err := check(s)
	if err != nil {
		return EditorLifecycleProjection{}, err
	}
	if !accepted {
		return EditorLifecycleProjection{}, ErrInvalidCheckpoint
	}
	retainedReceiptBytes := 0
	p := Projection{Provisional: true, epoch: base.Activation,
		receipts: make(map[string]receipt), Work: work}
	for _, id := range graph.order {
		e := events[id]
		if foreign[id] {
			continue
		} // Causality only; never an editor operation or outcome.
		if !graph.ready[id] {
			code := MissingParent
			if e.missingAncestry {
				code = MissingAncestry
			}
			p.Outcomes = append(p.Outcomes, Outcome{id, Pending, code,
				append([]string(nil), graph.missing[id]...)})
			continue
		}
		if e.group == nil {
			for _, recordID := range e.deletes {
				dead[recordID] = true
			}
			if len(dead) > limits.Records {
				return EditorLifecycleProjection{}, ErrLimit
			}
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
			return EditorLifecycleProjection{}, ErrLimit
		}
		if !editorLifecycleBindingRoom(s, e, limits) {
			return EditorLifecycleProjection{}, ErrLimit
		}
		receiptBytes := receiptSize(s, e)
		if receiptBytes > limits.TotalBytes-retainedReceiptBytes {
			return EditorLifecycleProjection{}, ErrLimit
		}
		next, rec, code := applyEditorLifecycleGroup(s, e, covered, graph.ancestors[id], concurrentDeletes(e, events, graph, dead), p.receipts, limits)
		if code != "" {
			p.Outcomes = append(p.Outcomes, Outcome{id, Conflict, code, nil})
			continue
		}
		accepted, err := check(next)
		if err != nil {
			return EditorLifecycleProjection{}, err
		}
		if !accepted {
			p.Outcomes = append(p.Outcomes, Outcome{id, Conflict, SemanticProjection, nil})
			continue
		}
		s = next
		retainedReceiptBytes += receiptBytes
		p.Work.CandidateRowsCopied += len(s.rows)
		p.receipts[id] = rec
		p.Outcomes = append(p.Outcomes, Outcome{id, Applied, "", nil})
	}
	applyPermanent(&s, dead)
	for _, id := range sortedKeys(s.rows) {
		p.Rows = append(p.Rows, cloneRow(s.rows[id]))
	}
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
		if !graph.ready[id] {
			continue
		}
		heads[id] = true
		for _, parent := range events[id].parents {
			delete(heads, parent)
		}
	}
	p.Frontier = sortedKeys(heads)
	if !sameNativeIDs(p.Frontier, nativeFrontier) {
		return EditorLifecycleProjection{}, ErrIncompleteNativeWindow
	}
	finalAccepted, err := check(s)
	if err != nil {
		return EditorLifecycleProjection{}, err
	}
	checked := CheckedNativeProjection{Projection: p, FinalStateAccepted: finalAccepted,
		ValidationCalls: checks, ValidationRowsCopied: copiedRows}
	retired := make([]string, 0)
	for _, binding := range p.Bindings {
		if len(binding.Targets) == 0 {
			retired = append(retired, binding.Marker)
		}
	}
	return EditorLifecycleProjection{Checked: checked, RetiredMarkers: retired,
		version: EditorLifecycleDataVersion}, nil
}

// BuildPreparedEditorLifecycleProjectionBatch additionally applies the exact
// existing per-cell/document/total encoding gates to the candidate preview.
// No future AddSeq/OrderId or storage watermark is fabricated. Its batch is
// DATA and is not written; replay must independently rebuild after append.
func BuildPreparedEditorLifecycleProjectionBatch(checkpoint EditorLifecycleCheckpoint,
	currentNodes []NativeCausalNode, currentFrontier []string, candidate NativeCausalNode,
	limits Limits, validate NativeStateValidator) (
	EditorLifecycleProjection, crdt.StructuralProjectionBatch, error) {
	empty := func(err error) (EditorLifecycleProjection, crdt.StructuralProjectionBatch, error) {
		return EditorLifecycleProjection{}, crdt.StructuralProjectionBatch{}, err
	}
	fold, err := PreflightPreparedEditorLifecycleWindow(checkpoint, currentNodes, currentFrontier,
		candidate, limits, validate)
	if err != nil {
		return empty(err)
	}
	// Preflight has bounded currentNodes before this additional owned vector.
	nodes := make([]NativeCausalNode, 0, len(currentNodes)+1)
	nodes = append(nodes, currentNodes...)
	nodes = append(nodes, candidate)
	nativeFrontier := []string{candidate.ChangeID}
	p := fold.Checked.Projection
	base := checkpoint.Base
	checkpointBytes, err := json.Marshal(checkpoint)
	if err != nil {
		return empty(err)
	}
	// The transaction's unchanged format admits at most 1 MiB per cell and
	// 32 MiB of complete body/key/manifest accounting. Inputs have already
	// passed the reducer's logical bounds; these are encoding/storage bounds,
	// not an allocator or process-RSS guarantee.
	if len(checkpointBytes) == 0 || len(checkpointBytes) > 1<<20 {
		return empty(ErrLimit)
	}
	batch := crdt.StructuralProjectionBatch{
		SpaceID: base.Scope.SpaceID, ObjectID: base.Scope.ObjectID, Dataset: base.Scope.Dataset,
		Epoch: base.Activation, CheckpointSHA256: projectionDigest(checkpointBytes),
		NativeFrontier: append([]string(nil), nativeFrontier...),
	}
	if len(base.Ancestors) > 4352-len(nodes) {
		return empty(ErrLimit)
	}
	inputs := make(map[string]bool, len(base.Ancestors)+len(nodes))
	for _, id := range base.Ancestors {
		inputs[id] = true
	}
	for _, node := range nodes {
		inputs[node.ChangeID] = true
	}
	if len(inputs) > 4352 {
		return empty(ErrLimit)
	}
	for id := range inputs {
		batch.NativeInputIDs = append(batch.NativeInputIDs, id)
	}
	sort.Strings(batch.NativeInputIDs)
	sort.Strings(batch.NativeFrontier)
	// Key overhead is conservatively charged without depending on storage's
	// base64 key implementation. Never expose a partial encoded batch.
	total := 0
	addRaw := func(kind, id string, body []byte) error {
		if len(batch.Documents) >= 8192 || len(body) == 0 || len(body) > 1<<20 {
			return ErrLimit
		}
		charge := len(body) + 2*len(id) + len(kind) + 512
		if charge > (32<<20)-total {
			return ErrLimit
		}
		total += charge
		batch.Documents = append(batch.Documents, crdt.StructuralProjectionDocument{
			Kind: kind, ID: id, Body: body,
		})
		return nil
	}
	if err = addRaw("checkpoint", base.Activation, checkpointBytes); err != nil {
		return empty(err)
	}
	add := func(kind, id string, value any) error {
		body, err := json.Marshal(value)
		if err != nil {
			return err
		}
		return addRaw(kind, id, body)
	}
	for _, row := range p.Rows {
		if err = add("row", row.ID, row); err != nil {
			return empty(err)
		}
	}
	for _, binding := range p.Bindings {
		if err = add("binding", binding.Marker, binding); err != nil {
			return empty(err)
		}
	}
	for _, outcome := range p.Outcomes {
		if err = add("outcome", outcome.ChangeID, outcome); err != nil {
			return empty(err)
		}
	}
	for _, id := range p.PermanentIDs {
		value := struct {
			ID        string
			Permanent bool
		}{id, true}
		if err = add("permanent", id, value); err != nil {
			return empty(err)
		}
	}
	for _, id := range sortedKeys(p.receipts) {
		r := p.receipts[id]
		value := struct {
			ChangeID       string
			Group          Group
			Before         map[string]Row
			After          map[string]Row
			BeforeBindings map[string]Binding
			AfterBindings  map[string]Binding
			BirthIDs       []string
		}{r.id, r.group, r.before, r.after, r.beforeBindings, r.afterBindings, r.birthIDs}
		if err = add("receipt", id, value); err != nil {
			return empty(err)
		}
	}
	return fold, batch, nil
}
