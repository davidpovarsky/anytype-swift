package object

import (
	"context"
	"testing"

	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/consensus/consensusproto"
	"github.com/anyproto/any-sync/util/crypto"
	"github.com/stretchr/testify/require"
)

// This observer delegates the real native tree, storage, iterator, signatures
// and decryption. It counts only attached-record reads and can inject a lifetime
// change AFTER the original Controller has actually committed the first item.
// It supplies no epoch, batch, replay item, AddSeq, OrderId or permission.
type replayInvocationObservedTree struct {
	objecttree.ObjectTree
	object *Object
	gets map[string]int
	initialApplySeq uint64
	afterFirstCommit func()
}

func (tree *replayInvocationObservedTree) GetChange(id string) (*objecttree.Change,error) {
	if _,watch:=tree.gets[id];watch { tree.gets[id]++ }
	return tree.ObjectTree.GetChange(id)
}

func (tree *replayInvocationObservedTree) Heads() []string {
	if tree.afterFirstCommit!=nil &&
		tree.object.ctrl.StructuralProjectionPosition().ApplySeq>tree.initialApplySeq {
		hook:=tree.afterFirstCommit
		tree.afterFirstCommit=nil
		hook()
	}
	return tree.ObjectTree.Heads()
}

func replayInvocationSignedSiblings(t *testing.T,f *activationNativeFixture,epoch string) []*treechangeproto.RawTreeChangeWithId {
	t.Helper()
	group:=torahNativeCapture(t,f,torahNativeCaptureInput(t,f,epoch,t.Name()+"-operation"))
	return []*treechangeproto.RawTreeChangeWithId{
		torahNativeSign(t,f,group,group.Baseline.NativeParents,1_800_000_101),
		torahNativeSign(t,f,group,group.Baseline.NativeParents,1_800_000_102),
		torahNativeSign(t,f,group,group.Baseline.NativeParents,1_800_000_103),
	}
}

func replayInvocationObserve(f *activationNativeFixture,raw []*treechangeproto.RawTreeChangeWithId) *replayInvocationObservedTree {
	tree:=&replayInvocationObservedTree{ObjectTree:f.obj.Tree(),object:f.obj,gets:map[string]int{},
		initialApplySeq:f.obj.ctrl.StructuralProjectionPosition().ApplySeq}
	for _,record:=range raw { tree.gets[record.Id]=0 }
	f.obj.tree=tree
	return tree
}

func replayInvocationResetReads(tree *replayInvocationObservedTree) {
	for id:=range tree.gets { tree.gets[id]=0 }
}

func replayInvocationAssertRead(t *testing.T,f *activationNativeFixture,epoch string,want int) *TorahQuoteAssociationRead {
	t.Helper()
	read:=torahNativeRead(t,f,epoch)
	require.Len(t,read.Effects,want)
	require.Len(t,read.Editor.Blocks,2)
	applied,duplicates:=0,0
	for _,effect:=range read.Effects {
		switch effect.CurrentOutcome.Status {
		case structural.Applied:
			applied++
		case structural.Conflict:
			require.Equal(t,structural.TorahQuoteDuplicate,effect.CurrentOutcome.Code)
			duplicates++
		default:
			t.Fatal("unexpected original quote outcome")
		}
	}
	require.Equal(t,1,applied)
	require.Equal(t,want-1,duplicates)
	return read
}

// The actual two native history captures (epoch and seed-prefix) each visit
// every watched non-ancestor once. Two pending protected siblings therefore
// cause TWO visits per CID, not a new pair of full captures for every item.
// This is a bounded verifier-work witness, not a timing/peak-memory claim.
func TestStructuralEditorReplayInvocationReusesWindowAndDiscardsIt(t *testing.T) {
	f:=newTorahQuoteNativeFixture(t)
	epoch:=torahNativeEpoch(t,f,t.Name())
	receiver:=newReplayCohortReceiver(t,f)
	raw:=replayInvocationSignedSiblings(t,f,epoch)
	torahNativeIngest(t,f,raw[1],raw[0])
	first:=replayCohortStored(t,f,raw[0])
	second:=replayCohortStored(t,f,raw[1])
	require.Equal(t,first.AddSeq,second.AddSeq)
	tree:=replayInvocationObserve(f,raw)
	appends:=f.storage.appends
	require.NoError(t,f.obj.ColdRestore(f.ctx))
	for _,record:=range raw[:2] {
		require.Equal(t,2,tree.gets[record.Id],"one original epoch/prefix capture pair serves both native items")
	}
	require.Zero(t,tree.gets[raw[2].Id])
	require.Equal(t,first.AddSeq,receiver.persistedFloor(t))
	_ = replayInvocationAssertRead(t,f,epoch,2)

	// A new signed carrier advances the actual native frontier. No proof is
	// retained by the Object, so the next invocation verifies ALL three again.
	torahNativeIngest(t,f,raw[2])
	replayInvocationResetReads(tree)
	require.NoError(t,f.obj.ColdRestore(f.ctx))
	for _,record:=range raw {
		require.Equal(t,2,tree.gets[record.Id],"the next invocation constructs its own complete native proof")
	}
	require.Equal(t,appends+1,f.storage.appends,"only the explicit fixture ingest appended")
	current:=replayInvocationAssertRead(t,f,epoch,3)
	shared:=torahNativeSharedRead(t,current)
	position:=f.obj.ctrl.StructuralProjectionPosition()
	receiver.open(t)
	require.Equal(t,position,f.obj.ctrl.StructuralProjectionPosition())
	require.NoError(t,f.obj.ColdRestore(f.ctx))
	require.Equal(t,shared,torahNativeSharedRead(t,torahNativeRead(t,f,epoch)))
	require.Equal(t,appends+1,f.storage.appends)
}

// Every negative interrupts the real first per-item commit of a shared native
// AddAll cohort. The durable completed floor must stay before BOTH siblings.
// The next invocation uses the real surviving DB and a fresh full proof.
func TestStructuralEditorReplayInvocationRefusesChangedContextAndAuthority(t *testing.T) {
	for _,mode:=range []string{"cancelled","acl-head","reader-account","native-frontier","tree-owner","closed","deleted"} {
		t.Run(mode,func(t *testing.T) {
			f:=newTorahQuoteNativeFixture(t)
			epoch:=torahNativeEpoch(t,f,t.Name())
			receiver:=newReplayCohortReceiver(t,f)
			raw:=replayInvocationSignedSiblings(t,f,epoch)
			torahNativeIngest(t,f,raw[1],raw[0])
			first:=replayCohortStored(t,f,raw[0])
			second:=replayCohortStored(t,f,raw[1])
			require.Equal(t,first.AddSeq,second.AddSeq)
			before:=f.obj.ctrl.StructuralProjectionPosition()
			floor:=receiver.persistedFloor(t)
			require.Less(t,floor,first.AddSeq)
			tree:=replayInvocationObserve(f,raw)
			reader:=f.obj.signKey
			defer func() {
				f.obj.tree=tree
				f.obj.signKey=reader
				f.obj.closed=false
				f.obj.deleted=false
			}()
			other,_,err:=crypto.GenerateRandomEd25519KeyPair()
			require.NoError(t,err)
			ctx,cancel:=context.WithCancel(f.ctx)
			defer cancel()
			fired:=false
			tree.afterFirstCommit=func() {
				fired=true
				switch mode {
				case "cancelled":
					cancel()
				case "acl-head":
					// A real new signed ACL record; the original reader remains
					// authorized, but an earlier proof cannot borrow its new head.
					activationNativeACLRecord(t,f.acl,func()(*consensusproto.RawRecord,error) {
						return f.acl.RecordBuilder().BuildAccountsAdd(list.AccountsAddPayload{
							Additions:[]list.AccountAdd{{Identity:other.GetPublic(),Permissions:list.AclPermissionsReader,
								Metadata:[]byte("bounded replay proof reader")}},
						})
					})
				case "reader-account":
					f.obj.signKey=other
				case "native-frontier":
					// ColdRestore already owns the native tree lock. Admit this
					// additional genuine signed carrier through the ORIGINAL
					// incoming API, without a recursive lock or invented head.
					heads:=append(append([]string(nil),tree.ObjectTree.Heads()...),raw[2].Id)
					_,err:=tree.ObjectTree.AddRawChanges(f.ctx,objecttree.RawChangesPayload{
						NewHeads:heads,RawChanges:[]*treechangeproto.RawTreeChangeWithId{raw[2]}})
					require.NoError(t,err)
				case "tree-owner":
					f.obj.tree=tree.ObjectTree
				case "closed":
					f.obj.closed=true
				case "deleted":
					f.obj.deleted=true
				}
			}
			appends:=f.storage.appends
			err=f.obj.ColdRestore(ctx)
			require.True(t,fired,"the negative follows one actual original projection transaction")
			switch mode {
			case "cancelled":
				require.ErrorIs(t,err,context.Canceled)
			case "acl-head":
				require.ErrorIs(t,err,commitguard.ErrNativeACLChanged)
			default:
				require.ErrorIs(t,err,ErrStructuralEditorReplay)
			}
			require.True(t,f.obj.applyGap)
			require.Equal(t,floor,f.obj.ctrl.MaxAddSeq())
			require.Equal(t,floor,receiver.persistedFloor(t))
			require.Equal(t,before.ApplySeq+1,f.obj.ctrl.StructuralProjectionPosition().ApplySeq,
				"the second sibling is not committed after the invalidation")
			snapshot,readErr:=f.obj.ctrl.ReadEditorLifecycleProjection(f.ctx)
			require.NoError(t,readErr)
			require.NotNil(t,snapshot)
			require.Equal(t,floor,snapshot.MaxAddSeq)

			// Restore only the injected lifetime fields. The actual ACL/native
			// frontier changes remain; neither DB nor replay watermark is reset.
			f.obj.tree=tree
			f.obj.signKey=reader
			f.obj.closed=false
			f.obj.deleted=false
			replayInvocationResetReads(tree)
			require.NoError(t,f.obj.ColdRestore(f.ctx))
			for _,record:=range raw[:2] {
				require.Equal(t,2,tree.gets[record.Id],"failed invocation proof cannot survive into its retry")
			}
			want:=2
			if mode=="native-frontier" {
				want=3
				require.Equal(t,2,tree.gets[raw[2].Id])
				require.Equal(t,appends+1,f.storage.appends)
			} else {
				require.Equal(t,appends,f.storage.appends)
			}
			require.False(t,f.obj.applyGap)
			require.Greater(t,receiver.persistedFloor(t),floor)
			_ = replayInvocationAssertRead(t,f,epoch,want)
			// The protected snapshot still joins the ordinary ORIGINAL metadata.
			require.Equal(t,f.obj.ctrl.MaxAddSeq(),receiver.persistedFloor(t))
		})
	}
}
