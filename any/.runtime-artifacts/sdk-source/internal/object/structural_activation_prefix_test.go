package object

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"reflect"
	"sort"
	"strings"
	"testing"

	anystore "github.com/anyproto/any-store/v2"
	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/schema"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

// These tests combine real isolated DB/Controller replay and the detached
// graph/manifest boundary. Envelope labels are explicitly NOT signatures or
// account authority. They never call the public Object capture/commit methods.
// A separate real native suite must qualify those cryptographic/lifetime joins.
type activationPrefixFixtureHandler struct{ crdt.DefaultHandler }
func (activationPrefixFixtureHandler) NewStructuralLegacyReplayHandler() crdt.Handler {
	return activationPrefixFixtureHandler{}
}

func activationPrefixFixtureObject(t *testing.T) (*Object,anystore.DB) {
	t.Helper()
	db,err:=anystore.Open(context.Background(),":activation-prefix-source:",&anystore.Config{
		InMemory:true,ReadConcurrency:1,CacheSize:32,
	})
	if err!=nil { t.Fatal(err) }
	c,err:=crdt.NewController(context.Background(),"object",db,crdt.HandlerReg{
		Name:"editor_blocks",Handler:activationPrefixFixtureHandler{},Schema:schema.Dataset{Dynamic:true},
	})
	if err!=nil { _=db.Close();t.Fatal(err) }
	c.SetSpaceId("space")
	t.Cleanup(func(){
		if err:=c.CloseOwnedCollections();err!=nil { t.Errorf("source handles: %v",err) }
		if err:=db.Close();err!=nil { t.Errorf("source DB: %v",err) }
	})
	return &Object{ctrl:c,spaceId:"space"},db
}

func activationPrefixFixtureHistory(t *testing.T,localPrefix string) StructuralHistorySnapshot {
	t.Helper()
	scope:=structural.Scope{SpaceID:"space",ObjectID:"object",Dataset:"editor_blocks"}
	h:=StructuralHistorySnapshot{Scope:scope,Activation:"object",Ancestors:[]string{"object"},
		Frontier:[]string{"cid-late"}}
	h.Records=append(h.Records,StructuralHistoryRecord{
		Root:true,Node:structural.NativeCausalNode{ChangeID:"object",Creator:"fixture-account"},
		Raw:[]byte("opaque unsigned fixture root; not native authority"),
	})
	a:=&anyenc.Arena{}
	body:=a.NewObject();body.Set("type",a.NewString("paragraph"))
	body.Set("text",a.NewString("before"))
	style:=a.NewObject();style.Set("inherited",a.NewString("preserve"))
	body.Set("style",style)
	unknown:=a.NewObject();unknown.Set("bytes",a.NewBinary([]byte{0,255,1}))
	unknown.Set("label",a.NewString("unknown\x00ordinary"))
	body.Set("ordinaryFuture",unknown)
	retired:=a.NewObject();retired.Set("type",a.NewString("paragraph"));retired.Set("text",a.NewString("retire"))
	records:=[]crdt.RecordChange{
		{Id:"row-a",Upsert:true,Ops:[]crdt.Op{{Type:crdt.OpSet,Payload:body}}},
		{Id:"row-a",Ops:[]crdt.Op{{Type:crdt.OpSet,Path:[]string{"text"},Payload:a.NewString("אבג 👩🏽‍💻 exact")}}},
		{Id:"row-a",Ops:[]crdt.Op{{Type:crdt.OpSet,Path:[]string{"style","bold"},Payload:a.NewTrue()}}},
		{Id:"row-z",Upsert:true,Ops:[]crdt.Op{{Type:crdt.OpSet,Payload:retired}}},
		{Id:"row-z",Ops:[]crdt.Op{{Type:crdt.OpDelete}}},
		{Id:"row-z",Upsert:true,Ops:[]crdt.Op{{Type:crdt.OpSet,Payload:retired}}},
	}
	ids:=[]string{"cid-create","cid-text","cid-style","cid-retire","cid-delete","cid-late"}
	for i,id:=range ids {
		parent:="object";if i>0 { parent=ids[i-1] }
		change:=crdt.Change{
			SpaceId:scope.SpaceID,ObjectId:scope.ObjectID,Dataset:scope.Dataset,
			DataVersion:"editor_blocks-v1",ChangeId:id,VersionId:crdt.VersionId(fmt.Sprintf("%s-%03d",localPrefix,i+1)),
			AddSeq:uint64(i+1),Timestamp:int64(10+i),Creator:"fixture-account",ACLHeadId:"fixture-acl",
			PrevIds:[]string{parent},Records:[]crdt.RecordChange{records[i]},
		}
		if i==2 { change.TraceIds=[]string{"trace-a",""} }
		payload,err:=NewCodec().Encode(&change)
		if err!=nil { t.Fatal(err) }
		raw:=[]byte("opaque fixture envelope: "+id)
		h.Records=append(h.Records,StructuralHistoryRecord{
			LocalVersion:change.VersionId,AddSeq:change.AddSeq,Timestamp:change.Timestamp,
			Raw:raw,Decrypted:payload,
			Node:structural.NativeCausalNode{
				ChangeID:id,Parents:[]string{parent},Creator:change.Creator,ACLHeadID:change.ACLHeadId,
				DataType:scope.Dataset,Editor:&change,RawSHA256:structuralHistoryDigest(raw),
				PayloadSHA256:structuralHistoryDigest(payload),
			},
		})
	}
	return h
}

func activationPrefixFixtureManifest(t *testing.T,h StructuralHistorySnapshot,rows []StructuralNativeLegacyRow) structuralActivationManifest {
	t.Helper()
	m:=structuralActivationManifest{
		Contract:StructuralActivationRecordContract,SeedContract:StructuralLegacySeedContract,
		AccountID:"fixture-account",Scope:h.Scope,OperationID:strings.Repeat("a",64),
		NativeParents:append([]string(nil),h.Frontier...),
	}
	for _,record:=range h.Records { m.CoveredInputIDs=append(m.CoveredInputIDs,record.Node.ChangeID) }
	sort.Strings(m.CoveredInputIDs);sort.Strings(m.NativeParents)
	for _,row:=range rows {
		m.Rows=append(m.Rows,structuralActivationManifestRow{
			ID:row.ID,CreationCID:row.CreationCID,PermanentlyDeleted:row.PermanentlyDeleted,
			CanonicalValue:bytes.Clone(row.CanonicalValue),CanonicalSHA256:row.CanonicalSHA256,
		})
	}
	var err error
	m.SeedSHA256,err=structuralActivationStableSeed(m)
	if err!=nil { t.Fatal(err) }
	return m
}

func activationPrefixFixtureWithActivation(t *testing.T,h StructuralHistorySnapshot,m structuralActivationManifest) StructuralHistorySnapshot {
	t.Helper()
	payload,err:=structuralActivationEncode(m);if err!=nil { t.Fatal(err) }
	h.Activation="cid-activation"
	h.Ancestors=append(append([]string(nil),m.CoveredInputIDs...),"cid-activation")
	sort.Strings(h.Ancestors)
	h.Frontier=[]string{"cid-activation"}
	raw:=[]byte("opaque activation fixture envelope")
	h.Records=append(h.Records,StructuralHistoryRecord{
		Raw:raw,Decrypted:payload,LocalVersion:"local-activation",AddSeq:50,
		Node:structural.NativeCausalNode{ChangeID:"cid-activation",Parents:append([]string(nil),m.NativeParents...),
			Creator:"fixture-account",ACLHeadID:"fixture-acl",DataType:migrationintent.StructuralActivationDataset,
			RawSHA256:structuralHistoryDigest(raw),PayloadSHA256:structuralHistoryDigest(payload)},
	})
	return h
}

func TestStructuralActivationPrefixReplaysRealDBAndErasesLocalVersionEncoding(t *testing.T) {
	oA,dbA:=activationPrefixFixtureObject(t)
	oB,dbB:=activationPrefixFixtureObject(t)
	hA,hB:=activationPrefixFixtureHistory(t,"peer-a-order"),activationPrefixFixtureHistory(t,"unrelated-peer-z")
	// Delivery slice order is deliberately different. Native ancestry and the
	// peer's own original VersionId mapping remain unchanged.
	for i,j:=1,len(hB.Records)-1;i<j;i,j=i+1,j-1 { hB.Records[i],hB.Records[j]=hB.Records[j],hB.Records[i] }
	a,nA,rejectedA,err:=oA.structuralReplayNativePrefixLocked(context.Background(),hA,crdt.DefaultStructuralSeedLimits())
	if err!=nil { t.Fatal(err) }
	b,nB,rejectedB,err:=oB.structuralReplayNativePrefixLocked(context.Background(),hB,crdt.DefaultStructuralSeedLimits())
	if err!=nil || nA!=6 || nB!=6 || rejectedA!=1 || rejectedB!=1 || !reflect.DeepEqual(a,b) {
		t.Fatalf("native CID normalization differs after real original replay: %v %d/%d %d/%d",err,nA,nB,rejectedA,rejectedB)
	}
	if len(a)!=2 || a[0].CreationCID!="cid-create" || !a[1].PermanentlyDeleted {
		t.Fatal("creation identity or permanent tombstone lost")
	}
	parser:=&anyenc.Parser{};value,err:=parser.Parse(a[0].CanonicalValue)
	if err!=nil { t.Fatal(err) }
	if value.GetString("text")!="אבג 👩🏽‍💻 exact" ||
		value.GetString(crdt.VersionsKey,"text")!="cid-text" ||
		value.GetString(crdt.VersionsKey,"style","bold")!="cid-style" ||
		value.GetString("style","inherited")!="preserve" ||
		value.GetString("ordinaryFuture","label")!="unknown\x00ordinary" ||
		!bytes.Equal(value.GetBytes("ordinaryFuture","bytes"),[]byte{0,255,1}) {
		t.Fatal("whole nested provenance/unknown content was flattened")
	}
	m:=activationPrefixFixtureManifest(t,hA,a)
	payload,err:=structuralActivationEncode(m)
	if err!=nil { t.Fatal(err) }
	decoded,err:=structuralActivationParsePayload(payload)
	if err!=nil || !reflect.DeepEqual(m,decoded) { t.Fatal("actual codec/closed manifest mismatch",err) }
	for _,db:=range []anystore.DB{dbA,dbB} {
		if _,err:=db.OpenCollection(context.Background(),"object_editor_blocks");!errors.Is(err,anystore.ErrCollectionNotFound) {
			t.Fatal("verification materialized a live editor collection",err)
		}
	}
}

func TestStructuralActivationPrefixSeparatesConcurrentLegacyEditsAndClosesParents(t *testing.T) {
	o,_:=activationPrefixFixtureObject(t)
	fresh:=func() (StructuralHistorySnapshot,structuralActivationManifest) {
		h:=activationPrefixFixtureHistory(t,"peer")
		rows,_,_,err:=o.structuralReplayNativePrefixLocked(context.Background(),h,crdt.DefaultStructuralSeedLimits())
		if err!=nil { t.Fatal(err) }
		m:=activationPrefixFixtureManifest(t,h,rows)
		h=activationPrefixFixtureWithActivation(t,h,m)
		return h,m
	}
	h,m:=fresh()
	a:=&anyenc.Arena{}
	tail:=crdt.Change{
		SpaceId:"space",ObjectId:"object",Dataset:"editor_blocks",DataVersion:"editor_blocks-v1",
		ChangeId:"cid-concurrent",VersionId:"peer-z",AddSeq:51,Timestamp:51,
		Creator:"fixture-account",ACLHeadId:"fixture-acl",PrevIds:[]string{"object"},
		Records:[]crdt.RecordChange{{Id:"row-a",Ops:[]crdt.Op{{Type:crdt.OpSet,Path:[]string{"text"},Payload:a.NewString("outside activation")}}}},
	}
	h.Records=append(h.Records,StructuralHistoryRecord{
		LocalVersion:tail.VersionId,AddSeq:tail.AddSeq,Node:structural.NativeCausalNode{
			ChangeID:tail.ChangeId,Creator:tail.Creator,ACLHeadID:tail.ACLHeadId,DataType:tail.Dataset,Parents:tail.PrevIds,Editor:&tail,
		},
	})
	h.Frontier=[]string{"cid-activation","cid-concurrent"}
	prefix,conflicts,err:=structuralActivationCoveredPrefix(h,"cid-activation",m)
	if err!=nil || !reflect.DeepEqual(conflicts,[]string{"cid-concurrent"}) ||
		len(prefix.Records)!=len(m.CoveredInputIDs) { t.Fatal("legacy tail silently joined seed",conflicts,err) }
	rows,_,_,err:=o.structuralReplayNativePrefixLocked(context.Background(),prefix,crdt.DefaultStructuralSeedLimits())
	if err!=nil || !structuralActivationRowsEqual(rows,m.Rows) { t.Fatal("covered original prefix changed",err) }
	cases:=[]struct{name string;mutate func(*StructuralHistorySnapshot,*structuralActivationManifest);want error}{
		{"omitted-ancestor",func(h *StructuralHistorySnapshot,m *structuralActivationManifest){m.CoveredInputIDs=m.CoveredInputIDs[1:]},ErrStructuralActivationPrefix},
		{"unrelated-covered-id",func(h *StructuralHistorySnapshot,m *structuralActivationManifest){m.CoveredInputIDs[0]="absent";sort.Strings(m.CoveredInputIDs)},ErrStructuralActivationPrefix},
		{"false-direct-parent",func(h *StructuralHistorySnapshot,m *structuralActivationManifest){m.NativeParents=[]string{"object"}},ErrStructuralActivationPrefix},
		{"cycle",func(h *StructuralHistorySnapshot,m *structuralActivationManifest){h.Records[1].Node.Parents=[]string{"object","cid-late"}},ErrStructuralHistory},
		{"duplicate-record",func(h *StructuralHistorySnapshot,m *structuralActivationManifest){h.Records=append(h.Records,h.Records[1])},ErrStructuralActivationPrefix},
		{"foreign-scope",func(h *StructuralHistorySnapshot,m *structuralActivationManifest){m.Scope.SpaceID="foreign"},ErrStructuralActivationPrefix},
		{"unsupported-editor-version",func(h *StructuralHistorySnapshot,m *structuralActivationManifest){h.Records[1].Node.Editor.DataVersion="unknown"},ErrStructuralActivationPrefix},
		{"oversized-parent-frontier",func(h *StructuralHistorySnapshot,m *structuralActivationManifest){m.NativeParents=make([]string,33)},ErrStructuralActivationPrefix},
	}
	for _,test:=range cases { t.Run(test.name,func(t *testing.T){
		h,m:=fresh();test.mutate(&h,&m)
		_,_,err:=structuralActivationCoveredPrefix(h,"cid-activation",m)
		if !errors.Is(err,test.want) { t.Fatalf("wrong complete-prefix refusal: %v, want %v",err,test.want) }
	}) }
}

func TestStructuralActivationPrefixRejectsRehashedFalseManifestRows(t *testing.T) {
	o,_:=activationPrefixFixtureObject(t)
	h:=activationPrefixFixtureHistory(t,"peer")
	rows,_,_,err:=o.structuralReplayNativePrefixLocked(context.Background(),h,crdt.DefaultStructuralSeedLimits())
	if err!=nil { t.Fatal(err) }
	base:=activationPrefixFixtureManifest(t,h,rows)
	clone:=func()structuralActivationManifest {
		raw,err:=json.Marshal(base);if err!=nil { t.Fatal(err) }
		var m structuralActivationManifest;if err:=json.Unmarshal(raw,&m);err!=nil { t.Fatal(err) };return m
	}
	cases:=[]struct{name string;mutate func(*structuralActivationManifest)}{
		{"content",func(m *structuralActivationManifest){
			p:=&anyenc.Parser{};v,err:=p.Parse(m.Rows[0].CanonicalValue);if err!=nil { t.Fatal(err) }
			a:=&anyenc.Arena{};v.Set("text",a.NewString("forged but signed-looking"))
			m.Rows[0].CanonicalValue,err=crdt.CanonicalStructuralSeedValue(v,crdt.DefaultStructuralSeedLimits());if err!=nil { t.Fatal(err) }
		}},
		{"nested-writer",func(m *structuralActivationManifest){
			p:=&anyenc.Parser{};v,err:=p.Parse(m.Rows[0].CanonicalValue);if err!=nil { t.Fatal(err) }
			a:=&anyenc.Arena{};v.Get(crdt.VersionsKey).Set("text",a.NewString("cid-create"))
			m.Rows[0].CanonicalValue,err=crdt.CanonicalStructuralSeedValue(v,crdt.DefaultStructuralSeedLimits());if err!=nil { t.Fatal(err) }
		}},
		{"unknown-field",func(m *structuralActivationManifest){
			p:=&anyenc.Parser{};v,err:=p.Parse(m.Rows[0].CanonicalValue);if err!=nil { t.Fatal(err) }
			a:=&anyenc.Arena{};v.Set("ordinaryFuture",a.NewString("discarded original value"))
			m.Rows[0].CanonicalValue,err=crdt.CanonicalStructuralSeedValue(v,crdt.DefaultStructuralSeedLimits());if err!=nil { t.Fatal(err) }
		}},
		{"tombstone",func(m *structuralActivationManifest){m.Rows[1].PermanentlyDeleted=false}},
		{"missing-row",func(m *structuralActivationManifest){m.Rows=m.Rows[:1]}},
	}
	for _,test:=range cases { t.Run(test.name,func(t *testing.T){
		m:=clone();test.mutate(&m)
		for i:=range m.Rows { m.Rows[i].CanonicalSHA256=structuralHistoryDigest(m.Rows[i].CanonicalValue) }
		m.SeedSHA256,err=structuralActivationStableSeed(m);if err!=nil { t.Fatal(err) }
		payload,err:=structuralActivationEncode(m);if err!=nil { t.Fatal(err) }
		parsed,err:=structuralActivationParsePayload(payload)
		if err!=nil { t.Fatalf("fixture must reach semantic comparison with valid self-digests: %v",err) }
		if structuralActivationRowsEqual(rows,parsed.Rows) {
			t.Fatal("self-consistent forged manifest was certified without original-prefix equality")
		}
	}) }
}

func TestStructuralActivationPayloadRefusesNoncanonicalAndForeignIdentity(t *testing.T) {
	o,_:=activationPrefixFixtureObject(t)
	h:=activationPrefixFixtureHistory(t,"peer")
	rows,_,_,err:=o.structuralReplayNativePrefixLocked(context.Background(),h,crdt.DefaultStructuralSeedLimits())
	if err!=nil { t.Fatal(err) }
	m:=activationPrefixFixtureManifest(t,h,rows)
	manifest,err:=json.Marshal(m);if err!=nil { t.Fatal(err) }
	encodeText:=func(raw string)[]byte {
		a:=&anyenc.Arena{}
		change:=crdt.Change{Dataset:migrationintent.StructuralActivationDataset,
			DataVersion:migrationintent.StructuralActivationDataVersion,
			Records:[]crdt.RecordChange{{Upsert:true,Ops:[]crdt.Op{{Type:crdt.OpSet,Path:[]string{"activation"},Payload:a.NewString(raw)}}}}}
		payload,err:=NewCodec().Encode(&change);if err!=nil { t.Fatal(err) };return payload
	}
	for _,test:=range []struct{name,suffix string}{
		{"unknown-member",`,"unexpected":true}`},
		{"duplicate-member",`,"contract":"pinkha-structural-native-activation-record-v1"}`},
	} { t.Run(test.name,func(t *testing.T){
		bad:=strings.TrimSuffix(string(manifest),"}")+test.suffix
		if _,err:=structuralActivationParsePayload(encodeText(bad));!errors.Is(err,ErrStructuralActivationRecord) {
			t.Fatal("noncanonical closed manifest accepted",err)
		}
	}) }
	payload,err:=structuralActivationEncode(m);if err!=nil { t.Fatal(err) }
	entry:=migrationintent.PreparedStructuralActivation{
		Binding:migrationintent.StructuralActivationBinding{AccountID:m.AccountID,SpaceID:m.Scope.SpaceID,
			ObjectID:m.Scope.ObjectID,OperationID:m.OperationID},
		SeedSHA256:m.SeedSHA256,NativeParents:m.NativeParents,ChangeID:"cid-activation",Payload:payload,
	}
	// This is a private parser DATA fixture with no StoreID, journal, signature
	// or native claim. Its baseline must reach the intended exact identity gate.
	if _,err:=structuralActivationDecode(&entry);err!=nil { t.Fatal("valid detached parser fixture refused",err) }
	t.Run("wrong-owner",func(t *testing.T){
		wrong:=entry;wrong.Binding.AccountID="foreign"
		if _,err:=structuralActivationDecode(&wrong);!errors.Is(err,ErrStructuralActivationRecord) { t.Fatal(err) }
	})
	t.Run("self-covered",func(t *testing.T){
		bad:=m;bad.CoveredInputIDs=append(append([]string(nil),m.CoveredInputIDs...),entry.ChangeID)
		sort.Strings(bad.CoveredInputIDs)
		bad.SeedSHA256,err=structuralActivationStableSeed(bad);if err!=nil { t.Fatal(err) }
		badPayload,err:=structuralActivationEncode(bad);if err!=nil { t.Fatal(err) }
		wrong:=entry;wrong.Payload=badPayload;wrong.SeedSHA256=bad.SeedSHA256
		if _,err:=structuralActivationDecode(&wrong);!errors.Is(err,ErrStructuralActivationRecord) { t.Fatal(err) }
	})
}
