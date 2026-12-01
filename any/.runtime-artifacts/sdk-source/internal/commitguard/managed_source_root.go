package commitguard

import (
	"bytes"
	"context"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treestorage"
	"github.com/anyproto/any-sync/commonspace/spacestorage"
	"github.com/anyproto/any-sync/util/crypto"
)

// The unsigned root establishes no writer proof. This only fences its native storage.
func StoreCurrentSourceRoot(ctx context.Context, storage spacestorage.SpaceStorage, acl list.AclList,
	author crypto.PubKey, payload treestorage.TreeStorageCreatePayload) (objecttree.Storage, bool, error) {
	raw := payload.RootRawChange
	if ctx == nil || storage == nil || acl == nil || author == nil || raw == nil || len(payload.Heads) != 1 ||
		payload.Heads[0] != raw.Id || len(payload.Changes) != 1 || payload.Changes[0] == nil ||
		payload.Changes[0].Id != raw.Id || !bytes.Equal(payload.Changes[0].RawChange, raw.RawChange) {
		return nil, false, ErrNativeCommitGuard
	}
	identity, err := managedsource.VerifyRoot(raw)
	if err != nil || identity.Scope.SpaceID != storage.Id() || identity.Scope.AccountID != author.Account() {
		return nil, false, ErrNativeCommitGuard
	}
	acl.RLock()
	defer acl.RUnlock()
	if err = ctx.Err(); err != nil {
		return nil, false, err
	}
	if !acl.AclState().Permissions(author).CanWrite() {
		return nil, false, list.ErrInsufficientPermissions
	}
	tree, err := storage.CreateTreeStorage(ctx, payload)
	return tree, true, err
}
