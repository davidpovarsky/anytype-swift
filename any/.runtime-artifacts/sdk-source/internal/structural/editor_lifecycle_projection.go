package structural

import (
	"encoding/json"
	"sort"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
)

// One fixed signed native DataType recognizes NEW v2 group payloads before
// a Codec allocation. Dataset remains editor_blocks; the complete verified
// envelope/body/epoch join is still required. This does not register a feature.
const EditorLifecycleNativeDataType = "pinkha_structural_editor_group_v2"

// ValidateEditorLifecycleNativeChange validates DATA after the caller's native
// signature/historical-ACL/header capture. It cannot create that authority.
// Decode owns its canonical group JSON; no caller's group/payload is aliased.
func ValidateEditorLifecycleNativeChange(scope Scope,epoch,nativeDataType string,
	change crdt.Change,limits Limits) (Group,error) {
	if !limits.valid() || !validScope(scope) || !validID(epoch) ||
		nativeDataType!=EditorLifecycleNativeDataType ||
		change.Dataset!=scope.Dataset || change.DataVersion!=EditorLifecycleDataVersion {
		return Group{},ErrScope
	}
	decoded,_,err:=decodeEditorLifecycle(scope,change,limits)
	if err!=nil { return Group{},err }
	if decoded.group==nil || decoded.group.Epoch!=epoch { return Group{},ErrInvalidGroup }
	return *decoded.group,nil
}

// BuildEditorLifecycleProjectionBatch recomputes the versioned complete native
// window with its fixed semantic validator BEFORE producing storage DATA. It
// accepts no caller-mutated Projection or receipt. Object must supply the
// signed epoch, complete native closure and actual editor validator separately.
// A false FinalStateAccepted is preserved (permanent deletes are never vetoed).
func BuildEditorLifecycleProjectionBatch(checkpoint EditorLifecycleCheckpoint,
	nodes []NativeCausalNode,nativeFrontier []string,limits Limits,validate NativeStateValidator) (
	EditorLifecycleProjection,crdt.StructuralProjectionBatch,error) {
	empty:=func(err error)(EditorLifecycleProjection,crdt.StructuralProjectionBatch,error){
		return EditorLifecycleProjection{},crdt.StructuralProjectionBatch{},err
	}
	if !limits.valid() || len(nodes)>limits.Events || len(nativeFrontier)==0 ||
		len(nativeFrontier)>limits.Parents { return empty(ErrLimit) }
	fold,err:=ProjectEditorLifecycleWindow(checkpoint,nodes,nativeFrontier,limits,validate)
	if err!=nil { return empty(err) }
	return editorLifecycleProjectionBatch(checkpoint,nodes,nativeFrontier,fold)
}

// One original bounded batch encoder is shared by the closed grammars. This
// private function accepts only the already computed whole fold; it never
// authenticates or commits a caller-provided Projection.
func editorLifecycleProjectionBatch(checkpoint EditorLifecycleCheckpoint,
	nodes []NativeCausalNode,nativeFrontier []string,fold EditorLifecycleProjection) (
	EditorLifecycleProjection,crdt.StructuralProjectionBatch,error) {
	empty:=func(err error)(EditorLifecycleProjection,crdt.StructuralProjectionBatch,error){
		return EditorLifecycleProjection{},crdt.StructuralProjectionBatch{},err
	}
	p:=fold.Checked.Projection
	base:=checkpoint.Base
	checkpointBytes,err:=json.Marshal(checkpoint)
	if err!=nil { return empty(err) }
	// The transaction's unchanged format admits at most 1 MiB per cell and
	// 32 MiB of complete body/key/manifest accounting. Inputs have already
	// passed the reducer's logical bounds; these are encoding/storage bounds,
	// not an allocator or process-RSS guarantee.
	if len(checkpointBytes)==0 || len(checkpointBytes)>1<<20 { return empty(ErrLimit) }
	batch:=crdt.StructuralProjectionBatch{
		SpaceID:base.Scope.SpaceID,ObjectID:base.Scope.ObjectID,Dataset:base.Scope.Dataset,
		Epoch:base.Activation,CheckpointSHA256:projectionDigest(checkpointBytes),
		NativeFrontier:append([]string(nil),nativeFrontier...),
	}
	if len(base.Ancestors)>4352-len(nodes) { return empty(ErrLimit) }
	inputs:=make(map[string]bool,len(base.Ancestors)+len(nodes))
	for _,id:=range base.Ancestors { inputs[id]=true }
	for _,node:=range nodes { inputs[node.ChangeID]=true }
	if len(inputs)>4352 { return empty(ErrLimit) }
	for id:=range inputs { batch.NativeInputIDs=append(batch.NativeInputIDs,id) }
	sort.Strings(batch.NativeInputIDs)
	sort.Strings(batch.NativeFrontier)
	// Key overhead is conservatively charged without depending on storage's
	// base64 key implementation. Never expose a partial encoded batch.
	total:=0
	addRaw:=func(kind,id string,body []byte) error {
		if len(batch.Documents)>=8192 || len(body)==0 || len(body)>1<<20 { return ErrLimit }
		charge:=len(body)+2*len(id)+len(kind)+512
		if charge>(32<<20)-total { return ErrLimit }
		total+=charge
		batch.Documents=append(batch.Documents,crdt.StructuralProjectionDocument{
			Kind:kind,ID:id,Body:body,
		})
		return nil
	}
	if err=addRaw("checkpoint",base.Activation,checkpointBytes);err!=nil { return empty(err) }
	add:=func(kind,id string,value any) error {
		body,err:=json.Marshal(value)
		if err!=nil { return err }
		return addRaw(kind,id,body)
	}
	for _,row:=range p.Rows { if err=add("row",row.ID,row);err!=nil { return empty(err) } }
	for _,binding:=range p.Bindings { if err=add("binding",binding.Marker,binding);err!=nil { return empty(err) } }
	for _,outcome:=range p.Outcomes { if err=add("outcome",outcome.ChangeID,outcome);err!=nil { return empty(err) } }
	for _,id:=range p.PermanentIDs {
		value:=struct{ID string;Permanent bool}{id,true}
		if err=add("permanent",id,value);err!=nil { return empty(err) }
	}
	for _,id:=range sortedKeys(p.receipts) {
		r:=p.receipts[id]
		value:=struct{
			ChangeID string
			Group Group
			Before map[string]Row
			After map[string]Row
			BeforeBindings map[string]Binding
			AfterBindings map[string]Binding
			BirthIDs []string
		}{r.id,r.group,r.before,r.after,r.beforeBindings,r.afterBindings,r.birthIDs}
		if err=add("receipt",id,value);err!=nil { return empty(err) }
	}
	return fold,batch,nil
}
