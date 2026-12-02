package crdt

import (
	"context"
	"errors"
	"testing"
)

// This is a real DB/transaction DATA control. Object's independent native
// controls provide signature/order/cohort provenance; these labels do not.
func TestNativeReplayCohortCompletionKeepsStrictMembershipAndAtomicMetadata(t *testing.T) {
	f := openProjectionFixture(t)
	ctx := context.Background()
	editorRefreshOrdinary(t, f, "before-cohort", 1)
	before := f.controller.StructuralProjectionPosition()
	cohort, err := f.controller.BeginNativeReplayCohort(ctx, 2, []string{"one", "two"})
	if err != nil {
		t.Fatal(err)
	}
	defer cohort.Abort()
	if err := cohort.Commit(ctx); !errors.Is(err, ErrNativeReplayCohort) {
		t.Fatal("incomplete cohort committed")
	}
	if _, err := f.controller.BeginNativeReplayCohort(ctx, 3, []string{"other"}); !errors.Is(err, ErrNativeReplayCohort) {
		t.Fatal("nested cohort admitted")
	}
	if _, err := f.controller.NativeReplayMetadataAddSeq("two", 2); !errors.Is(err, ErrNativeReplayCohort) {
		t.Fatal("out-of-order member admitted")
	}
	if _, err := f.controller.NativeReplayMetadataAddSeq("one", 3); !errors.Is(err, ErrNativeReplayCohort) {
		t.Fatal("substituted native sequence admitted")
	}
	batch := projectionBatch("two")
	batch.NativeInputIDs = append(batch.NativeInputIDs, "one")
	// Both per-item calls carry the same COMPLETE current fold, just as the
	// native verifier does. Retrying an earlier item must never forget a CID.
	first, err := f.controller.CommitEditorLifecycleProjectionReplay(ctx, before,
		editorReplayChange("one", 2), "", batch)
	if err != nil {
		t.Fatal(err)
	}
	if first.MaxAddSeq != before.AddSeq {
		t.Fatal("first sibling advanced the floor")
	}
	if err := cohort.Applied("two"); !errors.Is(err, ErrNativeReplayCohort) {
		t.Fatal("wrong member acknowledged")
	}
	if err := cohort.Applied("one"); err != nil {
		t.Fatal(err)
	}
	if err := cohort.Commit(ctx); !errors.Is(err, ErrNativeReplayCohort) {
		t.Fatal("missing sibling acknowledged")
	}
	second, err := f.controller.CommitEditorLifecycleProjectionReplay(ctx, f.controller.StructuralProjectionPosition(),
		editorReplayChange("two", 2), first.SHA256, batch)
	if err != nil {
		t.Fatal(err)
	}
	if second.MaxAddSeq != before.AddSeq {
		t.Fatal("last item, before cohort commit, advanced the floor")
	}
	if err := cohort.Applied("two"); err != nil {
		t.Fatal(err)
	}
	add, apply, _, err := LoadMeta(ctx, f.controller.metaColl, "object")
	if err != nil || add != before.AddSeq || apply != second.MaxApplySeq {
		t.Fatal("per-item floor or apply stamp diverged")
	}
	// Completion may not adopt a changed private head or an inexact metadata
	// counter, even after every actual member has been marked complete.
	changed := projectionBatch("two")
	changed.NativeInputIDs = append(changed.NativeInputIDs, "one")
	changed.Documents[1].Body = []byte("{\"text\":\"private read-ahead fixture\"}")
	ahead, err := f.controller.RefreshEditorLifecycleProjection(ctx,
		f.controller.StructuralProjectionPosition(), second.SHA256, changed)
	if err != nil {
		t.Fatal(err)
	}
	if err := cohort.Commit(ctx); !errors.Is(err, ErrStructuralProjectionCorrupt) {
		t.Fatal("completion adopted a different private head")
	}
	restored, err := f.controller.RefreshEditorLifecycleProjection(ctx,
		f.controller.StructuralProjectionPosition(), ahead.SHA256, batch)
	if err != nil || restored.SHA256 != second.SHA256 {
		t.Fatal("exact original per-item fixture head was not restored")
	}
	f.controller.maxApplySeq = editorLifecycleExactCounterMax + 1
	err = cohort.Commit(ctx)
	f.controller.maxApplySeq = second.MaxApplySeq
	if !errors.Is(err, ErrStructuralProjectionCorrupt) {
		t.Fatal("completion persisted an inexact protected counter")
	}

	originalMeta := f.controller.metaColl
	failure := errors.New("fixture: real cohort metadata upsert completed then refused")
	meta := &activationReplayMetaFault{Collection: originalMeta, failure: failure}
	f.controller.metaColl = meta
	err = cohort.Commit(ctx)
	f.controller.metaColl = originalMeta
	if !errors.Is(err, failure) || meta.afterWrites != 1 {
		t.Fatal("cohort metadata fault was not reached")
	}
	add, apply, _, err = LoadMeta(ctx, originalMeta, "object")
	if err != nil || add != before.AddSeq || apply != second.MaxApplySeq {
		t.Fatal("failed cohort commit escaped original metadata rollback")
	}
	rolledBack, err := f.controller.ReadEditorLifecycleProjection(ctx)
	if err != nil || rolledBack.SHA256 != second.SHA256 || rolledBack.MaxAddSeq != before.AddSeq {
		t.Fatal("head counters escaped cohort metadata rollback")
	}
	if err := cohort.Commit(ctx); err != nil {
		t.Fatal(err)
	}
	finished, err := f.controller.ReadEditorLifecycleProjection(ctx)
	if err != nil || finished.SHA256 != second.SHA256 || finished.MaxAddSeq != 2 || finished.MaxApplySeq != second.MaxApplySeq {
		t.Fatal("cohort completion changed semantic DATA or failed to join local counters")
	}
	add, apply, _, err = LoadMeta(ctx, originalMeta, "object")
	if err != nil || add != 2 || apply != finished.MaxApplySeq || f.controller.MaxAddSeq() != 2 {
		t.Fatal("completed durable watermark differs from its mirror")
	}
	if err := cohort.Commit(ctx); !errors.Is(err, ErrNativeReplayCohort) {
		t.Fatal("retired cohort reused")
	}
	if got, err := f.controller.CommitEditorLifecycleProjectionReplay(ctx, f.controller.StructuralProjectionPosition(),
		editorReplayChange("two", 2), "", batch); got != nil || !errors.Is(err, ErrStructuralProjectionStale) {
		t.Fatal("standalone acknowledged trigger bypassed its original strict fence")
	}
}
