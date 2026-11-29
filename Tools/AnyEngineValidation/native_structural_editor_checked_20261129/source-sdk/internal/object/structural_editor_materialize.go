package object

import (
	"bytes"
	"errors"
	"sort"
	"strings"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

var ErrStructuralEditorCells = errors.New("object: structural editor cell grammar refused")

// This is an explicitly derived CONTENT value, not a native CRDT row or a
// replacement for its _ver/_traces history. Raw native seed provenance remains
// in the verified seed; complete current cells/receipts remain in the reducer.
// Only the known nav.parentId field can be resolved through exact lineage.
type structuralProjectedEditorContent struct {
	ID, OriginID, BirthCID, StateWriter string
	SeedOriginID string
	CanonicalContent []byte
	ContentSHA256 string
	ParentCapturedID, ParentOriginID, ParentCurrentID string
}

type structuralEditorLineage struct {
	ID, OriginID, BirthCID, StateWriter string
	Active, PermanentlyDeleted bool
}

type structuralEditorMaterialization struct {
	blocks []structuralNativeEditorBlock
	content []structuralProjectedEditorContent
	lineage []structuralEditorLineage
	observedBindings []structural.Binding
	// This DATA helper is not an atomic group validator or read authority.
	// A protected caller must validate EVERY tentative group and the current
	// native frontier before it may store or expose a qualified projection.
	requiresWholeGroupAndNativeAdmission bool
}

func structuralEditorMetadata(row structural.Row) (map[string]structural.Field,error) {
	result:=make(map[string]structural.Field)
	for name,field:=range row.Fields {
		kind,path,err:=structuralSeedCellPath(name)
		if err!=nil { return nil,ErrStructuralEditorCells }
		if kind!="meta" { continue }
		if len(path)!=1 || (path[0]!=crdt.VersionsKey && path[0]!=crdt.TracesKey && path[0]!="_deletedAt") {
			return nil,ErrStructuralEditorCells
		}
		result[name]=field
	}
	return result,nil
}

func structuralEditorCellValue(raw []byte,kind string,seedLimits crdt.StructuralSeedLimits,
	limits structural.Limits) (*anyenc.Value,error) {
	if len(raw)==0 || len(raw)>limits.ValueBytes || len(raw)>seedLimits.RowBytes {
		return nil,ErrStructuralEditorCells
	}
	// Canonical cells are never compressed/inverted. Reject the sole
	// top-level expansion tag BEFORE Parser.Parse copies/decodes the input.
	// The pinned original parser refuses compressed values at nested depth.
	switch anyenc.Type(raw[0]) {
	case anyenc.TypeNull,anyenc.TypeNumber,anyenc.TypeString,anyenc.TypeFalse,anyenc.TypeTrue,
		anyenc.TypeArray,anyenc.TypeObject,anyenc.TypeBinary,anyenc.TypeVectorF32,
		anyenc.TypeObjectID,anyenc.TypeDateTime:
	default:
		return nil,ErrStructuralEditorCells
	}
	parser:=&anyenc.Parser{}
	value,err:=parser.Parse(raw)
	if err!=nil || value==nil { return nil,ErrStructuralEditorCells }
	cellLimits:=seedLimits
	if cellLimits.RowBytes>limits.ValueBytes { cellLimits.RowBytes=limits.ValueBytes }
	canonical,err:=crdt.CanonicalStructuralSeedValue(value,cellLimits)
	if err!=nil || !bytes.Equal(canonical,raw) { return nil,ErrStructuralEditorCells }
	if kind=="object" {
		object,err:=value.Object()
		if err!=nil || object==nil || object.Len()!=0 { return nil,ErrStructuralEditorCells }
	} else if kind!="value" || value.Type()==anyenc.TypeObject { return nil,ErrStructuralEditorCells }
	return value,nil
}

func structuralEditorRowContent(row structural.Row,metadata map[string]structural.Field,
	byID map[string]structural.Row,active map[string]string,seedLimits crdt.StructuralSeedLimits,
	limits structural.Limits) (structuralProjectedEditorContent,error) {
	var empty structuralProjectedEditorContent
	if !row.Active || row.PermanentlyDeleted { return empty,ErrStructuralEditorCells }
	arena:=&anyenc.Arena{}
	root:=arena.NewObject()
	root.Set("id",arena.NewString(row.ID))
	type cell struct { name,kind string;path []string;field structural.Field }
	entries:=make([]cell,0,len(row.Fields))
	actualMetadata:=0
	for name,field:=range row.Fields {
		kind,path,err:=structuralSeedCellPath(name)
		if err!=nil || !structuralHistoryID(field.Writer) ||
			(!field.Present && len(field.Value)!=0) ||
			(field.Present && (len(field.Value)==0 || len(field.Value)>limits.ValueBytes)) {
			return empty,ErrStructuralEditorCells
		}
		if kind=="meta" {
			expected,ok:=metadata[name]
			// A restored physical row may be newly born, but its old native
			// seed metadata BYTES are immutable provenance, not new _ver.
			if !ok || !field.Present || !expected.Present || !bytes.Equal(field.Value,expected.Value) {
				return empty,ErrStructuralEditorCells
			}
			actualMetadata++
			continue
		}
		if (kind=="object" && !field.Present) ||
			(len(path)>0 && (path[0]=="id" || strings.HasPrefix(path[0],"_"))) {
			return empty,ErrStructuralEditorCells
		}
		entries=append(entries,cell{name,kind,path,field})
	}
	if actualMetadata!=len(metadata) { return empty,ErrStructuralEditorCells }
	sort.Slice(entries,func(i,j int)bool{
		if len(entries[i].path)!=len(entries[j].path) { return len(entries[i].path)<len(entries[j].path) }
		return entries[i].name<entries[j].name
	})
	rootName,_:=structuralSeedCellName("object",nil)
	objects:=map[string]*anyenc.Value{rootName:root}
	rootShape:=false
	for _,entry:=range entries {
		if !entry.field.Present { continue }
		value,err:=structuralEditorCellValue(entry.field.Value,entry.kind,seedLimits,limits)
		if err!=nil { return empty,err }
		if len(entry.path)==0 {
			if entry.kind!="object" || rootShape { return empty,ErrStructuralEditorCells }
			rootShape=true
			continue
		}
		parentName,err:=structuralSeedCellName("object",entry.path[:len(entry.path)-1])
		if err!=nil { return empty,err }
		parent:=objects[parentName]
		key:=entry.path[len(entry.path)-1]
		if parent==nil || parent.Get(key)!=nil { return empty,ErrStructuralEditorCells }
		if entry.kind=="object" { objects[entry.name]=value }
		parent.Set(key,value)
	}
	if !rootShape { return empty,ErrStructuralEditorCells }
	for _,entry:=range entries {
		if !entry.field.Present && root.Get(entry.path...)!=nil { return empty,ErrStructuralEditorCells }
	}
	out:=structuralProjectedEditorContent{
		ID:row.ID,OriginID:row.OriginID,BirthCID:row.BirthCID,StateWriter:row.StateWriter,
	}
	nav:=root.Get("nav")
	if nav==nil || nav.Type()!=anyenc.TypeObject { return empty,ErrStructuralEditorTopology }
	if parent:=nav.Get("parentId");parent!=nil {
		if parent.Type()!=anyenc.TypeString { return empty,ErrStructuralEditorTopology }
		rawParent:=parent.GetString()
		if rawParent!="" {
			captured,ok:=byID[rawParent]
			if !ok { return empty,ErrStructuralEditorTopology }
			currentID,ok:=active[captured.OriginID]
			if !ok { return empty,ErrStructuralEditorTopology }
			out.ParentCapturedID=rawParent
			out.ParentOriginID=captured.OriginID
			out.ParentCurrentID=currentID
			// This is an explicit derived view substitution. The captured
			// cell, its writer and unknown fields are never rewritten.
			nav.Set("parentId",arena.NewString(currentID))
		}
	}
	raw,err:=crdt.CanonicalStructuralSeedValue(root,seedLimits)
	if err!=nil { return empty,err }
	out.CanonicalContent=raw
	out.ContentSHA256=structuralHistoryDigest(raw)
	return out,nil
}

func structuralProjectedEditorBlock(content structuralProjectedEditorContent,seedLimits crdt.StructuralSeedLimits) (structuralNativeEditorBlock,error) {
	// Reuse the closed content-shape reader with explicit derived provenance.
	// No native raw-row digest or seed row index is fabricated.
	row:=StructuralNativeLegacyRow{ID:content.ID,CanonicalValue:content.CanonicalContent,
		CanonicalSHA256:content.ContentSHA256}
	block,err:=structuralEditorNativeBlock(row,-1,seedLimits)
	if err!=nil { return structuralNativeEditorBlock{},err }
	block.NativeRowIndex=-1
	block.NativeSHA256=""
	return block,nil
}

// Materialize DATA from a complete folded row set. This function cannot bless
// a caller-mutated Projection: it returns an explicitly unqualified result.
// A later protected native-group fold must call the deterministic checks before
// EACH whole group is accepted, then join the real current native frontier.
func structuralMaterializeEditorData(seed *structuralNativeEditorSeed,rows []structural.Row,
	seedLimits crdt.StructuralSeedLimits,limits structural.Limits) (*structuralEditorMaterialization,error) {
	if seed==nil || seed.contract!=StructuralNativeEditorSeedContract || seed.cells==nil ||
		seed.cells.requiresEditorSemantics || !seed.requiresVerifiedProjection ||
		!seedLimits.Valid() || !structuralSeedCellLimits(limits) ||
		len(rows)>limits.Records || len(seed.cells.checkpoint.Rows)>limits.Records {
		return nil,ErrStructuralEditorCells
	}
	budget:=&structuralEditorBudget{remaining:limits.TotalBytes}
	byID:=make(map[string]structural.Row,len(rows))
	active:=make(map[string]string,len(rows))
	deadOrigins:=make(map[string]bool)
	for _,row:=range rows {
		if !structuralHistoryID(row.ID) || !structuralHistoryID(row.OriginID) ||
			!structuralHistoryID(row.BirthCID) || !structuralHistoryID(row.StateWriter) ||
			len(row.Fields)==0 || len(row.Fields)>limits.Fields || (row.Active && row.PermanentlyDeleted) {
			return nil,ErrStructuralEditorCells
		}
		if _,ok:=byID[row.ID];ok { return nil,ErrStructuralEditorCells }
		if err:=budget.add(len(row.ID)+len(row.OriginID)+len(row.BirthCID)+len(row.StateWriter)+128);err!=nil { return nil,err }
		for name,field:=range row.Fields {
			if len(name)>1024 || len(field.Value)>limits.ValueBytes || !structuralHistoryID(field.Writer) {
				return nil,ErrStructuralEditorCells
			}
			if err:=budget.add(len(name)+len(field.Value)+len(field.Writer)+128);err!=nil { return nil,err }
		}
		byID[row.ID]=row
		if row.PermanentlyDeleted { deadOrigins[row.OriginID]=true }
		if row.Active {
			if _,ok:=active[row.OriginID];ok { return nil,ErrStructuralEditorCells }
			active[row.OriginID]=row.ID
		}
	}
	for _,row:=range rows {
		origin,ok:=byID[row.OriginID]
		if !ok || origin.ID!=origin.OriginID || (row.Active && deadOrigins[row.OriginID]) {
			return nil,ErrStructuralEditorCells
		}
	}
	seedByID:=make(map[string]structural.Row,len(seed.cells.checkpoint.Rows))
	for _,row:=range seed.cells.checkpoint.Rows {
		actual,ok:=byID[row.ID]
		if !ok || actual.OriginID!=row.OriginID || actual.BirthCID!=row.BirthCID ||
			(row.PermanentlyDeleted && !actual.PermanentlyDeleted) {
			return nil,ErrStructuralEditorCells
		}
		seedByID[row.ID]=row
	}
	result:=&structuralEditorMaterialization{requiresWholeGroupAndNativeAdmission:true}
	ids:=make([]string,0,len(rows))
	for id:=range byID { ids=append(ids,id) }
	sort.Strings(ids)
	for _,id:=range ids {
		row:=byID[id]
		result.lineage=append(result.lineage,structuralEditorLineage{
			ID:row.ID,OriginID:row.OriginID,BirthCID:row.BirthCID,StateWriter:row.StateWriter,
			Active:row.Active,PermanentlyDeleted:row.PermanentlyDeleted,
		})
		if !row.Active { continue }
		var metadata map[string]structural.Field
		seedOrigin,hasSeedOrigin:=seedByID[row.OriginID]
		if hasSeedOrigin {
			var err error
			metadata,err=structuralEditorMetadata(seedOrigin)
			if err!=nil { return nil,err }
		}
		content,err:=structuralEditorRowContent(row,metadata,byID,active,seedLimits,limits)
		if err!=nil { return nil,err }
		if hasSeedOrigin { content.SeedOriginID=row.OriginID }
		block,err:=structuralProjectedEditorBlock(content,seedLimits)
		if err!=nil { return nil,err }
		cost:=len(content.CanonicalContent)+len(content.ID)+len(content.OriginID)+
			len(content.ParentCapturedID)+len(content.ParentOriginID)+len(content.ParentCurrentID)+256+
			len(block.Text.Raw)+len(block.Text.Display)+len(block.ParentID)+len(block.Position)+len(block.Type)
		for _,mark:=range block.Text.Marks { cost+=len(mark.Marker)+64 }
		if err=budget.add(cost);err!=nil { return nil,err }
		result.content=append(result.content,content)
		result.blocks=append(result.blocks,block)
	}
	ordered,err:=structuralEditorDocumentOrder(result.blocks,limits.Records)
	if err!=nil { return nil,err }
	result.blocks=ordered
	// Observation only: this derives current fragments from actual content.
	// It does not overwrite the fold's binding history or authorize a new,
	// removed, restored or moved marker. The operation validator owns that
	// explicit binding lifecycle comparison before any publication.
	result.observedBindings,err=structuralEditorSeedBindings(result.blocks,seed.cells.checkpoint.Scope,
		seed.cells.checkpoint.Activation,limits,budget)
	if err!=nil { return nil,err }
	return result,nil
}
