package object

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"strings"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-store/v2/query"
	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync-sdk/internal/schema"
	"github.com/anyproto/any-sync-sdk/space"
)

const (
	managedAssetField        = "asset"
	managedAssetContentField = "content"
	managedAssetVersionV1    = "managed-asset-v1"
	managedAssetVersion      = "managed-asset-v2"
	managedAssetLegacyLimit  = 64 << 10
	managedAssetRecordLimit  = 100 << 10
)

type managedAssetMutationKey struct{}

var errManagedAssetReplay = errors.New("managed asset verified original already exists")

type managedAssetRecord struct {
	Ref           space.ManagedAssetReference
	MutationID    string
	AccountID     string
	SpaceID       string
	EditorVersion string
	Data          []byte `json:"Data,omitempty"`
}

func managedAssetID(account, spaceID, root, mutation string) string {
	binding := strings.Join([]string{"pinkha-managed-asset-v1", account, spaceID, root, mutation}, "\x00")
	digest := sha256.Sum256([]byte(binding))
	return hex.EncodeToString(digest[:])
}

// The v1 form encoded up to 64 KiB inside its metadata. The v2 form
// carries native binary alongside metadata in the same signed record.
func parseManagedAsset(metadata []byte, content *anyenc.Value, id, spaceID, root, author string, verify bool) (managedAssetRecord, error) {
	var record managedAssetRecord
	limit := 4 << 10
	if content == nil {
		limit = managedAssetRecordLimit
	}
	if len(metadata) == 0 || len(metadata) > limit ||
		json.Unmarshal(metadata, &record) != nil || !space.ValidManagedAssetID(id) ||
		record.Ref.FileID != id || record.Ref.ObjectID != root ||
		record.SpaceID != spaceID || record.AccountID == "" ||
		(author != "" && record.AccountID != author) ||
		id != managedAssetID(record.AccountID, spaceID, root, record.MutationID) {
		return managedAssetRecord{}, space.ErrManagedAssetInvalid
	}
	upload := space.ManagedAssetUpload{MutationID: record.MutationID, Name: record.Ref.Name,
		Mime: record.Ref.Mime, Size: record.Ref.Size, SHA256: record.Ref.SHA256, IfVersion: record.EditorVersion, Consent: true}
	if content != nil {
		if content.Type() != anyenc.TypeBinary || len(record.Data) != 0 {
			return managedAssetRecord{}, space.ErrManagedAssetInvalid
		}
		record.Data = content.GetBytes()
	} else if upload.Size > managedAssetLegacyLimit {
		return managedAssetRecord{}, space.ErrManagedAssetInvalid
	}
	if upload.Validate() != nil || int64(len(record.Data)) != upload.Size ||
		((verify || content == nil) && upload.ValidateContent(record.Data) != nil) {
		return managedAssetRecord{}, space.ErrManagedAssetInvalid
	}
	return record, nil
}

type managedAssetHandler struct{ crdt.DefaultHandler }

func ManagedAssetRegistration() crdt.HandlerReg {
	return crdt.HandlerReg{Name: commitguard.ManagedAssetDataset, Handler: managedAssetHandler{},
		Schema: schema.Dataset{Dynamic: true}, SkipHistory: true}
}

func (managedAssetHandler) BeforeCreate(ctx *crdt.ChangeCtx, record *crdt.RecordChange, _ *crdt.Sink) error {
	change := ctx.Change
	if change == nil || change.Creator == "" ||
		len(change.Records) != 1 || !record.Upsert || len(record.Ops) != 1 {
		return crdt.ErrValidation
	}
	op := record.Ops[0]
	if op.Type != crdt.OpSet || op.Payload == nil {
		return crdt.ErrValidation
	}
	var metadata []byte
	var content *anyenc.Value
	switch change.DataVersion {
	case managedAssetVersionV1:
		if len(op.Path) != 1 || op.Path[0] != managedAssetField {
			return crdt.ErrValidation
		}
		metadata = op.Payload.GetStringBytes()
	case managedAssetVersion:
		fields := op.Payload.GetObject()
		if len(op.Path) != 0 || fields == nil || fields.Len() != 2 ||
			op.Payload.Get(managedAssetContentField) == nil {
			return crdt.ErrValidation
		}
		metadata, content = op.Payload.GetStringBytes(managedAssetField), op.Payload.Get(managedAssetContentField)
	default:
		return crdt.ErrValidation
	}
	_, err := parseManagedAsset(metadata, content, record.Id, change.SpaceId, change.ObjectId, change.Creator, true)
	return err
}

func (managedAssetHandler) BeforeModify(ctx *crdt.ChangeCtx, _ *crdt.RecordChange, _ *crdt.Op, _ *crdt.Sink) error {
	if ctx.Before != nil && ctx.Before.Get(managedAssetField) != nil {
		return crdt.ErrValidation
	}
	return nil
}

func (managedAssetHandler) BeforeDelete(*crdt.ChangeCtx, *crdt.RecordChange, *crdt.Sink) error {
	return crdt.ErrValidation
}

func (o *Object) AttachManagedAsset(ctx context.Context, upload space.ManagedAssetUpload, data []byte, sequence *uint64) (space.ManagedAssetReference, error) {
	if upload.Validate() != nil || upload.ValidateContent(data) != nil {
		return space.ManagedAssetReference{}, space.ErrManagedAssetInvalid
	}
	if !o.managedAssetClass() || o.signKey == nil {
		return space.ManagedAssetReference{}, space.ErrUnsupported
	}
	treeID, account := o.tree.Id(), o.signKey.GetPublic().Account()
	id := managedAssetID(account, o.spaceId, treeID, upload.MutationID)
	record := managedAssetRecord{Ref: space.ManagedAssetReference{FileID: id, ObjectID: treeID,
		Name: upload.Name, Mime: upload.Mime, Size: upload.Size, SHA256: upload.SHA256},
		MutationID: upload.MutationID, AccountID: account, SpaceID: o.spaceId,
		EditorVersion: upload.IfVersion}
	encoded, err := json.Marshal(record)
	if err != nil {
		return space.ManagedAssetReference{}, err
	}

	// The signed record itself is the durable native intent. The check and
	// append share the same tree lock and final current-writer storage fence.
	arena := &anyenc.Arena{}
	payload := arena.NewObject()
	payload.Set(managedAssetField, arena.NewStringBytes(encoded))
	payload.Set(managedAssetContentField, arena.NewBinary(data))
	ch := crdt.Change{Dataset: commitguard.ManagedAssetDataset, DataVersion: managedAssetVersion,
		Records: []crdt.RecordChange{{Id: id, Upsert: true, Ops: []crdt.Op{
			{Type: crdt.OpSet, Payload: payload},
		}}}}
	private := context.WithValue(ctx, managedAssetMutationKey{}, true)
	_, err = o.localWriteIf(private, ch, nil, nil, true, func(ctx context.Context, ctrl *crdt.Controller) error {
		sourceProofs, proofErr := o.managedSourceAssetProofsLocked(ctx)
		if proofErr != nil {
			return proofErr
		}
		old, err := ctrl.Lookup(ctx, commitguard.ManagedAssetDataset, id)
		if err != nil {
			return err
		}
		if old != nil {
			if proofErr = o.checkManagedSourceAssetRowLocked(sourceProofs, old); proofErr != nil {
				return proofErr
			}
			existing, err := parseManagedAsset(old.GetStringBytes(managedAssetField), old.Get(managedAssetContentField), id, o.spaceId, treeID, account, true)
			if err != nil || existing.Ref != record.Ref || existing.EditorVersion != upload.IfVersion ||
				!bytes.Equal(existing.Data, data) {
				return space.ErrManagedAssetConflict
			}
			if err := commitguard.CheckCurrentWrite(ctx, o.tree, o.signKey.GetPublic()); err != nil {
				return err
			}
			return errManagedAssetReplay
		}
		if sequence == nil {
			return space.ErrManagedAssetStale
		}
		changed, err := ctrl.ChangedSince(ctx, "editor_blocks", *sequence)
		if changed {
			return space.ErrManagedAssetStale
		}
		return err
	})
	if err != nil && !errors.Is(err, errManagedAssetReplay) {
		return space.ManagedAssetReference{}, err
	}
	readback, actual, err := o.ReadManagedAsset(ctx, id)
	if err != nil {
		return space.ManagedAssetReference{}, err
	}
	if readback != record.Ref || !bytes.Equal(actual, data) {
		return space.ManagedAssetReference{}, space.ErrManagedAssetConflict
	}
	return readback, nil
}

func (o *Object) ReadManagedAsset(ctx context.Context, id string) (space.ManagedAssetReference, []byte, error) {
	if !o.managedAssetClass() {
		return space.ManagedAssetReference{}, nil, space.ErrUnsupported
	}
	if !space.ValidManagedAssetID(id) {
		return space.ManagedAssetReference{}, nil, space.ErrManagedAssetInvalid
	}
	o.tree.Lock()
	defer o.tree.Unlock()
	if err := o.GuardReadyLocked(ctx); err != nil {
		return space.ManagedAssetReference{}, nil, err
	}
	if o.tree.ChangeInfo().ChangeType == managedsource.ChangeType {
		return o.readManagedSourceAssetLocked(ctx, id)
	}
	sourceProofs, err := o.managedSourceAssetProofsLocked(ctx)
	if err != nil {
		return space.ManagedAssetReference{}, nil, err
	}
	row, err := o.ctrl.Lookup(ctx, commitguard.ManagedAssetDataset, id)
	if err != nil {
		return space.ManagedAssetReference{}, nil, err
	}
	if row == nil {
		return space.ManagedAssetReference{}, nil, space.ErrNotFound
	}
	if err = o.checkManagedSourceAssetRowLocked(sourceProofs, row); err != nil {
		return space.ManagedAssetReference{}, nil, err
	}
	record, err := parseManagedAsset(row.GetStringBytes(managedAssetField), row.Get(managedAssetContentField), id, o.spaceId, o.tree.Id(), "", true)
	return record.Ref, record.Data, err
}

func (o *Object) ListManagedAssets(ctx context.Context, after string, limit int) (space.ManagedAssetPage, error) {
	page := space.ManagedAssetPage{Assets: []space.ManagedAssetReference{}}
	if !o.managedAssetClass() {
		return page, space.ErrUnsupported
	}
	if limit < 1 || limit > space.ManagedAssetMaximumPage || (after != "" && !space.ValidManagedAssetID(after)) {
		return page, space.ErrManagedAssetInvalid
	}
	o.tree.Lock()
	defer o.tree.Unlock()
	if err := o.GuardReadyLocked(ctx); err != nil {
		return page, err
	}
	if o.tree.ChangeInfo().ChangeType == managedsource.ChangeType {
		return o.listManagedSourceAssetsLocked(ctx, after, limit)
	}
	sourceProofs, err := o.managedSourceAssetProofsLocked(ctx)
	if err != nil {
		return page, err
	}
	coll, err := o.ctrl.PeekCollection(ctx, commitguard.ManagedAssetDataset)
	if err != nil || coll == nil {
		return page, err
	}
	var filter query.Filter
	if after != "" {
		filter = query.Key{Path: []string{crdt.IdField}, Filter: query.NewComp(query.CompOpGt, after)}
	}
	rows, err := coll.Find(filter).Sort(crdt.IdField).Limit(uint(limit + 1)).Iter(ctx)
	if err != nil {
		return page, err
	}
	defer rows.Close()
	for rows.Next() {
		if len(page.Assets) == limit {
			page.NextAfterID = &page.Assets[limit-1].FileID
			break
		}
		row, err := rows.Doc()
		if err != nil {
			return space.ManagedAssetPage{}, err
		}
		value := row.Value()
		if err = o.checkManagedSourceAssetRowLocked(sourceProofs, value); err != nil {
			return space.ManagedAssetPage{}, err
		}
		record, err := parseManagedAsset(value.GetStringBytes(managedAssetField), value.Get(managedAssetContentField),
			value.GetString(crdt.IdField), o.spaceId, o.tree.Id(), "", false)
		if err != nil {
			return space.ManagedAssetPage{}, err
		}
		page.Assets = append(page.Assets, record.Ref)
	}
	return page, rows.Err()
}
