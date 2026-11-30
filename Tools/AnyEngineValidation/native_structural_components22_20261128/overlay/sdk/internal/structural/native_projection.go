package structural

import (
	"encoding/json"
	"crypto/sha256"
	"encoding/hex"
	"sort"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
)

// BuildNativeProjectionBatch recomputes the complete bounded projection from
// its inputs, then encodes row, lineage, outcome and inverse-receipt cells for
// the real native transaction boundary. It never trusts a caller-mutated
// Projection. Checkpoint and Change values remain DATA: the Object must verify
// their actual signed DAG, exact native frontier and current authority first.
//
// This first bridge deliberately accepts no invented causal placeholders.
// An interleaved non-editor ancestor must be handled by a separately verified
// native causal-window adapter; missing ancestry remains Pending in Project.
// The native read path must not certify a Pending projection as exact/current.
func BuildNativeProjectionBatch(base Checkpoint, changes []crdt.Change, nativeFrontier []string,
	limits Limits) (Projection, crdt.StructuralProjectionBatch, error) {
	if len(nativeFrontier) == 0 || len(nativeFrontier) > limits.Parents {
		return Projection{}, crdt.StructuralProjectionBatch{}, ErrLimit
	}
	p, err := Project(base, changes, limits)
	if err != nil { return Projection{}, crdt.StructuralProjectionBatch{}, err }
	checkpointBytes, err := json.Marshal(base)
	if err != nil { return Projection{}, crdt.StructuralProjectionBatch{}, err }
	batch := crdt.StructuralProjectionBatch{
		SpaceID: base.Scope.SpaceID, ObjectID: base.Scope.ObjectID,
		Dataset: base.Scope.Dataset, Epoch: base.Activation,
		CheckpointSHA256: projectionDigest(checkpointBytes),
		NativeFrontier: append([]string(nil), nativeFrontier...),
	}
	inputs := make(map[string]bool, len(base.Ancestors)+len(changes))
	for _, id := range base.Ancestors { inputs[id] = true }
	for _, ch := range changes { inputs[ch.ChangeId] = true }
	for id := range inputs { batch.NativeInputIDs = append(batch.NativeInputIDs, id) }
	sort.Strings(batch.NativeInputIDs)
	frontierSeen := make(map[string]bool, len(nativeFrontier))
	for _, id := range nativeFrontier {
		if !inputs[id] || frontierSeen[id] {
			return Projection{}, crdt.StructuralProjectionBatch{}, ErrInput
		}
		frontierSeen[id] = true
	}
	sort.Strings(batch.NativeFrontier)
	batch.Documents = append(batch.Documents, crdt.StructuralProjectionDocument{
		Kind: "checkpoint", ID: base.Activation, Body: checkpointBytes,
	})
	add := func(kind, id string, value any) error {
		raw, err := json.Marshal(value)
		if err != nil { return err }
		batch.Documents = append(batch.Documents, crdt.StructuralProjectionDocument{Kind: kind, ID: id, Body: raw})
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
		value := struct{ ID string; Permanent bool }{id, true}
		if err = add("permanent", id, value); err != nil { return Projection{}, crdt.StructuralProjectionBatch{}, err }
	}
	for _, id := range sortedKeys(p.receipts) {
		r := p.receipts[id]
		// Export only the exact receipt produced in this fold. Nothing is
		// reconstructed from a caller's mutable completion/status response.
		value := struct {
			ChangeID string
			Group Group
			Before map[string]Row
			After map[string]Row
			BeforeBindings map[string]Binding
			AfterBindings map[string]Binding
			BirthIDs []string
		}{r.id, r.group, r.before, r.after, r.beforeBindings, r.afterBindings, r.birthIDs}
		if err = add("receipt", id, value); err != nil { return Projection{}, crdt.StructuralProjectionBatch{}, err }
	}
	return p, batch, nil
}

func projectionDigest(raw []byte) string {
	sum := sha256.Sum256(raw)
	return hex.EncodeToString(sum[:])
}
