//go:build pinkha_loaded_account_witness

package application

import (
	"context"
	"errors"
	"reflect"

	"github.com/anyproto/anytype-heart/core/pinkha/localstorewitness"
	"github.com/anyproto/anytype-heart/pkg/lib/anyblockjson/storeresolver"
)

// LoadedAccountSourceCheckpoint contains only immutable native receipt
// metadata. Only a completed real capture can construct a usable checkpoint;
// it is not deserialized from a caller's JSON or a retained source directory.
type LoadedAccountSourceCheckpoint struct {
	accountID          string
	spaceID            string
	source             LoadedAccountWitnessReceipt
	inventory          localstorewitness.NativeTreeInventoryReceipt
	bundledDefinitions []storeresolver.BundledDefinitionReceipt
	complete           bool
}

// SourceCheckpoint drops account rows, object snapshots and file buffers. It
// retains only receipt metadata and a bounded (at most 16 MiB) set of compiled
// native definitions; it never keeps the captured Space alive in native memory.
func (w *LoadedAccountSpaceWitness) SourceCheckpoint() (*LoadedAccountSourceCheckpoint, error) {
	if w == nil || !w.complete || w.source == nil || w.inventory == nil {
		return nil, ErrLoadedAccountSpaceWitness
	}
	receipt, err := w.Receipt()
	if err != nil {
		return nil, err
	}
	if !receipt.AccountSessionAuthorizedAtFinalCapture ||
		!receipt.CapturedSnapshotsBoundToUnchangedCheckpoint ||
		!receipt.AllNativeHeadRowsAccounted {
		return nil, ErrLoadedAccountSpaceWitness
	}
	var definitions []storeresolver.BundledDefinitionReceipt
	if w.resolver != nil {
		captured, err := w.resolver.BundledDefinitions()
		if err != nil {
			return nil, err
		}
		for _, definition := range captured {
			definitions = append(definitions, definition.Receipt())
		}
	}
	return &LoadedAccountSourceCheckpoint{
		accountID: w.source.accountID, spaceID: w.inventory.SpaceID(),
		source: receipt.Source, inventory: receipt.Inventory, bundledDefinitions: definitions, complete: true,
	}, nil
}

// RevalidateLoadedAccountSource performs a new real account/session/ACL/native
// read. It compares the original receipt's exact owner, directory, generation,
// opaque row witness and tree inventory. A detached checkpoint never supplies
// authorization, and success here supplies no semantic or destination permit.
// This is a point-in-time native read, not a lock held across another engine.
func (s *Service) RevalidateLoadedAccountSource(ctx context.Context, token string, expected *LoadedAccountSourceCheckpoint) error {
	if s == nil || ctx == nil || expected == nil || !expected.complete ||
		expected.accountID == "" || expected.spaceID == "" {
		return ErrLoadedAccountSpaceWitness
	}
	current, err := s.CaptureLoadedAccountWitness(ctx, token, LoadedAccountWitnessRequest{
		AccountID: expected.accountID, SpaceID: expected.spaceID, Limits: localstorewitness.DefaultLimits(),
	})
	if err != nil {
		return err
	}
	source, err := current.Receipt()
	if err != nil {
		return err
	}
	inventory, err := current.PrivateWitness().NativeTreeIdentities(ctx)
	if err != nil {
		return err
	}
	receipt, err := inventory.Receipt()
	if err != nil {
		return err
	}
	if err := ctx.Err(); err != nil {
		return err
	}
	if !reflect.DeepEqual(expected.source, source) || !reflect.DeepEqual(expected.inventory, receipt) {
		return loadedAccountSpaceWitnessCheckpointChangedError{}
	}
	if err := storeresolver.ValidateBundledDefinitionReceipts(expected.bundledDefinitions); err != nil {
		return errors.Join(loadedAccountSpaceWitnessCheckpointChangedError{}, err)
	}
	return nil
}
