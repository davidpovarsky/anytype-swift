//go:build pinkha_loaded_account_witness

package personalspace

import (
	"context"

	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
	"github.com/anyproto/anytype-heart/space/internal/spaceprocess/loader"
)

// The already-started original personal process owns this concrete loader.
// Calling Start or constructing a substitute loader is deliberately absent.
func (p *personalLoader) ObserveLoadedTable(ctx context.Context, request contract.Request) (*contract.Observation, error) {
	if p == nil || p.Loader == nil {
		return nil, contract.ErrUnavailable
	}
	return loader.ObserveLoadedTable(ctx, p.Loader, request)
}

// Separate native writer plumbing; the observation above remains unchanged.
func (p *personalLoader) ManageLoadedTable(ctx context.Context, binding contract.WriterSessionBinding, call contract.WriterCall) (*contract.WriterResult, error) {
	if p == nil || p.Loader == nil {
		return nil, contract.ErrUnavailable
	}
	return loader.ManageLoadedTable(ctx, p.Loader, binding, call)
}
