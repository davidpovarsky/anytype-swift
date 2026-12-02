package object

import (
	"bytes"
	"context"
    "github.com/anyproto/any-sync/commonspace/object/acl/list"
    "github.com/anyproto/any-sync-sdk/internal/commitguard"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"sort"
	"strings"
	"unicode/utf8"

	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/util/crypto"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

var (
	ErrStructuralHistory = errors.New("object: invalid structural native history")
	ErrStructuralHistoryTruncated = errors.New("object: structural native history is not fully available")
	ErrStructuralHistoryBound = errors.New("object: structural native history exceeds bounded checkpoint window")
)

// StructuralHistoryLimits are upper bounds for this initial closed-tree
// capture. They may be lowered, never enlarged. Storage.Get itself is an
// existing native API; the byte bound applies to retained/copied input and
// decrypted payload and codec byte buffers, not to an unmeasured transient
// allocation inside Get or a claimed peak bound for parsed Value objects.
// RawChangeBytes also caps each decoded S2 document before codec allocation.
type StructuralHistoryLimits struct {
	Nodes, Parents, RawChangeBytes, TotalBytes int
}

func DefaultStructuralHistoryLimits() StructuralHistoryLimits {
	return StructuralHistoryLimits{Nodes:4352, Parents:32, RawChangeBytes:1048576, TotalBytes:8388608}
}

func (l StructuralHistoryLimits) valid() bool {
	d := DefaultStructuralHistoryLimits()
	return l.Nodes > 0 && l.Nodes <= d.Nodes && l.Parents > 0 && l.Parents <= d.Parents &&
		l.RawChangeBytes > 0 && l.RawChangeBytes <= d.RawChangeBytes &&
		l.TotalBytes > 0 && l.TotalBytes <= d.TotalBytes
}

// StructuralHistoryRecord contains owned bytes from the actual native store.
// LocalVersion/AddSeq are local observation metadata only. Neither participates
// in the causal CID order or stable digest. Root is the exact original header;
// only it may be an unsigned native derived root.
type StructuralHistoryRecord struct {
	Node structural.NativeCausalNode
	Raw, Decrypted []byte
	LocalVersion crdt.VersionId
	AddSeq uint64
	Timestamp int64
	Root, DerivedRoot bool
}

// StructuralHistorySnapshot is immutable-by-convention DATA, not an authority
// token. It proves nothing after its caller mutates it or after the tree moves.
// Native prepare/commit must recapture under the same Object/tree ownership and
// compare the complete frontier/digest. The checkpoint's editor rows, Unicode,
// topology, semantic markers and activation grammar are not certified here.
type StructuralHistorySnapshot struct {
	Scope structural.Scope
	Activation string
	Ancestors, Frontier []string
	Records []StructuralHistoryRecord
	SHA256 string
}

// CaptureStructuralHistory reads one real native object's complete bounded
// causal closure under its existing tree lock. It makes no change, invokes no
// old projection, and introduces no new key or cryptographic algorithm.
// Historical ACL permission and the actual native read key are checked for
// each non-root envelope; current writer authority remains a separate prepare
// and commit obligation.
//
// A snapshot-pruned ancestor is a typed refusal. This initial implementation
// never treats a snapshot header, unknown dataset, or skipped decode as a
// complete editor checkpoint. A later verified checkpoint adapter must replace
// this bounded initial scan before long histories can be activated.
func (o *Object) CaptureStructuralHistory(ctx context.Context, activation string,
	limits StructuralHistoryLimits) (StructuralHistorySnapshot, error) {
	if o.tree == nil { return StructuralHistorySnapshot{}, ErrTreeNotSet }
	o.tree.Lock()
	defer o.tree.Unlock()
	return o.captureStructuralHistoryLocked(ctx, o.tree, activation, limits)
}

func (o *Object) captureStructuralHistoryLocked(ctx context.Context, tree objecttree.ObjectTree,
	activation string, limits StructuralHistoryLimits) (StructuralHistorySnapshot, error) {
	if err := ctx.Err(); err != nil { return StructuralHistorySnapshot{}, err }
	if o.closed { return StructuralHistorySnapshot{}, ErrClosed }
	if o.deleted { return StructuralHistorySnapshot{}, ErrDeleted }
	if !o.structuralReplayOwnsTreeLocked(tree) ||
		!structuralHistoryID(o.spaceId) || !structuralHistoryID(tree.Id()) ||
		!structuralHistoryID(activation) || !limits.valid() {
		return StructuralHistorySnapshot{}, ErrStructuralHistory
	}
	// The encrypted mode stays unchanged. Managed creation and source classes
	// have separate verified native identity authorities; no handler is added.
	encrypted, err := o.structuralNativeEncrypted(ctx, tree)
	if err != nil { return StructuralHistorySnapshot{}, err }
	if !o.ctrl.HasDataset("editor_blocks") ||
		o.ctrl.IsShared("editor_blocks") || o.ctrl.IsKeyed("editor_blocks") {
		return StructuralHistorySnapshot{}, ErrStructuralHistory
	}
	if tree.Storage() == nil || tree.Storage().Id() != tree.Id() {
		return StructuralHistorySnapshot{}, ErrStructuralHistory
	}
	headIDs := append([]string(nil), tree.Heads()...)
	if len(headIDs) == 0 || len(headIDs) > limits.Parents {
		return StructuralHistorySnapshot{}, ErrStructuralHistoryBound
	}
	if !structuralHistoryUnique(headIDs) { return StructuralHistorySnapshot{}, ErrStructuralHistory }
	sort.Strings(headIDs)
	storedHeads, err := tree.Storage().Heads(ctx)
	if err != nil { return StructuralHistorySnapshot{}, err }
	if !structuralHistorySameSet(headIDs, storedHeads) {
		return StructuralHistorySnapshot{}, ErrStructuralHistory
	}
	header := tree.Header()
	if header == nil || header.Id != tree.Id() || len(header.RawChange) == 0 ||
		len(header.RawChange) > limits.RawChangeBytes {
		return StructuralHistorySnapshot{}, ErrStructuralHistory
	}
	headerCopy := *header
	headerCopy.RawChange = bytes.Clone(header.RawChange)
	keys := crypto.NewKeyStorage()
	builder := objecttree.NewChangeBuilder(keys, &headerCopy)
	root, err := builder.Unmarshall(&headerCopy, true)
	if err != nil { return StructuralHistorySnapshot{}, fmt.Errorf("%w: root: %w", ErrStructuralHistory, err) }
	rootPayload, err := objecttree.UnmarshallRoot(&headerCopy)
	if err != nil || rootPayload.SpaceId != o.spaceId || root.Id != tree.Id() ||
		root.IsDerived != tree.IsDerived() {
		return StructuralHistorySnapshot{}, ErrStructuralHistory
	}
	rootAttached, err := tree.GetChange(root.Id)
	if err != nil || rootAttached == nil || !sameStructuralEnvelope(root, rootAttached) {
		return StructuralHistorySnapshot{}, ErrStructuralHistoryTruncated
	}

	acl := tree.AclList()
	if acl == nil { return StructuralHistorySnapshot{}, ErrStructuralHistory }
	acl.RLock()
	defer acl.RUnlock()
	aclState := acl.AclState()
	if aclState == nil { return StructuralHistorySnapshot{}, ErrStructuralHistory }
    // Check the actual current reader again UNDER this existing historical
    // scan lock. Do not recursively call a lock-taking commitguard fence.
    if !encrypted && rootPayload.ChangeType==managedsource.ChangeType &&
        (o.signKey==nil || acl.Head()==nil || !commitguard.IsManagedReadPermission(aclState.Permissions(o.signKey.GetPublic()))) {
        return StructuralHistorySnapshot{},list.ErrInsufficientPermissions
    }
	if !root.IsDerived {
		if root.Identity == nil || len(root.Signature) == 0 { return StructuralHistorySnapshot{}, ErrStructuralHistory }
		perms, err := aclState.PermissionsAtRecord(root.AclHeadId, root.Identity)
		if err != nil { return StructuralHistorySnapshot{}, err }
		if !perms.CanWrite() { return StructuralHistorySnapshot{}, ErrStructuralHistory }
	}
	records := make(map[string]StructuralHistoryRecord)
	native := make(map[string]*objecttree.Change)
	total := len(headerCopy.RawChange)
	if total > limits.TotalBytes { return StructuralHistorySnapshot{}, ErrStructuralHistoryBound }
	rootNode := structural.NativeCausalNode{
		ChangeID:root.Id, ACLHeadID:root.AclHeadId, DataType:root.DataType,
		RawSHA256:structuralHistoryDigest(headerCopy.RawChange),
		PayloadSHA256:structuralHistoryDigest(root.Data),
	}
	if root.Identity != nil { rootNode.Creator = root.Identity.Account() }
	records[root.Id] = StructuralHistoryRecord{
		Node:rootNode, Raw:headerCopy.RawChange, Timestamp:root.Timestamp,
		Root:true, DerivedRoot:root.IsDerived,
	}
	native[root.Id] = root
	queue := append([]string(nil), headIDs...)
	for len(queue) != 0 {
		if err := ctx.Err(); err != nil { return StructuralHistorySnapshot{}, err }
		id := queue[len(queue)-1]
		queue = queue[:len(queue)-1]
		if _, found := records[id]; found { continue }
		if !structuralHistoryID(id) { return StructuralHistorySnapshot{}, ErrStructuralHistory }
		if len(records) >= limits.Nodes { return StructuralHistorySnapshot{}, ErrStructuralHistoryBound }
		attached, err := tree.GetChange(id)
		if err != nil || attached == nil {
			return StructuralHistorySnapshot{}, fmt.Errorf("%w: %s", ErrStructuralHistoryTruncated, id)
		}
		stored, err := tree.Storage().Get(ctx, id)
		if err != nil { return StructuralHistorySnapshot{}, fmt.Errorf("%w: %w", ErrStructuralHistoryTruncated, err) }
		// Storage.Get's actual changeFromDoc omits TreeId. Ownership is joined
		// through Storage.Id, the attached native change and complete root ancestry.
		if stored.Id != id || len(stored.RawChange) == 0 ||
			len(stored.RawChange) > limits.RawChangeBytes || stored.OrderId == "" {
			return StructuralHistorySnapshot{}, ErrStructuralHistory
		}
		total += len(stored.RawChange)
		if total > limits.TotalBytes { return StructuralHistorySnapshot{}, ErrStructuralHistoryBound }
		ownedRaw := bytes.Clone(stored.RawChange)
		rawEnvelope := stored.RawTreeChangeWithId()
		rawEnvelope.RawChange = ownedRaw
		// Keep a distinct builder's decoded buffers for each retained node.
		nodeBuilder := objecttree.NewChangeBuilder(keys, &headerCopy)
		ch, err := nodeBuilder.Unmarshall(rawEnvelope, true)
		if err != nil { return StructuralHistorySnapshot{}, fmt.Errorf("%w: envelope %s: %w", ErrStructuralHistory, id, err) }
		if ch.Id != id || ch.IsDerived || ch.Identity == nil || len(ch.Signature) == 0 ||
			!sameStructuralEnvelope(ch, attached) ||
			!sameStructuralHistoryIDs(ch.PreviousIds, stored.PrevIds) ||
			len(ch.PreviousIds) == 0 || len(ch.PreviousIds) > limits.Parents ||
			!structuralHistoryUnique(ch.PreviousIds) ||
			(encrypted && ch.ReadKeyId == "") || (!encrypted && ch.ReadKeyId != "") ||
			!structuralHistoryID(ch.AclHeadId) || !structuralHistoryID(ch.Identity.Account()) ||
			(ch.DataType != "" && !structuralHistoryID(ch.DataType)) {
			return StructuralHistorySnapshot{}, ErrStructuralHistory
		}
		// The NEW v2 group contract is an ordinary root-snapshot envelope.
		// Independently refuse snapshot-shaped groups and groups based on a
		// later snapshot before allocating their Codec/projection. Ordinary
		// and legacy snapshot routes retain their existing behavior.
		if (ch.DataType == structural.EditorLifecycleNativeDataType || ch.DataType == structural.TorahQuoteNativeDataType) &&
			(ch.IsSnapshot || ch.SnapshotId != root.Id) {
			return StructuralHistorySnapshot{}, ErrStructuralHistory
		}
		for _, parent := range ch.PreviousIds {
			if parent == id { return StructuralHistorySnapshot{}, ErrStructuralHistory }
		}
		perms, err := aclState.PermissionsAtRecord(ch.AclHeadId, ch.Identity)
		if err != nil { return StructuralHistorySnapshot{}, err }
		if !perms.CanWrite() { return StructuralHistorySnapshot{}, ErrStructuralHistory }
		var plain []byte
		if encrypted {
			key, exists := aclState.Keys()[ch.ReadKeyId]
			if !exists || key.ReadKey == nil { return StructuralHistorySnapshot{}, ErrStructuralHistory }
			// The original per-tree key derivation remains unchanged.
			keyBytes, err := key.ReadKey.Raw()
			if err != nil { return StructuralHistorySnapshot{}, err }
			derived, err := crypto.NewKeyDeriver(fmt.Sprintf(crypto.AnysyncTreePath, tree.Id())).DeriveKey(keyBytes)
			if err != nil { return StructuralHistorySnapshot{}, err }
			plain, err = derived.Decrypt(ch.Data)
			if err != nil { return StructuralHistorySnapshot{}, err }
		} else {
			plain = bytes.Clone(ch.Data)
		}
		codecBytes, err := structuralHistoryPayloadCharge(plain, limits.RawChangeBytes)
		if err != nil { return StructuralHistorySnapshot{}, err }
		total += len(plain)+codecBytes+len(ch.Id)+len(ch.AclHeadId)+len(ch.DataType)+512
		for _, parent := range ch.PreviousIds { total += len(parent)+32 }
		if total > limits.TotalBytes { return StructuralHistorySnapshot{}, ErrStructuralHistoryBound }
		node := structural.NativeCausalNode{
			ChangeID:ch.Id, Creator:ch.Identity.Account(), ACLHeadID:ch.AclHeadId, DataType:ch.DataType,
			RawSHA256:structuralHistoryDigest(ownedRaw), PayloadSHA256:structuralHistoryDigest(plain),
			Parents:append([]string(nil),ch.PreviousIds...),
		}
		// A distinct codec owns each retained decoded arena. It is never reused
		// while a node still refers to its anyenc operation payloads.
		codec := NewCodec()
		decoded, decodeErr := codec.Decode(plain)
		if !encrypted {
			var payloadErr error
			if rootPayload.ChangeType == managedsource.ChangeType {
				// Pure original source payload/asset grammar. Complete source
				// authority was captured before this historical ACL read lock.
				payloadErr = ValidateManagedSourceNativePayload(o.spaceId, tree.Id(), ch)
			} else {
				payloadErr = structuralManagedHistoryPayload(o.spaceId, tree.Id(), ch, decoded, decodeErr)
			}
			if payloadErr != nil { return StructuralHistorySnapshot{}, payloadErr }
		}
		if ch.DataType == structural.TorahQuoteNativeDataType && encrypted { return StructuralHistorySnapshot{}, ErrManagedStructuralUnavailable }
		if ch.DataType == "editor_blocks" || ch.DataType == structural.EditorLifecycleNativeDataType || ch.DataType == structural.TorahQuoteNativeDataType {
			if decodeErr != nil || decoded.Dataset != "editor_blocks" || decoded.Local || decoded.Injected ||
				(ch.DataType == structural.EditorLifecycleNativeDataType && decoded.DataVersion != structural.EditorLifecycleDataVersion) ||
				(ch.DataType == structural.TorahQuoteNativeDataType && decoded.DataVersion != structural.TorahQuoteDataVersion) ||
				(ch.DataType == "editor_blocks" && (decoded.DataVersion == structural.EditorLifecycleDataVersion || decoded.DataVersion == structural.TorahQuoteDataVersion)) {
				return StructuralHistorySnapshot{}, ErrStructuralHistory
			}
			decoded.SpaceId, decoded.ObjectId, decoded.ChangeId = o.spaceId, tree.Id(), ch.Id
			decoded.Creator, decoded.ACLHeadId = ch.Identity.Account(), ch.AclHeadId
			decoded.PrevIds = append([]string(nil),ch.PreviousIds...)
			decoded.VersionId, decoded.AddSeq, decoded.Timestamp = crdt.VersionId(strings.Clone(stored.OrderId)),stored.AddSeq,ch.Timestamp
			decoded.ObjectCreatedAt = root.Timestamp
			if root.Identity != nil { decoded.ObjectAuthor = root.Identity.Account() }
			node.Editor = &decoded
		} else if decodeErr == nil && decoded.Dataset == "editor_blocks" {
			// Signed DataType cannot conceal an editor body as a transparent node.
			return StructuralHistorySnapshot{}, ErrStructuralHistory
		}
		records[id] = StructuralHistoryRecord{
			Node:node,Raw:ownedRaw,Decrypted:plain,LocalVersion:crdt.VersionId(strings.Clone(stored.OrderId)),
			AddSeq:stored.AddSeq,Timestamp:ch.Timestamp,
		}
		native[id] = ch
		queue = append(queue,ch.PreviousIds...)
	}
	if _, found := records[activation]; !found { return StructuralHistorySnapshot{}, ErrStructuralHistoryTruncated }
	// Recheck the native ACL-edge monotonicity used by the existing tree
	// validator. Local AddSeq/OrderId do not decide ancestry or winner order.
	for id, ch := range native {
		if id == root.Id { continue }
		for _, parentID := range ch.PreviousIds {
			parent, found := native[parentID]
			if !found { return StructuralHistorySnapshot{}, ErrStructuralHistoryTruncated }
			if parent.IsDerived || parent.AclHeadId == ch.AclHeadId { continue }
			after, err := acl.IsAfter(ch.AclHeadId,parent.AclHeadId)
			if err != nil { return StructuralHistorySnapshot{}, err }
			if !after { return StructuralHistorySnapshot{}, ErrStructuralHistory }
		}
	}
	order, err := structuralHistoryOrder(records, root.Id)
	if err != nil { return StructuralHistorySnapshot{}, err }
	covered := map[string]bool{}
	queue = []string{activation}
	for len(queue) != 0 {
		id := queue[len(queue)-1]
		queue = queue[:len(queue)-1]
		if covered[id] { continue }
		record, found := records[id]
		if !found { return StructuralHistorySnapshot{}, ErrStructuralHistoryTruncated }
		covered[id] = true
		queue = append(queue,record.Node.Parents...)
	}
	if !covered[root.Id] { return StructuralHistorySnapshot{}, ErrStructuralHistory }
	snapshot := StructuralHistorySnapshot{
		Scope:structural.Scope{SpaceID:o.spaceId,ObjectID:tree.Id(),Dataset:"editor_blocks"},
		Activation:activation, Frontier:headIDs,
	}
	for id := range covered { snapshot.Ancestors = append(snapshot.Ancestors,id) }
	sort.Strings(snapshot.Ancestors)
	for _, id := range order { snapshot.Records = append(snapshot.Records,records[id]) }
	digestInput := struct {
		Scope structural.Scope; Activation string; Ancestors,Frontier []string
		Nodes []structural.NativeCausalNode
	}{Scope:snapshot.Scope,Activation:activation,Ancestors:snapshot.Ancestors,Frontier:headIDs}
	for _, record := range snapshot.Records {
		node := record.Node
		node.Editor = nil // raw/decrypted hashes bind payload; local VersionId is not a global identity.
		digestInput.Nodes = append(digestInput.Nodes,node)
	}
	rawDigest, err := json.Marshal(digestInput)
	if err != nil { return StructuralHistorySnapshot{}, err }
	if len(rawDigest) > limits.TotalBytes-total { return StructuralHistorySnapshot{}, ErrStructuralHistoryBound }
	snapshot.SHA256 = structuralHistoryDigest(rawDigest)
	if err := ctx.Err(); err != nil { return StructuralHistorySnapshot{}, err }
	if o.closed || o.deleted || !o.structuralReplayOwnsTreeLocked(tree) || !structuralHistorySameSet(headIDs,tree.Heads()) {
		return StructuralHistorySnapshot{}, ErrStructuralHistory
	}
	return snapshot,nil
}

func structuralHistoryOrder(records map[string]StructuralHistoryRecord, root string) ([]string,error) {
	degree := make(map[string]int,len(records))
	children := make(map[string][]string,len(records))
	for id, record := range records {
		degree[id] = len(record.Node.Parents)
		if id != root && degree[id] == 0 { return nil,ErrStructuralHistory }
		for _, parent := range record.Node.Parents {
			if _, exists := records[parent]; !exists { return nil,ErrStructuralHistoryTruncated }
			children[parent] = append(children[parent],id)
		}
	}
	queue := []string{root}
	var order []string
	for len(queue) != 0 {
		id := queue[0]; queue = queue[1:]
		order = append(order,id)
		for _, child := range children[id] {
			degree[child]--
			if degree[child] == 0 { queue = append(queue,child); sort.Strings(queue) }
		}
	}
	if len(order) != len(records) { return nil,ErrStructuralHistory }
	return order,nil
}

func structuralHistoryID(s string) bool {
	return s != "" && len(s) <= 1024 && utf8.ValidString(s) && !strings.ContainsRune(s,0)
}

func structuralHistoryUnique(ids []string) bool {
	seen := map[string]bool{}
	for _, id := range ids {
		if !structuralHistoryID(id) || seen[id] { return false }
		seen[id] = true
	}
	return true
}

func sameStructuralHistoryIDs(a,b []string) bool {
	if len(a) != len(b) { return false }
	for i := range a { if a[i] != b[i] { return false } }
	return true
}

func structuralHistorySameSet(a,b []string) bool {
	if !structuralHistoryUnique(a) || !structuralHistoryUnique(b) { return false }
	aa,bb := append([]string(nil),a...),append([]string(nil),b...)
	sort.Strings(aa);sort.Strings(bb)
	return sameStructuralHistoryIDs(aa,bb)
}

func structuralHistoryDigest(raw []byte) string {
	digest := sha256.Sum256(raw)
	return hex.EncodeToString(digest[:])
}

func sameStructuralEnvelope(a,b *objecttree.Change) bool {
	if a == nil || b == nil || a.Id != b.Id || a.AclHeadId != b.AclHeadId ||
		a.ReadKeyId != b.ReadKeyId || a.SnapshotId != b.SnapshotId || a.Timestamp != b.Timestamp ||
		a.DataType != b.DataType || a.IsSnapshot != b.IsSnapshot || a.IsDerived != b.IsDerived ||
		a.ParentId != b.ParentId || !sameStructuralHistoryIDs(a.PreviousIds,b.PreviousIds) ||
		!bytes.Equal(a.Signature,b.Signature) { return false }
	if a.Identity == nil || b.Identity == nil { return a.Identity == nil && b.Identity == nil }
	aa,err := a.Identity.Marshall()
	if err != nil { return false }
	bb,err := b.Identity.Marshall()
	return err == nil && bytes.Equal(aa,bb)
}
