package sourceimpl

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"errors"

	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/gogo/protobuf/proto"
	"github.com/golang/snappy"

	"github.com/anyproto/anytype-heart/core/block/source"
	"github.com/anyproto/anytype-heart/core/domain"
	"github.com/anyproto/anytype-heart/pb"
	"github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
)

var ErrManagedTableIntentAlreadyObserved = errors.New("Heart table intent already retained; status/readback required, never replay")

// ManagedTableHistoryCompatibility has no public fields or alternate factory.
// It records a conservative compatibility read of one original source. It is
// neither full-session authority nor permission to retry an uncertain Apply.
type ManagedTableHistoryCompatibility struct {
	owner *treeSource
	tree objecttree.ObjectTree
	rootID string
	rootSHA256 string
	aclHeadID string
	heads []string
	requestSHA256 [sha256.Size]byte
}

// Call without the original tree/ACL locks; this read acquires them itself.
// Before NewState or the original row-header command, the private original
// owner must reacquire its lock and use RequireCurrent plus its writer fence.
func ReadManagedTableHistoryCompatibility(ctx context.Context, original source.Source, retainedRequest []byte) (*ManagedTableHistoryCompatibility, error) {
	owner, ok := original.(*treeSource)
	if !ok || owner == nil || owner.ObjectTree == nil { return nil, objecttree.ErrVerifiedHistoryUnavailable }
	wanted, capture, err := managedtablecontract.IntentForRetainedRequest(retainedRequest)
	if err != nil { return nil, err }
	if owner.Id() != capture.ObjectID || owner.SpaceID() != capture.SpaceID || owner.ObjectTree.Id() != capture.RootID { return nil, objecttree.ErrVerifiedHistoryUnavailable }
	history, err := objecttree.ReadVerifiedStoredHistory(ctx, owner.ObjectTree)
	if err != nil { return nil, err }
	if history.RootID != capture.RootID || !sameManagedTableParents(history.HeadIDs, capture.ExpectedHeadIDs) { return nil, objecttree.ErrVerifiedHistoryUnavailable }
	if err = objecttree.ValidateVerifiedHistoryEnvelopes(history); err != nil { return nil, err }
	decodedTotal, rootCount := 0, 0
	for _, record := range history.Records {
		if err := ctx.Err(); err != nil { return nil, err }
		if record.Raw.Id == history.RootID {
			rootCount++
			digest := sha256.Sum256(record.Raw.RawChange)
			if hex.EncodeToString(digest[:]) != capture.RootSHA256 { return nil, objecttree.ErrVerifiedHistoryUnavailable }
			root, err := objecttree.UnmarshallRoot(record.Raw)
			if err != nil { return nil, err }
			if err = managedtablecontract.ValidateOriginalRootPayload(root.ChangePayload); err != nil { return nil, err }
			continue
		}
		raw := record.Plaintext
		if record.Change.DataType == dataTypeSnappy {
			length, err := snappy.DecodedLen(raw)
			if err != nil || length > changeSizeLimit || decodedTotal > objecttree.VerifiedHistoryMaximumBytes-length { return nil, objecttree.ErrVerifiedHistoryBounds }
			raw, err = snappy.Decode(nil, raw)
			if err != nil { return nil, err }
		} else if record.Change.DataType != "" { return nil, managedtablecontract.ErrCompatibility }
		if len(raw) > changeSizeLimit || decodedTotal > objecttree.VerifiedHistoryMaximumBytes-len(raw) { return nil, objecttree.ErrVerifiedHistoryBounds }
		decodedTotal += len(raw)
		// Descriptor framing/depth/closed enum checks precede native full decode.
		if err := managedtablecontract.ValidateOriginalChangeWire(raw); err != nil { return nil, err }
		decoded, err := UnmarshalChangeStrict(record.Change, record.Plaintext)
		if err != nil { return nil, err }
		change, ok := decoded.(*pb.Change)
		if !ok || change == nil { return nil, objecttree.ErrVerifiedHistoryUnavailable }
		if err = managedtablecontract.RequireOriginalChangeCompatibility(raw, change); err != nil { return nil, err }
		if err = requireOriginalMetadataCompatibility(change); err != nil { return nil, err }
		if found := change.ManagedTableIntent; found != nil {
			if err := managedtablecontract.ValidateIntent(found); err != nil { return nil, err }
			if found.OperationId == wanted.OperationId { return nil, ErrManagedTableIntentAlreadyObserved }
		}
	}
	if rootCount != 1 || history.ACLHeadID == "" { return nil, objecttree.ErrVerifiedHistoryUnavailable }
	return &ManagedTableHistoryCompatibility{
		owner: owner, tree: owner.ObjectTree, rootID: capture.RootID,
		rootSHA256: capture.RootSHA256, aclHeadID: history.ACLHeadID,
		heads: append([]string(nil), history.HeadIDs...), requestSHA256: sha256.Sum256(retainedRequest),
	}, nil
}

// State's original details decoder is intentionally narrower than arbitrary
// google.protobuf.Value: ValueFromProto can coerce heterogeneous/bool lists.
// Compare through that same original codec while the models are detached;
// refuse loss before a new row-header State exists. Never repair history or
// replace the verified full Change with these comparison-only values.
func requireOriginalMetadataCompatibility(change *pb.Change) error {
	// ChangeType is a closed original domain enum encoded as uint32 in the
	// protobuf schema; descriptor enum checks alone cannot validate it.
	if change == nil || change.ChangeType > domain.ChangeTypeApiObjectKeyBackfill.Raw() { return managedtablecontract.ErrCompatibility }
	if snapshot := change.Snapshot; snapshot != nil && snapshot.Data != nil && snapshot.Data.Details != nil {
		original := snapshot.Data.Details
		if !proto.Equal(original, domain.NewDetailsFromProto(original).ToProto()) { return managedtablecontract.ErrCompatibility }
	}
	for _, content := range change.Content {
		if content == nil { return managedtablecontract.ErrCompatibility }
		if details := content.GetDetailsSet(); details != nil {
			if details.Value == nil || !proto.Equal(details.Value, domain.ValueFromProto(details.Value).ToProto()) { return managedtablecontract.ErrCompatibility }
		}
	}
	return nil
}

// RequireCurrent must be called under the original SmartBlock/tree lock, with
// no ACL lock already held. It never extends the observed history or changes
// request/CAS bytes. The original full session and current writer checks remain
// separate and are repeated by the private owner before its consumed Apply.
func (proof *ManagedTableHistoryCompatibility) RequireCurrent(original source.Source, retainedRequest []byte) error {
	owner, ok := original.(*treeSource)
	if proof == nil || !ok || owner == nil || owner != proof.owner || owner.ObjectTree != proof.tree || owner.Id() != proof.rootID || proof.requestSHA256 != sha256.Sum256(retainedRequest) { return objecttree.ErrVerifiedHistoryUnavailable }
	header := proof.tree.Header()
	if header == nil || header.Id != proof.rootID || !sameManagedTableParents(proof.heads, proof.tree.Heads()) { return objecttree.ErrVerifiedHistoryUnavailable }
	// Preserve the original buildChange/needSnapshot implementation. This first
	// conservative operation is eligible only where that original policy cannot
	// emit a reconstructed snapshot: non-root heads and <=100 changes. No random
	// policy probe, counter reset, forced snapshot suppression or new epoch.
	if owner.changesSinceSnapshot < 0 || owner.changesSinceSnapshot > 100 || len(proof.heads) == 0 { return managedtablecontract.ErrCompatibility }
	for _, head := range proof.heads { if head == proof.rootID { return managedtablecontract.ErrCompatibility } }
	digest := sha256.Sum256(header.RawChange)
	if !bytes.Equal([]byte(hex.EncodeToString(digest[:])), []byte(proof.rootSHA256)) { return objecttree.ErrVerifiedHistoryUnavailable }
	acl := proof.tree.AclList()
	if acl == nil { return objecttree.ErrVerifiedHistoryUnavailable }
	acl.RLock()
	defer acl.RUnlock()
	if acl.Head() == nil || acl.Head().Id != proof.aclHeadID { return objecttree.ErrVerifiedHistoryUnavailable }
	return nil
}
