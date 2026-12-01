package commitguard

import (
	"bytes"
	"context"

	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/commonspace/object/tree/treestorage"
	"github.com/anyproto/any-sync/commonspace/spacestorage"
	"github.com/anyproto/any-sync/util/cidutil"
	"github.com/anyproto/any-sync/util/crypto"
)

// StoreCurrentRoot validates the actual signed ordinary root and holds current
// writer authority through its real native storage transaction. It does not
// hold ACL while opening/building a tree, which would invert the tree->ACL
// order. attempted distinguishes a pre-storage refusal from an ambiguous I/O
// outcome; the caller must retain the known root ID after the latter.
func StoreCurrentRoot(ctx context.Context, storage spacestorage.SpaceStorage, acl list.AclList, author crypto.PubKey, payload treestorage.TreeStorageCreatePayload) (result objecttree.Storage, attempted bool, err error) {
	raw := payload.RootRawChange
	if ctx == nil || storage == nil || acl == nil || author == nil || raw == nil || len(payload.Heads) != 1 || payload.Heads[0] != raw.Id || len(payload.Changes) != 1 || payload.Changes[0] == nil || payload.Changes[0].Id != raw.Id || !bytes.Equal(payload.Changes[0].RawChange, raw.RawChange) {
		return nil, false, ErrNativeCommitGuard
	}
	id, err := cidutil.NewCidFromBytes(raw.RawChange)
	if err != nil || id != raw.Id {
		return nil, false, ErrNativeCommitGuard
	}
	root, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), raw).Unmarshall(raw, true)
	if err != nil {
		return nil, false, err
	}
	envelope := &treechangeproto.RawTreeChange{}
	if err := envelope.UnmarshalVT(raw.RawChange); err != nil {
		return nil, false, ErrNativeCommitGuard
	}
	info := &treechangeproto.RootChange{}
	if err := info.UnmarshalVT(envelope.Payload); err != nil {
		return nil, false, ErrNativeCommitGuard
	}
	if root.IsDerived || root.Identity == nil || !root.Identity.Equals(author) || info.SpaceId != storage.Id() || info.IsDerived || info.ParentId != "" {
		return nil, false, ErrNativeCommitGuard
	}
	acl.RLock()
	defer acl.RUnlock()
	if err := ctx.Err(); err != nil {
		return nil, false, err
	}
	if !acl.AclState().Permissions(author).CanWrite() {
		return nil, false, list.ErrInsufficientPermissions
	}
	if root.AclHeadId != acl.Head().Id {
		return nil, false, ErrNativeACLChanged
	}
	result, err = storage.CreateTreeStorage(ctx, payload)
	return result, true, err
}
