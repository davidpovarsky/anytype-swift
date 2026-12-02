package object

import (
	"context"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

const StructuralEditorDiscoveryContract = "pinkha-structural-editor-native-discovery-v1"

type StructuralEditorDiscovery struct {
	Contract string
	Scope structural.Scope
	EpochAbsent bool
	HistorySHA256 string
	NativeFrontier []string
	Read *StructuralEditorProjectionRead
	CurrentSignedFrontierVerified bool
	CurrentWriterLeaseGranted bool
}

// One genuine Object lock covers absence/discovery and the original complete
// verifier/fold/atomic-publication path. No earlier unlocked observation is
// treated as current. Limits, replay readiness and competing-epoch refusal are
// the same as the existing explicit-epoch current reader.
func (o *Object) DiscoverStructuralEditorProjection(ctx context.Context,
	historyLimits StructuralHistoryLimits, seedLimits crdt.StructuralSeedLimits,
	limits structural.Limits) (*StructuralEditorDiscovery,error) {
	if ctx==nil || o==nil || o.tree==nil || !historyLimits.valid() ||
		!seedLimits.Valid() || !structuralSeedCellLimits(limits) {
		return nil,ErrStructuralEditorEpoch
	}
	tree:=o.tree;tree.Lock();defer tree.Unlock()
	if !o.structuralReplayOwnsTreeLocked(tree) || o.closed || o.deleted { return nil,ErrStructuralEditorEpoch }
	if err:=o.GuardReadyLocked(ctx);err!=nil { return nil,err }
    sourceACLHead,sourceACLErr:=o.structuralSourceReaderFenceLocked(ctx,tree,"")
    if sourceACLErr!=nil{return nil,sourceACLErr}
	history,err:=o.captureStructuralHistoryLocked(ctx,tree,tree.Id(),historyLimits)
	if err!=nil { return nil,err }
	epochs:=0
	for _,record:=range history.Records {
		if record.Node.DataType==StructuralEditorEpochDataset { epochs++ }
	}
	if epochs>1 { return nil,ErrStructuralEditorEpochAmbiguous }
	out:=&StructuralEditorDiscovery{
		Contract:StructuralEditorDiscoveryContract,Scope:history.Scope,
		EpochAbsent:epochs==0,HistorySHA256:history.SHA256,
		NativeFrontier:append([]string(nil),history.Frontier...),
		CurrentSignedFrontierVerified:true,CurrentWriterLeaseGranted:false,
	}
	if epochs==0 {
		for _,record:=range history.Records {
			if (record.Node.DataType==structural.EditorLifecycleNativeDataType || record.Node.DataType==structural.TorahQuoteNativeDataType) { return nil,ErrStructuralEditorEpoch }
		}
	} else {
		epoch,err:=o.verifyStructuralEditorEpochAtTreeLocked(ctx,tree,"",historyLimits,seedLimits,limits)
		if err!=nil { return nil,err }
		if !structuralHistorySameSet(history.Frontier,epoch.prefix.history.Frontier) { return nil,ErrStructuralEditorEpoch }
		data,batch,err:=structuralEditorVerifiedBatch(epoch,seedLimits,limits)
		if err!=nil { return nil,err }
		position:=o.ctrl.StructuralProjectionPosition()
		snapshot,err:=o.structuralEditorRefreshLocked(ctx,batch,position)
		if err!=nil { return nil,err }
		if o.ctrl.StructuralProjectionPosition()!=position { return nil,ErrStructuralEditorEpoch }
		out.Read,err=structuralEditorReadObservation(epoch,data,snapshot)
		if err!=nil { return nil,err }
		out.HistorySHA256=out.Read.HistorySHA256
	}
	if err=ctx.Err();err!=nil { return nil,err }
	if !o.structuralReplayOwnsTreeLocked(tree) || o.closed || o.deleted ||
		!structuralHistorySameSet(history.Frontier,tree.Heads()) { return nil,ErrStructuralEditorEpoch }
    if _,sourceACLErr=o.structuralSourceReaderFenceLocked(ctx,tree,sourceACLHead);sourceACLErr!=nil{return nil,sourceACLErr}
	return out,nil
}
