package secureservice

import (
	"bytes"
	"context"

	"github.com/anyproto/any-sync/net/peer"
)

// ManagedReadPolicyV1 identifies the managed raw-content read fences required
// by this experimental protocol. A matching claim is necessary but is never an
// ACL grant, proof of current membership, or remote code attestation.
const ManagedReadPolicyV1 = "pinkha-managed-read-acl-v1"

type managedReadPolicyContextKey struct{}

type authenticatedManagedReadPolicy struct {
	policy   string
	peerID   string
	identity []byte
}

// CtxManagedReadPolicy returns the remote peer's claim only when the secure
// handshake verified its account signature. Callers must use the actual peer
// connection context and also check current ACL or authorized node membership.
// The private binding prevents an identity/peer override from accidentally
// retaining a claim authenticated for a different principal.
func CtxManagedReadPolicy(ctx context.Context) (string, bool) {
	claim, ok := ctx.Value(managedReadPolicyContextKey{}).(authenticatedManagedReadPolicy)
	if !ok || claim.policy == "" {
		return "", false
	}
	identity, err := peer.CtxIdentity(ctx)
	if err != nil || len(identity) == 0 || !bytes.Equal(identity, claim.identity) {
		return "", false
	}
	peerID, err := peer.CtxPeerId(ctx)
	if err != nil || peerID == "" || peerID != claim.peerID {
		return "", false
	}
	return claim.policy, true
}

// The only production callers are the successful inbound/outbound secure
// handshake paths, after both TLS peer binding and account verification.
func ctxWithManagedReadPolicy(ctx context.Context, policy string) context.Context {
	if policy == "" {
		return ctx
	}
	identity, err := peer.CtxIdentity(ctx)
	if err != nil || len(identity) == 0 {
		return ctx
	}
	peerID, err := peer.CtxPeerId(ctx)
	if err != nil || peerID == "" {
		return ctx
	}
	return context.WithValue(ctx, managedReadPolicyContextKey{}, authenticatedManagedReadPolicy{
		policy: policy, peerID: peerID, identity: bytes.Clone(identity),
	})
}
