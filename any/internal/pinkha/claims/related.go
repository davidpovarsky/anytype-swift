package claims

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"slices"
	"strconv"
	"strings"

	"github.com/anyproto/any-sync-sdk/handler"
	"github.com/anyproto/any-sync-sdk/space"
)

var ErrSnapshotChanged = errors.New("native related candidates changed while loading target trees")

type Readiness struct {
	Version    int    `json:"version"`
	State      string `json:"state"`
	Generation string `json:"generation"`
}

func readiness(view handler.NativeReadView, coverage string, inputs any) Readiness {
	raw, _ := json.Marshal(struct {
		Contract string
		Stamp    handler.NativeReadStamp
		Inputs   any
	}{ContractID, view.ReadStamp(), inputs})
	h := sha256.Sum256(raw)
	state := "ready-local-snapshot"
	if coverage != "complete" {
		state = "incomplete"
	}
	return Readiness{Version: 1, State: state, Generation: hex.EncodeToString(h[:])}
}

type RelatedTarget struct {
	SpaceID             string   `json:"spaceId"`
	ObjectID            string   `json:"objectId"`
	BlockID             string   `json:"blockId,omitempty"`
	ContextItemIDs      []string `json:"contextItemIds"`
	SourceQuoteItemIDs  []string `json:"sourceQuoteItemIds"`
	CanSafelyUnlink     bool     `json:"canSafelyUnlink"`
	SemanticInputSHA256 string   `json:"semanticInputSHA256"`
}

type RelatedResult struct {
	Contract                 string          `json:"contract"`
	Version                  int             `json:"version"`
	Identity                 string          `json:"identity"`
	Coverage                 string          `json:"coverage"`
	Readiness                Readiness       `json:"readiness"`
	Targets                  []RelatedTarget `json:"targets"`
	ConflictingTargets       []Target        `json:"conflictingTargets"`
	UnsupportedClaimsPresent bool            `json:"unsupportedClaimsPresent"`
}

func targetKey(t Target) string {
	return strconv.Itoa(len(t.ObjectID)) + ":" + t.ObjectID + "|" + strconv.Itoa(len(t.BlockID)) + ":" + t.BlockID
}

func relatedCandidates(view handler.NativeReadView, rootID, identity string, limit int) ([]Target, error) {
	rows, err := view.Query(rootID, Dataset, map[string]any{RelatedIndexKey: identity}, 10001)
	if err != nil {
		return nil, err
	}
	if len(rows) > 10000 {
		return nil, ErrReadLimit
	}
	seen := map[string]Target{}
	for _, row := range rows {
		c, err := ClaimFromStored(row)
		if err != nil {
			return nil, err
		}
		seen[targetKey(c.Operation.Target)] = c.Operation.Target
	}
	if len(seen) > limit {
		return nil, ErrReadLimit
	}
	out := make([]Target, 0, len(seen))
	for _, target := range seen {
		out = append(out, target)
	}
	slices.SortFunc(out, func(a, b Target) int { return strings.Compare(targetKey(a), targetKey(b)) })
	return out, nil
}

// FindRelated uses a first indexed read only to declare dependency trees. It
// then repeats all candidate/fold/target checks in one current-ACL snapshot with
// those trees held. A new candidate appearing in between refuses explicitly;
// callers retry, and no incomplete candidate list is reported as ready.
func FindRelated(ctx context.Context, sp space.Space, rootID, identity string, limit int) (RelatedResult, error) {
	if !validText(identity, true, 4096) || limit < 1 || limit > 1000 {
		return RelatedResult{}, ErrInvalid
	}
	dependencies := []string{rootID}
	declared := map[string]bool{rootID: true}
	err := space.NativeReadSnapshot(ctx, sp, []string{rootID}, func(view handler.NativeReadView) error {
		candidates, err := relatedCandidates(view, rootID, identity, limit)
		if err != nil {
			return err
		}
		for _, target := range candidates {
			if _, err := nativeTargetRowForDiscovery(view, sp.Id(), target); errors.Is(err, handler.ErrValidation) {
				continue
			} else if err != nil {
				return err
			}
			if !declared[target.ObjectID] {
				declared[target.ObjectID] = true
				dependencies = append(dependencies, target.ObjectID)
			}
		}
		return nil
	})
	if err != nil {
		return RelatedResult{}, err
	}
	out := RelatedResult{Contract: ContractID, Version: 1, Identity: identity, Coverage: "complete", Targets: []RelatedTarget{}, ConflictingTargets: []Target{}}
	err = space.NativeReadSnapshot(ctx, sp, dependencies, func(view handler.NativeReadView) error {
		unknown, err := view.Query(rootID, Dataset, map[string]any{SemanticStatusKey: map[string]any{"$in": []string{"unsupported-opaque", "invalid-semantic-payload"}}}, 1)
		if err != nil {
			return err
		}
		out.UnsupportedClaimsPresent = len(unknown) > 0
		if out.UnsupportedClaimsPresent {
			out.Coverage = "incomplete-unsupported-payload"
		}
		candidates, err := relatedCandidates(view, rootID, identity, limit)
		if err != nil {
			return err
		}
		inputRows := map[string]string{}
		for _, target := range candidates {
			row, err := nativeTargetRow(view, sp.Id(), target)
			if errors.Is(err, handler.ErrValidation) {
				inputRows[targetKey(target)] = "ineligible"
				continue
			}
			if err != nil {
				return err
			}
			if !declared[target.ObjectID] {
				return ErrSnapshotChanged
			}
			inputRows[targetKey(target)] = row.String()
			if err := validateBlockPath(target, view); errors.Is(err, handler.ErrValidation) {
				inputRows[targetKey(target)] += "|ineligible-block"
				continue
			} else if err != nil {
				return err
			}
			p, err := readTarget(view, rootID, target, 10000)
			if err != nil {
				return err
			}
			semantic := SemanticFold(p)
			if len(p.Conflicts) > 0 || len(p.PendingObserved) > 0 || len(semantic.ConflictingClaimIDs) > 0 {
				out.ConflictingTargets = append(out.ConflictingTargets, target)
				out.Coverage = "incomplete-conflict-or-pending"
				continue
			}
			result := RelatedTarget{SpaceID: sp.Id(), ObjectID: target.ObjectID, BlockID: target.BlockID,
				ContextItemIDs: []string{}, SourceQuoteItemIDs: []string{}, SemanticInputSHA256: semantic.InputSHA256}
			for _, c := range p.Live {
				b, err := bind(c)
				if err != nil {
					continue
				}
				if b.RelatedIdentity != identity {
					continue
				}
				if b.Role == "context" {
					result.ContextItemIDs = append(result.ContextItemIDs, b.ItemID)
				} else if b.Role == "sourceQuote" {
					result.SourceQuoteItemIDs = append(result.SourceQuoteItemIDs, b.ItemID)
				}
			}
			if len(result.ContextItemIDs)+len(result.SourceQuoteItemIDs) == 0 {
				continue
			}
			slices.Sort(result.ContextItemIDs)
			slices.Sort(result.SourceQuoteItemIDs)
			result.CanSafelyUnlink = target.BlockID == "" && len(result.SourceQuoteItemIDs) == 0 && len(result.ContextItemIDs) > 0 && view.CanWrite()
			out.Targets = append(out.Targets, result)
		}
		out.Readiness = readiness(view, out.Coverage, inputRows)
		return nil
	})
	return out, err
}
