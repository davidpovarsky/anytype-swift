package object

import (
	"context"

	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/util/crypto"
)

// Private access selection is never a caller permission flag. The existing
// source writer methods always select writer; only the explicit structural
// read/constructor replay proof selects reader, with the same full scan.
type managedSourceCaptureAccess uint8

const (
	managedSourceCaptureWriter managedSourceCaptureAccess = iota
	managedSourceCaptureReader
)

func (access managedSourceCaptureAccess) permits(p list.AclPermissions) bool {
	switch access {
	case managedSourceCaptureWriter:
		return p.CanWrite()
	case managedSourceCaptureReader:
		return commitguard.IsManagedReadPermission(p)
	default:
		return false
	}
}
func (access managedSourceCaptureAccess) check(ctx context.Context, tree objecttree.ObjectTree, key crypto.PubKey) error {
	switch access {
	case managedSourceCaptureWriter:
		return commitguard.CheckCurrentWrite(ctx, tree, key)
	case managedSourceCaptureReader:
		return commitguard.CheckCurrentRead(ctx, tree, key)
	default:
		return ErrManagedStructuralUnavailable
	}
}

// Only the derived source class gains this explicit current-reader path.
// Existing encrypted/creation read behavior is unchanged here. Source scope
// and every historical writer are independently proved by the original full
// source capture. Calls occur outside that capture's held ACL RLock.
func (o *Object) structuralSourceReaderFenceLocked(ctx context.Context, tree objecttree.ObjectTree, expectedHead string) (string, error) {
	if ctx == nil || o == nil || tree == nil {
		return "", ErrManagedStructuralUnavailable
	}
	info := tree.ChangeInfo()
	if info == nil || info.ChangeType != commitguard.ManagedSourceDocumentChangeType {
		return "", nil
	}
	if !o.structuralReplayOwnsTreeLocked(tree) || o.closed || o.deleted || o.signKey == nil {
		return "", ErrManagedStructuralUnavailable
	}
	return commitguard.CheckCurrentReadAtHead(ctx, tree, o.signKey.GetPublic(), expectedHead)
}
