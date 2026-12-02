package object

import (
	"bytes"
	"context"
	"errors"
	"fmt"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
)

// Recognizing a verified control record is not enabling structural editing.
// This path only prevents an otherwise valid signed record from being fed to
// the ordinary CRDT dataset dispatcher. It creates no editor projection.
var ErrStructuralActivationReplay = errors.New("object: structural activation replay refused")

// Only the constructor's synchronous native callback may observe an unbound
// Object. The explicit tree must still match the real Controller object and
// the signed root/Space/storage checks performed by native history capture.
// No temporary o.tree assignment, caller capability or private StoreID is used.
func (o *Object) structuralReplayOwnsTreeLocked(tree objecttree.ObjectTree) bool {
	return o != nil && tree != nil && o.ctrl != nil && tree.Id() == o.ctrl.ObjectId() &&
		(tree == o.tree || (o.tree == nil && o.buildingTree))
}

// Caller holds tree.Lock. A true return means this signed DataType was handled;
// an error halts replay without allowing its AddSeq to pass an uncommitted row.
// Historical author and ACL-at-record are verified by native capture. Neither
// o.signKey, current local writer authority nor an originating private journal
// is needed for remote/read-only/cold replay.
func (o *Object) replayStructuralActivationRecordLocked(ctx context.Context,
	tree objecttree.ObjectTree, item *replayItem) (bool, error) {
	if item == nil || item.dataType != migrationintent.StructuralActivationDataset { return false, nil }
	if ctx == nil || !o.structuralReplayOwnsTreeLocked(tree) || o.closed || o.deleted ||
		!structuralHistoryID(item.changeId) || item.orderId == "" || item.addSeq == 0 ||
		len(item.raw) == 0 || len(item.raw) > migrationintent.StructuralActivationPayloadBytes {
		return true, ErrStructuralActivationReplay
	}
	if err := ctx.Err(); err != nil { return true, err }
    sourceACLHead,sourceACLErr:=o.structuralSourceReaderFenceLocked(ctx,tree,"")
    if sourceACLErr!=nil{return true,sourceACLErr}
	verified, err := o.verifyStructuralActivationPrefixAtTreeLocked(ctx, tree, item.changeId,
		DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits())
	if err != nil { return true, errors.Join(ErrStructuralActivationReplay, err) }
	var native *StructuralHistoryRecord
	for i := range verified.history.Records {
		row := &verified.history.Records[i]
		if row.Node.ChangeID == item.changeId { native = row; break }
	}
	// Rejoin the actual buffered replay item to the independently verified
	// native encrypted envelope and its decrypted payload; do not trust just
	// the DataType or the manifest's self-reported account.
	if native == nil || native.Root || native.DerivedRoot ||
		native.Node.DataType != migrationintent.StructuralActivationDataset ||
		native.Node.Creator != verified.manifest.AccountID ||
		native.LocalVersion != crdt.VersionId(item.orderId) || native.AddSeq != item.addSeq ||
		native.Timestamp != item.timestamp || !bytes.Equal(native.Decrypted, item.raw) ||
		!structuralHistorySameSet(native.Node.Parents, verified.manifest.NativeParents) {
		return true, ErrStructuralActivationReplay
	}
	record := crdt.StructuralActivationReplayRecord{
		Contract: crdt.StructuralActivationReplayContract,
		SpaceID: o.spaceId, ObjectID: tree.Id(), AuthorAccountID: native.Node.Creator,
		ChangeID: item.changeId, OperationID: verified.manifest.OperationID,
		SeedSHA256: verified.manifest.SeedSHA256, RawSHA256: native.Node.RawSHA256,
		PayloadSHA256: native.Node.PayloadSHA256,
		NativeParents: append([]string(nil), verified.manifest.NativeParents...),
		CoveredInputIDs: append([]string(nil), verified.manifest.CoveredInputIDs...),
		Payload: bytes.Clone(native.Decrypted),
	}
	// Everything above is read/verification. The private observation and
	// existing replay watermark are the only effects, in one owned WriteTx.
	observed, err := o.ctrl.CommitStructuralActivationReplay(ctx, record, item.addSeq)
	if err != nil { return true, err }
	if observed == nil || observed.ProjectionQualified ||
		observed.Record.ChangeID != item.changeId || observed.Record.SeedSHA256 != record.SeedSHA256 ||
		observed.Record.PayloadSHA256 != record.PayloadSHA256 || observed.MaxAddSeq < item.addSeq {
		return true, ErrStructuralActivationReplay
	}
	if err := ctx.Err(); err != nil { return true, err }
	if !o.structuralReplayOwnsTreeLocked(tree) || o.closed || o.deleted ||
		!structuralHistorySameSet(verified.history.Frontier, tree.Heads()) {
		return true, ErrStructuralActivationReplay
	}
    if _,sourceACLErr=o.structuralSourceReaderFenceLocked(ctx,tree,sourceACLHead);sourceACLErr!=nil{return true,sourceACLErr}
	return true, nil
}

func structuralActivationReplayError(changeID string, err error) error {
	return fmt.Errorf("object: structural activation replay %s: %w", changeID, err)
}
