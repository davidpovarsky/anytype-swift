package object

import (
	"context"
	"encoding/json"
	"errors"
	"sort"
	"strings"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

var (
	ErrStructuralLegacyState = errors.New("object: structural legacy state cannot be verified")
	ErrStructuralLegacyUnsettled = errors.New("object: structural legacy projection is not at the complete native frontier")
	ErrStructuralLegacyWriter = errors.New("object: structural legacy field has no exact signed editor writer")
	ErrStructuralLegacyMetadata = errors.New("object: unsupported structural legacy metadata")
)

const StructuralLegacySeedContract = "pinkha-structural-native-legacy-seed-v1"

// NativeVersionLeaf preserves the ENTIRE original _ver path, including '*'
// defaults. The CID is the signed native change which supplied that local
// version in this same object. No maxVersion result is substituted for a
// composite field's independently versioned children.
type NativeVersionLeaf struct {
	Path []string
	WriterCID string
}

// StructuralNativeLegacyRow is a lossless canonical view of the current
// ordinary row's content and writer provenance. CanonicalValue replaces every
// _ver leaf and each _traces map key with its exact native CID. Only _addSeq and
// _applySeq are omitted there; their original bytes remain in Local.Rows.
// Other unknown RESERVED metadata refuses instead of being silently discarded.
// Unknown ordinary fields and all known native value types are preserved.
type StructuralNativeLegacyRow struct {
	ID, CreationCID string
	PermanentlyDeleted bool
	CanonicalValue []byte
	CanonicalSHA256 string
	Versions []NativeVersionLeaf
}

// StructuralNativeLegacySeed is DATA from one Object-locked capture, not an
// activation receipt, current writer lease, or permission to use a new feature.
// It retains the actual ordinary state and full authenticated native history.
// Preparing/committing activation must recapture and compare current scope,
// complete frontier and the exact seed; Unicode/topology/anchor extraction and
// native activation grammar remain separate required checks.
type StructuralNativeLegacySeed struct {
	Contract string
	Scope structural.Scope
	NativeFrontier, NativeInputIDs []string
	History StructuralHistorySnapshot
	Local crdt.StructuralLegacySnapshot
	Rows []StructuralNativeLegacyRow
	StableSeedSHA256 string
	ActivationVerified, CurrentWriterChecked bool
}

// CaptureStructuralLegacyState is the real native read seam for the initial
// seed. It uses the existing Object/tree lock, native raw signature/ACL-at-record
// capture, and actual Controller read transaction. It never replays or appends
// a change to make its preconditions pass. A gap, in-flight replay, missing
// prefix, local-only/ambiguous writer or unsupported metadata refuses.
func (o *Object) CaptureStructuralLegacyState(ctx context.Context,
	historyLimits StructuralHistoryLimits, seedLimits crdt.StructuralSeedLimits) (
	StructuralNativeLegacySeed,error) {
	if ctx == nil { return StructuralNativeLegacySeed{},ErrStructuralLegacyState }
	if o.tree == nil { return StructuralNativeLegacySeed{},ErrTreeNotSet }
	o.tree.Lock()
	defer o.tree.Unlock()
	return o.captureStructuralLegacyStateLocked(ctx,historyLimits,seedLimits)
}

// The caller holds this same Object tree lock. Native activation preparation
// uses this identical reader without recursively acquiring the non-reentrant
// native lock; no alternative seed or caller checkpoint is admitted.
func (o *Object) captureStructuralLegacyStateLocked(ctx context.Context,
	historyLimits StructuralHistoryLimits, seedLimits crdt.StructuralSeedLimits) (
	StructuralNativeLegacySeed,error) {
	if ctx == nil || o.tree == nil { return StructuralNativeLegacySeed{},ErrStructuralLegacyState }
	if o.closed { return StructuralNativeLegacySeed{},ErrClosed }
	if o.deleted { return StructuralNativeLegacySeed{},ErrDeleted }
	if o.applyGap || o.replaying { return StructuralNativeLegacySeed{},ErrStructuralLegacyUnsettled }
	tree:=o.tree
	// The existing root is only the capture's covered-prefix marker. It is
	// NOT treated as an already-verified structural activation record.
	history,err:=o.captureStructuralHistoryLocked(ctx,tree,tree.Id(),historyLimits)
	if err != nil { return StructuralNativeLegacySeed{},err }
	local,err:=o.ctrl.ReadStructuralLegacyRows(ctx,seedLimits)
	if err != nil { return StructuralNativeLegacySeed{},err }
	if local==nil || local.SpaceID!=o.spaceId || local.ObjectID!=tree.Id() ||
		local.Dataset!="editor_blocks" { return StructuralNativeLegacySeed{},ErrStructuralLegacyState }
	// This initial route is deliberately strict: an unprojected/opaque native
	// tail cannot be certified by a later successful row. It needs a separately
	// qualified prefix adapter, not an inferred advancement of the watermark.
	var greatestNativeAddSeq uint64
	editorSeen:=false
	for _,record:=range history.Records {
		if record.AddSeq>greatestNativeAddSeq { greatestNativeAddSeq=record.AddSeq }
		if record.Node.Editor!=nil { editorSeen=true }
	}
	if local.MaxAddSeq!=greatestNativeAddSeq ||
		(editorSeen && !local.CollectionPresent) {
		return StructuralNativeLegacySeed{},ErrStructuralLegacyUnsettled
	}
	rows,err:=structuralNativeLegacyRows(history,*local,seedLimits)
	if err != nil { return StructuralNativeLegacySeed{},err }
	seed:=StructuralNativeLegacySeed{
		Contract:StructuralLegacySeedContract,Scope:history.Scope,
		NativeFrontier:append([]string(nil),history.Frontier...),
		History:history,Local:*local,Rows:rows,
		ActivationVerified:false,CurrentWriterChecked:false,
	}
	for _,record:=range history.Records { seed.NativeInputIDs=append(seed.NativeInputIDs,record.Node.ChangeID) }
	sort.Strings(seed.NativeInputIDs)
	stable:=struct {
		Contract string
		Scope structural.Scope
		NativeFrontier, NativeInputIDs []string
		Rows []struct{ ID, CreationCID, SHA256 string; PermanentlyDeleted bool }
	}{Contract:seed.Contract,Scope:seed.Scope,NativeFrontier:seed.NativeFrontier,NativeInputIDs:seed.NativeInputIDs}
	for _,row:=range seed.Rows {
		stable.Rows=append(stable.Rows,struct{ ID, CreationCID, SHA256 string; PermanentlyDeleted bool }{
			row.ID,row.CreationCID,row.CanonicalSHA256,row.PermanentlyDeleted})
	}
	encoded,err:=json.Marshal(stable)
	if err != nil { return StructuralNativeLegacySeed{},err }
	seed.StableSeedSHA256=structuralHistoryDigest(encoded)
	if err:=ctx.Err();err!=nil { return StructuralNativeLegacySeed{},err }
	if o.closed || o.deleted || o.applyGap || o.replaying || tree!=o.tree ||
		!structuralHistorySameSet(history.Frontier,tree.Heads()) ||
		o.ctrl.MaxAddSeq()!=local.MaxAddSeq {
		return StructuralNativeLegacySeed{},ErrStructuralLegacyUnsettled
	}
	return seed,nil
}

type structuralLegacyWriter struct {
	cid string
	records map[string]bool
	traces []string // borrowed from the owned authenticated history during this call
}

// This private converter is called only with the two owned snapshots above.
// Detached unit fixtures can exercise its data refusals but cannot manufacture
// the native signature/ACL/current Object conditions of the public method.
func structuralNativeLegacyRows(history StructuralHistorySnapshot,
	local crdt.StructuralLegacySnapshot,l crdt.StructuralSeedLimits) ([]StructuralNativeLegacyRow,error) {
	if !l.Valid() || local.Dataset!="editor_blocks" || history.Scope.Dataset!=local.Dataset ||
		history.Scope.SpaceID!=local.SpaceID || history.Scope.ObjectID!=local.ObjectID ||
		len(local.Rows)>l.Rows || len(history.Records)>4352 {
		return nil,ErrStructuralLegacyState
	}
	writers:=make(map[crdt.VersionId]structuralLegacyWriter)
	cids:=make(map[string]bool)
	inputBytes,touches:=0,0
	for _,record:=range history.Records {
		if !structuralHistoryID(record.Node.ChangeID) || cids[record.Node.ChangeID] {
			return nil,ErrStructuralLegacyWriter
		}
		cids[record.Node.ChangeID]=true
		ch:=record.Node.Editor
		if ch==nil { continue }
		if record.Root || record.LocalVersion=="" || len(record.LocalVersion)>1024 ||
			ch.Local || ch.Injected || ch.VersionId!=record.LocalVersion ||
			ch.ChangeId!=record.Node.ChangeID || ch.SpaceId!=local.SpaceID ||
			ch.ObjectId!=local.ObjectID || ch.Dataset!=local.Dataset ||
			ch.Creator!=record.Node.Creator || ch.ACLHeadId!=record.Node.ACLHeadID ||
			!sameStructuralHistoryIDs(ch.PrevIds,record.Node.Parents) {
			return nil,ErrStructuralLegacyWriter
		}
		if len(ch.Records)>l.Rows || len(ch.Records)>l.Nodes-touches {
			return nil,crdt.ErrStructuralSeedBound
		}
		if _,duplicate:=writers[record.LocalVersion];duplicate { return nil,ErrStructuralLegacyWriter }
		inputBytes+=len(record.LocalVersion)+len(ch.ChangeId)+128
		if len(ch.TraceIds)>l.Nodes { return nil,crdt.ErrStructuralSeedBound }
		for _,trace:=range ch.TraceIds {
			if len(trace)>l.TotalBytes-inputBytes { return nil,crdt.ErrStructuralSeedBound }
			inputBytes+=len(trace)+16
		}
		if inputBytes>l.TotalBytes { return nil,crdt.ErrStructuralSeedBound }
		ids,err:=crdt.ResolveRecordIds(*ch)
		if err!=nil { return nil,ErrStructuralLegacyWriter }
		owned:=make(map[string]bool,len(ids))
		for _,id:=range ids {
			if !structuralHistoryID(id) { return nil,ErrStructuralLegacyWriter }
			inputBytes+=len(id)+32
			if inputBytes>l.TotalBytes { return nil,crdt.ErrStructuralSeedBound }
			owned[id]=true
		}
		touches+=len(ids)
		writers[record.LocalVersion]=structuralLegacyWriter{cid:ch.ChangeId,records:owned,traces:ch.TraceIds}
	}
	var out []StructuralNativeLegacyRow
	seenRows:=make(map[string]bool)
	retained,provenanceBytes:=0,0
	for _,row:=range local.Rows {
		if !structuralHistoryID(row.ID) || seenRows[row.ID] ||
			len(row.ValueBytes)==0 || len(row.ValueBytes)>l.RowBytes ||
			row.ValueBytes[0]!=byte(anyenc.TypeObject) ||
			structuralHistoryDigest(row.ValueBytes)!=row.LocalSHA256 {
			return nil,ErrStructuralLegacyState
		}
		retained+=len(row.ValueBytes)+len(row.ID)+128
		if retained>l.TotalBytes { return nil,crdt.ErrStructuralSeedBound }
		seenRows[row.ID]=true
		parser:=&anyenc.Parser{}
		value,err:=parser.Parse(row.ValueBytes)
		if err!=nil || value.Type()!=anyenc.TypeObject || value.GetString("id")!=row.ID {
			return nil,ErrStructuralLegacyState
		}
		// Prove the owned input still has the bounded shape read by Controller.
		// This also bounds every later version/trace traversal and allocation.
		if _,err=crdt.CanonicalStructuralSeedValue(value,l);err!=nil { return nil,err }
		versions:=value.Get(crdt.VersionsKey)
		if versions==nil || versions.Type()!=anyenc.TypeObject ||
			versions.Get("id")==nil || versions.Get("id").Type()!=anyenc.TypeString {
			return nil,ErrStructuralLegacyWriter
		}
		arena:=&anyenc.Arena{}
		var leaves []NativeVersionLeaf
		versionNodes:=l.Nodes
		mappedVersions,err:=structuralLegacyVersions(versions,nil,row.ID,writers,arena,l,&versionNodes,&provenanceBytes,&leaves)
		if err!=nil { return nil,err }
		birth:=mappedVersions.GetString("id")
		if !structuralHistoryID(birth) { return nil,ErrStructuralLegacyWriter }
		liveWriters:=make(map[string]bool)
		for _,leaf:=range leaves { liveWriters[leaf.WriterCID]=true }
		normalized:=arena.NewObject()
		object,_:=value.Object()
		var fieldErr error
		object.Visit(func(key []byte,field *anyenc.Value){
			if fieldErr!=nil { return }
			name:=string(key)
			switch name {
			case crdt.VersionsKey:
				normalized.Set(name,mappedVersions)
			case "_addSeq","_applySeq":
				// Local positions remain exact in Local.Rows; never wire them
				// into replicated identity or conflict ordering.
			case crdt.TracesKey:
				mapped,err:=structuralLegacyTraces(field,row.ID,writers,liveWriters,arena,l)
				if err!=nil { fieldErr=err;return }; normalized.Set(name,mapped)
			case "_deletedAt":
				normalized.Set(name,field)
			default:
				if strings.HasPrefix(name,"_") { fieldErr=ErrStructuralLegacyMetadata;return }
				normalized.Set(name,field)
			}
		})
		if fieldErr!=nil { return nil,fieldErr }
		canonical,err:=crdt.CanonicalStructuralSeedValue(normalized,l)
		if err!=nil { return nil,err }
		retained+=len(canonical)
		if retained>l.TotalBytes { return nil,crdt.ErrStructuralSeedBound }
		sort.Slice(leaves,func(i,j int)bool{
			a,b:=leaves[i].Path,leaves[j].Path
			for k:=0;k<len(a) && k<len(b);k++ { if a[k]!=b[k] { return a[k]<b[k] } }
			return len(a)<len(b)
		})
		out=append(out,StructuralNativeLegacyRow{ID:row.ID,CreationCID:birth,
			PermanentlyDeleted:row.PermanentlyDeleted,CanonicalValue:canonical,
			CanonicalSHA256:structuralHistoryDigest(canonical),Versions:leaves})
	}
	sort.Slice(out,func(i,j int)bool{return out[i].ID<out[j].ID})
	return out,nil
}

func structuralLegacyVersions(value *anyenc.Value,path []string,rowID string,
	writers map[crdt.VersionId]structuralLegacyWriter,arena *anyenc.Arena,
	l crdt.StructuralSeedLimits,nodes,provenanceBytes *int,leaves *[]NativeVersionLeaf) (*anyenc.Value,error) {
	if len(path)>l.Depth || *nodes<=0 { return nil,crdt.ErrStructuralSeedBound }
	*nodes = *nodes-1
	if value==nil { return nil,ErrStructuralLegacyWriter }
	if value.Type()==anyenc.TypeString {
		raw:=value.GetStringBytes()
		if len(raw)==0 || len(raw)>1024 { return nil,ErrStructuralLegacyWriter }
		writer,found:=writers[crdt.VersionId(string(raw))]
		if !found || !writer.records[rowID] { return nil,ErrStructuralLegacyWriter }
		charge:=len(writer.cid)+len(path)*16+128
		for _,part:=range path { charge+=len(part) }
		if charge>l.TotalBytes-*provenanceBytes { return nil,crdt.ErrStructuralSeedBound }
		*provenanceBytes+=charge
		*leaves=append(*leaves,NativeVersionLeaf{Path:append([]string(nil),path...),WriterCID:writer.cid})
		return arena.NewString(writer.cid),nil
	}
	if value.Type()!=anyenc.TypeObject { return nil,ErrStructuralLegacyWriter }
	object,_:=value.Object()
	if object.Len()==0 || object.Len()>l.ObjectKeys || object.Len()>*nodes {
		return nil,ErrStructuralLegacyWriter
	}
	out:=arena.NewObject()
	var firstErr error
	object.Visit(func(key []byte,item *anyenc.Value){
		if firstErr!=nil { return }
		if len(key)>l.KeyBytes { firstErr=crdt.ErrStructuralSeedBound;return }
		next:=append(append([]string(nil),path...),string(key))
		mapped,err:=structuralLegacyVersions(item,next,rowID,writers,arena,l,nodes,provenanceBytes,leaves)
		if err!=nil { firstErr=err;return };out.Set(string(key),mapped)
	})
	if firstErr!=nil { return nil,firstErr }
	return out,nil
}

func structuralLegacyTraces(value *anyenc.Value,rowID string,
	writers map[crdt.VersionId]structuralLegacyWriter,liveWriters map[string]bool,arena *anyenc.Arena,
	l crdt.StructuralSeedLimits) (*anyenc.Value,error) {
	if value==nil || value.Type()!=anyenc.TypeObject { return nil,ErrStructuralLegacyWriter }
	object,_:=value.Object()
	if object.Len()>l.ObjectKeys { return nil,crdt.ErrStructuralSeedBound }
	if object.Len()==0 { return nil,ErrStructuralLegacyWriter }
	out:=arena.NewObject()
	seen:=make(map[string]bool,object.Len())
	var firstErr error
	object.Visit(func(key []byte,item *anyenc.Value){
		if firstErr!=nil { return }
		if len(key)==0 || len(key)>1024 { firstErr=ErrStructuralLegacyWriter;return }
		writer,found:=writers[crdt.VersionId(string(key))]
		if !found || !writer.records[rowID] || !liveWriters[writer.cid] || seen[writer.cid] {
			firstErr=ErrStructuralLegacyWriter;return
		}
		// The unchanged native updateTraces keeps only live _ver writers,
		// stores that change's ordered string list, and removes explicit empty
		// clears. Refuse stale, non-native or mismatched metadata; do not GC it
		// here or invent a trace. Every accepted list is retained byte-exact.
		if item==nil || item.Type()!=anyenc.TypeArray {
			firstErr=ErrStructuralLegacyWriter;return
		}
		items,err:=item.Array()
		if err!=nil || len(items)==0 || len(items)!=len(writer.traces) {
			firstErr=ErrStructuralLegacyWriter;return
		}
		for i,trace:=range items {
			if trace==nil || trace.Type()!=anyenc.TypeString || trace.GetString()!=writer.traces[i] {
				firstErr=ErrStructuralLegacyWriter;return
			}
		}
		seen[writer.cid]=true
		out.Set(writer.cid,item)
	})
	if firstErr!=nil { return nil,firstErr }
	return out,nil
}
