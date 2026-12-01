package object

import (
	"context"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync-sdk/space"
)

func (o *Object) managedAssetClass() bool {
	if o.tree == nil {
		return false
	}
	class := o.tree.ChangeInfo().ChangeType
	return class == commitguard.ManagedDocumentChangeType || class == managedsource.ChangeType
}

// nil proof map means the unchanged original signed-root lane. Source roots
// require their own signed bootstrap and actual current owner authority.
func (o *Object) managedSourceAssetProofsLocked(ctx context.Context) (map[string]string, error) {
	if o.tree == nil {
		return nil, space.ErrUnsupported
	}
	if o.tree.ChangeInfo().ChangeType == commitguard.ManagedDocumentChangeType {
		return nil, nil
	}
	if o.tree.ChangeInfo().ChangeType != managedsource.ChangeType {
		return nil, space.ErrUnsupported
	}
	identity, err := managedsource.VerifyRoot(o.tree.Header())
	if err != nil {
		return nil, err
	}
	snapshot, err := o.captureManagedSourceLocked(ctx, identity)
	if err != nil {
		return nil, err
	}
	if !snapshot.HasBootstrap || len(snapshot.PendingOperations) > 0 {
		return nil, managedsource.ErrUnknown
	}
	return snapshot.AssetProofs, nil
}
func managedSourceAssetFingerprint(identity managedsource.Identity, objectID, id string, metadata []byte, content *anyenc.Value) (string, error) {
	record, err := parseManagedAsset(metadata, content, id, identity.Scope.SpaceID, objectID, identity.Scope.AccountID, true)
	if err != nil {
		return "", err
	}
	// Include the exact opaque native metadata bytes and verify actual content
	// before using its digest; metadata fields cannot be silently discarded.
	return managedsource.Hash(managedsource.Contract+"/asset-proof", identity.Digest, objectID, id, string(metadata), record.Ref.SHA256), nil
}
func managedSourceAssetChange(identity managedsource.Identity, objectID string, change crdt.Change) (string, string, error) {
	if change.Dataset != commitguard.ManagedAssetDataset || len(change.Records) != 1 {
		return "", "", managedsource.ErrCorrupt
	}
	record := change.Records[0]
	if !record.Upsert || len(record.Ops) != 1 {
		return "", "", managedsource.ErrCorrupt
	}
	op := record.Ops[0]
	if op.Type != crdt.OpSet || op.Payload == nil {
		return "", "", managedsource.ErrCorrupt
	}
	var metadata []byte
	var content *anyenc.Value
	switch change.DataVersion {
	case managedAssetVersionV1:
		if len(op.Path) != 1 || op.Path[0] != managedAssetField || op.Payload.Type() != anyenc.TypeString {
			return "", "", managedsource.ErrCorrupt
		}
		metadata = op.Payload.GetStringBytes()
	case managedAssetVersion:
		if len(op.Path) != 0 || op.Payload.GetObject() == nil || op.Payload.GetObject().Len() != 2 ||
			op.Payload.Get(managedAssetField) == nil || op.Payload.Get(managedAssetField).Type() != anyenc.TypeString ||
			op.Payload.Get(managedAssetContentField) == nil {
			return "", "", managedsource.ErrCorrupt
		}
		metadata = op.Payload.GetStringBytes(managedAssetField)
		content = op.Payload.Get(managedAssetContentField)
	default:
		return "", "", managedsource.ErrCorrupt
	}
	fingerprint, err := managedSourceAssetFingerprint(identity, objectID, record.Id, metadata, content)
	return record.Id, fingerprint, err
}
func (o *Object) checkManagedSourceAssetRowLocked(proofs map[string]string, row *anyenc.Value) error {
	if proofs == nil {
		return nil
	}
	if row == nil {
		return space.ErrManagedAssetInvalid
	}
	identity, err := managedsource.VerifyRoot(o.tree.Header())
	if err != nil {
		return err
	}
	id := row.GetString(crdt.IdField)
	fingerprint, err := managedSourceAssetFingerprint(identity, o.tree.Id(), id, row.GetStringBytes(managedAssetField), row.Get(managedAssetContentField))
	if err != nil {
		return err
	}
	if expected := proofs[id]; expected == "" || expected != fingerprint {
		return managedsource.ErrUnknown
	}
	return nil
}
