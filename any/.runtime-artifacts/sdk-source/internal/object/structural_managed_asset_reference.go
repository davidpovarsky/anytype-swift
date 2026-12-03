package object

import (
	"bytes"
	"context"
	"encoding/json"
	"reflect"
	"sort"
	"strconv"
	"strings"
	"unicode/utf8"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/valyala/fastjson"
)

func structuralAssetRecordShape(r structural.ManagedAssetRecord) bool {
	a := r.Asset
	return r.Contract == structural.ManagedAssetRecordContract && structuralHistoryID(r.AccountID) && structuralHistoryID(r.SpaceID) && structuralHistoryID(r.ObjectID) && structuralHistoryID(r.ChangeID) && migrationintent.ValidID(r.RawSHA256) && migrationintent.ValidID(r.PayloadSHA256) && r.NativeDataType == commitguard.ManagedAssetDataset && r.NativeDataVersion == managedAssetVersion && migrationintent.ValidID(a.FileID) && a.ObjectID == r.ObjectID && len(a.Name) > 0 && len(a.Name) <= 255 && utf8.ValidString(a.Name) && len(a.Mime) > 0 && len(a.Mime) <= 255 && utf8.ValidString(a.Mime) && a.Size >= 0 && a.Size <= space.ManagedAssetMaximumBytes && migrationintent.ValidID(a.SHA256)
}
func structuralAssetPresentation(p, mime string) bool {
	return p == "file" || (p == "image" && strings.HasPrefix(mime, "image/")) || (p == "pdf" && mime == "application/pdf")
}
func OwnStructuralManagedAssetReferenceOperation(op structural.ManagedAssetReferenceOperation) (structural.ManagedAssetReferenceOperation, []byte, error) {
	var empty structural.ManagedAssetReferenceOperation
	count := 0
	for _, v := range []bool{op.Insert != nil, op.Move != nil, op.Remove != nil} {
		if v {
			count++
		}
	}
	if count != 1 {
		return empty, nil, ErrStructuralManagedAsset
	}
	switch op.Kind {
	case "insert-reference":
		v := op.Insert
		if v == nil || !structuralHistoryID(v.TargetID) || !structuralRichPlacement(v.Placement) || !structuralAssetRecordShape(v.AssetRecord) || !structuralAssetPresentation(v.Presentation, v.AssetRecord.Asset.Mime) {
			return empty, nil, ErrStructuralManagedAsset
		}
	case "move-reference":
		v := op.Move
		if v == nil || !structuralHistoryID(v.BlockID) || !structuralHistoryID(v.TargetID) || v.BlockID == v.TargetID || !structuralRichPlacement(v.Placement) {
			return empty, nil, ErrStructuralManagedAsset
		}
	case "remove-reference":
		if op.Remove == nil || !structuralHistoryID(op.Remove.BlockID) {
			return empty, nil, ErrStructuralManagedAsset
		}
	default:
		return empty, nil, ErrStructuralManagedAsset
	}
	raw, err := structuralAssetCanonical(op)
	if err != nil || len(raw) > 65536 {
		return empty, nil, ErrStructuralManagedAsset
	}
	var owned structural.ManagedAssetReferenceOperation
	if json.Unmarshal(raw, &owned) != nil {
		return empty, nil, ErrStructuralManagedAsset
	}
	return owned, raw, nil
}
func structuralAssetReferenceIntent(raw []byte) (structural.ManagedAssetReferenceOperation, error) {
	var op structural.ManagedAssetReferenceOperation
	if len(raw) == 0 || len(raw) > 65536 || json.Unmarshal(raw, &op) != nil {
		return op, ErrStructuralManagedAsset
	}
	owned, body, err := OwnStructuralManagedAssetReferenceOperation(op)
	if err != nil || !bytes.Equal(body, raw) {
		return op, ErrStructuralManagedAsset
	}
	return owned, nil
}
func OwnStructuralManagedAssetReferenceRequest(request StructuralEditorGroupRequest, op structural.ManagedAssetReferenceOperation) (StructuralEditorGroupRequest, error) {
	owned, err := OwnStructuralEditorGroupRequest(request)
	if err != nil {
		return StructuralEditorGroupRequest{}, err
	}
	_, intent, err := OwnStructuralManagedAssetReferenceOperation(op)
	if err != nil {
		return StructuralEditorGroupRequest{}, err
	}
	owned.grammar = structuralManagedAssetReference
	owned.richIntent = intent
	return owned, nil
}
func (r *StructuralEditorGroupReceipt) ManagedAssetReferenceRecordEvidence() bool {
	return r != nil && r.journalContract == migrationintent.StructuralManagedAssetReferenceJournalContract && r.Contract == StructuralEditorGroupRecordContract && r.Grammar == structural.EditorLifecycleDataVersion
}

// Parse only the exact bounded records already retained by the same locked
// complete read. No storage query, current recapture or witness authority.
func structuralAssetHistoryIndex(history StructuralHistorySnapshot) (map[string]structural.ManagedAssetRecord, error) {
	out := map[string]structural.ManagedAssetRecord{}
	files := map[string]bool{}
	for _, v := range history.Records {
		if v.Node.DataType != commitguard.ManagedAssetDataset {
			continue
		}
		if v.Root || v.DerivedRoot || structuralHistoryDigest(v.Raw) != v.Node.RawSHA256 || structuralHistoryDigest(v.Decrypted) != v.Node.PayloadSHA256 {
			return nil, ErrStructuralHistory
		}
		if _, err := structuralHistoryPayloadCharge(v.Decrypted, DefaultStructuralHistoryLimits().RawChangeBytes); err != nil {
			return nil, err
		}
		ch, err := NewCodec().Decode(v.Decrypted)
		if err != nil {
			return nil, err
		}
		ch.SpaceId, ch.ObjectId, ch.Creator = history.Scope.SpaceID, history.Scope.ObjectID, v.Node.Creator
		if ch.Local || ch.Injected || len(ch.Records) != 1 {
			return nil, ErrStructuralHistory
		}
		if err = (managedAssetHandler{}).BeforeCreate(&crdt.ChangeCtx{Change: &ch}, &ch.Records[0], nil); err != nil {
			return nil, err
		}
		op := ch.Records[0].Ops[0]
		metadata := op.Payload.GetStringBytes(managedAssetField)
		content := op.Payload.Get(managedAssetContentField)
		if ch.DataVersion == managedAssetVersionV1 {
			metadata = op.Payload.GetStringBytes()
			content = nil
		}
		asset, err := parseManagedAsset(metadata, content, ch.Records[0].Id, ch.SpaceId, ch.ObjectId, ch.Creator, true)
		if err != nil {
			return nil, err
		}
		if files[asset.Ref.FileID] {
			return nil, ErrStructuralManagedAsset
		}
		files[asset.Ref.FileID] = true
		out[v.Node.ChangeID] = structural.ManagedAssetRecord{Contract: structural.ManagedAssetRecordContract, AccountID: asset.AccountID, SpaceID: asset.SpaceID, ObjectID: asset.Ref.ObjectID, ChangeID: v.Node.ChangeID, RawSHA256: v.Node.RawSHA256, PayloadSHA256: v.Node.PayloadSHA256, NativeDataType: v.Node.DataType, NativeDataVersion: ch.DataVersion, Asset: structuralAssetMetadata(asset.Ref)}
	}
	return out, nil
}
func structuralAssetFromHistory(history StructuralHistorySnapshot, fileID string) (structural.ManagedAssetRecord, bool, error) {
	index, err := structuralAssetHistoryIndex(history)
	if err != nil {
		return structural.ManagedAssetRecord{}, false, err
	}
	for _, v := range index {
		if v.Asset.FileID == fileID {
			return v, true, nil
		}
	}
	return structural.ManagedAssetRecord{}, false, nil
}
func structuralAssetWitnessMatches(index map[string]structural.ManagedAssetRecord, w structural.ManagedAssetRecord) bool {
	actual, found := index[w.ChangeID]
	return found && structuralAssetRecordShape(w) && actual == w
}

// This parser handles the new closed reference DTO only. The actual signed
// asset still goes through the unchanged original asset parser above.
func structuralAssetReferenceValue(value *anyenc.Value) (*structural.ManagedAssetReferenceValue, error) {
	if value == nil || value.Type() != anyenc.TypeObject || len(value.MarshalTo(nil)) > 65536 {
		return nil, nil
	}
	raw := value.FastJson(&fastjson.Arena{}).MarshalTo(nil)
	var data map[string]json.RawMessage
	if json.Unmarshal(raw, &data) != nil {
		return nil, nil
	}
	// anyenc numbers use float64/exponent spelling. Normalize only this exact
	// bounded integer before typed JSON decode; retain every other key for the
	// full canonical comparison, so unknown data cannot silently disappear.
	var record map[string]json.RawMessage
	var asset map[string]json.RawMessage
	if json.Unmarshal(data["AssetRecord"], &record) != nil || json.Unmarshal(record["Asset"], &asset) != nil {
		return nil, nil
	}
	var size float64
	if json.Unmarshal(asset["size"], &size) != nil || size < 0 || size > space.ManagedAssetMaximumBytes || size != float64(int64(size)) {
		return nil, nil
	}
	asset["size"] = strconv.AppendInt(nil, int64(size), 10)
	record["Asset"], _ = json.Marshal(asset)
	data["AssetRecord"], _ = json.Marshal(record)
	raw, _ = json.Marshal(data)
	var ref structural.ManagedAssetReferenceValue
	if json.Unmarshal(raw, &ref) != nil || ref.Contract != structural.ManagedAssetReferenceContract || !structuralAssetRecordShape(ref.AssetRecord) || !structuralAssetPresentation(ref.Presentation, ref.AssetRecord.Asset.Mime) {
		return nil, nil
	}
	actual, err := structuralAssetCanonical(ref)
	if err != nil {
		return nil, err
	}
	var decoded any
	d := json.NewDecoder(bytes.NewReader(raw))
	d.UseNumber()
	if d.Decode(&decoded) != nil {
		return nil, nil
	}
	canonical, _ := json.Marshal(decoded)
	if !bytes.Equal(actual, canonical) {
		return nil, nil
	}
	return &ref, nil
}
func structuralAssetCanonicalReference(blockID, kind, hash string, raw []byte) (*structural.ManagedAssetReferenceValue, error) {
	if !structuralHistoryID(blockID) || len(raw) == 0 || len(raw) > crdt.DefaultStructuralSeedLimits().RowBytes || structuralHistoryDigest(raw) != hash || anyenc.Type(raw[0]) != anyenc.TypeObject {
		return nil, ErrStructuralEditorCells
	}
	v, err := (&anyenc.Parser{}).Parse(raw)
	if err != nil || v == nil || v.Type() != anyenc.TypeObject || v.Get("id") == nil || v.Get("id").Type() != anyenc.TypeString || v.GetString("id") != blockID || v.Get("type") == nil || v.Get("type").Type() != anyenc.TypeString || v.GetString("type") != kind {
		return nil, ErrStructuralEditorCells
	}
	canonical, err := crdt.CanonicalStructuralSeedValue(v, crdt.DefaultStructuralSeedLimits())
	if err != nil || !bytes.Equal(canonical, raw) {
		return nil, ErrStructuralEditorCells
	}
	if kind != structural.ManagedAssetBlockType {
		return nil, nil
	}
	return structuralAssetReferenceValue(v.Get("managedAsset"))
}

type StructuralManagedAssetReferenceRead struct {
	Window     *TorahQuoteAssociationRead
	References []structural.ManagedAssetReferenceReadRow
}

func (o *Object) ReadStructuralManagedAssetReferences(ctx context.Context, epochCID string) (*StructuralManagedAssetReferenceRead, error) {
	if ctx == nil || o == nil || o.tree == nil || !structuralHistoryID(epochCID) {
		return nil, ErrStructuralManagedAsset
	}
	tree := o.tree
	tree.Lock()
	defer tree.Unlock()
	captured, err := o.readTorahQuoteContextLocked(ctx, tree, epochCID, DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	if err != nil {
		return nil, err
	}
	index, err := structuralAssetHistoryIndex(captured.epoch.prefix.history)
	if err != nil {
		return nil, err
	}
	result := &StructuralManagedAssetReferenceRead{Window: captured.window, References: make([]structural.ManagedAssetReferenceReadRow, 0, len(captured.window.Editor.Blocks))}
	for _, b := range captured.window.Editor.Blocks {
		ref, err := structuralAssetCanonicalReference(b.ID, b.Type, b.ContentSHA256, b.CanonicalContent)
		if err != nil {
			return nil, err
		}
		row := structural.ManagedAssetReferenceReadRow{BlockID: b.ID, Type: b.Type, ContentSHA256: b.ContentSHA256}
		if ref != nil && structuralAssetWitnessMatches(index, ref.AssetRecord) {
			row.Supported = true
			row.Reference = ref
		}
		result.References = append(result.References, row)
	}
	if o.ctrl.StructuralProjectionPosition() != captured.position || !structuralHistorySameSet(tree.Heads(), captured.epoch.prefix.history.Frontier) {
		return nil, ErrStructuralEditorEpoch
	}
	if _, err = o.torahQuoteReaderFenceLocked(ctx, tree, captured.aclHead); err != nil {
		return nil, err
	}
	return result, nil
}

type StructuralManagedAssetReferenceSource struct {
	Window     *TorahQuoteAssociationRead
	Operation  structural.ManagedAssetReferenceOperation
	Group      structural.Group
	FocusID    string
	FocusBirth *int
}

func (o *Object) CaptureStructuralManagedAssetReferenceSource(ctx context.Context, epoch, projection string, parents []string, op structural.ManagedAssetReferenceOperation) (*StructuralManagedAssetReferenceSource, error) {
	owned, _, err := OwnStructuralManagedAssetReferenceOperation(op)
	if err != nil {
		return nil, err
	}
	if ctx == nil || o == nil || o.tree == nil || !structuralHistoryID(epoch) || !migrationintent.ValidID(projection) || !structuralAssetParents(parents) {
		return nil, ErrStructuralManagedAsset
	}
	tree := o.tree
	tree.Lock()
	defer tree.Unlock()
	if err = commitguard.CheckCurrentWrite(ctx, tree, o.signKey.GetPublic()); err != nil {
		return nil, err
	}
	captured, err := o.readTorahQuoteContextLocked(ctx, tree, epoch, DefaultStructuralHistoryLimits(), crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	if err != nil {
		return nil, err
	}
	if captured.window.Editor.ProjectionSHA256 != projection || !structuralHistorySameSet(captured.window.Editor.NativeFrontier, parents) {
		return nil, ErrStructuralEditorGroupChanged
	}
	group, err := structuralAssetReferenceGroup(captured.data, captured.effects, captured.epoch, owned, crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits())
	if err != nil {
		return nil, err
	}
	if err = commitguard.CheckCurrentWrite(ctx, tree, o.signKey.GetPublic()); err != nil {
		return nil, err
	}
	result := &StructuralManagedAssetReferenceSource{Window: captured.window, Operation: owned, Group: group}
	if owned.Kind == "insert-reference" {
		n := 0
		result.FocusBirth = &n
	} else if owned.Kind == "move-reference" {
		result.FocusID = owned.Move.BlockID
	}
	return result, nil
}
func structuralAssetReferenceGroup(data *structuralEditorLifecycleData, effects []structural.TorahQuoteEffect, epoch *structuralVerifiedEditorEpoch, op structural.ManagedAssetReferenceOperation, seedLimits crdt.StructuralSeedLimits, limits structural.Limits) (structural.Group, error) {
	empty := structural.Group{}
	if data == nil || data.materialization == nil || !data.fold.Checked.FinalStateAccepted || epoch == nil {
		return empty, ErrStructuralManagedAsset
	}
	if _, _, err := OwnStructuralManagedAssetReferenceOperation(op); err != nil {
		return empty, err
	}
	index, err := structuralAssetHistoryIndex(epoch.prefix.history)
	if err != nil {
		return empty, err
	}
	blocks := data.materialization.blocks
	byBlock := map[string]structuralNativeEditorBlock{}
	byRow := map[string]structural.Row{}
	for _, b := range blocks {
		byBlock[b.ID] = b
	}
	for _, r := range data.fold.Checked.Projection.Rows {
		byRow[r.ID] = r
	}
	protected, err := structuralEditorCompleteQuoteRows(data.fold.Checked.Projection.Rows, effects)
	if err != nil {
		return empty, err
	}
	marked := map[string]bool{}
	for _, b := range data.fold.Checked.Projection.Bindings {
		for _, id := range b.Targets {
			marked[id] = true
		}
	}
	for _, b := range blocks {
		if structuralReservedMarker(b.Text.Raw) || len(b.Text.Marks) != 0 {
			marked[b.ID] = true
		}
	}
	blocked := func(id string) bool {
		for n := 0; id != ""; n++ {
			if n > len(blocks) {
				return true
			}
			if _, found := protected[id]; found || marked[id] {
				return true
			}
			b, ok := byBlock[id]
			if !ok {
				return true
			}
			id = b.ParentID
		}
		return false
	}
	group := structural.Group{Epoch: epoch.epochCID, Kind: structural.Structural}
	ids := []string{}
	switch op.Kind {
	case "insert-reference":
		ids = []string{op.Insert.TargetID}
	case "move-reference":
		ids = []string{op.Move.BlockID, op.Move.TargetID}
	case "remove-reference":
		ids = []string{op.Remove.BlockID}
	}
	sort.Strings(ids)
	for _, id := range ids {
		r, exists := byRow[id]
		if _, found := byBlock[id]; !exists || !found || blocked(id) {
			return empty, ErrStructuralManagedAsset
		}
		g, err := structuralRichGuard(r, limits)
		if err != nil {
			return empty, err
		}
		group.Guards = append(group.Guards, g)
	}
	if op.Kind == "insert-reference" {
		in := op.Insert
		if !structuralAssetWitnessMatches(index, in.AssetRecord) {
			return empty, ErrStructuralManagedAsset
		}
		parent, position, err := structuralRichPosition(blocks, byBlock[in.TargetID], in.Placement, "")
		if err != nil || blocked(parent) {
			return empty, ErrStructuralManagedAsset
		}
		birth, err := structuralRichBirth(structural.ManagedAssetBlockType, "", parent, position, map[string]json.RawMessage{}, seedLimits, limits)
		if err != nil {
			return empty, err
		}
		ref := structural.ManagedAssetReferenceValue{Contract: structural.ManagedAssetReferenceContract, AssetRecord: in.AssetRecord, Presentation: in.Presentation}
		body, err := json.Marshal(ref)
		if err != nil || len(body) > 65536 {
			return empty, ErrStructuralManagedAsset
		}
		value, err := anyenc.ParseJson(string(body))
		if err != nil {
			return empty, err
		}
		fields := map[string]structural.Field{}
		budget := structuralSeedCellBudget{limits: limits}
		// Reuse the original bounded shape/cell encoder. Only Value/Present bytes
		// enter the birth; its actual writers/ID are assigned by the native CID.
		if err = budget.object(fields, value, (&anyenc.Arena{}).NewString(epoch.epochCID), []string{"managedAsset"}, epoch.epochCID, seedLimits, 0); err != nil {
			return empty, err
		}
		for name, f := range fields {
			birth.Fields = append(birth.Fields, structural.Value{Name: name, Present: f.Present, Bytes: bytes.Clone(f.Value)})
		}
		sort.Slice(birth.Fields, func(i, j int) bool { return birth.Fields[i].Name < birth.Fields[j].Name })
		if len(birth.Fields) > limits.Fields {
			return empty, structural.ErrLimit
		}
		group.Births = []structural.Birth{birth}
	} else {
		id := ""
		if op.Kind == "move-reference" {
			id = op.Move.BlockID
		} else {
			id = op.Remove.BlockID
		}
		block := byBlock[id]
		if block.Type != structural.ManagedAssetBlockType || len(blocks) <= 1 {
			return empty, ErrStructuralManagedAsset
		}
		for _, b := range blocks {
			if b.ParentID == id {
				return empty, ErrStructuralManagedAsset
			}
		}
		var ref *structural.ManagedAssetReferenceValue
		for _, content := range data.materialization.content {
			if content.ID == id {
				ref, err = structuralAssetCanonicalReference(id, block.Type, content.ContentSHA256, content.CanonicalContent)
				if err != nil {
					return empty, err
				}
				break
			}
		}
		if ref == nil || !structuralAssetWitnessMatches(index, ref.AssetRecord) {
			return empty, ErrStructuralManagedAsset
		}
		if op.Kind == "remove-reference" {
			group.Consumes = []string{id}
		} else {
			parent, position, err := structuralRichPosition(blocks, byBlock[op.Move.TargetID], op.Move.Placement, id)
			if err != nil || parent == id || blocked(parent) {
				return empty, ErrStructuralManagedAsset
			}
			for _, v := range []struct{ field, value string }{{structuralRichField("value", "nav", "parentId"), parent}, {structuralRichField("value", "nav", "pos"), position}} {
				raw, err := structuralRichString(v.value, limits)
				if err != nil {
					return empty, err
				}
				old, exists := byRow[id].Fields[v.field]
				if exists && old.Present && bytes.Equal(old.Value, raw) {
					continue
				}
				group.Writes = append(group.Writes, structural.Write{ID: id, Field: v.field, Present: true, Value: raw})
			}
		}
	}
	// Original per-field absent comparisons are required only when a new leaf is
	// written. Every captured field and StateWriter remains exact; no old group
	// grammar or reducer predicate is changed.
	for i := range group.Guards {
		guard := &group.Guards[i]
		for _, write := range group.Writes {
			if write.ID != guard.ID {
				continue
			}
			found := false
			for _, f := range guard.Fields {
				if f.Name == write.Field {
					found = true
					break
				}
			}
			if !found {
				if _, exists := byRow[guard.ID].Fields[write.Field]; exists {
					return empty, ErrStructuralManagedAsset
				}
				guard.Whole = false
				guard.Fields = append(guard.Fields, structural.ExpectedField{Name: write.Field})
			}
		}
		if len(guard.Fields) > limits.Fields {
			return empty, structural.ErrLimit
		}
		sort.Slice(guard.Fields, func(i, j int) bool { return guard.Fields[i].Name < guard.Fields[j].Name })
	}
	if len(group.Writes) == 0 && len(group.Births) == 0 && len(group.Consumes) == 0 {
		return empty, ErrStructuralManagedAsset
	}
	sort.Slice(group.Writes, func(i, j int) bool {
		if group.Writes[i].ID != group.Writes[j].ID {
			return group.Writes[i].ID < group.Writes[j].ID
		}
		return group.Writes[i].Field < group.Writes[j].Field
	})
	body, err := json.Marshal(group)
	if err != nil || len(body) > limits.GroupBytes {
		return empty, structural.ErrLimit
	}
	return group, nil
}

func structuralManagedAssetReferencePreflight(current *structuralEditorGroupCurrent, entry *migrationintent.PreparedStructuralEditorGroup,
	native *structuralEditorPreparedNative, request StructuralEditorGroupRequest) error {
	if current == nil || current.ctx == nil || current.data == nil || current.data.materialization == nil || native == nil || native.node.Editor == nil {
		return ErrStructuralEditorGroupRecord
	}
	if err := current.ctx.Err(); err != nil {
		return err
	}
	op, err := structuralAssetReferenceIntent(entry.Intent)
	if err != nil {
		return err
	}
	epoch := current.epoch
	group, err := structural.ValidatePreparedEditorLifecycleNativeChange(epoch.manifest.Scope, epoch.epochCID, native.node.DataType, *native.node.Editor, request.Limits)
	if err != nil {
		return err
	}
	expected, err := structuralAssetReferenceGroup(current.data, current.effects, epoch, op, request.SeedLimits, request.Limits)
	if err != nil {
		return err
	}
	// Compare the actual decoded signed Group, including every guard and opaque
	// byte. Intent does not authorize a caller-written extra field or position.
	a, err := structural.EncodeEditorLifecycleRecords(epoch.manifest.Scope, expected, request.Limits)
	if err != nil {
		return err
	}
	b, err := structural.EncodeEditorLifecycleRecords(epoch.manifest.Scope, group, request.Limits)
	if err != nil {
		return err
	}
	if !reflect.DeepEqual(a, b) {
		return ErrStructuralManagedAsset
	}
	protected, err := structuralEditorCompleteQuoteRows(current.data.fold.Checked.Projection.Rows, current.effects)
	if err != nil {
		return err
	}
	future := *epoch
	future.nodes = append(append([]structural.NativeCausalNode(nil), epoch.nodes...), native.node)
	if err = torahQuoteVerifyInputWindow(current.ctx, &future, request.SeedLimits, request.Limits, native.node.ChangeID); err != nil {
		return err
	}
	validate := func(view structural.NativeStateView) error {
		if err := current.ctx.Err(); err != nil {
			return err
		}
		materialized, err := structuralMaterializeEditorData(epoch.seed, view.Rows, request.SeedLimits, request.Limits)
		if err != nil {
			return err
		}
		return structuralEditorLifecycleBindingAgreement(view, materialized, request.Limits)
	}
	fold, _, err := structural.BuildPreparedCompleteEditorProjectionBatch(structural.EditorLifecycleCheckpoint{Version: structural.EditorLifecycleDataVersion, Base: epoch.seed.cells.checkpoint}, epoch.nodes, epoch.prefix.history.Frontier, native.node, request.Limits, validate)
	if err != nil {
		return err
	}
	matched := 0
	for _, outcome := range fold.Editor.Checked.Projection.Outcomes {
		if outcome.ChangeID == entry.ChangeID {
			matched++
			if outcome.Status != structural.Applied || outcome.Code != "" {
				return &StructuralEditorGroupConflict{ChangeID: entry.ChangeID, Status: outcome.Status, Code: outcome.Code}
			}
		}
	}
	if matched != 1 || !fold.Editor.Checked.FinalStateAccepted {
		return ErrStructuralEditorViewUnavailable
	}
	if err = structuralRichPreservesQuotes(protected, current.effects, fold.Effects, fold.Editor.Checked.Projection.Rows, group, native.node.ChangeID); err != nil {
		return err
	}
	return current.ctx.Err()
}
