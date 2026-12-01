package commitguard

import (
	"bytes"
	"context"
	"errors"
	"slices"

	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/util/crypto"
)

var ErrManagedStructuralModeRequired = errors.New("managed document: original structural editor mode required")
var ErrManagedEditorModeUnavailable = errors.New("managed document: complete signed editor mode unavailable")

// This HEADER-only scan has its own explicit resource window. In particular
// there is NO aggregate content/asset byte limit and no CRDT/S2 decode. Ordinary
// 4 MiB attachments and total history above the structural 8 MiB capture budget
// remain admissible. A larger individual envelope or >65,536 attached native
// nodes is an unavailable observation, never a guessed legacy-mode result.
const ManagedEditorModeMaximumEnvelopeBytes = 8 << 20
const ManagedEditorModeMaximumNodes = 1 << 16

type ManagedDocumentMode struct {
	NativeFrontier        []string
	HasStructuralControls bool
}

func managedModeReader(p list.AclPermissions) bool {
	return p == list.AclPermissionsReader || p == list.AclPermissionsGuest || p.CanWrite()
}

func managedModeEnvelopeMatches(a, b *objecttree.Change) bool {
	return a != nil && b != nil && a.Id == b.Id && a.Identity != nil && b.Identity != nil &&
		a.Identity.Equals(b.Identity) && a.AclHeadId == b.AclHeadId && a.Timestamp == b.Timestamp &&
		a.ReadKeyId == b.ReadKeyId && a.SnapshotId == b.SnapshotId && a.IsDerived == b.IsDerived &&
		a.IsSnapshot == b.IsSnapshot && a.DataType == b.DataType && sameHeads(a.PreviousIds, b.PreviousIds) &&
		bytes.Equal(a.Signature, b.Signature) && bytes.Equal(a.Data, b.Data)
}

// ObserveManagedDocumentMode is comparison DATA, not an authorization token or
// a structural projection certificate. The caller holds the original tree lock.
// The old class-only managed root remains valid for its original generic path;
// public unified identity admission separately verifies creation-v2 metadata.
//
// Presence of a signed structural DataType blocks generic writes even if its
// payload would fail the richer original projection parser. We never infer a
// valid epoch, operation ACK or writable projection from this observation.
func ObserveManagedDocumentMode(ctx context.Context, tree objecttree.ObjectTree, reader crypto.PubKey) (ManagedDocumentMode, error) {
	var result ManagedDocumentMode
	storage, err := boundNativeCommitStorage(tree)
	if ctx == nil || err != nil || reader == nil || !managedDocumentHeader(storage.header) {
		return result, ErrManagedEditorModeUnavailable
	}
	if err = ctx.Err(); err != nil {
		return result, err
	}
	nativeCount := tree.Len()
	if nativeCount < 1 || nativeCount > ManagedEditorModeMaximumNodes ||
		len(storage.header.RawChange) > ManagedEditorModeMaximumEnvelopeBytes {
		return result, ErrManagedEditorModeUnavailable
	}
	head := append([]string(nil), tree.Heads()...)
	if len(head) == 0 || len(head) > nativeCount {
		return result, ErrManagedEditorModeUnavailable
	}
	slices.Sort(head)
	for i, id := range head {
		if id == "" || (i > 0 && id == head[i-1]) {
			return result, ErrManagedEditorModeUnavailable
		}
	}
	storedHeads, err := storage.Heads(ctx)
	if err != nil || !sameHeads(head, storedHeads) {
		return result, errors.Join(ErrManagedEditorModeUnavailable, err)
	}
	storage.acl.RLock()
	aclHead := storage.acl.Head()
	if aclHead == nil || !managedModeReader(storage.acl.AclState().Permissions(reader)) {
		storage.acl.RUnlock()
		return result, list.ErrInsufficientPermissions
	}
	aclHeadID := aclHead.Id
	storage.acl.RUnlock()
	visited := make(map[string]struct{}, nativeCount)
	lastOrder := ""
	err = storage.GetAfterOrder(ctx, "", func(ctx context.Context, item objecttree.StorageChange) (bool, error) {
		if err := ctx.Err(); err != nil {
			return false, err
		}
		if len(visited) >= nativeCount || item.Id == "" || item.OrderId == "" ||
			item.OrderId <= lastOrder || len(item.RawChange) == 0 ||
			len(item.RawChange) > ManagedEditorModeMaximumEnvelopeBytes {
			return false, ErrManagedEditorModeUnavailable
		}
		if _, duplicate := visited[item.Id]; duplicate {
			return false, ErrManagedEditorModeUnavailable
		}
		actual, readErr := storage.Get(ctx, item.Id)
		if readErr != nil || actual.Id != item.Id || actual.OrderId != item.OrderId ||
			!bytes.Equal(actual.RawChange, item.RawChange) || !slices.Equal(actual.PrevIds, item.PrevIds) {
			return false, errors.Join(ErrManagedEditorModeUnavailable, readErr)
		}
		change, readErr := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), storage.header).
			Unmarshall(item.RawTreeChangeWithId(), true)
		if readErr != nil {
			return false, errors.Join(ErrManagedEditorModeUnavailable, readErr)
		}
		attached, readErr := tree.GetChange(item.Id)
		if readErr != nil || !managedModeEnvelopeMatches(change, attached) ||
			change.Identity == nil || change.IsDerived || len(change.Signature) == 0 {
			return false, errors.Join(ErrManagedEditorModeUnavailable, readErr)
		}
		storage.acl.RLock()
		permission, aclErr := storage.acl.AclState().PermissionsAtRecord(change.AclHeadId, change.Identity)
		storage.acl.RUnlock()
		if aclErr != nil || !permission.CanWrite() {
			return false, errors.Join(ErrManagedEditorModeUnavailable, aclErr)
		}
		if item.Id == tree.Id() {
			if len(visited) != 0 || !bytes.Equal(item.RawChange, storage.header.RawChange) {
				return false, ErrManagedEditorModeUnavailable
			}
		} else {
			if change.IsSnapshot || change.ReadKeyId != "" || change.SnapshotId != tree.Id() ||
				len(change.PreviousIds) == 0 || !sameHeads(change.PreviousIds, item.PrevIds) {
				return false, ErrManagedEditorModeUnavailable
			}
			parents := make(map[string]struct{}, len(change.PreviousIds))
			for _, parent := range change.PreviousIds {
				if err := ctx.Err(); err != nil {
					return false, err
				}
				if _, found := visited[parent]; !found {
					return false, ErrManagedEditorModeUnavailable
				}
				if _, duplicate := parents[parent]; duplicate {
					return false, ErrManagedEditorModeUnavailable
				}
				parents[parent] = struct{}{}
			}
			switch change.DataType {
			case migrationintent.StructuralActivationDataset, structural.EditorEpochNativeDataType,
				structural.EditorLifecycleNativeDataType:
				result.HasStructuralControls = true
			}
		}
		visited[item.Id] = struct{}{}
		lastOrder = item.OrderId
		return true, nil
	})
	if err != nil {
		return ManagedDocumentMode{}, err
	}
	if err = ctx.Err(); err != nil {
		return ManagedDocumentMode{}, err
	}
	if len(visited) != nativeCount || tree.Len() != nativeCount {
		return ManagedDocumentMode{}, ErrManagedEditorModeUnavailable
	}
	for _, id := range head {
		if _, found := visited[id]; !found {
			return ManagedDocumentMode{}, ErrManagedEditorModeUnavailable
		}
	}
	storedHeads, err = storage.Heads(ctx)
	if err != nil || !sameHeads(head, storedHeads) || !sameHeads(head, tree.Heads()) {
		return ManagedDocumentMode{}, errors.Join(ErrManagedEditorModeUnavailable, err)
	}
	// Current ACL is rechecked only after all storage I/O. No observation can
	// grant a future lease, and the native write guard repeats its own final ACL.
	storage.acl.RLock()
	defer storage.acl.RUnlock()
	if err = ctx.Err(); err != nil {
		return ManagedDocumentMode{}, err
	}
	if !managedModeReader(storage.acl.AclState().Permissions(reader)) {
		return ManagedDocumentMode{}, list.ErrInsufficientPermissions
	}
	if storage.acl.Head() == nil || storage.acl.Head().Id != aclHeadID {
		return ManagedDocumentMode{}, ErrNativeACLChanged
	}
	result.NativeFrontier = head
	return result, nil
}
