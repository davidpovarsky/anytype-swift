package object

import (
	"bytes"
	"context"
	"errors"

	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
)

// These are isolated Object methods; no public Space/HTTP feature is advertised.
// The existing private first-envelope journal binds the COMPLETE v2 payload.
// Its operation ID must differ from an old seed reservation or immutable
// collision refusal applies. No v1 journal grammar or prepared record changes.
type StructuralEditorEpochRequest struct {
	Binding            migrationintent.StructuralActivationBinding
	SeedActivationCID  string
	ExpectedSeedSHA256 string
	HistoryLimits      StructuralHistoryLimits
	SeedLimits         crdt.StructuralSeedLimits
	Limits             structural.Limits
}

type StructuralEditorEpochReceipt struct {
	Contract                                            string
	Grammar                                             string
	Binding                                             migrationintent.StructuralActivationBinding
	SeedActivationCID, SeedSHA256, SeedCheckpointSHA256 string
	ChangeID, RawSHA256, PayloadSHA256                  string
	NativeParents                                       []string
	State                                               string
	NativeRecordObserved                                bool
	CurrentWriterCheckedAtAdmission                     bool
	ProjectionQualified                                 bool
}

func structuralEditorEpochRequestValid(request StructuralEditorEpochRequest) bool {
	return structuralHistoryID(request.SeedActivationCID) &&
		migrationintent.ValidID(request.ExpectedSeedSHA256) && request.HistoryLimits.valid() &&
		request.SeedLimits.Valid() && structuralSeedCellLimits(request.Limits)
}

func structuralEditorEpochReceipt(entry *migrationintent.PreparedStructuralActivation,
	manifest structuralEditorEpochManifest, state string, stored, writerChecked bool) *StructuralEditorEpochReceipt {
	return &StructuralEditorEpochReceipt{
		Contract: StructuralEditorEpochContract, Grammar: structural.EditorLifecycleDataVersion,
		Binding: entry.Binding, SeedActivationCID: manifest.SeedActivationCID,
		SeedSHA256: manifest.SeedSHA256, SeedCheckpointSHA256: manifest.SeedCheckpointSHA256,
		ChangeID: entry.ChangeID, RawSHA256: entry.RawSHA256, PayloadSHA256: entry.PayloadSHA256,
		NativeParents: append([]string(nil), entry.NativeParents...), State: state,
		NativeRecordObserved: stored, CurrentWriterCheckedAtAdmission: writerChecked,
		ProjectionQualified: false,
	}
}

func (o *Object) structuralEditorEpochFinalReceiptLocked(ctx context.Context, tree objecttree.ObjectTree,
	journal *migrationintent.Store, entry *migrationintent.PreparedStructuralActivation,
	manifest structuralEditorEpochManifest, state string, stored bool) (*StructuralEditorEpochReceipt, error) {
	if err := o.structuralActivationOwnerLocked(ctx, tree, journal, entry.Binding); err != nil {
		if stored {
			return structuralEditorEpochReceipt(entry, manifest, "outcome-pending", true, false),
				errors.Join(ErrStructuralActivationPending, err)
		}
		return nil, err
	}
	return structuralEditorEpochReceipt(entry, manifest, state, stored, true), nil
}

func (o *Object) structuralEditorEpochVerifyPreparedLocked(ctx context.Context,
	entry *migrationintent.PreparedStructuralActivation, request StructuralEditorEpochRequest) (
	structuralEditorEpochManifest, error) {
	var empty structuralEditorEpochManifest
	if entry == nil || entry.Binding != request.Binding || entry.SeedSHA256 != request.ExpectedSeedSHA256 ||
		entry.RawSHA256 != migrationintent.Digest(entry.Raw) ||
		entry.PayloadSHA256 != migrationintent.Digest(entry.Payload) {
		return empty, migrationintent.ErrStructuralActivationCollision
	}
	manifest, err := structuralEditorEpochParse(entry.Payload)
	if err != nil {
		return empty, err
	}
	if manifest.AccountID != entry.Binding.AccountID ||
		manifest.Scope.SpaceID != entry.Binding.SpaceID || manifest.Scope.ObjectID != entry.Binding.ObjectID ||
		manifest.OperationID != entry.Binding.OperationID || manifest.SeedActivationCID != request.SeedActivationCID ||
		manifest.SeedSHA256 != entry.SeedSHA256 ||
		!structuralHistorySameSet(manifest.NativeParents, entry.NativeParents) {
		return empty, migrationintent.ErrStructuralActivationCollision
	}
	raw := &treechangeproto.RawTreeChangeWithId{Id: entry.ChangeID, RawChange: entry.Raw}
	change, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), o.tree.Header()).Unmarshall(raw, true)
	if err != nil {
		return empty, err
	}
	if change.Id != entry.ChangeID || change.Identity == nil ||
		!change.Identity.Equals(o.signKey.GetPublic()) || change.IsSnapshot || change.IsDerived ||
		change.ReadKeyId == "" || change.SnapshotId != o.tree.Header().Id ||
		change.DataType != StructuralEditorEpochDataset || change.Timestamp != entry.Timestamp ||
		!structuralHistorySameSet(change.PreviousIds, entry.NativeParents) {
		return empty, ErrStructuralEditorEpoch
	}
	if err = commitguard.CheckPreparedPayload(ctx, o.tree, o.signKey.GetPublic(), raw,
		entry.Payload, StructuralEditorEpochDataset, entry.Timestamp); err != nil {
		return empty, err
	}
	return manifest, nil
}

func (o *Object) structuralEditorEpochFreshLocked(ctx context.Context, request StructuralEditorEpochRequest) (
	structuralEditorEpochManifest, error) {
	var empty structuralEditorEpochManifest
	if o.applyGap || o.replaying {
		return empty, ErrStructuralLegacyUnsettled
	}
	prefix, err := o.verifyStructuralActivationPrefixLocked(ctx, request.SeedActivationCID,
		request.HistoryLimits, request.SeedLimits)
	if err != nil {
		return empty, err
	}
	if prefix.manifest.SeedSHA256 != request.ExpectedSeedSHA256 {
		return empty, ErrStructuralActivationSeedChanged
	}
	covered := make(map[string]bool, len(prefix.history.Ancestors))
	for _, id := range prefix.history.Ancestors {
		covered[id] = true
	}
	for _, record := range prefix.history.Records {
		if record.Node.DataType == StructuralEditorEpochDataset {
			return empty, ErrStructuralEditorEpochAmbiguous
		}
		if !covered[record.Node.ChangeID] && record.Node.Editor != nil {
			return empty, ErrStructuralEditorEpochInterveningEdit
		}
		if !covered[record.Node.ChangeID] && !record.Root {
			native, readErr := o.tree.GetChange(record.Node.ChangeID)
			if readErr != nil || native == nil || native.Id != record.Node.ChangeID || native.IsSnapshot {
				return empty, errors.Join(ErrStructuralEditorEpoch, readErr)
			}
		}
	}
	seed, err := structuralBuildNativeEditorSeed(prefix, request.SeedLimits, request.Limits)
	if err != nil {
		return empty, err
	}
	manifest := structuralEditorEpochManifest{
		Contract: StructuralEditorEpochContract, Grammar: structural.EditorLifecycleDataVersion,
		AccountID: request.Binding.AccountID, Scope: prefix.history.Scope,
		OperationID: request.Binding.OperationID, SeedActivationCID: request.SeedActivationCID,
		SeedSHA256: request.ExpectedSeedSHA256, SeedCheckpointSHA256: seed.checkpointSHA256,
		NativeParents: append([]string(nil), prefix.history.Frontier...),
	}
	if !structuralEditorEpochManifestValid(manifest) {
		return empty, ErrStructuralEditorEpoch
	}
	return manifest, nil
}

// Prepare signs and durably reserves the FIRST exact native control envelope,
// but never appends it. The seed is independently replayed from its signed
// ancestors and checked against current editor semantics before reservation.
func (o *Object) PrepareStructuralEditorEpoch(ctx context.Context, journal *migrationintent.Store,
	request StructuralEditorEpochRequest) (*StructuralEditorEpochReceipt, error) {
	if ctx == nil || o == nil || o.tree == nil || !structuralEditorEpochRequestValid(request) {
		return nil, ErrStructuralEditorEpoch
	}
	tree := o.tree
	tree.Lock()
	defer tree.Unlock()
	if err := o.structuralActivationOwnerLocked(ctx, tree, journal, request.Binding); err != nil {
		return nil, err
	}
	entry, err := journal.LoadStructuralActivation(ctx, request.Binding)
	if err == nil {
		manifest, err := o.structuralEditorEpochVerifyPreparedLocked(ctx, entry, request)
		if err != nil {
			return nil, err
		}
		if err = journal.EnsureDurable(ctx); err != nil {
			return nil, err
		}
		if err = o.structuralActivationOwnerLocked(ctx, tree, journal, request.Binding); err != nil {
			return nil, err
		}
		found, err := o.structuralActivationStoredLocked(ctx, entry)
		if err != nil {
			return nil, err
		}
		if found {
			return o.structuralEditorEpochFinalReceiptLocked(ctx, tree, journal, entry, manifest, "stored-awaiting-projection", true)
		}
		if o.applyGap || o.replaying || !structuralHistorySameSet(entry.NativeParents, tree.Heads()) {
			return o.structuralEditorEpochFinalReceiptLocked(ctx, tree, journal, entry, manifest, "obsolete", false)
		}
		if _, _, err = commitguard.PreparedContext(ctx, tree, o.signKey.GetPublic(),
			&treechangeproto.RawTreeChangeWithId{Id: entry.ChangeID, RawChange: entry.Raw}); err != nil {
			return nil, err
		}
		return o.structuralEditorEpochFinalReceiptLocked(ctx, tree, journal, entry, manifest, "prepared", false)
	}
	if !errors.Is(err, migrationintent.ErrNotFound) {
		return nil, err
	}
	manifest, err := o.structuralEditorEpochFreshLocked(ctx, request)
	if err != nil {
		return nil, err
	}
	payload, err := structuralEditorEpochEncode(manifest)
	if err != nil {
		return nil, err
	}
	timestamp := ts(0)
	raw, err := tree.PrepareChange(objecttree.SignableChangeContent{
		Data: payload, Key: o.signKey, ShouldBeEncrypted: true, DataType: StructuralEditorEpochDataset, Timestamp: timestamp,
	})
	if err != nil {
		return nil, err
	}
	if raw == nil || raw.Id == "" || len(raw.RawChange) == 0 || len(raw.RawChange) > migrationintent.StructuralActivationRawBytes {
		return nil, ErrStructuralHistoryBound
	}
	entry = &migrationintent.PreparedStructuralActivation{
		Contract: migrationintent.StructuralActivationJournalContract, Binding: request.Binding,
		SeedSHA256: manifest.SeedSHA256, NativeParents: append([]string(nil), manifest.NativeParents...),
		ChangeID: raw.Id, Raw: bytes.Clone(raw.RawChange), Payload: bytes.Clone(payload),
		RawSHA256: migrationintent.Digest(raw.RawChange), PayloadSHA256: migrationintent.Digest(payload), Timestamp: timestamp,
	}
	entry.Fingerprint, err = journal.StructuralActivationFingerprint(entry.Binding, entry.SeedSHA256, entry.NativeParents, entry.Payload)
	if err != nil {
		return nil, err
	}
	if _, err = o.structuralEditorEpochVerifyPreparedLocked(ctx, entry, request); err != nil {
		return nil, err
	}
	entry, err = journal.ReserveStructuralActivation(ctx, entry)
	if err != nil {
		return nil, err
	}
	if err = o.structuralActivationOwnerLocked(ctx, tree, journal, request.Binding); err != nil {
		return nil, err
	}
	manifest, err = o.structuralEditorEpochVerifyPreparedLocked(ctx, entry, request)
	if err != nil {
		return nil, err
	}
	if !structuralHistorySameSet(entry.NativeParents, tree.Heads()) {
		return nil, ErrStructuralActivationSeedChanged
	}
	if _, _, err = commitguard.PreparedContext(ctx, tree, o.signKey.GetPublic(),
		&treechangeproto.RawTreeChangeWithId{Id: entry.ChangeID, RawChange: entry.Raw}); err != nil {
		return nil, err
	}
	return o.structuralEditorEpochFinalReceiptLocked(ctx, tree, journal, entry, manifest, "prepared", false)
}

// Commit rechecks the complete native seed, current writer and exact parents,
// then uses the existing prepared native append guard. A returned stored record
// is still not a qualified editor projection; read/replay must verify it.
func (o *Object) CommitStructuralEditorEpoch(ctx context.Context, journal *migrationintent.Store,
	request StructuralEditorEpochRequest) (*StructuralEditorEpochReceipt, error) {
	if ctx == nil || o == nil || o.tree == nil || !structuralEditorEpochRequestValid(request) {
		return nil, ErrStructuralEditorEpoch
	}
	tree := o.tree
	tree.Lock()
	defer tree.Unlock()
	if err := o.structuralActivationOwnerLocked(ctx, tree, journal, request.Binding); err != nil {
		return nil, err
	}
	entry, err := journal.LoadStructuralActivation(ctx, request.Binding)
	if err != nil {
		return nil, err
	}
	manifest, err := o.structuralEditorEpochVerifyPreparedLocked(ctx, entry, request)
	if err != nil {
		return nil, err
	}
	found, err := o.structuralActivationStoredLocked(ctx, entry)
	if err != nil {
		return nil, err
	}
	if found {
		return o.structuralEditorEpochFinalReceiptLocked(ctx, tree, journal, entry, manifest, "stored-awaiting-projection", true)
	}
	if !structuralHistorySameSet(entry.NativeParents, tree.Heads()) {
		observed, observeErr := o.structuralEditorEpochFinalReceiptLocked(ctx, tree, journal, entry, manifest, "obsolete", false)
		if observeErr != nil {
			return observed, observeErr
		}
		return observed, migrationintent.ErrObsolete
	}
	fresh, err := o.structuralEditorEpochFreshLocked(ctx, request)
	if err != nil {
		return nil, err
	}
	payload, err := structuralEditorEpochEncode(fresh)
	if err != nil || !bytes.Equal(payload, entry.Payload) {
		return nil, errors.Join(ErrStructuralActivationSeedChanged, err)
	}
	if err = journal.EnsureDurable(ctx); err != nil {
		return nil, err
	}
	if err = o.structuralActivationOwnerLocked(ctx, tree, journal, request.Binding); err != nil {
		return nil, err
	}
	raw := &treechangeproto.RawTreeChangeWithId{Id: entry.ChangeID, RawChange: bytes.Clone(entry.Raw)}
	appendCtx, _, err := commitguard.PreparedContext(ctx, tree, o.signKey.GetPublic(), raw)
	if err != nil {
		return nil, err
	}
	_, err = tree.AddRawChanges(appendCtx, objecttree.RawChangesPayload{
		NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw},
	})
	if err != nil {
		o.setApplyGap(true)
		return structuralEditorEpochReceipt(entry, manifest, "outcome-pending", false, true),
			errors.Join(ErrStructuralActivationPending, err)
	}
	if err = o.structuralActivationOwnerLocked(ctx, tree, journal, request.Binding); err != nil {
		return structuralEditorEpochReceipt(entry, manifest, "outcome-pending", false, false),
			errors.Join(ErrStructuralActivationPending, err)
	}
	found, err = o.structuralActivationStoredLocked(ctx, entry)
	if err != nil || !found {
		o.setApplyGap(true)
		return structuralEditorEpochReceipt(entry, manifest, "outcome-pending", false, true),
			errors.Join(ErrStructuralActivationPending, err)
	}
	return o.structuralEditorEpochFinalReceiptLocked(ctx, tree, journal, entry, manifest, "stored-awaiting-projection", true)
}

func (o *Object) StructuralEditorEpochStatus(ctx context.Context, journal *migrationintent.Store,
	request StructuralEditorEpochRequest) (*StructuralEditorEpochReceipt, error) {
	if ctx == nil || o == nil || o.tree == nil || !structuralEditorEpochRequestValid(request) {
		return nil, ErrStructuralEditorEpoch
	}
	tree := o.tree
	tree.Lock()
	defer tree.Unlock()
	if err := o.structuralActivationOwnerLocked(ctx, tree, journal, request.Binding); err != nil {
		return nil, err
	}
	entry, err := journal.LoadStructuralActivation(ctx, request.Binding)
	if err != nil {
		return nil, err
	}
	manifest, err := o.structuralEditorEpochVerifyPreparedLocked(ctx, entry, request)
	if err != nil {
		return nil, err
	}
	found, err := o.structuralActivationStoredLocked(ctx, entry)
	if err != nil {
		return nil, err
	}
	if found {
		return o.structuralEditorEpochFinalReceiptLocked(ctx, tree, journal, entry, manifest, "stored-awaiting-projection", true)
	}
	if o.applyGap || o.replaying || !structuralHistorySameSet(entry.NativeParents, tree.Heads()) {
		return o.structuralEditorEpochFinalReceiptLocked(ctx, tree, journal, entry, manifest, "obsolete", false)
	}
	if _, _, err = commitguard.PreparedContext(ctx, tree, o.signKey.GetPublic(),
		&treechangeproto.RawTreeChangeWithId{Id: entry.ChangeID, RawChange: entry.Raw}); err != nil {
		return nil, err
	}
	return o.structuralEditorEpochFinalReceiptLocked(ctx, tree, journal, entry, manifest, "prepared", false)
}
