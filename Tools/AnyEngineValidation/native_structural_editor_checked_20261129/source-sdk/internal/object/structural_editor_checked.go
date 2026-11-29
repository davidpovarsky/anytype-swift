package object

import (
	"errors"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

var (
	ErrStructuralEditorBinding = errors.New("object: structural editor binding history disagrees with content")
	ErrStructuralEditorViewUnavailable = errors.New("object: structural editor current data view unavailable")
)

// This result retains the complete DATA fold, including rejected groups and
// permanent native deletes. It is not installed in a Controller, is not a
// native read receipt and cannot enable capture or an editor capability.
type structuralCheckedEditorData struct {
	fold structural.CheckedNativeProjection
	materialization *structuralEditorMaterialization
	requiresCurrentNativeAdmission bool
}

// Match current content against EXPLICIT reducer association history. The
// materializer cannot create, retire, clone or rebind a marker by observing
// Markdown. This v1 adapter therefore refuses those unsupported lifecycles.
// A permanent native tombstone may leave an association unavailable; any live
// fragments must still equal exactly its surviving physical target vector.
func structuralEditorBindingAgreement(view structural.NativeStateView,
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
			len(binding.Targets)==0 || len(binding.Targets)>limits.Targets {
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

// The fixed validator checks every tentative whole native group BEFORE the
// checked fold installs any effect or inverse receipt. Its complete seed and
// content topology, unknown-field cells, immutable seed metadata and exact
// semantic marker vector are evaluated together. A malformed intermediate
// group cannot be accepted because a later group repairs the final document.
//
// This is still an unregistered DATA path. The protected Object integration
// must own the current tree lock and verified signed history/activation/seed,
// join the exact native frontier, perform the atomic DB publication, and expose
// an appropriate current-reader receipt before this can be a live editor view.
// Local append remains provisional under later concurrent native delivery.
func structuralProjectNativeEditorData(seed *structuralNativeEditorSeed,
	nodes []structural.NativeCausalNode,frontier []string,seedLimits crdt.StructuralSeedLimits,
	limits structural.Limits)(*structuralCheckedEditorData,error) {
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
		if err=structuralEditorBindingAgreement(view,value,limits);err!=nil { return err }
		final=value
		return nil
	}
	fold,err:=structural.ProjectNativeWindowChecked(seed.cells.checkpoint,nodes,frontier,limits,validate)
	if err!=nil { return nil,err }
	out:=&structuralCheckedEditorData{fold:fold,requiresCurrentNativeAdmission:true}
	if !fold.FinalStateAccepted || final==nil {
		// Keep the complete tombstone/conflict fold available to the caller.
		// Never roll back a permanent delete merely to manufacture a view.
		return out,ErrStructuralEditorViewUnavailable
	}
	out.materialization=final
	return out,nil
}
