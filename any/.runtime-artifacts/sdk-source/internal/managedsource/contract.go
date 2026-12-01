// Package managedsource binds a source key to the original deterministic native tree.
package managedsource

import (
	"bytes"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"sort"
	"strings"
	"unicode/utf8"
)

const Contract = "pinkha-managed-source-document-v1"
const ChangeType = "itorah-managed-source-document-v1"
const MaxRootBytes = 65536
const MaxEntryBytes = 2 << 20

var (
	ErrCapacity        = errors.New("managed source: bounded native evidence capacity exceeded")
	ErrNotDocument     = errors.New("managed source: native object has a different class")
	ErrInvalid         = errors.New("managed source: invalid bounded input")
	ErrScope           = errors.New("managed source: native authority differs")
	ErrCollision       = errors.New("managed source: operation binds different input")
	ErrConflict        = errors.New("managed source: source or projection conflict")
	ErrUnknown         = errors.New("managed source: native outcome unresolved")
	ErrHistoryCapacity = fmt.Errorf("%w: full native history exceeds bounded verification capacity", ErrUnknown)
	ErrReadCapacity    = fmt.Errorf("%w: streaming verification metadata exceeds bounded capacity", ErrUnknown)
	ErrCorrupt         = errors.New("managed source: invalid native evidence")
	ErrNotFound        = errors.New("managed source: operation absent in this native database")
	ErrObsolete        = errors.New("managed source: original prepared envelope is obsolete")
)

type Key struct {
	ProviderID      string `json:"providerId"`
	WorkspaceID     string `json:"workspaceId"`
	SourceNamespace string `json:"sourceNamespace"`
	SourceID        string `json:"sourceId"`
}
type Scope struct {
	AccountID string `json:"accountId"`
	NetworkID string `json:"networkId"`
	SpaceID   string `json:"spaceId"`
	Key       Key    `json:"source"`
}
type Identity struct {
	Contract     string `json:"contract"`
	Scope        Scope  `json:"scope"`
	Digest       string `json:"digest"`
	LogicalID    string `json:"logicalId"`
	ProjectionID string `json:"projectionId"`
}
type Reference struct {
	LogicalID    string `json:"logicalId"`
	ObjectID     string `json:"objectId"`
	ProjectionID string `json:"projectionId"`
	Revision     string `json:"revision"`
}
type Input struct {
	Source      Key        `json:"source"`
	OperationID string     `json:"operationId"`
	PayloadHash string     `json:"payloadHash"`
	SourceHash  string     `json:"sourceHash"`
	Title       string     `json:"title"`
	Paragraph   string     `json:"paragraph"`
	Previous    *Reference `json:"previous,omitempty"`
}
type Binding struct {
	Identity           Identity `json:"identity"`
	Input              Input    `json:"input"`
	Fingerprint        string   `json:"fingerprint"`
	ContentFingerprint string   `json:"contentFingerprint"`
}

func validString(value string, maximum int) bool {
	return value != "" && len(value) <= maximum && utf8.ValidString(value) && !strings.ContainsRune(value, 0)
}
func ValidHash(value string) bool {
	raw, err := hex.DecodeString(value)
	return err == nil && len(raw) == 32 && hex.EncodeToString(raw) == value
}
func Hash(parts ...string) string {
	h := sha256.New()
	for _, part := range parts {
		var size [8]byte
		binary.BigEndian.PutUint64(size[:], uint64(len(part)))
		h.Write(size[:])
		h.Write([]byte(part))
	}
	return hex.EncodeToString(h.Sum(nil))
}
func NewIdentity(account, network, space string, key Key) (Identity, error) {
	for _, value := range []string{account, network, space, key.ProviderID, key.WorkspaceID, key.SourceNamespace, key.SourceID} {
		if !validString(value, 8192) {
			return Identity{}, ErrInvalid
		}
	}
	digest := Hash(Contract, account, network, space, key.ProviderID, key.WorkspaceID, key.SourceNamespace, key.SourceID)
	uuid, _ := hex.DecodeString(digest[:32])
	uuid[6] = (uuid[6] & 15) | 0x80
	uuid[8] = (uuid[8] & 63) | 0x80
	logical := fmt.Sprintf("%x-%x-%x-%x-%x", uuid[:4], uuid[4:6], uuid[6:8], uuid[8:10], uuid[10:])
	identity := Identity{Contract: Contract, Scope: Scope{account, network, space, key}, Digest: digest,
		LogicalID: logical, ProjectionID: "source_" + digest}
	raw, _ := json.Marshal(identity)
	if len(raw) > MaxRootBytes {
		return Identity{}, ErrInvalid
	}
	return identity, nil
}
func (id Identity) Validate() error {
	actual, err := NewIdentity(id.Scope.AccountID, id.Scope.NetworkID, id.Scope.SpaceID, id.Scope.Key)
	if err != nil || actual != id {
		return ErrScope
	}
	return nil
}
func RootPayload(id Identity) ([]byte, error) {
	if err := id.Validate(); err != nil {
		return nil, err
	}
	return json.Marshal(id)
}
func ParseRootPayload(raw []byte) (Identity, error) {
	var id Identity
	if len(raw) == 0 || len(raw) > MaxRootBytes {
		return id, ErrCorrupt
	}
	decoder := json.NewDecoder(bytes.NewReader(raw))
	decoder.DisallowUnknownFields()
	if decoder.Decode(&id) != nil || id.Validate() != nil {
		return Identity{}, ErrCorrupt
	}
	canonical, _ := json.Marshal(id)
	if !bytes.Equal(canonical, raw) {
		return Identity{}, ErrCorrupt
	}
	return id, nil
}
func NewBinding(identity Identity, input Input) (Binding, error) {
	if input.Previous != nil {
		copied := *input.Previous
		input.Previous = &copied
	}
	if identity.Validate() != nil || identity.Scope.Key != input.Source {
		return Binding{}, ErrScope
	}
	if !validString(input.OperationID, 8192) || !ValidHash(input.PayloadHash) || !ValidHash(input.SourceHash) ||
		!utf8.ValidString(input.Title) || strings.TrimSpace(input.Title) == "" || len(input.Title) > 512 ||
		strings.ContainsRune(input.Title, 0) || !utf8.ValidString(input.Paragraph) || len(input.Paragraph) > 65536 ||
		strings.ContainsRune(input.Paragraph, 0) {
		return Binding{}, ErrInvalid
	}
	if prior := input.Previous; prior != nil {
		if prior.LogicalID != identity.LogicalID || prior.ProjectionID != identity.ProjectionID ||
			!validString(prior.ObjectID, 1024) || !ValidHash(prior.Revision) {
			return Binding{}, ErrScope
		}
	}
	if input.Previous != nil {
		root, err := NativeRoot(identity)
		if err != nil || input.Previous.ObjectID != root.Id {
			return Binding{}, ErrScope
		}
	}
	canonical, err := json.Marshal(input)
	if err != nil || len(canonical) > MaxEntryBytes/2 {
		return Binding{}, ErrInvalid
	}
	return Binding{Identity: identity, Input: input,
		Fingerprint:        Hash(Contract+"/operation", identity.Digest, string(canonical)),
		ContentFingerprint: Hash(Contract+"/content", identity.Digest, input.SourceHash, input.Title, input.Paragraph)}, nil
}
func (b Binding) Validate() error {
	actual, err := NewBinding(b.Identity, b.Input)
	if err != nil || actual.Fingerprint != b.Fingerprint || actual.ContentFingerprint != b.ContentFingerprint {
		return ErrCorrupt
	}
	return nil
}
func SameBinding(a, b Binding) bool {
	first, _ := json.Marshal(a)
	second, _ := json.Marshal(b)
	return bytes.Equal(first, second)
}
func Revision(identity Identity, objectID string, heads []string) (string, error) {
	if identity.Validate() != nil || !validString(objectID, 1024) || len(heads) == 0 || len(heads) > 32 {
		return "", ErrCorrupt
	}
	sorted := append([]string(nil), heads...)
	sort.Strings(sorted)
	parts := []string{Contract + "/revision", identity.Digest, objectID, identity.ProjectionID}
	for i, head := range sorted {
		if !validString(head, 1024) || (i > 0 && head == sorted[i-1]) {
			return "", ErrCorrupt
		}
		parts = append(parts, head)
	}
	return Hash(parts...), nil
}
func TraceIDs(binding Binding, stage string) []string {
	prior := "none"
	if binding.Input.Previous != nil {
		prior = binding.Input.Previous.Revision
	}
	return []string{
		Contract + "/scope/" + binding.Identity.Digest,
		Contract + "/operation/" + Hash(binding.Input.OperationID),
		Contract + "/input/" + binding.Fingerprint,
		Contract + "/content/" + binding.ContentFingerprint,
		Contract + "/source/" + binding.Input.SourceHash,
		Contract + "/payload/" + binding.Input.PayloadHash,
		Contract + "/previous/" + prior,
		Contract + "/stage/" + stage,
	}
}
