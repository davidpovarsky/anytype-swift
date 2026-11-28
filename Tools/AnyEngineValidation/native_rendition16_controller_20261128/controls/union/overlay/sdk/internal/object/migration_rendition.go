package object

import (
	"bytes"
	"context"
	"encoding/hex"
	"encoding/json"
	"errors"
	"slices"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/payloads"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
)

const MigrationRenditionMaximumOwnerFiles = 10000

// BuildMigrationRenditionPayload reuses the existing sealed Variant/VariantOf
// representation and ordinary payloads handler. It does not create/register a
// root, publish a row, inspect MIME content or select an original by size.
func BuildMigrationRenditionPayload(spec migrationintent.RenditionSpec, staged *migrationintent.FilePayload,
	inline []byte, kid string, key crypto.SymKey) ([]byte, error) {
	if err := spec.Validate(); err != nil {
		return nil, err
	}
	if kid == "" || key == nil {
		return nil, commitguard.ErrNativeCommitGuard
	}
	hash, err := hex.DecodeString(spec.ContentSHA256)
	if err != nil {
		return nil, err
	}
	meta := payloads.EncPayload{Name: spec.Name, Mime: spec.Mime, SHA256: hash,
		Variant: spec.Variant, VariantOf: spec.Original.FileID}
	if spec.Size < payloads.InlineMaxSize {
		if staged != nil || int64(len(inline)) != spec.Size || migrationintent.Digest(inline) != spec.ContentSHA256 {
			return nil, migrationintent.ErrFileContent
		}
		meta.Inline = bytes.Clone(inline)
	} else {
		if len(inline) != 0 || staged == nil || staged.Validate() != nil ||
			staged.Size != spec.Size || staged.SHA256 != spec.ContentSHA256 {
			return nil, migrationintent.ErrFileContent
		}
		meta.Key = bytes.Clone(staged.Key)
	}
	sealed, err := payloads.SealEnc(key, meta)
	if err != nil {
		return nil, err
	}
	a := &anyenc.Arena{}
	enc := a.NewObject()
	enc.Set(payloads.EncKeyId, a.NewString(kid))
	enc.Set(payloads.EncKeyCiphertext, a.NewBinary(sealed))
	row := a.NewObject()
	row.Set(payloads.FieldSize, a.NewNumberFloat64(float64(spec.Size)))
	row.Set(payloads.FieldObjectId, a.NewString(spec.OwnerObjectID))
	row.Set(payloads.FieldEnc, enc)
	if staged != nil {
		row.Set(payloads.FieldRootCid, a.NewString(staged.RootCID))
	}
	ch := crdt.Change{Dataset: payloads.Dataset, DataVersion: payloads.HandlerVersion,
		Records: []crdt.RecordChange{{Upsert: true, Ops: []crdt.Op{{Type: crdt.OpSet, Payload: row}}}}}
	if err = (payloads.Handler{}).PreValidateMulti(&ch, nil); err != nil {
		return nil, err
	}
	return NewCodec().Encode(&ch)
}

func renditionNativeSpec(e *migrationintent.Rendition) (migrationintent.RenditionSpec, error) {
	var spec migrationintent.RenditionSpec
	if e == nil || e.Kind != migrationintent.RenditionKind || e.Stage != "file-rendition" ||
		json.Unmarshal(e.Spec, &spec) != nil || spec.Validate() != nil ||
		spec.OwnerObjectID != e.OwnerObjectID || spec.Original.FileID != e.OriginalFileID ||
		spec.Variant != e.Variant || spec.ContentSHA256 != e.ContentSHA256 || spec.Size != e.Size {
		return spec, migrationintent.ErrCorrupt
	}
	if e.Size < payloads.InlineMaxSize {
		if e.Staged != nil || int64(len(e.InlineContent)) != e.Size || migrationintent.Digest(e.InlineContent) != e.ContentSHA256 {
			return spec, migrationintent.ErrCorrupt
		}
	} else if len(e.InlineContent) != 0 || e.Staged == nil || e.Staged.Validate() != nil ||
		e.Staged.Size != e.Size || e.Staged.SHA256 != e.ContentSHA256 ||
		e.Staged.IntentID != e.Binding.IntentID || e.Staged.Fingerprint != e.Fingerprint {
		return spec, migrationintent.ErrCorrupt
	}
	return spec, nil
}

func renditionProof(e *migrationintent.Rendition, spec migrationintent.RenditionSpec) commitguard.RenditionEnvelope {
	proof := commitguard.RenditionEnvelope{
		InlineFileEnvelope: commitguard.InlineFileEnvelope{SpaceID: e.Binding.SpaceID, OwnerID: e.OwnerObjectID,
			ReadKeyID: e.ReadKeyID, Payload: e.Payload, Timestamp: e.Timestamp},
		OriginalFileID: e.OriginalFileID, Variant: e.Variant, Name: spec.Name, Mime: spec.Mime,
		ContentSHA256: e.ContentSHA256, Size: e.Size, InlineContent: bytes.Clone(e.InlineContent),
	}
	if e.Staged != nil {
		proof.RootCID, proof.Key = e.Staged.RootCID, bytes.Clone(e.Staged.Key)
	}
	return proof
}

// CheckMigrationRendition binds native signed bytes, sealed metadata and the
// deterministic record ID to the immutable normalized rendition operation.
func CheckMigrationRendition(ctx context.Context, acl list.AclList, author crypto.PubKey,
	e *migrationintent.Rendition, current bool) (crdt.Change, error) {
	spec, err := renditionNativeSpec(e)
	if err != nil {
		return crdt.Change{}, err
	}
	root := &treechangeproto.RawTreeChangeWithId{Id: e.ObjectID, RawChange: e.RootRaw}
	raw := &treechangeproto.RawTreeChangeWithId{Id: e.ChangeID, RawChange: e.Raw}
	if _, err = commitguard.CheckPreparedRendition(ctx, acl, author, root, raw, renditionProof(e, spec), current); err != nil {
		return crdt.Change{}, err
	}
	envelope, err := objecttree.NewChangeBuilder(crypto.NewKeyStorage(), root).Unmarshall(raw, true)
	if err != nil {
		return crdt.Change{}, err
	}
	if envelope.AclHeadId != e.ACLHeadID ||
		!sameDependencyHeads(map[string][]string{e.ObjectID: envelope.PreviousIds}, map[string][]string{e.ObjectID: e.Dependencies[e.ObjectID]}) {
		return crdt.Change{}, migrationintent.ErrCorrupt
	}
	ch, err := NewCodec().Decode(e.Payload)
	if err != nil {
		return crdt.Change{}, err
	}
	ch.ChangeId, ch.Timestamp = e.ChangeID, e.Timestamp
	ids, err := crdt.ResolveRecordIds(ch)
	if err != nil || len(ids) != 1 || !slices.Equal(ids, e.RecordIDs) || ids[0] == e.OriginalFileID {
		return crdt.Change{}, migrationintent.ErrCorrupt
	}
	return ch, nil
}

// CheckRenditionOriginalLocked uses the unchanged original parsers. Those
// parsers reject any Variant/VariantOf, so a rendition can never become this
// route's original. The Store has already joined the immutable ledger/plan.
func (o *Object) CheckRenditionOriginalLocked(ctx context.Context, original migrationintent.RenditionOriginalRecord) error {
	base := original.Base()
	if base == nil || o.tree == nil || base.ObjectID != o.tree.Id() {
		return migrationintent.ErrScope
	}
	var outcome string
	var err error
	if original.File != nil {
		outcome, err = o.MigrationFileLocked(ctx, original.File, false)
	} else {
		outcome, err = o.MigrationInlineFileLocked(ctx, original.Inline, false)
	}
	if err != nil {
		return err
	}
	if outcome != "committed" {
		return migrationintent.ErrObsolete
	}
	return nil
}

// CheckRenditionTagLocked must run under the same carrier tree lock as the
// final append/current receipt. It scans current materialized rows, including
// synchronized rows which this device's private tag ledger never reserved.
// Ordinary first-match resolveVariant is deliberately not used.
func (o *Object) CheckRenditionTagLocked(ctx context.Context, ownerID, originalID, variant, allowedID string) error {
	if o.tree == nil || o.ctrl == nil || o.signKey == nil || ownerID == "" ||
		originalID == "" || !migrationintent.ValidRenditionTag(variant) {
		return migrationintent.ErrScope
	}
	if err := o.GuardReadyLocked(ctx); err != nil {
		return err
	}
	rows, err := o.ctrl.GuardQuery(ctx, payloads.Dataset, map[string]any{}, MigrationRenditionMaximumOwnerFiles+1)
	if err != nil {
		return err
	}
	if len(rows) > MigrationRenditionMaximumOwnerFiles {
		return migrationintent.ErrScope
	}
	acl := o.tree.AclList()
	acl.RLock()
	defer acl.RUnlock()
	if !acl.AclState().Permissions(o.signKey.GetPublic()).CanWrite() {
		return list.ErrInsufficientPermissions
	}
	matches := 0
	for _, row := range rows {
		if err := ctx.Err(); err != nil {
			return err
		}
		if row.Get(crdt.DeletedAtField) != nil {
			continue
		}
		if row.GetString(payloads.FieldObjectId) != ownerID {
			return migrationintent.ErrCorrupt
		}
		enc := row.Get(payloads.FieldEnc)
		if enc == nil || enc.Get(payloads.EncKeyCiphertext) == nil ||
			enc.Get(payloads.EncKeyCiphertext).Type() != anyenc.TypeBinary {
			return migrationintent.ErrCorrupt
		}
		keys, ok := acl.AclState().Keys()[enc.GetString(payloads.EncKeyId)]
		if !ok || keys.ReadKey == nil {
			return list.ErrNoReadKey
		}
		key, err := payloads.DeriveEncKey(keys.ReadKey)
		if err != nil {
			return err
		}
		meta, err := payloads.UnsealEnc(key, enc.GetBytes(payloads.EncKeyCiphertext))
		if err != nil {
			return err
		}
		if meta.VariantOf == originalID && meta.Variant == variant {
			matches++
			if allowedID == "" || row.GetString("id") != allowedID || matches != 1 {
				return migrationintent.ErrRenditionAmbiguous
			}
		}
	}
	if allowedID != "" && matches != 1 {
		return migrationintent.ErrObsolete
	}
	return ctx.Err()
}

// MigrationRenditionLocked requires the Store's live owner/carrier locks.
// The exact signed CID determines recovery. A later ambiguous synchronized tag
// never produces a migration completion receipt, even if this row is intact.
func (o *Object) MigrationRenditionLocked(ctx context.Context, e *migrationintent.Rendition, commit bool) (string, error) {
	if e == nil || o.tree == nil || o.tree.Id() != e.ObjectID || o.signKey == nil {
		return "", migrationintent.ErrScope
	}
	if o.writeGate != nil {
		if err := o.writeGate(); err != nil {
			return "", err
		}
	}
	if err := o.GuardReadyLocked(ctx); err != nil {
		return "", err
	}
	if o.tree.Header().Id != e.ObjectID || !bytes.Equal(o.tree.Header().RawChange, e.RootRaw) {
		return "", migrationintent.ErrCollision
	}
	if o.plaintextSpecFor(o.tree) == nil || checkPlaintextDataset(o.plaintextSpecFor(o.tree), payloads.Dataset) != nil {
		return "", commitguard.ErrNativeCommitGuard
	}
	found, err := o.tree.Storage().Has(ctx, e.ChangeID)
	if err != nil {
		return "", err
	}
	ch, err := CheckMigrationRendition(ctx, o.tree.AclList(), o.signKey.GetPublic(), e, !found)
	if errors.Is(err, commitguard.ErrNativeACLChanged) {
		return "obsolete", nil
	}
	if err != nil {
		return "", err
	}
	if found {
		stored, err := o.tree.Storage().Get(ctx, e.ChangeID)
		if err != nil {
			return "", err
		}
		if stored.Id != e.ChangeID || !bytes.Equal(stored.RawChange, e.Raw) || stored.AddSeq == 0 {
			return "", migrationintent.ErrCorrupt
		}
		row, err := o.ctrl.GuardLookup(ctx, payloads.Dataset, e.RecordIDs[0])
		if err != nil {
			return "", err
		}
		if row == nil || row.Get(crdt.DeletedAtField) != nil {
			return "committed_deleted", nil
		}
		if !preparedSetsMatch(row, ch.Records[0].Ops) || crdt.GetRecordVersion(row, "id") != crdt.VersionId(stored.OrderId) ||
			row.GetInt(crdt.AddSeqField) <= 0 || row.GetString(payloads.FieldAuthor) != o.signKey.GetPublic().Account() {
			return "committed_modified", nil
		}
		fields := []string{payloads.FieldSize, payloads.FieldObjectId, payloads.FieldEnc}
		if e.Staged != nil {
			fields = append(fields, payloads.FieldRootCid)
		}
		for _, field := range fields {
			if crdt.GetRecordVersion(row, field) != crdt.VersionId(stored.OrderId) {
				return "committed_modified", nil
			}
		}
		if err = o.CheckRenditionTagLocked(ctx, e.OwnerObjectID, e.OriginalFileID, e.Variant, e.RecordIDs[0]); err != nil {
			return "", err
		}
		return "committed", nil
	}
	if !sameDependencyHeads(map[string][]string{e.ObjectID: o.tree.Heads()}, map[string][]string{e.ObjectID: e.Dependencies[e.ObjectID]}) {
		return "obsolete", nil
	}
	if err = o.ctrl.ValidateChange(ch); err != nil {
		return "", err
	}
	if err = o.ctrl.PreValidateLocal(ctx, &ch); err != nil {
		return "", err
	}
	row, err := o.ctrl.GuardLookup(ctx, payloads.Dataset, e.RecordIDs[0])
	if err != nil {
		return "", err
	}
	if row != nil {
		return "", migrationintent.ErrCollision
	}
	if err = o.CheckRenditionTagLocked(ctx, e.OwnerObjectID, e.OriginalFileID, e.Variant, ""); err != nil {
		return "", err
	}
	if !commit {
		return "prepared", nil
	}
	spec, err := renditionNativeSpec(e)
	if err != nil {
		return "", err
	}
	raw := &treechangeproto.RawTreeChangeWithId{Id: e.ChangeID, RawChange: bytes.Clone(e.Raw)}
	appendCtx, _, err := commitguard.PreparedRenditionContext(ctx, o.tree, o.signKey.GetPublic(), raw, renditionProof(e, spec))
	if err != nil {
		return "", err
	}
	_, err = o.tree.AddRawChanges(appendCtx, objecttree.RawChangesPayload{
		NewHeads: []string{raw.Id}, RawChanges: []*treechangeproto.RawTreeChangeWithId{raw}})
	if err != nil {
		o.setApplyGap(true)
		return "", err
	}
	if err = o.replayLocked(context.WithoutCancel(ctx), o.tree); err != nil {
		o.setApplyGap(true)
		return "", err
	}
	return o.MigrationRenditionLocked(ctx, e, false)
}
