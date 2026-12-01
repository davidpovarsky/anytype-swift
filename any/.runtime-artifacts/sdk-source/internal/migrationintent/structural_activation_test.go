package migrationintent

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"path/filepath"
	"strings"
	"testing"
	"time"

	anystore "github.com/anyproto/any-store/v2"
	"github.com/anyproto/any-store/v2/anyenc"
)

// These are real private-DB controls with deliberately opaque byte fixtures.
// The journal admits bounded DATA; none of these labels or bytes is a native
// CID, signature, ACL grant, activation checkpoint or editor capability.
type activationJournalFixture struct {
	path string
	db anystore.DB
	wrapped *activationJournalDB
	store *Store
}

type activationJournalDB struct {
	anystore.DB
	flushFailure error
	flushCalls int
	writeCalls int
}

func (db *activationJournalDB) WriteTx(ctx context.Context) (anystore.WriteTx, error) {
	db.writeCalls++
	return db.DB.WriteTx(ctx)
}

func (db *activationJournalDB) Flush(ctx context.Context, wait time.Duration, mode anystore.FlushMode) error {
	db.flushCalls++
	if wait != 0 || mode != anystore.FlushModeCheckpointFull {
		return errors.New("fixture: journal did not use the original full durability barrier")
	}
	if db.flushFailure != nil { return db.flushFailure }
	return db.DB.Flush(ctx, wait, mode)
}

func newActivationJournalFixture(t *testing.T) *activationJournalFixture {
	t.Helper()
	f := &activationJournalFixture{path: filepath.Join(t.TempDir(), "activation-journal.db")}
	f.open(t)
	t.Cleanup(func() {
		if f.db != nil {
			if err := f.db.Close(); err != nil { t.Errorf("close real journal DB: %v", err) }
		}
	})
	return f
}

func (f *activationJournalFixture) open(t *testing.T) {
	t.Helper()
	// A real full-checkpoint controller is configured explicitly. A default
	// DB without it must not be silently substituted for durable preparation.
	db, err := anystore.Open(context.Background(), f.path, &anystore.Config{
		ReadConcurrency: 1, CacheSize: 32,
		Durability: anystore.DurabilityConfig{FlushMode: anystore.FlushModeCheckpointFull},
	})
	if err != nil { t.Fatal(err) }
	wrapped := &activationJournalDB{DB: db}
	s, err := Open(context.Background(), wrapped, "fixture-account", "fixture-space")
	if err != nil { _ = db.Close(); t.Fatal(err) }
	f.db, f.wrapped, f.store = db, wrapped, s
}

func activationJournalEntry(t *testing.T, s *Store, operation string) *PreparedStructuralActivation {
	t.Helper()
	id := s.Identity()
	entry := &PreparedStructuralActivation{
		Contract: StructuralActivationJournalContract,
		Binding: StructuralActivationBinding{
			StoreID: id.StoreID, AccountID: id.AccountID, SpaceID: id.SpaceID,
			ObjectID: "fixture-object", OperationID: Digest([]byte(operation)),
		},
		SeedSHA256: Digest([]byte("fixture-complete-seed")),
		NativeParents: []string{"fixture-parent-a", "fixture-parent-b"},
		ChangeID: "fixture-native-one", Raw: []byte("opaque-native-envelope-one"),
		Payload: []byte("opaque-native-payload"), Timestamp: 1,
	}
	entry.RawSHA256, entry.PayloadSHA256 = Digest(entry.Raw), Digest(entry.Payload)
	var err error
	entry.Fingerprint, err = s.StructuralActivationFingerprint(
		entry.Binding, entry.SeedSHA256, entry.NativeParents, entry.Payload)
	if err != nil { t.Fatalf("valid journal fixture constructor: %v", err) }
	if err = s.validateStructuralActivation(entry); err != nil {
		t.Fatalf("valid journal fixture admission: %v", err)
	}
	return entry
}

func copyActivationJournalEntry(t *testing.T, entry *PreparedStructuralActivation) *PreparedStructuralActivation {
	t.Helper()
	raw, err := json.Marshal(entry)
	if err != nil { t.Fatal(err) }
	var copied PreparedStructuralActivation
	if err = json.Unmarshal(raw, &copied); err != nil { t.Fatal(err) }
	return &copied
}

func requireActivationEnvelope(t *testing.T, got, want *PreparedStructuralActivation) {
	t.Helper()
	if got == nil || want == nil || got.Binding != want.Binding ||
		got.Fingerprint != want.Fingerprint || got.SeedSHA256 != want.SeedSHA256 ||
		got.ChangeID != want.ChangeID || got.Timestamp != want.Timestamp ||
		got.RawSHA256 != want.RawSHA256 || got.PayloadSHA256 != want.PayloadSHA256 ||
		!bytes.Equal(got.Raw, want.Raw) || !bytes.Equal(got.Payload, want.Payload) ||
		!structuralActivationSameParents(got.NativeParents, want.NativeParents) {
		t.Fatal("complete first reservation was replaced, aliased or incompletely read")
	}
}

func TestStructuralActivationJournalFirstEnvelopeAndColdRead(t *testing.T) {
	f := newActivationJournalFixture(t)
	ctx := context.Background()
	first := activationJournalEntry(t, f.store, "first-envelope")
	want := copyActivationJournalEntry(t, first)
	got, err := f.store.ReserveStructuralActivation(ctx, first)
	if err != nil { t.Fatal(err) }
	requireActivationEnvelope(t, got, want)

	second := copyActivationJournalEntry(t, want)
	second.ChangeID, second.Raw, second.Timestamp = "fixture-native-two", []byte("other-envelope"), 2
	second.RawSHA256 = Digest(second.Raw)
	repeated, err := f.store.ReserveStructuralActivation(ctx, second)
	if err != nil { t.Fatal(err) }
	requireActivationEnvelope(t, repeated, want)
	if f.wrapped.flushCalls != 2 { t.Fatal("duplicate reservation skipped durability") }

	first.Raw[0], got.Payload[0], repeated.NativeParents[0] = 'X', 'Y', "changed-caller-parent"
	loaded, err := f.store.LoadStructuralActivation(ctx, want.Binding)
	if err != nil { t.Fatal(err) }
	requireActivationEnvelope(t, loaded, want)
	identity := f.store.Identity()
	if err = f.db.Close(); err != nil { t.Fatal(err) }
	f.db, f.store, f.wrapped = nil, nil, nil
	f.open(t)
	if f.store.Identity() != identity { t.Fatal("cold journal changed physical store generation") }
	cold, err := f.store.LoadStructuralActivation(ctx, want.Binding)
	if err != nil { t.Fatal(err) }
	requireActivationEnvelope(t, cold, want)
}

func TestStructuralActivationJournalDurabilityFailureKeepsFirstReservation(t *testing.T) {
	f := newActivationJournalFixture(t)
	ctx := context.Background()
	first := activationJournalEntry(t, f.store, "barrier-failure")
	barrierFailure := errors.New("injected full checkpoint failure after logical commit")
	f.wrapped.flushFailure = barrierFailure
	got, err := f.store.ReserveStructuralActivation(ctx, first)
	if got != nil || !errors.Is(err, barrierFailure) || f.wrapped.flushCalls != 1 {
		t.Fatalf("durability failure became success or lost its cause: %v", err)
	}
	// The actual logical DB commit is observable, but Load is deliberately
	// not append permission and does not erase the failed barrier.
	loaded, err := f.store.LoadStructuralActivation(ctx, first.Binding)
	if err != nil { t.Fatal(err) }
	requireActivationEnvelope(t, loaded, first)
	if f.wrapped.flushCalls != 1 { t.Fatal("load manufactured a durability barrier") }

	retry := copyActivationJournalEntry(t, first)
	retry.Raw, retry.ChangeID, retry.Timestamp = []byte("different-retry-envelope"), "retry-cid", 99
	retry.RawSHA256 = Digest(retry.Raw)
	f.wrapped.flushFailure = nil
	recovered, err := f.store.ReserveStructuralActivation(ctx, retry)
	if err != nil { t.Fatal(err) }
	requireActivationEnvelope(t, recovered, first)
	if f.wrapped.flushCalls != 2 { t.Fatal("exact retry did not repeat the real full checkpoint") }
}

func TestStructuralActivationJournalCollisionDoesNotReplaceOriginal(t *testing.T) {
	f := newActivationJournalFixture(t)
	ctx := context.Background()
	first := activationJournalEntry(t, f.store, "immutable-operation")
	if _, err := f.store.ReserveStructuralActivation(ctx, first); err != nil { t.Fatal(err) }
	for _, field := range []string{"payload", "seed", "object", "parents"} {
		t.Run(field, func(t *testing.T) {
			changed := copyActivationJournalEntry(t, first)
			switch field {
			case "payload": changed.Payload = []byte("different payload")
			case "seed": changed.SeedSHA256 = Digest([]byte("different seed"))
			case "object": changed.Binding.ObjectID = "different-object"
			case "parents": changed.NativeParents = []string{"different-parent"}
			}
			changed.PayloadSHA256 = Digest(changed.Payload)
			var err error
			changed.Fingerprint, err = f.store.StructuralActivationFingerprint(
				changed.Binding, changed.SeedSHA256, changed.NativeParents, changed.Payload)
			if err != nil { t.Fatalf("otherwise-valid differing reservation: %v", err) }
			got, err := f.store.ReserveStructuralActivation(ctx, changed)
			if got != nil || !errors.Is(err, ErrStructuralActivationCollision) {
				t.Fatalf("immutable %s collision was accepted: %v", field, err)
			}
			still, err := f.store.LoadStructuralActivation(ctx, first.Binding)
			if err != nil { t.Fatal(err) }
			requireActivationEnvelope(t, still, first)
		})
	}
}

func TestStructuralActivationJournalRejectsAmbientAndCancelledTransaction(t *testing.T) {
	f := newActivationJournalFixture(t)
	ctx := context.Background()
	entry := activationJournalEntry(t, f.store, "no-ambient-transaction")
	t.Run("read", func(t *testing.T) {
		tx, err := f.db.ReadTx(ctx)
		if err != nil { t.Fatal(err) }
		defer func() { if err := tx.Commit(); err != nil { t.Error(err) } }()
		before := f.wrapped.writeCalls
		if got, err := f.store.ReserveStructuralActivation(tx.Context(), entry);
			got != nil || !errors.Is(err, ErrStructuralActivationTransaction) { t.Fatalf("ambient read reserve: %v", err) }
		if got, err := f.store.LoadStructuralActivation(tx.Context(), entry.Binding);
			got != nil || !errors.Is(err, ErrStructuralActivationTransaction) { t.Fatalf("ambient read load: %v", err) }
		if f.wrapped.writeCalls != before { t.Fatal("refusal entered a second write transaction") }
	})
	t.Run("write", func(t *testing.T) {
		tx, err := f.db.WriteTx(ctx)
		if err != nil { t.Fatal(err) }
		defer func() { if err := tx.Rollback(); err != nil { t.Error(err) } }()
		before := f.wrapped.writeCalls
		if got, err := f.store.ReserveStructuralActivation(tx.Context(), entry);
			got != nil || !errors.Is(err, ErrStructuralActivationTransaction) { t.Fatalf("ambient write reserve: %v", err) }
		if got, err := f.store.LoadStructuralActivation(tx.Context(), entry.Binding);
			got != nil || !errors.Is(err, ErrStructuralActivationTransaction) { t.Fatalf("ambient write load: %v", err) }
		if f.wrapped.writeCalls != before { t.Fatal("refusal entered a savepoint") }
	})
	cancelled, cancel := context.WithCancel(ctx)
	cancel()
	before := f.wrapped.writeCalls
	if got, err := f.store.ReserveStructuralActivation(cancelled, entry);
		got != nil || !errors.Is(err, context.Canceled) { t.Fatalf("cancelled reserve: %v", err) }
	if got, err := f.store.LoadStructuralActivation(cancelled, entry.Binding);
		got != nil || !errors.Is(err, context.Canceled) { t.Fatalf("cancelled load: %v", err) }
	if f.wrapped.writeCalls != before || f.wrapped.flushCalls != 0 { t.Fatal("refusal touched durability/write scope") }
	if got, err := f.store.LoadStructuralActivation(ctx, entry.Binding);
		got != nil || !errors.Is(err, ErrNotFound) { t.Fatalf("refused preparation left a row: %v", err) }
}

func TestStructuralActivationJournalRejectsCorruptAndOversizedEntries(t *testing.T) {
	f := newActivationJournalFixture(t)
	ctx := context.Background()
	first := activationJournalEntry(t, f.store, "closed-entry")
	for _, field := range []string{"raw-bound", "payload-bound", "duplicate-parent", "raw-digest", "operation-id"} {
		t.Run(field, func(t *testing.T) {
			bad := copyActivationJournalEntry(t, first)
			switch field {
			case "raw-bound": bad.Raw = bytes.Repeat([]byte{'x'}, StructuralActivationRawBytes+1)
			case "payload-bound": bad.Payload = bytes.Repeat([]byte{'x'}, StructuralActivationPayloadBytes+1)
			case "duplicate-parent": bad.NativeParents = []string{"same", "same"}
			case "raw-digest": bad.RawSHA256 = Digest([]byte("other bytes"))
			case "operation-id": bad.Binding.OperationID = strings.Repeat("G", 64)
			}
			before := f.wrapped.writeCalls
			got, err := f.store.ReserveStructuralActivation(ctx, bad)
			if got != nil || (!errors.Is(err, ErrStructuralActivationJournal) &&
				!errors.Is(err, ErrStructuralActivationBinding)) { t.Fatalf("invalid entry accepted: %v", err) }
			if f.wrapped.writeCalls != before { t.Fatal("invalid entry reached the DB transaction") }
		})
	}
	if _, err := f.store.ReserveStructuralActivation(ctx, first); err != nil { t.Fatal(err) }
	key, err := structuralActivationKey(first.Binding.OperationID)
	if err != nil { t.Fatal(err) }
	encoded, err := json.Marshal(first)
	if err != nil { t.Fatal(err) }
	for _, item := range []struct { name, suffix string }{
		{"unknown-member", `,"unknown":true}`},
		{"duplicate-member", `,"timestamp":1}`},
	} {
		t.Run(item.name, func(t *testing.T) {
			// Direct mutation is a private corruption fixture, not a public API.
			// The duplicate uses the SAME value to catch permissive decoders.
			a := &anyenc.Arena{}
			doc := a.NewObject()
			doc.Set("id", a.NewString(key))
			doc.Set("body", a.NewString(string(encoded[:len(encoded)-1])+item.suffix))
			if err := f.store.coll.UpsertOne(ctx, doc); err != nil { t.Fatal(err) }
			got, err := f.store.LoadStructuralActivation(ctx, first.Binding)
			if got != nil || !errors.Is(err, ErrStructuralActivationJournal) {
				t.Fatalf("unknown/duplicate canonical member accepted: %v", err)
			}
		})
	}
}
