//go:build pinkha_loaded_account_witness && pinkha_loaded_account_witness_acceptance

package application

import (
	"context"
	"encoding/json"
	"errors"
	"reflect"
	"strings"
	"testing"

	"github.com/anyproto/anytype-heart/core/event"
	"github.com/anyproto/anytype-heart/pb"
	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
)

// This new writer-entry refusal selector reuses the real original account and
// registered Full-session fixture. It creates no table and makes no signed-ACK
// success claim. The actual capture/Apply/receipt lifecycle needs its own run.
func TestManagedTableWriterOriginalFullSessionRefusals(t *testing.T) {
	f := newLoadedAccountFixture(t)
	base := f.request()
	input := contract.RowHeaderCaptureRequest{Contract: contract.RowHeaderCaptureContract, OperationID: strings.Repeat("c", 64),
		AccountID: base.AccountID, SpaceID: "never-loaded-writer-space", ObjectID: "never-loaded-writer-object", TableID: "table", RowID: "row", IsHeader: true}
	decode := func(input contract.RowHeaderCaptureRequest) contract.WriterCall {
		raw, err := json.Marshal(input); if err != nil { t.Fatal(err) }
		call, err := contract.DecodeWriterCall(contract.WriterCapture, string(raw)); if err != nil { t.Fatal(err) }
		return call
	}
	call := decode(input)
	before := f.nativeIDs(t)
	wrong := input; wrong.AccountID = "different-native-account"
	if got, err := f.service.ManageLoadedTable(f.ctx, f.token, decode(wrong)); got != nil || !errors.Is(err, ErrLoadedAccountWitnessIdentity) { t.Fatal("wrong account admitted", got, err) }
	if got, err := f.service.ManageLoadedTable(f.ctx, "unregistered-token", call); got != nil || !errors.Is(err, ErrLoadedAccountWitnessSession) { t.Fatal("unregistered session admitted", got, err) }
	f.service.lock.Lock()
	got, err := f.service.ManageLoadedTable(f.ctx, f.token, call)
	f.service.lock.Unlock()
	if got != nil || !errors.Is(err, contract.ErrBusy) { t.Fatal("application transition admitted", got, err) }
	f.service.appSessionsLock.Lock()
	got, err = f.service.ManageLoadedTable(f.ctx, f.token, call)
	f.service.appSessionsLock.Unlock()
	if got != nil || !errors.Is(err, contract.ErrBusy) { t.Fatal("session transition admitted", got, err) }
	canceled, cancel := context.WithCancel(f.ctx); cancel()
	if got, err := f.service.ManageLoadedTable(canceled, f.token, call); got != nil || !errors.Is(err, context.Canceled) { t.Fatal("canceled writer admitted", got, err) }
	if got, err := f.service.ManageLoadedTable(f.ctx, f.token, call); got == nil || got.Result != nil || !errors.Is(err, contract.ErrUnavailable) ||
		got.AttemptState != "not-attempted" || len(got.ResponseEvent) != 0 || got.ResponseEventState != "none" || got.OtherSessionsState != "not-attempted" {
		t.Fatal("writer loaded an absent Space or lost its non-mutating refusal outcome", got, err)
	}
	if err := f.service.CloseSession(&pb.RpcWalletCloseSessionRequest{Token: f.token}); err != nil { t.Fatal(err) }
	if got, err := f.service.ManageLoadedTable(f.ctx, f.token, call); got != nil || !errors.Is(err, ErrLoadedAccountWitnessSession) { t.Fatal("revoked session admitted", got, err) }
	if after := f.nativeIDs(t); !reflect.DeepEqual(before, after) { t.Fatal("refusal changed native storage inventory") }
}

type managedTableUntrustedSender struct { *event.CallbackSender }

// This checks only the production closed sender predicate and the original
// callback sender's selected method. It cannot mint an owner/session or prove
// delivery to another session. A promoted interface is not the exact built-in.
func TestManagedTableWriterOriginalSenderTypeFence(t *testing.T) {
	if managedTableOriginalWriterSender(nil) { t.Fatal("nil sender accepted") }
	var absent *event.CallbackSender
	if managedTableOriginalWriterSender(absent) { t.Fatal("typed nil sender accepted") }
	called := false
	original := event.NewCallbackSender(func(*pb.Event) { called = true })
	if !managedTableOriginalWriterSender(original) { t.Fatal("original callback sender refused") }
	if managedTableOriginalWriterSender(&managedTableUntrustedSender{original}) { t.Fatal("caller-defined promoted sender accepted") }
	original.BroadcastToOtherSessions("origin", &pb.Event{ContextId: "object"})
	if called { t.Fatal("the original selected other-session method invoked a user callback") }
}
