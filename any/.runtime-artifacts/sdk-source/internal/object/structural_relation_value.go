package object

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"reflect"
	"sort"
	"strings"
	"unicode/utf8"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/properties"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync-sdk/space"
)

var ErrStructuralRelationValue = errors.New("object: structural relation value refused")

// The SDK's original route/schema/definition reader runs only while its
// original ordered native locks are held. The callback performs no tree loads.
type StructuralRelationDefinitionResolver func() (space.PropertyDef, string, error)

type structuralRelationDefinitionView interface {
	StructuralRelationDefinitionKind(string) (string, bool, error)
	PreparedHeads() map[string][]string
}

// A null Items is eligible only for an actual dynamic definition proven by
// the original locked native owner-kind resolver. Registered definitions keep
// their required string Items. This flag is never accepted from wire DATA.
func structuralRelationItemsSupported(items *space.PropertyDef, dynamicDefinition bool) bool {
	return (items != nil && items.Kind == space.PropertyKindString) || (items == nil && dynamicDefinition)
}

type structuralRelationAdmission struct {
	input   space.StructuralRelationValueInput
	payload []byte
	// Private lifetime marker set only by withStructuralRelationValue while
	// the original lockLocalWrite unlock is deferred in that same stack.
	locked bool
}

func structuralRelationName(s string) bool {
	return len(s) > 0 && len(s) <= 256 && utf8.ValidString(s) && !strings.ContainsAny(s, ".\x00")
}

func OwnStructuralRelationOperation(op space.StructuralRelationValueOperation) (space.StructuralRelationValueOperation, error) {
	if op.Kind != "set-relation-values" || !structuralRelationName(op.OwnerID) || !structuralRelationName(op.PropertyID) || properties.IsMetaType(op.OwnerID) || op.OwnerID == "any" || op.Values == nil || len(op.Values) > 65536 {
		return space.StructuralRelationValueOperation{}, ErrStructuralRelationValue
	}
	total := 0
	for _, v := range op.Values {
		if !utf8.ValidString(v) || len(v) > 65536-total {
			return space.StructuralRelationValueOperation{}, ErrStructuralRelationValue
		}
		total += len(v)
	}
	raw, err := json.Marshal(op.Values)
	if err != nil || len(raw) > 65536 {
		return space.StructuralRelationValueOperation{}, ErrStructuralRelationValue
	}
	value, err := anyenc.ParseJson(string(raw))
	if err != nil || len(value.MarshalTo(nil)) > 65536 {
		return space.StructuralRelationValueOperation{}, ErrStructuralRelationValue
	}
	op.Values = append([]string{}, op.Values...)
	return op, nil
}

func OwnStructuralRelationCapture(in space.StructuralRelationValueCapture) (space.StructuralRelationValueCapture, error) {
	if in.Contract != space.StructuralRelationValueContract || !structuralHistoryID(in.ObjectID) || !structuralHistoryID(in.EpochCID) || !migrationintent.ValidID(in.OperationID) || !migrationintent.ValidID(in.ExpectedProjectionSHA256) || !structuralAssetParents(in.ExpectedNativeParents) {
		return space.StructuralRelationValueCapture{}, ErrStructuralRelationValue
	}
	op, err := OwnStructuralRelationOperation(in.Operation)
	if err != nil {
		return space.StructuralRelationValueCapture{}, err
	}
	in.Operation, in.ExpectedNativeParents = op, append([]string(nil), in.ExpectedNativeParents...)
	return in, nil
}

func OwnStructuralRelationInput(in space.StructuralRelationValueInput) (space.StructuralRelationValueInput, []byte, error) {
	b, c := in.Binding, in.Comparison
	if in.Contract != space.StructuralRelationValueContract || !migrationintent.ValidID(b.StoreID) || !migrationintent.ValidID(b.OperationID) || !structuralHistoryID(b.AccountID) || !structuralHistoryID(b.SpaceID) || !structuralHistoryID(b.ObjectID) || !structuralHistoryID(in.EpochCID) || !structuralHistoryID(in.SeedActivationCID) || in.EpochCID == in.SeedActivationCID || in.EpochCID == b.ObjectID || in.SeedActivationCID == b.ObjectID || !migrationintent.ValidID(in.ExpectedSeedSHA256) || !migrationintent.ValidID(in.ExpectedProjectionSHA256) || !structuralAssetParents(in.ExpectedNativeParents) || !migrationintent.ValidID(c.ObjectRowSHA256) || (c.OwnerKind != "type" && c.OwnerKind != "collection") || len(c.DefinitionCanonicalJSON) == 0 || len(c.DefinitionCanonicalJSON) > 65536 || c.DefinitionSHA256 != migrationintent.Digest(c.DefinitionCanonicalJSON) || c.DefinitionHeads == nil || len(c.DefinitionHeads) > 2048 || c.ValuePresent != (c.ValueCanonical != nil) || (c.ValuePresent && len(c.ValueCanonical) == 0) || len(c.ValueCanonical) > 65536 {
		return space.StructuralRelationValueInput{}, nil, ErrStructuralRelationValue
	}
	var definition map[string]json.RawMessage
	if json.Unmarshal(c.DefinitionCanonicalJSON, &definition) != nil || definition == nil {
		return space.StructuralRelationValueInput{}, nil, ErrStructuralRelationValue
	}
	logical := len(c.DefinitionCanonicalJSON) + len(c.ValueCanonical)
	for id, heads := range c.DefinitionHeads {
		if !structuralHistoryID(id) || id == b.ObjectID || !structuralAssetParents(heads) {
			return space.StructuralRelationValueInput{}, nil, ErrStructuralRelationValue
		}
		logical += len(id)
		for _, head := range heads {
			logical += len(head)
		}
		if logical > migrationintent.StructuralEditorRichIntentBytes {
			return space.StructuralRelationValueInput{}, nil, ErrStructuralHistoryBound
		}
	}
	op, err := OwnStructuralRelationOperation(in.Operation)
	if err != nil {
		return space.StructuralRelationValueInput{}, nil, err
	}
	in.Operation = op
	raw, err := structuralAssetCanonical(in)
	if err != nil {
		return space.StructuralRelationValueInput{}, nil, err
	}
	var owned space.StructuralRelationValueInput
	if json.Unmarshal(raw, &owned) != nil {
		return space.StructuralRelationValueInput{}, nil, ErrStructuralRelationValue
	}
	return owned, raw, nil
}

func structuralRelationIntent(raw []byte) (space.StructuralRelationValueInput, error) {
	var in space.StructuralRelationValueInput
	if len(raw) == 0 || len(raw) > migrationintent.StructuralEditorRichIntentBytes || json.Unmarshal(raw, &in) != nil {
		return in, ErrStructuralRelationValue
	}
	owned, canonical, err := OwnStructuralRelationInput(in)
	if err != nil || !bytes.Equal(raw, canonical) {
		return in, ErrStructuralRelationValue
	}
	return owned, nil
}

func structuralRelationBinding(in space.StructuralEditorBinding) migrationintent.StructuralEditorGroupBinding {
	return migrationintent.StructuralEditorGroupBinding{StoreID: in.StoreID, AccountID: in.AccountID, SpaceID: in.SpaceID, ObjectID: in.ObjectID, OperationID: in.OperationID}
}

func structuralRelationChange(objectID string, op space.StructuralRelationValueOperation, version string) (crdt.Change, error) {
	owned, err := OwnStructuralRelationOperation(op)
	if err != nil || version == "" || !structuralHistoryID(objectID) {
		return crdt.Change{}, ErrStructuralRelationValue
	}
	raw, err := json.Marshal(owned.Values)
	if err != nil {
		return crdt.Change{}, err
	}
	value, err := anyenc.ParseJson(string(raw))
	if err != nil {
		return crdt.Change{}, err
	}
	arena := &anyenc.Arena{}
	sets := arena.NewObject()
	sets.Set(owned.OwnerID+"."+owned.PropertyID, value)
	return crdt.Change{Dataset: "objects", DataVersion: version, NativeObjectPolicy: true, NativeDefinitionOwners: []string{owned.OwnerID}, Records: []crdt.RecordChange{{Id: objectID, Ops: []crdt.Op{{Type: crdt.OpSet, Payload: sets}}}}}, nil
}

func structuralRelationPayloadMatches(in space.StructuralRelationValueInput, payload []byte) (crdt.Change, error) {
	if len(payload) == 0 || len(payload) > migrationintent.StructuralEditorGroupPayloadBytes {
		return crdt.Change{}, ErrStructuralHistoryBound
	}
	if _, err := structuralHistoryPayloadCharge(payload, DefaultStructuralHistoryLimits().RawChangeBytes); err != nil {
		return crdt.Change{}, err
	}
	ch, err := NewCodec().Decode(payload)
	if err != nil || ch.Dataset != "objects" || ch.DataVersion == "" || ch.DataVersion == space.StructuralRelationValueContract || ch.Local || ch.Injected || len(ch.Records) != 1 {
		return crdt.Change{}, ErrStructuralRelationValue
	}
	expected, err := structuralRelationChange(in.Binding.ObjectID, in.Operation, ch.DataVersion)
	if err != nil {
		return crdt.Change{}, err
	}
	want, err := NewCodec().Encode(&expected)
	if err != nil || !bytes.Equal(want, payload) {
		return crdt.Change{}, ErrStructuralRelationValue
	}
	return ch, nil
}

func structuralRelationRequest(in space.StructuralRelationValueInput, payload []byte, locked bool) (StructuralEditorGroupRequest, error) {
	owned, intent, err := OwnStructuralRelationInput(in)
	if err != nil {
		return StructuralEditorGroupRequest{}, err
	}
	if _, err = structuralRelationPayloadMatches(owned, payload); err != nil {
		return StructuralEditorGroupRequest{}, err
	}
	a := &structuralRelationAdmission{input: owned, payload: bytes.Clone(payload), locked: locked}
	return StructuralEditorGroupRequest{grammar: structuralRelationValueGroup, relation: a, richIntent: intent, Binding: structuralRelationBinding(owned.Binding), EpochCID: owned.EpochCID, SeedActivationCID: owned.SeedActivationCID, ExpectedSeedSHA256: owned.ExpectedSeedSHA256, ExpectedProjectionSHA256: owned.ExpectedProjectionSHA256, ExpectedNativeParents: append([]string(nil), owned.ExpectedNativeParents...), HistoryLimits: DefaultStructuralHistoryLimits(), SeedLimits: crdt.DefaultStructuralSeedLimits(), Limits: structural.DefaultLimits()}, nil
}

func structuralRelationRequestPayload(request StructuralEditorGroupRequest) ([]byte, error) {
	if request.grammar != structuralRelationValueGroup || request.relation == nil || request.quote != nil || request.tableValidator != nil || len(request.assetPayload) != 0 || !reflect.DeepEqual(request.Group, structural.Group{}) {
		return nil, ErrStructuralRelationValue
	}
	in, err := structuralRelationIntent(request.richIntent)
	if err != nil || structuralRelationBinding(in.Binding) != request.Binding || in.EpochCID != request.EpochCID || in.SeedActivationCID != request.SeedActivationCID || in.ExpectedSeedSHA256 != request.ExpectedSeedSHA256 || in.ExpectedProjectionSHA256 != request.ExpectedProjectionSHA256 || !structuralHistorySameSet(in.ExpectedNativeParents, request.ExpectedNativeParents) || !reflect.DeepEqual(in, request.relation.input) {
		return nil, ErrStructuralRelationValue
	}
	if _, err = structuralRelationPayloadMatches(in, request.relation.payload); err != nil {
		return nil, err
	}
	return bytes.Clone(request.relation.payload), nil
}

func (o *Object) structuralRelationCurrentLocked(ctx context.Context, view crdt.LocalReadView, objectID string,
	op space.StructuralRelationValueOperation, resolve StructuralRelationDefinitionResolver) (space.StructuralRelationValueComparison, []byte, error) {
	bad := func(err error) (space.StructuralRelationValueComparison, []byte, error) {
		return space.StructuralRelationValueComparison{}, nil, errors.Join(ErrStructuralRelationValue, err)
	}
	if o == nil || o.tree == nil || o.tree.Id() != objectID || view == nil || resolve == nil {
		return bad(nil)
	}
	defs, ok := view.(structuralRelationDefinitionView)
	if !ok {
		return bad(nil)
	}
	kind, dynamicDefinition, err := defs.StructuralRelationDefinitionKind(op.OwnerID)
	if err != nil || (kind != "type" && kind != "collection") {
		return bad(err)
	}
	definition, version, err := resolve()
	if err != nil {
		return bad(err)
	}
	if definition.Id != op.PropertyID || definition.Kind != space.PropertyKindArray || !structuralRelationItemsSupported(definition.Items, dynamicDefinition) || definition.Scope != space.ScopeSynced || definition.XFormat["type"] != "relation" {
		return bad(nil)
	}
	defRaw, err := json.Marshal(definition)
	if err != nil || len(defRaw) > 65536 {
		return bad(err)
	}
	ch, err := structuralRelationChange(objectID, op, version)
	if err != nil {
		return bad(err)
	}
	ch.NativeDefinitionValidation = func() error { return nil } // resolve above used original schema+descriptor under these locks.
	if err = validatePropertyUpdateCurrent(view, &ch); err != nil {
		return bad(err)
	}
	ch.SpaceId, ch.ObjectId, ch.Creator = o.spaceId, objectID, o.signKey.GetPublic().Account()
	o.stampObjectMeta(&ch)
	if err = o.ctrl.ValidateChange(ch); err != nil {
		return bad(err)
	}
	beforePayload, err := NewCodec().Encode(&ch)
	if err != nil {
		return bad(err)
	}
	// Original properties writer-side schema/BeforeModify validation. No write,
	// generic LocalWrite call, post-activation fence relaxation or normalization.
	if err = o.ctrl.PreValidateLocal(ctx, &ch); err != nil {
		return bad(err)
	}
	payload, err := NewCodec().Encode(&ch)
	if err != nil || !bytes.Equal(beforePayload, payload) {
		return bad(err)
	}
	row, err := view.Lookup(objectID, "objects", objectID)
	if err != nil || row == nil || row.Get(crdt.DeletedAtField) != nil {
		return bad(err)
	}
	rowBytes := row.MarshalTo(nil)
	if len(rowBytes) > DefaultStructuralHistoryLimits().TotalBytes {
		return bad(ErrStructuralHistoryBound)
	}
	heads := map[string][]string{}
	for id, h := range defs.PreparedHeads() {
		if id == objectID {
			continue
		}
		copyHeads := append([]string(nil), h...)
		sort.Strings(copyHeads)
		if !structuralHistoryID(id) || !structuralAssetParents(copyHeads) {
			return bad(nil)
		}
		heads[id] = copyHeads
	}
	c := space.StructuralRelationValueComparison{ObjectRowSHA256: migrationintent.Digest(rowBytes), OwnerKind: kind, DefinitionCanonicalJSON: defRaw, DefinitionSHA256: migrationintent.Digest(defRaw), DefinitionHeads: heads}
	if value := row.Get(op.OwnerID, op.PropertyID); value != nil {
		c.ValuePresent, c.ValueCanonical = true, bytes.Clone(value.MarshalTo(nil))
		if len(c.ValueCanonical) > 65536 {
			return bad(ErrStructuralHistoryBound)
		}
	}
	return c, payload, nil
}

func (o *Object) CaptureStructuralRelationValue(ctx context.Context, journal *migrationintent.Store,
	binding migrationintent.StructuralEditorGroupBinding, in space.StructuralRelationValueCapture, resolve StructuralRelationDefinitionResolver) (*space.StructuralRelationValueProposal, error) {
	owned, err := OwnStructuralRelationCapture(in)
	if err != nil {
		return nil, err
	}
	if ctx == nil || o == nil || o.tree == nil || o.signKey == nil || o.lockLocalWrite == nil || resolve == nil || binding.ObjectID != owned.ObjectID || binding.OperationID != owned.OperationID {
		return nil, ErrStructuralRelationValue
	}
	ch, err := structuralRelationChange(owned.ObjectID, owned.Operation, properties.HandlerVersion)
	if err != nil {
		return nil, err
	}
	view, unlock, err := o.lockLocalWrite(ctx, o, &ch)
	if err != nil {
		return nil, err
	}
	defer unlock()
	ownerRequest := StructuralEditorGroupRequest{grammar: structuralRelationValueGroup, Binding: binding}
	if err = o.structuralEditorRequestOwnerLocked(ctx, o.tree, journal, ownerRequest); err != nil {
		return nil, err
	}
	captured, err := o.readTorahQuoteContextLocked(ctx, o.tree, owned.EpochCID, DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	if err != nil {
		return nil, err
	}
	read := captured.window.Editor
	if read.ProjectionSHA256 != owned.ExpectedProjectionSHA256 || !structuralHistorySameSet(read.NativeFrontier, owned.ExpectedNativeParents) {
		return nil, ErrStructuralEditorGroupChanged
	}
	position := o.ctrl.StructuralProjectionPosition()
	comparison, _, err := o.structuralRelationCurrentLocked(ctx, view, owned.ObjectID, owned.Operation, resolve)
	if err != nil {
		return nil, err
	}
	input := space.StructuralRelationValueInput{Contract: space.StructuralRelationValueContract, Binding: space.StructuralEditorBinding{StoreID: binding.StoreID, AccountID: binding.AccountID, SpaceID: binding.SpaceID, ObjectID: binding.ObjectID, OperationID: binding.OperationID}, EpochCID: read.EpochCID, SeedActivationCID: read.SeedActivationCID, ExpectedSeedSHA256: read.SeedSHA256, ExpectedProjectionSHA256: read.ProjectionSHA256, ExpectedNativeParents: append([]string(nil), read.NativeFrontier...), Operation: owned.Operation, Comparison: comparison}
	input, _, err = OwnStructuralRelationInput(input)
	if err != nil {
		return nil, err
	}
	if err = o.structuralEditorRequestOwnerLocked(ctx, o.tree, journal, ownerRequest); err != nil {
		return nil, err
	}
	if o.ctrl.StructuralProjectionPosition() != position || !structuralHistorySameSet(o.tree.Heads(), read.NativeFrontier) {
		return nil, ErrStructuralEditorGroupChanged
	}
	return &space.StructuralRelationValueProposal{Contract: space.StructuralRelationValueContract, Request: owned, Input: input, CurrentStoreWriterCheckedAtCapture: true, CurrentWriterLeaseGranted: false}, nil
}

// This is admission around the SAME original Group worker, not another
// journal/sign/append engine. An exact stored record returns through that
// worker before current definitions are loaded. An unappended operation takes
// the original ordered lock set and retains it through the worker transition.
func (o *Object) WithStructuralRelationValue(ctx context.Context, journal *migrationintent.Store,
	in space.StructuralRelationValueInput, resolve StructuralRelationDefinitionResolver, prepare bool,
	action func(context.Context, *migrationintent.Store, StructuralEditorGroupRequest) (*StructuralEditorGroupReceipt, error)) (*StructuralEditorGroupReceipt, error) {
	owned, intent, err := OwnStructuralRelationInput(in)
	if err != nil {
		return nil, err
	}
	if ctx == nil || o == nil || o.tree == nil || o.signKey == nil || o.lockLocalWrite == nil || journal == nil || action == nil || resolve == nil {
		return nil, ErrStructuralRelationValue
	}
	binding := structuralRelationBinding(owned.Binding)
	entry, err := journal.LoadStructuralRelationValue(ctx, binding)
	if err != nil && (!prepare || !errors.Is(err, migrationintent.ErrNotFound)) {
		return nil, err
	}
	if entry != nil {
		if !bytes.Equal(entry.Intent, intent) {
			return nil, migrationintent.ErrStructuralEditorGroupCollision
		}
		request, requestErr := structuralRelationRequest(owned, entry.Payload, false)
		if requestErr != nil {
			return nil, requestErr
		}
		o.tree.Lock()
		ownerErr := o.structuralEditorRequestOwnerLocked(ctx, o.tree, journal, request)
		if ownerErr == nil {
			_, ownerErr = o.structuralEditorGroupVerifyPreparedLocked(ctx, journal, entry, request, entry.Payload)
		}
		stored := false
		if ownerErr == nil {
			stored, ownerErr = o.structuralEditorGroupStoredLocked(ctx, entry)
		}
		o.tree.Unlock()
		if ownerErr != nil {
			return nil, ownerErr
		}
		if stored {
			return action(ctx, journal, request)
		}
	}
	ch, err := structuralRelationChange(binding.ObjectID, owned.Operation, properties.HandlerVersion)
	if err != nil {
		return nil, err
	}
	view, unlock, err := o.lockLocalWrite(ctx, o, &ch)
	if err != nil {
		// A remote delivery may have stored the exact retained envelope while
		// dependency discovery was in progress. One record-only reconciliation
		// can observe it; no definition retry, new capture or mutation occurs.
		if entry != nil {
			request, requestErr := structuralRelationRequest(owned, entry.Payload, false)
			if requestErr != nil {
				return nil, requestErr
			}
			o.tree.Lock()
			checkErr := o.structuralEditorRequestOwnerLocked(ctx, o.tree, journal, request)
			if checkErr == nil {
				_, checkErr = o.structuralEditorGroupVerifyPreparedLocked(ctx, journal, entry, request, entry.Payload)
			}
			stored := false
			if checkErr == nil {
				stored, checkErr = o.structuralEditorGroupStoredLocked(ctx, entry)
			}
			o.tree.Unlock()
			if checkErr != nil {
				return nil, checkErr
			}
			if stored {
				return action(ctx, journal, request)
			}
		}
		return nil, err
	}
	defer unlock()
	if entry != nil {
		request, requestErr := structuralRelationRequest(owned, entry.Payload, true)
		if requestErr != nil {
			return nil, requestErr
		}
		if requestErr = o.structuralEditorRequestOwnerLocked(ctx, o.tree, journal, request); requestErr != nil {
			return nil, requestErr
		}
		if _, requestErr = o.structuralEditorGroupVerifyPreparedLocked(ctx, journal, entry, request, entry.Payload); requestErr != nil {
			return nil, requestErr
		}
		stored, checkErr := o.structuralEditorGroupStoredLocked(ctx, entry)
		if checkErr != nil {
			return nil, checkErr
		}
		if stored {
			return action(ctx, journal, request)
		}
	}
	ownerRequest := StructuralEditorGroupRequest{grammar: structuralRelationValueGroup, Binding: binding}
	if err = o.structuralEditorRequestOwnerLocked(ctx, o.tree, journal, ownerRequest); err != nil {
		return nil, err
	}
	comparison, payload, err := o.structuralRelationCurrentLocked(ctx, view, binding.ObjectID, owned.Operation, resolve)
	if err != nil {
		return nil, err
	}
	if !reflect.DeepEqual(comparison, owned.Comparison) {
		return nil, ErrStructuralEditorGroupChanged
	}
	if entry != nil {
		if !bytes.Equal(payload, entry.Payload) {
			return nil, ErrStructuralEditorGroupChanged
		}
		payload = entry.Payload
	}
	request, err := structuralRelationRequest(owned, payload, true)
	if err != nil {
		return nil, err
	}
	return action(ctx, journal, request)
}

func (o *Object) structuralEditorRequestLock(request StructuralEditorGroupRequest) func() {
	if request.grammar == structuralRelationValueGroup && request.relation != nil && request.relation.locked {
		return func() {}
	}
	o.tree.Lock()
	return o.tree.Unlock
}

func structuralRelationVerifyNative(entry *migrationintent.PreparedStructuralEditorGroup, request StructuralEditorGroupRequest, decoded crdt.Change, author, aclHead string) (*structuralEditorPreparedNative, error) {
	in, err := structuralRelationIntent(entry.Intent)
	if err != nil || author != request.Binding.AccountID {
		return nil, ErrStructuralRelationValue
	}
	if _, err = structuralRelationPayloadMatches(in, entry.Payload); err != nil {
		return nil, err
	}
	if decoded.Dataset != "objects" || decoded.DataVersion == space.StructuralRelationValueContract {
		return nil, ErrStructuralRelationValue
	}
	return &structuralEditorPreparedNative{node: structural.NativeCausalNode{ChangeID: entry.ChangeID, Creator: author, ACLHeadID: aclHead, DataType: "objects", RawSHA256: entry.RawSHA256, PayloadSHA256: entry.PayloadSHA256, Parents: append([]string(nil), entry.NativeParents...), Editor: nil}, recordIDs: []string{request.Binding.ObjectID}}, nil
}

func structuralRelationPreflight(current *structuralEditorGroupCurrent, entry *migrationintent.PreparedStructuralEditorGroup,
	native *structuralEditorPreparedNative, request StructuralEditorGroupRequest) error {
	if current == nil || current.ctx == nil || current.data == nil || native == nil || native.node.Editor != nil || request.relation == nil || !request.relation.locked {
		return ErrStructuralRelationValue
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
		return ErrStructuralRelationValue
	}
	return current.ctx.Err()
}

func (r *StructuralEditorGroupReceipt) StructuralRelationRecordEvidence() bool {
	return r != nil && r.journalContract == migrationintent.StructuralRelationValueJournalContract && r.Contract == StructuralEditorGroupRecordContract && r.Grammar == space.StructuralRelationValueContract
}
