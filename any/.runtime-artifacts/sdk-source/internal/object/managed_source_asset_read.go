package object

import (
	"context"

	"github.com/anyproto/any-store/v2/query"
	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/anyproto/any-sync-sdk/space"
)

// Writes continue to call managedSourceAssetProofsLocked and require the full
// bounded history. Only these read helpers may use the identity-only stream.
func (o *Object) managedSourceAssetReadProofsLocked(ctx context.Context, wanted map[string]bool) (map[string]string, error) {
	identity, err := managedsource.VerifyRoot(o.tree.Header())
	if err != nil {
		return nil, err
	}
	snapshot, err := o.captureManagedSourceForCurrentReaderLocked(ctx, identity, wanted)
	if err != nil {
		return nil, err
	}
	if !snapshot.HasBootstrap || len(snapshot.PendingOperations) > 0 {
		return nil, managedsource.ErrUnknown
	}
	return snapshot.AssetProofs, nil
}

func (o *Object) readManagedSourceAssetLocked(ctx context.Context, id string) (space.ManagedAssetReference, []byte, error) {
	aclHead, err := o.structuralSourceReaderFenceLocked(ctx, o.tree, "")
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
	proofs, err := o.managedSourceAssetReadProofsLocked(ctx, map[string]bool{id: true})
	if err != nil {
		return space.ManagedAssetReference{}, nil, err
	}
	if err = o.checkManagedSourceAssetRowLocked(proofs, row); err != nil {
		return space.ManagedAssetReference{}, nil, err
	}
	record, err := parseManagedAsset(row.GetStringBytes(managedAssetField), row.Get(managedAssetContentField),
		id, o.spaceId, o.tree.Id(), "", true)
	if err != nil {
		return space.ManagedAssetReference{}, nil, err
	}
	if _, err = o.structuralSourceReaderFenceLocked(ctx, o.tree, aclHead); err != nil {
		return space.ManagedAssetReference{}, nil, err
	}
	return record.Ref, record.Data, nil
}

func (o *Object) listManagedSourceAssetsLocked(ctx context.Context, after string, limit int) (space.ManagedAssetPage, error) {
	page := space.ManagedAssetPage{Assets: []space.ManagedAssetReference{}}
	aclHead, err := o.structuralSourceReaderFenceLocked(ctx, o.tree, "")
	if err != nil {
		return page, err
	}
	identity, err := managedsource.VerifyRoot(o.tree.Header())
	if err != nil {
		return page, err
	}
	wanted, rowProofs := map[string]bool{}, map[string]string{}
	err = func() error {
		coll, openErr := o.ctrl.PeekCollection(ctx, commitguard.ManagedAssetDataset)
		if openErr != nil || coll == nil {
			return openErr
		}
		var filter query.Filter
		if after != "" {
			filter = query.Key{Path: []string{crdt.IdField}, Filter: query.NewComp(query.CompOpGt, after)}
		}
		rows, openErr := coll.Find(filter).Sort(crdt.IdField).Limit(uint(limit + 1)).Iter(ctx)
		if openErr != nil {
			return openErr
		}
		defer rows.Close()
		for rows.Next() {
			if len(page.Assets) == limit {
				page.NextAfterID = &page.Assets[limit-1].FileID
				break
			}
			row, readErr := rows.Doc()
			if readErr != nil {
				return readErr
			}
			value := row.Value()
			id := value.GetString(crdt.IdField)
			fingerprint, readErr := managedSourceAssetFingerprint(identity, o.tree.Id(), id,
				value.GetStringBytes(managedAssetField), value.Get(managedAssetContentField))
			if readErr != nil {
				return readErr
			}
			record, readErr := parseManagedAsset(value.GetStringBytes(managedAssetField), value.Get(managedAssetContentField),
				id, o.spaceId, o.tree.Id(), "", false)
			if readErr != nil {
				return readErr
			}
			wanted[id], rowProofs[id] = true, fingerprint
			page.Assets = append(page.Assets, record.Ref)
		}
		return rows.Err()
	}()
	if err != nil {
		return space.ManagedAssetPage{}, err
	}
	// The native stream runs to completion for every returned ID before any
	// page is released. Pagination is not permission to accept an early match.
	proofs, err := o.managedSourceAssetReadProofsLocked(ctx, wanted)
	if err != nil {
		return space.ManagedAssetPage{}, err
	}
	for id, fingerprint := range rowProofs {
		if proofs[id] == "" || proofs[id] != fingerprint {
			return space.ManagedAssetPage{}, managedsource.ErrUnknown
		}
	}
	if _, err = o.structuralSourceReaderFenceLocked(ctx, o.tree, aclHead); err != nil {
		return space.ManagedAssetPage{}, err
	}
	return page, nil
}
