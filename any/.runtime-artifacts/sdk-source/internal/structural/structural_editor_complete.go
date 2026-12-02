package structural

import "github.com/anyproto/any-sync-sdk/internal/crdt"

// Explicit complete-window preflight for one ORIGINAL v2 candidate. The old
// prepared-v2 entry point remains strict. No native OrderId/AddSeq, authority,
// quote input, projection or association record is fabricated here.
func BuildPreparedCompleteEditorProjectionBatch(checkpoint EditorLifecycleCheckpoint,
	nodes []NativeCausalNode, currentFrontier []string, candidate NativeCausalNode,
	limits Limits, validate NativeStateValidator) (TorahQuoteProjection, crdt.StructuralProjectionBatch, error) {
	empty := TorahQuoteProjection{}
	if !limits.valid() || len(nodes) >= limits.Events || len(currentFrontier) == 0 ||
		len(currentFrontier) > limits.Parents || candidate.DataType != EditorLifecycleNativeDataType ||
		candidate.Editor == nil || candidate.Editor.DataVersion != EditorLifecycleDataVersion ||
		candidate.Editor.VersionId != "" || candidate.Editor.AddSeq != 0 ||
		!validID(candidate.ChangeID) || !sameNativeIDs(candidate.Parents, currentFrontier) {
		return empty, crdt.StructuralProjectionBatch{}, ErrInput
	}
	all := make([]NativeCausalNode, 0, len(nodes)+1)
	all = append(all, nodes...)
	all = append(all, candidate)
	quotes := &torahQuoteWindow{inputs: make(map[string]torahQuoteDecoded), preparedID: candidate.ChangeID}
	fold, err := projectEditorLifecycleWindowWithTorah(checkpoint, all, []string{candidate.ChangeID}, limits, validate, quotes)
	if err != nil {
		return empty, crdt.StructuralProjectionBatch{}, err
	}
	complete, err := quotes.projection(fold, limits)
	if err != nil {
		return empty, crdt.StructuralProjectionBatch{}, err
	}
	return torahQuoteProjectionBatch(checkpoint, all, []string{candidate.ChangeID}, complete)
}
