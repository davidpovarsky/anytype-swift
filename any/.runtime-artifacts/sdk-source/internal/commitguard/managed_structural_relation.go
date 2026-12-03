package commitguard

import (
	"bytes"
	"context"
	"errors"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
)

// Closed relation admission. No generic managed constructor or asset mode
// accepts objects because this constructor exists. Object owns the exact
// original properties payload and ordered-definition/current-row preflight.
func CheckManagedStructuralRelationPayload(ctx context.Context, tree objecttree.ObjectTree, author crypto.PubKey,
	raw *treechangeproto.RawTreeChangeWithId, payload []byte, timestamp int64) error {
	storage, err := boundNativeCommitStorage(tree)
	if ctx == nil || err != nil || author == nil {
		return ErrNativeCommitGuard
	}
	identity, err := InspectManagedStructuralCreationRoot(storage.header)
	if err != nil {
		return err
	}
	if _, err = managedStructuralEnvelope(storage.header, author, raw, managedStructuralPrepared{relation: true, identity: identity, dataset: "objects", timestamp: timestamp, payload: payload}); err != nil {
		return err
	}
	return CheckCurrentWrite(ctx, tree, author)
}

func ManagedStructuralRelationPreparedContext(ctx context.Context, tree objecttree.ObjectTree, author crypto.PubKey,
	raw *treechangeproto.RawTreeChangeWithId, payload []byte, timestamp int64) (context.Context, *Guard, error) {
	if err := CheckManagedStructuralRelationPayload(ctx, tree, author, raw, payload, timestamp); err != nil {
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
	expected := managedStructuralPrepared{relation: true, identity: identity, dataset: "objects", timestamp: timestamp, payload: bytes.Clone(payload)}
	change, err := managedStructuralEnvelope(guard.storage.header, author, raw, expected)
	if err != nil || !sameHeads(change.PreviousIds, tree.Heads()) {
		return nil, nil, errors.Join(ErrNativeCommitGuard, err)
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
	guard.preparedRaw = ownedManagedSourceRaw(raw)
	guard.managedStructural = &expected
	return appendCtx, guard, nil
}

func CheckManagedSourceStructuralRelationPayload(ctx context.Context, tree objecttree.ObjectTree, author crypto.PubKey,
	witness ManagedSourceStructuralWitness, raw *treechangeproto.RawTreeChangeWithId, payload []byte, timestamp int64) error {
	source, err := checkManagedSourceStructuralWitness(ctx, tree, author, witness)
	if err != nil {
		return err
	}
	if _, err = managedStructuralEnvelope(tree.Header(), author, raw, managedStructuralPrepared{relation: true, source: source, dataset: "objects", timestamp: timestamp, payload: payload}); err != nil {
		return err
	}
	return CheckCurrentWrite(ctx, tree, author)
}

func ManagedSourceStructuralRelationPreparedContext(ctx context.Context, tree objecttree.ObjectTree, author crypto.PubKey,
	witness ManagedSourceStructuralWitness, raw *treechangeproto.RawTreeChangeWithId, payload []byte, timestamp int64) (context.Context, *Guard, error) {
	source, err := checkManagedSourceStructuralWitness(ctx, tree, author, witness)
	if err != nil {
		return nil, nil, err
	}
	expected := managedStructuralPrepared{relation: true, source: source, dataset: "objects", timestamp: timestamp, payload: bytes.Clone(payload)}
	change, err := managedStructuralEnvelope(tree.Header(), author, raw, expected)
	if err != nil || !sameHeads(change.PreviousIds, source.frontier) {
		return nil, nil, errors.Join(ErrNativeCommitGuard, err)
	}
	if err = source.checkAppendCapacity(len(raw.RawChange)); err != nil {
		return nil, nil, err
	}
	appendCtx, guard, err := Context(ctx, tree, author)
	if err != nil {
		return nil, nil, err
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
	guard.preparedRaw = ownedManagedSourceRaw(raw)
	guard.managedStructural = &expected
	return appendCtx, guard, nil
}
