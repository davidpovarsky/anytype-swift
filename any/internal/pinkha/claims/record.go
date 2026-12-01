package claims

import (
	"bytes"
	"encoding/base64"
	"encoding/json"
	"errors"
	"io"
	"slices"
	"strings"
)

// Record is the closed, flat Any dataset wire format. Creator is not accepted
// from a caller: the native apply handler derives it from the signed envelope.
type Record struct {
	Version        uint32   `json:"version"`
	OperationID    string   `json:"operationId"`
	SpaceID        string   `json:"spaceId"`
	AuthorID       string   `json:"authorId"`
	Kind           Kind     `json:"kind"`
	TargetObjectID string   `json:"targetObjectId"`
	TargetBlockID  string   `json:"targetBlockId"`
	ProviderID     string   `json:"providerId"`
	CanonicalRef   string   `json:"canonicalRef"`
	Payload        string   `json:"payload"`
	Observed       []string `json:"observed"`
	LogicalKey     string   `json:"logicalKey"`
	ContentHash    string   `json:"contentHash"`
}

// RecordID is Any's slash-free spelling of the existing physical claim ID.
func (c Claim) RecordID() string { return strings.ReplaceAll(c.ID, "/", "") }

func Make(op Operation) (Claim, error) {
	c, _, err := makeClaim(op)
	return c, err
}

func EncodeRecord(c Claim) Record {
	op := c.Operation
	return Record{Version: op.Version, OperationID: op.OperationID,
		SpaceID: op.SpaceID, AuthorID: op.AuthorID, Kind: op.Kind,
		TargetObjectID: op.Target.ObjectID, TargetBlockID: op.Target.BlockID,
		ProviderID: op.Source.ProviderID, CanonicalRef: op.Source.CanonicalRef,
		Payload:  base64.StdEncoding.EncodeToString(op.Payload),
		Observed: normalizedObserved(op.Observed), LogicalKey: operationKey(op.SpaceID, op.OperationID),
		ContentHash: c.Digest}
}

func DecodeRecord(id string, raw []byte) (Claim, error) {
	if len(raw) > MaxWireBytes || !validHex(id, 64) {
		return Claim{}, ErrInvalid
	}
	var r Record
	d := json.NewDecoder(bytes.NewReader(raw))
	d.DisallowUnknownFields()
	if err := d.Decode(&r); err != nil {
		return Claim{}, errors.Join(ErrInvalid, err)
	}
	var trailing any
	if d.Decode(&trailing) != io.EOF {
		return Claim{}, ErrInvalid
	}
	return r.Claim(id)
}

func (r Record) Claim(id string) (Claim, error) {
	payload, err := base64.StdEncoding.DecodeString(r.Payload)
	if err != nil || r.Observed == nil || base64.StdEncoding.EncodeToString(payload) != r.Payload ||
		!slices.Equal(r.Observed, normalizedObserved(r.Observed)) {
		return Claim{}, ErrInvalid
	}
	c, err := Make(Operation{Version: r.Version, SpaceID: r.SpaceID,
		OperationID: r.OperationID, AuthorID: r.AuthorID, Kind: r.Kind,
		Target:  Target{ObjectID: r.TargetObjectID, BlockID: r.TargetBlockID},
		Source:  Source{ProviderID: r.ProviderID, CanonicalRef: r.CanonicalRef},
		Payload: payload, Observed: r.Observed})
	if err != nil {
		return Claim{}, err
	}
	if c.RecordID() != id || c.Digest != r.ContentHash || operationKey(r.SpaceID, r.OperationID) != r.LogicalKey {
		return Claim{}, ErrInvalid
	}
	return c, nil
}

// Fold applies the same order-independent semantics as the original store:
// quarantine every variant of a colliding logical operation BEFORE processing
// predecessors, then suppress only observed physical IDs at the same target.
// Callers must supply complete variant sets for every candidate logical key.
func Fold(target Target, candidates []Claim) Projection {
	groups := make(map[string][]Claim)
	seen := make(map[string]bool)
	for _, c := range candidates {
		if seen[c.ID] {
			continue
		}
		seen[c.ID] = true
		key := operationKey(c.Operation.SpaceID, c.Operation.OperationID)
		groups[key] = append(groups[key], c)
	}
	result := Projection{Live: []Claim{}, Conflicts: []Conflict{}, PendingObserved: []string{}}
	active := make(map[string]Claim)
	for key, variants := range groups {
		if len(variants) > 1 {
			slices.SortFunc(variants, func(a, b Claim) int { return strings.Compare(a.ID, b.ID) })
			result.Conflicts = append(result.Conflicts, Conflict{LogicalKey: key, Variants: variants})
			continue
		}
		if variants[0].Operation.Target == target {
			active[variants[0].ID] = variants[0]
		}
	}
	removed, pending := map[string]bool{}, map[string]bool{}
	for _, c := range active {
		for _, id := range c.Operation.Observed {
			if predecessor, ok := active[id]; ok && predecessor.Operation.Target == target {
				removed[id] = true
			} else {
				pending[id] = true
			}
		}
	}
	for _, c := range active {
		if c.Operation.Kind != Remove && !removed[c.ID] {
			result.Live = append(result.Live, c)
		}
	}
	for id := range pending {
		result.PendingObserved = append(result.PendingObserved, id)
	}
	slices.SortFunc(result.Live, func(a, b Claim) int {
		if x := strings.Compare(a.Operation.OperationID, b.Operation.OperationID); x != 0 {
			return x
		}
		return strings.Compare(a.ID, b.ID)
	})
	slices.SortFunc(result.Conflicts, func(a, b Conflict) int { return strings.Compare(a.LogicalKey, b.LogicalKey) })
	slices.Sort(result.PendingObserved)
	return result
}

type Conflict struct {
	LogicalKey string  `json:"logicalKey"`
	Variants   []Claim `json:"variants"`
}

type Projection struct {
	Live            []Claim    `json:"live"`
	Conflicts       []Conflict `json:"conflicts"`
	PendingObserved []string   `json:"pendingObserved"`
}
