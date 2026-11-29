package crdt

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"sort"

	anystore "github.com/anyproto/any-store/v2"
)

// A separate derived-state collection for the v2 editor. It shares the exact
// existing bounded document format, not the v1 projection or ordinary rows.
// This API publishes DATA after Object's signed-history and semantic checks.
// It never appends a native change or advances ordinary replay progress.
const EditorLifecycleProjectionStoreContract = "pinkha-editor-lifecycle-projection-store-v2"

var ErrEditorLifecycleProjectionMissing = errors.New("crdt: editor lifecycle projection is absent")

type StructuralProjectionPosition struct {
	AddSeq   uint64
	ApplySeq uint64
}

func (c *Controller) StructuralProjectionPosition() StructuralProjectionPosition {
	if c == nil {
		return StructuralProjectionPosition{}
	}
	return StructuralProjectionPosition{AddSeq: c.maxAddSeq, ApplySeq: c.maxApplySeq}
}

func editorLifecycleProjectionCollection(spaceID, objectID string) string {
	tuple, _ := json.Marshal([]string{EditorLifecycleProjectionStoreContract, spaceID, objectID})
	return "_pinkha_editor_lifecycle_" + structuralProjectionSHA(tuple)
}

func (c *Controller) rememberEditorLifecycleProjection(collection anystore.Collection) {
	c.collMu.Lock()
	defer c.collMu.Unlock()
	if !c.collsReleased.Load() {
		c.collections["\x00pinkha_editor_lifecycle_projection"] = collection
	}
}

func (c *Controller) editorLifecycleProjectionScope(ctx context.Context) error {
	if ctx == nil || c == nil || c.db == nil || c.metaColl == nil ||
		!structuralProjectionID(c.spaceId, 1024) || !structuralProjectionID(c.objectId, 1024) ||
		c.collsReleased.Load() || !c.HasDataset(structuralProjectionDataset) ||
		c.IsShared(structuralProjectionDataset) || c.IsKeyed(structuralProjectionDataset) {
		return ErrStructuralProjection
	}
	if _, held := anystore.TxFromContext(ctx); held {
		return ErrStructuralProjectionTransaction
	}
	return ctx.Err()
}

// Call only while holding this Object's native tree lock. The two sequence
// values are local stale-work fences, never ordering or acceptance authority
// for replicated events. Capturing them does not qualify any editor view.
// PersistMeta uses NewNumberInt(int(value)); the backing value is float64.
// Admit only the contiguous exact nonnegative domain and the platform's int
// domain. The endpoint 2^53 itself is exact; its next unit increment is not.
// This helper belongs only to the new lifecycle APIs, not ordinary/v1 routes.
const editorLifecycleExactCounterMax uint64 = 1 << 53

func editorLifecycleCounterExact(value uint64) bool {
	return value <= editorLifecycleExactCounterMax && value <= uint64(^uint(0)>>1)
}

func (c *Controller) editorLifecyclePositionMatches(want StructuralProjectionPosition) bool {
	return editorLifecycleCounterExact(want.AddSeq) && editorLifecycleCounterExact(want.ApplySeq) &&
		c.maxAddSeq == want.AddSeq && c.maxApplySeq == want.ApplySeq
}

// This is a complete private DATA read. Missing/empty storage is a typed
// refusal. A returned provisional snapshot is not a current-native certificate;
// Object must independently reproduce it from the current signed frontier.
func (c *Controller) ReadEditorLifecycleProjection(ctx context.Context) (
	result *StructuralProjectionSnapshot, err error) {
	if err = c.editorLifecycleProjectionScope(ctx); err != nil {
		return nil, err
	}
	tx, err := c.db.ReadTx(ctx)
	if err != nil {
		return nil, err
	}
	defer func() {
		if closeErr := tx.Commit(); closeErr != nil {
			err = errors.Join(err, closeErr)
			result = nil
		}
	}()
	collection, err := c.db.OpenCollection(tx.Context(), editorLifecycleProjectionCollection(c.spaceId, c.objectId))
	if err != nil {
		return nil, err
	}
	c.rememberEditorLifecycleProjection(collection)
	result, err = readStructuralProjection(tx.Context(), collection)
	if err != nil {
		return nil, err
	}
	if result == nil {
		return nil, ErrEditorLifecycleProjectionMissing
	}
	if err = c.structuralProjectionScope(result.Batch); err != nil {
		return nil, err
	}
	return result, nil
}

// RefreshEditorLifecycleProjection uses one owned outer transaction for the
// whole derived state. It refuses stale complete manifests, forgotten native
// inputs and implicit checkpoint changes. Only changed cells are written.
//
// Unlike CommitStructuralProjection, it does NOT apply a native replay item,
// allocate an ApplySeq, call PersistMeta, or change maxAddSeq/maxApplySeq. A
// read-side rebuild therefore cannot leapfrog an ordinary replay item. The
// caller's exact local position must still match immediately before commit.
// Signature/epoch/current-frontier and semantic checks belong to the private
// Object caller; passing a batch or position is never authorization.
func (c *Controller) RefreshEditorLifecycleProjection(ctx context.Context,
	position StructuralProjectionPosition, expectedSHA256 string, batch StructuralProjectionBatch) (
	result *StructuralProjectionSnapshot, err error) {
	if err = c.editorLifecycleProjectionScope(ctx); err != nil {
		return nil, err
	}
	if err = c.structuralProjectionScope(batch); err != nil {
		return nil, err
	}
	if expectedSHA256 != "" && !structuralProjectionValidSHA(expectedSHA256) {
		return nil, ErrStructuralProjection
	}
	if !c.editorLifecyclePositionMatches(position) {
		return nil, ErrStructuralProjectionStale
	}
	head, bodies, err := prepareStructuralProjection(batch)
	if err != nil {
		return nil, err
	}
	// Full input-count and byte admission occurs before allocating membership.
	inputs := make(map[string]bool, len(head.Manifest.NativeInputIDs))
	for _, id := range head.Manifest.NativeInputIDs {
		inputs[id] = true
	}
	if err = ctx.Err(); err != nil {
		return nil, err
	}
	tx, err := c.db.WriteTx(ctx)
	if err != nil {
		return nil, err
	}
	defer func() {
		if !tx.Done() {
			if rollbackErr := tx.Rollback(); rollbackErr != nil {
				err = errors.Join(err, rollbackErr)
				result = nil
			}
		}
	}()
	txCtx := tx.Context()
	if c.collsReleased.Load() || !c.editorLifecyclePositionMatches(position) {
		return nil, ErrStructuralProjectionStale
	}
	collection, err := c.db.Collection(txCtx, editorLifecycleProjectionCollection(c.spaceId, c.objectId))
	if err != nil {
		return nil, err
	}
	c.rememberEditorLifecycleProjection(collection)
	before, err := readStructuralProjection(txCtx, collection)
	if err != nil {
		return nil, err
	}
	got := ""
	if before != nil {
		got = before.SHA256
	}
	if before != nil && (before.MaxAddSeq > position.AddSeq || before.MaxApplySeq > position.ApplySeq) {
		return nil, ErrStructuralProjectionStale
	}
	// An exact already-committed state may be observed after a lost ACK even
	// with the caller's preceding expected hash. Different bytes always CAS.
	if before == nil || before.SHA256 != head.SHA256 {
		if got != expectedSHA256 {
			return nil, ErrStructuralProjectionStale
		}
	}
	if before != nil {
		if before.Batch.Epoch != batch.Epoch || before.Batch.CheckpointSHA256 != batch.CheckpointSHA256 {
			return nil, ErrStructuralProjectionStale
		}
		for _, id := range before.Batch.NativeInputIDs {
			if !inputs[id] {
				return nil, ErrStructuralProjectionStale
			}
		}
	}
	old := make(map[string][]byte)
	if before != nil {
		for _, doc := range before.Batch.Documents {
			key, _ := structuralProjectionKey(doc.Kind, doc.ID)
			old[key] = doc.Body
		}
	}
	for _, cell := range head.Manifest.Cells {
		if err = ctx.Err(); err != nil {
			return nil, err
		}
		body := bodies[cell.Key]
		if previous, ok := old[cell.Key]; !ok || !bytes.Equal(previous, body) {
			if err = collection.UpsertOne(txCtx, structuralProjectionDocument(cell.Key, body)); err != nil {
				return nil, err
			}
		}
		delete(old, cell.Key)
	}
	removed := make([]string, 0, len(old))
	for key := range old {
		removed = append(removed, key)
	}
	sort.Strings(removed)
	for _, key := range removed {
		if err = ctx.Err(); err != nil {
			return nil, err
		}
		if err = collection.DeleteId(txCtx, key); err != nil {
			return nil, err
		}
	}
	head.MaxAddSeq, head.MaxApplySeq = position.AddSeq, position.ApplySeq
	encoded, err := json.Marshal(head)
	if err != nil || len(encoded) > structuralProjectionHeadBytes {
		return nil, ErrStructuralProjection
	}
	if err = collection.UpsertOne(txCtx, structuralProjectionDocument("head", encoded)); err != nil {
		return nil, err
	}
	result, err = readStructuralProjection(txCtx, collection)
	if err != nil {
		return nil, err
	}
	if result == nil || result.SHA256 != head.SHA256 ||
		result.MaxAddSeq != position.AddSeq || result.MaxApplySeq != position.ApplySeq {
		return nil, ErrStructuralProjectionCorrupt
	}
	if err = ctx.Err(); err != nil {
		return nil, err
	}
	if c.collsReleased.Load() || !c.editorLifecyclePositionMatches(position) {
		return nil, ErrStructuralProjectionStale
	}
	if err = tx.Commit(); err != nil {
		return nil, err
	}
	return result, nil
}
