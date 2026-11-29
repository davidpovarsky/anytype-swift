package migrationintent

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"sort"
	"strings"
	"unicode/utf8"

	anystore "github.com/anyproto/any-store/v2"
)

// This is a distinct private journal grammar. It does not extend Prepared,
// Fingerprint, stageKey or any accepted migration kind. A stored row is DATA:
// only Object's original signed native/current-writer guard can authorize append.
const StructuralActivationJournalContract = "pinkha-structural-activation-journal-v1"
const StructuralActivationDataset = "pinkha_structural_activation"
const StructuralActivationDataVersion = "pinkha-structural-activation-v1"

const StructuralActivationPayloadBytes = 512 << 10
const StructuralActivationRawBytes = 1 << 20

var (
	ErrStructuralActivationBinding = errors.New("structural activation: destination binding differs")
	ErrStructuralActivationJournal = errors.New("structural activation: corrupt private reservation")
	ErrStructuralActivationCollision = errors.New("structural activation: immutable operation differs")
	ErrStructuralActivationTransaction = errors.New("structural activation: journal requires its own transaction")
)

// The existing Store identity supplies the native account/Space and physical
// projection-store generation. A reset cannot adopt a prior caller binding.
type StructuralActivationBinding struct {
	StoreID string `json:"storeId"`
	AccountID string `json:"accountId"`
	SpaceID string `json:"spaceId"`
	ObjectID string `json:"objectId"`
	OperationID string `json:"operationId"`
}

// This entry retains the FIRST exact native envelope for an immutable caller
// operation. Raw/Payload stay SDK-private; no wire/HTTP API accepts them.
// Fingerprint excludes the newly proposed envelope/time so duplicate prepare
// returns the original envelope instead of minting a second native identity.
type PreparedStructuralActivation struct {
	Contract string `json:"contract"`
	Binding StructuralActivationBinding `json:"binding"`
	Fingerprint string `json:"fingerprint"`
	SeedSHA256 string `json:"seedSHA256"`
	NativeParents []string `json:"nativeParents"`
	ChangeID string `json:"changeId"`
	Raw []byte `json:"raw"`
	RawSHA256 string `json:"rawSHA256"`
	Payload []byte `json:"payload"`
	PayloadSHA256 string `json:"payloadSHA256"`
	Timestamp int64 `json:"timestamp"`
}

func structuralActivationID(value string) bool {
	return value != "" && len(value) <= 1024 && utf8.ValidString(value) &&
		!strings.ContainsRune(value, 0)
}

func (s *Store) CheckStructuralActivationBinding(binding StructuralActivationBinding) error {
	if s == nil || s.db == nil || s.coll == nil ||
		binding.StoreID != s.identity.StoreID || binding.AccountID != s.identity.AccountID ||
		binding.SpaceID != s.identity.SpaceID || !validHex(binding.StoreID) ||
		!structuralActivationID(binding.AccountID) || !structuralActivationID(binding.SpaceID) ||
		!structuralActivationID(binding.ObjectID) || !validHex(binding.OperationID) {
		return ErrStructuralActivationBinding
	}
	return nil
}

func structuralActivationParents(parents []string) bool {
	if len(parents) == 0 || len(parents) > 32 || !sort.StringsAreSorted(parents) {
		return false
	}
	for i, id := range parents {
		if !structuralActivationID(id) || (i != 0 && parents[i-1] == id) { return false }
	}
	return true
}

// The complete normalized native payload hash is part of this fingerprint.
// The native Object still checks payload/envelope equality independently; this
// private digest does not prove a CID, signature, ACL, native seed or authority.
func (s *Store) StructuralActivationFingerprint(binding StructuralActivationBinding,
	seedSHA string, parents []string, payload []byte) (string, error) {
	if err := s.CheckStructuralActivationBinding(binding); err != nil { return "", err }
	if !validHex(seedSHA) || !structuralActivationParents(parents) ||
		len(payload) == 0 || len(payload) > StructuralActivationPayloadBytes {
		return "", ErrStructuralActivationJournal
	}
	input := struct {
		Contract string
		Binding StructuralActivationBinding
		SeedSHA256 string
		NativeParents []string
		PayloadSHA256 string
	}{StructuralActivationJournalContract, binding, seedSHA, parents, Digest(payload)}
	raw, err := json.Marshal(input)
	if err != nil { return "", err }
	return Digest(raw), nil
}

func (s *Store) validateStructuralActivation(entry *PreparedStructuralActivation) error {
	if entry == nil || entry.Contract != StructuralActivationJournalContract ||
		s.CheckStructuralActivationBinding(entry.Binding) != nil ||
		!validHex(entry.Fingerprint) || !validHex(entry.SeedSHA256) ||
		!structuralActivationParents(entry.NativeParents) ||
		!structuralActivationID(entry.ChangeID) || entry.ChangeID == entry.Binding.ObjectID ||
		entry.Timestamp <= 0 || len(entry.Raw) == 0 ||
		len(entry.Raw) > StructuralActivationRawBytes ||
		len(entry.Payload) == 0 || len(entry.Payload) > StructuralActivationPayloadBytes ||
		entry.RawSHA256 != Digest(entry.Raw) || entry.PayloadSHA256 != Digest(entry.Payload) {
		return ErrStructuralActivationJournal
	}
	for _, parent := range entry.NativeParents {
		if parent == entry.ChangeID { return ErrStructuralActivationJournal }
	}
	fp, err := s.StructuralActivationFingerprint(entry.Binding, entry.SeedSHA256,
		entry.NativeParents, entry.Payload)
	if err != nil || fp != entry.Fingerprint { return ErrStructuralActivationJournal }
	return nil
}

func structuralActivationKey(operationID string) (string, error) {
	if !validHex(operationID) { return "", ErrStructuralActivationBinding }
	return "structural-activation/" + operationID, nil
}

func (s *Store) readStructuralActivation(ctx context.Context,
	binding StructuralActivationBinding) (*PreparedStructuralActivation, error) {
	if err := s.CheckStructuralActivationBinding(binding); err != nil { return nil, err }
	key, err := structuralActivationKey(binding.OperationID)
	if err != nil { return nil, err }
	doc, err := s.coll.FindId(ctx, key)
	if errors.Is(err, anystore.ErrDocNotFound) { return nil, ErrNotFound }
	if err != nil { return nil, err }
	value := doc.Value()
	if value == nil { return nil, ErrStructuralActivationJournal }
	body := value.GetStringBytes("body")
	if len(body) == 0 || len(body) > maxEntryBytes { return nil, ErrStructuralActivationJournal }
	var entry PreparedStructuralActivation
	if err := json.Unmarshal(body, &entry); err != nil { return nil, ErrStructuralActivationJournal }
	// The stored canonical body is closed: duplicate/unknown members and
	// alternate encodings cannot silently replace its immutable interpretation.
	canonical, err := json.Marshal(entry)
	if err != nil || !bytes.Equal(canonical, body) { return nil, ErrStructuralActivationJournal }
	if err := s.validateStructuralActivation(&entry); err != nil { return nil, err }
	if entry.Binding != binding { return nil, ErrStructuralActivationCollision }
	return &entry, nil
}

// Load owns and closes its read transaction and returns owned decoded slices.
// A successful load is not a durability barrier and never authorizes append.
func (s *Store) LoadStructuralActivation(ctx context.Context,
	binding StructuralActivationBinding) (entry *PreparedStructuralActivation, err error) {
	if ctx == nil { return nil, ErrStructuralActivationBinding }
	if err = s.CheckStructuralActivationBinding(binding); err != nil { return nil, err }
	if _, held := anystore.TxFromContext(ctx); held { return nil, ErrStructuralActivationTransaction }
	if err = ctx.Err(); err != nil { return nil, err }
	tx, err := s.db.ReadTx(ctx)
	if err != nil { return nil, err }
	defer func() {
		if closeErr := tx.Commit(); closeErr != nil {
			entry = nil
			err = errors.Join(err, closeErr)
		}
	}()
	return s.readStructuralActivation(tx.Context(), binding)
}

// Reserve admits only bounded DATA. The unique operation key and exact entry
// comparison are one real private DB transaction, outside native tree storage.
// Full checkpoint is repeated even when a previous logical commit lost its
// acknowledgement. An error permits no native append; Load can reconcile it.
func (s *Store) ReserveStructuralActivation(ctx context.Context,
	proposed *PreparedStructuralActivation) (stored *PreparedStructuralActivation, err error) {
	if ctx == nil { return nil, ErrStructuralActivationBinding }
	if err = s.validateStructuralActivation(proposed); err != nil { return nil, err }
	if _, held := anystore.TxFromContext(ctx); held { return nil, ErrStructuralActivationTransaction }
	if err = ctx.Err(); err != nil { return nil, err }
	// Canonical encoding owns every caller slice before any DB await. The
	// validation above caps raw/payload/parent sizes before this allocation.
	encoded, err := json.Marshal(proposed)
	if err != nil || len(encoded) > maxEntryBytes { return nil, ErrStructuralActivationJournal }
	var owned PreparedStructuralActivation
	if err = json.Unmarshal(encoded, &owned); err != nil { return nil, ErrStructuralActivationJournal }
	key, err := structuralActivationKey(owned.Binding.OperationID)
	if err != nil { return nil, err }
	tx, err := s.db.WriteTx(ctx)
	if err != nil { return nil, err }
	committed := false
	defer func() {
		if !committed {
			stored = nil
			err = errors.Join(err, tx.Rollback())
		}
	}()
	if err = s.insert(tx.Context(), key, &owned); err != nil && !errors.Is(err, anystore.ErrDocExists) {
		return nil, err
	}
	stored, err = s.readStructuralActivation(tx.Context(), owned.Binding)
	if err != nil { return nil, err }
	if stored.Fingerprint != owned.Fingerprint || stored.SeedSHA256 != owned.SeedSHA256 ||
		!bytes.Equal(stored.Payload, owned.Payload) ||
		!structuralActivationSameParents(stored.NativeParents, owned.NativeParents) {
		return nil, ErrStructuralActivationCollision
	}
	if err = tx.Commit(); err != nil { return nil, err }
	committed = true
	if err = s.EnsureDurable(ctx); err != nil {
		return nil, fmt.Errorf("structural activation reservation durability: %w", err)
	}
	return stored, nil
}

func structuralActivationSameParents(a, b []string) bool {
	if len(a) != len(b) { return false }
	for i := range a { if a[i] != b[i] { return false } }
	return true
}
