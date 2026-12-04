//go:build pinkha_loaded_account_witness

package service

import (
	"context"

	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
)

// PinkhaObserveLoadedTable uses the existing package middleware. token is the
// actual full native session and is never returned or recorded. The observation
// is detached and read-only; its IDs/flags cannot be reused as write authority.
func PinkhaObserveLoadedTable(token string, requestJSON string) (string, error) {
	if err := contract.ValidateToken(token); err != nil {
		return "", err
	}
	request, err := contract.DecodeRequest(requestJSON)
	if err != nil {
		return "", err
	}
	result, err := mw.PinkhaObserveLoadedTable(context.Background(), token, request)
	if err != nil {
		return "", err
	}
	return contract.EncodeObservation(result)
}
