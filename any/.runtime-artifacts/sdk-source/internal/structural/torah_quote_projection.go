package structural

import (
	"encoding/json"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
)

// The compound effect extends its EXISTING outcome cell. Row, outcome,
// historical effect, receipt and checkpoint therefore share the original
// StructuralProjectionBatch, original hash and original atomic transaction.
// No association collection, cross-tree write or secondary index is created.
// Readers must select the explicit compound grammar before decoding this cell.
type torahQuoteOutcomeCell struct {
	Contract string
	Effect   TorahQuoteEffect
}

func torahQuoteProjectionBatch(checkpoint EditorLifecycleCheckpoint, nodes []NativeCausalNode,
	nativeFrontier []string, fold TorahQuoteProjection) (TorahQuoteProjection, crdt.StructuralProjectionBatch, error) {
	bad := func(err error) (TorahQuoteProjection, crdt.StructuralProjectionBatch, error) {
		return TorahQuoteProjection{}, crdt.StructuralProjectionBatch{}, err
	}
	_, batch, err := editorLifecycleProjectionBatch(checkpoint, nodes, nativeFrontier, fold.Editor)
	if err != nil {
		return bad(err)
	}
	effects := make(map[string]TorahQuoteEffect, len(fold.Effects))
	for _, effect := range fold.Effects {
		if _, duplicate := effects[effect.ChangeID]; duplicate {
			return bad(ErrCollision)
		}
		effects[effect.ChangeID] = effect
	}
	seen := make(map[string]bool, len(effects))
	total := 0
	for i, document := range batch.Documents {
		if document.Kind == "outcome" {
			if effect, ok := effects[document.ID]; ok {
				if seen[document.ID] {
					return bad(ErrCollision)
				}
				body, encodeErr := json.Marshal(torahQuoteOutcomeCell{TorahQuoteDataVersion, effect})
				if encodeErr != nil {
					return bad(encodeErr)
				}
				document.Body = body
				batch.Documents[i] = document
				seen[document.ID] = true
			}
		}
		// Recheck the SAME unchanged original encoded cell/complete batch
		// limits after the effect is included. Overflow returns no batch.
		if len(document.Body) == 0 || len(document.Body) > 1<<20 {
			return bad(ErrLimit)
		}
		charge := len(document.Body) + 2*len(document.ID) + len(document.Kind) + 512
		if charge > (32<<20)-total {
			return bad(ErrLimit)
		}
		total += charge
	}
	if len(seen) != len(effects) {
		return bad(ErrTorahQuoteInput)
	}
	return fold, batch, nil
}

// Recompute the whole current DATA fold before encoding. A caller cannot
// submit a handmade effect/projection to this builder as native authority.
func BuildTorahQuoteProjectionBatch(checkpoint EditorLifecycleCheckpoint,
	nodes []NativeCausalNode, nativeFrontier []string, limits Limits, validate NativeStateValidator) (
	TorahQuoteProjection, crdt.StructuralProjectionBatch, error) {
	fold, err := ProjectTorahQuoteWindow(checkpoint, nodes, nativeFrontier, limits, validate)
	if err != nil {
		return TorahQuoteProjection{}, crdt.StructuralProjectionBatch{}, err
	}
	return torahQuoteProjectionBatch(checkpoint, nodes, nativeFrontier, fold)
}

// This candidate batch is only a bounded preflight. No native OrderId/AddSeq
// is fabricated and the returned data must not be published before the actual
// signed append and independent current native proof/rebuild.
func BuildPreparedTorahQuoteProjectionBatch(checkpoint EditorLifecycleCheckpoint,
	nodes []NativeCausalNode, currentFrontier []string, candidate NativeCausalNode,
	limits Limits, validate NativeStateValidator) (TorahQuoteProjection, crdt.StructuralProjectionBatch, error) {
	fold, err := PreflightPreparedTorahQuoteWindow(checkpoint, nodes, currentFrontier, candidate, limits, validate)
	if err != nil {
		return TorahQuoteProjection{}, crdt.StructuralProjectionBatch{}, err
	}
	all := make([]NativeCausalNode, 0, len(nodes)+1)
	all = append(all, nodes...)
	all = append(all, candidate)
	return torahQuoteProjectionBatch(checkpoint, all, []string{candidate.ChangeID}, fold)
}
