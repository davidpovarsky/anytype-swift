package commitguard

import (
	"context"

	"github.com/anyproto/any-sync-sdk/internal/managedintent"

	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
)

// ManagedDocumentChangeType is immutable and never applied to existing roots.
const ManagedDocumentChangeType = managedintent.ChangeType

func managedDocumentHeader(header *treechangeproto.RawTreeChangeWithId) bool {
	if header == nil {
		return false
	}
	signed, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), header).Unmarshall(header, true)
	if err != nil || signed.IsDerived {
		return false
	}
	envelope := &treechangeproto.RawTreeChange{}
	if envelope.UnmarshalVT(header.RawChange) != nil {
		return false
	}
	root := &treechangeproto.RootChange{}
	return root.UnmarshalVT(envelope.Payload) == nil && !root.IsDerived &&
		root.ParentId == "" && root.ChangeType == ManagedDocumentChangeType
}

// ManagedDocumentContext retains the ordinary single-use author, current ACL
// and durable-storage fence, with plaintext limited to the explicit root class.
func ManagedDocumentContext(ctx context.Context, tree objecttree.ObjectTree, author crypto.PubKey) (context.Context, *Guard, error) {
	storage, err := boundNativeCommitStorage(tree)
	if err != nil || !managedDocumentHeader(storage.header) {
		return nil, nil, ErrNativeCommitGuard
	}
	bound, guard, err := Context(ctx, tree, author)
	if err != nil {
		return nil, nil, err
	}
	guard.managedDocument = true
	mode, err := ObserveManagedDocumentMode(ctx, tree, author)
	if err != nil { return nil, nil, err }
	if mode.HasStructuralControls { return nil, nil, ErrManagedStructuralModeRequired }
	guard.managedLegacyParents = mode.NativeFrontier
	return bound, guard, nil
}

func managedDocumentChange(change *objecttree.Change) bool {
	return change.ReadKeyId == "" &&
		(change.DataType == "objects" || change.DataType == "editor_blocks" || change.DataType == ManagedAssetDataset)
}
