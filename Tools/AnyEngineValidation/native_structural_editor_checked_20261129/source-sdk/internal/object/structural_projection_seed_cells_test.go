package object

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"reflect"
	"testing"
	"time"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

// Real disposable Controller replay produces these native row bytes. The
// retained prefix fixture's envelope labels are detached, not signed authority.
// No public Object capture/append method, account, Store or editor capability is
// fabricated. Old test methods are compile-only and never selected here.
func nativeSeedCellsFixture(t *testing.T,localPrefix string) *structuralVerifiedActivationPrefix {
	t.Helper()
	o,_:=activationPrefixFixtureObject(t)
	return nativeSeedCellsFixtureAt(t,o,localPrefix)
}

func nativeSeedCellsFixtureAt(t *testing.T,o *Object,localPrefix string) *structuralVerifiedActivationPrefix {
	t.Helper()
	ctx,cancel:=context.WithTimeout(context.Background(),30*time.Second)
	t.Cleanup(cancel)
	h:=activationPrefixFixtureHistory(t,localPrefix)
	rows,replayed,rejections,err:=o.structuralReplayNativePrefixLocked(ctx,h,crdt.DefaultStructuralSeedLimits())
	if err!=nil { t.Fatal(err) }
	m:=activationPrefixFixtureManifest(t,h,rows)
	h.Activation="cid-activation-cells"
	return &structuralVerifiedActivationPrefix{
		manifest:m,history:h,rows:rows,replayed:replayed,rejections:rejections,
	}
}

func nativeSeedCell(t *testing.T,row structural.Row,kind string,path ...string) structural.Field {
	t.Helper()
	name,err:=structuralSeedCellName(kind,path)
	if err!=nil { t.Fatal(err) }
	field,ok:=row.Fields[name]
	if !ok { t.Fatalf("missing %s cell",kind) }
	return field
}

func nativeSeedCellsByID(t *testing.T,result *structuralNativeSeedCells,id string) structural.Row {
	t.Helper()
	for _,row:=range result.checkpoint.Rows { if row.ID==id { return row } }
	t.Fatal("missing expected native row")
	return structural.Row{}
}

func nativeSeedCellsOwnedFixture(source *structuralVerifiedActivationPrefix) *structuralVerifiedActivationPrefix {
	out:=*source
	out.manifest=source.manifest
	out.manifest.CoveredInputIDs=append([]string(nil),source.manifest.CoveredInputIDs...)
	out.rows=make([]StructuralNativeLegacyRow,len(source.rows))
	out.manifest.Rows=append([]structuralActivationManifestRow(nil),source.manifest.Rows...)
	for i,row:=range source.rows {
		out.rows[i]=row
		out.rows[i].CanonicalValue=bytes.Clone(row.CanonicalValue)
		out.rows[i].Versions=make([]NativeVersionLeaf,len(row.Versions))
		for j,leaf:=range row.Versions {
			out.rows[i].Versions[j]=NativeVersionLeaf{Path:append([]string(nil),leaf.Path...),WriterCID:leaf.WriterCID}
		}
		out.manifest.Rows[i].CanonicalValue=bytes.Clone(source.manifest.Rows[i].CanonicalValue)
	}
	return &out
}

func TestStructuralNativeSeedCellsRoundTripActualLegacyRows(t *testing.T) {
	fixture:=nativeSeedCellsFixture(t,"local-seed-a")
	result,err:=structuralBuildNativeSeedCells(fixture,crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	if result.contract!=StructuralNativeSeedCellsContract || !result.requiresEditorSemantics ||
		len(result.checkpoint.Bindings)!=0 || len(result.checkpoint.Rows)!=2 ||
		result.checkpoint.Activation!=fixture.history.Activation {
		t.Fatal("seed representation was incomplete or promoted to editor semantics")
	}
	row:=nativeSeedCellsByID(t,result,"row-a")
	text:=nativeSeedCell(t,row,"value","text")
	bold:=nativeSeedCell(t,row,"value","style","bold")
	inherited:=nativeSeedCell(t,row,"value","style","inherited")
	if text.Writer!="cid-text" || bold.Writer!="cid-style" || inherited.Writer!="cid-create" {
		t.Fatal("independent native writers collapsed or replaced by activation/local order")
	}
	if nativeSeedCell(t,row,"object","style").Writer!=fixture.history.Activation ||
		nativeSeedCell(t,row,"meta",crdt.VersionsKey).Writer!=fixture.history.Activation {
		t.Fatal("representation shape/metadata origin is not explicit activation CID")
	}
	for _,source:=range fixture.rows {
		got:=nativeSeedCellsByID(t,result,source.ID)
		reconstructed,err:=structuralSeedCellsRoundTrip(got,fixture.history.Activation,crdt.DefaultStructuralSeedLimits())
		if err!=nil || !bytes.Equal(reconstructed,source.CanonicalValue) {
			t.Fatalf("complete native value/provenance inverse failed: %v",err)
		}
	}
	parser:=&anyenc.Parser{}
	opaque,err:=parser.Parse(nativeSeedCell(t,row,"value","ordinaryFuture","bytes").Value)
	if err!=nil || !bytes.Equal(opaque.GetBytes(),[]byte{0,255,1}) { t.Fatal("unknown native binary changed") }
	parser=&anyenc.Parser{}
	label,err:=parser.Parse(nativeSeedCell(t,row,"value","ordinaryFuture","label").Value)
	if err!=nil || label.GetString()!="unknown\x00ordinary" { t.Fatal("unknown native NUL string changed") }
}

func TestStructuralNativeSeedCellsIgnorePeerLocalVersionsAndOwnBytes(t *testing.T) {
	o,_:=activationPrefixFixtureObject(t)
	a:=nativeSeedCellsFixtureAt(t,o,"peer-a")
	b:=nativeSeedCellsFixtureAt(t,o,"unrelated-peer-z")
	first,err:=structuralBuildNativeSeedCells(a,crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	second,err:=structuralBuildNativeSeedCells(b,crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	rawA,err:=json.Marshal(first.checkpoint)
	if err!=nil { t.Fatal(err) }
	rawB,err:=json.Marshal(second.checkpoint)
	if err!=nil || !bytes.Equal(rawA,rawB) || first.representationSHA256!=second.representationSHA256 {
		t.Fatal("local VersionId/OrderId entered stable native seed representation")
	}
	before:=bytes.Clone(a.rows[0].CanonicalValue)
	row:=&first.checkpoint.Rows[0]
	name,err:=structuralSeedCellName("value",[]string{"text"})
	if err!=nil { t.Fatal(err) }
	field:=row.Fields[name]
	field.Value[0]^=0x40
	row.Fields[name]=field
	first.nativeRows[0].CanonicalValue[0]^=0x40
	if !bytes.Equal(before,a.rows[0].CanonicalValue) { t.Fatal("owned seed mutation escaped into verified source") }
	again,err:=structuralBuildNativeSeedCells(a,crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil || again.representationSHA256!=second.representationSHA256 {
		t.Fatal("caller-owned output changed subsequent source conversion")
	}
}

func TestStructuralNativeSeedCellsPreservePermanentTombstoneAndDefaults(t *testing.T) {
	fixture:=nativeSeedCellsFixture(t,"peer-native-delete")
	result,err:=structuralBuildNativeSeedCells(fixture,crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	dead:=nativeSeedCellsByID(t,result,"row-z")
	if dead.Active || !dead.PermanentlyDeleted || dead.OriginID!="row-z" ||
		dead.BirthCID!="cid-retire" || !reflect.DeepEqual(result.checkpoint.PermanentIDs,[]string{"row-z"}) {
		t.Fatal("ordinary tombstone identity/lifetime changed")
	}
	deletedAt:=nativeSeedCell(t,dead,"meta","_deletedAt")
	if !deletedAt.Present || len(deletedAt.Value)==0 { t.Fatal("permanent native delete metadata omitted") }
	versions:=nativeSeedCell(t,dead,"meta",crdt.VersionsKey)
	parser:=&anyenc.Parser{}
	value,err:=parser.Parse(versions.Value)
	if err!=nil || value.GetString("id")!="cid-retire" || value.GetString("*")!="cid-delete" {
		t.Fatal("original id and wildcard native provenance did not survive")
	}
	fold,err:=structural.ProjectNativeWindow(result.checkpoint,nil,[]string{fixture.history.Activation},structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	for _,row:=range fold.Rows {
		if row.ID=="row-z" && (row.Active || !row.PermanentlyDeleted) { t.Fatal("native tombstone resurrected") }
	}
}

func TestStructuralNativeSeedCellsRefuseMissingWritersAndBounds(t *testing.T) {
	base:=nativeSeedCellsFixture(t,"peer-negative")
	if _,err:=structuralBuildNativeSeedCells(base,crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits());err!=nil {
		t.Fatalf("positive precondition: %v",err)
	}
	cases:=[]struct{
		name string
		change func(*structuralVerifiedActivationPrefix,*structural.Limits)
		want error
	}{
		{"canonical-hash",func(v *structuralVerifiedActivationPrefix,_ *structural.Limits){
			v.rows[0].CanonicalSHA256="invalid";v.manifest.Rows[0].CanonicalSHA256="invalid"
		},ErrStructuralSeedCells},
		{"missing-birth",func(v *structuralVerifiedActivationPrefix,_ *structural.Limits){
			v.rows[0].CreationCID="cid-not-covered";v.manifest.Rows[0].CreationCID="cid-not-covered"
		},ErrStructuralSeedCells},
		{"omitted-version-index",func(v *structuralVerifiedActivationPrefix,_ *structural.Limits){
			v.rows[0].Versions=v.rows[0].Versions[1:]
		},ErrStructuralSeedCells},
		{"missing-writer-ancestor",func(v *structuralVerifiedActivationPrefix,_ *structural.Limits){
			var keep []string
			for _,id:=range v.manifest.CoveredInputIDs { if id!="cid-text" { keep=append(keep,id) } }
			v.manifest.CoveredInputIDs=keep
		},ErrStructuralSeedCellWriter},
		{"field-count",func(_ *structuralVerifiedActivationPrefix,l *structural.Limits){ l.Fields=1 },crdt.ErrStructuralSeedBound},
		{"field-bytes",func(_ *structuralVerifiedActivationPrefix,l *structural.Limits){ l.ValueBytes=4 },crdt.ErrStructuralSeedBound},
	}
	for _,test:=range cases {
		t.Run(test.name,func(t *testing.T){
			fixture:=nativeSeedCellsOwnedFixture(base);limits:=structural.DefaultLimits()
			test.change(fixture,&limits)
			if _,err:=structuralBuildNativeSeedCells(fixture,crdt.DefaultStructuralSeedLimits(),limits);!errors.Is(err,test.want) {
				t.Fatalf("typed refusal layer: got %v, want %v",err,test.want)
			}
		})
	}
}

func TestStructuralNativeSeedCellPathBytesAndExactInverseRefusal(t *testing.T) {
	paths:=[][]string{nil,{"style",""},{"style","key\x00tail"},{"future",string([]byte{0xff,0x80})},{"א","👩🏽‍💻"}}
	for _,path:=range paths {
		name,err:=structuralSeedCellName("object",path)
		if err!=nil { t.Fatal(err) }
		kind,actual,err:=structuralSeedCellPath(name)
		if err!=nil || kind!="object" || len(actual)!=len(path) { t.Fatal("native key path shape changed") }
		for i:=range path { if actual[i]!=path[i] { t.Fatal("native key bytes repaired or lost") } }
	}
	fixture:=nativeSeedCellsFixture(t,"peer-inverse")
	result,err:=structuralBuildNativeSeedCells(fixture,crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	row:=nativeSeedCellsByID(t,result,"row-a")
	shape,_:=structuralSeedCellName("object",[]string{"style"})
	delete(row.Fields,shape)
	if _,err:=structuralSeedCellsRoundTrip(row,fixture.history.Activation,crdt.DefaultStructuralSeedLimits());!errors.Is(err,ErrStructuralSeedCells) {
		t.Fatal("missing object shape silently flattened nested native fields")
	}
}

func TestStructuralNativeSeedCellWriterNeverChoosesCompositeMaximum(t *testing.T) {
	arena:=&anyenc.Arena{}
	versions:=arena.NewObject()
	mixed:=arena.NewObject();mixed.Set("*",arena.NewString("cid-z"));mixed.Set("new",arena.NewString("cid-a"))
	versions.Set("style",mixed)
	if _,err:=structuralSeedExactWriter(versions,[]string{"style"});!errors.Is(err,ErrStructuralSeedCellWriter) {
		t.Fatal("mixed native subtree collapsed to a lexical/composite writer")
	}
	if id,err:=structuralSeedExactWriter(versions,[]string{"style","untouched"});err!=nil || id!="cid-z" {
		t.Fatal("closest real native wildcard writer lost")
	}
	if id,err:=structuralSeedExactWriter(versions,[]string{"style","new"});err!=nil || id!="cid-a" {
		t.Fatal("explicit native child writer lost")
	}
	// Equal native leaves may describe one writer, independent of insertion order.
	equal:=arena.NewObject();equal.Set("b",arena.NewString("cid-one"));equal.Set("*",arena.NewString("cid-one"))
	versions.Set("array",equal)
	if id,err:=structuralSeedExactWriter(versions,[]string{"array"});err!=nil || id!="cid-one" {
		t.Fatal("exact uniform native subtree was unnecessarily refused")
	}
}
