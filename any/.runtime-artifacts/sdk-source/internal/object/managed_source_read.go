package object

import (
	"bytes"
	"context"
	"errors"
	"slices"
	"strings"

	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
)

// This is a separate bound on retained verification metadata, not a larger
// operation journal or a larger per-entry codec. Asset bodies are verified one
// at a time and released; only requested asset fingerprints are retained.
const managedSourceReadMetadataLimit = 32 << 20

type sourceReadSummary struct {
	bytes                 int
	operations, bases     map[string]string
	starts, matched       map[string]string
	bootstrap             *ManagedSourceCommit
	bootstrapClaim, title string
}

func (s *sourceReadSummary) reserve(charge int) error {
	if charge < 0 || charge > managedSourceReadMetadataLimit-s.bytes {
		return managedsource.ErrReadCapacity
	}
	s.bytes += charge
	return nil
}

func (s *sourceReadSummary) remember(table map[string]string, key, value string, collision error) error {
	if old, exists := table[key]; exists {
		if old != value {
			return collision
		}
		return nil
	}
	charge := len(key) + len(value) + 256
	if err := s.reserve(charge); err != nil {
		return err
	}
	table[key] = value
	return nil
}

// CaptureManagedSourceForRead is explicitly for current readers. The original
// CaptureManagedSource and every importer/journal/adoption/recovery/write path
// retain their current-writer admission. Only the specific history-capacity
// error permits the same complete streaming identity proof, never an ACK.
func (o *Object) CaptureManagedSourceForRead(ctx context.Context, expected managedsource.Identity) (ManagedSourceSnapshot, error) {
	if o == nil || o.tree == nil {
		return ManagedSourceSnapshot{}, ErrTreeNotSet
	}
	o.tree.Lock()
	defer o.tree.Unlock()
	return o.captureManagedSourceForCurrentReaderLocked(ctx, expected, nil)
}

// This helper owns one initial/final signed ACL-head comparison ACROSS the
// full-to-stream handoff. It shares the existing parsers, byte/node limits,
// bootstrap/collision proof and complete per-target asset divergence checks.
// No current reader role can enter the unchanged source write witness.
func (o *Object) captureManagedSourceForCurrentReaderLocked(ctx context.Context, expected managedsource.Identity,
	wanted map[string]bool) (ManagedSourceSnapshot, error) {
	if ctx == nil || o == nil || o.tree == nil || o.signKey == nil {
		return ManagedSourceSnapshot{}, managedsource.ErrScope
	}
	if err := o.GuardReadyLocked(ctx); err != nil {
		return ManagedSourceSnapshot{}, err
	}
	aclHead, err := o.structuralSourceReaderFenceLocked(ctx, o.tree, "")
	if err != nil {
		return ManagedSourceSnapshot{}, err
	}
	result, err := o.captureManagedSourceAtTreeForReadLocked(ctx, o.tree, expected)
	if errors.Is(err, managedsource.ErrHistoryCapacity) {
		result, err = o.streamManagedSourceCurrentReaderLocked(ctx, expected, wanted)
	}
	if err != nil {
		return ManagedSourceSnapshot{}, err
	}
	if _, err = o.structuralSourceReaderFenceLocked(ctx, o.tree, aclHead); err != nil {
		return ManagedSourceSnapshot{}, err
	}
	return result, nil
}

// sourceReadEntryLocked verifies a single original native storage record and
// its actual stored parents. It does not trust the materialized CRDT row or a
// metadata claim as signature evidence. The source class forbids snapshots, so
// the original root and all attached ancestors remain available.
func (o *Object) sourceReadEntryLocked(ctx context.Context, identity managedsource.Identity,
	stored objecttree.StorageChange, acl list.AclList) (*managedSourceHistoryEntry, error) {
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	if stored.Id == "" || stored.OrderId == "" || stored.Id == o.tree.Id() {
		return nil, managedsource.ErrCorrupt
	}
	attached, err := o.tree.GetChange(stored.Id)
	if err != nil || attached == nil {
		return nil, managedsource.ErrUnknown
	}
	_, full, err := managedsource.VerifyEnvelope(o.tree.Header(), stored.RawTreeChangeWithId())
	if err != nil || !sameStructuralEnvelope(full, attached) || !slices.Equal(full.PreviousIds, stored.PrevIds) {
		return nil, managedsource.ErrCorrupt
	}
	acl.RLock()
	permissions, aclErr := acl.AclState().PermissionsAtRecord(full.AclHeadId, full.Identity)
	acl.RUnlock()
	if aclErr != nil || !permissions.CanWrite() {
		return nil, managedsource.ErrCorrupt
	}
	// Parent existence is checked independently of iterator completion. A
	// truncated storage stream must not become an identity-only success.
	order := strings.Clone(stored.OrderId)
	for _, parentID := range full.PreviousIds {
		parent, readErr := o.tree.Storage().Get(ctx, parentID)
		if readErr != nil || parent.Id != parentID || parent.OrderId == "" || parent.OrderId >= order {
			return nil, managedsource.ErrUnknown
		}
		if parentID == o.tree.Id() {
			if !bytes.Equal(parent.RawChange, o.tree.Header().RawChange) {
				return nil, managedsource.ErrCorrupt
			}
			continue
		}
		actual, readErr := o.tree.GetChange(parentID)
		if readErr != nil || actual == nil {
			return nil, managedsource.ErrUnknown
		}
		_, parentFull, readErr := managedsource.VerifyEnvelope(o.tree.Header(), parent.RawTreeChangeWithId())
		if readErr != nil || !sameStructuralEnvelope(parentFull, actual) ||
			!slices.Equal(parentFull.PreviousIds, parent.PrevIds) {
			return nil, managedsource.ErrCorrupt
		}
	}
	// The same original bounded asset codec permits the genuine4MiB binary
	// tier. Its decoded length is checked before any codec allocation.
	if _, err = managedSourcePayloadCharge(full.Data, full.DataType); err != nil {
		return nil, err
	}
	if managedsource.StructuralEnvelopeType(full.DataType) {
		proof, proofErr := InspectManagedStructuralPayload(identity.Scope.SpaceID, o.tree.Id(), full)
		if proofErr != nil {
			return nil, errors.Join(managedsource.ErrCorrupt, proofErr)
		}
		proof.Group = nil
		return &managedSourceHistoryEntry{full: full, version: crdt.VersionId(order), structural: &proof}, nil
	}
	decoded, _, err := decodeManagedSourcePayload(bytes.Clone(full.Data), full.DataType)
	if err != nil {
		return nil, err
	}
	trace, err := sourceTraceFields(decoded.TraceIds)
	if err != nil {
		return nil, err
	}
	entry := &managedSourceHistoryEntry{trace: trace, full: full, change: decoded, version: crdt.VersionId(order)}
	if trace == nil {
		return entry, nil
	}
	if trace["scope"] != identity.Digest {
		return nil, managedsource.ErrCorrupt
	}
	if _, err = sourceEntryValue(entry, o.tree.Id(), identity.ProjectionID); err != nil {
		return nil, err
	}
	if trace["stage"] == "bootstrap" &&
		(trace["previous"] != "none" || !slices.Equal(full.PreviousIds, []string{o.tree.Id()})) {
		return nil, managedsource.ErrCorrupt
	}
	if trace["stage"] == "title" {
		prior, revisionErr := managedsource.Revision(identity, o.tree.Id(), full.PreviousIds)
		if revisionErr != nil || prior != trace["previous"] {
			return nil, managedsource.ErrCorrupt
		}
	}
	return entry, nil
}

func (o *Object) sourceReadPairLocked(ctx context.Context, identity managedsource.Identity,
	entry *managedSourceHistoryEntry, acl list.AclList) (ManagedSourceCommit, string, error) {
	var zero ManagedSourceCommit
	stage := entry.trace["stage"]
	if (stage != "projection" && stage != "update") || len(entry.full.PreviousIds) != 1 {
		return zero, "", managedsource.ErrCorrupt
	}
	parentID := entry.full.PreviousIds[0]
	stored, err := o.tree.Storage().Get(ctx, parentID)
	if err != nil {
		return zero, "", managedsource.ErrUnknown
	}
	stored.RawChange = bytes.Clone(stored.RawChange)
	parent, err := o.sourceReadEntryLocked(ctx, identity, stored, acl)
	if err != nil {
		return zero, "", err
	}
	required := "bootstrap"
	if stage == "update" {
		required = "title"
	}
	if parent.trace["stage"] != required {
		return zero, "", managedsource.ErrCorrupt
	}
	for _, key := range []string{"scope", "operation", "input", "content", "source", "payload", "previous"} {
		if parent.trace[key] != entry.trace[key] {
			return zero, "", managedsource.ErrCorrupt
		}
	}
	title, err := sourceEntryValue(parent, o.tree.Id(), identity.ProjectionID)
	if err != nil {
		return zero, "", err
	}
	text, err := sourceEntryValue(entry, o.tree.Id(), identity.ProjectionID)
	if err != nil {
		return zero, "", err
	}
	content := managedsource.Hash(managedsource.Contract+"/content", identity.Digest, entry.trace["source"], title, text)
	if content != entry.trace["content"] {
		return zero, "", managedsource.ErrCorrupt
	}
	return ManagedSourceCommit{OperationDigest: entry.trace["operation"], Fingerprint: entry.trace["input"],
		ContentFingerprint: content, SourceHash: entry.trace["source"], PayloadHash: entry.trace["payload"],
		Previous: entry.trace["previous"], Title: strings.Clone(title), Text: strings.Clone(text),
		ChangeID: entry.full.Id, Stage: stage, Version: entry.version}, parentID, nil
}

// streamManagedSourceReadLocked is read-only and called only with the original
// tree locked. It visits the entire actual native DAG, retaining bounded hash
// summaries rather than all decoded bodies. A match never ends the scan: later
// signed conflicting source or requested-asset claims must still be rejected.
func (o *Object) streamManagedSourceReadLocked(ctx context.Context, expected managedsource.Identity,
	wanted map[string]bool) (ManagedSourceSnapshot, error) {
	return o.streamManagedSourceForAccessLocked(ctx, expected, wanted, managedSourceCaptureWriter)
}

// Only genuine source mode, inspection and asset-reader callers select this
// explicit entry. The old stream entry remains writer-only for all its callers.
func (o *Object) streamManagedSourceCurrentReaderLocked(ctx context.Context, expected managedsource.Identity,
	wanted map[string]bool) (ManagedSourceSnapshot, error) {
	return o.streamManagedSourceForAccessLocked(ctx, expected, wanted, managedSourceCaptureReader)
}

func (o *Object) streamManagedSourceForAccessLocked(ctx context.Context, expected managedsource.Identity,
	wanted map[string]bool, access managedSourceCaptureAccess) (ManagedSourceSnapshot, error) {
	result := ManagedSourceSnapshot{IdentityOnly: true, AssetProofs: map[string]string{}}
	if ctx == nil || o == nil || o.tree == nil {
		return result, managedsource.ErrScope
	}
	if len(wanted) > space.ManagedAssetMaximumPage {
		return result, managedsource.ErrInvalid
	}
	for id := range wanted {
		if !space.ValidManagedAssetID(id) {
			return result, managedsource.ErrInvalid
		}
	}
	if err := o.GuardReadyLocked(ctx); err != nil {
		return result, err
	}
	identity, err := managedsource.VerifyRoot(o.tree.Header())
	if err != nil || identity != expected || identity.Scope.SpaceID != o.spaceId ||
		o.signKey == nil || identity.Scope.AccountID != o.signKey.GetPublic().Account() {
		return result, managedsource.ErrScope
	}
	if err = access.check(ctx, o.tree, o.signKey.GetPublic()); err != nil {
		return result, err
	}
	acl := o.tree.AclList()
	if acl == nil {
		return result, managedsource.ErrCorrupt
	}
	acl.RLock()
	if acl.Head() == nil || acl.AclState() == nil {
		acl.RUnlock()
		return result, managedsource.ErrCorrupt
	}
	if !access.permits(acl.AclState().Permissions(o.signKey.GetPublic())) {
		acl.RUnlock()
		return result, list.ErrInsufficientPermissions
	}
	aclHead := acl.Head().Id
	acl.RUnlock()
	result.Identity, result.ObjectID = identity, o.tree.Id()
	result.Heads = append([]string(nil), o.tree.Heads()...)
	result.Revision, err = managedsource.Revision(identity, result.ObjectID, result.Heads)
	if err != nil {
		return result, err
	}
	initialHeads, err := o.tree.Storage().Heads(ctx)
	if err != nil || !structuralHistorySameSet(initialHeads, result.Heads) {
		return result, managedsource.ErrUnknown
	}
	nativeCount := o.tree.Len() // includes root; this class forbids pruning snapshots.
	if nativeCount < 1 {
		return result, managedsource.ErrUnknown
	}
	headsSeen := map[string]bool{}
	for _, head := range result.Heads {
		headsSeen[head] = false
	}
	summary := sourceReadSummary{operations: map[string]string{}, bases: map[string]string{},
		starts: map[string]string{}, matched: map[string]string{}}
	links := sourceStructuralLinks{ctx: ctx, identity: identity, objectID: o.tree.Id(),
		lookup: o.tree.GetChange, reserve: summary.reserve,
		coveredBootstrap: func(covered map[string]bool) (bool, error) {
			return o.sourceReadCoveredBootstrapLocked(ctx, identity, covered, acl)
		}}
	count, lastOrder := 0, ""
	err = o.tree.Storage().GetAfterOrder(ctx, "", func(ctx context.Context, stored objecttree.StorageChange) (bool, error) {
		if err := ctx.Err(); err != nil {
			return false, err
		}
		// Independent native count plus strictly increasing original order
		// prevents a repeated row from hiding a missing one.
		if count >= nativeCount || stored.OrderId == "" || stored.OrderId <= lastOrder {
			return false, managedsource.ErrCorrupt
		}
		lastOrder = strings.Clone(stored.OrderId)
		stored.RawChange = bytes.Clone(stored.RawChange)
		actual, readErr := o.tree.Storage().Get(ctx, stored.Id)
		if readErr != nil || actual.Id != stored.Id || actual.OrderId != stored.OrderId ||
			!bytes.Equal(actual.RawChange, stored.RawChange) || !slices.Equal(actual.PrevIds, stored.PrevIds) {
			return false, managedsource.ErrUnknown
		}
		count++
		if _, head := headsSeen[stored.Id]; head {
			headsSeen[stored.Id] = true
		}
		if stored.Id == o.tree.Id() {
			if !bytes.Equal(stored.RawChange, o.tree.Header().RawChange) {
				return false, managedsource.ErrCorrupt
			}
			return true, nil
		}
		entry, readErr := o.sourceReadEntryLocked(ctx, identity, stored, acl)
		if readErr != nil {
			return false, readErr
		}
		if entry.full.DataType == commitguard.ManagedAssetDataset {
			id, fingerprint, assetErr := managedSourceAssetChange(identity, result.ObjectID, entry.change)
			if assetErr != nil {
				return false, assetErr
			}
			if wanted[id] {
				if prior := result.AssetProofs[id]; prior != "" && prior != fingerprint {
					return false, managedsource.ErrConflict
				}
				result.AssetProofs[id] = fingerprint
			}
		}
		if err := links.observe(entry.full, entry.structural, entry.trace["stage"]); err != nil {
			return false, err
		}
		if entry.trace == nil {
			return true, nil
		}
		if err := summary.remember(summary.operations, entry.trace["operation"], entry.trace["input"], managedsource.ErrCollision); err != nil {
			return false, err
		}
		switch entry.trace["stage"] {
		case "bootstrap", "title":
			if err := summary.remember(summary.starts, entry.full.Id, entry.trace["operation"], managedsource.ErrCorrupt); err != nil {
				return false, err
			}
			if entry.trace["stage"] == "bootstrap" {
				title, valueErr := sourceEntryValue(entry, result.ObjectID, identity.ProjectionID)
				if valueErr != nil {
					return false, valueErr
				}
				if summary.bootstrapClaim != "" &&
					(summary.bootstrapClaim != entry.trace["content"] || summary.title != title) {
					return false, managedsource.ErrConflict
				}
				summary.bootstrapClaim, summary.title = entry.trace["content"], strings.Clone(title)
			}
		case "projection", "update":
			commit, parentID, pairErr := o.sourceReadPairLocked(ctx, identity, entry, acl)
			if pairErr != nil {
				return false, pairErr
			}
			if err := summary.remember(summary.matched, parentID, "matched", managedsource.ErrCorrupt); err != nil {
				return false, err
			}
			if err := summary.remember(summary.bases, commit.Previous, commit.ContentFingerprint, managedsource.ErrConflict); err != nil {
				return false, err
			}
			if commit.Stage == "projection" &&
				(summary.bootstrap == nil || commit.ChangeID < summary.bootstrap.ChangeID) {
				summary.bootstrap = &commit
			}
		}
		return true, nil
	})
	if err != nil {
		return result, err
	}
	if err = ctx.Err(); err != nil {
		return result, err
	}
	if count != nativeCount || o.tree.Len() != nativeCount || summary.bootstrap == nil {
		return result, managedsource.ErrUnknown
	}
	for _, present := range headsSeen {
		if !present {
			return result, managedsource.ErrUnknown
		}
	}
	for start := range summary.starts {
		if summary.matched[start] == "" {
			return result, managedsource.ErrUnknown
		}
	}
	if summary.bootstrap.ContentFingerprint != summary.bootstrapClaim || summary.bootstrap.Title != summary.title {
		return result, managedsource.ErrCorrupt
	}
	finalHeads, err := o.tree.Storage().Heads(ctx)
	if err != nil || !structuralHistorySameSet(finalHeads, result.Heads) ||
		!structuralHistorySameSet(o.tree.Heads(), result.Heads) {
		return result, managedsource.ErrUnknown
	}
	// No disk I/O is performed while holding the final ACL lock. A revoked
	// account or an ACL generation change during the stream refuses delivery.
	acl.RLock()
	defer acl.RUnlock()
	if err = ctx.Err(); err != nil {
		return result, err
	}
	if acl.Head() == nil || acl.AclState() == nil || !access.permits(acl.AclState().Permissions(o.signKey.GetPublic())) {
		return result, managedsource.ErrScope
	}
	if acl.Head().Id != aclHead {
		return result, commitguard.ErrNativeACLChanged
	}
	result.HasBootstrap = true
	result.HasStructuralControls, result.StructuralEpochCID = links.hasControl, links.epochID
	result.Commits = []ManagedSourceCommit{*summary.bootstrap}
	// No ObjectRow/Projection is supplied: callers cannot confuse this
	// immutable identity proof with a ready editable source projection.
	return result, nil
}
