// Package structural is an unregistered, bounded candidate projection for native
// compound editor events. It does not authenticate a DAG, authorize a writer,
// certify an editor view, or commit a database transaction. The integration
// caller must supply a verified checkpoint and native envelopes from one object.
// No existing CRDT handler, tombstone rule, or runtime capability is changed.
package structural

import (
	"bytes"
	"encoding/base64"
	"errors"
	"fmt"
	"strings"
	"unicode/utf8"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
)

const DataVersion = "pinkha-structural-group-v1"

type Kind string

const (
	Edit       Kind = "edit"
	Structural Kind = "structural"
	Undo       Kind = "undo"
	Redo       Kind = "redo"
)

type Status string

const (
	Applied   Status = "applied-provisionally"
	Conflict  Status = "conflict"
	Pending   Status = "pending"
	Tombstone Status = "permanent-tombstone"
)

type Code string

const (
	MissingAncestry Code = "missing-native-ancestry"
	MissingParent   Code = "missing-native-parent"
	Unsupported    Code = "unsupported-legacy-edit"
	WrongEpoch     Code = "wrong-causal-epoch"
	Precondition   Code = "precondition-changed"
	ConcurrentEdit Code = "concurrent-edit"
	AbsentRecord   Code = "record-not-active"
	Permanent      Code = "permanent-tombstone"
	RejectedOrigin Code = "inverse-origin-not-applied"
	InvalidInverse Code = "inverse-does-not-match-receipt"
)

var (
	ErrInput              = errors.New("structural: invalid native input")
	ErrScope              = errors.New("structural: wrong native scope")
	ErrCollision          = errors.New("structural: conflicting immutable change identity")
	ErrLimit              = errors.New("structural: bounded checkpoint required")
	ErrInvalidCheckpoint  = errors.New("structural: invalid checkpoint")
	ErrInvalidGroup       = errors.New("structural: invalid compound group")
	ErrUnsupportedInverse = errors.New("structural: unsupported inverse")
)

// Limits bound this reference fold. Project recomputes the supplied finite
// window; it is not an incremental keystroke implementation. A future verified
// checkpoint integration must compact a stable causal prefix before these
// limits are exceeded. Exceeding a bound refuses, never truncates, the result.
type Limits struct {
	Events, Parents, Records, Fields, Bindings, Targets int
	GroupBytes, ValueBytes, TotalBytes, CheckpointIDs int
}

func DefaultLimits() Limits {
	return Limits{
		Events: 256, Parents: 32, Records: 2048, Fields: 128,
		Bindings: 1024, Targets: 32, GroupBytes: 262144,
		ValueBytes: 65536, TotalBytes: 8388608, CheckpointIDs: 4096,
	}
}

func (l Limits) valid() bool {
	d := DefaultLimits()
	return l.Events > 0 && l.Events <= d.Events &&
		l.Parents > 0 && l.Parents <= d.Parents &&
		l.Records > 0 && l.Records <= d.Records &&
		l.Fields > 0 && l.Fields <= d.Fields &&
		l.Bindings > 0 && l.Bindings <= d.Bindings &&
		l.Targets > 0 && l.Targets <= d.Targets &&
		l.GroupBytes > 0 && l.GroupBytes <= d.GroupBytes &&
		l.ValueBytes > 0 && l.ValueBytes <= d.ValueBytes &&
		l.TotalBytes > 0 && l.TotalBytes <= d.TotalBytes &&
		l.CheckpointIDs > 0 && l.CheckpointIDs <= d.CheckpointIDs
}

type Scope struct {
	SpaceID, ObjectID, Dataset string
}

// Field.Value is an opaque, owned byte string from the editor adapter. Unknown
// fields are copied without interpretation. This package does not claim that
// those bytes are valid native text, markup, topology, or anyenc field values.
type Field struct {
	Present bool
	Value   []byte
	Writer  string // stable native change CID, never a peer-local VersionId
}

type Row struct {
	ID, OriginID, BirthCID, StateWriter string
	Active, PermanentlyDeleted         bool
	Fields                             map[string]Field
}

type Binding struct {
	Marker, Writer string
	Targets        []string
}

// Checkpoint is DATA, not an authorization token. Ancestors must be the verified
// complete covered prefix of Activation, including Activation itself. Rows and
// bindings must be the exact native projection at that prefix. Constructing this
// value does not establish either fact. Native checkpoint verification and
// durable storage are deliberately outside this unregistered component.
type Checkpoint struct {
	Scope          Scope
	Activation     string
	Ancestors      []string
	Rows           []Row
	Bindings       []Binding
	PermanentIDs   []string
}

type ExpectedField struct {
	Name, Writer string
	Present      bool
	Value        []byte
}

type Guard struct {
	ID, StateWriter string
	Whole           bool
	Fields          []ExpectedField
}

type Write struct {
	ID, Field string
	Present   bool
	Value     []byte
}

type Value struct {
	Name    string
	Present bool
	Bytes   []byte
}

type Birth struct {
	// RestoreOf is permitted only in a receipt-exact Undo/Redo. It preserves
	// the logical record lineage while ResolveRecordIds supplies a NEW ID.
	RestoreOf string
	Fields    []Value
}

type Target struct {
	ID    string
	Birth *int // zero-based index in Group.Births; exactly one of ID/Birth
}

type Move struct {
	Marker, BeforeWriter string
	Before               []string
	After                []Target
}

// Group is the proposed closed payload grammar, not an activated wire version.
// All fields are included by encoding/json, including empty/nil values. Decode
// requires exact canonical JSON, rejecting unknown and duplicate keys as well
// as alternate encodings. Native record zero stores Group; subsequent empty-ID
// records store each Birth. Both copies must agree byte for byte.
type Group struct {
	Epoch, InverseOf string
	Kind             Kind
	Guards           []Guard
	Writes           []Write
	Births           []Birth
	Consumes         []string
	Moves            []Move
}

type Outcome struct {
	ChangeID string
	Status   Status
	Code     Code
	Related  []string
}

type Projection struct {
	Rows               []Row
	Bindings           []Binding
	UnavailableMarkers []string
	PermanentIDs       []string
	Outcomes           []Outcome
	Frontier           []string
	// A local append is never final global conflict acceptance. A newly
	// delivered concurrent event can change this complete-window projection.
	Provisional bool
	Work        Work
	receipts    map[string]receipt
	epoch       string
}

type Work struct {
	InputChanges, UniqueChanges, AncestorEdges, CandidateRowsCopied int
}

type decoded struct {
	id, dataset, creator, acl string
	parents                  []string
	localVersion             crdt.VersionId // never used for replicated decisions
	group                    *Group
	birthIDs                 []string
	nativeIDs                []string
	binding                  []byte
	deletes                  []string
	legacyWrites             bool
	missingAncestry           bool
}

type receipt struct {
	id    string
	group Group
	before, after map[string]Row
	beforeBindings, afterBindings map[string]Binding
	birthIDs []string
}

func validID(s string) bool {
	if s == "" || len(s) > 1024 || !utf8.ValidString(s) || strings.ContainsRune(s, 0) {
		return false
	}
	return true
}

func validScope(s Scope) bool {
	return validID(s.SpaceID) && validID(s.ObjectID) && validID(s.Dataset)
}

// markerBelongs implements the existing Swift v1 marker's exact ASCII spelling:
// pinkha-anchor://v1/<base64url UTF8 space>/<base64url UTF8 object>/<lower UUID>.
// It does not mint an association or accept a foreign marker by rebinding it.
func markerBelongs(marker string, scope Scope) bool {
	if len(marker) > 2800 || !strings.HasPrefix(marker, "pinkha-anchor://v1/") {
		return false
	}
	parts := strings.Split(strings.TrimPrefix(marker, "pinkha-anchor://v1/"), "/")
	if len(parts) != 3 || len(parts[2]) != 36 {
		return false
	}
	for i, c := range parts[2] {
		if i == 8 || i == 13 || i == 18 || i == 23 {
			if c != '-' { return false }
		} else if !(c >= '0' && c <= '9' || c >= 'a' && c <= 'f') {
			return false
		}
	}
	ids := []string{scope.SpaceID, scope.ObjectID}
	for i := 0; i < 2; i++ {
		raw, err := base64.RawURLEncoding.DecodeString(parts[i])
		if err != nil || !validID(string(raw)) || string(raw) != ids[i] ||
			base64.RawURLEncoding.EncodeToString(raw) != parts[i] {
			return false
		}
	}
	return true
}

func fieldEqual(a, b Field) bool {
	return a.Present == b.Present && a.Writer == b.Writer && bytes.Equal(a.Value, b.Value)
}

func cloneField(f Field) Field {
	f.Value = bytes.Clone(f.Value)
	return f
}

func cloneRow(r Row) Row {
	f := make(map[string]Field, len(r.Fields))
	for k, v := range r.Fields { f[k] = cloneField(v) }
	r.Fields = f
	return r
}

func cloneBinding(b Binding) Binding {
	b.Targets = append([]string(nil), b.Targets...)
	return b
}

func inputError(format string, args ...any) error {
	return fmt.Errorf("%w: %s", ErrInput, fmt.Sprintf(format, args...))
}
