//go:build pinkha_loaded_account_witness

package spacecore

import (
	"context"
	"crypto/sha256"
	"encoding/hex"
	"errors"

	"github.com/anyproto/any-sync/app"
	"github.com/anyproto/any-sync/app/ocache"
	"github.com/anyproto/any-sync/commonspace/object/acl/list"
	"github.com/anyproto/any-sync/commonspace/object/acl/syncacl"

	"github.com/anyproto/anytype-heart/core/pinkha/localstorewitness"
	"github.com/anyproto/anytype-heart/space/spacecore/storage/anystorage"
)

var (
	ErrLoadedWitnessUnavailable = errors.New("current already-loaded native Space required")
	ErrLoadedWitnessBusy        = errors.New("native Space is loading or closing")
	ErrLoadedWitnessIdentity    = errors.New("current account ACL identity required")
	ErrLoadedWitnessPermission  = errors.New("explicit current local ACL read permission required")
	ErrLoadedWitnessHead        = errors.New("captured native ACL head differs from held loaded ACL")
)

// CaptureLoadedWitness accepts only the actual private component obtained from
// the held application. An arbitrary interface implementation cannot forward a
// stale witness as current authority. The original service interface is unchanged.
func CaptureLoadedWitness(ctx context.Context, component app.Component, spaceID string, limits localstorewitness.Limits) (*LoadedWitness, error) {
	source, ok := component.(*service)
	if !ok || source == nil {
		return nil, ErrLoadedWitnessUnavailable
	}
	return source.captureLoadedWitness(ctx, spaceID, limits)
}

// LoadedWitness is a detached read, not a live authorization token. Account and
// session authority must be supplied by the actual application callsite.
type LoadedWitness struct {
	witness    *localstorewitness.Witness
	accountID  string
	spaceID    string
	aclID      string
	headID     string
	permission string
	complete   bool
}

type LoadedWitnessReceipt struct {
	Version                    string                    `json:"version"`
	AccountSHA256              string                    `json:"accountSHA256"`
	SpaceSHA256                string                    `json:"spaceSHA256"`
	ACLID_SHA256               string                    `json:"aclIdSHA256"`
	ACLHeadSHA256              string                    `json:"aclHeadSHA256"`
	LocalPermission            string                    `json:"localPermission"`
	AlreadyLoaded              bool                      `json:"alreadyLoaded"`
	ACLReadAuthorizedAtCapture bool                      `json:"aclReadAuthorizedAtCapture"`
	AccountSessionAuthorized   bool                      `json:"accountSessionAuthorized"`
	RemoteFreshnessEstablished bool                      `json:"remoteFreshnessEstablished"`
	SemanticCompleteness       bool                      `json:"semanticCompleteness"`
	FilePayloadCompleteness    bool                      `json:"filePayloadCompleteness"`
	HasNativeSourceAdmission   bool                      `json:"hasNativeSourceAdmission"`
	PermitsDestinationWrites   bool                      `json:"permitsDestinationWrites"`
	Native                     localstorewitness.Receipt `json:"native"`
}

func loadedWitnessHash(value string) string {
	sum := sha256.Sum256([]byte(value))
	return hex.EncodeToString(sum[:])
}

func (w *LoadedWitness) AccountID() string {
	if w == nil || !w.complete {
		return ""
	}
	return w.accountID
}

func (w *LoadedWitness) PrivateWitness() *localstorewitness.Witness {
	if w == nil || !w.complete {
		return nil
	}
	return w.witness
}

func (w *LoadedWitness) Receipt() (LoadedWitnessReceipt, error) {
	if w == nil || !w.complete || w.witness == nil {
		return LoadedWitnessReceipt{}, ErrLoadedWitnessUnavailable
	}
	native, err := w.witness.Receipt()
	if err != nil {
		return LoadedWitnessReceipt{}, err
	}
	if native.Authority != localstorewitness.NativeOwnedStoreAuthority ||
		native.SpaceSHA256 != loadedWitnessHash(w.spaceID) {
		return LoadedWitnessReceipt{}, ErrLoadedWitnessIdentity
	}
	return LoadedWitnessReceipt{
		Version:       "loaded-native-acl-witness-v1",
		AccountSHA256: loadedWitnessHash(w.accountID), SpaceSHA256: loadedWitnessHash(w.spaceID),
		ACLID_SHA256: loadedWitnessHash(w.aclID), ACLHeadSHA256: loadedWitnessHash(w.headID),
		LocalPermission: w.permission, AlreadyLoaded: true, ACLReadAuthorizedAtCapture: true, Native: native,
	}, nil
}

func loadedWitnessPermission(permission list.AclPermissions) (string, error) {
	switch permission {
	case list.AclPermissionsReader:
		return "reader", nil
	case list.AclPermissionsWriter:
		return "writer", nil
	case list.AclPermissionsAdmin:
		return "admin", nil
	case list.AclPermissionsOwner:
		return "owner", nil
	default:
		// Guest and unknown values are deliberately unsupported in this slice.
		return "", ErrLoadedWitnessPermission
	}
}

// CaptureLoadedWitness never invokes Get, Pick, WaitSpaceStorage, initialization,
// migration, ReadDoc or ReadStoreDoc. ACL lock -> native Space gate -> ReadTx
// matches the inspected ACL writer/storage order. The original native scanner
// releases its transaction and lease before the ACL read acquisition is released.
func (s *service) captureLoadedWitness(ctx context.Context, spaceID string, limits localstorewitness.Limits) (result *LoadedWitness, err error) {
	if ctx == nil || s == nil || spaceID == "" || s.componentCtx == nil || s.spaceCache == nil ||
		s.accountKeys == nil || s.accountKeys.SignKey == nil || s.spaceStorageProvider == nil {
		return nil, ErrLoadedWitnessUnavailable
	}
	if err = errors.Join(ctx.Err(), s.componentCtx.Err()); err != nil {
		return nil, err
	}
	peeker, ok := s.spaceCache.(ocache.Peeker)
	if !ok {
		return nil, ErrLoadedWitnessUnavailable
	}
	value, state := peeker.Peek(spaceID, false)
	switch state {
	case ocache.PeekHit:
	case ocache.PeekBusy:
		return nil, ErrLoadedWitnessBusy
	default:
		return nil, ErrLoadedWitnessUnavailable
	}
	space, ok := value.(*AnySpace)
	if !ok || space == nil || space.Space == nil || space.Id() != spaceID {
		return nil, ErrLoadedWitnessIdentity
	}
	identity := s.accountKeys.SignKey.GetPublic()
	if identity == nil || identity.Account() == "" {
		return nil, ErrLoadedWitnessIdentity
	}
	aclLease, err := syncacl.TryAcquireNativeWitnessRead(ctx, space.Acl())
	if err != nil {
		return nil, err
	}
	defer func() {
		if closeErr := aclLease.Close(); closeErr != nil {
			result = nil
			err = errors.Join(err, closeErr)
		}
	}()
	acl, err := aclLease.Snapshot()
	if err != nil {
		return nil, err
	}
	if !acl.IdentityMatches(identity) || acl.AccountID() != identity.Account() {
		return nil, ErrLoadedWitnessIdentity
	}
	permission, err := loadedWitnessPermission(acl.Permission())
	if err != nil {
		return nil, err
	}
	storage := space.Storage()
	source, ok := storage.(anystorage.LocalSnapshotSource)
	if !ok {
		return nil, anystorage.ErrSnapshotOwnership
	}
	capability, err := source.LocalSnapshotCapability()
	if err != nil {
		return nil, err
	}
	owner, ok := s.spaceStorageProvider.(anystorage.LocalSnapshotOwner)
	if !ok {
		return nil, anystorage.ErrSnapshotOwnership
	}
	if err = owner.ValidateLocalSnapshotCapability(capability); err != nil {
		return nil, err
	}
	witness, err := localstorewitness.CaptureNativeOwned(ctx, capability, limits)
	if err != nil {
		return nil, err
	}
	head, err := witness.NativeACLHead()
	if err != nil {
		return nil, err
	}
	if head.SpaceID() != spaceID || head.ACLID() != acl.ACLID() ||
		head.HeadID() != acl.HeadID() || head.HeadID() != acl.LastRecordID() {
		return nil, ErrLoadedWitnessHead
	}
	// Cache eviction marks the actual entry closing before CommonSpace.Close.
	// Application shutdown additionally holds the caller's lifecycle write lock.
	current, currentState := peeker.Peek(spaceID, false)
	if currentState != ocache.PeekHit || current != space {
		return nil, ErrLoadedWitnessUnavailable
	}
	if err = errors.Join(ctx.Err(), s.componentCtx.Err(),
		owner.ValidateLocalSnapshotCapability(capability), aclLease.CheckCurrent()); err != nil {
		return nil, err
	}
	if s.accountKeys == nil || s.accountKeys.SignKey == nil ||
		!s.accountKeys.SignKey.GetPublic().Equals(identity) {
		return nil, ErrLoadedWitnessIdentity
	}
	// This is the local capture's authorization point. It is not a promise
	// that the account/ACL remains authorized after this call has returned.
	return &LoadedWitness{
		witness: witness, accountID: identity.Account(), spaceID: spaceID,
		aclID: head.ACLID(), headID: head.HeadID(), permission: permission, complete: true,
	}, nil
}
