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
