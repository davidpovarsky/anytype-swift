//go:build pinkha_loaded_account_witness

package application

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"path/filepath"

	"github.com/anyproto/anytype-heart/core/pinkha/localstorewitness"
	"github.com/anyproto/anytype-heart/core/wallet"
	"github.com/anyproto/anytype-heart/pkg/lib/pb/model"
	"github.com/anyproto/anytype-heart/space/spacecore"
)

var (
	ErrLoadedAccountWitnessBusy     = errors.New("current application or session transition is busy")
	ErrLoadedAccountWitnessIdentity = errors.New("current owned account identity required")
	ErrLoadedAccountWitnessSession  = errors.New("current native full non-app-associated session required")
)

type LoadedAccountWitnessRequest struct {
	AccountID string
	SpaceID   string
	Limits    localstorewitness.Limits
}

// LoadedAccountWitness is a detached, locally authorized read. It is not a
// reusable authorization token and does not admit semantic migration or writes.
type LoadedAccountWitness struct {
	source                 *spacecore.LoadedWitness
	accountID              string
	accountDirectorySHA256 string
	complete               bool
}

type LoadedAccountWitnessReceipt struct {
	Version                           string                         `json:"version"`
	AccountAuthority                  string                         `json:"accountAuthority"`
	SessionAuthority                  string                         `json:"sessionAuthority"`
	AccountSHA256                     string                         `json:"accountSHA256"`
	AccountDirectorySHA256            string                         `json:"accountDirectorySHA256"`
	AccountSessionAuthorizedAtCapture bool                           `json:"accountSessionAuthorizedAtCapture"`
	NativeIdentityCensusRequired      bool                           `json:"nativeIdentityCensusRequired"`
	HasNativeSourceAdmission          bool                           `json:"hasNativeSourceAdmission"`
	SemanticCompleteness              bool                           `json:"semanticCompleteness"`
	FilePayloadCompleteness           bool                           `json:"filePayloadCompleteness"`
	PermitsDestinationWrites          bool                           `json:"permitsDestinationWrites"`
	Source                            spacecore.LoadedWitnessReceipt `json:"source"`
}

func loadedAccountWitnessHash(value string) string {
	digest := sha256.Sum256([]byte(value))
	return hex.EncodeToString(digest[:])
}

func (w *LoadedAccountWitness) PrivateWitness() *localstorewitness.Witness {
	if w == nil || !w.complete || w.source == nil {
		return nil
	}
	return w.source.PrivateWitness()
}

func (w *LoadedAccountWitness) Receipt() (LoadedAccountWitnessReceipt, error) {
	if w == nil || !w.complete || w.source == nil {
		return LoadedAccountWitnessReceipt{}, ErrLoadedAccountWitnessIdentity
	}
	source, err := w.source.Receipt()
	if err != nil {
		return LoadedAccountWitnessReceipt{}, err
	}
	if source.AccountSHA256 != loadedAccountWitnessHash(w.accountID) {
		return LoadedAccountWitnessReceipt{}, ErrLoadedAccountWitnessIdentity
	}
	return LoadedAccountWitnessReceipt{
		Version:                           "loaded-account-native-witness-v1",
		AccountAuthority:                  "held-application-account-directory-lease-v1",
		SessionAuthority:                  "validated-native-full-unassociated-session-v1",
		AccountSHA256:                     loadedAccountWitnessHash(w.accountID),
		AccountDirectorySHA256:            w.accountDirectorySHA256,
		AccountSessionAuthorizedAtCapture: true, NativeIdentityCensusRequired: true, Source: source,
	}, nil
}

// Called only with the actual application lifecycle read lock held. Unlike
// Lease.Matches, these getters and EvalSymlinks do not create directories.
func (s *Service) loadedWitnessAccountLocked(accountID string) (wallet.Wallet, error) {
	if s.app == nil || accountID == "" || s.accountLease == nil || !s.accountLease.Usable() ||
		s.accountLease.AccountID() != accountID || s.derivedKeys == nil || s.derivedKeys.Identity == nil {
		return nil, ErrLoadedAccountWitnessIdentity
	}
	current, ok := s.app.Component(wallet.CName).(wallet.Wallet)
	if !ok || current == nil || current.Account() == nil || current.Account().SignKey == nil ||
		current.GetAccountPrivkey() == nil {
		return nil, ErrLoadedAccountWitnessIdentity
	}
	identity := current.GetAccountPrivkey().GetPublic()
	if identity == nil || identity.Account() != accountID ||
		!current.Account().SignKey.GetPublic().Equals(identity) ||
		!s.derivedKeys.Identity.GetPublic().Equals(identity) {
		return nil, ErrLoadedAccountWitnessIdentity
	}
	directory, err := filepath.EvalSymlinks(current.RepoPath())
	if err != nil || filepath.Clean(directory) != s.accountLease.AccountDir() {
		return nil, errors.Join(ErrLoadedAccountWitnessIdentity, err)
	}
	return current, nil
}

// The actual session lock is held through the read, serializing normal
// close/derive/revoke operations. App-associated tokens are refused even if their
// account scope is Full: grant and expiry authorization is outside this slice.
func (s *Service) validateLoadedWitnessSessionLocked(token string) error {
	if token == "" || s.sessions == nil || len(s.sessionSigningKey) == 0 {
		return ErrLoadedAccountWitnessSession
	}
	if _, associated := s.appHashByToken[token]; associated {
		return ErrLoadedAccountWitnessSession
	}
	scope, err := s.sessions.ValidateToken(s.sessionSigningKey, token)
	if err != nil || scope != model.AccountAuth_Full {
		return errors.Join(ErrLoadedAccountWitnessSession, err)
	}
	return nil
}

// CaptureLoadedAccountWitness uses only current concrete application components.
// token is validated, never persisted in the result/receipt, and never a supplied
// owner or callback. No source loading, startup, semantic replay or destination
// call occurs. Native vendor transaction cleanup retains its original deadline
// behavior; this is not a new end-to-end timeout guarantee.
func (s *Service) CaptureLoadedAccountWitness(ctx context.Context, token string, request LoadedAccountWitnessRequest) (*LoadedAccountWitness, error) {
	if ctx == nil || s == nil {
		return nil, ErrLoadedAccountWitnessIdentity
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	if !s.lock.TryRLock() {
		return nil, ErrLoadedAccountWitnessBusy
	}
	defer s.lock.RUnlock()
	if !s.appSessionsLock.TryLock() {
		return nil, ErrLoadedAccountWitnessBusy
	}
	defer s.appSessionsLock.Unlock()
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	currentApp := s.app
	currentWallet, err := s.loadedWitnessAccountLocked(request.AccountID)
	if err != nil {
		return nil, err
	}
	lease := s.accountLease
	if err = s.validateLoadedWitnessSessionLocked(token); err != nil {
		return nil, err
	}
	component := currentApp.Component(spacecore.CName)
	source, err := spacecore.CaptureLoadedWitness(ctx, component, request.SpaceID, request.Limits)
	if err != nil {
		return nil, err
	}
	if source.AccountID() != request.AccountID {
		return nil, ErrLoadedAccountWitnessIdentity
	}
	receipt, err := source.Receipt()
	if err != nil {
		return nil, err
	}
	if receipt.SpaceSHA256 != loadedAccountWitnessHash(request.SpaceID) {
		return nil, ErrLoadedAccountWitnessIdentity
	}
	if ctx.Err() != nil {
		return nil, ctx.Err()
	}
	if s.app != currentApp || s.accountLease != lease || currentApp.Component(spacecore.CName) != component {
		return nil, ErrLoadedAccountWitnessIdentity
	}
	finalWallet, err := s.loadedWitnessAccountLocked(request.AccountID)
	if err != nil {
		return nil, err
	}
	if finalWallet != currentWallet {
		return nil, ErrLoadedAccountWitnessIdentity
	}
	if err = s.validateLoadedWitnessSessionLocked(token); err != nil {
		return nil, err
	}
	return &LoadedAccountWitness{
		source: source, accountID: request.AccountID,
		accountDirectorySHA256: loadedAccountWitnessHash(lease.AccountDir()), complete: true,
	}, nil
}
