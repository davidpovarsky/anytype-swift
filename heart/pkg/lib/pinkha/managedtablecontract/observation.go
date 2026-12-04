//go:build pinkha_loaded_account_witness

// Package managedtablecontract describes a detached observation of an already
// loaded original Heart object. No value in this package is write authority.
package managedtablecontract

import (
	"encoding/json"
	"errors"
	"io"
	"strings"
	"unicode/utf8"
)

const (
	ObservationContract    = "pinkha-heart-owned-table-observation-v1"
	MaximumRequestBytes    = 16 << 10
	MaximumTokenBytes      = 16 << 10
	MaximumIdentifierBytes = 4096
	MaximumNodes           = 4096
	MaximumDepth           = 64
	MaximumBlockBytes      = 256 << 10
	MaximumModelBytes      = 4 << 20
	MaximumNativeRootBytes = 256 << 10
	MaximumHeads           = 128
	MaximumResponseBytes   = 8 << 20
)

var (
	ErrRequest     = errors.New("Heart table observation: invalid closed request")
	ErrUnavailable = errors.New("Heart table observation: original loaded owner required")
	ErrBusy        = errors.New("Heart table observation: original owner is busy")
	ErrOwner       = errors.New("Heart table observation: original owner changed or mismatched")
	ErrPermission  = errors.New("Heart table observation: current native read permission required")
	ErrTopology    = errors.New("Heart table observation: invalid native block topology")
	ErrBounds      = errors.New("Heart table observation: bounded capture exceeded")
)

type Request struct {
	Contract  string `json:"contract"`
	AccountID string `json:"accountID"`
	SpaceID   string `json:"spaceID"`
	ObjectID  string `json:"objectID"`
	TableID   string `json:"tableID"`
}

func ValidIdentifier(value string) bool {
	return value != "" && len(value) <= MaximumIdentifierBytes &&
		utf8.ValidString(value) && !strings.ContainsRune(value, 0)
}

func (r Request) Validate() error {
	if r.Contract != ObservationContract || !ValidIdentifier(r.AccountID) ||
		!ValidIdentifier(r.SpaceID) || !ValidIdentifier(r.ObjectID) || !ValidIdentifier(r.TableID) {
		return ErrRequest
	}
	return nil
}

func ValidateToken(token string) error {
	if token == "" || len(token) > MaximumTokenBytes || !utf8.ValidString(token) ||
		strings.ContainsRune(token, 0) {
		return ErrRequest
	}
	return nil
}

// DecodeRequest rejects duplicate keys as well as unknown keys. Standard
// DisallowUnknownFields alone would accept repeated authority-comparison keys.
func DecodeRequest(raw string) (Request, error) {
	var result Request
	if len(raw) == 0 || len(raw) > MaximumRequestBytes || !utf8.ValidString(raw) {
		return result, ErrRequest
	}
	decoder := json.NewDecoder(strings.NewReader(raw))
	first, err := decoder.Token()
	if err != nil || first != json.Delim('{') {
		return result, ErrRequest
	}
	fields := map[string]*string{
		"contract": &result.Contract, "accountID": &result.AccountID,
		"spaceID": &result.SpaceID, "objectID": &result.ObjectID, "tableID": &result.TableID,
	}
	seen := make(map[string]bool, len(fields))
	for decoder.More() {
		keyToken, err := decoder.Token()
		key, ok := keyToken.(string)
		destination, known := fields[key]
		if err != nil || !ok || !known || seen[key] {
			return Request{}, ErrRequest
		}
		// Decode into *string through an interface-free value: JSON null is not
		// an omitted or empty comparison value.
		var value json.RawMessage
		if err := decoder.Decode(&value); err != nil || len(value) < 2 || value[0] != '"' {
			return Request{}, ErrRequest
		}
		if err := json.Unmarshal(value, destination); err != nil {
			return Request{}, ErrRequest
		}
		seen[key] = true
	}
	last, err := decoder.Token()
	if err != nil || last != json.Delim('}') || len(seen) != len(fields) {
		return Request{}, ErrRequest
	}
	var trailing json.RawMessage
	if err := decoder.Decode(&trailing); err != io.EOF {
		return Request{}, ErrRequest
	}
	if err := result.Validate(); err != nil {
		return Request{}, err
	}
	return result, nil
}

type NativeBlock struct {
	ID          string   `json:"id"`
	ParentID    string   `json:"parentID"`
	ChildrenIDs []string `json:"childrenIDs"`
	ModelProto  []byte   `json:"modelProto"`
	ModelSHA256 string   `json:"modelSHA256"`
}

type Cell struct {
	ID       string `json:"id"`
	ColumnID string `json:"columnID"`
}

type Row struct {
	ID       string `json:"id"`
	IsHeader bool   `json:"isHeader"`
	Cells    []Cell `json:"cells"`
}

type Topology struct {
	ColumnsLayoutID string   `json:"columnsLayoutID"`
	RowsLayoutID    string   `json:"rowsLayoutID"`
	ColumnIDs       []string `json:"columnIDs"`
	Rows            []Row    `json:"rows"`
}

type Snapshot struct {
	RootBlockID       string        `json:"rootBlockID"`
	TableID           string        `json:"tableID"`
	Blocks            []NativeBlock `json:"blocks"`
	Supported         bool          `json:"supported"`
	UnsupportedReason string        `json:"unsupportedReason"`
	Topology          *Topology     `json:"topology"`
}

type Revision struct {
	RootID           string   `json:"rootID"`
	RootRaw          []byte   `json:"rootRaw"`
	RootSHA256       string   `json:"rootSHA256"`
	HeadIDs          []string `json:"headIDs"`
	DocumentChangeID string   `json:"documentChangeID"`
	ACLID            string   `json:"aclID"`
	ACLHeadID        string   `json:"aclHeadID"`
	LocalPermission  string   `json:"localPermission"`
}

type Capabilities struct {
	ObservationAvailable              bool     `json:"observationAvailable"`
	AlreadyLoaded                     bool     `json:"alreadyLoaded"`
	AccountSessionAuthorizedAtCapture bool     `json:"accountSessionAuthorizedAtCapture"`
	ACLReadAuthorizedAtCapture        bool     `json:"aclReadAuthorizedAtCapture"`
	KnownModelFieldsOnly              bool     `json:"knownModelFieldsOnly"`
	ReadOnly                          bool     `json:"readOnly"`
	MutationAvailable                 bool     `json:"mutationAvailable"`
	RuntimeQualified                  bool     `json:"runtimeQualified"`
	Activated                         bool     `json:"activated"`
	RemoteFreshnessEstablished        bool     `json:"remoteFreshnessEstablished"`
	StatePersistenceVerified          bool     `json:"statePersistenceVerified"`
	UnknownWirePreservationVerified   bool     `json:"unknownWirePreservationVerified"`
	Operations                        []string `json:"operations"`
}

type Observation struct {
	Contract     string       `json:"contract"`
	State        string       `json:"state"`
	AccountID    string       `json:"accountID"`
	SpaceID      string       `json:"spaceID"`
	ObjectID     string       `json:"objectID"`
	TableID      string       `json:"tableID"`
	Revision     Revision     `json:"revision"`
	Snapshot     Snapshot     `json:"snapshot"`
	Capabilities Capabilities `json:"capabilities"`
}

func NewObservation(request Request) *Observation {
	return &Observation{
		Contract: ObservationContract, State: "observed-read-only",
		AccountID: request.AccountID, SpaceID: request.SpaceID,
		ObjectID: request.ObjectID, TableID: request.TableID,
		Capabilities: Capabilities{
			ObservationAvailable: true, KnownModelFieldsOnly: true,
			ReadOnly: true, Operations: []string{},
		},
	}
}

func EncodeObservation(result *Observation) (string, error) {
	if result == nil || result.Contract != ObservationContract || result.State != "observed-read-only" ||
		!result.Capabilities.ObservationAvailable || !result.Capabilities.ReadOnly ||
		!result.Capabilities.KnownModelFieldsOnly || result.Capabilities.Operations == nil ||
		len(result.Capabilities.Operations) != 0 || result.Capabilities.RemoteFreshnessEstablished ||
		!result.Capabilities.AlreadyLoaded || !result.Capabilities.AccountSessionAuthorizedAtCapture ||
		!result.Capabilities.ACLReadAuthorizedAtCapture || result.Capabilities.MutationAvailable ||
		result.Capabilities.RuntimeQualified || result.Capabilities.Activated ||
		result.Capabilities.StatePersistenceVerified || result.Capabilities.UnknownWirePreservationVerified {
		return "", ErrOwner
	}
	raw, err := json.Marshal(result)
	if err != nil {
		return "", err
	}
	if len(raw) > MaximumResponseBytes {
		return "", ErrBounds
	}
	return string(raw), nil
}
