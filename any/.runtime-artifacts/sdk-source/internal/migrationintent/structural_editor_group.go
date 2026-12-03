package migrationintent

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"strings"
	"unicode/utf8"

	anystore "github.com/anyproto/any-store/v2"
)

// This is a distinct private journal grammar. It does not extend Prepared,
// Fingerprint, stageKey or any accepted migration kind. A stored row is DATA:
// only Object's original signed native/current-writer guard can authorize append.
const StructuralEditorGroupJournalContract = "pinkha-structural-editor-group-journal-v2"
const StructuralEditorGroupGrammar = "pinkha-structural-editor-v2"

const StructuralEditorGroupPayloadBytes = 1 << 20
const StructuralEditorGroupRawBytes = 1 << 20
const StructuralEditorGroupEntryBytes = 4 << 20
const StructuralEditorGroupIDBytes = 1024
const StructuralEditorGroupParentCount = 32

var (
	ErrStructuralEditorGroupBinding = errors.New("structural editor group: destination binding differs")
	ErrStructuralEditorGroupJournal = errors.New("structural editor group: corrupt private reservation")
	ErrStructuralEditorGroupCollision = errors.New("structural editor group: immutable operation differs")
	ErrStructuralEditorGroupTransaction = errors.New("structural editor group: journal requires its own transaction")
)

// The existing Store identity supplies the native account/Space and physical
// projection-store generation. A reset cannot adopt a prior caller binding.
type StructuralEditorGroupBinding struct {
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
// Epoch, activation seed and expected projection are independent immutable
// inputs. This row never establishes their native identity or current authority.
type PreparedStructuralEditorGroup struct {
	Contract string `json:"contract"`
	Grammar string `json:"grammar"`
	Binding StructuralEditorGroupBinding `json:"binding"`
	Fingerprint string `json:"fingerprint"`
	EpochCID string `json:"epochCID"`
	SeedActivationCID string `json:"seedActivationCID"`
	SeedSHA256 string `json:"seedSHA256"`
	ExpectedProjectionSHA256 string `json:"expectedProjectionSHA256"`
	NativeParents []string `json:"nativeParents"`
	ChangeID string `json:"changeId"`
	Raw []byte `json:"raw"`
	RawSHA256 string `json:"rawSHA256"`
	Payload []byte `json:"payload"`
	PayloadSHA256 string `json:"payloadSHA256"`
	Timestamp int64 `json:"timestamp"`
	// Omitted for all old admissions, preserving their canonical journal bytes.
	Intent []byte `json:"intent,omitempty"`
}

func structuralEditorGroupID(value string) bool {
	return value != "" && len(value) <= StructuralEditorGroupIDBytes && utf8.ValidString(value) &&
		!strings.ContainsRune(value, 0)
}

func (s *Store) CheckStructuralEditorGroupBinding(binding StructuralEditorGroupBinding) error {
	if s == nil || s.db == nil || s.coll == nil ||
		binding.StoreID != s.identity.StoreID || binding.AccountID != s.identity.AccountID ||
		binding.SpaceID != s.identity.SpaceID || !validHex(binding.StoreID) ||
		!structuralEditorGroupID(binding.AccountID) || !structuralEditorGroupID(binding.SpaceID) ||
		!structuralEditorGroupID(binding.ObjectID) || !validHex(binding.OperationID) {
		return ErrStructuralEditorGroupBinding
	}
	return nil
}

func structuralEditorGroupParents(parents []string) bool {
	if len(parents) == 0 || len(parents) > StructuralEditorGroupParentCount {
		return false
	}
	for i, id := range parents {
		if !structuralEditorGroupID(id) || (i != 0 && parents[i-1] >= id) {
			return false
		}
	}
	return true
}

func structuralEditorGroupCheckpoint(binding StructuralEditorGroupBinding,
	epochCID, seedActivationCID, seedSHA256, expectedProjectionSHA256 string) bool {
	return structuralEditorGroupID(epochCID) && structuralEditorGroupID(seedActivationCID) &&
		epochCID != binding.ObjectID && seedActivationCID != binding.ObjectID &&
		epochCID != seedActivationCID && validHex(seedSHA256) && validHex(expectedProjectionSHA256)
}

// The complete normalized native payload hash is part of this fingerprint.
// The native Object still checks payload/envelope equality independently; this
// private digest does not prove a CID, signature, ACL, native seed or authority.
func (s *Store) structuralEditorGroupFingerprint(format structuralGroupJournalFormat, binding StructuralEditorGroupBinding,
	epochCID string, seedActivationCID string, seedSHA256 string,
	expectedProjectionSHA256 string, nativeParents []string, payload []byte) (string, error) {
	if !format.valid() { return "", ErrStructuralEditorGroupJournal }
	if err := s.CheckStructuralEditorGroupBinding(binding); err != nil { return "", err }
	if !structuralEditorGroupCheckpoint(binding, epochCID, seedActivationCID,
		seedSHA256, expectedProjectionSHA256) || !structuralEditorGroupParents(nativeParents) ||
		len(payload) == 0 || len(payload) > StructuralEditorGroupPayloadBytes {
		return "", ErrStructuralEditorGroupJournal
	}
	input := struct {
		Contract string
		Grammar string
		Binding StructuralEditorGroupBinding
		EpochCID string
		SeedActivationCID string
		SeedSHA256 string
		ExpectedProjectionSHA256 string
		NativeParents []string
		PayloadSHA256 string
	}{format.contract, format.grammar, binding,
		epochCID, seedActivationCID, seedSHA256, expectedProjectionSHA256,
		nativeParents, Digest(payload)}
	raw, err := json.Marshal(input)
	if err != nil { return "", err }
	return Digest(raw), nil
}

func (s *Store) validateStructuralEditorGroupForFormat(format structuralGroupJournalFormat, entry *PreparedStructuralEditorGroup) error {
	if !format.valid() || entry == nil { return ErrStructuralEditorGroupJournal }
	if format == structuralEditorRichFormat() || format == structuralEditorTableFormat() || format == structuralRelationValueFormat() || format == structuralManagedAssetAppendFormat() || format == structuralManagedAssetReferenceFormat() {
		if !structuralEditorRichIntentValid(entry.Intent) { return ErrStructuralEditorGroupJournal }
	} else if len(entry.Intent) != 0 { return ErrStructuralEditorGroupJournal }
	if err := s.CheckStructuralEditorGroupBinding(entry.Binding); err != nil { return err }
	// Every caller-controlled vector, identity and hash is bounded before
	// canonical encoding or any copy of caller buffers.
	if entry.Contract != format.contract ||
		entry.Grammar != format.grammar || !validHex(entry.Fingerprint) ||
		!structuralEditorGroupCheckpoint(entry.Binding, entry.EpochCID,
			entry.SeedActivationCID, entry.SeedSHA256, entry.ExpectedProjectionSHA256) ||
		!structuralEditorGroupParents(entry.NativeParents) ||
		!structuralEditorGroupID(entry.ChangeID) || entry.ChangeID == entry.Binding.ObjectID ||
		entry.ChangeID == entry.EpochCID || entry.ChangeID == entry.SeedActivationCID ||
		entry.Timestamp <= 0 || len(entry.Raw) == 0 || len(entry.Raw) > StructuralEditorGroupRawBytes ||
		len(entry.Payload) == 0 || len(entry.Payload) > StructuralEditorGroupPayloadBytes ||
		!validHex(entry.RawSHA256) || !validHex(entry.PayloadSHA256) {
		return ErrStructuralEditorGroupJournal
	}
	for _, parent := range entry.NativeParents {
		if parent == entry.ChangeID { return ErrStructuralEditorGroupJournal }
	}
	if entry.RawSHA256 != Digest(entry.Raw) || entry.PayloadSHA256 != Digest(entry.Payload) {
		return ErrStructuralEditorGroupJournal
	}
	fp, err := s.structuralEditorGroupFingerprint(format, entry.Binding, entry.EpochCID,
		entry.SeedActivationCID, entry.SeedSHA256, entry.ExpectedProjectionSHA256,
		entry.NativeParents, entry.Payload)
	if format == structuralEditorRichFormat() {
		fp, err = s.StructuralEditorRichFingerprint(entry.Binding, entry.EpochCID, entry.SeedActivationCID, entry.SeedSHA256, entry.ExpectedProjectionSHA256, entry.NativeParents, entry.Payload, entry.Intent)
	}
	if format == structuralRelationValueFormat() {
		fp, err = s.StructuralRelationValueFingerprint(entry.Binding, entry.EpochCID, entry.SeedActivationCID, entry.SeedSHA256, entry.ExpectedProjectionSHA256, entry.NativeParents, entry.Payload, entry.Intent)
	}
	if format == structuralEditorTableFormat() {
		fp, err = s.StructuralEditorTableFingerprint(entry.Binding, entry.EpochCID, entry.SeedActivationCID, entry.SeedSHA256, entry.ExpectedProjectionSHA256, entry.NativeParents, entry.Payload, entry.Intent)
	}
	if format == structuralManagedAssetAppendFormat() || format == structuralManagedAssetReferenceFormat() {
		fp, err = s.structuralManagedAssetFingerprint(format, entry.Binding, entry.EpochCID, entry.SeedActivationCID, entry.SeedSHA256, entry.ExpectedProjectionSHA256, entry.NativeParents, entry.Payload, entry.Intent)
	}
	if err != nil || fp != entry.Fingerprint { return ErrStructuralEditorGroupJournal }
	return nil
}

func structuralEditorGroupKey(operationID string) (string, error) {
	if !validHex(operationID) { return "", ErrStructuralEditorGroupBinding }
	return "structural-editor-group-v2/" + operationID, nil
}

func (s *Store) readStructuralEditorGroupForFormat(ctx context.Context, format structuralGroupJournalFormat,
	binding StructuralEditorGroupBinding) (*PreparedStructuralEditorGroup, error) {
	if err := s.CheckStructuralEditorGroupBinding(binding); err != nil { return nil, err }
	key, err := structuralEditorGroupKey(binding.OperationID)
	if err != nil { return nil, err }
	doc, err := s.coll.FindId(ctx, key)
	if errors.Is(err, anystore.ErrDocNotFound) { return nil, ErrNotFound }
	if err != nil { return nil, err }
	value := doc.Value()
	if value == nil { return nil, ErrStructuralEditorGroupJournal }
	body := value.GetStringBytes("body")
	if len(body) == 0 || len(body) > StructuralEditorGroupEntryBytes { return nil, ErrStructuralEditorGroupJournal }
	var entry PreparedStructuralEditorGroup
	if !utf8.Valid(body) || json.Unmarshal(body, &entry) != nil { return nil, ErrStructuralEditorGroupJournal }
	if err := s.validateStructuralEditorGroupForFormat(format, &entry); err != nil { return nil, err }
	// The stored canonical body is closed: duplicate/unknown members and
	// alternate encodings cannot silently replace its immutable interpretation.
	canonical, err := json.Marshal(entry)
	if err != nil || !bytes.Equal(canonical, body) { return nil, ErrStructuralEditorGroupJournal }
	if entry.Binding != binding { return nil, ErrStructuralEditorGroupCollision }
	return &entry, nil
}

// Load owns and closes its read transaction and returns owned decoded slices.
// A successful load is not a durability barrier and never authorizes append.
func (s *Store) loadStructuralEditorGroup(ctx context.Context, format structuralGroupJournalFormat,
	binding StructuralEditorGroupBinding) (entry *PreparedStructuralEditorGroup, err error) {
	if ctx == nil { return nil, ErrStructuralEditorGroupBinding }
	if err = s.CheckStructuralEditorGroupBinding(binding); err != nil { return nil, err }
	if _, held := anystore.TxFromContext(ctx); held { return nil, ErrStructuralEditorGroupTransaction }
	if err = ctx.Err(); err != nil { return nil, err }
	tx, err := s.db.ReadTx(ctx)
	if err != nil { return nil, err }
	defer func() {
		if closeErr := tx.Commit(); closeErr != nil {
			entry = nil
			err = errors.Join(err, closeErr)
		}
	}()
	return s.readStructuralEditorGroupForFormat(tx.Context(), format, binding)
}

// Reserve admits only bounded DATA. The unique operation key and exact entry
// comparison are one real private DB transaction, outside native tree storage.
// Full checkpoint is repeated even when a previous logical commit lost its
// acknowledgement. An error permits no native append; Load can reconcile it.
func (s *Store) reserveStructuralEditorGroup(ctx context.Context, format structuralGroupJournalFormat,
	proposed *PreparedStructuralEditorGroup) (stored *PreparedStructuralEditorGroup, err error) {
	if ctx == nil { return nil, ErrStructuralEditorGroupBinding }
	if err = s.validateStructuralEditorGroupForFormat(format, proposed); err != nil { return nil, err }
	if _, held := anystore.TxFromContext(ctx); held { return nil, ErrStructuralEditorGroupTransaction }
	if err = ctx.Err(); err != nil { return nil, err }
	// Canonical encoding owns every caller slice before any DB await. The
	// validation above caps raw/payload/parent sizes before this allocation.
	encoded, err := json.Marshal(proposed)
	if err != nil || len(encoded) > StructuralEditorGroupEntryBytes { return nil, ErrStructuralEditorGroupJournal }
	var owned PreparedStructuralEditorGroup
	if err = json.Unmarshal(encoded, &owned); err != nil { return nil, ErrStructuralEditorGroupJournal }
	key, err := structuralEditorGroupKey(owned.Binding.OperationID)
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
	stored, err = s.readStructuralEditorGroupForFormat(tx.Context(), format, owned.Binding)
	if err != nil { return nil, err }
	if stored.Binding != owned.Binding || stored.Contract != owned.Contract || stored.Grammar != owned.Grammar ||
		stored.Fingerprint != owned.Fingerprint || stored.EpochCID != owned.EpochCID ||
		stored.SeedActivationCID != owned.SeedActivationCID || stored.SeedSHA256 != owned.SeedSHA256 ||
		stored.ExpectedProjectionSHA256 != owned.ExpectedProjectionSHA256 ||
		stored.PayloadSHA256 != owned.PayloadSHA256 ||
		!bytes.Equal(stored.Payload, owned.Payload) || !bytes.Equal(stored.Intent, owned.Intent) ||
		!structuralEditorGroupSameParents(stored.NativeParents, owned.NativeParents) {
		return nil, ErrStructuralEditorGroupCollision
	}
	if err = tx.Commit(); err != nil { return nil, err }
	committed = true
	if err = s.EnsureDurable(ctx); err != nil {
		return nil, fmt.Errorf("structural editor group reservation durability: %w", err)
	}
	return stored, nil
}

func structuralEditorGroupSameParents(a, b []string) bool {
	if len(a) != len(b) { return false }
	for i := range a { if a[i] != b[i] { return false } }
	return true
}
