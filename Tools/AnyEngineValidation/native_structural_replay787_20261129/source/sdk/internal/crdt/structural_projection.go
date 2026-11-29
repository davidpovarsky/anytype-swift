package crdt

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"sort"
	"strings"
	"unicode/utf8"

	anystore "github.com/anyproto/any-store/v2"
	"github.com/anyproto/any-store/v2/anyenc"
)

// This is an unregistered native projection-storage boundary. It does not
// authenticate a Change, admit a feature epoch, parse editor text, or expose a
// current editor view. Only an Object-owned verified replay may call it. No
// existing dataset handler or ApplyChangeWithResult path calls this code.
const StructuralProjectionContract = "pinkha-structural-projection-store-v1"

const (
	structuralProjectionDataset = "editor_blocks"
	structuralProjectionDocuments = 8192
	structuralProjectionDocumentBytes = 1 << 20
	structuralProjectionTotalBytes = 32 << 20
	structuralProjectionHeadBytes = 4 << 20
	structuralProjectionInputIDs = 4352
)

var (
	ErrStructuralProjection = errors.New("crdt: invalid structural projection")
	ErrStructuralProjectionStale = errors.New("crdt: structural projection head changed")
	ErrStructuralProjectionCorrupt = errors.New("crdt: corrupt structural projection")
	ErrStructuralProjectionTransaction = errors.New("crdt: structural projection requires its own transaction")
)

// StructuralProjectionDocument is one complete derived cell, not an ordinary
// CRDT mutation. A row becoming inactive, and a permanent native tombstone, are
// distinct values in the producer's row/permanent documents. Removing an old
// derived cell here never resurrects or removes an ordinary CRDT tombstone.
type StructuralProjectionDocument struct {
	Kind string
	ID string
	Body []byte
}

// StructuralProjectionBatch is DATA, never authority. Its input and frontier
// lists must come from the native object's verified complete bounded DAG window.
// The Object owns epoch/checkpoint verification and authorizes current reads.
// Entries are the COMPLETE derived state of this finite window; storage updates
// only changed cells. Native raw history remains in its original signed tree.
type StructuralProjectionBatch struct {
	SpaceID string
	ObjectID string
	Dataset string
	Epoch string
	CheckpointSHA256 string
	NativeFrontier []string
	NativeInputIDs []string
	Documents []StructuralProjectionDocument
}

// StructuralProjectionSnapshot is a local transaction observation. SHA256 binds
// the complete cell manifest and native input/frontier lists, excluding local
// sequence numbers. Provisional always stays true: a local transaction is not
// final global acceptance of a concurrent compound event.
type StructuralProjectionSnapshot struct {
	Batch StructuralProjectionBatch
	SHA256 string
	MaxAddSeq uint64
	MaxApplySeq uint64
	Provisional bool
}

type structuralProjectionCell struct {
	Key string
	Kind string
	ID string
	Bytes int
	SHA256 string
}

type structuralProjectionManifest struct {
	Contract string
	SpaceID string
	ObjectID string
	Dataset string
	Epoch string
	CheckpointSHA256 string
	NativeFrontier []string
	NativeInputIDs []string
	Cells []structuralProjectionCell
}

type structuralProjectionHead struct {
	Manifest structuralProjectionManifest
	SHA256 string
	MaxAddSeq uint64
	MaxApplySeq uint64
	Provisional bool
}

func structuralProjectionID(value string, limit int) bool {
	return value != "" && len(value) <= limit && utf8.ValidString(value) &&
		!strings.ContainsRune(value, 0)
}

func structuralProjectionSHA(raw []byte) string {
	sum := sha256.Sum256(raw)
	return hex.EncodeToString(sum[:])
}

func structuralProjectionValidSHA(value string) bool {
	decoded, err := hex.DecodeString(value)
	return err == nil && len(decoded) == sha256.Size && hex.EncodeToString(decoded) == value
}

func structuralProjectionIDs(values []string, limit int) ([]string, error) {
	if len(values) == 0 || len(values) > limit {
		return nil, ErrStructuralProjection
	}
	out := append([]string(nil), values...)
	sort.Strings(out)
	for i, value := range out {
		if !structuralProjectionID(value, 1024) || (i > 0 && value == out[i-1]) {
			return nil, ErrStructuralProjection
		}
	}
	return out, nil
}

func structuralProjectionKey(kind, id string) (string, error) {
	switch kind {
	case "row", "binding", "outcome", "receipt", "permanent", "checkpoint":
	default:
		return "", ErrStructuralProjection
	}
	limit := 1024
	if kind == "binding" { limit = 2800 }
	if !structuralProjectionID(id, limit) {
		return "", ErrStructuralProjection
	}
	return kind + "/" + base64.RawURLEncoding.EncodeToString([]byte(id)), nil
}

// prepareStructuralProjection owns and bounds every input before the first
// transaction/write. It does not normalize the opaque cell bodies or invent
// missing cells. Body syntax is JSON; semantic/schema validation belongs to
// the structural producer, whose exact bytes are retained in the manifest.
func prepareStructuralProjection(batch StructuralProjectionBatch) (structuralProjectionHead, map[string][]byte, error) {
	var empty structuralProjectionHead
	if !structuralProjectionID(batch.SpaceID, 1024) ||
		!structuralProjectionID(batch.ObjectID, 1024) ||
		batch.Dataset != structuralProjectionDataset ||
		!structuralProjectionID(batch.Epoch, 1024) ||
		!structuralProjectionValidSHA(batch.CheckpointSHA256) ||
		len(batch.Documents) == 0 || len(batch.Documents) > structuralProjectionDocuments {
		return empty, nil, ErrStructuralProjection
	}
	frontier, err := structuralProjectionIDs(batch.NativeFrontier, 32)
	if err != nil { return empty, nil, err }
	inputs, err := structuralProjectionIDs(batch.NativeInputIDs, structuralProjectionInputIDs)
	if err != nil { return empty, nil, err }
	inputSet := make(map[string]bool, len(inputs))
	for _, id := range inputs { inputSet[id] = true }
	if !inputSet[batch.Epoch] { return empty, nil, ErrStructuralProjection }
	for _, id := range frontier {
		if !inputSet[id] { return empty, nil, ErrStructuralProjection }
	}
	manifest := structuralProjectionManifest{
		Contract: StructuralProjectionContract, SpaceID: batch.SpaceID,
		ObjectID: batch.ObjectID, Dataset: batch.Dataset, Epoch: batch.Epoch,
		CheckpointSHA256: batch.CheckpointSHA256,
		NativeFrontier: frontier, NativeInputIDs: inputs,
	}
	bodies := make(map[string][]byte, len(batch.Documents))
	total, checkpoints := 0, 0
	for _, doc := range batch.Documents {
		key, err := structuralProjectionKey(doc.Kind, doc.ID)
		if err != nil { return empty, nil, err }
		if _, duplicate := bodies[key]; duplicate { return empty, nil, ErrStructuralProjection }
		if len(doc.Body) == 0 || len(doc.Body) > structuralProjectionDocumentBytes || !json.Valid(doc.Body) {
			return empty, nil, ErrStructuralProjection
		}
		total += len(key) + len(doc.Body) + 256
		if total > structuralProjectionTotalBytes { return empty, nil, ErrStructuralProjection }
		if doc.Kind == "checkpoint" {
			if doc.ID != batch.Epoch || structuralProjectionSHA(doc.Body) != batch.CheckpointSHA256 {
				return empty, nil, ErrStructuralProjection
			}
			checkpoints++
		}
		owned := bytes.Clone(doc.Body)
		bodies[key] = owned
		manifest.Cells = append(manifest.Cells, structuralProjectionCell{
			Key: key, Kind: doc.Kind, ID: doc.ID, Bytes: len(owned),
			SHA256: structuralProjectionSHA(owned),
		})
	}
	if checkpoints != 1 { return empty, nil, ErrStructuralProjection }
	sort.Slice(manifest.Cells, func(i, j int) bool { return manifest.Cells[i].Key < manifest.Cells[j].Key })
	encoded, err := json.Marshal(manifest)
	if err != nil || len(encoded) > structuralProjectionHeadBytes {
		return empty, nil, ErrStructuralProjection
	}
	return structuralProjectionHead{Manifest: manifest, SHA256: structuralProjectionSHA(encoded), Provisional: true}, bodies, nil
}

func (c *Controller) structuralProjectionScope(batch StructuralProjectionBatch) error {
	if c == nil || c.db == nil || c.objectId == "" || c.spaceId == "" ||
		batch.SpaceID != c.spaceId || batch.ObjectID != c.objectId ||
		batch.Dataset != structuralProjectionDataset || c.collsReleased.Load() {
		return ErrStructuralProjection
	}
	if !c.HasDataset(structuralProjectionDataset) || c.IsShared(structuralProjectionDataset) || c.IsKeyed(structuralProjectionDataset) {
		return ErrStructuralProjection
	}
	return nil
}

func structuralProjectionCollection(spaceID, objectID string) string {
	// JSON length/escaping makes the tuple unambiguous; no path concatenation
	// from an external ID is used as the collection name.
	tuple, _ := json.Marshal([]string{StructuralProjectionContract, spaceID, objectID})
	return "_pinkha_structural_" + structuralProjectionSHA(tuple)
}

// The handle participates in the existing Controller eviction lifetime. It is
// not a registered public dataset. The NUL-prefixed map key is internal only;
// no access-control or feature admission is inferred from that spelling.
func (c *Controller) rememberStructuralProjection(collection anystore.Collection) {
	c.collMu.Lock()
	defer c.collMu.Unlock()
	if !c.collsReleased.Load() {
		c.collections["\x00pinkha_structural_projection"] = collection
	}
}

func structuralProjectionObjectFields(value *anyenc.Value, keys ...string) bool {
	if value == nil || value.Type() != anyenc.TypeObject { return false }
	object, err := value.Object()
	if err != nil { return false }
	count, good := 0, true
	object.Visit(func(key []byte, _ *anyenc.Value) {
		count++
		found := false
		for _, want := range keys { if string(key) == want { found = true } }
		good = good && found
	})
	if !good || count != len(keys) { return false }
	for _, key := range keys { if value.Get(key) == nil { return false } }
	return true
}

func structuralProjectionDocument(id string, raw []byte) *anyenc.Value {
	arena := &anyenc.Arena{}
	doc := arena.NewObject()
	doc.Set("id", arena.NewString(id))
	doc.Set("body", arena.NewBinary(bytes.Clone(raw)))
	doc.Set("sha256", arena.NewString(structuralProjectionSHA(raw)))
	return doc
}

func structuralProjectionReadDocument(ctx context.Context, collection anystore.Collection, id string, limit int) ([]byte, error) {
	doc, err := collection.FindId(ctx, id)
	if err != nil { return nil, err }
	value := doc.Value()
	if !structuralProjectionObjectFields(value, "id", "body", "sha256") ||
		value.GetString("id") != id || value.Get("body").Type() != anyenc.TypeBinary ||
		value.Get("sha256").Type() != anyenc.TypeString {
		return nil, ErrStructuralProjectionCorrupt
	}
	view := value.GetBytes("body")
	if len(view) == 0 || len(view) > limit {
		return nil, ErrStructuralProjectionCorrupt
	}
	// FindId has already materialized its value. Bound our additional owned
	// copy before allocation; this is not a claim about the store's peak use.
	raw := bytes.Clone(view)
	if value.GetString("sha256") != structuralProjectionSHA(raw) {
		return nil, ErrStructuralProjectionCorrupt
	}
	return raw, nil
}

func readStructuralProjection(ctx context.Context, collection anystore.Collection) (*StructuralProjectionSnapshot, error) {
	raw, err := structuralProjectionReadDocument(ctx, collection, "head", structuralProjectionHeadBytes)
	if errors.Is(err, anystore.ErrDocNotFound) {
		count, countErr := collection.Count(ctx)
		if countErr != nil { return nil, countErr }
		if count != 0 { return nil, ErrStructuralProjectionCorrupt }
		return nil, nil
	}
	if err != nil { return nil, err }
	var head structuralProjectionHead
	if json.Unmarshal(raw, &head) != nil || !head.Provisional {
		return nil, ErrStructuralProjectionCorrupt
	}
	canonical, err := json.Marshal(head)
	if err != nil || !bytes.Equal(canonical, raw) {
		return nil, ErrStructuralProjectionCorrupt
	}
	m := head.Manifest
	if m.Contract != StructuralProjectionContract || len(m.Cells) == 0 || len(m.Cells) > structuralProjectionDocuments {
		return nil, ErrStructuralProjectionCorrupt
	}
	count, err := collection.Count(ctx)
	if err != nil { return nil, err }
	if count != len(m.Cells)+1 { return nil, ErrStructuralProjectionCorrupt }
	batch := StructuralProjectionBatch{SpaceID: m.SpaceID, ObjectID: m.ObjectID,
		Dataset: m.Dataset, Epoch: m.Epoch, CheckpointSHA256: m.CheckpointSHA256,
		NativeFrontier: append([]string(nil), m.NativeFrontier...),
		NativeInputIDs: append([]string(nil), m.NativeInputIDs...)}
	total := 0
	for i, cell := range m.Cells {
		key, err := structuralProjectionKey(cell.Kind, cell.ID)
		if err != nil || key != cell.Key || (i > 0 && m.Cells[i-1].Key >= key) ||
			cell.Bytes <= 0 || cell.Bytes > structuralProjectionDocumentBytes ||
			!structuralProjectionValidSHA(cell.SHA256) {
			return nil, ErrStructuralProjectionCorrupt
		}
		total += len(key) + cell.Bytes + 256
		if total > structuralProjectionTotalBytes { return nil, ErrStructuralProjectionCorrupt }
		body, err := structuralProjectionReadDocument(ctx, collection, key, structuralProjectionDocumentBytes)
		if err != nil { return nil, err }
		if len(body) != cell.Bytes || structuralProjectionSHA(body) != cell.SHA256 {
			return nil, ErrStructuralProjectionCorrupt
		}
		batch.Documents = append(batch.Documents, StructuralProjectionDocument{Kind: cell.Kind, ID: cell.ID, Body: body})
	}
	rebuilt, _, err := prepareStructuralProjection(batch)
	if err != nil || rebuilt.SHA256 != head.SHA256 || !structuralProjectionValidSHA(head.SHA256) {
		return nil, ErrStructuralProjectionCorrupt
	}
	// Exact canonical manifest comparison catches any otherwise unused or
	// reordered field, not just a supplied digest that happens to be valid.
	manifest, _ := json.Marshal(m)
	expected, _ := json.Marshal(rebuilt.Manifest)
	if !bytes.Equal(manifest, expected) { return nil, ErrStructuralProjectionCorrupt }
	return &StructuralProjectionSnapshot{Batch: batch, SHA256: head.SHA256,
		MaxAddSeq: head.MaxAddSeq, MaxApplySeq: head.MaxApplySeq, Provisional: true}, nil
}

// ReadStructuralProjection reads all cells from ONE database snapshot without
// creating a collection. A missing collection returns nil; this is not a valid
// current structural view. The Object must refuse an admitted feature epoch
// whose projection is missing, or reconstruct it from the verified native DAG.
func (c *Controller) ReadStructuralProjection(ctx context.Context) (result *StructuralProjectionSnapshot, err error) {
	if ctx == nil || c == nil || c.db == nil || c.objectId == "" || c.spaceId == "" || c.collsReleased.Load() {
		return nil, ErrStructuralProjection
	}
	if _, held := anystore.TxFromContext(ctx); held { return nil, ErrStructuralProjectionTransaction }
	tx, err := c.db.ReadTx(ctx)
	if err != nil { return nil, err }
	defer func() { if closeErr := tx.Commit(); closeErr != nil { err = errors.Join(err, closeErr); result = nil } }()
	collection, err := c.db.OpenCollection(tx.Context(), structuralProjectionCollection(c.spaceId, c.objectId))
	if errors.Is(err, anystore.ErrCollectionClosed) { return nil, err }
	if errors.Is(err, anystore.ErrCollectionNotFound) { return nil, nil }
	if err != nil { return nil, err }
	c.rememberStructuralProjection(collection)
	result, err = readStructuralProjection(tx.Context(), collection)
	if err != nil || result == nil { return result, err }
	if err := c.structuralProjectionScope(result.Batch); err != nil { return nil, err }
	return result, nil
}

// CommitStructuralProjection is the actual all-or-nothing database boundary.
// Call only while the native object's original tree lock is held and AFTER all
// signed-envelope, causal, epoch, topology and complete-group checks. This
// method performs no native append and accepts no user authority token.
//
// The full proposed batch is validated before the first write; the expected
// previous manifest is checked inside the WriteTx. Dirty cells, their complete
// manifest, and existing Controller replay watermarks commit in that SAME tx.
// Ordinary CRDT ApplyChangeWithResult and its per-op rejection semantics stay
// untouched. An ambient transaction is refused: success must mean the outer
// database commit completed before in-memory mirrors or caller status advance.
func (c *Controller) CommitStructuralProjection(ctx context.Context, ch Change, expectedSHA256 string,
	batch StructuralProjectionBatch) (result *StructuralProjectionSnapshot, err error) {
	if ctx == nil { return nil, ErrStructuralProjection }
	if _, held := anystore.TxFromContext(ctx); held { return nil, ErrStructuralProjectionTransaction }
	if err := c.structuralProjectionScope(batch); err != nil { return nil, err }
	if expectedSHA256 != "" && !structuralProjectionValidSHA(expectedSHA256) { return nil, ErrStructuralProjection }
	if ch.SpaceId != c.spaceId || ch.ObjectId != c.objectId || ch.Dataset != batch.Dataset || ch.DataVersion == "" || ch.Local || ch.Injected ||
		ch.VersionId == "" || ch.AddSeq == 0 || !structuralProjectionID(ch.ChangeId, 1024) ||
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
	collection, err := c.db.Collection(txCtx, structuralProjectionCollection(c.spaceId, c.objectId))
	if err != nil { return nil, err }
	c.rememberStructuralProjection(collection)
	before, err := readStructuralProjection(txCtx, collection)
	if err != nil { return nil, err }
	got := ""
	if before != nil { got = before.SHA256 }
	// Lost acknowledgement: exactly the already-committed complete manifest
	// is an idempotent observation, even if the caller retained the prior head.
	// No new apply sequence, new row, or replacement signed change is minted.
	if before != nil && before.SHA256 == head.SHA256 && before.MaxAddSeq >= ch.AddSeq {
		if err := ctx.Err(); err != nil { return nil, err }
		if c.collsReleased.Load() { return nil, ErrStructuralProjection }
		if err := tx.Commit(); err != nil { return nil, err }
		if before.MaxAddSeq > c.maxAddSeq { c.maxAddSeq = before.MaxAddSeq }
		if before.MaxApplySeq > c.maxApplySeq { c.maxApplySeq = before.MaxApplySeq }
		return before, nil
	}
	if got != expectedSHA256 { return nil, ErrStructuralProjectionStale }
	// This is a local replay-position fence, never a replicated conflict rule.
	// The Object must have applied every preceding native replay item first.
	// An older trigger may observe the exact committed result above; it cannot
	// replace the projection with different bytes after newer local progress.
	if ch.AddSeq <= c.maxAddSeq || (before != nil && ch.AddSeq <= before.MaxAddSeq) {
		return nil, ErrStructuralProjectionStale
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
	head.MaxAddSeq, head.MaxApplySeq = c.maxAddSeq, c.maxApplySeq
	if before != nil {
		if before.MaxAddSeq > head.MaxAddSeq { head.MaxAddSeq = before.MaxAddSeq }
		if before.MaxApplySeq > head.MaxApplySeq { head.MaxApplySeq = before.MaxApplySeq }
	}
	if ch.AddSeq > head.MaxAddSeq { head.MaxAddSeq = ch.AddSeq }
	if c.applySeqs != nil {
		seq, err := c.applySeqs.Next(txCtx)
		if err != nil { return nil, err }
		if seq <= head.MaxApplySeq { return nil, ErrStructuralProjectionCorrupt }
		head.MaxApplySeq = seq
	}
	encoded, err := json.Marshal(head)
	if err != nil || len(encoded) > structuralProjectionHeadBytes { return nil, ErrStructuralProjection }
	if err := collection.UpsertOne(txCtx, structuralProjectionDocument("head", encoded)); err != nil { return nil, err }
	if c.metaColl == nil { return nil, ErrStructuralProjection }
	if err := PersistMeta(txCtx, c.metaColl, c.objectId, head.MaxAddSeq, head.MaxApplySeq, c.HandlerVersions(), c.spaceId); err != nil {
		return nil, fmt.Errorf("crdt: structural metadata: %w", err)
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
	if c.collsReleased.Load() { return nil, ErrStructuralProjection }
	if err := tx.Commit(); err != nil { return nil, err }
	c.maxAddSeq, c.maxApplySeq = head.MaxAddSeq, head.MaxApplySeq
	return result, nil
}
