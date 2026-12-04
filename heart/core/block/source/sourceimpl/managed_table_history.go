package sourceimpl

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"slices"

	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/gogo/protobuf/proto"
	"github.com/golang/snappy"

	"github.com/anyproto/anytype-heart/core/block/source"
	"github.com/anyproto/anytype-heart/pb"
	"github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
)

var (
	// This error is NOT an unreserved/fresh-write result. In particular, an
	// uncertain previous Apply must never be retried on the strength of it.
	ErrManagedTableIntentNotObserved = errors.New("Heart table intent not observed in the verified retained local history; no retry authority")
	ErrManagedTableIntentCollision   = errors.New("Heart table intent: operation identity collides in retained history")
)

// ManagedTableIntentEvidence is a detached signed-record candidate, not a public
// commit ACK. Current-effect readback, original owner publication fences, and
// unknown-field preservation remain required before any future writer receipt.
type ManagedTableIntentEvidence struct {
	Intent          *pb.ManagedTableIntent
	NativeChangeID  string
	NativeRawChange []byte
	NativeRawSHA256 string
	NativeParentIDs []string
	ObservedHeadIDs []string
}

// ReadManagedTableIntentEvidence accepts only the original treeSource. It reads
// complete retained raw history before considering a match; it never reconstructs
// a mutation from current State, regenerates CAS, or calls Apply/AddContent.
// Call without a SmartBlock/tree/ACL lock already held, after original session
// and loaded-owner admission, and repeat that owner fence before publication.
func ReadManagedTableIntentEvidence(ctx context.Context, original source.Source, retainedRequest []byte) (*ManagedTableIntentEvidence, error) {
	owner, ok := original.(*treeSource)
	if !ok || owner == nil || owner.ObjectTree == nil {
		return nil, objecttree.ErrVerifiedHistoryUnavailable
	}
	intent, capture, err := managedtablecontract.IntentForRetainedRequest(retainedRequest)
	if err != nil {
		return nil, err
	}
	if owner.Id() != capture.ObjectID || owner.SpaceID() != capture.SpaceID || owner.ObjectTree.Id() != capture.RootID {
		return nil, objecttree.ErrVerifiedHistoryUnavailable
	}
	history, err := objecttree.ReadVerifiedStoredHistory(ctx, owner.ObjectTree)
	if err != nil {
		return nil, err
	}
	return findManagedTableIntentEvidence(history, intent, capture.RootSHA256)
}

func findManagedTableIntentEvidence(history *objecttree.VerifiedRawHistory, wanted *pb.ManagedTableIntent, rootSHA256 string) (*ManagedTableIntentEvidence, error) {
	if history == nil || wanted == nil || history.RootID != wanted.RootId || len(history.Records) == 0 {
		return nil, objecttree.ErrVerifiedHistoryUnavailable
	}
	if err := managedtablecontract.ValidateIntent(wanted); err != nil {
		return nil, err
	}
	var result *ManagedTableIntentEvidence
	rootFound := false
	decodedTotal := 0
	for _, record := range history.Records {
		if record.Raw == nil || record.Change == nil || record.Raw.Id != record.Change.Id {
			return nil, objecttree.ErrVerifiedHistoryUnavailable
		}
		if record.Raw.Id == history.RootID {
			digest := sha256.Sum256(record.Raw.RawChange)
			if rootFound || hex.EncodeToString(digest[:]) != rootSHA256 {
				return nil, objecttree.ErrVerifiedHistoryUnavailable
			}
			rootFound = true
			continue
		}
		// Bound original Snappy decode before the original decoder allocates its
		// output. The existing general writer limit is not changed by this read.
		length := len(record.Plaintext)
		if record.Change.DataType == dataTypeSnappy {
			var err error
			length, err = snappy.DecodedLen(record.Plaintext)
			if err != nil {
				return nil, err
			}
		}
		if length > changeSizeLimit || decodedTotal > objecttree.VerifiedHistoryMaximumBytes-length {
			return nil, objecttree.ErrVerifiedHistoryBounds
		}
		decodedTotal += length
		decoded, err := UnmarshalChangeStrict(record.Change, record.Plaintext)
		if err != nil {
			return nil, err
		}
		change, ok := decoded.(*pb.Change)
		if !ok || change == nil {
			return nil, objecttree.ErrVerifiedHistoryUnavailable
		}
		found := change.ManagedTableIntent
		if found == nil {
			continue
		}
		if err := managedtablecontract.ValidateIntent(found); err != nil {
			return nil, err
		}
		if found.OperationId != wanted.OperationId {
			continue
		}
		if result != nil || !proto.Equal(found, wanted) || record.Change.Identity == nil ||
			record.Change.Identity.Account() != found.AccountId || found.ObjectId != history.RootID ||
			!sameManagedTableParents(found.ExpectedHeadIds, record.Change.PreviousIds) {
			return nil, ErrManagedTableIntentCollision
		}
		digest := sha256.Sum256(record.Raw.RawChange)
		result = &ManagedTableIntentEvidence{
			Intent: managedtablecontract.CloneIntent(found), NativeChangeID: record.Raw.Id,
			NativeRawChange: bytes.Clone(record.Raw.RawChange), NativeRawSHA256: hex.EncodeToString(digest[:]),
			NativeParentIDs: append([]string(nil), record.Change.PreviousIds...), ObservedHeadIDs: append([]string(nil), history.HeadIDs...),
		}
	}
	if !rootFound {
		return nil, objecttree.ErrVerifiedHistoryUnavailable
	}
	if result == nil {
		return nil, ErrManagedTableIntentNotObserved
	}
	return result, nil
}

func sameManagedTableParents(a, b []string) bool {
	if len(a) == 0 || len(a) != len(b) {
		return false
	}
	a, b = append([]string(nil), a...), append([]string(nil), b...)
	slices.Sort(a)
	slices.Sort(b)
	return slices.Equal(a, b)
}
