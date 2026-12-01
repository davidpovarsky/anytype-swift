// Package capturecontrol bounds and cancels native source capture calls.
// It supplies no account authority; the actual application capture validates
// the native session, account lease, loaded Space and unchanged source heads.
package capturecontrol

import (
	"context"
	"crypto/sha256"
	"crypto/subtle"
	"errors"
	"sync"
	"time"
)

var (
	ErrInvalidRequest = errors.New("invalid native source capture request")
	ErrAlreadyRunning = errors.New("native source capture request already running")
	ErrCapacity       = errors.New("native source capture capacity reached")
)

const MaximumDuration = 10 * time.Minute

type call struct {
	token  [32]byte
	cancel context.CancelFunc
}

type Registry struct {
	mu    sync.Mutex
	limit int
	calls map[string]*call
}

func New(limit int) *Registry {
	if limit < 1 || limit > 4 {
		panic("native source capture registry limit must be between one and four")
	}
	return &Registry{limit: limit, calls: make(map[string]*call)}
}

func ValidRequestID(id string) bool {
	if len(id) < 1 || len(id) > 128 {
		return false
	}
	for _, b := range []byte(id) {
		if !(b >= 'a' && b <= 'z' || b >= 'A' && b <= 'Z' ||
			b >= '0' && b <= '9' || b == '-' || b == '_') {
			return false
		}
	}
	return true
}

// Begin keeps a cancelled call reserved until its native operation returns.
// A second call cannot replace the first call's cancellation or release slot.
func (r *Registry) Begin(parent context.Context, token, id string, duration time.Duration) (context.Context, func(), error) {
	if parent == nil || len(token) == 0 || len(token) > 16<<10 ||
		!ValidRequestID(id) || duration <= 0 || duration > MaximumDuration {
		return nil, nil, ErrInvalidRequest
	}
	if err := parent.Err(); err != nil {
		return nil, nil, err
	}
	r.mu.Lock()
	defer r.mu.Unlock()
	if _, exists := r.calls[id]; exists {
		return nil, nil, ErrAlreadyRunning
	}
	if len(r.calls) >= r.limit {
		return nil, nil, ErrCapacity
	}
	ctx, cancel := context.WithTimeout(parent, duration)
	c := &call{token: sha256.Sum256([]byte(token)), cancel: cancel}
	r.calls[id] = c
	var once sync.Once
	finish := func() {
		once.Do(func() {
			r.mu.Lock()
			if r.calls[id] == c {
				delete(r.calls, id)
			}
			r.mu.Unlock()
			cancel()
		})
	}
	return ctx, finish, nil
}

// Cancel accepts only the token that began this in-process call. The token is
// hashed immediately and is never placed in a receipt or persisted registry.
func (r *Registry) Cancel(token, id string) bool {
	if len(token) == 0 || len(token) > 16<<10 || !ValidRequestID(id) {
		return false
	}
	hash := sha256.Sum256([]byte(token))
	r.mu.Lock()
	c, exists := r.calls[id]
	if !exists || subtle.ConstantTimeCompare(hash[:], c.token[:]) != 1 {
		r.mu.Unlock()
		return false
	}
	cancel := c.cancel
	r.mu.Unlock()
	cancel()
	return true
}
