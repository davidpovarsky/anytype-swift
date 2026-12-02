package structural

import (
	"bytes"
	"sort"
)

// A request-local closed grammar dispatch, never a caller-supplied validator,
// authority token, shared index or persistent association store.
type torahQuoteWindow struct {
	inputs     map[string]torahQuoteDecoded
	rejected   map[string]Outcome
	preparedID string
	ownedBytes int
}

func (quotes *torahQuoteWindow) classify(events map[string]decoded, graph causal, limits Limits) error {
	if quotes == nil || len(quotes.inputs) > limits.Events || quotes.ownedBytes > limits.TotalBytes {
		return ErrLimit
	}
	quotes.rejected = make(map[string]Outcome)
	operations := make(map[string][]string)
	// Use the original complete causal order. It supplies the deterministic
	// representative for byte-identical intents; no peer-local position is used.
	for _, id := range graph.order {
		quote, ok := quotes.inputs[id]
		if !ok {
			continue
		}
		e := events[id]
		if e.group == nil || !graph.ready[id] || !validID(e.creator) {
			return ErrTorahQuoteInput
		}
		key := e.creator + "\x00" + quote.input.OperationID
		operations[key] = append(operations[key], id)
	}
	seen := 0
	for _, ids := range operations {
		seen += len(ids)
		first := quotes.inputs[ids[0]]
		conflictingID := ""
		for _, id := range ids[1:] {
			if !bytes.Equal(first.intentBytes, quotes.inputs[id].intentBytes) {
				conflictingID = id
				break
			}
		}
		if conflictingID != "" {
			for _, id := range ids {
				// Every variant remains an effect in the complete read. One
				// deterministic conflicting CID per outcome avoids a quadratic
				// replicated Related list without hiding any collision variant.
				related := ids[0]
				if bytes.Equal(first.intentBytes, quotes.inputs[id].intentBytes) {
					related = conflictingID
				}
				quotes.rejected[id] = Outcome{id, Conflict, TorahQuoteOperationCollision, []string{related}}
			}
			continue
		}
		for _, id := range ids[1:] {
			quotes.rejected[id] = Outcome{id, Conflict, TorahQuoteDuplicate, []string{ids[0]}}
		}
	}
	if seen != len(quotes.inputs) {
		return ErrTorahQuoteInput
	}
	return nil
}

func (quotes *torahQuoteWindow) refusal(event decoded, receipts map[string]receipt) (Code, []string) {
	if refused, ok := quotes.rejected[event.id]; ok {
		return refused.Code, append([]string(nil), refused.Related...)
	}
	if event.group == nil {
		return "", nil
	}
	if _, compound := quotes.inputs[event.group.InverseOf]; compound {
		// A row-only legacy inverse cannot silently discard the association.
		// Versioned association edit/removal/inverse is intentionally absent.
		return TorahQuoteMutationUnsupported, []string{event.group.InverseOf}
	}
	consumedEffects := make(map[string]bool)
	for _, id := range event.group.Consumes {
		for cid := range quotes.inputs {
			applied, ok := receipts[cid]
			if !ok {
				continue
			}
			for _, born := range applied.birthIDs {
				if id == born {
					consumedEffects[cid] = true
				}
			}
		}
	}
	if len(consumedEffects) != 0 {
		ids := make([]string, 0, len(consumedEffects))
		for id := range consumedEffects {
			ids = append(ids, id)
		}
		sort.Strings(ids)
		return TorahQuoteMutationUnsupported, ids[:1]
	}
	return "", nil
}

func (quotes *torahQuoteWindow) projection(fold EditorLifecycleProjection, limits Limits) (TorahQuoteProjection, error) {
	empty := TorahQuoteProjection{}
	if quotes == nil || len(quotes.inputs) > limits.Events {
		return empty, ErrLimit
	}
	rows := make(map[string]Row, len(fold.Checked.Projection.Rows))
	for _, row := range fold.Checked.Projection.Rows {
		if _, duplicate := rows[row.ID]; duplicate {
			return empty, ErrCollision
		}
		rows[row.ID] = row
	}
	dead := make(map[string]bool, len(fold.Checked.Projection.PermanentIDs))
	for _, id := range fold.Checked.Projection.PermanentIDs {
		dead[id] = true
	}
	out := TorahQuoteProjection{Contract: TorahQuoteProjectionContract, Editor: fold, PreparedCandidate: quotes.preparedID != ""}
	// The original v2 inverse facade must not claim this extended receipt set.
	out.Editor.version = TorahQuoteDataVersion
	seen := make(map[string]bool, len(quotes.inputs))
	for _, outcome := range fold.Checked.Projection.Outcomes {
		quote, ok := quotes.inputs[outcome.ChangeID]
		if !ok {
			continue
		}
		if seen[outcome.ChangeID] {
			return empty, ErrCollision
		}
		seen[outcome.ChangeID] = true
		// Physical IDs are already resolved by the original native-record
		// algorithm in decode. Recover them from that actual applied receipt,
		// or from the independently decoded envelope for a conflicted birth.
		id := quote.finalBlockID
		if !validID(id) {
			return empty, ErrTorahQuoteInput
		}
		state := TorahQuoteTargetUnborn
		row, exists := rows[id]
		if exists {
			if row.BirthCID != outcome.ChangeID || row.OriginID != id {
				return empty, ErrCollision
			}
			if outcome.Status != Applied {
				return empty, ErrCollision
			}
			state = TorahQuoteTargetInactive
			if row.Active {
				state = TorahQuoteTargetActive
			}
			if row.PermanentlyDeleted || dead[id] {
				state = TorahQuoteTargetPermanent
			}
		} else if dead[id] {
			state = TorahQuoteTargetPermanent
		} else if outcome.Status == Applied {
			return empty, ErrTorahQuoteInput
		}
		outcome.Related = append([]string(nil), outcome.Related...)
		out.Effects = append(out.Effects, TorahQuoteEffect{
			OperationID: quote.input.OperationID, InputSHA256: quote.inputSHA256, ChangeID: outcome.ChangeID,
			Creator: quote.creator, ACLHeadID: quote.acl, BirthOrdinal: quote.input.QuoteBirth, FinalBlockID: id,
			QuoteUTF8: bytes.Clone(quote.input.QuoteUTF8), QuoteDirection: quote.input.QuoteDirection,
			Source:             cloneTorahQuoteSource(quote.input.Source),
			SourceCaptureBytes: bytes.Clone(quote.sourceBytes), SourceSHA256: quote.sourceSHA256,
			CurrentOutcome: outcome, CurrentTargetState: state,
		})
	}
	if len(seen) != len(quotes.inputs) {
		return empty, ErrTorahQuoteInput
	}
	return out, nil
}

// ProjectTorahQuoteWindow is DATA-only and uses the same original whole-group
// reducer. The native caller must independently supply a complete authenticated
// v2 baseline and native window, fixed editor validation and current read fence.
func ProjectTorahQuoteWindow(checkpoint EditorLifecycleCheckpoint, nodes []NativeCausalNode,
	nativeFrontier []string, limits Limits, validate NativeStateValidator) (TorahQuoteProjection, error) {
	quotes := &torahQuoteWindow{inputs: make(map[string]torahQuoteDecoded)}
	fold, err := projectEditorLifecycleWindowWithTorah(checkpoint, nodes, nativeFrontier, limits, validate, quotes)
	if err != nil {
		return TorahQuoteProjection{}, err
	}
	return quotes.projection(fold, limits)
}

// The sole prepared candidate retains EMPTY native OrderId/AddSeq. This is
// provisional pure preflight, never an assertion that its record was appended.
func PreflightPreparedTorahQuoteWindow(checkpoint EditorLifecycleCheckpoint, nodes []NativeCausalNode,
	currentFrontier []string, candidate NativeCausalNode, limits Limits, validate NativeStateValidator) (TorahQuoteProjection, error) {
	if !limits.valid() || len(nodes) >= limits.Events || len(currentFrontier) == 0 || len(currentFrontier) > limits.Parents ||
		candidate.DataType != TorahQuoteNativeDataType || candidate.Editor == nil ||
		candidate.Editor.DataVersion != TorahQuoteDataVersion || candidate.Editor.VersionId != "" || candidate.Editor.AddSeq != 0 ||
		!validID(candidate.ChangeID) || !sameNativeIDs(candidate.Parents, currentFrontier) {
		return TorahQuoteProjection{}, ErrTorahQuoteInput
	}
	all := make([]NativeCausalNode, 0, len(nodes)+1)
	all = append(all, nodes...)
	all = append(all, candidate)
	quotes := &torahQuoteWindow{inputs: make(map[string]torahQuoteDecoded), preparedID: candidate.ChangeID}
	fold, err := projectEditorLifecycleWindowWithTorah(checkpoint, all, []string{candidate.ChangeID}, limits, validate, quotes)
	if err != nil {
		return TorahQuoteProjection{}, err
	}
	return quotes.projection(fold, limits)
}
