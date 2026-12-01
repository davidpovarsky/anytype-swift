package spaceimpl

import (
	"context"
	"errors"
	"strings"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/managedintent"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/lexid"
)

func creationReceipt(root *managedintent.Prepared, state string) space.ManagedDocumentCreation {
	return space.ManagedDocumentCreation{Contract: managedintent.Contract, LogicalID: root.Binding.LogicalID,
		Fingerprint: root.Binding.Fingerprint, ObjectID: root.ObjectID, State: state}
}
func (o *objectService) CreateManagedDocument(ctx context.Context, input space.ManagedDocumentCreateInput) (space.ManagedDocumentCreation, error) {
	return o.createManagedDocument(ctx, input, false)
}
func (o *objectService) ResumeManagedDocument(ctx context.Context, input space.ManagedDocumentCreateInput) (space.ManagedDocumentCreation, error) {
	return o.createManagedDocument(ctx, input, true)
}
func (o *objectService) createManagedDocument(ctx context.Context, input space.ManagedDocumentCreateInput, existingOnly bool) (space.ManagedDocumentCreation, error) {
	unlock := o.parent.store.LockManagedCreation()
	defer unlock()
	binding, err := o.parent.store.ManagedCreationBinding(managedintent.Input{LogicalID: input.LogicalID, Title: input.Title, InitialParagraph: input.InitialParagraph})
	if err != nil {
		return space.ManagedDocumentCreation{}, err
	}
	journal, err := o.parent.store.ManagedCreationJournal(ctx, !existingOnly)
	if err != nil {
		return space.ManagedDocumentCreation{}, err
	}
	var root *managedintent.Prepared
	if existingOnly {
		root, err = journal.Load(ctx, binding.LogicalID, "root")
		if err == nil && root.Binding != binding {
			err = managedintent.ErrCollision
		}
	} else {
		root, err = o.parent.store.PrepareManagedCreationRoot(ctx, journal, binding)
	}
	if err != nil {
		return space.ManagedDocumentCreation{}, err
	}
	result := creationReceipt(root, "root-prepared")
	rootState, err := o.parent.store.ManagedCreationRootState(ctx, root)
	result.State = rootState
	if err != nil {
		return result, err
	}
	if rootState == "deleted" || rootState == "obsolete" {
		return result, managedintent.ErrObsolete
	}
	if err = o.parent.store.CommitManagedCreationRoot(ctx, journal, root); err != nil {
		return result, err
	}
	result, err = o.managedCreationStatus(ctx, journal, root)
	if err != nil {
		return result, err
	}
	if result.State == "complete-deleted" {
		return result, managedintent.ErrObsolete
	}
	if strings.HasPrefix(result.State, "complete") {
		return result, nil
	}
	if result.State == "deleted" || result.State == "obsolete" {
		return result, managedintent.ErrObsolete
	}
	opts := space.CreateObjectOpts{Type: "page", ManagedPlaintext: true, InitialProperties: map[string]map[string]any{"any": {"name": input.Title}}}
	change, err := o.bootstrapChange(ctx, root.ObjectID, opts, true)
	if err != nil {
		return result, err
	}
	obj, err := o.parent.store.Get(ctx, root.ObjectID)
	if err != nil {
		return result, err
	}
	boot, outcome, err := obj.ManagedCreationWrite(ctx, change, root, "bootstrap", root.ObjectID, journal)
	if err != nil {
		return result, err
	}
	if len(boot.Rejections) != 0 {
		return result, crdt.ErrValidation
	}
	if outcome == "committed_deleted" || outcome == "committed_modified" {
		return result, managedintent.ErrObsolete
	}
	result.State = "bootstrap-stored"
	if err = o.parent.checkDatasetMembership(ctx, root.ObjectID, "editor_blocks"); err != nil {
		return result, err
	}
	version, err := o.parent.store.DataVersionFor(ctx, "editor_blocks")
	if err != nil {
		return result, err
	}
	// The first paragraph is generated natively, using the existing editor shape
	// and rank allocator. Its append is admitted only at the saved bootstrap head.
	payload := map[string]any{"type": "paragraph", "text": input.InitialParagraph, "nav": map[string]any{
		"parentId": "", "pos": lexid.Must(lexid.CharsAllNoEscape, 4, 100).Middle()}}
	batch := space.ModifyBatch{ObjectId: root.ObjectID, Dataset: "editor_blocks", Records: []space.RecordModify{
		{Id: "", Upsert: true, Ops: []space.Op{{Type: space.OpSet, Value: payload}}}}}
	change, err = buildChange(batch, version)
	if err != nil {
		return result, err
	}
	change.NativeObjectPolicy = true
	o.parent.store.EnsureDatasetRegistered(ctx, root.ObjectID, "editor_blocks")
	paragraph, _, err := obj.ManagedCreationWrite(ctx, change, root, "paragraph", boot.ChangeId, journal)
	if err != nil {
		return result, err
	}
	if len(paragraph.Rejections) != 0 {
		return result, crdt.ErrValidation
	}
	return o.managedCreationStatus(ctx, journal, root)
}
func (o *objectService) ManagedDocumentCreationStatus(ctx context.Context, id string) (space.ManagedDocumentCreation, error) {
	if !managedintent.ValidLogicalID(id) {
		return space.ManagedDocumentCreation{}, managedintent.ErrInvalid
	}
	unlock := o.parent.store.LockManagedCreation()
	defer unlock()
	absent := space.ManagedDocumentCreation{Contract: managedintent.Contract, LogicalID: id, State: "absent"}
	journal, err := o.parent.store.ManagedCreationJournal(ctx, false)
	if errors.Is(err, managedintent.ErrNotFound) {
		return absent, nil
	}
	if err != nil {
		return absent, err
	}
	root, err := journal.Load(ctx, id, "root")
	if errors.Is(err, managedintent.ErrNotFound) {
		return absent, nil
	}
	if err != nil {
		return absent, err
	}
	return o.managedCreationStatus(ctx, journal, root)
}
func (o *objectService) managedCreationStatus(ctx context.Context, journal *managedintent.Store, root *managedintent.Prepared) (space.ManagedDocumentCreation, error) {
	state, err := o.parent.store.ManagedCreationRootState(ctx, root)
	result := creationReceipt(root, state)
	if err != nil {
		return result, err
	}
	if state != "root-stored" {
		return result, nil
	}
	obj, err := o.parent.store.Get(ctx, root.ObjectID)
	if err != nil {
		return result, err
	}
	bootstrap, err := journal.Load(ctx, root.Binding.LogicalID, "bootstrap")
	if errors.Is(err, managedintent.ErrNotFound) {
		ready, err := obj.ManagedCreationCanAdvance(ctx, root, root.ObjectID)
		if !ready && err == nil {
			result.State = "obsolete"
		}
		return result, err
	}
	if err != nil {
		return result, err
	}
	if bootstrap.Binding != root.Binding || bootstrap.ObjectID != root.ObjectID || bootstrap.ParentID != root.ObjectID {
		return result, managedintent.ErrCorrupt
	}
	_, bootState, err := obj.ManagedCreationStatus(ctx, bootstrap)
	if err != nil {
		return result, err
	}
	if bootState == "obsolete" {
		result.State = "obsolete"
		return result, nil
	}
	if bootState == "prepared" {
		result.State = "bootstrap-prepared"
		return result, nil
	}
	if bootState == "committed_deleted" {
		result.State = "deleted"
		return result, nil
	}
	paragraph, err := journal.Load(ctx, root.Binding.LogicalID, "paragraph")
	if errors.Is(err, managedintent.ErrNotFound) {
		result.State = "bootstrap-stored"
		ready, err := obj.ManagedCreationCanAdvance(ctx, root, bootstrap.ChangeID)
		if (!ready || bootState == "committed_modified") && err == nil {
			result.State = "obsolete"
		}
		return result, err
	}
	if err != nil {
		return result, err
	}
	if paragraph.Binding != root.Binding || paragraph.ObjectID != root.ObjectID || paragraph.ParentID != bootstrap.ChangeID {
		return result, managedintent.ErrCorrupt
	}
	found, paraState, err := obj.ManagedCreationStatus(ctx, paragraph)
	if err != nil {
		return result, err
	}
	switch paraState {
	case "prepared":
		result.State = "paragraph-prepared"
	case "obsolete":
		result.State = "obsolete"
	case "committed_deleted":
		result.State = "complete-deleted"
	case "committed_modified":
		result.State = "complete-modified"
	case "committed":
		result.State = "complete"
		if bootState == "committed_modified" {
			result.State = "complete-modified"
		}
	default:
		return result, managedintent.ErrCorrupt
	}
	if len(found.RecordIds) == 1 {
		result.FirstParagraphID = found.RecordIds[0]
	}
	return result, nil
}
func (o *objectService) ManagedDocumentIdentity(ctx context.Context, id string) (space.ManagedDocumentIdentity, error) {
	return o.parent.store.ManagedDocumentIdentity(ctx, id)
}
