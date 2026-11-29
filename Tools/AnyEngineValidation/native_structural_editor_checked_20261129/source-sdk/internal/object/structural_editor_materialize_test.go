package object

import (
	"bytes"
	"encoding/json"
	"errors"
	"reflect"
	"sort"
	"testing"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

func structuralMaterializeFixture(t *testing.T) *structuralNativeEditorSeed {
	t.Helper()
	marker:=structuralEditorFixtureMarker("space","object")
	return structuralEditorFixtureBuild(t,[]structuralEditorFixtureRow{
		{id:"parent",kind:"paragraph",text:"[parent]("+marker+")",pos:"a"},
		{id:"child",kind:"paragraph",text:"child",parent:"parent",pos:"a"},
	})
}

func structuralMaterializeRows(t *testing.T,rows []structural.Row) []structural.Row {
	t.Helper()
	raw,err:=json.Marshal(rows);if err!=nil { t.Fatal(err) }
	var out []structural.Row
	if err=json.Unmarshal(raw,&out);err!=nil { t.Fatal(err) }
	return out
}

func structuralMaterializeRow(t *testing.T,rows []structural.Row,id string) structural.Row {
	t.Helper()
	for _,row:=range rows { if row.ID==id { return row } }
	t.Fatal("missing row");return structural.Row{}
}

func structuralMaterializeGuard(row structural.Row) structural.Guard {
	out:=structural.Guard{ID:row.ID,StateWriter:row.StateWriter,Whole:true}
	names:=make([]string,0,len(row.Fields))
	for name:=range row.Fields { names=append(names,name) };sort.Strings(names)
	for _,name:=range names {
		f:=row.Fields[name]
		out.Fields=append(out.Fields,structural.ExpectedField{Name:name,Writer:f.Writer,Present:f.Present,Value:bytes.Clone(f.Value)})
	}
	return out
}

func structuralMaterializeString(t *testing.T,value string) []byte {
	t.Helper()
	a:=&anyenc.Arena{}
	raw,err:=crdt.CanonicalStructuralSeedValue(a.NewString(value),crdt.DefaultStructuralSeedLimits())
	if err!=nil { t.Fatal(err) };return raw
}

func structuralMaterializeField(t *testing.T,path ...string) string {
	t.Helper()
	name,err:=structuralSeedCellName("value",path);if err!=nil { t.Fatal(err) };return name
}

func structuralMaterializeNode(t *testing.T,base structural.Checkpoint,id,parent string,g structural.Group) structural.NativeCausalNode {
	t.Helper()
	records,err:=structural.EncodeRecords(base.Scope,g,structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	change:=crdt.Change{
		SpaceId:base.Scope.SpaceID,ObjectId:base.Scope.ObjectID,Dataset:base.Scope.Dataset,
		DataVersion:structural.DataVersion,ChangeId:id,PrevIds:[]string{parent},Creator:"detached-author",
		ACLHeadId:"detached-acl",VersionId:"peer-local-unused",AddSeq:17,Records:records,
	}
	payload,err:=NewCodec().Encode(&change);if err!=nil { t.Fatal(err) }
	raw:=[]byte("detached materializer envelope "+id)
	return structural.NativeCausalNode{
		ChangeID:id,Parents:[]string{parent},Creator:change.Creator,ACLHeadID:change.ACLHeadId,
		DataType:base.Scope.Dataset,Editor:&change,
		RawSHA256:structuralHistoryDigest(raw),PayloadSHA256:structuralHistoryDigest(payload),
	}
}

func structuralMaterializeContent(t *testing.T,result *structuralEditorMaterialization,id string) structuralProjectedEditorContent {
	t.Helper()
	for _,row:=range result.content { if row.ID==id { return row } }
	t.Fatal("missing content");return structuralProjectedEditorContent{}
}

func TestStructuralEditorMaterializationPreservesUnknownContentAndExplicitProvenance(t *testing.T) {
	seed:=structuralMaterializeFixture(t)
	result,err:=structuralMaterializeEditorData(seed,seed.cells.checkpoint.Rows,crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	if !result.requiresWholeGroupAndNativeAdmission || len(result.content)!=2 ||
		len(result.lineage)!=2 || len(result.observedBindings)!=1 { t.Fatal("data output was promoted or incomplete") }
	content:=structuralMaterializeContent(t,result,"child")
	parser:=&anyenc.Parser{}
	value,err:=parser.Parse(content.CanonicalContent);if err!=nil { t.Fatal(err) }
	if !bytes.Equal(value.GetBytes("ordinaryFuture","binary"),[]byte{0,255,7}) ||
		value.GetString("ordinaryFuture","label")!="native\x00unknown" ||
		value.GetString("style","future")!="retain-style" || value.GetString("id")!="child" {
		t.Fatal("derived view discarded unknown native content")
	}
	if value.Get(crdt.VersionsKey)!=nil || value.Get(crdt.TracesKey)!=nil {
		t.Fatal("seed provenance was mislabeled as a new native CRDT version")
	}
	if content.SeedOriginID!="child" || content.ParentCapturedID!="parent" ||
		content.ParentOriginID!="parent" || content.ParentCurrentID!="parent" {
		t.Fatal("explicit parent lineage provenance is missing")
	}
	for _,block:=range result.blocks {
		if block.NativeRowIndex!=-1 || block.NativeSHA256!="" { t.Fatal("derived content was advertised as raw native row") }
	}
}

func TestStructuralEditorMaterializationUndoRedoUsesFreshNativeLineage(t *testing.T) {
	seed:=structuralMaterializeFixture(t)
	base:=seed.cells.checkpoint
	parent:=structuralMaterializeRow(t,base.Rows,"parent")
	child:=structuralMaterializeRow(t,base.Rows,"child")
	marker:=structuralEditorFixtureMarker("space","object")
	merge:=structural.Group{
		Epoch:base.Activation,Kind:structural.Structural,
		Guards:[]structural.Guard{structuralMaterializeGuard(parent),structuralMaterializeGuard(child)},
		Writes:[]structural.Write{
			{ID:"child",Field:structuralMaterializeField(t,"text"),Present:true,Value:structuralMaterializeString(t,"[parent]("+marker+") child")},
			{ID:"child",Field:structuralMaterializeField(t,"nav","parentId"),Present:true,Value:structuralMaterializeString(t,"")},
		},
		Consumes:[]string{"parent"},
		Moves:[]structural.Move{{Marker:marker,BeforeWriter:base.Activation,Before:[]string{"parent"},After:[]structural.Target{{ID:"child"}}}},
	}
	first:=structuralMaterializeNode(t,base,"cid-materialize-merge",base.Activation,merge)
	p,err:=structural.ProjectNativeWindow(base,[]structural.NativeCausalNode{first},[]string{first.ChangeID},structural.DefaultLimits())
	if err!=nil || len(p.Outcomes)!=1 || p.Outcomes[0].Status!=structural.Applied { t.Fatalf("merge data fold: %v",err) }
	merged,err:=structuralMaterializeEditorData(seed,p.Rows,crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil || len(merged.blocks)!=1 || merged.blocks[0].ID!="child" { t.Fatalf("merged materialization: %v",err) }
	inverse,err:=structural.Inverse(p,first.ChangeID,structural.Undo);if err!=nil { t.Fatal(err) }
	second:=structuralMaterializeNode(t,base,"cid-materialize-undo",first.ChangeID,inverse)
	ids,err:=crdt.ResolveRecordIds(*second.Editor)
	if err!=nil || len(ids)!=2 || ids[1]=="parent" { t.Fatal("Undo did not use actual fresh native ID derivation") }
	freshParent:=ids[1]
	// Delivery is deliberately reversed; native causal parents choose order.
	undone,err:=structural.ProjectNativeWindow(base,[]structural.NativeCausalNode{second,first},[]string{second.ChangeID},structural.DefaultLimits())
	if err!=nil || len(undone.Outcomes)!=2 || undone.Outcomes[1].Status!=structural.Applied { t.Fatalf("Undo data fold: %v",err) }
	view,err:=structuralMaterializeEditorData(seed,undone.Rows,crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	childContent:=structuralMaterializeContent(t,view,"child")
	parentContent:=structuralMaterializeContent(t,view,freshParent)
	if childContent.ParentCapturedID!="parent" || childContent.ParentOriginID!="parent" ||
		childContent.ParentCurrentID!=freshParent || parentContent.OriginID!="parent" || parentContent.SeedOriginID!="parent" {
		t.Fatal("Undo silently resurrected an old ID or lost explicit lineage")
	}
	parser:=&anyenc.Parser{}
	value,err:=parser.Parse(childContent.CanonicalContent)
	if err!=nil || value.GetString("nav","parentId")!=freshParent { t.Fatal("derived parent did not resolve current physical ID") }
	originalParentCell:=structuralMaterializeRow(t,undone.Rows,"child").Fields[structuralMaterializeField(t,"nav","parentId")]
	if !bytes.Equal(originalParentCell.Value,structuralMaterializeString(t,"parent")) {
		t.Fatal("lineage materializer rewrote captured native field bytes")
	}
	if !reflect.DeepEqual(view.observedBindings[0].Targets,[]string{freshParent}) {
		t.Fatal("semantic marker did not follow the exact restored lineage")
	}
	again,err:=structural.Inverse(undone,second.ChangeID,structural.Redo);if err!=nil { t.Fatal(err) }
	third:=structuralMaterializeNode(t,base,"cid-materialize-redo",second.ChangeID,again)
	redone,err:=structural.ProjectNativeWindow(base,[]structural.NativeCausalNode{third,first,second},[]string{third.ChangeID},structural.DefaultLimits())
	if err!=nil || redone.Outcomes[len(redone.Outcomes)-1].Status!=structural.Applied { t.Fatalf("Redo data fold: %v",err) }
	redoView,err:=structuralMaterializeEditorData(seed,redone.Rows,crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil || len(redoView.blocks)!=1 || redoView.blocks[0].ID!="child" ||
		!reflect.DeepEqual(redoView.observedBindings[0].Targets,[]string{"child"}) {
		t.Fatalf("Redo changed marker/topology lineage: %v",err)
	}
}

func TestStructuralEditorMaterializationRefusesMalformedCellsAndAliasConflicts(t *testing.T) {
	seed:=structuralMaterializeFixture(t)
	cases:=[]struct{name string;change func([]structural.Row)[]structural.Row;want error}{
		{"immutable-native-metadata",func(rows []structural.Row)[]structural.Row{
			name,_:=structuralSeedCellName("meta",[]string{crdt.VersionsKey})
			for i:=range rows { if rows[i].ID=="parent" { f:=rows[i].Fields[name];f.Value=append(f.Value,0);rows[i].Fields[name]=f } }
			return rows
		},ErrStructuralEditorCells},
		{"compressed-cell",func(rows []structural.Row)[]structural.Row{
			name:=structuralMaterializeField(t,"text")
			for i:=range rows { if rows[i].ID=="child" { f:=rows[i].Fields[name];f.Value=[]byte{9,0,0,0,4,255,255,255,127};rows[i].Fields[name]=f } }
			return rows
		},ErrStructuralEditorCells},
		{"overlapping-object-shape",func(rows []structural.Row)[]structural.Row{
			name:=structuralMaterializeField(t,"style")
			for i:=range rows { if rows[i].ID=="child" { rows[i].Fields[name]=structural.Field{Present:true,Value:structuralMaterializeString(t,"overlap"),Writer:"cid-change"} } }
			return rows
		},ErrStructuralEditorCells},
		{"missing-origin",func(rows []structural.Row)[]structural.Row{
			rows[0].OriginID="missing";return rows
		},ErrStructuralEditorCells},
		{"duplicate-active-origin",func(rows []structural.Row)[]structural.Row{
			copy:=structuralMaterializeRow(t,rows,"parent");copy.ID="extra";return append(rows,copy)
		},ErrStructuralEditorCells},
		{"permanent-parent",func(rows []structural.Row)[]structural.Row{
			for i:=range rows { if rows[i].ID=="parent" { rows[i].Active=false;rows[i].PermanentlyDeleted=true } };return rows
		},ErrStructuralEditorTopology},
		{"unknown-parent",func(rows []structural.Row)[]structural.Row{
			name:=structuralMaterializeField(t,"nav","parentId")
			for i:=range rows { if rows[i].ID=="child" { f:=rows[i].Fields[name];f.Value=structuralMaterializeString(t,"missing");rows[i].Fields[name]=f } };return rows
		},ErrStructuralEditorTopology},
	}
	for _,test:=range cases {
		t.Run(test.name,func(t *testing.T){
			rows:=test.change(structuralMaterializeRows(t,seed.cells.checkpoint.Rows))
			_,err:=structuralMaterializeEditorData(seed,rows,crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
			if !errors.Is(err,test.want) { t.Fatalf("wrong data refusal: %v",err) }
		})
	}
}

func TestStructuralEditorMaterializationReportsObservationWithoutChangingBindingHistory(t *testing.T) {
	seed:=structuralMaterializeFixture(t)
	base:=seed.cells.checkpoint
	parent:=structuralMaterializeRow(t,base.Rows,"parent")
	edit:=structural.Group{Epoch:base.Activation,Kind:structural.Edit,
		Guards:[]structural.Guard{structuralMaterializeGuard(parent)},
		Writes:[]structural.Write{{ID:"parent",Field:structuralMaterializeField(t,"text"),Present:true,Value:structuralMaterializeString(t,"plain")}},
	}
	node:=structuralMaterializeNode(t,base,"cid-remove-visible-marker",base.Activation,edit)
	p,err:=structural.ProjectNativeWindow(base,[]structural.NativeCausalNode{node},[]string{node.ChangeID},structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	result,err:=structuralMaterializeEditorData(seed,p.Rows,crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil || len(result.observedBindings)!=0 || len(p.Bindings)!=1 || len(base.Bindings)!=1 ||
		!result.requiresWholeGroupAndNativeAdmission {
		t.Fatalf("observation became binding authority or rewrote history: %v",err)
	}
}
