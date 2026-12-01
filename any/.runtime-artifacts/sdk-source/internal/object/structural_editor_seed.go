package object

import (
	"encoding/json"
	"errors"
	"sort"
	"strings"
	"unicode/utf16"
	"unicode/utf8"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

const StructuralNativeEditorSeedContract = "pinkha-structural-native-editor-seed-v1"

var (
	ErrStructuralEditorTopology = errors.New("object: structural editor topology unsupported")
	ErrStructuralEditorAmbiguousMarker = errors.New("object: structural editor marker fragments ambiguous")
)

// These are transient projections of the exact native seed. Canonical row bytes
// and all unknown fields remain in cells.nativeRows; display never replaces the
// native Markdown field. UTF16 ranges are current capture coordinates only.
type structuralNativeEditorBlock struct {
	ID, Type, ParentID, Position string
	Text structuralEditorInline
	NativeRowIndex int
	NativeSHA256 string
}

type structuralNativeEditorSeed struct {
	contract string
	cells *structuralNativeSeedCells
	blocks []structuralNativeEditorBlock
	checkpointSHA256 string
	// Seed representation/marker validation is not replay qualification,
	// current-writer authority or a public feature/capability grant.
	requiresVerifiedProjection bool
}

type structuralEditorBudget struct { remaining int }

func (b *structuralEditorBudget) add(n int) error {
	if n<0 || n>b.remaining { return ErrStructuralEditorBound }
	b.remaining-=n
	return nil
}

func structuralEditorExistingSeedCost(cells *structuralNativeSeedCells,limits structural.Limits) (*structuralEditorBudget,error) {
	if cells==nil || cells.contract!=StructuralNativeSeedCellsContract ||
		!cells.requiresEditorSemantics || len(cells.checkpoint.Bindings)!=0 ||
		len(cells.nativeRows)>limits.Records || len(cells.checkpoint.Rows)!=len(cells.nativeRows) {
		return nil,ErrStructuralSeedCells
	}
	b:=&structuralEditorBudget{remaining:limits.TotalBytes}
	for _,id:=range cells.checkpoint.Ancestors {
		if err:=b.add(len(id)+16);err!=nil { return nil,err }
	}
	for _,r:=range cells.checkpoint.Rows {
		if err:=b.add(len(r.ID)+len(r.OriginID)+len(r.BirthCID)+len(r.StateWriter)+128);err!=nil { return nil,err }
		for name,f:=range r.Fields {
			if err:=b.add(len(name)+len(f.Writer)+len(f.Value)+128);err!=nil { return nil,err }
		}
	}
	for _,r:=range cells.nativeRows {
		if err:=b.add(len(r.ID)+len(r.CreationCID)+len(r.CanonicalValue)+256);err!=nil { return nil,err }
		for _,leaf:=range r.Versions {
			n:=len(leaf.WriterCID)+128+16*len(leaf.Path)
			for _,part:=range leaf.Path { n+=len(part) }
			if err:=b.add(n);err!=nil { return nil,err }
		}
	}
	return b,nil
}

func structuralEditorNativeString(value *anyenc.Value,key string,required bool,limit int) (string,error) {
	v:=value.Get(key)
	if v==nil {
		if required { return "",ErrStructuralEditorTopology }
		return "",nil
	}
	if v.Type()!=anyenc.TypeString { return "",ErrStructuralEditorTopology }
	s:=v.GetString()
	if len(s)>limit || !utf8.ValidString(s) || strings.IndexByte(s,0)>=0 {
		return "",ErrStructuralEditorTopology
	}
	if required && s=="" { return "",ErrStructuralEditorTopology }
	return strings.Clone(s),nil
}

func structuralEditorNativeBlock(row StructuralNativeLegacyRow,index int,seedLimits crdt.StructuralSeedLimits) (structuralNativeEditorBlock,error) {
	var empty structuralNativeEditorBlock
	if row.PermanentlyDeleted || len(row.CanonicalValue)==0 ||
		len(row.CanonicalValue)>seedLimits.RowBytes ||
		structuralHistoryDigest(row.CanonicalValue)!=row.CanonicalSHA256 {
		return empty,ErrStructuralSeedCells
	}
	parser:=&anyenc.Parser{}
	value,err:=parser.Parse(row.CanonicalValue)
	if err!=nil || value==nil || value.Type()!=anyenc.TypeObject ||
		value.GetString("id")!=row.ID { return empty,ErrStructuralSeedCells }
	kind,err:=structuralEditorNativeString(value,"type",true,64)
	if err!=nil { return empty,err }
	text:=value.Get("text")
	raw:=""
	if text!=nil {
		if text.Type()!=anyenc.TypeString { return empty,ErrStructuralEditorMarkup }
		raw=text.GetString()
	}
	if style:=value.Get("style");style!=nil && style.Type()!=anyenc.TypeObject {
		return empty,ErrStructuralEditorTopology
	}
	nav:=value.Get("nav")
	if nav==nil || nav.Type()!=anyenc.TypeObject { return empty,ErrStructuralEditorTopology }
	parent,err:=structuralEditorNativeString(nav,"parentId",false,1024)
	if err!=nil { return empty,err }
	// The actual native create/modify handler requires a nonempty nav.pos.
	// An absent, empty or non-string position cannot certify this editor shape.
	if pos:=nav.Get("pos");pos==nil || pos.Type()!=anyenc.TypeString { return empty,ErrStructuralEditorTopology }
	position,err:=structuralEditorNativeString(nav,"pos",true,512)
	if err!=nil { return empty,err }
	projected,err:=structuralParseEditorInline(raw,kind=="code")
	if err!=nil { return empty,err }
	return structuralNativeEditorBlock{
		ID:strings.Clone(row.ID),Type:kind,ParentID:parent,Position:position,Text:projected,
		NativeRowIndex:index,NativeSHA256:row.CanonicalSHA256,
	},nil
}

// The current ANY API orders siblings lexicographically by nav.pos then uses
// its input order for equal positions and appends unreachable rows. Those
// ambiguous cases are not upgraded into a replicated structural checkpoint:
// this adapter requires a complete rooted acyclic tree and unique sibling
// positions. It does not silently discard an unreachable marker copy.
func structuralEditorDocumentOrder(blocks []structuralNativeEditorBlock,limit int) ([]structuralNativeEditorBlock,error) {
	if len(blocks)>limit { return nil,ErrStructuralEditorBound }
	byID:=make(map[string]int,len(blocks))
	children:=make(map[string][]int,len(blocks)+1)
	for i,block:=range blocks {
		if !structuralHistoryID(block.ID) { return nil,ErrStructuralEditorTopology }
		if _,ok:=byID[block.ID];ok { return nil,ErrStructuralEditorTopology }
		byID[block.ID]=i
	}
	for i,block:=range blocks {
		if block.ParentID!="" {
			if _,ok:=byID[block.ParentID];!ok { return nil,ErrStructuralEditorTopology }
		}
		children[block.ParentID]=append(children[block.ParentID],i)
	}
	for _,indexes:=range children {
		sort.Slice(indexes,func(i,j int)bool{return blocks[indexes[i]].Position<blocks[indexes[j]].Position})
		for i:=1;i<len(indexes);i++ {
			if blocks[indexes[i-1]].Position==blocks[indexes[i]].Position { return nil,ErrStructuralEditorTopology }
		}
	}
	ordered:=make([]structuralNativeEditorBlock,0,len(blocks))
	stack:=make([]int,0,len(blocks))
	roots:=children[""]
	for i:=len(roots)-1;i>=0;i-- { stack=append(stack,roots[i]) }
	visited:=make(map[string]bool,len(blocks))
	for len(stack)>0 {
		index:=stack[len(stack)-1];stack=stack[:len(stack)-1]
		block:=blocks[index]
		if visited[block.ID] { return nil,ErrStructuralEditorTopology }
		visited[block.ID]=true
		ordered=append(ordered,block)
		next:=children[block.ID]
		if len(next)>limit-len(stack) { return nil,ErrStructuralEditorBound }
		for i:=len(next)-1;i>=0;i-- { stack=append(stack,next[i]) }
	}
	if len(ordered)!=len(blocks) { return nil,ErrStructuralEditorTopology }
	return ordered,nil
}

func structuralEditorSeedBindings(blocks []structuralNativeEditorBlock,scope structural.Scope,
	epoch string,limits structural.Limits,budget *structuralEditorBudget) ([]structural.Binding,error) {
	type fragment struct { block,index,start,end,length int }
	matches:=make(map[string][]fragment)
	for index,block:=range blocks {
		length:=len(utf16.Encode([]rune(block.Text.Display)))
		local:=make(map[string]bool,len(block.Text.Marks))
		for _,mark:=range block.Text.Marks {
			spaceID,objectID,err:=structuralEditorMarkerIdentity(mark.Marker)
			if err!=nil || spaceID!=scope.SpaceID || objectID!=scope.ObjectID {
				return nil,ErrStructuralEditorMarker
			}
			if local[mark.Marker] { return nil,ErrStructuralEditorAmbiguousMarker }
			local[mark.Marker]=true
			if mark.StartUTF16<0 || mark.LengthUTF16<=0 ||
				mark.StartUTF16>length || mark.LengthUTF16>length-mark.StartUTF16 {
				return nil,ErrStructuralEditorMarker
			}
			items,exists:=matches[mark.Marker]
			if !exists && len(matches)>=limits.Bindings { return nil,ErrStructuralEditorBound }
			if len(items)>=limits.Targets { return nil,ErrStructuralEditorBound }
			if err=budget.add(len(mark.Marker)+len(block.ID)+128);err!=nil { return nil,err }
			matches[mark.Marker]=append(items,fragment{
				block:index,index:index,start:mark.StartUTF16,end:mark.StartUTF16+mark.LengthUTF16,length:length,
			})
		}
	}
	markers:=make([]string,0,len(matches))
	for marker:=range matches { markers=append(markers,marker) }
	sort.Strings(markers)
	result:=make([]structural.Binding,0,len(markers))
	for _,marker:=range markers {
		fragments:=matches[marker]
		binding:=structural.Binding{Marker:marker,Writer:epoch}
		for i,current:=range fragments {
			if i>0 {
				previous:=fragments[i-1]
				if current.index!=previous.index+1 || previous.end!=previous.length || current.start!=0 {
					return nil,ErrStructuralEditorAmbiguousMarker
				}
			}
			binding.Targets=append(binding.Targets,blocks[current.block].ID)
		}
		if err:=budget.add(len(marker)+len(epoch)+128);err!=nil { return nil,err }
		result=append(result,binding)
	}
	return result,nil
}

// This is the sole constructor in this file. It starts again from the private
// verified prefix, builds owned lossless cells, validates the actual native
// editor row shape/order and derives all in-scope marker fragments. No caller
// supplies a trusted range, binding, current block ID or mutable Projection.
func structuralBuildNativeEditorSeed(verified *structuralVerifiedActivationPrefix,
	seedLimits crdt.StructuralSeedLimits,limits structural.Limits) (*structuralNativeEditorSeed,error) {
	cells,err:=structuralBuildNativeSeedCells(verified,seedLimits,limits)
	if err!=nil { return nil,err }
	budget,err:=structuralEditorExistingSeedCost(cells,limits)
	if err!=nil { return nil,err }
	blocks:=make([]structuralNativeEditorBlock,0,len(cells.nativeRows))
	for i,row:=range cells.nativeRows {
		if row.PermanentlyDeleted { continue }
		block,err:=structuralEditorNativeBlock(row,i,seedLimits)
		if err!=nil { return nil,err }
		cost:=len(block.ID)+len(block.Type)+len(block.ParentID)+len(block.Position)+
			len(block.Text.Raw)+len(block.Text.Display)+256
		for _,mark:=range block.Text.Marks { cost+=len(mark.Marker)+64 }
		if err=budget.add(cost);err!=nil { return nil,err }
		blocks=append(blocks,block)
	}
	blocks,err=structuralEditorDocumentOrder(blocks,limits.Records)
	if err!=nil { return nil,err }
	bindings,err:=structuralEditorSeedBindings(blocks,cells.checkpoint.Scope,cells.checkpoint.Activation,limits,budget)
	if err!=nil { return nil,err }
	cells.checkpoint.Bindings=bindings
	// Binding.Writer denotes the activation's representation association.
	// Original text/style/nav field writers and full seed _ver are unchanged.
	if _,err=structural.ProjectNativeWindow(cells.checkpoint,nil,[]string{cells.checkpoint.Activation},limits);err!=nil {
		return nil,err
	}
	raw,err:=json.Marshal(cells.checkpoint)
	if err!=nil || len(raw)>limits.TotalBytes { return nil,ErrStructuralEditorBound }
	cells.representationSHA256=structuralHistoryDigest(raw)
	cells.requiresEditorSemantics=false
	return &structuralNativeEditorSeed{
		contract:StructuralNativeEditorSeedContract,cells:cells,blocks:blocks,
		checkpointSHA256:cells.representationSHA256,requiresVerifiedProjection:true,
	},nil
}
