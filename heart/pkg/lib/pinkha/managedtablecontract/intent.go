package managedtablecontract

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"io"
	"strings"
	"unicode/utf8"

	"github.com/anyproto/anytype-heart/pb"
)

const (
	RowHeaderContract            = "pinkha-heart-owned-table-row-header-v1"
	RowHeaderOperation           = "set-existing-row-header"
	MaximumIntentRequestBytes    = 8 << 20
	MaximumIntentOperationBytes  = 16 << 10
	maximumIntentIdentifierBytes = 4096
	maximumIntentHeads           = 128
	maximumIntentComparisons     = 4096
)

var ErrIntent = errors.New("Heart table intent: invalid immutable intent")

// IntentCapture is comparison data decoded from the retained original request.
// Decoding does not admit an owner, validate a model rewrite, or grant Apply.
// In particular, ModelComparisons must still pass the original native model and
// unknown-history preservation checks before any future public writer exists.
type IntentCapture struct {
	Contract         string
	OperationID      string
	AccountID        string
	SpaceID          string
	ObjectID         string
	RootID           string
	RootSHA256       string
	ExpectedHeadIDs  []string
	TableID          string
	OperationBytes   []byte
	ModelComparisons []byte
}

type RowHeaderIntentOperation struct {
	Kind     string
	RowID    string
	IsHeader bool
}

func validIntentIdentifier(value string) bool {
	return value != "" && len(value) <= maximumIntentIdentifierBytes &&
		utf8.ValidString(value) && !strings.ContainsRune(value, 0)
}

func closedIntentObject(raw []byte, names ...string) (map[string]json.RawMessage, error) {
	if len(raw) == 0 || !utf8.Valid(raw) {
		return nil, ErrIntent
	}
	allowed := make(map[string]bool, len(names))
	for _, name := range names {
		allowed[name] = true
	}
	d := json.NewDecoder(bytes.NewReader(raw))
	first, err := d.Token()
	if err != nil || first != json.Delim('{') {
		return nil, ErrIntent
	}
	values := make(map[string]json.RawMessage, len(names))
	for d.More() {
		keyToken, err := d.Token()
		key, ok := keyToken.(string)
		if err != nil || !ok || !allowed[key] || values[key] != nil {
			return nil, ErrIntent
		}
		var value json.RawMessage
		if d.Decode(&value) != nil {
			return nil, ErrIntent
		}
		values[key] = value
	}
	last, err := d.Token()
	if err != nil || last != json.Delim('}') || len(values) != len(names) {
		return nil, ErrIntent
	}
	var trailing json.RawMessage
	if d.Decode(&trailing) != io.EOF {
		return nil, ErrIntent
	}
	return values, nil
}

func intentString(raw []byte) (string, error) {
	var value string
	if len(raw) < 2 || raw[0] != '"' || json.Unmarshal(raw, &value) != nil || !validIntentIdentifier(value) {
		return "", ErrIntent
	}
	return value, nil
}

func lowerSHA256(value string) bool {
	if len(value) != 64 || strings.ToLower(value) != value {
		return false
	}
	decoded, err := hex.DecodeString(value)
	return err == nil && len(decoded) == sha256.Size
}

func validIntentHeads(heads []string) bool {
	if len(heads) == 0 || len(heads) > maximumIntentHeads {
		return false
	}
	seen := make(map[string]bool, len(heads))
	for _, head := range heads {
		if !validIntentIdentifier(head) || seen[head] {
			return false
		}
		seen[head] = true
	}
	return true
}

func DecodeRowHeaderOperation(raw []byte) (RowHeaderIntentOperation, error) {
	var operation RowHeaderIntentOperation
	if len(raw) > MaximumIntentOperationBytes {
		return operation, ErrIntent
	}
	fields, err := closedIntentObject(raw, "kind", "rowID", "isHeader")
	if err != nil {
		return operation, err
	}
	if operation.Kind, err = intentString(fields["kind"]); err != nil || operation.Kind != RowHeaderOperation {
		return RowHeaderIntentOperation{}, ErrIntent
	}
	if operation.RowID, err = intentString(fields["rowID"]); err != nil {
		return RowHeaderIntentOperation{}, err
	}
	if !bytes.Equal(fields["isHeader"], []byte("true")) && !bytes.Equal(fields["isHeader"], []byte("false")) {
		return RowHeaderIntentOperation{}, ErrIntent
	}
	operation.IsHeader = bytes.Equal(fields["isHeader"], []byte("true"))
	return operation, nil
}

// IntentForRetainedRequest hashes the exact original request bytes. It never
// reserializes the request or invents a new operation ID/CAS on recovery.
func IntentForRetainedRequest(raw []byte) (*pb.ManagedTableIntent, IntentCapture, error) {
	var capture IntentCapture
	if len(raw) == 0 || len(raw) > MaximumIntentRequestBytes {
		return nil, capture, ErrIntent
	}
	fields, err := closedIntentObject(raw, "contract", "operationID", "accountID", "spaceID", "objectID", "rootID", "rootSHA256", "expectedHeadIDs", "tableID", "operation", "knownModelComparisons")
	if err != nil {
		return nil, capture, err
	}
	stringsByName := map[string]*string{
		"contract": &capture.Contract, "operationID": &capture.OperationID,
		"accountID": &capture.AccountID, "spaceID": &capture.SpaceID,
		"objectID": &capture.ObjectID, "rootID": &capture.RootID,
		"rootSHA256": &capture.RootSHA256, "tableID": &capture.TableID,
	}
	for name, value := range stringsByName {
		*value, err = intentString(fields[name])
		if err != nil {
			return nil, IntentCapture{}, err
		}
	}
	if capture.Contract != RowHeaderContract || !lowerSHA256(capture.OperationID) || !lowerSHA256(capture.RootSHA256) {
		return nil, IntentCapture{}, ErrIntent
	}
	if json.Unmarshal(fields["expectedHeadIDs"], &capture.ExpectedHeadIDs) != nil || !validIntentHeads(capture.ExpectedHeadIDs) {
		return nil, IntentCapture{}, ErrIntent
	}
	if _, err = DecodeRowHeaderOperation(fields["operation"]); err != nil {
		return nil, IntentCapture{}, err
	}
	// These are exact captured comparison bytes, not permission to normalize or
	// write them. The real owner/model admission is deliberately still required.
	var comparisons []json.RawMessage
	if json.Unmarshal(fields["knownModelComparisons"], &comparisons) != nil ||
		len(comparisons) == 0 || len(comparisons) > maximumIntentComparisons {
		return nil, IntentCapture{}, ErrIntent
	}
	for _, comparison := range comparisons {
		if len(comparison) == 0 || comparison[0] != '{' {
			return nil, IntentCapture{}, ErrIntent
		}
	}
	capture.OperationBytes = bytes.Clone(fields["operation"])
	capture.ModelComparisons = bytes.Clone(fields["knownModelComparisons"])
	digest := sha256.Sum256(raw)
	intent := &pb.ManagedTableIntent{
		Contract: capture.Contract, OperationId: capture.OperationID,
		RequestSha256: bytes.Clone(digest[:]), AccountId: capture.AccountID,
		SpaceId: capture.SpaceID, ObjectId: capture.ObjectID, RootId: capture.RootID,
		ExpectedHeadIds: append([]string(nil), capture.ExpectedHeadIDs...), TableId: capture.TableID,
		OperationBytes: bytes.Clone(capture.OperationBytes),
	}
	return intent, capture, ValidateIntent(intent)
}

// ValidateIntent checks the known private schema only. It is not an unknown-wire
// preservation witness or a substitute for current session/ACL/history checks.
func ValidateIntent(intent *pb.ManagedTableIntent) error {
	if intent == nil || intent.Contract != RowHeaderContract || !lowerSHA256(intent.OperationId) ||
		len(intent.RequestSha256) != sha256.Size || !validIntentIdentifier(intent.AccountId) ||
		!validIntentIdentifier(intent.SpaceId) || !validIntentIdentifier(intent.ObjectId) ||
		!validIntentIdentifier(intent.RootId) || !validIntentIdentifier(intent.TableId) || !validIntentHeads(intent.ExpectedHeadIds) {
		return ErrIntent
	}
	_, err := DecodeRowHeaderOperation(intent.OperationBytes)
	return err
}

// CloneIntent prevents caller buffers from altering a pending one-Apply handoff.
// Nil stays nil, keeping every old Apply and unrelated snapshot unstamped.
func CloneIntent(intent *pb.ManagedTableIntent) *pb.ManagedTableIntent {
	if intent == nil {
		return nil
	}
	clone := *intent
	clone.RequestSha256 = bytes.Clone(intent.RequestSha256)
	clone.ExpectedHeadIds = append([]string(nil), intent.ExpectedHeadIds...)
	clone.OperationBytes = bytes.Clone(intent.OperationBytes)
	return &clone
}
