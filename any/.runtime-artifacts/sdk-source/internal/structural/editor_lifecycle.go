package structural

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"sort"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
)

// This is a separate, UNREGISTERED successor grammar. It does not change v1,
// activate a handler, negotiate old writers or provide native authority.
const EditorLifecycleDataVersion = "pinkha-structural-editor-v2"
const editorLifecycleEventField = "structuralEditorEventV2"
const editorLifecycleBirthField = "structuralEditorBirthV2"

// A v2 checkpoint retains an empty Targets vector as a RETIRED semantic
// identity, with its last exact causal Writer. It is never erased or implicitly
// rebound. All active seed bindings use the original exact checkpoint data.
// Version is a closed grammar discriminator, not an authorization/capability.
type EditorLifecycleCheckpoint struct {
	Version string
	Base Checkpoint
}

type EditorLifecycleProjection struct {
	Checked CheckedNativeProjection
	RetiredMarkers []string
	version string
}

// V2 uses the unchanged Group/Move DATA structures with explicit transitions:
//   absent: BeforeWriter="", Before=[], After=nonempty, Kind=Structural;
//   active move: exact BeforeWriter/Before, nonempty After;
//   retirement: exact active BeforeWriter/Before, After=[];
//   reactivation: exact retired BeforeWriter, Before=[], nonempty After,
//                 permitted only by receipt-exact Undo/Redo.
// The marker spelling/semantic identity is unchanged. Native physical birth
// IDs still come exclusively from the original ResolveRecordIds algorithm.
// Active+retired bindings share the unchanged finite Bindings limit.

// EncodeEditorLifecycleRecords only encodes exact payload DATA. The caller
// must set the distinct DataVersion and obtain the existing signed native
// prepared envelope. This function supplies no author, ACL or current lease.
func EncodeEditorLifecycleRecords(scope Scope, g Group, limits Limits) ([]crdt.RecordChange, error) {
	if !limits.valid() || !validScope(scope) {
		return nil, inputError("scope or limits")
	}
	if err := validateEditorLifecycleGroup(scope, g, limits); err != nil { return nil, err }
	raw, err := json.Marshal(g)
	if err != nil || len(raw) > limits.GroupBytes {
		return nil, ErrLimit
	}
	var arena anyenc.Arena
	records := make([]crdt.RecordChange, 1+len(g.Births))
	records[0] = crdt.RecordChange{Upsert: true, Ops: []crdt.Op{{
		Type: crdt.OpSet, Path: []string{editorLifecycleEventField}, Payload: arena.NewString(string(raw)),
	}}}
	for i, birth := range g.Births {
		body, err := json.Marshal(birth)
		if err != nil || len(body) > limits.GroupBytes { return nil, ErrLimit }
		records[i+1] = crdt.RecordChange{Upsert: true, Ops: []crdt.Op{{
			Type: crdt.OpSet, Path: []string{editorLifecycleBirthField}, Payload: arena.NewString(string(body)),
		}}}
	}
	return records, nil
}

func decodeEditorLifecycle(scope Scope, ch crdt.Change, limits Limits) (decoded, int, error) {
	// A compound carrier is never an ignorable ordinary legacy edit.
	if ch.DataVersion == TorahQuoteDataVersion { return decoded{},0,ErrTorahQuoteUnsupported }
	if ch.SpaceId != scope.SpaceID || ch.ObjectId != scope.ObjectID || ch.Dataset != scope.Dataset {
		return decoded{}, 0, ErrScope
	}
	if ch.Local || ch.Injected || !validID(ch.ChangeId) || ch.VersionId == "" ||
		!validID(ch.Creator) || !validID(ch.ACLHeadId) || ch.DataVersion == "" {
		return decoded{}, 0, inputError("native DAG envelope is incomplete or local-only")
	}
	if len(ch.PrevIds) > limits.Parents || len(ch.Records) > limits.Records || len(ch.TraceIds) > limits.Fields {
		return decoded{}, 0, ErrLimit
	}
	e := decoded{id: ch.ChangeId, dataset: ch.Dataset, creator: ch.Creator,
		acl: ch.ACLHeadId, localVersion: ch.VersionId,
		parents: append([]string(nil), ch.PrevIds...),
		missingAncestry: ch.PrevIds == nil || len(ch.PrevIds) == 0}
	seen := make(map[string]bool, len(e.parents))
	for _, parent := range e.parents {
		if !validID(parent) || parent == e.id || seen[parent] {
			return decoded{}, 0, inputError("invalid or duplicate native parent")
		}
		seen[parent] = true
	}
	ids, err := crdt.ResolveRecordIds(ch)
	if err != nil { return decoded{}, 0, fmt.Errorf("%w: %v", ErrInput, err) }
	for _, id := range ids {
		if !validID(id) { return decoded{}, 0, inputError("invalid native record identity") }
	}
	e.nativeIDs = append([]string(nil), ids...)
	metadataBytes := len(ch.SpaceId)+len(ch.ObjectId)+len(ch.Dataset)+len(ch.ChangeId)+
		len(ch.Creator)+len(ch.ACLHeadId)+len(ch.DataVersion)
	for _, parent := range ch.PrevIds { metadataBytes += len(parent)+32 }
	for _, trace := range ch.TraceIds {
		if len(trace) > 1024 { return decoded{}, 0, ErrLimit }
		metadataBytes += len(trace)+32
	}
	for _, id := range ids { metadataBytes += len(id)+32 }
	if metadataBytes > limits.TotalBytes { return decoded{}, 0, ErrLimit }
	if ch.DataVersion != EditorLifecycleDataVersion {
		// Unsupported non-delete operations are retained conflicts. Ordinary
		// permanent delete still wins, including a delete racing before create.
		for i, record := range ch.Records {
			if len(record.Ops) > limits.Fields { return decoded{}, 0, ErrLimit }
			for _, op := range record.Ops {
				if op.Type == crdt.OpDelete {
					e.deletes = append(e.deletes, ids[i])
				} else {
					e.legacyWrites = true
				}
			}
		}
		if len(e.deletes) == 0 { e.legacyWrites = true }
		sort.Strings(e.deletes)
		e.deletes = unique(e.deletes)
		// We deliberately do not interpret arbitrary legacy payloads. Duplicate
		// legacy IDs in a supplied window are refused rather than certifying
		// unexamined payload equality.
		return e, metadataBytes, nil
	}
	if len(ch.Records) == 0 { return decoded{}, 0, ErrInvalidGroup }
	body, err := nativeString(ch.Records[0], editorLifecycleEventField, limits.GroupBytes)
	if err != nil { return decoded{}, 0, err }
	var g Group
	dec := json.NewDecoder(bytes.NewReader(body))
	dec.DisallowUnknownFields()
	if err := dec.Decode(&g); err != nil { return decoded{}, 0, ErrInvalidGroup }
	var extra any
	if err := dec.Decode(&extra); err != io.EOF { return decoded{}, 0, ErrInvalidGroup }
	canonical, err := json.Marshal(g)
	if err != nil || !bytes.Equal(canonical, body) {
		return decoded{}, 0, fmt.Errorf("%w: noncanonical or duplicate payload keys", ErrInvalidGroup)
	}
	if err := validateEditorLifecycleGroup(scope, g, limits); err != nil { return decoded{}, 0, err }
	if len(ch.Records) != 1+len(g.Births) { return decoded{}, 0, ErrInvalidGroup }
	size := len(body)
	for i, birth := range g.Births {
		expected, err := json.Marshal(birth)
		if err != nil { return decoded{}, 0, err }
		actual, err := nativeString(ch.Records[i+1], editorLifecycleBirthField, limits.GroupBytes)
		if err != nil || !bytes.Equal(actual, expected) { return decoded{}, 0, ErrInvalidGroup }
		size += len(actual)
	}
	// Envelope binding excludes AddSeq, ApplySeq, Timestamp and VersionId.
	// Those are local/advisory values, not replicated identities or order.
	header, err := json.Marshal(struct {
		Scope Scope
		ID, Creator, ACL string
		Parents, TraceIDs []string
		Body []byte
	}{scope, e.id, e.creator, e.acl, e.parents, ch.TraceIds, body})
	if err != nil { return decoded{}, 0, err }
	e.binding = header
	e.group = &g
	e.birthIDs = append([]string(nil), ids[1:]...)
	return e, size + len(header) + metadataBytes, nil
}

func validateEditorLifecycleGroup(scope Scope, g Group, l Limits) error {
	bad := func() error { return ErrInvalidGroup }
	// Charge content and conservative JSON/base64 overhead BEFORE marshaling.
	// The actual encoded length is checked again by EncodeRecords/Decode.
	charge := len(g.Epoch)+len(g.InverseOf)+512
	if !validID(g.Epoch) || len(g.Guards) > l.Records || len(g.Writes) > l.Records ||
		len(g.Consumes) > l.Records || len(g.Births) > l.Targets || len(g.Moves) > l.Bindings {
		return bad()
	}
	if g.Kind != Edit && g.Kind != Structural && g.Kind != Undo && g.Kind != Redo { return bad() }
	if (g.Kind == Undo || g.Kind == Redo) != (g.InverseOf != "") { return bad() }
	if g.InverseOf != "" && !validID(g.InverseOf) { return bad() }
	if g.Kind == Edit && (len(g.Births)+len(g.Consumes)+len(g.Moves) != 0) { return bad() }
	if len(g.Writes)+len(g.Births)+len(g.Consumes)+len(g.Moves) == 0 { return bad() }
	guards := make(map[string]Guard, len(g.Guards))
	for _, guard := range g.Guards {
		if !validID(guard.ID) || !validID(guard.StateWriter) || len(guard.Fields) > l.Fields {
			return bad()
		}
		if _, duplicate := guards[guard.ID]; duplicate { return bad() }
		charge += len(guard.ID)+len(guard.StateWriter)+256
		fields := map[string]bool{}
		for _, f := range guard.Fields {
			if !validID(f.Name) || fields[f.Name] || len(f.Value) > l.ValueBytes ||
				(f.Writer != "" && !validID(f.Writer)) || (!f.Present && len(f.Value) != 0) ||
				(f.Present && f.Writer == "") { return bad() }
			charge += len(f.Name)+len(f.Writer)+2*len(f.Value)+256
			if charge > l.GroupBytes { return ErrLimit }
			fields[f.Name] = true
		}
		guards[guard.ID] = guard
	}
	writes := map[string]map[string]bool{}
	for _, w := range g.Writes {
		guard, ok := guards[w.ID]
		if !ok || !validID(w.Field) || len(w.Value) > l.ValueBytes ||
			(!w.Present && len(w.Value) != 0) { return bad() }
		if writes[w.ID] == nil { writes[w.ID] = map[string]bool{} }
		if writes[w.ID][w.Field] { return bad() }
		charge += len(w.ID)+len(w.Field)+2*len(w.Value)+256
		if charge > l.GroupBytes { return ErrLimit }
		writes[w.ID][w.Field] = true
		found := false
		for _, f := range guard.Fields { if f.Name == w.Field { found = true } }
		if !found { return bad() }
	}
	consumes := map[string]bool{}
	for _, id := range g.Consumes {
		guard, ok := guards[id]
		if !ok || !guard.Whole || consumes[id] || len(writes[id]) != 0 { return bad() }
		charge += len(id)+32
		consumes[id] = true
	}
	for _, birth := range g.Births {
		if len(birth.Fields) == 0 || len(birth.Fields) > l.Fields { return bad() }
		if birth.RestoreOf != "" && (g.Kind != Undo && g.Kind != Redo || !validID(birth.RestoreOf)) {
			return bad()
		}
		charge += len(birth.RestoreOf)+256
		names := map[string]bool{}
		for _, f := range birth.Fields {
			if !validID(f.Name) || names[f.Name] || len(f.Bytes) > l.ValueBytes ||
				(!f.Present && len(f.Bytes) != 0) { return bad() }
			charge += len(f.Name)+2*len(f.Bytes)+256
			if charge > l.GroupBytes { return ErrLimit }
			names[f.Name] = true
		}
	}
	markers := map[string]bool{}
	for _, move := range g.Moves {
		if !markerBelongs(move.Marker, scope) || markers[move.Marker] ||
			len(move.Before)>l.Targets || len(move.After)>l.Targets ||
			(len(move.Before)==0 && len(move.After)==0) { return bad() }
		if move.BeforeWriter=="" {
			// Only a new structural capture can request an absent identity.
			// applyEditorLifecycleGroup proves actual table absence atomically.
			if len(move.Before)!=0 || len(move.After)==0 || g.Kind!=Structural { return bad() }
		} else {
			if !validID(move.BeforeWriter) { return bad() }
			// A retained retired identity can only be reactivated through the
			// exact inverse of an applied receipt, never an ordinary capture.
			if len(move.Before)==0 && g.Kind!=Undo && g.Kind!=Redo { return bad() }
		}
		charge += len(move.Marker)+len(move.BeforeWriter)+256
		markers[move.Marker] = true
		before := map[string]bool{}
		for _, id := range move.Before {
			if !validID(id) || before[id] { return bad() }
			charge += len(id)+32
			before[id] = true
		}
		for _, target := range move.After {
			charge += len(target.ID)+128
			if (target.ID != "") == (target.Birth != nil) { return bad() }
			if target.ID != "" && !validID(target.ID) { return bad() }
			if target.Birth != nil && (*target.Birth < 0 || *target.Birth >= len(g.Births)) { return bad() }
		}
	}
	if charge > l.GroupBytes { return ErrLimit }
	return nil
}

