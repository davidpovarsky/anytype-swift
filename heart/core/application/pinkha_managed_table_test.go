//go:build pinkha_loaded_account_witness && pinkha_loaded_account_witness_acceptance

package application

import (
	"context"
	"errors"
	"reflect"
	"testing"

	"github.com/anyproto/anytype-heart/pb"
	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
)

// Reuse the original real local account/full-session fixture. No table or
// object is created by this new refusal selector. Successful native topology
// admission still requires its separately scheduled runtime qualification.
func TestManagedTableObservationOriginalAccountSessionRefusals(t *testing.T) {
	f := newLoadedAccountFixture(t)
	base := f.request()
	request := contract.Request{Contract: contract.ObservationContract, AccountID: base.AccountID,
		SpaceID: base.SpaceID, ObjectID: "never-opened-table-object", TableID: "never-created-table"}
	before := f.nativeIDs(t)
	wrong := request
	wrong.AccountID = "different-native-account"
	if got, err := f.service.ObserveLoadedTable(f.ctx, f.token, wrong); got != nil || !errors.Is(err, ErrLoadedAccountWitnessIdentity) {
		t.Fatal("wrong actual account admitted:", got, err)
	}
	if got, err := f.service.ObserveLoadedTable(f.ctx, "unregistered-token", request); got != nil || !errors.Is(err, ErrLoadedAccountWitnessSession) {
		t.Fatal("unregistered native session admitted:", got, err)
	}
	f.service.lock.Lock()
	got, err := f.service.ObserveLoadedTable(f.ctx, f.token, request)
	f.service.lock.Unlock()
	if got != nil || !errors.Is(err, contract.ErrBusy) {
		t.Fatal("active application transition was waited on:", got, err)
	}
	f.service.appSessionsLock.Lock()
	got, err = f.service.ObserveLoadedTable(f.ctx, f.token, request)
	f.service.appSessionsLock.Unlock()
	if got != nil || !errors.Is(err, contract.ErrBusy) {
		t.Fatal("session transition was waited on:", got, err)
	}
	canceled, cancel := context.WithCancel(f.ctx)
	cancel()
	if got, err := f.service.ObserveLoadedTable(canceled, f.token, request); got != nil || !errors.Is(err, context.Canceled) {
		t.Fatal("canceled read admitted:", got, err)
	}
	missing := request
	missing.SpaceID = "never-loaded-table-observation-space"
	if got, err := f.service.ObserveLoadedTable(f.ctx, f.token, missing); got != nil || !errors.Is(err, contract.ErrUnavailable) {
		t.Fatal("missing original Space was loaded:", got, err)
	}
	if err := f.service.CloseSession(&pb.RpcWalletCloseSessionRequest{Token: f.token}); err != nil {
		t.Fatal(err)
	}
	if got, err := f.service.ObserveLoadedTable(f.ctx, f.token, request); got != nil || !errors.Is(err, ErrLoadedAccountWitnessSession) {
		t.Fatal("revoked original session admitted:", got, err)
	}
	if after := f.nativeIDs(t); !reflect.DeepEqual(before, after) {
		t.Fatal("refused observation changed original native storage inventory")
	}
}
