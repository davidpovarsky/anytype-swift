package crdt

import (
	"bytes"
	"context"
	"errors"
	"path/filepath"
	"testing"

	anystore "github.com/anyproto/any-store/v2"
	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/schema"
)

// Real any-store/Controller fixtures. Local labels below are deliberately not
// signed DAG identities or feature authority. No prior projection tests run.
func structuralSeedFixture(t *testing.T,dataset string) (anystore.DB,*Controller) {
	t.Helper()
	db,err:=anystore.Open(context.Background(),filepath.Join(t.TempDir(),"seed.db"),nil)
	if err!=nil { t.Fatal(err) }
	controller,err:=NewController(context.Background(),"object",db,HandlerReg{
		Name:dataset,Handler:DefaultHandler{},Schema:schema.Dataset{Dynamic:true},
	})
	if err!=nil { _=db.Close();t.Fatal(err) }
	controller.SetSpaceId("space")
	t.Cleanup(func(){
		if err:=controller.CloseOwnedCollections();err!=nil { t.Errorf("close handles: %v",err) }
		if err:=db.Close();err!=nil { t.Errorf("close database: %v",err) }
	})
	return db,controller
}

func structuralSeedCreate(t *testing.T,c *Controller,id,version string,seq uint64) {
	t.Helper()
	arena:=&anyenc.Arena{}
	payload:=arena.NewObject()
	payload.Set("type",arena.NewString("paragraph"))
	payload.Set("text",arena.NewString("אבג before 👩🏽‍💻 after"))
	opaque:=arena.NewObject()
	opaque.Set("future",arena.NewBinary([]byte{0,1,255}))
	opaque.Set("key\x00tail",arena.NewString("value\x00tail"))
	payload.Set("unrecognizedOrdinaryField",opaque)
	_,err:=c.ApplyChangeWithResult(context.Background(),Change{
		SpaceId:"space",ObjectId:"object",Dataset:"editor_blocks",DataVersion:"fixture",
		ChangeId:"fixture-"+version,VersionId:VersionId(version),AddSeq:seq,Timestamp:10,
		Records:[]RecordChange{{Id:id,Upsert:true,Ops:[]Op{{Type:OpSet,Payload:payload}}}},
	})
	if err!=nil { t.Fatal(err) }
}

func TestStructuralLegacyReadOwnsWholeRowsAndTombstones(t *testing.T) {
	_,controller:=structuralSeedFixture(t,"editor_blocks")
	structuralSeedCreate(t,controller,"block-a","local-a",1)
	structuralSeedCreate(t,controller,"block-b","local-b",2)
	_,err:=controller.ApplyChangeWithResult(context.Background(),Change{
		SpaceId:"space",ObjectId:"object",Dataset:"editor_blocks",DataVersion:"fixture",
		ChangeId:"fixture-delete",VersionId:"local-z",AddSeq:3,Timestamp:20,
		Records:[]RecordChange{{Id:"block-b",Ops:[]Op{{Type:OpDelete}}}},
	})
	if err!=nil { t.Fatal(err) }
	beforeAdd:=controller.MaxAddSeq()
	got,err:=controller.ReadStructuralLegacyRows(context.Background(),DefaultStructuralSeedLimits())
	if err!=nil { t.Fatal(err) }
	if got==nil || !got.CollectionPresent || len(got.Rows)!=2 || got.MaxAddSeq!=3 ||
		got.SpaceID!="space" || got.ObjectID!="object" || got.Dataset!="editor_blocks" {
		t.Fatalf("incomplete native-value snapshot: %#v",got)
	}
	if got.Rows[0].ID!="block-a" || got.Rows[0].PermanentlyDeleted ||
		got.Rows[1].ID!="block-b" || !got.Rows[1].PermanentlyDeleted {
		t.Fatal("missing live/tombstone row or canonical identity order")
	}
	parser:=&anyenc.Parser{}
	value,err:=parser.Parse(got.Rows[0].ValueBytes)
	if err!=nil { t.Fatal(err) }
	if value.GetString("text")!="אבג before 👩🏽‍💻 after" ||
		!bytes.Equal(value.Get("unrecognizedOrdinaryField","future").GetBytes(),[]byte{0,1,255}) ||
		value.GetString("unrecognizedOrdinaryField","key\x00tail")!="value\x00tail" ||
		value.Get(VersionsKey)==nil {
		t.Fatal("ordinary unknown fields, Unicode or local provenance changed")
	}
	firstDigest:=got.LocalSHA256
	owned:=append([]byte(nil),got.Rows[0].ValueBytes...)
	got.Rows[0].ValueBytes[0]=0xff
	again,err:=controller.ReadStructuralLegacyRows(context.Background(),DefaultStructuralSeedLimits())
	if err!=nil { t.Fatal(err) }
	if again.LocalSHA256!=firstDigest || !bytes.Equal(again.Rows[0].ValueBytes,owned) ||
		controller.MaxAddSeq()!=beforeAdd || len(again.Rows)!=2 || !again.Rows[1].PermanentlyDeleted {
		t.Fatal("caller mutation leaked into DB or read changed ordinary state")
	}
}

// Inject only the public open-error boundary around a real temporary DB.
// The Controller, read transaction and subsequent successful reads remain real.
type structuralSeedOpenFailureDB struct {
	anystore.DB
	openError error
}

func (db structuralSeedOpenFailureDB) OpenCollection(context.Context,string) (anystore.Collection,error) {
	return nil,db.openError
}

func TestStructuralLegacyReadRefusesPartialBoundsAndAmbientTransactions(t *testing.T) {
	db,controller:=structuralSeedFixture(t,"editor_blocks")
	missing,err:=controller.ReadStructuralLegacyRows(context.Background(),DefaultStructuralSeedLimits())
	if missing!=nil || !errors.Is(err,ErrStructuralSeedRead) || !errors.Is(err,anystore.ErrCollectionNotFound) {
		t.Fatalf("missing/open-refused collection must not certify an empty snapshot: %#v %v",missing,err)
	}
	if _,err:=db.OpenCollection(context.Background(),"object_editor_blocks");!errors.Is(err,anystore.ErrCollectionNotFound) {
		t.Fatalf("read created the ordinary collection: %v",err)
	}
	// Use the original native write-side constructor only in fixture setup.
	// The reader then proves an existing empty collection without creating it.
	if handle,err:=controller.collectionForWrite(context.Background(),"editor_blocks");err!=nil || handle==nil {
		t.Fatal("create actual empty fixture collection",err)
	}
	empty,err:=controller.ReadStructuralLegacyRows(context.Background(),DefaultStructuralSeedLimits())
	if err!=nil || empty==nil || !empty.CollectionPresent || len(empty.Rows)!=0 {
		t.Fatalf("existing empty collection was not read exactly: %#v %v",empty,err)
	}
	structuralSeedCreate(t,controller,"block-a","local-a",1)
	structuralSeedCreate(t,controller,"block-b","local-b",2)
	full,err:=controller.ReadStructuralLegacyRows(context.Background(),DefaultStructuralSeedLimits())
	if err!=nil { t.Fatal(err) }
	// A second actual Controller has no resident editor handle. The old peek
	// would fold either injected error into a false empty success despite
	// these two existing rows. Each error must now survive as a refusal.
	fresh,err:=NewController(context.Background(),"object",db,HandlerReg{
		Name:"editor_blocks",Handler:DefaultHandler{},Schema:schema.Dataset{Dynamic:true},
	})
	if err!=nil { t.Fatal(err) }
	fresh.SetSpaceId("space")
	t.Cleanup(func(){ if err:=fresh.CloseOwnedCollections();err!=nil { t.Errorf("close fresh handles: %v",err) } })
	for _,openErr:=range []error{anystore.ErrCollectionClosed,anystore.ErrCollectionNotFound} {
		fresh.db=structuralSeedOpenFailureDB{DB:db,openError:openErr}
		result,readErr:=fresh.ReadStructuralLegacyRows(context.Background(),DefaultStructuralSeedLimits())
		fresh.db=db
		if result!=nil || !errors.Is(readErr,ErrStructuralSeedRead) || !errors.Is(readErr,openErr) {
			t.Fatalf("open error became a snapshot: %#v %v (want %v)",result,readErr,openErr)
		}
	}
	verified,err:=fresh.ReadStructuralLegacyRows(context.Background(),DefaultStructuralSeedLimits())
	if err!=nil || verified==nil || len(verified.Rows)!=2 || !verified.CollectionPresent {
		t.Fatalf("open-error injection changed actual rows: %#v %v",verified,err)
	}
	bounded:=DefaultStructuralSeedLimits();bounded.Rows=1
	if result,err:=controller.ReadStructuralLegacyRows(context.Background(),bounded);
		!errors.Is(err,ErrStructuralSeedBound) || result!=nil {
		t.Fatalf("partial row result escaped: %#v %v",result,err)
	}
	bounded=DefaultStructuralSeedLimits();bounded.RowBytes=len(full.Rows[0].ValueBytes)-1
	if result,err:=controller.ReadStructuralLegacyRows(context.Background(),bounded);
		!errors.Is(err,ErrStructuralSeedBound) || result!=nil {
		t.Fatalf("oversized value accepted: %#v %v",result,err)
	}
	tx,err:=db.ReadTx(context.Background())
	if err!=nil { t.Fatal(err) }
	result,readErr:=controller.ReadStructuralLegacyRows(tx.Context(),DefaultStructuralSeedLimits())
	closeErr:=tx.Commit()
	if closeErr!=nil { t.Fatal(closeErr) }
	if !errors.Is(readErr,ErrStructuralSeedTransaction) || result!=nil {
		t.Fatalf("ambient transaction accepted: %#v %v",result,readErr)
	}
	cancelled,cancel:=context.WithCancel(context.Background());cancel()
	if result,err:=controller.ReadStructuralLegacyRows(cancelled,DefaultStructuralSeedLimits());
		!errors.Is(err,context.Canceled) || result!=nil { t.Fatalf("cancelled read: %#v %v",result,err) }
	again,err:=controller.ReadStructuralLegacyRows(context.Background(),DefaultStructuralSeedLimits())
	if err!=nil || again.LocalSHA256!=full.LocalSHA256 { t.Fatal("refusal changed original state",err) }
	_,foreign:=structuralSeedFixture(t,"unrelated")
	if result,err:=foreign.ReadStructuralLegacyRows(context.Background(),DefaultStructuralSeedLimits());
		!errors.Is(err,ErrStructuralSeedRead) || result!=nil {
		t.Fatalf("unknown dataset certified empty: %#v %v",result,err)
	}
}

func TestStructuralLegacyCanonicalValuePreservesTypedEscapedContent(t *testing.T) {
	arena:=&anyenc.Arena{}
	makeValue:=func(reverse bool)*anyenc.Value{
		value:=arena.NewObject()
		nested:=arena.NewObject()
		if reverse {
			nested.Set("z",arena.NewString("tail"));nested.Set("",arena.NewString("empty"))
		} else {
			nested.Set("",arena.NewString("empty"));nested.Set("z",arena.NewString("tail"))
		}
		fields:=[]struct{name string;value *anyenc.Value}{
			{"a",nested},{"z\x00key",arena.NewString("NUL\x00emoji🙂")},
			{"binary",arena.NewBinary([]byte{0,255,1})},
			{"instant",arena.NewDateTimeMillis(123456789)},
			{"vector",arena.NewVectorF32([]float32{1.5,-2})},
		}
		if reverse { for i:=len(fields)-1;i>=0;i-- { value.Set(fields[i].name,fields[i].value) }
		} else { for _,field:=range fields { value.Set(field.name,field.value) } }
		return value
	}
	first,second:=makeValue(false),makeValue(true)
	originalFirst,originalSecond:=first.MarshalTo(nil),second.MarshalTo(nil)
	if bytes.Equal(originalFirst,originalSecond) { t.Fatal("fixture needs different native insertion order") }
	a,err:=CanonicalStructuralSeedValue(first,DefaultStructuralSeedLimits())
	if err!=nil { t.Fatal(err) }
	b,err:=CanonicalStructuralSeedValue(second,DefaultStructuralSeedLimits())
	if err!=nil || !bytes.Equal(a,b) { t.Fatal("equivalent values did not canonicalize",err) }
	if !bytes.Equal(originalFirst,first.MarshalTo(nil)) || !bytes.Equal(originalSecond,second.MarshalTo(nil)) {
		t.Fatal("canonicalization mutated a borrowed native value")
	}
	parser:=&anyenc.Parser{}
	value,err:=parser.Parse(a)
	if err!=nil { t.Fatal(err) }
	if value.GetString("z\x00key")!="NUL\x00emoji🙂" || value.GetString("a","")!="empty" ||
		value.Get("instant").Type()!=anyenc.TypeDateTime || value.Get("vector").Type()!=anyenc.TypeVectorF32 ||
		!bytes.Equal(value.GetBytes("binary"),[]byte{0,255,1}) {
		t.Fatal("native typed or escaped content changed")
	}
	l:=DefaultStructuralSeedLimits();l.RowBytes=len(a)
	if exact,err:=CanonicalStructuralSeedValue(first,l);err!=nil || !bytes.Equal(exact,a) {
		t.Fatal("exact escaped-byte boundary refused",err)
	}
	l.RowBytes--
	if _,err:=CanonicalStructuralSeedValue(first,l);!errors.Is(err,ErrStructuralSeedBound) {
		t.Fatalf("one-byte-over escaped value did not refuse: %v",err)
	}
	deep:=arena.NewArray();child:=arena.NewArray();child.SetArrayItem(0,arena.NewString("x"));deep.SetArrayItem(0,child)
	l=DefaultStructuralSeedLimits();l.Depth=1
	if _,err:=CanonicalStructuralSeedValue(deep,l);!errors.Is(err,ErrStructuralSeedBound) {
		t.Fatalf("nested shape ignored traversal bound: %v",err)
	}
	collision:=arena.NewObject();collision.Set("\x1f",arena.NewString("cannot roundtrip distinctly"))
	if _,err:=CanonicalStructuralSeedValue(collision,DefaultStructuralSeedLimits());!errors.Is(err,ErrStructuralSeedRead) {
		t.Fatalf("native empty-key collision was certified: %v",err)
	}
}
