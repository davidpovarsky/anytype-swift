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
