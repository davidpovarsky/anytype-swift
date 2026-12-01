package object

import (
	"bytes"
	"encoding/json"
	"errors"
	"reflect"
	"strings"
	"testing"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

func structuralLifecycleFixture(t *testing.T,marked bool) *structuralNativeEditorSeed {
	t.Helper()
	text:="original"
	if marked { text="[original]("+structuralEditorFixtureMarker("space","object")+")" }
	return structuralEditorFixtureBuild(t,[]structuralEditorFixtureRow{
		{id:"row",kind:"paragraph",text:text,pos:"a"},
	})
}

func structuralLifecycleNode(t *testing.T,base structural.Checkpoint,id string,parents []string,
	group structural.Group,unchecked bool) structural.NativeCausalNode {
	t.Helper()
	var records []crdt.RecordChange
	var err error
	if unchecked {
		// Deliberately bypass the public encoder to test the actual untrusted
		// wire decoder. These refusal fixtures contain no birth records.
		if len(group.Births)!=0 { t.Fatal("unchecked fixture cannot hide births") }
		body,e:=json.Marshal(group);if e!=nil { t.Fatal(e) }
		arena:=&anyenc.Arena{}
		records=[]crdt.RecordChange{{Upsert:true,Ops:[]crdt.Op{{
			Type:crdt.OpSet,Path:[]string{"structuralEditorEventV2"},Payload:arena.NewString(string(body)),
		}}}}
	} else {
		records,err=structural.EncodeEditorLifecycleRecords(base.Scope,group,structural.DefaultLimits())
		if err!=nil { t.Fatal(err) }
	}
	change:=crdt.Change{SpaceId:base.Scope.SpaceID,ObjectId:base.Scope.ObjectID,Dataset:base.Scope.Dataset,
		DataVersion:structural.EditorLifecycleDataVersion,ChangeId:id,PrevIds:append([]string(nil),parents...),
		Creator:"detached-lifecycle-author",ACLHeadId:"detached-lifecycle-acl",VersionId:"local-lifecycle-unused",
		AddSeq:29,Records:records}
	payload,err:=NewCodec().Encode(&change);if err!=nil { t.Fatal(err) }
	return structural.NativeCausalNode{ChangeID:id,Creator:change.Creator,ACLHeadID:change.ACLHeadId,
		DataType:base.Scope.Dataset,Parents:append([]string(nil),parents...),Editor:&change,
		RawSHA256:structuralHistoryDigest([]byte("detached lifecycle envelope "+id)),
		PayloadSHA256:structuralHistoryDigest(payload)}
}

func structuralLifecycleRequire(t *testing.T,seed *structuralNativeEditorSeed,
	nodes []structural.NativeCausalNode,frontier []string) *structuralEditorLifecycleData {
	t.Helper()
	got,err:=structuralProjectNativeEditorLifecycleData(seed,nodes,frontier,
		crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	if !got.requiresCurrentNativeAdmission || got.materialization==nil ||
		!got.materialization.requiresWholeGroupAndNativeAdmission {
		t.Fatal("lifecycle DATA was promoted to native authority")
	}
	return got
}

func structuralLifecycleCapture(t *testing.T,base structural.Checkpoint,row structural.Row,marker string) structural.Group {
	t.Helper()
	return structural.Group{Epoch:base.Activation,Kind:structural.Structural,
		Guards:[]structural.Guard{structuralMaterializeGuard(row)},
		Writes:[]structural.Write{{ID:row.ID,Field:structuralMaterializeField(t,"text"),Present:true,
			Value:structuralMaterializeString(t,"[captured]("+marker+")")}},
		Moves:[]structural.Move{{Marker:marker,After:[]structural.Target{{ID:row.ID}}}},
	}
}

func structuralLifecycleRetire(t *testing.T,base structural.Checkpoint,row structural.Row,
	binding structural.Binding) structural.Group {
	t.Helper()
	return structural.Group{Epoch:base.Activation,Kind:structural.Structural,
		Guards:[]structural.Guard{structuralMaterializeGuard(row)},
		Writes:[]structural.Write{{ID:row.ID,Field:structuralMaterializeField(t,"text"),Present:true,Value:structuralMaterializeString(t,"retired text")}},
		Moves:[]structural.Move{{Marker:binding.Marker,BeforeWriter:binding.Writer,Before:append([]string(nil),binding.Targets...)}},
	}
}

func structuralLifecycleBinding(t *testing.T,p structural.EditorLifecycleProjection,marker string) structural.Binding {
	t.Helper()
	for _,binding:=range p.Checked.Projection.Bindings { if binding.Marker==marker { return binding } }
	t.Fatal("missing durable semantic identity");return structural.Binding{}
}

func TestStructuralEditorLifecycleCaptureRetireAndExactInverse(t *testing.T) {
	seed:=structuralLifecycleFixture(t,false)
	base:=seed.cells.checkpoint
	marker:=structuralEditorFixtureMarker("space","object")
	row:=structuralMaterializeRow(t,base.Rows,"row")
	capture:=structuralLifecycleNode(t,base,"cid-v2-capture",[]string{base.Activation},
		structuralLifecycleCapture(t,base,row,marker),false)
	first:=structuralLifecycleRequire(t,seed,[]structural.NativeCausalNode{capture},[]string{capture.ChangeID})
	structuralCheckedOutcome(t,first.fold.Checked.Projection,capture.ChangeID,structural.Applied,"")
	binding:=structuralLifecycleBinding(t,first.fold,marker)
	if binding.Writer!=capture.ChangeID || !reflect.DeepEqual(binding.Targets,[]string{"row"}) ||
		len(first.fold.RetiredMarkers)!=0 { t.Fatal("capture identity was not an explicit causal transition") }
	undo,err:=structural.InverseEditorLifecycle(first.fold,capture.ChangeID,structural.Undo);if err!=nil { t.Fatal(err) }
	unode:=structuralLifecycleNode(t,base,"cid-v2-capture-undo",[]string{capture.ChangeID},undo,false)
	second:=structuralLifecycleRequire(t,seed,[]structural.NativeCausalNode{unode,capture},[]string{unode.ChangeID})
	retired:=structuralLifecycleBinding(t,second.fold,marker)
	if retired.Writer!=unode.ChangeID || len(retired.Targets)!=0 ||
		!reflect.DeepEqual(second.fold.RetiredMarkers,[]string{marker}) ||
		second.materialization.blocks[0].Text.Raw!="original" { t.Fatal("capture Undo erased identity or failed exact text inverse") }
	redo,err:=structural.InverseEditorLifecycle(second.fold,unode.ChangeID,structural.Redo);if err!=nil { t.Fatal(err) }
	rnode:=structuralLifecycleNode(t,base,"cid-v2-capture-redo",[]string{unode.ChangeID},redo,false)
	third:=structuralLifecycleRequire(t,seed,[]structural.NativeCausalNode{rnode,capture,unode},[]string{rnode.ChangeID})
	structuralCheckedOutcome(t,third.fold.Checked.Projection,rnode.ChangeID,structural.Applied,"")
	current:=structuralMaterializeRow(t,third.fold.Checked.Projection.Rows,"row")
	binding=structuralLifecycleBinding(t,third.fold,marker)
	retire:=structuralLifecycleNode(t,base,"cid-v2-retire",[]string{rnode.ChangeID},
		structuralLifecycleRetire(t,base,current,binding),false)
	nodes:=[]structural.NativeCausalNode{retire,unode,rnode,capture}
	fourth:=structuralLifecycleRequire(t,seed,nodes,[]string{retire.ChangeID})
	structuralCheckedOutcome(t,fourth.fold.Checked.Projection,retire.ChangeID,structural.Applied,"")
	current=structuralMaterializeRow(t,fourth.fold.Checked.Projection.Rows,"row")
	reuse:=structuralLifecycleNode(t,base,"cid-v2-forbidden-recapture",[]string{retire.ChangeID},
		structuralLifecycleCapture(t,base,current,marker),false)
	fifth:=structuralLifecycleRequire(t,seed,append(nodes,reuse),[]string{reuse.ChangeID})
	structuralCheckedOutcome(t,fifth.fold.Checked.Projection,reuse.ChangeID,structural.Conflict,structural.Precondition)
	if !reflect.DeepEqual(structuralMaterializeRow(t,fifth.fold.Checked.Projection.Rows,"row"),current) ||
		len(structuralLifecycleBinding(t,fifth.fold,marker).Targets)!=0 { t.Fatal("ordinary recapture rebound a retired identity") }
	restore,err:=structural.InverseEditorLifecycle(fourth.fold,retire.ChangeID,structural.Undo);if err!=nil { t.Fatal(err) }
	restoreNode:=structuralLifecycleNode(t,base,"cid-v2-retire-undo",[]string{reuse.ChangeID},restore,false)
	sixth:=structuralLifecycleRequire(t,seed,append(nodes,reuse,restoreNode),[]string{restoreNode.ChangeID})
	structuralCheckedOutcome(t,sixth.fold.Checked.Projection,restoreNode.ChangeID,structural.Applied,"")
	if !reflect.DeepEqual(structuralLifecycleBinding(t,sixth.fold,marker).Targets,[]string{"row"}) ||
		sixth.materialization.blocks[0].Text.Raw!="[captured]("+marker+")" {
		t.Fatal("exact retirement inverse did not preserve semantic identity")
	}
}

func TestStructuralEditorLifecycleUndoUsesFreshNativePhysicalIDs(t *testing.T) {
	seed:=structuralLifecycleFixture(t,true)
	base:=seed.cells.checkpoint
	marker:=structuralEditorFixtureMarker("space","object")
	row:=structuralMaterializeRow(t,base.Rows,"row")
	consume:=structural.Group{Epoch:base.Activation,Kind:structural.Structural,
		Guards:[]structural.Guard{structuralMaterializeGuard(row)},Consumes:[]string{"row"},
		Moves:[]structural.Move{{Marker:marker,BeforeWriter:base.Activation,Before:[]string{"row"}}}}
	firstNode:=structuralLifecycleNode(t,base,"cid-v2-last-target-retire",[]string{base.Activation},consume,false)
	first:=structuralLifecycleRequire(t,seed,[]structural.NativeCausalNode{firstNode},[]string{firstNode.ChangeID})
	if len(first.materialization.blocks)!=0 || len(first.fold.RetiredMarkers)!=1 { t.Fatal("last-target retirement retained a partial view") }
	undo,err:=structural.InverseEditorLifecycle(first.fold,firstNode.ChangeID,structural.Undo);if err!=nil { t.Fatal(err) }
	secondNode:=structuralLifecycleNode(t,base,"cid-v2-restore-first",[]string{firstNode.ChangeID},undo,false)
	ids,err:=crdt.ResolveRecordIds(*secondNode.Editor);if err!=nil || len(ids)!=2 || ids[1]=="row" { t.Fatal("actual native fresh ID derivation failed") }
	second:=structuralLifecycleRequire(t,seed,[]structural.NativeCausalNode{secondNode,firstNode},[]string{secondNode.ChangeID})
	structuralCheckedOutcome(t,second.fold.Checked.Projection,secondNode.ChangeID,structural.Applied,"")
	if !reflect.DeepEqual(structuralLifecycleBinding(t,second.fold,marker).Targets,[]string{ids[1]}) ||
		structuralMaterializeRow(t,second.fold.Checked.Projection.Rows,ids[1]).OriginID!="row" { t.Fatal("physical restore changed semantic lineage") }
	redo,err:=structural.InverseEditorLifecycle(second.fold,secondNode.ChangeID,structural.Redo);if err!=nil { t.Fatal(err) }
	thirdNode:=structuralLifecycleNode(t,base,"cid-v2-consume-restored",[]string{secondNode.ChangeID},redo,false)
	third:=structuralLifecycleRequire(t,seed,[]structural.NativeCausalNode{thirdNode,firstNode,secondNode},[]string{thirdNode.ChangeID})
	again,err:=structural.InverseEditorLifecycle(third.fold,thirdNode.ChangeID,structural.Undo);if err!=nil { t.Fatal(err) }
	fourthNode:=structuralLifecycleNode(t,base,"cid-v2-restore-second",[]string{thirdNode.ChangeID},again,false)
	fresh,err:=crdt.ResolveRecordIds(*fourthNode.Editor);if err!=nil || len(fresh)!=2 || fresh[1]==ids[1] || fresh[1]=="row" { t.Fatal("chained inverse resurrected a physical ID") }
	fourth:=structuralLifecycleRequire(t,seed,[]structural.NativeCausalNode{fourthNode,thirdNode,secondNode,firstNode},[]string{fourthNode.ChangeID})
	structuralCheckedOutcome(t,fourth.fold.Checked.Projection,fourthNode.ChangeID,structural.Applied,"")
	if !reflect.DeepEqual(structuralLifecycleBinding(t,fourth.fold,marker).Targets,[]string{fresh[1]}) { t.Fatal("chained inverse lost marker identity") }
	repeated:=structuralLifecycleNode(t,base,"cid-v2-repeat-old-inverse",[]string{fourthNode.ChangeID},undo,false)
	last:=structuralLifecycleRequire(t,seed,[]structural.NativeCausalNode{repeated,fourthNode,thirdNode,secondNode,firstNode},[]string{repeated.ChangeID})
	structuralCheckedOutcome(t,last.fold.Checked.Projection,repeated.ChangeID,structural.Conflict,structural.InvalidInverse)
}

func TestStructuralEditorLifecycleDecoderKeepsClosedGrammarAndRowGuards(t *testing.T) {
	seed:=structuralLifecycleFixture(t,true)
	base:=seed.cells.checkpoint
	row:=structuralMaterializeRow(t,base.Rows,"row")
	marker:=structuralEditorFixtureMarker("space","object")
	for _,name:=range []string{"ordinary-reactivation","foreign-marker","empty-transition","write-and-consume"} {
		t.Run(name,func(t *testing.T){
			g:=structuralLifecycleRetire(t,base,row,base.Bindings[0])
			switch name {
			case "ordinary-reactivation":
				g.Moves[0].Before=nil
				g.Moves[0].BeforeWriter="cid-retired-writer"
				g.Moves[0].After=[]structural.Target{{ID:"row"}}
			case "foreign-marker":
				g.Moves[0].Marker=structuralEditorFixtureMarker("space","other-object")
			case "empty-transition":
				g.Moves[0].Before=nil
			case "write-and-consume":
				g.Consumes=[]string{"row"}
			}
			if _,err:=structural.EncodeEditorLifecycleRecords(base.Scope,g,structural.DefaultLimits());!errors.Is(err,structural.ErrInvalidGroup) {
				t.Fatalf("public encoder failed closed grammar for %s: %v",name,err)
			}
			node:=structuralLifecycleNode(t,base,"cid-v2-bad-"+name,[]string{base.Activation},g,true)
			got,err:=structuralProjectNativeEditorLifecycleData(seed,[]structural.NativeCausalNode{node},[]string{node.ChangeID},
				crdt.DefaultStructuralSeedLimits(),structural.DefaultLimits())
			if got!=nil || !errors.Is(err,structural.ErrInvalidGroup) { t.Fatalf("actual wire decoder admitted %s: %v",name,err) }
		})
	}
	// Same canonical marker, unchanged: no fixture quietly moves the scope.
	if marker!=base.Bindings[0].Marker { t.Fatal("fixture ownership drift") }
}

func TestStructuralEditorLifecycleConcurrentCapturesChooseOneWholeIdentity(t *testing.T) {
	seed:=structuralEditorFixtureBuild(t,[]structuralEditorFixtureRow{
		{id:"left",kind:"paragraph",text:"left plain",pos:"a"},
		{id:"right",kind:"paragraph",text:"right plain",pos:"b"},
	})
	base:=seed.cells.checkpoint
	marker:=structuralEditorFixtureMarker("space","object")
	left:=structuralLifecycleNode(t,base,"a-v2-concurrent-capture",[]string{base.Activation},
		structuralLifecycleCapture(t,base,structuralMaterializeRow(t,base.Rows,"left"),marker),false)
	right:=structuralLifecycleNode(t,base,"z-v2-concurrent-capture",[]string{base.Activation},
		structuralLifecycleCapture(t,base,structuralMaterializeRow(t,base.Rows,"right"),marker),false)
	frontier:=[]string{right.ChangeID,left.ChangeID}
	a:=structuralLifecycleRequire(t,seed,[]structural.NativeCausalNode{left,right},frontier)
	b:=structuralLifecycleRequire(t,seed,[]structural.NativeCausalNode{right,left},frontier)
	structuralCheckedOutcome(t,a.fold.Checked.Projection,left.ChangeID,structural.Applied,"")
	structuralCheckedOutcome(t,a.fold.Checked.Projection,right.ChangeID,structural.Conflict,structural.Precondition)
	if !reflect.DeepEqual(a.fold.Checked.Projection.Rows,b.fold.Checked.Projection.Rows) ||
		!reflect.DeepEqual(a.fold.Checked.Projection.Bindings,b.fold.Checked.Projection.Bindings) ||
		!reflect.DeepEqual(a.fold.Checked.Projection.Outcomes,b.fold.Checked.Projection.Outcomes) {
		t.Fatal("delivery order chose different semantic owners")
	}
	if !reflect.DeepEqual(structuralLifecycleBinding(t,a.fold,marker).Targets,[]string{"left"}) ||
		!reflect.DeepEqual(structuralMaterializeRow(t,a.fold.Checked.Projection.Rows,"right"),structuralMaterializeRow(t,base.Rows,"right")) {
		t.Fatal("losing identity capture retained text or binding effects")
	}
}

func TestStructuralEditorLifecycleRequiresMatchingSemanticEffects(t *testing.T) {
	for _,name:=range []string{"retire-visible-marker","create-without-text","consume-without-transition"} {
		t.Run(name,func(t *testing.T){
			seed:=structuralLifecycleFixture(t,name!="create-without-text")
			base:=seed.cells.checkpoint
			row:=structuralMaterializeRow(t,base.Rows,"row")
			marker:=structuralEditorFixtureMarker("space","object")
			g:=structural.Group{Epoch:base.Activation,Kind:structural.Structural,
				Guards:[]structural.Guard{structuralMaterializeGuard(row)}}
			want:=structural.SemanticProjection
			switch name {
			case "retire-visible-marker":
				g.Moves=[]structural.Move{{Marker:marker,BeforeWriter:base.Activation,Before:[]string{"row"}}}
			case "create-without-text":
				g.Moves=[]structural.Move{{Marker:marker,After:[]structural.Target{{ID:"row"}}}}
			case "consume-without-transition":
				g.Consumes=[]string{"row"}
				want=structural.Precondition
			}
			node:=structuralLifecycleNode(t,base,"cid-v2-no-effects-"+name,[]string{base.Activation},g,false)
			got:=structuralLifecycleRequire(t,seed,[]structural.NativeCausalNode{node},[]string{node.ChangeID})
			structuralCheckedOutcome(t,got.fold.Checked.Projection,node.ChangeID,structural.Conflict,want)
			if !reflect.DeepEqual(structuralMaterializeRow(t,got.fold.Checked.Projection.Rows,"row"),row) ||
				!reflect.DeepEqual(got.fold.Checked.Projection.Bindings,append([]structural.Binding(nil),base.Bindings...)) { t.Fatal("semantic lifecycle refusal left partial effects") }
		})
	}
}

func TestStructuralEditorLifecyclePreservesPermanentAndCapacityBarriers(t *testing.T) {
	t.Run("permanent-delete-refuses-restore",func(t *testing.T){
		seed:=structuralLifecycleFixture(t,true)
		base:=seed.cells.checkpoint
		marker:=structuralEditorFixtureMarker("space","object")
		row:=structuralMaterializeRow(t,base.Rows,"row")
		g:=structural.Group{Epoch:base.Activation,Kind:structural.Structural,
			Guards:[]structural.Guard{structuralMaterializeGuard(row)},Consumes:[]string{"row"},
			Moves:[]structural.Move{{Marker:marker,BeforeWriter:base.Activation,Before:[]string{"row"}}}}
		first:=structuralLifecycleNode(t,base,"cid-v2-retire-for-delete",[]string{base.Activation},g,false)
		initial:=structuralLifecycleRequire(t,seed,[]structural.NativeCausalNode{first},[]string{first.ChangeID})
		inverse,err:=structural.InverseEditorLifecycle(initial.fold,first.ChangeID,structural.Undo);if err!=nil { t.Fatal(err) }
		deletion:=structuralCheckedDeleteNode(t,base,"cid-v2-permanent-delete","row")
		deletion.Parents=[]string{first.ChangeID}
		deletion.Editor.PrevIds=append([]string(nil),deletion.Parents...)
		payload,err:=NewCodec().Encode(deletion.Editor);if err!=nil { t.Fatal(err) }
		deletion.PayloadSHA256=structuralHistoryDigest(payload)
		restore:=structuralLifecycleNode(t,base,"cid-v2-forbidden-resurrection",[]string{deletion.ChangeID},inverse,false)
		got:=structuralLifecycleRequire(t,seed,[]structural.NativeCausalNode{restore,deletion,first},[]string{restore.ChangeID})
		structuralCheckedOutcome(t,got.fold.Checked.Projection,restore.ChangeID,structural.Conflict,structural.Permanent)
		actual:=structuralMaterializeRow(t,got.fold.Checked.Projection.Rows,"row")
		if actual.Active || !actual.PermanentlyDeleted || len(got.materialization.blocks)!=0 ||
			!reflect.DeepEqual(got.fold.RetiredMarkers,[]string{marker}) { t.Fatal("binding inverse defeated permanent native deletion") }
	})
	t.Run("retired-identities-count-toward-limit",func(t *testing.T){
		seed:=structuralLifecycleFixture(t,false)
		base:=seed.cells.checkpoint
		marker:=structuralEditorFixtureMarker("space","object")
		first:=structuralLifecycleNode(t,base,"cid-v2-cap-capture",[]string{base.Activation},
			structuralLifecycleCapture(t,base,structuralMaterializeRow(t,base.Rows,"row"),marker),false)
		one:=structuralLifecycleRequire(t,seed,[]structural.NativeCausalNode{first},[]string{first.ChangeID})
		second:=structuralLifecycleNode(t,base,"cid-v2-cap-retire",[]string{first.ChangeID},
			structuralLifecycleRetire(t,base,structuralMaterializeRow(t,one.fold.Checked.Projection.Rows,"row"),one.fold.Checked.Projection.Bindings[0]),false)
		two:=structuralLifecycleRequire(t,seed,[]structural.NativeCausalNode{second,first},[]string{second.ChangeID})
		other:=strings.TrimSuffix(marker,"5")+"6"
		third:=structuralLifecycleNode(t,base,"cid-v2-cap-new",[]string{second.ChangeID},
			structuralLifecycleCapture(t,base,structuralMaterializeRow(t,two.fold.Checked.Projection.Rows,"row"),other),false)
		limits:=structural.DefaultLimits();limits.Bindings=1
		got,err:=structuralProjectNativeEditorLifecycleData(seed,[]structural.NativeCausalNode{third,second,first},[]string{third.ChangeID},
			crdt.DefaultStructuralSeedLimits(),limits)
		if got!=nil || !errors.Is(err,structural.ErrLimit) { t.Fatalf("retired marker was dropped to evade the finite limit: %v",err) }
	})
	t.Run("checkpoint-version",func(t *testing.T){
		seed:=structuralLifecycleFixture(t,false)
		base:=seed.cells.checkpoint
		_,err:=structural.ProjectEditorLifecycleWindow(structural.EditorLifecycleCheckpoint{Version:structural.DataVersion,Base:base},
			nil,[]string{base.Activation},structural.DefaultLimits(),func(structural.NativeStateView)error{return nil})
		if !errors.Is(err,structural.ErrInvalidCheckpoint) { t.Fatal("v1 checkpoint silently acquired v2 grammar") }
	})
}

func TestStructuralEditorLifecycleEnvelopeVersionDoesNotUpgradeOldProtocol(t *testing.T) {
	seed:=structuralLifecycleFixture(t,false)
	base:=seed.cells.checkpoint
	marker:=structuralEditorFixtureMarker("space","object")
	group:=structuralLifecycleCapture(t,base,structuralMaterializeRow(t,base.Rows,"row"),marker)
	node:=structuralLifecycleNode(t,base,"cid-v2-versioned-capture",[]string{base.Activation},group,false)
	// The old pure DATA reducer classifies the distinct v2 payload as an
	// unsupported write. This is not a claim about old binaries or API gates.
	oldData,err:=structural.ProjectNativeWindow(base,[]structural.NativeCausalNode{node},[]string{node.ChangeID},structural.DefaultLimits())
	if err!=nil { t.Fatal(err) }
	structuralCheckedOutcome(t,oldData,node.ChangeID,structural.Conflict,structural.Unsupported)
	if len(oldData.Bindings)!=0 { t.Fatal("v1 reducer implicitly admitted lifecycle") }
	node.Editor.DataVersion=structural.DataVersion
	payload,err:=NewCodec().Encode(node.Editor);if err!=nil { t.Fatal(err) }
	node.PayloadSHA256=structuralHistoryDigest(payload)
	current:=structuralLifecycleRequire(t,seed,[]structural.NativeCausalNode{node},[]string{node.ChangeID})
	structuralCheckedOutcome(t,current.fold.Checked.Projection,node.ChangeID,structural.Conflict,structural.Unsupported)
	if len(current.fold.Checked.Projection.Bindings)!=0 || current.materialization.blocks[0].Text.Raw!="original" {
		t.Fatal("v1-labeled payload implicitly became v2 capture")
	}
}

func TestStructuralEditorLifecycleInverseNeverRestoresUnrelatedNewerFields(t *testing.T) {
	seed:=structuralLifecycleFixture(t,false)
	base:=seed.cells.checkpoint
	marker:=structuralEditorFixtureMarker("space","object")
	capture:=structuralLifecycleNode(t,base,"cid-v2-capture-before-edit",[]string{base.Activation},
		structuralLifecycleCapture(t,base,structuralMaterializeRow(t,base.Rows,"row"),marker),false)
	first:=structuralLifecycleRequire(t,seed,[]structural.NativeCausalNode{capture},[]string{capture.ChangeID})
	inverse,err:=structural.InverseEditorLifecycle(first.fold,capture.ChangeID,structural.Undo);if err!=nil { t.Fatal(err) }
	current:=structuralMaterializeRow(t,first.fold.Checked.Projection.Rows,"row")
	field:=structuralMaterializeField(t,"style","future")
	newValue:=structuralMaterializeString(t,"newer unrelated style")
	edit:=structural.Group{Epoch:base.Activation,Kind:structural.Edit,
		Guards:[]structural.Guard{structuralMaterializeGuard(current)},
		Writes:[]structural.Write{{ID:"row",Field:field,Present:true,Value:newValue}}}
	enode:=structuralLifecycleNode(t,base,"cid-v2-newer-style",[]string{capture.ChangeID},edit,false)
	unode:=structuralLifecycleNode(t,base,"cid-v2-stale-inverse",[]string{enode.ChangeID},inverse,false)
	got:=structuralLifecycleRequire(t,seed,[]structural.NativeCausalNode{unode,enode,capture},[]string{unode.ChangeID})
	structuralCheckedOutcome(t,got.fold.Checked.Projection,enode.ChangeID,structural.Applied,"")
	structuralCheckedOutcome(t,got.fold.Checked.Projection,unode.ChangeID,structural.Conflict,structural.Precondition)
	actual:=structuralMaterializeRow(t,got.fold.Checked.Projection.Rows,"row")
	if !bytes.Equal(actual.Fields[field].Value,newValue) || actual.Fields[field].Writer!=enode.ChangeID ||
		len(structuralLifecycleBinding(t,got.fold,marker).Targets)!=1 { t.Fatal("inverse overwrote unrelated newer content or retired the current binding") }
}
