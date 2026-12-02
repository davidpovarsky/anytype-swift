package spaceimpl

import (
	"context"
	"errors"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/lexid"
)

func sourceReference(identity managedsource.Identity, objectID, revision string) space.ManagedSourceReference {
	return space.ManagedSourceReference{LogicalID: identity.LogicalID, ObjectID: objectID,
		ProjectionID: identity.ProjectionID, Revision: revision}
}
func sourcePending(binding managedsource.Binding) space.ManagedSourceResult {
	root, _ := managedsource.NativeRoot(binding.Identity)
	return space.ManagedSourceResult{Contract: managedsource.Contract, Identity: binding.Identity,
		Reference: sourceReference(binding.Identity, root.Id, ""), OperationID: binding.Input.OperationID,
		PayloadHash: binding.Input.PayloadHash, SourceHash: binding.Input.SourceHash, Fingerprint: binding.Fingerprint,
		State: "unknown", CurrentState: "unknown"}
}
func sourceCurrent(result *space.ManagedSourceResult, snapshot object.ManagedSourceSnapshot) {
	result.CurrentState = "unavailable"
	result.CurrentReference = nil
	if snapshot.IdentityOnly {
		return
	}
	if len(snapshot.PendingOperations) > 0 {
		result.CurrentState = "partial"
		return
	}
	if snapshot.HasStructuralControls || !snapshot.HasBootstrap || snapshot.ObjectRow == nil || snapshot.Projection == nil ||
		snapshot.ObjectRow.Get(crdt.DeletedAtField) != nil || snapshot.Projection.Get(crdt.DeletedAtField) != nil {
		return
	}
	ref := sourceReference(snapshot.Identity, snapshot.ObjectID, snapshot.Revision)
	result.CurrentReference = &ref
	result.CurrentState = "ready"
}
func sourceCommitted(binding managedsource.Binding, snapshot object.ManagedSourceSnapshot,
	commit object.ManagedSourceCommit, replayed bool) (space.ManagedSourceResult, error) {
	result := sourcePending(binding)
	revision, err := managedsource.Revision(binding.Identity, snapshot.ObjectID, []string{commit.ChangeID})
	if err != nil {
		return result, err
	}
	result.Reference = sourceReference(binding.Identity, snapshot.ObjectID, revision)
	result.State = "committed"
	result.ChangeID = commit.ChangeID
	result.Replayed = replayed
	result.Acknowledgement = "signedLocalCommit"
	sourceCurrent(&result, snapshot)
	return result, nil
}
func sourceAdopted(binding managedsource.Binding, snapshot object.ManagedSourceSnapshot,
	receipt *managedsource.Adoption, replayed bool) space.ManagedSourceResult {
	result := sourcePending(binding)
	result.Reference = sourceReference(binding.Identity, receipt.ObjectID, receipt.Revision)
	result.State = "unchanged"
	result.Acknowledgement = "durableLocalReadback"
	result.Replayed = replayed
	result.EvidenceChangeID = receipt.ProofChangeID
	sourceCurrent(&result, snapshot)
	return result
}
func sourceResolved(snapshot object.ManagedSourceSnapshot) (space.ManagedSourceResult, error) {
	result := space.ManagedSourceResult{Contract: managedsource.Contract, Identity: snapshot.Identity, State: "resolved"}
	sourceCurrent(&result, snapshot)
	if result.CurrentState == "partial" || !snapshot.HasBootstrap {
		return result, managedsource.ErrUnknown
	}
	if result.CurrentReference == nil {
		return result, managedsource.ErrConflict
	}
	result.Reference = *result.CurrentReference
	return result, nil
}
func (o *objectService) ResolveManagedSource(ctx context.Context, key space.ManagedSourceKey) (space.ManagedSourceResult, error) {
	identity, err := o.parent.store.ManagedSourceIdentity(key)
	if err != nil {
		return space.ManagedSourceResult{}, err
	}
	obj, exists, err := o.parent.store.ExistingManagedSource(ctx, identity)
	if err != nil {
		return space.ManagedSourceResult{}, err
	}
	if !exists {
		return space.ManagedSourceResult{}, managedsource.ErrUnknown
	}
	snapshot, err := obj.CaptureManagedSource(ctx, identity)
	if err != nil {
		return space.ManagedSourceResult{}, err
	}
	return sourceResolved(snapshot)
}

// Identity inspection survives genuine structural edits. The source importer
// may no longer own an editable projection, while this remains the same document.
func sourceInspected(snapshot object.ManagedSourceSnapshot) (space.ManagedSourceResult, error) {
	result := space.ManagedSourceResult{Contract: managedsource.Contract, Identity: snapshot.Identity, State: "inspected"}
	sourceCurrent(&result, snapshot)
	if !snapshot.HasBootstrap || len(snapshot.PendingOperations) > 0 {
		return result, managedsource.ErrUnknown
	}
	for _, commit := range snapshot.Commits {
		if commit.Stage == "projection" && (result.EvidenceChangeID == "" || commit.ChangeID < result.EvidenceChangeID) {
			result.EvidenceChangeID = commit.ChangeID
		}
	}
	if result.EvidenceChangeID == "" {
		return result, managedsource.ErrUnknown
	}
	result.Reference = sourceReference(snapshot.Identity, snapshot.ObjectID, snapshot.Revision)
	// This is identity/read evidence, not an operation acknowledgement.
	return result, nil
}

// The original cache may evict a resident handle during cold catch-up or
// schema refresh. Reacquire once for this read-only proof, just as the native
// read materializer does; every attempt rechecks the actual owner and ACL.
func (o *objectService) InspectManagedSource(ctx context.Context, objectID string) (space.ManagedSourceResult, error) {
	result, err := o.inspectManagedSourceOnce(ctx, objectID)
	if errors.Is(err, object.ErrClosed) {
		return o.inspectManagedSourceOnce(ctx, objectID)
	}
	return result, err
}

func (o *objectService) inspectManagedSourceOnce(ctx context.Context, objectID string) (space.ManagedSourceResult, error) {
	if objectID == "" {
		return space.ManagedSourceResult{}, managedsource.ErrInvalid
	}
	obj, err := o.parent.store.Get(ctx, objectID)
	if err != nil {
		return space.ManagedSourceResult{}, err
	}
	if obj.Tree() == nil || obj.Tree().ChangeInfo() == nil {
		return space.ManagedSourceResult{}, managedsource.ErrUnknown
	}
	if obj.Tree().ChangeInfo().ChangeType != managedsource.ChangeType {
		return space.ManagedSourceResult{}, managedsource.ErrNotDocument
	}
	identity, err := managedsource.VerifyRoot(obj.Tree().Header())
	if err != nil {
		return space.ManagedSourceResult{}, err
	}
	aclHead, err := o.parent.store.CheckManagedSourceReaderAtHead(ctx, identity, "")
	if err != nil {
		return space.ManagedSourceResult{}, err
	}
	snapshot, err := obj.CaptureManagedSourceForRead(ctx, identity)
	if err != nil {
		return space.ManagedSourceResult{}, err
	}
	result, err := sourceInspected(snapshot)
	if err != nil {
		return space.ManagedSourceResult{}, err
	}
	if _, err = o.parent.store.CheckManagedSourceReaderAtHead(ctx, identity, aclHead); err != nil {
		return space.ManagedSourceResult{}, err
	}
	return result, nil
}

// existingOnly is genuine read-only operation recovery. It does not reserve,
// derive a missing root, adopt current values, resume a partial or append.
func (o *objectService) CommitManagedSource(ctx context.Context, input space.ManagedSourceInput, existingOnly bool) (space.ManagedSourceResult, error) {
	identity, err := o.parent.store.ManagedSourceIdentity(input.Source)
	if err != nil {
		return space.ManagedSourceResult{}, err
	}
	binding, err := managedsource.NewBinding(identity, input)
	if err != nil {
		return space.ManagedSourceResult{}, err
	}
	result := sourcePending(binding)
	unlock := o.parent.store.LockManagedCreation()
	defer unlock()
	journal, err := o.parent.store.ManagedSourceJournal(ctx, identity, !existingOnly)
	if err != nil && !(existingOnly && errors.Is(err, managedsource.ErrNotFound)) {
		return result, err
	}
	if journal != nil {
		if err = journal.CheckManifest(ctx, binding); err != nil && !errors.Is(err, managedsource.ErrNotFound) {
			return result, err
		}
		saved, readErr := journal.LoadInput(ctx, identity, input.OperationID)
		if readErr == nil && !managedsource.SameBinding(saved, binding) {
			return result, managedsource.ErrCollision
		}
		if readErr != nil && !errors.Is(readErr, managedsource.ErrNotFound) {
			return result, readErr
		}
	}
	obj, exists, err := o.parent.store.ExistingManagedSource(ctx, identity)
	if err != nil {
		return result, err
	}
	var snapshot object.ManagedSourceSnapshot
	if exists {
		snapshot, err = obj.CaptureManagedSource(ctx, identity)
		if err != nil {
			return result, err
		}
		commit, found, readErr := snapshot.FindOperation(binding)
		if readErr != nil {
			return result, readErr
		}
		if found {
			return sourceCommitted(binding, snapshot, commit, true)
		}
		if journal != nil {
			adopted, readErr := obj.RecoverManagedSourceAdoption(ctx, binding, journal)
			if readErr == nil {
				return sourceAdopted(binding, snapshot, adopted, true), nil
			}
			if !errors.Is(readErr, managedsource.ErrNotFound) {
				return result, readErr
			}
		}
	}
	if existingOnly {
		return result, managedsource.ErrUnknown
	}
	if !exists && input.Previous != nil {
		return result, managedsource.ErrConflict
	}
	if exists && snapshot.HasOtherPending(binding) {
		return result, managedsource.ErrUnknown
	}
	if err = journal.ReserveInput(ctx, binding); err != nil {
		return result, err
	}
	if !exists {
		obj, err = o.parent.store.EnsureManagedSource(ctx, identity)
		if err != nil {
			return result, err
		}
		snapshot, err = obj.CaptureManagedSource(ctx, identity)
		if err != nil {
			return result, err
		}
	}
	if input.Previous == nil && snapshot.HasBootstrap && len(snapshot.PendingOperations) == 0 {
		adopted, readErr := obj.AdoptManagedSource(ctx, binding, journal)
		if readErr != nil {
			return result, readErr
		}
		snapshot, err = obj.CaptureManagedSource(ctx, identity)
		if err != nil {
			return result, err
		}
		return sourceAdopted(binding, snapshot, adopted, false), nil
	}
	if input.Previous == nil {
		err = o.appendManagedSourceBootstrap(ctx, obj, binding, journal)
	} else {
		err = o.appendManagedSourceUpdate(ctx, obj, binding, snapshot, journal)
	}
	if err != nil {
		return result, err
	}
	snapshot, err = obj.CaptureManagedSource(ctx, identity)
	if err != nil {
		return result, err
	}
	commit, found, err := snapshot.FindOperation(binding)
	if err != nil {
		return result, err
	}
	if !found {
		return result, managedsource.ErrUnknown
	}
	if err = journal.EnsureDurable(ctx); err != nil {
		return result, err
	}
	return sourceCommitted(binding, snapshot, commit, false)
}
func (o *objectService) appendManagedSourceBootstrap(ctx context.Context, obj *object.Object,
	binding managedsource.Binding, journal *managedsource.Store) error {
	opts := space.CreateObjectOpts{Type: "page", ManagedPlaintext: true,
		InitialProperties: map[string]map[string]any{"any": {"name": binding.Input.Title}}}
	change, err := o.bootstrapChange(ctx, obj.Id(), opts, true)
	if err != nil {
		return err
	}
	change.NativeTypeDatasets = []crdt.NativeTypeDatasetRequirement{{Module: "editor", Dataset: "editor_blocks", Canonical: true}}
	boot, err := obj.ManagedSourceWrite(ctx, change, binding, "bootstrap", []string{obj.Id()}, journal)
	if err != nil {
		return err
	}
	if len(boot.Rejections) > 0 || boot.ChangeId == "" {
		return managedsource.ErrUnknown
	}
	if err = o.parent.checkDatasetMembership(ctx, obj.Id(), "editor_blocks"); err != nil {
		return err
	}
	version, err := o.parent.store.DataVersionFor(ctx, "editor_blocks")
	if err != nil {
		return err
	}
	payload := map[string]any{"type": "paragraph", "text": binding.Input.Paragraph,
		"nav": map[string]any{"parentId": "", "pos": lexid.Must(lexid.CharsAllNoEscape, 4, 100).Middle()}}
	batch := space.ModifyBatch{ObjectId: obj.Id(), Dataset: "editor_blocks", Records: []space.RecordModify{
		{Id: binding.Identity.ProjectionID, Upsert: true, Ops: []space.Op{{Type: space.OpSet, Value: payload}}}}}
	change, err = buildChange(batch, version)
	if err != nil {
		return err
	}
	change.NativeObjectPolicy = true
	change.NativeTypeDatasets = []crdt.NativeTypeDatasetRequirement{{Module: "editor", Dataset: "editor_blocks", Canonical: true}}
	o.parent.store.EnsureDatasetRegistered(ctx, obj.Id(), "editor_blocks")
	paragraph, err := obj.ManagedSourceWrite(ctx, change, binding, "projection", []string{boot.ChangeId}, journal)
	if err != nil {
		return err
	}
	if len(paragraph.Rejections) > 0 || paragraph.ChangeId == "" {
		return managedsource.ErrUnknown
	}
	return nil
}
func (o *objectService) appendManagedSourceUpdate(ctx context.Context, obj *object.Object, binding managedsource.Binding,
	snapshot object.ManagedSourceSnapshot, journal *managedsource.Store) error {
	if binding.Input.Previous == nil || !snapshot.HasBootstrap {
		return managedsource.ErrConflict
	}
	parents := append([]string(nil), snapshot.Heads...)
	prepared, err := journal.LoadPrepared(ctx, binding, "title")
	if err == nil {
		parents = append([]string(nil), prepared.Parents...)
	} else if !errors.Is(err, managedsource.ErrNotFound) {
		return err
	} else if historical, found, readErr := snapshot.StageParents(binding, "title"); readErr != nil {
		return readErr
	} else if found {
		parents = historical
	} else if snapshot.Revision != binding.Input.Previous.Revision {
		return managedsource.ErrConflict
	}
	version, err := dataVersionForOwners(ctx, o.parent.store.Registry(), []string{"any"})
	if err != nil {
		return err
	}
	batch := space.ModifyBatch{ObjectId: obj.Id(), Dataset: "objects", Records: []space.RecordModify{
		{Id: obj.Id(), Ops: []space.Op{{Type: space.OpSet, Value: map[string]any{"any.name": binding.Input.Title}}}}}}
	change, err := buildChange(batch, version)
	if err != nil {
		return err
	}
	change.NativeObjectPolicy = true
	change.NativeDefinitionOwners = []string{"any"}
	change.NativeTypeDatasets = []crdt.NativeTypeDatasetRequirement{{Module: "editor", Dataset: "editor_blocks", Canonical: true}}
	title, err := obj.ManagedSourceWrite(ctx, change, binding, "title", parents, journal)
	if err != nil {
		return err
	}
	if len(title.Rejections) > 0 || title.ChangeId == "" {
		return managedsource.ErrUnknown
	}
	if err = o.parent.checkDatasetMembership(ctx, obj.Id(), "editor_blocks"); err != nil {
		return err
	}
	version, err = o.parent.store.DataVersionFor(ctx, "editor_blocks")
	if err != nil {
		return err
	}
	batch = space.ModifyBatch{ObjectId: obj.Id(), Dataset: "editor_blocks", Records: []space.RecordModify{
		{Id: binding.Identity.ProjectionID, Ops: []space.Op{{Type: space.OpSet, Path: "text", Value: binding.Input.Paragraph}}}}}
	change, err = buildChange(batch, version)
	if err != nil {
		return err
	}
	change.NativeObjectPolicy = true
	change.NativeTypeDatasets = []crdt.NativeTypeDatasetRequirement{{Module: "editor", Dataset: "editor_blocks", Canonical: true}}
	text, err := obj.ManagedSourceWrite(ctx, change, binding, "update", []string{title.ChangeId}, journal)
	if err != nil {
		return err
	}
	if len(text.Rejections) > 0 || text.ChangeId == "" {
		return managedsource.ErrUnknown
	}
	return nil
}
