package objecttree

import (
	"bytes"
	"context"
	"errors"
	"fmt"
	"slices"
	"strings"

	"github.com/anyproto/any-store/query"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
)

// These limits constrain only this explicit read. They do not change original
// AddContent limits, promise that every old history fits, or grant a writer.
const (
	VerifiedHistoryMaximumChanges        = 4096
	VerifiedHistoryMaximumParents        = 128
	VerifiedHistoryMaximumRawChangeBytes = (10 << 20) + (256 << 10)
	VerifiedHistoryMaximumBytes          = 32 << 20
)

var (
	ErrVerifiedHistoryUnavailable = errors.New("verified original history is unavailable")
	ErrVerifiedHistoryBounds      = errors.New("verified original history exceeds the closed read bounds")
	ErrVerifiedHistoryBusy        = errors.New("original tree is busy")
)

// VerifiedRawHistory is detached from the original tree/cache. Coverage is only
// the exact retained local graph at HeadIDs. It does not prove remote absence,
// current table value, unknown application-field preservation, or an ACK.
type VerifiedRawHistory struct {
	RootID    string
	HeadIDs   []string
	ACLHeadID string
	Records   []VerifiedRawHistoryRecord
}

type VerifiedRawHistoryRecord struct {
	Raw       *treechangeproto.RawTreeChangeWithId
	Change    *Change
	Plaintext []byte
}

type completeRawHistory struct {
	heads []string
	rows  []StorageChange
}

// Only the original storage implementation supplies the complete scan. An
// interface mock, alternate storage, or deferred unsupported store cannot gain
// completeness by exposing GetAfterOrder/GetAfterAddSeq or a cached model.
type completeRawHistoryStorage interface {
	readCompleteRawHistory(context.Context) (completeRawHistory, error)
}

func cloneHistoryStrings(values []string) []string {
	result := make([]string, len(values))
	for i, value := range values {
		result[i] = strings.Clone(value)
	}
	return result
}

func historyHeadsEqual(a, b []string) bool {
	if len(a) == 0 || len(a) != len(b) {
		return false
	}
	a, b = cloneHistoryStrings(a), cloneHistoryStrings(b)
	slices.Sort(a)
	slices.Sort(b)
	for i, id := range a {
		if id == "" || id != b[i] || (i > 0 && id == a[i-1]) {
			return false
		}
	}
	return true
}

// The original DB owns the read transaction and query iterator. No collection
// is created, no AddSeq/order lower bound drops old records, and no early match
// can hide a later row/step/close error. All success paths reach actual EOF.
func (s *storage) readCompleteRawHistory(ctx context.Context) (result completeRawHistory, err error) {
	tx, err := s.store.ReadTx(ctx)
	if err != nil {
		return result, err
	}
	defer func() {
		if closeErr := tx.Commit(); err == nil {
			err = closeErr
		}
		if err != nil {
			result = completeRawHistory{}
		}
	}()
	result.heads, err = s.Heads(tx.Context())
	if err != nil {
		return result, err
	}
	result.heads = cloneHistoryStrings(result.heads)
	filter := query.Key{Path: []string{TreeKey}, Filter: query.NewComp(query.CompOpEq, s.id)}
	iter, err := s.changesColl.Find(filter).Sort(idKey).Iter(tx.Context())
	if err != nil {
		return result, err
	}
	defer func() {
		if closeErr := iter.Close(); err == nil {
			err = closeErr
		}
		if err != nil {
			result = completeRawHistory{}
		}
	}()
	total := 0
	for iter.Next() {
		if err = ctx.Err(); err != nil {
			return result, err
		}
		doc, readErr := iter.Doc()
		if readErr != nil {
			return result, readErr
		}
		row := s.changeFromDoc(doc)
		row.TreeId = doc.Value().GetString(TreeKey)
		if row.TreeId != s.id || row.Id == "" || len(row.RawChange) == 0 {
			return result, ErrVerifiedHistoryUnavailable
		}
		if len(result.rows) >= VerifiedHistoryMaximumChanges || len(row.PrevIds) > VerifiedHistoryMaximumParents ||
			len(row.RawChange) > VerifiedHistoryMaximumRawChangeBytes || total > VerifiedHistoryMaximumBytes-len(row.RawChange) {
			return result, ErrVerifiedHistoryBounds
		}
		total += len(row.RawChange)
		row.RawChange = bytes.Clone(row.RawChange)
		row.Id, row.TreeId = strings.Clone(row.Id), strings.Clone(row.TreeId)
		row.SnapshotId, row.OrderId = strings.Clone(row.SnapshotId), strings.Clone(row.OrderId)
		row.PrevIds = cloneHistoryStrings(row.PrevIds)
		result.rows = append(result.rows, row)
	}
	if err = iter.Err(); err != nil {
		return result, err
	}
	return result, ctx.Err()
}

// ReadVerifiedStoredHistory obtains its own original tree lock, then exactly
// one original ACL read lock. Call it without either lock held. The full-session
// and loaded-Space/SmartBlock pointer admission remains the caller's separate
// original responsibility; this primitive does not mint that authority.
// Original DB/ACL waits can block: byte/node bounds are not a wall-clock SLA.
func ReadVerifiedStoredHistory(ctx context.Context, tree ObjectTree) (result *VerifiedRawHistory, err error) {
	if ctx == nil || tree == nil {
		return nil, ErrVerifiedHistoryUnavailable
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	if !tree.TryLock() {
		return nil, ErrVerifiedHistoryBusy
	}
	defer tree.Unlock()
	storage := tree.Storage()
	scanner, ok := storage.(completeRawHistoryStorage)
	if !ok || storage == nil || tree.Id() == "" || storage.Id() != tree.Id() {
		return nil, ErrVerifiedHistoryUnavailable
	}
	acl := tree.AclList()
	if acl == nil {
		return nil, ErrVerifiedHistoryUnavailable
	}
	acl.RLock()
	defer acl.RUnlock()
	aclState := acl.AclState()
	if aclState == nil || aclState.AccountKey() == nil || acl.Head() == nil {
		return nil, ErrVerifiedHistoryUnavailable
	}
	permission := aclState.Permissions(aclState.AccountKey().GetPublic())
	if permission != list.AclPermissionsReader && permission != list.AclPermissionsWriter &&
		permission != list.AclPermissionsAdmin && permission != list.AclPermissionsOwner {
		return nil, list.ErrInsufficientPermissions
	}
	header := tree.Header()
	if header == nil || header.Id != tree.Id() || len(header.RawChange) == 0 {
		return nil, ErrVerifiedHistoryUnavailable
	}
	root := &treechangeproto.RawTreeChangeWithId{Id: strings.Clone(header.Id), RawChange: bytes.Clone(header.RawChange)}
	heads, aclHead := cloneHistoryStrings(tree.Heads()), acl.Head().Id
	if len(heads) > VerifiedHistoryMaximumParents {
		return nil, ErrVerifiedHistoryBounds
	}
	stored, err := scanner.readCompleteRawHistory(ctx)
	if err != nil {
		return nil, fmt.Errorf("scan complete original history: %w", err)
	}
	if !historyHeadsEqual(heads, stored.heads) {
		return nil, ErrVerifiedHistoryUnavailable
	}
	changes, records, err := decodeVerifiedHistoryRows(ctx, root, stored.rows)
	if err != nil {
		return nil, err
	}
	validationTree, err := completeVerifiedHistoryGraph(root.Id, heads, changes)
	if err != nil {
		return nil, err
	}
	all := make([]*Change, 0, len(records))
	for _, record := range records {
		all = append(all, record.Change)
	}
	// This is the original native historical writer/key/ACL-order validator,
	// against fresh verified records. Filtering is deliberately disabled.
	if err = newTreeValidator(true, false).ValidateNewChanges(validationTree, acl, all); err != nil {
		return nil, err
	}
	keys := make(map[string]crypto.SymKey)
	plainTotal := 0
	for i := range records {
		if err = ctx.Err(); err != nil {
			return nil, err
		}
		change := records[i].Change
		if change.Id == root.Id {
			continue
		}
		plain := change.Data
		if change.ReadKeyId != "" {
			key := keys[change.ReadKeyId]
			if key == nil {
				originalKey, found := aclState.Keys()[change.ReadKeyId]
				if !found || originalKey.ReadKey == nil {
					return nil, list.ErrNoReadKey
				}
				key, err = deriveTreeKey(originalKey.ReadKey, root.Id)
				if err != nil {
					return nil, err
				}
				keys[change.ReadKeyId] = key
			}
			plain, err = key.Decrypt(change.Data)
			if err != nil {
				return nil, err
			}
		}
		if plainTotal > VerifiedHistoryMaximumBytes-len(plain) {
			return nil, ErrVerifiedHistoryBounds
		}
		plainTotal += len(plain)
		records[i].Plaintext = bytes.Clone(plain)
	}
	if ctx.Err() != nil {
		return nil, ctx.Err()
	}
	if tree.Storage() != storage || tree.AclList() != acl || tree.Header() == nil ||
		tree.Header().Id != root.Id || !bytes.Equal(tree.Header().RawChange, root.RawChange) ||
		!historyHeadsEqual(tree.Heads(), heads) || acl.Head() == nil || acl.Head().Id != aclHead || acl.AclState() != aclState {
		return nil, ErrVerifiedHistoryUnavailable
	}
	return &VerifiedRawHistory{RootID: root.Id, HeadIDs: heads, ACLHeadID: aclHead, Records: records}, nil
}

func decodeVerifiedHistoryRows(ctx context.Context, root *treechangeproto.RawTreeChangeWithId, rows []StorageChange) (map[string]*Change, []VerifiedRawHistoryRecord, error) {
	if root == nil || len(rows) == 0 || len(rows) > VerifiedHistoryMaximumChanges {
		return nil, nil, ErrVerifiedHistoryUnavailable
	}
	changes := make(map[string]*Change, len(rows))
	records := make([]VerifiedRawHistoryRecord, 0, len(rows))
	builder := NewChangeBuilder(crypto.NewKeyStorage(), root)
	total := 0
	for _, row := range rows {
		if err := ctx.Err(); err != nil {
			return nil, nil, err
		}
		if row.Id == "" || row.TreeId != root.Id || changes[row.Id] != nil || len(row.RawChange) == 0 {
			return nil, nil, ErrVerifiedHistoryUnavailable
		}
		if len(row.RawChange) > VerifiedHistoryMaximumRawChangeBytes || total > VerifiedHistoryMaximumBytes-len(row.RawChange) {
			return nil, nil, ErrVerifiedHistoryBounds
		}
		total += len(row.RawChange)
		raw := &treechangeproto.RawTreeChangeWithId{Id: strings.Clone(row.Id), RawChange: bytes.Clone(row.RawChange)}
		change, err := builder.Unmarshall(raw, true)
		if err != nil {
			return nil, nil, err
		}
		// Detach fields that could otherwise share the original decoder's buffer.
		change.Data, change.Signature = bytes.Clone(change.Data), bytes.Clone(change.Signature)
		change.PreviousIds = cloneHistoryStrings(change.PreviousIds)
		if change.Id != row.Id || len(change.PreviousIds) > VerifiedHistoryMaximumParents ||
			!slices.Equal(change.PreviousIds, row.PrevIds) || change.SnapshotId != row.SnapshotId || row.ChangeSize != len(raw.RawChange) {
			return nil, nil, ErrVerifiedHistoryUnavailable
		}
		if row.Id == root.Id && !bytes.Equal(raw.RawChange, root.RawChange) {
			return nil, nil, ErrVerifiedHistoryUnavailable
		}
		changes[change.Id] = change
		records = append(records, VerifiedRawHistoryRecord{Raw: raw, Change: change})
	}
	if changes[root.Id] == nil {
		return nil, nil, ErrVerifiedHistoryUnavailable
	}
	return changes, records, nil
}

// This detached validation graph is not a second state engine. It checks that
// every retained row is reachable from the captured heads, all signed parents
// exist, and the graph has no cycle before the original ACL validator uses it.
func completeVerifiedHistoryGraph(rootID string, heads []string, changes map[string]*Change) (*Tree, error) {
	root := changes[rootID]
	if root == nil || len(changes) == 0 || len(changes) > VerifiedHistoryMaximumChanges || len(heads) > VerifiedHistoryMaximumParents ||
		len(root.PreviousIds) != 0 || !root.IsSnapshot || !historyHeadsEqual(heads, heads) {
		return nil, ErrVerifiedHistoryUnavailable
	}
	indegree := make(map[string]int, len(changes))
	next := make(map[string][]string, len(changes))
	for id, change := range changes {
		if change == nil || change.Id != id || len(change.PreviousIds) > VerifiedHistoryMaximumParents || (id != rootID && len(change.PreviousIds) == 0) {
			return nil, ErrVerifiedHistoryUnavailable
		}
		parents := make(map[string]bool, len(change.PreviousIds))
		for _, parent := range change.PreviousIds {
			if parent == id || parents[parent] || changes[parent] == nil {
				return nil, ErrVerifiedHistoryUnavailable
			}
			parents[parent] = true
			next[parent] = append(next[parent], id)
		}
		indegree[id] = len(change.PreviousIds)
		if id != rootID && (change.SnapshotId == "" || changes[change.SnapshotId] == nil || !changes[change.SnapshotId].IsSnapshot) {
			return nil, ErrVerifiedHistoryUnavailable
		}
	}
	queue := []string{rootID}
	visited := 0
	for len(queue) > 0 {
		id := queue[0]
		queue = queue[1:]
		visited++
		for _, child := range next[id] {
			indegree[child]--
			if indegree[child] == 0 {
				queue = append(queue, child)
			}
		}
	}
	if visited != len(changes) {
		return nil, ErrVerifiedHistoryUnavailable
	}
	leaves := make([]string, 0, len(heads))
	for id := range changes {
		if len(next[id]) == 0 {
			leaves = append(leaves, id)
		}
	}
	if !historyHeadsEqual(heads, leaves) {
		return nil, ErrVerifiedHistoryUnavailable
	}
	// The original declared snapshot must actually precede the change. Root is
	// already an ancestor of every node in the complete single-root DAG above.
	// Bound the extra ancestry work rather than accepting an incomplete scan.
	ancestrySteps := 0
	for id, change := range changes {
		if id == rootID || change.SnapshotId == rootID {
			continue
		}
		seen := make(map[string]bool)
		stack := cloneHistoryStrings(change.PreviousIds)
		found := false
		for len(stack) > 0 {
			parent := stack[len(stack)-1]
			stack = stack[:len(stack)-1]
			if seen[parent] {
				continue
			}
			seen[parent] = true
			ancestrySteps++
			if ancestrySteps > 1<<20 {
				return nil, ErrVerifiedHistoryBounds
			}
			if parent == change.SnapshotId {
				found = true
				break
			}
			stack = append(stack, changes[parent].PreviousIds...)
		}
		if !found {
			return nil, ErrVerifiedHistoryUnavailable
		}
	}
	reachable := make(map[string]bool, len(changes))
	queue = cloneHistoryStrings(heads)
	for len(queue) > 0 {
		id := queue[len(queue)-1]
		queue = queue[:len(queue)-1]
		if reachable[id] {
			continue
		}
		change := changes[id]
		if change == nil {
			return nil, ErrVerifiedHistoryUnavailable
		}
		reachable[id] = true
		queue = append(queue, change.PreviousIds...)
	}
	if len(reachable) != len(changes) {
		return nil, ErrVerifiedHistoryUnavailable
	}
	return &Tree{root: root, attached: changes, headIds: cloneHistoryStrings(heads)}, nil
}
