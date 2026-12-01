package claims

import (
	"context"
	"encoding/json"
	"errors"
	"slices"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/handler"
	"github.com/anyproto/any-sync-sdk/space"
)

const ObjectSnapshotScope = "object-logical-closure"

// ObjectSnapshot is complete for one object's document and block claim history,
// plus every global logical variant of those claims. Foreign-object rows are
// collision witnesses, not a complete snapshot of those other objects. Fold
// logical collisions before filtering to TargetObjectID or reachable blocks.
//
// Every legitimate same-target predecessor is already an object seed. Every
// foreign witness collides with a seed, so it is quarantined before its observed
// references are processed. Recursively importing foreign predecessors would
// enlarge the scope without changing this object's projection.
type ObjectSnapshot struct {
	Contract               string            `json:"contract"`
	Scope                  string            `json:"scope"`
	Version                int               `json:"version"`
	SpaceID                string            `json:"spaceId"`
	RootObjectID           string            `json:"rootObjectId"`
	Dataset                string            `json:"dataset"`
	TargetObjectID         string            `json:"targetObjectId"`
	Complete               bool              `json:"complete"`
	Limit                  int               `json:"limit"`
	Records                []json.RawMessage `json:"records"`
	ReachableClaimBlockIDs []string          `json:"reachableClaimBlockIds"`
	Readiness              Readiness         `json:"readiness"`
}

func ReadObjectSnapshot(ctx context.Context, sp space.Space, rootID, objectID string, limit int, previous string) (*ObjectSnapshot, error) {
	if !validText(objectID, true, 1024) || limit < 1 || limit > MaxSnapshotRecords {
		return nil, ErrInvalid
	}
	var result *ObjectSnapshot
	err := space.NativeReadSnapshot(ctx, sp, []string{rootID, objectID}, func(view handler.NativeReadView) error {
		var err error
		result, err = objectSnapshotFromView(view, sp.Id(), rootID, objectID, limit, previous)
		return err
	})
	return result, err
}

func objectSnapshotFromView(view handler.NativeReadView, spaceID, rootID, objectID string, limit int, previous string) (*ObjectSnapshot, error) {
	targetRow, err := nativeTargetRow(view, spaceID, Target{ObjectID: objectID})
	if err != nil {
		return nil, err
	}
	// The native objects row is stamped by every object apply. Include it
	// alongside native heads/ACL/generation so eligibility and graph changes
	// invalidate a previously acquired scoped state.
	ready := readiness(view, "complete", map[string]any{"scope": ObjectSnapshotScope, "objectId": objectID, "row": targetRow.String()})
	if previous != "" && previous == ready.Generation {
		return nil, nil
	}
	seeds, err := view.Query(rootID, Dataset, map[string]any{"targetObjectId": objectID}, limit+1)
	if err != nil {
		return nil, err
	}
	if len(seeds) > limit {
		return nil, ErrReadLimit
	}
	records := map[string]*anyenc.Value{}
	keys := map[string]bool{}
	blocks := map[string]bool{}
	seedIDs := map[string]bool{}
	for _, row := range seeds {
		claim, err := ClaimFromStored(row)
		if err != nil {
			return nil, err
		}
		if claim.Operation.SpaceID != spaceID || claim.Operation.Target.ObjectID != objectID {
			return nil, ErrInvalid
		}
		seedIDs[claim.RecordID()] = true
		if claim.Operation.Target.BlockID != "" {
			blocks[claim.Operation.Target.BlockID] = true
		}
		key := operationKey(spaceID, claim.Operation.OperationID)
		if keys[key] {
			continue
		}
		keys[key] = true
		variants, err := view.Query(rootID, Dataset, map[string]any{"logicalKey": key}, MaxVariants+1)
		if err != nil {
			return nil, err
		}
		if len(variants) > MaxVariants {
			return nil, ErrReadLimit
		}
		for _, variant := range variants {
			c, err := ClaimFromStored(variant)
			if err != nil {
				return nil, err
			}
			if c.Operation.SpaceID != spaceID || operationKey(spaceID, c.Operation.OperationID) != key {
				return nil, ErrInvalid
			}
			records[c.RecordID()] = variant
			if len(records) > limit {
				return nil, ErrReadLimit
			}
		}
	}
	for id := range seedIDs {
		if records[id] == nil {
			return nil, ErrInvalid
		}
	}
	ids := make([]string, 0, len(records))
	for id := range records {
		ids = append(ids, id)
	}
	slices.Sort(ids)
	result := &ObjectSnapshot{Contract: ContractID, Scope: ObjectSnapshotScope, Version: 1, SpaceID: spaceID, RootObjectID: rootID, Dataset: Dataset, TargetObjectID: objectID, Complete: true, Limit: limit, Records: []json.RawMessage{}, ReachableClaimBlockIDs: []string{}, Readiness: ready}
	size := 0
	for _, id := range ids {
		raw := json.RawMessage(records[id].String())
		size += len(raw)
		if size > MaxSnapshotBytes {
			return nil, ErrReadLimit
		}
		result.Records = append(result.Records, raw)
	}
	for blockID := range blocks {
		err := validateTarget(spaceID, Target{ObjectID: objectID, BlockID: blockID}, view)
		if errors.Is(err, handler.ErrValidation) {
			continue
		}
		if err != nil {
			return nil, err
		}
		result.ReachableClaimBlockIDs = append(result.ReachableClaimBlockIDs, blockID)
	}
	slices.Sort(result.ReachableClaimBlockIDs)
	encoded, err := json.Marshal(result)
	if err != nil {
		return nil, err
	}
	if len(encoded) > MaxSnapshotBytes {
		return nil, ErrReadLimit
	}
	return result, nil
}
