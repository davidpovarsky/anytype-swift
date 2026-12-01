//go:build pinkha_loaded_account_witness && pinkha_loaded_account_witness_acceptance

package application

import (
	"context"
	"errors"
	"os"
	"path/filepath"
	"reflect"
	"testing"
	"time"

	anystore "github.com/anyproto/any-store"
	"github.com/anyproto/any-sync/commonspace/headsync/headstorage"
	"github.com/anyproto/any-sync/commonspace/object/acl/syncacl"

	"github.com/anyproto/anytype-heart/pb"
	"github.com/anyproto/anytype-heart/pkg/lib/pb/model"
	"github.com/anyproto/anytype-heart/space/spacecore"
	"github.com/anyproto/anytype-heart/space/spacecore/storage/anystorage"
)

// Forwarders deliberately wrap genuine components; neither can replace the
// concrete currently owned implementation at the production dispatch boundary.
type loadedWitnessACLForwarder struct {
	syncacl.SyncAcl
	lease *syncacl.WitnessReadLease
}

func (f loadedWitnessACLForwarder) TryAcquireWitnessRead(context.Context) (*syncacl.WitnessReadLease, error) {
	return f.lease, nil
}

type loadedWitnessSpaceForwarder struct{ spacecore.SpaceCoreService }

func TestLoadedAccountWitnessBindsActualAccountSessionAndHead(t *testing.T) {
	f := newLoadedAccountFixture(t)
	witness, err := f.service.CaptureLoadedAccountWitness(f.ctx, f.token, f.request())
	if err != nil {
		t.Fatal(err)
	}
	receipt, err := witness.Receipt()
	if err != nil {
		t.Fatal(err)
	}
	if receipt.Source.LocalPermission != "owner" {
		t.Fatal("fresh locally created account must be the actual ACL owner")
	}
	if receipt.Source.Native.Collections == 0 || receipt.Source.Native.Rows == 0 ||
		!receipt.Source.Native.LocalDecodedRowsComplete {
		t.Fatal("actual native registered collection rows were not captured")
	}
	f.preserve(t, "authorized", witness, map[string]any{
		"realLocalOnlyAccount":       true,
		"realMnemonicFullSession":    true,
		"actualNativeOwnedStore":     true,
		"actualHeldACLHeadJoin":      true,
		"productionDestinationCalls": 0,
	})
	f.privateNote(t, "completion", map[string]any{
		"method": t.Name(), "completed": true, "frames": []string{"authorized"},
		"assertedSemanticCompleteness": false, "assertedDestinationPermission": false,
	})
}

func TestLoadedAccountWitnessRefusesUnboundSessionsAndLoadFallback(t *testing.T) {
	f := newLoadedAccountFixture(t)
	request := f.request()
	wrong := request
	wrong.AccountID = "different-owned-account"
	w, err := f.service.CaptureLoadedAccountWitness(f.ctx, f.token, wrong)
	requireLoadedRefusal(t, w, err, ErrLoadedAccountWitnessIdentity)
	w, err = f.service.CaptureLoadedAccountWitness(f.ctx, "unregistered-token", request)
	requireLoadedRefusal(t, w, err, ErrLoadedAccountWitnessSession)
	refusedScopes := []string{}
	for _, scope := range []model.AccountAuthLocalApiScope{model.AccountAuth_Limited, model.AccountAuth_JsonAPI} {
		token, tokenErr := f.service.sessions.StartSession(f.service.sessionSigningKey, scope)
		if tokenErr != nil {
			t.Fatal(tokenErr)
		}
		w, err = f.service.CaptureLoadedAccountWitness(f.ctx, token, request)
		requireLoadedRefusal(t, w, err, ErrLoadedAccountWitnessSession)
		if err = f.service.CloseSession(&pb.RpcWalletCloseSessionRequest{Token: token}); err != nil {
			t.Fatal(err)
		}
		refusedScopes = append(refusedScopes, loadedScopeName(scope))
	}
	wrongKeyToken, err := f.service.sessions.StartSession([]byte("fixture-different-signing-key"), model.AccountAuth_Full)
	if err != nil {
		t.Fatal(err)
	}
	w, err = f.service.CaptureLoadedAccountWitness(f.ctx, wrongKeyToken, request)
	requireLoadedRefusal(t, w, err, ErrLoadedAccountWitnessSession)
	if err = f.service.CloseSession(&pb.RpcWalletCloseSessionRequest{Token: wrongKeyToken}); err != nil {
		t.Fatal(err)
	}

	// This is an explicit private registry fixture, not a claim that the real
	// app-link mint/revoke flow was exercised. BOTH map membership values refuse.
	for _, association := range []string{"", "fixture-app-association"} {
		func() {
			f.service.appSessionsLock.Lock()
			f.service.appHashByToken[f.token] = association
			f.service.appSessionsLock.Unlock()
			defer func() {
				f.service.appSessionsLock.Lock()
				delete(f.service.appHashByToken, f.token)
				f.service.appSessionsLock.Unlock()
			}()
			w, err = f.service.CaptureLoadedAccountWitness(f.ctx, f.token, request)
			requireLoadedRefusal(t, w, err, ErrLoadedAccountWitnessSession)
		}()
	}
	func() {
		f.service.lock.Lock()
		defer f.service.lock.Unlock()
		w, err = f.service.CaptureLoadedAccountWitness(f.ctx, f.token, request)
		requireLoadedRefusal(t, w, err, ErrLoadedAccountWitnessBusy)
	}()
	func() {
		f.service.appSessionsLock.Lock()
		defer f.service.appSessionsLock.Unlock()
		w, err = f.service.CaptureLoadedAccountWitness(f.ctx, f.token, request)
		requireLoadedRefusal(t, w, err, ErrLoadedAccountWitnessBusy)
	}()
	canceled, cancel := context.WithCancel(f.ctx)
	cancel()
	w, err = f.service.CaptureLoadedAccountWitness(canceled, f.token, request)
	requireLoadedRefusal(t, w, err, context.Canceled)

	before := f.nativeIDs(t)
	missing := request
	missing.SpaceID = "never-created-loaded-witness-fixture"
	if f.provider.SpaceExists(missing.SpaceID) {
		t.Fatal("missing fixture Space unexpectedly exists")
	}
	w, err = f.service.CaptureLoadedAccountWitness(f.ctx, f.token, missing)
	requireLoadedRefusal(t, w, err, spacecore.ErrLoadedWitnessUnavailable)
	after := f.nativeIDs(t)
	if f.provider.SpaceExists(missing.SpaceID) || !reflect.DeepEqual(before, after) {
		t.Fatal("refused missing Space changed the actual native storage inventory")
	}
	if err = f.service.CloseSession(&pb.RpcWalletCloseSessionRequest{Token: f.token}); err != nil {
		t.Fatal(err)
	}
	w, err = f.service.CaptureLoadedAccountWitness(f.ctx, f.token, request)
	requireLoadedRefusal(t, w, err, ErrLoadedAccountWitnessSession)
	f.token = f.newFullSession(t)
	w, err = f.service.CaptureLoadedAccountWitness(f.ctx, f.token, request)
	if err != nil {
		t.Fatal("fresh real Full session should remain usable:", err)
	}
	f.preserve(t, "after-refusals", w, map[string]any{
		"wrongAccountRefused": true, "unregisteredTokenRefused": true, "wrongSigningKeyRefused": true,
		"refusedRegisteredScopes": refusedScopes, "trackedAppAssociationValuesRefused": 2,
		"actualLifecycleWriterBusyRefused": true, "actualSessionMutexBusyRefused": true,
		"canceledRequestRefused": true, "missingSpaceInventoryUnchanged": true,
		"normalCloseSessionRevoked": true, "appLinkMintFlowExercised": false,
	})
	f.privateNote(t, "completion", map[string]any{"method": t.Name(), "completed": true, "frames": []string{"after-refusals"}})
}

func TestLoadedAccountWitnessACLAndSessionCancellationReleaseActualLocks(t *testing.T) {
	f := newLoadedAccountFixture(t)
	func() {
		f.space.Acl().Lock()
		defer f.space.Acl().Unlock()
		w, err := f.service.CaptureLoadedAccountWitness(f.ctx, f.token, f.request())
		requireLoadedRefusal(t, w, err, syncacl.ErrWitnessReadBusy)
	}()
	lease, err := syncacl.TryAcquireNativeWitnessRead(f.ctx, f.space.Acl())
	if err != nil {
		t.Fatal(err)
	}
	defer lease.Close()
	if forged, forgeErr := syncacl.TryAcquireNativeWitnessRead(f.ctx, loadedWitnessACLForwarder{f.space.Acl(), lease}); forged != nil || !errors.Is(forgeErr, syncacl.ErrWitnessReadUnsupported) {
		t.Fatal("a forwarding wrapper substituted for the concrete native ACL")
	}
	if forged, forgeErr := spacecore.CaptureLoadedWitness(f.ctx, loadedWitnessSpaceForwarder{f.core}, f.space.Id(), f.request().Limits); forged != nil || !errors.Is(forgeErr, spacecore.ErrLoadedWitnessUnavailable) {
		t.Fatal("a forwarding wrapper substituted for the concrete loaded Space component")
	}
	copied := *lease
	if _, err = copied.Snapshot(); !errors.Is(err, syncacl.ErrWitnessReadOwnership) {
		t.Fatal("copied snapshot accepted")
	}
	if err = copied.CheckCurrent(); !errors.Is(err, syncacl.ErrWitnessReadOwnership) {
		t.Fatal("copied check accepted")
	}
	if err = copied.Close(); !errors.Is(err, syncacl.ErrWitnessReadOwnership) {
		t.Fatal("copied release accepted")
	}
	var zero syncacl.WitnessReadLease
	if err = zero.Close(); !errors.Is(err, syncacl.ErrWitnessReadOwnership) {
		t.Fatal("zero release accepted")
	}
	if err = lease.CheckCurrent(); err != nil {
		t.Fatal("copy affected the actual acquisition:", err)
	}
	if err = lease.Close(); err != nil {
		t.Fatal("actual acquisition did not release exactly once:", err)
	}
	if err = lease.Close(); err != nil {
		t.Fatal("duplicate genuine Close changed its result:", err)
	}

	canceledLeaseCtx, cancelLease := context.WithCancel(f.ctx)
	canceledLease, err := syncacl.TryAcquireNativeWitnessRead(canceledLeaseCtx, f.space.Acl())
	if err != nil {
		t.Fatal(err)
	}
	defer canceledLease.Close()
	cancelLease()
	if err = canceledLease.CheckCurrent(); !errors.Is(err, context.Canceled) {
		t.Fatal("canceled lease remained current:", err)
	}
	if err = canceledLease.Close(); !errors.Is(err, context.Canceled) {
		t.Fatal("genuine canceled release lost cancellation:", err)
	}
	next, err := syncacl.TryAcquireNativeWitnessRead(f.ctx, f.space.Acl())
	if err != nil {
		t.Fatal("genuine canceled lease retained its native RLock:", err)
	}
	if err = next.Close(); err != nil {
		t.Fatal(err)
	}

	source, ok := f.space.Storage().(anystorage.LocalSnapshotSource)
	if !ok {
		t.Fatal("actual native storage is not a snapshot source")
	}
	capability, err := source.LocalSnapshotCapability()
	if err != nil {
		t.Fatal(err)
	}
	nativeLease, err := capability.AcquireWitnessLease(f.ctx)
	if err != nil {
		t.Fatal(err)
	}
	defer nativeLease.Close()
	captureCtx, cancelCapture := context.WithCancel(f.ctx)
	defer cancelCapture()
	observedContext := &loadedWitnessGateContext{Context: captureCtx, reached: make(chan loadedWitnessGateObservation, 1)}
	if observedContext.Done() != captureCtx.Done() {
		t.Fatal("observer changed the real cancellation channel")
	}
	done := make(chan error, 1)
	go func() {
		w, captureErr := f.service.CaptureLoadedAccountWitness(observedContext, f.token, f.request())
		if w != nil {
			captureErr = errors.Join(captureErr, errors.New("canceled blocked capture produced witness"))
		}
		done <- captureErr
	}()
	gateObservation := waitLoadedNativeGate(t, observedContext.reached, done)
	if f.service.lock.TryLock() {
		f.service.lock.Unlock()
		t.Fatal("blocked capture did not retain its actual application read lock")
	}
	closeStarted := make(chan struct{})
	closeDone := make(chan error, 1)
	oldToken := f.token
	go func() {
		close(closeStarted)
		closeDone <- f.service.CloseSession(&pb.RpcWalletCloseSessionRequest{Token: oldToken})
	}()
	<-closeStarted
	cancelCapture()
	select {
	case captureErr := <-done:
		if !errors.Is(captureErr, context.Canceled) {
			t.Fatal("original capture cancellation was not retained:", captureErr)
		}
	case <-time.After(5 * time.Second):
		t.Fatal("canceled native-gate wait did not return")
	}
	select {
	case closeErr := <-closeDone:
		if closeErr != nil {
			t.Fatal("normal session close after release:", closeErr)
		}
	case <-time.After(5 * time.Second):
		t.Fatal("normal session close remained blocked")
	}
	if err = nativeLease.CheckCurrent(f.ctx); err != nil {
		t.Fatal("canceled waiter affected held native lease:", err)
	}
	if err = nativeLease.Close(); err != nil {
		t.Fatal(err)
	}
	w, err := f.service.CaptureLoadedAccountWitness(f.ctx, oldToken, f.request())
	requireLoadedRefusal(t, w, err, ErrLoadedAccountWitnessSession)
	f.token = f.newFullSession(t)
	w, err = f.service.CaptureLoadedAccountWitness(f.ctx, f.token, f.request())
	if err != nil {
		t.Fatal("actual locks were not reusable after cancellation:", err)
	}
	f.preserve(t, "after-cancellation", w, map[string]any{
		"actualACLWriterBusyRefused": true, "concreteACLForwarderRefused": true, "concreteSpaceForwarderRefused": true, "copiedLeaseOperationsRefused": 3, "zeroLeaseCloseRefused": true,
		"genuineLeaseClosedThenReacquired": true, "canceledRealLeaseReleased": true,
		"actualNativeGateHeldByFixture": true, "nativeGateCallsiteObservation": gateObservation,
		"sessionLockPassedBeforeNativeGate": true, "contextObserverPreservedOriginalChannel": true,
		"actualApplicationReadLockObservedHeld": true, "normalSessionCloseCompleted": true,
		"cancellationPreserved": true, "actualGateHolderUnaffected": true,
	})
	if err = f.space.Acl().Close(f.ctx); err != nil {
		t.Fatal(err)
	}
	w, err = f.service.CaptureLoadedAccountWitness(f.ctx, f.token, f.request())
	requireLoadedRefusal(t, w, err, syncacl.ErrSyncAclClosed)
	f.privateNote(t, "completion", map[string]any{
		"method": t.Name(), "completed": true, "frames": []string{"after-cancellation"}, "actualClosedACLRefused": true,
	})
}

func TestLoadedAccountWitnessRejectsForeignOwnerStoredHeadAndStoppedApp(t *testing.T) {
	f := newLoadedAccountFixture(t)
	source, ok := f.space.Storage().(anystorage.LocalSnapshotSource)
	if !ok {
		t.Fatal("actual native storage is not a snapshot source")
	}
	capability, err := source.LocalSnapshotCapability()
	if err != nil {
		t.Fatal(err)
	}
	owner, ok := f.provider.(anystorage.LocalSnapshotOwner)
	if !ok {
		t.Fatal("actual native provider is not an owner")
	}
	if err = owner.ValidateLocalSnapshotCapability(capability); err != nil {
		t.Fatal(err)
	}
	foreignDir := filepath.Join(f.dir, "never-opened-foreign-provider")
	foreign := anystorage.New(foreignDir, &anystore.Config{})
	if err = foreign.ValidateLocalSnapshotCapability(capability); !errors.Is(err, anystorage.ErrSnapshotOwnership) {
		t.Fatal("a different native provider accepted the actual current handle:", err)
	}
	if _, err = os.Lstat(foreignDir); !os.IsNotExist(err) {
		t.Fatal("provider-only identity refusal unexpectedly created storage")
	}

	held, err := syncacl.TryAcquireNativeWitnessRead(f.ctx, f.space.Acl())
	if err != nil {
		t.Fatal(err)
	}
	state, snapshotErr := held.Snapshot()
	closeErr := held.Close()
	if err = errors.Join(snapshotErr, closeErr); err != nil {
		t.Fatal(err)
	}
	heads := f.space.Storage().HeadStorage()
	original, err := heads.GetEntry(f.ctx, state.ACLID())
	if err != nil || len(original.Heads) != 1 || original.Heads[0] != state.HeadID() {
		t.Fatal("original actual ACL head required:", err)
	}
	restore := func() error {
		f.space.Acl().Lock()
		defer f.space.Acl().Unlock()
		return heads.UpdateEntry(f.ctx, headstorage.HeadsUpdate{Id: state.ACLID(), Heads: append([]string(nil), original.Heads...)})
	}
	restored := false
	defer func() {
		if !restored {
			if e := restore(); e != nil {
				t.Errorf("private stored-head cleanup: %v", e)
			}
		}
	}()
	func() {
		f.space.Acl().Lock()
		defer f.space.Acl().Unlock()
		err = heads.UpdateEntry(f.ctx, headstorage.HeadsUpdate{
			Id: state.ACLID(), Heads: []string{"explicit-private-fixture-head-mismatch"},
		})
	}()
	if err != nil {
		t.Fatal("inject private stored-head mismatch:", err)
	}
	w, err := f.service.CaptureLoadedAccountWitness(f.ctx, f.token, f.request())
	requireLoadedRefusal(t, w, err, spacecore.ErrLoadedWitnessHead)
	if err = restore(); err != nil {
		t.Fatal(err)
	}
	restored = true
	w, err = f.service.CaptureLoadedAccountWitness(f.ctx, f.token, f.request())
	if err != nil {
		t.Fatal("exact stored head restoration did not restore capture:", err)
	}
	f.preserve(t, "restored-head", w, map[string]any{
		"actualCurrentNativeOwnerAccepted": true, "differentNativeProviderRefused": true,
		"foreignProviderOpenedStore": false, "actualStoredHeadMismatchRefused": true,
		"exactOriginalStoredHeadRestored": true, "sourceFixtureOnlyMutation": true,
	})
	if err = f.service.AccountStop(&pb.RpcAccountStopRequest{RemoveData: false}); err != nil {
		t.Fatal("actual account stop:", err)
	}
	f.stopped = true
	if f.service.GetApp() != nil {
		t.Fatal("actual application survived AccountStop")
	}
	w, err = f.service.CaptureLoadedAccountWitness(f.ctx, f.token, f.request())
	requireLoadedRefusal(t, w, err, ErrLoadedAccountWitnessIdentity)
	if err = owner.ValidateLocalSnapshotCapability(capability); !errors.Is(err, anystorage.ErrSnapshotOwnership) {
		t.Fatal("stopped native owner remained eligible:", err)
	}
	f.privateNote(t, "completion", map[string]any{
		"method": t.Name(), "completed": true, "frames": []string{"restored-head"},
		"actualAccountStopCompleted": true, "stoppedAppCaptureRefused": true, "stoppedNativeOwnerRefused": true,
	})
}
