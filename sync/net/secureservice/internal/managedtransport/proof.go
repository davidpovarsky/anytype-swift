// Package managedtransport is internal to the original secure-service boundary.
// Only the secure service and its concrete transport adapters may mint permits.
package managedtransport

import (
	"bytes"
	"context"
	"errors"
	"io"
	"reflect"
	"sync/atomic"

	"github.com/anyproto/any-sync/net/peer"
)

const PolicyV1 = "pinkha-managed-read-acl-v1"

var ErrBinding = errors.New("managed handshake transport binding is invalid or already consumed")

type permitKey struct{}
type candidateKey struct{}
type claimKey struct{}

// Permit follows one exact handshake stream. done follows the underlying
// encrypted connection, not the short-lived stream or handshake timeout.
type Permit struct {
	stream    io.ReadWriteCloser
	peerID    string
	done      <-chan struct{}
	consumed  atomic.Bool
	completed atomic.Bool
	activated atomic.Bool
}

type candidate struct {
	permit   *Permit
	policy   string
	identity []byte
}

type claim struct {
	policy   string
	peerID   string
	identity []byte
	done     <-chan struct{}
}

func usableStream(stream io.ReadWriteCloser) bool {
	if stream == nil {
		return false
	}
	value := reflect.ValueOf(stream)
	if !value.Type().Comparable() {
		return false
	}
	switch value.Kind() {
	case reflect.Ptr, reflect.Chan, reflect.Interface:
		return !value.IsNil()
	default:
		return true
	}
}

// ForConnection is inside Go's secureservice/internal boundary. Public
// adapters first authenticate a concrete original connection and themselves
// open/accept this stream on that connection. No public proof setter exists.
func ForConnection(ctx context.Context, stream io.ReadWriteCloser, peerID string, done <-chan struct{}) (context.Context, *Permit, error) {
	if ctx == nil {
		ctx = context.Background()
	}
	if !usableStream(stream) || peerID == "" || done == nil {
		return nil, nil, ErrBinding
	}
	select {
	case <-done:
		return nil, nil, ErrBinding
	default:
	}
	p := &Permit{stream: stream, peerID: peerID, done: done}
	return context.WithValue(ctx, permitKey{}, p), p, nil
}

// Consume rejects a mismatched or replayed permit rather than downgrading.
// A generic caller without a permit retains the original handshake behavior.
func Consume(ctx context.Context, stream io.ReadWriteCloser, peerID string) (*Permit, error) {
	if ctx == nil {
		return nil, nil
	}
	p, exists := ctx.Value(permitKey{}).(*Permit)
	if !exists {
		return nil, nil
	}
	if p == nil || !usableStream(stream) || p.stream != stream || p.peerID != peerID {
		return nil, ErrBinding
	}
	select {
	case <-p.done:
		return nil, ErrBinding
	default:
	}
	if !p.consumed.CompareAndSwap(false, true) {
		return nil, ErrBinding
	}
	return p, nil
}

// Complete stores only the verified account result. Retained TLS must first
// choose encrypted payloads bilaterally before Activate can publish its claim.
// The returned context never contains a reusable negotiation permit.
func Complete(ctx context.Context, p *Permit, policy string) (context.Context, error) {
	if p == nil {
		return ctx, nil
	}
	if ctx == nil {
		return nil, ErrBinding
	}
	if !p.consumed.Load() || !p.completed.CompareAndSwap(false, true) {
		return nil, ErrBinding
	}
	select {
	case <-p.done:
		return nil, ErrBinding
	default:
	}
	identity, err := peer.CtxIdentity(ctx)
	peerID, peerErr := peer.CtxPeerId(ctx)
	if err != nil || len(identity) == 0 || peerErr != nil || peerID != p.peerID {
		// SkipVerify is compatible only without either managed authority.
		if policy == "" {
			return ctx, nil
		}
		return nil, ErrBinding
	}
	return context.WithValue(ctx, candidateKey{}, candidate{p, policy, bytes.Clone(identity)}), nil
}

func CandidatePolicy(ctx context.Context, p *Permit) (string, bool) {
	if ctx == nil {
		return "", false
	}
	c, ok := ctx.Value(candidateKey{}).(candidate)
	if !ok || p == nil || c.permit != p || !p.completed.Load() {
		return "", false
	}
	select {
	case <-p.done:
		return "", false
	default:
	}
	identity, err := peer.CtxIdentity(ctx)
	peerID, peerErr := peer.CtxPeerId(ctx)
	if err != nil || len(identity) == 0 || !bytes.Equal(identity, c.identity) || peerErr != nil || peerID != p.peerID {
		return "", false
	}
	return c.policy, true
}

// Activate is called only by the concrete adapter after retaining that same
// encrypted payload connection. Unknown strings are data, not V1 support.
func Activate(ctx context.Context, p *Permit) (context.Context, error) {
	policy, ok := CandidatePolicy(ctx, p)
	if !ok || policy == "" {
		return ctx, nil
	}
	if !p.activated.CompareAndSwap(false, true) {
		return nil, ErrBinding
	}
	c := ctx.Value(candidateKey{}).(candidate)
	return context.WithValue(ctx, claimKey{}, claim{policy, p.peerID, bytes.Clone(c.identity), p.done}), nil
}

func Policy(ctx context.Context) (string, bool) {
	if ctx == nil {
		return "", false
	}
	c, ok := ctx.Value(claimKey{}).(claim)
	if !ok || c.policy == "" {
		return "", false
	}
	select {
	case <-c.done:
		return "", false
	default:
	}
	identity, err := peer.CtxIdentity(ctx)
	peerID, peerErr := peer.CtxPeerId(ctx)
	if err != nil || len(identity) == 0 || !bytes.Equal(identity, c.identity) || peerErr != nil || peerID == "" || peerID != c.peerID {
		return "", false
	}
	return c.policy, true
}
