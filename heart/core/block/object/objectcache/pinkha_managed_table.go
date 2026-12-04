//go:build pinkha_loaded_account_witness

package objectcache

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"

	"github.com/anyproto/any-sync/app/ocache"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"

	"github.com/anyproto/anytype-heart/core/block/editor/smartblock"
	"github.com/anyproto/anytype-heart/core/block/editor/table"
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
