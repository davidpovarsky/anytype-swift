package crdt

import (
	"context"
	"errors"
	"sort"
	"strings"
	"unicode/utf8"

	anystore "github.com/anyproto/any-store/v2"
	"github.com/anyproto/any-store/v2/anyenc"
)

var (
	ErrStructuralPrefixReplay = errors.New("crdt: structural legacy prefix cannot be reproduced")
	ErrStructuralPrefixHandler = errors.New("crdt: editor handler has no isolated legacy replay factory")
)

// StructuralLegacyReplayProvider is an explicit native handler implementation
// contract, not a caller capability or a version flag. The returned handler
// must be a fresh, independently initialized instance with the SAME original
// validation/derivation behavior. It must not retain the live Controller,
// native object, an account, a DB handle, a callback or mutable shared state.
// Only a reviewed real editor implementation may opt in. Absence refuses.
type StructuralLegacyReplayProvider interface {
	NewStructuralLegacyReplayHandler() Handler
}

// StructuralPrefixReplayResult is DATA from a disposable in-memory any-store
// and the original ApplyChangeWithResult algorithm. It grants no permission,
// certifies no signature/ancestry, and never writes the original Controller.
// RejectedOperations preserves the old algorithm's per-operation refusals;
// this is not the new structural group's all-or-nothing admission.
type StructuralPrefixReplayResult struct {
	Snapshot *StructuralLegacySnapshot
	ReplayedChanges, RejectedOperations int
}

// ReplayStructuralLegacyPrefix reproduces an already-authenticated historical
// editor prefix in an owned, fresh in-memory DB. Its Object caller must hold
// that object's existing tree lock and provide the complete signed prefix.
// The local VersionIds are used ONLY by the original local CRDT implementation;
// they are not copied to the wire or used to order new structural events.
// The Object adapter must normalize every writer back to a native CID and
// compare the complete result with the signed activation manifest.
//
// This first verifier is finite (4352 editor changes; existing seed byte/value
// bounds) and used only at activation/reopen verification, never per keystroke.
// DB pages/Go allocator overhead are not covered by the logical byte bound.
func (c *Controller) ReplayStructuralLegacyPrefix(ctx context.Context, changes []Change,
	l StructuralSeedLimits) (result *StructuralPrefixReplayResult, err error) {
	if ctx == nil || c == nil || c.db == nil || !l.Valid() ||
		c.objectId == "" || c.spaceId == "" || c.collsReleased.Load() ||
		!c.HasDataset("editor_blocks") || c.IsShared("editor_blocks") || c.IsKeyed("editor_blocks") ||
		c.scopeByKey["editor_blocks"] || c.schemaRevs["editor_blocks"] != "" {
		return nil, ErrStructuralPrefixReplay
	}
	if _, held := anystore.TxFromContext(ctx); held { return nil, ErrStructuralSeedTransaction }
	if err := ctx.Err(); err != nil { return nil, err }
	// Admit the complete input before any input-sized copy, handler factory or
	// ephemeral DB allocation. This is a data check, not native authorization.
	if err := structuralPrefixInputs(changes,c.spaceId,c.objectId,l); err != nil { return nil,err }
	provider, ok := c.handlers["editor_blocks"].(StructuralLegacyReplayProvider)
	if !ok { return nil, ErrStructuralPrefixHandler }
	clone := provider.NewStructuralLegacyReplayHandler()
	if clone == nil { return nil, ErrStructuralPrefixHandler }
	beforeAdd,beforeApply := c.maxAddSeq,c.maxApplySeq
	owned,err := structuralPrefixOwnChanges(changes,l)
	if err != nil { return nil,err }
	// The values are actual local native OrderIds, not arrival indexes minted
	// here. Different peer-local encodings are later erased by CID normalization.
	sort.Slice(owned,func(i,j int)bool{return owned[i].VersionId < owned[j].VersionId})
	if err := ctx.Err(); err != nil { return nil,err }
	db,err := anystore.Open(ctx,":structural-legacy-prefix:",&anystore.Config{
		InMemory:true,ReadConcurrency:1,CacheSize:32,DisableCompression:true,
	})
	if err != nil { return nil,err }
	defer func(){
		if closeErr:=db.Close();closeErr!=nil { err=errors.Join(err,closeErr);result=nil }
	}()
	replay,err := NewController(ctx,c.objectId,db,HandlerReg{
		Name:"editor_blocks",Version:c.versions["editor_blocks"],Handler:clone,
		Schema:c.schemas["editor_blocks"],
	})
	if err != nil { return nil,err }
	defer func(){
		if closeErr:=replay.CloseOwnedCollections();closeErr!=nil { err=errors.Join(err,closeErr);result=nil }
	}()
	replay.SetSpaceId(c.spaceId)
	// This is explicitly a fresh disposable working collection. It does not
	// relax the original reader's refusal for an absent live collection.
	if _,err:=replay.collectionForWrite(ctx,"editor_blocks");err!=nil { return nil,err }
	out:=&StructuralPrefixReplayResult{}
	// At most 8*TotalBytes (64 MiB at the maximum) and Nodes (65536)
	// complete row visits are permitted across ALL intermediate snapshots.
	// These are logical traversal/copy caps, not a measured allocator bound.
	remainingBytes,remainingRows:=8*l.TotalBytes,l.Nodes
	readStep:=func() (*StructuralLegacySnapshot,error) {
		if remainingBytes<=0 || remainingRows<=0 { return nil,ErrStructuralSeedBound }
		step:=l
		if step.TotalBytes>remainingBytes { step.TotalBytes=remainingBytes }
		if step.Rows>remainingRows { step.Rows=remainingRows }
		snapshot,readErr:=replay.ReadStructuralLegacyRows(ctx,step)
		if readErr!=nil { return nil,readErr }
		remainingBytes-=snapshot.RetainedValueBytes
		remainingRows-=len(snapshot.Rows)
		return snapshot,nil
	}
	for _,change:=range owned {
		if err:=ctx.Err();err!=nil { return nil,err }
		applied,applyErr:=replay.ApplyChangeWithResult(ctx,change)
		if applyErr!=nil { return nil,errors.Join(ErrStructuralPrefixReplay,applyErr) }
		out.ReplayedChanges++
		out.RejectedOperations+=len(applied.Rejections)
		// The full row census/byte bounds apply during replay, not merely to
		// the eventual smaller result. A delete cannot hide an oversized phase.
		out.Snapshot,err=readStep()
		if err!=nil { return nil,errors.Join(ErrStructuralPrefixReplay,err) }
	}
	if out.Snapshot==nil {
		out.Snapshot,err=readStep()
		if err!=nil { return nil,errors.Join(ErrStructuralPrefixReplay,err) }
	}
	if err:=ctx.Err();err!=nil { return nil,err }
	if c.collsReleased.Load() || c.maxAddSeq!=beforeAdd || c.maxApplySeq!=beforeApply {
		return nil,ErrStructuralPrefixReplay
	}
	return out,nil
}

func structuralPrefixID(value string) bool {
	return len(value)>0 && len(value)<=1024 && utf8.ValidString(value) && !strings.ContainsRune(value,0)
}

func structuralPrefixInputs(changes []Change,spaceID,objectID string,l StructuralSeedLimits) error {
	if len(changes)>4352 { return ErrStructuralSeedBound }
	used,nodes:=0,l.Nodes
	add:=func(n int)bool {
		if n<0 || n>l.TotalBytes-used { return false };used+=n;return true
	}
	ids:=make(map[string]VersionId,len(changes))
	versions:=make(map[VersionId]bool,len(changes))
	for _,ch:=range changes {
		if ch.SpaceId!=spaceID || ch.ObjectId!=objectID || ch.Dataset!="editor_blocks" ||
			ch.DataVersion!="editor_blocks-v1" || ch.Local || ch.Injected ||
			!structuralPrefixID(ch.ChangeId) || !structuralPrefixID(string(ch.VersionId)) ||
			!structuralPrefixID(ch.Creator) || !structuralPrefixID(ch.ACLHeadId) ||
			ch.AddSeq==0 || ch.ApplySeq!=0 || len(ch.PrevIds)==0 || len(ch.PrevIds)>32 {
			return ErrStructuralPrefixReplay
		}
		if _,dup:=ids[ch.ChangeId];dup || versions[ch.VersionId] { return ErrStructuralPrefixReplay }
		ids[ch.ChangeId]=ch.VersionId;versions[ch.VersionId]=true
		for _,text:=range []string{ch.SpaceId,ch.ObjectId,ch.Dataset,ch.DataVersion,ch.ChangeId,
			string(ch.VersionId),ch.Creator,ch.ACLHeadId,ch.ObjectAuthor} {
			if len(text)>1024 || !add(len(text)+32) { return ErrStructuralSeedBound }
		}
		if !add(256) || len(ch.TraceIds)>nodes || len(ch.Records)>nodes { return ErrStructuralSeedBound }
		parents:=make(map[string]bool,len(ch.PrevIds))
		for _,parent:=range ch.PrevIds {
			if !structuralPrefixID(parent) || parent==ch.ChangeId || parents[parent] { return ErrStructuralPrefixReplay }
			parents[parent]=true
			if !add(len(parent)+32) { return ErrStructuralSeedBound }
		}
		for _,trace:=range ch.TraceIds {
			if len(trace)>l.RowBytes || !add(len(trace)+16) { return ErrStructuralSeedBound }
		}
		nodes-=len(ch.TraceIds)
		for _,record:=range ch.Records {
			if nodes<=0 || len(record.Id)>1024 || len(record.Ops)>nodes-1 || !add(len(record.Id)+64) {
				return ErrStructuralSeedBound
			}
			nodes--
			for _,op:=range record.Ops {
				if nodes<=0 || len(op.Path)>l.Depth || len(string(op.Type))>64 || !add(len(string(op.Type))+64) {
					return ErrStructuralSeedBound
				}
				nodes--
				for _,part:=range op.Path {
					if len(part)>l.KeyBytes || !add(len(part)+16) { return ErrStructuralSeedBound }
				}
				remaining:=l.RowBytes
				if l.TotalBytes-used<remaining { remaining=l.TotalBytes-used }
				size,sizeErr:=structuralSeedEncodedSize(op.Payload,0,remaining,l,&nodes)
				if sizeErr!=nil { return sizeErr }
				if !add(size) { return ErrStructuralSeedBound }
			}
		}
	}
	// An editor parent in this complete prefix must precede its child in the
	// original local native order. Non-editor parent closure is the Object's
	// signed-history obligation, never inferred from this data-only function.
	for _,ch:=range changes {
		for _,parent:=range ch.PrevIds {
			if parentVersion,found:=ids[parent];found && parentVersion>=ch.VersionId {
				return ErrStructuralPrefixReplay
			}
		}
	}
	return nil
}

// Input is bounded first. The original payload encoding is cloned, not sorted
// or flattened; all apply-time mutations remain confined to these copies.
func structuralPrefixOwnChanges(changes []Change,l StructuralSeedLimits) ([]Change,error) {
	out:=make([]Change,len(changes))
	for i,ch:=range changes {
		out[i]=ch
		out[i].PrevIds=append([]string(nil),ch.PrevIds...)
		out[i].TraceIds=append([]string(nil),ch.TraceIds...)
		out[i].Records=make([]RecordChange,len(ch.Records))
		for j,record:=range ch.Records {
			out[i].Records[j]=record
			out[i].Records[j].Ops=make([]Op,len(record.Ops))
			for k,op:=range record.Ops {
				out[i].Records[j].Ops[k]=op
				out[i].Records[j].Ops[k].Path=append([]string(nil),op.Path...)
				if op.Payload==nil { continue }
				nodes:=l.Nodes
				size,err:=structuralSeedEncodedSize(op.Payload,0,l.RowBytes,l,&nodes)
				if err!=nil { return nil,err }
				raw:=op.Payload.MarshalTo(make([]byte,0,size))
				if len(raw)!=size { return nil,ErrStructuralPrefixReplay }
				parser:=&anyenc.Parser{}
				value,err:=parser.Parse(raw)
				if err!=nil { return nil,err }
				out[i].Records[j].Ops[k].Payload=value
			}
		}
	}
	return out,nil
}
