//go:build pinkha_loaded_account_witness

package loader

import (
	"context"

	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
	"github.com/anyproto/anytype-heart/space/internal/components/spaceloader"
)

func ObserveLoadedTable(ctx context.Context, process any, request contract.Request) (*contract.Observation, error) {
	owner, ok := process.(*loader)
	if !ok || owner == nil || owner.app == nil || ctx == nil {
		return nil, contract.ErrUnavailable
	}
	component := owner.app.Component(spaceloader.CName)
	result, err := spaceloader.ObserveLoadedTable(ctx, component, request)
	if err != nil {
		return nil, err
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	if owner.app.Component(spaceloader.CName) != component {
		return nil, contract.ErrOwner
	}
	return result, nil
}

func (l *loader) ObserveLoadedTable(ctx context.Context, request contract.Request) (*contract.Observation, error) {
	return ObserveLoadedTable(ctx, l, request)
}

// Separate native writer plumbing; the observation above remains unchanged.
func ManageLoadedTable(ctx context.Context, process any, binding contract.WriterSessionBinding, call contract.WriterCall) (*contract.WriterResult, error) {
	owner, ok := process.(*loader)
	if !ok || owner == nil || owner.app == nil || ctx == nil {
		return nil, contract.ErrUnavailable
	}
	component := owner.app.Component(spaceloader.CName)
	result, err := spaceloader.ManageLoadedTable(ctx, component, binding, call)
	if err != nil {
		return nil, err
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	if owner.app.Component(spaceloader.CName) != component {
		return nil, contract.ErrOwner
	}
	return result, nil
}

func (l *loader) ManageLoadedTable(ctx context.Context, binding contract.WriterSessionBinding, call contract.WriterCall) (*contract.WriterResult, error) {
	return ManageLoadedTable(ctx, l, binding, call)
}

// Separate read-only retrieval path. The original writer methods above remain
// exact. This uses the same native lifetime/loaded-owner gates and has no
// fallback to capture, history, Apply or event publication.
func RetrieveLoadedTableCapture(ctx context.Context, process any, binding contract.WriterSessionBinding, call contract.CaptureRecoveryCall) (*contract.CaptureRecoveryResult, error) {
	owner, ok := process.(*loader)
	if !ok || owner == nil || owner.app == nil || ctx == nil {
		return nil, contract.ErrUnavailable
	}
	component := owner.app.Component(spaceloader.CName)
	result, err := spaceloader.RetrieveLoadedTableCapture(ctx, component, binding, call)
	if err != nil {
		return nil, err
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	if owner.app.Component(spaceloader.CName) != component {
		return nil, contract.ErrOwner
	}
	return result, nil
}

func (l *loader) RetrieveLoadedTableCapture(ctx context.Context, binding contract.WriterSessionBinding, call contract.CaptureRecoveryCall) (*contract.CaptureRecoveryResult, error) {
	return RetrieveLoadedTableCapture(ctx, l, binding, call)
}
