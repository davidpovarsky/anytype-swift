package object

import (
	"bytes"
	"context"
	"errors"
	"fmt"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
)

var ErrStructuralEditorReplay = errors.New("object: protected editor lifecycle replay refused")
var ErrStructuralEditorPreparedRoute = errors.New("object: editor lifecycle requires its prepared native route")

// LocalWrite/LocalSet/InjectedSet/ApplyDecoded cannot use the new control or
// group grammar as an ordinary per-op handler path. The prepared native route
// supplies one signed envelope and the replay path below supplies its whole
// guarded semantic effect. This is not a caller-set bypass/capability bit.
func structuralEditorRejectGeneric(change crdt.Change) error {
	if change.Dataset==StructuralEditorEpochDataset ||
		change.DataVersion==StructuralEditorEpochContract ||
		change.DataVersion==structural.EditorLifecycleDataVersion || change.DataVersion==structural.TorahQuoteDataVersion ||
        change.Dataset==structural.TorahQuoteNativeDataType {
		return ErrStructuralEditorPreparedRoute
	}
	return nil
}

func structuralEditorReplayItemMatches(item *replayItem,native *StructuralHistoryRecord) bool {
	return item!=nil && native!=nil && !native.Root && !native.DerivedRoot &&
		native.Node.ChangeID==item.changeId && native.Node.DataType==item.dataType &&
		native.LocalVersion==crdt.VersionId(item.orderId) && native.AddSeq==item.addSeq &&
		native.Timestamp==item.timestamp && native.Node.Creator!="" &&
		native.Node.PayloadSHA256==structuralHistoryDigest(item.raw) &&
		bytes.Equal(native.Decrypted,item.raw)
}

func (o *Object) structuralEditorCommitReplayLocked(ctx context.Context,
	position crdt.StructuralProjectionPosition,change crdt.Change,batch crdt.StructuralProjectionBatch) (
	*crdt.StructuralProjectionSnapshot,error) {
	// A native iterator must supply the next unacknowledged item. A surviving
	// private cache (including a prior read) is never an alternative watermark.
	if change.AddSeq<=position.AddSeq { return nil,crdt.ErrStructuralProjectionStale }
	expectedAddSeq, err := o.ctrl.NativeReplayMetadataAddSeq(change.ChangeId, change.AddSeq)
	if err != nil { return nil, err }
	commit:=o.ctrl.CommitEditorLifecycleProjectionReplay
    if change.DataVersion==structural.TorahQuoteDataVersion {commit=o.ctrl.CommitTorahQuoteProjectionReplay}
    snapshot,err:=commit(ctx,position,change,"",batch)
	if errors.Is(err,crdt.ErrStructuralProjectionStale) && o.ctrl.StructuralProjectionPosition()==position {
		before,readErr:=o.ctrl.ReadEditorLifecycleProjection(ctx)
		if readErr!=nil { return nil,readErr }
		if before==nil || before.SHA256=="" { return nil,crdt.ErrStructuralProjectionCorrupt }
		snapshot,err=commit(ctx,position,change,before.SHA256,batch)
	}
	if err!=nil { return nil,err }
	now:=o.ctrl.StructuralProjectionPosition()
	if now.AddSeq!=expectedAddSeq || now.ApplySeq<position.ApplySeq ||
		!structuralEditorStoredBatchMatches(snapshot,batch,now) {
		return nil,crdt.ErrStructuralProjectionCorrupt
	}
	return snapshot,nil
}

// Called only by the actual native iterator while its tree is held. A control
// and each NEW v2 group are recognized from fixed signed DataTypes BEFORE
// ordinary decode. The independently bounded full capture joins DataType,
// Dataset, v2 grammar, exact epoch, CID, signature, historical ACL and payload.
// A decoded v2 body under another header is a typed refusal, never a route.
// No local signer/current writer/private originating Store or journal is used.
// Read-only, another authorized account and constructor prebind replay share
// this historical authority path.
func (o *Object) replayStructuralEditorLocked(ctx context.Context,tree objecttree.ObjectTree,
	item *replayItem,decoded *crdt.Change) (bool,error) {
	if item==nil { return false,nil }
	control:=item.dataType==StructuralEditorEpochDataset
	quote:=item.dataType==structural.TorahQuoteNativeDataType
	group:=item.dataType==structural.EditorLifecycleNativeDataType || quote
	wrongHeader:=decoded!=nil && ((decoded.DataVersion==structural.EditorLifecycleDataVersion && item.dataType!=structural.EditorLifecycleNativeDataType) ||
        (decoded.DataVersion==structural.TorahQuoteDataVersion && !quote))
	if wrongHeader { return true,ErrStructuralEditorReplay }
	if !control && !group { return false,nil }
	if ctx==nil || !o.structuralReplayOwnsTreeLocked(tree) || o.closed || o.deleted ||
		!structuralHistoryID(item.changeId) || item.orderId=="" || item.addSeq==0 ||
		len(item.raw)==0 || len(item.raw)>DefaultStructuralHistoryLimits().RawChangeBytes {
		return true,ErrStructuralEditorReplay
	}
	if err:=ctx.Err();err!=nil { return true,err }
	epochCID:=""
	if control { epochCID=item.changeId }
    sourceACLHead,sourceACLErr:=o.structuralSourceReaderFenceLocked(ctx,tree,"")
    if sourceACLErr!=nil{return true,sourceACLErr}
	epoch,err:=o.verifyStructuralEditorEpochAtTreeLocked(ctx,tree,epochCID,
		DefaultStructuralHistoryLimits(),crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil { return true,errors.Join(ErrStructuralEditorReplay,err) }
	var native *StructuralHistoryRecord
	for i:=range epoch.prefix.history.Records {
		row:=&epoch.prefix.history.Records[i]
		if row.Node.ChangeID==item.changeId { native=row;break }
	}
	if !structuralEditorReplayItemMatches(item,native) { return true,ErrStructuralEditorReplay }
	if control && (native.Node.Creator!=epoch.manifest.AccountID || native.Node.Editor!=nil) {
		return true,ErrStructuralEditorReplay
	}
	if group && (native.Node.Editor==nil ||
		((!quote && native.Node.Editor.DataVersion!=structural.EditorLifecycleDataVersion) ||
         (quote && native.Node.Editor.DataVersion!=structural.TorahQuoteDataVersion))) {
		return true,ErrStructuralEditorReplay
	}
	var batch crdt.StructuralProjectionBatch
    if torahQuoteHasNodes(epoch.nodes) {
        _,_,batch,err=torahQuoteVerifiedBatch(ctx,epoch,crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
    } else { _,batch,err=structuralEditorVerifiedBatch(epoch,crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits()) }
	if err!=nil { return true,errors.Join(ErrStructuralEditorReplay,err) }
	// Only these actual native header fields enter the DATA commit. The full
	// group was decoded/checked by the fixed complete-window fold, not by this
	// header or by an ordinary per-operation handler.
	version:=StructuralEditorEpochContract
	if group { version=structural.EditorLifecycleDataVersion };if quote {version=structural.TorahQuoteDataVersion}
	dataset:=StructuralEditorEpochDataset
	if group { dataset="editor_blocks" }
	change:=crdt.Change{
		SpaceId:o.spaceId,ObjectId:tree.Id(),Dataset:dataset,DataVersion:version,
		ChangeId:item.changeId,Creator:native.Node.Creator,ACLHeadId:native.Node.ACLHeadID,
		PrevIds:append([]string(nil),native.Node.Parents...),VersionId:native.LocalVersion,
		AddSeq:item.addSeq,Timestamp:item.timestamp,
	}
	position:=o.ctrl.StructuralProjectionPosition()
	if _,err=o.structuralEditorCommitReplayLocked(ctx,position,change,batch);err!=nil { return true,err }
	if err=ctx.Err();err!=nil { return true,err }
	if !o.structuralReplayOwnsTreeLocked(tree) || o.closed || o.deleted ||
		!structuralHistorySameSet(epoch.prefix.history.Frontier,tree.Heads()) {
		return true,ErrStructuralEditorReplay
	}
	// A permanent delete may make the final view unavailable. Its complete
	// authenticated tombstone/conflict fold still commits; only a current-view
	// read refuses that unavailable content. A conflicted group is retained
	// raw history, never a partial set of ordinary row mutations.
    if _,sourceACLErr=o.structuralSourceReaderFenceLocked(ctx,tree,sourceACLHead);sourceACLErr!=nil{return true,sourceACLErr}
	return true,nil
}

func structuralEditorReplayError(changeID string,err error) error {
	return fmt.Errorf("object: protected editor replay %s: %w",changeID,err)
}
