package crdt

import (
	"bytes"
	"context"
	"errors"
	"fmt"
	"path/filepath"
	"strings"
	"testing"

	anystore "github.com/anyproto/any-store/v2"
	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/schema"
)

// These controls use a real any-store DB and original Controller metadata.
// Their small Change labels are detached storage fixtures, not signed native
// envelopes, ACL grants, verified checkpoints or editor-operation acceptance.
type projectionFixture struct {
	path string
	db anystore.DB
	controller *Controller
}

func openProjectionFixture(t *testing.T) *projectionFixture {
	t.Helper()
	f := &projectionFixture{path: filepath.Join(t.TempDir(), "projection.db")}
	f.open(t)
	t.Cleanup(func() {
		if f.controller != nil { _ = f.controller.CloseOwnedCollections() }
		if f.db != nil { if err := f.db.Close(); err != nil { t.Errorf("close real DB: %v", err) } }
	})
	return f
}

func (f *projectionFixture) open(t *testing.T) {
	t.Helper()
	ctx := context.Background()
	db, err := anystore.Open(ctx, f.path, nil)
	if err != nil { t.Fatal(err) }
	controller, err := NewController(ctx, "object", db, HandlerReg{
		Name: structuralProjectionDataset, Handler: DefaultHandler{},
		Schema: schema.Dataset{Dynamic: true},
	})
	if err != nil { _ = db.Close(); t.Fatal(err) }
	controller.SetSpaceId("space")
	f.db, f.controller = db, controller
}

func projectionBatch(label string) StructuralProjectionBatch {
	checkpoint := []byte("{\"fixture\":\"checkpoint\"}")
	return StructuralProjectionBatch{
		SpaceID: "space", ObjectID: "object", Dataset: structuralProjectionDataset,
		Epoch: "epoch", CheckpointSHA256: structuralProjectionSHA(checkpoint),
		NativeFrontier: []string{label}, NativeInputIDs: []string{"epoch", label},
		Documents: []StructuralProjectionDocument{
			{Kind: "checkpoint", ID: "epoch", Body: checkpoint},
			{Kind: "row", ID: "row-a", Body: []byte("{\"text\":\"before\",\"opaque\":[1,2]}")},
			{Kind: "binding", ID: "marker", Body: []byte("{\"target\":\"row-a\"}")},
			{Kind: "outcome", ID: label, Body: []byte("{\"status\":\"applied-provisionally\"}")},
		},
	}
}

func projectionChange(id string, seq uint64) Change {
	return Change{SpaceId: "space", ObjectId: "object", Dataset: structuralProjectionDataset,
		DataVersion: "fixture-native-structural", ChangeId: id, VersionId: VersionId(id),
		AddSeq: seq, Creator: "fixture-writer", ACLHeadId: "fixture-acl", PrevIds: []string{"epoch"}}
}

func projectionBody(t *testing.T, s *StructuralProjectionSnapshot, kind, id string) []byte {
	t.Helper()
	if s == nil { t.Fatal("missing complete snapshot") }
	for _, doc := range s.Batch.Documents {
		if doc.Kind == kind && doc.ID == id { return doc.Body }
	}
	t.Fatalf("missing %s/%s", kind, id)
	return nil
}

func TestStructuralProjectionAtomicCellsAndColdRead(t *testing.T) {
	f := openProjectionFixture(t)
	ctx := context.Background()
	batch := projectionBatch("change-one")
	saved, err := f.controller.CommitStructuralProjection(ctx, projectionChange("change-one", 1), "", batch)
	if err != nil { t.Fatal(err) }
	if saved == nil || !saved.Provisional || saved.MaxAddSeq != 1 || f.controller.MaxAddSeq() != 1 {
		t.Fatal("missing real atomic metadata/provisional result")
	}
	if !bytes.Equal(projectionBody(t, saved, "row", "row-a"), batch.Documents[1].Body) {
		t.Fatal("row bytes or unknown content changed")
	}
	// Returned/source slices are owned: caller mutation must not alter DB bytes.
	batch.Documents[1].Body[0] = 'X'
	projectionBody(t, saved, "row", "row-a")[0] = 'Y'
	stored, err := f.controller.ReadStructuralProjection(ctx)
	if err != nil { t.Fatal(err) }
	if projectionBody(t, stored, "row", "row-a")[0] != '{' { t.Fatal("caller alias reached stored row") }
	wantHash := stored.SHA256
	if err = f.controller.CloseOwnedCollections(); err != nil { t.Fatal(err) }
	if err = f.db.Close(); err != nil { t.Fatal(err) }
	f.controller, f.db = nil, nil
	f.open(t)
	cold, err := f.controller.ReadStructuralProjection(ctx)
	if err != nil { t.Fatal(err) }
	if cold == nil || cold.SHA256 != wantHash || cold.MaxAddSeq != 1 || f.controller.MaxAddSeq() != 1 {
		t.Fatal("cold full projection and original Controller metadata diverged")
	}
}

type projectionFaultDB struct {
	anystore.DB
	failHead bool
	err error
}
type projectionFaultCollection struct {
	anystore.Collection
	owner *projectionFaultDB
}

func (db *projectionFaultDB) Collection(ctx context.Context, name string, options ...anystore.CollectionOptions) (anystore.Collection, error) {
	c, err := db.DB.Collection(ctx, name, options...)
	if err != nil { return nil, err }
	if strings.HasPrefix(name, "_pinkha_structural_") {
		return &projectionFaultCollection{Collection: c, owner: db}, nil
	}
	return c, nil
}

func (c *projectionFaultCollection) UpsertOne(ctx context.Context, doc *anyenc.Value) error {
	if c.owner.failHead && doc.GetString("id") == "head" { return c.owner.err }
	return c.Collection.UpsertOne(ctx, doc)
}

func TestStructuralProjectionWriteFailureRollsBackWholeBatch(t *testing.T) {
	f := openProjectionFixture(t)
	ctx := context.Background()
	before, err := f.controller.CommitStructuralProjection(ctx, projectionChange("one", 1), "", projectionBatch("one"))
	if err != nil { t.Fatal(err) }
	failure := errors.New("injected head-write failure after dirty cells")
	wrapped := &projectionFaultDB{DB: f.db, failHead: true, err: failure}
	f.controller.db = wrapped
	next := projectionBatch("two")
	next.Documents[1].Body = []byte("{\"text\":\"after\"}")
	next.Documents = append(next.Documents, StructuralProjectionDocument{Kind: "row", ID: "row-b", Body: []byte("{\"text\":\"new\"}")})
	next.NativeInputIDs = append(next.NativeInputIDs, "one")
	got, err := f.controller.CommitStructuralProjection(ctx, projectionChange("two", 2), before.SHA256, next)
	if got != nil || !errors.Is(err, failure) { t.Fatalf("lost actual write error: %v", err) }
	wrapped.failHead = false
	after, err := f.controller.ReadStructuralProjection(ctx)
	if err != nil { t.Fatal(err) }
	if after.SHA256 != before.SHA256 || after.MaxAddSeq != 1 || f.controller.MaxAddSeq() != 1 ||
		!bytes.Equal(projectionBody(t, after, "row", "row-a"), projectionBody(t, before, "row", "row-a")) {
		t.Fatal("partial cell/metadata effect escaped real rollback")
	}
	for _, doc := range after.Batch.Documents {
		if doc.Kind == "row" && doc.ID == "row-b" { t.Fatal("new row escaped failed transaction") }
	}
	// Retry the same proposed complete state, then verify the original update.
	committed, err := f.controller.CommitStructuralProjection(ctx, projectionChange("two", 2), before.SHA256, next)
	if err != nil { t.Fatal(err) }
	if committed.MaxAddSeq != 2 || string(projectionBody(t, committed, "row", "row-b")) != "{\"text\":\"new\"}" {
		t.Fatal("exact retry did not commit complete result")
	}
}

func TestStructuralProjectionCASAndLostACK(t *testing.T) {
	f := openProjectionFixture(t)
	ctx := context.Background()
	first, err := f.controller.CommitStructuralProjection(ctx, projectionChange("one", 1), "", projectionBatch("one"))
	if err != nil { t.Fatal(err) }
	next := projectionBatch("two")
	next.NativeInputIDs = append(next.NativeInputIDs, "one")
	next.Documents[1].Body = []byte("{\"text\":\"second\"}")
	second, err := f.controller.CommitStructuralProjection(ctx, projectionChange("two", 2), first.SHA256, next)
	if err != nil { t.Fatal(err) }
	// Simulate a caller retaining the preceding head after losing only the
	// successful acknowledgement. The exact manifest is observed idempotently.
	retry, err := f.controller.CommitStructuralProjection(ctx, projectionChange("two", 2), first.SHA256, next)
	if err != nil || retry == nil || retry.SHA256 != second.SHA256 ||
		retry.MaxAddSeq != second.MaxAddSeq || retry.MaxApplySeq != second.MaxApplySeq {
		t.Fatalf("exact lost-ACK retry: %v", err)
	}
	third := projectionBatch("three")
	third.NativeInputIDs = append(third.NativeInputIDs, "one", "two")
	third.Documents[1].Body = []byte("{\"text\":\"stale replacement\"}")
	if _, err = f.controller.CommitStructuralProjection(ctx, projectionChange("three", 3), first.SHA256, third);
		!errors.Is(err, ErrStructuralProjectionStale) { t.Fatalf("stale head accepted: %v", err) }
	if _, err = f.controller.CommitStructuralProjection(ctx, projectionChange("three", 2), second.SHA256, third);
		!errors.Is(err, ErrStructuralProjectionStale) { t.Fatalf("nonadvancing local replay replaced state: %v", err) }
	forgot := projectionBatch("three")
	forgot.NativeInputIDs = append(forgot.NativeInputIDs, "two")
	if _, err = f.controller.CommitStructuralProjection(ctx, projectionChange("three", 3), second.SHA256, forgot);
		!errors.Is(err, ErrStructuralProjectionStale) { t.Fatalf("same checkpoint forgot prior native input: %v", err) }
	current, err := f.controller.ReadStructuralProjection(ctx)
	if err != nil || current.SHA256 != second.SHA256 || f.controller.MaxAddSeq() != 2 {
		t.Fatal("stale write altered complete projection")
	}
}

func TestStructuralProjectionClosedInputAndCorruptionRefusal(t *testing.T) {
	f := openProjectionFixture(t)
	ctx := context.Background()
	batch := projectionBatch("one")
	bad := projectionBatch("one")
	bad.Documents = append(bad.Documents, StructuralProjectionDocument{Kind: "row", ID: "late-invalid", Body: []byte("{")})
	if _, err := f.controller.CommitStructuralProjection(ctx, projectionChange("one", 1), "", bad);
		!errors.Is(err, ErrStructuralProjection) { t.Fatalf("malformed last cell: %v", err) }
	empty, err := f.controller.ReadStructuralProjection(ctx)
	if err != nil || empty != nil || f.controller.MaxAddSeq() != 0 { t.Fatal("prevalidation wrote a partial projection") }
	foreign := projectionBatch("one")
	foreign.SpaceID = "foreign"
	if _, err = f.controller.CommitStructuralProjection(ctx, projectionChange("one", 1), "", foreign);
		!errors.Is(err, ErrStructuralProjection) { t.Fatalf("foreign native scope: %v", err) }
	tx, err := f.db.WriteTx(ctx)
	if err != nil { t.Fatal(err) }
	_, nestedErr := f.controller.CommitStructuralProjection(tx.Context(), projectionChange("one", 1), "", batch)
	_, readNestedErr := f.controller.ReadStructuralProjection(tx.Context())
	rollbackErr := tx.Rollback()
	if rollbackErr != nil { t.Fatal(rollbackErr) }
	if !errors.Is(nestedErr, ErrStructuralProjectionTransaction) || !errors.Is(readNestedErr, ErrStructuralProjectionTransaction) {
		t.Fatal("ambient transaction was treated as an outer commit/read")
	}
	saved, err := f.controller.CommitStructuralProjection(ctx, projectionChange("one", 1), "", batch)
	if err != nil { t.Fatal(err) }
	coll, err := f.db.OpenCollection(ctx, structuralProjectionCollection("space", "object"))
	if err != nil { t.Fatal(err) }
	// A manifest cannot silently omit an extra derived cell in the same store.
	if err = coll.UpsertOne(ctx, structuralProjectionDocument("row/unlisted", []byte("{}"))); err != nil { t.Fatal(err) }
	if _, err = f.controller.ReadStructuralProjection(ctx); !errors.Is(err, ErrStructuralProjectionCorrupt) {
		t.Fatalf("extra cell accepted as a complete view: %v", err)
	}
	if _, err = f.controller.CommitStructuralProjection(ctx, projectionChange("one", 1), saved.SHA256, batch);
		!errors.Is(err, ErrStructuralProjectionCorrupt) { t.Fatalf("corrupt prior store overwritten: %v", err) }
}

func TestStructuralProjectionLeavesOrdinaryTombstonesUntouched(t *testing.T) {
	f := openProjectionFixture(t)
	ctx := context.Background()
	arena := &anyenc.Arena{}
	row := arena.NewObject()
	row.Set("text", arena.NewString("ordinary"))
	create := projectionChange("legacy-create", 1)
	create.Records = []RecordChange{{Id: "old-native-id", Upsert: true, Ops: []Op{{Type: OpSet, Payload: row}}}}
	if err := f.controller.ApplyChange(ctx, create); err != nil { t.Fatal(err) }
	remove := projectionChange("legacy-delete", 2)
	remove.VersionId = VersionId("zz-legacy-delete")
	remove.Records = []RecordChange{{Id: "old-native-id", Ops: []Op{{Type: OpDelete}}}}
	if err := f.controller.ApplyChange(ctx, remove); err != nil { t.Fatal(err) }
	old, err := f.controller.Lookup(ctx, structuralProjectionDataset, "old-native-id")
	if err != nil || old == nil || old.Get(DeletedAtField) == nil { t.Fatal("ordinary fixture did not reach permanent tombstone") }
	batch := projectionBatch("structural-observation")
	batch.Documents = append(batch.Documents,
		StructuralProjectionDocument{Kind: "row", ID: "fresh-native-id", Body: []byte("{\"origin\":\"fresh-native-id\",\"active\":true}")},
		StructuralProjectionDocument{Kind: "permanent", ID: "old-native-id", Body: []byte("{\"permanent\":true}")})
	if _, err = f.controller.CommitStructuralProjection(ctx, projectionChange("structural-observation", 3), "", batch); err != nil { t.Fatal(err) }
	unchanged, err := f.controller.Lookup(ctx, structuralProjectionDataset, "old-native-id")
	if err != nil || unchanged == nil || unchanged.Get(DeletedAtField) == nil || unchanged.Get("text") != nil {
		t.Fatal("private projection rewrote the ordinary tombstone")
	}
	freshOrdinary, err := f.controller.Lookup(ctx, structuralProjectionDataset, "fresh-native-id")
	if err != nil || freshOrdinary != nil { t.Fatal("derived cell became an ordinary CRDT upsert") }
}

// The exact bound is usable, while one additional otherwise valid native ID
// refuses before any DB effect. This is a functional bound/ownership control;
// the source-order peer separately establishes that no oversized input map is
// allocated before prepareStructuralProjection admits the finite input slice.
func TestStructuralProjectionInputLimitAndOwnedCanonicalIDs(t *testing.T) {
	f := openProjectionFixture(t)
	ctx := context.Background()
	batch := projectionBatch("one")
	batch.NativeInputIDs = make([]string, structuralProjectionInputIDs)
	batch.NativeInputIDs[0], batch.NativeInputIDs[1] = "epoch", "one"
	for i := 2; i < len(batch.NativeInputIDs); i++ {
		// Deliberately reverse the generated portion so storage must own the
		// canonical sorted result rather than retain the caller's input order.
		batch.NativeInputIDs[i] = fmt.Sprintf("input-%04d", len(batch.NativeInputIDs)-i)
	}
	over := batch
	over.NativeInputIDs = append(append([]string(nil), batch.NativeInputIDs...), "one-over-limit")
	if got, err := f.controller.CommitStructuralProjection(ctx, projectionChange("one", 1), "", over);
		got != nil || !errors.Is(err, ErrStructuralProjection) {
		t.Fatalf("oversized input set: result=%#v error=%v", got, err)
	}
	empty, err := f.controller.ReadStructuralProjection(ctx)
	if err != nil || empty != nil || f.controller.MaxAddSeq() != 0 {
		t.Fatalf("oversized input set changed storage: result=%#v error=%v", empty, err)
	}
	saved, err := f.controller.CommitStructuralProjection(ctx, projectionChange("one", 1), "", batch)
	if err != nil { t.Fatal(err) }
	if saved == nil || len(saved.Batch.NativeInputIDs) != structuralProjectionInputIDs ||
		saved.MaxAddSeq != 1 || !saved.Provisional {
		t.Fatal("exact bounded input set did not commit")
	}
	for i := 1; i < len(saved.Batch.NativeInputIDs); i++ {
		if saved.Batch.NativeInputIDs[i-1] >= saved.Batch.NativeInputIDs[i] {
			t.Fatal("stored native input IDs are not canonical and unique")
		}
	}
	wantIDs := strings.Join(saved.Batch.NativeInputIDs, "\n")
	wantSHA := saved.SHA256
	batch.NativeInputIDs[0] = "caller-mutated-source"
	saved.Batch.NativeInputIDs[0] = "caller-mutated-result"
	current, err := f.controller.ReadStructuralProjection(ctx)
	if err != nil || current == nil || current.SHA256 != wantSHA ||
		strings.Join(current.Batch.NativeInputIDs, "\n") != wantIDs || f.controller.MaxAddSeq() != 1 {
		t.Fatalf("caller aliases changed bounded stored inputs: result=%#v error=%v", current, err)
	}
}
