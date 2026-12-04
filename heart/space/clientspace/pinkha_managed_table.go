//go:build pinkha_loaded_account_witness

package clientspace

import (
	"context"
	"errors"

	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/acl/syncacl"

	"github.com/anyproto/anytype-heart/core/block/object/objectcache"
	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
)

// ObserveLoadedTable uses only a real loaded client Space. Tech/virtual/foreign
// implementations do not acquire authority by implementing the public interface.
func ObserveLoadedTable(ctx context.Context, source Space, request contract.Request) (result *contract.Observation, err error) {
	owner, ok := source.(*space)
	if !ok || owner == nil || ctx == nil || owner.common == nil || owner.Cache == nil ||
		owner.aclIdentity == nil || owner.Id() != request.SpaceID ||
		owner.aclIdentity.Account() != request.AccountID {
		return nil, contract.ErrOwner
	}
	if err := request.Validate(); err != nil {
		return nil, err
	}
	// The original Close retires this gate before touching cache/common state.
	// This read uses Try locks below and performs no load, callback or event.
	if !owner.currentRead.mu.TryRLock() {
		return nil, contract.ErrBusy
	}
	defer owner.currentRead.mu.RUnlock()
	if owner.currentRead.retired {
		return nil, contract.ErrUnavailable
	}
	common, cache, identity := owner.common, owner.Cache, owner.aclIdentity
	aclOwner := common.Acl()
	lease, err := syncacl.TryAcquireNativeWitnessRead(ctx, aclOwner)
	if err != nil {
		return nil, err
	}
	defer func() {
		if closeErr := lease.Close(); closeErr != nil {
			result = nil
			err = errors.Join(err, closeErr)
		}
	}()
	acl, err := lease.Snapshot()
	if err != nil {
		return nil, err
	}
	if !acl.IdentityMatches(identity) || acl.AccountID() != request.AccountID {
		return nil, contract.ErrOwner
	}
	var permission string
	switch acl.Permission() {
	case list.AclPermissionsReader:
		permission = "reader"
	case list.AclPermissionsWriter:
		permission = "writer"
	case list.AclPermissionsAdmin:
		permission = "admin"
	case list.AclPermissionsOwner:
		permission = "owner"
	default:
		return nil, contract.ErrPermission
	}
	result, err = objectcache.CaptureLoadedTable(ctx, cache, owner, aclOwner, request)
	if err != nil {
		return nil, err
	}
	if err = errors.Join(ctx.Err(), lease.CheckCurrent()); err != nil {
		return nil, err
	}
	if owner.currentRead.retired || owner.common != common || owner.Cache != cache ||
		owner.aclIdentity == nil || !owner.aclIdentity.Equals(identity) ||
		common.Acl() != aclOwner || owner.Id() != request.SpaceID {
		return nil, contract.ErrOwner
	}
	result.AccountID = acl.AccountID()
	result.Revision.ACLID, result.Revision.ACLHeadID = acl.ACLID(), acl.HeadID()
	result.Revision.LocalPermission = permission
	result.Capabilities.ACLReadAuthorizedAtCapture = true
	return result, nil
}
