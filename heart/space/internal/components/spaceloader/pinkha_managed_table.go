//go:build pinkha_loaded_account_witness

package spaceloader

import (
	"context"

	"github.com/anyproto/any-sync/app"

	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
	"github.com/anyproto/anytype-heart/space/clientspace"
)

// ObserveLoadedTable never invokes WaitLoad, startLoad, BuildSpace or a loader
// callback. Only the existing completed private component is accepted.
func ObserveLoadedTable(ctx context.Context, component app.Component, request contract.Request) (*contract.Observation, error) {
	owner, ok := component.(*spaceLoader)
	if !ok || owner == nil || ctx == nil {
		return nil, contract.ErrUnavailable
	}
	if !owner.mx.TryLock() {
		return nil, contract.ErrBusy
	}
	defer owner.mx.Unlock()
	if owner.ctx == nil || owner.ctx.Err() != nil || owner.loading == nil ||
		owner.space == nil || owner.status == nil || owner.status.SpaceId() != request.SpaceID {
		return nil, contract.ErrUnavailable
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	select {
	case <-owner.loading.loadCh:
	default:
		return nil, contract.ErrBusy
	}
	loaded, loading := owner.space, owner.loading
	result, err := clientspace.ObserveLoadedTable(ctx, loaded, request)
	if err != nil {
		return nil, err
	}
	if owner.ctx.Err() != nil || ctx.Err() != nil || owner.space != loaded ||
		owner.loading != loading || owner.status.SpaceId() != request.SpaceID {
		return nil, contract.ErrOwner
	}
	return result, nil
}

// Separate native writer plumbing; the observation above remains unchanged.
func ManageLoadedTable(ctx context.Context, component app.Component, binding contract.WriterSessionBinding, call contract.WriterCall) (*contract.WriterResult, error) {
	owner, ok := component.(*spaceLoader)
	if !ok || owner == nil || ctx == nil {
		return nil, contract.ErrUnavailable
	}
	if !owner.mx.TryLock() {
		return nil, contract.ErrBusy
	}
	defer owner.mx.Unlock()
	if owner.ctx == nil || owner.ctx.Err() != nil || owner.loading == nil ||
		owner.space == nil || owner.status == nil || owner.status.SpaceId() != call.Scope().SpaceID {
		return nil, contract.ErrUnavailable
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	select {
	case <-owner.loading.loadCh:
	default:
		return nil, contract.ErrBusy
	}
	loaded, loading := owner.space, owner.loading
	result, err := clientspace.ManageLoadedTable(ctx, loaded, binding, call)
	if err != nil {
		return nil, err
	}
	if owner.ctx.Err() != nil || ctx.Err() != nil || owner.space != loaded ||
		owner.loading != loading || owner.status.SpaceId() != call.Scope().SpaceID {
		return nil, contract.ErrOwner
	}
	return result, nil
}

// Separate read-only retrieval path. The original writer methods above remain
// exact. This uses the same native lifetime/loaded-owner gates and has no
// fallback to capture, history, Apply or event publication.
func RetrieveLoadedTableCapture(ctx context.Context, component app.Component, binding contract.WriterSessionBinding, call contract.CaptureRecoveryCall) (*contract.CaptureRecoveryResult, error) {
	owner, ok := component.(*spaceLoader)
	if !ok || owner == nil || ctx == nil {
		return nil, contract.ErrUnavailable
	}
	if !owner.mx.TryLock() {
		return nil, contract.ErrBusy
	}
	defer owner.mx.Unlock()
	if owner.ctx == nil || owner.ctx.Err() != nil || owner.loading == nil ||
		owner.space == nil || owner.status == nil || owner.status.SpaceId() != call.Scope().SpaceID {
		return nil, contract.ErrUnavailable
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	select {
	case <-owner.loading.loadCh:
	default:
		return nil, contract.ErrBusy
	}
	loaded, loading := owner.space, owner.loading
	result, err := clientspace.RetrieveLoadedTableCapture(ctx, loaded, binding, call)
	if err != nil {
		return nil, err
	}
	if owner.ctx.Err() != nil || ctx.Err() != nil || owner.space != loaded ||
		owner.loading != loading || owner.status.SpaceId() != call.Scope().SpaceID {
		return nil, contract.ErrOwner
	}
	return result, nil
}
