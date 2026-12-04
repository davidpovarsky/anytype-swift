//go:build pinkha_loaded_account_witness

package core

import (
	"context"

	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
)

// PinkhaObserveLoadedTable observes only this original middleware's active
// application. It neither starts Heart nor accepts an ANY/imported object owner.
func (mw *Middleware) PinkhaObserveLoadedTable(ctx context.Context, token string, request contract.Request) (*contract.Observation, error) {
	if mw == nil || mw.applicationService == nil {
		return nil, contract.ErrUnavailable
	}
	return mw.applicationService.ObserveLoadedTable(ctx, token, request)
}

// Separate native writer plumbing; the observation above remains unchanged.
func (mw *Middleware) PinkhaManageLoadedTable(ctx context.Context, token string, call contract.WriterCall) (*contract.WriterTransportOutcome, error) {
	if mw == nil || mw.applicationService == nil {
		return nil, contract.ErrUnavailable
	}
	return mw.applicationService.ManageLoadedTable(ctx, token, call)
}

// Separate read-only retrieval path. The original writer methods above remain
// exact. This uses the same native lifetime/loaded-owner gates and has no
// fallback to capture, history, Apply or event publication.
func (mw *Middleware) PinkhaRetrieveLoadedTableCapture(ctx context.Context, token string, call contract.CaptureRecoveryCall) (*contract.CaptureRecoveryResult, error) {
	if mw == nil || mw.applicationService == nil {
		return nil, contract.ErrUnavailable
	}
	return mw.applicationService.RetrieveLoadedTableCapture(ctx, token, call)
}
