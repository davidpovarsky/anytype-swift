package secureservice

import (
	"context"
	"net"
	"sync"

	"github.com/libp2p/go-libp2p/core/sec"

	"github.com/anyproto/any-sync/net/secureservice/handshake"
	"github.com/anyproto/any-sync/net/secureservice/internal/managedtransport"
)

// StreamSecureService retains the original libp2p TLS stream for payloads when
// both peers explicitly select the exact managed policy. A legacy peer selects
// the original raw payload stream and receives no managed capability. Callers
// MUST use the returned connection, not the raw input. Failure closes the input.
// The old context-only SecureService API remains encrypted-protocol compatible
// and never advertises or publishes a managed policy.
type StreamSecureService interface {
	SecureService
	SecureInboundTransport(context.Context, net.Conn) (context.Context, net.Conn, error)
	SecureOutboundTransport(context.Context, net.Conn) (context.Context, net.Conn, error)
}

func (s *secureService) SecureInboundTransport(ctx context.Context, raw net.Conn) (context.Context, net.Conn, error) {
	return s.securePayloadTransport(ctx, raw, true)
}

func (s *secureService) SecureOutboundTransport(ctx context.Context, raw net.Conn) (context.Context, net.Conn, error) {
	return s.securePayloadTransport(ctx, raw, false)
}

func (s *secureService) securePayloadTransport(ctx context.Context, raw net.Conn, inbound bool) (context.Context, net.Conn, error) {
	if ctx == nil {
		ctx = context.Background()
	}
	if raw == nil {
		return nil, nil, managedtransport.ErrBinding
	}
	var secure sec.SecureConn
	var err error
	if inbound {
		secure, err = s.p2pTr.SecureInbound(ctx, raw, "")
	} else {
		secure, err = s.p2pTr.SecureOutbound(ctx, raw, "")
	}
	if err != nil {
		_ = raw.Close()
		return nil, nil, handshake.HandshakeError{Err: err}
	}
	retained := &managedTLSConn{Conn: secure, done: make(chan struct{})}
	remotePeerID := secure.RemotePeer().String()
	bound, permit, err := managedtransport.ForConnection(ctx, retained, remotePeerID, retained.done)
	if err != nil {
		_ = retained.Close()
		return nil, nil, err
	}
	var peerContext context.Context
	if inbound {
		peerContext, err = s.HandshakeInbound(bound, retained, remotePeerID)
	} else {
		peerContext, err = s.HandshakeOutbound(bound, retained, remotePeerID)
	}
	if err != nil {
		_ = retained.Close()
		return nil, nil, err
	}
	remotePolicy, verified := managedtransport.CandidatePolicy(peerContext, permit)
	if s.advertiseManagedReadPolicy && verified && remotePolicy == ManagedReadPolicyV1 {
		peerContext, err = managedtransport.Activate(peerContext, permit)
		if err != nil {
			_ = retained.Close()
			return nil, nil, err
		}
		return peerContext, retained, nil
	}
	// Preserve the original encrypted peer's wire behavior. The discarded TLS
	// wrapper must not close the underlying raw connection, but its unused
	// private capability candidate is permanently retired.
	retained.retire()
	return peerContext, raw, nil
}

// managedTLSConn observes the payload connection's lifetime, not the account
// handshake context. It delegates all cryptography to the original TLS conn.
type managedTLSConn struct {
	net.Conn
	done chan struct{}
	once sync.Once
}

func (c *managedTLSConn) retire() { c.once.Do(func() { close(c.done) }) }

func (c *managedTLSConn) Read(p []byte) (int, error) {
	n, err := c.Conn.Read(p)
	if err != nil {
		c.retire()
	}
	return n, err
}

func (c *managedTLSConn) Write(p []byte) (int, error) {
	n, err := c.Conn.Write(p)
	if err != nil {
		c.retire()
	}
	return n, err
}

func (c *managedTLSConn) Close() error {
	c.retire()
	return c.Conn.Close()
}

var _ StreamSecureService = (*secureService)(nil)
