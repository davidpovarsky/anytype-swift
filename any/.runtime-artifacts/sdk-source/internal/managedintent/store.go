// Package managedintent owns the destination-local creation write-ahead ledger.
// It is part of the existing SDK database, not a document projection or sync
// queue. Every immutable signed envelope is checkpointed before native append.
package managedintent

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"strings"
	"unicode/utf8"

	anystore "github.com/anyproto/any-store/v2"
	"github.com/anyproto/any-store/v2/anyenc"
)

const Contract = "pinkha-managed-document-creation-v2"
const maxEntryBytes = 1 << 20

var (
	ErrInvalid    = errors.New("managed creation: invalid bounded input")
	ErrScope      = errors.New("managed creation: account or Space differs")
	ErrCollision  = errors.New("managed creation: logical identity already binds different input")
	ErrCorrupt    = errors.New("managed creation: invalid prepared native envelope")
	ErrObsolete   = errors.New("managed creation: prepared native history is obsolete")
	ErrNoIdentity = errors.New("managed creation: legacy root has no logical identity")
	ErrNotFound   = errors.New("managed creation: intent absent in this native database")
)

type Input struct {
	LogicalID        string
	Title            string
	InitialParagraph string
}
type Binding struct {
	AccountID   string `json:"accountId"`
	SpaceID     string `json:"spaceId"`
	LogicalID   string `json:"logicalId"`
	Fingerprint string `json:"fingerprint"`
}
type Metadata struct {
	Contract    string `json:"contract"`
	LogicalID   string `json:"logicalId"`
	Fingerprint string `json:"fingerprint"`
}
type Prepared struct {
	Binding      Binding             `json:"binding"`
	Stage        string              `json:"stage"`
	ObjectID     string              `json:"objectId"`
	ChangeID     string              `json:"changeId"`
	Raw          []byte              `json:"raw"`
	Payload      []byte              `json:"payload,omitempty"`
	Timestamp    int64               `json:"timestamp"`
	ParentID     string              `json:"parentId,omitempty"`
	RecordIDs    []string            `json:"recordIds,omitempty"`
	Dependencies map[string][]string `json:"dependencies,omitempty"`
}
type Store struct {
	db             anystore.DB
	coll           anystore.Collection
	account, space string
}

func ValidLogicalID(value string) bool {
	if len(value) != 36 || value[8] != '-' || value[13] != '-' || value[18] != '-' || value[23] != '-' {
		return false
	}
	raw := strings.ReplaceAll(value, "-", "")
	decoded, err := hex.DecodeString(raw)
	return err == nil && len(decoded) == 16 && hex.EncodeToString(decoded) == raw && raw != strings.Repeat("0", 32)
}
func ValidFingerprint(value string) bool {
	decoded, err := hex.DecodeString(value)
	return err == nil && len(decoded) == 32 && hex.EncodeToString(decoded) == value
}
func NewBinding(account, space string, input Input) (Binding, error) {
	if account == "" || space == "" {
		return Binding{}, ErrScope
	}
	if !ValidLogicalID(input.LogicalID) || !utf8.ValidString(input.Title) ||
		!utf8.ValidString(input.InitialParagraph) || strings.TrimSpace(input.Title) == "" ||
		len(input.Title) > 512 || len(input.InitialParagraph) > 65536 || strings.ContainsRune(input.Title, 0) ||
		strings.ContainsRune(input.InitialParagraph, 0) {
		return Binding{}, ErrInvalid
	}
	h := sha256.New()
	for _, part := range []string{Contract, account, space, input.LogicalID, input.Title, input.InitialParagraph} {
		var size [8]byte
		binary.BigEndian.PutUint64(size[:], uint64(len(part)))
		h.Write(size[:])
		h.Write([]byte(part))
	}
	return Binding{account, space, input.LogicalID, hex.EncodeToString(h.Sum(nil))}, nil
}
func RootPayload(binding Binding) []byte {
	encoded, _ := json.Marshal(Metadata{Contract, binding.LogicalID, binding.Fingerprint})
	return encoded
}
func ReadMetadata(raw []byte) (Metadata, error) {
	var value Metadata
	if len(raw) == 0 || len(raw) > 512 {
		return value, ErrCorrupt
	}
	decoder := json.NewDecoder(bytes.NewReader(raw))
	decoder.DisallowUnknownFields()
	if decoder.Decode(&value) != nil || value.Contract != Contract || !ValidLogicalID(value.LogicalID) ||
		!ValidFingerprint(value.Fingerprint) {
		return Metadata{}, ErrCorrupt
	}
	// Only the exact native canonical representation is admitted for this version.
	canonical, _ := json.Marshal(value)
	if !bytes.Equal(raw, canonical) {
		return Metadata{}, ErrCorrupt
	}
	return value, nil
}
func Open(ctx context.Context, db anystore.DB, account, space string, create bool) (*Store, error) {
	if db == nil || account == "" || space == "" {
		return nil, ErrScope
	}
	hash := sha256.Sum256([]byte(account + "\x00" + space))
	name := "_pinkha_managed_creation_v2_" + hex.EncodeToString(hash[:])
	var coll anystore.Collection
	var err error
	if create {
		coll, err = db.Collection(ctx, name)
	} else {
		coll, err = db.OpenCollection(ctx, name)
	}
	if errors.Is(err, anystore.ErrCollectionNotFound) {
		return nil, ErrNotFound
	}
	if err != nil {
		return nil, err
	}
	return &Store{db, coll, account, space}, nil
}
func (s *Store) Check(binding Binding) error {
	if s == nil || binding.AccountID != s.account || binding.SpaceID != s.space ||
		!ValidLogicalID(binding.LogicalID) || !ValidFingerprint(binding.Fingerprint) {
		return ErrScope
	}
	return nil
}
func (s *Store) EnsureDurable(ctx context.Context) error {
	return s.db.Flush(ctx, 0, anystore.FlushModeCheckpointFull)
}
func key(id, stage string) (string, error) {
	if !ValidLogicalID(id) || (stage != "root" && stage != "bootstrap" && stage != "paragraph") {
		return "", ErrInvalid
	}
	return id + "/" + stage, nil
}
func (s *Store) validate(entry *Prepared) error {
	if entry == nil || s.Check(entry.Binding) != nil || entry.ObjectID == "" || entry.ChangeID == "" ||
		len(entry.Raw) == 0 || len(entry.Raw) > maxEntryBytes/2 || entry.Timestamp <= 0 {
		return ErrCorrupt
	}
	if _, err := key(entry.Binding.LogicalID, entry.Stage); err != nil {
		return err
	}
	if entry.Stage == "root" {
		if entry.ObjectID != entry.ChangeID || entry.ParentID != "" || len(entry.Payload) != 0 || len(entry.RecordIDs) != 0 {
			return ErrCorrupt
		}
	} else if entry.ParentID == "" || len(entry.Payload) == 0 || len(entry.RecordIDs) != 1 || entry.RecordIDs[0] == "" {
		return ErrCorrupt
	}
	return nil
}
func (s *Store) Load(ctx context.Context, id, stage string) (*Prepared, error) {
	k, err := key(id, stage)
	if err != nil {
		return nil, err
	}
	doc, err := s.coll.FindId(ctx, k)
	if errors.Is(err, anystore.ErrDocNotFound) {
		return nil, ErrNotFound
	}
	if err != nil {
		return nil, err
	}
	encoded := doc.Value().GetStringBytes("body")
	var value Prepared
	if len(encoded) == 0 || len(encoded) > maxEntryBytes || json.Unmarshal(encoded, &value) != nil {
		return nil, ErrCorrupt
	}
	if err = s.validate(&value); err != nil {
		return nil, err
	}
	if value.Stage != stage || value.Binding.LogicalID != id {
		return nil, ErrCorrupt
	}
	return &value, nil
}
func (s *Store) Reserve(ctx context.Context, entry *Prepared) (*Prepared, error) {
	if err := s.validate(entry); err != nil {
		return nil, err
	}
	encoded, err := json.Marshal(entry)
	if err != nil || len(encoded) > maxEntryBytes {
		return nil, ErrCorrupt
	}
	tx, err := s.db.WriteTx(ctx)
	if err != nil {
		return nil, err
	}
	defer tx.Rollback()
	if entry.Stage != "root" {
		root, err := s.Load(tx.Context(), entry.Binding.LogicalID, "root")
		if err != nil {
			return nil, err
		}
		if root.Binding != entry.Binding || root.ObjectID != entry.ObjectID {
			return nil, ErrCollision
		}
	}
	k, _ := key(entry.Binding.LogicalID, entry.Stage)
	arena := &anyenc.Arena{}
	doc := arena.NewObject()
	doc.Set("id", arena.NewString(k))
	doc.Set("body", arena.NewString(string(encoded)))
	err = s.coll.Insert(tx.Context(), doc)
	if err != nil && !errors.Is(err, anystore.ErrDocExists) {
		return nil, err
	}
	stored, err := s.Load(tx.Context(), entry.Binding.LogicalID, entry.Stage)
	if err != nil {
		return nil, err
	}
	if stored.Binding != entry.Binding || stored.Stage != entry.Stage {
		return nil, ErrCollision
	}
	// Root contenders keep the first random seed/signature. Child contenders
	// must keep the first exact original envelope; no alternate native append.
	if entry.Stage != "root" && (stored.ObjectID != entry.ObjectID || stored.ChangeID != entry.ChangeID ||
		!bytes.Equal(stored.Raw, entry.Raw) || !bytes.Equal(stored.Payload, entry.Payload) ||
		stored.Timestamp != entry.Timestamp || stored.ParentID != entry.ParentID) {
		return nil, ErrObsolete
	}
	if err = tx.Commit(); err != nil {
		return nil, err
	}
	if err = s.EnsureDurable(ctx); err != nil {
		return nil, err
	}
	return stored, nil
}
