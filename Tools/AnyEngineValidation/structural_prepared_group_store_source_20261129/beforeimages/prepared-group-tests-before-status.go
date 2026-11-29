package object

import (
	"bytes"
	"context"
	"errors"
	"reflect"
	"testing"

	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/consensus/consensusproto"
	"github.com/anyproto/any-sync/util/crypto"
	"github.com/stretchr/testify/require"
)

// Real disposable DB/journal/encrypted signed native-tree controls. The
// inherited editor remains the explicit synthetic DefaultHandler clone.
// These methods select the actual new Object API; no original methods are
// rerun and no ANY/Space/HTTP route or active capability is claimed.
func editorPreparedGroupFixture(t *testing.T,label string) (
	*activationNativeFixture,StructuralEditorGroupRequest,string) {
	t.Helper()
	f,epochRequest,stored:=editorGroupNativeFixture(t,label)
	epoch,data:=editorGroupNativeData(t,f,stored.ChangeID)
	view:=editorEpochNativeRead(t,f,stored.ChangeID)
	identity:=f.journal.Identity()
	base:=epoch.seed.cells.checkpoint
	marker:=structuralEditorFixtureMarker(base.Scope.SpaceID,base.Scope.ObjectID)
	row:=structuralMaterializeRow(t,data.fold.Checked.Projection.Rows,f.seedRecordID)
	request:=StructuralEditorGroupRequest{
		Binding:migrationintent.StructuralEditorGroupBinding{
			StoreID:identity.StoreID,AccountID:identity.AccountID,SpaceID:identity.SpaceID,
			ObjectID:f.obj.Id(),OperationID:migrationintent.Digest([]byte(label+"-prepared-group")),
		},
		EpochCID:stored.ChangeID,SeedActivationCID:epochRequest.SeedActivationCID,
		ExpectedSeedSHA256:epochRequest.ExpectedSeedSHA256,ExpectedProjectionSHA256:view.ProjectionSHA256,
		ExpectedNativeParents:append([]string(nil),view.NativeFrontier...),
		Group:structuralLifecycleCapture(t,base,row,marker),
		HistoryLimits:epochRequest.HistoryLimits,SeedLimits:epochRequest.SeedLimits,Limits:epochRequest.Limits,
	}
	return f,request,marker
}

func editorPreparedGroupPrepare(t *testing.T,f *activationNativeFixture,
	request StructuralEditorGroupRequest) *StructuralEditorGroupReceipt {
	t.Helper()
	before:=f.storage.appends
	heads:=append([]string(nil),f.obj.Tree().Heads()...)
	receipt,err:=f.obj.PrepareStructuralEditorGroup(f.ctx,f.journal,request)
	require.NoError(t,err)
	require.NotNil(t,receipt)
	require.Equal(t,"prepared",receipt.State)
	require.Equal(t,StructuralEditorGroupRecordContract,receipt.Contract)
	require.Equal(t,structural.EditorLifecycleDataVersion,receipt.Grammar)
	require.Equal(t,request.Binding,receipt.Binding)
	require.Equal(t,request.EpochCID,receipt.EpochCID)
	require.Equal(t,request.SeedActivationCID,receipt.SeedActivationCID)
	require.Equal(t,request.ExpectedSeedSHA256,receipt.SeedSHA256)
	require.Equal(t,request.ExpectedProjectionSHA256,receipt.ExpectedProjectionSHA256)
	require.Equal(t,request.ExpectedNativeParents,receipt.NativeParents)
	require.True(t,receipt.CurrentWriterCheckedAtAdmission)
	require.True(t,receipt.CandidateSemanticsCheckedAtAdmission)
	require.False(t,receipt.CurrentWriterLeaseGranted)
	require.False(t,receipt.NativeRecordObserved)
	require.False(t,receipt.ProjectionQualified)
	require.False(t,receipt.GlobalConflictAcceptanceFinal)
	require.Equal(t,before,f.storage.appends)
	require.Equal(t,heads,f.obj.Tree().Heads())
	found,err:=f.obj.Tree().Storage().Has(f.ctx,receipt.ChangeID)
	require.NoError(t,err)
	require.False(t,found)
	return receipt
}

// Exercise the exact unpositioned candidate DATA fold with the actual stored
// first envelope and fixed native validator. Comparing it to later real replay
// tests the bridge; it does not turn this preview into native authority.
func editorPreparedGroupPreview(t *testing.T,f *activationNativeFixture,
	request StructuralEditorGroupRequest) structural.EditorLifecycleProjection {
	t.Helper()
	request,payload,err:=structuralEditorGroupOwnIntent(request)
	require.NoError(t,err)
	entry,err:=f.journal.LoadStructuralEditorGroup(f.ctx,request.Binding)
	require.NoError(t,err)
	tree:=f.obj.Tree();tree.Lock();defer tree.Unlock()
	native,err:=f.obj.structuralEditorGroupVerifyPreparedLocked(f.ctx,f.journal,entry,request,payload)
	require.NoError(t,err)
	require.Empty(t,native.node.Editor.VersionId)
	require.Zero(t,native.node.Editor.AddSeq)
	current,err:=f.obj.structuralEditorGroupCurrentLocked(f.ctx,tree,request)
	require.NoError(t,err)
	require.NoError(t,structuralEditorGroupPreflight(current,entry,native,request))
	validate:=func(view structural.NativeStateView) error {
		materialized,err:=structuralMaterializeEditorData(current.epoch.seed,view.Rows,
			request.SeedLimits,request.Limits)
		if err!=nil { return err }
		return structuralEditorLifecycleBindingAgreement(view,materialized,request.Limits)
	}
	preview,_,err:=structural.BuildPreparedEditorLifecycleProjectionBatch(
		structural.EditorLifecycleCheckpoint{Version:structural.EditorLifecycleDataVersion,
			Base:current.epoch.seed.cells.checkpoint},
		current.epoch.nodes,current.epoch.prefix.history.Frontier,native.node,request.Limits,validate)
	require.NoError(t,err)
	return preview
}

func editorPreparedGroupPosition(t *testing.T,f *activationNativeFixture) crdt.StructuralProjectionPosition {
	t.Helper()
	tree:=f.obj.Tree();tree.Lock();defer tree.Unlock()
	return f.obj.Controller().StructuralProjectionPosition()
}

func TestStructuralEditorGroupPreparedFirstEnvelopeMatchesActualReplay(t *testing.T) {
	f,request,marker:=editorPreparedGroupFixture(t,"prepared-first-and-replay")
	ordinary:=editorEpochNativeRows(t,f)
	first:=editorPreparedGroupPrepare(t,f,request)
	entry,err:=f.journal.LoadStructuralEditorGroup(f.ctx,request.Binding)
	require.NoError(t,err)
	again:=editorPreparedGroupPrepare(t,f,request)
	require.Equal(t,first,again)
	retained,err:=f.journal.LoadStructuralEditorGroup(f.ctx,request.Binding)
	require.NoError(t,err)
	require.True(t,reflect.DeepEqual(entry,retained),"complete immutable first reservation must match")
	preview:=editorPreparedGroupPreview(t,f,request)
	before:=f.storage.appends
	stored,err:=f.obj.CommitStructuralEditorGroup(f.ctx,f.journal,request)
	require.NoError(t,err)
	require.Equal(t,first.ChangeID,stored.ChangeID)
	require.Equal(t,first.RawSHA256,stored.RawSHA256)
	require.Equal(t,"stored-awaiting-current-read",stored.State)
	require.True(t,stored.NativeRecordObserved)
	require.True(t,stored.CandidateSemanticsCheckedAtAdmission)
	require.False(t,stored.ProjectionQualified)
	require.False(t,stored.CurrentWriterLeaseGranted)
	require.False(t,stored.GlobalConflictAcceptanceFinal)
	require.Equal(t,before+1,f.storage.appends)
	require.True(t,f.obj.applyGap)
	view:=editorEpochNativeRead(t,f,request.EpochCID)
	require.False(t,f.obj.applyGap)
	_,actual:=editorGroupNativeData(t,f,request.EpochCID)
	require.True(t,reflect.DeepEqual(preview,actual.fold),"complete prepared candidate fold must match real replay")
	require.Len(t,view.Bindings,1)
	require.Equal(t,marker,view.Bindings[0].Marker)
	require.Equal(t,first.ChangeID,view.Bindings[0].Writer)
	require.Equal(t,[]string{f.seedRecordID},view.Bindings[0].Targets)
	require.Equal(t,ordinary,editorEpochNativeRows(t,f),"protected group never partially rewrites ordinary rows")
	require.Len(t,view.Blocks,1)
	require.Equal(t,"captured",view.Blocks[0].DisplayText)
	raw,err:=f.obj.Tree().Storage().Get(f.ctx,first.ChangeID)
	require.NoError(t,err)
	require.True(t,bytes.Equal(entry.Raw,raw.RawChange))
	require.NotEmpty(t,raw.OrderId)
	require.NotZero(t,raw.AddSeq)
	require.NoError(t,f.obj.ColdRestore(f.ctx))
	reopened:=editorEpochNativeRead(t,f,request.EpochCID)
	require.Equal(t,view.Bindings,reopened.Bindings)
	require.Equal(t,view.Blocks,reopened.Blocks)
	reconciled,err:=f.obj.CommitStructuralEditorGroup(f.ctx,f.journal,request)
	require.NoError(t,err)
	require.Equal(t,first.ChangeID,reconciled.ChangeID)
	require.True(t,reconciled.NativeRecordObserved)
	require.False(t,reconciled.CandidateSemanticsCheckedAtAdmission)
	require.False(t,reconciled.ProjectionQualified)
	require.Equal(t,before+1,f.storage.appends)
}

func TestStructuralEditorGroupPreparedLostReplyReconcilesFirstEnvelopeOnce(t *testing.T) {
	f,request,_:=editorPreparedGroupFixture(t,"prepared-lost-ack")
	first:=editorPreparedGroupPrepare(t,f,request)
	entry,err:=f.journal.LoadStructuralEditorGroup(f.ctx,request.Binding)
	require.NoError(t,err)
	lost:=errors.New("fixture: response lost after the actual prepared group append")
	f.obj.tree=&activationNativeLostAckTree{ObjectTree:f.obj.tree,fail:lost}
	before:=f.storage.appends
	pending,err:=f.obj.CommitStructuralEditorGroup(f.ctx,f.journal,request)
	require.ErrorIs(t,err,lost)
	require.ErrorIs(t,err,ErrStructuralEditorGroupPending)
	require.NotNil(t,pending)
	require.Equal(t,first.ChangeID,pending.ChangeID)
	require.Equal(t,"outcome-pending",pending.State)
	require.False(t,pending.NativeRecordObserved)
	require.False(t,pending.ProjectionQualified)
	require.Equal(t,before+1,f.storage.appends)
	require.True(t,f.obj.applyGap)
	status,err:=f.obj.StructuralEditorGroupStatus(f.ctx,f.journal,request)
	require.NoError(t,err)
	require.Equal(t,"stored-awaiting-current-read",status.State)
	require.True(t,status.NativeRecordObserved)
	require.Equal(t,first.ChangeID,status.ChangeID)
	require.False(t,status.ProjectionQualified)
	retained,err:=f.journal.LoadStructuralEditorGroup(f.ctx,request.Binding)
	require.NoError(t,err)
	require.True(t,reflect.DeepEqual(entry,retained),"uncertain append keeps the entire first envelope")
	retry,err:=f.obj.CommitStructuralEditorGroup(f.ctx,f.journal,request)
	require.NoError(t,err)
	require.Equal(t,status,retry)
	_ = editorEpochNativeRead(t,f,request.EpochCID)
	require.False(t,f.obj.applyGap)
	require.Equal(t,before+1,f.storage.appends,"reconciliation must not append a second native identity")
}

func TestStructuralEditorGroupPreparedRejectsWholeGroupBeforeReservation(t *testing.T) {
	for _,mode:=range []string{"semantic-veto","stale-guard"} {
		t.Run(mode,func(t *testing.T){
			f,request,_:=editorPreparedGroupFixture(t,"prepared-veto-"+mode)
			ordinary:=editorEpochNativeRows(t,f)
			beforeView:=editorEpochNativeRead(t,f,request.EpochCID)
			expected:=structural.SemanticProjection
			if mode=="semantic-veto" {
				request.Group.Writes=append(request.Group.Writes,structural.Write{
					ID:f.seedRecordID,Field:structuralMaterializeField(t,"nav","pos"),
					Present:true,Value:structuralMaterializeString(t,""),
				})
			} else {
				request.Group.Guards[0].StateWriter="a-different-native-state-writer"
				expected=structural.Precondition
			}
			before:=f.storage.appends
			heads:=append([]string(nil),f.obj.Tree().Heads()...)
			result,err:=f.obj.PrepareStructuralEditorGroup(f.ctx,f.journal,request)
			require.ErrorIs(t,err,ErrStructuralEditorGroupRejected)
			var conflict *StructuralEditorGroupConflict
			require.ErrorAs(t,err,&conflict)
			require.Equal(t,structural.Conflict,conflict.Status)
			require.Equal(t,expected,conflict.Code)
			require.Nil(t,result)
			require.Equal(t,before,f.storage.appends)
			require.Equal(t,heads,f.obj.Tree().Heads())
			_,err=f.journal.LoadStructuralEditorGroup(f.ctx,request.Binding)
			require.ErrorIs(t,err,migrationintent.ErrNotFound)
			afterView:=editorEpochNativeRead(t,f,request.EpochCID)
			require.Equal(t,beforeView.ProjectionSHA256,afterView.ProjectionSHA256)
			require.Equal(t,beforeView.Blocks,afterView.Blocks)
			require.Equal(t,beforeView.Bindings,afterView.Bindings)
			require.Equal(t,ordinary,editorEpochNativeRows(t,f))
		})
	}
}

func TestStructuralEditorGroupPreparedRejectsStaleAndImmutableIntent(t *testing.T) {
	for _,mode:=range []string{"wrong-projection","head-before-prepare","head-after-prepare","operation-collision"} {
		t.Run(mode,func(t *testing.T){
			f,request,marker:=editorPreparedGroupFixture(t,"prepared-current-"+mode)
			var first *StructuralEditorGroupReceipt
			if mode=="head-after-prepare" || mode=="operation-collision" {
				first=editorPreparedGroupPrepare(t,f,request)
			}
			switch mode {
			case "wrong-projection":
				request.ExpectedProjectionSHA256=migrationintent.Digest([]byte("another complete current projection"))
			case "head-before-prepare","head-after-prepare":
				f.edit(t,"an actual concurrent ordinary edit")
			case "operation-collision":
				request.Group.Writes[0].Value=structuralMaterializeString(t,"[different]("+marker+")")
			}
			before:=f.storage.appends
			heads:=append([]string(nil),f.obj.Tree().Heads()...)
			if mode=="head-after-prepare" {
				result,err:=f.obj.CommitStructuralEditorGroup(f.ctx,f.journal,request)
				require.ErrorIs(t,err,migrationintent.ErrObsolete)
				require.NotNil(t,result)
				require.Equal(t,"obsolete",result.State)
				require.Equal(t,first.ChangeID,result.ChangeID)
				require.False(t,result.NativeRecordObserved)
				require.False(t,result.ProjectionQualified)
			} else {
				result,err:=f.obj.PrepareStructuralEditorGroup(f.ctx,f.journal,request)
				expected:=ErrStructuralEditorGroupChanged
				if mode=="operation-collision" { expected=migrationintent.ErrStructuralEditorGroupCollision }
				require.ErrorIs(t,err,expected)
				require.Nil(t,result)
			}
			require.Equal(t,before,f.storage.appends)
			require.Equal(t,heads,f.obj.Tree().Heads())
			if first!=nil {
				found,err:=f.obj.Tree().Storage().Has(f.ctx,first.ChangeID)
				require.NoError(t,err)
				require.False(t,found)
				retained,err:=f.journal.LoadStructuralEditorGroup(f.ctx,request.Binding)
				require.NoError(t,err)
				require.Equal(t,first.ChangeID,retained.ChangeID)
				require.Equal(t,first.RawSHA256,retained.RawSHA256)
			} else {
				_,err:=f.journal.LoadStructuralEditorGroup(f.ctx,request.Binding)
				require.ErrorIs(t,err,migrationintent.ErrNotFound)
			}
		})
	}
}

func TestStructuralEditorGroupPreparedChecksCurrentWriterAndJournalGeneration(t *testing.T) {
	for _,mode:=range []string{"revoked-writer","current-write-gate","foreign-store","cancelled"} {
		t.Run(mode,func(t *testing.T){
			f,request,_:=editorPreparedGroupFixture(t,"prepared-owner-"+mode)
			first:=editorPreparedGroupPrepare(t,f,request)
			originalBinding:=request.Binding
			ctx:=f.ctx
			var expected error
			switch mode {
			case "revoked-writer":
				metadata,_,err:=crypto.GenerateRandomEd25519KeyPair()
				require.NoError(t,err)
				activationNativeACLRecord(t,f.acl,func()(*consensusproto.RawRecord,error){
					return f.acl.RecordBuilder().BuildAccountRemove(list.AccountRemovePayload{
						Identities:[]crypto.PubKey{f.writer.GetPublic()},
						Change:list.ReadKeyChangePayload{MetadataKey:metadata,ReadKey:crypto.NewAES()},
					})
				})
				expected=list.ErrInsufficientPermissions
			case "current-write-gate":
				f.gateError=errors.New("fixture: actual Object writer gate closed")
				expected=f.gateError
			case "foreign-store":
				request.Binding.StoreID=migrationintent.Digest([]byte("another actual private generation"))
				expected=migrationintent.ErrStructuralEditorGroupBinding
			case "cancelled":
				var cancel context.CancelFunc
				ctx,cancel=context.WithCancel(f.ctx);cancel()
				expected=context.Canceled
			}
			before:=f.storage.appends
			for _,action:=range []func(context.Context,*migrationintent.Store,StructuralEditorGroupRequest)(
				*StructuralEditorGroupReceipt,error){
				f.obj.PrepareStructuralEditorGroup,f.obj.CommitStructuralEditorGroup,f.obj.StructuralEditorGroupStatus,
			} {
				result,err:=action(ctx,f.journal,request)
				require.ErrorIs(t,err,expected)
				require.Nil(t,result)
			}
			require.Equal(t,before,f.storage.appends)
			found,err:=f.obj.Tree().Storage().Has(f.ctx,first.ChangeID)
			require.NoError(t,err)
			require.False(t,found)
			retained,err:=f.journal.LoadStructuralEditorGroup(f.ctx,originalBinding)
			require.NoError(t,err)
			require.Equal(t,first.ChangeID,retained.ChangeID)
			require.Equal(t,first.RawSHA256,retained.RawSHA256)
		})
	}
}

// A canonical private journal row is deliberately only DATA. These otherwise
// valid reserved rows carry a genuinely signed/encrypted envelope with a wrong
// native header or different encrypted plaintext; the actual Object must
// refuse the independent native join before any append.
func TestStructuralEditorGroupPreparedJournalCannotAuthorizeAnotherEnvelope(t *testing.T) {
	for _,mode:=range []string{"wrong-header","different-plaintext"} {
		t.Run(mode,func(t *testing.T){
			f,request,marker:=editorPreparedGroupFixture(t,"prepared-journal-"+mode)
			owned,payload,err:=structuralEditorGroupOwnIntent(request)
			require.NoError(t,err)
			dataType:=structural.EditorLifecycleNativeDataType
			actualPayload:=payload
			if mode=="wrong-header" {
				dataType="another-native-data-type"
			} else {
				other:=request.Group
				other.Writes=append([]structural.Write(nil),other.Writes...)
				other.Writes[0].Value=structuralMaterializeString(t,"[another]("+marker+")")
				actualPayload=editorGroupNativePayload(t,structural.Scope{
					SpaceID:request.Binding.SpaceID,ObjectID:request.Binding.ObjectID,Dataset:"editor_blocks",
				},other)
			}
			tree:=f.obj.Tree()
			tree.Lock()
			timestamp:=ts(0)
			raw,err:=tree.PrepareChange(objecttree.SignableChangeContent{
				Data:actualPayload,Key:f.writer,ShouldBeEncrypted:true,DataType:dataType,Timestamp:timestamp,
			})
			tree.Unlock()
			require.NoError(t,err)
			entry:=&migrationintent.PreparedStructuralEditorGroup{
				Contract:migrationintent.StructuralEditorGroupJournalContract,
				Grammar:structural.EditorLifecycleDataVersion,Binding:request.Binding,
				EpochCID:request.EpochCID,SeedActivationCID:request.SeedActivationCID,
				SeedSHA256:request.ExpectedSeedSHA256,ExpectedProjectionSHA256:request.ExpectedProjectionSHA256,
				NativeParents:append([]string(nil),owned.ExpectedNativeParents...),
				ChangeID:raw.Id,Raw:bytes.Clone(raw.RawChange),RawSHA256:migrationintent.Digest(raw.RawChange),
				Payload:bytes.Clone(payload),PayloadSHA256:migrationintent.Digest(payload),Timestamp:timestamp,
			}
			entry.Fingerprint,err=f.journal.StructuralEditorGroupFingerprint(entry.Binding,entry.EpochCID,
				entry.SeedActivationCID,entry.SeedSHA256,entry.ExpectedProjectionSHA256,entry.NativeParents,entry.Payload)
			require.NoError(t,err)
			retained,err:=f.journal.ReserveStructuralEditorGroup(f.ctx,entry)
			require.NoError(t,err,"the fixture must reach the native join, not fail private DATA admission")
			require.True(t,reflect.DeepEqual(entry,retained))
			before:=f.storage.appends
			position:=editorPreparedGroupPosition(t,f)
			result,err:=f.obj.CommitStructuralEditorGroup(f.ctx,f.journal,request)
			if mode=="wrong-header" {
				require.ErrorIs(t,err,ErrStructuralEditorGroupRecord)
			} else {
				require.ErrorIs(t,err,commitguard.ErrNativeCommitGuard)
			}
			require.Nil(t,result)
			require.Equal(t,before,f.storage.appends)
			require.Equal(t,position,editorPreparedGroupPosition(t,f))
			found,err:=tree.Storage().Has(f.ctx,entry.ChangeID)
			require.NoError(t,err)
			require.False(t,found)
		})
	}
}

func TestStructuralEditorGroupPreparedRefusesFutureCaptureAndWindowExhaustion(t *testing.T) {
	for _,mode:=range []string{"future-history-node","future-causal-window"} {
		t.Run(mode,func(t *testing.T){
			f,request,marker:=editorPreparedGroupFixture(t,"prepared-bounds-"+mode)
			epoch,_:=editorGroupNativeData(t,f,request.EpochCID)
			expected:=error(ErrStructuralHistoryBound)
			if mode=="future-history-node" {
				request.HistoryLimits.Nodes=len(epoch.prefix.history.Records)
			} else {
				_ = editorPreparedGroupPrepare(t,f,request)
				stored,err:=f.obj.CommitStructuralEditorGroup(f.ctx,f.journal,request)
				require.NoError(t,err)
				require.True(t,stored.NativeRecordObserved)
				view:=editorEpochNativeRead(t,f,request.EpochCID)
				current,data:=editorGroupNativeData(t,f,request.EpochCID)
				require.Len(t,current.nodes,1)
				row:=structuralMaterializeRow(t,data.fold.Checked.Projection.Rows,f.seedRecordID)
				request.Binding.OperationID=migrationintent.Digest([]byte("next-bounded-candidate"))
				request.ExpectedProjectionSHA256=view.ProjectionSHA256
				request.ExpectedNativeParents=append([]string(nil),view.NativeFrontier...)
				request.Group=structural.Group{
					Epoch:request.EpochCID,Kind:structural.Edit,
					Guards:[]structural.Guard{structuralMaterializeGuard(row)},
					Writes:[]structural.Write{{ID:row.ID,Field:structuralMaterializeField(t,"text"),
						Present:true,Value:structuralMaterializeString(t,"[still]("+marker+")")}},
				}
				request.Limits.Events=1
				expected=structural.ErrLimit
			}
			// The current source still fits the narrowed limit. Only appending
			// the next otherwise-valid candidate would cross that limit.
			view,err:=f.obj.ReadStructuralEditorProjection(f.ctx,request.EpochCID,
				request.HistoryLimits,request.SeedLimits,request.Limits)
			require.NoError(t,err)
			require.Equal(t,request.ExpectedProjectionSHA256,view.ProjectionSHA256)
			before:=f.storage.appends
			heads:=append([]string(nil),f.obj.Tree().Heads()...)
			result,err:=f.obj.PrepareStructuralEditorGroup(f.ctx,f.journal,request)
			require.ErrorIs(t,err,expected)
			require.Nil(t,result)
			require.Equal(t,before,f.storage.appends)
			require.Equal(t,heads,f.obj.Tree().Heads())
			_,err=f.journal.LoadStructuralEditorGroup(f.ctx,request.Binding)
			require.ErrorIs(t,err,migrationintent.ErrNotFound)
		})
	}
}

func TestStructuralEditorGroupPreparedCurrentWriterAndColdHistoricalReaderStaySeparate(t *testing.T) {
	f,request,marker:=editorPreparedGroupFixture(t,"prepared-historical-reader")
	first:=editorPreparedGroupPrepare(t,f,request)
	stored,err:=f.obj.CommitStructuralEditorGroup(f.ctx,f.journal,request)
	require.NoError(t,err)
	require.Equal(t,first.ChangeID,stored.ChangeID)
	require.False(t,stored.ProjectionQualified)
	view:=editorEpochNativeRead(t,f,request.EpochCID)
	metadata,_,err:=crypto.GenerateRandomEd25519KeyPair()
	require.NoError(t,err)
	activationNativeACLRecord(t,f.acl,func()(*consensusproto.RawRecord,error){
		return f.acl.RecordBuilder().BuildAccountRemove(list.AccountRemovePayload{
			Identities:[]crypto.PubKey{f.writer.GetPublic()},
			Change:list.ReadKeyChangePayload{MetadataKey:metadata,ReadKey:crypto.NewAES()},
		})
	})
	before:=f.storage.appends
	status,err:=f.obj.StructuralEditorGroupStatus(f.ctx,f.journal,request)
	require.ErrorIs(t,err,list.ErrInsufficientPermissions)
	require.Nil(t,status,"current local status cannot borrow historical writer authority")
	cold,err:=activationReplayCold(t,f,true)
	require.NoError(t,err)
	require.NotNil(t,cold.obj)
	require.Nil(t,cold.obj.signKey)
	require.Zero(t,cold.writeChecks)
	historical,err:=cold.obj.ReadStructuralEditorProjection(f.ctx,request.EpochCID,
		request.HistoryLimits,request.SeedLimits,request.Limits)
	require.NoError(t,err)
	require.True(t,historical.CurrentSignedFrontierVerified)
	require.True(t,historical.WholeGroupSemanticsVerified)
	require.True(t,historical.Provisional)
	require.False(t,historical.CurrentWriterLeaseGranted)
	require.Equal(t,view.Blocks,historical.Blocks)
	require.Equal(t,view.Bindings,historical.Bindings)
	require.Equal(t,[]string{f.seedRecordID},historical.Bindings[0].Targets)
	require.Equal(t,marker,historical.Bindings[0].Marker)
	require.Equal(t,first.ChangeID,historical.Bindings[0].Writer)
	require.Zero(t,cold.writeChecks,"reader uses the original historical ACL, never a local writer gate")
	require.Equal(t,before,f.storage.appends)
}
