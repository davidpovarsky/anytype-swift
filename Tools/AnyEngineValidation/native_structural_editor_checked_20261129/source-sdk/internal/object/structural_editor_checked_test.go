package object

import (
	"bytes"
	"errors"
	"reflect"
	"strings"
	"testing"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

func structuralCheckedMerge(t *testing.T,seed *structuralNativeEditorSeed) structural.Group {
	t.Helper()
	base:=seed.cells.checkpoint
	parent:=structuralMaterializeRow(t,base.Rows,"parent")
	child:=structuralMaterializeRow(t,base.Rows,"child")
	marker:=structuralEditorFixtureMarker("space","object")
	return structural.Group{
		Epoch:base.Activation,Kind:structural.Structural,
		Guards:[]structural.Guard{structuralMaterializeGuard(parent),structuralMaterializeGuard(child)},
		Writes:[]structural.Write{
			{ID:"child",Field:structuralMaterializeField(t,"text"),Present:true,Value:structuralMaterializeString(t,"[parent]("+marker+") child")},
			{ID:"child",Field:structuralMaterializeField(t,"nav","parentId"),Present:true,Value:structuralMaterializeString(t,"")},
		},
		Consumes:[]string{"parent"},
		Moves:[]structural.Move{{Marker:marker,BeforeWriter:base.Activation,Before:[]string{"parent"},After:[]structural.Target{{ID:"child"}}}},
	}
}

func structuralCheckedOutcome(t *testing.T,p structural.Projection,id string,status structural.Status,code structural.Code) {
	t.Helper()
	for _,outcome:=range p.Outcomes {
		if outcome.ChangeID==id {
			if outcome.Status!=status || outcome.Code!=code { t.Fatalf("wrong checked outcome: %#v",outcome) }
			return
		}
	}
	t.Fatal("missing checked outcome")
}

func structuralCheckedDeleteNode(t *testing.T,base structural.Checkpoint,id,target string) structural.NativeCausalNode {
	t.Helper()
	change:=crdt.Change{
		SpaceId:base.Scope.SpaceID,ObjectId:base.Scope.ObjectID,Dataset:base.Scope.Dataset,
		DataVersion:"editor_blocks-v1",ChangeId:id,PrevIds:[]string{base.Activation},
		Creator:"detached-author",ACLHeadId:"detached-acl",VersionId:"local-unused-delete",
		Records:[]crdt.RecordChange{{Id:target,Ops:[]crdt.Op{{Type:crdt.OpDelete}}}},
	}
	payload,err:=NewCodec().Encode(&change);if err!=nil { t.Fatal(err) }
	return structural.NativeCausalNode{ChangeID:id,Creator:change.Creator,ACLHeadID:change.ACLHeadId,
		DataType:base.Scope.Dataset,Parents:append([]string(nil),change.PrevIds...),Editor:&change,
		RawSHA256:structuralHistoryDigest([]byte("detached permanent envelope "+id)),
		PayloadSHA256:structuralHistoryDigest(payload)}
}

func TestStructuralCheckedEditorRejectsInvalidIntermediateWholeGroup(t *testing.T) {
	seed:=structuralMaterializeFixture(t)
	base:=seed.cells.checkpoint
	parent:=structuralMaterializeRow(t,base.Rows,"parent")
	marker:=structuralEditorFixtureMarker("space","object")
	bad:=structural.Group{Epoch:base.Activation,Kind:structural.Edit,
		Guards:[]structural.Guard{structuralMaterializeGuard(parent)},
		Writes:[]structural.Write{
			{ID:"parent",Field:structuralMaterializeField(t,"text"),Present:true,Value:structuralMaterializeString(t,"[changed]("+marker+")")},
			{ID:"parent",Field:structuralMaterializeField(t,"nav","pos"),Present:true,Value:structuralMaterializeString(t,"")},
		},
	}
	first:=structuralMaterializeNode(t,base,"cid-invalid-intermediate",base.Activation,bad)
	opaque,err:=structural.ProjectNativeWindow(base,[]structural.NativeCausalNode{first},[]string{first.ChangeID},structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	structuralCheckedOutcome(t,opaque,first.ChangeID,structural.Applied,"")
	// The old opaque-byte reducer allows the malformed intermediate state.
	// Derive a real later repair witness from that state; the final document
	// alone would appear valid and hide the invalid first group's effects.
	witness:=structuralMaterializeRow(t,opaque.Rows,"parent")
	repair:=structural.Group{Epoch:base.Activation,Kind:structural.Edit,
		Guards:[]structural.Guard{structuralMaterializeGuard(witness)},
		Writes:[]structural.Write{{ID:"parent",Field:structuralMaterializeField(t,"nav","pos"),Present:true,Value:structuralMaterializeString(t,"a")}},
	}
	second:=structuralMaterializeNode(t,base,"cid-later-repair",first.ChangeID,repair)
	finalOnly,err:=structural.ProjectNativeWindow(base,[]structural.NativeCausalNode{second,first},[]string{second.ChangeID},structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	if _,err=structuralMaterializeEditorData(seed,finalOnly.Rows,crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits());err!=nil {
		t.Fatalf("negative comparison did not reach valid final-only state: %v",err)
	}
	got,err:=structuralProjectNativeEditorData(seed,[]structural.NativeCausalNode{second,first},[]string{second.ChangeID},
		crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	structuralCheckedOutcome(t,got.fold.Projection,first.ChangeID,structural.Conflict,structural.SemanticProjection)
	structuralCheckedOutcome(t,got.fold.Projection,second.ChangeID,structural.Conflict,structural.Precondition)
	actual:=structuralMaterializeRow(t,got.fold.Projection.Rows,"parent")
	if !reflect.DeepEqual(actual,parent) { t.Fatal("semantic rejection retained one effect of the invalid group") }
	if _,err=structural.Inverse(got.fold.Projection,first.ChangeID,structural.Undo);!errors.Is(err,structural.ErrUnsupportedInverse) {
		t.Fatal("rejected group acquired an applied inverse receipt")
	}
	if !got.requiresCurrentNativeAdmission || !got.materialization.requiresWholeGroupAndNativeAdmission {
		t.Fatal("checked DATA became native admission")
	}
}

func TestStructuralCheckedEditorRequiresExplicitBindingLifecycle(t *testing.T) {
	seed:=structuralMaterializeFixture(t)
	base:=seed.cells.checkpoint
	marker:=structuralEditorFixtureMarker("space","object")
	other:=strings.TrimSuffix(marker,"5")+"6"
	for _,name:=range []string{"new-marker-without-binding","removed-marker-without-retirement","move-without-content"} {
		t.Run(name,func(t *testing.T){
			parent:=structuralMaterializeRow(t,base.Rows,"parent")
			child:=structuralMaterializeRow(t,base.Rows,"child")
			group:=structural.Group{Epoch:base.Activation,Kind:structural.Edit}
			switch name {
			case "new-marker-without-binding":
				group.Guards=[]structural.Guard{structuralMaterializeGuard(child)}
				group.Writes=[]structural.Write{{ID:"child",Field:structuralMaterializeField(t,"text"),Present:true,Value:structuralMaterializeString(t,"[new]("+other+")")}}
			case "removed-marker-without-retirement":
				group.Guards=[]structural.Guard{structuralMaterializeGuard(parent)}
				group.Writes=[]structural.Write{{ID:"parent",Field:structuralMaterializeField(t,"text"),Present:true,Value:structuralMaterializeString(t,"plain")}}
			case "move-without-content":
				group.Kind=structural.Structural
				group.Guards=[]structural.Guard{structuralMaterializeGuard(parent),structuralMaterializeGuard(child)}
				group.Moves=[]structural.Move{{Marker:marker,BeforeWriter:base.Activation,Before:[]string{"parent"},After:[]structural.Target{{ID:"child"}}}}
			}
			node:=structuralMaterializeNode(t,base,"cid-binding-"+name,base.Activation,group)
			got,err:=structuralProjectNativeEditorData(seed,[]structural.NativeCausalNode{node},[]string{node.ChangeID},
				crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
			if err!=nil { t.Fatal(err) }
			structuralCheckedOutcome(t,got.fold.Projection,node.ChangeID,structural.Conflict,structural.SemanticProjection)
			if !reflect.DeepEqual(got.fold.Projection.Bindings,base.Bindings) { t.Fatal("text observation changed explicit binding history") }
			for _,row:=range base.Rows {
				if !reflect.DeepEqual(structuralMaterializeRow(t,got.fold.Projection.Rows,row.ID),row) { t.Fatal("binding refusal retained row effects") }
			}
		})
	}
}

func TestStructuralCheckedEditorRejectsOrphaningConsumeAtomically(t *testing.T) {
	seed:=structuralMaterializeFixture(t)
	base:=seed.cells.checkpoint
	group:=structuralCheckedMerge(t,seed)
	group.Writes=group.Writes[:1] // marker moves, but the child still names the consumed parent.
	node:=structuralMaterializeNode(t,base,"cid-orphaning-merge",base.Activation,group)
	got,err:=structuralProjectNativeEditorData(seed,[]structural.NativeCausalNode{node},[]string{node.ChangeID},
		crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	structuralCheckedOutcome(t,got.fold.Projection,node.ChangeID,structural.Conflict,structural.SemanticProjection)
	for _,row:=range base.Rows {
		if !reflect.DeepEqual(structuralMaterializeRow(t,got.fold.Projection.Rows,row.ID),row) { t.Fatal("orphaning group partially applied") }
	}
}

func TestStructuralCheckedEditorKeepsFreshLineageThroughUndoRedo(t *testing.T) {
	seed:=structuralMaterializeFixture(t)
	base:=seed.cells.checkpoint
	merge:=structuralMaterializeNode(t,base,"cid-checked-merge",base.Activation,structuralCheckedMerge(t,seed))
	first,err:=structuralProjectNativeEditorData(seed,[]structural.NativeCausalNode{merge},[]string{merge.ChangeID},
		crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	structuralCheckedOutcome(t,first.fold.Projection,merge.ChangeID,structural.Applied,"")
	undo,err:=structural.Inverse(first.fold.Projection,merge.ChangeID,structural.Undo);if err!=nil { t.Fatal(err) }
	unode:=structuralMaterializeNode(t,base,"cid-checked-undo",merge.ChangeID,undo)
	ids,err:=crdt.ResolveRecordIds(*unode.Editor);if err!=nil || len(ids)!=2 || ids[1]=="parent" { t.Fatal("native fresh ID derivation failed") }
	second,err:=structuralProjectNativeEditorData(seed,[]structural.NativeCausalNode{unode,merge},[]string{unode.ChangeID},
		crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	structuralCheckedOutcome(t,second.fold.Projection,unode.ChangeID,structural.Applied,"")
	content:=structuralMaterializeContent(t,second.materialization,"child")
	if content.ParentCapturedID!="parent" || content.ParentOriginID!="parent" || content.ParentCurrentID!=ids[1] ||
		!reflect.DeepEqual(second.fold.Projection.Bindings[0].Targets,[]string{ids[1]}) { t.Fatal("checked inverse lost physical/semantic identity distinction") }
	redo,err:=structural.Inverse(second.fold.Projection,unode.ChangeID,structural.Redo);if err!=nil { t.Fatal(err) }
	rnode:=structuralMaterializeNode(t,base,"cid-checked-redo",unode.ChangeID,redo)
	third,err:=structuralProjectNativeEditorData(seed,[]structural.NativeCausalNode{rnode,merge,unode},[]string{rnode.ChangeID},
		crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	structuralCheckedOutcome(t,third.fold.Projection,rnode.ChangeID,structural.Applied,"")
	if len(third.materialization.blocks)!=1 || third.materialization.blocks[0].ID!="child" ||
		!reflect.DeepEqual(third.fold.Projection.Bindings[0].Targets,[]string{"child"}) { t.Fatal("checked Redo changed the explicit binding") }
	if third.fold.ValidationCalls!=5 { t.Fatal("base, three candidates and final state were not all checked") }
}

func TestStructuralCheckedEditorNeverVetoesPermanentNativeDeletion(t *testing.T) {
	for _,name:=range []string{"deleted-leaf","unavailable-association","orphaned-current-view"} {
		t.Run(name,func(t *testing.T){
			seed:=structuralMaterializeFixture(t)
			target:="child"
			if name=="unavailable-association" {
				marker:=structuralEditorFixtureMarker("space","object")
				seed=structuralEditorFixtureBuild(t,[]structuralEditorFixtureRow{{id:"parent",kind:"paragraph",text:"[parent]("+marker+")",pos:"a"}})
				target="parent"
			}
			if name=="orphaned-current-view" { target="parent" }
			base:=seed.cells.checkpoint
			node:=structuralCheckedDeleteNode(t,base,"cid-delete-"+name,target)
			got,err:=structuralProjectNativeEditorData(seed,[]structural.NativeCausalNode{node},[]string{node.ChangeID},
				crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
			if name=="orphaned-current-view" {
				if !errors.Is(err,ErrStructuralEditorViewUnavailable) || got==nil || got.fold.FinalStateAccepted || got.materialization!=nil {
					t.Fatalf("invalid current view was certified or delete lost: %v",err)
				}
			} else if err!=nil || !got.fold.FinalStateAccepted { t.Fatalf("valid remaining view refused: %v",err) }
			structuralCheckedOutcome(t,got.fold.Projection,node.ChangeID,structural.Tombstone,structural.Permanent)
			row:=structuralMaterializeRow(t,got.fold.Projection.Rows,target)
			if row.Active || !row.PermanentlyDeleted { t.Fatal("semantic validation reversed an ordinary permanent tombstone") }
			if name=="unavailable-association" && (len(got.fold.Projection.Bindings)!=1 ||
				len(got.fold.Projection.UnavailableMarkers)!=1 || len(got.materialization.observedBindings)!=0) {
				t.Fatal("unavailable permanent target silently retired or recreated its association")
			}
		})
	}
}

func TestStructuralCheckedEditorConvergesAfterLateConcurrentOrdinaryEdit(t *testing.T) {
	seed:=structuralMaterializeFixture(t)
	base:=seed.cells.checkpoint
	merge:=structuralMaterializeNode(t,base,"a-checked-merge",base.Activation,structuralCheckedMerge(t,seed))
	first,err:=structuralProjectNativeEditorData(seed,[]structural.NativeCausalNode{merge},[]string{merge.ChangeID},
		crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	structuralCheckedOutcome(t,first.fold.Projection,merge.ChangeID,structural.Applied,"")
	marker:=structuralEditorFixtureMarker("space","object")
	parent:=structuralMaterializeRow(t,base.Rows,"parent")
	edit:=structural.Group{Epoch:base.Activation,Kind:structural.Edit,
		Guards:[]structural.Guard{structuralMaterializeGuard(parent)},
		Writes:[]structural.Write{{ID:"parent",Field:structuralMaterializeField(t,"text"),Present:true,Value:structuralMaterializeString(t,"[edited]("+marker+")")}},
	}
	enode:=structuralMaterializeNode(t,base,"z-late-ordinary-edit",base.Activation,edit)
	frontier:=[]string{enode.ChangeID,merge.ChangeID}
	left,err:=structuralProjectNativeEditorData(seed,[]structural.NativeCausalNode{merge,enode},frontier,
		crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	right,err:=structuralProjectNativeEditorData(seed,[]structural.NativeCausalNode{enode,merge},frontier,
		crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	structuralCheckedOutcome(t,left.fold.Projection,merge.ChangeID,structural.Conflict,structural.ConcurrentEdit)
	structuralCheckedOutcome(t,left.fold.Projection,enode.ChangeID,structural.Applied,"")
	if !reflect.DeepEqual(left.fold.Projection.Rows,right.fold.Projection.Rows) ||
		!reflect.DeepEqual(left.fold.Projection.Bindings,right.fold.Projection.Bindings) ||
		!reflect.DeepEqual(left.fold.Projection.Outcomes,right.fold.Projection.Outcomes) ||
		!reflect.DeepEqual(left.materialization.content,right.materialization.content) {
		t.Fatal("late delivery or CID position changed the checked native projection")
	}
	if !left.fold.Projection.Provisional || !left.requiresCurrentNativeAdmission { t.Fatal("local acceptance was promoted to final native acceptance") }
}

func TestStructuralCheckedNativeValidatorCannotMutateFoldData(t *testing.T) {
	seed:=structuralMaterializeFixture(t)
	base:=seed.cells.checkpoint
	field:=structuralMaterializeField(t,"text")
	before:=bytes.Clone(structuralMaterializeRow(t,base.Rows,"parent").Fields[field].Value)
	checked,err:=structural.ProjectNativeWindowChecked(base,nil,[]string{base.Activation},structural.DefaultLimits(),
		func(view structural.NativeStateView)error{
			for i:=range view.Rows {
				if view.Rows[i].ID=="parent" {
					f:=view.Rows[i].Fields[field]
					if len(f.Value)>0 { f.Value[0]^=255 }
					view.Rows[i].Fields[field]=f
					view.Rows[i].Active=false
				}
			}
			if len(view.Bindings)>0 { view.Bindings[0].Targets[0]="caller-mutation" }
			return nil
		})
	if err!=nil { t.Fatal(err) }
	actual:=structuralMaterializeRow(t,checked.Projection.Rows,"parent")
	if !actual.Active || !bytes.Equal(actual.Fields[field].Value,before) ||
		!reflect.DeepEqual(checked.Projection.Bindings,base.Bindings) ||
		checked.ValidationCalls!=2 { t.Fatal("validator owned snapshot aliased native fold state") }
	_,err=structural.ProjectNativeWindowChecked(base,nil,[]string{base.Activation},structural.DefaultLimits(),nil)
	if !errors.Is(err,structural.ErrMissingNativeValidator) { t.Fatal("missing validator admitted") }
}
