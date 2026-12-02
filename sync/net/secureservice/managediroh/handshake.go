// Package managediroh is optional. The core secure service does not import Iroh
// or acquire a new platform/runtime dependency.
package managediroh

import (
	"context"
	"errors"

	goiroh "github.com/tmc/go-iroh/iroh"
	"github.com/tmc/go-iroh/key"

	"github.com/anyproto/any-sync/net/secureservice"
	"github.com/anyproto/any-sync/net/secureservice/internal/managedtransport"
	"github.com/anyproto/any-sync/util/crypto"
)

// PeerIDFromEndpointID is the original pure endpoint/device-key conversion,
// extracted from transport/iroh/ident.go. It grants no authentication authority.
func PeerIDFromEndpointID(id key.EndpointID) (string, error) {
	b := id.Bytes()
	pub, err := crypto.NewSigningEd25519PubKeyFromBytes(b[:])
	if err != nil {
		return "", err
	}
	peerID, err := crypto.IdFromSigningPubKey(pub)
	if err != nil {
		return "", err
	}
	return peerID.String(), nil
}

func HandshakeInbound(ctx context.Context, secure secureservice.SecureService, conn *goiroh.Conn) (context.Context, error) {
	return handshake(ctx, secure, conn, true)
}

func HandshakeOutbound(ctx context.Context, secure secureservice.SecureService, conn *goiroh.Conn) (context.Context, error) {
	return handshake(ctx, secure, conn, false)
}

func handshake(ctx context.Context, secure secureservice.SecureService, conn *goiroh.Conn, inbound bool) (context.Context, error) {
	if ctx == nil {
		ctx = context.Background()
	}
	if conn == nil || secure == nil {
		return nil, managedtransport.ErrBinding
	}
	// RemoteID is trustworthy only after the original RFC 7250 handshake.
	// Never send account credentials or managed content in 0-RTT early data.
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
	if conn.ALPN() != "anysync/1" {
		return nil, errors.New("managed Iroh handshake requires the original anysync ALPN")
	}
	peerID, err := PeerIDFromEndpointID(conn.RemoteID())
	if err != nil {
		return nil, err
	}
	var stream *goiroh.Stream
	if inbound {
		stream, err = conn.AcceptStream(ctx)
	} else {
		stream, err = conn.OpenStreamSync(ctx)
	}
	if err != nil {
		return nil, err
	}
	defer stream.Close()
	bound, permit, err := managedtransport.ForConnection(secureservice.CtxAllowAccountCheck(ctx), stream, peerID, conn.Context().Done())
	if err != nil {
		return nil, err
	}
	var result context.Context
	if inbound {
		result, err = secure.HandshakeInbound(bound, stream, peerID)
	} else {
		result, err = secure.HandshakeOutbound(bound, stream, peerID)
	}
	if err != nil {
		return nil, err
	}
	return managedtransport.Activate(result, permit)
}
