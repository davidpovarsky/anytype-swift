package structural

import (
	"errors"
	"reflect"
	"strings"
	"testing"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
)

// These six controls supply detached node DATA. The digest strings are fixture
// values, not signatures, a native tree, ACL evidence or an account authority.
// The fifteen older reducer methods are compile-time helper dependencies only
// for this selection and must not be silently replayed.
func causalFixtureNode(ch crdt.Change) NativeCausalNode {
	copy := ch
	return NativeCausalNode{
		ChangeID:ch.ChangeId,Creator:ch.Creator,ACLHeadID:ch.ACLHeadId,DataType:ch.Dataset,
		RawSHA256:strings.Repeat("a",64),PayloadSHA256:strings.Repeat("b",64),
		Parents:append([]string(nil),ch.PrevIds...),Editor:&copy,
	}
}

func causalFixtureForeign(id string, parents ...string) NativeCausalNode {
	return NativeCausalNode{
		ChangeID:id,Creator:"fixture-author",ACLHeadID:"fixture-acl",DataType:"objects",
		RawSHA256:strings.Repeat("c",64),PayloadSHA256:strings.Repeat("d",64),
		Parents:append([]string(nil),parents...),
	}
}

func causalProject(t *testing.T, b Checkpoint, heads []string, nodes ...NativeCausalNode) Projection {
	t.Helper()
	p,err := ProjectNativeWindow(b,nodes,heads,DefaultLimits())
	if err != nil { t.Fatalf("native window: %v",err) }
	if !p.Provisional { t.Fatal("closed input is not final global acceptance") }
	return p
}

func causalPermutations(nodes []NativeCausalNode) [][]NativeCausalNode {
	var out [][]NativeCausalNode
	work := append([]NativeCausalNode(nil),nodes...)
	var walk func(int)
	walk = func(at int) {
		if at == len(work) { out = append(out,append([]NativeCausalNode(nil),work...));return }
		for i := at;i<len(work);i++ {
			work[i],work[at] = work[at],work[i]
			walk(at+1)
			work[i],work[at] = work[at],work[i]
		}
	}
	walk(0)
	return out
}

func TestNativeCausalWindowKeepsForeignParentIdentity(t *testing.T) {
	b := fixture()
	foreign := causalFixtureForeign("other-dataset",b.Activation)
	ch := native(t,b,"merge-after-foreign",[]string{foreign.ChangeID},merge(t,b))
	node := causalFixtureNode(ch)
	for _,nodes := range causalPermutations([]NativeCausalNode{foreign,node}) {
		p := causalProject(t,b,[]string{ch.ChangeId},nodes...)
		outcome(t,p,ch.ChangeId,Applied,"")
		if len(p.Outcomes) != 1 || len(p.Frontier) != 1 || p.Frontier[0] != ch.ChangeId {
			t.Fatal("foreign ancestry became an editor outcome or a guessed head")
		}
		if string(projectedRow(t,p,"a").Fields["text"].Value) != "ab" ||
			projectedRow(t,p,"b").Active ||
			!reflect.DeepEqual(projectedBinding(t,p,b.Bindings[0].Marker).Targets,[]string{"a"}) {
			t.Fatal("whole native merge did not land through its real foreign parent")
		}
		if !reflect.DeepEqual(node.Editor.PrevIds,[]string{foreign.ChangeID}) {
			t.Fatal("adapter rewrote the signed native parent vector")
		}
	}
	old := project(t,b,ch)
	outcome(t,old,ch.ChangeId,Pending,MissingParent)
	if !projectedRow(t,old,"b").Active { t.Fatal("original reducer's pending guard changed") }
}

func TestNativeCausalWindowRejectsIncompleteOrForgedJoins(t *testing.T) {
	b := fixture()
	foreign := causalFixtureForeign("other-dataset",b.Activation)
	ch := native(t,b,"merge",[]string{foreign.ChangeID},merge(t,b))
	node := causalFixtureNode(ch)
	if _,err := ProjectNativeWindow(b,[]NativeCausalNode{node},[]string{ch.ChangeId},DefaultLimits());
		!errors.Is(err,ErrIncompleteNativeWindow) { t.Fatalf("missing foreign parent: %v",err) }
	bad := node;bad.DataType = "objects"
	if _,err := ProjectNativeWindow(b,[]NativeCausalNode{foreign,bad},[]string{ch.ChangeId},DefaultLimits());
		!errors.Is(err,ErrInput) { t.Fatalf("editor hidden as foreign: %v",err) }
	bad = node;bad.Editor = nil
	if _,err := ProjectNativeWindow(b,[]NativeCausalNode{foreign,bad},[]string{ch.ChangeId},DefaultLimits());
		!errors.Is(err,ErrInput) { t.Fatalf("opaque editor: %v",err) }
	bad = node;bad.Creator = "different-author"
	if _,err := ProjectNativeWindow(b,[]NativeCausalNode{foreign,bad},[]string{ch.ChangeId},DefaultLimits());
		!errors.Is(err,ErrInput) { t.Fatalf("creator mismatch: %v",err) }
	bad = node;bad.Parents = []string{b.Activation}
	if _,err := ProjectNativeWindow(b,[]NativeCausalNode{foreign,bad},[]string{ch.ChangeId},DefaultLimits());
		!errors.Is(err,ErrInput) { t.Fatalf("parent substitution: %v",err) }
	bad = node;bad.RawSHA256 = strings.Repeat("A",64)
	if _,err := ProjectNativeWindow(b,[]NativeCausalNode{foreign,bad},[]string{ch.ChangeId},DefaultLimits());
		!errors.Is(err,ErrInput) { t.Fatalf("digest grammar: %v",err) }
	if _,err := ProjectNativeWindow(b,[]NativeCausalNode{foreign,node},[]string{foreign.ChangeID},DefaultLimits());
		!errors.Is(err,ErrIncompleteNativeWindow) { t.Fatalf("stale frontier: %v",err) }
	if _,err := ProjectNativeWindow(b,[]NativeCausalNode{foreign,node,node},[]string{ch.ChangeId},DefaultLimits());
		!errors.Is(err,ErrCollision) { t.Fatalf("duplicated supplied native CID: %v",err) }
}

func TestNativeCausalWindowConcurrentEditorBehindForeignNode(t *testing.T) {
	b := fixture()
	foreign := causalFixtureForeign("other-dataset",b.Activation)
	m := native(t,b,"merge",[]string{b.Activation},merge(t,b))
	e := native(t,b,"editor",[]string{foreign.ChangeID},edit(b,baseRow(t,b,"a"),"text",[]byte("edited")))
	nodes := []NativeCausalNode{foreign,causalFixtureNode(m),causalFixtureNode(e)}
	var reference Projection
	for i,order := range causalPermutations(nodes) {
		p := causalProject(t,b,[]string{m.ChangeId,e.ChangeId},order...)
		outcome(t,p,m.ChangeId,Conflict,ConcurrentEdit)
		outcome(t,p,e.ChangeId,Applied,"")
		if string(projectedRow(t,p,"a").Fields["text"].Value) != "edited" ||
			!projectedRow(t,p,"b").Active ||
			!reflect.DeepEqual(projectedBinding(t,p,b.Bindings[0].Marker).Targets,b.Bindings[0].Targets) {
			t.Fatal("concurrent editor ancestry left a partial structural group")
		}
		if i == 0 { reference = p } else { requireSame(t,reference,p) }
	}
}

func TestNativeCausalWindowPermanentDeleteBehindForeignNode(t *testing.T) {
	b := fixture()
	foreign := causalFixtureForeign("other-dataset",b.Activation)
	m := native(t,b,"merge",[]string{b.Activation},merge(t,b))
	deletion := legacy(b,"ordinary-delete",[]string{foreign.ChangeID},"b",true)
	nodes := []NativeCausalNode{foreign,causalFixtureNode(m),causalFixtureNode(deletion)}
	var reference Projection
	for i,order := range causalPermutations(nodes) {
		p := causalProject(t,b,[]string{m.ChangeId,deletion.ChangeId},order...)
		outcome(t,p,m.ChangeId,Conflict,Permanent)
		outcome(t,p,deletion.ChangeId,Tombstone,Permanent)
		br := projectedRow(t,p,"b")
		if !br.PermanentlyDeleted || br.Active || string(projectedRow(t,p,"a").Fields["text"].Value) != "a" ||
			len(p.UnavailableMarkers) != 1 || p.UnavailableMarkers[0] != b.Bindings[0].Marker {
			t.Fatal("foreign causal node hid a permanent tombstone or left half a merge")
		}
		if i == 0 { reference = p } else { requireSame(t,reference,p) }
	}
}

func TestNativeCausalWindowCannotInventActivationAncestry(t *testing.T) {
	b := fixture()
	foreign := causalFixtureForeign("offline-branch","seed")
	g := native(t,b,"claims-epoch",[]string{foreign.ChangeID},merge(t,b))
	p := causalProject(t,b,[]string{b.Activation,g.ChangeId},causalFixtureNode(g),foreign)
	outcome(t,p,g.ChangeId,Conflict,WrongEpoch)
	before := project(t,b)
	if !reflect.DeepEqual(p.Rows,before.Rows) || !reflect.DeepEqual(p.Bindings,before.Bindings) {
		t.Fatal("foreign ancestry invented observation of activation")
	}
	unsupported := legacy(b,"old-writer",[]string{foreign.ChangeID},"a",false)
	p = causalProject(t,b,[]string{b.Activation,unsupported.ChangeId},foreign,causalFixtureNode(unsupported))
	outcome(t,p,unsupported.ChangeId,Conflict,Unsupported)
	if !reflect.DeepEqual(p.Rows,before.Rows) || !reflect.DeepEqual(p.Bindings,before.Bindings) {
		t.Fatal("offline old writer mutated current structural projection")
	}
}

func TestNativeCausalWindowTransactionInputClosureAndBounds(t *testing.T) {
	b := fixture()
	foreign := causalFixtureForeign("other-dataset",b.Activation)
	ch := native(t,b,"merge",[]string{foreign.ChangeID},merge(t,b))
	nodes := []NativeCausalNode{causalFixtureNode(ch),foreign}
	p,batch,err := BuildNativeCausalProjectionBatch(b,nodes,[]string{ch.ChangeId},DefaultLimits())
	if err != nil { t.Fatal(err) }
	outcome(t,p,ch.ChangeId,Applied,"")
	want := []string{"activation","merge","other-dataset","seed"}
	if !reflect.DeepEqual(batch.NativeInputIDs,want) || !reflect.DeepEqual(batch.NativeFrontier,[]string{ch.ChangeId}) ||
		batch.Epoch != b.Activation || batch.SpaceID != b.Scope.SpaceID || batch.ObjectID != b.Scope.ObjectID {
		t.Fatal("transaction lost a native causal input or exact scope")
	}
	receipts,checkpoints := 0,0
	for _,doc := range batch.Documents {
		if doc.Kind == "outcome" && doc.ID == foreign.ChangeID { t.Fatal("foreign record became editor outcome") }
		if doc.Kind == "receipt" { receipts++ }
		if doc.Kind == "checkpoint" { checkpoints++ }
	}
	if receipts != 1 || checkpoints != 1 { t.Fatal("native batch did not retain exactly one applied receipt and checkpoint") }
	limit := DefaultLimits();limit.Events = 1
	if _,err := ProjectNativeWindow(b,nodes,[]string{ch.ChangeId},limit);!errors.Is(err,ErrLimit) {
		t.Fatalf("foreign nodes escaped event bound: %v",err)
	}
	empty := causalProject(t,b,[]string{b.Activation})
	if !reflect.DeepEqual(empty.Rows,project(t,b).Rows) { t.Fatal("empty current window changed checkpoint") }
	onlyForeign := causalProject(t,b,[]string{foreign.ChangeID},foreign)
	if len(onlyForeign.Outcomes) != 0 || !reflect.DeepEqual(onlyForeign.Rows,empty.Rows) {
		t.Fatal("transparent-only window invented editor semantics")
	}
}
