package derived

import (
	"encoding/json"
	"strings"
	"unicode/utf8"

	"golang.org/x/text/unicode/norm"
)

// ClaimBinding is the already hash-validated native operation's scope. Persisted
// identifiers are compared exactly here; NFC belongs only to collection identity.
type ClaimBinding struct {
	SpaceID, ObjectID, BlockID, ProviderID, CanonicalRef string
}

type BoundClaim struct {
	Projection       Projection
	StableID         string
	SemanticIdentity string
	Record           json.RawMessage
	DocumentContext  bool
	ItemID           string
	Kind             Kind
	Role             string
	RelatedIdentity  string
}

// BindClaim accepts the bridge's one-record v2 envelope. Unknown fields remain
// in Record and the original operation bytes; they are never rewritten. Opaque
// old T2 payloads remain valid operations but have no semantic projection.
func BindClaim(b ClaimBinding, raw []byte) (BoundClaim, error) {
	if len(raw) == 0 || !utf8.Valid(raw) {
		return BoundClaim{}, ErrUnsupported
	}
	envelope, err := object(raw)
	if err != nil {
		return BoundClaim{}, ErrUnsupported
	}
	var version int
	if err := required(envelope, "version", &version); err != nil || version != 2 {
		return BoundClaim{}, ErrUnsupported
	}
	var records []json.RawMessage
	if err := required(envelope, "records", &records); err != nil || len(records) != 1 {
		return BoundClaim{}, ErrMalformed
	}
	record, err := object(records[0])
	if err != nil {
		return BoundClaim{}, err
	}
	var spaceID, objectID, blockID string
	if err := required(record, "spaceId", &spaceID); err != nil {
		return BoundClaim{}, err
	}
	if err := required(record, "objectId", &objectID); err != nil {
		return BoundClaim{}, err
	}
	if r := record["blockId"]; r != nil && string(r) != "null" {
		if json.Unmarshal(r, &blockID) != nil || blockID == "" {
			return BoundClaim{}, ErrMalformed
		}
	}
	if spaceID != b.SpaceID || objectID != b.ObjectID || blockID != b.BlockID {
		return BoundClaim{}, ErrBinding
	}
	it, err := decodeItem(record["item"])
	if err != nil {
		return BoundClaim{}, err
	}
	ref := it.CanonicalKey
	if ref == "" {
		ref = it.ExternalID
	}
	if it.ProviderID != b.ProviderID || ref != b.CanonicalRef {
		return BoundClaim{}, ErrBinding
	}
	p, err := Project(Binding{SpaceID: b.SpaceID, CanonicalKey: "native.claimPayload", Generation: "1"},
		Input{SpaceID: b.SpaceID, ObjectID: b.ObjectID, TypeID: "page", IsDocument: true, Raw: raw})
	if err != nil {
		return BoundClaim{}, err
	}
	semantic := it.Role + "|" + Identity(it.Kind, it.ProviderID, it.CanonicalKey, it.ExternalID)
	if it.Role == "sourceQuote" {
		semantic += "|quote:" + norm.NFC.String(it.ID)
	}
	related := ""
	if it.Kind == Ref && !strings.HasPrefix(ref, "anytype-note:") {
		related = Identity(it.Kind, it.ProviderID, it.CanonicalKey, it.ExternalID)
	}
	documentContext := blockID == "" && it.Role == "context" && !strings.HasPrefix(ref, "anytype-note:")
	if !documentContext {
		p.Sources = []string{}
		p.Topics = []string{}
		p.Words = []string{}
		p.Labels = map[string]DisplayLabel{}
	}
	return BoundClaim{Projection: p, StableID: norm.NFC.String(it.ID), SemanticIdentity: semantic,
		Record: append(json.RawMessage(nil), records[0]...),
		ItemID: it.ID, Kind: it.Kind, Role: it.Role, RelatedIdentity: related,
		DocumentContext: documentContext}, nil
}
