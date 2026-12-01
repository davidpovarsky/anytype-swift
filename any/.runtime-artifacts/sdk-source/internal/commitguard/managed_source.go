package commitguard

import (
	"context"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/util/crypto"
)

const ManagedSourceDocumentChangeType = managedsource.ChangeType

func ManagedSourceDocumentContext(ctx context.Context, tree objecttree.ObjectTree, author crypto.PubKey) (context.Context, *Guard, error) {
	storage, err := boundNativeCommitStorage(tree)
	if err != nil || author == nil {
		return nil, nil, ErrNativeCommitGuard
	}
	identity, err := managedsource.VerifyRoot(storage.header)
	if err != nil || identity.Scope.AccountID != author.Account() {
		return nil, nil, ErrNativeCommitGuard
	}
	bound, guard, err := Context(ctx, tree, author)
	if err != nil {
		return nil, nil, err
	}
	guard.managedSource = true
	return bound, guard, nil
}
