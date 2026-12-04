//go:build pinkha_loaded_account_witness

package space

import (
	"context"

	"github.com/anyproto/any-sync/app"

	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
	"github.com/anyproto/anytype-heart/space/internal/spaceprocess/mode"
)

// ObserveLoadedTable admits only the actual service from the held application.
// It reads its existing controller map; Get/getCtrl would start deferred Spaces.
func ObserveLoadedTable(ctx context.Context, component app.Component, request contract.Request) (*contract.Observation, error) {
	owner, ok := component.(*service)
	if !ok || owner == nil || ctx == nil {
		return nil, contract.ErrUnavailable
	}
	if err := request.Validate(); err != nil {
		return nil, err
	}
	if !owner.mu.TryLock() {
		return nil, contract.ErrBusy
	}
	defer owner.mu.Unlock()
	if owner.ctx == nil || owner.ctx.Err() != nil || owner.isClosing.Load() ||
		request.SpaceID == owner.techSpaceId {
		return nil, contract.ErrUnavailable
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	controller := owner.spaceControllers[request.SpaceID]
	if controller == nil || controller.SpaceId() != request.SpaceID || controller.Mode() != mode.ModeLoading {
		return nil, contract.ErrUnavailable
	}
	process := controller.Current()
	// This process comes only from the real private service's controller.
	// The implementations below require their actual private loader/component.
	reader, ok := process.(interface {
		ObserveLoadedTable(context.Context, contract.Request) (*contract.Observation, error)
	})
	if !ok || reader == nil {
		return nil, contract.ErrUnavailable
	}
	result, err := reader.ObserveLoadedTable(ctx, request)
	if err != nil {
		return nil, err
	}
	if owner.ctx.Err() != nil || ctx.Err() != nil || owner.isClosing.Load() ||
		owner.spaceControllers[request.SpaceID] != controller || controller.Current() != process ||
		controller.SpaceId() != request.SpaceID || controller.Mode() != mode.ModeLoading {
		return nil, contract.ErrOwner
	}
	result.Capabilities.AlreadyLoaded = true
	return result, nil
}

// Separate native writer plumbing; the observation above remains unchanged.
func ManageLoadedTable(ctx context.Context, component app.Component, binding contract.WriterSessionBinding, call contract.WriterCall) (*contract.WriterResult, error) {
	owner, ok := component.(*service)
	if !ok || owner == nil || ctx == nil {
		return nil, contract.ErrUnavailable
	}
	if err := call.Validate(); err != nil {
		return nil, err
	}
	if !owner.mu.TryLock() {
		return nil, contract.ErrBusy
	}
	defer owner.mu.Unlock()
	if owner.ctx == nil || owner.ctx.Err() != nil || owner.isClosing.Load() ||
		call.Scope().SpaceID == owner.techSpaceId {
		return nil, contract.ErrUnavailable
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	controller := owner.spaceControllers[call.Scope().SpaceID]
	if controller == nil || controller.SpaceId() != call.Scope().SpaceID || controller.Mode() != mode.ModeLoading {
		return nil, contract.ErrUnavailable
	}
	process := controller.Current()
	// This process comes only from the real private service's controller.
	// The implementations below require their actual private loader/component.
	reader, ok := process.(interface {
		ManageLoadedTable(context.Context, contract.WriterSessionBinding, contract.WriterCall) (*contract.WriterResult, error)
	})
	if !ok || reader == nil {
		return nil, contract.ErrUnavailable
	}
	result, err := reader.ManageLoadedTable(ctx, binding, call)
	if err != nil {
		return nil, err
	}
	if owner.ctx.Err() != nil || ctx.Err() != nil || owner.isClosing.Load() ||
		owner.spaceControllers[call.Scope().SpaceID] != controller || controller.Current() != process ||
		controller.SpaceId() != call.Scope().SpaceID || controller.Mode() != mode.ModeLoading {
		return nil, contract.ErrOwner
	}
	return result, nil
}

// Separate read-only retrieval path. The original writer methods above remain
// exact. This uses the same native lifetime/loaded-owner gates and has no
// fallback to capture, history, Apply or event publication.
func RetrieveLoadedTableCapture(ctx context.Context, component app.Component, binding contract.WriterSessionBinding, call contract.CaptureRecoveryCall) (*contract.CaptureRecoveryResult, error) {
	owner, ok := component.(*service)
	if !ok || owner == nil || ctx == nil {
		return nil, contract.ErrUnavailable
	}
	if err := call.Validate(); err != nil {
		return nil, err
	}
	if !owner.mu.TryLock() {
		return nil, contract.ErrBusy
	}
	defer owner.mu.Unlock()
	if owner.ctx == nil || owner.ctx.Err() != nil || owner.isClosing.Load() ||
		call.Scope().SpaceID == owner.techSpaceId {
		return nil, contract.ErrUnavailable
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	controller := owner.spaceControllers[call.Scope().SpaceID]
	if controller == nil || controller.SpaceId() != call.Scope().SpaceID || controller.Mode() != mode.ModeLoading {
		return nil, contract.ErrUnavailable
	}
	process := controller.Current()
	// This process comes only from the real private service's controller.
	// The implementations below require their actual private loader/component.
	reader, ok := process.(interface {
		RetrieveLoadedTableCapture(context.Context, contract.WriterSessionBinding, contract.CaptureRecoveryCall) (*contract.CaptureRecoveryResult, error)
	})
	if !ok || reader == nil {
		return nil, contract.ErrUnavailable
	}
	result, err := reader.RetrieveLoadedTableCapture(ctx, binding, call)
	if err != nil {
		return nil, err
	}
	if owner.ctx.Err() != nil || ctx.Err() != nil || owner.isClosing.Load() ||
		owner.spaceControllers[call.Scope().SpaceID] != controller || controller.Current() != process ||
		controller.SpaceId() != call.Scope().SpaceID || controller.Mode() != mode.ModeLoading {
		return nil, contract.ErrOwner
	}
	return result, nil
}
