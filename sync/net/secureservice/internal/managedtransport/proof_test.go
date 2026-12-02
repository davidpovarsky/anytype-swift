package managedtransport

import (
	"context"
	"net"
	"testing"

	"github.com/stretchr/testify/require"

	"github.com/anyproto/any-sync/net/peer"
)

// This is a DATA-binding regression inside the private package, not an account
// or transport-authentication fixture. Actual TLS/QUIC/Iroh tests exercise the
// public adapters which alone obtain their input from concrete connections.
func TestPermitBindsSingleStreamAndConnectionLifetime(t *testing.T) {
	stream, remote := net.Pipe()
	other, otherRemote := net.Pipe()
	t.Cleanup(func() { _ = stream.Close(); _ = remote.Close(); _ = other.Close(); _ = otherRemote.Close() })
	done := make(chan struct{})
	bound, permit, err := ForConnection(context.Background(), stream, "verified-peer", done)
	require.NoError(t, err)
	_, err = Consume(bound, other, "verified-peer")
	require.ErrorIs(t, err, ErrBinding)
	_, err = Consume(bound, stream, "other-peer")
	require.ErrorIs(t, err, ErrBinding)
	consumed, err := Consume(bound, stream, "verified-peer")
	require.NoError(t, err)
	require.Same(t, permit, consumed)
	_, err = Consume(bound, stream, "verified-peer")
	require.ErrorIs(t, err, ErrBinding, "the exact stream permit can only be consumed once")
	identity := []byte("verified-account-data")
	principal := peer.CtxWithIdentity(peer.CtxWithPeerId(context.Background(), "verified-peer"), identity)
	completed, err := Complete(principal, permit, PolicyV1)
	require.NoError(t, err)
	_, hasClaim := Policy(completed)
	require.False(t, hasClaim, "negotiation alone is not retained payload encryption")
	_, err = Complete(principal, permit, PolicyV1)
	require.ErrorIs(t, err, ErrBinding)
	activated, err := Activate(completed, permit)
	require.NoError(t, err)
	_, err = Activate(completed, permit)
	require.ErrorIs(t, err, ErrBinding)
	policy, hasClaim := Policy(activated)
	require.True(t, hasClaim)
	require.Equal(t, PolicyV1, policy)
	for _, changed := range []context.Context{
		peer.CtxWithPeerId(activated, "other-peer"),
		peer.CtxWithIdentity(activated, []byte("other-account")),
		peer.CtxWithIdentity(activated, nil),
	} {
		_, ok := Policy(changed)
		require.False(t, ok)
	}
	// The connection is still live after its short-lived handshake stream is
	// closed; QUIC and Iroh use exactly this lifetime distinction.
	require.NoError(t, stream.Close())
	_, hasClaim = Policy(activated)
	require.True(t, hasClaim)
	close(done)
	_, hasClaim = Policy(activated)
	require.False(t, hasClaim)
	_, _, err = ForConnection(context.Background(), other, "verified-peer", done)
	require.ErrorIs(t, err, ErrBinding)
}

func TestPermitCannotCompleteWithoutExactPrincipal(t *testing.T) {
	for _, candidate := range []context.Context{
		context.Background(),
		peer.CtxWithPeerId(context.Background(), "verified-peer"),
		peer.CtxWithIdentity(peer.CtxWithPeerId(context.Background(), "other-peer"), []byte("account")),
	} {
		stream, remote := net.Pipe()
		t.Cleanup(func() { _ = stream.Close(); _ = remote.Close() })
		bound, permit, err := ForConnection(context.Background(), stream, "verified-peer", make(chan struct{}))
		require.NoError(t, err)
		_, err = Consume(bound, stream, "verified-peer")
		require.NoError(t, err)
		_, err = Complete(candidate, permit, PolicyV1)
		require.ErrorIs(t, err, ErrBinding)
	}
}
