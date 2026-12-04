package smartblock

import (
	"bytes"
	"testing"

	"github.com/stretchr/testify/require"

	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
)

// These are the actual pending-slot transitions called AFTER native admission;
// this component test grants no fake application/session/ACL or signed receipt.
func TestManagedTableCaptureCannotReviveAttemptOrDiscardUncertainty(t *testing.T) {
	raw := []byte("exact retained native capture bytes for transition comparison")
	pending := &managedTablePendingCapture{request: bytes.Clone(raw), phase: "captured"}
	require.ErrorIs(t, pending.consumeOnce(append([]byte(" "), raw...)), contract.ErrWriterCollision)
	require.Equal(t, "captured", pending.phase)
	require.NoError(t, pending.discardable(raw))
	require.NoError(t, pending.consumeOnce(raw))
	require.Equal(t, "attempted", pending.phase)
	// Any later native command/append failure leaves this same attempted slot;
	// neither an identical request nor a discard can turn it into another Apply.
	require.ErrorIs(t, pending.consumeOnce(raw), contract.ErrWriterCaptureUnavailable)
	require.ErrorIs(t, pending.discardable(raw), contract.ErrWriterPending)
	require.Equal(t, raw, pending.request)
	require.Equal(t, "attempted", pending.phase)
	var cold *managedTablePendingCapture
	require.ErrorIs(t, cold.consumeOnce(raw), contract.ErrWriterCaptureUnavailable)
	require.ErrorIs(t, cold.discardable(raw), contract.ErrWriterCaptureUnavailable)
}

func TestManagedTableCaptureRetrievalPreservesOriginalBindingAndBytes(t *testing.T) {
	input, retained := []byte("exact original capture input"), []byte("exact original retained request and CAS")
	pending := &managedTablePendingCapture{input: bytes.Clone(input), request: bytes.Clone(retained), phase: "captured", tokenDigest: [32]byte{7, 3}}
	before := *pending
	got, err := pending.retainedCapture(input)
	require.NoError(t, err)
	require.Equal(t, retained, got)
	got[0] ^= 1
	require.Equal(t, retained, pending.request)
	require.Equal(t, before.tokenDigest, pending.tokenDigest)
	require.Equal(t, before.application, pending.application)
	require.Equal(t, before.sessions, pending.sessions)
	require.Equal(t, before.page, pending.page)
	require.Equal(t, before.source, pending.source)
	require.Equal(t, before.tree, pending.tree)
	require.Equal(t, "captured", pending.phase)
	_, err = pending.retainedCapture(append([]byte(" "), input...))
	require.ErrorIs(t, err, contract.ErrWriterCollision)
	require.NoError(t, pending.consumeOnce(retained))
	_, err = pending.retainedCapture(input)
	require.ErrorIs(t, err, contract.ErrWriterCaptureUnavailable)
	require.Equal(t, before.tokenDigest, pending.tokenDigest)
	require.Equal(t, retained, pending.request)
}
