package migrationintent

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/binary"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"

	anystore "github.com/anyproto/any-store/v2"
)

const PropertyUpdateContract = "pinkha-native-prepared-property-update-v1"
const PropertyUpdate = "propertyUpdate"
const PropertiesUpdateStage = "properties-update"

func (s *Store) PropertyUpdateFingerprint(b Binding, spec, source []byte) (string, error) {
	if err := s.Check(b); err != nil {
		return "", err
	}
	var shape struct {
		ObjectID         string                     `json:"objectId"`
		OwnerID          string                     `json:"ownerId"`
		Patch            map[string]json.RawMessage `json:"patch"`
		ExpectedApplySeq uint64                     `json:"expectedApplySeq"`
	}
	if len(spec) == 0 || len(spec) > 256<<10 || json.Unmarshal(spec, &shape) != nil || ValidateNumbers(spec) != nil ||
		shape.ObjectID == "" || shape.OwnerID == "" || shape.ExpectedApplySeq == 0 || len(shape.Patch) == 0 || len(shape.Patch) > 128 ||
		len(source) == 0 || len(source) > 256<<10 || !json.Valid(source) || ValidateNumbers(source) != nil {
		return "", ErrScope
	}
	h := sha256.New()
	for _, v := range []string{PropertyUpdateContract, b.AccountID, b.SpaceID, b.StoreID, b.PlanID, b.PlanSHA256, b.IntentID, b.SourceKey, PropertyUpdate, Digest(spec), Digest(source)} {
		var n [8]byte
		binary.BigEndian.PutUint64(n[:], uint64(len(v)))
		h.Write(n[:])
		h.Write([]byte(v))
	}
	return hex.EncodeToString(h.Sum(nil)), nil
}
func propertyUpdateKey(intent string) (string, error) {
	if !validHex(intent) {
		return "", ErrScope
	}
	return "intent/" + intent + "/" + PropertiesUpdateStage, nil
}
func (s *Store) validatePropertyUpdate(e *Prepared) error {
	if e == nil || e.Kind != PropertyUpdate || e.Stage != PropertiesUpdateStage || e.ObjectID == "" || e.ChangeID == "" ||
		len(e.Raw) == 0 || len(e.Raw) > 512<<10 || len(e.Payload) == 0 || len(e.Payload) > 256<<10 || e.Timestamp <= 0 ||
		len(e.RecordIDs) != 1 || e.RecordIDs[0] != e.ObjectID || len(e.Dependencies) == 0 || len(e.Dependencies) > 64 || len(e.Dependencies[e.ObjectID]) == 0 {
		return ErrCorrupt
	}
	fp, err := s.PropertyUpdateFingerprint(e.Binding, e.Spec, e.SourceSpec)
	if err != nil || fp != e.Fingerprint || e.SpecSHA256 != Digest(e.SourceSpec) {
		return ErrCorrupt
	}
	var shape struct {
		ObjectID string `json:"objectId"`
	}
	if json.Unmarshal(e.Spec, &shape) != nil || shape.ObjectID != e.ObjectID {
		return ErrCorrupt
	}
	for id, heads := range e.Dependencies {
		if id == "" || len(heads) == 0 || len(heads) > 128 {
			return ErrCorrupt
		}
	}
	return nil
}
func (s *Store) LoadPropertyUpdate(ctx context.Context, intent string) (*Prepared, error) {
	key, err := propertyUpdateKey(intent)
	if err != nil {
		return nil, err
	}
	var e Prepared
	if err = s.read(ctx, key, &e); err != nil {
		return nil, err
	}
	if e.Binding.IntentID != intent {
		return nil, ErrCorrupt
	}
	if err = s.validatePropertyUpdate(&e); err != nil {
		return nil, err
	}
	if err = s.checkBindings(ctx, &e); err != nil {
		return nil, err
	}
	return &e, nil
}
func (s *Store) ReservePropertyUpdate(ctx context.Context, proposed *Prepared) (*Prepared, error) {
	if err := s.validatePropertyUpdate(proposed); err != nil {
		return nil, err
	}
	tx, err := s.db.WriteTx(ctx)
	if err != nil {
		return nil, err
	}
	defer tx.Rollback()
	tc := tx.Context()
	if err = s.bindPlan(tc, proposed.Binding); err != nil {
		return nil, err
	}
	if err = s.bindIntent(tc, proposed); err != nil {
		return nil, err
	}
	key, _ := propertyUpdateKey(proposed.Binding.IntentID)
	if err = s.insert(tc, key, proposed); err != nil && !errors.Is(err, anystore.ErrDocExists) {
		return nil, err
	}
	stored, err := s.LoadPropertyUpdate(tc, proposed.Binding.IntentID)
	if err != nil {
		return nil, err
	}
	if stored.Binding != proposed.Binding || stored.Fingerprint != proposed.Fingerprint ||
		!bytes.Equal(stored.Spec, proposed.Spec) || !bytes.Equal(stored.SourceSpec, proposed.SourceSpec) {
		return nil, ErrCollision
	}
	if err = tx.Commit(); err != nil {
		return nil, err
	}
	if err = s.EnsureDurable(ctx); err != nil {
		return nil, fmt.Errorf("property update prepared durability: %w", err)
	}
	return stored, nil
}

type propertyUpdateTerminal struct {
	Binding     Binding `json:"binding"`
	Fingerprint string  `json:"fingerprint"`
	ChangeID    string  `json:"changeId"`
	Outcome     string  `json:"outcome"`
}

func propertyUpdateTerminalOutcome(s string) bool {
	return s == "obsolete" || s == "committed_modified" || s == "committed_deleted"
}

// Once observed under current native authority, a conflict/deletion is durable.
// An ordinary edit restoring the old value or schema cannot revive this intent.
// Callers still perform a current native authorized read before consulting it.
func (s *Store) PropertyUpdateTerminal(ctx context.Context, e *Prepared, observed string) (string, error) {
	if err := s.validatePropertyUpdate(e); err != nil {
		return "", err
	}
	key, err := propertyUpdateKey(e.Binding.IntentID)
	if err != nil {
		return "", err
	}
	key += "-terminal"
	read := func(ctx context.Context) (string, error) {
		var old propertyUpdateTerminal
		if err := s.read(ctx, key, &old); err != nil {
			return "", err
		}
		if old.Binding != e.Binding || old.Fingerprint != e.Fingerprint || old.ChangeID != e.ChangeID || !propertyUpdateTerminalOutcome(old.Outcome) {
			return "", ErrCorrupt
		}
		return old.Outcome, nil
	}
	if old, err := read(ctx); err == nil {
		return old, nil
	} else if !errors.Is(err, ErrNotFound) {
		return "", err
	}
	if !propertyUpdateTerminalOutcome(observed) {
		return observed, nil
	}
	tx, err := s.db.WriteTx(ctx)
	if err != nil {
		return "", err
	}
	defer tx.Rollback()
	mark := propertyUpdateTerminal{e.Binding, e.Fingerprint, e.ChangeID, observed}
	if err = s.insert(tx.Context(), key, &mark); err != nil && !errors.Is(err, anystore.ErrDocExists) {
		return "", err
	}
	value, err := read(tx.Context())
	if err != nil {
		return "", err
	}
	if err = tx.Commit(); err != nil {
		return "", err
	}
	if err = s.EnsureDurable(ctx); err != nil {
		return "", err
	}
	return value, nil
}
