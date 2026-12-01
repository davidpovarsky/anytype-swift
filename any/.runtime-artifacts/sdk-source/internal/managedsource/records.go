package managedsource

import (
	"slices"
	"strings"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
)

// TraceFields and EntryValue are the original source proof grammar moved from
// Object so its full/stream reader and final native prepared guard share ONE
// parser. They validate payload DATA only, not signatures, storage or ACL.
func TraceFields(traces []string) (map[string]string, error) {
	fields := map[string]string{}
	for _, trace := range traces {
		prefix := Contract + "/"
		if !strings.HasPrefix(trace, prefix) {
			continue
		}
		key, value, ok := strings.Cut(strings.TrimPrefix(trace, prefix), "/")
		if !ok || value == "" || fields[key] != "" {
			return nil, ErrCorrupt
		}
		fields[key] = value
	}
	if len(fields) == 0 {
		return nil, nil
	}
	if len(fields) != 8 {
		return nil, ErrCorrupt
	}
	for _, key := range []string{"scope", "operation", "input", "content", "source", "payload"} {
		if !ValidHash(fields[key]) {
			return nil, ErrCorrupt
		}
	}
	if fields["previous"] != "none" && !ValidHash(fields["previous"]) {
		return nil, ErrCorrupt
	}
	switch fields["stage"] {
	case "bootstrap", "projection", "title", "update":
	default:
		return nil, ErrCorrupt
	}
	return fields, nil
}
func singleSourceProperty(op crdt.Op, key string) (string, bool) {
	if op.Type != crdt.OpSet || len(op.Path) != 0 || op.Payload == nil || op.Payload.Type() != anyenc.TypeObject {
		return "", false
	}
	fields := op.Payload.GetObject()
	if fields == nil || fields.Len() != 1 || op.Payload.Get(key) == nil || op.Payload.Get(key).Type() != anyenc.TypeString {
		return "", false
	}
	return op.Payload.GetString(key), true
}
func EntryValue(change crdt.Change, stage, objectID, projectionID string) (string, error) {
	if len(change.Records) != 1 {
		return "", ErrCorrupt
	}
	record := change.Records[0]
	switch stage {
	case "bootstrap":
		if change.Dataset != "objects" || record.Id != objectID || !record.Upsert || len(record.Ops) != 2 {
			return "", ErrCorrupt
		}
		kind, ok := singleSourceProperty(record.Ops[0], "any.type")
		if !ok || kind != "page" {
			return "", ErrCorrupt
		}
		title, ok := singleSourceProperty(record.Ops[1], "any.name")
		if !ok {
			return "", ErrCorrupt
		}
		return title, nil
	case "title":
		if change.Dataset != "objects" || record.Id != objectID || record.Upsert || len(record.Ops) != 1 {
			return "", ErrCorrupt
		}
		title, ok := singleSourceProperty(record.Ops[0], "any.name")
		if !ok {
			return "", ErrCorrupt
		}
		return title, nil
	case "projection":
		if change.Dataset != "editor_blocks" || record.Id != projectionID || !record.Upsert || len(record.Ops) != 1 {
			return "", ErrCorrupt
		}
		op := record.Ops[0]
		if op.Type != crdt.OpSet || len(op.Path) != 0 || op.Payload == nil || op.Payload.GetObject() == nil ||
			op.Payload.GetObject().Len() != 3 || op.Payload.GetString("type") != "paragraph" ||
			op.Payload.Get("text") == nil || op.Payload.Get("text").Type() != anyenc.TypeString ||
			op.Payload.Get("nav") == nil || op.Payload.Get("nav").GetObject() == nil ||
			op.Payload.Get("nav").GetObject().Len() != 2 || op.Payload.Get("nav", "parentId") == nil ||
			op.Payload.Get("nav", "parentId").Type() != anyenc.TypeString || op.Payload.GetString("nav", "parentId") != "" ||
			op.Payload.GetString("nav", "pos") == "" {
			return "", ErrCorrupt
		}
		return op.Payload.GetString("text"), nil
	case "update":
		if change.Dataset != "editor_blocks" || record.Id != projectionID || record.Upsert || len(record.Ops) != 1 {
			return "", ErrCorrupt
		}
		op := record.Ops[0]
		if op.Type != crdt.OpSet || !slices.Equal(op.Path, []string{"text"}) || op.Payload == nil || op.Payload.Type() != anyenc.TypeString {
			return "", ErrCorrupt
		}
		return op.Payload.GetString(), nil
	}
	return "", ErrCorrupt
}
