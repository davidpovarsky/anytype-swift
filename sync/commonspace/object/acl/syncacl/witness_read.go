//go:build pinkha_loaded_account_witness

package syncacl

import (
	"bytes"
	"context"
	"errors"
	"sync"

	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/util/crypto"
)

var (
	ErrWitnessReadBusy        = errors.New("native ACL read lock is busy")
	ErrWitnessReadUnsupported = errors.New("native ACL witness read is unsupported")
	ErrWitnessReadOwnership   = errors.New("current native ACL witness lease required")
)

// WitnessReadSource is an optional feature of the actual initialized syncAcl.
// Existing SyncAcl implementations and interfaces are unchanged. An unrelated
// implementation cannot construct a live WitnessReadLease: its fields are private.
type WitnessReadSource interface {
	TryAcquireWitnessRead(context.Context) (*WitnessReadLease, error)
}

// TryAcquireNativeWitnessRead admits only the actual private native component.
// Forwarding an old genuine lease through an arbitrary optional implementation
// cannot substitute that implementation for the current Space's ACL owner.
func TryAcquireNativeWitnessRead(ctx context.Context, source SyncAcl) (*WitnessReadLease, error) {
	owner, ok := source.(*syncAcl)
	if !ok || owner == nil {
		return nil, ErrWitnessReadUnsupported
	}
	return owner.TryAcquireWitnessRead(ctx)
}

// WitnessReadState contains private identifiers, not a public audit receipt.
// All fields are immutable copies; no mutable AclState or signing key escapes.
type WitnessReadState struct {
	aclID            string
	headID           string
	lastRecordID     string
	accountID        string
	identityEncoding string
	permission       list.AclPermissions
}

func (s WitnessReadState) ACLID() string                   { return s.aclID }
func (s WitnessReadState) HeadID() string                  { return s.headID }
func (s WitnessReadState) LastRecordID() string            { return s.lastRecordID }
func (s WitnessReadState) AccountID() string               { return s.accountID }
func (s WitnessReadState) Permission() list.AclPermissions { return s.permission }

func (s WitnessReadState) IdentityMatches(identity crypto.PubKey) bool {
	if identity == nil || s.identityEncoding == "" {
		return false
	}
	raw, err := identity.Marshall()
	return err == nil && bytes.Equal([]byte(s.identityEncoding), raw)
}

type witnessTryReadLocker interface {
	TryRLock() bool
	RUnlock()
}

// WitnessReadLease owns one actual ACL RLock. Its reviewed consumer keeps this
// lock through the native ReadTx and its cleanup. It does not authorize writes.
// Value copies and zero values cannot inspect, cancel, or release the original.
type WitnessReadLease struct {
	self       *WitnessReadLease
	owner      *syncAcl
	nativeList list.AclList
	locker     witnessTryReadLocker
	ctx        context.Context
	state      WitnessReadState

	mu         sync.Mutex
	released   bool
	releaseErr error
}

func (s *syncAcl) TryAcquireWitnessRead(ctx context.Context) (*WitnessReadLease, error) {
	if ctx == nil || s == nil || s.AclList == nil || s.broadcastCtx == nil {
		return nil, ErrWitnessReadUnsupported
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	nativeList := s.AclList
	locker, ok := nativeList.(witnessTryReadLocker)
	if !ok {
		return nil, ErrWitnessReadUnsupported
	}
	if !locker.TryRLock() {
		return nil, ErrWitnessReadBusy
	}
	// Close cancels broadcastCtx BEFORE waiting for this same ACL lock. The
	// cancellation is therefore significant even while isClosed is still false.
	if err := errors.Join(ctx.Err(), s.witnessClosedError()); err != nil {
		locker.RUnlock()
		return nil, err
	}
	state, err := nativeWitnessReadState(nativeList)
	if err != nil {
		locker.RUnlock()
		return nil, err
	}
	l := &WitnessReadLease{
		owner: s, nativeList: nativeList, locker: locker, ctx: ctx, state: state,
	}
	l.self = l
	return l, nil
}

func (s *syncAcl) witnessClosedError() error {
	if s.isClosed || s.broadcastCtx == nil || s.broadcastCtx.Err() != nil {
		return ErrSyncAclClosed
	}
	return nil
}

// The real Init path constructs list's native pointer implementation once.
// Its promoted TryRLock guards the same fields read by Head/AclState.
func nativeWitnessReadState(nativeList list.AclList) (WitnessReadState, error) {
	if nativeList == nil || len(nativeList.Records()) == 0 || nativeList.Head() == nil {
		return WitnessReadState{}, ErrWitnessReadUnsupported
	}
	state := nativeList.AclState()
	if state == nil || state.Identity() == nil {
		return WitnessReadState{}, ErrWitnessReadUnsupported
	}
	identity := state.Identity()
	raw, err := identity.Marshall()
	if err != nil || len(raw) == 0 {
		return WitnessReadState{}, errors.Join(ErrWitnessReadUnsupported, err)
	}
	result := WitnessReadState{
		aclID: nativeList.Id(), headID: nativeList.Head().Id,
		lastRecordID: state.LastRecordId(), accountID: identity.Account(),
		identityEncoding: string(raw), permission: state.Permissions(identity),
	}
	if result.aclID == "" || result.headID == "" || result.headID != result.lastRecordID || result.accountID == "" {
		return WitnessReadState{}, ErrWitnessReadUnsupported
	}
	return result, nil
}

func (l *WitnessReadLease) currentLocked() error {
	if l.released || l.owner == nil || l.nativeList == nil || l.locker == nil || l.ctx == nil ||
		l.owner.AclList != l.nativeList {
		return ErrWitnessReadOwnership
	}
	if err := errors.Join(l.ctx.Err(), l.owner.witnessClosedError()); err != nil {
		return err
	}
	state, err := nativeWitnessReadState(l.nativeList)
	if err != nil {
		return err
	}
	if state != l.state {
		return ErrWitnessReadOwnership
	}
	return nil
}

func (l *WitnessReadLease) Snapshot() (WitnessReadState, error) {
	if l == nil || l.self != l {
		return WitnessReadState{}, ErrWitnessReadOwnership
	}
	l.mu.Lock()
	defer l.mu.Unlock()
	if err := l.currentLocked(); err != nil {
		return WitnessReadState{}, err
	}
	return l.state, nil
}

func (l *WitnessReadLease) CheckCurrent() error {
	if l == nil || l.self != l {
		return ErrWitnessReadOwnership
	}
	l.mu.Lock()
	defer l.mu.Unlock()
	return l.currentLocked()
}

func (l *WitnessReadLease) Close() error {
	if l == nil || l.self != l {
		return ErrWitnessReadOwnership
	}
	l.mu.Lock()
	defer l.mu.Unlock()
	if l.released {
		return l.releaseErr
	}
	// A genuine lease always releases its own acquisition, including after
	// cancellation or Close. An invalid value copy returned above without effects.
	err := l.currentLocked()
	l.released = true
	l.releaseErr = err
	l.locker.RUnlock()
	return err
}
