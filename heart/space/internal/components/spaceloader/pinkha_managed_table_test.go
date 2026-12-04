//go:build pinkha_loaded_account_witness

package spaceloader

import (
	"context"
	"errors"
	"testing"

	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
)

type managedObservationLoaderForwarder struct{ SpaceLoader }

func TestManagedTableLoadedSpaceRefusalsDoNotStartLoader(t *testing.T) {
	request := contract.Request{Contract: contract.ObservationContract, AccountID: "account",
		SpaceID: "space", ObjectID: "object", TableID: "table"}
	owner := &spaceLoader{ctx: context.Background()}
	// No builder/status/storage service is installed. Calling the original
	// start/load path would panic; the read must stop at missing loaded state.
	if got, err := ObserveLoadedTable(context.Background(), owner, request); got != nil || !errors.Is(err, contract.ErrUnavailable) {
		t.Fatal("unstarted component was opened:", got, err)
	}
	owner.mx.Lock()
	got, err := ObserveLoadedTable(context.Background(), owner, request)
	owner.mx.Unlock()
	if got != nil || !errors.Is(err, contract.ErrBusy) {
		t.Fatal("busy original loader was waited on:", got, err)
	}
	if got, err := ObserveLoadedTable(context.Background(), managedObservationLoaderForwarder{owner}, request); got != nil || !errors.Is(err, contract.ErrUnavailable) {
		t.Fatal("forwarding component was accepted:", got, err)
	}
	canceled, cancel := context.WithCancel(context.Background())
	cancel()
	owner.ctx = canceled
	if got, err := ObserveLoadedTable(context.Background(), owner, request); got != nil || !errors.Is(err, contract.ErrUnavailable) {
		t.Fatal("closed component was accepted:", got, err)
	}
	if owner.loading != nil || owner.space != nil {
		t.Fatal("refused read initialized loader state")
	}
}
