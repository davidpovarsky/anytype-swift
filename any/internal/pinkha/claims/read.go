package claims

import (
	"context"
	"errors"
	"slices"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/handler"
	"github.com/anyproto/any-sync-sdk/space"
)

// TargetSnapshot is rebuilt from signed immutable claims and native target
// state. It is not a second association store or a client-maintained cache.
type TargetSnapshot struct {
	Contract  string             `json:"contract"`
	Target    Target             `json:"target"`
	Operation Projection         `json:"operations"`
	Semantic  SemanticProjection `json:"semantic"`
	Readiness Readiness          `json:"readiness"`
}

func readTarget(view handler.LocalReadView, rootID string, target Target, limit int) (Projection, error) {
	rows, err := view.Query(rootID, Dataset, map[string]any{"targetObjectId": target.ObjectID, "targetBlockId": target.BlockID}, limit+1)
	if err != nil {
		return Projection{}, err
	}
	if len(rows) > limit {
		return Projection{}, ErrReadLimit
	}
	seen := map[string]bool{}
	complete := []Claim{}
	for _, row := range rows {
		c, err := ClaimFromStored(row)
		if err != nil {
			return Projection{}, err
		}
		key := operationKey(c.Operation.SpaceID, c.Operation.OperationID)
		if seen[key] {
			continue
		}
		seen[key] = true
		variants, err := view.Query(rootID, Dataset, map[string]any{"logicalKey": key}, MaxVariants+1)
		if err != nil {
			return Projection{}, err
		}
		if len(variants) > MaxVariants {
			return Projection{}, ErrReadLimit
		}
		for _, v := range variants {
			c, err := ClaimFromStored(v)
			if err != nil {
				return Projection{}, err
			}
			complete = append(complete, c)
		}
	}
	return Fold(target, complete), nil
}

func nativeTargetRow(view handler.NativeReadView, spaceID string, target Target) (*anyenc.Value, error) {
	row, err := nativeTargetRowForDiscovery(view, spaceID, target)
	if err != nil {
		return nil, err
	}
	if err := validateDocumentType(view, row.GetString("any", "type")); err != nil {
		return nil, err
	}
	return row, nil
}

// Only the first discovery pass uses this metadata-only filter. No result is
// published until the second pass holds each target/type and validates policy.
func nativeTargetRowForDiscovery(view handler.NativeReadView, spaceID string, target Target) (*anyenc.Value, error) {
	rows, err := view.SpaceObjects(map[string]any{"id": target.ObjectID}, 2)
	if err != nil {
		return nil, err
	}
	if len(rows) != 1 {
		return nil, reject("native target unavailable")
	}
	if err := validateTargetRow(spaceID, target, rows[0]); err != nil {
		return nil, err
	}
	return rows[0], nil
}

func ReadTarget(ctx context.Context, sp space.Space, rootID string, target Target, limit int) (TargetSnapshot, error) {
	if !validText(target.ObjectID, true, 1024) || !validText(target.BlockID, false, 1024) || limit < 1 || limit > 10000 {
		return TargetSnapshot{}, ErrInvalid
	}
	result := TargetSnapshot{Contract: ContractID, Target: target}
	dependencies := []string{rootID, target.ObjectID}
	err := space.NativeReadSnapshot(ctx, sp, dependencies, func(view handler.NativeReadView) error {
		row, err := nativeTargetRow(view, sp.Id(), target)
		if err != nil {
			return err
		}
		if target.BlockID != "" {
			if err := validateTarget(sp.Id(), target, view); err != nil {
				return err
			}
		}
		p, err := readTarget(view, rootID, target, limit)
		if err != nil {
			return err
		}
		result.Operation = p
		result.Semantic = SemanticFold(p)
		result.Readiness = readiness(view, result.Semantic.Coverage, row.String())
		return nil
	})
	return result, err
}

type SourceResult struct {
	Contract                 string    `json:"contract"`
	Field                    string    `json:"field"`
	Identity                 string    `json:"identity"`
	ObjectIDs                []string  `json:"objectIds"`
	ConflictedObjectIDs      []string  `json:"conflictedObjectIds"`
	Coverage                 string    `json:"coverage"`
	UnsupportedClaimsPresent bool      `json:"unsupportedClaimsPresent"`
	Readiness                Readiness `json:"readiness"`
}

// FindSource uses native per-claim indexes to find candidates, then expands
// only their target/operation groups in the same ACL-fenced SQLite snapshot.
// All candidate native target trees are held during the final read so a native
// deletion cannot be mistaken for a still-live projection row.
// A Space may hold arbitrarily many unrelated claims; bounds apply to matches
// and each target, never silently truncate the Space or return a partial page.
func FindSource(ctx context.Context, sp space.Space, rootID, field, identity string, limit int) (SourceResult, error) {
	if field != SourcesIndexKey && field != TopicsIndexKey && field != WordsIndexKey {
		return SourceResult{}, ErrInvalid
	}
	if !validText(identity, true, 4096) || limit < 1 || limit > 1000 {
		return SourceResult{}, ErrInvalid
	}
	out := SourceResult{Contract: ContractID, Field: field, Identity: identity, ObjectIDs: []string{}, ConflictedObjectIDs: []string{}, Coverage: "complete"}
	dependencies := []string{rootID}
	declared := map[string]bool{rootID: true}
	err := space.NativeReadSnapshot(ctx, sp, []string{rootID}, func(view handler.NativeReadView) error {
		rows, err := view.Query(rootID, Dataset, map[string]any{field: identity}, 10001)
		if err != nil {
			return err
		}
		if len(rows) > 10000 {
			return ErrReadLimit
		}
		for _, row := range rows {
			c, err := ClaimFromStored(row)
			if err != nil {
				return err
			}
			target := c.Operation.Target
			if target.BlockID != "" || declared[target.ObjectID] {
				continue
			}
			if _, err := nativeTargetRowForDiscovery(view, sp.Id(), target); errors.Is(err, handler.ErrValidation) {
				continue
			} else if err != nil {
				return err
			}
			if len(dependencies) > limit {
				return ErrReadLimit
			}
			declared[target.ObjectID] = true
			dependencies = append(dependencies, target.ObjectID)
		}
		return nil
	})
	if err != nil {
		return SourceResult{}, err
	}
	err = space.NativeReadSnapshot(ctx, sp, dependencies, func(view handler.NativeReadView) error {
		unknown, err := view.Query(rootID, Dataset, map[string]any{SemanticStatusKey: map[string]any{"$in": []string{"unsupported-opaque", "invalid-semantic-payload"}}}, 1)
		if err != nil {
			return err
		}
		out.UnsupportedClaimsPresent = len(unknown) > 0
		if out.UnsupportedClaimsPresent {
			out.Coverage = "incomplete-unsupported-payload"
		}
		candidates, err := view.Query(rootID, Dataset, map[string]any{field: identity}, 10001)
		if err != nil {
			return err
		}
		if len(candidates) > 10000 {
			return ErrReadLimit
		}
		seen := map[string]bool{}
		inputRows := map[string]string{}
		for _, row := range candidates {
			c, err := ClaimFromStored(row)
			if err != nil {
				return err
			}
			target := c.Operation.Target
			if target.BlockID != "" || seen[target.ObjectID] {
				continue
			}
			seen[target.ObjectID] = true
			if len(seen) > limit {
				return ErrReadLimit
			}
			targetRow, err := nativeTargetRow(view, sp.Id(), target)
			if errors.Is(err, handler.ErrValidation) {
				inputRows[target.ObjectID] = "ineligible"
				continue
			}
			if err != nil {
				return err
			}
			if !declared[target.ObjectID] {
				return ErrSnapshotChanged
			}
			inputRows[target.ObjectID] = targetRow.String()
			p, err := readTarget(view, rootID, target, 10000)
			if err != nil {
				return err
			}
			s := SemanticFold(p)
			if len(p.Conflicts) > 0 || len(p.PendingObserved) > 0 || len(s.ConflictingClaimIDs) > 0 {
				out.ConflictedObjectIDs = append(out.ConflictedObjectIDs, target.ObjectID)
				out.Coverage = "incomplete-conflict-or-pending"
				continue
			}
			values := s.Sources
			if field == TopicsIndexKey {
				values = s.Topics
			}
			if field == WordsIndexKey {
				values = s.Words
			}
			if slices.Contains(values, identity) {
				out.ObjectIDs = append(out.ObjectIDs, target.ObjectID)
			}
		}
		out.Readiness = readiness(view, out.Coverage, inputRows)
		return nil
	})
	slices.Sort(out.ObjectIDs)
	slices.Sort(out.ConflictedObjectIDs)
	return out, err
}
