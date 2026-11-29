package crdt

import (
	"bytes"
	"context"
	"errors"
	"reflect"
	"strings"
	"testing"

	anystore "github.com/anyproto/any-store/v2"
	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/schema"
)

// Real temporary any-store and original Controller/apply. This intentionally
// small test handler is NOT the native editor, an account or a signed history.
// The separate editor adapter control exercises the actual native handler.
type structuralPrefixFixtureHandler struct {
	DefaultHandler
	creates int
}
func (h *structuralPrefixFixtureHandler) BeforeCreate(_ *ChangeCtx,_ *RecordChange,_ *Sink) error {
	h.creates++
	return nil
}
func (*structuralPrefixFixtureHandler) NewStructuralLegacyReplayHandler() Handler {
	return &structuralPrefixFixtureHandler{}
}

func structuralPrefixFixture(t *testing.T) (anystore.DB,*Controller,*structuralPrefixFixtureHandler) {
	t.Helper()
	db,err:=anystore.Open(context.Background(),":prefix-source:",&anystore.Config{
		InMemory:true,ReadConcurrency:1,CacheSize:32,
	})
	if err!=nil { t.Fatal(err) }
	h:=&structuralPrefixFixtureHandler{}
	c,err:=NewController(context.Background(),"object",db,HandlerReg{
		Name:"editor_blocks",Handler:h,Schema:schema.Dataset{Dynamic:true},
	})
	if err!=nil { _=db.Close();t.Fatal(err) }
	c.SetSpaceId("space")
	t.Cleanup(func(){
		if err:=c.CloseOwnedCollections();err!=nil { t.Errorf("source handles: %v",err) }
		if err:=db.Close();err!=nil { t.Errorf("source DB: %v",err) }
	})
	return db,c,h
}

func structuralPrefixChange(cid,version,parent,id string,seq uint64,upsert bool,ops ...Op) Change {
	return Change{
		SpaceId:"space",ObjectId:"object",Dataset:"editor_blocks",DataVersion:"editor_blocks-v1",
		ChangeId:cid,VersionId:VersionId(version),AddSeq:seq,Timestamp:int64(seq),
		Creator:"fixture-writer",ACLHeadId:"fixture-acl",PrevIds:[]string{parent},
		Records:[]RecordChange{{Id:id,Upsert:upsert,Ops:ops}},
	}
}

func structuralPrefixPayload(text string) *anyenc.Value {
	a:=&anyenc.Arena{}
	v:=a.NewObject()
	v.Set("type",a.NewString("paragraph"))
	v.Set("text",a.NewString(text))
	future:=a.NewObject()
	future.Set("bytes",a.NewBinary([]byte{0,255,1}))
	future.Set("label",a.NewString("retained\x00unknown"))
	v.Set("ordinaryFuture",future)
	return v
}

func TestStructuralPrefixReplayIsolatesLiveStateAndPreservesTombstones(t *testing.T) {
	_,c,h:=structuralPrefixFixture(t)
	current:=structuralPrefixChange("current","z-current","root","current-only",50,true,
		Op{Type:OpSet,Payload:structuralPrefixPayload("live content")})
	if _,err:=c.ApplyChangeWithResult(context.Background(),current);err!=nil { t.Fatal(err) }
	before,err:=c.ReadStructuralLegacyRows(context.Background(),DefaultStructuralSeedLimits())
	if err!=nil { t.Fatal(err) }
	originalCreates:=h.creates
	a:=&anyenc.Arena{}
	changes:=[]Change{
		structuralPrefixChange("cid-a","local-a","root","row-a",1,true,
			Op{Type:OpSet,Payload:structuralPrefixPayload("אבג 👩🏽‍💻 exact")}),
		structuralPrefixChange("cid-b","local-b","cid-a","row-b",2,true,
			Op{Type:OpSet,Payload:structuralPrefixPayload("retired")}),
		structuralPrefixChange("cid-c","local-c","cid-b","row-a",3,false,
			Op{Type:OpSet,Path:[]string{"style","future"},Payload:a.NewString("new field")}),
		structuralPrefixChange("cid-d","local-d","cid-c","row-b",4,false,Op{Type:OpDelete}),
		structuralPrefixChange("cid-e","local-e","cid-d","row-b",5,true,
			Op{Type:OpSet,Payload:structuralPrefixPayload("must not resurrect")}),
	}
	firstPayload:=changes[0].Records[0].Ops[0].Payload.MarshalTo(nil)
	got,err:=c.ReplayStructuralLegacyPrefix(context.Background(),changes,DefaultStructuralSeedLimits())
	if err!=nil { t.Fatal(err) }
	if got==nil || got.Snapshot==nil || got.ReplayedChanges!=5 || got.RejectedOperations!=1 ||
		len(got.Snapshot.Rows)!=2 || got.Snapshot.Rows[0].ID!="row-a" ||
		got.Snapshot.Rows[1].ID!="row-b" || !got.Snapshot.Rows[1].PermanentlyDeleted {
		t.Fatalf("not complete old-CRDT result: %#v",got)
	}
	parser:=&anyenc.Parser{}
	value,err:=parser.Parse(got.Snapshot.Rows[0].ValueBytes)
	if err!=nil { t.Fatal(err) }
	if value.GetString("text")!="אבג 👩🏽‍💻 exact" ||
		!bytes.Equal(value.GetBytes("ordinaryFuture","bytes"),[]byte{0,255,1}) ||
		value.GetString("ordinaryFuture","label")!="retained\x00unknown" ||
		value.GetString("style","future")!="new field" ||
		value.GetString(VersionsKey,"text")!="local-a" ||
		value.GetString(VersionsKey,"style","future")!="local-c" {
		t.Fatal("unknown fields, Unicode or original nested local versions were lost")
	}
	after,err:=c.ReadStructuralLegacyRows(context.Background(),DefaultStructuralSeedLimits())
	if err!=nil || !reflect.DeepEqual(before,after) || h.creates!=originalCreates ||
		!bytes.Equal(firstPayload,changes[0].Records[0].Ops[0].Payload.MarshalTo(nil)) {
		t.Fatalf("verification mutated live state/handler/input: %v",err)
	}
	want:=bytes.Clone(got.Snapshot.Rows[0].ValueBytes)
	got.Snapshot.Rows[0].ValueBytes[0]=0xff
	again,err:=c.ReplayStructuralLegacyPrefix(context.Background(),changes,DefaultStructuralSeedLimits())
	if err!=nil || !bytes.Equal(again.Snapshot.Rows[0].ValueBytes,want) {
		t.Fatal("owned result leaked across disposable DB lifetime",err)
	}
}

func TestStructuralPrefixReplayUsesOriginalLocalOrderUnderPermutation(t *testing.T) {
	_,c,_:=structuralPrefixFixture(t)
	a:=&anyenc.Arena{}
	changes:=[]Change{
		structuralPrefixChange("cid-a","local-a","root","row",1,true,
			Op{Type:OpSet,Payload:structuralPrefixPayload("original")}),
		structuralPrefixChange("cid-b","local-b","cid-a","row",2,false,
			Op{Type:OpSet,Path:[]string{"text"},Payload:a.NewString("changed")}),
		structuralPrefixChange("cid-c","local-c","cid-b","row",3,false,
			Op{Type:OpSet,Path:[]string{"style","flag"},Payload:a.NewTrue()}),
	}
	var first *StructuralLegacySnapshot
	permutations:=[][]int{{0,1,2},{0,2,1},{1,0,2},{1,2,0},{2,0,1},{2,1,0}}
	for _,order:=range permutations {
		input:=[]Change{changes[order[0]],changes[order[1]],changes[order[2]]}
		got,err:=c.ReplayStructuralLegacyPrefix(context.Background(),input,DefaultStructuralSeedLimits())
		if err!=nil { t.Fatal(err) }
		if first==nil { first=got.Snapshot
		} else if !reflect.DeepEqual(first,got.Snapshot) { t.Fatal("input arrival order changed original CRDT reconstruction") }
		if input[0].ChangeId!=changes[order[0]].ChangeId { t.Fatal("caller order changed") }
	}
	// No signed/global identity claim is made from equality of local encodings.
	// The Object prefix tests separately compare CID-normalized results.
}

func TestStructuralPrefixReplayRefusesInputsBeforeFactoryAndWorkingDB(t *testing.T) {
	db,c,_:=structuralPrefixFixture(t)
	a:=&anyenc.Arena{}
	base:=[]Change{
		structuralPrefixChange("cid-a","local-a","root","row",1,true,
			Op{Type:OpSet,Payload:structuralPrefixPayload("original")}),
		structuralPrefixChange("cid-b","local-b","cid-a","row",2,false,
			Op{Type:OpSet,Path:[]string{"text"},Payload:a.NewString("changed")}),
	}
	cases:=[]struct{name string; change func([]Change) []Change; want error}{
		{"change-count",func([]Change)[]Change{return make([]Change,4353)},ErrStructuralSeedBound},
		{"duplicate-version",func(v []Change)[]Change{v[1].VersionId=v[0].VersionId;return v},ErrStructuralPrefixReplay},
		{"duplicate-cid",func(v []Change)[]Change{v[1].ChangeId=v[0].ChangeId;return v},ErrStructuralPrefixReplay},
		{"reversed-causality",func(v []Change)[]Change{v[1].VersionId="aaa";return v},ErrStructuralPrefixReplay},
		{"foreign-scope",func(v []Change)[]Change{v[0].SpaceId="foreign";return v},ErrStructuralPrefixReplay},
		{"non-v1",func(v []Change)[]Change{v[0].DataVersion="editor_blocks-v2";return v},ErrStructuralPrefixReplay},
		{"oversized-value",func(v []Change)[]Change{
			v[0].Records=[]RecordChange{{Id:"row",Upsert:true,Ops:[]Op{{Type:OpSet,Payload:a.NewString(strings.Repeat("x",262145))}}}}
			return v
		},ErrStructuralSeedBound},
		{"local-flag",func(v []Change)[]Change{v[0].Local=true;return v},ErrStructuralPrefixReplay},
	}
	// If an input were allowed past its admission, this missing factory would
	// yield ErrStructuralPrefixHandler instead of the expected typed refusal.
	c.handlers["editor_blocks"]=DefaultHandler{}
	for _,test:=range cases { t.Run(test.name,func(t *testing.T){
		got,err:=c.ReplayStructuralLegacyPrefix(context.Background(),test.change(append([]Change(nil),base...)),DefaultStructuralSeedLimits())
		if got!=nil || !errors.Is(err,test.want) { t.Fatalf("wrong refusal: %#v %v, want %v",got,err,test.want) }
	}) }
	got,err:=c.ReplayStructuralLegacyPrefix(context.Background(),base,DefaultStructuralSeedLimits())
	if got!=nil || !errors.Is(err,ErrStructuralPrefixHandler) { t.Fatal("unavailable native handler became supported",got,err) }
	if _,err:=db.OpenCollection(context.Background(),"object_editor_blocks");!errors.Is(err,anystore.ErrCollectionNotFound) {
		t.Fatalf("data refusal created a live collection: %v",err)
	}
}

func TestStructuralPrefixReplayRejectsIntermediateOversizeAndAmbientContext(t *testing.T) {
	db,c,_:=structuralPrefixFixture(t)
	a:=&anyenc.Arena{}
	first:=a.NewObject();first.Set("text",a.NewString(strings.Repeat("a",700)))
	changes:=[]Change{
		structuralPrefixChange("cid-a","local-a","root","row",1,true,Op{Type:OpSet,Payload:first}),
		structuralPrefixChange("cid-b","local-b","cid-a","row",2,false,
			Op{Type:OpSet,Path:[]string{"style","large"},Payload:a.NewString(strings.Repeat("b",700))}),
		structuralPrefixChange("cid-c","local-c","cid-b","row",3,false,Op{Type:OpDelete}),
	}
	limits:=DefaultStructuralSeedLimits();limits.RowBytes=1100
	got,err:=c.ReplayStructuralLegacyPrefix(context.Background(),changes,limits)
	if got!=nil || !errors.Is(err,ErrStructuralSeedBound) {
		t.Fatalf("later delete concealed oversized intermediate row: %#v %v",got,err)
	}
	for _,write:=range []bool{false,true} {
		name:="read";if write { name="write" }
		t.Run(name,func(t *testing.T){
			var tx anystore.ReadTx
			var openErr error
			if write { tx,openErr=db.WriteTx(context.Background()) } else { tx,openErr=db.ReadTx(context.Background()) }
			if openErr!=nil { t.Fatal(openErr) }
			got,err:=c.ReplayStructuralLegacyPrefix(tx.Context(),nil,DefaultStructuralSeedLimits())
			if closeErr:=tx.Commit();closeErr!=nil { t.Fatal(closeErr) }
			if got!=nil || !errors.Is(err,ErrStructuralSeedTransaction) { t.Fatal("ambient transaction was accepted",got,err) }
		})
	}
	ctx,cancel:=context.WithCancel(context.Background());cancel()
	got,err=c.ReplayStructuralLegacyPrefix(ctx,nil,DefaultStructuralSeedLimits())
	if got!=nil || !errors.Is(err,context.Canceled) { t.Fatal("cancelled verification became success",got,err) }
	empty,err:=c.ReplayStructuralLegacyPrefix(context.Background(),nil,DefaultStructuralSeedLimits())
	if err!=nil || empty==nil || !empty.Snapshot.CollectionPresent || len(empty.Snapshot.Rows)!=0 ||
		empty.ReplayedChanges!=0 || empty.RejectedOperations!=0 {
		t.Fatal("fresh disposable empty collection not proven",empty,err)
	}
	if _,err:=db.OpenCollection(context.Background(),"object_editor_blocks");!errors.Is(err,anystore.ErrCollectionNotFound) {
		t.Fatalf("working collection escaped into source DB: %v",err)
	}
}
