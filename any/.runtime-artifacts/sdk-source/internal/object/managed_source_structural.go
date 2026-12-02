package object

import (
	"context"
	"errors"
	"sort"
	"strings"

	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
)

// This dispatch never treats structural controls as generic CRDT records.
// The original typed parsers remain the sole payload/grammar decoder.
func managedSourceStructuralCharge(raw []byte, dataType string) (int, error) {
	encoded, decoded := 0, DefaultStructuralHistoryLimits().RawChangeBytes
	switch dataType {
	case migrationintent.StructuralActivationDataset:
		encoded = migrationintent.StructuralActivationPayloadBytes
	case structural.EditorEpochNativeDataType:
		encoded, decoded = structuralEditorEpochPayloadBytes, structuralEditorEpochPayloadBytes
	case structural.EditorLifecycleNativeDataType, structural.TorahQuoteNativeDataType:
		encoded = migrationintent.StructuralEditorGroupPayloadBytes
	default:
		return 0, managedsource.ErrCorrupt
	}
	if len(raw) == 0 || len(raw) > encoded {
		return 0, managedsource.ErrCorrupt
	}
	charge, err := structuralHistoryPayloadCharge(raw, decoded)
	if err != nil {
		// A malformed or per-entry oversized control is NOT full-history
		// overflow and can never select the identity-only fallback.
		return 0, errors.Join(managedsource.ErrCorrupt, err)
	}
	return charge, nil
}

// ValidateManagedSourceNativePayload is called only after the source-specific
// original signed envelope/scope checks. It returns no authority or source ACK.
func ValidateManagedSourceNativePayload(spaceID, objectID string, change *objecttree.Change) error {
	if change == nil {
		return managedsource.ErrCorrupt
	}
	if !managedsource.StructuralEnvelopeType(change.DataType) {
		return ValidateManagedSourcePayload(change.Data, change.DataType)
	}
	if _, err := managedSourceStructuralCharge(change.Data, change.DataType); err != nil {
		return err
	}
	_, err := InspectManagedStructuralPayload(spaceID, objectID, change)
	if err != nil {
		return errors.Join(managedsource.ErrCorrupt, err)
	}
	return nil
}

type sourceStructuralOrder struct {
	id, order string
}

const (
	sourceHasControl uint8 = 1
	sourceHasEpoch   uint8 = 2
)

// sourceStructuralLinks verifies only typed native linkage and source authority.
// It does NOT run or replace the original editor fold, certify a winning group,
// or turn a structural node into a source operation. Full capture and the
// complete streaming scan both use this exact verifier.
type sourceStructuralLinks struct {
	ctx                      context.Context
	identity                 managedsource.Identity
	objectID                 string
	lookup                   func(string) (*objecttree.Change, error)
	coveredBootstrap         func(map[string]bool) (bool, error)
	reserve                  func(int) error
	flags                    map[string]uint8
	seedID, seedSHA, epochID string
	seedCovered              map[string]bool
	hasControl               bool
}

func (v *sourceStructuralLinks) ancestors(parents []string, limit int) (map[string]bool, error) {
	if limit < 1 || limit > DefaultStructuralHistoryLimits().Nodes {
		return nil, managedsource.ErrCorrupt
	}
	seen := map[string]bool{}
	queue := append([]string(nil), parents...)
	for len(queue) > 0 {
		if err := v.ctx.Err(); err != nil {
			return nil, err
		}
		id := queue[len(queue)-1]
		queue = queue[:len(queue)-1]
		if seen[id] {
			continue
		}
		if len(seen) >= limit || !structuralHistoryID(id) {
			return nil, managedsource.ErrCorrupt
		}
		seen[id] = true
		if id == v.objectID {
			continue
		}
		native, err := v.lookup(id)
		if err != nil || native == nil || native.Id != id ||
			len(native.PreviousIds) == 0 ||
			len(native.PreviousIds) > DefaultStructuralHistoryLimits().Parents {
			return nil, managedsource.ErrUnknown
		}
		// The outer source scan independently authenticates EVERY original
		// stored row/parent and reaches EOF under the same native tree lock.
		queue = append(queue, native.PreviousIds...)
	}
	if !seen[v.objectID] {
		return nil, managedsource.ErrUnknown
	}
	return seen, nil
}

func (v *sourceStructuralLinks) observe(native *objecttree.Change,
	proof *ManagedStructuralPayloadProof, sourceStage string) error {
	if err := v.ctx.Err(); err != nil {
		return err
	}
	if native == nil || native.Id == "" || native.Id == v.objectID {
		return managedsource.ErrCorrupt
	}
	inherited := uint8(0)
	for _, parent := range native.PreviousIds {
		inherited |= v.flags[parent]
	}
	// A source update signed after structural authority entered its ancestry
	// cannot claim that changing a stale legacy paragraph edited the v2 graph.
	// Concurrent source operations without that ancestry retain their genuine
	// historical source evidence; the original epoch barrier handles conflicts.
	if (sourceStage == "title" || sourceStage == "update") && inherited&sourceHasControl != 0 {
		return managedsource.ErrConflict
	}
	flags := inherited
	if proof != nil {
		if proof.AccountID != v.identity.Scope.AccountID ||
			proof.SpaceID != v.identity.Scope.SpaceID || proof.ObjectID != v.objectID ||
			!structuralHistorySameSet(proof.NativeParents, native.PreviousIds) {
			return managedsource.ErrCorrupt
		}
		switch proof.Kind {
		case ManagedStructuralSeed:
			if v.seedID != "" {
				return managedsource.ErrConflict
			}
			covered, err := v.ancestors(native.PreviousIds, len(proof.CoveredInputIDs))
			if err != nil {
				return err
			}
			if len(covered) != len(proof.CoveredInputIDs) {
				return managedsource.ErrCorrupt
			}
			for _, id := range proof.CoveredInputIDs {
				if !covered[id] {
					return managedsource.ErrCorrupt
				}
			}
			// A derived root plus a signed structural manifest is insufficient:
			// this exact seed prefix must contain a completed ORIGINAL signed
			// source bootstrap/projection pair, not a later/concurrent claim.
			complete, err := v.coveredBootstrap(covered)
			if err != nil {
				return err
			}
			if !complete {
				return managedsource.ErrCorrupt
			}
			charge := len(native.Id) + len(proof.SeedSHA256) + 256
			for id := range covered {
				charge += len(id) + 256
			}
			if err := v.reserve(charge); err != nil {
				return err
			}
			v.seedID, v.seedSHA = strings.Clone(native.Id), strings.Clone(proof.SeedSHA256)
			v.seedCovered = covered
		case ManagedStructuralEpoch:
			if v.seedID == "" {
				return managedsource.ErrUnknown
			}
			if v.epochID != "" {
				return managedsource.ErrConflict
			}
			if proof.SeedActivationCID != v.seedID || proof.SeedSHA256 != v.seedSHA ||
				proof.EpochCID != native.Id {
				return managedsource.ErrCorrupt
			}
			covered, err := v.ancestors(native.PreviousIds, DefaultStructuralHistoryLimits().Nodes)
			if err != nil {
				return err
			}
			if !covered[v.seedID] {
				return managedsource.ErrCorrupt
			}
			for id := range v.seedCovered {
				if !covered[id] {
					return managedsource.ErrCorrupt
				}
			}
			// Match the original epoch barrier: no uncovered editor/control
			// input may be hidden between the signed seed prefix and epoch.
			for id := range covered {
				if id == v.seedID || v.seedCovered[id] {
					continue
				}
				ancestor, err := v.lookup(id)
				if err != nil || ancestor == nil || ancestor.Id != id {
					return managedsource.ErrUnknown
				}
				if ancestor.DataType == "editor_blocks" || managedsource.StructuralEnvelopeType(ancestor.DataType) {
					return managedsource.ErrConflict
				}
			}
			if err := v.reserve(len(native.Id) + 256); err != nil {
				return err
			}
			v.epochID = strings.Clone(native.Id)
			flags |= sourceHasEpoch
		case ManagedStructuralGroup, ManagedStructuralTorahQuote:
			if v.epochID == "" {
				return managedsource.ErrUnknown
			}
			if proof.EpochCID != v.epochID || inherited&sourceHasEpoch == 0 ||
                (proof.Kind==ManagedStructuralTorahQuote && (proof.SeedActivationCID!=v.seedID || proof.SeedSHA256!=v.seedSHA)) {
				return managedsource.ErrCorrupt
			}
			// Whole-group semantic/CAS acceptance remains solely the original
			// structural fold. This comparison grants no projection or ACK.
		default:
			return managedsource.ErrCorrupt
		}
		v.hasControl = true
		flags |= sourceHasControl
	}
	if flags != 0 {
		if err := v.reserve(len(native.Id) + 256); err != nil {
			return err
		}
		if v.flags == nil {
			v.flags = map[string]uint8{}
		}
		v.flags[strings.Clone(native.Id)] = flags
	}
	return nil
}

func (o *Object) verifySourceStructuralLinksLocked(ctx context.Context,
	snapshot *ManagedSourceSnapshot, order []sourceStructuralOrder,
	proofs map[string]ManagedStructuralPayloadProof) error {
	return o.verifySourceStructuralLinksAtTreeLocked(ctx, o.tree, snapshot, order, proofs)
}

func (o *Object) verifySourceStructuralLinksAtTreeLocked(ctx context.Context, tree objecttree.ObjectTree,
	snapshot *ManagedSourceSnapshot, order []sourceStructuralOrder,
	proofs map[string]ManagedStructuralPayloadProof) error {
	if len(proofs) == 0 {
		return nil
	}
	// Full capture already authenticated the complete bounded closure. Sorting
	// uses each peer's actual native order solely for parent-before-child
	// traversal, never as cross-device identity or an acknowledgement.
	sort.Slice(order, func(i, j int) bool { return order[i].order < order[j].order })
	metadata := sourceReadSummary{}
	links := sourceStructuralLinks{ctx: ctx, identity: snapshot.Identity, objectID: snapshot.ObjectID,
		lookup: tree.GetChange, reserve: metadata.reserve,
		coveredBootstrap: func(covered map[string]bool) (bool, error) {
			for _, commit := range snapshot.Commits {
				if commit.Stage == "projection" && covered[commit.ChangeID] {
					return true, nil
				}
			}
			return false, nil
		}}
	visited := map[string]bool{snapshot.ObjectID: true}
	lastOrder := ""
	for _, item := range order {
		if item.order == "" || item.order <= lastOrder {
			return managedsource.ErrCorrupt
		}
		lastOrder = item.order
		native, err := tree.GetChange(item.id)
		if err != nil || native == nil || native.Id != item.id {
			return managedsource.ErrUnknown
		}
		for _, parent := range native.PreviousIds {
			if !visited[parent] {
				return managedsource.ErrUnknown
			}
		}
		stage := ""
		if entry := snapshot.entries[item.id]; entry != nil {
			stage = entry.trace["stage"]
		}
		var proof *ManagedStructuralPayloadProof
		if value, found := proofs[item.id]; found {
			proof = &value
		}
		if err := links.observe(native, proof, stage); err != nil {
			return err
		}
		visited[item.id] = true
	}
	snapshot.HasStructuralControls, snapshot.StructuralEpochCID = links.hasControl, links.epochID
	return nil
}

// Streaming does not retain all bootstrap bodies or operation receipts. For a
// signed seed, independently find a complete original source pair INSIDE its
// bounded covered prefix. The outer scan still validates every row through EOF.
func (o *Object) sourceReadCoveredBootstrapLocked(ctx context.Context, identity managedsource.Identity,
	covered map[string]bool, acl list.AclList) (bool, error) {
	for id := range covered {
		if id == o.tree.Id() {
			continue
		}
		native, err := o.tree.GetChange(id)
		if err != nil || native == nil || native.Id != id {
			return false, managedsource.ErrUnknown
		}
		if native.DataType != "editor_blocks" {
			continue
		}
		stored, err := o.tree.Storage().Get(ctx, id)
		if err != nil {
			return false, err
		}
		entry, err := o.sourceReadEntryLocked(ctx, identity, stored, acl)
		if err != nil {
			return false, err
		}
		if entry.trace["stage"] != "projection" {
			continue
		}
		commit, parentID, err := o.sourceReadPairLocked(ctx, identity, entry, acl)
		if err != nil {
			return false, err
		}
		if commit.Stage == "projection" && covered[parentID] {
			return true, nil
		}
	}
	return false, nil
}
