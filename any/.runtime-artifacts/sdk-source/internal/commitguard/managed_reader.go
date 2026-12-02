package commitguard

import (
	"context"

	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/util/crypto"
)

// IsManagedReadPermission is the ORIGINAL finite reader-role predicate. It is
// DATA only, not a grant or context marker. Actual read checks obtain permission
// from the bound native storage's current signed ACL while holding its lock.
func IsManagedReadPermission(p list.AclPermissions) bool {
	return p == list.AclPermissionsReader || p == list.AclPermissionsGuest || p.CanWrite()
}

// CheckCurrentRead is separate from unchanged CheckCurrentWrite. Callers which
// scan history also retain/check the actual initial/final ACL head; this method
// never creates an append context, write lease or reusable capability.
func CheckCurrentRead(ctx context.Context, tree objecttree.ObjectTree, reader crypto.PubKey) error {
	_, err := CheckCurrentReadAtHead(ctx, tree, reader, "")
	return err
}

// The returned head is comparison DATA from this actual bound ACL, not a
// reusable permission. A complete reader compares it again after its work.
func CheckCurrentReadAtHead(ctx context.Context, tree objecttree.ObjectTree, reader crypto.PubKey, expectedHead string) (string, error) {
	storage, err := boundNativeCommitStorage(tree)
	if err != nil || ctx == nil || reader == nil {
		return "", ErrNativeCommitGuard
	}
	storage.acl.RLock()
	defer storage.acl.RUnlock()
	if err = ctx.Err(); err != nil {
		return "", err
	}
	if storage.acl.Head() == nil || storage.acl.AclState() == nil || !IsManagedReadPermission(storage.acl.AclState().Permissions(reader)) {
		return "", list.ErrInsufficientPermissions
	}
	if expectedHead != "" && storage.acl.Head().Id != expectedHead {
		return "", ErrNativeACLChanged
	}
	return storage.acl.Head().Id, nil
}

type managedSourceStructuralAccess uint8

const (
	managedSourceStructuralWriter managedSourceStructuralAccess = iota
	managedSourceStructuralReader
)

func (access managedSourceStructuralAccess) permits(p list.AclPermissions) bool {
	switch access {
	case managedSourceStructuralWriter:
		return p.CanWrite()
	case managedSourceStructuralReader:
		return IsManagedReadPermission(p)
	default:
		return false
	}
}

// Explicit read-only entry shares the original signed bootstrap, immutable
// actual Store scope, complete attached storage/frontier and historical writer
// proof. Its result cannot enter a prepared append. No caller chooses a role.
func CheckManagedSourceStructuralReadWitness(ctx context.Context, tree objecttree.ObjectTree,
	reader crypto.PubKey, witness ManagedSourceStructuralWitness) error {
	_, err := checkManagedSourceStructuralWitnessForAccess(ctx, tree, reader, witness, managedSourceStructuralReader)
	return err
}
