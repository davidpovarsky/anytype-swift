package smartblock

import (
	"bytes"
	"testing"

	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
	"github.com/stretchr/testify/require"
)

// This is the exact pending-slot read used after real native owner admission.
// It tests no substitute Page/session/binding and makes no authority claim.
func TestManagedTableRecoveryLookupNeverCreatesRefreshesOrConsumes(t *testing.T) {
	input := []byte("exact original capture input")
	request := []byte("exact retained native request including original heads")
	var absent *managedTablePendingCapture
	state, raw, err := absent.recoveryForDiscard(input, "operation")
	require.NoError(t, err)
	require.Equal(t, contract.CaptureRetrievalUnavailable, state)
	require.Nil(t, raw)
	require.Nil(t, absent)
	pending := &managedTablePendingCapture{input: bytes.Clone(input), request: bytes.Clone(request),
		operationID: "operation", phase: "captured", tokenDigest: [32]byte{9, 2}}
	before := *pending
	state, raw, err = pending.recoveryForDiscard(input, "operation")
	require.NoError(t, err)
	require.Equal(t, contract.CaptureRetrievedForDiscard, state)
	require.Equal(t, request, raw)
	raw[0] ^= 1
	require.Equal(t, request, pending.request)
	_, _, err = pending.recoveryForDiscard(append([]byte(" "), input...), "operation")
	require.ErrorIs(t, err, contract.ErrWriterCollision)
	_, _, err = pending.recoveryForDiscard(input, "other-operation")
	require.ErrorIs(t, err, contract.ErrWriterCollision)
	require.Equal(t, before, *pending)
	// A lost read response has no effect: another explicit read returns the
	// same original bytes and leaves every original binding field untouched.
	_, raw, err = pending.recoveryForDiscard(input, "operation")
	require.NoError(t, err)
	require.Equal(t, request, raw)
	require.Equal(t, before, *pending)
	for phase, expected := range map[string]string{
		"attempted": contract.CaptureRetrievalPending,
		"resolved":  contract.CaptureRetrievalUnavailable,
	} {
		pending.phase = phase
		beforePhase := *pending
		state, raw, err = pending.recoveryForDiscard(input, "operation")
		require.NoError(t, err)
		require.Equal(t, expected, state)
		require.Nil(t, raw)
		require.Equal(t, beforePhase, *pending)
	}
	pending.phase = "unrecognized"
	_, raw, err = pending.recoveryForDiscard(input, "operation")
	require.ErrorIs(t, err, contract.ErrWriterBinding)
	require.Nil(t, raw)
	require.Equal(t, "unrecognized", pending.phase)
}
