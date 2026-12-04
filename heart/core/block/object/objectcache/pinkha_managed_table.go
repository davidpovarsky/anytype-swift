//go:build pinkha_loaded_account_witness

package objectcache

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"reflect"

	"github.com/anyproto/any-sync/app/ocache"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"

	"github.com/anyproto/anytype-heart/core/block/editor/smartblock"
	"github.com/anyproto/anytype-heart/core/block/editor/state"
	"github.com/anyproto/anytype-heart/core/block/editor/table"
	"github.com/anyproto/anytype-heart/core/block/source"
	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
)

// CaptureLoadedTable accepts only this package's actual cache and the exact
// original Space which created it. It does not call Get, Pick, a factory, or a
// caller-supplied loader. The original account/session/ACL admission is above it.
func CaptureLoadedTable(ctx context.Context, source Cache, owner smartblock.Space, acl list.AclList, request contract.Request) (*contract.Observation, error) {
	cache, ok := source.(*objectCache)
	if !ok || cache == nil || ctx == nil || owner == nil || acl == nil ||
		cache.space != owner || owner.Id() != request.SpaceID || cache.cache == nil || cache.closing == nil {
		return nil, contract.ErrOwner
	}
	if err := request.Validate(); err != nil {
		return nil, err
	}
	peeker, ok := cache.cache.(ocache.Peeker)
	if !ok {
		return nil, contract.ErrUnavailable
	}
	value, state := peeker.Peek(request.ObjectID, false)
	if state != ocache.PeekHit {
		return nil, contract.ErrUnavailable
	}
	target, ok := value.(smartblock.SmartBlock)
	if !ok || target == nil {
		return nil, contract.ErrOwner
	}
	tryLocker, ok := target.(interface{ TryLock() bool })
	if !ok || !tryLocker.TryLock() {
		return nil, contract.ErrBusy
	}
	defer target.Unlock()
	if err := cache.managedTableCurrent(ctx, peeker, target, owner, request); err != nil {
		return nil, err
	}
	tree := target.Tree()
	if tree == nil || tree.Id() != request.ObjectID || tree.AclList() != acl ||
		target.RootId() != request.ObjectID {
		return nil, contract.ErrOwner
	}
	header := tree.Header()
	heads := tree.Heads()
	if header == nil || header.Id != tree.Id() || len(header.RawChange) == 0 ||
		len(header.RawChange) > contract.MaximumNativeRootBytes || len(heads) == 0 ||
		len(heads) > contract.MaximumHeads {
		return nil, contract.ErrBounds
	}
	seen := make(map[string]bool, len(heads))
	for _, head := range heads {
		if !contract.ValidIdentifier(head) || seen[head] {
			return nil, contract.ErrOwner
		}
		seen[head] = true
	}
	result := contract.NewObservation(request)
	result.Revision.RootID = header.Id
	result.Revision.RootRaw = append([]byte(nil), header.RawChange...)
	digest := sha256.Sum256(result.Revision.RootRaw)
	result.Revision.RootSHA256 = hex.EncodeToString(digest[:])
	result.Revision.HeadIDs = append([]string{}, heads...)
	result.Revision.DocumentChangeID = target.ChangeId()
	if len(result.Revision.DocumentChangeID) > contract.MaximumIdentifierBytes {
		return nil, contract.ErrBounds
	}
	snapshot, err := table.CaptureManagedTableSnapshot(ctx, target, request.TableID)
	if err != nil {
		return nil, err
	}
	result.Snapshot = snapshot
	if err := cache.managedTableCurrent(ctx, peeker, target, owner, request); err != nil {
		return nil, err
	}
	if target.Tree() != tree || tree.Header() != header || header.Id != result.Revision.RootID ||
		!bytes.Equal(header.RawChange, result.Revision.RootRaw) || tree.AclList() != acl ||
		target.ChangeId() != result.Revision.DocumentChangeID {
		return nil, contract.ErrOwner
	}
	finalHeads := tree.Heads()
	if len(finalHeads) != len(result.Revision.HeadIDs) {
		return nil, contract.ErrOwner
	}
	for i, head := range finalHeads {
		if head != result.Revision.HeadIDs[i] {
			return nil, contract.ErrOwner
		}
	}
	return result, nil
}

// Called only under the target's original lock. Peek(false) neither loads nor
// touches GC timestamps, and observes an eviction's closing mark.
func (c *objectCache) managedTableCurrent(ctx context.Context, peeker ocache.Peeker, target smartblock.SmartBlock, owner smartblock.Space, request contract.Request) error {
	if err := ctx.Err(); err != nil {
		return err
	}
	select {
	case <-c.closing:
		return contract.ErrUnavailable
	default:
	}
	current, state := peeker.Peek(request.ObjectID, false)
	if state != ocache.PeekHit || current != target || c.space != owner ||
		target.IsClosing() || target.IsDeleted() || target.Id() != request.ObjectID ||
		target.SpaceID() != request.SpaceID || target.Space() != owner {
		return contract.ErrOwner
	}
	return nil
}

// ManageLoadedTable never calls Get/DoStateCtx or a loader. The actual Page is
// retained by identity across history reads, but its tree/ACL locks are released
// for those reads and acquired afresh before any command or result publication.
func ManageLoadedTable(ctx context.Context, originalCache Cache, owner smartblock.Space, acl list.AclList, binding contract.WriterSessionBinding, call contract.WriterCall) (*contract.WriterResult, error) {
	if err := call.Validate(); err != nil { return nil, err }
	if err := contract.RequireOriginalWriterSession(binding); err != nil { return nil, err }
	cache, ok := originalCache.(*objectCache)
	scope := call.Scope()
	if !ok || cache == nil || ctx == nil || owner == nil || acl == nil || cache.space != owner || owner.Id() != scope.SpaceID || cache.cache == nil || cache.closing == nil { return nil, contract.ErrOwner }
	peeker, ok := cache.cache.(ocache.Peeker)
	if !ok { return nil, contract.ErrUnavailable }
	value, found := peeker.Peek(scope.ObjectID, false)
	if found != ocache.PeekHit { return nil, contract.ErrUnavailable }
	actual := reflect.TypeOf(value)
	if actual == nil || actual.Kind() != reflect.Pointer || reflect.ValueOf(value).IsNil() ||
		actual.Elem().PkgPath() != "github.com/anyproto/anytype-heart/core/block/editor" || actual.Elem().Name() != "Page" { return nil, contract.ErrOwner }
	target, ok := value.(smartblock.SmartBlock)
	if !ok || target == nil { return nil, contract.ErrOwner }
	page, ok := value.(interface { ManagedTableWriterBridge() (*smartblock.ManagedTablePageBridge, error) })
	if !ok { return nil, contract.ErrOwner }
	tryLocker, ok := target.(interface { TryLock() bool })
	if !ok { return nil, contract.ErrOwner }
	request := contract.Request{AccountID: scope.AccountID, SpaceID: scope.SpaceID, ObjectID: scope.ObjectID, TableID: scope.TableID}
	locked := false
	// These closures only delimit this actual cache owner's lock. No caller
	// callback/checker can be installed in the admission or mutation path.
	unlock := func() { if locked { locked = false; target.Unlock() } }
	defer unlock()
	lock := func() error {
		if !tryLocker.TryLock() { return contract.ErrBusy }
		locked = true
		if err := cache.managedTableCurrent(ctx, peeker, target, owner, request); err != nil { unlock(); return err }
		if target.Tree() == nil || target.Tree().AclList() != acl || target.Tree().Id() != scope.ObjectID || target.RootId() != scope.ObjectID { unlock(); return contract.ErrOwner }
		return nil
	}
	if err := lock(); err != nil { return nil, err }
	bridge, err := page.ManagedTableWriterBridge()
	if err != nil { return nil, err }
	if err = bridge.RequireCurrent(binding, scope); err != nil { return nil, err }
	// Both return interfaces below are deliberately ANONYMOUS and identical to
	// the private treeSource methods' declared return types. Named interface
	// substitution would not satisfy Go's invariant method return signatures.
	reader, ok := bridge.Source().(interface {
		ManagedTableWriterCompatibility(context.Context, []byte) (interface { RequireCurrent(source.Source, []byte) error }, error)
		ManagedTableWriterReadback(context.Context, []byte) (interface {
			RequireCurrent(source.Source, []byte) error
			Result(source.Source, []byte, *state.State) (*contract.WriterResult, error)
		}, error)
	})
	if !ok { return nil, contract.ErrOwner }
	if call.Action() == contract.WriterDiscard {
		return bridge.DiscardCapture(binding, call)
	}
	if call.Action() == contract.WriterCapture {
		raw, existing, captureErr := bridge.PrepareCapture(binding, call)
		if captureErr != nil { return nil, captureErr }
		if existing { return bridge.RetainedCapture(binding, call) }
		unlock()
		proof, readErr := reader.ManagedTableWriterCompatibility(ctx, raw)
		if readErr != nil { return nil, readErr }
		if err = lock(); err != nil { return nil, err }
		return bridge.CommitCapture(binding, call, raw, proof)
	}
	if call.Action() == contract.WriterApply {
		// Retain the original private per-call DATA before any fresh attempt.
		// Later readback/owner failures cannot erase its command/event outcome.
		observation := binding.NativeTableCallObservation()
		nativeContext := binding.NativeTableEventContext()
		if !observation.CanRecord() || nativeContext == nil { return nil, contract.ErrWriterBinding }
		ready, readyErr := bridge.ReadyApply(binding, call.Raw())
		if readyErr != nil { return nil, readyErr }
		if ready {
			unlock()
			proof, readErr := reader.ManagedTableWriterCompatibility(ctx, call.Raw())
			if readErr != nil { return nil, readErr }
			if err = lock(); err != nil { return nil, err }
			// Apply may already merge the live State before a signed append
			// fails. The retained attempted slot and subsequent signed readback
			// determine the result; its error never grants a second attempt.
			attempted, applyErr := bridge.Apply(binding, call.Raw(), proof)
			observation.RecordApply(attempted, applyErr, nativeContext)
			if !attempted { return nil, applyErr }
		}
	}
	unlock()
	proof, err := reader.ManagedTableWriterReadback(ctx, call.Raw())
	if err != nil { return nil, err }
	if err = lock(); err != nil { return nil, err }
	return bridge.FinishReadback(binding, call, proof)
}

// RetrieveLoadedTableCapture holds the original loaded Page's own lock for one
// direct pending-slot read. It never enters PrepareCapture/CommitCapture, a
// loader, source history, NewState, Apply or any event path. Peek(false) leaves
// existing cache GC/lease timestamps untouched.
func RetrieveLoadedTableCapture(ctx context.Context, originalCache Cache, owner smartblock.Space, acl list.AclList, binding contract.WriterSessionBinding, call contract.CaptureRecoveryCall) (*contract.CaptureRecoveryResult, error) {
	if err := call.Validate(); err != nil {
		return nil, err
	}
	if err := contract.RequireOriginalWriterSession(binding); err != nil {
		return nil, err
	}
	cache, ok := originalCache.(*objectCache)
	scope := call.Scope()
	if !ok || cache == nil || ctx == nil || owner == nil || acl == nil || cache.space != owner ||
		owner.Id() != scope.SpaceID || cache.cache == nil || cache.closing == nil {
		return nil, contract.ErrOwner
	}
	request := contract.Request{Contract: contract.ObservationContract, AccountID: scope.AccountID,
		SpaceID: scope.SpaceID, ObjectID: scope.ObjectID, TableID: scope.TableID}
	if err := request.Validate(); err != nil {
		return nil, err
	}
	peeker, ok := cache.cache.(ocache.Peeker)
	if !ok {
		return nil, contract.ErrUnavailable
	}
	value, found := peeker.Peek(scope.ObjectID, false)
	if found != ocache.PeekHit {
		return nil, contract.ErrUnavailable
	}
	actual := reflect.TypeOf(value)
	if actual == nil || actual.Kind() != reflect.Pointer || reflect.ValueOf(value).IsNil() ||
		actual.Elem().PkgPath() != "github.com/anyproto/anytype-heart/core/block/editor" || actual.Elem().Name() != "Page" {
		return nil, contract.ErrOwner
	}
	target, ok := value.(smartblock.SmartBlock)
	if !ok || target == nil {
		return nil, contract.ErrOwner
	}
	page, ok := value.(interface {
		ManagedTableWriterBridge() (*smartblock.ManagedTablePageBridge, error)
	})
	if !ok {
		return nil, contract.ErrOwner
	}
	tryLocker, ok := target.(interface{ TryLock() bool })
	if !ok || !tryLocker.TryLock() {
		return nil, contract.ErrBusy
	}
	defer target.Unlock()
	if err := cache.managedTableCurrent(ctx, peeker, target, owner, request); err != nil {
		return nil, err
	}
	tree := target.Tree()
	if tree == nil || tree.AclList() != acl || tree.Id() != scope.ObjectID || target.RootId() != scope.ObjectID {
		return nil, contract.ErrOwner
	}
	bridge, err := page.ManagedTableWriterBridge()
	if err != nil {
		return nil, err
	}
	result, err := bridge.RetrieveCaptureForDiscard(binding, call)
	if err != nil {
		return nil, err
	}
	if err = cache.managedTableCurrent(ctx, peeker, target, owner, request); err != nil {
		return nil, err
	}
	if target.Tree() != tree || tree.AclList() != acl || tree.Id() != scope.ObjectID || target.RootId() != scope.ObjectID {
		return nil, contract.ErrOwner
	}
	if err = bridge.RequireCurrent(binding, scope); err != nil {
		return nil, err
	}
	return result, nil
}
