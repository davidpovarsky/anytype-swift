package managedsource

import (
	"bytes"
	"slices"

	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
)

// BootstrapEvidence is authenticated immutable pair DATA. It grants no ACL,
// native Store binding, attachment/current frontier, editor validity, source
// operation acknowledgement, remote replication claim or write lease. A caller
// must independently match the actual native storage, scope and historical/
// current ACL. The original derived root alone is never sufficient.
type BootstrapEvidence struct {
	Identity                                         Identity
	ObjectID, BootstrapCID, ProjectionCID            string
	OperationDigest, Fingerprint, ContentFingerprint string
	SourceHash, PayloadHash, Title, Paragraph        string
}

// VerifyBootstrapPair reuses the ORIGINAL native signature parser, bounded wire
// codec and source record/trace grammar. Both signed entries must form the
// original root -> bootstrap -> projection pair with the exact content hash.
// The input values are DATA; the guard re-reads actual storage and scope and
// never treats this result as a transferable authority token.
func VerifyBootstrapPair(header, bootstrap, projection *treechangeproto.RawTreeChangeWithId) (BootstrapEvidence, error) {
	var empty BootstrapEvidence
	if header == nil || bootstrap == nil || projection == nil ||
		len(header.RawChange) == 0 || len(header.RawChange) > MaxRootBytes+4096 ||
		len(bootstrap.RawChange) == 0 || len(bootstrap.RawChange) > MaxEntryBytes ||
		len(projection.RawChange) == 0 || len(projection.RawChange) > MaxEntryBytes ||
		bootstrap.Id == projection.Id || bootstrap.Id == header.Id || projection.Id == header.Id {
		return empty, ErrCorrupt
	}
	// Own the candidate bytes across all parser comparisons. No caller may
	// mutate the backing slices after one check and before the next decoder.
	header = &treechangeproto.RawTreeChangeWithId{Id: header.Id, RawChange: bytes.Clone(header.RawChange)}
	bootstrap = &treechangeproto.RawTreeChangeWithId{Id: bootstrap.Id, RawChange: bytes.Clone(bootstrap.RawChange)}
	projection = &treechangeproto.RawTreeChangeWithId{Id: projection.Id, RawChange: bytes.Clone(projection.RawChange)}
	identity, first, err := VerifyEnvelope(header, bootstrap)
	if err != nil {
		return empty, err
	}
	other, second, err := VerifyEnvelope(header, projection)
	if err != nil {
		return empty, err
	}
	if other != identity || first.DataType != "objects" || second.DataType != "editor_blocks" ||
		!slices.Equal(first.PreviousIds, []string{header.Id}) ||
		!slices.Equal(second.PreviousIds, []string{bootstrap.Id}) {
		return empty, ErrCorrupt
	}
	firstChange, _, err := DecodePayload(bytes.Clone(first.Data), first.DataType)
	if err != nil {
		return empty, err
	}
	secondChange, _, err := DecodePayload(bytes.Clone(second.Data), second.DataType)
	if err != nil {
		return empty, err
	}
	firstTrace, err := TraceFields(firstChange.TraceIds)
	if err != nil {
		return empty, err
	}
	secondTrace, err := TraceFields(secondChange.TraceIds)
	if err != nil {
		return empty, err
	}
	if firstTrace["stage"] != "bootstrap" || secondTrace["stage"] != "projection" ||
		firstTrace["scope"] != identity.Digest || firstTrace["previous"] != "none" {
		return empty, ErrCorrupt
	}
	for _, key := range []string{"scope", "operation", "input", "content", "source", "payload", "previous"} {
		if firstTrace[key] != secondTrace[key] {
			return empty, ErrCorrupt
		}
	}
	title, err := EntryValue(firstChange, "bootstrap", header.Id, identity.ProjectionID)
	if err != nil {
		return empty, err
	}
	paragraph, err := EntryValue(secondChange, "projection", header.Id, identity.ProjectionID)
	if err != nil {
		return empty, err
	}
	content := Hash(Contract+"/content", identity.Digest, firstTrace["source"], title, paragraph)
	if content != firstTrace["content"] {
		return empty, ErrCorrupt
	}
	return BootstrapEvidence{Identity: identity, ObjectID: header.Id,
		BootstrapCID: bootstrap.Id, ProjectionCID: projection.Id,
		OperationDigest: firstTrace["operation"], Fingerprint: firstTrace["input"],
		ContentFingerprint: content, SourceHash: firstTrace["source"], PayloadHash: firstTrace["payload"],
		Title: title, Paragraph: paragraph}, nil
}
