package commitguard

import (
	"bytes"
	"context"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
)

// This exact prepared asset mode is unavailable through the old structural,
// generic managed-document and legacy attach constructors. Object supplies the
// original canonical asset parser and full causal preflight before this guard.
func CheckManagedStructuralAssetPayload(ctx context.Context, tree objecttree.ObjectTree, author crypto.PubKey,
	raw *treechangeproto.RawTreeChangeWithId, payload []byte, timestamp int64) error {
	storage, err := boundNativeCommitStorage(tree)
	if ctx == nil || err != nil || author == nil {
		return ErrNativeCommitGuard
	}
	identity, err := InspectManagedStructuralCreationRoot(storage.header)
	if err != nil {
		return err
	}
	if _, err = managedStructuralEnvelope(storage.header, author, raw, managedStructuralPrepared{asset: true, identity: identity, dataset: ManagedAssetDataset, timestamp: timestamp, payload: payload}); err != nil {
		return err
	}
	return CheckCurrentWrite(ctx, tree, author)
}
func ManagedStructuralAssetPreparedContext(ctx context.Context, tree objecttree.ObjectTree, author crypto.PubKey,
	raw *treechangeproto.RawTreeChangeWithId, payload []byte, timestamp int64) (context.Context, *Guard, error) {
	if err := CheckManagedStructuralAssetPayload(ctx, tree, author, raw, payload, timestamp); err != nil {
		return nil, nil, err
	}
	appendCtx, guard, err := Context(ctx, tree, author)
	if err != nil {
		return nil, nil, err
	}
	identity, err := InspectManagedStructuralCreationRoot(guard.storage.header)
	if err != nil {
		return nil, nil, err
	}
	expected := managedStructuralPrepared{asset: true, identity: identity, dataset: ManagedAssetDataset, timestamp: timestamp, payload: bytes.Clone(payload)}
	change, err := managedStructuralEnvelope(guard.storage.header, author, raw, expected)
	if err != nil {
		return nil, nil, err
	}
	if !sameHeads(change.PreviousIds, tree.Heads()) {
		return nil, nil, ErrNativeCommitGuard
	}
	guard.storage.acl.RLock()
	head := guard.storage.acl.Head()
	current := head != nil && change.AclHeadId == head.Id && guard.storage.acl.AclState().Permissions(author).CanWrite()
	guard.storage.acl.RUnlock()
	if !current {
		return nil, nil, ErrNativeACLChanged
	}
	if err = CheckCurrentWrite(ctx, tree, author); err != nil {
		return nil, nil, err
	}
	guard.preparedRaw = &treechangeproto.RawTreeChangeWithId{Id: raw.Id, RawChange: bytes.Clone(raw.RawChange)}
	guard.managedStructural = &expected
	return appendCtx, guard, nil
}
func CheckManagedSourceStructuralAssetPayload(ctx context.Context, tree objecttree.ObjectTree, author crypto.PubKey,
	witness ManagedSourceStructuralWitness, raw *treechangeproto.RawTreeChangeWithId, payload []byte, timestamp int64) error {
	return checkManagedSourceStructuralPayload(ctx, tree, author, witness, raw, payload, ManagedAssetDataset, timestamp, true)
}
func ManagedSourceStructuralAssetPreparedContext(ctx context.Context, tree objecttree.ObjectTree, author crypto.PubKey,
	witness ManagedSourceStructuralWitness, raw *treechangeproto.RawTreeChangeWithId, payload []byte, timestamp int64) (context.Context, *Guard, error) {
	return managedSourceStructuralPreparedContext(ctx, tree, author, witness, raw, payload, ManagedAssetDataset, timestamp, true)
}
