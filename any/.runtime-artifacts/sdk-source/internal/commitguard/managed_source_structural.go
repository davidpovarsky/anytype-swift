package commitguard

import (
	"bytes"
	"context"
	"errors"
	"slices"

	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
)

// These bounds belong only to the narrow structural prepared route. They do
// not replace ordinary source full/streaming read or managed asset limits.
const managedSourceStructuralMaximumNodes = 2048
const managedSourceStructuralMaximumRawBytes = 1 << 20
const managedSourceStructuralMaximumTotalBytes = 8 << 20

// The actual Store supplies these values from its signing key, app.NetworkId
// and Space. No field is obtained from a caller's document DTO or root metadata.
type managedSourceNativeScope struct {
	accountID, networkID, spaceID string
}

// ManagedSourceBoundBuilder preserves the original native builder/validator.
// The separate private binding is required only for source structural writes;
// an ordinary Builder on a plausible derived source root cannot grant it.
func ManagedSourceBoundBuilder(validate func(*objecttree.Change, list.AclList) error,
	accountID, networkID, spaceID string) objecttree.BuildObjectTreeFunc {
	scope := managedSourceNativeScope{accountID: accountID, networkID: networkID, spaceID: spaceID}
	return func(storage objecttree.Storage, acl list.AclList) (objecttree.ObjectTree, error) {
		if storage == nil || acl == nil || scope.accountID == "" || scope.networkID == "" || scope.spaceID == "" {
			return nil, ErrNativeCommitGuard
		}
		root, err := storage.Root(context.Background())
		if err != nil {
			return nil, err
		}
		identity, err := managedsource.VerifyRoot(root.RawTreeChangeWithId())
		if err != nil || !scope.matches(identity) {
			return nil, errors.Join(ErrNativeCommitGuard, err)
		}
		tree, err := Builder(validate)(storage, acl)
		if err != nil {
			return nil, err
		}
		// Builder returns this original concrete wrapper. Install the owned
		// scope before the Store exposes the tree or starts Object replay.
		bound := tree.(*nativeCommitTree)
		bound.storage.managedSourceScope = &scope
		return tree, nil
	}
}

func (scope *managedSourceNativeScope) matches(identity managedsource.Identity) bool {
	return scope != nil && scope.accountID == identity.Scope.AccountID &&
		scope.networkID == identity.Scope.NetworkID && scope.spaceID == identity.Scope.SpaceID
}

// ManagedSourceStructuralWitness is owned comparison DATA from the original
// complete source capture. Neither these bytes nor a matching derived root
// carry authority: the bound guard independently authenticates and joins them
// to its actual native storage, complete attached ancestry, scope and ACL.
type ManagedSourceStructuralWitness struct {
	Bootstrap, Projection *treechangeproto.RawTreeChangeWithId
	NativeFrontier        []string
}

type managedSourceStructuralPrepared struct {
	identity                    managedsource.Identity
	bootstrap, projection       *treechangeproto.RawTreeChangeWithId
	frontier                    []string
	bootstrapACL, projectionACL string
	nativeCount, rawBytes       int
}

func ownedManagedSourceRaw(raw *treechangeproto.RawTreeChangeWithId) *treechangeproto.RawTreeChangeWithId {
	return &treechangeproto.RawTreeChangeWithId{Id: raw.Id, RawChange: bytes.Clone(raw.RawChange)}
}

func sourceStructuralFrontier(heads []string) ([]string, error) {
	if len(heads) == 0 || len(heads) > 32 {
		return nil, ErrNativeCommitGuard
	}
	result := slices.Clone(heads)
	slices.Sort(result)
	for i, id := range result {
		if id == "" || (i > 0 && id == result[i-1]) {
			return nil, ErrNativeCommitGuard
		}
	}
	return result, nil
}

func checkManagedSourceStructuralWitness(ctx context.Context,tree objecttree.ObjectTree,
    author crypto.PubKey,witness ManagedSourceStructuralWitness) (*managedSourceStructuralPrepared,error) {
    return checkManagedSourceStructuralWitnessForAccess(ctx,tree,author,witness,managedSourceStructuralWriter)
}

func checkManagedSourceStructuralWitnessForAccess(ctx context.Context,tree objecttree.ObjectTree,
    author crypto.PubKey,witness ManagedSourceStructuralWitness,access managedSourceStructuralAccess) (*managedSourceStructuralPrepared,error) {
	storage, err := boundNativeCommitStorage(tree)
	if ctx == nil || err != nil || author == nil || storage.managedSourceScope == nil ||
		witness.Bootstrap == nil || witness.Projection == nil ||
		len(witness.Bootstrap.RawChange) > managedSourceStructuralMaximumRawBytes ||
		len(witness.Projection.RawChange) > managedSourceStructuralMaximumRawBytes {
		return nil, ErrNativeCommitGuard
	}
	if err = ctx.Err(); err != nil {
		return nil, err
	}
	// The original parser verifies both native signatures and the exact
	// bootstrap/projection record/trace/content pair. No codec is duplicated.
	bootstrap := ownedManagedSourceRaw(witness.Bootstrap)
	projection := ownedManagedSourceRaw(witness.Projection)
	evidence, err := managedsource.VerifyBootstrapPair(storage.header, bootstrap, projection)
	if err != nil || !storage.managedSourceScope.matches(evidence.Identity) ||
		author.Account() != evidence.Identity.Scope.AccountID || evidence.ObjectID != tree.Id() {
		return nil, errors.Join(ErrNativeCommitGuard, err)
	}
	frontier, err := sourceStructuralFrontier(witness.NativeFrontier)
	if err != nil || !sameHeads(frontier, tree.Heads()) {
		return nil, ErrNativeCommitGuard
	}
	storedHeads, err := storage.Heads(ctx)
	if err != nil || !sameHeads(frontier, storedHeads) {
		return nil, errors.Join(ErrNativeCommitGuard, err)
	}
	nativeCount := tree.Len()
	if nativeCount < 3 || nativeCount > managedSourceStructuralMaximumNodes {
		return nil, ErrNativeCommitGuard
	}
	root, err := storage.Root(ctx)
	if err != nil || root.Id != tree.Id() || !bytes.Equal(root.RawChange, storage.header.RawChange) {
		return nil, errors.Join(ErrNativeCommitGuard, err)
	}
	storage.acl.RLock()
	aclHead := storage.acl.Head()
	if aclHead == nil || !access.permits(storage.acl.AclState().Permissions(author)) {
		storage.acl.RUnlock()
		return nil, list.ErrInsufficientPermissions
	}
	aclHeadID := aclHead.Id
	storage.acl.RUnlock()

	result := &managedSourceStructuralPrepared{identity: evidence.Identity,
		bootstrap: bootstrap, projection: projection,
		frontier: frontier}
	seen := map[string]bool{tree.Id(): true}
	queue := slices.Clone(frontier)
	total := len(storage.header.RawChange)
	for len(queue) != 0 {
		if err = ctx.Err(); err != nil {
			return nil, err
		}
		id := queue[len(queue)-1]
		queue = queue[:len(queue)-1]
		if seen[id] {
			continue
		}
		if len(seen) >= nativeCount || len(seen) >= managedSourceStructuralMaximumNodes {
			return nil, ErrNativeCommitGuard
		}
		stored, readErr := storage.Get(ctx, id)
		if readErr != nil || stored.Id != id || stored.OrderId == "" || len(stored.RawChange) == 0 ||
			len(stored.RawChange) > managedSourceStructuralMaximumRawBytes {
			return nil, errors.Join(ErrNativeCommitGuard, readErr)
		}
		total += len(stored.RawChange)
		if total > managedSourceStructuralMaximumTotalBytes {
			return nil, ErrNativeCommitGuard
		}
		identity, full, readErr := managedsource.VerifyEnvelope(storage.header, stored.RawTreeChangeWithId())
		if readErr != nil || identity != evidence.Identity || full == nil ||
			!sameHeads(full.PreviousIds, stored.PrevIds) {
			return nil, errors.Join(ErrNativeCommitGuard, readErr)
		}
		attached, readErr := tree.GetChange(id)
		if readErr != nil || !managedModeEnvelopeMatches(full, attached) {
			return nil, errors.Join(ErrNativeCommitGuard, readErr)
		}
		storage.acl.RLock()
		permission, aclErr := storage.acl.AclState().PermissionsAtRecord(full.AclHeadId, full.Identity)
		storage.acl.RUnlock()
		if aclErr != nil || !permission.CanWrite() {
			return nil, errors.Join(ErrNativeCommitGuard, aclErr)
		}
		if id == result.bootstrap.Id {
			if !bytes.Equal(stored.RawChange, result.bootstrap.RawChange) {
				return nil, ErrNativeCommitGuard
			}
			result.bootstrapACL = full.AclHeadId
		}
		if id == result.projection.Id {
			if !bytes.Equal(stored.RawChange, result.projection.RawChange) {
				return nil, ErrNativeCommitGuard
			}
			result.projectionACL = full.AclHeadId
		}
		seen[id] = true
		queue = append(queue, full.PreviousIds...)
	}
	if len(seen) != nativeCount || tree.Len() != nativeCount ||
		result.bootstrapACL == "" || result.projectionACL == "" {
		return nil, ErrNativeCommitGuard
	}
	result.nativeCount, result.rawBytes = nativeCount, total
	storedHeads, err = storage.Heads(ctx)
	if err != nil || !sameHeads(frontier, storedHeads) || !sameHeads(frontier, tree.Heads()) {
		return nil, errors.Join(ErrNativeCommitGuard, err)
	}
	storage.acl.RLock()
	defer storage.acl.RUnlock()
	if err = ctx.Err(); err != nil {
		return nil, err
	}
	if !access.permits(storage.acl.AclState().Permissions(author)) {
		return nil, list.ErrInsufficientPermissions
	}
	if storage.acl.Head() == nil || storage.acl.Head().Id != aclHeadID {
		return nil, ErrNativeACLChanged
	}
	return result, nil
}

// CheckManagedSourceStructuralWitness does not append, reserve or issue a
// reusable capability. The original Object holds its native tree lock and
// performs complete source parsing before this independent native join.
func CheckManagedSourceStructuralWitness(ctx context.Context, tree objecttree.ObjectTree,
	author crypto.PubKey, witness ManagedSourceStructuralWitness) error {
	_, err := checkManagedSourceStructuralWitness(ctx, tree, author, witness)
	return err
}

func CheckManagedSourceStructuralPayload(ctx context.Context, tree objecttree.ObjectTree, author crypto.PubKey,
	witness ManagedSourceStructuralWitness, raw *treechangeproto.RawTreeChangeWithId,
	payload []byte, dataset string, timestamp int64) error {
	return checkManagedSourceStructuralPayload(ctx,tree,author,witness,raw,payload,dataset,timestamp,false)
}
func checkManagedSourceStructuralPayload(ctx context.Context, tree objecttree.ObjectTree, author crypto.PubKey, witness ManagedSourceStructuralWitness, raw *treechangeproto.RawTreeChangeWithId, payload []byte, dataset string, timestamp int64, asset bool) error {
	source, err := checkManagedSourceStructuralWitness(ctx, tree, author, witness)
	if err != nil {
		return err
	}
	_, err = managedStructuralEnvelope(tree.Header(), author, raw,
		managedStructuralPrepared{asset:asset, source: source, dataset: dataset, timestamp: timestamp, payload: payload})
	if err != nil {
		return err
	}
	return CheckCurrentWrite(ctx, tree, author)
}

func ManagedSourceStructuralPreparedContext(ctx context.Context, tree objecttree.ObjectTree, author crypto.PubKey,
	witness ManagedSourceStructuralWitness, raw *treechangeproto.RawTreeChangeWithId,
	payload []byte, dataset string, timestamp int64) (context.Context, *Guard, error) {
	return managedSourceStructuralPreparedContext(ctx,tree,author,witness,raw,payload,dataset,timestamp,false)
}
func managedSourceStructuralPreparedContext(ctx context.Context, tree objecttree.ObjectTree, author crypto.PubKey, witness ManagedSourceStructuralWitness, raw *treechangeproto.RawTreeChangeWithId, payload []byte, dataset string, timestamp int64, asset bool) (context.Context,*Guard,error) {
	source, err := checkManagedSourceStructuralWitness(ctx, tree, author, witness)
	if err != nil {
		return nil, nil, err
	}
	expected := managedStructuralPrepared{asset:asset, source: source, dataset: dataset,
		timestamp: timestamp, payload: bytes.Clone(payload)}
	change, err := managedStructuralEnvelope(tree.Header(), author, raw, expected)
	if err != nil || !sameHeads(change.PreviousIds, source.frontier) {
		return nil, nil, errors.Join(ErrNativeCommitGuard, err)
	}
	if err = source.checkAppendCapacity(len(raw.RawChange)); err != nil {
		return nil, nil, err
	}
	appendCtx, guard, err := Context(ctx, tree, author)
	if err != nil {
		return nil, nil, err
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
	guard.preparedRaw = ownedManagedSourceRaw(raw)
	guard.managedStructural = &expected
	return appendCtx, guard, nil
}

// The complete proof was captured before the final ACL lock. The original
// tree mutex remains held; recheck immutable stored pair bytes and the exact
// native frontier immediately before entering the original AddAll ACL fence.
func (s *nativeCommitStorage) recheckManagedSourceStructural(ctx context.Context, author crypto.PubKey,
	change *objecttree.Change, proof *managedSourceStructuralPrepared, candidateRawBytes int) error {
	if proof == nil || change == nil || author == nil || !s.managedSourceScope.matches(proof.identity) ||
		author.Account() != proof.identity.Scope.AccountID || !sameHeads(change.PreviousIds, proof.frontier) {
		return ErrNativeCommitGuard
	}
	if err := ctx.Err(); err != nil {
		return err
	}
	if err := proof.checkAppendCapacity(candidateRawBytes); err != nil {
		return err
	}
	identity, err := managedsource.VerifyRoot(s.header)
	if err != nil || identity != proof.identity {
		return errors.Join(ErrNativeCommitGuard, err)
	}
	heads, err := s.Storage.Heads(ctx)
	if err != nil || !sameHeads(heads, proof.frontier) {
		return errors.Join(ErrNativeCommitGuard, err)
	}
	for _, raw := range []*treechangeproto.RawTreeChangeWithId{proof.bootstrap, proof.projection} {
		stored, err := s.Storage.Get(ctx, raw.Id)
		if err != nil || stored.Id != raw.Id || !bytes.Equal(stored.RawChange, raw.RawChange) {
			return errors.Join(ErrNativeCommitGuard, err)
		}
	}
	return nil
}

// Read/status verification can inspect a graph exactly at its bound. A NEW
// signed append must leave the next complete native proof within that same
// bound; the original structural group node limit is larger than source-v1's.
func (proof *managedSourceStructuralPrepared) checkAppendCapacity(candidateRawBytes int) error {
	if proof == nil || proof.nativeCount < 3 || proof.nativeCount >= managedSourceStructuralMaximumNodes ||
		proof.rawBytes <= 0 || proof.rawBytes > managedSourceStructuralMaximumTotalBytes ||
		candidateRawBytes <= 0 || candidateRawBytes > managedSourceStructuralMaximumRawBytes ||
		candidateRawBytes > managedSourceStructuralMaximumTotalBytes-proof.rawBytes {
		return errors.Join(ErrNativeCommitGuard, managedsource.ErrHistoryCapacity)
	}
	return nil
}

// Called only under the SAME original final ACL RLock, immediately before
// AddAll. Historical bootstrap permission cannot be supplied by a caller.
func (proof *managedSourceStructuralPrepared) checkHistoricalACLLocked(acl list.AclList, author crypto.PubKey) error {
	for _, id := range []string{proof.bootstrapACL, proof.projectionACL} {
		permission, err := acl.AclState().PermissionsAtRecord(id, author)
		if err != nil || !permission.CanWrite() {
			return errors.Join(ErrNativeCommitGuard, err)
		}
	}
	return nil
}
