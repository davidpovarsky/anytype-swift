package object

import (
	"context"
	"slices"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
)

// The source importer owns only this plain original editor record. Additional
// document records and object properties remain untouched.
func sourceProjectionEditable(snapshot ManagedSourceSnapshot) bool {
	if snapshot.HasStructuralControls {
		return false
	}
	row, block := snapshot.ObjectRow, snapshot.Projection
	if row == nil || block == nil || row.Get(crdt.DeletedAtField) != nil || block.Get(crdt.DeletedAtField) != nil ||
		row.GetString("any", "type") != "page" || block.GetString("type") != "paragraph" ||
		block.Get("text") == nil || block.Get("text").Type() != anyenc.TypeString ||
		block.Get("nav") == nil || block.Get("nav").GetObject() == nil || block.Get("nav").GetObject().Len() != 2 ||
		block.Get("nav", "parentId") == nil || block.Get("nav", "parentId").Type() != anyenc.TypeString ||
		block.Get("nav", "pos") == nil || block.Get("nav", "pos").Type() != anyenc.TypeString {
		return false
	}
	allowed := map[string]bool{"type": true, "text": true, "nav": true, crdt.IdField: true, crdt.VersionsKey: true, crdt.TracesKey: true,
		crdt.AddSeqField: true, crdt.ApplySeqField: true, crdt.ObjectIdField: true}
	valid := true
	block.GetObject().Visit(func(key []byte, _ *anyenc.Value) {
		if !allowed[string(key)] {
			valid = false
		}
	})
	return valid
}
func adoptionProof(snapshot ManagedSourceSnapshot, binding managedsource.Binding, proofID string) bool {
	for _, commit := range snapshot.Commits {
		if commit.ChangeID == proofID && commit.ContentFingerprint == binding.ContentFingerprint &&
			commit.SourceHash == binding.Input.SourceHash && commit.Title == binding.Input.Title && commit.Text == binding.Input.Paragraph {
			return true
		}
	}
	return false
}
func (o *Object) RecoverManagedSourceAdoption(ctx context.Context, binding managedsource.Binding, journal *managedsource.Store) (*managedsource.Adoption, error) {
	if journal == nil || journal.Check(binding) != nil {
		return nil, managedsource.ErrScope
	}
	receipt, err := journal.LoadAdoption(ctx, binding)
	if err != nil {
		return nil, err
	}
	if err = journal.CheckManifest(ctx, binding); err != nil {
		return nil, err
	}
	if o.tree == nil {
		return nil, ErrTreeNotSet
	}
	o.tree.Lock()
	defer o.tree.Unlock()
	if err = o.GuardReadyLocked(ctx); err != nil {
		return nil, err
	}
	snapshot, err := o.captureManagedSourceLocked(ctx, binding.Identity)
	if err != nil {
		return nil, err
	}
	if !snapshot.HasBootstrap || receipt.ObjectID != snapshot.ObjectID || !adoptionProof(snapshot, binding, receipt.ProofChangeID) {
		return nil, managedsource.ErrUnknown
	}
	for _, head := range receipt.Heads {
		if !snapshot.seen[head] {
			return nil, managedsource.ErrUnknown
		}
	}
	// Historical observation remains an observation after later edits. No content
	// is compared to the old input here and no write is dispatched.
	return receipt, nil
}
func (o *Object) AdoptManagedSource(ctx context.Context, binding managedsource.Binding, journal *managedsource.Store) (*managedsource.Adoption, error) {
	if journal == nil || journal.Check(binding) != nil || binding.Input.Previous != nil {
		return nil, managedsource.ErrInvalid
	}
	if o.tree == nil {
		return nil, ErrTreeNotSet
	}
	o.tree.Lock()
	defer o.tree.Unlock()
	if err := o.GuardReadyLocked(ctx); err != nil {
		return nil, err
	}
	snapshot, err := o.captureManagedSourceLocked(ctx, binding.Identity)
	if err != nil {
		return nil, err
	}
	if !snapshot.HasBootstrap || len(snapshot.PendingOperations) > 0 {
		return nil, managedsource.ErrUnknown
	}
	if !sourceProjectionEditable(snapshot) || snapshot.ObjectRow.GetString("any", "name") != binding.Input.Title ||
		snapshot.Projection.GetString("text") != binding.Input.Paragraph {
		return nil, managedsource.ErrConflict
	}
	proof := ""
	for _, commit := range snapshot.Commits {
		if adoptionProof(snapshot, binding, commit.ChangeID) && (proof == "" || commit.ChangeID < proof) {
			proof = commit.ChangeID
		}
	}
	if proof == "" {
		return nil, managedsource.ErrConflict
	}
	heads := append([]string(nil), snapshot.Heads...)
	slices.Sort(heads)
	receipt := &managedsource.Adoption{Binding: binding, ObjectID: snapshot.ObjectID, Heads: heads,
		Revision: snapshot.Revision, ProofChangeID: proof}
	acl := o.tree.AclList()
	if acl == nil {
		return nil, managedsource.ErrCorrupt
	}
	acl.RLock()
	defer acl.RUnlock()
	if err = ctx.Err(); err != nil {
		return nil, err
	}
	if !acl.AclState().Permissions(o.signKey.GetPublic()).CanWrite() {
		return nil, list.ErrInsufficientPermissions
	}
	if err = journal.ReserveAdoption(ctx, receipt); err != nil {
		return nil, err
	}
	return receipt, nil
}
