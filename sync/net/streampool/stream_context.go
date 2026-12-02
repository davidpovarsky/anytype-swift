package streampool

import "context"

// authenticatedStreamContext retains the actual DRPC stream's cancellation
// and deadlines, but takes all peer metadata from the native secure Peer.
// Falling back to the caller's values would let a forwarded request context
// supply a different account/policy when the actual peer is legacy.
type authenticatedStreamContext struct {
	context.Context
	peerContext context.Context
}

func (c authenticatedStreamContext) Value(key any) any {
	return c.peerContext.Value(key)
}
