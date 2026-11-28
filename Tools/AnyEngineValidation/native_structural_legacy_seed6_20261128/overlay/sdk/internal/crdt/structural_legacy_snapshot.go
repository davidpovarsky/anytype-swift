package crdt

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"sort"
	"unicode/utf8"

	anystore "github.com/anyproto/any-store/v2"
	"github.com/anyproto/any-store/v2/anyenc"
)

const structuralLegacyReadHandle = "\x00pinkha_structural_legacy_read"

var (
	ErrStructuralSeedRead = errors.New("crdt: invalid structural legacy snapshot")
	ErrStructuralSeedBound = errors.New("crdt: structural legacy snapshot exceeds bound")
	ErrStructuralSeedTransaction = errors.New("crdt: structural legacy snapshot requires its own read transaction")
)

// StructuralSeedLimits bounds this reader's traversal and owned encoded values.
// It does not bound any-store's earlier page/value materialization or process
// RSS. Limits may be lowered, never enlarged. The Object caller must hold the
// existing tree lock; this API confers no account, writer or feature authority.
type StructuralSeedLimits struct {
	Rows, RowBytes, TotalBytes, Nodes, Depth, ObjectKeys, KeyBytes int
}

func DefaultStructuralSeedLimits() StructuralSeedLimits {
	return StructuralSeedLimits{Rows:2048, RowBytes:262144, TotalBytes:8388608,
		Nodes:65536, Depth:64, ObjectKeys:128, KeyBytes:1024}
}

func (l StructuralSeedLimits) Valid() bool {
	d := DefaultStructuralSeedLimits()
	return l.Rows > 0 && l.Rows <= d.Rows &&
		l.RowBytes > 0 && l.RowBytes <= d.RowBytes &&
		l.TotalBytes > 0 && l.TotalBytes <= d.TotalBytes &&
		l.Nodes > 0 && l.Nodes <= d.Nodes && l.Depth > 0 && l.Depth <= d.Depth &&
		l.ObjectKeys > 0 && l.ObjectKeys <= d.ObjectKeys &&
		l.KeyBytes > 0 && l.KeyBytes <= d.KeyBytes
}

// ValueBytes is the original current Value.MarshalTo encoding, not the raw
// storage page or compressed on-disk document. It retains every field,
// including peer-local metadata and permanent tombstones. It is owned.
// LocalSHA256 must not be used as a cross-peer writer identity.
type StructuralLegacyRow struct {
	ID string
	ValueBytes []byte
	LocalSHA256 string
	PermanentlyDeleted bool
}

type StructuralLegacySnapshot struct {
	SpaceID, ObjectID, Dataset string
	CollectionPresent bool
	MaxAddSeq, MaxApplySeq uint64
	Rows []StructuralLegacyRow
	LocalSHA256 string
	TraversedValueNodes, RetainedValueBytes int
}

// ReadStructuralLegacyRows obtains a complete bounded read snapshot. It never
// creates/reconciles a collection, omits tombstones, or converts an unknown
// dataset or failed read to an empty success. A missing collection is refused:
// the public open error cannot distinguish catalog absence from exhausted
// handle resolution. An existing empty collection can prove an empty snapshot.
// All writes and current authority remain outside this data reader; its Object
// caller joins the native causal frontier.
func (c *Controller) ReadStructuralLegacyRows(ctx context.Context, l StructuralSeedLimits) (
	result *StructuralLegacySnapshot, err error) {
	if ctx == nil || c == nil || c.db == nil || !l.Valid() ||
		c.objectId == "" || c.spaceId == "" || c.collsReleased.Load() ||
		!c.HasDataset("editor_blocks") || c.IsShared("editor_blocks") || c.IsKeyed("editor_blocks") ||
		c.HasDataset(structuralLegacyReadHandle) {
		return nil, ErrStructuralSeedRead
	}
	if _, held := anystore.TxFromContext(ctx); held { return nil, ErrStructuralSeedTransaction }
	if err := ctx.Err(); err != nil { return nil, err }
	beforeAdd, beforeApply := c.maxAddSeq, c.maxApplySeq
	tx, err := c.db.ReadTx(ctx)
	if err != nil { return nil, err }
	defer func() {
		if closeErr := tx.Commit(); closeErr != nil {
			err = errors.Join(err, closeErr)
			result = nil
		}
	}()
	// Do not use PeekCollection here: it deliberately folds errors matching
	// ErrCollectionNotFound, including ErrCollectionClosed, into nil. Even
	// direct error equality is insufficient because any-store can return the
	// same sentinel after handle-resolution retry exhaustion. Propagate every
	// open error; neither a cache nor a failed open proves catalog absence.
	collection, err := c.db.OpenCollection(tx.Context(), c.objectId+"_editor_blocks")
	if err != nil { return nil, errors.Join(ErrStructuralSeedRead,err) }
	if collection == nil { return nil, ErrStructuralSeedRead }
	snapshot := &StructuralLegacySnapshot{
		SpaceID:c.spaceId, ObjectID:c.objectId, Dataset:"editor_blocks",
		CollectionPresent:true, MaxAddSeq:beforeAdd, MaxApplySeq:beforeApply,
	}
	if collection != nil {
		if collection.PrimaryKey() != IdField { return nil, ErrStructuralSeedRead }
		// This read-only open must not populate the ordinary dataset cache: doing
		// so would bypass its later index reconciliation. This separate owned
		// read-handle alias joins existing Object eviction. any-store Close is
		// idempotent if the ordinary path later retains the same shared handle.
		c.collMu.Lock()
		if c.collsReleased.Load() {
			c.collMu.Unlock()
			return nil,errors.Join(ErrStructuralSeedRead,collection.Close())
		}
		c.collections[structuralLegacyReadHandle] = collection
		c.collMu.Unlock()
		iter, openErr := collection.Find(nil).Limit(uint(l.Rows)+1).Iter(tx.Context())
		if openErr != nil { return nil, openErr }
		defer func() {
			if closeErr := iter.Close(); closeErr != nil {
				err = errors.Join(err, closeErr)
				result = nil
			}
		}()
		remainingNodes := l.Nodes
		seen := make(map[string]bool)
		for iter.Next() {
			if err := ctx.Err(); err != nil { return nil, err }
			// Detect the extra row before Doc materializes it.
			if len(snapshot.Rows) >= l.Rows { return nil, ErrStructuralSeedBound }
			doc, docErr := iter.Doc()
			if docErr != nil { return nil, docErr }
			value := doc.Value()
			if value == nil || value.Type() != anyenc.TypeObject { return nil, ErrStructuralSeedRead }
			idBytes := value.GetStringBytes(IdField)
			if len(idBytes) == 0 || len(idBytes) > 1024 || !utf8.Valid(idBytes) ||
				bytes.IndexByte(idBytes, 0) >= 0 { return nil, ErrStructuralSeedRead }
			id := string(idBytes)
			if seen[id] { return nil, ErrStructuralSeedRead }
			remainingBytes := l.TotalBytes - snapshot.RetainedValueBytes - len(id) - 128
			if remainingBytes <= 0 { return nil, ErrStructuralSeedBound }
			rowLimit := l.RowBytes
			if remainingBytes < rowLimit { rowLimit = remainingBytes }
			size, sizeErr := structuralSeedEncodedSize(value, 0, rowLimit, l, &remainingNodes)
			if sizeErr != nil { return nil, sizeErr }
			// Full exact escaped-byte count is established before this owned
			// MarshalTo allocation. IsSizeBigger alone is only a lower bound
			// for escaped string/object keys and is not used for containers.
			raw := value.MarshalTo(make([]byte, 0, size))
			if len(raw) != size || size > rowLimit { return nil, ErrStructuralSeedRead }
			seen[id] = true
			snapshot.Rows = append(snapshot.Rows, StructuralLegacyRow{
				ID:id, ValueBytes:raw, LocalSHA256:structuralSeedSHA(raw),
				PermanentlyDeleted:isTombstone(value),
			})
			snapshot.RetainedValueBytes += len(raw)+len(id)+128
		}
		if iterErr := iter.Err(); iterErr != nil { return nil, iterErr }
		snapshot.TraversedValueNodes = l.Nodes - remainingNodes
		sort.Slice(snapshot.Rows, func(i,j int) bool { return snapshot.Rows[i].ID < snapshot.Rows[j].ID })
	}
	if err := ctx.Err(); err != nil { return nil, err }
	if c.collsReleased.Load() || c.maxAddSeq != beforeAdd || c.maxApplySeq != beforeApply {
		return nil, ErrStructuralSeedRead
	}
	inventory := struct {
		SpaceID, ObjectID, Dataset string
		CollectionPresent bool
		MaxAddSeq, MaxApplySeq uint64
		Rows []struct{ ID, SHA256 string; PermanentlyDeleted bool }
	}{SpaceID:snapshot.SpaceID, ObjectID:snapshot.ObjectID, Dataset:snapshot.Dataset,
		CollectionPresent:snapshot.CollectionPresent, MaxAddSeq:beforeAdd, MaxApplySeq:beforeApply}
	for _, row := range snapshot.Rows {
		inventory.Rows = append(inventory.Rows, struct{ ID, SHA256 string; PermanentlyDeleted bool }{
			row.ID,row.LocalSHA256,row.PermanentlyDeleted})
	}
	encoded, encodeErr := json.Marshal(inventory)
	if encodeErr != nil { return nil, encodeErr }
	snapshot.LocalSHA256 = structuralSeedSHA(encoded)
	return snapshot, nil
}

// CanonicalStructuralSeedValue preserves native scalar/array values, orders
// object keys by their exact bytes, and returns a bounded owned anyenc value.
// It does not discard metadata or interpret an anchor. The input must remain
// stable through this call; the Object reader uses its own parser and tree lock.
func CanonicalStructuralSeedValue(value *anyenc.Value, l StructuralSeedLimits) ([]byte,error) {
	if !l.Valid() { return nil, ErrStructuralSeedRead }
	nodes := l.Nodes
	size, err := structuralSeedEncodedSize(value, 0, l.RowBytes, l, &nodes)
	if err != nil { return nil, err }
	arena := &anyenc.Arena{}
	canonical := structuralSeedCanonicalValue(value, arena)
	raw := canonical.MarshalTo(make([]byte, 0, size))
	if len(raw) != size { return nil, ErrStructuralSeedRead }
	return raw,nil
}

func structuralSeedEncodedSize(value *anyenc.Value, depth, remaining int,
	l StructuralSeedLimits, nodes *int) (int,error) {
	if depth > l.Depth || remaining <= 0 || *nodes <= 0 { return 0,ErrStructuralSeedBound }
	*nodes = *nodes - 1
	if value == nil { return 1,nil }
	switch value.Type() {
	case anyenc.TypeNull, anyenc.TypeTrue, anyenc.TypeFalse:
		return 1,nil
	case anyenc.TypeNumber, anyenc.TypeDateTime:
		if remaining < 9 { return 0,ErrStructuralSeedBound }; return 9,nil
	case anyenc.TypeObjectID:
		if remaining < 13 { return 0,ErrStructuralSeedBound }; return 13,nil
	case anyenc.TypeString:
		part := value.GetStringBytes()
		if len(part) > remaining-2 { return 0,ErrStructuralSeedBound }
		size := 2+len(part)+bytes.Count(part,[]byte{0})
		if size > remaining { return 0,ErrStructuralSeedBound }; return size,nil
	case anyenc.TypeBinary:
		part,err := value.Bytes()
		if err != nil { return 0,ErrStructuralSeedRead }
		if len(part) > remaining-5 { return 0,ErrStructuralSeedBound }; return len(part)+5,nil
	case anyenc.TypeVectorF32:
		// The pinned native estimator is exact for this scalar binary type.
		// Binary search reads its length only; it allocates no vector/copy.
		if remaining < 5 || value.IsSizeBigger(remaining) { return 0,ErrStructuralSeedBound }
		lo,hi := 5,remaining
		for lo < hi {
			mid := lo+(hi-lo)/2
			if value.IsSizeBigger(mid) { lo=mid+1 } else { hi=mid }
		}
		return lo,nil
	case anyenc.TypeArray:
		items,err := value.Array()
		if err != nil { return 0,ErrStructuralSeedRead }
		if len(items) > *nodes || remaining < 2 { return 0,ErrStructuralSeedBound }
		size:=2
		for _, item := range items {
			part,err:=structuralSeedEncodedSize(item,depth+1,remaining-size,l,nodes)
			if err != nil { return 0,err }; size+=part
		}
		return size,nil
	case anyenc.TypeObject:
		object,err:=value.Object()
		if err != nil || object == nil { return 0,ErrStructuralSeedRead }
		if object.Len()>l.ObjectKeys || object.Len()>*nodes || remaining<2 {
			return 0,ErrStructuralSeedBound
		}
		size:=2
		var visitErr error
		seen:=make(map[string]bool,object.Len())
		object.Visit(func(key []byte,item *anyenc.Value){
			if visitErr != nil { return }
			if len(key)>l.KeyBytes { visitErr=ErrStructuralSeedBound; return }
			// The one-byte 0x1f key collides with empty-key encoding in the
			// original codec; do not certify a lossy roundtrip for that shape.
			if len(key)==1 && key[0]==0x1f { visitErr=ErrStructuralSeedRead; return }
			name:=string(key)
			if seen[name] { visitErr=ErrStructuralSeedRead; return }
			seen[name]=true
			keySize:=len(key)+bytes.Count(key,[]byte{0})+1
			if len(key)==0 { keySize=2
			} else if key[0]==0 || key[0]==0xff { keySize++ }
			if keySize>remaining-size { visitErr=ErrStructuralSeedBound; return }
			size+=keySize
			var part int
			part,visitErr=structuralSeedEncodedSize(item,depth+1,remaining-size,l,nodes)
			if visitErr==nil { size+=part }
		})
		if visitErr != nil { return 0,visitErr }; return size,nil
	default:
		// Parsed Values must not contain compressed/inverted wire tags.
		return 0,ErrStructuralSeedRead
	}
}

func structuralSeedCanonicalValue(value *anyenc.Value, arena *anyenc.Arena) *anyenc.Value {
	if value == nil { return nil }
	switch value.Type() {
	case anyenc.TypeObject:
		object,_:=value.Object()
		keys:=make([]string,0,object.Len())
		values:=make(map[string]*anyenc.Value,object.Len())
		object.Visit(func(key []byte,item *anyenc.Value){
			name:=string(key);keys=append(keys,name);values[name]=item
		})
		sort.Strings(keys)
		out:=arena.NewObject()
		for _,key:=range keys { out.Set(key,structuralSeedCanonicalValue(values[key],arena)) }
		return out
	case anyenc.TypeArray:
		items,_:=value.Array()
		out:=arena.NewArray()
		for i,item:=range items { out.SetArrayItem(i,structuralSeedCanonicalValue(item,arena)) }
		return out
	default:
		// Primitive leaves remain borrowed only until the immediate MarshalTo.
		return value
	}
}

func structuralSeedSHA(raw []byte) string {
	sum:=sha256.Sum256(raw)
	return hex.EncodeToString(sum[:])
}

