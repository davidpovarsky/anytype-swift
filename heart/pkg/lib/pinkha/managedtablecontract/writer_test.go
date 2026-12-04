package managedtablecontract

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"strings"
	"testing"

	"github.com/stretchr/testify/require"
	"github.com/anyproto/anytype-heart/core/session"
	"github.com/anyproto/anytype-heart/pb"
)

func TestManagedTableWriterClosedCaptureAndEvidenceStates(t *testing.T) {
	raw := `{"contract":"` + RowHeaderCaptureContract + `","operationID":"` + strings.Repeat("a", 64) + `","accountID":"account","spaceID":"space","objectID":"object","tableID":"table","rowID":"row","isHeader":true}`
	call, err := DecodeWriterCall(WriterCapture, raw)
	require.NoError(t, err)
	require.Equal(t, []byte(raw), call.Raw())
	copy := call.Raw(); copy[0] = '['
	require.Equal(t, byte('{'), call.Raw()[0])
	for _, bad := range []string{
		strings.Replace(raw, `"isHeader":true`, `"isHeader":null`, 1),
		strings.Replace(raw, `"rowID":"row"`, `"rowID":"row","rowID":"other"`, 1),
		strings.Replace(raw, `"isHeader":true`, `"isHeader":true,"hostDurable":true`, 1),
		strings.Replace(raw, `"isHeader":true`, `"isHeader":true,"generation":"caller"`, 1),
		raw + `{}`,
	} { _, err = DecodeWriterCall(WriterCapture, bad); require.Error(t, err) }
	retained := retainedIntentRequest()
	for _, action := range []WriterAction{WriterApply, WriterStatus, WriterDiscard} {
		decoded, decodeErr := DecodeWriterCall(action, string(retained)); require.NoError(t, decodeErr)
		require.True(t, bytes.Equal(retained, decoded.Raw()))
	}
	result, err := NewWriterResult("signed-record-observed", retained); require.NoError(t, err)
	result.NativeOwnerAuthorized, result.HistoryCompatibilityVerified = true, true
	native := []byte("detached signed-record DTO comparison data")
	digest := sha256.Sum256(native)
	result.SignedRecord = &WriterSignedRecord{NativeChangeID: "native-cid", NativeRawChange: native, NativeRawSHA256: hex.EncodeToString(digest[:]), NativeParentIDs: []string{"parent"}, ObservedHeadIDs: []string{"current"}}
	result.CurrentEffect = &WriterCurrentEffect{State: "unavailable", ObservedHeadIDs: []string{"current"}, Scope: "complete-captured-known-model-graph"}
	_, err = EncodeWriterResult(result); require.NoError(t, err)
	// A signed record alone cannot be encoded as a verified ACK or current
	// effect. This exercises DTO rejection, not native signing/authorization.
	result.VerifiedACK = true
	_, err = EncodeWriterResult(result); require.Error(t, err)
	result.VerifiedACK = false; result.CurrentEffect.State = "verified-current"
	_, err = EncodeWriterResult(result); require.Error(t, err)
	result.CurrentEffect.State = "unavailable"; result.CurrentEffect.ObservedHeadIDs = []string{"different"}
	_, err = EncodeWriterResult(result); require.Error(t, err)
	result.CurrentEffect.ObservedHeadIDs = []string{"current"}; result.RuntimeQualified = true
	_, err = EncodeWriterResult(result); require.Error(t, err)
}

// These are contract/representation tests, not original-owner, persistence or
// native ACK qualification. The real account/Page fixture remains separate.
func TestManagedTableWriterTransportKeepsOriginalEventAfterResultFailure(t *testing.T) {
	call, err := DecodeWriterCall(WriterApply, string(retainedIntentRequest()))
	require.NoError(t, err)
	nativeContext := session.NewContext(session.WithSession("unit-native-context"))
	row := &pb.EventBlockSetTableRow{Id: "row", IsHeader: &pb.EventBlockSetTableRowIsHeader{Value: true}}
	order := &pb.EventBlockSetChildrenIds{Id: "rows", ChildrenIds: []string{"row", "other"}}
	nativeContext.SetMessages("object", []*pb.EventMessage{
		{SpaceId: "space", Value: &pb.EventMessageValueOfBlockSetTableRow{BlockSetTableRow: row}},
		{SpaceId: "space", Value: &pb.EventMessageValueOfBlockSetChildrenIds{BlockSetChildrenIds: order}},
	})
	observation := &WriterNativeCallObservation{}
	require.True(t, observation.CanRecord())
	observation.RecordApply(true, nil, nativeContext)
	require.False(t, observation.CanRecord())
	require.True(t, observation.CommandSucceeded())
	// Mutating the original producer-owned values after capture cannot change
	// either the origin bytes or the detached native other-session event.
	row.IsHeader.Value = false
	order.ChildrenIds[0] = "changed-after-capture"
	observation.RecordApply(true, errors.New("must not replace the first observation"), nativeContext)
	require.True(t, observation.CommandSucceeded())
	outcome := NewWriterTransportOutcome(call, observation)
	outcome.AddOperationError(ErrCompatibility)
	outcome.AddError("owner", "native-owner-refused")
	invalidResult, err := NewWriterResult("outcome-pending", call.Raw())
	require.NoError(t, err)
	// Unchanged EncodeWriterResult refuses missing NativeOwnerAuthorized. That
	// later refusal must not erase the successful command's original events.
	outcome.Result = invalidResult
	encoded := EncodeWriterTransportOutcome(call, outcome)
	var wire WriterTransportOutcome
	require.NoError(t, json.Unmarshal([]byte(encoded), &wire))
	require.Equal(t, "attempted-succeeded", wire.AttemptState)
	require.Equal(t, "included", wire.ResponseEventState)
	require.Equal(t, "not-attempted", wire.OtherSessionsState)
	require.Nil(t, wire.Result)
	require.Contains(t, wire.Errors, WriterTransportError{Stage: "operation", Code: "compatibility-refused"})
	require.Contains(t, wire.Errors, WriterTransportError{Stage: "owner", Code: "native-owner-refused"})
	require.Contains(t, wire.Errors, WriterTransportError{Stage: "result-encoding", Code: "native-result-refused"})
	var actual pb.ResponseEvent
	require.NoError(t, actual.Unmarshal(wire.ResponseEvent))
	require.Len(t, actual.Messages, 2)
	require.True(t, actual.Messages[0].GetBlockSetTableRow().IsHeader.Value)
	require.Equal(t, []string{"row", "other"}, actual.Messages[1].GetBlockSetChildrenIds().ChildrenIds)
	require.True(t, observation.OriginalResponseEvent().Messages[0].GetBlockSetTableRow().IsHeader.Value)
	require.Equal(t, []string{"row", "other"}, observation.OriginalResponseEvent().Messages[1].GetBlockSetChildrenIds().ChildrenIds)
	// A failed original Apply can have populated context after a live merge.
	// It must not gain event eligibility from that context or a later result.
	failed := &WriterNativeCallObservation{}
	failed.RecordApply(true, errors.New("original push failure"), nativeContext)
	failedOutcome := NewWriterTransportOutcome(call, failed)
	require.False(t, failed.CommandSucceeded())
	require.Nil(t, failed.OriginalResponseEvent())
	require.Equal(t, "attempted-failed", failedOutcome.AttemptState)
	require.Nil(t, failedOutcome.ResponseEvent)
	require.Equal(t, "none", failedOutcome.ResponseEventState)
	require.Equal(t, "not-attempted", failedOutcome.OtherSessionsState)
	require.Contains(t, failedOutcome.Errors, WriterTransportError{Stage: "command", Code: "original-apply-failed"})
}

func TestManagedTableWriterTransportBoundsRetainAttemptAndNativeOfferData(t *testing.T) {
	call, err := DecodeWriterCall(WriterApply, string(retainedIntentRequest()))
	require.NoError(t, err)
	tooLarge := session.NewContext(session.WithSession("unit-native-context"), session.WithTraceId(strings.Repeat("x", MaximumWriterEventBytes+1)))
	tooLarge.SetMessages("object", nil)
	observation := &WriterNativeCallObservation{}
	observation.RecordApply(true, nil, tooLarge)
	require.True(t, observation.CommandSucceeded())
	require.NotNil(t, observation.OriginalResponseEvent()) // still eligible for the separate native sender fence
	outcome := NewWriterTransportOutcome(call, observation)
	require.Equal(t, "unavailable", outcome.ResponseEventState)
	require.Nil(t, outcome.ResponseEvent)
	require.Contains(t, outcome.Errors, WriterTransportError{Stage: "event-encoding", Code: "native-event-bounds"})
	var encodedFailure WriterTransportOutcome
	require.NoError(t, json.Unmarshal([]byte(EncodeWriterTransportOutcome(call, outcome)), &encodedFailure))
	require.Equal(t, "attempted-succeeded", encodedFailure.AttemptState)
	require.Equal(t, "unavailable", encodedFailure.ResponseEventState)
	// Exercise a large, valid original event beside a result which independently
	// exceeds the unchanged result cap. Its event survives intact in the carrier.
	bounded := session.NewContext(session.WithSession("unit-native-context"), session.WithTraceId(strings.Repeat("z", MaximumWriterEventBytes-1024)))
	bounded.SetMessages("object", nil)
	good := &WriterNativeCallObservation{}
	good.RecordApply(true, nil, bounded)
	largeOutcome := NewWriterTransportOutcome(call, good)
	result, err := NewWriterResult("signed-record-observed", call.Raw())
	require.NoError(t, err)
	result.NativeOwnerAuthorized, result.HistoryCompatibilityVerified = true, true
	comparisonOnly := bytes.Repeat([]byte("r"), 7<<20)
	digest := sha256.Sum256(comparisonOnly)
	result.SignedRecord = &WriterSignedRecord{NativeChangeID: "cid", NativeRawChange: comparisonOnly, NativeRawSHA256: hex.EncodeToString(digest[:]), NativeParentIDs: []string{"parent"}, ObservedHeadIDs: []string{"head"}}
	result.CurrentEffect = &WriterCurrentEffect{State: "unavailable", ObservedHeadIDs: []string{"head"}, Scope: "complete-captured-known-model-graph"}
	_, err = EncodeWriterResult(result)
	require.Error(t, err)
	largeOutcome.Result = result
	raw := EncodeWriterTransportOutcome(call, largeOutcome)
	require.True(t, len(raw) <= MaximumWriterTransportBytes)
	var actual WriterTransportOutcome
	require.NoError(t, json.Unmarshal([]byte(raw), &actual))
	require.Nil(t, actual.Result)
	require.Equal(t, "included", actual.ResponseEventState)
	require.Equal(t, largeOutcome.ResponseEvent, actual.ResponseEvent)
	require.Contains(t, actual.Errors, WriterTransportError{Stage: "result-encoding", Code: "native-result-refused"})
	require.False(t, actual.RuntimeQualified)
	require.False(t, actual.Activated)
	result.SignedRecord.NativeRawChange = bytes.Clone(comparisonOnly[:3<<20])
	digest = sha256.Sum256(result.SignedRecord.NativeRawChange)
	result.SignedRecord.NativeRawSHA256 = hex.EncodeToString(digest[:])
	_, err = EncodeWriterResult(result)
	require.NoError(t, err)
	combined := EncodeWriterTransportOutcome(call, largeOutcome)
	require.True(t, len(combined) <= MaximumWriterTransportBytes)
	var both WriterTransportOutcome
	require.NoError(t, json.Unmarshal([]byte(combined), &both))
	require.NotNil(t, both.Result)
	require.Equal(t, result.SignedRecord.NativeRawChange, both.Result.SignedRecord.NativeRawChange)
	require.Equal(t, largeOutcome.ResponseEvent, both.ResponseEvent)
	require.Empty(t, both.Errors)
}
