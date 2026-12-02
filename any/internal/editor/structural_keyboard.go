package editor

import (
	"bytes"
	"context"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"sort"
	"strings"
	"unicode/utf16"
	"unicode/utf8"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/space"
)

const StructuralKeyboardContract = "pinkha-structural-keyboard-capture-v1"

// UIKit supplies immutable visible input and exact native observation IDs.
// This is DATA, not permission: capture uses the actual Store; original native
// Prepare/Commit independently recapture every guard/frontier and whole group.
type StructuralKeyboardRequest struct {
	Contract string
	ObjectID string
	EpochCID string
	OperationID string
	Action string
	ExpectedProjectionSHA256 string
	ExpectedNativeParents []string
	BlockID string
	StateWriter string
	ContentSHA256 string
	RawText string
	DraftText string
	SelectionUTF16 int
	SelectionLengthUTF16 int
	PreviousID string
	PreviousStateWriter string
	PreviousContentSHA256 string
	PreviousRawText string
	PreviousDraftText string
}

type StructuralKeyboardProposal struct {
	Contract string
	Request StructuralKeyboardRequest
	Input space.StructuralEditorGroupInput
	FocusID string
	FocusBirth *int
	FocusUTF16 int
	CurrentStoreWriterCheckedAtCapture bool
	CurrentWriterLeaseGranted bool
}

func structuralKeyboardRefusal(message string) error {
	return fmt.Errorf("%w: keyboard %s",space.ErrStructuralEditorProtocol,message)
}

func structuralKeyboardCell(kind string,path ...string) string {
	parts:=make([]string,len(path))
	for i,part:=range path { parts[i]=base64.RawURLEncoding.EncodeToString([]byte(part)) }
	raw,_:=json.Marshal(parts)
	return "native-seed-v1/"+kind+"/"+base64.RawURLEncoding.EncodeToString(raw)
}

func structuralKeyboardString(value string) ([]byte,error) {
	if !utf8.ValidString(value) || len(value)>65536 { return nil,structuralKeyboardRefusal("text byte bound") }
	raw:=(&anyenc.Arena{}).NewString(value).MarshalTo(nil)
	if len(raw)>65536 { return nil,structuralKeyboardRefusal("encoded text byte bound") }
	return raw,nil
}

// UTF-16 offsets come from UIKit, but cannot split a Unicode scalar. Byte
// spelling remains exact, including canonically equivalent distinct strings.
func structuralKeyboardRange(value string,start,length int) (string,string,error) {
	if !utf8.ValidString(value) || start<0 || length<0 { return "","",structuralKeyboardRefusal("UTF16 range") }
	units:=utf16.Encode([]rune(value))
	if start>len(units) || length>len(units)-start { return "","",structuralKeyboardRefusal("UTF16 range") }
	boundary:=func(i int) bool {
		return i==0 || i==len(units) || units[i-1]<0xD800 || units[i-1]>0xDBFF || units[i]<0xDC00 || units[i]>0xDFFF
	}
	if !boundary(start) || !boundary(start+length) { return "","",structuralKeyboardRefusal("split surrogate") }
	return string(utf16.Decode(units[:start])),string(utf16.Decode(units[start+length:])),nil
}

func structuralKeyboardSameSet(a,b []string) bool {
	if len(a)!=len(b) || len(a)==0 || len(a)>32 { return false }
	aa,bb:=append([]string(nil),a...),append([]string(nil),b...)
	sort.Strings(aa);sort.Strings(bb)
	for i:=range aa { if aa[i]=="" || aa[i]!=bb[i] || (i>0 && aa[i]==aa[i-1]) { return false } }
	return true
}

func structuralKeyboardPlain(block space.StructuralEditorBlock) bool {
	if !block.Editable || len(block.Marks)!=0 || block.RawText!=block.DisplayText { return false }
	switch block.Type {
	case "paragraph","heading","list_item","check_list_item","quote","code": return true
	}
	return false
}

func structuralKeyboardField(guard space.StructuralEditorGuard,name string) (space.StructuralEditorExpectedField,error) {
	for _,field:=range guard.Fields {
		if field.Name==name && field.Present && len(field.Value)>0 { return field,nil }
	}
	return space.StructuralEditorExpectedField{},structuralKeyboardRefusal("missing captured field")
}

func structuralKeyboardWrite(guard space.StructuralEditorGuard,name,value string) (space.StructuralEditorWrite,error) {
	if _,err:=structuralKeyboardField(guard,name);err!=nil { return space.StructuralEditorWrite{},err }
	raw,err:=structuralKeyboardString(value)
	if err!=nil { return space.StructuralEditorWrite{},err }
	return space.StructuralEditorWrite{ID:guard.ID,Field:name,Present:true,Value:raw},nil
}

// Return preserves every unknown non-metadata field byte-for-byte. A new
// native record owns its actual birth identity; no inherited _ver is forged.
func structuralKeyboardBirth(guard space.StructuralEditorGuard,text,pos string) (space.StructuralEditorBirth,error) {
	textName,posName:=structuralKeyboardCell("value","text"),structuralKeyboardCell("value","nav","pos")
	if _,err:=structuralKeyboardField(guard,textName);err!=nil { return space.StructuralEditorBirth{},err }
	if _,err:=structuralKeyboardField(guard,posName);err!=nil { return space.StructuralEditorBirth{},err }
	textBytes,err:=structuralKeyboardString(text);if err!=nil { return space.StructuralEditorBirth{},err }
	posBytes,err:=structuralKeyboardString(pos);if err!=nil { return space.StructuralEditorBirth{},err }
	birth:=space.StructuralEditorBirth{}
	for _,field:=range guard.Fields {
		if strings.HasPrefix(field.Name,"native-seed-v1/meta/") { continue }
		raw:=bytes.Clone(field.Value)
		if field.Name==textName { raw=textBytes }
		if field.Name==posName { raw=posBytes }
		birth.Fields=append(birth.Fields,space.StructuralEditorValue{Name:field.Name,Present:field.Present,Bytes:raw})
	}
	return birth,nil
}

// A boundary merge cannot discard unknown per-row style/fields. The first
// adapter refuses unequal content outside text/position, marked fragments and
// children of the consumed row; it never rewrites them into a reduced DTO.
func structuralKeyboardJoinCompatible(a,b space.StructuralEditorGuard) bool {
	textName,posName:=structuralKeyboardCell("value","text"),structuralKeyboardCell("value","nav","pos")
	fields:=func(g space.StructuralEditorGuard) map[string]space.StructuralEditorExpectedField {
		out:=map[string]space.StructuralEditorExpectedField{}
		for _,f:=range g.Fields {
			if f.Name==textName || f.Name==posName || strings.HasPrefix(f.Name,"native-seed-v1/meta/") { continue }
			out[f.Name]=f
		}
		return out
	}
	aa,bb:=fields(a),fields(b)
	if len(aa)!=len(bb) { return false }
	for name,a:=range aa {
		b,ok:=bb[name]
		if !ok || a.Present!=b.Present || !bytes.Equal(a.Value,b.Value) { return false }
	}
	return true
}

func CaptureStructuralKeyboard(ctx context.Context,service space.StructuralEditorService,in StructuralKeyboardRequest) (
	*StructuralKeyboardProposal,error) {
	if service==nil { return nil,structuralKeyboardRefusal("identity or bound") }
	rowIDs,err:=structuralKeyboardCaptureRows(in)
	if err!=nil { return nil,err }
	captured,err:=service.CaptureStructuralEditorPreparation(ctx,space.StructuralEditorPreparationCapture{
		Contract:space.StructuralEditorServiceContract,ObjectID:in.ObjectID,EpochCID:in.EpochCID,
		OperationID:in.OperationID,RowIDs:rowIDs,
	})
	if err!=nil { return nil,err }
	if captured==nil || captured.Source==nil || captured.Source.Read==nil ||
		!captured.CurrentStoreWriterCheckedAtCapture || captured.CurrentWriterLeaseGranted {
		return nil,space.ErrStructuralEditorUnavailable
	}
	return structuralKeyboardFromCapture(in,captured)
}

func structuralKeyboardCaptureRows(in StructuralKeyboardRequest) ([]string,error) {
	if in.Contract!=StructuralKeyboardContract || in.ObjectID=="" || in.BlockID=="" ||
		in.OperationID=="" || in.EpochCID=="" || len(in.DraftText)>65536 || len(in.PreviousDraftText)>65536 {
		return nil,structuralKeyboardRefusal("identity or bound")
	}
	rowIDs:=[]string{in.BlockID}
	if in.Action=="backspace" {
		if in.PreviousID=="" || in.PreviousID==in.BlockID || in.SelectionUTF16!=0 || in.SelectionLengthUTF16!=0 {
			return nil,structuralKeyboardRefusal("boundary selection")
		}
		rowIDs=append(rowIDs,in.PreviousID)
	} else if in.PreviousID!="" || in.PreviousStateWriter!="" || in.PreviousContentSHA256!="" ||
		in.PreviousRawText!="" || in.PreviousDraftText!="" {
		return nil,structuralKeyboardRefusal("unexpected previous row")
	}
	return rowIDs,nil
}

func structuralKeyboardFromCapture(in StructuralKeyboardRequest,captured *space.StructuralEditorPreparationSource) (
	*StructuralKeyboardProposal,error) {
	if captured==nil || captured.Source==nil || captured.Source.Read==nil { return nil,space.ErrStructuralEditorUnavailable }
	return structuralKeyboardFromRead(in,captured.Source.Read,captured.Binding,captured.Source.Guards,"pinkha-structural-editor-v2")
}

// The two explicit adapters share original selection, lossless field-copy and
// allocator behavior. This helper neither changes the read grammar nor grants
// admission; prepare independently validates the complete native window.
func structuralKeyboardFromRead(in StructuralKeyboardRequest,read *space.StructuralEditorRead,
	binding space.StructuralEditorBinding,capturedGuards []space.StructuralEditorGuard,grammar string) (*StructuralKeyboardProposal,error) {
	if read==nil || (grammar!="pinkha-structural-editor-v2" && grammar!=space.TorahQuoteEditorGrammar) {
		return nil,space.ErrStructuralEditorUnavailable
	}
	if read.Contract!=space.StructuralEditorServiceContract || read.Grammar!=grammar ||
		read.ObjectID!=in.ObjectID || read.EpochCID!=in.EpochCID || read.ProjectionSHA256!=in.ExpectedProjectionSHA256 ||
		!structuralKeyboardSameSet(read.NativeFrontier,in.ExpectedNativeParents) ||
		!read.CurrentSignedFrontierVerified || !read.WholeGroupSemanticsVerified || !read.AtomicallyPublished ||
		!read.Provisional || read.CurrentWriterLeaseGranted || binding.ObjectID!=in.ObjectID ||
		binding.OperationID!=in.OperationID || binding.SpaceID!=read.SpaceID {
		return nil,structuralKeyboardRefusal("stale captured projection")
	}
	var block,previous *space.StructuralEditorBlock
	blockIndex:=-1
	for i:=range read.Blocks {
		if read.Blocks[i].ID==in.BlockID { block=&read.Blocks[i];blockIndex=i }
		if read.Blocks[i].ID==in.PreviousID { previous=&read.Blocks[i] }
	}
	if block==nil || !structuralKeyboardPlain(*block) || block.StateWriter!=in.StateWriter ||
		block.ContentSHA256!=in.ContentSHA256 || block.RawText!=in.RawText {
		return nil,structuralKeyboardRefusal("rendered source changed or marked")
	}
	for _,binding:=range read.Bindings {
		for _,id:=range binding.Targets {
			if id==in.BlockID || (in.PreviousID!="" && id==in.PreviousID) {
				return nil,structuralKeyboardRefusal("semantic binding requires dedicated move")
			}
		}
	}
	guards:=map[string]space.StructuralEditorGuard{}
	for _,guard:=range capturedGuards {
		if !guard.Whole || guards[guard.ID].ID!="" { return nil,structuralKeyboardRefusal("whole guards") }
		guards[guard.ID]=guard
	}
	guard,ok:=guards[in.BlockID]
	if !ok || guard.StateWriter!=block.StateWriter { return nil,structuralKeyboardRefusal("guard identity") }
	left,right,err:=structuralKeyboardRange(in.DraftText,in.SelectionUTF16,in.SelectionLengthUTF16)
	if err!=nil { return nil,err }
	group:=space.StructuralEditorGroup{Epoch:read.EpochCID,Kind:space.StructuralEditorEdit,Guards:capturedGuards}
	out:=&StructuralKeyboardProposal{Contract:StructuralKeyboardContract,Request:in,FocusID:in.BlockID,
		FocusUTF16:in.SelectionUTF16,CurrentStoreWriterCheckedAtCapture:true,CurrentWriterLeaseGranted:false}
	textField:=structuralKeyboardCell("value","text")
	switch in.Action {
	case "edit":
		write,err:=structuralKeyboardWrite(guard,textField,in.DraftText)
		if err!=nil { return nil,err };group.Writes=[]space.StructuralEditorWrite{write}
	case "return":
		if block.Type=="code" { return nil,structuralKeyboardRefusal("code Return is inline text") }
		next:=""
		for i:=blockIndex+1;i<len(read.Blocks);i++ {
			candidate:=read.Blocks[i]
			if candidate.ParentID==block.ParentID { next=candidate.Position;break }
		}
		positions,err:=AllocateRun(block.Position,next,1)
		if err!=nil || len(positions)!=1 || positions[0]<=block.Position || (next!="" && positions[0]>=next) {
			return nil,structuralKeyboardRefusal("original position allocator")
		}
		write,err:=structuralKeyboardWrite(guard,textField,left);if err!=nil { return nil,err }
		birth,err:=structuralKeyboardBirth(guard,right,positions[0]);if err!=nil { return nil,err }
		group.Kind=space.StructuralEditorStructural;group.Writes=[]space.StructuralEditorWrite{write}
		group.Births=[]space.StructuralEditorBirth{birth}
		index:=0;out.FocusID="";out.FocusBirth=&index;out.FocusUTF16=0
	case "backspace":
		if previous==nil || blockIndex<=0 || read.Blocks[blockIndex-1].ID!=previous.ID ||
			!structuralKeyboardPlain(*previous) || previous.ParentID!=block.ParentID || previous.Type!=block.Type ||
			previous.StateWriter!=in.PreviousStateWriter || previous.ContentSHA256!=in.PreviousContentSHA256 ||
			previous.RawText!=in.PreviousRawText { return nil,structuralKeyboardRefusal("previous rendered sibling changed") }
		for _,row:=range read.Blocks { if row.ParentID==block.ID { return nil,structuralKeyboardRefusal("consumed row has children") } }
		prior,ok:=guards[in.PreviousID]
		if !ok || prior.StateWriter!=previous.StateWriter || !structuralKeyboardJoinCompatible(prior,guard) {
			return nil,structuralKeyboardRefusal("join would discard fields")
		}
		write,err:=structuralKeyboardWrite(prior,textField,in.PreviousDraftText+in.DraftText)
		if err!=nil { return nil,err }
		group.Kind=space.StructuralEditorStructural;group.Writes=[]space.StructuralEditorWrite{write}
		group.Consumes=[]string{block.ID};out.FocusID=previous.ID;out.FocusUTF16=len(utf16.Encode([]rune(in.PreviousDraftText)))
	default:return nil,structuralKeyboardRefusal("action")
	}
	out.Input=space.StructuralEditorGroupInput{
		Contract:space.StructuralEditorServiceContract,Binding:binding,EpochCID:read.EpochCID,
		SeedActivationCID:read.SeedActivationCID,ExpectedSeedSHA256:read.SeedSHA256,
		ExpectedProjectionSHA256:read.ProjectionSHA256,ExpectedNativeParents:append([]string(nil),read.NativeFrontier...),
		Group:group,
	}
	raw,err:=json.Marshal(group)
	if err!=nil || len(raw)>262144 { return nil,structuralKeyboardRefusal("original group byte bound") }
	return out,nil
}
