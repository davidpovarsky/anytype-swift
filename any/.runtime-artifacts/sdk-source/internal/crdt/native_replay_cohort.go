package crdt

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"

	anystore "github.com/anyproto/any-store/v2"
)

var ErrNativeReplayCohort = errors.New("crdt: native replay cohort is incomplete or changed")

// NativeReplayCohort is an ephemeral progress scope owned by Object's native
// iterator, under its tree lock. It is not a signed-history/read/write grant.
// Native AddAll assigns one AddSeq to every member. Per-item transactions must
// retain the preceding COMPLETE cohort's durable watermark until all members
// have applied, been durably parked, or taken an existing typed skip path.
// Nothing is persisted in a new cursor format: _meta remains authoritative.
type NativeReplayCohort struct {
	controller         *Controller
	floor              uint64
	addSeq             uint64
	ids                []string
	next               int
	projectionSHA      string
	projectionApplySeq uint64
}

func (c *Controller) BeginNativeReplayCohort(ctx context.Context, addSeq uint64, ids []string) (*NativeReplayCohort, error) {
	if ctx == nil || c == nil || c.db == nil || c.metaColl == nil || c.collsReleased.Load() ||
		c.replayCohort != nil || addSeq <= c.maxAddSeq || len(ids) == 0 {
		return nil, ErrNativeReplayCohort
	}
	if _, held := anystore.TxFromContext(ctx); held {
		return nil, ErrNativeReplayCohort
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	owned := append([]string(nil), ids...)
	seen := make(map[string]bool, len(owned))
	for _, id := range owned {
		if id == "" || seen[id] {
			return nil, ErrNativeReplayCohort
		}
		seen[id] = true
	}
	cohort := &NativeReplayCohort{controller: c, floor: c.maxAddSeq, addSeq: addSeq, ids: owned}
	c.replayCohort = cohort
	return cohort, nil
}

func (r *NativeReplayCohort) valid() bool {
	return r != nil && r.controller != nil && r.controller.replayCohort == r &&
		r.controller.maxAddSeq == r.floor && !r.controller.collsReleased.Load()
}

// Applied marks only the next exact native member. Object calls this AFTER the
// original per-item worker returns success or an original tolerated skip/park.
func (r *NativeReplayCohort) Applied(changeID string) error {
	if !r.valid() || r.next >= len(r.ids) || r.ids[r.next] != changeID {
		return ErrNativeReplayCohort
	}
	r.next++
	return nil
}

// Abort forgets only the ephemeral scope. Committed per-item rows/observations
// remain behind the old durable floor and are replayed after interruption.
func (r *NativeReplayCohort) Abort() {
	if r != nil && r.controller != nil && r.controller.replayCohort == r {
		r.controller.replayCohort = nil
	}
}

// NativeReplayMetadataAddSeq preserves standalone behavior, including strict
// replay checks at the protected caller. During the exact Object-owned cohort,
// it holds ONLY progress; the real Change.AddSeq/VersionId never change.
func (c *Controller) NativeReplayMetadataAddSeq(changeID string, addSeq uint64) (uint64, error) {
	if r := c.replayCohort; r != nil {
		if !r.valid() || r.next >= len(r.ids) || r.ids[r.next] != changeID || addSeq != r.addSeq {
			return 0, ErrNativeReplayCohort
		}
		return r.floor, nil
	}
	if addSeq > c.maxAddSeq {
		return addSeq, nil
	}
	return c.maxAddSeq, nil
}

// Commit may be called only after a SUCCESSFUL, fully closed native cursor.
// An errored cursor is sorted by native OrderId, not AddSeq; even its last
// buffered group may omit a sibling. Such a scan must Abort every scope.
func (r *NativeReplayCohort) Commit(ctx context.Context) (err error) {
	if ctx == nil || !r.valid() || r.next != len(r.ids) {
		return ErrNativeReplayCohort
	}
	if _, held := anystore.TxFromContext(ctx); held {
		return ErrNativeReplayCohort
	}
	if err := ctx.Err(); err != nil {
		return err
	}
	c := r.controller
	applySeq := c.maxApplySeq
	tx, err := c.db.WriteTx(ctx)
	if err != nil {
		return err
	}
	defer func() {
		if !tx.Done() {
			err = errors.Join(err, tx.Rollback())
		}
	}()
	txCtx := tx.Context()
	if !r.valid() || c.maxApplySeq != applySeq {
		return ErrNativeReplayCohort
	}
	// A protected per-item transaction already atomically stored the COMPLETE
	// signed projection. Re-encode its verified manifest with local counters
	// alongside _meta, requiring the SAME semantic digest. No cell, effect,
	// receipt or native input is replaced or omitted.
	if r.projectionSHA != "" {
		if !editorLifecycleCounterExact(r.addSeq) || !editorLifecycleCounterExact(applySeq) {
			return ErrStructuralProjectionCorrupt
		}
		collection, openErr := c.db.OpenCollection(txCtx, editorLifecycleProjectionCollection(c.spaceId, c.objectId))
		if openErr != nil {
			return openErr
		}
		c.rememberEditorLifecycleProjection(collection)
		snapshot, readErr := readStructuralProjection(txCtx, collection)
		if readErr != nil {
			return readErr
		}
		if snapshot == nil || snapshot.SHA256 != r.projectionSHA || snapshot.MaxAddSeq != r.floor ||
			snapshot.MaxApplySeq != r.projectionApplySeq || snapshot.MaxApplySeq > applySeq {
			return ErrStructuralProjectionCorrupt
		}
		head, _, prepareErr := prepareStructuralProjection(snapshot.Batch)
		if prepareErr != nil {
			return prepareErr
		}
		if head.SHA256 != snapshot.SHA256 {
			return ErrStructuralProjectionCorrupt
		}
		head.MaxAddSeq, head.MaxApplySeq = r.addSeq, applySeq
		encoded, marshalErr := json.Marshal(head)
		if marshalErr != nil || len(encoded) > structuralProjectionHeadBytes {
			return ErrStructuralProjection
		}
		if err := collection.UpsertOne(txCtx, structuralProjectionDocument("head", encoded)); err != nil {
			return err
		}
	}
	if err := PersistMeta(txCtx, c.metaColl, c.objectId, r.addSeq, applySeq, c.HandlerVersions(), c.spaceId); err != nil {
		return fmt.Errorf("crdt: native replay cohort metadata: %w", err)
	}
	if err := ctx.Err(); err != nil {
		return err
	}
	if !r.valid() || c.maxApplySeq != applySeq {
		return ErrNativeReplayCohort
	}
	if err := tx.Commit(); err != nil {
		return err
	}
	c.maxAddSeq = r.addSeq
	c.replayCohort = nil
	return nil
}
