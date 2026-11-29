package object

import (
	"bytes"
	"encoding/base64"
	"encoding/json"
	"errors"
	"sort"
	"strings"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

// This version names a lossless seed representation, not an enabled editor
// protocol. Only a private verified-prefix worker may supply production input.
// The result still needs the actual editor's topology/inline-marker adapter
// before it can become a checkpoint for current structural reads or writes.
const StructuralNativeSeedCellsContract = "pinkha-structural-native-seed-cells-v1"

var (
	ErrStructuralSeedCells = errors.New("object: native structural seed cells refused")
	ErrStructuralSeedCellWriter = errors.New("object: native seed cell has no single exact writer")
)

// No public constructor or Object entry point accepts this value as authority.
// Object shape and immutable seed metadata are representation cells authored by
// the signed activation. Content cells retain their actual native CID writer.
// In particular, a composite _ver subtree is never replaced by maxVersion, a
// local OrderId comparison, or the lexicographically greatest native CID.
type structuralNativeSeedCells struct {
	contract string
	checkpoint structural.Checkpoint
	nativeRows []StructuralNativeLegacyRow
	representationSHA256 string
	requiresEditorSemantics bool
}

type structuralSeedCellBudget struct {
	limits structural.Limits
	retained int
}

func structuralSeedCellLimits(l structural.Limits) bool {
	d:=structural.DefaultLimits()
	return l.Events>0 && l.Events<=d.Events && l.Parents>0 && l.Parents<=d.Parents &&
		l.Records>0 && l.Records<=d.Records && l.Fields>0 && l.Fields<=d.Fields &&
		l.Bindings>0 && l.Bindings<=d.Bindings && l.Targets>0 && l.Targets<=d.Targets &&
		l.GroupBytes>0 && l.GroupBytes<=d.GroupBytes && l.ValueBytes>0 && l.ValueBytes<=d.ValueBytes &&
		l.TotalBytes>0 && l.TotalBytes<=d.TotalBytes &&
		l.CheckpointIDs>0 && l.CheckpointIDs<=d.CheckpointIDs
}

// Paths encode native key BYTES, including empty/NUL/non-UTF8 keys. JSON is
// applied only to base64url ASCII strings, so it cannot repair an invalid UTF8
// native key into a different field. Size is admitted before either encoding.
func structuralSeedCellName(kind string,path []string) (string,error) {
	if kind!="value" && kind!="object" && kind!="meta" { return "",ErrStructuralSeedCells }
	if len(path)>64 || (kind=="meta" && len(path)!=1) { return "",ErrStructuralSeedCells }
	size:=2
	for i,part:=range path {
		encoded:=base64.RawURLEncoding.EncodedLen(len(part))
		if encoded>700-size-2 { return "",crdt.ErrStructuralSeedBound }
		size+=encoded+2
		if i>0 { size++ }
		if size>700 { return "",crdt.ErrStructuralSeedBound }
	}
	parts:=make([]string,len(path))
	for i,part:=range path { parts[i]=base64.RawURLEncoding.EncodeToString([]byte(part)) }
	raw,err:=json.Marshal(parts)
	if err!=nil || len(raw)!=size { return "",ErrStructuralSeedCells }
	name:="native-seed-v1/"+kind+"/"+base64.RawURLEncoding.EncodeToString(raw)
	if len(name)>1024 { return "",crdt.ErrStructuralSeedBound }
	return name,nil
}

func structuralSeedCellPath(name string) (string,[]string,error) {
	if len(name)==0 || len(name)>1024 { return "",nil,ErrStructuralSeedCells }
	parts:=strings.Split(name,"/")
	if len(parts)!=3 || parts[0]!="native-seed-v1" { return "",nil,ErrStructuralSeedCells }
	raw,err:=base64.RawURLEncoding.DecodeString(parts[2])
	if err!=nil || len(raw)>700 { return "",nil,ErrStructuralSeedCells }
	var encoded []string
	if json.Unmarshal(raw,&encoded)!=nil || len(encoded)>64 { return "",nil,ErrStructuralSeedCells }
	path:=make([]string,len(encoded))
	for i,part:=range encoded {
		key,err:=base64.RawURLEncoding.DecodeString(part)
		if err!=nil { return "",nil,ErrStructuralSeedCells }
		path[i]=string(key)
	}
	canonical,err:=structuralSeedCellName(parts[1],path)
	if err!=nil || canonical!=name { return "",nil,ErrStructuralSeedCells }
	return parts[1],path,nil
}

// A collapsed native ancestor or '*' default is an exact writer. At an
// explicit subtree, all leaves must agree before it is usable as one atomic
// scalar/array writer. Mixed subtrees are split by the object walker below;
// a mixed writer subtree under an atomic array refuses without an invented
// composite winner. The full original version tree remains in metadata cells.
func structuralSeedExactWriter(versions *anyenc.Value,path []string) (string,error) {
	cur:=versions
	for _,key:=range path {
		if cur==nil { return "",ErrStructuralSeedCellWriter }
		if cur.Type()==anyenc.TypeString {
			id:=cur.GetString()
			if !structuralHistoryID(id) { return "",ErrStructuralSeedCellWriter }
			return id,nil
		}
		if cur.Type()!=anyenc.TypeObject { return "",ErrStructuralSeedCellWriter }
		next:=cur.Get(key)
		if next==nil {
			next=cur.Get("*")
			if next==nil || next.Type()!=anyenc.TypeString { return "",ErrStructuralSeedCellWriter }
			id:=next.GetString()
			if !structuralHistoryID(id) { return "",ErrStructuralSeedCellWriter }
			return id,nil
		}
		cur=next
	}
	var writer string
	remaining:=65536
	var walk func(*anyenc.Value,int) error
	walk=func(v *anyenc.Value,depth int) error {
		if v==nil || depth>64 || remaining<=0 { return ErrStructuralSeedCellWriter }
		remaining--
		if v.Type()==anyenc.TypeString {
			id:=v.GetString()
			if !structuralHistoryID(id) || (writer!="" && writer!=id) { return ErrStructuralSeedCellWriter }
			writer=id
			return nil
		}
		if v.Type()!=anyenc.TypeObject { return ErrStructuralSeedCellWriter }
		object,_:=v.Object()
		if object==nil || object.Len()==0 || object.Len()>128 || object.Len()>remaining {
			return ErrStructuralSeedCellWriter
		}
		var first error
		object.Visit(func(_ []byte,item *anyenc.Value){
			if first==nil { first=walk(item,depth+1) }
		})
		return first
	}
	if err:=walk(cur,0);err!=nil || writer=="" { return "",ErrStructuralSeedCellWriter }
	return writer,nil
}

// Join the supplied leaf index to the complete canonical _ver tree. Hidden
// defaults, missing summaries and non-covered writers cannot disappear merely
// because no currently present content field happens to consult them.
func structuralSeedVersionLeaves(versions *anyenc.Value,covered map[string]bool,
	limits crdt.StructuralSeedLimits) ([]NativeVersionLeaf,error) {
	var leaves []NativeVersionLeaf
	remaining:=limits.Nodes
	var walk func(*anyenc.Value,[]string) error
	walk=func(value *anyenc.Value,path []string) error {
		if value==nil || len(path)>limits.Depth || remaining<=0 { return crdt.ErrStructuralSeedBound }
		remaining--
		if value.Type()==anyenc.TypeString {
			id:=value.GetString()
			if len(path)==0 || !structuralHistoryID(id) || !covered[id] { return ErrStructuralSeedCellWriter }
			leaves=append(leaves,NativeVersionLeaf{Path:append([]string(nil),path...),WriterCID:id})
			return nil
		}
		if value.Type()!=anyenc.TypeObject { return ErrStructuralSeedCellWriter }
		object,_:=value.Object()
		if object==nil || object.Len()==0 || object.Len()>limits.ObjectKeys || object.Len()>remaining {
			return crdt.ErrStructuralSeedBound
		}
		keys:=make([]string,0,object.Len())
		values:=make(map[string]*anyenc.Value,object.Len())
		object.Visit(func(key []byte,item *anyenc.Value){ name:=string(key);keys=append(keys,name);values[name]=item })
		sort.Strings(keys)
		for _,key:=range keys {
			if len(key)>limits.KeyBytes { return crdt.ErrStructuralSeedBound }
			next:=append(append([]string(nil),path...),key)
			if err:=walk(values[key],next);err!=nil { return err }
		}
		return nil
	}
	if err:=walk(versions,nil);err!=nil { return nil,err }
	return leaves,nil
}

func (b *structuralSeedCellBudget) add(fields map[string]structural.Field,kind string,path []string,
	present bool,value *anyenc.Value,writer string,seedLimits crdt.StructuralSeedLimits) error {
	if len(fields)>=b.limits.Fields || !structuralHistoryID(writer) { return crdt.ErrStructuralSeedBound }
	name,err:=structuralSeedCellName(kind,path)
	if err!=nil { return err }
	if _,exists:=fields[name];exists { return ErrStructuralSeedCells }
	var raw []byte
	if present {
		if value==nil { return ErrStructuralSeedCells }
		cellLimits:=seedLimits
		if cellLimits.RowBytes>b.limits.ValueBytes { cellLimits.RowBytes=b.limits.ValueBytes }
		raw,err=crdt.CanonicalStructuralSeedValue(value,cellLimits)
		if err!=nil { return err }
	} else if value!=nil { return ErrStructuralSeedCells }
	charge:=len(name)+len(raw)+len(writer)+128
	if charge>b.limits.TotalBytes-b.retained { return crdt.ErrStructuralSeedBound }
	b.retained+=charge
	fields[name]=structural.Field{Present:present,Value:raw,Writer:writer}
	return nil
}

func (b *structuralSeedCellBudget) object(fields map[string]structural.Field,value,versions *anyenc.Value,
	path []string,epoch string,seedLimits crdt.StructuralSeedLimits,depth int) error {
	if depth>seedLimits.Depth || value==nil || value.Type()!=anyenc.TypeObject { return ErrStructuralSeedCells }
	object,_:=value.Object()
	if object==nil || object.Len()>seedLimits.ObjectKeys { return crdt.ErrStructuralSeedBound }
	arena:=&anyenc.Arena{}
	// This shape cell attests only to the activation's exact representation.
	// It does not claim the activation authored any ordinary field content.
	if err:=b.add(fields,"object",path,true,arena.NewObject(),epoch,seedLimits);err!=nil { return err }
	keys:=make([]string,0,object.Len())
	values:=make(map[string]*anyenc.Value,object.Len())
	object.Visit(func(key []byte,item *anyenc.Value){ name:=string(key);keys=append(keys,name);values[name]=item })
	sort.Strings(keys)
	for _,key:=range keys {
		item:=values[key]
		if len(path)==0 && (key=="id" || strings.HasPrefix(key,"_")) { continue }
		if len(key)>seedLimits.KeyBytes { return crdt.ErrStructuralSeedBound }
		next:=append(append([]string(nil),path...),key)
		if item!=nil && item.Type()==anyenc.TypeObject {
			if err:=b.object(fields,item,versions,next,epoch,seedLimits,depth+1);err!=nil { return err }
			continue
		}
		writer,err:=structuralSeedExactWriter(versions,next)
		if err!=nil { return err }
		if err:=b.add(fields,"value",next,true,item,writer,seedLimits);err!=nil { return err }
	}
	return nil
}

// This inverse is deliberately limited to an owned NEWLY BUILT seed row.
// It is not a public decoder for caller-controlled projection cells, a way to
// restore tombstones, or a current editor materializer after structural edits.
// Its parser inputs were just produced by the bounded canonical native encoder.
func structuralSeedCellsRoundTrip(row structural.Row,epoch string,seedLimits crdt.StructuralSeedLimits) ([]byte,error) {
	if !seedLimits.Valid() || len(row.Fields)==0 || len(row.Fields)>structural.DefaultLimits().Fields ||
		row.ID!=row.OriginID || row.BirthCID!=row.StateWriter || !structuralHistoryID(row.ID) {
		return nil,ErrStructuralSeedCells
	}
	arena:=&anyenc.Arena{}
	root:=arena.NewObject()
	root.Set("id",arena.NewString(row.ID))
	type cell struct { name,kind string;path []string;field structural.Field }
	parsed:=make([]cell,0,len(row.Fields))
	for name,field:=range row.Fields {
		kind,path,err:=structuralSeedCellPath(name)
		if err!=nil || !structuralHistoryID(field.Writer) { return nil,ErrStructuralSeedCells }
		if (kind=="object" || kind=="meta") && field.Writer!=epoch { return nil,ErrStructuralSeedCells }
		if (kind=="object" || kind=="meta") && !field.Present { return nil,ErrStructuralSeedCells }
		if !field.Present && len(field.Value)!=0 { return nil,ErrStructuralSeedCells }
		parsed=append(parsed,cell{name,kind,path,field})
	}
	sort.Slice(parsed,func(i,j int)bool{
		if len(parsed[i].path)!=len(parsed[j].path) { return len(parsed[i].path)<len(parsed[j].path) }
		return parsed[i].name<parsed[j].name
	})
	objects:=make(map[string]*anyenc.Value)
	rootName,_:=structuralSeedCellName("object",nil)
	objects[rootName]=root
	rootShape:=false
	for _,entry:=range parsed {
		if !entry.field.Present { continue }
		if len(entry.field.Value)==0 || len(entry.field.Value)>seedLimits.RowBytes { return nil,ErrStructuralSeedCells }
		parser:=&anyenc.Parser{}
		value,err:=parser.Parse(entry.field.Value)
		if err!=nil { return nil,ErrStructuralSeedCells }
		canonical,err:=crdt.CanonicalStructuralSeedValue(value,seedLimits)
		if err!=nil || !bytes.Equal(canonical,entry.field.Value) { return nil,ErrStructuralSeedCells }
		if entry.kind=="meta" {
			key:=entry.path[0]
			if key!=crdt.VersionsKey && key!=crdt.TracesKey && key!="_deletedAt" { return nil,ErrStructuralSeedCells }
			if root.Get(key)!=nil { return nil,ErrStructuralSeedCells }
			root.Set(key,value)
			continue
		}
		if len(entry.path)==0 {
			object,err:=value.Object()
			if entry.kind!="object" || rootShape || err!=nil || object.Len()!=0 { return nil,ErrStructuralSeedCells }
			rootShape=true
			continue
		}
		if entry.path[0]=="id" || strings.HasPrefix(entry.path[0],"_") { return nil,ErrStructuralSeedCells }
		parentName,err:=structuralSeedCellName("object",entry.path[:len(entry.path)-1])
		if err!=nil { return nil,err }
		parent:=objects[parentName]
		key:=entry.path[len(entry.path)-1]
		if parent==nil || parent.Get(key)!=nil { return nil,ErrStructuralSeedCells }
		if entry.kind=="object" {
			object,err:=value.Object()
			if err!=nil || object.Len()!=0 { return nil,ErrStructuralSeedCells }
			objects[entry.name]=value
		} else if value.Type()==anyenc.TypeObject { return nil,ErrStructuralSeedCells }
		parent.Set(key,value)
	}
	if !rootShape || root.Get(crdt.VersionsKey)==nil { return nil,ErrStructuralSeedCells }
	for _,entry:=range parsed {
		if entry.kind!="value" { continue }
		if !entry.field.Present && root.Get(entry.path...)!=nil { return nil,ErrStructuralSeedCells }
		writer,err:=structuralSeedExactWriter(root.Get(crdt.VersionsKey),entry.path)
		if err!=nil || writer!=entry.field.Writer { return nil,ErrStructuralSeedCellWriter }
	}
	return crdt.CanonicalStructuralSeedValue(root,seedLimits)
}

// The verified prefix has already authenticated every encrypted native record,
// reproduced the ordinary legacy projection and compared the signed seed.
// This function turns those SAME rows into reversible field/shape cells. It
// creates no signature, writer lease, marker binding, database or native effect.
func structuralBuildNativeSeedCells(verified *structuralVerifiedActivationPrefix,
	seedLimits crdt.StructuralSeedLimits,limits structural.Limits) (*structuralNativeSeedCells,error) {
	if verified==nil || !seedLimits.Valid() || !structuralSeedCellLimits(limits) ||
		verified.history.Scope.Dataset!="editor_blocks" ||
		verified.manifest.Scope!=verified.history.Scope ||
		!structuralHistoryID(verified.history.Activation) ||
		len(verified.rows)>seedLimits.Rows || len(verified.rows)>limits.Records ||
		len(verified.manifest.CoveredInputIDs)==0 ||
		len(verified.manifest.CoveredInputIDs)>=limits.CheckpointIDs ||
		!structuralActivationRowsEqual(verified.rows,verified.manifest.Rows) {
		return nil,ErrStructuralSeedCells
	}
	epoch:=verified.history.Activation
	ancestors:=append([]string(nil),verified.manifest.CoveredInputIDs...)
	ancestors=append(ancestors,epoch)
	sort.Strings(ancestors)
	if !structuralHistoryUnique(ancestors) { return nil,ErrStructuralSeedCells }
	covered:=make(map[string]bool,len(ancestors))
	for _,id:=range ancestors {
		if !structuralHistoryID(id) { return nil,ErrStructuralSeedCells }
		covered[id]=true
	}
	if !covered[verified.history.Scope.ObjectID] { return nil,ErrStructuralSeedCells }
	result:=&structuralNativeSeedCells{
		contract:StructuralNativeSeedCellsContract,
		checkpoint:structural.Checkpoint{Scope:verified.history.Scope,Activation:epoch,Ancestors:ancestors},
		requiresEditorSemantics:true,
	}
	budget:=structuralSeedCellBudget{limits:limits}
	seen:=make(map[string]bool,len(verified.rows))
	for _,source:=range verified.rows {
		if seen[source.ID] || !structuralHistoryID(source.ID) || !covered[source.CreationCID] ||
			len(source.CanonicalValue)==0 || len(source.CanonicalValue)>seedLimits.RowBytes ||
			source.CanonicalValue[0]!=byte(anyenc.TypeObject) ||
			structuralHistoryDigest(source.CanonicalValue)!=source.CanonicalSHA256 {
			return nil,ErrStructuralSeedCells
		}
		seen[source.ID]=true
		if len(source.CanonicalValue)+len(source.ID)+256>limits.TotalBytes-budget.retained {
			return nil,crdt.ErrStructuralSeedBound
		}
		budget.retained+=len(source.CanonicalValue)+len(source.ID)+256
		parser:=&anyenc.Parser{}
		value,err:=parser.Parse(source.CanonicalValue)
		if err!=nil || value==nil || value.GetString("id")!=source.ID { return nil,ErrStructuralSeedCells }
		canonical,err:=crdt.CanonicalStructuralSeedValue(value,seedLimits)
		if err!=nil || !bytes.Equal(canonical,source.CanonicalValue) { return nil,ErrStructuralSeedCells }
		versions:=value.Get(crdt.VersionsKey)
		if versions==nil || versions.Type()!=anyenc.TypeObject ||
			versions.GetString("id")!=source.CreationCID ||
			(value.Get("_deletedAt")!=nil)!=source.PermanentlyDeleted {
			return nil,ErrStructuralSeedCells
		}
		leaves,err:=structuralSeedVersionLeaves(versions,covered,seedLimits)
		if err!=nil || len(leaves)!=len(source.Versions) { return nil,errors.Join(ErrStructuralSeedCells,err) }
		for i,leaf:=range leaves {
			want:=source.Versions[i]
			if leaf.WriterCID!=want.WriterCID || len(leaf.Path)!=len(want.Path) { return nil,ErrStructuralSeedCells }
			charge:=len(leaf.WriterCID)+128+16*len(leaf.Path)
			for k,part:=range leaf.Path {
				if part!=want.Path[k] { return nil,ErrStructuralSeedCells }
				charge+=len(part)
			}
			if charge>limits.TotalBytes-budget.retained { return nil,crdt.ErrStructuralSeedBound }
			budget.retained+=charge
		}
		row:=structural.Row{ID:source.ID,OriginID:source.ID,BirthCID:source.CreationCID,
			StateWriter:source.CreationCID,Active:!source.PermanentlyDeleted,
			PermanentlyDeleted:source.PermanentlyDeleted,Fields:map[string]structural.Field{}}
		if err:=budget.object(row.Fields,value,versions,nil,epoch,seedLimits,0);err!=nil { return nil,err }
		object,_:=value.Object()
		var metadataErr error
		object.Visit(func(key []byte,item *anyenc.Value){
			if metadataErr!=nil || !strings.HasPrefix(string(key),"_") { return }
			name:=string(key)
			if name!=crdt.VersionsKey && name!=crdt.TracesKey && name!="_deletedAt" {
				metadataErr=ErrStructuralSeedCells;return
			}
			metadataErr=budget.add(row.Fields,"meta",[]string{name},true,item,epoch,seedLimits)
		})
		if metadataErr!=nil { return nil,metadataErr }
		if len(source.Versions)>seedLimits.Nodes { return nil,crdt.ErrStructuralSeedBound }
		for _,leaf:=range source.Versions {
			if len(leaf.Path)==0 || len(leaf.Path)>seedLimits.Depth ||
				!covered[leaf.WriterCID] { return nil,ErrStructuralSeedCells }
			if leaf.Path[0]=="id" || strings.HasPrefix(leaf.Path[0],"_") { continue }
			defaultLeaf:=false
			for _,part:=range leaf.Path { if part=="*" { defaultLeaf=true } }
			if defaultLeaf || value.Get(leaf.Path...)!=nil { continue }
			writer,err:=structuralSeedExactWriter(versions,leaf.Path)
			if err!=nil || writer!=leaf.WriterCID { return nil,ErrStructuralSeedCellWriter }
			if err:=budget.add(row.Fields,"value",leaf.Path,false,nil,writer,seedLimits);err!=nil { return nil,err }
		}
		for _,field:=range row.Fields {
			if !covered[field.Writer] { return nil,ErrStructuralSeedCellWriter }
		}
		inverse,err:=structuralSeedCellsRoundTrip(row,epoch,seedLimits)
		if err!=nil || !bytes.Equal(inverse,source.CanonicalValue) { return nil,errors.Join(ErrStructuralSeedCells,err) }
		result.checkpoint.Rows=append(result.checkpoint.Rows,row)
		if source.PermanentlyDeleted { result.checkpoint.PermanentIDs=append(result.checkpoint.PermanentIDs,source.ID) }
		owned:=source
		owned.CanonicalValue=bytes.Clone(source.CanonicalValue)
		owned.Versions=make([]NativeVersionLeaf,len(source.Versions))
		for i,leaf:=range source.Versions {
			owned.Versions[i]=NativeVersionLeaf{Path:append([]string(nil),leaf.Path...),WriterCID:leaf.WriterCID}
		}
		result.nativeRows=append(result.nativeRows,owned)
	}
	sort.Slice(result.checkpoint.Rows,func(i,j int)bool{return result.checkpoint.Rows[i].ID<result.checkpoint.Rows[j].ID})
	sort.Strings(result.checkpoint.PermanentIDs)
	// The original reducer validates identity/provenance/field bounds without
	// running a historical test or admitting editor semantics. Bindings are
	// intentionally incomplete here; no public read/commit exposes this seed.
	if _,err:=structural.ProjectNativeWindow(result.checkpoint,nil,[]string{epoch},limits);err!=nil { return nil,err }
	raw,err:=json.Marshal(result.checkpoint)
	if err!=nil || len(raw)>limits.TotalBytes { return nil,crdt.ErrStructuralSeedBound }
	result.representationSHA256=structuralHistoryDigest(raw)
	return result,nil
}
