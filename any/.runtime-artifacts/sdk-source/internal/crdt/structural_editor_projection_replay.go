package crdt

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"sort"
)

// CommitEditorLifecycleProjectionReplay is the separate advancing counterpart
// to RefreshEditorLifecycleProjection. Only the protected Object replay path
// may supply the actual signed native item and complete verified v2 batch.
// It commits changed/removed cells, the entire head and this item's ordinary
// replay metadata in ONE owned transaction. It does not touch ordinary rows.
//
// Local AddSeq/ApplySeq are progress fences only. A read-refreshed or surviving
// reindex cache may observe newer positions, but those values never advance
// replay here. On a committed-but-lost reply, normal native replay resumes from
// persisted metadata; this method never substitutes a cache watermark for it.
// A group may be provisionally conflicted; retaining its authenticated history
// is not accepting its effects. Future concurrently delivered changes may alter
// the complete fold. No writer, signature or current-read grant is minted here.
func (c *Controller) CommitEditorLifecycleProjectionReplay(ctx context.Context,
	position StructuralProjectionPosition,ch Change,expectedSHA256 string,batch StructuralProjectionBatch) (result *StructuralProjectionSnapshot, err error) {
	return c.commitEditorLifecycleProjectionReplay(ctx, position, ch, expectedSHA256, batch, originalEditorLifecycleReplay)
}

func (c *Controller) commitEditorLifecycleProjectionReplay(ctx context.Context,
	position StructuralProjectionPosition,ch Change,expectedSHA256 string,batch StructuralProjectionBatch,
	grammar editorLifecycleReplayGrammar) (result *StructuralProjectionSnapshot, err error) {
	if err:=c.editorLifecycleProjectionScope(ctx);err!=nil { return nil,err }
	if !c.editorLifecyclePositionMatches(position) { return nil,ErrStructuralProjectionStale }
	if err := c.structuralProjectionScope(batch); err != nil { return nil, err }
	if expectedSHA256 != "" && !structuralProjectionValidSHA(expectedSHA256) { return nil, ErrStructuralProjection }
	if ch.SpaceId != c.spaceId || ch.ObjectId != c.objectId || ch.Local || ch.Injected ||
		!grammar.matches(ch) ||
		ch.VersionId == "" || ch.AddSeq == 0 || !editorLifecycleCounterExact(ch.AddSeq) || !structuralProjectionID(ch.ChangeId, 1024) ||
		!structuralProjectionID(ch.Creator, 1024) || !structuralProjectionID(ch.ACLHeadId, 1024) ||
		len(ch.PrevIds) == 0 || len(ch.PrevIds) > 32 {
		return nil, ErrStructuralProjection
	}
	head, bodies, err := prepareStructuralProjection(batch)
	if err != nil { return nil, err }
	parents, err := structuralProjectionIDs(ch.PrevIds, 32)
	if err != nil { return nil, err }
	// The full batch, including the input-count bound, is admitted before
	// allocating a membership index. Use only its owned canonical ID slice.
	inputSet := make(map[string]bool, len(head.Manifest.NativeInputIDs))
	for _, id := range head.Manifest.NativeInputIDs { inputSet[id] = true }
	if !inputSet[ch.ChangeId] { return nil, ErrStructuralProjection }
	for _, id := range parents {
		if id == ch.ChangeId || !inputSet[id] { return nil, ErrStructuralProjection }
	}
	if err := ctx.Err(); err != nil { return nil, err }
	tx, err := c.db.WriteTx(ctx)
	if err != nil { return nil, err }
	defer func() {
		if !tx.Done() {
			if rollbackErr := tx.Rollback(); rollbackErr != nil { err = errors.Join(err, rollbackErr); result = nil }
		}
	}()
	txCtx := tx.Context()
	if !c.editorLifecyclePositionMatches(position) || c.collsReleased.Load() { return nil,ErrStructuralProjectionStale }
	collection, err := c.db.Collection(txCtx, editorLifecycleProjectionCollection(c.spaceId, c.objectId))
	if err != nil { return nil, err }
	c.rememberEditorLifecycleProjection(collection)
	before, err := readStructuralProjection(txCtx, collection)
	if err != nil { return nil, err }
	got := ""
	if before != nil { got = before.SHA256 }
	// A projection read may already have stored this complete current window.
	// That DATA does not prove this replay item was acknowledged. The actual
	// Controller position must still precede the item; never copy a cache's
	// newer AddSeq/ApplySeq into ordinary replay, including during a reindex.
	if ch.AddSeq<=position.AddSeq { return nil,ErrStructuralProjectionStale }
	metadataAddSeq, err := c.NativeReplayMetadataAddSeq(ch.ChangeId, ch.AddSeq)
	if err != nil { return nil, err }
	if before==nil || before.SHA256!=head.SHA256 {
		if got!=expectedSHA256 { return nil,ErrStructuralProjectionStale }
	}
	if before != nil {
		// Compaction is a different verified operation. At the same checkpoint
		// the full event set can grow, but cannot forget a previously seen CID.
		for _, id := range before.Batch.NativeInputIDs {
			if !inputSet[id] { return nil, ErrStructuralProjectionStale }
		}
	}
	if before != nil && (before.Batch.Epoch != batch.Epoch || before.Batch.CheckpointSHA256 != batch.CheckpointSHA256) {
		// Checkpoint compaction/epoch replacement needs a different, independently
		// verified native operation. This entry never upgrades it implicitly.
		return nil, ErrStructuralProjectionStale
	}
	old := make(map[string][]byte)
	if before != nil {
		for _, doc := range before.Batch.Documents {
			key, _ := structuralProjectionKey(doc.Kind, doc.ID)
			old[key] = doc.Body
		}
	}
	for _, cell := range head.Manifest.Cells {
		if err := ctx.Err(); err != nil { return nil, err }
		body := bodies[cell.Key]
		if previous, ok := old[cell.Key]; !ok || !bytes.Equal(previous, body) {
			if err := collection.UpsertOne(txCtx, structuralProjectionDocument(cell.Key, body)); err != nil { return nil, err }
		}
		delete(old, cell.Key)
	}
	removed := make([]string, 0, len(old))
	for key := range old { removed = append(removed, key) }
	sort.Strings(removed)
	for _, key := range removed {
		if err := ctx.Err(); err != nil { return nil, err }
		if err := collection.DeleteId(txCtx, key); err != nil { return nil, err }
	}
	// Progress comes only from the actual replay item. An Object-owned
	// native cohort holds its metadata at the preceding COMPLETE cohort;
	// standalone callers keep the original exact-item position. The batch
	// may cover later records but cannot acknowledge their replay.
	head.MaxAddSeq,head.MaxApplySeq=metadataAddSeq,position.ApplySeq
	if c.applySeqs != nil {
		seq, err := c.applySeqs.Next(txCtx)
		if err != nil { return nil, err }
		if !editorLifecycleCounterExact(seq) || seq <= head.MaxApplySeq { return nil, ErrStructuralProjectionCorrupt }
		head.MaxApplySeq = seq
	}
	encoded, err := json.Marshal(head)
	if err != nil || len(encoded) > structuralProjectionHeadBytes { return nil, ErrStructuralProjection }
	if err := collection.UpsertOne(txCtx, structuralProjectionDocument("head", encoded)); err != nil { return nil, err }
	if c.metaColl == nil { return nil, ErrStructuralProjection }
	if err := PersistMeta(txCtx, c.metaColl, c.objectId, head.MaxAddSeq, head.MaxApplySeq, c.HandlerVersions(), c.spaceId); err != nil {
		return nil, fmt.Errorf("crdt: editor lifecycle replay metadata: %w", err)
	}
	// Reread the exact complete result under the same writer before committing.
	// This also proves no extra or missing cell survived the dirty update.
	result, err = readStructuralProjection(txCtx, collection)
	if err != nil { return nil, err }
	if result == nil || result.SHA256 != head.SHA256 ||
		result.MaxAddSeq != head.MaxAddSeq || result.MaxApplySeq != head.MaxApplySeq {
		return nil, ErrStructuralProjectionCorrupt
	}
	if err := ctx.Err(); err != nil { return nil, err }
	if c.collsReleased.Load() || !c.editorLifecyclePositionMatches(position) { return nil,ErrStructuralProjectionStale }
	if err := tx.Commit(); err != nil { return nil, err }
	c.maxAddSeq, c.maxApplySeq = head.MaxAddSeq, head.MaxApplySeq
	if c.replayCohort != nil {
		c.replayCohort.projectionSHA = head.SHA256
		c.replayCohort.projectionApplySeq = head.MaxApplySeq
	}
	return result, nil
}
