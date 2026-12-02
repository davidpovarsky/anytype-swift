package object

import (
	"bytes"
	"context"
	"errors"
	"slices"
	"strings"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/anyencx"
	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
)

const (
	managedSourceProofLimit = 32 << 20
	managedSourceProofNodes = 2048
)

type ManagedSourceCommit struct {
	OperationDigest, Fingerprint, ContentFingerprint, SourceHash, PayloadHash, Previous string
	Title, Text, ChangeID, Stage                                                        string
	Version                                                                             crdt.VersionId
}
type managedSourceHistoryEntry struct {
	trace      map[string]string
	full       *objecttree.Change
	change     crdt.Change
	version    crdt.VersionId
	structural *ManagedStructuralPayloadProof
}
type ManagedSourceSnapshot struct {
	Identity              managedsource.Identity
	ObjectID, Revision    string
	Heads                 []string
	ObjectRow, Projection *anyenc.Value
	Commits               []ManagedSourceCommit
	HasBootstrap          bool
	IdentityOnly          bool
	// Typed native control observations, never editor projection authority.
	HasStructuralControls bool
	StructuralEpochCID    string
	ProofBytes            int
	PendingOperations     map[string]bool
	AssetProofs           map[string]string
	seen                  map[string]bool
	entries               map[string]*managedSourceHistoryEntry
}

func sourceTraceFields(traces []string) (map[string]string, error) {
	return managedsource.TraceFields(traces)
}
func sourceEntryValue(entry *managedSourceHistoryEntry, objectID, projectionID string) (string, error) {
	return managedsource.EntryValue(entry.change, entry.trace["stage"], objectID, projectionID)
}

func (o *Object) CaptureManagedSource(ctx context.Context, expected managedsource.Identity) (ManagedSourceSnapshot, error) {
	if o.tree == nil {
		return ManagedSourceSnapshot{}, ErrTreeNotSet
	}
	o.tree.Lock()
	defer o.tree.Unlock()
	if err := o.GuardReadyLocked(ctx); err != nil {
		return ManagedSourceSnapshot{}, err
	}
	return o.captureManagedSourceLocked(ctx, expected)
}
func (o *Object) captureManagedSourceLocked(ctx context.Context, expected managedsource.Identity) (ManagedSourceSnapshot, error) {
	return o.captureManagedSourceAtTreeLocked(ctx, o.tree, expected)
}

// The original constructor/replay may own the explicit tree before assigning
// o.tree. The caller holds that original tree lock; this pure history capture
// never repairs projection state or calls the structural editor fold.
func (o *Object) captureManagedSourceAtTreeLocked(ctx context.Context,tree objecttree.ObjectTree,
    expected managedsource.Identity) (ManagedSourceSnapshot,error) {
    return o.captureManagedSourceAtTreeForAccessLocked(ctx,tree,expected,managedSourceCaptureWriter)
}

// Structural readers, source inspection/mode and immutable asset readers use
// this explicit full proof. Importer, adoption, recovery and append stay writer.
func (o *Object) captureManagedSourceAtTreeForReadLocked(ctx context.Context,tree objecttree.ObjectTree,
    expected managedsource.Identity) (ManagedSourceSnapshot,error) {
    return o.captureManagedSourceAtTreeForAccessLocked(ctx,tree,expected,managedSourceCaptureReader)
}

func (o *Object) captureManagedSourceAtTreeForAccessLocked(ctx context.Context,tree objecttree.ObjectTree,
    expected managedsource.Identity,access managedSourceCaptureAccess) (ManagedSourceSnapshot,error) {
	result := ManagedSourceSnapshot{entries: map[string]*managedSourceHistoryEntry{}, PendingOperations: map[string]bool{}, AssetProofs: map[string]string{}}
	if !o.structuralReplayOwnsTreeLocked(tree) {
		return result, managedsource.ErrScope
	}
	if err := ctx.Err(); err != nil {
		return result, err
	}
	if o.closed {
		return result, ErrClosed
	}
	if o.deleted {
		return result, ErrDeleted
	}
	identity, err := managedsource.VerifyRoot(tree.Header())
	if err != nil || identity != expected || identity.Scope.SpaceID != o.spaceId || o.signKey == nil ||
		identity.Scope.AccountID != o.signKey.GetPublic().Account() {
		return result, managedsource.ErrScope
	}
	if err = access.check(ctx, tree, o.signKey.GetPublic()); err != nil {
		return result, err
	}
	result.Identity = identity
	result.ObjectID = tree.Id()
	result.Heads = append([]string(nil), tree.Heads()...)
	result.Revision, err = managedsource.Revision(identity, result.ObjectID, result.Heads)
	if err != nil {
		return result, err
	}
	storedHeads, err := tree.Storage().Heads(ctx)
	if err != nil || !structuralHistorySameSet(result.Heads, storedHeads) {
		return result, managedsource.ErrUnknown
	}
	acl := tree.AclList()
	if acl == nil {
		return result, managedsource.ErrCorrupt
	}
	acl.RLock()
	defer acl.RUnlock()
	if !access.permits(acl.AclState().Permissions(o.signKey.GetPublic())) {
		return result, managedsource.ErrScope
	}
	seen := map[string]bool{tree.Id(): true}
	queue := append([]string(nil), result.Heads...)
	total := len(tree.Header().RawChange)
	operationInputs := map[string]string{}
	var structuralOrder []sourceStructuralOrder
	structuralProofs := map[string]ManagedStructuralPayloadProof{}
	for len(queue) > 0 {
		if err = ctx.Err(); err != nil {
			return result, err
		}
		id := queue[len(queue)-1]
		queue = queue[:len(queue)-1]
		if seen[id] {
			continue
		}
		if len(seen) >= managedSourceProofNodes {
			return result, managedsource.ErrHistoryCapacity
		}
		attached, readErr := tree.GetChange(id)
		if readErr != nil || attached == nil {
			return result, managedsource.ErrUnknown
		}
		stored, readErr := tree.Storage().Get(ctx, id)
		if readErr != nil || stored.Id != id || stored.OrderId == "" {
			return result, managedsource.ErrUnknown
		}
		total += len(stored.RawChange)
		if total > managedSourceProofLimit {
			return result, managedsource.ErrHistoryCapacity
		}
		_, full, readErr := managedsource.VerifyEnvelope(tree.Header(), stored.RawTreeChangeWithId())
		if readErr != nil || !sameStructuralEnvelope(full, attached) || !slices.Equal(full.PreviousIds, stored.PrevIds) {
			return result, managedsource.ErrCorrupt
		}
		permissions, readErr := acl.AclState().PermissionsAtRecord(full.AclHeadId, full.Identity)
		if readErr != nil || !permissions.CanWrite() {
			return result, managedsource.ErrCorrupt
		}
		charge, chargeErr := managedSourcePayloadCharge(full.Data, full.DataType)
		if chargeErr != nil {
			return result, chargeErr
		}
		total += charge
		if total > managedSourceProofLimit {
			return result, managedsource.ErrHistoryCapacity
		}
		structuralOrder = append(structuralOrder, sourceStructuralOrder{id: id, order: strings.Clone(stored.OrderId)})
		if managedsource.StructuralEnvelopeType(full.DataType) {
			proof, proofErr := InspectManagedStructuralPayload(identity.Scope.SpaceID, tree.Id(), full)
			if proofErr != nil {
				return result, errors.Join(managedsource.ErrCorrupt, proofErr)
			}
			// Group semantics remain in the original editor; retain only linkage.
			proof.Group = nil
			structuralProofs[id] = proof
			seen[id] = true
			queue = append(queue, full.PreviousIds...)
			continue
		}
		decoded, _, readErr := decodeManagedSourcePayload(bytes.Clone(full.Data), full.DataType)
		if readErr != nil {
			return result, readErr
		}
		if full.DataType == commitguard.ManagedAssetDataset {
			assetID, fingerprint, assetErr := managedSourceAssetChange(identity, tree.Id(), decoded)
			if assetErr != nil {
				return result, assetErr
			}
			if previous := result.AssetProofs[assetID]; previous != "" && previous != fingerprint {
				return result, managedsource.ErrConflict
			}
			result.AssetProofs[assetID] = fingerprint
		}
		trace, readErr := sourceTraceFields(decoded.TraceIds)
		if readErr != nil {
			return result, readErr
		}
		if trace != nil {
			if trace["scope"] != identity.Digest {
				return result, managedsource.ErrCorrupt
			}
			if prior := operationInputs[trace["operation"]]; prior != "" && prior != trace["input"] {
				return result, managedsource.ErrCollision
			}
			operationInputs[trace["operation"]] = trace["input"]
			entry := &managedSourceHistoryEntry{trace: trace, full: full, change: decoded, version: crdt.VersionId(stored.OrderId)}
			if _, readErr = sourceEntryValue(entry, tree.Id(), identity.ProjectionID); readErr != nil {
				return result, readErr
			}
			if trace["stage"] == "bootstrap" && (trace["previous"] != "none" || !slices.Equal(full.PreviousIds, []string{tree.Id()})) {
				return result, managedsource.ErrCorrupt
			}
			if trace["stage"] == "title" {
				previous, previousErr := managedsource.Revision(identity, tree.Id(), full.PreviousIds)
				if previousErr != nil || previous != trace["previous"] {
					return result, managedsource.ErrCorrupt
				}
			}
			result.entries[id] = entry
		}
		seen[id] = true
		queue = append(queue, full.PreviousIds...)
	}
	matchedStarts := map[string]bool{}
	for _, entry := range result.entries {
		stage := entry.trace["stage"]
		if stage != "projection" && stage != "update" {
			continue
		}
		if len(entry.full.PreviousIds) != 1 {
			return result, managedsource.ErrCorrupt
		}
		parent := result.entries[entry.full.PreviousIds[0]]
		if parent == nil {
			return result, managedsource.ErrUnknown
		}
		required := "bootstrap"
		if stage == "update" {
			required = "title"
		}
		if parent.trace["stage"] != required {
			return result, managedsource.ErrCorrupt
		}
		for _, key := range []string{"scope", "operation", "input", "content", "source", "payload", "previous"} {
			if parent.trace[key] != entry.trace[key] {
				return result, managedsource.ErrCorrupt
			}
		}
		if stage == "projection" {
			if entry.trace["previous"] != "none" || !slices.Equal(parent.full.PreviousIds, []string{tree.Id()}) {
				return result, managedsource.ErrCorrupt
			}
			result.HasBootstrap = true
		} else {
			prior, readErr := managedsource.Revision(identity, tree.Id(), parent.full.PreviousIds)
			if readErr != nil || prior != entry.trace["previous"] {
				return result, managedsource.ErrCorrupt
			}
		}
		matchedStarts[parent.full.Id] = true
		title, readErr := sourceEntryValue(parent, tree.Id(), identity.ProjectionID)
		if readErr != nil {
			return result, readErr
		}
		text, readErr := sourceEntryValue(entry, tree.Id(), identity.ProjectionID)
		if readErr != nil {
			return result, readErr
		}
		content := managedsource.Hash(managedsource.Contract+"/content", identity.Digest, entry.trace["source"], title, text)
		if content != entry.trace["content"] {
			return result, managedsource.ErrCorrupt
		}
		result.Commits = append(result.Commits, ManagedSourceCommit{OperationDigest: entry.trace["operation"],
			Fingerprint: entry.trace["input"], ContentFingerprint: content, SourceHash: entry.trace["source"], PayloadHash: entry.trace["payload"],
			Previous: entry.trace["previous"], Title: title, Text: text, ChangeID: entry.full.Id, Stage: stage, Version: entry.version})
	}
	result.seen = seen
	for id, entry := range result.entries {
		if (entry.trace["stage"] == "bootstrap" || entry.trace["stage"] == "title") && !matchedStarts[id] {
			result.PendingOperations[entry.trace["operation"]] = true
		}
	}
	bases := map[string]string{}
	for _, commit := range result.Commits {
		if prior := bases[commit.Previous]; prior != "" && prior != commit.ContentFingerprint {
			return result, managedsource.ErrConflict
		}
		bases[commit.Previous] = commit.ContentFingerprint
	}
	if err = o.verifySourceStructuralLinksAtTreeLocked(ctx, tree, &result, structuralOrder, structuralProofs); err != nil {
		return result, err
	}
	row, err := o.ctrl.GuardLookup(ctx, "objects", tree.Id())
	if err != nil {
		return result, err
	}
	if row != nil {
		result.ObjectRow = anyencx.Clone(row)
	}
	if o.ctrl.HasDataset("editor_blocks") {
		block, readErr := o.ctrl.GuardLookup(ctx, "editor_blocks", identity.ProjectionID)
		if readErr != nil {
			return result, readErr
		}
		if block != nil {
			result.Projection = anyencx.Clone(block)
		}
	}
	result.ProofBytes = total
	return result, nil
}
func (snapshot ManagedSourceSnapshot) FindOperation(binding managedsource.Binding) (ManagedSourceCommit, bool, error) {
	if snapshot.Identity != binding.Identity {
		return ManagedSourceCommit{}, false, managedsource.ErrScope
	}
	digest := managedsource.Hash(binding.Input.OperationID)
	var found *ManagedSourceCommit
	for _, entry := range snapshot.entries {
		if entry.trace["operation"] == digest && entry.trace["input"] != binding.Fingerprint {
			return ManagedSourceCommit{}, false, managedsource.ErrCollision
		}
	}
	for _, commit := range snapshot.Commits {
		if commit.OperationDigest != digest {
			continue
		}
		if commit.Fingerprint != binding.Fingerprint || commit.ContentFingerprint != binding.ContentFingerprint ||
			commit.SourceHash != binding.Input.SourceHash || commit.PayloadHash != binding.Input.PayloadHash ||
			commit.Title != binding.Input.Title || commit.Text != binding.Input.Paragraph {
			return ManagedSourceCommit{}, false, managedsource.ErrCollision
		}
		if found == nil || commit.ChangeID < found.ChangeID {
			copy := commit
			found = &copy
		}
	}
	if found == nil {
		return ManagedSourceCommit{}, false, nil
	}
	if !snapshot.HasBootstrap {
		return ManagedSourceCommit{}, false, managedsource.ErrUnknown
	}
	return *found, true, nil
}

func (snapshot ManagedSourceSnapshot) HasOtherPending(binding managedsource.Binding) bool {
	own := managedsource.Hash(binding.Input.OperationID)
	for operation := range snapshot.PendingOperations {
		if operation != own {
			return true
		}
	}
	return false
}

func (snapshot ManagedSourceSnapshot) StageParents(binding managedsource.Binding, stage string) ([]string, bool, error) {
	if snapshot.Identity != binding.Identity {
		return nil, false, managedsource.ErrScope
	}
	var found *managedSourceHistoryEntry
	for _, entry := range snapshot.entries {
		if entry.trace["operation"] != managedsource.Hash(binding.Input.OperationID) || entry.trace["stage"] != stage {
			continue
		}
		if !slices.Equal(entry.change.TraceIds, managedsource.TraceIDs(binding, stage)) {
			return nil, false, managedsource.ErrCollision
		}
		value, err := sourceEntryValue(entry, snapshot.ObjectID, snapshot.Identity.ProjectionID)
		expected := binding.Input.Paragraph
		if stage == "bootstrap" || stage == "title" {
			expected = binding.Input.Title
		}
		if err != nil || value != expected {
			return nil, false, managedsource.ErrCorrupt
		}
		if found == nil || entry.full.Id < found.full.Id {
			found = entry
		}
	}
	if found == nil {
		return nil, false, nil
	}
	return append([]string(nil), found.full.PreviousIds...), true, nil
}
