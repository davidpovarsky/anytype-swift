package spaceobjects

import (
	"context"

	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
)

// CheckManagedSourceReaderAtHead is an explicit read-only admission. It keeps
// the ORIGINAL importing account, native network, Space and exact SourceKey;
// it does not substitute the requesting account or open a source journal.
// The returned signed ACL head is comparison DATA, never a permission lease.
// Writer callers continue to use the unchanged CheckManagedSourceIdentity.
func (s *Store) CheckManagedSourceReaderAtHead(ctx context.Context, identity managedsource.Identity,
	expectedHead string) (string, error) {
	if err := s.structuralEditorReadOwner(ctx); err != nil {
		return "", err
	}
	actual, err := s.ManagedSourceIdentity(identity.Scope.Key)
	if err != nil || actual != identity {
		return "", managedsource.ErrScope
	}
	handle, err := s.app.GetSpace(ctx, s.spaceId)
	if err != nil {
		return "", err
	}
	acl := handle.Inner().Acl()
	if acl == nil {
		return "", commitguard.ErrNativeCommitGuard
	}
	acl.RLock()
	defer acl.RUnlock()
	if err := ctx.Err(); err != nil {
		return "", err
	}
	if acl.Head() == nil || acl.AclState() == nil ||
		!commitguard.IsManagedReadPermission(acl.AclState().Permissions(s.signKey.GetPublic())) {
		return "", list.ErrInsufficientPermissions
	}
	if expectedHead != "" && expectedHead != acl.Head().Id {
		return "", commitguard.ErrNativeACLChanged
	}
	return acl.Head().Id, nil
}
