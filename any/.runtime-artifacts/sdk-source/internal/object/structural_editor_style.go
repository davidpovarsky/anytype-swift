package object

import (
	"bytes"
	"encoding/json"
	"unicode/utf8"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/valyala/fastjson"
)

const structuralEditorParagraphStyleContract = "pinkha-structural-paragraph-style-v1"

// This optional display DATA is derived only at current-read publication. It
// never enters the seed, reducer, canonical cells, keyboard or a native write.
// A nil result means an unsupported complete style, never an empty subset.
func structuralEditorParagraphStyleForRead(row structuralProjectedEditorContent) (json.RawMessage, error) {
	if !structuralHistoryID(row.ID) || len(row.CanonicalContent) == 0 ||
		len(row.CanonicalContent) > crdt.DefaultStructuralSeedLimits().RowBytes ||
		anyenc.Type(row.CanonicalContent[0]) != anyenc.TypeObject ||
		structuralHistoryDigest(row.CanonicalContent) != row.ContentSHA256 {
		return nil, ErrStructuralEditorCells
	}
	value, err := (&anyenc.Parser{}).Parse(row.CanonicalContent)
	if err != nil || value == nil || value.Type() != anyenc.TypeObject ||
		value.Get("id") == nil || value.Get("id").Type() != anyenc.TypeString ||
		value.GetString("id") != row.ID {
		return nil, ErrStructuralEditorCells
	}
	style := value.Get("style")
	if style == nil {
		return json.RawMessage("{}"), nil
	}
	if style.Type() != anyenc.TypeObject {
		return nil, ErrStructuralEditorTopology
	}
	fields, err := style.Object()
	if err != nil || fields == nil {
		return nil, ErrStructuralEditorTopology
	}
	if fields.Len() > 3 {
		return nil, nil
	}
	seen := make(map[string]bool, fields.Len())
	compatible := true
	fields.Visit(func(key []byte, item *anyenc.Value) {
		if !compatible {
			return
		}
		name := string(key)
		if seen[name] || item == nil {
			compatible = false
			return
		}
		seen[name] = true
		switch name {
		case "pinkhaWritingDirection", "pinkhaTextAlignment":
			if item.Type() != anyenc.TypeString {
				compatible = false
				return
			}
			raw := item.GetStringBytes()
			compatible = len(raw) <= 64 && utf8.Valid(raw)
		case "pinkhaAlignmentWasExplicit":
			compatible = item.Type() == anyenc.TypeTrue || item.Type() == anyenc.TypeFalse
		default:
			compatible = false
		}
	})
	if !compatible {
		return nil, nil
	}
	// Reuse the original native JSON conversion. With at most two bounded
	// strings and one boolean no arbitrary nested/extended value is expanded.
	// Unknown enum spellings remain DATA; the original Swift enums refuse them.
	raw := style.FastJson(&fastjson.Arena{}).MarshalTo(nil)
	if len(raw) > 1024 || !json.Valid(raw) {
		return nil, nil
	}
	return json.RawMessage(bytes.Clone(raw)), nil
}
