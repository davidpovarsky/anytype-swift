package object

import (
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

// Separate private DATA path for the explicitly versioned lifecycle grammar.
// Every new capture must be an explicit absent-marker transition in the native
// group, and retired markers remain in the complete table with no targets.
// Only exact Undo/Redo can reactivate them. Marker identity is not inferred
// from text or silently rebound to a different physical row.
type structuralEditorLifecycleData struct {
	fold structural.EditorLifecycleProjection
	materialization *structuralEditorMaterialization
	requiresCurrentNativeAdmission bool
}

// Active bindings retain the exact v1 live-target/fragment checks. A retired
// v2 binding is permitted ONLY when actual materialized content contains no
// fragment for that identity. Permanent-delete unavailability remains distinct
// from explicit retirement and cannot be used to restore a tombstoned row.
func structuralEditorLifecycleBindingAgreement(view structural.NativeStateView,
	content *structuralEditorMaterialization,limits structural.Limits) error {
	if content==nil || !content.requiresWholeGroupAndNativeAdmission ||
		len(view.Rows)>limits.Records || len(view.Bindings)>limits.Bindings ||
		len(content.observedBindings)>limits.Bindings {
		return ErrStructuralEditorBinding
	}
	rows:=make(map[string]structural.Row,len(view.Rows))
	for _,row:=range view.Rows {
		if _,duplicate:=rows[row.ID];duplicate { return ErrStructuralEditorBinding }
		rows[row.ID]=row
	}
	observed:=make(map[string][]string,len(content.observedBindings))
	for _,binding:=range content.observedBindings {
		if binding.Marker=="" || len(binding.Targets)==0 || len(binding.Targets)>limits.Targets {
			return ErrStructuralEditorBinding
		}
		if _,duplicate:=observed[binding.Marker];duplicate { return ErrStructuralEditorBinding }
		observed[binding.Marker]=binding.Targets
	}
	seen:=make(map[string]bool,len(view.Bindings))
	for _,binding:=range view.Bindings {
		if seen[binding.Marker] || !structuralHistoryID(binding.Writer) ||
			len(binding.Targets)>limits.Targets {
			return ErrStructuralEditorBinding
		}
		seen[binding.Marker]=true
		live:=make([]string,0,len(binding.Targets))
		targets:=make(map[string]bool,len(binding.Targets))
		for _,id:=range binding.Targets {
			row,exists:=rows[id]
			if !exists || targets[id] { return ErrStructuralEditorBinding }
			targets[id]=true
			if row.Active && !row.PermanentlyDeleted { live=append(live,id);continue }
			// A consumed structural row needs an explicit Move. It cannot
			// borrow the ordinary permanent-delete exception.
			if row.Active || !row.PermanentlyDeleted { return ErrStructuralEditorBinding }
		}
		actual:=observed[binding.Marker]
		if len(actual)!=len(live) { return ErrStructuralEditorBinding }
		for i,id:=range live { if actual[i]!=id { return ErrStructuralEditorBinding } }
		delete(observed,binding.Marker)
	}
	if len(observed)!=0 { return ErrStructuralEditorBinding }
	return nil
}

// Construct a complete finite v2 DATA fold from the same owned seed. This
// grammar choice is explicit in the API but is not a signed activation grant.
// Protected integration must independently join the real manifest's selected
// version, historical signed events, current frontier and atomic publication.
// No current native route or capability is enabled by this candidate.
func structuralProjectNativeEditorLifecycleData(seed *structuralNativeEditorSeed,
	nodes []structural.NativeCausalNode,frontier []string,seedLimits crdt.StructuralSeedLimits,
	limits structural.Limits)(*structuralEditorLifecycleData,error) {
	if seed==nil || seed.contract!=StructuralNativeEditorSeedContract || seed.cells==nil ||
		seed.cells.requiresEditorSemantics || !seed.requiresVerifiedProjection ||
		!seedLimits.Valid() || !structuralSeedCellLimits(limits) {
		return nil,ErrStructuralEditorCells
	}
	var final *structuralEditorMaterialization
	validate:=func(view structural.NativeStateView) error {
		final=nil
		value,err:=structuralMaterializeEditorData(seed,view.Rows,seedLimits,limits)
		if err!=nil { return err }
		if err=structuralEditorLifecycleBindingAgreement(view,value,limits);err!=nil { return err }
		final=value
		return nil
	}
	fold,err:=structural.ProjectEditorLifecycleWindow(structural.EditorLifecycleCheckpoint{
		Version:structural.EditorLifecycleDataVersion,Base:seed.cells.checkpoint},nodes,frontier,limits,validate)
	if err!=nil { return nil,err }
	out:=&structuralEditorLifecycleData{fold:fold,requiresCurrentNativeAdmission:true}
	if !fold.Checked.FinalStateAccepted || final==nil {
		// Keep the complete tombstone/conflict fold available to the caller.
		// Never roll back a permanent delete merely to manufacture a view.
		return out,ErrStructuralEditorViewUnavailable
	}
	out.materialization=final
	return out,nil
}
