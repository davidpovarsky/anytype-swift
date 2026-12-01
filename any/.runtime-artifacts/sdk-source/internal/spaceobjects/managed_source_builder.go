package spaceobjects

import (
	"context"

	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
)

func sourceRootClass(raw *treechangeproto.RawTreeChangeWithId) bool {
	if raw == nil {
		return false
	}
	root, err := objecttree.UnmarshallRoot(raw)
	return err == nil && root.ChangeType == managedsource.ChangeType
}

// Other tree classes retain their original builder and historical ACL verifier.
func (s *Store) sourceAwareTreeBuilder(guards map[string]crdt.GuardedHandler) objecttree.BuildObjectTreeFunc {
	return func(storage objecttree.Storage, acl list.AclList) (objecttree.ObjectTree, error) {
		root, err := storage.Root(context.Background())
		if err != nil {
			return nil, err
		}
		header := root.RawTreeChangeWithId()
		if !sourceRootClass(header) {
			if len(guards) > 0 {
				return s.guardedTreeBuilder(guards)(storage, acl)
			}
			return objecttree.BuildObjectTree(storage, acl)
		}
		identity, err := managedsource.VerifyRoot(header)
		if err != nil {
			return nil, err
		}
		if identity.Scope.SpaceID != s.spaceId || s.app == nil || s.signKey == nil ||
			identity.Scope.NetworkID != s.app.NetworkId() || identity.Scope.AccountID != s.signKey.GetPublic().Account() {
			return nil, managedsource.ErrScope
		}
		validate := func(change *objecttree.Change, _ list.AclList) error {
			if change.Id == header.Id {
				return nil
			}
			if change.Identity == nil || change.Identity.Account() != identity.Scope.AccountID || change.IsDerived ||
				change.IsSnapshot || change.ReadKeyId != "" || change.SnapshotId != header.Id ||
				len(change.PreviousIds) == 0 || len(change.PreviousIds) > 32 || !managedsource.AllowedEnvelopeType(change.DataType) {
				return managedsource.ErrCorrupt
			}
			return object.ValidateManagedSourceNativePayload(identity.Scope.SpaceID, header.Id, change)
		}
		return commitguard.ManagedSourceBoundBuilder(validate,
			s.signKey.GetPublic().Account(), s.app.NetworkId(), s.spaceId)(storage, acl)
	}
}
