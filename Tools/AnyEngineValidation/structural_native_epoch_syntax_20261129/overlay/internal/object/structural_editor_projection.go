package object

import (
	"bytes"
	"context"
	"errors"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

const StructuralEditorProjectionReadContract = "pinkha-structural-editor-current-read-v2"

type StructuralEditorProjectionMark struct {
	Marker                  string
	StartUTF16, LengthUTF16 int
}

type StructuralEditorProjectionBlock struct {
	ID, OriginID, BirthCID, StateWriter string
	Type, ParentID, Position            string
	RawText, DisplayText                string
	Editable, Literal                   bool
	Marks                               []StructuralEditorProjectionMark
	CanonicalContent                    []byte
	ContentSHA256                       string
	ParentCapturedID, ParentOriginID    string
}

type StructuralEditorProjectionLineage struct {
	ID, OriginID, BirthCID, StateWriter string
	Active, PermanentlyDeleted          bool
}

// This is an owned observation of ONE exact current signed frontier under the
// native Object lock. It is not a caller lease, write token or global-finality
// claim. It is returned only after the private fixed semantic fold has been
// atomically stored and wholly joined. No Space/HTTP capability is registered.
type StructuralEditorProjectionRead struct {
	Contract, Grammar                                                        string
	Scope                                                                    structural.Scope
	EpochCID, SeedActivationCID, SeedSHA256, HistorySHA256, ProjectionSHA256 string
	NativeFrontier                                                           []string
	Position                                                                 crdt.StructuralProjectionPosition
	Blocks                                                                   []StructuralEditorProjectionBlock
	Bindings                                                                 []structural.Binding
	Lineage                                                                  []StructuralEditorProjectionLineage
	Outcomes                                                                 []structural.Outcome
	RetiredMarkers, UnavailableMarkers                                       []string
	CurrentSignedFrontierVerified                                            bool
	WholeGroupSemanticsVerified                                              bool
	AtomicallyPublished                                                      bool
	Provisional                                                              bool
	CurrentWriterLeaseGranted                                                bool
}

func structuralEditorVerifiedBatch(epoch *structuralVerifiedEditorEpoch,
	seedLimits crdt.StructuralSeedLimits, limits structural.Limits) (
	*structuralEditorLifecycleData, crdt.StructuralProjectionBatch, error) {
	var empty crdt.StructuralProjectionBatch
	if epoch == nil || epoch.prefix == nil || epoch.seed == nil ||
		epoch.seed.cells == nil || epoch.seed.contract != StructuralNativeEditorSeedContract ||
		epoch.manifest.Contract != StructuralEditorEpochContract ||
		epoch.manifest.Grammar != structural.EditorLifecycleDataVersion ||
		epoch.epochCID != epoch.seed.cells.checkpoint.Activation ||
		epoch.seed.cells.requiresEditorSemantics || !epoch.seed.requiresVerifiedProjection ||
		!seedLimits.Valid() || !structuralSeedCellLimits(limits) {
		return nil, empty, ErrStructuralEditorEpoch
	}
	var final *structuralEditorMaterialization
	validate := func(view structural.NativeStateView) error {
		final = nil
		materialized, err := structuralMaterializeEditorData(epoch.seed, view.Rows, seedLimits, limits)
		if err != nil {
			return err
		}
		if err = structuralEditorLifecycleBindingAgreement(view, materialized, limits); err != nil {
			return err
		}
		final = materialized
		return nil
	}
	fold, batch, err := structural.BuildEditorLifecycleProjectionBatch(
		structural.EditorLifecycleCheckpoint{Version: structural.EditorLifecycleDataVersion,
			Base: epoch.seed.cells.checkpoint},
		epoch.nodes, epoch.prefix.history.Frontier, limits, validate)
	if err != nil {
		return nil, empty, err
	}
	out := &structuralEditorLifecycleData{fold: fold, requiresCurrentNativeAdmission: true}
	if fold.Checked.FinalStateAccepted && final != nil {
		out.materialization = final
	}
	return out, batch, nil
}

// Compare the entire opaque document set, not just a hash/boolean returned by
// storage. The producer and store may order documents differently; IDs are
// unique within each kind, and every original owned body must match.
func structuralEditorStoredBatchMatches(snapshot *crdt.StructuralProjectionSnapshot,
	batch crdt.StructuralProjectionBatch, position crdt.StructuralProjectionPosition) bool {
	if snapshot == nil || !snapshot.Provisional || snapshot.SHA256 == "" ||
		snapshot.MaxAddSeq != position.AddSeq || snapshot.MaxApplySeq != position.ApplySeq {
		return false
	}
	got := snapshot.Batch
	if got.SpaceID != batch.SpaceID || got.ObjectID != batch.ObjectID || got.Dataset != batch.Dataset ||
		got.Epoch != batch.Epoch || got.CheckpointSHA256 != batch.CheckpointSHA256 ||
		!structuralHistorySameSet(got.NativeFrontier, batch.NativeFrontier) ||
		!structuralHistorySameSet(got.NativeInputIDs, batch.NativeInputIDs) ||
		len(got.Documents) != len(batch.Documents) || len(batch.Documents) > 8192 {
		return false
	}
	documents := make(map[string][]byte, len(batch.Documents))
	for _, doc := range batch.Documents {
		key := doc.Kind + "\x00" + doc.ID
		if _, duplicate := documents[key]; duplicate {
			return false
		}
		documents[key] = doc.Body
	}
	for _, doc := range got.Documents {
		key := doc.Kind + "\x00" + doc.ID
		body, exists := documents[key]
		if !exists || !bytes.Equal(body, doc.Body) {
			return false
		}
		delete(documents, key)
	}
	return len(documents) == 0
}

// A new/identical complete state can reconcile directly. A stale existing
// manifest permits ONE strict complete read followed by one exact CAS, all
// under the Object lock. No missing/failed read becomes empty success and no
// unbounded retry, forgotten-input or checkpoint-replacement path exists.
func (o *Object) structuralEditorRefreshLocked(ctx context.Context,
	batch crdt.StructuralProjectionBatch, position crdt.StructuralProjectionPosition) (
	*crdt.StructuralProjectionSnapshot, error) {
	snapshot, err := o.ctrl.RefreshEditorLifecycleProjection(ctx, position, "", batch)
	if errors.Is(err, crdt.ErrStructuralProjectionStale) {
		before, readErr := o.ctrl.ReadEditorLifecycleProjection(ctx)
		if readErr != nil {
			return nil, readErr
		}
		if before == nil || before.SHA256 == "" {
			return nil, crdt.ErrStructuralProjectionCorrupt
		}
		snapshot, err = o.ctrl.RefreshEditorLifecycleProjection(ctx, position, before.SHA256, batch)
	}
	if err != nil {
		return nil, err
	}
	if !structuralEditorStoredBatchMatches(snapshot, batch, position) {
		return nil, crdt.ErrStructuralProjectionCorrupt
	}
	return snapshot, nil
}

func structuralEditorReadObservation(epoch *structuralVerifiedEditorEpoch,
	data *structuralEditorLifecycleData, snapshot *crdt.StructuralProjectionSnapshot) (
	*StructuralEditorProjectionRead, error) {
	if epoch == nil || data == nil || snapshot == nil || !snapshot.Provisional ||
		!data.requiresCurrentNativeAdmission || !data.fold.Checked.FinalStateAccepted ||
		data.materialization == nil || !data.materialization.requiresWholeGroupAndNativeAdmission {
		return nil, ErrStructuralEditorViewUnavailable
	}
	p := data.fold.Checked.Projection
	view := data.materialization
	result := &StructuralEditorProjectionRead{
		Contract: StructuralEditorProjectionReadContract, Grammar: structural.EditorLifecycleDataVersion,
		Scope: epoch.manifest.Scope, EpochCID: epoch.epochCID,
		SeedActivationCID: epoch.manifest.SeedActivationCID, SeedSHA256: epoch.manifest.SeedSHA256,
		HistorySHA256: epoch.prefix.history.SHA256, ProjectionSHA256: snapshot.SHA256,
		NativeFrontier:                append([]string(nil), epoch.prefix.history.Frontier...),
		Position:                      crdt.StructuralProjectionPosition{AddSeq: snapshot.MaxAddSeq, ApplySeq: snapshot.MaxApplySeq},
		RetiredMarkers:                append([]string(nil), data.fold.RetiredMarkers...),
		UnavailableMarkers:            append([]string(nil), p.UnavailableMarkers...),
		CurrentSignedFrontierVerified: true, WholeGroupSemanticsVerified: true, AtomicallyPublished: true,
		Provisional: true, CurrentWriterLeaseGranted: false,
	}
	content := make(map[string]structuralProjectedEditorContent, len(view.content))
	for _, row := range view.content {
		if _, duplicate := content[row.ID]; duplicate {
			return nil, ErrStructuralEditorCells
		}
		content[row.ID] = row
	}
	for _, block := range view.blocks {
		row, exists := content[block.ID]
		if !exists {
			return nil, ErrStructuralEditorCells
		}
		copy := StructuralEditorProjectionBlock{
			ID: row.ID, OriginID: row.OriginID, BirthCID: row.BirthCID, StateWriter: row.StateWriter,
			Type: block.Type, ParentID: block.ParentID, Position: block.Position,
			RawText: block.Text.Raw, DisplayText: block.Text.Display,
			Editable: block.Text.Editable, Literal: block.Text.Literal,
			CanonicalContent: bytes.Clone(row.CanonicalContent), ContentSHA256: row.ContentSHA256,
			ParentCapturedID: row.ParentCapturedID, ParentOriginID: row.ParentOriginID,
		}
		for _, mark := range block.Text.Marks {
			copy.Marks = append(copy.Marks, StructuralEditorProjectionMark{
				Marker: mark.Marker, StartUTF16: mark.StartUTF16, LengthUTF16: mark.LengthUTF16})
		}
		result.Blocks = append(result.Blocks, copy)
		delete(content, block.ID)
	}
	if len(content) != 0 {
		return nil, ErrStructuralEditorCells
	}
	for _, binding := range p.Bindings {
		binding.Targets = append([]string(nil), binding.Targets...)
		result.Bindings = append(result.Bindings, binding)
	}
	for _, row := range view.lineage {
		result.Lineage = append(result.Lineage, StructuralEditorProjectionLineage{
			ID: row.ID, OriginID: row.OriginID, BirthCID: row.BirthCID, StateWriter: row.StateWriter,
			Active: row.Active, PermanentlyDeleted: row.PermanentlyDeleted})
	}
	for _, outcome := range p.Outcomes {
		outcome.Related = append([]string(nil), outcome.Related...)
		result.Outcomes = append(result.Outcomes, outcome)
	}
	return result, nil
}

// ReadStructuralEditorProjection never accepts stored projection bytes or a
// caller's checkpoint as authority. It rebuilds from the exact signed epoch,
// complete current encrypted history and fixed native editor materializer.
// This finite implementation replays the prefix/window and explicitly refuses
// at its original bounds; incremental stable checkpointing remains separate.
func (o *Object) ReadStructuralEditorProjection(ctx context.Context, epochCID string,
	historyLimits StructuralHistoryLimits, seedLimits crdt.StructuralSeedLimits,
	limits structural.Limits) (*StructuralEditorProjectionRead, error) {
	if ctx == nil || o == nil || o.tree == nil || !structuralHistoryID(epochCID) ||
		!historyLimits.valid() || !seedLimits.Valid() || !structuralSeedCellLimits(limits) {
		return nil, ErrStructuralEditorEpoch
	}
	tree := o.tree
	tree.Lock()
	defer tree.Unlock()
	if !o.structuralReplayOwnsTreeLocked(tree) || o.closed || o.deleted {
		return nil, ErrStructuralEditorEpoch
	}
	// This existing native-read fence includes actual tree deletion/catch-up;
	// it is not a current-writer or private-journal grant.
	if err := o.GuardReadyLocked(ctx); err != nil {
		return nil, err
	}
	epoch, err := o.verifyStructuralEditorEpochAtTreeLocked(ctx, tree, epochCID, historyLimits, seedLimits, limits)
	if err != nil {
		return nil, err
	}
	data, batch, err := structuralEditorVerifiedBatch(epoch, seedLimits, limits)
	if err != nil {
		return nil, err
	}
	position := o.ctrl.StructuralProjectionPosition()
	snapshot, err := o.structuralEditorRefreshLocked(ctx, batch, position)
	if err != nil {
		return nil, err
	}
	if err = ctx.Err(); err != nil {
		return nil, err
	}
	if !o.structuralReplayOwnsTreeLocked(tree) || o.closed || o.deleted ||
		o.ctrl.StructuralProjectionPosition() != position ||
		!structuralHistorySameSet(epoch.prefix.history.Frontier, tree.Heads()) {
		return nil, ErrStructuralEditorEpoch
	}
	return structuralEditorReadObservation(epoch, data, snapshot)
}
