package claims

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"slices"

	"github.com/anyproto/any/internal/pinkha/derived"
)

const (
	SemanticStatusKey = "pinkhaSemanticStatus"
	SourcesIndexKey   = "pinkhaSources"
	TopicsIndexKey    = "pinkhaTopics"
	WordsIndexKey     = "pinkhaWords"
	RelatedIndexKey   = "pinkhaRelatedSource"
	SemanticVersion   = 1
)

func bind(c Claim) (derived.BoundClaim, error) {
	op := c.Operation
	return derived.BindClaim(derived.ClaimBinding{SpaceID: op.SpaceID, ObjectID: op.Target.ObjectID,
		BlockID: op.Target.BlockID, ProviderID: op.Source.ProviderID, CanonicalRef: op.Source.CanonicalRef}, op.Payload)
}

func SemanticIndex(c Claim) (string, derived.Projection) {
	empty := derived.Projection{Sources: []string{}, Topics: []string{}, Words: []string{}}
	if c.Operation.Kind == Remove {
		return "remove", empty
	}
	b, err := bind(c)
	if errors.Is(err, derived.ErrUnsupported) {
		return "unsupported-opaque", empty
	}
	if err != nil {
		return "invalid-semantic-payload", empty
	}
	if !b.DocumentContext {
		return "valid-non-document-context", b.Projection
	}
	return "valid-document-context", b.Projection
}

type SemanticProjection struct {
	Version             int                             `json:"version"`
	Coverage            string                          `json:"coverage"`
	InputSHA256         string                          `json:"inputSHA256"`
	Sources             []string                        `json:"sources"`
	Topics              []string                        `json:"topics"`
	Words               []string                        `json:"words"`
	Labels              map[string]derived.DisplayLabel `json:"labels"`
	Records             []json.RawMessage               `json:"records"`
	ConflictingClaimIDs []string                        `json:"conflictingClaimIds"`
	UnsupportedClaimIDs []string                        `json:"unsupportedClaimIds"`
}

// SemanticFold runs only after the native operation fold. No two distinct live
// claims are silently deduplicated by equal payload: repeated context identity
// is a conflict. The original operation-level exact retry already has one ID.
func SemanticFold(p Projection) SemanticProjection {
	out := SemanticProjection{Version: SemanticVersion, Coverage: "complete",
		Sources: []string{}, Topics: []string{}, Words: []string{},
		Labels: map[string]derived.DisplayLabel{}, Records: []json.RawMessage{},
		ConflictingClaimIDs: []string{}, UnsupportedClaimIDs: []string{}}
	bound := map[string]derived.BoundClaim{}
	semanticGroups, stableGroups := map[string][]string{}, map[string][]string{}
	ids := make([]string, 0, len(p.Live))
	for _, c := range p.Live {
		ids = append(ids, c.ID)
		b, err := bind(c)
		if err != nil {
			out.UnsupportedClaimIDs = append(out.UnsupportedClaimIDs, c.ID)
			continue
		}
		bound[c.ID] = b
		out.Records = append(out.Records, b.Record)
		semanticGroups[b.SemanticIdentity] = append(semanticGroups[b.SemanticIdentity], c.ID)
		stableGroups[b.StableID] = append(stableGroups[b.StableID], c.ID)
	}
	conflicted := map[string]bool{}
	for _, group := range semanticGroups {
		if len(group) > 1 {
			for _, id := range group {
				conflicted[id] = true
			}
		}
	}
	for _, group := range stableGroups {
		identities := map[string]bool{}
		for _, id := range group {
			identities[bound[id].SemanticIdentity] = true
		}
		if len(identities) > 1 {
			for _, id := range group {
				conflicted[id] = true
			}
		}
	}
	for id, b := range bound {
		if conflicted[id] {
			continue
		}
		out.Sources = append(out.Sources, b.Projection.Sources...)
		out.Topics = append(out.Topics, b.Projection.Topics...)
		out.Words = append(out.Words, b.Projection.Words...)
		for key, label := range b.Projection.Labels {
			out.Labels[key] = label
		}
	}
	for id := range conflicted {
		out.ConflictingClaimIDs = append(out.ConflictingClaimIDs, id)
	}
	for _, values := range [][]string{out.Sources, out.Topics, out.Words, out.ConflictingClaimIDs, out.UnsupportedClaimIDs, ids} {
		slices.Sort(values)
	}
	if len(out.UnsupportedClaimIDs) > 0 {
		out.Coverage = "incomplete-unsupported-payload"
	}
	if len(out.ConflictingClaimIDs) > 0 || len(p.Conflicts) > 0 || len(p.PendingObserved) > 0 {
		out.Coverage = "incomplete-conflict-or-pending"
	}
	// This hash is explicitly over the native live IDs + conflict/pending sets,
	// not a claim that the original old canonical document blob was rewritten.
	raw, _ := json.Marshal(struct {
		Version   int
		Live      []string
		Conflicts []Conflict
		Pending   []string
	}{SemanticVersion, ids, p.Conflicts, p.PendingObserved})
	h := sha256.Sum256(raw)
	out.InputSHA256 = hex.EncodeToString(h[:])
	return out
}
