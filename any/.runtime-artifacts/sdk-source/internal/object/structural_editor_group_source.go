package object

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"sort"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

const StructuralEditorGroupSourceContract = "pinkha-structural-editor-edit-source-v2"

var ErrStructuralEditorGroupSource = errors.New("object: exact current editor guard source unavailable")

// This owned read observation supplies the complete per-cell writers needed
// to propose a whole-row structural operation. It is comparison DATA, not a
// journal reservation, authority token, writer lease or future-current view.
// Prepare/Commit independently recapture the signed frontier and fixed fold.
type StructuralEditorGroupSource struct {
	Contract string
	Read *StructuralEditorProjectionRead
	Guards []structural.Guard
	GuardLogicalBytes int
}

// CaptureStructuralEditorGroupSource is a read operation. It does not require
// the original author's private journal, a local signer or current writer
// authority. The caller can request only existing active rows of the actual
// verified current projection; absent/consumed/permanently deleted rows refuse.
// No per-peer VersionId, local watermark or caller snapshot supplies a writer.
func (o *Object) CaptureStructuralEditorGroupSource(ctx context.Context,epochCID string,
	rowIDs []string,historyLimits StructuralHistoryLimits,seedLimits crdt.StructuralSeedLimits,
	limits structural.Limits) (*StructuralEditorGroupSource,error) {
	value,err:=o.captureStructuralEditorGroupSource(ctx,epochCID,rowIDs,historyLimits,seedLimits,limits,originalEditorGroup)
	if err!=nil { return nil,err }
	return value.source,nil
}

// The original and complete capture share one locked native capture and guard
// extraction. Only the closed additive entry point can request the full window.
func (o *Object) captureStructuralEditorGroupSource(ctx context.Context,epochCID string,
	rowIDs []string,historyLimits StructuralHistoryLimits,seedLimits crdt.StructuralSeedLimits,
	limits structural.Limits,admission structuralEditorGroupGrammar) (*structuralEditorCapturedSource,error) {
	if admission!=originalEditorGroup && admission!=completeWindowEditorGroup && admission!=completeRichEditorGroup {
		return nil,ErrStructuralEditorGroupSource
	}
	if ctx==nil || o==nil || o.tree==nil || !structuralHistoryID(epochCID) ||
		!historyLimits.valid() || !seedLimits.Valid() || !structuralSeedCellLimits(limits) {
		return nil,ErrStructuralEditorGroupSource
	}
	if len(rowIDs)==0 { return nil,ErrStructuralEditorGroupSource }
	if len(rowIDs)>limits.Records { return nil,structural.ErrLimit }
	inputBytes:=0
	for _,id:=range rowIDs {
		if !structuralHistoryID(id) { return nil,ErrStructuralEditorGroupSource }
		if len(id)>limits.TotalBytes-inputBytes { return nil,structural.ErrLimit }
		inputBytes+=len(id)
	}
	ownedIDs:=append([]string(nil),rowIDs...)
	sort.Strings(ownedIDs)
	for i:=1;i<len(ownedIDs);i++ {
		if ownedIDs[i]==ownedIDs[i-1] { return nil,ErrStructuralEditorGroupSource }
	}
	if err:=ctx.Err();err!=nil { return nil,err }
	tree:=o.tree;tree.Lock();defer tree.Unlock()
	if !o.structuralReplayOwnsTreeLocked(tree) || o.closed || o.deleted {
		return nil,ErrStructuralEditorEpoch
	}
	if err:=o.GuardReadyLocked(ctx);err!=nil { return nil,err }
	completeACLHead:=""
	if admission==completeWindowEditorGroup || admission==completeRichEditorGroup {
		var err error
		completeACLHead,err=o.torahQuoteReaderFenceLocked(ctx,tree,"")
		if err!=nil { return nil,err }
		if err=o.torahQuoteManagedOwnerLocked(ctx,tree);err!=nil { return nil,err }
	}
    sourceACLHead,sourceACLErr:=o.structuralSourceReaderFenceLocked(ctx,tree,"")
    if sourceACLErr!=nil{return nil,sourceACLErr}
	epoch,err:=o.verifyStructuralEditorEpochAtTreeLocked(ctx,tree,epochCID,
		historyLimits,seedLimits,limits)
	if err!=nil { return nil,err }
	data,effects,batch,err:=structuralEditorRequestBatch(ctx,epoch,StructuralEditorGroupRequest{
		grammar:admission,SeedLimits:seedLimits,Limits:limits})
	if err!=nil { return nil,err }
	if !data.fold.Checked.FinalStateAccepted || data.materialization==nil {
		return nil,ErrStructuralEditorViewUnavailable
	}
	requested:=make(map[string]bool,len(ownedIDs))
	for _,id:=range ownedIDs { requested[id]=true }
	guards:=make([]structural.Guard,0,len(ownedIDs))
	logicalBytes:=0
	charge:=func(size int) bool {
		if size<0 || size>limits.TotalBytes-logicalBytes { return false }
		logicalBytes+=size
		return true
	}
	for _,row:=range data.fold.Checked.Projection.Rows {
		if !requested[row.ID] { continue }
		if !row.Active || row.PermanentlyDeleted { return nil,ErrStructuralEditorGroupSource }
		if len(row.Fields)>limits.Fields || !charge(len(row.ID)+len(row.StateWriter)) {
			return nil,structural.ErrLimit
		}
		names:=make([]string,0,len(row.Fields))
		for name:=range row.Fields { names=append(names,name) }
		sort.Strings(names)
		guard:=structural.Guard{ID:row.ID,StateWriter:row.StateWriter,Whole:true,
			Fields:make([]structural.ExpectedField,0,len(names))}
		for _,name:=range names {
			field:=row.Fields[name]
			if len(field.Value)>limits.ValueBytes ||
				!charge(len(name)+len(field.Writer)+len(field.Value)+1) {
				return nil,structural.ErrLimit
			}
			guard.Fields=append(guard.Fields,structural.ExpectedField{
				Name:name,Writer:field.Writer,Present:field.Present,Value:bytes.Clone(field.Value),
			})
		}
		guards=append(guards,guard)
		delete(requested,row.ID)
	}
	if len(requested)!=0 || len(guards)!=len(ownedIDs) {
		return nil,ErrStructuralEditorGroupSource
	}
	sort.Slice(guards,func(i,j int)bool{return guards[i].ID<guards[j].ID})
	position:=o.ctrl.StructuralProjectionPosition()
	snapshot,err:=o.structuralEditorRefreshLocked(ctx,batch,position)
	if err!=nil { return nil,err }
	var read *StructuralEditorProjectionRead
	var window *TorahQuoteAssociationRead
	if admission==completeWindowEditorGroup || admission==completeRichEditorGroup {
		window,err=torahQuoteReadObservation(epoch,data,effects,snapshot)
		if err!=nil { return nil,err }
		read=window.Editor
		reachable:=make(map[string]bool,len(read.Blocks))
		for _,block:=range read.Blocks { reachable[block.ID]=true }
		for _,id:=range ownedIDs { if !reachable[id] { return nil,ErrStructuralEditorGroupSource } }
	} else {
		read,err=structuralEditorReadObservation(epoch,data,snapshot)
		if err!=nil { return nil,err }
	}
	if err=ctx.Err();err!=nil { return nil,err }
	if !o.structuralReplayOwnsTreeLocked(tree) || o.closed || o.deleted ||
		o.ctrl.StructuralProjectionPosition()!=position ||
		!structuralHistorySameSet(epoch.prefix.history.Frontier,tree.Heads()) {
		return nil,ErrStructuralEditorEpoch
	}
    if _,sourceACLErr=o.structuralSourceReaderFenceLocked(ctx,tree,sourceACLHead);sourceACLErr!=nil{return nil,sourceACLErr}
	if admission==completeWindowEditorGroup || admission==completeRichEditorGroup {
		if _,err=o.torahQuoteReaderFenceLocked(ctx,tree,completeACLHead);err!=nil { return nil,err }
	}
	return &structuralEditorCapturedSource{source:&StructuralEditorGroupSource{
		Contract:StructuralEditorGroupSourceContract,Read:read,Guards:guards,
		GuardLogicalBytes:logicalBytes,
	},window:window,data:data},nil
}


// OwnStructuralEditorGroupRequest validates and owns mutable intent before a
// Store wrapper performs journal/cache I/O. It supplies no native authority:
// each actual Object method independently re-encodes and verifies this intent.
func OwnStructuralEditorGroupRequest(request StructuralEditorGroupRequest) (
	StructuralEditorGroupRequest,error) {
    if request.grammar!=originalEditorGroup || request.quote!=nil || len(request.richIntent)!=0 || request.tableValidator!=nil || request.relation!=nil{return StructuralEditorGroupRequest{},ErrStructuralEditorGroupRecord}
	owned,_,err:=structuralEditorGroupOwnIntent(request)
	if err!=nil { return StructuralEditorGroupRequest{},err }
	// The original encoder above has already checked every count/value and
	// the complete canonical group/native payload size before this copy.
	raw,err:=json.Marshal(request.Group)
	if err!=nil || len(raw)>request.Limits.GroupBytes {
		return StructuralEditorGroupRequest{},structural.ErrLimit
	}
	if err=json.Unmarshal(raw,&owned.Group);err!=nil {
		return StructuralEditorGroupRequest{},ErrStructuralEditorGroupRecord
	}
	return owned,nil
}
