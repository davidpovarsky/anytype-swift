package object

import (
	"bytes"
	"context"
	"encoding/json"
	"sort"
	"unicode/utf16"

	"github.com/anyproto/any-sync-sdk/editorposition"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

// Quote-only complete causal-prefix validation has a separate bounded work
// budget. It does not reduce ordinary legacy/structural read limits. Exceeding
// it refuses the complete quote read/append, never returns an empty listing.
const torahQuotePrefixVisits = 1 << 20
const torahQuotePrefixBytes = 64 << 20

func torahQuoteHasNodes(nodes []structural.NativeCausalNode) bool {
	for _, node := range nodes {
		if node.DataType == structural.TorahQuoteNativeDataType {
			return true
		}
	}
	return false
}

func torahQuoteFoldData(ctx context.Context, epoch *structuralVerifiedEditorEpoch,
	nodes []structural.NativeCausalNode, frontier []string, seedLimits crdt.StructuralSeedLimits,
	limits structural.Limits) (*structuralEditorLifecycleData, []structural.TorahQuoteEffect, crdt.StructuralProjectionBatch, error) {
	var empty crdt.StructuralProjectionBatch
	if ctx == nil || !structuralEditorBatchEpochValid(epoch, seedLimits, limits) {
		return nil, nil, empty, ErrStructuralEditorEpoch
	}
	if err := ctx.Err(); err != nil {
		return nil, nil, empty, err
	}
	var final *structuralEditorMaterialization
	validate := func(view structural.NativeStateView) error {
		final = nil
		if err := ctx.Err(); err != nil {
			return err
		}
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
	fold, batch, err := structural.BuildTorahQuoteProjectionBatch(structural.EditorLifecycleCheckpoint{
		Version: structural.EditorLifecycleDataVersion, Base: epoch.seed.cells.checkpoint}, nodes, frontier, limits, validate)
	if err != nil {
		return nil, nil, empty, err
	}
	if err = ctx.Err(); err != nil {
		return nil, nil, empty, err
	}
	data := &structuralEditorLifecycleData{fold: fold.Editor, requiresCurrentNativeAdmission: true}
	if fold.Editor.Checked.FinalStateAccepted && final != nil {
		data.materialization = final
	}
	return data, fold.Effects, batch, nil
}

func torahQuoteWholeGuards(rows []structural.Row, ids map[string]bool, limits structural.Limits) ([]structural.Guard, error) {
	guards := make([]structural.Guard, 0, len(ids))
	used := 0
	for _, row := range rows {
		if !ids[row.ID] {
			continue
		}
		if !row.Active || row.PermanentlyDeleted || len(row.Fields) > limits.Fields {
			return nil, ErrTorahQuoteNative
		}
		names := make([]string, 0, len(row.Fields))
		for name := range row.Fields {
			names = append(names, name)
		}
		sort.Strings(names)
		g := structural.Guard{ID: row.ID, StateWriter: row.StateWriter, Whole: true, Fields: make([]structural.ExpectedField, 0, len(names))}
		for _, name := range names {
			field := row.Fields[name]
			used += len(name) + len(field.Value) + len(field.Writer) + 128
			if len(field.Value) > limits.ValueBytes || used > limits.TotalBytes {
				return nil, structural.ErrLimit
			}
			g.Fields = append(g.Fields, structural.ExpectedField{Name: name, Writer: field.Writer, Present: field.Present, Value: bytes.Clone(field.Value)})
		}
		guards = append(guards, g)
	}
	if len(guards) != len(ids) {
		return nil, ErrTorahQuoteNative
	}
	sort.Slice(guards, func(i, j int) bool { return guards[i].ID < guards[j].ID })
	return guards, nil
}

// The original rooted native order resolves placement. Selection is only an
// exact destination precondition; no selected text is replaced or split.
func torahQuoteExpectedGroup(epochCID string, data *structuralEditorLifecycleData,
	baseline structural.TorahQuoteBaseline, raw string, direction structural.TorahQuoteDirection,
	seedLimits crdt.StructuralSeedLimits, limits structural.Limits) (structural.Group, error) {
	var empty structural.Group
	if data == nil || !data.fold.Checked.FinalStateAccepted || data.materialization == nil {
		return empty, ErrStructuralEditorViewUnavailable
	}
	view := data.materialization
	if len(view.blocks) == 0 || len(view.blocks) > limits.Records {
		return empty, ErrTorahQuoteNative
	}
	var anchor, selected *structuralNativeEditorBlock
	for i := range view.blocks {
		b := &view.blocks[i]
		if b.ID == baseline.AnchorID {
			anchor = b
		}
		if b.ID == baseline.Selection.BlockID {
			selected = b
		}
	}
	if anchor == nil || selected == nil || !selected.Text.Editable {
		return empty, ErrTorahQuoteNative
	}
	if baseline.Placement == structural.TorahQuoteAfterLastVisible {
		if view.blocks[len(view.blocks)-1].ID != anchor.ID {
			return empty, ErrTorahQuoteNative
		}
	} else if baseline.Placement != structural.TorahQuoteBeforeTarget {
		return empty, ErrTorahQuoteNative
	}
	matched := false
	for _, content := range view.content {
		if content.ID != selected.ID {
			continue
		}
		if matched || content.StateWriter != baseline.Selection.StateWriter || content.ContentSHA256 != baseline.Selection.ContentSHA256 {
			return empty, ErrTorahQuoteNative
		}
		matched = true
	}
	if !matched {
		return empty, ErrTorahQuoteNative
	}
	units := utf16.Encode([]rune(selected.Text.Display))
	start, length := baseline.Selection.StartUTF16, baseline.Selection.LengthUTF16
	if start < 0 || length < 0 || start > len(units) || length > len(units)-start {
		return empty, ErrTorahQuoteNative
	}
	boundary := func(i int) bool {
		return i == 0 || i == len(units) || units[i-1] < 0xD800 || units[i-1] > 0xDBFF || units[i] < 0xDC00 || units[i] > 0xDFFF
	}
	if !boundary(start) || !boundary(start+length) {
		return empty, ErrTorahQuoteNative
	}
	siblings := make([]*structuralNativeEditorBlock, 0)
	for i := range view.blocks {
		if view.blocks[i].ParentID == anchor.ParentID {
			siblings = append(siblings, &view.blocks[i])
		}
	}
	at := -1
	for i, b := range siblings {
		if b.ID == anchor.ID {
			at = i
		}
	}
	if at < 0 {
		return empty, ErrTorahQuoteNative
	}
	ids := map[string]bool{anchor.ID: true, selected.ID: true}
	if anchor.ParentID != "" {
		ids[anchor.ParentID] = true
	}
	prev, next := "", ""
	if baseline.Placement == structural.TorahQuoteBeforeTarget {
		next = anchor.Position
		if at > 0 {
			prev = siblings[at-1].Position
			ids[siblings[at-1].ID] = true
		}
	} else {
		prev = anchor.Position
		if at+1 < len(siblings) {
			next = siblings[at+1].Position
			ids[siblings[at+1].ID] = true
		}
	}
	positions, err := editorposition.AllocateRun(prev, next, 1)
	if err != nil || len(positions) != 1 {
		return empty, ErrTorahQuoteNative
	}
	birth, err := torahQuoteBirth(raw, direction, anchor.ParentID, positions[0], seedLimits, limits)
	if err != nil {
		return empty, err
	}
	guards, err := torahQuoteWholeGuards(data.fold.Checked.Projection.Rows, ids, limits)
	if err != nil {
		return empty, err
	}
	return structural.Group{Epoch: epochCID, Kind: structural.Structural, Guards: guards, Births: []structural.Birth{birth}}, nil
}

func torahQuoteSemanticJoin(epoch *structuralVerifiedEditorEpoch, data *structuralEditorLifecycleData,
	projectionSHA string, frontier []string, input structural.TorahQuoteGroup,
	seedLimits crdt.StructuralSeedLimits, limits structural.Limits) error {
	if input.Baseline.SeedActivationCID != epoch.manifest.SeedActivationCID || input.Baseline.SeedSHA256 != epoch.manifest.SeedSHA256 ||
		input.Baseline.ProjectionSHA256 != projectionSHA || !structuralHistorySameSet(input.Baseline.NativeParents, frontier) {
		return ErrTorahQuoteNative
	}
	raw, _, _, err := torahQuoteBirthContent(input, seedLimits, limits)
	if err != nil {
		return err
	}
	expected, err := torahQuoteExpectedGroup(epoch.epochCID, data, input.Baseline, raw, input.QuoteDirection, seedLimits, limits)
	if err != nil {
		return err
	}
	actualBytes, err := json.Marshal(input.Group)
	if err != nil {
		return err
	}
	expectedBytes, err := json.Marshal(expected)
	if err != nil {
		return err
	}
	if !bytes.Equal(actualBytes, expectedBytes) {
		return ErrTorahQuoteNative
	}
	return nil
}

// Validate EVERY authenticated carrier, including losing collision variants,
// against its exact signed causal prefix. Prefix folds use the same bounded
// original materializer; they never publish intermediate storage or recurse
// into the full native verifier. All compounds are checked once by this loop.
func torahQuoteVerifyNativeInputs(ctx context.Context, epoch *structuralVerifiedEditorEpoch,
	seedLimits crdt.StructuralSeedLimits, limits structural.Limits) error {
	return torahQuoteVerifyInputWindow(ctx, epoch, seedLimits, limits, "")
}

func torahQuoteVerifyInputWindow(ctx context.Context, epoch *structuralVerifiedEditorEpoch,
	seedLimits crdt.StructuralSeedLimits, limits structural.Limits, preparedID string) error {
	if ctx == nil || !structuralEditorBatchEpochValid(epoch, seedLimits, limits) {
		return ErrStructuralEditorEpoch
	}
	byID := make(map[string]structural.NativeCausalNode, len(epoch.nodes))
	covered := make(map[string]bool, len(epoch.seed.cells.checkpoint.Ancestors))
	for _, id := range epoch.seed.cells.checkpoint.Ancestors {
		covered[id] = true
	}
	for _, n := range epoch.nodes {
		if _, ok := byID[n.ChangeID]; ok {
			return ErrTorahQuoteNative
		}
		byID[n.ChangeID] = n
	}
	charges := map[string]int{}
	for _, record := range epoch.prefix.history.Records {
		codecCharge := 0
		if !record.Root {
			var err error
			codecCharge, err = structuralHistoryPayloadCharge(record.Decrypted, DefaultStructuralHistoryLimits().RawChangeBytes)
			if err != nil {
				return err
			}
		}
		charges[record.Node.ChangeID] = len(record.Raw) + len(record.Decrypted) + codecCharge + 512
	}
	baseCharge := len(epoch.seed.cells.checkpoint.Ancestors)*128 + 1
	for _, row := range epoch.seed.cells.nativeRows {
		baseCharge += len(row.CanonicalValue) + len(row.ID) + 512
	}
	if baseCharge > torahQuotePrefixBytes {
		return structural.ErrLimit
	}
	// These two entries belong only to THIS immutable verified input window.
	// Exact copied parent sequences identify the same causal prefix here; no
	// candidate acceptance, authority, storage batch or error is memoized.
	// Eviction recomputes and never changes an admission or accounting limit.
	type verifiedPrefix struct {
		parents []string
		data    *structuralEditorLifecycleData
		digest  string
	}
	var prefixes [2]verifiedPrefix
	nextPrefix := 0
	visits, logicalBytes := 0, 0
	for _, candidate := range epoch.nodes {
		if err := ctx.Err(); err != nil {
			return err
		}
		if candidate.DataType != structural.TorahQuoteNativeDataType {
			continue
		}
		if candidate.Editor == nil {
			return ErrTorahQuoteNative
		}
		evidence, err := structural.InspectTorahQuoteNativeEvidence(epoch.manifest.Scope, epoch.epochCID, candidate.DataType, *candidate.Editor, limits, candidate.ChangeID == preparedID)
		if err != nil {
			return err
		}
		input := evidence.Input
		if baseCharge > torahQuotePrefixBytes-logicalBytes {
			return structural.ErrLimit
		}
		logicalBytes += baseCharge
		seen := map[string]bool{}
		queue := append([]string(nil), candidate.Parents...)
		for len(queue) > 0 {
			if err = ctx.Err(); err != nil {
				return err
			}
			id := queue[len(queue)-1]
			queue = queue[:len(queue)-1]
			if seen[id] {
				continue
			}
			seen[id] = true
			visits++
			if visits > torahQuotePrefixVisits {
				return structural.ErrLimit
			}
			if covered[id] {
				continue
			}
			n, ok := byID[id]
			if !ok || id == candidate.ChangeID {
				return ErrTorahQuoteNative
			}
			charge, ok := charges[id]
			if !ok || charge <= 0 || charge > torahQuotePrefixBytes-logicalBytes {
				return structural.ErrLimit
			}
			logicalBytes += charge
			queue = append(queue, n.Parents...)
			if len(queue) > limits.Events*limits.Parents {
				return structural.ErrLimit
			}
		}
		prefix := make([]structural.NativeCausalNode, 0, len(seen))
		for _, n := range epoch.nodes {
			if seen[n.ChangeID] {
				prefix = append(prefix, n)
			}
		}
		// Even a hit follows the original evidence decode, FULL traversal and
		// per-candidate visits/base/raw/plain/S2 charge above. Only the pure
		// prefix fold and its original complete digest can be reused.
		if err = ctx.Err(); err != nil {
			return err
		}
		var data *structuralEditorLifecycleData
		var digest string
		for _, cached := range prefixes {
			if cached.data == nil || len(cached.parents) != len(candidate.Parents) {
				continue
			}
			same := true
			for i, id := range cached.parents {
				if id != candidate.Parents[i] {
					same = false
					break
				}
			}
			if same {
				data, digest = cached.data, cached.digest
				break
			}
		}
		reused := data != nil
		if !reused {
			var batch crdt.StructuralProjectionBatch
			data, _, batch, err = torahQuoteFoldData(ctx, epoch, prefix, candidate.Parents, seedLimits, limits)
			if ctxErr := ctx.Err(); ctxErr != nil {
				return ctxErr
			}
			if err != nil {
				return err
			}
			digest, err = crdt.StructuralProjectionDigest(batch)
			if ctxErr := ctx.Err(); ctxErr != nil {
				return ctxErr
			}
			if err != nil {
				return err
			}
		}
		if err = ctx.Err(); err != nil {
			return err
		}
		// A previous carrier never supplies this candidate's semantic result.
		// The materialization is read-only here; expected births/guards are new.
		err = torahQuoteSemanticJoin(epoch, data, digest, candidate.Parents, input, seedLimits, limits)
		if ctxErr := ctx.Err(); ctxErr != nil {
			return ctxErr
		}
		if err != nil {
			return err
		}
		if !reused {
			prefixes[nextPrefix] = verifiedPrefix{
				parents: append([]string(nil), candidate.Parents...),
				data:    data,
				digest:  digest,
			}
			nextPrefix = (nextPrefix + 1) % len(prefixes)
		}
	}
	return ctx.Err()
}

func torahQuoteVerifiedBatch(ctx context.Context, epoch *structuralVerifiedEditorEpoch,
	seedLimits crdt.StructuralSeedLimits, limits structural.Limits) (*structuralEditorLifecycleData,
	[]structural.TorahQuoteEffect, crdt.StructuralProjectionBatch, error) {
	if err := torahQuoteVerifyNativeInputs(ctx, epoch, seedLimits, limits); err != nil {
		return nil, nil, crdt.StructuralProjectionBatch{}, err
	}
	return torahQuoteFoldData(ctx, epoch, epoch.nodes, epoch.prefix.history.Frontier, seedLimits, limits)
}

func structuralEditorRequestBatch(ctx context.Context, epoch *structuralVerifiedEditorEpoch, request StructuralEditorGroupRequest) (
	*structuralEditorLifecycleData, []structural.TorahQuoteEffect, crdt.StructuralProjectionBatch, error) {
	if request.grammar == torahQuoteEditorGroup || request.grammar == completeWindowEditorGroup || request.grammar == completeRichEditorGroup {
		return torahQuoteVerifiedBatch(ctx, epoch, request.SeedLimits, request.Limits)
	}
	data, batch, err := structuralEditorVerifiedBatch(epoch, request.SeedLimits, request.Limits)
	return data, nil, batch, err
}

func torahQuotePreparedPreflight(current *structuralEditorGroupCurrent, entry *migrationintent.PreparedStructuralEditorGroup,
	native *structuralEditorPreparedNative, request StructuralEditorGroupRequest) error {
	if current == nil || current.ctx == nil || native == nil || native.node.Editor == nil {
		return ErrTorahQuoteNative
	}
	epoch := current.epoch
	input, err := structural.ValidatePreparedTorahQuoteNativeChange(epoch.manifest.Scope, epoch.epochCID,
		native.node.DataType, *native.node.Editor, request.Limits)
	if err != nil {
		return err
	}
	future := *epoch
	future.nodes = append(append([]structural.NativeCausalNode(nil), epoch.nodes...), native.node)
	if err = torahQuoteVerifyInputWindow(current.ctx, &future, request.SeedLimits, request.Limits, native.node.ChangeID); err != nil {
		return err
	}
	if err = torahQuoteSemanticJoin(epoch, current.data, current.projectionSHA256, epoch.prefix.history.Frontier,
		input, request.SeedLimits, request.Limits); err != nil {
		return err
	}
	validate := func(view structural.NativeStateView) error {
		if err := current.ctx.Err(); err != nil {
			return err
		}
		materialized, err := structuralMaterializeEditorData(epoch.seed, view.Rows, request.SeedLimits, request.Limits)
		if err != nil {
			return err
		}
		return structuralEditorLifecycleBindingAgreement(view, materialized, request.Limits)
	}
	fold, _, err := structural.BuildPreparedTorahQuoteProjectionBatch(structural.EditorLifecycleCheckpoint{
		Version: structural.EditorLifecycleDataVersion, Base: epoch.seed.cells.checkpoint}, epoch.nodes,
		epoch.prefix.history.Frontier, native.node, request.Limits, validate)
	if err != nil {
		return err
	}
	matched := 0
	for _, outcome := range fold.Editor.Checked.Projection.Outcomes {
		if outcome.ChangeID != entry.ChangeID {
			continue
		}
		matched++
		if outcome.Status != structural.Applied || outcome.Code != "" {
			return &StructuralEditorGroupConflict{ChangeID: entry.ChangeID, Status: outcome.Status, Code: outcome.Code}
		}
	}
	if matched != 1 || !fold.Editor.Checked.FinalStateAccepted {
		return ErrStructuralEditorViewUnavailable
	}
	return current.ctx.Err()
}
