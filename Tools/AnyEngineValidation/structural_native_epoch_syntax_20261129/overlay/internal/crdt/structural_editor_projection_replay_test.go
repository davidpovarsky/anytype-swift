package crdt

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"testing"
)

// Actual DB/Controller controls for the advancing replay transaction. The
// envelope labels remain explicit DATA fixtures; native historical authority
// is tested separately by the Object's signed-fixture cohort.
func editorReplayChange(id string, seq uint64) Change {
	change := projectionChange(id, seq)
	change.DataVersion = "pinkha-structural-editor-v2"
	return change
}

func TestEditorReplayProjectionCannotAdoptReadAheadCachePosition(t *testing.T) {
	f := openProjectionFixture(t)
	ctx := context.Background()
	editorRefreshOrdinary(t, f, "ordinary-before", 2)
	position := f.controller.StructuralProjectionPosition()
	batch := projectionBatch("event")
	read, err := f.controller.RefreshEditorLifecycleProjection(ctx, position, "", batch)
	if err != nil {
		t.Fatal(err)
	}
	collection, err := f.db.OpenCollection(ctx, editorLifecycleProjectionCollection("space", "object"))
	if err != nil {
		t.Fatal(err)
	}
	defer collection.Close()
	body, err := structuralProjectionReadDocument(ctx, collection, "head", structuralProjectionHeadBytes)
	if err != nil {
		t.Fatal(err)
	}
	var cached structuralProjectionHead
	if json.Unmarshal(body, &cached) != nil {
		t.Fatal("actual head fixture")
	}
	// Explicit surviving-cache DATA, not a fabricated native replay position.
	// A cold/reindexed Controller can lag a private current-view cache. The
	// cache's numbers must never leapfrog the exact replay trigger.
	cached.MaxAddSeq, cached.MaxApplySeq = 100, 200
	body, err = json.Marshal(cached)
	if err != nil {
		t.Fatal(err)
	}
	if err = collection.UpsertOne(ctx, structuralProjectionDocument("head", body)); err != nil {
		t.Fatal(err)
	}
	got, err := f.controller.CommitEditorLifecycleProjectionReplay(ctx, position, editorReplayChange("event", 3), "", batch)
	if err != nil {
		t.Fatal(err)
	}
	if got == nil || !got.Provisional || got.SHA256 != read.SHA256 ||
		got.MaxAddSeq != 3 || got.MaxApplySeq < position.ApplySeq || got.MaxApplySeq == 200 ||
		f.controller.StructuralProjectionPosition() != (StructuralProjectionPosition{3, got.MaxApplySeq}) {
		t.Fatal("derived cache positions were adopted as replay authority")
	}
	add, apply, _, err := LoadMeta(ctx, f.controller.metaColl, "object")
	if err != nil || add != 3 || apply != got.MaxApplySeq {
		t.Fatal("wrong persisted original metadata")
	}
	ordinary, err := f.controller.Lookup(ctx, structuralProjectionDataset, "ordinary-row")
	if err != nil || ordinary == nil || ordinary.GetString("text") != "ordinary ordinary-before" {
		t.Fatal("projection replay altered ordinary row content")
	}
	if err = f.controller.CloseOwnedCollections(); err != nil {
		t.Fatal(err)
	}
	if err = f.db.Close(); err != nil {
		t.Fatal(err)
	}
	f.controller, f.db = nil, nil
	f.open(t)
	cold, err := f.controller.ReadEditorLifecycleProjection(ctx)
	if err != nil || cold == nil || cold.SHA256 != got.SHA256 ||
		f.controller.StructuralProjectionPosition() != (StructuralProjectionPosition{3, got.MaxApplySeq}) {
		t.Fatal("cold replay progress did not retain the exact trigger")
	}
}

func TestEditorReplayProjectionRollsBackCellsHeadAndOrdinaryMetadata(t *testing.T) {
	for _, mode := range []string{"metadata-after-write", "position-moved-after-cells"} {
		t.Run(mode, func(t *testing.T) {
			f := openProjectionFixture(t)
			ctx := context.Background()
			before, err := f.controller.CommitEditorLifecycleProjectionReplay(ctx,
				f.controller.StructuralProjectionPosition(), editorReplayChange("one", 1), "", projectionBatch("one"))
			if err != nil {
				t.Fatal(err)
			}
			position := f.controller.StructuralProjectionPosition()
			originalMeta := f.controller.metaColl
			failure := errors.New("real metadata write completed before injected refusal")
			meta := &activationReplayMetaFault{Collection: originalMeta, failure: failure}
			db := &editorRefreshFaultDB{DB: f.db}
			if mode == "metadata-after-write" {
				f.controller.metaColl = meta
			} else {
				db.atHead = func() { f.controller.maxApplySeq++ }
				f.controller.db = db
			}
			next := projectionBatch("two")
			next.NativeInputIDs = append(next.NativeInputIDs, "one")
			next.Documents[1].Body = []byte("{\"text\":\"changed\"}")
			next.Documents = append(next.Documents, StructuralProjectionDocument{Kind: "row", ID: "new", Body: []byte("{}")})
			got, err := f.controller.CommitEditorLifecycleProjectionReplay(ctx, position, editorReplayChange("two", 2), before.SHA256, next)
			want := failure
			if mode == "position-moved-after-cells" {
				want = ErrStructuralProjectionStale
			}
			if got != nil || !errors.Is(err, want) {
				t.Fatalf("wrong boundary: %#v %v", got, err)
			}
			if mode == "metadata-after-write" && meta.afterWrites != 1 {
				t.Fatal("metadata failure was not reached")
			}
			meta.failure = nil
			db.atHead = nil
			f.controller.maxApplySeq = position.ApplySeq
			f.controller.metaColl = originalMeta
			if f.controller.StructuralProjectionPosition() != position {
				t.Fatal("failed commit changed mirrors")
			}
			after, err := f.controller.ReadEditorLifecycleProjection(ctx)
			if err != nil || after == nil || after.SHA256 != before.SHA256 ||
				!bytes.Equal(projectionBody(t, after, "row", "row-a"), projectionBody(t, before, "row", "row-a")) {
				t.Fatal("dirty cell/removal/head escaped rollback")
			}
			for _, doc := range after.Batch.Documents {
				if doc.ID == "new" || doc.Kind == "outcome" && doc.ID == "two" {
					t.Fatal("new cell escaped rollback")
				}
			}
			add, apply, _, err := LoadMeta(ctx, originalMeta, "object")
			if err != nil || add != position.AddSeq || apply != position.ApplySeq {
				t.Fatal("original replay metadata escaped rollback")
			}
		})
	}
}

func TestEditorReplayProjectionRequiresActualNextPositionAndClosedTrigger(t *testing.T) {
	f := openProjectionFixture(t)
	ctx := context.Background()
	first, err := f.controller.CommitEditorLifecycleProjectionReplay(ctx,
		f.controller.StructuralProjectionPosition(), editorReplayChange("one", 1), "", projectionBatch("one"))
	if err != nil {
		t.Fatal(err)
	}
	position := f.controller.StructuralProjectionPosition()
	next := projectionBatch("two")
	next.NativeInputIDs = append(next.NativeInputIDs, "one")
	for _, mode := range []string{"stale-position", "unknown-trigger", "bad-parent", "ambient-write"} {
		t.Run(mode, func(t *testing.T) {
			ch := editorReplayChange("two", 2)
			want := ErrStructuralProjection
			captured := position
			testCtx := ctx
			switch mode {
			case "stale-position":
				captured.AddSeq = 0
				want = ErrStructuralProjectionStale
			case "unknown-trigger":
				ch.DataVersion = "not-the-protected-protocol"
			case "bad-parent":
				ch.PrevIds = []string{"not-in-complete-inputs"}
			case "ambient-write":
				tx, err := f.db.WriteTx(ctx)
				if err != nil {
					t.Fatal(err)
				}
				defer tx.Rollback()
				testCtx = tx.Context()
				want = ErrStructuralProjectionTransaction
			}
			got, err := f.controller.CommitEditorLifecycleProjectionReplay(testCtx, captured, ch, first.SHA256, next)
			if got != nil || !errors.Is(err, want) {
				t.Fatalf("wrong typed refusal: %#v %v", got, err)
			}
		})
	}
	// An already acknowledged trigger is not an occasion to adopt a cache's
	// metadata or allocate another apply sequence.
	if got, err := f.controller.CommitEditorLifecycleProjectionReplay(ctx, position,
		editorReplayChange("one", 1), "", projectionBatch("one")); got != nil || !errors.Is(err, ErrStructuralProjectionStale) {
		t.Fatal("duplicate trigger advanced replay")
	}
	after, err := f.controller.ReadEditorLifecycleProjection(ctx)
	if err != nil || after.SHA256 != first.SHA256 || f.controller.StructuralProjectionPosition() != position {
		t.Fatal("closed trigger refusal mutated the state")
	}
}

func TestEditorReplayProjectionExactFloat64MetadataBoundary(t *testing.T) {
	if uint64(^uint(0)>>1) < editorLifecycleExactCounterMax {
		t.Fatal("this exact 2^53 persistence fixture requires the declared 64-bit component target")
	}
	f := openProjectionFixture(t)
	ctx := context.Background()
	before, err := f.controller.CommitEditorLifecycleProjectionReplay(ctx,
		f.controller.StructuralProjectionPosition(), editorReplayChange("one", 1), "", projectionBatch("one"))
	if err != nil {
		t.Fatal(err)
	}
	seedCalls := 0
	allocator := NewApplySeqAllocator(func(context.Context) (uint64, error) {
		seedCalls++
		return editorLifecycleExactCounterMax - 1, nil
	})
	f.controller.SetApplySeqAllocator(allocator)
	next := projectionBatch("two")
	next.NativeInputIDs = append(next.NativeInputIDs, "one")
	edge, err := f.controller.CommitEditorLifecycleProjectionReplay(ctx,
		f.controller.StructuralProjectionPosition(), editorReplayChange("two", 2), before.SHA256, next)
	if err != nil || edge == nil || edge.MaxApplySeq != editorLifecycleExactCounterMax || seedCalls != 1 {
		t.Fatalf("exact inclusive metadata endpoint was not committed: %v", err)
	}
	position := f.controller.StructuralProjectionPosition()
	add, apply, _, err := LoadMeta(ctx, f.controller.metaColl, "object")
	if err != nil || add != 2 || apply != editorLifecycleExactCounterMax ||
		position != (StructuralProjectionPosition{2, editorLifecycleExactCounterMax}) {
		t.Fatal("actual metadata did not round-trip the exact 2^53 endpoint")
	}
	third := projectionBatch("three")
	third.NativeInputIDs = append(third.NativeInputIDs, "one", "two")
	third.Documents[1].Body = []byte("{\"text\":\"must-rollback\"}")
	third.Documents = append(third.Documents, StructuralProjectionDocument{Kind: "row", ID: "new", Body: []byte("{}")})
	if got, err := f.controller.CommitEditorLifecycleProjectionReplay(ctx, position,
		editorReplayChange("three", editorLifecycleExactCounterMax+1), edge.SHA256, third); got != nil || !errors.Is(err, ErrStructuralProjection) {
		t.Fatal("unrepresentable trigger AddSeq reached persistence")
	}
	badPosition := position
	badPosition.ApplySeq = editorLifecycleExactCounterMax + 1
	if got, err := f.controller.RefreshEditorLifecycleProjection(ctx, badPosition, edge.SHA256, third); got != nil || !errors.Is(err, ErrStructuralProjectionStale) {
		t.Fatal("the shared refresh helper accepted an inexact supplied counter")
	}
	got, err := f.controller.CommitEditorLifecycleProjectionReplay(ctx, position,
		editorReplayChange("three", 3), edge.SHA256, third)
	if got != nil || !errors.Is(err, ErrStructuralProjectionCorrupt) || seedCalls != 1 {
		t.Fatalf("real Next=2^53+1 was not refused: %v", err)
	}
	if f.controller.StructuralProjectionPosition() != position {
		t.Fatal("overflow installed a mirror")
	}
	after, err := f.controller.ReadEditorLifecycleProjection(ctx)
	if err != nil || after == nil || after.SHA256 != edge.SHA256 ||
		!bytes.Equal(projectionBody(t, after, "row", "row-a"), projectionBody(t, edge, "row", "row-a")) {
		t.Fatal("cells or head escaped allocator-bound rollback")
	}
	for _, doc := range after.Batch.Documents {
		if doc.ID == "new" || doc.Kind == "outcome" && doc.ID == "three" {
			t.Fatal("new cell escaped refusal")
		}
	}
	add, apply, _, err = LoadMeta(ctx, f.controller.metaColl, "object")
	if err != nil || add != position.AddSeq || apply != position.ApplySeq {
		t.Fatal("ordinary metadata escaped the same rollback")
	}
	// Original allocator gaps after rollback remain permitted. No ordinary
	// allocator or unrelated metadata persistence rule is changed by this API.
}

func TestEditorLifecycleRefusesUnsupportedHistoricalCounterDomain(t *testing.T) {
	if uint64(^uint(0)>>1) < editorLifecycleExactCounterMax+2 {
		t.Fatal("this historical exact-number fixture requires the declared 64-bit component target")
	}
	for _, field := range []string{"add-seq", "apply-seq"} {
		t.Run(field, func(t *testing.T) {
			f := openProjectionFixture(t)
			ctx := context.Background()
			// 2^53+2 is itself representable but lies OUTSIDE the admitted
			// contiguous unit-step domain. Seed actual original metadata,
			// close/reopen, then require refusal by both new lifecycle APIs.
			add, apply := uint64(0), uint64(0)
			if field == "add-seq" {
				add = editorLifecycleExactCounterMax + 2
			} else {
				apply = editorLifecycleExactCounterMax + 2
			}
			err := PersistMeta(ctx, f.controller.metaColl, "object", add, apply,
				f.controller.HandlerVersions(), "space")
			if err != nil {
				t.Fatal(err)
			}
			if err = f.controller.CloseOwnedCollections(); err != nil {
				t.Fatal(err)
			}
			if err = f.db.Close(); err != nil {
				t.Fatal(err)
			}
			f.controller, f.db = nil, nil
			f.open(t)
			position := f.controller.StructuralProjectionPosition()
			if position != (StructuralProjectionPosition{add, apply}) {
				t.Fatal("historical metadata precondition not reached")
			}
			batch := projectionBatch("event")
			if got, err := f.controller.RefreshEditorLifecycleProjection(ctx, position, "", batch); got != nil || !errors.Is(err, ErrStructuralProjectionStale) {
				t.Fatal("refresh accepted out-of-domain historical progress")
			}
			if got, err := f.controller.CommitEditorLifecycleProjectionReplay(ctx, position, editorReplayChange("event", 1), "", batch); got != nil || !errors.Is(err, ErrStructuralProjectionStale) {
				t.Fatal("replay accepted out-of-domain historical progress")
			}
			if f.controller.StructuralProjectionPosition() != position {
				t.Fatal("refusal rewrote historical mirrors")
			}
			storedAdd, storedApply, _, err := LoadMeta(ctx, f.controller.metaColl, "object")
			if err != nil || storedAdd != add || storedApply != apply {
				t.Fatal("refusal normalized historical metadata")
			}
			if got, err := f.controller.ReadEditorLifecycleProjection(ctx); got != nil || err == nil {
				t.Fatal("refusal created a projection")
			}
		})
	}
}
