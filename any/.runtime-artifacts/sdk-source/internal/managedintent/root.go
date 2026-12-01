package managedintent

import (
	"bytes"
	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
)

// VerifyRoot checks the actual CID, signature, author and immutable root class.
// Binding is native-computed; no HTTP caller supplies signed bytes.
func VerifyRoot(raw *treechangeproto.RawTreeChangeWithId, binding Binding) (*treechangeproto.RootChange, error) {
	if raw == nil {
		return nil, ErrCorrupt
	}
	change, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), raw).Unmarshall(raw, true)
	if err != nil {
		return nil, err
	}
	envelope := &treechangeproto.RawTreeChange{}
	root := &treechangeproto.RootChange{}
	if envelope.UnmarshalVT(raw.RawChange) != nil || root.UnmarshalVT(envelope.Payload) != nil ||
		root.ChangeType != commitguard.ManagedDocumentChangeType || root.IsDerived || root.ParentId != "" ||
		root.SpaceId != binding.SpaceID || change.Identity == nil || change.Identity.Account() != binding.AccountID ||
		!bytes.Equal(root.ChangePayload, RootPayload(binding)) || root.Timestamp <= 0 {
		return nil, ErrCorrupt
	}
	if _, err := ReadMetadata(root.ChangePayload); err != nil {
		return nil, err
	}
	return root, nil
}
