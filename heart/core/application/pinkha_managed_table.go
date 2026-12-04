//go:build pinkha_loaded_account_witness

package application

import (
	"context"

	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
	"github.com/anyproto/anytype-heart/space"
)

// ObserveLoadedTable retains the original application and full native session
// through this pure read. It uses no external owner, checker or authorization
// callback. The existing account/lease/wallet and token validators remain the
// authority; comparison IDs in Request cannot manufacture a native owner.
func (s *Service) ObserveLoadedTable(ctx context.Context, token string, request contract.Request) (*contract.Observation, error) {
	if s == nil || ctx == nil {
		return nil, contract.ErrUnavailable
	}
	if err := request.Validate(); err != nil {
		return nil, err
	}
	if err := contract.ValidateToken(token); err != nil {
		return nil, err
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	if !s.lock.TryRLock() {
		return nil, contract.ErrBusy
	}
	defer s.lock.RUnlock()
	if !s.appSessionsLock.TryLock() {
		return nil, contract.ErrBusy
	}
	defer s.appSessionsLock.Unlock()
	currentApp := s.app
	wallet, err := s.loadedWitnessAccountLocked(request.AccountID)
	if err != nil {
		return nil, err
	}
	lease := s.accountLease
	if err := s.validateLoadedWitnessSessionLocked(token); err != nil {
		return nil, err
	}
	component := currentApp.Component(space.CName)
	result, err := space.ObserveLoadedTable(ctx, component, request)
	if err != nil {
		return nil, err
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	if s.app != currentApp || s.accountLease != lease || currentApp.Component(space.CName) != component ||
		result == nil || result.AccountID != request.AccountID || result.SpaceID != request.SpaceID ||
		result.ObjectID != request.ObjectID || result.TableID != request.TableID {
		return nil, contract.ErrOwner
	}
	finalWallet, err := s.loadedWitnessAccountLocked(request.AccountID)
	if err != nil {
		return nil, err
	}
	if finalWallet != wallet {
		return nil, contract.ErrOwner
	}
	if err := s.validateLoadedWitnessSessionLocked(token); err != nil {
		return nil, err
	}
	result.Capabilities.AccountSessionAuthorizedAtCapture = true
	return result, nil
}
