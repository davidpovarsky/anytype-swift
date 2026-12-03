package object

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"reflect"
	"sort"
	"strings"
	"unicode/utf16"
	"unicode/utf8"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/editorposition"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

var ErrStructuralEditorRichUnsupported = errors.New("object: complete-rich operation unsupported")

func structuralRichType(kind string) bool {
	switch kind {
	case "paragraph", "heading", "list_item", "check_list_item", "quote", "code", "divider":
		return true
	}
	return false
}

func structuralRichPlacement(value string) bool {
	return value == "before" || value == "after" || value == "first-child" || value == "last-child"
}

func structuralRichStyleValue(key string, raw json.RawMessage, allowNull bool) error {
	if len(raw) == 0 || len(raw) > 1024 {
		return ErrStructuralEditorRichUnsupported
	}
	known := false
	for _, name := range structuralRichStyleKeys() {
		if key == name {
			known = true
			break
		}
	}
	if !known {
		return ErrStructuralEditorRichUnsupported
	}
	raw = bytes.TrimSpace(raw)
	if bytes.Equal(raw, []byte("null")) {
		if allowNull {
			return nil
		}
		return ErrStructuralEditorRichUnsupported
	}
	switch key {
	case "level", "number":
		var n int64
		if json.Unmarshal(raw, &n) != nil || n < 1 || n > 2147483647 || (key == "level" && n > 6) {
			return ErrStructuralEditorRichUnsupported
		}
	case "ordered", "checked", "pinkhaAlignmentWasExplicit":
		var b bool
		if json.Unmarshal(raw, &b) != nil {
			return ErrStructuralEditorRichUnsupported
		}
	case "lang", "pinkhaWritingDirection", "pinkhaTextAlignment":
		var s string
		if json.Unmarshal(raw, &s) != nil || !utf8.ValidString(s) || len(s) > 64 || strings.IndexByte(s, 0) >= 0 {
			return ErrStructuralEditorRichUnsupported
		}
		if key == "pinkhaWritingDirection" && s != "natural" && s != "leftToRight" && s != "rightToLeft" {
			return ErrStructuralEditorRichUnsupported
		}
		if key == "pinkhaTextAlignment" && s != "natural" && s != "left" && s != "center" && s != "right" && s != "justified" {
			return ErrStructuralEditorRichUnsupported
		}
	default:
		return ErrStructuralEditorRichUnsupported
	}
	return nil
}

func structuralRichStyleMap(value map[string]json.RawMessage, allowNull bool) error {
	if value == nil || len(value) > 8 {
		return ErrStructuralEditorRichUnsupported
	}
	for key, raw := range value {
		if err := structuralRichStyleValue(key, raw, allowNull); err != nil {
			return err
		}
	}
	return nil
}

// Canonical intent owns every map/pointer before Store or journal I/O. The
// public operation remains DATA; native preflight still reconstructs its Group.
func OwnStructuralEditorRichOperation(op structural.CompleteRichOperation) (structural.CompleteRichOperation, []byte, error) {
	var empty structural.CompleteRichOperation
	count := 0
	for _, present := range []bool{op.Inline != nil, op.Style != nil, op.Insert != nil, op.Move != nil, op.Remove != nil} {
		if present {
			count++
		}
	}
	if count != 1 {
		return empty, nil, ErrStructuralEditorRichUnsupported
	}
	text := func(s string) bool { return len(s) <= 65536 && utf8.ValidString(s) }
	switch op.Kind {
	case "set-inline":
		v := op.Inline
		if v == nil || !structuralHistoryID(v.BlockID) || !text(v.SourceInlineMarkdown) || !text(v.ReplacementInlineMarkdown) || v.SourceStartUTF16 < 0 || v.SourceLengthUTF16 < 0 || v.SourceStartUTF16 > 65536 || v.SourceLengthUTF16 > 65536 {
			return empty, nil, ErrStructuralEditorRichUnsupported
		}
	case "set-style":
		v := op.Style
		if v == nil || !structuralHistoryID(v.BlockID) || (v.Type != nil && !structuralRichType(*v.Type)) {
			return empty, nil, ErrStructuralEditorRichUnsupported
		}
		if err := structuralRichStyleMap(v.Patch, true); err != nil {
			return empty, nil, err
		}
	case "insert":
		v := op.Insert
		if v == nil || !structuralHistoryID(v.TargetID) || !structuralRichPlacement(v.Placement) || !structuralRichType(v.Type) || !text(v.InlineMarkdown) {
			return empty, nil, ErrStructuralEditorRichUnsupported
		}
		if err := structuralRichStyleMap(v.Style, false); err != nil {
			return empty, nil, err
		}
	case "move":
		v := op.Move
		if v == nil || !structuralHistoryID(v.BlockID) || !structuralHistoryID(v.TargetID) || v.BlockID == v.TargetID || !structuralRichPlacement(v.Placement) {
			return empty, nil, ErrStructuralEditorRichUnsupported
		}
	case "remove":
		if op.Remove == nil || !structuralHistoryID(op.Remove.BlockID) {
			return empty, nil, ErrStructuralEditorRichUnsupported
		}
	default:
		return empty, nil, ErrStructuralEditorRichUnsupported
	}
	raw, err := json.Marshal(op)
	if err != nil || len(raw) > migrationintent.StructuralEditorRichIntentBytes {
		return empty, nil, structural.ErrLimit
	}
	// Canonical JSON map ordering is fixed independently of the Go DTO layout.
	var value any
	d := json.NewDecoder(bytes.NewReader(raw))
	d.UseNumber()
	if d.Decode(&value) != nil {
		return empty, nil, ErrStructuralEditorRichUnsupported
	}
	raw, err = json.Marshal(value)
	if err != nil || len(raw) > migrationintent.StructuralEditorRichIntentBytes {
		return empty, nil, structural.ErrLimit
	}
	var owned structural.CompleteRichOperation
	if json.Unmarshal(raw, &owned) != nil {
		return empty, nil, ErrStructuralEditorRichUnsupported
	}
	return owned, raw, nil
}

func structuralRichIntentOperation(raw []byte) (structural.CompleteRichOperation, error) {
	var op structural.CompleteRichOperation
	if len(raw) == 0 || len(raw) > migrationintent.StructuralEditorRichIntentBytes || json.Unmarshal(raw, &op) != nil {
		return op, ErrStructuralEditorRichUnsupported
	}
	owned, canonical, err := OwnStructuralEditorRichOperation(op)
	if err != nil || !bytes.Equal(raw, canonical) {
		return op, ErrStructuralEditorRichUnsupported
	}
	return owned, nil
}

func structuralRichRowIDs(op structural.CompleteRichOperation) []string {
	var ids []string
	switch op.Kind {
	case "set-inline":
		ids = []string{op.Inline.BlockID}
	case "set-style":
		ids = []string{op.Style.BlockID}
	case "insert":
		ids = []string{op.Insert.TargetID}
	case "move":
		ids = []string{op.Move.BlockID, op.Move.TargetID}
	case "remove":
		ids = []string{op.Remove.BlockID}
	}
	sort.Strings(ids)
	return ids
}

type StructuralEditorRichSource struct {
	Window     *TorahQuoteAssociationRead
	Operation  structural.CompleteRichOperation
	Group      structural.Group
	FocusID    string
	FocusBirth *int
}

func (o *Object) CaptureStructuralEditorRichSource(ctx context.Context, epochCID, projection string, parents []string,
	op structural.CompleteRichOperation, historyLimits StructuralHistoryLimits, seedLimits crdt.StructuralSeedLimits,
	limits structural.Limits) (*StructuralEditorRichSource, error) {
	owned, _, err := OwnStructuralEditorRichOperation(op)
	if err != nil {
		return nil, err
	}
	if !migrationintent.ValidID(projection) || len(parents) == 0 || len(parents) > limits.Parents {
		return nil, ErrStructuralEditorGroupChanged
	}
	ownedParents := append([]string(nil), parents...)
	for i, id := range ownedParents {
		if !structuralHistoryID(id) || (i > 0 && ownedParents[i-1] >= id) {
			return nil, ErrStructuralEditorGroupChanged
		}
	}
	captured, err := o.captureStructuralEditorGroupSource(ctx, epochCID, structuralRichRowIDs(owned), historyLimits, seedLimits, limits, completeRichEditorGroup)
	if err != nil {
		return nil, err
	}
	if captured == nil || captured.window == nil || captured.window.Editor == nil || captured.data == nil ||
		captured.window.Editor.ProjectionSHA256 != projection || !structuralHistorySameSet(captured.window.Editor.NativeFrontier, ownedParents) {
		return nil, ErrStructuralEditorGroupChanged
	}
	group, err := structuralRichGroup(captured.data, captured.window.Effects, epochCID, owned, seedLimits, limits)
	if err != nil {
		return nil, err
	}
	if err = ctx.Err(); err != nil {
		return nil, err
	}
	out := &StructuralEditorRichSource{Window: captured.window, Operation: owned, Group: group}
	switch owned.Kind {
	case "insert":
		n := 0
		out.FocusBirth = &n
	case "set-inline":
		out.FocusID = owned.Inline.BlockID
	case "set-style":
		out.FocusID = owned.Style.BlockID
	case "move":
		out.FocusID = owned.Move.BlockID
	}
	return out, nil
}

func OwnStructuralEditorRichGroupRequest(request StructuralEditorGroupRequest, op structural.CompleteRichOperation) (StructuralEditorGroupRequest, error) {
	owned, err := OwnStructuralEditorGroupRequest(request)
	if err != nil {
		return StructuralEditorGroupRequest{}, err
	}
	_, intent, err := OwnStructuralEditorRichOperation(op)
	if err != nil {
		return StructuralEditorGroupRequest{}, err
	}
	owned.grammar = completeRichEditorGroup
	owned.richIntent = intent
	return owned, nil
}

func (r *StructuralEditorGroupReceipt) CompleteRichRecordEvidence() bool {
	return r != nil && r.journalContract == migrationintent.StructuralEditorRichJournalContract &&
		r.Contract == StructuralEditorGroupRecordContract && r.Grammar == structural.EditorLifecycleDataVersion
}

// These are SOURCE UTF16 offsets. The parser's display/anchor offsets are not
// used. A splice never normalizes or re-renders either untouched raw segment.
func structuralRichSplice(raw string, in structural.CompleteRichInline, kind string) (string, error) {
	if raw != in.SourceInlineMarkdown || structuralReservedMarker(raw) || structuralReservedMarker(in.ReplacementInlineMarkdown) {
		return "", ErrStructuralEditorRichUnsupported
	}
	before, err := structuralParseEditorInline(raw, kind == "code")
	if err != nil || !before.Editable {
		return "", ErrStructuralEditorRichUnsupported
	}
	units := utf16.Encode([]rune(raw))
	start, length := in.SourceStartUTF16, in.SourceLengthUTF16
	if start < 0 || length < 0 || start > len(units) || length > len(units)-start {
		return "", ErrStructuralEditorRichUnsupported
	}
	boundary := func(i int) bool {
		return i == 0 || i == len(units) || units[i-1] < 0xD800 || units[i-1] > 0xDBFF || units[i] < 0xDC00 || units[i] > 0xDFFF
	}
	if !boundary(start) || !boundary(start+length) {
		return "", ErrStructuralEditorRichUnsupported
	}
	value := string(utf16.Decode(units[:start])) + in.ReplacementInlineMarkdown + string(utf16.Decode(units[start+length:]))
	if len(value) > 65536 || !utf8.ValidString(value) || structuralReservedMarker(value) {
		return "", ErrStructuralEditorRichUnsupported
	}
	after, err := structuralParseEditorInline(value, kind == "code")
	if err != nil || !after.Editable || len(after.Marks) != 0 {
		return "", ErrStructuralEditorRichUnsupported
	}
	return value, nil
}

func structuralRichField(kind string, path ...string) string {
	name, _ := structuralSeedCellName(kind, path)
	return name
}

func structuralRichString(value string, limits structural.Limits) ([]byte, error) {
	if !utf8.ValidString(value) || len(value) > limits.ValueBytes {
		return nil, structural.ErrLimit
	}
	raw := (&anyenc.Arena{}).NewString(value).MarshalTo(nil)
	if len(raw) > limits.ValueBytes {
		return nil, structural.ErrLimit
	}
	return raw, nil
}

func structuralRichGuard(row structural.Row, limits structural.Limits) (structural.Guard, error) {
	if !row.Active || row.PermanentlyDeleted || len(row.Fields) > limits.Fields {
		return structural.Guard{}, ErrStructuralEditorRichUnsupported
	}
	guard := structural.Guard{ID: row.ID, StateWriter: row.StateWriter, Whole: true}
	names := make([]string, 0, len(row.Fields))
	for name := range row.Fields {
		names = append(names, name)
	}
	sort.Strings(names)
	for _, name := range names {
		f := row.Fields[name]
		guard.Fields = append(guard.Fields, structural.ExpectedField{Name: name, Writer: f.Writer, Present: f.Present, Value: bytes.Clone(f.Value)})
	}
	return guard, nil
}

func structuralRichStyleKeyForType(key, kind string) bool {
	switch key {
	case "level":
		return kind == "heading"
	case "ordered", "number":
		return kind == "list_item"
	case "checked":
		return kind == "check_list_item"
	case "lang":
		return kind == "code"
	case "pinkhaWritingDirection", "pinkhaTextAlignment", "pinkhaAlignmentWasExplicit":
		return true
	}
	return false
}

func structuralRichStyleKeys() []string {
	return []string{"level", "ordered", "number", "checked", "lang", "pinkhaWritingDirection", "pinkhaTextAlignment", "pinkhaAlignmentWasExplicit"}
}

func structuralRichStyleBytes(raw json.RawMessage) ([]byte, error) {
	var value any
	if json.Unmarshal(raw, &value) != nil {
		return nil, ErrStructuralEditorRichUnsupported
	}
	a := &anyenc.Arena{}
	switch v := value.(type) {
	case string:
		return a.NewString(v).MarshalTo(nil), nil
	case bool:
		if v {
			return a.NewTrue().MarshalTo(nil), nil
		}
		return a.NewFalse().MarshalTo(nil), nil
	case float64:
		return a.NewNumberFloat64(v).MarshalTo(nil), nil
	}
	return nil, ErrStructuralEditorRichUnsupported
}

// Known style leaves are explicitly patched, never replaced as a whole object.
// Incompatible old known keys require explicit null; unknown bytes stay exact.
func structuralRichStyleWrites(row structural.Row, kind string, patch map[string]json.RawMessage,
	seedLimits crdt.StructuralSeedLimits, limits structural.Limits) ([]structural.Write, error) {
	if err := structuralRichStyleMap(patch, true); err != nil {
		return nil, err
	}
	var writes []structural.Write
	objectName := structuralRichField("object", "style")
	styleObject, hasStyle := row.Fields[objectName]
	hasStyle = hasStyle && styleObject.Present
	keys := make([]string, 0, len(patch))
	for key := range patch {
		keys = append(keys, key)
	}
	sort.Strings(keys)
	for _, key := range keys {
		raw := patch[key]
		absent := bytes.Equal(raw, []byte("null"))
		if !absent && !structuralRichStyleKeyForType(key, kind) {
			return nil, ErrStructuralEditorRichUnsupported
		}
		// Do not replace an unknown object-valued known key with a scalar.
		for name, field := range row.Fields {
			_, path, err := structuralSeedCellPath(name)
			if err != nil {
				return nil, err
			}
			if field.Present && len(path) >= 2 && path[0] == "style" && path[1] == key && name != structuralRichField("value", "style", key) {
				return nil, ErrStructuralEditorRichUnsupported
			}
		}
		name := structuralRichField("value", "style", key)
		old, exists := row.Fields[name]
		if absent {
			if exists && old.Present {
				writes = append(writes, structural.Write{ID: row.ID, Field: name, Present: false})
			}
			continue
		}
		value, err := structuralRichStyleBytes(raw)
		if err != nil {
			return nil, err
		}
		if exists && old.Present && bytes.Equal(old.Value, value) {
			continue
		}
		if !hasStyle {
			writes = append(writes, structural.Write{ID: row.ID, Field: objectName, Present: true, Value: (&anyenc.Arena{}).NewObject().MarshalTo(nil)})
			hasStyle = true
		}
		writes = append(writes, structural.Write{ID: row.ID, Field: name, Present: true, Value: value})
	}
	for _, key := range structuralRichStyleKeys() {
		// A known scalar key may not hide an object subtree, including when
		// this operation patches a different key. Unknown style keys remain opaque.
		for name, field := range row.Fields {
			_, path, err := structuralSeedCellPath(name)
			if err != nil {
				return nil, err
			}
			if field.Present && len(path) >= 2 && path[0] == "style" && path[1] == key && name != structuralRichField("value", "style", key) {
				return nil, ErrStructuralEditorRichUnsupported
			}
		}
		if raw, changed := patch[key]; changed {
			if bytes.Equal(raw, []byte("null")) {
				continue
			}
			if !structuralRichStyleKeyForType(key, kind) {
				return nil, ErrStructuralEditorRichUnsupported
			}
			continue
		}
		field, exists := row.Fields[structuralRichField("value", "style", key)]
		if !exists || !field.Present {
			continue
		}
		if !structuralRichStyleKeyForType(key, kind) {
			return nil, ErrStructuralEditorRichUnsupported
		}
		v, err := structuralEditorCellValue(field.Value, "value", seedLimits, limits)
		if err != nil {
			return nil, err
		}
		var raw []byte
		switch v.Type() {
		case anyenc.TypeString:
			raw, err = json.Marshal(v.GetString())
		case anyenc.TypeTrue:
			raw = []byte("true")
		case anyenc.TypeFalse:
			raw = []byte("false")
		case anyenc.TypeNumber:
			raw, err = json.Marshal(v.GetFloat64())
		default:
			return nil, ErrStructuralEditorRichUnsupported
		}
		if err != nil || structuralRichStyleValue(key, raw, false) != nil {
			return nil, ErrStructuralEditorRichUnsupported
		}
	}
	return writes, nil
}

func structuralRichSubtree(blocks []structuralNativeEditorBlock, root string) map[string]bool {
	// Input is the original already-validated, parent-before-child order.
	result := map[string]bool{root: true}
	for _, block := range blocks {
		if result[block.ParentID] {
			result[block.ID] = true
		}
	}
	return result
}

func structuralRichPosition(blocks []structuralNativeEditorBlock, target structuralNativeEditorBlock,
	placement, moving string) (string, string, error) {
	parent := target.ParentID
	if placement == "first-child" || placement == "last-child" {
		if !structuralRichType(target.Type) || target.Type == "divider" {
			return "", "", ErrStructuralEditorRichUnsupported
		}
		parent = target.ID
	}
	siblings := make([]structuralNativeEditorBlock, 0)
	for _, block := range blocks {
		if block.ParentID == parent && block.ID != moving {
			siblings = append(siblings, block)
		}
	}
	left, right := "", ""
	switch placement {
	case "first-child":
		if len(siblings) != 0 {
			right = siblings[0].Position
		}
	case "last-child":
		if len(siblings) != 0 {
			left = siblings[len(siblings)-1].Position
		}
	case "before", "after":
		found := false
		for i, block := range siblings {
			if block.ID == target.ID {
				found = true
				if placement == "before" {
					right = block.Position
					if i > 0 {
						left = siblings[i-1].Position
					}
				} else {
					left = block.Position
					if i+1 < len(siblings) {
						right = siblings[i+1].Position
					}
				}
				break
			}
		}
		if !found {
			return "", "", ErrStructuralEditorRichUnsupported
		}
	default:
		return "", "", ErrStructuralEditorRichUnsupported
	}
	positions, err := editorposition.AllocateRun(left, right, 1)
	if err != nil || len(positions) != 1 || positions[0] == "" || (left != "" && positions[0] <= left) || (right != "" && positions[0] >= right) {
		return "", "", ErrStructuralEditorRichUnsupported
	}
	return parent, positions[0], nil
}

func structuralRichBirth(kind, text, parent, position string, style map[string]json.RawMessage,
	seedLimits crdt.StructuralSeedLimits, limits structural.Limits) (structural.Birth, error) {
	row := structural.Row{ID: "new-rich-birth", Fields: map[string]structural.Field{}}
	for _, path := range [][]string{nil, {"style"}, {"nav"}} {
		row.Fields[structuralRichField("object", path...)] = structural.Field{Present: true, Value: (&anyenc.Arena{}).NewObject().MarshalTo(nil)}
	}
	for _, item := range []struct {
		path  []string
		value string
	}{{[]string{"type"}, kind}, {[]string{"text"}, text}, {[]string{"nav", "parentId"}, parent}, {[]string{"nav", "pos"}, position}} {
		raw, err := structuralRichString(item.value, limits)
		if err != nil {
			return structural.Birth{}, err
		}
		row.Fields[structuralRichField("value", item.path...)] = structural.Field{Present: true, Value: raw}
	}
	writes, err := structuralRichStyleWrites(row, kind, style, seedLimits, limits)
	if err != nil {
		return structural.Birth{}, err
	}
	for _, write := range writes {
		row.Fields[write.Field] = structural.Field{Present: write.Present, Value: write.Value}
	}
	names := make([]string, 0, len(row.Fields))
	for name := range row.Fields {
		names = append(names, name)
	}
	sort.Strings(names)
	birth := structural.Birth{}
	for _, name := range names {
		f := row.Fields[name]
		birth.Fields = append(birth.Fields, structural.Value{Name: name, Present: f.Present, Bytes: bytes.Clone(f.Value)})
	}
	return birth, nil
}

// One native deterministic operation-to-original-Group mapping. It is invoked
// for a current capture and again by the original unappended native preflight.
// Durable stored status/replay does not call it or refresh captured comparisons.
func structuralRichGroup(data *structuralEditorLifecycleData, effects []structural.TorahQuoteEffect,
	epoch string, op structural.CompleteRichOperation, seedLimits crdt.StructuralSeedLimits, limits structural.Limits) (structural.Group, error) {
	empty := structural.Group{}
	if data == nil || data.materialization == nil || !data.fold.Checked.FinalStateAccepted {
		return empty, ErrStructuralEditorViewUnavailable
	}
	if _, _, err := OwnStructuralEditorRichOperation(op); err != nil {
		return empty, err
	}
	blocks := data.materialization.blocks
	byBlock := make(map[string]structuralNativeEditorBlock, len(blocks))
	for _, block := range blocks {
		byBlock[block.ID] = block
	}
	rows := data.fold.Checked.Projection.Rows
	byRow := make(map[string]structural.Row, len(rows))
	for _, row := range rows {
		byRow[row.ID] = row
	}
	protected, err := structuralEditorCompleteQuoteRows(rows, effects)
	if err != nil {
		return empty, err
	}
	marked := map[string]bool{}
	for _, binding := range data.fold.Checked.Projection.Bindings {
		for _, id := range binding.Targets {
			marked[id] = true
		}
	}
	for _, block := range blocks {
		if structuralReservedMarker(block.Text.Raw) || len(block.Text.Marks) != 0 {
			marked[block.ID] = true
		}
	}
	group := structural.Group{Epoch: epoch, Kind: structural.Edit}
	for _, id := range structuralRichRowIDs(op) {
		if _, exists := byBlock[id]; !exists {
			return empty, ErrStructuralEditorRichUnsupported
		}
		row, exists := byRow[id]
		if !exists {
			return empty, ErrStructuralEditorRichUnsupported
		}
		guard, err := structuralRichGuard(row, limits)
		if err != nil {
			return empty, err
		}
		group.Guards = append(group.Guards, guard)
	}
	writeString := func(id, field, value string) error {
		raw, err := structuralRichString(value, limits)
		if err != nil {
			return err
		}
		old, exists := byRow[id].Fields[field]
		if exists && old.Present && bytes.Equal(old.Value, raw) {
			return nil
		}
		group.Writes = append(group.Writes, structural.Write{ID: id, Field: field, Present: true, Value: raw})
		return nil
	}
	children := func(id string) bool {
		for _, block := range blocks {
			if block.ParentID == id {
				return true
			}
		}
		return false
	}
	switch op.Kind {
	case "set-inline":
		in := op.Inline
		block := byBlock[in.BlockID]
		if !structuralRichType(block.Type) || block.Type == "divider" || marked[block.ID] {
			return empty, ErrStructuralEditorRichUnsupported
		}
		if _, owned := protected[block.ID]; owned && block.Type != "quote" {
			return empty, ErrStructuralEditorRichUnsupported
		}
		text, err := structuralRichSplice(block.Text.Raw, *in, block.Type)
		if err != nil {
			return empty, err
		}
		if err = writeString(block.ID, structuralRichField("value", "text"), text); err != nil {
			return empty, err
		}
	case "set-style":
		in := op.Style
		block := byBlock[in.BlockID]
		if !structuralRichType(block.Type) {
			return empty, ErrStructuralEditorRichUnsupported
		}
		if _, owned := protected[block.ID]; owned {
			return empty, ErrStructuralEditorRichUnsupported
		}
		kind := block.Type
		if in.Type != nil {
			kind = *in.Type
		}
		if kind != block.Type {
			if marked[block.ID] || (kind == "divider" && (block.Text.Raw != "" || children(block.ID))) {
				return empty, ErrStructuralEditorRichUnsupported
			}
			parsed, err := structuralParseEditorInline(block.Text.Raw, kind == "code")
			if err != nil || !parsed.Editable {
				return empty, ErrStructuralEditorRichUnsupported
			}
			if err = writeString(block.ID, structuralRichField("value", "type"), kind); err != nil {
				return empty, err
			}
		}
		writes, err := structuralRichStyleWrites(byRow[block.ID], kind, in.Patch, seedLimits, limits)
		if err != nil {
			return empty, err
		}
		group.Writes = append(group.Writes, writes...)
	case "insert":
		in := op.Insert
		target := byBlock[in.TargetID]
		if structuralReservedMarker(in.InlineMarkdown) || (in.Type == "divider" && in.InlineMarkdown != "") {
			return empty, ErrStructuralEditorRichUnsupported
		}
		if in.Placement == "first-child" || in.Placement == "last-child" {
			if _, owned := protected[target.ID]; owned {
				return empty, ErrStructuralEditorRichUnsupported
			}
		}
		parsed, err := structuralParseEditorInline(in.InlineMarkdown, in.Type == "code")
		if err != nil || !parsed.Editable || len(parsed.Marks) != 0 {
			return empty, ErrStructuralEditorRichUnsupported
		}
		parent, position, err := structuralRichPosition(blocks, target, in.Placement, "")
		if err != nil {
			return empty, err
		}
		birth, err := structuralRichBirth(in.Type, in.InlineMarkdown, parent, position, in.Style, seedLimits, limits)
		if err != nil {
			return empty, err
		}
		group.Kind = structural.Structural
		group.Births = []structural.Birth{birth}
	case "move":
		in := op.Move
		block, target := byBlock[in.BlockID], byBlock[in.TargetID]
		subtree := structuralRichSubtree(blocks, block.ID)
		if subtree[target.ID] {
			return empty, ErrStructuralEditorRichUnsupported
		}
		for id := range subtree {
			if _, owned := protected[id]; owned || marked[id] || !structuralRichType(byBlock[id].Type) {
				return empty, ErrStructuralEditorRichUnsupported
			}
		}
		parent, position, err := structuralRichPosition(blocks, target, in.Placement, block.ID)
		if err != nil || subtree[parent] {
			return empty, ErrStructuralEditorRichUnsupported
		}
		if _, owned := protected[parent]; owned {
			return empty, ErrStructuralEditorRichUnsupported
		}
		if err = writeString(block.ID, structuralRichField("value", "nav", "parentId"), parent); err != nil {
			return empty, err
		}
		if err = writeString(block.ID, structuralRichField("value", "nav", "pos"), position); err != nil {
			return empty, err
		}
		group.Kind = structural.Structural
	case "remove":
		block := byBlock[op.Remove.BlockID]
		if _, owned := protected[block.ID]; owned || marked[block.ID] || !structuralRichType(block.Type) || children(block.ID) || len(blocks) == 1 {
			return empty, ErrStructuralEditorRichUnsupported
		}
		group.Kind = structural.Structural
		group.Consumes = []string{block.ID}
	default:
		return empty, ErrStructuralEditorRichUnsupported
	}
	// The original grammar requires a comparison for every written field.
	// New leaves need explicit absent comparisons; Whole means exactly the
	// existing field set, so only these additive guards use the original
	// per-field form. Every captured old field and StateWriter remains checked.
	for i := range group.Guards {
		guard := &group.Guards[i]
		for _, write := range group.Writes {
			if write.ID != guard.ID {
				continue
			}
			found := false
			for _, field := range guard.Fields {
				if field.Name == write.Field {
					found = true
					break
				}
			}
			if !found {
				if _, exists := byRow[guard.ID].Fields[write.Field]; exists {
					return empty, ErrStructuralEditorRichUnsupported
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
		return empty, ErrStructuralEditorRichUnsupported
	}
	sort.Slice(group.Writes, func(i, j int) bool {
		if group.Writes[i].ID != group.Writes[j].ID {
			return group.Writes[i].ID < group.Writes[j].ID
		}
		return group.Writes[i].Field < group.Writes[j].Field
	})
	raw, err := json.Marshal(group)
	if err != nil || len(raw) > limits.GroupBytes {
		return empty, structural.ErrLimit
	}
	return group, nil
}

func structuralRichPreservesQuotes(before map[string]structural.Row, effects, afterEffects []structural.TorahQuoteEffect,
	afterRows []structural.Row, group structural.Group, candidate string) error {
	if !reflect.DeepEqual(effects, afterEffects) {
		return ErrStructuralEditorRichUnsupported
	}
	after := make(map[string]structural.Row, len(afterRows))
	for _, row := range afterRows {
		after[row.ID] = row
	}
	textField := structuralRichField("value", "text")
	allowed := map[string]structural.Write{}
	for _, write := range group.Writes {
		if _, owned := before[write.ID]; owned {
			if write.Field != textField || !write.Present {
				return ErrStructuralEditorRichUnsupported
			}
			allowed[write.ID] = write
		}
	}
	for id, original := range before {
		row, found := after[id]
		if !found || row.ID != original.ID || row.OriginID != original.OriginID || row.BirthCID != original.BirthCID || row.Active != original.Active || row.PermanentlyDeleted != original.PermanentlyDeleted || row.StateWriter != original.StateWriter || len(row.Fields) != len(original.Fields) {
			return ErrStructuralEditorRichUnsupported
		}
		for name, field := range original.Fields {
			actual, exists := row.Fields[name]
			if !exists {
				return ErrStructuralEditorRichUnsupported
			}
			if write, ok := allowed[id]; ok && name == textField {
				if !actual.Present || actual.Writer != candidate || !bytes.Equal(actual.Value, write.Value) {
					return ErrStructuralEditorRichUnsupported
				}
			} else if actual.Present != field.Present || actual.Writer != field.Writer || !bytes.Equal(actual.Value, field.Value) {
				return ErrStructuralEditorRichUnsupported
			}
		}
	}
	return nil
}

func structuralEditorRichPreflight(current *structuralEditorGroupCurrent, entry *migrationintent.PreparedStructuralEditorGroup,
	native *structuralEditorPreparedNative, request StructuralEditorGroupRequest) error {
	if current == nil || current.ctx == nil || current.data == nil || current.data.materialization == nil || native == nil || native.node.Editor == nil {
		return ErrStructuralEditorGroupRecord
	}
	if err := current.ctx.Err(); err != nil {
		return err
	}
	op, err := structuralRichIntentOperation(entry.Intent)
	if err != nil {
		return err
	}
	epoch := current.epoch
	group, err := structural.ValidatePreparedEditorLifecycleNativeChange(epoch.manifest.Scope, epoch.epochCID, native.node.DataType, *native.node.Editor, request.Limits)
	if err != nil {
		return err
	}
	expected, err := structuralRichGroup(current.data, current.effects, epoch.epochCID, op, request.SeedLimits, request.Limits)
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
		return ErrStructuralEditorRichUnsupported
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
