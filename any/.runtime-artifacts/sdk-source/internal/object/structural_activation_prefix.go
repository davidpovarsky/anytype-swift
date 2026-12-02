package object

import (
	"bytes"
	"context"
	"errors"
	"sort"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
)

const StructuralActivationPrefixContract = "pinkha-structural-native-prefix-verification-v1"

var (
	ErrStructuralActivationPrefix = errors.New("object: activation manifest does not reproduce its signed native prefix")
	ErrStructuralActivationAmbiguous = errors.New("object: multiple structural activation records require explicit conflict resolution")
)

// This is a read observation, not a current-writer lease, activation capability
// or a certified current editor projection. The manifest rows are never accepted
// as a checkpoint merely because the author signed them. They are compared with
// the unchanged legacy CRDT algorithm applied to the actual signed ancestors.
type StructuralActivationPrefixObservation struct {
	Contract string
	Scope structural.Scope
	ActivationCID, OperationID, SeedSHA256, HistorySHA256 string
	NativeParents, CoveredInputIDs, ObservedNativeFrontier []string
	UnsupportedLegacyChangeIDs []string
	ReplayedEditorChanges, LegacyRejectedOperations, VerifiedRows int
	SignedAncestorPrefixVerified bool
	CurrentProjectionQualified, CurrentWriterLeaseGranted bool
}

// This private value can only be made by the Object's locked implementation.
// No public method accepts a caller-created observation as activation authority.
type structuralVerifiedActivationPrefix struct {
	manifest structuralActivationManifest
	history StructuralHistorySnapshot
	rows []StructuralNativeLegacyRow
	replayed, rejections int
	legacyConflicts []string
}

// VerifyStructuralActivationPrefix does not replay or mutate the live ordinary
// projection. It reads the real native signed closure and uses only a disposable
// in-memory Controller. Local VersionIds disappear in full _ver/_traces CID
// normalization; replicated structural admission never uses those local keys.
//
// Snapshot-pruned/unbounded history, an unsupported editor factory, a mismatched
// seed or multiple activations refuses. All current post/concurrent legacy edits
// are reported as unsupported conflicts; none is silently merged into the seed.
func (o *Object) VerifyStructuralActivationPrefix(ctx context.Context,activationCID string,
	historyLimits StructuralHistoryLimits,seedLimits crdt.StructuralSeedLimits) (
	*StructuralActivationPrefixObservation,error) {
	if ctx==nil || o.tree==nil || !structuralHistoryID(activationCID) ||
		!historyLimits.valid() || !seedLimits.Valid() { return nil,ErrStructuralActivationPrefix }
	o.tree.Lock()
	defer o.tree.Unlock()
	verified,err:=o.verifyStructuralActivationPrefixLocked(ctx,activationCID,historyLimits,seedLimits)
	if err!=nil { return nil,err }
	return &StructuralActivationPrefixObservation{
		Contract:StructuralActivationPrefixContract,Scope:verified.history.Scope,
		ActivationCID:activationCID,OperationID:verified.manifest.OperationID,
		SeedSHA256:verified.manifest.SeedSHA256,HistorySHA256:verified.history.SHA256,
		NativeParents:append([]string(nil),verified.manifest.NativeParents...),
		CoveredInputIDs:append([]string(nil),verified.manifest.CoveredInputIDs...),
		ObservedNativeFrontier:append([]string(nil),verified.history.Frontier...),
		UnsupportedLegacyChangeIDs:append([]string(nil),verified.legacyConflicts...),
		ReplayedEditorChanges:verified.replayed,LegacyRejectedOperations:verified.rejections,
		VerifiedRows:len(verified.rows),SignedAncestorPrefixVerified:true,
		CurrentProjectionQualified:false,CurrentWriterLeaseGranted:false,
	},nil
}

func (o *Object) verifyStructuralActivationPrefixLocked(ctx context.Context,activationCID string,
	historyLimits StructuralHistoryLimits,seedLimits crdt.StructuralSeedLimits) (
	*structuralVerifiedActivationPrefix,error) {
	return o.verifyStructuralActivationPrefixAtTreeLocked(ctx,o.tree,activationCID,historyLimits,seedLimits)
}

// Private native callback worker. Public reads still require the bound o.tree.
func (o *Object) verifyStructuralActivationPrefixAtTreeLocked(ctx context.Context,tree objecttree.ObjectTree,
	activationCID string,historyLimits StructuralHistoryLimits,seedLimits crdt.StructuralSeedLimits) (
	*structuralVerifiedActivationPrefix,error) {
    sourceACLHead,sourceACLErr:=o.structuralSourceReaderFenceLocked(ctx,tree,"")
    if sourceACLErr!=nil{return nil,sourceACLErr}
	history,err:=o.captureStructuralHistoryLocked(ctx,tree,activationCID,historyLimits)
	if err!=nil { return nil,err }
	var activation *StructuralHistoryRecord
	count:=0
	for i:=range history.Records {
		record:=&history.Records[i]
		if record.Node.DataType==migrationintent.StructuralActivationDataset {
			count++
			if record.Node.ChangeID==activationCID { activation=record }
		}
	}
	if count>1 { return nil,ErrStructuralActivationAmbiguous }
	if count!=1 || activation==nil || activation.Root || activation.DerivedRoot ||
		activation.Node.Creator=="" || activation.Node.Editor!=nil {
		return nil,ErrStructuralActivationPrefix
	}
	native,err:=tree.GetChange(activationCID)
	if err!=nil || native==nil || native.Id!=activationCID || native.IsSnapshot || native.IsDerived ||
		native.SnapshotId!=tree.Header().Id || native.DataType!=migrationintent.StructuralActivationDataset {
		return nil,errors.Join(ErrStructuralActivationPrefix,err)
	}
	manifest,err:=structuralActivationParsePayload(activation.Decrypted)
	if err!=nil { return nil,err }
	if manifest.AccountID!=activation.Node.Creator || manifest.Scope!=history.Scope ||
		!structuralHistorySameSet(manifest.NativeParents,activation.Node.Parents) {
		return nil,ErrStructuralActivationPrefix
	}
	prefix,conflicts,err:=structuralActivationCoveredPrefix(history,activationCID,manifest)
	if err!=nil { return nil,err }
	// A complete parent walk is necessary even if all raw bytes are still
	// resident. This verifier does not reinterpret a snapshot payload as edits.
	for _,record:=range prefix.Records {
		if record.Root { continue }
		native,readErr:=tree.GetChange(record.Node.ChangeID)
		if readErr!=nil || native==nil || native.Id!=record.Node.ChangeID || native.IsSnapshot {
			return nil,errors.Join(ErrStructuralActivationPrefix,readErr)
		}
	}
	rows,replayed,rejections,err:=o.structuralReplayNativePrefixLocked(ctx,prefix,seedLimits)
	if err!=nil { return nil,err }
	if !structuralActivationRowsEqual(rows,manifest.Rows) { return nil,ErrStructuralActivationPrefix }
	if err:=ctx.Err();err!=nil { return nil,err }
	if o.closed || o.deleted || !o.structuralReplayOwnsTreeLocked(tree) ||
		!structuralHistorySameSet(history.Frontier,tree.Heads()) {
		return nil,ErrStructuralActivationPrefix
	}
    if _,sourceACLErr=o.structuralSourceReaderFenceLocked(ctx,tree,sourceACLHead);sourceACLErr!=nil{return nil,sourceACLErr}
	return &structuralVerifiedActivationPrefix{
		manifest:manifest,history:history,rows:rows,replayed:replayed,rejections:rejections,
		legacyConflicts:conflicts,
	},nil
}

// The only source of history at the public boundary is the native capture
// above. Detached fixtures can test this graph/data refusal layer but cannot
// create its signature, ACL-at-record, key, tree or current-lifetime proofs.
func structuralActivationCoveredPrefix(history StructuralHistorySnapshot,activationCID string,
	manifest structuralActivationManifest) (StructuralHistorySnapshot,[]string,error) {
	if history.Activation!=activationCID || history.Scope!=manifest.Scope ||
		len(history.Records)==0 || len(history.Records)>4352 ||
		len(history.Ancestors)==0 || len(history.Ancestors)>4352 ||
		len(manifest.CoveredInputIDs)==0 || len(manifest.CoveredInputIDs)>4352 ||
		!sort.StringsAreSorted(manifest.CoveredInputIDs) || !structuralHistoryUnique(manifest.CoveredInputIDs) ||
		len(manifest.NativeParents)==0 || len(manifest.NativeParents)>32 ||
		!sort.StringsAreSorted(manifest.NativeParents) || !structuralHistoryUnique(manifest.NativeParents) {
		return StructuralHistorySnapshot{},nil,ErrStructuralActivationPrefix
	}
	ancestors:=make(map[string]bool,len(history.Ancestors))
	for _,id:=range history.Ancestors {
		if !structuralHistoryID(id) || ancestors[id] { return StructuralHistorySnapshot{},nil,ErrStructuralActivationPrefix }
		ancestors[id]=true
	}
	if !ancestors[activationCID] || !ancestors[history.Scope.ObjectID] {
		return StructuralHistorySnapshot{},nil,ErrStructuralActivationPrefix
	}
	delete(ancestors,activationCID)
	if len(ancestors)!=len(manifest.CoveredInputIDs) { return StructuralHistorySnapshot{},nil,ErrStructuralActivationPrefix }
	for _,id:=range manifest.CoveredInputIDs {
		if !ancestors[id] { return StructuralHistorySnapshot{},nil,ErrStructuralActivationPrefix }
	}
	prefix:=StructuralHistorySnapshot{
		Scope:history.Scope,Activation:history.Scope.ObjectID,
		Ancestors:append([]string(nil),manifest.CoveredInputIDs...),
		Frontier:append([]string(nil),manifest.NativeParents...),
	}
	records:=make(map[string]StructuralHistoryRecord,len(history.Records))
	var conflicts []string
	for _,record:=range history.Records {
		id:=record.Node.ChangeID
		if !structuralHistoryID(id) { return StructuralHistorySnapshot{},nil,ErrStructuralActivationPrefix }
		if _,duplicate:=records[id];duplicate { return StructuralHistorySnapshot{},nil,ErrStructuralActivationPrefix }
		records[id]=record
		if ancestors[id] {
			if record.Node.DataType==migrationintent.StructuralActivationDataset ||
				(record.Node.Editor!=nil && record.Node.Editor.DataVersion!="editor_blocks-v1") {
				return StructuralHistorySnapshot{},nil,ErrStructuralActivationPrefix
			}
			prefix.Records=append(prefix.Records,record)
		} else if record.Node.Editor!=nil {
			conflicts=append(conflicts,id)
		}
	}
	if len(prefix.Records)!=len(ancestors) { return StructuralHistorySnapshot{},nil,ErrStructuralActivationPrefix }
	// Verify the exact closure from the actual signed direct parents. Do not
	// trust an arbitrary ancestor list or a manifest which omits a sibling.
	covered:=make(map[string]bool,len(ancestors))
	stack:=append([]string(nil),manifest.NativeParents...)
	queued:=make(map[string]bool,len(ancestors))
	for _,id:=range stack { queued[id]=true }
	for len(stack)>0 {
		id:=stack[len(stack)-1];stack=stack[:len(stack)-1]
		if covered[id] { continue }
		record,found:=records[id]
		if !found || !ancestors[id] || len(record.Node.Parents)>32 {
			return StructuralHistorySnapshot{},nil,ErrStructuralActivationPrefix
		}
		covered[id]=true
		for _,parent:=range record.Node.Parents {
			if parent==id || !ancestors[parent] { return StructuralHistorySnapshot{},nil,ErrStructuralActivationPrefix }
			if !queued[parent] {
				if len(queued)>=len(ancestors) { return StructuralHistorySnapshot{},nil,ErrStructuralActivationPrefix }
				queued[parent]=true;stack=append(stack,parent)
			}
		}
	}
	if len(covered)!=len(ancestors) { return StructuralHistorySnapshot{},nil,ErrStructuralActivationPrefix }
	// The original native capture already rejects cycles; repeat an explicit
	// causal sort here so detached caller mistakes cannot fabricate a prefix.
	if _,err:=structuralHistoryOrder(records,history.Scope.ObjectID);err!=nil {
		return StructuralHistorySnapshot{},nil,err
	}
	sort.Strings(conflicts)
	return prefix,conflicts,nil
}

func (o *Object) structuralReplayNativePrefixLocked(ctx context.Context,history StructuralHistorySnapshot,
	limits crdt.StructuralSeedLimits) ([]StructuralNativeLegacyRow,int,int,error) {
	if !limits.Valid() || history.Scope.SpaceID!=o.spaceId ||
		history.Scope.ObjectID!=o.ctrl.ObjectId() || history.Scope.Dataset!="editor_blocks" ||
		len(history.Records)>4352 { return nil,0,0,ErrStructuralActivationPrefix }
	var changes []crdt.Change
	for _,record:=range history.Records {
		if record.Node.Editor!=nil { changes=append(changes,*record.Node.Editor) }
	}
	replayed,err:=o.ctrl.ReplayStructuralLegacyPrefix(ctx,changes,limits)
	if err!=nil { return nil,0,0,err }
	if replayed==nil || replayed.Snapshot==nil { return nil,0,0,ErrStructuralActivationPrefix }
	rows,err:=structuralNativeLegacyRows(history,*replayed.Snapshot,limits)
	if err!=nil { return nil,0,0,err }
	return rows,replayed.ReplayedChanges,replayed.RejectedOperations,nil
}

func structuralActivationRowsEqual(rows []StructuralNativeLegacyRow,expected []structuralActivationManifestRow) bool {
	if len(rows)!=len(expected) { return false }
	for i,row:=range rows {
		want:=expected[i]
		if row.ID!=want.ID || row.CreationCID!=want.CreationCID ||
			row.PermanentlyDeleted!=want.PermanentlyDeleted ||
			row.CanonicalSHA256!=want.CanonicalSHA256 ||
			!bytes.Equal(row.CanonicalValue,want.CanonicalValue) { return false }
	}
	return true
}

// Fresh prepare/commit must prove the live seed against native history too;
// CID-shaped _ver metadata alone cannot certify forged current row values.
// This does not append, replay the live Controller or mark activation complete.
func (o *Object) structuralVerifyCapturedLegacySeedLocked(ctx context.Context,seed StructuralNativeLegacySeed,
	limits crdt.StructuralSeedLimits) error {
	for _,record:=range seed.History.Records {
		if record.Root { continue }
		native,err:=o.tree.GetChange(record.Node.ChangeID)
		if err!=nil || native==nil || native.Id!=record.Node.ChangeID || native.IsSnapshot {
			return errors.Join(ErrStructuralActivationPrefix,err)
		}
	}
	rows,_,_,err:=o.structuralReplayNativePrefixLocked(ctx,seed.History,limits)
	if err!=nil { return err }
	if len(rows)!=len(seed.Rows) { return ErrStructuralActivationPrefix }
	for i,row:=range rows {
		want:=seed.Rows[i]
		if row.ID!=want.ID || row.CreationCID!=want.CreationCID ||
			row.PermanentlyDeleted!=want.PermanentlyDeleted ||
			row.CanonicalSHA256!=want.CanonicalSHA256 ||
			!bytes.Equal(row.CanonicalValue,want.CanonicalValue) {
			return ErrStructuralActivationPrefix
		}
	}
	return nil
}
