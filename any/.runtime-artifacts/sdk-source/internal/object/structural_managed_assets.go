package object

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"reflect"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
)

var ErrStructuralManagedAsset = errors.New("object: structural managed asset refused")

func structuralAssetCanonical(value any) ([]byte, error) {
	raw, err := json.Marshal(value)
	if err != nil || len(raw) > migrationintent.StructuralEditorRichIntentBytes {
		return nil, ErrStructuralManagedAsset
	}
	var data any
	d := json.NewDecoder(bytes.NewReader(raw))
	d.UseNumber()
	if d.Decode(&data) != nil {
		return nil, ErrStructuralManagedAsset
	}
	return json.Marshal(data)
}
func structuralAssetParents(parents []string) bool {
	if len(parents) == 0 || len(parents) > 32 {
		return false
	}
	for i, id := range parents {
		if !structuralHistoryID(id) || (i > 0 && parents[i-1] >= id) {
			return false
		}
	}
	return true
}
func OwnStructuralManagedAssetCapture(in space.StructuralManagedAssetAppendCapture) (space.StructuralManagedAssetAppendCapture, error) {
	if in.Contract != space.StructuralManagedAssetAppendContract || !structuralHistoryID(in.ObjectID) || !structuralHistoryID(in.EpochCID) || !migrationintent.ValidID(in.OperationID) || !migrationintent.ValidID(in.ExpectedProjectionSHA256) || !structuralAssetParents(in.ExpectedNativeParents) || in.Upload.Validate() != nil || in.Upload.IfVersion != in.ExpectedProjectionSHA256 {
		return space.StructuralManagedAssetAppendCapture{}, ErrStructuralManagedAsset
	}
	in.ExpectedNativeParents = append([]string(nil), in.ExpectedNativeParents...)
	return in, nil
}
func OwnStructuralManagedAssetInput(in space.StructuralManagedAssetAppendInput) (space.StructuralManagedAssetAppendInput, []byte, error) {
	b := in.Binding
	if in.Contract != space.StructuralManagedAssetAppendContract || !migrationintent.ValidID(b.StoreID) || !migrationintent.ValidID(b.OperationID) || !structuralHistoryID(b.AccountID) || !structuralHistoryID(b.SpaceID) || !structuralHistoryID(b.ObjectID) || !structuralHistoryID(in.EpochCID) || !structuralHistoryID(in.SeedActivationCID) || in.EpochCID == in.SeedActivationCID || in.EpochCID == b.ObjectID || in.SeedActivationCID == b.ObjectID || !migrationintent.ValidID(in.ExpectedSeedSHA256) || !migrationintent.ValidID(in.ExpectedProjectionSHA256) || !structuralAssetParents(in.ExpectedNativeParents) || in.Upload.Validate() != nil || in.Upload.IfVersion != in.ExpectedProjectionSHA256 || in.AssetID != managedAssetID(b.AccountID, b.SpaceID, b.ObjectID, in.Upload.MutationID) {
		return space.StructuralManagedAssetAppendInput{}, nil, ErrStructuralManagedAsset
	}
	in.ExpectedNativeParents = append([]string(nil), in.ExpectedNativeParents...)
	raw, err := structuralAssetCanonical(in)
	return in, raw, err
}
func structuralAssetInputIntent(raw []byte) (space.StructuralManagedAssetAppendInput, error) {
	var in space.StructuralManagedAssetAppendInput
	if len(raw) == 0 || len(raw) > migrationintent.StructuralEditorRichIntentBytes || json.Unmarshal(raw, &in) != nil {
		return in, ErrStructuralManagedAsset
	}
	owned, canonical, err := OwnStructuralManagedAssetInput(in)
	if err != nil || !bytes.Equal(canonical, raw) {
		return in, ErrStructuralManagedAsset
	}
	return owned, nil
}
func structuralAssetMetadata(ref space.ManagedAssetReference) structural.ManagedAssetMetadata {
	return structural.ManagedAssetMetadata{FileID: ref.FileID, ObjectID: ref.ObjectID, Name: ref.Name, Mime: ref.Mime, Size: ref.Size, SHA256: ref.SHA256}
}
func structuralAssetExpectedRecord(in space.StructuralManagedAssetAppendInput) managedAssetRecord {
	return managedAssetRecord{Ref: space.ManagedAssetReference{FileID: in.AssetID, ObjectID: in.Binding.ObjectID, Name: in.Upload.Name, Mime: in.Upload.Mime, Size: in.Upload.Size, SHA256: in.Upload.SHA256}, MutationID: in.Upload.MutationID, AccountID: in.Binding.AccountID, SpaceID: in.Binding.SpaceID, EditorVersion: in.Upload.IfVersion}
}

// The same original managedAssetRecord, anyenc pair and BeforeCreate parser as
// legacy attach. The old attach/fence is not invoked or relaxed by this encoder.
func StructuralManagedAssetPayload(in space.StructuralManagedAssetAppendInput, data []byte) ([]byte, error) {
	owned, _, err := OwnStructuralManagedAssetInput(in)
	if err != nil {
		return nil, err
	}
	if owned.Upload.ValidateContent(data) != nil {
		return nil, ErrStructuralManagedAsset
	}
	record := structuralAssetExpectedRecord(owned)
	metadata, err := json.Marshal(record)
	if err != nil {
		return nil, err
	}
	arena := &anyenc.Arena{}
	value := arena.NewObject()
	value.Set(managedAssetField, arena.NewStringBytes(metadata))
	value.Set(managedAssetContentField, arena.NewBinary(data))
	ch := crdt.Change{Dataset: commitguard.ManagedAssetDataset, DataVersion: managedAssetVersion, Records: []crdt.RecordChange{{Id: owned.AssetID, Upsert: true, Ops: []crdt.Op{{Type: crdt.OpSet, Payload: value}}}}}
	ch.SpaceId, ch.ObjectId, ch.Creator = owned.Binding.SpaceID, owned.Binding.ObjectID, owned.Binding.AccountID
	if _, err = structuralAssetParseChange(ch); err != nil {
		return nil, err
	}
	return NewCodec().Encode(&ch)
}

// Original immutable parser, not a second blob format or source decoder.
func structuralAssetParseChange(ch crdt.Change) (managedAssetRecord, error) {
	if ch.Dataset != commitguard.ManagedAssetDataset || ch.DataVersion != managedAssetVersion || ch.Local || ch.Injected || len(ch.Records) != 1 {
		return managedAssetRecord{}, ErrStructuralManagedAsset
	}
	if err := (managedAssetHandler{}).BeforeCreate(&crdt.ChangeCtx{Change: &ch}, &ch.Records[0], nil); err != nil {
		return managedAssetRecord{}, err
	}
	op := ch.Records[0].Ops[0]
	return parseManagedAsset(op.Payload.GetStringBytes(managedAssetField), op.Payload.Get(managedAssetContentField), ch.Records[0].Id, ch.SpaceId, ch.ObjectId, ch.Creator, true)
}
func structuralAssetPayloadMatches(input space.StructuralManagedAssetAppendInput, payload []byte) (managedAssetRecord, error) {
	if len(payload) == 0 || len(payload) > migrationintent.StructuralEditorGroupPayloadBytes {
		return managedAssetRecord{}, ErrStructuralHistoryBound
	}
	if _, err := structuralHistoryPayloadCharge(payload, DefaultStructuralHistoryLimits().RawChangeBytes); err != nil {
		return managedAssetRecord{}, err
	}
	ch, err := NewCodec().Decode(payload)
	if err != nil {
		return managedAssetRecord{}, err
	}
	ch.SpaceId, ch.ObjectId, ch.Creator = input.Binding.SpaceID, input.Binding.ObjectID, input.Binding.AccountID
	record, err := structuralAssetParseChange(ch)
	if err != nil {
		return managedAssetRecord{}, err
	}
	expected := structuralAssetExpectedRecord(input)
	if record.Ref != expected.Ref || record.MutationID != expected.MutationID || record.AccountID != expected.AccountID || record.SpaceID != expected.SpaceID || record.EditorVersion != expected.EditorVersion {
		return managedAssetRecord{}, migrationintent.ErrStructuralEditorGroupCollision
	}
	return record, nil
}
func OwnStructuralManagedAssetGroupRequest(in space.StructuralManagedAssetAppendInput, payload []byte) (StructuralEditorGroupRequest, error) {
	owned, intent, err := OwnStructuralManagedAssetInput(in)
	if err != nil {
		return StructuralEditorGroupRequest{}, err
	}
	if _, err = structuralAssetPayloadMatches(owned, payload); err != nil {
		return StructuralEditorGroupRequest{}, err
	}
	b := owned.Binding
	return StructuralEditorGroupRequest{grammar: structuralManagedAssetAppend, richIntent: intent, assetPayload: bytes.Clone(payload), Binding: migrationintent.StructuralEditorGroupBinding{StoreID: b.StoreID, AccountID: b.AccountID, SpaceID: b.SpaceID, ObjectID: b.ObjectID, OperationID: b.OperationID}, EpochCID: owned.EpochCID, SeedActivationCID: owned.SeedActivationCID, ExpectedSeedSHA256: owned.ExpectedSeedSHA256, ExpectedProjectionSHA256: owned.ExpectedProjectionSHA256, ExpectedNativeParents: owned.ExpectedNativeParents, HistoryLimits: DefaultStructuralHistoryLimits(), SeedLimits: crdt.DefaultStructuralSeedLimits(), Limits: structural.DefaultLimits()}, nil
}
func structuralManagedAssetOrGroupPayload(request StructuralEditorGroupRequest) ([]byte, error) {
	if request.grammar == structuralRelationValueGroup { return structuralRelationRequestPayload(request) }
	if request.relation != nil { return nil, ErrStructuralEditorGroupRecord }
	if request.grammar == structuralManagedAssetAppend {
		in, err := structuralAssetInputIntent(request.richIntent)
		if err != nil {
			return nil, err
		}
		b := request.Binding
		if in.Binding.StoreID != b.StoreID || in.Binding.AccountID != b.AccountID || in.Binding.SpaceID != b.SpaceID || in.Binding.ObjectID != b.ObjectID || in.Binding.OperationID != b.OperationID || in.EpochCID != request.EpochCID || in.SeedActivationCID != request.SeedActivationCID || in.ExpectedSeedSHA256 != request.ExpectedSeedSHA256 || in.ExpectedProjectionSHA256 != request.ExpectedProjectionSHA256 || !structuralHistorySameSet(in.ExpectedNativeParents, request.ExpectedNativeParents) || request.quote != nil || !reflect.DeepEqual(request.Group, structural.Group{}) {
			return nil, ErrStructuralManagedAsset
		}
		if _, err = structuralAssetPayloadMatches(in, request.assetPayload); err != nil {
			return nil, err
		}
		return bytes.Clone(request.assetPayload), nil
	}
	if len(request.assetPayload) != 0 {
		return nil, ErrStructuralEditorGroupRecord
	}
	records, err := structuralEditorGroupEncodeIntent(request)
	if err != nil {
		return nil, err
	}
	return NewCodec().Encode(&crdt.Change{Dataset: "editor_blocks", DataVersion: request.grammar.dataVersion(), Records: records})
}

type StructuralManagedAssetSource struct {
	Window  *TorahQuoteAssociationRead
	AssetID string
}

func (o *Object) CaptureStructuralManagedAssetSource(ctx context.Context, in space.StructuralManagedAssetAppendCapture) (*StructuralManagedAssetSource, error) {
	owned, err := OwnStructuralManagedAssetCapture(in)
	if err != nil {
		return nil, err
	}
	if ctx == nil || o == nil || o.tree == nil || o.signKey == nil || o.tree.Id() != owned.ObjectID {
		return nil, ErrStructuralManagedAsset
	}
	tree := o.tree
	tree.Lock()
	defer tree.Unlock()
	if err = commitguard.CheckCurrentWrite(ctx, tree, o.signKey.GetPublic()); err != nil {
		return nil, err
	}
	captured, err := o.readTorahQuoteContextLocked(ctx, tree, owned.EpochCID, DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	if err != nil {
		return nil, err
	}
	if captured.window.Editor.ProjectionSHA256 != owned.ExpectedProjectionSHA256 || !structuralHistorySameSet(captured.window.Editor.NativeFrontier, owned.ExpectedNativeParents) {
		return nil, ErrStructuralEditorGroupChanged
	}
	id := managedAssetID(o.signKey.GetPublic().Account(), o.spaceId, tree.Id(), owned.Upload.MutationID)
	if _, found, err := structuralAssetFromHistory(captured.epoch.prefix.history, id); err != nil {
		return nil, err
	} else if found {
		return nil, space.ErrManagedAssetConflict
	}
	if err = commitguard.CheckCurrentWrite(ctx, tree, o.signKey.GetPublic()); err != nil {
		return nil, err
	}
	return &StructuralManagedAssetSource{Window: captured.window, AssetID: id}, nil
}
func structuralManagedAssetVerifyNative(entry *migrationintent.PreparedStructuralEditorGroup, request StructuralEditorGroupRequest, ch crdt.Change, author, aclHead string) (*structuralEditorPreparedNative, error) {
	in, err := structuralAssetInputIntent(entry.Intent)
	if err != nil {
		return nil, err
	}
	record, err := structuralAssetParseChange(ch)
	if err != nil {
		return nil, err
	}
	expected, err := structuralAssetPayloadMatches(in, entry.Payload)
	if err != nil {
		return nil, err
	}
	if author != request.Binding.AccountID || record.Ref != expected.Ref || !bytes.Equal(record.Data, expected.Data) {
		return nil, ErrStructuralManagedAsset
	}
	raw, err := json.Marshal(entry)
	if err != nil || len(raw) > migrationintent.StructuralEditorGroupEntryBytes {
		return nil, ErrStructuralHistoryBound
	}
	observed := structural.ManagedAssetRecord{Contract: structural.ManagedAssetRecordContract, AccountID: author, SpaceID: request.Binding.SpaceID, ObjectID: request.Binding.ObjectID, ChangeID: entry.ChangeID, RawSHA256: entry.RawSHA256, PayloadSHA256: entry.PayloadSHA256, NativeDataType: commitguard.ManagedAssetDataset, NativeDataVersion: managedAssetVersion, Asset: structuralAssetMetadata(record.Ref)}
	proof := &space.StructuralManagedAssetAppendRecord{Contract: space.StructuralManagedAssetAppendRecordContract, Binding: in.Binding, EpochCID: entry.EpochCID, SeedActivationCID: entry.SeedActivationCID, SeedSHA256: entry.SeedSHA256, ExpectedProjectionSHA256: entry.ExpectedProjectionSHA256, NativeParents: append([]string(nil), entry.NativeParents...), IntentSHA256: migrationintent.Digest(entry.Intent), AssetRecord: observed, Preflight: space.StructuralManagedAssetPreflight{Contract: space.StructuralManagedAssetPreflightContract, SignedEnvelopeBytes: len(entry.Raw), EncodedPayloadBytes: len(entry.Payload), DecodedPayloadWithinBound: true, FutureHistoryWithinBound: true, JournalEntryWithinBound: true, MaximumUploadBytes: space.ManagedAssetMaximumBytes, MaximumEnvelopeBytes: migrationintent.StructuralEditorGroupRawBytes, MaximumDecodedPayloadBytes: DefaultStructuralHistoryLimits().RawChangeBytes, MaximumHistoryLogicalBytes: DefaultStructuralHistoryLimits().TotalBytes, MaximumJournalEntryBytes: migrationintent.StructuralEditorGroupEntryBytes}}
	return &structuralEditorPreparedNative{assetRecord: proof, node: structural.NativeCausalNode{ChangeID: entry.ChangeID, Creator: author, ACLHeadID: aclHead, DataType: commitguard.ManagedAssetDataset, RawSHA256: entry.RawSHA256, PayloadSHA256: entry.PayloadSHA256, Parents: append([]string(nil), entry.NativeParents...), Editor: nil}, recordIDs: []string{record.Ref.FileID}}, nil
}
func StructuralManagedAssetResult(receipt *StructuralEditorGroupReceipt) (*space.StructuralManagedAssetAppendResult, error) {
	if receipt == nil {
		return nil, nil
	}
	if receipt.assetRecord == nil || receipt.Grammar != managedAssetVersion || receipt.assetRecord.AssetRecord.ChangeID != receipt.ChangeID || receipt.assetRecord.AssetRecord.RawSHA256 != receipt.RawSHA256 || receipt.ProjectionQualified || receipt.CurrentWriterLeaseGranted || receipt.GlobalConflictAcceptanceFinal {
		return nil, ErrStructuralManagedAsset
	}
	return &space.StructuralManagedAssetAppendResult{Contract: space.StructuralManagedAssetAppendContract, Record: receipt.assetRecord, State: receipt.State, NativeRecordObserved: receipt.NativeRecordObserved, AssetContentReadbackVerified: receipt.NativeRecordObserved, CurrentWriterCheckedAtAdmission: receipt.CurrentWriterCheckedAtAdmission, CandidateSemanticsCheckedAtAdmission: receipt.CandidateSemanticsCheckedAtAdmission}, nil
}
func structuralManagedAssetPreflight(current *structuralEditorGroupCurrent, entry *migrationintent.PreparedStructuralEditorGroup, native *structuralEditorPreparedNative, request StructuralEditorGroupRequest) error {
	if current == nil || current.ctx == nil || current.data == nil || native == nil || native.assetRecord == nil || native.node.Editor != nil {
		return ErrStructuralManagedAsset
	}
	if _, found, err := structuralAssetFromHistory(current.epoch.prefix.history, native.assetRecord.AssetRecord.Asset.FileID); err != nil {
		return err
	} else if found {
		return space.ErrManagedAssetConflict
	}
	epoch := current.epoch
	future := *epoch
	future.nodes = append(append([]structural.NativeCausalNode(nil), epoch.nodes...), native.node)
	if err := torahQuoteVerifyInputWindow(current.ctx, &future, request.SeedLimits, request.Limits, native.node.ChangeID); err != nil {
		return err
	}
	validate := func(view structural.NativeStateView) error {
		if err := current.ctx.Err(); err != nil {
			return err
		}
		m, err := structuralMaterializeEditorData(epoch.seed, view.Rows, request.SeedLimits, request.Limits)
		if err != nil {
			return err
		}
		return structuralEditorLifecycleBindingAgreement(view, m, request.Limits)
	}
	fold, err := structural.ProjectTorahQuoteWindow(structural.EditorLifecycleCheckpoint{Version: structural.EditorLifecycleDataVersion, Base: epoch.seed.cells.checkpoint}, future.nodes, []string{entry.ChangeID}, request.Limits, validate)
	if err != nil {
		return err
	}
	if !fold.Editor.Checked.FinalStateAccepted || !reflect.DeepEqual(fold.Editor.Checked.Projection.Rows, current.data.fold.Checked.Projection.Rows) || !reflect.DeepEqual(fold.Effects, current.effects) {
		return ErrStructuralManagedAsset
	}
	return current.ctx.Err()
}
func (o *Object) structuralManagedAssetCheckPayload(ctx context.Context, tree objecttree.ObjectTree, author crypto.PubKey, raw *treechangeproto.RawTreeChangeWithId, payload []byte, timestamp int64) error {
	if tree.ChangeInfo().ChangeType == commitguard.ManagedSourceDocumentChangeType {
		witness, err := o.structuralManagedSourceWitness(ctx, tree)
		if err != nil {
			return err
		}
		return commitguard.CheckManagedSourceStructuralAssetPayload(ctx, tree, author, witness, raw, payload, timestamp)
	}
	return commitguard.CheckManagedStructuralAssetPayload(ctx, tree, author, raw, payload, timestamp)
}
func (o *Object) structuralManagedAssetContext(ctx context.Context, tree objecttree.ObjectTree, author crypto.PubKey, raw *treechangeproto.RawTreeChangeWithId, change *objecttree.Change) (context.Context, *commitguard.Guard, error) {
	if change == nil || change.DataType != commitguard.ManagedAssetDataset || change.Identity == nil {
		return nil, nil, ErrStructuralManagedAsset
	}
	if _, err := structuralHistoryPayloadCharge(change.Data, DefaultStructuralHistoryLimits().RawChangeBytes); err != nil {
		return nil, nil, err
	}
	ch, err := NewCodec().Decode(change.Data)
	if err != nil {
		return nil, nil, err
	}
	ch.SpaceId, ch.ObjectId, ch.Creator = o.spaceId, tree.Id(), change.Identity.Account()
	if _, err = structuralAssetParseChange(ch); err != nil {
		return nil, nil, err
	}
	if tree.ChangeInfo().ChangeType == commitguard.ManagedSourceDocumentChangeType {
		witness, err := o.structuralManagedSourceWitness(ctx, tree)
		if err != nil {
			return nil, nil, err
		}
		return commitguard.ManagedSourceStructuralAssetPreparedContext(ctx, tree, author, witness, raw, change.Data, change.Timestamp)
	}
	return commitguard.ManagedStructuralAssetPreparedContext(ctx, tree, author, raw, change.Data, change.Timestamp)
}
