package managedsource

import (
	"bytes"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
)

// The source asset lane uses the original native 4 MiB binary asset tier.
// Codec metadata/frame overhead and the signed native envelope have separate
// bounded allowances. Immutable source intent journal bounds remain unchanged.
const MaxAssetPayloadBytes = (4 << 20) + (16 << 10)
const MaxAssetEnvelopeBytes = MaxAssetPayloadBytes + (4 << 10)

// VerifyRoot establishes deterministic identity only. The derived root is unsigned.
func VerifyRoot(raw *treechangeproto.RawTreeChangeWithId) (Identity, error) {
	if raw == nil || raw.Id == "" || len(raw.RawChange) == 0 || len(raw.RawChange) > MaxRootBytes+4096 {
		return Identity{}, ErrCorrupt
	}
	root, err := objecttree.UnmarshallRoot(raw)
	if err != nil || !root.IsDerived || root.ParentId != "" || root.ChangeType != ChangeType {
		return Identity{}, ErrCorrupt
	}
	id, err := ParseRootPayload(root.ChangePayload)
	if err != nil || root.SpaceId != id.Scope.SpaceID {
		return Identity{}, ErrScope
	}
	expected, err := objecttree.DeriveObjectTreeRoot(objecttree.ObjectTreeDerivePayload{
		SpaceId: id.Scope.SpaceID, ChangeType: ChangeType, ChangePayload: root.ChangePayload, IsEncrypted: false,
	}, nil)
	if err != nil || expected.Id != raw.Id || !bytes.Equal(expected.RawChange, raw.RawChange) {
		return Identity{}, ErrCorrupt
	}
	return id, nil
}
func AllowedDataset(dataset string) bool {
	return dataset == "objects" || dataset == "editor_blocks" || dataset == "managed_document_assets"
}

// VerifyEnvelope keeps the original signature parser. Historical ACL remains native.
func VerifyEnvelope(header, raw *treechangeproto.RawTreeChangeWithId) (Identity, *objecttree.Change, error) {
	id, err := VerifyRoot(header)
	if err != nil {
		return Identity{}, nil, err
	}
	if raw == nil || len(raw.RawChange) == 0 || len(raw.RawChange) > MaxAssetEnvelopeBytes {
		return Identity{}, nil, ErrCorrupt
	}
	full, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), header).Unmarshall(raw, true)
	if err != nil {
		return Identity{}, nil, err
	}
	if full.DataType != "managed_document_assets" && len(raw.RawChange) > MaxEntryBytes {
		return Identity{}, nil, ErrCorrupt
	}
	if full.Identity == nil || full.Identity.Account() != id.Scope.AccountID || full.IsDerived || full.IsSnapshot ||
		full.ReadKeyId != "" || full.SnapshotId != header.Id || len(full.PreviousIds) == 0 || len(full.PreviousIds) > 32 ||
		!AllowedEnvelopeType(full.DataType) {
		return Identity{}, nil, ErrCorrupt
	}
	return id, full, nil
}

func NativeRoot(id Identity) (*treechangeproto.RawTreeChangeWithId, error) {
	payload, err := RootPayload(id)
	if err != nil {
		return nil, err
	}
	return objecttree.DeriveObjectTreeRoot(objecttree.ObjectTreeDerivePayload{SpaceId: id.Scope.SpaceID, ChangeType: ChangeType, ChangePayload: payload, IsEncrypted: false}, nil)
}
