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
	fields := map[string]string{}
	for _, trace := range traces {
		prefix := managedsource.Contract + "/"
		if !strings.HasPrefix(trace, prefix) {
			continue
		}
		key, value, ok := strings.Cut(strings.TrimPrefix(trace, prefix), "/")
		if !ok || value == "" || fields[key] != "" {
			return nil, managedsource.ErrCorrupt
		}
		fields[key] = value
	}
	if len(fields) == 0 {
		return nil, nil
	}
	if len(fields) != 8 {
		return nil, managedsource.ErrCorrupt
	}
	for _, key := range []string{"scope", "operation", "input", "content", "source", "payload"} {
		if !managedsource.ValidHash(fields[key]) {
			return nil, managedsource.ErrCorrupt
		}
	}
	if fields["previous"] != "none" && !managedsource.ValidHash(fields["previous"]) {
		return nil, managedsource.ErrCorrupt
	}
	switch fields["stage"] {
	case "bootstrap", "projection", "title", "update":
	default:
		return nil, managedsource.ErrCorrupt
	}
	return fields, nil
}
func singleSourceProperty(op crdt.Op, key string) (string, bool) {
	if op.Type != crdt.OpSet || len(op.Path) != 0 || op.Payload == nil || op.Payload.Type() != anyenc.TypeObject {
		return "", false
	}
	fields := op.Payload.GetObject()
	if fields == nil || fields.Len() != 1 || op.Payload.Get(key) == nil || op.Payload.Get(key).Type() != anyenc.TypeString {
		return "", false
	}
	return op.Payload.GetString(key), true
}
func sourceEntryValue(entry *managedSourceHistoryEntry, objectID, projectionID string) (string, error) {
	change := entry.change
	if len(change.Records) != 1 {
		return "", managedsource.ErrCorrupt
	}
	record := change.Records[0]
	switch entry.trace["stage"] {
	case "bootstrap":
		if change.Dataset != "objects" || record.Id != objectID || !record.Upsert || len(record.Ops) != 2 {
			return "", managedsource.ErrCorrupt
		}
		kind, ok := singleSourceProperty(record.Ops[0], "any.type")
		if !ok || kind != "page" {
			return "", managedsource.ErrCorrupt
		}
		title, ok := singleSourceProperty(record.Ops[1], "any.name")
		if !ok {
			return "", managedsource.ErrCorrupt
		}
		return title, nil
	case "title":
		if change.Dataset != "objects" || record.Id != objectID || record.Upsert || len(record.Ops) != 1 {
			return "", managedsource.ErrCorrupt
		}
		title, ok := singleSourceProperty(record.Ops[0], "any.name")
		if !ok {
			return "", managedsource.ErrCorrupt
		}
		return title, nil
	case "projection":
		if change.Dataset != "editor_blocks" || record.Id != projectionID || !record.Upsert || len(record.Ops) != 1 {
			return "", managedsource.ErrCorrupt
		}
		op := record.Ops[0]
		if op.Type != crdt.OpSet || len(op.Path) != 0 || op.Payload == nil || op.Payload.GetObject() == nil ||
			op.Payload.GetObject().Len() != 3 || op.Payload.GetString("type") != "paragraph" ||
			op.Payload.Get("text") == nil || op.Payload.Get("text").Type() != anyenc.TypeString ||
			op.Payload.Get("nav") == nil || op.Payload.Get("nav").GetObject() == nil ||
			op.Payload.Get("nav").GetObject().Len() != 2 || op.Payload.Get("nav", "parentId") == nil ||
			op.Payload.Get("nav", "parentId").Type() != anyenc.TypeString || op.Payload.GetString("nav", "parentId") != "" ||
			op.Payload.GetString("nav", "pos") == "" {
			return "", managedsource.ErrCorrupt
		}
		return op.Payload.GetString("text"), nil
	case "update":
		if change.Dataset != "editor_blocks" || record.Id != projectionID || record.Upsert || len(record.Ops) != 1 {
			return "", managedsource.ErrCorrupt
		}
		op := record.Ops[0]
		if op.Type != crdt.OpSet || !slices.Equal(op.Path, []string{"text"}) || op.Payload == nil || op.Payload.Type() != anyenc.TypeString {
			return "", managedsource.ErrCorrupt
		}
		return op.Payload.GetString(), nil
	}
	return "", managedsource.ErrCorrupt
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
	result := ManagedSourceSnapshot{entries: map[string]*managedSourceHistoryEntry{}, PendingOperations: map[string]bool{}, AssetProofs: map[string]string{}}
	if err := ctx.Err(); err != nil {
		return result, err
	}
	if o.closed {
		return result, ErrClosed
	}
	if o.deleted {
		return result, ErrDeleted
	}
	identity, err := managedsource.VerifyRoot(o.tree.Header())
	if err != nil || identity != expected || identity.Scope.SpaceID != o.spaceId || o.signKey == nil ||
		identity.Scope.AccountID != o.signKey.GetPublic().Account() {
		return result, managedsource.ErrScope
	}
	if err = commitguard.CheckCurrentWrite(ctx, o.tree, o.signKey.GetPublic()); err != nil {
		return result, err
	}
	result.Identity = identity
	result.ObjectID = o.tree.Id()
	result.Heads = append([]string(nil), o.tree.Heads()...)
	result.Revision, err = managedsource.Revision(identity, result.ObjectID, result.Heads)
	if err != nil {
		return result, err
	}
	storedHeads, err := o.tree.Storage().Heads(ctx)
	if err != nil || !structuralHistorySameSet(result.Heads, storedHeads) {
		return result, managedsource.ErrUnknown
	}
	acl := o.tree.AclList()
	if acl == nil {
		return result, managedsource.ErrCorrupt
	}
	acl.RLock()
	defer acl.RUnlock()
	if !acl.AclState().Permissions(o.signKey.GetPublic()).CanWrite() {
		return result, managedsource.ErrScope
	}
	seen := map[string]bool{o.tree.Id(): true}
	queue := append([]string(nil), result.Heads...)
	total := len(o.tree.Header().RawChange)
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
		attached, readErr := o.tree.GetChange(id)
		if readErr != nil || attached == nil {
			return result, managedsource.ErrUnknown
		}
		stored, readErr := o.tree.Storage().Get(ctx, id)
		if readErr != nil || stored.Id != id || stored.OrderId == "" {
			return result, managedsource.ErrUnknown
		}
		total += len(stored.RawChange)
		if total > managedSourceProofLimit {
			return result, managedsource.ErrHistoryCapacity
		}
		_, full, readErr := managedsource.VerifyEnvelope(o.tree.Header(), stored.RawTreeChangeWithId())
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
			proof, proofErr := InspectManagedStructuralPayload(identity.Scope.SpaceID, o.tree.Id(), full)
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
			assetID, fingerprint, assetErr := managedSourceAssetChange(identity, o.tree.Id(), decoded)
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
			if _, readErr = sourceEntryValue(entry, o.tree.Id(), identity.ProjectionID); readErr != nil {
				return result, readErr
			}
			if trace["stage"] == "bootstrap" && (trace["previous"] != "none" || !slices.Equal(full.PreviousIds, []string{o.tree.Id()})) {
				return result, managedsource.ErrCorrupt
			}
			if trace["stage"] == "title" {
				previous, previousErr := managedsource.Revision(identity, o.tree.Id(), full.PreviousIds)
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
			if entry.trace["previous"] != "none" || !slices.Equal(parent.full.PreviousIds, []string{o.tree.Id()}) {
				return result, managedsource.ErrCorrupt
			}
			result.HasBootstrap = true
		} else {
			prior, readErr := managedsource.Revision(identity, o.tree.Id(), parent.full.PreviousIds)
			if readErr != nil || prior != entry.trace["previous"] {
				return result, managedsource.ErrCorrupt
			}
		}
		matchedStarts[parent.full.Id] = true
		title, readErr := sourceEntryValue(parent, o.tree.Id(), identity.ProjectionID)
		if readErr != nil {
			return result, readErr
		}
		text, readErr := sourceEntryValue(entry, o.tree.Id(), identity.ProjectionID)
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
	if err = o.verifySourceStructuralLinksLocked(ctx, &result, structuralOrder, structuralProofs); err != nil {
		return result, err
	}
	row, err := o.ctrl.GuardLookup(ctx, "objects", o.tree.Id())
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
