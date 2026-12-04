package objecttree

import (
	"bytes"
	"fmt"

	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"google.golang.org/protobuf/proto"
)

// ValidateVerifiedHistoryEnvelopes is a compatibility veto, not a verifier or
// writer admission. Its private Heart caller first obtains the original full
// signature/CID/ACL/decryption-verified history. No reduced or NoData model may
// replace these full original envelope types.
func ValidateVerifiedHistoryEnvelopes(history *VerifiedRawHistory) error {
	if history == nil || len(history.Records) == 0 || len(history.Records) > VerifiedHistoryMaximumChanges {
		return ErrVerifiedHistoryUnavailable
	}
	rootCount := 0
	for _, record := range history.Records {
		if record.Raw == nil || record.Change == nil || record.Raw.Id != record.Change.Id ||
			len(record.Raw.ProtoReflect().GetUnknown()) != 0 || len(record.Raw.RawChange) == 0 ||
			len(record.Raw.RawChange) > VerifiedHistoryMaximumRawChangeBytes {
			return ErrVerifiedHistoryUnavailable
		}
		envelope := &treechangeproto.RawTreeChange{}
		if err := exactKnownHistoryEnvelope(record.Raw.RawChange, envelope); err != nil { return err }
		if record.Raw.Id == history.RootID {
			rootCount++
			root := &treechangeproto.RootChange{}
			if err := exactKnownHistoryEnvelope(envelope.Payload, root); err != nil { return err }
		} else {
			change := &treechangeproto.TreeChange{}
			if err := exactKnownHistoryEnvelope(envelope.Payload, change); err != nil { return err }
		}
	}
	if rootCount != 1 { return ErrVerifiedHistoryUnavailable }
	return nil
}

// These exact original three types have only scalar/string/bytes fields, so an
// empty top-level original unknown buffer is also the complete message unknown
// check. Payload bytes are separately checked by the next envelope/application
// decoder. Exact roundtrip rejects duplicate singular fields and alternate
// encodings that a successful decode alone would silently collapse.
func exactKnownHistoryEnvelope(raw []byte, message interface {
	proto.Message
	MarshalVT() ([]byte, error)
}) error {
	if len(raw) == 0 || len(raw) > VerifiedHistoryMaximumRawChangeBytes { return ErrVerifiedHistoryBounds }
	if err := (proto.UnmarshalOptions{RecursionLimit: 64}).Unmarshal(raw, message); err != nil { return err }
	if len(message.ProtoReflect().GetUnknown()) != 0 {
		return fmt.Errorf("%w: unsupported original signed envelope fields", ErrVerifiedHistoryUnavailable)
	}
	encoded, err := message.MarshalVT()
	if err != nil { return err }
	if !bytes.Equal(raw, encoded) {
		return fmt.Errorf("%w: original signed envelope differs from retained wire", ErrVerifiedHistoryUnavailable)
	}
	return nil
}
