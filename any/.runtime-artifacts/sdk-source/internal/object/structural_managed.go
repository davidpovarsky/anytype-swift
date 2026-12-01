package object

import (
	"context"
	"errors"

	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
)

// This foundation admits creation-v2 only. A source-derived or legacy managed
// root is an explicit unavailable result, never an encrypted/plaintext fallback.
// Source-v1 requires its complete signed bootstrap and typed history extension.
var ErrManagedStructuralUnavailable = errors.New("object: verified managed structural identity unavailable")

// structuralNativeEncrypted derives the mode solely from the actual immutable
// root and original canonical identity parser. No caller-supplied boolean or
// DTO grants authority. The old encrypted branch remains unchanged.
func (o *Object) structuralNativeEncrypted(tree objecttree.ObjectTree) (bool, error) {
	if o == nil || tree == nil || tree.Header() == nil || tree.Header().Id != tree.Id() {
		return false, ErrManagedStructuralUnavailable
	}
	if o.plaintextSpecFor(tree) == nil {
		return true, nil
	}
	info := tree.ChangeInfo()
	if info == nil || info.ChangeType != commitguard.ManagedDocumentChangeType {
		return false, ErrManagedStructuralUnavailable
	}
	identity, err := commitguard.InspectManagedStructuralCreationRoot(tree.Header())
	if err != nil || identity.SpaceID != o.spaceId {
		return false, errors.Join(ErrManagedStructuralUnavailable, err)
	}
	return false, nil
}

func (o *Object) structuralEnvelopeEncodingMatches(tree objecttree.ObjectTree, change *objecttree.Change) bool {
	encrypted, err := o.structuralNativeEncrypted(tree)
	return err == nil && change != nil && ((encrypted && change.ReadKeyId != "") || (!encrypted && change.ReadKeyId == ""))
}

func (o *Object) structuralCheckPreparedPayload(ctx context.Context, tree objecttree.ObjectTree,
	author crypto.PubKey, raw *treechangeproto.RawTreeChangeWithId, payload []byte, dataset string, timestamp int64) error {
	encrypted, err := o.structuralNativeEncrypted(tree)
	if err != nil {
		return err
	}
	if encrypted {
		return commitguard.CheckPreparedPayload(ctx, tree, author, raw, payload, dataset, timestamp)
	}
	if err = commitguard.CheckManagedStructuralPayload(ctx, tree, author, raw, payload, dataset, timestamp); err != nil {
		return err
	}
	change, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), tree.Header()).Unmarshall(raw, true)
	if err != nil {
		return err
	}
	_, err = InspectManagedStructuralPayload(o.spaceId, tree.Id(), change)
	return err
}

// The original callers first match their complete immutable native journal
// entry to the intended payload. This private wrapper then repeats typed
// grammar admission before constructing the exact one-use storage guard.
func (o *Object) structuralPreparedContext(ctx context.Context, tree objecttree.ObjectTree,
	author crypto.PubKey, raw *treechangeproto.RawTreeChangeWithId) (context.Context, *commitguard.Guard, error) {
	encrypted, err := o.structuralNativeEncrypted(tree)
	if err != nil {
		return nil, nil, err
	}
	if encrypted {
		return commitguard.PreparedContext(ctx, tree, author, raw)
	}
	change, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), tree.Header()).Unmarshall(raw, true)
	if err != nil {
		return nil, nil, err
	}
	if _, err = InspectManagedStructuralPayload(o.spaceId, tree.Id(), change); err != nil {
		return nil, nil, err
	}
	return commitguard.ManagedStructuralPreparedContext(ctx, tree, author, raw,
		change.Data, change.DataType, change.Timestamp)
}

// Every managed ancestor retains the original full signature, historical ACL,
// parent, byte and codec checks in CaptureStructuralHistory. This additional
// closed payload check prevents another plaintext dataset/header from becoming
// an apparently transparent structural node. Large assets still hit the
// unchanged native history caps; they are never skipped or silently flattened.
func structuralManagedHistoryPayload(spaceID, objectID string, native *objecttree.Change,
	decoded crdt.Change, decodeError error) error {
	switch native.DataType {
	case migrationintent.StructuralActivationDataset, structural.EditorEpochNativeDataType,
		structural.EditorLifecycleNativeDataType:
		_, err := InspectManagedStructuralPayload(spaceID, objectID, native)
		return err
	case "objects", "editor_blocks", commitguard.ManagedAssetDataset:
		if decodeError != nil || decoded.Dataset != native.DataType || decoded.DataVersion == "" ||
			decoded.Local || decoded.Injected || len(decoded.Records) == 0 {
			return errors.Join(ErrStructuralHistory, decodeError)
		}
		if native.DataType == commitguard.ManagedAssetDataset {
			if len(decoded.Records) != 1 {
				return ErrStructuralHistory
			}
			decoded.SpaceId, decoded.ObjectId = spaceID, objectID
			decoded.Creator = native.Identity.Account()
			// Reuse the actual immutable managed asset metadata/body/hash parser.
			return (managedAssetHandler{}).BeforeCreate(&crdt.ChangeCtx{Change: &decoded}, &decoded.Records[0], nil)
		}
		return nil
	default:
		return ErrStructuralHistory
	}
}
