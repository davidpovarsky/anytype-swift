package commitguard

import (
	"bytes"
	"context"

	"github.com/anyproto/any-sync-sdk/internal/managedintent"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
)

// A separate mode admits only an original structural envelope on a verified
// creation-v2 tree or a separately bound original source bootstrap. Neither the ordinary encrypted prepared mode nor either
// generic managed writer gains permission to append this grammar.
type managedStructuralPrepared struct {
	relation bool // set only by closed structural relation constructors
	asset bool // set only by the closed structural managed-asset constructors
	identity  managedintent.Binding
	source    *managedSourceStructuralPrepared
	dataset   string
	timestamp int64
	payload   []byte
}

// InspectManagedStructuralCreationRoot uses the ORIGINAL canonical metadata
// parser and complete root verifier. Its return value is comparison DATA, not
// write authority. A root without v2 metadata, a derived source root, or another
// plaintext class cannot enter this mode. The original root creator can differ
// from a currently authorized Space writer; actual current ACL remains the
// writer authority, as in the original managed creation/document services.
func InspectManagedStructuralCreationRoot(raw *treechangeproto.RawTreeChangeWithId) (managedintent.Binding, error) {
	var empty managedintent.Binding
	if raw == nil || len(raw.RawChange) == 0 || len(raw.RawChange) > 1<<20 {
		return empty, ErrNativeCommitGuard
	}
	change, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), raw).Unmarshall(raw, true)
	if err != nil || change == nil || change.Identity == nil || change.IsDerived {
		return empty, ErrNativeCommitGuard
	}
	root, err := objecttree.UnmarshallRoot(raw)
	if err != nil || root == nil || root.ChangeType != ManagedDocumentChangeType ||
		root.IsDerived || root.ParentId != "" || root.SpaceId == "" {
		return empty, ErrNativeCommitGuard
	}
	metadata, err := managedintent.ReadMetadata(root.ChangePayload)
	if err != nil {
		return empty, err
	}
	identity := managedintent.Binding{AccountID: change.Identity.Account(), SpaceID: root.SpaceId,
		LogicalID: metadata.LogicalID, Fingerprint: metadata.Fingerprint}
	if _, err = managedintent.VerifyRoot(raw, identity); err != nil {
		return empty, err
	}
	return identity, nil
}

func managedStructuralPayloadLimit(dataset string) int {
	switch dataset {
	case migrationintent.StructuralActivationDataset:
		return migrationintent.StructuralActivationPayloadBytes
	case structural.EditorEpochNativeDataType:
		return 64 << 10
	case structural.EditorLifecycleNativeDataType, structural.TorahQuoteNativeDataType:
		return migrationintent.StructuralEditorGroupPayloadBytes
	default:
		return 0
	}
}

func managedStructuralEnvelope(header *treechangeproto.RawTreeChangeWithId, author crypto.PubKey,
	raw *treechangeproto.RawTreeChangeWithId, expected managedStructuralPrepared) (*objecttree.Change, error) {
	limit := managedStructuralPayloadLimit(expected.dataset)
	if expected.relation {
		if expected.asset || expected.dataset != "objects" { return nil, ErrNativeCommitGuard }
		limit = migrationintent.StructuralEditorGroupPayloadBytes
	}
	if expected.asset {
		if expected.dataset != ManagedAssetDataset { return nil, ErrNativeCommitGuard }
		limit = migrationintent.StructuralEditorGroupPayloadBytes
	}
	if header == nil || author == nil || raw == nil || raw.Id == "" || raw.Id == header.Id ||
		len(raw.RawChange) == 0 || len(raw.RawChange) > 1<<20 || limit == 0 ||
		len(expected.payload) == 0 || len(expected.payload) > limit || expected.timestamp <= 0 {
		return nil, ErrNativeCommitGuard
	}
	if expected.source != nil {
		identity, err := managedsource.VerifyRoot(header)
		if err != nil || identity != expected.source.identity ||
			expected.identity != (managedintent.Binding{}) || author.Account() != identity.Scope.AccountID {
			return nil, ErrNativeCommitGuard
		}
	} else {
		identity, err := InspectManagedStructuralCreationRoot(header)
		if err != nil || identity != expected.identity {
			return nil, ErrNativeCommitGuard
		}
	}
	change, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), header).Unmarshall(raw, true)
	if err != nil {
		return nil, err
	}
	if change == nil || change.Id != raw.Id || change.Identity == nil ||
		!change.Identity.Equals(author) || change.IsDerived || change.IsSnapshot ||
		change.ReadKeyId != "" || change.SnapshotId != header.Id ||
		change.DataType != expected.dataset || change.Timestamp != expected.timestamp ||
		len(change.PreviousIds) == 0 || len(change.PreviousIds) > 32 ||
		!bytes.Equal(change.Data, expected.payload) {
		return nil, ErrNativeCommitGuard
	}
	seen := make(map[string]bool, len(change.PreviousIds))
	for _, parent := range change.PreviousIds {
		if parent == "" || parent == change.Id || seen[parent] {
			return nil, ErrNativeCommitGuard
		}
		seen[parent] = true
	}
	return change, nil
}

// CheckManagedStructuralPayload authenticates the exact journal-owned bytes.
// The Object owns their original canonical grammar/whole-group validation.
// A committed historical envelope can have an old ACL head, but its local
// status call still requires the actual current writer permission.
func CheckManagedStructuralPayload(ctx context.Context, tree objecttree.ObjectTree, author crypto.PubKey,
	raw *treechangeproto.RawTreeChangeWithId, payload []byte, dataset string, timestamp int64) error {
	storage, err := boundNativeCommitStorage(tree)
	if ctx == nil || err != nil || author == nil {
		return ErrNativeCommitGuard
	}
	identity, err := InspectManagedStructuralCreationRoot(storage.header)
	if err != nil {
		return err
	}
	if _, err = managedStructuralEnvelope(storage.header, author, raw,
		managedStructuralPrepared{identity: identity, dataset: dataset, timestamp: timestamp, payload: payload}); err != nil {
		return err
	}
	storage.acl.RLock()
	defer storage.acl.RUnlock()
	if err = ctx.Err(); err != nil {
		return err
	}
	if !storage.acl.AclState().Permissions(author).CanWrite() {
		return list.ErrInsufficientPermissions
	}
	return nil
}

// ManagedStructuralPreparedContext reuses the one-use original prepared raw
// append and its deferred updater. The caller holds the native tree lock and
// has checkpointed the original complete signed envelope in the SAME native
// migration journal. No caller-set plaintext policy or authority callback is
// accepted. Source-v1 remains unavailable in this creation-v2 foundation.
func ManagedStructuralPreparedContext(ctx context.Context, tree objecttree.ObjectTree, author crypto.PubKey,
	raw *treechangeproto.RawTreeChangeWithId, payload []byte, dataset string, timestamp int64) (context.Context, *Guard, error) {
	if err := CheckManagedStructuralPayload(ctx, tree, author, raw, payload, dataset, timestamp); err != nil {
		return nil, nil, err
	}
	appendCtx, guard, err := Context(ctx, tree, author)
	if err != nil {
		return nil, nil, err
	}
	identity, err := InspectManagedStructuralCreationRoot(guard.storage.header)
	if err != nil {
		return nil, nil, err
	}
	expected := managedStructuralPrepared{identity: identity, dataset: dataset,
		timestamp: timestamp, payload: bytes.Clone(payload)}
	change, err := managedStructuralEnvelope(guard.storage.header, author, raw, expected)
	if err != nil {
		return nil, nil, err
	}
	if !sameHeads(change.PreviousIds, tree.Heads()) {
		return nil, nil, ErrNativeCommitGuard
	}
	guard.storage.acl.RLock()
	head := guard.storage.acl.Head()
	current := head != nil && change.AclHeadId == head.Id && guard.storage.acl.AclState().Permissions(author).CanWrite()
	guard.storage.acl.RUnlock()
	if !current {
		return nil, nil, ErrNativeACLChanged
	}
	if err = CheckCurrentWrite(ctx, tree, author); err != nil {
		return nil, nil, err
	}
	guard.preparedRaw = &treechangeproto.RawTreeChangeWithId{Id: raw.Id, RawChange: bytes.Clone(raw.RawChange)}
	guard.managedStructural = &expected
	return appendCtx, guard, nil
}
