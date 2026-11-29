package object

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"sort"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
)

// This distinct signed control explicitly selects the v2 editor grammar. An
// old activation RECORD remains a verified seed only; it cannot silently opt
// into this version. No handler/Space/HTTP capability registration is added.
const StructuralEditorEpochContract = "pinkha-structural-editor-epoch-v2"
const StructuralEditorEpochDataset = "pinkha_structural_editor_epoch"
const structuralEditorEpochPayloadBytes = 64 << 10

var (
	ErrStructuralEditorEpoch                = errors.New("object: signed editor epoch refused")
	ErrStructuralEditorEpochAmbiguous       = errors.New("object: competing signed editor epochs")
	ErrStructuralEditorEpochInterveningEdit = errors.New("object: editor changed between seed record and explicit epoch")
)

type structuralEditorEpochManifest struct {
	Contract             string
	Grammar              string
	AccountID            string
	Scope                structural.Scope
	OperationID          string
	SeedActivationCID    string
	SeedSHA256           string
	SeedCheckpointSHA256 string
	NativeParents        []string
}

func structuralEditorEpochManifestValid(m structuralEditorEpochManifest) bool {
	if m.Contract != StructuralEditorEpochContract || m.Grammar != structural.EditorLifecycleDataVersion ||
		!structuralHistoryID(m.AccountID) || !structuralHistoryID(m.Scope.SpaceID) ||
		!structuralHistoryID(m.Scope.ObjectID) || m.Scope.Dataset != "editor_blocks" ||
		!migrationintent.ValidID(m.OperationID) || !structuralHistoryID(m.SeedActivationCID) ||
		!migrationintent.ValidID(m.SeedSHA256) || !migrationintent.ValidID(m.SeedCheckpointSHA256) ||
		len(m.NativeParents) == 0 || len(m.NativeParents) > 32 ||
		!sort.StringsAreSorted(m.NativeParents) || !structuralHistoryUnique(m.NativeParents) {
		return false
	}
	for _, id := range m.NativeParents {
		if !structuralHistoryID(id) {
			return false
		}
	}
	return true
}

func structuralEditorEpochEncode(m structuralEditorEpochManifest) ([]byte, error) {
	if !structuralEditorEpochManifestValid(m) {
		return nil, ErrStructuralEditorEpoch
	}
	raw, err := json.Marshal(m)
	if err != nil || len(raw) > structuralEditorEpochPayloadBytes/2 {
		return nil, ErrStructuralEditorEpoch
	}
	arena := &anyenc.Arena{}
	ch := crdt.Change{Dataset: StructuralEditorEpochDataset, DataVersion: StructuralEditorEpochContract,
		Records: []crdt.RecordChange{{Upsert: true, Ops: []crdt.Op{{
			Type: crdt.OpSet, Path: []string{"editorEpochV2"}, Payload: arena.NewString(string(raw)),
		}}}}}
	body, err := NewCodec().Encode(&ch)
	if err != nil || len(body) == 0 || len(body) > structuralEditorEpochPayloadBytes {
		return nil, ErrStructuralEditorEpoch
	}
	return body, nil
}

func structuralEditorEpochParse(body []byte) (structuralEditorEpochManifest, error) {
	var empty structuralEditorEpochManifest
	if len(body) == 0 || len(body) > structuralEditorEpochPayloadBytes {
		return empty, ErrStructuralEditorEpoch
	}
	if _, err := structuralHistoryPayloadCharge(body, structuralEditorEpochPayloadBytes); err != nil {
		return empty, err
	}
	change, err := NewCodec().Decode(body)
	if err != nil || change.Dataset != StructuralEditorEpochDataset ||
		change.DataVersion != StructuralEditorEpochContract || len(change.TraceIds) != 0 || len(change.Records) != 1 {
		return empty, ErrStructuralEditorEpoch
	}
	record := change.Records[0]
	if record.Id != "" || !record.Upsert || len(record.Ops) != 1 {
		return empty, ErrStructuralEditorEpoch
	}
	op := record.Ops[0]
	if op.Type != crdt.OpSet || len(op.Path) != 1 || op.Path[0] != "editorEpochV2" ||
		op.Payload == nil || op.Payload.Type() != anyenc.TypeString {
		return empty, ErrStructuralEditorEpoch
	}
	raw := op.Payload.GetStringBytes()
	if len(raw) == 0 || len(raw) > structuralEditorEpochPayloadBytes/2 {
		return empty, ErrStructuralEditorEpoch
	}
	var manifest structuralEditorEpochManifest
	if json.Unmarshal(raw, &manifest) != nil || !structuralEditorEpochManifestValid(manifest) {
		return empty, ErrStructuralEditorEpoch
	}
	canonical, err := json.Marshal(manifest)
	if err != nil || !bytes.Equal(canonical, raw) {
		return empty, ErrStructuralEditorEpoch
	}
	encoded, err := structuralEditorEpochEncode(manifest)
	if err != nil || !bytes.Equal(encoded, body) {
		return empty, ErrStructuralEditorEpoch
	}
	return manifest, nil
}

// Only the locked native factory below constructs this value in production.
// No public API consumes a caller-created prefix, seed, callback or checkpoint
// as authority. Historical author/ACL-at-record are independent of the local
// replaying account, current writer and its private preparation journal.
type structuralVerifiedEditorEpoch struct {
	manifest structuralEditorEpochManifest
	epochCID string
	record   StructuralHistoryRecord
	prefix   *structuralVerifiedActivationPrefix
	seed     *structuralNativeEditorSeed
	nodes    []structural.NativeCausalNode
}

// This data walker is also used by detached controls. It supplies no native
// signature proof. It requires the epoch to descend from the exact seed and
// refuses every intervening editor record; otherwise the signed seed would
// silently omit an ordinary change already inside the new epoch's ancestry.
func structuralEditorEpochAncestors(history StructuralHistorySnapshot, epochCID, seedCID string) ([]string, error) {
	if len(history.Records) == 0 || len(history.Records) > 4352 ||
		len(history.Ancestors) == 0 || len(history.Ancestors) > 4352 ||
		history.Scope.Dataset != "editor_blocks" || !structuralHistoryID(history.Scope.SpaceID) ||
		!structuralHistoryID(history.Scope.ObjectID) || !structuralHistoryID(epochCID) || !structuralHistoryID(seedCID) || epochCID == seedCID {
		return nil, ErrStructuralEditorEpoch
	}
	records := make(map[string]StructuralHistoryRecord, len(history.Records))
	for _, record := range history.Records {
		if !structuralHistoryID(record.Node.ChangeID) || len(record.Node.Parents) > 32 {
			return nil, ErrStructuralEditorEpoch
		}
		if _, duplicate := records[record.Node.ChangeID]; duplicate {
			return nil, ErrStructuralEditorEpoch
		}
		records[record.Node.ChangeID] = record
	}
	if _, err := structuralHistoryOrder(records, history.Scope.ObjectID); err != nil {
		return nil, err
	}
	seedAncestors := make(map[string]bool, len(history.Ancestors))
	for _, id := range history.Ancestors {
		if !structuralHistoryID(id) || seedAncestors[id] {
			return nil, ErrStructuralEditorEpoch
		}
		seedAncestors[id] = true
	}
	if history.Activation != seedCID || !seedAncestors[seedCID] || !seedAncestors[history.Scope.ObjectID] ||
		len(seedAncestors) > 4352 {
		return nil, ErrStructuralEditorEpoch
	}
	seen := make(map[string]bool, len(records))
	queued := map[string]bool{epochCID: true}
	stack := []string{epochCID}
	for len(stack) > 0 {
		id := stack[len(stack)-1]
		stack = stack[:len(stack)-1]
		if seen[id] {
			continue
		}
		record, exists := records[id]
		if !exists {
			return nil, ErrStructuralHistoryTruncated
		}
		seen[id] = true
		if id != epochCID && !seedAncestors[id] &&
			(record.Node.Editor != nil || record.Node.DataType == migrationintent.StructuralActivationDataset ||
				record.Node.DataType == StructuralEditorEpochDataset) {
			return nil, ErrStructuralEditorEpochInterveningEdit
		}
		for _, parent := range record.Node.Parents {
			if parent == id || !structuralHistoryID(parent) {
				return nil, ErrStructuralEditorEpoch
			}
			if !queued[parent] {
				if len(queued) >= len(records) {
					return nil, ErrStructuralHistoryBound
				}
				queued[parent] = true
				stack = append(stack, parent)
			}
		}
	}
	if !seen[seedCID] || !seen[history.Scope.ObjectID] {
		return nil, ErrStructuralEditorEpoch
	}
	for id := range seedAncestors {
		if !seen[id] {
			return nil, ErrStructuralEditorEpoch
		}
	}
	out := make([]string, 0, len(seen))
	for id := range seen {
		out = append(out, id)
	}
	sort.Strings(out)
	return out, nil
}

func structuralRetagEditorSeedForEpoch(seed *structuralNativeEditorSeed, epochCID string,
	ancestors []string, limits structural.Limits) error {
	if seed == nil || seed.cells == nil || len(ancestors) == 0 || len(ancestors) > limits.CheckpointIDs ||
		!sort.StringsAreSorted(ancestors) || !structuralHistoryUnique(ancestors) {
		return ErrStructuralEditorEpoch
	}
	// This seed was freshly rebuilt from the exact native prefix. Preserve
	// every native content/metadata writer and every semantic identity. Only
	// the explicitly signed epoch and covered input set select the new grammar.
	seed.cells.checkpoint.Activation = epochCID
	seed.cells.checkpoint.Ancestors = append([]string(nil), ancestors...)
	raw, err := json.Marshal(structural.EditorLifecycleCheckpoint{
		Version: structural.EditorLifecycleDataVersion, Base: seed.cells.checkpoint})
	if err != nil || len(raw) > limits.TotalBytes {
		return ErrStructuralHistoryBound
	}
	seed.cells.representationSHA256 = structuralHistoryDigest(raw)
	seed.checkpointSHA256 = seed.cells.representationSHA256
	return nil
}

func (o *Object) verifyStructuralEditorEpochAtTreeLocked(ctx context.Context, tree objecttree.ObjectTree,
	epochCID string, historyLimits StructuralHistoryLimits, seedLimits crdt.StructuralSeedLimits,
	limits structural.Limits) (*structuralVerifiedEditorEpoch, error) {
	if ctx == nil || (epochCID != "" && !structuralHistoryID(epochCID)) || !historyLimits.valid() ||
		!seedLimits.Valid() || !structuralSeedCellLimits(limits) || !o.structuralReplayOwnsTreeLocked(tree) {
		return nil, ErrStructuralEditorEpoch
	}
	// First capture verifies the requested signed record using the existing
	// native CID/signature/historical-ACL/per-tree-decryption implementation.
	requested := epochCID
	// Only private replay uses empty to discover the sole real signed epoch.
	// Public current reads require an explicitly captured epoch CID.
	if requested == "" {
		requested = tree.Id()
	}
	initial, err := o.captureStructuralHistoryLocked(ctx, tree, requested, historyLimits)
	if err != nil {
		return nil, err
	}
	var epoch *StructuralHistoryRecord
	count := 0
	for i := range initial.Records {
		record := &initial.Records[i]
		if record.Node.DataType == StructuralEditorEpochDataset {
			count++
			if epochCID == "" || record.Node.ChangeID == epochCID {
				epoch = record
			}
		}
	}
	if count > 1 {
		return nil, ErrStructuralEditorEpochAmbiguous
	}
	if count != 1 || epoch == nil || epoch.Root || epoch.DerivedRoot || epoch.Node.Editor != nil {
		return nil, ErrStructuralEditorEpoch
	}
	epochCID = epoch.Node.ChangeID
	manifest, err := structuralEditorEpochParse(epoch.Decrypted)
	if err != nil {
		return nil, err
	}
	if manifest.AccountID != epoch.Node.Creator || manifest.Scope != initial.Scope ||
		manifest.SeedActivationCID == epochCID || !structuralHistorySameSet(manifest.NativeParents, epoch.Node.Parents) {
		return nil, ErrStructuralEditorEpoch
	}
	native, err := tree.GetChange(epochCID)
	if err != nil || native == nil || native.Id != epochCID || native.IsSnapshot || native.IsDerived ||
		native.SnapshotId != tree.Header().Id || native.DataType != StructuralEditorEpochDataset {
		return nil, errors.Join(ErrStructuralEditorEpoch, err)
	}
	prefix, err := o.verifyStructuralActivationPrefixAtTreeLocked(ctx, tree, manifest.SeedActivationCID, historyLimits, seedLimits)
	if err != nil {
		return nil, err
	}
	if prefix.manifest.SeedSHA256 != manifest.SeedSHA256 ||
		!structuralHistorySameSet(initial.Frontier, prefix.history.Frontier) {
		return nil, ErrStructuralEditorEpoch
	}
	// Both captures are under the same tree lock. Join every whole raw and
	// plaintext hash before reusing the second capture's causal nodes.
	if len(initial.Records) != len(prefix.history.Records) {
		return nil, ErrStructuralEditorEpoch
	}
	for i, record := range initial.Records {
		other := prefix.history.Records[i]
		if record.Node.ChangeID != other.Node.ChangeID ||
			record.Node.RawSHA256 != other.Node.RawSHA256 ||
			record.Node.PayloadSHA256 != other.Node.PayloadSHA256 {
			return nil, ErrStructuralEditorEpoch
		}
	}
	seed, err := structuralBuildNativeEditorSeed(prefix, seedLimits, limits)
	if err != nil {
		return nil, err
	}
	if seed.checkpointSHA256 != manifest.SeedCheckpointSHA256 {
		return nil, ErrStructuralEditorEpoch
	}
	// Full-history/current-view admission joins every new signed group header,
	// logical dataset, closed v2 grammar and THIS exact signed epoch. No caller
	// checkpoint, wrong-header v2 body or group for a different epoch is reused.
	for _, record := range prefix.history.Records {
		if record.Node.DataType != structural.EditorLifecycleNativeDataType {
			continue
		}
		if record.Node.Editor == nil {
			return nil, ErrStructuralEditorEpoch
		}
		if _, groupErr := structural.ValidateEditorLifecycleNativeChange(manifest.Scope, epochCID,
			record.Node.DataType, *record.Node.Editor, limits); groupErr != nil {
			return nil, errors.Join(ErrStructuralEditorEpoch, groupErr)
		}
	}
	ancestors, err := structuralEditorEpochAncestors(prefix.history, epochCID, manifest.SeedActivationCID)
	if err != nil {
		return nil, err
	}
	for _, id := range ancestors {
		if id == prefix.history.Scope.ObjectID {
			continue
		}
		ancestor, readErr := tree.GetChange(id)
		if readErr != nil || ancestor == nil || ancestor.Id != id || ancestor.IsSnapshot {
			return nil, errors.Join(ErrStructuralEditorEpoch, readErr)
		}
	}
	if err = structuralRetagEditorSeedForEpoch(seed, epochCID, ancestors, limits); err != nil {
		return nil, err
	}
	covered := make(map[string]bool, len(ancestors))
	for _, id := range ancestors {
		covered[id] = true
	}
	nodes := make([]structural.NativeCausalNode, 0)
	for _, record := range prefix.history.Records {
		if covered[record.Node.ChangeID] {
			continue
		}
		if len(nodes) >= limits.Events {
			return nil, ErrStructuralHistoryBound
		}
		nodes = append(nodes, record.Node)
	}
	if err = ctx.Err(); err != nil {
		return nil, err
	}
	if o.closed || o.deleted || !o.structuralReplayOwnsTreeLocked(tree) ||
		!structuralHistorySameSet(prefix.history.Frontier, tree.Heads()) {
		return nil, ErrStructuralEditorEpoch
	}
	return &structuralVerifiedEditorEpoch{manifest: manifest, epochCID: epochCID, record: *epoch,
		prefix: prefix, seed: seed, nodes: nodes}, nil
}
