package object

import (
	"bytes"
	"encoding/json"
	"strconv"
	"unicode/utf8"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/valyala/fastjson"
)

// ProjectStructuralEditorRichStyle reads only an already-owned canonical row
// from the original complete snapshot. The ID/type/hash join is mandatory.
// Opaque source bytes stay in that snapshot; no source JSON or mutation is
// produced here. Unsupported whole style is (nil,false,nil), not a subset.
func ProjectStructuralEditorRichStyle(blockID, kind, contentSHA256 string, canonical []byte) (json.RawMessage, bool, error) {
	if !structuralHistoryID(blockID) || len(canonical) == 0 ||
		len(canonical) > crdt.DefaultStructuralSeedLimits().RowBytes ||
		anyenc.Type(canonical[0]) != anyenc.TypeObject ||
		structuralHistoryDigest(canonical) != contentSHA256 {
		return nil, false, ErrStructuralEditorCells
	}
	value, err := (&anyenc.Parser{}).Parse(canonical)
	if err != nil || value == nil || value.Type() != anyenc.TypeObject ||
		value.Get("id") == nil || value.Get("id").Type() != anyenc.TypeString || value.GetString("id") != blockID ||
		value.Get("type") == nil || value.Get("type").Type() != anyenc.TypeString || value.GetString("type") != kind {
		return nil, false, ErrStructuralEditorCells
	}
	checked, err := crdt.CanonicalStructuralSeedValue(value, crdt.DefaultStructuralSeedLimits())
	if err != nil || !bytes.Equal(checked, canonical) {
		return nil, false, ErrStructuralEditorCells
	}
	if !structuralRichType(kind) {
		return nil, false, nil
	}
	style := value.Get("style")
	if style == nil {
		return json.RawMessage("{}"), true, nil
	}
	if style.Type() != anyenc.TypeObject {
		return nil, false, nil
	}
	fields, err := style.Object()
	if err != nil || fields == nil || fields.Len() > 8 {
		return nil, false, nil
	}
	seen := make(map[string]bool, fields.Len())
	projected := make(map[string]json.RawMessage, fields.Len())
	compatible := true
	fields.Visit(func(key []byte, item *anyenc.Value) {
		if !compatible {
			return
		}
		name := string(key)
		if seen[name] || item == nil || !structuralRichStyleKeyForType(name, kind) {
			compatible = false
			return
		}
		seen[name] = true
		// Bound the scalar before JSON conversion; never expand an unknown
		// nested, binary or extended value merely to reject its projection.
		switch name {
		case "level", "number":
			compatible = item.Type() == anyenc.TypeNumber
		case "ordered", "checked", "pinkhaAlignmentWasExplicit":
			compatible = item.Type() == anyenc.TypeTrue || item.Type() == anyenc.TypeFalse
		case "lang", "pinkhaWritingDirection", "pinkhaTextAlignment":
			compatible = item.Type() == anyenc.TypeString
			if compatible {
				raw := item.GetStringBytes()
				compatible = len(raw) <= 64 && utf8.Valid(raw)
			}
		default:
			compatible = false
		}
		if compatible {
			raw := item.FastJson(&fastjson.Arena{}).MarshalTo(nil)
			if name == "level" || name == "number" {
				// anyenc stores numbers as float64 and its JSON converter may
				// use exponent notation for an exact integer. Bound before
				// conversion; every admitted value fits exactly in this range.
				var number float64
				if json.Unmarshal(raw, &number) != nil || number < 1 || number > 2147483647 || number != float64(int64(number)) {
					compatible = false
					return
				}
				raw = strconv.AppendInt(nil, int64(number), 10)
			}
			compatible = structuralRichStyleValue(name, raw, false) == nil
			if compatible {
				projected[name] = json.RawMessage(bytes.Clone(raw))
			}
		}
	})
	if !compatible {
		return nil, false, nil
	}
	raw, err := json.Marshal(projected)
	if err != nil || len(raw) > 1024 || !json.Valid(raw) {
		return nil, false, nil
	}
	return json.RawMessage(bytes.Clone(raw)), true, nil
}
