package object

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"

	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
)

// Isolated Object boundary. No public Space/HTTP capability or caller-set
// bypass is registered. The separate private journal owns the first envelope;
// the current signed Object supplies all write and projection authority.
const StructuralEditorGroupRecordContract = "pinkha-structural-editor-prepared-record-v2"

var (
	ErrStructuralEditorGroupRecord   = errors.New("object: invalid prepared editor group")
	ErrStructuralEditorGroupChanged  = errors.New("object: editor group current frontier or projection changed")
	ErrStructuralEditorGroupRejected = errors.New("object: editor group refused by whole-state preflight")
	ErrStructuralEditorGroupPending  = errors.New("object: editor group native outcome requires reconciliation")
)

// Group and expected hashes are caller intent and concurrency comparisons,
// never a checkpoint, writer lease or native proof. All mutable request bytes
// are encoded/owned before the first DB await. Current writer checks remain
// separate from the historical author's ACL checks used by read-only replay.
type StructuralEditorGroupRequest struct {
	Binding                                                                   migrationintent.StructuralEditorGroupBinding
	EpochCID, SeedActivationCID, ExpectedSeedSHA256, ExpectedProjectionSHA256 string
	ExpectedNativeParents                                                     []string
	Group                                                                     structural.Group
	HistoryLimits                                                             StructuralHistoryLimits
	SeedLimits                                                                crdt.StructuralSeedLimits
	Limits                                                                    structural.Limits
}

type StructuralEditorGroupReceipt struct {
	Contract, Grammar                                                 string
	Binding                                                           migrationintent.StructuralEditorGroupBinding
	EpochCID, SeedActivationCID, SeedSHA256, ExpectedProjectionSHA256 string
	ChangeID, RawSHA256, PayloadSHA256                                string
	NativeParents, NativeRecordIDs                                    []string
	State                                                             string
	NativeRecordObserved                                              bool
	CurrentWriterCheckedAtAdmission                                   bool
	CandidateSemanticsCheckedAtAdmission                              bool
	CurrentWriterLeaseGranted                                         bool
	ProjectionQualified                                               bool
	GlobalConflictAcceptanceFinal                                     bool
}

// This exposes only bounded identifiers and the typed conflict. A failed
// preflight must not print a signed envelope, plaintext group or private key.
type StructuralEditorGroupConflict struct {
	ChangeID string
	Status   structural.Status
	Code     structural.Code
}

func (e *StructuralEditorGroupConflict) Error() string {
	return fmt.Sprintf("object: prepared editor group %s refused: %s/%s", e.ChangeID, e.Status, e.Code)
}
func (e *StructuralEditorGroupConflict) Unwrap() error { return ErrStructuralEditorGroupRejected }

func structuralEditorGroupOwnIntent(request StructuralEditorGroupRequest) (
	StructuralEditorGroupRequest, []byte, error) {
	if !structuralHistoryID(request.Binding.AccountID) ||
		!structuralHistoryID(request.Binding.SpaceID) || !structuralHistoryID(request.Binding.ObjectID) ||
		!migrationintent.ValidID(request.Binding.StoreID) || !migrationintent.ValidID(request.Binding.OperationID) ||
		!structuralHistoryID(request.EpochCID) || !structuralHistoryID(request.SeedActivationCID) ||
		request.EpochCID == request.SeedActivationCID || request.EpochCID == request.Binding.ObjectID ||
		request.SeedActivationCID == request.Binding.ObjectID ||
		!migrationintent.ValidID(request.ExpectedSeedSHA256) ||
		!migrationintent.ValidID(request.ExpectedProjectionSHA256) ||
		!request.HistoryLimits.valid() || !request.SeedLimits.Valid() ||
		!structuralSeedCellLimits(request.Limits) || request.Group.Epoch != request.EpochCID ||
		len(request.ExpectedNativeParents) == 0 ||
		len(request.ExpectedNativeParents) > request.HistoryLimits.Parents ||
		len(request.ExpectedNativeParents) > request.Limits.Parents ||
		len(request.ExpectedNativeParents) > migrationintent.StructuralEditorGroupParentCount {
		return StructuralEditorGroupRequest{}, nil, ErrStructuralEditorGroupRecord
	}
	for i, id := range request.ExpectedNativeParents {
		if !structuralHistoryID(id) || (i > 0 && request.ExpectedNativeParents[i-1] >= id) {
			return StructuralEditorGroupRequest{}, nil, ErrStructuralEditorGroupRecord
		}
	}
	records, err := structural.EncodeEditorLifecycleRecords(structural.Scope{
		SpaceID: request.Binding.SpaceID, ObjectID: request.Binding.ObjectID, Dataset: "editor_blocks",
	}, request.Group, request.Limits)
	if err != nil {
		return StructuralEditorGroupRequest{}, nil, err
	}
	payload, err := NewCodec().Encode(&crdt.Change{
		Dataset: "editor_blocks", DataVersion: structural.EditorLifecycleDataVersion, Records: records,
	})
	if err != nil {
		return StructuralEditorGroupRequest{}, nil, err
	}
	if len(payload) == 0 || len(payload) > migrationintent.StructuralEditorGroupPayloadBytes {
		return StructuralEditorGroupRequest{}, nil, ErrStructuralHistoryBound
	}
	if _, err = structuralHistoryPayloadCharge(payload, request.HistoryLimits.RawChangeBytes); err != nil {
		return StructuralEditorGroupRequest{}, nil, err
	}
	request.ExpectedNativeParents = append([]string(nil), request.ExpectedNativeParents...)
	request.Group = structural.Group{} // the owned encoded bytes are the sole subsequent intent
	return request, payload, nil
}

func (o *Object) structuralEditorGroupOwnerLocked(ctx context.Context, tree objecttree.ObjectTree,
	journal *migrationintent.Store, binding migrationintent.StructuralEditorGroupBinding) error {
	if ctx == nil || tree == nil || tree != o.tree || journal == nil || o.ctrl == nil ||
		o.signKey == nil || o.ctrl.ObjectId() != tree.Id() ||
		binding.ObjectID != tree.Id() || binding.SpaceID != o.spaceId ||
		binding.AccountID != o.signKey.GetPublic().Account() ||
		tree.Storage() == nil || tree.Storage().Id() != tree.Id() ||
		tree.Header() == nil || tree.Header().Id != tree.Id() ||
		o.plaintextSpecFor(tree) != nil {
		return ErrStructuralEditorGroupRecord
	}
	if err := ctx.Err(); err != nil {
		return err
	}
	if o.closed {
		return ErrClosed
	}
	if o.deleted {
		return ErrDeleted
	}
	if err := journal.CheckStructuralEditorGroupBinding(binding); err != nil {
		return err
	}
	if o.writeGate != nil {
		if err := o.writeGate(); err != nil {
			return err
		}
	}
	return commitguard.CheckCurrentWrite(ctx, tree, o.signKey.GetPublic())
}

func (o *Object) structuralEditorGroupStoredLocked(ctx context.Context,
	entry *migrationintent.PreparedStructuralEditorGroup) (bool, error) {
	found, err := o.tree.Storage().Has(ctx, entry.ChangeID)
	if err != nil || !found {
		return false, err
	}
	stored, err := o.tree.Storage().Get(ctx, entry.ChangeID)
	if err != nil {
		return false, err
	}
	if stored.Id != entry.ChangeID || stored.AddSeq == 0 || stored.OrderId == "" ||
		!bytes.Equal(stored.RawChange, entry.Raw) {
		return false, ErrStructuralEditorGroupRecord
	}
	return true, nil
}

type structuralEditorPreparedNative struct {
	node      structural.NativeCausalNode
	recordIDs []string
}

func structuralEditorGroupReceipt(entry *migrationintent.PreparedStructuralEditorGroup,
	recordIDs []string, state string, stored, writerChecked, preflightChecked bool) *StructuralEditorGroupReceipt {
	return &StructuralEditorGroupReceipt{
		Contract: StructuralEditorGroupRecordContract, Grammar: structural.EditorLifecycleDataVersion,
		Binding: entry.Binding, EpochCID: entry.EpochCID, SeedActivationCID: entry.SeedActivationCID,
		SeedSHA256: entry.SeedSHA256, ExpectedProjectionSHA256: entry.ExpectedProjectionSHA256,
		ChangeID: entry.ChangeID, RawSHA256: entry.RawSHA256, PayloadSHA256: entry.PayloadSHA256,
		NativeParents:   append([]string(nil), entry.NativeParents...),
		NativeRecordIDs: append([]string(nil), recordIDs...), State: state,
		NativeRecordObserved: stored, CurrentWriterCheckedAtAdmission: writerChecked,
		CandidateSemanticsCheckedAtAdmission: preflightChecked,
		CurrentWriterLeaseGranted:            false, ProjectionQualified: false, GlobalConflictAcceptanceFinal: false,
	}
}

func (o *Object) structuralEditorGroupFinalReceiptLocked(ctx context.Context, tree objecttree.ObjectTree,
	journal *migrationintent.Store, entry *migrationintent.PreparedStructuralEditorGroup,
	recordIDs []string, state string, stored, preflightChecked bool) (*StructuralEditorGroupReceipt, error) {
	if err := o.structuralEditorGroupOwnerLocked(ctx, tree, journal, entry.Binding); err != nil {
		if stored {
			return structuralEditorGroupReceipt(entry, recordIDs, "outcome-pending", true, false, preflightChecked),
				errors.Join(ErrStructuralEditorGroupPending, err)
		}
		return nil, err
	}
	return structuralEditorGroupReceipt(entry, recordIDs, state, stored, true, preflightChecked), nil
}

// This decoder is for one actual signed but unappended native envelope. Its
// local OrderId/AddSeq MUST remain empty/zero; no replicated ordering or future
// storage position is invented to pass a replay decoder.
func (o *Object) structuralEditorGroupVerifyPreparedLocked(ctx context.Context,
	journal *migrationintent.Store, entry *migrationintent.PreparedStructuralEditorGroup,
	request StructuralEditorGroupRequest, payload []byte) (*structuralEditorPreparedNative, error) {
	if entry == nil || entry.Contract != migrationintent.StructuralEditorGroupJournalContract ||
		entry.Grammar != structural.EditorLifecycleDataVersion || entry.Binding != request.Binding ||
		entry.EpochCID != request.EpochCID || entry.SeedActivationCID != request.SeedActivationCID ||
		entry.SeedSHA256 != request.ExpectedSeedSHA256 ||
		entry.ExpectedProjectionSHA256 != request.ExpectedProjectionSHA256 ||
		!structuralHistoryID(entry.ChangeID) || entry.ChangeID == entry.EpochCID ||
		entry.ChangeID == entry.SeedActivationCID || entry.ChangeID == entry.Binding.ObjectID ||
		entry.Timestamp <= 0 || len(entry.Raw) == 0 ||
		len(entry.Raw) > migrationintent.StructuralEditorGroupRawBytes ||
		len(entry.Raw) > request.HistoryLimits.RawChangeBytes ||
		len(entry.Payload) == 0 || len(entry.Payload) > migrationintent.StructuralEditorGroupPayloadBytes ||
		len(entry.NativeParents) > request.Limits.Parents ||
		!structuralHistorySameSet(entry.NativeParents, request.ExpectedNativeParents) ||
		!bytes.Equal(entry.Payload, payload) ||
		entry.RawSHA256 != migrationintent.Digest(entry.Raw) ||
		entry.PayloadSHA256 != migrationintent.Digest(entry.Payload) {
		return nil, migrationintent.ErrStructuralEditorGroupCollision
	}
	fingerprint, err := journal.StructuralEditorGroupFingerprint(entry.Binding, entry.EpochCID,
		entry.SeedActivationCID, entry.SeedSHA256, entry.ExpectedProjectionSHA256,
		entry.NativeParents, entry.Payload)
	if err != nil || fingerprint != entry.Fingerprint {
		return nil, errors.Join(migrationintent.ErrStructuralEditorGroupCollision, err)
	}
	raw := &treechangeproto.RawTreeChangeWithId{Id: entry.ChangeID, RawChange: entry.Raw}
	change, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), o.tree.Header()).Unmarshall(raw, true)
	if err != nil {
		return nil, err
	}
	if change.Id != entry.ChangeID || change.Identity == nil ||
		!change.Identity.Equals(o.signKey.GetPublic()) || change.IsSnapshot || change.IsDerived ||
		change.ReadKeyId == "" || change.SnapshotId != o.tree.Header().Id ||
		change.DataType != structural.EditorLifecycleNativeDataType || change.Timestamp != entry.Timestamp ||
		!structuralHistorySameSet(change.PreviousIds, entry.NativeParents) {
		return nil, ErrStructuralEditorGroupRecord
	}
	if err = commitguard.CheckPreparedPayload(ctx, o.tree, o.signKey.GetPublic(), raw, entry.Payload,
		structural.EditorLifecycleNativeDataType, entry.Timestamp); err != nil {
		return nil, err
	}
	charge, err := structuralHistoryPayloadCharge(entry.Payload, request.HistoryLimits.RawChangeBytes)
	if err != nil {
		return nil, err
	}
	if len(entry.Raw)+len(entry.Payload)+charge > request.HistoryLimits.TotalBytes {
		return nil, ErrStructuralHistoryBound
	}
	decoded, err := NewCodec().Decode(entry.Payload)
	if err != nil {
		return nil, err
	}
	decoded.SpaceId, decoded.ObjectId, decoded.ChangeId = o.spaceId, o.tree.Id(), change.Id
	decoded.Creator, decoded.ACLHeadId = change.Identity.Account(), change.AclHeadId
	decoded.PrevIds = append([]string(nil), change.PreviousIds...)
	decoded.Timestamp = change.Timestamp
	scope := structural.Scope{SpaceID: o.spaceId, ObjectID: o.tree.Id(), Dataset: "editor_blocks"}
	if _, err = structural.ValidatePreparedEditorLifecycleNativeChange(scope, entry.EpochCID,
		change.DataType, decoded, request.Limits); err != nil {
		return nil, err
	}
	ids, err := crdt.ResolveRecordIds(decoded)
	if err != nil {
		return nil, err
	}
	return &structuralEditorPreparedNative{
		node: structural.NativeCausalNode{
			ChangeID: change.Id, Creator: change.Identity.Account(), ACLHeadID: change.AclHeadId,
			DataType: change.DataType, RawSHA256: entry.RawSHA256, PayloadSHA256: entry.PayloadSHA256,
			Parents: append([]string(nil), change.PreviousIds...), Editor: &decoded,
		},
		recordIDs: append([]string(nil), ids...),
	}, nil
}

// Reproduce the capture's existing raw/plain/Codec charge for the exact future
// history, including the candidate, before reservation or append. This closes
// the case where a valid last group would exceed the next complete capture.
// These are logical byte bounds, not a measured allocator/RSS guarantee.
func structuralEditorGroupFutureHistoryFits(epoch *structuralVerifiedEditorEpoch,
	entry *migrationintent.PreparedStructuralEditorGroup, native *structuralEditorPreparedNative,
	limits StructuralHistoryLimits) error {
	if !limits.valid() || epoch == nil || epoch.prefix == nil || epoch.seed == nil || epoch.seed.cells == nil ||
		entry == nil || native == nil {
		return ErrStructuralHistoryBound
	}
	history := epoch.prefix.history
	if len(history.Records) == 0 || len(history.Records) >= limits.Nodes {
		return ErrStructuralHistoryBound
	}
	total := 0
	charge := func(raw, plain []byte, node structural.NativeCausalNode, root bool) error {
		if len(raw) == 0 || len(raw) > limits.RawChangeBytes ||
			len(node.Parents) > limits.Parents {
			return ErrStructuralHistoryBound
		}
		used := len(raw)
		if !root {
			codecBytes, err := structuralHistoryPayloadCharge(plain, limits.RawChangeBytes)
			if err != nil {
				return err
			}
			used += len(plain) + codecBytes + len(node.ChangeID) + len(node.ACLHeadID) + len(node.DataType) + 512
			for _, parent := range node.Parents {
				used += len(parent) + 32
			}
		}
		if used > limits.TotalBytes-total {
			return ErrStructuralHistoryBound
		}
		total += used
		return nil
	}
	for _, record := range history.Records {
		if record.Node.ChangeID == entry.ChangeID {
			return ErrStructuralEditorGroupRecord
		}
		if err := charge(record.Raw, record.Decrypted, record.Node, record.Root); err != nil {
			return err
		}
	}
	if err := charge(entry.Raw, entry.Payload, native.node, false); err != nil {
		return err
	}
	// Capture also charges its canonical causal digest. Both the seed-prefix
	// and epoch capture run after append, with different covered ID vectors.
	// The candidate follows every current head, hence is last in causal order.
	nodes := make([]structural.NativeCausalNode, 0, len(history.Records)+1)
	for _, record := range history.Records {
		node := record.Node
		node.Editor = nil
		nodes = append(nodes, node)
	}
	node := native.node
	node.Editor = nil
	nodes = append(nodes, node)
	for _, covered := range []struct {
		activation string
		ancestors  []string
	}{
		{history.Activation, history.Ancestors},
		{epoch.epochCID, epoch.seed.cells.checkpoint.Ancestors},
	} {
		input := struct {
			Scope               structural.Scope
			Activation          string
			Ancestors, Frontier []string
			Nodes               []structural.NativeCausalNode
		}{history.Scope, covered.activation, covered.ancestors, []string{entry.ChangeID}, nodes}
		body, err := json.Marshal(input)
		if err != nil {
			return err
		}
		if len(body) > limits.TotalBytes-total {
			return ErrStructuralHistoryBound
		}
	}
	return nil
}

type structuralEditorGroupCurrent struct {
	epoch    *structuralVerifiedEditorEpoch
	position crdt.StructuralProjectionPosition
}

// A private cache hash is only compared AFTER recapturing the complete signed
// native frontier, redoing the fixed semantic fold, and exact whole-batch
// publication/readback. The supplied hash does not make that cache authority.
func (o *Object) structuralEditorGroupCurrentLocked(ctx context.Context,
	tree objecttree.ObjectTree, request StructuralEditorGroupRequest) (*structuralEditorGroupCurrent, error) {
	if err := o.GuardReadyLocked(ctx); err != nil {
		return nil, err
	}
	if o.applyGap || o.replaying || !o.structuralReplayOwnsTreeLocked(tree) {
		return nil, ErrStructuralLegacyUnsettled
	}
	epoch, err := o.verifyStructuralEditorEpochAtTreeLocked(ctx, tree, request.EpochCID,
		request.HistoryLimits, request.SeedLimits, request.Limits)
	if err != nil {
		return nil, err
	}
	if epoch.manifest.Scope.SpaceID != request.Binding.SpaceID ||
		epoch.manifest.Scope.ObjectID != request.Binding.ObjectID ||
		epoch.manifest.SeedActivationCID != request.SeedActivationCID ||
		epoch.manifest.SeedSHA256 != request.ExpectedSeedSHA256 ||
		!structuralHistorySameSet(epoch.prefix.history.Frontier, request.ExpectedNativeParents) {
		return nil, ErrStructuralEditorGroupChanged
	}
	data, batch, err := structuralEditorVerifiedBatch(epoch, request.SeedLimits, request.Limits)
	if err != nil {
		return nil, err
	}
	if !data.fold.Checked.FinalStateAccepted || data.materialization == nil {
		return nil, ErrStructuralEditorViewUnavailable
	}
	position := o.ctrl.StructuralProjectionPosition()
	snapshot, err := o.structuralEditorRefreshLocked(ctx, batch, position)
	if err != nil {
		return nil, err
	}
	if snapshot.SHA256 != request.ExpectedProjectionSHA256 ||
		o.ctrl.StructuralProjectionPosition() != position ||
		!structuralHistorySameSet(tree.Heads(), request.ExpectedNativeParents) {
		return nil, ErrStructuralEditorGroupChanged
	}
	if err = ctx.Err(); err != nil {
		return nil, err
	}
	return &structuralEditorGroupCurrent{epoch: epoch, position: position}, nil
}

// Validate the actual FIRST reserved envelope as one whole new causal group.
// The separate DATA preflight accepts an unpositioned candidate explicitly;
// no synthetic OrderId/AddSeq and no caller-supplied validator are used.
func structuralEditorGroupPreflight(current *structuralEditorGroupCurrent,
	entry *migrationintent.PreparedStructuralEditorGroup, native *structuralEditorPreparedNative,
	request StructuralEditorGroupRequest) error {
	if current == nil || current.epoch == nil || current.epoch.seed == nil ||
		current.epoch.seed.cells == nil || entry == nil || native == nil {
		return ErrStructuralEditorGroupRecord
	}
	epoch := current.epoch
	if err := structuralEditorGroupFutureHistoryFits(epoch, entry, native,
		request.HistoryLimits); err != nil {
		return err
	}
	validate := func(view structural.NativeStateView) error {
		materialized, err := structuralMaterializeEditorData(epoch.seed, view.Rows,
			request.SeedLimits, request.Limits)
		if err != nil {
			return err
		}
		return structuralEditorLifecycleBindingAgreement(view, materialized, request.Limits)
	}
	fold, _, err := structural.BuildPreparedEditorLifecycleProjectionBatch(
		structural.EditorLifecycleCheckpoint{Version: structural.EditorLifecycleDataVersion,
			Base: epoch.seed.cells.checkpoint},
		epoch.nodes, epoch.prefix.history.Frontier, native.node, request.Limits, validate)
	if err != nil {
		return err
	}
	matched := 0
	var outcome structural.Outcome
	for _, row := range fold.Checked.Projection.Outcomes {
		if row.ChangeID == entry.ChangeID {
			matched++
			outcome = row
		}
	}
	if matched != 1 {
		return ErrStructuralEditorGroupRecord
	}
	if outcome.Status != structural.Applied || outcome.Code != "" {
		return &StructuralEditorGroupConflict{ChangeID: entry.ChangeID, Status: outcome.Status, Code: outcome.Code}
	}
	if !fold.Checked.FinalStateAccepted {
		return ErrStructuralEditorViewUnavailable
	}
	return nil
}

func (o *Object) structuralEditorGroupFenceLocked(ctx context.Context, tree objecttree.ObjectTree,
	journal *migrationintent.Store, request StructuralEditorGroupRequest,
	position crdt.StructuralProjectionPosition) error {
	if err := o.structuralEditorGroupOwnerLocked(ctx, tree, journal, request.Binding); err != nil {
		return err
	}
	if o.applyGap || o.replaying || o.ctrl.StructuralProjectionPosition() != position ||
		!structuralHistorySameSet(tree.Heads(), request.ExpectedNativeParents) {
		return ErrStructuralEditorGroupChanged
	}
	return nil
}

// PrepareStructuralEditorGroup signs and durably reserves one exact envelope;
// it never appends a native record. A retry uses the first journal envelope and
// reruns the fixed complete-window preflight with that envelope's actual CID.
func (o *Object) PrepareStructuralEditorGroup(ctx context.Context, journal *migrationintent.Store,
	request StructuralEditorGroupRequest) (*StructuralEditorGroupReceipt, error) {
	if ctx == nil || o == nil || o.tree == nil {
		return nil, ErrStructuralEditorGroupRecord
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	request, payload, err := structuralEditorGroupOwnIntent(request)
	if err != nil {
		return nil, err
	}
	tree := o.tree
	tree.Lock()
	defer tree.Unlock()
	if err = o.structuralEditorGroupOwnerLocked(ctx, tree, journal, request.Binding); err != nil {
		return nil, err
	}
	entry, err := journal.LoadStructuralEditorGroup(ctx, request.Binding)
	if err == nil {
		native, err := o.structuralEditorGroupVerifyPreparedLocked(ctx, journal, entry, request, payload)
		if err != nil {
			return nil, err
		}
		if err = journal.EnsureDurable(ctx); err != nil {
			return nil, err
		}
		if err = o.structuralEditorGroupOwnerLocked(ctx, tree, journal, request.Binding); err != nil {
			return nil, err
		}
		found, err := o.structuralEditorGroupStoredLocked(ctx, entry)
		if err != nil {
			return nil, err
		}
		if found {
			return o.structuralEditorGroupFinalReceiptLocked(ctx, tree, journal, entry, native.recordIDs,
				"stored-awaiting-current-read", true, false)
		}
		if !structuralHistorySameSet(entry.NativeParents, tree.Heads()) {
			return o.structuralEditorGroupFinalReceiptLocked(ctx, tree, journal, entry, native.recordIDs,
				"obsolete", false, false)
		}
		current, err := o.structuralEditorGroupCurrentLocked(ctx, tree, request)
		if err != nil {
			return nil, err
		}
		if err = structuralEditorGroupPreflight(current, entry, native, request); err != nil {
			return nil, err
		}
		if _, _, err = commitguard.PreparedContext(ctx, tree, o.signKey.GetPublic(),
			&treechangeproto.RawTreeChangeWithId{Id: entry.ChangeID, RawChange: entry.Raw}); err != nil {
			return nil, err
		}
		if err = o.structuralEditorGroupFenceLocked(ctx, tree, journal, request, current.position); err != nil {
			return nil, err
		}
		return o.structuralEditorGroupFinalReceiptLocked(ctx, tree, journal, entry, native.recordIDs,
			"prepared", false, true)
	}
	if !errors.Is(err, migrationintent.ErrNotFound) {
		return nil, err
	}
	current, err := o.structuralEditorGroupCurrentLocked(ctx, tree, request)
	if err != nil {
		return nil, err
	}
	if err = o.structuralEditorGroupFenceLocked(ctx, tree, journal, request, current.position); err != nil {
		return nil, err
	}
	timestamp := ts(0)
	raw, err := tree.PrepareChange(objecttree.SignableChangeContent{
		Data: payload, Key: o.signKey, ShouldBeEncrypted: true,
		DataType: structural.EditorLifecycleNativeDataType, Timestamp: timestamp,
	})
	if err != nil {
		return nil, err
	}
	if raw == nil || !structuralHistoryID(raw.Id) || len(raw.RawChange) == 0 ||
		len(raw.RawChange) > migrationintent.StructuralEditorGroupRawBytes ||
		len(raw.RawChange) > request.HistoryLimits.RawChangeBytes {
		return nil, ErrStructuralHistoryBound
	}
	entry = &migrationintent.PreparedStructuralEditorGroup{
		Contract: migrationintent.StructuralEditorGroupJournalContract,
		Grammar:  structural.EditorLifecycleDataVersion, Binding: request.Binding,
		EpochCID: request.EpochCID, SeedActivationCID: request.SeedActivationCID,
		SeedSHA256: request.ExpectedSeedSHA256, ExpectedProjectionSHA256: request.ExpectedProjectionSHA256,
		NativeParents: append([]string(nil), request.ExpectedNativeParents...),
		ChangeID:      raw.Id, Raw: bytes.Clone(raw.RawChange), RawSHA256: migrationintent.Digest(raw.RawChange),
		Payload: bytes.Clone(payload), PayloadSHA256: migrationintent.Digest(payload), Timestamp: timestamp,
	}
	entry.Fingerprint, err = journal.StructuralEditorGroupFingerprint(entry.Binding, entry.EpochCID,
		entry.SeedActivationCID, entry.SeedSHA256, entry.ExpectedProjectionSHA256, entry.NativeParents, entry.Payload)
	if err != nil {
		return nil, err
	}
	native, err := o.structuralEditorGroupVerifyPreparedLocked(ctx, journal, entry, request, payload)
	if err != nil {
		return nil, err
	}
	if err = structuralEditorGroupPreflight(current, entry, native, request); err != nil {
		return nil, err
	}
	entry, err = journal.ReserveStructuralEditorGroup(ctx, entry)
	if err != nil {
		return nil, err
	}
	if err = o.structuralEditorGroupFenceLocked(ctx, tree, journal, request, current.position); err != nil {
		return nil, err
	}
	// Reserve may return an earlier envelope for this immutable operation.
	// Rejoin and preflight that FIRST actual CID, never the discarded proposal.
	native, err = o.structuralEditorGroupVerifyPreparedLocked(ctx, journal, entry, request, payload)
	if err != nil {
		return nil, err
	}
	if err = structuralEditorGroupPreflight(current, entry, native, request); err != nil {
		return nil, err
	}
	if _, _, err = commitguard.PreparedContext(ctx, tree, o.signKey.GetPublic(),
		&treechangeproto.RawTreeChangeWithId{Id: entry.ChangeID, RawChange: entry.Raw}); err != nil {
		return nil, err
	}
	if err = o.structuralEditorGroupFenceLocked(ctx, tree, journal, request, current.position); err != nil {
		return nil, err
	}
	return o.structuralEditorGroupFinalReceiptLocked(ctx, tree, journal, entry, native.recordIDs,
		"prepared", false, true)
}

// CommitStructuralEditorGroup appends at most one FIRST reserved native
// envelope. Its receipt is record-only; current read/replay independently
// determines whether the group still applies after concurrent delivery.
func (o *Object) CommitStructuralEditorGroup(ctx context.Context, journal *migrationintent.Store,
	request StructuralEditorGroupRequest) (*StructuralEditorGroupReceipt, error) {
	if ctx == nil || o == nil || o.tree == nil {
		return nil, ErrStructuralEditorGroupRecord
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	request, payload, err := structuralEditorGroupOwnIntent(request)
	if err != nil {
		return nil, err
	}
	tree := o.tree
	tree.Lock()
	defer tree.Unlock()
	if err = o.structuralEditorGroupOwnerLocked(ctx, tree, journal, request.Binding); err != nil {
		return nil, err
	}
	entry, err := journal.LoadStructuralEditorGroup(ctx, request.Binding)
	if err != nil {
		return nil, err
	}
	native, err := o.structuralEditorGroupVerifyPreparedLocked(ctx, journal, entry, request, payload)
	if err != nil {
		return nil, err
	}
	found, err := o.structuralEditorGroupStoredLocked(ctx, entry)
	if err != nil {
		return nil, err
	}
	if found {
		return o.structuralEditorGroupFinalReceiptLocked(ctx, tree, journal, entry, native.recordIDs,
			"stored-awaiting-current-read", true, false)
	}
	if !structuralHistorySameSet(entry.NativeParents, tree.Heads()) {
		receipt, observeErr := o.structuralEditorGroupFinalReceiptLocked(ctx, tree, journal, entry, native.recordIDs,
			"obsolete", false, false)
		if observeErr != nil {
			return receipt, observeErr
		}
		return receipt, migrationintent.ErrObsolete
	}
	current, err := o.structuralEditorGroupCurrentLocked(ctx, tree, request)
	if err != nil {
		return nil, err
	}
	if err = structuralEditorGroupPreflight(current, entry, native, request); err != nil {
		return nil, err
	}
	if err = journal.EnsureDurable(ctx); err != nil {
		return nil, err
	}
	if err = o.structuralEditorGroupFenceLocked(ctx, tree, journal, request, current.position); err != nil {
		return nil, err
	}
	raw := &treechangeproto.RawTreeChangeWithId{Id: entry.ChangeID, RawChange: bytes.Clone(entry.Raw)}
	appendCtx, _, err := commitguard.PreparedContext(ctx, tree, o.signKey.GetPublic(), raw)
	if err != nil {
		return nil, err
	}
	if err = o.structuralEditorGroupFenceLocked(ctx, tree, journal, request, current.position); err != nil {
		return nil, err
	}
	_, err = tree.AddRawChanges(appendCtx, objecttree.RawChangesPayload{
		NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw},
	})
	// Even a successful record append is not a synchronous projection claim.
	// The actual next native read/replay must acknowledge and rebuild it.
	o.setApplyGap(true)
	if err != nil {
		return structuralEditorGroupReceipt(entry, native.recordIDs, "outcome-pending", false, true, true),
			errors.Join(ErrStructuralEditorGroupPending, err)
	}
	if err = o.structuralEditorGroupOwnerLocked(ctx, tree, journal, request.Binding); err != nil {
		return structuralEditorGroupReceipt(entry, native.recordIDs, "outcome-pending", false, false, true),
			errors.Join(ErrStructuralEditorGroupPending, err)
	}
	found, err = o.structuralEditorGroupStoredLocked(ctx, entry)
	if err != nil || !found {
		return structuralEditorGroupReceipt(entry, native.recordIDs, "outcome-pending", false, true, true),
			errors.Join(ErrStructuralEditorGroupPending, err)
	}
	return o.structuralEditorGroupFinalReceiptLocked(ctx, tree, journal, entry, native.recordIDs,
		"stored-awaiting-current-read", true, true)
}

// Status reconciles only this current private journal/author/operation. Cold
// and remote read-only replay does not call it or require that private Store.
// An unappended prepared status repeats native and whole-state admission.
func (o *Object) StructuralEditorGroupStatus(ctx context.Context, journal *migrationintent.Store,
	request StructuralEditorGroupRequest) (*StructuralEditorGroupReceipt, error) {
	if ctx == nil || o == nil || o.tree == nil {
		return nil, ErrStructuralEditorGroupRecord
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	request, payload, err := structuralEditorGroupOwnIntent(request)
	if err != nil {
		return nil, err
	}
	tree := o.tree
	tree.Lock()
	defer tree.Unlock()
	if err = o.structuralEditorGroupOwnerLocked(ctx, tree, journal, request.Binding); err != nil {
		return nil, err
	}
	entry, err := journal.LoadStructuralEditorGroup(ctx, request.Binding)
	if err != nil {
		return nil, err
	}
	native, err := o.structuralEditorGroupVerifyPreparedLocked(ctx, journal, entry, request, payload)
	if err != nil {
		return nil, err
	}
	// A logically committed row from a failed earlier checkpoint is not yet
	// a prepared status. Repeat the real full barrier before any receipt.
	if err = journal.EnsureDurable(ctx); err != nil {
		return nil, err
	}
	if err = o.structuralEditorGroupOwnerLocked(ctx, tree, journal, request.Binding); err != nil {
		return nil, err
	}
	found, err := o.structuralEditorGroupStoredLocked(ctx, entry)
	if err != nil {
		return nil, err
	}
	if found {
		return o.structuralEditorGroupFinalReceiptLocked(ctx, tree, journal, entry, native.recordIDs,
			"stored-awaiting-current-read", true, false)
	}
	if !structuralHistorySameSet(entry.NativeParents, tree.Heads()) {
		return o.structuralEditorGroupFinalReceiptLocked(ctx, tree, journal, entry, native.recordIDs,
			"obsolete", false, false)
	}
	current, err := o.structuralEditorGroupCurrentLocked(ctx, tree, request)
	if err != nil {
		return nil, err
	}
	if err = structuralEditorGroupPreflight(current, entry, native, request); err != nil {
		return nil, err
	}
	if _, _, err = commitguard.PreparedContext(ctx, tree, o.signKey.GetPublic(),
		&treechangeproto.RawTreeChangeWithId{Id: entry.ChangeID, RawChange: entry.Raw}); err != nil {
		return nil, err
	}
	if err = o.structuralEditorGroupFenceLocked(ctx, tree, journal, request, current.position); err != nil {
		return nil, err
	}
	return o.structuralEditorGroupFinalReceiptLocked(ctx, tree, journal, entry, native.recordIDs,
		"prepared", false, true)
}
