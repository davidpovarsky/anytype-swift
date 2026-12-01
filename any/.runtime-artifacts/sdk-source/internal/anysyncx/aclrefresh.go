package anysyncx

import (
	"context"
	"fmt"

	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/consensus/consensusproto"
)

type aclRecordReader interface {
	AclGetRecords(context.Context, string, string) ([]*consensusproto.RawRecordWithId, error)
}

// RefreshACL catches up a loaded space's signed ACL through the existing node
// RPC. Tree-head synchronization can finish while a pending request is still
// missing locally, so approval reads must be able to recover that gap without
// replacing the account, invitation, or local space store.
//
// Applying through the original SyncAcl preserves signature, acceptor, chain,
// storage, broadcast, and head-update checks. It never creates an ACL record.
func (a *App) RefreshACL(ctx context.Context, spaceID string) error {
	if a.localOnly != nil && a.localOnly.has(spaceID) {
		return nil
	}
	if a.joining == nil {
		return fmt.Errorf("anysyncx: refresh ACL %q: joining client unavailable", spaceID)
	}
	h, err := a.GetSpace(ctx, spaceID)
	if err != nil {
		return err
	}
	return refreshACLRecords(ctx, spaceID, h.Inner().Acl(), a.joining)
}

func refreshACLRecords(ctx context.Context, spaceID string, acl list.AclList, source aclRecordReader) error {
	if err := ctx.Err(); err != nil {
		return err
	}
	acl.RLock()
	head := acl.Head().Id
	acl.RUnlock()
	// Never hold the ACL lock over network I/O. An inbound sync or a local
	// permission change may advance the same list while this read is in flight.
	records, err := source.AclGetRecords(ctx, spaceID, head)
	if err != nil {
		return fmt.Errorf("anysyncx: read ACL %q: %w", spaceID, err)
	}
	if err := ctx.Err(); err != nil {
		return err
	}
	if len(records) == 0 {
		return nil
	}
	acl.Lock()
	defer acl.Unlock()
	if err := ctx.Err(); err != nil {
		return err
	}
	// AddRawRecords tolerates records already applied by the concurrent sync,
	// while preserving the original validation and storage error semantics.
	if err := acl.AddRawRecords(records); err != nil {
		return fmt.Errorf("anysyncx: apply ACL %q: %w", spaceID, err)
	}
	return nil
}
