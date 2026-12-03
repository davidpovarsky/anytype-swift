package object

import (
	"bytes"
	"context"
	"encoding/json"
	"sort"

	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
)

type TorahQuoteAssociationRead struct {
	Editor                           *StructuralEditorProjectionRead
	Effects                          []structural.TorahQuoteEffect
	CompleteOperationClosureVerified bool
}

// Reader admission is an actual current signed ACL observation, not the
// original capture's writer bit or a caller-provided document permission.
func (o *Object) torahQuoteReaderFenceLocked(ctx context.Context, tree objecttree.ObjectTree, expectedACL string) (string, error) {
	if ctx == nil || tree == nil || o.signKey == nil || o.closed || o.deleted || !o.structuralReplayOwnsTreeLocked(tree) {
		return "", ErrTorahQuoteNative
	}
	return commitguard.CheckCurrentReadAtHead(ctx, tree, o.signKey.GetPublic(), expectedACL)
}

func torahQuoteReadObservation(epoch *structuralVerifiedEditorEpoch, data *structuralEditorLifecycleData,
	effects []structural.TorahQuoteEffect, snapshot *crdt.StructuralProjectionSnapshot) (*TorahQuoteAssociationRead, error) {
	editor, err := structuralEditorReadObservation(epoch, data, snapshot)
	if err != nil {
		return nil, err
	}
	editor.Grammar = structural.TorahQuoteDataVersion
	reachable := make(map[string]bool, len(editor.Blocks))
	for _, block := range editor.Blocks {
		if reachable[block.ID] {
			return nil, ErrTorahQuoteNative
		}
		reachable[block.ID] = true
	}
	seen := make(map[string]bool, len(effects))
	for _, effect := range effects {
		if seen[effect.ChangeID] {
			return nil, ErrTorahQuoteNative
		}
		seen[effect.ChangeID] = true
		// A pure row-active flag is insufficient. The fixed ORIGINAL complete
		// rooted materializer must agree before this current effect is exposed.
		if (effect.CurrentTargetState == structural.TorahQuoteTargetActive) != reachable[effect.FinalBlockID] {
			return nil, ErrTorahQuoteNative
		}
	}
	return &TorahQuoteAssociationRead{Editor: editor, Effects: effects, CompleteOperationClosureVerified: true}, nil
}

// Empty epoch means original locked discovery of the sole active epoch. There
// is no journal, writer capture, synthetic empty document, or absent fallback.
func (o *Object) ReadTorahQuoteInsertions(ctx context.Context, epochCID string,
	historyLimits StructuralHistoryLimits, seedLimits crdt.StructuralSeedLimits,
	limits structural.Limits) (*TorahQuoteAssociationRead, error) {
	if ctx == nil || o == nil || o.tree == nil || (epochCID != "" && !structuralHistoryID(epochCID)) ||
		!historyLimits.valid() || !seedLimits.Valid() || !structuralSeedCellLimits(limits) {
		return nil, ErrTorahQuoteNative
	}
	tree := o.tree
	tree.Lock()
	defer tree.Unlock()
	value, err := o.readTorahQuoteContextLocked(ctx,tree,epochCID,historyLimits,seedLimits,limits)
	if err != nil { return nil,err }
	return value.window,nil
}

// Private owned context lives only while the original tree lock is held.
type structuralManagedReadContext struct {
 window *TorahQuoteAssociationRead
 epoch *structuralVerifiedEditorEpoch
 data *structuralEditorLifecycleData
 effects []structural.TorahQuoteEffect
 position crdt.StructuralProjectionPosition
 aclHead string
}
func (o *Object) readTorahQuoteContextLocked(ctx context.Context, tree objecttree.ObjectTree, epochCID string,
 historyLimits StructuralHistoryLimits, seedLimits crdt.StructuralSeedLimits, limits structural.Limits) (*structuralManagedReadContext,error) {
	if err := o.GuardReadyLocked(ctx); err != nil {
		return nil, err
	}
	aclHead, err := o.torahQuoteReaderFenceLocked(ctx, tree, "")
	if err != nil {
		return nil, err
	}
	if err = o.torahQuoteManagedOwnerLocked(ctx, tree); err != nil {
		return nil, err
	}
	epoch, err := o.verifyStructuralEditorEpochAtTreeLocked(ctx, tree, epochCID, historyLimits, seedLimits, limits)
	if err != nil {
		return nil, err
	}
	data, effects, batch, err := torahQuoteVerifiedBatch(ctx, epoch, seedLimits, limits)
	if err != nil {
		return nil, err
	}
	position := o.ctrl.StructuralProjectionPosition()
	snapshot, err := o.structuralEditorRefreshLocked(ctx, batch, position)
	if err != nil {
		return nil, err
	}
	out, err := torahQuoteReadObservation(epoch, data, effects, snapshot)
	if err != nil {
		return nil, err
	}
	if o.ctrl.StructuralProjectionPosition() != position || !structuralHistorySameSet(epoch.prefix.history.Frontier, tree.Heads()) {
		return nil, ErrStructuralEditorEpoch
	}
	if _, err = o.torahQuoteReaderFenceLocked(ctx, tree, aclHead); err != nil {
		return nil, err
	}
	return &structuralManagedReadContext{window:out, epoch:epoch, data:data, effects:effects, position:position, aclHead:aclHead}, nil
}

// Bounds and owned immutable DATA are established BEFORE the Store opens its
// existing journal/cache. This is not source-provider or native authorization.
func OwnTorahQuoteCapture(input space.TorahQuoteInsertionCapture) (space.TorahQuoteInsertionCapture, error) {
	empty := space.TorahQuoteInsertionCapture{}
	if input.Contract != space.TorahQuoteInsertionContract || !structuralHistoryID(input.ObjectID) ||
		!structuralHistoryID(input.EpochCID) || !migrationintent.ValidID(input.OperationID) ||
		!structuralHistoryID(input.ExpectedSeedActivationCID) || !migrationintent.ValidID(input.ExpectedSeedSHA256) ||
		!migrationintent.ValidID(input.ExpectedProjectionSHA256) || len(input.ExpectedNativeParents) == 0 ||
		len(input.ExpectedNativeParents) > DefaultStructuralHistoryLimits().Parents || !sort.StringsAreSorted(input.ExpectedNativeParents) ||
		!structuralHistoryUnique(input.ExpectedNativeParents) ||
		!structuralHistoryID(input.Selection.BlockID) || !structuralHistoryID(input.Selection.StateWriter) ||
		!migrationintent.ValidID(input.Selection.ContentSHA256) || input.Selection.StartUTF16 < 0 || input.Selection.LengthUTF16 < 0 ||
		input.Selection.StartUTF16 > 65536 || input.Selection.LengthUTF16 > 65536-input.Selection.StartUTF16 {
		return empty, ErrTorahQuoteNative
	}
	for _, id := range input.ExpectedNativeParents {
		if !structuralHistoryID(id) {
			return empty, ErrTorahQuoteNative
		}
	}
	switch input.Placement {
	case structural.TorahQuoteBeforeTarget:
		if !structuralHistoryID(input.TargetBlockID) {
			return empty, ErrTorahQuoteNative
		}
	case structural.TorahQuoteAfterLastVisible:
		if input.TargetBlockID != "" {
			return empty, ErrTorahQuoteNative
		}
	default:
		return empty, ErrTorahQuoteNative
	}
	switch input.QuoteDirection {
	case structural.TorahQuoteDirectionNatural, structural.TorahQuoteDirectionLeftToRight, structural.TorahQuoteDirectionRightToLeft:
	default:
		return empty, ErrTorahQuoteNative
	}
	if _, err := torahQuoteInline(input.QuoteInlineUTF8, input.QuoteUTF8); err != nil {
		return empty, err
	}
	source, err := structural.OwnTorahQuoteSourceCapture(input.Source)
	if err != nil {
		return empty, err
	}
	input.Source = source
	input.ExpectedNativeParents = append([]string(nil), input.ExpectedNativeParents...)
	input.QuoteUTF8 = bytes.Clone(input.QuoteUTF8)
	input.QuoteInlineUTF8 = bytes.Clone(input.QuoteInlineUTF8)
	return input, nil
}

func (o *Object) CaptureTorahQuoteInsertion(ctx context.Context, input space.TorahQuoteInsertionCapture,
	historyLimits StructuralHistoryLimits, seedLimits crdt.StructuralSeedLimits, limits structural.Limits) (structural.TorahQuoteGroup, error) {
	var empty structural.TorahQuoteGroup
	owned, err := OwnTorahQuoteCapture(input)
	if err != nil {
		return empty, err
	}
	input = owned
	if ctx == nil || o == nil || o.tree == nil || o.tree.Id() != input.ObjectID ||
		!historyLimits.valid() || !seedLimits.Valid() || !structuralSeedCellLimits(limits) {
		return empty, ErrTorahQuoteNative
	}
	tree := o.tree
	tree.Lock()
	defer tree.Unlock()
	if err = o.GuardReadyLocked(ctx); err != nil {
		return empty, err
	}
	aclHead, err := o.torahQuoteReaderFenceLocked(ctx, tree, "")
	if err != nil {
		return empty, err
	}
	if err = o.torahQuoteManagedOwnerLocked(ctx, tree); err != nil {
		return empty, err
	}
	if err = commitguard.CheckCurrentWrite(ctx, tree, o.signKey.GetPublic()); err != nil {
		return empty, err
	}
	epoch, err := o.verifyStructuralEditorEpochAtTreeLocked(ctx, tree, input.EpochCID, historyLimits, seedLimits, limits)
	if err != nil {
		return empty, err
	}
	if epoch.manifest.SeedActivationCID != input.ExpectedSeedActivationCID || epoch.manifest.SeedSHA256 != input.ExpectedSeedSHA256 ||
		!structuralHistorySameSet(epoch.prefix.history.Frontier, input.ExpectedNativeParents) {
		return empty, ErrStructuralEditorGroupChanged
	}
	data, _, batch, err := torahQuoteVerifiedBatch(ctx, epoch, seedLimits, limits)
	if err != nil {
		return empty, err
	}
	if data.materialization == nil || len(data.materialization.blocks) == 0 {
		return empty, ErrStructuralEditorViewUnavailable
	}
	position := o.ctrl.StructuralProjectionPosition()
	snapshot, err := o.structuralEditorRefreshLocked(ctx, batch, position)
	if err != nil {
		return empty, err
	}
	if snapshot.SHA256 != input.ExpectedProjectionSHA256 {
		return empty, ErrStructuralEditorGroupChanged
	}
	anchor := input.TargetBlockID
	if input.Placement == structural.TorahQuoteAfterLastVisible {
		anchor = data.materialization.blocks[len(data.materialization.blocks)-1].ID
	}
	baseline := structural.TorahQuoteBaseline{SeedActivationCID: epoch.manifest.SeedActivationCID, SeedSHA256: epoch.manifest.SeedSHA256,
		ProjectionSHA256: snapshot.SHA256, NativeParents: append([]string(nil), epoch.prefix.history.Frontier...),
		Placement: input.Placement, AnchorID: anchor, Selection: input.Selection}
	group, err := torahQuoteExpectedGroup(epoch.epochCID, data, baseline, string(input.QuoteInlineUTF8), input.QuoteDirection, seedLimits, limits)
	if err != nil {
		return empty, err
	}
	compound := structural.TorahQuoteGroup{Contract: structural.TorahQuoteDataVersion, OperationID: input.OperationID,
		Baseline: baseline, Group: group, QuoteBirth: 0, QuoteUTF8: input.QuoteUTF8, QuoteDirection: input.QuoteDirection, Source: input.Source}
	if _, err = structural.EncodeTorahQuoteRecords(epoch.manifest.Scope, compound, limits); err != nil {
		return empty, err
	}
	// Own the complete canonical group before releasing the actual native
	// read. No caller slice or mutable anyenc arena is retained by the result.
	raw, err := json.Marshal(compound)
	if err != nil || len(raw) > limits.GroupBytes {
		return empty, structural.ErrLimit
	}
	if json.Unmarshal(raw, &compound) != nil {
		return empty, ErrTorahQuoteNative
	}
	if o.ctrl.StructuralProjectionPosition() != position || !structuralHistorySameSet(epoch.prefix.history.Frontier, tree.Heads()) {
		return empty, ErrStructuralEditorGroupChanged
	}
	if _, err = o.torahQuoteReaderFenceLocked(ctx, tree, aclHead); err != nil {
		return empty, err
	}
	if err = commitguard.CheckCurrentWrite(ctx, tree, o.signKey.GetPublic()); err != nil {
		return empty, err
	}
	return compound, nil
}

// Preserve the exact immutable public request across every service await and
// post-commit observation. The Store independently repeats native admission.
func OwnTorahQuoteInput(input space.TorahQuoteInsertionInput) (space.TorahQuoteInsertionInput, error) {
	if input.Contract != space.TorahQuoteInsertionContract {
		return space.TorahQuoteInsertionInput{}, ErrTorahQuoteNative
	}
	b := input.Binding
	request, err := OwnTorahQuoteGroupRequest(migrationintent.StructuralEditorGroupBinding{
		StoreID: b.StoreID, AccountID: b.AccountID, SpaceID: b.SpaceID, ObjectID: b.ObjectID, OperationID: b.OperationID},
		input.Compound, DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	if err != nil {
		return space.TorahQuoteInsertionInput{}, err
	}
	input.Compound = *request.quote
	return input, nil
}
