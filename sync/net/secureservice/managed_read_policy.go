package secureservice

import (
	"context"

	"github.com/anyproto/any-sync/net/secureservice/internal/managedtransport"
)

// ManagedReadPolicyV1 identifies a peer's claim to implement the managed raw
// read fences. It is never an ACL grant or remote code attestation.
const ManagedReadPolicyV1 = managedtransport.PolicyV1

// CtxManagedReadPolicy returns a remote claim only after the original account
// signature and the same concrete encrypted transport have been authenticated.
// Generic Handshake* and old context-only Secure* calls cannot publish it.
// Callers must still use this actual peer connection context and current ACL.
// The claim expires with that connection, not the handshake timeout/stream.
func CtxManagedReadPolicy(ctx context.Context) (string, bool) {
	return managedtransport.Policy(ctx)
}
