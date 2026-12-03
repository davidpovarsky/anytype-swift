package object

import (
	"bytes"
	"context"
	"errors"
	"fmt"

	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
)

// Isolated Object boundary. No public Space/HTTP capability or caller-set
// bypass is registered. The separate private journal owns the first envelope;
// the current signed Object supplies all write and projection authority.
const StructuralEditorGroupRecordContract = "pinkha-structural-editor-prepared-record-v2"

var (
	ErrStructuralEditorGroupRecord = errors.New("object: invalid prepared editor group")
	ErrStructuralEditorGroupChanged = errors.New("object: editor group current frontier or projection changed")
	ErrStructuralEditorGroupRejected = errors.New("object: editor group refused by whole-state preflight")
	ErrStructuralEditorGroupPending = errors.New("object: editor group native outcome requires reconciliation")
)

// Group and expected hashes are caller intent and concurrency comparisons,
// never a checkpoint, writer lease or native proof. All mutable request bytes
// are encoded/owned before the first DB await. Current writer checks remain
// separate from the historical author's ACL checks used by read-only replay.
type StructuralEditorGroupRequest struct {
	grammar structuralEditorGroupGrammar
	quote *structural.TorahQuoteGroup
	richIntent []byte
	tableValidator structural.TableSourceValidator
	relation *structuralRelationAdmission
	assetPayload []byte // owned native-only bytes, never an RPC input
	Binding migrationintent.StructuralEditorGroupBinding
	EpochCID,SeedActivationCID,ExpectedSeedSHA256,ExpectedProjectionSHA256 string
	ExpectedNativeParents []string
	Group structural.Group
	HistoryLimits StructuralHistoryLimits
	SeedLimits crdt.StructuralSeedLimits
	Limits structural.Limits
}

type StructuralEditorGroupReceipt struct {
    journalContract string
    quoteEvidence *structural.TorahQuoteNativeEvidence
    assetRecord *space.StructuralManagedAssetAppendRecord
	Contract,Grammar string
	Binding migrationintent.StructuralEditorGroupBinding
	EpochCID,SeedActivationCID,SeedSHA256,ExpectedProjectionSHA256 string
	ChangeID,RawSHA256,PayloadSHA256 string
	NativeParents,NativeRecordIDs []string
	State string
	NativeRecordObserved bool
	CurrentWriterCheckedAtAdmission bool
	CandidateSemanticsCheckedAtAdmission bool
	CurrentWriterLeaseGranted bool
	ProjectionQualified bool
	GlobalConflictAcceptanceFinal bool
}

// This exposes only bounded identifiers and the typed conflict. A failed
// preflight must not print a signed envelope, plaintext group or private key.
type StructuralEditorGroupConflict struct {
	ChangeID string
	Status structural.Status
	Code structural.Code
}
func (e *StructuralEditorGroupConflict) Error() string {
	return fmt.Sprintf("object: prepared editor group %s refused: %s/%s",e.ChangeID,e.Status,e.Code)
}
func (e *StructuralEditorGroupConflict) Unwrap() error { return ErrStructuralEditorGroupRejected }

func structuralEditorGroupOwnIntent(request StructuralEditorGroupRequest) (
	StructuralEditorGroupRequest,[]byte,error) {
	if (request.grammar == structuralRelationValueGroup) != (request.relation != nil) { return request, nil, ErrStructuralEditorGroupRecord }
	if (request.grammar == completeTableEditorGroup) != (request.tableValidator != nil) { return request, nil, ErrStructuralEditorGroupRecord }
	if !structuralHistoryID(request.Binding.AccountID) ||
		!structuralHistoryID(request.Binding.SpaceID) || !structuralHistoryID(request.Binding.ObjectID) ||
		!migrationintent.ValidID(request.Binding.StoreID) || !migrationintent.ValidID(request.Binding.OperationID) ||
		!structuralHistoryID(request.EpochCID) || !structuralHistoryID(request.SeedActivationCID) ||
		request.EpochCID==request.SeedActivationCID || request.EpochCID==request.Binding.ObjectID ||
		request.SeedActivationCID==request.Binding.ObjectID ||
		!migrationintent.ValidID(request.ExpectedSeedSHA256) ||
		!migrationintent.ValidID(request.ExpectedProjectionSHA256) ||
		!request.HistoryLimits.valid() || !request.SeedLimits.Valid() ||
		!structuralSeedCellLimits(request.Limits) || (request.grammar != structuralManagedAssetAppend && request.grammar != structuralRelationValueGroup && request.Group.Epoch!=request.EpochCID) ||
		len(request.ExpectedNativeParents)==0 ||
		len(request.ExpectedNativeParents)>request.HistoryLimits.Parents ||
		len(request.ExpectedNativeParents)>request.Limits.Parents ||
		len(request.ExpectedNativeParents)>migrationintent.StructuralEditorGroupParentCount {
		return StructuralEditorGroupRequest{},nil,ErrStructuralEditorGroupRecord
	}
	for i,id:=range request.ExpectedNativeParents {
		if !structuralHistoryID(id) || (i>0 && request.ExpectedNativeParents[i-1]>=id) {
			return StructuralEditorGroupRequest{},nil,ErrStructuralEditorGroupRecord
		}
	}
	payload,err:=structuralManagedAssetOrGroupPayload(request)
	if err!=nil { return StructuralEditorGroupRequest{},nil,err }
	if len(payload)==0 || len(payload)>migrationintent.StructuralEditorGroupPayloadBytes {
		return StructuralEditorGroupRequest{},nil,ErrStructuralHistoryBound
	}
	if _,err=structuralHistoryPayloadCharge(payload,request.HistoryLimits.RawChangeBytes);err!=nil {
		return StructuralEditorGroupRequest{},nil,err
	}
	request.ExpectedNativeParents=append([]string(nil),request.ExpectedNativeParents...)
	request.richIntent=bytes.Clone(request.richIntent)
	request.assetPayload=bytes.Clone(request.assetPayload)
	request.Group=structural.Group{} // the owned encoded bytes are the sole subsequent intent
	request.quote=nil
	return request,payload,nil
}

func (o *Object) structuralEditorGroupOwnerLocked(ctx context.Context, tree objecttree.ObjectTree,
	journal *migrationintent.Store, binding migrationintent.StructuralEditorGroupBinding) error {
	if ctx == nil || tree == nil || tree != o.tree || journal == nil || o.ctrl == nil ||
		o.signKey == nil || o.ctrl.ObjectId() != tree.Id() ||
		binding.ObjectID != tree.Id() || binding.SpaceID != o.spaceId ||
		binding.AccountID != o.signKey.GetPublic().Account() ||
		tree.Storage() == nil || tree.Storage().Id() != tree.Id() ||
		tree.Header() == nil || tree.Header().Id != tree.Id() {
		return ErrStructuralEditorGroupRecord
	}
	if _, err := o.structuralNativeEncrypted(ctx, tree); err != nil { return err }
	if err := ctx.Err(); err != nil { return err }
	if o.closed { return ErrClosed }
	if o.deleted { return ErrDeleted }
	if err := journal.CheckStructuralEditorGroupBinding(binding); err != nil { return err }
	if o.writeGate != nil {
		if err := o.writeGate(); err != nil { return err }
	}
	return commitguard.CheckCurrentWrite(ctx, tree, o.signKey.GetPublic())
}

func (o *Object) structuralEditorGroupStoredLocked(ctx context.Context,
	entry *migrationintent.PreparedStructuralEditorGroup) (bool, error) {
	found, err := o.tree.Storage().Has(ctx, entry.ChangeID)
	if err != nil || !found { return false, err }
	stored, err := o.tree.Storage().Get(ctx, entry.ChangeID)
	if err != nil { return false, err }
	if stored.Id != entry.ChangeID || stored.AddSeq == 0 || stored.OrderId == "" ||
		!bytes.Equal(stored.RawChange, entry.Raw) {
		return false, ErrStructuralEditorGroupRecord
	}
	return true, nil
}


type structuralEditorPreparedNative struct {
    quoteEvidence *structural.TorahQuoteNativeEvidence
    assetRecord *space.StructuralManagedAssetAppendRecord
	node structural.NativeCausalNode
	recordIDs []string
}

func structuralEditorGroupReceipt(entry *migrationintent.PreparedStructuralEditorGroup,
	recordIDs []string,state string,stored,writerChecked,preflightChecked bool) *StructuralEditorGroupReceipt {
	contract:=StructuralEditorGroupRecordContract
    if entry.Grammar==structural.TorahQuoteDataVersion {contract=structural.TorahQuoteDataVersion}
	completeAdmission:=""
	if (entry.Contract==migrationintent.StructuralEditorCompleteJournalContract || entry.Contract==migrationintent.StructuralEditorRichJournalContract || entry.Contract==migrationintent.StructuralManagedAssetReferenceJournalContract || entry.Contract==migrationintent.StructuralEditorTableJournalContract) && entry.Grammar==structural.EditorLifecycleDataVersion {
		completeAdmission=entry.Contract
	}
	if entry.Contract == migrationintent.StructuralRelationValueJournalContract && entry.Grammar == migrationintent.StructuralRelationValueGrammar { completeAdmission = entry.Contract }
	return &StructuralEditorGroupReceipt{
		journalContract:completeAdmission,
		Contract:contract,Grammar:entry.Grammar,
		Binding:entry.Binding,EpochCID:entry.EpochCID,SeedActivationCID:entry.SeedActivationCID,
		SeedSHA256:entry.SeedSHA256,ExpectedProjectionSHA256:entry.ExpectedProjectionSHA256,
		ChangeID:entry.ChangeID,RawSHA256:entry.RawSHA256,PayloadSHA256:entry.PayloadSHA256,
		NativeParents:append([]string(nil),entry.NativeParents...),
		NativeRecordIDs:append([]string(nil),recordIDs...),State:state,
		NativeRecordObserved:stored,CurrentWriterCheckedAtAdmission:writerChecked,
		CandidateSemanticsCheckedAtAdmission:preflightChecked,
		CurrentWriterLeaseGranted:false,ProjectionQualified:false,GlobalConflictAcceptanceFinal:false,
	}
}

func (o *Object) structuralEditorGroupFinalReceiptLocked(ctx context.Context,tree objecttree.ObjectTree,
	journal *migrationintent.Store,entry *migrationintent.PreparedStructuralEditorGroup,
	native *structuralEditorPreparedNative,state string,stored,preflightChecked bool) (*StructuralEditorGroupReceipt,error) {
	format,formatErr:=structuralEditorAdmissionForEntry(entry)
	if formatErr!=nil { return nil,formatErr }
    if err:=o.structuralEditorRequestOwnerLocked(ctx,tree,journal,StructuralEditorGroupRequest{Binding:entry.Binding,grammar:format});err!=nil {
		if stored {
			return native.receipt(entry,"outcome-pending",true,false,preflightChecked),
				errors.Join(ErrStructuralEditorGroupPending,err)
		}
		return nil,err
	}
	return native.receipt(entry,state,stored,true,preflightChecked),nil
}

// This decoder is for one actual signed but unappended native envelope. Its
// local OrderId/AddSeq MUST remain empty/zero; no replicated ordering or future
// storage position is invented to pass a replay decoder.
func (o *Object) structuralEditorGroupVerifyPreparedLocked(ctx context.Context,
	journal *migrationintent.Store,entry *migrationintent.PreparedStructuralEditorGroup,
	request StructuralEditorGroupRequest,payload []byte) (*structuralEditorPreparedNative,error) {
	if entry==nil || entry.Contract!=request.grammar.journalContract() ||
		entry.Grammar!=request.grammar.dataVersion() || entry.Binding!=request.Binding ||
		entry.EpochCID!=request.EpochCID || entry.SeedActivationCID!=request.SeedActivationCID ||
		entry.SeedSHA256!=request.ExpectedSeedSHA256 ||
		entry.ExpectedProjectionSHA256!=request.ExpectedProjectionSHA256 ||
		!structuralHistoryID(entry.ChangeID) || entry.ChangeID==entry.EpochCID ||
		entry.ChangeID==entry.SeedActivationCID || entry.ChangeID==entry.Binding.ObjectID ||
		entry.Timestamp<=0 || len(entry.Raw)==0 ||
		len(entry.Raw)>migrationintent.StructuralEditorGroupRawBytes ||
		len(entry.Raw)>request.HistoryLimits.RawChangeBytes ||
		len(entry.Payload)==0 || len(entry.Payload)>migrationintent.StructuralEditorGroupPayloadBytes ||
		len(entry.NativeParents)>request.Limits.Parents ||
		!structuralHistorySameSet(entry.NativeParents,request.ExpectedNativeParents) ||
		!bytes.Equal(entry.Payload,payload) || !bytes.Equal(entry.Intent,request.richIntent) ||
		entry.RawSHA256!=migrationintent.Digest(entry.Raw) ||
		entry.PayloadSHA256!=migrationintent.Digest(entry.Payload) {
		return nil,migrationintent.ErrStructuralEditorGroupCollision
	}
	fingerprint,err:=request.grammar.fingerprint(journal,entry)
	if err!=nil || fingerprint!=entry.Fingerprint {
		return nil,errors.Join(migrationintent.ErrStructuralEditorGroupCollision,err)
	}
	raw:=&treechangeproto.RawTreeChangeWithId{Id:entry.ChangeID,RawChange:entry.Raw}
	change,err:=objecttree.NewChangeBuilder(crypto.NewKeyStorage(),o.tree.Header()).Unmarshall(raw,true)
	if err!=nil { return nil,err }
	if change.Id!=entry.ChangeID || change.Identity==nil ||
		!change.Identity.Equals(o.signKey.GetPublic()) || change.IsSnapshot || change.IsDerived ||
		!o.structuralEnvelopeEncodingMatches(ctx, o.tree,change) || change.SnapshotId!=o.tree.Header().Id ||
		change.DataType!=request.grammar.dataType() || change.Timestamp!=entry.Timestamp ||
		!structuralHistorySameSet(change.PreviousIds,entry.NativeParents) {
		return nil,ErrStructuralEditorGroupRecord
	}
	if request.grammar == structuralRelationValueGroup {
		err = o.structuralRelationCheckPayload(ctx,o.tree,o.signKey.GetPublic(),raw,entry.Payload,entry.Timestamp)
	} else {
		err = o.structuralCheckPreparedPayload(ctx,o.tree,o.signKey.GetPublic(),raw,entry.Payload,request.grammar.dataType(),entry.Timestamp)
	}
	if err != nil { return nil,err }
	charge,err:=structuralHistoryPayloadCharge(entry.Payload,request.HistoryLimits.RawChangeBytes)
	if err!=nil { return nil,err }
	if len(entry.Raw)+len(entry.Payload)+charge>request.HistoryLimits.TotalBytes {
		return nil,ErrStructuralHistoryBound
	}
	decoded,err:=NewCodec().Decode(entry.Payload)
	if err!=nil { return nil,err }
	decoded.SpaceId,decoded.ObjectId,decoded.ChangeId=o.spaceId,o.tree.Id(),change.Id
	decoded.Creator,decoded.ACLHeadId=change.Identity.Account(),change.AclHeadId
	decoded.PrevIds=append([]string(nil),change.PreviousIds...)
	decoded.Timestamp=change.Timestamp
	scope:=structural.Scope{SpaceID:o.spaceId,ObjectID:o.tree.Id(),Dataset:"editor_blocks"}
	if request.grammar == structuralRelationValueGroup { return structuralRelationVerifyNative(entry, request, decoded, change.Identity.Account(), change.AclHeadId) }
	if request.grammar == structuralManagedAssetAppend {
		return structuralManagedAssetVerifyNative(entry, request, decoded, change.Identity.Account(), change.AclHeadId)
	}
	var quoteEvidence *structural.TorahQuoteNativeEvidence
    if request.grammar==torahQuoteEditorGroup {
        proof,proofErr:=structural.InspectTorahQuoteNativeEvidence(scope,entry.EpochCID,change.DataType,decoded,request.Limits,true)
        if proofErr!=nil{return nil,proofErr};quoteEvidence=&proof
    } else {
        if _,err=structural.ValidatePreparedEditorLifecycleNativeChange(scope,entry.EpochCID,change.DataType,decoded,request.Limits);err!=nil{return nil,err}
    }
	ids,err:=crdt.ResolveRecordIds(decoded)
	if err!=nil { return nil,err }
	return &structuralEditorPreparedNative{quoteEvidence:quoteEvidence,
		node:structural.NativeCausalNode{
			ChangeID:change.Id,Creator:change.Identity.Account(),ACLHeadID:change.AclHeadId,
			DataType:change.DataType,RawSHA256:entry.RawSHA256,PayloadSHA256:entry.PayloadSHA256,
			Parents:append([]string(nil),change.PreviousIds...),Editor:&decoded,
		},
		recordIDs:append([]string(nil),ids...),
	},nil
}

// Reproduce the capture's existing raw/plain/Codec charge for the exact future
// history, including the candidate, before reservation or append. This closes
// the case where a valid last group would exceed the next complete capture.
// These are logical byte bounds, not a measured allocator/RSS guarantee.
func structuralEditorGroupFutureHistoryFits(epoch *structuralVerifiedEditorEpoch,
	entry *migrationintent.PreparedStructuralEditorGroup,native *structuralEditorPreparedNative,
	limits StructuralHistoryLimits) error {
	if !limits.valid() || epoch==nil || epoch.prefix==nil || epoch.seed==nil || epoch.seed.cells==nil ||
		entry==nil || native==nil { return ErrStructuralHistoryBound }
	history:=epoch.prefix.history
	return structuralPreparedHistoryFits(history,entry.Raw,entry.Payload,native.node,limits,
		[]structuralHistoryCoverage{
			{history.Activation,history.Ancestors},
			{epoch.epochCID,epoch.seed.cells.checkpoint.Ancestors},
		})
}

type structuralEditorGroupCurrent struct {
    ctx context.Context
    data *structuralEditorLifecycleData
    effects []structural.TorahQuoteEffect
    projectionSHA256 string
	epoch *structuralVerifiedEditorEpoch
	position crdt.StructuralProjectionPosition
}

// A private cache hash is only compared AFTER recapturing the complete signed
// native frontier, redoing the fixed semantic fold, and exact whole-batch
// publication/readback. The supplied hash does not make that cache authority.
func (o *Object) structuralEditorGroupCurrentLocked(ctx context.Context,
	tree objecttree.ObjectTree,request StructuralEditorGroupRequest) (*structuralEditorGroupCurrent,error) {
	if err:=o.GuardReadyLocked(ctx);err!=nil { return nil,err }
	if o.applyGap || o.replaying || !o.structuralReplayOwnsTreeLocked(tree) {
		return nil,ErrStructuralLegacyUnsettled
	}
	epoch,err:=o.verifyStructuralEditorEpochAtTreeLocked(ctx,tree,request.EpochCID,
		request.HistoryLimits,request.SeedLimits,request.Limits)
	if err!=nil { return nil,err }
	if epoch.manifest.Scope.SpaceID!=request.Binding.SpaceID ||
		epoch.manifest.Scope.ObjectID!=request.Binding.ObjectID ||
		epoch.manifest.SeedActivationCID!=request.SeedActivationCID ||
		epoch.manifest.SeedSHA256!=request.ExpectedSeedSHA256 ||
		!structuralHistorySameSet(epoch.prefix.history.Frontier,request.ExpectedNativeParents) {
		return nil,ErrStructuralEditorGroupChanged
	}
	batchRequest := request
	if request.grammar == structuralManagedAssetAppend || request.grammar == structuralManagedAssetReference || request.grammar == completeTableEditorGroup || request.grammar == structuralRelationValueGroup { batchRequest.grammar = completeRichEditorGroup }
	data,effects,batch,err:=structuralEditorRequestBatch(ctx,epoch,batchRequest)
	if err!=nil { return nil,err }
	if !data.fold.Checked.FinalStateAccepted || data.materialization==nil {
		return nil,ErrStructuralEditorViewUnavailable
	}
	position:=o.ctrl.StructuralProjectionPosition()
	snapshot,err:=o.structuralEditorRefreshLocked(ctx,batch,position)
	if err!=nil { return nil,err }
	if snapshot.SHA256!=request.ExpectedProjectionSHA256 ||
		o.ctrl.StructuralProjectionPosition()!=position ||
		!structuralHistorySameSet(tree.Heads(),request.ExpectedNativeParents) {
		return nil,ErrStructuralEditorGroupChanged
	}
	if err=ctx.Err();err!=nil { return nil,err }
	return &structuralEditorGroupCurrent{epoch:epoch,position:position,data:data,effects:effects,projectionSHA256:snapshot.SHA256,ctx:ctx},nil
}

// Validate the actual FIRST reserved envelope as one whole new causal group.
// The separate DATA preflight accepts an unpositioned candidate explicitly;
// no synthetic OrderId/AddSeq and no caller-supplied validator are used.
func structuralEditorGroupPreflight(current *structuralEditorGroupCurrent,
	entry *migrationintent.PreparedStructuralEditorGroup,native *structuralEditorPreparedNative,
	request StructuralEditorGroupRequest) error {
	if current==nil || current.epoch==nil || current.epoch.seed==nil ||
		current.epoch.seed.cells==nil || entry==nil || native==nil {
		return ErrStructuralEditorGroupRecord
	}
	epoch:=current.epoch
	if err:=structuralEditorGroupFutureHistoryFits(epoch,entry,native,
		request.HistoryLimits);err!=nil { return err }
    if request.grammar==torahQuoteEditorGroup { return torahQuotePreparedPreflight(current,entry,native,request) }
	if request.grammar==completeWindowEditorGroup { return structuralEditorCompletePreflight(current,entry,native,request) }
	if request.grammar==completeRichEditorGroup { return structuralEditorRichPreflight(current,entry,native,request) }
	if request.grammar==structuralRelationValueGroup { return structuralRelationPreflight(current,entry,native,request) }
	if request.grammar==completeTableEditorGroup { return structuralEditorTablePreflight(current,entry,native,request) }
	if request.grammar==structuralManagedAssetAppend { return structuralManagedAssetPreflight(current,entry,native,request) }
	if request.grammar==structuralManagedAssetReference { return structuralManagedAssetReferencePreflight(current,entry,native,request) }
	validate:=func(view structural.NativeStateView) error {
		materialized,err:=structuralMaterializeEditorData(epoch.seed,view.Rows,
			request.SeedLimits,request.Limits)
		if err!=nil { return err }
		return structuralEditorLifecycleBindingAgreement(view,materialized,request.Limits)
	}
	fold,_,err:=structural.BuildPreparedEditorLifecycleProjectionBatch(
		structural.EditorLifecycleCheckpoint{Version:structural.EditorLifecycleDataVersion,
			Base:epoch.seed.cells.checkpoint},
		epoch.nodes,epoch.prefix.history.Frontier,native.node,request.Limits,validate)
	if err!=nil { return err }
	matched:=0
	var outcome structural.Outcome
	for _,row:=range fold.Checked.Projection.Outcomes {
		if row.ChangeID==entry.ChangeID { matched++;outcome=row }
	}
	if matched!=1 { return ErrStructuralEditorGroupRecord }
	if outcome.Status!=structural.Applied || outcome.Code!="" {
		return &StructuralEditorGroupConflict{ChangeID:entry.ChangeID,Status:outcome.Status,Code:outcome.Code}
	}
	if !fold.Checked.FinalStateAccepted { return ErrStructuralEditorViewUnavailable }
	return nil
}

func (o *Object) structuralEditorGroupFenceLocked(ctx context.Context,tree objecttree.ObjectTree,
	journal *migrationintent.Store,request StructuralEditorGroupRequest,
	position crdt.StructuralProjectionPosition) error {
	if err:=o.structuralEditorRequestOwnerLocked(ctx,tree,journal,request);err!=nil { return err }
	if o.applyGap || o.replaying || o.ctrl.StructuralProjectionPosition()!=position ||
		!structuralHistorySameSet(tree.Heads(),request.ExpectedNativeParents) {
		return ErrStructuralEditorGroupChanged
	}
	return nil
}

// PrepareStructuralEditorGroup signs and durably reserves one exact envelope;
// it never appends a native record. A retry uses the first journal envelope and
// reruns the fixed complete-window preflight with that envelope's actual CID.
func (o *Object) PrepareStructuralEditorGroup(ctx context.Context,journal *migrationintent.Store,
	request StructuralEditorGroupRequest) (*StructuralEditorGroupReceipt,error) {
	if ctx==nil || o==nil || o.tree==nil { return nil,ErrStructuralEditorGroupRecord }
	if err:=ctx.Err();err!=nil { return nil,err }
	request,payload,err:=structuralEditorGroupOwnIntent(request)
	if err!=nil { return nil,err }
	tree:=o.tree;unlock:=o.structuralEditorRequestLock(request);defer unlock()
	if err=o.structuralEditorRequestOwnerLocked(ctx,tree,journal,request);err!=nil { return nil,err }
	entry,err:=request.grammar.load(ctx,journal,request.Binding)
	if err==nil {
		native,err:=o.structuralEditorGroupVerifyPreparedLocked(ctx,journal,entry,request,payload)
		if err!=nil { return nil,err }
		if err=journal.EnsureDurable(ctx);err!=nil { return nil,err }
		if err=o.structuralEditorRequestOwnerLocked(ctx,tree,journal,request);err!=nil { return nil,err }
		found,err:=o.structuralEditorGroupStoredLocked(ctx,entry)
		if err!=nil { return nil,err }
		if found {
			return o.structuralEditorGroupFinalReceiptLocked(ctx,tree,journal,entry,native,
				"stored-awaiting-current-read",true,false)
		}
		if !structuralHistorySameSet(entry.NativeParents,tree.Heads()) {
			return o.structuralEditorGroupFinalReceiptLocked(ctx,tree,journal,entry,native,
				"obsolete",false,false)
		}
		current,err:=o.structuralEditorGroupCurrentLocked(ctx,tree,request)
		if err!=nil { return nil,err }
		if err=structuralEditorGroupPreflight(current,entry,native,request);err!=nil { return nil,err }
		if _,_,err=o.structuralEditorRequestPreparedContext(ctx,tree,o.signKey.GetPublic(),
			&treechangeproto.RawTreeChangeWithId{Id:entry.ChangeID,RawChange:entry.Raw}, request);err!=nil { return nil,err }
		if err=o.structuralEditorGroupFenceLocked(ctx,tree,journal,request,current.position);err!=nil {
			return nil,err
		}
		return o.structuralEditorGroupFinalReceiptLocked(ctx,tree,journal,entry,native,
			"prepared",false,true)
	}
	if !errors.Is(err,migrationintent.ErrNotFound) { return nil,err }
	current,err:=o.structuralEditorGroupCurrentLocked(ctx,tree,request)
	if err!=nil { return nil,err }
	if err=o.structuralEditorGroupFenceLocked(ctx,tree,journal,request,current.position);err!=nil {
		return nil,err
	}
	timestamp:=ts(0)
	encrypted,err:=o.structuralNativeEncrypted(ctx, tree)
	if err!=nil { return nil,err }
	raw,err:=tree.PrepareChange(objecttree.SignableChangeContent{
		Data:payload,Key:o.signKey,ShouldBeEncrypted:encrypted,
		DataType:request.grammar.dataType(),Timestamp:timestamp,
	})
	if err!=nil { return nil,err }
	if raw==nil || !structuralHistoryID(raw.Id) || len(raw.RawChange)==0 ||
		len(raw.RawChange)>migrationintent.StructuralEditorGroupRawBytes ||
		len(raw.RawChange)>request.HistoryLimits.RawChangeBytes { return nil,ErrStructuralHistoryBound }
	entry=&migrationintent.PreparedStructuralEditorGroup{
		Contract:request.grammar.journalContract(),
		Grammar:request.grammar.dataVersion(),Binding:request.Binding,
		EpochCID:request.EpochCID,SeedActivationCID:request.SeedActivationCID,
		SeedSHA256:request.ExpectedSeedSHA256,ExpectedProjectionSHA256:request.ExpectedProjectionSHA256,
		NativeParents:append([]string(nil),request.ExpectedNativeParents...),
		ChangeID:raw.Id,Raw:bytes.Clone(raw.RawChange),RawSHA256:migrationintent.Digest(raw.RawChange),
		Payload:bytes.Clone(payload),PayloadSHA256:migrationintent.Digest(payload),Timestamp:timestamp,
		Intent:bytes.Clone(request.richIntent),
	}
	entry.Fingerprint,err=request.grammar.fingerprint(journal,entry)
	if err!=nil { return nil,err }
	native,err:=o.structuralEditorGroupVerifyPreparedLocked(ctx,journal,entry,request,payload)
	if err!=nil { return nil,err }
	if err=structuralEditorGroupPreflight(current,entry,native,request);err!=nil { return nil,err }
	// New asset admissions must also pass the original source-v1 final
	// capacity guard before any reservation; the final append repeats it.
	if request.grammar == structuralManagedAssetAppend || request.grammar == structuralManagedAssetReference || request.grammar == structuralRelationValueGroup {
		if _,_,err=o.structuralEditorRequestPreparedContext(ctx,tree,o.signKey.GetPublic(),raw,request);err!=nil { return nil,err }
	}
	entry,err=request.grammar.reserve(ctx,journal,entry)
	if err!=nil { return nil,err }
	if err=o.structuralEditorGroupFenceLocked(ctx,tree,journal,request,current.position);err!=nil {
		return nil,err
	}
	// Reserve may return an earlier envelope for this immutable operation.
	// Rejoin and preflight that FIRST actual CID, never the discarded proposal.
	native,err=o.structuralEditorGroupVerifyPreparedLocked(ctx,journal,entry,request,payload)
	if err!=nil { return nil,err }
	if err=structuralEditorGroupPreflight(current,entry,native,request);err!=nil { return nil,err }
	if _,_,err=o.structuralEditorRequestPreparedContext(ctx,tree,o.signKey.GetPublic(),
		&treechangeproto.RawTreeChangeWithId{Id:entry.ChangeID,RawChange:entry.Raw}, request);err!=nil { return nil,err }
	if err=o.structuralEditorGroupFenceLocked(ctx,tree,journal,request,current.position);err!=nil {
		return nil,err
	}
	return o.structuralEditorGroupFinalReceiptLocked(ctx,tree,journal,entry,native,
		"prepared",false,true)
}

// CommitStructuralEditorGroup appends at most one FIRST reserved native
// envelope. Its receipt is record-only; current read/replay independently
// determines whether the group still applies after concurrent delivery.
func (o *Object) CommitStructuralEditorGroup(ctx context.Context,journal *migrationintent.Store,
	request StructuralEditorGroupRequest) (*StructuralEditorGroupReceipt,error) {
	if ctx==nil || o==nil || o.tree==nil { return nil,ErrStructuralEditorGroupRecord }
	if err:=ctx.Err();err!=nil { return nil,err }
	request,payload,err:=structuralEditorGroupOwnIntent(request)
	if err!=nil { return nil,err }
	tree:=o.tree;unlock:=o.structuralEditorRequestLock(request);defer unlock()
	if err=o.structuralEditorRequestOwnerLocked(ctx,tree,journal,request);err!=nil { return nil,err }
	entry,err:=request.grammar.load(ctx,journal,request.Binding)
	if err!=nil { return nil,err }
	native,err:=o.structuralEditorGroupVerifyPreparedLocked(ctx,journal,entry,request,payload)
	if err!=nil { return nil,err }
	found,err:=o.structuralEditorGroupStoredLocked(ctx,entry)
	if err!=nil { return nil,err }
	if found {
		return o.structuralEditorGroupFinalReceiptLocked(ctx,tree,journal,entry,native,
			"stored-awaiting-current-read",true,false)
	}
	if !structuralHistorySameSet(entry.NativeParents,tree.Heads()) {
		receipt,observeErr:=o.structuralEditorGroupFinalReceiptLocked(ctx,tree,journal,entry,native,
			"obsolete",false,false)
		if observeErr!=nil { return receipt,observeErr }
		return receipt,migrationintent.ErrObsolete
	}
	current,err:=o.structuralEditorGroupCurrentLocked(ctx,tree,request)
	if err!=nil { return nil,err }
	if err=structuralEditorGroupPreflight(current,entry,native,request);err!=nil { return nil,err }
	if err=journal.EnsureDurable(ctx);err!=nil { return nil,err }
	if err=o.structuralEditorGroupFenceLocked(ctx,tree,journal,request,current.position);err!=nil {
		return nil,err
	}
	raw:=&treechangeproto.RawTreeChangeWithId{Id:entry.ChangeID,RawChange:bytes.Clone(entry.Raw)}
	appendCtx,_,err:=o.structuralEditorRequestPreparedContext(ctx,tree,o.signKey.GetPublic(),raw, request)
	if err!=nil { return nil,err }
	if err=o.structuralEditorGroupFenceLocked(ctx,tree,journal,request,current.position);err!=nil {
		return nil,err
	}
	_,err=tree.AddRawChanges(appendCtx,objecttree.RawChangesPayload{
		NewHeads:[]string{raw.Id},RawChanges:[]*treechangeproto.RawTreeChangeWithId{raw},
	})
	// Even a successful record append is not a synchronous projection claim.
	// The actual next native read/replay must acknowledge and rebuild it.
	o.setApplyGap(true)
	if err!=nil {
		return native.receipt(entry,"outcome-pending",false,true,true),
			errors.Join(ErrStructuralEditorGroupPending,err)
	}
	if err=o.structuralEditorRequestOwnerLocked(ctx,tree,journal,request);err!=nil {
		return native.receipt(entry,"outcome-pending",false,false,true),
			errors.Join(ErrStructuralEditorGroupPending,err)
	}
	found,err=o.structuralEditorGroupStoredLocked(ctx,entry)
	if err!=nil || !found {
		return native.receipt(entry,"outcome-pending",false,true,true),
			errors.Join(ErrStructuralEditorGroupPending,err)
	}
	return o.structuralEditorGroupFinalReceiptLocked(ctx,tree,journal,entry,native,
		"stored-awaiting-current-read",true,true)
}

// Status reconciles only this current private journal/author/operation. Cold
// and remote read-only replay does not call it or require that private Store.
// An unappended prepared status repeats native and whole-state admission.
func (o *Object) StructuralEditorGroupStatus(ctx context.Context,journal *migrationintent.Store,
	request StructuralEditorGroupRequest) (*StructuralEditorGroupReceipt,error) {
	if ctx==nil || o==nil || o.tree==nil { return nil,ErrStructuralEditorGroupRecord }
	if err:=ctx.Err();err!=nil { return nil,err }
	request,payload,err:=structuralEditorGroupOwnIntent(request)
	if err!=nil { return nil,err }
	tree:=o.tree;unlock:=o.structuralEditorRequestLock(request);defer unlock()
	if err=o.structuralEditorRequestOwnerLocked(ctx,tree,journal,request);err!=nil { return nil,err }
	entry,err:=request.grammar.load(ctx,journal,request.Binding)
	if err!=nil { return nil,err }
	native,err:=o.structuralEditorGroupVerifyPreparedLocked(ctx,journal,entry,request,payload)
	if err!=nil { return nil,err }
	// A logically committed row from a failed earlier checkpoint is not yet
	// a prepared status. Repeat the real full barrier before any receipt.
	if err=journal.EnsureDurable(ctx);err!=nil { return nil,err }
	if err=o.structuralEditorRequestOwnerLocked(ctx,tree,journal,request);err!=nil { return nil,err }
	found,err:=o.structuralEditorGroupStoredLocked(ctx,entry)
	if err!=nil { return nil,err }
	if found {
		return o.structuralEditorGroupFinalReceiptLocked(ctx,tree,journal,entry,native,
			"stored-awaiting-current-read",true,false)
	}
	if !structuralHistorySameSet(entry.NativeParents,tree.Heads()) {
		return o.structuralEditorGroupFinalReceiptLocked(ctx,tree,journal,entry,native,
			"obsolete",false,false)
	}
	current,err:=o.structuralEditorGroupCurrentLocked(ctx,tree,request)
	if err!=nil { return nil,err }
	if err=structuralEditorGroupPreflight(current,entry,native,request);err!=nil { return nil,err }
	if _,_,err=o.structuralEditorRequestPreparedContext(ctx,tree,o.signKey.GetPublic(),
		&treechangeproto.RawTreeChangeWithId{Id:entry.ChangeID,RawChange:entry.Raw}, request);err!=nil { return nil,err }
	if err=o.structuralEditorGroupFenceLocked(ctx,tree,journal,request,current.position);err!=nil {
		return nil,err
	}
	return o.structuralEditorGroupFinalReceiptLocked(ctx,tree,journal,entry,native,
		"prepared",false,true)
}
