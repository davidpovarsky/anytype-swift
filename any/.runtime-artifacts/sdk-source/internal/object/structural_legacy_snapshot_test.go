package object

import (
	"bytes"
	"errors"
	"reflect"
	"testing"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

// These are detached DATA fixtures for the private normalization boundary.
// The CID-shaped labels are not real signed changes. No Object, ACL, account,
// activation receipt, current writer or authenticated capture is fabricated.
func structuralLegacySeedFixture(t *testing.T,prefix string) (StructuralHistorySnapshot,crdt.StructuralLegacySnapshot) {
	t.Helper()
	scope:=structural.Scope{SpaceID:"space",ObjectID:"object",Dataset:"editor_blocks"}
	history:=StructuralHistorySnapshot{Scope:scope,Activation:"root",
		Ancestors:[]string{"root"},Frontier:[]string{"cid-style"}}
	versions:=[]crdt.VersionId{crdt.VersionId(prefix+"-create"),crdt.VersionId(prefix+"-text"),crdt.VersionId(prefix+"-style")}
	cids:=[]string{"cid-create","cid-text","cid-style"}
	for i,cid:=range cids {
		parents:=[]string{"root"};if i>0 { parents=[]string{cids[i-1]} }
		change:=crdt.Change{SpaceId:scope.SpaceID,ObjectId:scope.ObjectID,Dataset:scope.Dataset,
			DataVersion:"editor_blocks-v1",ChangeId:cid,VersionId:versions[i],
			Creator:"fixture-writer",ACLHeadId:"fixture-acl",PrevIds:append([]string(nil),parents...),
			Records:[]crdt.RecordChange{{Id:"row",Upsert:i==0}}}
		if i==2 { change.TraceIds=[]string{"trace-a",""} }
		raw:=[]byte("detached-envelope-"+cid)
		history.Records=append(history.Records,StructuralHistoryRecord{
			LocalVersion:versions[i],AddSeq:uint64(i+1),Raw:raw,
			Node:structural.NativeCausalNode{ChangeID:cid,Creator:change.Creator,ACLHeadID:change.ACLHeadId,
				DataType:scope.Dataset,Parents:parents,Editor:&change,
				RawSHA256:structuralHistoryDigest(raw),PayloadSHA256:structuralHistoryDigest([]byte("detached-payload-"+cid))},
		})
	}
	arena:=&anyenc.Arena{}
	value:=arena.NewObject()
	value.Set("id",arena.NewString("row"));value.Set("type",arena.NewString("paragraph"))
	value.Set("text",arena.NewString("אבג before 👩🏽‍💻 after"))
	style:=arena.NewObject();style.Set("bold",arena.NewTrue())
	future:=arena.NewObject();future.Set("bytes",arena.NewBinary([]byte{0,255,1}))
	future.Set("label",arena.NewString("unknown\x00value"))
	style.Set("future",future);value.Set("style",style)
	value.Set("ordinaryFuture",arena.NewVectorF32([]float32{1.25,-3}))
	ver:=arena.NewObject()
	ver.Set("id",arena.NewString(string(versions[0])));ver.Set("type",arena.NewString(string(versions[0])))
	ver.Set("text",arena.NewString(string(versions[1])))
	styleVer:=arena.NewObject();styleVer.Set("*",arena.NewString(string(versions[0])))
	styleVer.Set("bold",arena.NewString(string(versions[2])));ver.Set("style",styleVer)
	value.Set(crdt.VersionsKey,ver)
	traces:=arena.NewObject();traceList:=arena.NewArray()
	traceList.SetArrayItem(0,arena.NewString("trace-a"));traceList.SetArrayItem(1,arena.NewString(""))
	traces.Set(string(versions[2]),traceList);value.Set(crdt.TracesKey,traces)
	value.Set("_addSeq",arena.NewNumberInt(3));value.Set("_applySeq",arena.NewNumberInt(7))
	body:=value.MarshalTo(nil)
	local:=crdt.StructuralLegacySnapshot{SpaceID:scope.SpaceID,ObjectID:scope.ObjectID,Dataset:scope.Dataset,
		CollectionPresent:true,MaxAddSeq:3,MaxApplySeq:7,
		Rows:[]crdt.StructuralLegacyRow{{ID:"row",ValueBytes:body,LocalSHA256:structuralHistoryDigest(body)}}}
	return history,local
}

func structuralLegacySeedMutate(t *testing.T,local *crdt.StructuralLegacySnapshot,
	mutate func(*anyenc.Arena,*anyenc.Value)) {
	t.Helper()
	parser:=&anyenc.Parser{};value,err:=parser.Parse(local.Rows[0].ValueBytes)
	if err!=nil { t.Fatal(err) }
	arena:=&anyenc.Arena{};mutate(arena,value)
	body:=value.MarshalTo(nil);local.Rows[0].ValueBytes=body
	local.Rows[0].LocalSHA256=structuralHistoryDigest(body)
}

func TestStructuralLegacySeedMapsAllNestedVersionsAndExactTraces(t *testing.T) {
	first,localA:=structuralLegacySeedFixture(t,"peer-a")
	second,localB:=structuralLegacySeedFixture(t,"unrelated-peer-b-order")
	structuralLegacySeedMutate(t,&localB,func(a *anyenc.Arena,v *anyenc.Value){
		v.Set("_addSeq",a.NewNumberInt(900));v.Set("_applySeq",a.NewNumberInt(1700))
	})
	localB.MaxAddSeq=900;localB.MaxApplySeq=1700
	second.Records[0],second.Records[2]=second.Records[2],second.Records[0]
	inputA,inputB:=bytes.Clone(localA.Rows[0].ValueBytes),bytes.Clone(localB.Rows[0].ValueBytes)
	gotA,err:=structuralNativeLegacyRows(first,localA,crdt.DefaultStructuralSeedLimits())
	if err!=nil { t.Fatal(err) }
	gotB,err:=structuralNativeLegacyRows(second,localB,crdt.DefaultStructuralSeedLimits())
	if err!=nil || len(gotA)!=1 || !reflect.DeepEqual(gotA,gotB) {
		t.Fatalf("peer-local versions/order/watermarks escaped into stable state: %#v %#v %v",gotA,gotB,err)
	}
	wantLeaves:=[]NativeVersionLeaf{
		{Path:[]string{"id"},WriterCID:"cid-create"},
		{Path:[]string{"style","*"},WriterCID:"cid-create"},
		{Path:[]string{"style","bold"},WriterCID:"cid-style"},
		{Path:[]string{"text"},WriterCID:"cid-text"},
		{Path:[]string{"type"},WriterCID:"cid-create"},
	}
	if gotA[0].CreationCID!="cid-create" || !reflect.DeepEqual(gotA[0].Versions,wantLeaves) {
		t.Fatalf("composite field collapsed to one max writer: %#v",gotA[0])
	}
	parser:=&anyenc.Parser{};value,err:=parser.Parse(gotA[0].CanonicalValue)
	if err!=nil { t.Fatal(err) }
	traces:=value.GetArray(crdt.TracesKey,"cid-style")
	if value.GetString(crdt.VersionsKey,"style","*")!="cid-create" ||
		value.GetString(crdt.VersionsKey,"style","bold")!="cid-style" ||
		value.GetString("text")!="אבג before 👩🏽‍💻 after" ||
		value.GetString("style","future","label")!="unknown\x00value" ||
		!bytes.Equal(value.GetBytes("style","future","bytes"),[]byte{0,255,1}) ||
		value.Get("ordinaryFuture").Type()!=anyenc.TypeVectorF32 ||
		len(traces)!=2 || traces[0].GetString()!="trace-a" || traces[1].GetString()!="" ||
		value.Get("_addSeq")!=nil || value.Get("_applySeq")!=nil {
		t.Fatal("typed content, exact trace list or local-only exclusion changed")
	}
	if !bytes.Equal(inputA,localA.Rows[0].ValueBytes) || !bytes.Equal(inputB,localB.Rows[0].ValueBytes) {
		t.Fatal("normalization mutated original native-value bytes")
	}
	gotA[0].CanonicalValue[0]=0xff;gotA[0].Versions[0].Path[0]="caller-change"
	again,err:=structuralNativeLegacyRows(first,localA,crdt.DefaultStructuralSeedLimits())
	if err!=nil || !reflect.DeepEqual(again,gotB) { t.Fatal("returned values alias stored input",err) }
}

func TestStructuralLegacySeedRefusesUnprovedWriterAndTraceMetadata(t *testing.T) {
	cases:=[]struct{
		name string
		mutate func(*testing.T,*StructuralHistorySnapshot,*crdt.StructuralLegacySnapshot)
		want error
	}{
		{"unknown-version",func(t *testing.T,h *StructuralHistorySnapshot,l *crdt.StructuralLegacySnapshot){
			structuralLegacySeedMutate(t,l,func(a *anyenc.Arena,v *anyenc.Value){
				v.Get(crdt.VersionsKey).Set("text",a.NewString("missing-local-version"))
			})
		},ErrStructuralLegacyWriter},
		{"ambiguous-local-version",func(t *testing.T,h *StructuralHistorySnapshot,l *crdt.StructuralLegacySnapshot){
			h.Records[2].LocalVersion=h.Records[1].LocalVersion
			h.Records[2].Node.Editor.VersionId=h.Records[1].LocalVersion
		},ErrStructuralLegacyWriter},
		{"writer-touched-other-row",func(t *testing.T,h *StructuralHistorySnapshot,l *crdt.StructuralLegacySnapshot){
			h.Records[1].Node.Editor.Records[0].Id="other-row"
		},ErrStructuralLegacyWriter},
		{"foreign-object",func(t *testing.T,h *StructuralHistorySnapshot,l *crdt.StructuralLegacySnapshot){
			h.Records[1].Node.Editor.ObjectId="other-object"
		},ErrStructuralLegacyWriter},
		{"trace-list-mismatch",func(t *testing.T,h *StructuralHistorySnapshot,l *crdt.StructuralLegacySnapshot){
			structuralLegacySeedMutate(t,l,func(a *anyenc.Arena,v *anyenc.Value){
				v.Get(crdt.TracesKey,"peer-style").SetArrayItem(0,a.NewString("fabricated-trace"))
			})
		},ErrStructuralLegacyWriter},
		{"trace-nonstring",func(t *testing.T,h *StructuralHistorySnapshot,l *crdt.StructuralLegacySnapshot){
			structuralLegacySeedMutate(t,l,func(a *anyenc.Arena,v *anyenc.Value){
				v.Get(crdt.TracesKey,"peer-style").SetArrayItem(0,a.NewNumberInt(3))
			})
		},ErrStructuralLegacyWriter},
		{"explicit-clear-cannot-reappear",func(t *testing.T,h *StructuralHistorySnapshot,l *crdt.StructuralLegacySnapshot){
			h.Records[2].Node.Editor.TraceIds=nil
		},ErrStructuralLegacyWriter},
		{"stale-trace-writer",func(t *testing.T,h *StructuralHistorySnapshot,l *crdt.StructuralLegacySnapshot){
			structuralLegacySeedMutate(t,l,func(a *anyenc.Arena,v *anyenc.Value){
				v.Get(crdt.VersionsKey,"style").Set("bold",a.NewString("peer-create"))
			})
		},ErrStructuralLegacyWriter},
		{"unsupported-reserved-metadata",func(t *testing.T,h *StructuralHistorySnapshot,l *crdt.StructuralLegacySnapshot){
			structuralLegacySeedMutate(t,l,func(a *anyenc.Arena,v *anyenc.Value){v.Set("_co",a.NewString("unknown"))})
		},ErrStructuralLegacyMetadata},
		{"whole-input-digest-mismatch",func(t *testing.T,h *StructuralHistorySnapshot,l *crdt.StructuralLegacySnapshot){
			l.Rows[0].ValueBytes[len(l.Rows[0].ValueBytes)-1]^=1
		},ErrStructuralLegacyState},
	}
	for _,test:=range cases { t.Run(test.name,func(t *testing.T){
		history,local:=structuralLegacySeedFixture(t,"peer")
		test.mutate(t,&history,&local)
		got,err:=structuralNativeLegacyRows(history,local,crdt.DefaultStructuralSeedLimits())
		if !errors.Is(err,test.want) || got!=nil { t.Fatalf("unproved state accepted: %#v %v, want %v",got,err,test.want) }
	}) }
}

func TestStructuralLegacySeedRetainsPermanentIdentityAndRefusesPartialBounds(t *testing.T) {
	history,local:=structuralLegacySeedFixture(t,"peer")
	deletion:=crdt.Change{SpaceId:"space",ObjectId:"object",Dataset:"editor_blocks",DataVersion:"editor_blocks-v1",
		ChangeId:"cid-delete",VersionId:"peer-delete",Creator:"fixture-writer",ACLHeadId:"fixture-acl",
		PrevIds:[]string{"cid-style"},Records:[]crdt.RecordChange{{Id:"row",Ops:[]crdt.Op{{Type:crdt.OpDelete}}}}}
	history.Records=append(history.Records,StructuralHistoryRecord{LocalVersion:"peer-delete",AddSeq:4,
		Node:structural.NativeCausalNode{ChangeID:deletion.ChangeId,Creator:deletion.Creator,ACLHeadID:deletion.ACLHeadId,
			DataType:deletion.Dataset,Parents:deletion.PrevIds,Editor:&deletion}})
	arena:=&anyenc.Arena{};tombstone:=arena.NewObject()
	tombstone.Set("id",arena.NewString("row"));tombstone.Set("_deletedAt",arena.NewDateTimeMillis(12345))
	ver:=arena.NewObject();ver.Set("id",arena.NewString("peer-create"));ver.Set("*",arena.NewString("peer-delete"))
	tombstone.Set(crdt.VersionsKey,ver);tombstone.Set("_addSeq",arena.NewNumberInt(4))
	body:=tombstone.MarshalTo(nil)
	local.Rows=[]crdt.StructuralLegacyRow{{ID:"row",ValueBytes:body,LocalSHA256:structuralHistoryDigest(body),PermanentlyDeleted:true}}
	got,err:=structuralNativeLegacyRows(history,local,crdt.DefaultStructuralSeedLimits())
	if err!=nil || len(got)!=1 || !got[0].PermanentlyDeleted || got[0].CreationCID!="cid-create" {
		t.Fatalf("permanent identity lost: %#v %v",got,err)
	}
	parser:=&anyenc.Parser{};value,err:=parser.Parse(got[0].CanonicalValue)
	if err!=nil || value.Get("_deletedAt").Type()!=anyenc.TypeDateTime ||
		value.GetString(crdt.VersionsKey,"*")!="cid-delete" || value.Get(crdt.TracesKey)!=nil {
		t.Fatal("tombstone/clear provenance changed",err)
	}
	limits:=crdt.DefaultStructuralSeedLimits();limits.TotalBytes=1
	if partial,err:=structuralNativeLegacyRows(history,local,limits);!errors.Is(err,crdt.ErrStructuralSeedBound) || partial!=nil {
		t.Fatalf("byte-bound refusal returned partial state: %#v %v",partial,err)
	}
	limits=crdt.DefaultStructuralSeedLimits();limits.RowBytes=len(body)-1
	if partial,err:=structuralNativeLegacyRows(history,local,limits);!errors.Is(err,ErrStructuralLegacyState) || partial!=nil {
		t.Fatalf("oversized owned row accepted: %#v %v",partial,err)
	}
	limits=crdt.DefaultStructuralSeedLimits();limits.Nodes=1
	history.Records[0].Node.Editor.Records=append(history.Records[0].Node.Editor.Records,crdt.RecordChange{Id:"another-row"})
	if partial,err:=structuralNativeLegacyRows(history,local,limits);!errors.Is(err,crdt.ErrStructuralSeedBound) || partial!=nil {
		t.Fatalf("history touch bound returned partial state: %#v %v",partial,err)
	}
}
