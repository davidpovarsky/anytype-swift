// Package managedquic joins an original concrete QUIC connection to the account
// handshake. Callers cannot supply a peer ID or an unrelated handshake stream.
package managedquic

import (
	"context"
	"crypto/x509"
	"errors"

	libp2ppeer "github.com/libp2p/go-libp2p/core/peer"
	libp2ptls "github.com/libp2p/go-libp2p/p2p/security/tls"
	"github.com/quic-go/quic-go"

	"github.com/anyproto/any-sync/net/secureservice"
	"github.com/anyproto/any-sync/net/secureservice/internal/managedtransport"
)

func HandshakeInbound(ctx context.Context, secure secureservice.SecureService, conn *quic.Conn) (context.Context, error) {
	return handshake(ctx, secure, conn, true)
}

func HandshakeOutbound(ctx context.Context, secure secureservice.SecureService, conn *quic.Conn) (context.Context, error) {
	return handshake(ctx, secure, conn, false)
}

func handshake(ctx context.Context, secure secureservice.SecureService, conn *quic.Conn, inbound bool) (context.Context, error) {
	if ctx == nil {
		ctx = context.Background()
	}
	if conn == nil || secure == nil {
		return nil, managedtransport.ErrBinding
	}
	select {
	case <-conn.HandshakeComplete():
	case <-conn.Context().Done():
		return nil, context.Cause(conn.Context())
	case <-ctx.Done():
		return nil, ctx.Err()
	}
	if err := conn.Context().Err(); err != nil {
		return nil, err
	}
	state := conn.ConnectionState()
	if !state.TLS.HandshakeComplete || state.TLS.NegotiatedProtocol != "anysync" {
		return nil, errors.New("managed QUIC handshake requires the original completed anysync TLS connection")
	}
	// The original libp2p certificate proof comes from this actual connection,
	// never a caller-supplied key, peer ID, or TLS ConnectionState value.
	// PubKeyFromCertChain consumes a critical-extension marker. Parse owned
	// copies so concurrent users of the original TLS state are never mutated.
	certificates := make([]*x509.Certificate, len(state.TLS.PeerCertificates))
	for i, certificate := range state.TLS.PeerCertificates {
		if certificate == nil {
			return nil, managedtransport.ErrBinding
		}
		owned, err := x509.ParseCertificate(certificate.Raw)
		if err != nil {
			return nil, err
		}
		certificates[i] = owned
	}
	key, err := libp2ptls.PubKeyFromCertChain(certificates)
	if err != nil {
		return nil, err
	}
	peerID, err := libp2ppeer.IDFromPublicKey(key)
	if err != nil {
		return nil, err
	}
	var stream *quic.Stream
	if inbound {
		stream, err = conn.AcceptStream(ctx)
	} else {
		stream, err = conn.OpenStreamSync(ctx)
	}
	if err != nil {
		return nil, err
	}
	defer stream.Close()
	bound, permit, err := managedtransport.ForConnection(ctx, stream, peerID.String(), conn.Context().Done())
	if err != nil {
		return nil, err
	}
	var result context.Context
	if inbound {
		result, err = secure.HandshakeInbound(bound, stream, peerID.String())
	} else {
		result, err = secure.HandshakeOutbound(bound, stream, peerID.String())
	}
	if err != nil {
		return nil, err
	}
	return managedtransport.Activate(result, permit)
}
