package migrationintent

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"path/filepath"
	"reflect"
	"strings"
	"testing"
	"time"

	anystore "github.com/anyproto/any-store/v2"
	"github.com/anyproto/any-store/v2/anyenc"
)

// These controls use a real disposable private DB. Opaque fixture bytes and
// labels are DATA, not native CIDs, signed envelopes, ACLs or append authority.
type editorGroupJournalFixture struct {
	path    string
	db      anystore.DB
	wrapped *editorGroupJournalDB
	store   *Store
}

type editorGroupJournalDB struct {
	anystore.DB
	flushFailure error
	readCalls    int
	writeCalls   int
	flushCalls   int
}

func (db *editorGroupJournalDB) ReadTx(ctx context.Context) (anystore.ReadTx, error) {
	db.readCalls++
	return db.DB.ReadTx(ctx)
}

func (db *editorGroupJournalDB) WriteTx(ctx context.Context) (anystore.WriteTx, error) {
	db.writeCalls++
	return db.DB.WriteTx(ctx)
}

func (db *editorGroupJournalDB) Flush(ctx context.Context, wait time.Duration, mode anystore.FlushMode) error {
	db.flushCalls++
	if wait != 0 || mode != anystore.FlushModeCheckpointFull {
		return errors.New("fixture: expected original full durability barrier")
	}
	if _, held := anystore.TxFromContext(ctx); held {
		return errors.New("fixture: durability barrier still carries a transaction")
	}
	if db.flushFailure != nil {
		return db.flushFailure
	}
	return db.DB.Flush(ctx, wait, mode)
}

func newEditorGroupJournalFixture(t *testing.T) *editorGroupJournalFixture {
	t.Helper()
	f := &editorGroupJournalFixture{path: filepath.Join(t.TempDir(), "editor-group-journal.db")}
	t.Cleanup(func() {
		if f.db != nil {
			if err := f.db.Close(); err != nil {
				t.Errorf("close journal DB: %v", err)
			}
		}
	})
	f.open(t)
	return f
}

func (f *editorGroupJournalFixture) open(t *testing.T) {
	t.Helper()
	db, err := anystore.Open(context.Background(), f.path, &anystore.Config{
		ReadConcurrency: 1, CacheSize: 32,
		Durability: anystore.DurabilityConfig{FlushMode: anystore.FlushModeCheckpointFull},
	})
	if err != nil {
		t.Fatal(err)
	}
	wrapped := &editorGroupJournalDB{DB: db}
	s, err := Open(context.Background(), wrapped, "fixture-account", "fixture-space")
	if err != nil {
		_ = db.Close()
		t.Fatal(err)
	}
	f.db, f.wrapped, f.store = db, wrapped, s
}

func editorGroupJournalEntry(t *testing.T, s *Store, operation string) *PreparedStructuralEditorGroup {
	t.Helper()
	id := s.Identity()
	entry := &PreparedStructuralEditorGroup{
		Contract: StructuralEditorGroupJournalContract, Grammar: StructuralEditorGroupGrammar,
		Binding: StructuralEditorGroupBinding{
			StoreID: id.StoreID, AccountID: id.AccountID, SpaceID: id.SpaceID,
			ObjectID: "fixture-object", OperationID: Digest([]byte(operation)),
		},
		EpochCID: "fixture-epoch", SeedActivationCID: "fixture-seed-activation",
		SeedSHA256:               Digest([]byte("complete-original-seed")),
		ExpectedProjectionSHA256: Digest([]byte("complete-current-projection")),
		NativeParents:            []string{"fixture-parent-a", "fixture-parent-b"},
		ChangeID:                 "fixture-group-first", Raw: []byte("opaque-first-signed-envelope"),
		Payload: []byte("opaque-group-payload"), Timestamp: 1,
	}
	refreshEditorGroupJournalEntry(t, s, entry)
	return entry
}

func refreshEditorGroupJournalEntry(t *testing.T, s *Store, entry *PreparedStructuralEditorGroup) {
	t.Helper()
	entry.RawSHA256, entry.PayloadSHA256 = Digest(entry.Raw), Digest(entry.Payload)
	var err error
	entry.Fingerprint, err = s.StructuralEditorGroupFingerprint(entry.Binding,
		entry.EpochCID, entry.SeedActivationCID, entry.SeedSHA256,
		entry.ExpectedProjectionSHA256, entry.NativeParents, entry.Payload)
	if err != nil {
		t.Fatalf("valid fixture fingerprint: %v", err)
	}
	if err = s.validateStructuralEditorGroup(entry); err != nil {
		t.Fatalf("valid fixture entry: %v", err)
	}
}

func copyEditorGroupJournalEntry(t *testing.T, entry *PreparedStructuralEditorGroup) *PreparedStructuralEditorGroup {
	t.Helper()
	raw, err := json.Marshal(entry)
	if err != nil {
		t.Fatal(err)
	}
	var copied PreparedStructuralEditorGroup
	if err = json.Unmarshal(raw, &copied); err != nil {
		t.Fatal(err)
	}
	return &copied
}

func requireEditorGroupEnvelope(t *testing.T, got, want *PreparedStructuralEditorGroup) {
	t.Helper()
	if got == nil || want == nil || !reflect.DeepEqual(got, want) {
		t.Fatal("complete first envelope/binding/checkpoint/parents changed or was incompletely recovered")
	}
}

func editorGroupBody(t *testing.T, entry *PreparedStructuralEditorGroup) []byte {
	t.Helper()
	raw, err := json.Marshal(entry)
	if err != nil {
		t.Fatal(err)
	}
	return raw
}

func putEditorGroupBody(t *testing.T, f *editorGroupJournalFixture, key string, body []byte) {
	t.Helper()
	// This is deliberate private-store corruption, never a public journal API.
	a := &anyenc.Arena{}
	doc := a.NewObject()
	doc.Set("id", a.NewString(key))
	doc.Set("body", a.NewString(string(body)))
	if err := f.store.coll.UpsertOne(context.Background(), doc); err != nil {
		t.Fatal(err)
	}
}

func TestStructuralEditorGroupJournalFirstEnvelopeAndColdRead(t *testing.T) {
	f := newEditorGroupJournalFixture(t)
	ctx := context.Background()
	first := editorGroupJournalEntry(t, f.store, "first-envelope")
	want := copyEditorGroupJournalEntry(t, first)
	writes, flushes := f.wrapped.writeCalls, f.wrapped.flushCalls
	got, err := f.store.ReserveStructuralEditorGroup(ctx, first)
	if err != nil {
		t.Fatal(err)
	}
	requireEditorGroupEnvelope(t, got, want)

	second := copyEditorGroupJournalEntry(t, want)
	second.ChangeID, second.Raw, second.Timestamp = "fixture-group-losing", []byte("different-envelope"), 99
	second.RawSHA256 = Digest(second.Raw)
	if err = f.store.validateStructuralEditorGroup(second); err != nil {
		t.Fatal(err)
	}
	repeated, err := f.store.ReserveStructuralEditorGroup(ctx, second)
	if err != nil {
		t.Fatal(err)
	}
	requireEditorGroupEnvelope(t, repeated, want)
	if f.wrapped.writeCalls != writes+2 || f.wrapped.flushCalls != flushes+2 {
		t.Fatal("each reservation must own one write transaction and repeat full durability")
	}

	first.Raw[0], got.Payload[0], repeated.NativeParents[0] = 'X', 'Y', "mutated-returned-parent"
	loaded, err := f.store.LoadStructuralEditorGroup(ctx, want.Binding)
	if err != nil {
		t.Fatal(err)
	}
	requireEditorGroupEnvelope(t, loaded, want)
	loaded.Raw[0] = 'Z'
	identity := f.store.Identity()
	if err = f.db.Close(); err != nil {
		t.Fatal(err)
	}
	f.db, f.store, f.wrapped = nil, nil, nil
	f.open(t)
	if f.store.Identity() != identity {
		t.Fatal("cold reopen adopted a different Store identity")
	}
	cold, err := f.store.LoadStructuralEditorGroup(ctx, want.Binding)
	if err != nil {
		t.Fatal(err)
	}
	requireEditorGroupEnvelope(t, cold, want)
	if f.wrapped.flushCalls != 0 {
		t.Fatal("Load manufactured a durability barrier")
	}
}

func TestStructuralEditorGroupJournalDurabilityFailureKeepsFirst(t *testing.T) {
	f := newEditorGroupJournalFixture(t)
	ctx := context.Background()
	first := editorGroupJournalEntry(t, f.store, "durability")
	failure := errors.New("injected Flush failure after real logical commit")
	f.wrapped.flushFailure = failure
	got, err := f.store.ReserveStructuralEditorGroup(ctx, first)
	if got != nil || !errors.Is(err, failure) || f.wrapped.flushCalls != 1 {
		t.Fatalf("failed barrier became an accepted preparation: %v", err)
	}
	loaded, err := f.store.LoadStructuralEditorGroup(ctx, first.Binding)
	if err != nil {
		t.Fatal(err)
	}
	requireEditorGroupEnvelope(t, loaded, first)
	if f.wrapped.flushCalls != 1 {
		t.Fatal("Load retried or erased a failed barrier")
	}

	retry := copyEditorGroupJournalEntry(t, first)
	retry.ChangeID, retry.Raw, retry.Timestamp = "fixture-retry-change", []byte("opaque-retry"), 100
	retry.RawSHA256 = Digest(retry.Raw)
	f.wrapped.flushFailure = nil
	recovered, err := f.store.ReserveStructuralEditorGroup(ctx, retry)
	if err != nil {
		t.Fatal(err)
	}
	requireEditorGroupEnvelope(t, recovered, first)
	if f.wrapped.flushCalls != 2 {
		t.Fatal("retry skipped the original full checkpoint")
	}
}

func TestStructuralEditorGroupJournalImmutableCollisions(t *testing.T) {
	f := newEditorGroupJournalFixture(t)
	ctx := context.Background()
	first := editorGroupJournalEntry(t, f.store, "immutable-operation")
	if _, err := f.store.ReserveStructuralEditorGroup(ctx, first); err != nil {
		t.Fatal(err)
	}
	for _, field := range []string{"epoch", "seed-activation", "seed-hash", "projection-hash", "parents", "payload", "object"} {
		t.Run(field, func(t *testing.T) {
			changed := copyEditorGroupJournalEntry(t, first)
			switch field {
			case "epoch":
				changed.EpochCID = "different-epoch"
			case "seed-activation":
				changed.SeedActivationCID = "different-seed-activation"
			case "seed-hash":
				changed.SeedSHA256 = Digest([]byte("different seed"))
			case "projection-hash":
				changed.ExpectedProjectionSHA256 = Digest([]byte("different projection"))
			case "parents":
				changed.NativeParents = []string{"different-parent"}
			case "payload":
				changed.Payload = []byte("different group payload")
			case "object":
				changed.Binding.ObjectID = "different-object"
			}
			// All constructors, hashes and fingerprint are valid; the duplicate
			// operation key must reach the actual immutable collision path.
			refreshEditorGroupJournalEntry(t, f.store, changed)
			flushes := f.wrapped.flushCalls
			got, err := f.store.ReserveStructuralEditorGroup(ctx, changed)
			if got != nil || !errors.Is(err, ErrStructuralEditorGroupCollision) {
				t.Fatalf("otherwise-valid %s collision admitted: %v", field, err)
			}
			if f.wrapped.flushCalls != flushes {
				t.Fatal("collision reached durability")
			}
			still, err := f.store.LoadStructuralEditorGroup(ctx, first.Binding)
			if err != nil {
				t.Fatal(err)
			}
			requireEditorGroupEnvelope(t, still, first)
		})
	}
}

func TestStructuralEditorGroupJournalOwnTransactionAndCancellation(t *testing.T) {
	f := newEditorGroupJournalFixture(t)
	ctx := context.Background()
	entry := editorGroupJournalEntry(t, f.store, "transaction-boundary")
	checkRefusal := func(t *testing.T, held context.Context, want error) {
		t.Helper()
		reads, writes, flushes := f.wrapped.readCalls, f.wrapped.writeCalls, f.wrapped.flushCalls
		if got, err := f.store.ReserveStructuralEditorGroup(held, entry); got != nil || !errors.Is(err, want) {
			t.Fatalf("reserve transaction refusal: %v", err)
		}
		if got, err := f.store.LoadStructuralEditorGroup(held, entry.Binding); got != nil || !errors.Is(err, want) {
			t.Fatalf("load transaction refusal: %v", err)
		}
		if f.wrapped.readCalls != reads || f.wrapped.writeCalls != writes || f.wrapped.flushCalls != flushes {
			t.Fatal("refusal entered a nested read/write transaction or durability")
		}
	}
	t.Run("ambient-read", func(t *testing.T) {
		tx, err := f.db.ReadTx(ctx)
		if err != nil {
			t.Fatal(err)
		}
		defer func() {
			if err := tx.Commit(); err != nil {
				t.Error(err)
			}
		}()
		checkRefusal(t, tx.Context(), ErrStructuralEditorGroupTransaction)
	})
	t.Run("ambient-write", func(t *testing.T) {
		tx, err := f.db.WriteTx(ctx)
		if err != nil {
			t.Fatal(err)
		}
		defer func() {
			if err := tx.Rollback(); err != nil {
				t.Error(err)
			}
		}()
		checkRefusal(t, tx.Context(), ErrStructuralEditorGroupTransaction)
	})
	t.Run("ended-read", func(t *testing.T) {
		tx, err := f.db.ReadTx(ctx)
		if err != nil {
			t.Fatal(err)
		}
		closed := false
		defer func() {
			if !closed {
				if err := tx.Commit(); err != nil {
					t.Error(err)
				}
			}
		}()
		held := tx.Context()
		if err := tx.Commit(); err != nil {
			t.Fatal(err)
		}
		closed = true
		checkRefusal(t, held, ErrStructuralEditorGroupTransaction)
	})
	t.Run("cancelled", func(t *testing.T) {
		cancelled, cancel := context.WithCancel(ctx)
		cancel()
		checkRefusal(t, cancelled, context.Canceled)
	})
	t.Run("nil-context", func(t *testing.T) {
		checkRefusal(t, nil, ErrStructuralEditorGroupBinding)
	})
	if got, err := f.store.LoadStructuralEditorGroup(ctx, entry.Binding); got != nil || !errors.Is(err, ErrNotFound) {
		t.Fatalf("refused preparation left a stored row: %v", err)
	}
}

func TestStructuralEditorGroupJournalBindingAndValueRefusals(t *testing.T) {
	f := newEditorGroupJournalFixture(t)
	ctx := context.Background()
	first := editorGroupJournalEntry(t, f.store, "closed-values")
	tests := []struct {
		name               string
		change             func(*PreparedStructuralEditorGroup)
		want               error
		fingerprintRefused bool
	}{
		{"foreign-store", func(e *PreparedStructuralEditorGroup) { e.Binding.StoreID = Digest([]byte("another store")) }, ErrStructuralEditorGroupBinding, false},
		{"foreign-account", func(e *PreparedStructuralEditorGroup) { e.Binding.AccountID = "another-account" }, ErrStructuralEditorGroupBinding, false},
		{"foreign-space", func(e *PreparedStructuralEditorGroup) { e.Binding.SpaceID = "another-space" }, ErrStructuralEditorGroupBinding, false},
		{"operation-hex", func(e *PreparedStructuralEditorGroup) { e.Binding.OperationID = strings.Repeat("A", 64) }, ErrStructuralEditorGroupBinding, false},
		{"object-id-bound", func(e *PreparedStructuralEditorGroup) {
			e.Binding.ObjectID = strings.Repeat("x", StructuralEditorGroupIDBytes+1)
		}, ErrStructuralEditorGroupBinding, false},
		{"object-id-nul", func(e *PreparedStructuralEditorGroup) { e.Binding.ObjectID = "object\x00suffix" }, ErrStructuralEditorGroupBinding, false},
		{"wrong-contract", func(e *PreparedStructuralEditorGroup) { e.Contract = StructuralActivationJournalContract }, ErrStructuralEditorGroupJournal, false},
		{"wrong-grammar", func(e *PreparedStructuralEditorGroup) { e.Grammar = "pinkha-structural-editor-v1" }, ErrStructuralEditorGroupJournal, false},
		{"fingerprint", func(e *PreparedStructuralEditorGroup) { e.Fingerprint = Digest([]byte("unrelated fingerprint")) }, ErrStructuralEditorGroupJournal, false},
		{"epoch-empty", func(e *PreparedStructuralEditorGroup) { e.EpochCID = "" }, ErrStructuralEditorGroupJournal, true},
		{"epoch-object", func(e *PreparedStructuralEditorGroup) { e.EpochCID = e.Binding.ObjectID }, ErrStructuralEditorGroupJournal, true},
		{"epoch-seed", func(e *PreparedStructuralEditorGroup) { e.EpochCID = e.SeedActivationCID }, ErrStructuralEditorGroupJournal, true},
		{"epoch-id-bound", func(e *PreparedStructuralEditorGroup) {
			e.EpochCID = strings.Repeat("e", StructuralEditorGroupIDBytes+1)
		}, ErrStructuralEditorGroupJournal, true},
		{"seed-empty", func(e *PreparedStructuralEditorGroup) { e.SeedActivationCID = "" }, ErrStructuralEditorGroupJournal, true},
		{"seed-object", func(e *PreparedStructuralEditorGroup) { e.SeedActivationCID = e.Binding.ObjectID }, ErrStructuralEditorGroupJournal, true},
		{"seed-utf8", func(e *PreparedStructuralEditorGroup) { e.SeedActivationCID = "\xff" }, ErrStructuralEditorGroupJournal, true},
		{"seed-sha", func(e *PreparedStructuralEditorGroup) { e.SeedSHA256 = strings.Repeat("A", 64) }, ErrStructuralEditorGroupJournal, true},
		{"projection-sha", func(e *PreparedStructuralEditorGroup) { e.ExpectedProjectionSHA256 = "short" }, ErrStructuralEditorGroupJournal, true},
		{"parents-empty", func(e *PreparedStructuralEditorGroup) { e.NativeParents = nil }, ErrStructuralEditorGroupJournal, true},
		{"parents-count", func(e *PreparedStructuralEditorGroup) {
			e.NativeParents = make([]string, StructuralEditorGroupParentCount+1)
			for i := range e.NativeParents {
				e.NativeParents[i] = fmt.Sprintf("parent-%02d", i)
			}
		}, ErrStructuralEditorGroupJournal, true},
		{"parents-order", func(e *PreparedStructuralEditorGroup) { e.NativeParents = []string{"parent-b", "parent-a"} }, ErrStructuralEditorGroupJournal, true},
		{"parents-duplicate", func(e *PreparedStructuralEditorGroup) { e.NativeParents = []string{"same", "same"} }, ErrStructuralEditorGroupJournal, true},
		{"parent-id-bound", func(e *PreparedStructuralEditorGroup) {
			e.NativeParents = []string{strings.Repeat("p", StructuralEditorGroupIDBytes+1)}
		}, ErrStructuralEditorGroupJournal, true},
		{"raw-empty", func(e *PreparedStructuralEditorGroup) { e.Raw = nil; e.RawSHA256 = Digest(e.Raw) }, ErrStructuralEditorGroupJournal, false},
		{"raw-bound", func(e *PreparedStructuralEditorGroup) {
			e.Raw = bytes.Repeat([]byte{'x'}, StructuralEditorGroupRawBytes+1)
			e.RawSHA256 = Digest(e.Raw)
		}, ErrStructuralEditorGroupJournal, false},
		{"raw-digest", func(e *PreparedStructuralEditorGroup) { e.RawSHA256 = Digest([]byte("wrong raw")) }, ErrStructuralEditorGroupJournal, false},
		{"raw-sha-canonical", func(e *PreparedStructuralEditorGroup) { e.RawSHA256 = strings.Repeat("A", 64) }, ErrStructuralEditorGroupJournal, false},
		{"payload-empty", func(e *PreparedStructuralEditorGroup) { e.Payload = nil; e.PayloadSHA256 = Digest(e.Payload) }, ErrStructuralEditorGroupJournal, true},
		{"payload-bound", func(e *PreparedStructuralEditorGroup) {
			e.Payload = bytes.Repeat([]byte{'x'}, StructuralEditorGroupPayloadBytes+1)
			e.PayloadSHA256 = Digest(e.Payload)
		}, ErrStructuralEditorGroupJournal, true},
		{"payload-digest", func(e *PreparedStructuralEditorGroup) { e.PayloadSHA256 = Digest([]byte("wrong payload")) }, ErrStructuralEditorGroupJournal, false},
		{"change-object", func(e *PreparedStructuralEditorGroup) { e.ChangeID = e.Binding.ObjectID }, ErrStructuralEditorGroupJournal, false},
		{"change-epoch", func(e *PreparedStructuralEditorGroup) { e.ChangeID = e.EpochCID }, ErrStructuralEditorGroupJournal, false},
		{"change-seed", func(e *PreparedStructuralEditorGroup) { e.ChangeID = e.SeedActivationCID }, ErrStructuralEditorGroupJournal, false},
		{"change-parent", func(e *PreparedStructuralEditorGroup) { e.ChangeID = e.NativeParents[0] }, ErrStructuralEditorGroupJournal, false},
		{"timestamp-zero", func(e *PreparedStructuralEditorGroup) { e.Timestamp = 0 }, ErrStructuralEditorGroupJournal, false},
		{"timestamp-negative", func(e *PreparedStructuralEditorGroup) { e.Timestamp = -1 }, ErrStructuralEditorGroupJournal, false},
	}
	for _, item := range tests {
		t.Run(item.name, func(t *testing.T) {
			bad := copyEditorGroupJournalEntry(t, first)
			item.change(bad)
			if item.fingerprintRefused {
				// These invalid immutable inputs reach their own constructor
				// gate, before a stored fingerprint could be compared.
				fp, err := f.store.StructuralEditorGroupFingerprint(bad.Binding,
					bad.EpochCID, bad.SeedActivationCID, bad.SeedSHA256,
					bad.ExpectedProjectionSHA256, bad.NativeParents, bad.Payload)
				if fp != "" || !errors.Is(err, ErrStructuralEditorGroupJournal) {
					t.Fatalf("invalid immutable constructor admitted: %v", err)
				}
			}
			reads, writes, flushes := f.wrapped.readCalls, f.wrapped.writeCalls, f.wrapped.flushCalls
			got, err := f.store.ReserveStructuralEditorGroup(ctx, bad)
			if got != nil || !errors.Is(err, item.want) {
				t.Fatalf("invalid %s admitted: %v", item.name, err)
			}
			if f.wrapped.readCalls != reads || f.wrapped.writeCalls != writes || f.wrapped.flushCalls != flushes {
				t.Fatal("invalid entry reached a DB transaction or durability")
			}
		})
	}
	if got, err := f.store.LoadStructuralEditorGroup(ctx, first.Binding); got != nil || !errors.Is(err, ErrNotFound) {
		t.Fatalf("invalid proposed entries created a journal row: %v", err)
	}
}

func TestStructuralEditorGroupJournalCanonicalStoredBody(t *testing.T) {
	f := newEditorGroupJournalFixture(t)
	ctx := context.Background()
	first := editorGroupJournalEntry(t, f.store, "stored-body")
	if _, err := f.store.ReserveStructuralEditorGroup(ctx, first); err != nil {
		t.Fatal(err)
	}
	key, err := structuralEditorGroupKey(first.Binding.OperationID)
	if err != nil {
		t.Fatal(err)
	}
	canonical := editorGroupBody(t, first)
	wrongContract := copyEditorGroupJournalEntry(t, first)
	wrongContract.Contract = "other-contract"
	wrongGrammar := copyEditorGroupJournalEntry(t, first)
	wrongGrammar.Grammar = "other-grammar"
	wrongBinding := copyEditorGroupJournalEntry(t, first)
	wrongBinding.Binding.ObjectID = "different-valid-object"
	refreshEditorGroupJournalEntry(t, f.store, wrongBinding)
	oversized := append(append([]byte(nil), canonical...), bytes.Repeat([]byte{' '}, StructuralEditorGroupEntryBytes+1-len(canonical))...)
	if len(oversized) != StructuralEditorGroupEntryBytes+1 || !json.Valid(oversized) {
		t.Fatal("encoded-size fixture must be otherwise parseable JSON exactly one byte over its storage bound")
	}
	tests := []struct {
		name string
		body []byte
		want error
	}{
		{"unknown-member", append(append([]byte(nil), canonical[:len(canonical)-1]...), []byte(",\"unknown\":true}")...), ErrStructuralEditorGroupJournal},
		{"duplicate-member", append(append([]byte(nil), canonical[:len(canonical)-1]...), []byte(",\"timestamp\":1}")...), ErrStructuralEditorGroupJournal},
		{"case-alias-member", append(append([]byte(nil), canonical[:len(canonical)-1]...), []byte(",\"Timestamp\":1}")...), ErrStructuralEditorGroupJournal},
		{"nested-duplicate-binding", bytes.Replace(canonical,
			[]byte(fmt.Sprintf("\"storeId\":%q", first.Binding.StoreID)),
			[]byte(fmt.Sprintf("\"storeId\":%q,\"storeId\":%q", first.Binding.StoreID, first.Binding.StoreID)), 1), ErrStructuralEditorGroupJournal},
		{"nested-unknown-binding", bytes.Replace(canonical, []byte("\"operationId\":"), []byte("\"extra\":true,\"operationId\":"), 1), ErrStructuralEditorGroupJournal},
		{"trailing-data", append(append([]byte(nil), canonical...), []byte("{}")...), ErrStructuralEditorGroupJournal},
		{"noncanonical-whitespace", append(append([]byte(nil), canonical...), '\n'), ErrStructuralEditorGroupJournal},
		{"invalid-utf8", bytes.Replace(canonical, []byte("fixture-object"), []byte{0xff}, 1), ErrStructuralEditorGroupJournal},
		{"wrong-contract", editorGroupBody(t, wrongContract), ErrStructuralEditorGroupJournal},
		{"wrong-grammar", editorGroupBody(t, wrongGrammar), ErrStructuralEditorGroupJournal},
		{"complete-binding", editorGroupBody(t, wrongBinding), ErrStructuralEditorGroupCollision},
		{"encoded-store-bound", oversized, ErrStructuralEditorGroupJournal},
	}
	for _, item := range tests {
		t.Run(item.name, func(t *testing.T) {
			putEditorGroupBody(t, f, key, item.body)
			flushes := f.wrapped.flushCalls
			got, err := f.store.LoadStructuralEditorGroup(ctx, first.Binding)
			if got != nil || !errors.Is(err, item.want) {
				t.Fatalf("stored %s accepted: %v", item.name, err)
			}
			if f.wrapped.flushCalls != flushes {
				t.Fatal("Load issued a durability barrier")
			}
			doc, err := f.store.coll.FindId(ctx, key)
			if err != nil {
				t.Fatal(err)
			}
			if !bytes.Equal(doc.Value().GetStringBytes("body"), item.body) {
				t.Fatal("Load repaired or rewrote private evidence")
			}
			putEditorGroupBody(t, f, key, canonical)
			restored, err := f.store.LoadStructuralEditorGroup(ctx, first.Binding)
			if err != nil {
				t.Fatal(err)
			}
			requireEditorGroupEnvelope(t, restored, first)
		})
	}
}

func TestStructuralEditorGroupJournalInclusiveLimits(t *testing.T) {
	f := newEditorGroupJournalFixture(t)
	ctx := context.Background()
	entry := editorGroupJournalEntry(t, f.store, "inclusive-limits")
	entry.Binding.ObjectID = strings.Repeat("O", StructuralEditorGroupIDBytes)
	entry.EpochCID = strings.Repeat("E", StructuralEditorGroupIDBytes)
	entry.SeedActivationCID = strings.Repeat("S", StructuralEditorGroupIDBytes)
	entry.ChangeID = strings.Repeat("C", StructuralEditorGroupIDBytes)
	entry.Raw = bytes.Repeat([]byte{0x80}, StructuralEditorGroupRawBytes)
	entry.Payload = bytes.Repeat([]byte{0xfe}, StructuralEditorGroupPayloadBytes)
	entry.NativeParents = make([]string, StructuralEditorGroupParentCount)
	for i := range entry.NativeParents {
		entry.NativeParents[i] = fmt.Sprintf("parent-%02d", i)
	}
	entry.Timestamp = int64(1<<63 - 1)
	refreshEditorGroupJournalEntry(t, f.store, entry)
	if len(editorGroupBody(t, entry)) > StructuralEditorGroupEntryBytes {
		t.Fatal("valid inclusive fields exceed declared encoded entry bound")
	}
	got, err := f.store.ReserveStructuralEditorGroup(ctx, entry)
	if err != nil {
		t.Fatal(err)
	}
	requireEditorGroupEnvelope(t, got, entry)
	loaded, err := f.store.LoadStructuralEditorGroup(ctx, entry.Binding)
	if err != nil {
		t.Fatal(err)
	}
	requireEditorGroupEnvelope(t, loaded, entry)
}

func TestStructuralEditorGroupJournalOperationNamespaceAndForeignStore(t *testing.T) {
	f := newEditorGroupJournalFixture(t)
	ctx := context.Background()
	first := editorGroupJournalEntry(t, f.store, "shared-operation-id")
	if _, err := f.store.ReserveStructuralEditorGroup(ctx, first); err != nil {
		t.Fatal(err)
	}

	// The prior activation API is unchanged and has a disjoint key. Neither
	// successful private reservation proves the labels describe native rows.
	activation := &PreparedStructuralActivation{
		Contract: StructuralActivationJournalContract,
		Binding: StructuralActivationBinding{
			StoreID: first.Binding.StoreID, AccountID: first.Binding.AccountID,
			SpaceID: first.Binding.SpaceID, ObjectID: first.Binding.ObjectID,
			OperationID: first.Binding.OperationID,
		},
		SeedSHA256: first.SeedSHA256, NativeParents: []string{"activation-parent"},
		ChangeID: first.SeedActivationCID, Raw: []byte("opaque-activation-envelope"),
		Payload: []byte("opaque-activation-payload"), Timestamp: 1,
	}
	activation.RawSHA256, activation.PayloadSHA256 = Digest(activation.Raw), Digest(activation.Payload)
	var err error
	activation.Fingerprint, err = f.store.StructuralActivationFingerprint(
		activation.Binding, activation.SeedSHA256, activation.NativeParents, activation.Payload)
	if err != nil {
		t.Fatal(err)
	}
	oldKey, err := structuralActivationKey(activation.Binding.OperationID)
	if err != nil {
		t.Fatal(err)
	}
	newKey, err := structuralEditorGroupKey(first.Binding.OperationID)
	if err != nil || oldKey == newKey {
		t.Fatal("old activation and new group key namespaces overlap")
	}
	old, err := f.store.ReserveStructuralActivation(ctx, activation)
	if err != nil || !reflect.DeepEqual(old, activation) {
		t.Fatalf("old activation grammar changed: %v", err)
	}
	still, err := f.store.LoadStructuralEditorGroup(ctx, first.Binding)
	if err != nil {
		t.Fatal(err)
	}
	requireEditorGroupEnvelope(t, still, first)

	second := copyEditorGroupJournalEntry(t, first)
	second.Binding.OperationID = Digest([]byte("independent-operation-id"))
	second.Payload, second.Raw, second.ChangeID = []byte("independent-payload"), []byte("independent-envelope"), "independent-change"
	refreshEditorGroupJournalEntry(t, f.store, second)
	newEntry, err := f.store.ReserveStructuralEditorGroup(ctx, second)
	if err != nil {
		t.Fatal(err)
	}
	requireEditorGroupEnvelope(t, newEntry, second)
	still, err = f.store.LoadStructuralEditorGroup(ctx, first.Binding)
	if err != nil {
		t.Fatal(err)
	}
	requireEditorGroupEnvelope(t, still, first)

	other := newEditorGroupJournalFixture(t)
	if other.store.Identity().StoreID == first.Binding.StoreID {
		t.Fatal("distinct real DB reused Store generation")
	}
	writes, flushes := other.wrapped.writeCalls, other.wrapped.flushCalls
	if got, err := other.store.ReserveStructuralEditorGroup(ctx, first); got != nil || !errors.Is(err, ErrStructuralEditorGroupBinding) {
		t.Fatalf("foreign physical Store admitted old preparation: %v", err)
	}
	if other.wrapped.writeCalls != writes || other.wrapped.flushCalls != flushes {
		t.Fatal("foreign binding entered a write")
	}
}
