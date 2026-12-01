package claims

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"slices"
	"strings"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/handler"
	"github.com/anyproto/any-sync-sdk/space"
)

const AuthorizedOperationReadContract = "pinkha-authorized-operation-read-v1"
const AuthorizedOperationReadScope = "logical-operation-closure"
const MaxAuthorizedOperationReadBytes = 4 * 1024 * 1024

var ErrOperationTargetStateUnavailable = errors.New("native operation target state unavailable")
var ErrOperationHistoryUnavailable = errors.New("native operation history unavailable")
var ErrOperationHistoryInvalid = errors.New("native operation history invalid")

type OperationReachability string

const (
	OperationLiveDocument     OperationReachability = "liveDocument"
	OperationLiveBlock        OperationReachability = "liveBlock"
	OperationUnreachableBlock OperationReachability = "unreachableBlock"
)

// These are native results, not request authority or transport envelopes.
type AuthorizedOperationVariant struct {
	Record         []byte
	CanonicalBytes []byte
	Reachability   OperationReachability
}

type AuthorizedOperationRead struct {
	SpaceID     string
	RootID      string
	OperationID string
	Variants    []AuthorizedOperationVariant
	Readiness   Readiness
}

type operationReadCandidate struct {
	digest  string
	objects []string
}

func operationReadRows(view handler.LocalReadView, rootID, spaceID, operationID string) ([]*anyenc.Value, operationReadCandidate, error) {
	rows, err := view.Query(rootID, Dataset, map[string]any{"logicalKey": operationKey(spaceID, operationID)}, MaxVariants+1)
	if err != nil {
		return nil, operationReadCandidate{}, err
	}
	if len(rows) > MaxVariants {
		return nil, operationReadCandidate{}, ErrReadLimit
	}
	for _, row := range rows {
		if row == nil {
			return nil, operationReadCandidate{}, ErrOperationHistoryInvalid
		}
	}
	slices.SortFunc(rows, func(a, b *anyenc.Value) int { return strings.Compare(a.GetString("id"), b.GetString("id")) })
	seen := map[string]bool{}
	objects := map[string]bool{}
	var material bytes.Buffer
	size := 0
	for _, row := range rows {
		raw := row.String()
		size += len(raw)
		if size > MaxAuthorizedOperationReadBytes {
			return nil, operationReadCandidate{}, ErrReadLimit
		}
		claim, err := ClaimFromStored(row)
		if err != nil {
			return nil, operationReadCandidate{}, errors.Join(ErrOperationHistoryInvalid, err)
		}
		if claim.Operation.SpaceID != spaceID || claim.Operation.OperationID != operationID || seen[claim.ID] {
			return nil, operationReadCandidate{}, ErrOperationHistoryInvalid
		}
		if claim.Operation.Target.ObjectID == rootID {
			return nil, operationReadCandidate{}, ErrOperationTargetStateUnavailable
		}
		seen[claim.ID] = true
		objects[claim.Operation.Target.ObjectID] = true
		putBytes(&material, []byte(raw))
	}
	digest := sha256.Sum256(material.Bytes())
	result := operationReadCandidate{digest: hex.EncodeToString(digest[:]), objects: []string{}}
	for id := range objects {
		result.objects = append(result.objects, id)
	}
	slices.Sort(result.objects)
	return rows, result, nil
}

// Discovery releases only a bounded dependency list and content digest. The
// final snapshot repeats the whole logical-key query while every target is held.
func ReadAuthorizedOperation(ctx context.Context, sp space.Space, rootID, operationID string) (*AuthorizedOperationRead, error) {
	if sp == nil {
		return nil, ErrInvalid
	}
	return readAuthorizedOperation(ctx, sp.Id(), rootID, operationID, func(ids []string, read func(handler.NativeReadView) error) error {
		return space.NativeReadSnapshot(ctx, sp, ids, read)
	})
}

func ValidateAuthorizedOperationID(operationID string) error {
	if !validHex(operationID, 16) {
		return ErrInvalid
	}
	return nil
}

func readAuthorizedOperation(ctx context.Context, spaceID, rootID, operationID string, snapshot func([]string, func(handler.NativeReadView) error) error) (*AuthorizedOperationRead, error) {
	if ctx == nil || snapshot == nil || !validText(spaceID, true, 1024) || !validText(rootID, true, 1024) || ValidateAuthorizedOperationID(operationID) != nil {
		return nil, ErrInvalid
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	var candidate operationReadCandidate
	err := snapshot([]string{rootID}, func(view handler.NativeReadView) error {
		_, current, err := operationReadRows(view, rootID, spaceID, operationID)
		candidate = current
		return err
	})
	if err != nil {
		if errors.Is(err, space.ErrObjectNotFound) || errors.Is(err, space.ErrObjectDeleted) {
			return nil, errors.Join(ErrOperationHistoryUnavailable, err)
		}
		return nil, err
	}
	dependencies := append([]string{rootID}, candidate.objects...)
	var result *AuthorizedOperationRead
	err = snapshot(dependencies, func(view handler.NativeReadView) error {
		var err error
		result, err = authorizedOperationFromView(ctx, view, spaceID, rootID, operationID, candidate)
		return err
	})
	if err != nil {
		if errors.Is(err, space.ErrObjectNotFound) || errors.Is(err, space.ErrObjectDeleted) {
			return nil, errors.Join(ErrOperationTargetStateUnavailable, err)
		}
		return nil, err
	}
	return result, nil
}

func authorizedOperationFromView(ctx context.Context, view handler.NativeReadView, spaceID, rootID, operationID string, expected operationReadCandidate) (*AuthorizedOperationRead, error) {
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	rows, current, err := operationReadRows(view, rootID, spaceID, operationID)
	if err != nil {
		return nil, err
	}
	if expected.digest != current.digest || !slices.Equal(expected.objects, current.objects) {
		return nil, ErrSnapshotChanged
	}
	result := &AuthorizedOperationRead{SpaceID: spaceID, RootID: rootID, OperationID: operationID, Variants: []AuthorizedOperationVariant{}}
	inputs := map[string]any{"scope": AuthorizedOperationReadScope, "readContract": AuthorizedOperationReadContract,
		"spaceId": spaceID, "operationId": operationID, "closureDigest": current.digest}
	size := 0
	for _, row := range rows {
		claim, err := ClaimFromStored(row)
		if err != nil {
			return nil, err
		}
		target := claim.Operation.Target
		targetRow, err := nativeTargetRow(view, spaceID, Target{ObjectID: target.ObjectID})
		if err != nil {
			return nil, errors.Join(ErrOperationTargetStateUnavailable, err)
		}
		reachability, err := operationBlockReachability(ctx, view, target)
		if err != nil {
			return nil, err
		}
		canonical, err := claim.Operation.CanonicalBytes()
		if err != nil {
			return nil, err
		}
		raw := []byte(row.String())
		size += len(raw) + len(canonical)
		if size > MaxAuthorizedOperationReadBytes {
			return nil, ErrReadLimit
		}
		result.Variants = append(result.Variants, AuthorizedOperationVariant{Record: raw,
			CanonicalBytes: canonical, Reachability: reachability})
		inputs[targetKey(target)] = map[string]any{"row": targetRow.String(), "reachability": string(reachability)}
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	result.Readiness = readiness(view, "complete", inputs)
	return result, nil
}

// A missing path in a verified live document is unreachable, not a historical
// deletion assertion. Malformed or cyclic graph state never releases claims.
func operationBlockReachability(ctx context.Context, view handler.LocalReadView, target Target) (OperationReachability, error) {
	if target.BlockID == "" {
		return OperationLiveDocument, nil
	}
	seen := map[string]bool{}
	for id := target.BlockID; id != ""; {
		if err := ctx.Err(); err != nil {
			return "", err
		}
		if !validText(id, true, 1024) || seen[id] {
			return "", ErrOperationTargetStateUnavailable
		}
		if len(seen) >= 256 {
			return "", ErrReadLimit
		}
		seen[id] = true
		row, err := view.Lookup(target.ObjectID, "editor_blocks", id)
		if err != nil {
			return "", err
		}
		if row == nil {
			return OperationUnreachableBlock, nil
		}
		if row.GetString("id") != id {
			return "", ErrOperationTargetStateUnavailable
		}
		if deleted := row.Get("_deletedAt"); deleted != nil {
			if deleted.Type() != anyenc.TypeDateTime {
				return "", ErrOperationTargetStateUnavailable
			}
			return OperationUnreachableBlock, nil
		}
		parent := row.Get("nav", "parentId")
		if parent == nil || parent.Type() != anyenc.TypeString || !validText(parent.GetString(), false, 1024) {
			return "", ErrOperationTargetStateUnavailable
		}
		id = parent.GetString()
	}
	return OperationLiveBlock, nil
}
