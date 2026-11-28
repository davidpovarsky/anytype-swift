package spaceobjects

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"slices"
	"time"

	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/object"
	"github.com/anyproto/any-sync-sdk/internal/payloads"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/anyproto/any-sync/commonspace/object/tree/treechangeproto"
	"github.com/anyproto/any-sync/util/crypto"
)

// The exact original is loaded from the native private ledger before the
// existing live owner/carrier locking protocol. The original parser rejects
// Variant/VariantOf, so neither an arbitrary file ID nor a rendition is an
// admissible parent. This route never creates a missing payloads root.
func (s *Store) withRenditionOriginal(ctx context.Context, journal *migrationintent.Store,
	binding migrationintent.Binding, spec migrationintent.RenditionSpec,
	action func(*object.Object, *object.Object) error) error {
	if journal == nil || action == nil || spec.Validate() != nil {
		return migrationintent.ErrScope
	}
	original, err := journal.LoadRenditionOriginal(ctx, binding, spec)
	if err != nil {
		return err
	}
	root, err := commitguard.InlineFileRoot(s.spaceId, spec.OwnerObjectID)
	if err != nil {
		return err
	}
	if original.Base() == nil || original.Base().ObjectID != root.Id {
		return migrationintent.ErrCollision
	}
	return s.withInlineFileObjects(ctx, spec.OwnerObjectID, root.Id, func(owner, carrier *object.Object) error {
		if carrier == nil {
			return migrationintent.ErrObsolete
		}
		if carrier.Tree().Header().Id != root.Id || !bytes.Equal(carrier.Tree().Header().RawChange, root.RawChange) {
			return migrationintent.ErrCollision
		}
		if err := carrier.CheckRenditionOriginalLocked(ctx, original); err != nil {
			return err
		}
		return action(owner, carrier)
	})
}

// CheckMigrationRenditionAdmission precedes caller-body reads. Preparation
// repeats these checks under the same native locks before reserving a signed
// change. This observation is not a lock held across the body stream.
func (s *Store) CheckMigrationRenditionAdmission(ctx context.Context, journal *migrationintent.Store,
	binding migrationintent.Binding, spec migrationintent.RenditionSpec) error {
	return s.withRenditionOriginal(ctx, journal, binding, spec, func(owner, carrier *object.Object) error {
		return carrier.CheckRenditionTagLocked(ctx, spec.OwnerObjectID, spec.Original.FileID, spec.Variant, "")
	})
}

func (s *Store) PrepareMigrationRendition(ctx context.Context, journal *migrationintent.Store,
	proposed *migrationintent.Rendition, spec migrationintent.RenditionSpec) (*migrationintent.Rendition, error) {
	if journal == nil || proposed == nil || spec.Validate() != nil {
		return nil, migrationintent.ErrScope
	}
	var result *migrationintent.Rendition
	err := s.withRenditionOriginal(ctx, journal, proposed.Binding, spec, func(owner, carrier *object.Object) error {
		if err := carrier.CheckRenditionTagLocked(ctx, spec.OwnerObjectID, spec.Original.FileID, spec.Variant, ""); err != nil {
			return err
		}
		root := carrier.Tree().Header()
		heads := slices.Clone(carrier.Tree().Heads())
		acl := owner.Tree().AclList()
		entry := *proposed
		entry.ObjectID, entry.RootRaw, entry.OwnerObjectID = root.Id, bytes.Clone(root.RawChange), spec.OwnerObjectID
		entry.OriginalFileID, entry.Variant = spec.Original.FileID, spec.Variant
		entry.ContentSHA256, entry.Size, entry.Timestamp = spec.ContentSHA256, spec.Size, time.Now().Unix()
		var raw *treechangeproto.RawTreeChangeWithId
		err := func() error {
			acl.RLock()
			defer acl.RUnlock()
			if err := ctx.Err(); err != nil {
				return err
			}
			if !acl.AclState().Permissions(s.signKey.GetPublic()).CanWrite() {
				return list.ErrInsufficientPermissions
			}
			if acl.Head() == nil {
				return commitguard.ErrNativeCommitGuard
			}
			entry.ReadKeyID, entry.ACLHeadID = acl.AclState().CurrentReadKeyId(), acl.Head().Id
			readKey, err := acl.AclState().CurrentReadKey()
			if err != nil {
				return err
			}
			key, err := payloads.DeriveEncKey(readKey)
			if err != nil {
				return err
			}
			entry.Payload, err = object.BuildMigrationRenditionPayload(spec, entry.Staged, entry.InlineContent, entry.ReadKeyID, key)
			if err != nil {
				return err
			}
			_, raw, err = objecttree.NewChangeBuilder(crypto.NewKeyStorage(), root).Build(objecttree.BuilderContent{
				TreeHeadIds: heads, AclHeadId: entry.ACLHeadID, SnapshotBaseId: root.Id,
				Unencrypted: true, PrivKey: s.signKey, Content: entry.Payload, Timestamp: entry.Timestamp, DataType: payloads.Dataset,
			})
			return err
		}()
		if err != nil {
			return err
		}
		entry.ChangeID, entry.Raw = raw.Id, bytes.Clone(raw.RawChange)
		ch, err := object.NewCodec().Decode(entry.Payload)
		if err != nil {
			return err
		}
		ch.ChangeId = entry.ChangeID
		entry.RecordIDs, err = crdt.ResolveRecordIds(ch)
		if err != nil {
			return err
		}
		entry.Dependencies = map[string][]string{spec.OwnerObjectID: slices.Clone(owner.Tree().Heads()), root.Id: heads}
		if _, err = object.CheckMigrationRendition(ctx, acl, s.signKey.GetPublic(), &entry, true); err != nil {
			return err
		}
		row, err := carrier.Controller().GuardLookup(ctx, payloads.Dataset, entry.RecordIDs[0])
		if err != nil {
			return err
		}
		if row != nil {
			return migrationintent.ErrCollision
		}
		result, err = journal.ReserveRendition(ctx, &entry)
		return err
	})
	return result, err
}

// MigrationRenditionState reconciles only this exact signed change, after a
// new current original/owner check. Synchronized duplicate tags are errors,
// never successful first-match receipts. No root registration is possible.
func (s *Store) MigrationRenditionState(ctx context.Context, journal *migrationintent.Store,
	e *migrationintent.Rendition, commit bool) (stage, outcome string, err error) {
	if e == nil {
		return "", "", migrationintent.ErrCorrupt
	}
	var spec migrationintent.RenditionSpec
	if json.Unmarshal(e.Spec, &spec) != nil || spec.Validate() != nil {
		return "", "", migrationintent.ErrCorrupt
	}
	stage, outcome = "rendition-prepared", "prepared"
	err = s.withRenditionOriginal(ctx, journal, e.Binding, spec, func(owner, carrier *object.Object) error {
		var err error
		outcome, err = carrier.MigrationRenditionLocked(ctx, e, false)
		if err != nil {
			return err
		}
		if outcome != "prepared" {
			if outcome == "committed" || outcome == "committed_deleted" || outcome == "committed_modified" {
				stage = "rendition-row-committed"
				if e.Staged == nil {
					stage = "complete"
				}
			}
			return nil
		}
		if !inlineSameHeads(owner.Tree().Heads(), e.Dependencies[e.OwnerObjectID]) {
			return migrationintent.ErrObsolete
		}
		if !commit {
			return nil
		}
		outcome, err = carrier.MigrationRenditionLocked(ctx, e, true)
		if err == nil && outcome != "obsolete" {
			stage = "rendition-row-committed"
			if e.Staged == nil {
				stage = "complete"
			}
		}
		return err
	})
	if errors.Is(err, migrationintent.ErrObsolete) || errors.Is(err, commitguard.ErrNativeACLChanged) {
		return stage, "obsolete", nil
	}
	return stage, outcome, err
}

// Full-tier local adoption is enclosed by the same live original/carrier
// locks and unique current tag check. Queue wakeup does not append a new row.
func (s *Store) AdoptMigrationRendition(ctx context.Context, journal *migrationintent.Store,
	e *migrationintent.Rendition, adopt func() error) error {
	if e == nil || e.Staged == nil || adopt == nil {
		return migrationintent.ErrScope
	}
	var spec migrationintent.RenditionSpec
	if json.Unmarshal(e.Spec, &spec) != nil || spec.Validate() != nil {
		return migrationintent.ErrCorrupt
	}
	return s.withRenditionOriginal(ctx, journal, e.Binding, spec, func(owner, carrier *object.Object) error {
		state, err := carrier.MigrationRenditionLocked(ctx, e, false)
		if err != nil {
			return err
		}
		if state != "committed" {
			return migrationintent.ErrObsolete
		}
		return adopt()
	})
}
