package managedtablecontract

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"strings"
	"testing"

	"github.com/stretchr/testify/require"
)

func captureRecoveryInput() string {
	return `{"contract":"` + RowHeaderCaptureContract + `","operationID":"` + strings.Repeat("a", 64) + `","accountID":"account","spaceID":"space","objectID":"object","tableID":"table","rowID":"row","isHeader":true}`
}

// These are closed DATA tests only. Setting the response admission observation
// here neither fabricates a native owner nor proves any native/session/runtime.
func TestManagedTableCaptureRecoveryClosedBytesAndAuthority(t *testing.T) {
	input := captureRecoveryInput()
	call, err := DecodeCaptureRecoveryCall(input)
	require.NoError(t, err)
	require.NoError(t, call.Validate())
	require.Equal(t, []byte(input), call.Raw())
	copy := call.Raw()
	copy[0] = '['
	require.Equal(t, []byte(input), call.Raw())
	digest := sha256.Sum256([]byte(input))
	require.Equal(t, hex.EncodeToString(digest[:]), call.InputSHA256())
	_, err = DecodeWriterCall(WriterAction(CaptureRetrievalAction), input)
	require.Error(t, err, "the old R4 action family must remain closed")
	for _, bad := range []string{
		strings.Replace(input, `"rowID":"row"`, `"rowID":"row","rowID":"other"`, 1),
		strings.Replace(input, `"isHeader":true`, `"isHeader":true,"retrieveOnly":true`, 1),
		strings.Replace(input, `"isHeader":true`, `"isHeader":null`, 1),
		input + `{}`, strings.Repeat(" ", MaximumWriterCaptureBytes) + input,
	} {
		_, err = DecodeCaptureRecoveryCall(bad)
		require.Error(t, err)
	}
	retained := retainedIntentRequest()
	original := bytes.Clone(retained)
	result, err := NewCaptureRecoveryResult(call, CaptureRetrievedForDiscard, retained)
	require.NoError(t, err)
	retained[0] = '['
	require.Equal(t, original, result.RetainedRequest)
	_, err = EncodeCaptureRecoveryResult(call, result)
	require.ErrorIs(t, err, ErrWriterBinding)
	result.NativeOwnerAuthorized = true
	wire, err := EncodeCaptureRecoveryResult(call, result)
	require.NoError(t, err)
	decoded, err := DecodeCaptureRecoveryResult(call, wire)
	require.NoError(t, err)
	require.Equal(t, original, decoded.RetainedRequest)
	require.Equal(t, CaptureRetrievalAuthority, decoded.Authority)
	require.False(t, decoded.ApplyEligible)
	require.False(t, decoded.NativeMutationAttempted)
	require.False(t, decoded.ResponseEventAvailable)
	require.False(t, decoded.OtherSessionsOffered)
	require.False(t, decoded.VerifiedACK)
	require.False(t, decoded.RuntimeQualified)
	require.False(t, decoded.Activated)
	for _, bad := range []string{
		strings.Replace(wire, `"applyEligible":false`, `"applyEligible":true`, 1),
		strings.Replace(wire, `"nativeMutationAttempted":false`, `"nativeMutationAttempted":null`, 1),
		strings.Replace(wire, `"state":"`+CaptureRetrievedForDiscard+`"`, `"state":"`+CaptureRetrievedForDiscard+`","state":"capture-unavailable"`, 1),
		strings.Replace(wire, `"activated":false`, `"activated":false,"responseEvent":""`, 1),
		strings.Replace(wire, `"nativeOwnerAuthorized":true`, `"nativeOwnerAuthorized":false`, 1),
		wire + `{}`,
	} {
		_, err = DecodeCaptureRecoveryResult(call, bad)
		require.Error(t, err)
	}
	other, err := DecodeCaptureRecoveryCall(" " + input)
	require.NoError(t, err)
	_, err = DecodeCaptureRecoveryResult(other, wire)
	require.ErrorIs(t, err, ErrWriterBinding, "parsed equality cannot replace exact original input bytes")
	wrongSelection, err := DecodeCaptureRecoveryCall(strings.Replace(input, `"rowID":"row"`, `"rowID":"other"`, 1))
	require.NoError(t, err)
	_, err = NewCaptureRecoveryResult(wrongSelection, CaptureRetrievedForDiscard, original)
	require.ErrorIs(t, err, ErrWriterCollision)
}

func TestManagedTableCaptureRecoveryAbsentPendingAndFixedEnvelope(t *testing.T) {
	call, err := DecodeCaptureRecoveryCall(captureRecoveryInput())
	require.NoError(t, err)
	for _, state := range []string{CaptureRetrievalUnavailable, CaptureRetrievalPending} {
		result, err := NewCaptureRecoveryResult(call, state, nil)
		require.NoError(t, err)
		result.NativeOwnerAuthorized = true
		wire, err := EncodeCaptureRecoveryResult(call, result)
		require.NoError(t, err)
		decoded, err := DecodeCaptureRecoveryResult(call, wire)
		require.NoError(t, err)
		require.Nil(t, decoded.RetainedRequest)
		require.Empty(t, decoded.RequestSHA256)
		_, err = NewCaptureRecoveryResult(call, state, retainedIntentRequest())
		require.Error(t, err, "uncertainty/absence must not return retained capture bytes")
		_, err = DecodeCaptureRecoveryResult(call, strings.Replace(wire, `"retainedRequest":null`, `"retainedRequest":""`, 1))
		require.Error(t, err)
	}
	_, err = NewCaptureRecoveryResult(call, "captured", retainedIntentRequest())
	require.Error(t, err, "old live-capture state is not a recovery state")
	_, err = NewCaptureRecoveryResult(call, CaptureRetrievedForDiscard, make([]byte, MaximumIntentRequestBytes+1))
	require.Error(t, err)
	_, err = DecodeCaptureRecoveryResult(call, strings.Repeat(" ", MaximumCaptureRecoveryBytes+1))
	require.Error(t, err)
	retained := retainedIntentRequest()
	recovery, err := NewCaptureRecoveryResult(call, CaptureRetrievedForDiscard, retained)
	require.NoError(t, err)
	recovery.NativeOwnerAuthorized = true
	newWire, err := EncodeCaptureRecoveryResult(call, recovery)
	require.NoError(t, err)
	old, err := NewWriterResult("captured", retained)
	require.NoError(t, err)
	old.NativeOwnerAuthorized = true
	old.RetainedRequest = bytes.Clone(retained)
	oldWire, err := EncodeWriterResult(old)
	require.NoError(t, err)
	// Payload bytes and base64 expansion are identical. Only fixed ASCII
	// envelope fields differ, so this is independent of retained-request size.
	require.Equal(t, MaximumWriterResultBytes+(4<<10), MaximumCaptureRecoveryBytes)
	require.Less(t, len(newWire)-len(oldWire), 4<<10)
	var fields map[string]json.RawMessage
	require.NoError(t, json.Unmarshal([]byte(newWire), &fields))
	require.Len(t, fields, 17)
	require.NotContains(t, fields, "responseEvent")
}
