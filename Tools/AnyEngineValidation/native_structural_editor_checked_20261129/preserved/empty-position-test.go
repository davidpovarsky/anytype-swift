package object

import (
	"bytes"
	"context"
	"encoding/base64"
	"errors"
	"fmt"
	"reflect"
	"strings"
	"testing"
	"time"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

// Original CRDT/DB replay and its real canonical row normalization build each
// seed. The inherited replay handler is a detached DefaultHandler clone, not
// the ANY runtime registration. Envelope labels are not signed authority;
// these controls do not call public Object capture/append or certify a view.
type structuralEditorFixtureRow struct {
	id,kind,text,parent,pos string
	deleted bool
}

func structuralEditorFixtureMarker(space,object string) string {
	return "pinkha-anchor://v1/"+base64.RawURLEncoding.EncodeToString([]byte(space))+"/"+
		base64.RawURLEncoding.EncodeToString([]byte(object))+"/11111111-2222-3333-4444-555555555555"
}

func structuralEditorFixture(t *testing.T,rows []structuralEditorFixtureRow) *structuralVerifiedActivationPrefix {
	t.Helper()
	o,_:=activationPrefixFixtureObject(t)
	ctx,cancel:=context.WithTimeout(context.Background(),30*time.Second)
	t.Cleanup(cancel)
	scope:=structural.Scope{SpaceID:"space",ObjectID:"object",Dataset:"editor_blocks"}
	h:=StructuralHistorySnapshot{Scope:scope,Activation:"object",Ancestors:[]string{"object"}}
	h.Records=append(h.Records,StructuralHistoryRecord{Root:true,
		Raw:[]byte("detached editor seed root; not a native signature"),
		Node:structural.NativeCausalNode{ChangeID:"object",Creator:"fixture-account"},
	})
	parent:="object";ordinal:=0
	add:=func(record crdt.RecordChange){
		ordinal++
		cid:=fmt.Sprintf("cid-editor-seed-%03d",ordinal)
		change:=crdt.Change{
			SpaceId:"space",ObjectId:"object",Dataset:"editor_blocks",DataVersion:"editor_blocks-v1",
			ChangeId:cid,VersionId:crdt.VersionId(fmt.Sprintf("local-editor-%03d",ordinal)),
			AddSeq:uint64(ordinal),Timestamp:int64(ordinal),Creator:"fixture-account",ACLHeadId:"fixture-acl",
			PrevIds:[]string{parent},Records:[]crdt.RecordChange{record},
		}
		payload,err:=NewCodec().Encode(&change)
		if err!=nil { t.Fatal(err) }
		raw:=[]byte("detached editor envelope "+cid)
		h.Records=append(h.Records,StructuralHistoryRecord{
			Raw:raw,Decrypted:payload,LocalVersion:change.VersionId,AddSeq:change.AddSeq,Timestamp:change.Timestamp,
			Node:structural.NativeCausalNode{
				ChangeID:cid,Parents:[]string{parent},Creator:change.Creator,ACLHeadID:change.ACLHeadId,
				DataType:"editor_blocks",Editor:&change,RawSHA256:structuralHistoryDigest(raw),
				PayloadSHA256:structuralHistoryDigest(payload),
			},
		})
		parent=cid
	}
	for _,row:=range rows {
		a:=&anyenc.Arena{}
		value:=a.NewObject()
		value.Set("type",a.NewString(row.kind));value.Set("text",a.NewString(row.text))
		nav:=a.NewObject();nav.Set("parentId",a.NewString(row.parent));nav.Set("pos",a.NewString(row.pos));value.Set("nav",nav)
		style:=a.NewObject();style.Set("future",a.NewString("retain-style"));value.Set("style",style)
		opaque:=a.NewObject();opaque.Set("binary",a.NewBinary([]byte{0,255,7}));opaque.Set("label",a.NewString("native\x00unknown"))
		value.Set("ordinaryFuture",opaque)
		add(crdt.RecordChange{Id:row.id,Upsert:true,Ops:[]crdt.Op{{Type:crdt.OpSet,Payload:value}}})
		if row.deleted { add(crdt.RecordChange{Id:row.id,Ops:[]crdt.Op{{Type:crdt.OpDelete}}}) }
	}
	h.Frontier=[]string{parent}
	native,replayed,rejections,err:=o.structuralReplayNativePrefixLocked(ctx,h,crdt.DefaultStructuralSeedLimits())
	if err!=nil || rejections!=0 { t.Fatalf("native fixture replay: %v / %d",err,rejections) }
	manifest:=activationPrefixFixtureManifest(t,h,native)
	h.Activation="cid-editor-seed-activation"
	return &structuralVerifiedActivationPrefix{history:h,manifest:manifest,rows:native,replayed:replayed,rejections:rejections}
}

func structuralEditorFixtureBuild(t *testing.T,rows []structuralEditorFixtureRow) *structuralNativeEditorSeed {
	t.Helper()
	got,err:=structuralBuildNativeEditorSeed(structuralEditorFixture(t,rows),crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	return got
}

func TestStructuralNativeEditorSeedPreservesNativeBytesAndSemanticIdentity(t *testing.T) {
	marker:=structuralEditorFixtureMarker("space","object")
	raw:="אב ["+"**👩🏽‍💻**"+"]("+marker+") סוף"
	fixture:=structuralEditorFixture(t,[]structuralEditorFixtureRow{
		{id:"row-a",kind:"paragraph",text:raw,pos:"a"},
	})
	before:=bytes.Clone(fixture.rows[0].CanonicalValue)
	got,err:=structuralBuildNativeEditorSeed(fixture,crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	if got.contract!=StructuralNativeEditorSeedContract || !got.requiresVerifiedProjection ||
		got.cells.requiresEditorSemantics || len(got.blocks)!=1 || len(got.cells.checkpoint.Bindings)!=1 {
		t.Fatal("seed binding boundary changed")
	}
	block:=got.blocks[0]
	if block.Text.Raw!=raw || block.Text.Display!="אב 👩🏽‍💻 סוף" || !block.Text.Editable ||
		!reflect.DeepEqual(block.Text.Marks,[]structuralEditorMark{{Marker:marker,StartUTF16:3,LengthUTF16:7}}) {
		t.Fatal("raw bytes, RTL display or UTF16 marker range changed")
	}
	binding:=got.cells.checkpoint.Bindings[0]
	if binding.Marker!=marker || binding.Writer!=fixture.history.Activation ||
		!reflect.DeepEqual(binding.Targets,[]string{"row-a"}) {
		t.Fatal("semantic identity was rebound or marker targets were guessed")
	}
	if !bytes.Equal(got.cells.nativeRows[0].CanonicalValue,before) { t.Fatal("unknown/native fields changed") }
	row:=got.cells.checkpoint.Rows[0]
	inverse,err:=structuralSeedCellsRoundTrip(row,fixture.history.Activation,crdt.DefaultStructuralSeedLimits())
	if err!=nil || !bytes.Equal(inverse,before) { t.Fatal("binding added a native row mutation") }
	name,err:=structuralSeedCellName("value",[]string{"text"})
	if err!=nil || row.Fields[name].Writer!="cid-editor-seed-001" { t.Fatal("native text writer became activation writer") }
	fixture.rows[0].CanonicalValue[0]^=1
	if !bytes.Equal(got.cells.nativeRows[0].CanonicalValue,before) { t.Fatal("returned seed aliases caller bytes") }
}

func TestStructuralNativeEditorSeedUsesCompleteDeterministicTopology(t *testing.T) {
	marker:=structuralEditorFixtureMarker("space","object")
	got:=structuralEditorFixtureBuild(t,[]structuralEditorFixtureRow{
		{id:"row-c",kind:"paragraph",text:"last",pos:"c"},
		{id:"row-b",kind:"paragraph",text:"child",parent:"row-a",pos:"a"},
		{id:"row-a",kind:"paragraph",text:"[anchor]("+marker+")",pos:"a"},
	})
	var ids []string
	for _,block:=range got.blocks { ids=append(ids,block.ID) }
	if !reflect.DeepEqual(ids,[]string{"row-a","row-b","row-c"}) { t.Fatal("native document order used CID/input order") }
	cases:=[]struct{name string;rows []structuralEditorFixtureRow}{
		{"orphan",[]structuralEditorFixtureRow{{id:"a",kind:"paragraph",parent:"missing",pos:"a"}}},
		{"cycle",[]structuralEditorFixtureRow{{id:"a",kind:"paragraph",parent:"b",pos:"a"},{id:"b",kind:"paragraph",parent:"a",pos:"b"}}},
		{"equal-sibling-position",[]structuralEditorFixtureRow{{id:"a",kind:"paragraph",pos:"same"},{id:"b",kind:"paragraph",pos:"same"}}},
		{"equal-empty-position",[]structuralEditorFixtureRow{{id:"a",kind:"paragraph"},{id:"b",kind:"paragraph"}}},
	}
	for _,test:=range cases {
		t.Run(test.name,func(t *testing.T){
			_,err:=structuralBuildNativeEditorSeed(structuralEditorFixture(t,test.rows),crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
			if !errors.Is(err,ErrStructuralEditorTopology) { t.Fatalf("wrong topology refusal: %v",err) }
		})
	}
}

func TestStructuralNativeEditorSeedKeepsBoundaryAlignedFragments(t *testing.T) {
	marker:=structuralEditorFixtureMarker("space","object")
	got:=structuralEditorFixtureBuild(t,[]structuralEditorFixtureRow{
		{id:"left",kind:"paragraph",text:"before [tail]("+marker+")",pos:"a"},
		{id:"right",kind:"heading",text:"[head]("+marker+") after",pos:"b"},
	})
	if len(got.cells.checkpoint.Bindings)!=1 ||
		!reflect.DeepEqual(got.cells.checkpoint.Bindings[0].Targets,[]string{"left","right"}) {
		t.Fatal("existing contiguous boundary-aligned fragments rejected or reordered")
	}
	if got.blocks[0].Text.Marks[0].StartUTF16!=7 || got.blocks[0].Text.Marks[0].LengthUTF16!=4 ||
		got.blocks[1].Text.Marks[0].StartUTF16!=0 || got.blocks[1].Text.Marks[0].LengthUTF16!=4 {
		t.Fatal("fragment capture coordinates changed")
	}
}

func TestStructuralNativeEditorSeedRefusesDuplicateForeignAndHiddenMarkers(t *testing.T) {
	marker:=structuralEditorFixtureMarker("space","object")
	wrap:=func(value string)string{return "["+value+"]("+marker+")"}
	cases:=[]struct{name string;rows []structuralEditorFixtureRow;want error}{
		{"separate-in-block",[]structuralEditorFixtureRow{{id:"a",kind:"paragraph",text:wrap("one")+" gap "+wrap("two"),pos:"a"}},ErrStructuralEditorAmbiguousMarker},
		{"nonboundary-copy",[]structuralEditorFixtureRow{{id:"a",kind:"paragraph",text:wrap("one")+" suffix",pos:"a"},{id:"b",kind:"paragraph",text:wrap("two"),pos:"b"}},ErrStructuralEditorAmbiguousMarker},
		{"intervening-block",[]structuralEditorFixtureRow{{id:"a",kind:"paragraph",text:wrap("one"),pos:"a"},{id:"b",kind:"paragraph",text:"",pos:"b"},{id:"c",kind:"paragraph",text:wrap("two"),pos:"c"}},ErrStructuralEditorAmbiguousMarker},
		{"foreign-document",[]structuralEditorFixtureRow{{id:"a",kind:"paragraph",text:"[same]("+structuralEditorFixtureMarker("space","other")+")",pos:"a"}},ErrStructuralEditorMarker},
		{"unsupported-hidden",[]structuralEditorFixtureRow{{id:"a",kind:"paragraph",text:"<span>"+wrap("one")+"</span>",pos:"a"}},ErrStructuralEditorMarkup},
	}
	for _,test:=range cases {
		t.Run(test.name,func(t *testing.T){
			_,err:=structuralBuildNativeEditorSeed(structuralEditorFixture(t,test.rows),crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
			if !errors.Is(err,test.want) { t.Fatalf("wrong marker refusal: %v",err) }
		})
	}
}

func TestStructuralNativeEditorSeedKeepsCodeAndDeletedCopiesDistinct(t *testing.T) {
	marker:=structuralEditorFixtureMarker("space","object")
	raw:="[same]("+marker+")"
	got:=structuralEditorFixtureBuild(t,[]structuralEditorFixtureRow{
		{id:"active",kind:"paragraph",text:raw,pos:"a"},
		{id:"code",kind:"code",text:raw,pos:"b"},
		{id:"dead",kind:"paragraph",text:raw,pos:"c",deleted:true},
	})
	if len(got.blocks)!=2 || got.blocks[1].Text.Display!=raw || !got.blocks[1].Text.Literal ||
		len(got.blocks[1].Text.Marks)!=0 || len(got.cells.nativeRows)!=3 ||
		!reflect.DeepEqual(got.cells.checkpoint.PermanentIDs,[]string{"dead"}) ||
		!reflect.DeepEqual(got.cells.checkpoint.Bindings[0].Targets,[]string{"active"}) {
		t.Fatal("literal/deleted row was treated as an active semantic copy or removed from native history")
	}
}

func TestStructuralNativeEditorInlineMatchesOwnedSwiftCases(t *testing.T) {
	marker:=structuralEditorFixtureMarker("space","object")
	cases:=[]struct{name,raw,display string;marks []structuralEditorMark;editable bool}{
		{"adjacent-formatting","[**a**]("+marker+")[b]("+marker+")","ab",[]structuralEditorMark{{Marker:marker,StartUTF16:0,LengthUTF16:2}},true},
		{"ordinary-link","[web](https://example.invalid/path) [x]("+marker+")","web x",[]structuralEditorMark{{Marker:marker,StartUTF16:4,LengthUTF16:1}},true},
		{"escaped-literal",`\* [é](`+marker+")","* é",[]structuralEditorMark{{Marker:marker,StartUTF16:2,LengthUTF16:2}},true},
		{"code-span","["+string(rune(96))+"*a*"+string(rune(96))+"]("+marker+")","*a*",[]structuralEditorMark{{Marker:marker,StartUTF16:0,LengthUTF16:3}},true},
		{"unsupported-plain","<span>plain</span>","<span>plain</span>",nil,false},
	}
	for _,test:=range cases {
		t.Run(test.name,func(t *testing.T){
			got,err:=structuralParseEditorInline(test.raw,false)
			if err!=nil || got.Display!=test.display || got.Raw!=test.raw ||
				got.Editable!=test.editable || !reflect.DeepEqual(got.Marks,test.marks) {
				t.Fatalf("defining Swift case differs: %v",err)
			}
		})
	}
}

func TestStructuralNativeEditorInlineRefusesUnsupportedAndBoundedInputs(t *testing.T) {
	marker:=structuralEditorFixtureMarker("space","object")
	cases:=[]struct{name,raw string;want error}{
		{"future-marker","[a]("+strings.Replace(marker,"://v1/","://v2/",1)+")",ErrStructuralEditorMarker},
		{"nonascii-uri","[a](https://example.invalid/אב)",ErrStructuralEditorMarkup},
		{"nonascii-underscore","אב_c_",ErrStructuralEditorMarkup},
		{"marked-run-limit","["+strings.Repeat("a",1025)+"]("+marker+")",ErrStructuralEditorBound},
		{"utf8-byte-limit",strings.Repeat("a",65537),ErrStructuralEditorBound},
	}
	for _,test:=range cases {
		t.Run(test.name,func(t *testing.T){
			_,err:=structuralParseEditorInline(test.raw,false)
			if !errors.Is(err,test.want) { t.Fatalf("wrong bounded refusal: %v",err) }
		})
	}
}
