package object

import (
	"encoding/json"
	"errors"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
)

var ErrManagedStructuralPayload = errors.New("object: invalid managed structural payload")

type ManagedStructuralPayloadKind string

const (
	ManagedStructuralSeed  ManagedStructuralPayloadKind = "seed"
	ManagedStructuralEpoch ManagedStructuralPayloadKind = "epoch"
	ManagedStructuralGroup ManagedStructuralPayloadKind = "group"
	ManagedStructuralTorahQuote ManagedStructuralPayloadKind = "torah-quote"
)

// ManagedStructuralPayloadProof contains owned comparison DATA from the
// original closed parsers. It is not a signature, ACL, bootstrap, ancestry,
// accepted projection, source-operation ACK, or current-reference witness.
// The caller must separately verify the enclosing native signed envelope and
// historical ACL, every parent, and complete cross-node linkage. A group may
// be valid DATA yet lose the original whole-state conflict fold.
type ManagedStructuralPayloadProof struct {
	Kind                             ManagedStructuralPayloadKind
	AccountID, SpaceID, ObjectID     string
	OperationID                      string // Original control intent only; empty for a group.
	SeedActivationCID, EpochCID      string
	SeedSHA256, SeedCheckpointSHA256 string
	NativeParents, CoveredInputIDs   []string
	Group                            *structural.Group
}

// InspectManagedStructuralPayload is a DATA-only bridge for the existing
// managed-source full and streaming verifiers. It never opens storage, creates
// a journal, changes a capability, or calls a recursive structural history
// capture. Envelope authentication belongs to the caller's original verifier.
// Only exact original seed/epoch/group payloads are recognized; their canonical
// parsers are reused rather than treating a new DataType as generic CRDT data.
func InspectManagedStructuralPayload(spaceID, objectID string,
	change *objecttree.Change) (ManagedStructuralPayloadProof, error) {
	var empty ManagedStructuralPayloadProof
	if !structuralHistoryID(spaceID) || !structuralHistoryID(objectID) ||
		change == nil || change.Identity == nil || len(change.Signature) == 0 ||
		!structuralHistoryID(change.Id) || change.Id == objectID ||
		!structuralHistoryID(change.Identity.Account()) ||
		!structuralHistoryID(change.AclHeadId) || change.Timestamp <= 0 ||
		change.IsDerived || change.IsSnapshot || change.ReadKeyId != "" ||
		change.SnapshotId != objectID || len(change.PreviousIds) == 0 ||
		len(change.PreviousIds) > DefaultStructuralHistoryLimits().Parents ||
		!structuralHistoryUnique(change.PreviousIds) {
		return empty, ErrManagedStructuralPayload
	}
	for _, parent := range change.PreviousIds {
		if !structuralHistoryID(parent) || parent == change.Id {
			return empty, ErrManagedStructuralPayload
		}
	}
	proof := ManagedStructuralPayloadProof{
		AccountID: change.Identity.Account(), SpaceID: spaceID, ObjectID: objectID,
		NativeParents: append([]string(nil), change.PreviousIds...),
	}
	scope := structural.Scope{SpaceID: spaceID, ObjectID: objectID, Dataset: "editor_blocks"}
	switch change.DataType {
	case migrationintent.StructuralActivationDataset:
		manifest, err := structuralActivationParsePayload(change.Data)
		if err != nil {
			return empty, errors.Join(ErrManagedStructuralPayload, err)
		}
		if manifest.AccountID != proof.AccountID || manifest.Scope != scope ||
			!structuralHistorySameSet(manifest.NativeParents, change.PreviousIds) {
			return empty, ErrManagedStructuralPayload
		}
		for _, id := range manifest.CoveredInputIDs {
			if id == change.Id {
				return empty, ErrManagedStructuralPayload
			}
		}
		proof.Kind = ManagedStructuralSeed
		proof.OperationID = manifest.OperationID
		proof.SeedSHA256 = manifest.SeedSHA256
		proof.CoveredInputIDs = append([]string(nil), manifest.CoveredInputIDs...)
	case structural.EditorEpochNativeDataType:
		manifest, err := structuralEditorEpochParse(change.Data)
		if err != nil {
			return empty, errors.Join(ErrManagedStructuralPayload, err)
		}
		if manifest.AccountID != proof.AccountID || manifest.Scope != scope ||
			manifest.SeedActivationCID == objectID || manifest.SeedActivationCID == change.Id ||
			!structuralHistorySameSet(manifest.NativeParents, change.PreviousIds) {
			return empty, ErrManagedStructuralPayload
		}
		proof.Kind = ManagedStructuralEpoch
		proof.OperationID = manifest.OperationID
		proof.EpochCID = change.Id
		proof.SeedActivationCID = manifest.SeedActivationCID
		proof.SeedSHA256 = manifest.SeedSHA256
		proof.SeedCheckpointSHA256 = manifest.SeedCheckpointSHA256
	case structural.TorahQuoteNativeDataType:
		return inspectManagedTorahQuotePayload(proof,scope,change)
	case structural.EditorLifecycleNativeDataType:
		if len(change.Data) == 0 || len(change.Data) > migrationintent.StructuralEditorGroupPayloadBytes {
			return empty, ErrManagedStructuralPayload
		}
		if _, err := structuralHistoryPayloadCharge(change.Data, DefaultStructuralHistoryLimits().RawChangeBytes); err != nil {
			return empty, errors.Join(ErrManagedStructuralPayload, err)
		}
		decoded, err := NewCodec().Decode(change.Data)
		if err != nil || decoded.Dataset != scope.Dataset ||
			decoded.DataVersion != structural.EditorLifecycleDataVersion ||
			len(decoded.Records) == 0 || len(decoded.Records[0].Ops) != 1 ||
			decoded.Records[0].Ops[0].Payload == nil ||
			decoded.Records[0].Ops[0].Payload.Type() != anyenc.TypeString {
			return empty, errors.Join(ErrManagedStructuralPayload, err)
		}
		// Extract only the epoch needed by the ORIGINAL complete group parser.
		// This preliminary decode grants nothing: that parser subsequently checks
		// exact record/field grammar, canonical JSON, births and every group bound.
		body := decoded.Records[0].Ops[0].Payload.GetStringBytes()
		if len(body) == 0 || len(body) > structural.DefaultLimits().GroupBytes {
			return empty, ErrManagedStructuralPayload
		}
		var input structural.Group
		if json.Unmarshal(body, &input) != nil || input.Epoch == objectID || input.Epoch == change.Id {
			return empty, ErrManagedStructuralPayload
		}
		decoded.SpaceId, decoded.ObjectId, decoded.ChangeId = spaceID, objectID, change.Id
		decoded.Creator, decoded.ACLHeadId = proof.AccountID, change.AclHeadId
		decoded.PrevIds = append([]string(nil), change.PreviousIds...)
		// The parser for an unpositioned authenticated envelope uses no local
		// storage sequence. Never invent an OrderId/AddSeq to validate DATA.
		decoded.VersionId, decoded.AddSeq = crdt.VersionId(""), 0
		group, err := structural.ValidatePreparedEditorLifecycleNativeChange(
			scope, input.Epoch, change.DataType, decoded, structural.DefaultLimits())
		if err != nil {
			return empty, errors.Join(ErrManagedStructuralPayload, err)
		}
		proof.Kind, proof.EpochCID, proof.Group = ManagedStructuralGroup, group.Epoch, &group
	default:
		return empty, ErrManagedStructuralPayload
	}
	return proof, nil
}
