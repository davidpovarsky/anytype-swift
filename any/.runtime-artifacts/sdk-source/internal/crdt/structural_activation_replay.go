package crdt

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"

	anystore "github.com/anyproto/any-store/v2"
)

// This private-collection record is a durable replay observation, not an editor
// projection, writer capability, native signature check or feature activation.
const StructuralActivationReplayContract = "pinkha-structural-activation-replay-observation-v1"
const structuralActivationReplayBodyBytes = 2 << 20

var (
	ErrStructuralActivationReplay = errors.New("crdt: invalid structural activation replay observation")
	ErrStructuralActivationReplayConflict = errors.New("crdt: structural activation replay observation conflicts")
	ErrStructuralActivationReplayMissing = errors.New("crdt: structural activation replay observation is absent")
)

// The Object supplies these DATA only after verifying the exact encrypted
// native envelope, historical author/ACL and the complete ancestor prefix.
// No local StoreID, private journal, current writer or caller lease is involved.
type StructuralActivationReplayRecord struct {
	Contract string
	SpaceID, ObjectID, AuthorAccountID, ChangeID, OperationID string
	SeedSHA256, RawSHA256, PayloadSHA256 string
	NativeParents, CoveredInputIDs []string
	Payload []byte
}

type StructuralActivationReplayObservation struct {
	Record StructuralActivationReplayRecord
	MaxAddSeq uint64
	ProjectionQualified bool
}

func structuralActivationReplayRecordBytes(record StructuralActivationReplayRecord) ([]byte, error) {
	if record.Contract != StructuralActivationReplayContract ||
		!structuralProjectionID(record.SpaceID, 1024) ||
		!structuralProjectionID(record.ObjectID, 1024) ||
		!structuralProjectionID(record.AuthorAccountID, 1024) ||
		!structuralProjectionID(record.ChangeID, 1024) ||
		!structuralProjectionValidSHA(record.OperationID) ||
		!structuralProjectionValidSHA(record.SeedSHA256) ||
		!structuralProjectionValidSHA(record.RawSHA256) ||
		!structuralProjectionValidSHA(record.PayloadSHA256) ||
		len(record.NativeParents) == 0 || len(record.NativeParents) > 32 ||
		len(record.CoveredInputIDs) == 0 || len(record.CoveredInputIDs) > 4352 ||
		len(record.Payload) == 0 || len(record.Payload) > 512<<10 ||
		structuralProjectionSHA(record.Payload) != record.PayloadSHA256 {
		return nil, ErrStructuralActivationReplay
	}
	// Admit the whole logical body before JSON or membership allocation.
	charge := 2048 + 6*(len(record.SpaceID)+len(record.ObjectID)+
		len(record.AuthorAccountID)+len(record.ChangeID)) + 4*((len(record.Payload)+2)/3)
	for _, ids := range [][]string{record.NativeParents, record.CoveredInputIDs} {
		for i, id := range ids {
			if !structuralProjectionID(id, 1024) || id == record.ChangeID ||
				(i > 0 && ids[i-1] >= id) {
				return nil, ErrStructuralActivationReplay
			}
			charge += 6*len(id) + 8
			if charge > structuralActivationReplayBodyBytes { return nil, ErrStructuralActivationReplay }
		}
	}
	if charge > structuralActivationReplayBodyBytes { return nil, ErrStructuralActivationReplay }
	covered := make(map[string]bool, len(record.CoveredInputIDs))
	for _, id := range record.CoveredInputIDs { covered[id] = true }
	if !covered[record.ObjectID] { return nil, ErrStructuralActivationReplay }
	for _, id := range record.NativeParents {
		if !covered[id] { return nil, ErrStructuralActivationReplay }
	}
	raw, err := json.Marshal(record)
	if err != nil || len(raw) > structuralActivationReplayBodyBytes {
		return nil, ErrStructuralActivationReplay
	}
	return raw, nil
}

func structuralActivationReplayCollection(spaceID, objectID string) string {
	tuple, _ := json.Marshal([]string{StructuralActivationReplayContract, spaceID, objectID})
	return "_pinkha_structural_activation_" + structuralProjectionSHA(tuple)
}

func (c *Controller) structuralActivationReplayScope(ctx context.Context) error {
	if ctx == nil || c == nil || c.db == nil || c.metaColl == nil ||
		!structuralProjectionID(c.spaceId, 1024) || !structuralProjectionID(c.objectId, 1024) ||
		c.collsReleased.Load() || !c.HasDataset("editor_blocks") ||
		c.IsShared("editor_blocks") || c.IsKeyed("editor_blocks") {
		return ErrStructuralActivationReplay
	}
	if _, held := anystore.TxFromContext(ctx); held { return ErrStructuralProjectionTransaction }
	return ctx.Err()
}

func (c *Controller) rememberStructuralActivationReplay(collection anystore.Collection) {
	c.collMu.Lock()
	defer c.collMu.Unlock()
	if !c.collsReleased.Load() {
		c.collections["\x00pinkha_structural_activation"] = collection
	}
}

func readStructuralActivationReplay(ctx context.Context, collection anystore.Collection) (*StructuralActivationReplayObservation, []byte, error) {
	// A positively counted empty collection is the only absence observation
	// accepted inside a write transaction. FindId errors never become empty.
	count, err := collection.Count(ctx)
	if err != nil { return nil, nil, err }
	if count == 0 { return nil, nil, nil }
	if count != 1 { return nil, nil, ErrStructuralActivationReplayConflict }
	raw, err := structuralProjectionReadDocument(ctx, collection, "activation",
		structuralActivationReplayBodyBytes+1024)
	if err != nil { return nil, nil, err }
	var observed StructuralActivationReplayObservation
	if json.Unmarshal(raw, &observed) != nil || observed.ProjectionQualified || observed.MaxAddSeq == 0 ||
		observed.MaxAddSeq > uint64(1<<63-1) {
		return nil, nil, ErrStructuralActivationReplay
	}
	canonical, err := json.Marshal(observed)
	if err != nil || !bytes.Equal(raw, canonical) { return nil, nil, ErrStructuralActivationReplay }
	record, err := structuralActivationReplayRecordBytes(observed.Record)
	if err != nil { return nil, nil, err }
	return &observed, record, nil
}

// ReadStructuralActivationReplay returns historical DATA only. Missing storage
// is a typed refusal, never a valid empty/current editor projection. The caller
// must hold the same Object tree lock as the native replay/eviction lifetime.
func (c *Controller) ReadStructuralActivationReplay(ctx context.Context) (result *StructuralActivationReplayObservation, err error) {
	if err := c.structuralActivationReplayScope(ctx); err != nil { return nil, err }
	tx, err := c.db.ReadTx(ctx)
	if err != nil { return nil, err }
	defer func() {
		if closeErr := tx.Commit(); closeErr != nil { err = errors.Join(err, closeErr); result = nil }
	}()
	collection, err := c.db.OpenCollection(tx.Context(), structuralActivationReplayCollection(c.spaceId, c.objectId))
	if err != nil { return nil, err }
	c.rememberStructuralActivationReplay(collection)
	result, _, err = readStructuralActivationReplay(tx.Context(), collection)
	if err != nil { return nil, err }
	if result == nil { return nil, ErrStructuralActivationReplayMissing }
	if result.Record.SpaceID != c.spaceId || result.Record.ObjectID != c.objectId {
		return nil, ErrStructuralActivationReplay
	}
	return result, nil
}

// CommitStructuralActivationReplay is a DATA transaction, not authority.
// Only Object's private verified-native replay path may use it in production.
// The exact control observation and existing replay metadata commit together;
// no editor row, ordinary tombstone, apply sequence or subscription event is
// minted. Mirrors change only after the owned outer transaction commits.
// Native local AddSeq is a local progress position, never a replicated winner.
func (c *Controller) CommitStructuralActivationReplay(ctx context.Context,
	record StructuralActivationReplayRecord, addSeq uint64) (result *StructuralActivationReplayObservation, err error) {
	if err := c.structuralActivationReplayScope(ctx); err != nil { return nil, err }
	if record.SpaceID != c.spaceId || record.ObjectID != c.objectId || addSeq == 0 || addSeq > uint64(1<<63-1) {
		return nil, ErrStructuralActivationReplay
	}
	encoded, err := structuralActivationReplayRecordBytes(record)
	if err != nil { return nil, err }
	// Own all supplied slices through the bounded canonical representation.
	var owned StructuralActivationReplayRecord
	if json.Unmarshal(encoded, &owned) != nil { return nil, ErrStructuralActivationReplay }
	tx, err := c.db.WriteTx(ctx)
	if err != nil { return nil, err }
	defer func() {
		if !tx.Done() {
			if rollbackErr := tx.Rollback(); rollbackErr != nil { err = errors.Join(err, rollbackErr); result = nil }
		}
	}()
	txCtx := tx.Context()
	collection, err := c.db.Collection(txCtx, structuralActivationReplayCollection(c.spaceId, c.objectId))
	if err != nil { return nil, err }
	c.rememberStructuralActivationReplay(collection)
	before, previous, err := readStructuralActivationReplay(txCtx, collection)
	if err != nil { return nil, err }
	if before != nil && (!bytes.Equal(previous, encoded) || before.MaxAddSeq != addSeq) {
		return nil, ErrStructuralActivationReplayConflict
	}
	if before == nil && addSeq <= c.maxAddSeq { return nil, ErrStructuralActivationReplayConflict }
	newMax, err := c.NativeReplayMetadataAddSeq(record.ChangeID, addSeq)
	if err != nil { return nil, err }
	// The record stores only ITS immutable local native AddSeq. It must not
	// remember unrelated later progress and leapfrog it during a reindex.
	result = &StructuralActivationReplayObservation{Record: owned, MaxAddSeq: addSeq, ProjectionQualified: false}
	body, err := json.Marshal(result)
	if err != nil || len(body) > structuralActivationReplayBodyBytes+1024 { return nil, ErrStructuralActivationReplay }
	if err := collection.UpsertOne(txCtx, structuralProjectionDocument("activation", body)); err != nil { return nil, err }
	if err := PersistMeta(txCtx, c.metaColl, c.objectId, newMax, c.maxApplySeq, c.HandlerVersions(), c.spaceId); err != nil {
		return nil, fmt.Errorf("crdt: structural activation replay metadata: %w", err)
	}
	confirmed, confirmedRecord, err := readStructuralActivationReplay(txCtx, collection)
	if err != nil { return nil, err }
	if confirmed == nil || confirmed.MaxAddSeq != addSeq || !bytes.Equal(encoded, confirmedRecord) {
		return nil, ErrStructuralActivationReplayConflict
	}
	if err := ctx.Err(); err != nil { return nil, err }
	if c.collsReleased.Load() { return nil, ErrStructuralActivationReplay }
	if err := tx.Commit(); err != nil { return nil, err }
	c.maxAddSeq = newMax
	return confirmed, nil
}
