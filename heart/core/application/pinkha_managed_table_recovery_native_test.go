//go:build pinkha_loaded_account_witness && pinkha_loaded_account_witness_acceptance

package application

import (
	"bytes"
	"encoding/json"
	"errors"
	"os"
	"path/filepath"
	"reflect"
	"sync/atomic"
	"testing"

	"github.com/anyproto/anytype-heart/core/block"
	"github.com/anyproto/anytype-heart/core/block/editor"
	"github.com/anyproto/anytype-heart/core/block/object/objectcreator"
	"github.com/anyproto/anytype-heart/core/domain"
	"github.com/anyproto/anytype-heart/core/event"
	"github.com/anyproto/anytype-heart/core/session"
	"github.com/anyproto/anytype-heart/pb"
	"github.com/anyproto/anytype-heart/pkg/lib/bundle"
	"github.com/anyproto/anytype-heart/pkg/lib/pb/model"
	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
	"github.com/anyproto/anytype-heart/space"
)

// This new selector uses the original real account/session/Page/table fixture.
// It never installs a pending slot or changes private owner/provider/hook data.
// Original R4 selectors are not invoked. Its only Apply calls are expected
// original-token/cold-authority refusals; no successful mutation is requested.
// The existing private-root/180-second/retained-Stop rules remain in force.
func TestManagedTableRecoveryOriginalFullSessionDiscardAndColdAbsence(t *testing.T) {
	f := newLoadedAccountFixture(t)
	actualApp := f.service.GetApp()
	spaces, ok := actualApp.Component(space.CName).(space.Service)
	if !ok {
		t.Fatal("actual original Space service is absent")
	}
	createdSpaceID := f.account.Info.AccountSpaceId
	if createdSpaceID == "" || createdSpaceID != spaces.FirstCreatedSpaceId() ||
		f.space == nil || f.space.Id() != createdSpaceID {
		t.Fatal("actual first-created Space identity differs")
	}
	loadedSpace, err := spaces.Wait(f.ctx, createdSpaceID)
	if err != nil || loadedSpace == nil || loadedSpace.Id() != createdSpaceID {
		t.Fatal("ordinary Space loading failed:", err)
	}
	creator, ok := actualApp.Component(objectcreator.CName).(objectcreator.Service)
	if !ok {
		t.Fatal("actual original object creator is absent")
	}
	blocks, ok := actualApp.Component(block.CName).(*block.Service)
	if !ok {
		t.Fatal("actual original block service is absent")
	}
	objectID, _, err := creator.CreateObject(f.ctx, loadedSpace.Id(), objectcreator.CreateObjectRequest{
		ObjectTypeKey: bundle.TypeKeyPage,
		Details: domain.NewDetailsFromMap(map[domain.RelationKey]domain.Value{
			bundle.RelationKeyName: domain.String("Original Heart capture recovery fixture"),
		}),
	})
	if err != nil || objectID == "" {
		t.Fatal("ordinary Page creation failed:", err)
	}
	fullID := domain.FullID{SpaceID: loadedSpace.Id(), ObjectID: objectID}
	sctx := session.NewContext(session.WithSession(f.token))
	if _, err = blocks.OpenBlock(sctx, fullID, false); err != nil {
		t.Fatal("ordinary Page open failed:", err)
	}
	owner, err := blocks.GetObjectByFullID(f.ctx, fullID)
	if err != nil {
		t.Fatal("ordinary already-open Page lookup failed:", err)
	}
	page, ok := owner.(*editor.Page)
	if !ok || page == nil {
		t.Fatal("original factory did not produce its real Page")
	}
	page.Lock()
	originalTree := page.Tree()
	originalIDsMatch := originalTree != nil && page.Id() == objectID && page.SpaceID() == fullID.SpaceID && page.RootId() == objectID
	page.Unlock()
	if !originalIDsMatch {
		t.Fatal("actual original Page/tree identity differs")
	}
	tableID, err := blocks.CreateTableBlock(sctx, pb.RpcBlockTableCreateRequest{
		ContextId: objectID, TargetId: objectID, Position: model.Block_Inner,
		Rows: 2, Columns: 2, WithHeaderRow: false,
	})
	if err != nil || tableID == "" {
		t.Fatal("ordinary native table creation failed:", err)
	}
	request := contract.Request{Contract: contract.ObservationContract, AccountID: f.account.Id,
		SpaceID: fullID.SpaceID, ObjectID: objectID, TableID: tableID}
	before := managedTableNativeObserve(t, f.ctx, f.service, f.token, request)
	if !before.Snapshot.Supported || before.Snapshot.Topology == nil || len(before.Snapshot.Topology.Rows) != 2 {
		t.Fatal("ordinary table did not expose its actual supported rows")
	}
	rowID := before.Snapshot.Topology.Rows[1].ID
	if rowID == "" {
		t.Fatal("actual native row ID is absent")
	}
	initialRecords := managedTableNativeRecordMap(t, managedTableNativeHistory(t, f.ctx, originalTree))
	var tableSelfEcho atomic.Int64
	f.service.SetEventSender(event.NewCallbackSender(func(native *pb.Event) {
		if native == nil || native.ContextId != objectID {
			return
		}
		for _, message := range native.Messages {
			if message == nil {
				continue
			}
			row, order := message.GetBlockSetTableRow(), message.GetBlockSetChildrenIds()
			if (row != nil && row.Id == rowID) || (order != nil && order.Id == before.Snapshot.Topology.RowsLayoutID) {
				tableSelfEcho.Add(1)
			}
		}
	}))
	missingInput := managedTableNativeCaptureInput(t, request, rowID, true)
	missingCall := managedTableRecoveryDecode(t, missingInput)
	missing, err := f.service.RetrieveLoadedTableCapture(f.ctx, f.token, missingCall)
	if err != nil {
		t.Fatal("missing-slot retrieval refused rather than reporting absence:", err)
	}
	managedTableRecoveryResult(t, missingCall, missing, contract.CaptureRetrievalUnavailable)
	// A distinct operation must now capture successfully. Silently creating
	// the missing read's operation would leave an unresolved slot and make this
	// original capture fail, even if the read falsely reported unavailable.
	input := managedTableNativeCaptureInput(t, request, rowID, true)
	recoveryCall := managedTableRecoveryDecode(t, input)
	if recoveryCall.Capture().OperationID == missingCall.Capture().OperationID {
		t.Fatal("independent fixture operation IDs collided")
	}
	captureCall := managedTableNativeDecode(t, contract.WriterCapture, input)
	capturedOutcome, err := f.service.ManageLoadedTable(f.ctx, f.token, captureCall)
	if err != nil {
		t.Fatal("original real capture failed:", err)
	}
	captured := managedTableNativeQuietOutcome(t, captureCall, capturedOutcome)
	managedTableNativeResult(t, captured, "captured")
	retained := bytes.Clone(captured.RetainedRequest)
	recovered, err := f.service.RetrieveLoadedTableCapture(f.ctx, f.token, recoveryCall)
	if err != nil {
		t.Fatal("same-token retrieval failed:", err)
	}
	managedTableRecoveryResult(t, recoveryCall, recovered, contract.CaptureRetrievedForDiscard)
	if !bytes.Equal(recovered.RetainedRequest, retained) || recovered.RequestSHA256 != captured.RequestSHA256 {
		t.Fatal("retrieval changed the original retained request")
	}
	// Discard this simulated response and damage only its detached result copy.
	// A later explicit read must return the same original bytes with no refresh.
	recovered.RetainedRequest[0] ^= 1
	repeated, err := f.service.RetrieveLoadedTableCapture(f.ctx, f.token, recoveryCall)
	if err != nil {
		t.Fatal("repeat read after simulated response loss failed:", err)
	}
	managedTableRecoveryResult(t, recoveryCall, repeated, contract.CaptureRetrievedForDiscard)
	if !bytes.Equal(repeated.RetainedRequest, retained) {
		t.Fatal("read response aliases or refreshes the native slot")
	}
	wrongInput := managedTableRecoveryDecode(t, append([]byte(" "), input...))
	if got, err := f.service.RetrieveLoadedTableCapture(f.ctx, f.token, wrongInput); got != nil || !errors.Is(err, contract.ErrWriterCollision) {
		t.Fatal("parsed equality replaced exact original capture input", got, err)
	}
	differentOperation := managedTableRecoveryDecode(t, managedTableNativeCaptureInput(t, request, rowID, true))
	if got, err := f.service.RetrieveLoadedTableCapture(f.ctx, f.token, differentOperation); got != nil || !errors.Is(err, contract.ErrWriterCollision) {
		t.Fatal("different operation retrieved or replaced the pending capture", got, err)
	}
	wrongAccount := recoveryCall.Capture()
	wrongAccount.AccountID = "different-native-account"
	wrongAccountJSON, err := json.Marshal(wrongAccount)
	if err != nil {
		t.Fatal(err)
	}
	if got, err := f.service.RetrieveLoadedTableCapture(f.ctx, f.token, managedTableRecoveryDecode(t, wrongAccountJSON)); got != nil || !errors.Is(err, ErrLoadedAccountWitnessIdentity) {
		t.Fatal("foreign account obtained recovery DATA", got, err)
	}
	closedToken := f.token
	if err = f.service.CloseSession(&pb.RpcWalletCloseSessionRequest{Token: closedToken}); err != nil {
		t.Fatal(err)
	}
	f.token = f.newFullSession(t)
	if f.token == closedToken {
		t.Fatal("new actual session reused the closed token")
	}
	if got, err := f.service.RetrieveLoadedTableCapture(f.ctx, closedToken, recoveryCall); got != nil || !errors.Is(err, ErrLoadedAccountWitnessSession) {
		t.Fatal("closed token obtained recovery DATA", got, err)
	}
	fresh, err := f.service.RetrieveLoadedTableCapture(f.ctx, f.token, recoveryCall)
	if err != nil {
		t.Fatal("current same-account Full session could not retrieve exact bytes:", err)
	}
	managedTableRecoveryResult(t, recoveryCall, fresh, contract.CaptureRetrievedForDiscard)
	if !bytes.Equal(fresh.RetainedRequest, retained) {
		t.Fatal("fresh token rebound/refreshed the capture")
	}
	// The original unchanged ReadyApply refuses this different token. Merely
	// obtaining a recovery DATA value cannot mint a live Apply authority.
	applyCall := managedTableNativeDecode(t, contract.WriterApply, fresh.RetainedRequest)
	refused, applyErr := f.service.ManageLoadedTable(f.ctx, f.token, applyCall)
	managedTableNativeRefusedOutcome(t, applyCall, refused)
	if !errors.Is(applyErr, contract.ErrWriterBinding) {
		t.Fatal("recovery promoted a different token to Apply:", applyErr)
	}
	// Only this fixture-owned exact-byte file is persisted. No host outbox or
	// public C/SDK acceptance is inferred from it.
	loadedFixtureWrite(t, filepath.Join(f.dir, "capture-recovery.fixture-only.json"), fresh.RetainedRequest)
	discardCall := managedTableNativeDecode(t, contract.WriterDiscard, fresh.RetainedRequest)
	discardedOutcome, err := f.service.ManageLoadedTable(f.ctx, f.token, discardCall)
	if err != nil {
		t.Fatal("explicit original unconsumed discard failed:", err)
	}
	discarded := managedTableNativeQuietOutcome(t, discardCall, discardedOutcome)
	managedTableNativeResult(t, discarded, "capture-discarded")
	afterDiscard, err := f.service.RetrieveLoadedTableCapture(f.ctx, f.token, recoveryCall)
	if err != nil {
		t.Fatal(err)
	}
	managedTableRecoveryResult(t, recoveryCall, afterDiscard, contract.CaptureRetrievalUnavailable)
	if got := managedTableNativeRecordMap(t, managedTableNativeHistory(t, f.ctx, originalTree)); !reflect.DeepEqual(initialRecords, got) {
		t.Fatal("retrieval/refusal/discard appended or replaced a signed native record")
	}
	if tableSelfEcho.Load() != 0 {
		t.Fatal("read-only recovery emitted an original table event")
	}
	// Leave one genuine unconsumed capture in the old Page, then lose that
	// original owner through its ordinary Stop. A cold read must report absent;
	// it must not use the old capture branch's create-if-missing behavior.
	coldInput := managedTableNativeCaptureInput(t, request, rowID, true)
	coldCaptureCall := managedTableNativeDecode(t, contract.WriterCapture, coldInput)
	coldCapturedOutcome, err := f.service.ManageLoadedTable(f.ctx, f.token, coldCaptureCall)
	if err != nil {
		t.Fatal("original pre-close capture failed:", err)
	}
	coldCaptured := managedTableNativeQuietOutcome(t, coldCaptureCall, coldCapturedOutcome)
	managedTableNativeResult(t, coldCaptured, "captured")
	coldRetained := bytes.Clone(coldCaptured.RetainedRequest)
	coldRecoveryCall := managedTableRecoveryDecode(t, coldInput)
	if err = f.service.Stop(); err != nil {
		t.Fatal("original application Stop failed:", err)
	}
	f.stopped = true
	accountDirectory := filepath.Join(f.dir, f.account.Id)
	accountInfo, err := os.Lstat(accountDirectory)
	if err != nil || !accountInfo.IsDir() || accountInfo.Mode()&os.ModeSymlink != 0 {
		t.Fatal("retained original account directory differs:", err)
	}
	if got, err := f.service.RetrieveLoadedTableCapture(f.ctx, f.token, coldRecoveryCall); got != nil || err == nil {
		t.Fatal("stopped original application still admitted retrieval", got, err)
	}
	cold := New()
	cold.SetClientVersion("pinkha-local-witness-acceptance", "1.0.0")
	cold.SetEventSender(event.NewCallbackSender(func(*pb.Event) {}))
	t.Cleanup(func() {
		if err := cold.Stop(); err != nil {
			t.Errorf("cold original application cleanup: %v", err)
		}
	})
	if err = cold.WalletRecover(&pb.RpcWalletRecoverRequest{RootPath: f.dir, Mnemonic: f.mnemonic}); err != nil {
		t.Fatal("ordinary cold wallet recovery failed:", err)
	}
	coldAccount, err := cold.AccountSelect(f.ctx, &pb.RpcAccountSelectRequest{
		Id: f.account.Id, RootPath: f.dir, NetworkMode: pb.RpcAccount_LocalOnly, DisableLocalNetworkSync: true,
	})
	if err != nil || coldAccount == nil || coldAccount.Id != f.account.Id {
		t.Fatal("ordinary cold account selection failed:", err)
	}
	coldApp := cold.GetApp()
	if coldApp == nil || coldApp == actualApp {
		t.Fatal("cold lifecycle reused the old application")
	}
	coldSession, err := cold.CreateSession(&pb.RpcWalletCreateSessionRequest{Auth: &pb.RpcWalletCreateSessionRequestAuthOfMnemonic{Mnemonic: f.mnemonic}})
	if err != nil || coldSession == nil || coldSession.AccountId != f.account.Id || coldSession.AccountScope != model.AccountAuth_Full || coldSession.Token == "" {
		t.Fatal("cold registered Full session failed:", err)
	}
	coldSpaces, ok := coldApp.Component(space.CName).(space.Service)
	if !ok {
		t.Fatal("cold actual Space service is absent")
	}
	coldSpace, err := coldSpaces.Wait(f.ctx, fullID.SpaceID)
	if err != nil || coldSpace == nil || coldSpace.Id() != fullID.SpaceID {
		t.Fatal("cold original Space load failed:", err)
	}
	coldBlocks, ok := coldApp.Component(block.CName).(*block.Service)
	if !ok {
		t.Fatal("cold original block service is absent")
	}
	if _, err = coldBlocks.OpenBlock(session.NewContext(session.WithSession(coldSession.Token)), fullID, false); err != nil {
		t.Fatal("cold original Page open failed:", err)
	}
	coldOwner, err := coldBlocks.GetObjectByFullID(f.ctx, fullID)
	if err != nil {
		t.Fatal(err)
	}
	coldPage, ok := coldOwner.(*editor.Page)
	if !ok || coldPage == nil || coldPage == page {
		t.Fatal("cold owner was not a fresh original Page")
	}
	coldPage.Lock()
	coldTree := coldPage.Tree()
	coldIDsMatch := coldTree != nil && coldTree != originalTree && coldPage.Id() == objectID && coldPage.SpaceID() == fullID.SpaceID && coldPage.RootId() == objectID
	coldPage.Unlock()
	if !coldIDsMatch {
		t.Fatal("cold actual tree/full IDs differ")
	}
	managedTableNativeObserve(t, f.ctx, cold, coldSession.Token, request)
	coldBefore := managedTableNativeRecordMap(t, managedTableNativeHistory(t, f.ctx, coldTree))
	for i := 0; i < 2; i++ {
		absent, err := cold.RetrieveLoadedTableCapture(f.ctx, coldSession.Token, coldRecoveryCall)
		if err != nil {
			t.Fatal("cold exact lookup failed:", err)
		}
		managedTableRecoveryResult(t, coldRecoveryCall, absent, contract.CaptureRetrievalUnavailable)
	}
	coldApplyCall := managedTableNativeDecode(t, contract.WriterApply, coldRetained)
	coldRefused, coldApplyErr := cold.ManageLoadedTable(f.ctx, coldSession.Token, coldApplyCall)
	managedTableNativeRefusedOutcome(t, coldApplyCall, coldRefused)
	if !errors.Is(coldApplyErr, contract.ErrWriterCaptureUnavailable) {
		t.Fatal("cold retrieval recreated one-shot authority:", coldApplyErr)
	}
	if got, err := cold.RetrieveLoadedTableCapture(f.ctx, f.token, coldRecoveryCall); got != nil || !errors.Is(err, ErrLoadedAccountWitnessSession) {
		t.Fatal("old session-service token gained cold admission", got, err)
	}
	if got := managedTableNativeRecordMap(t, managedTableNativeHistory(t, f.ctx, coldTree)); !reflect.DeepEqual(coldBefore, got) {
		t.Fatal("cold retrieval or refusal changed signed native history")
	}
	f.privateNote(t, "row-header-capture-recovery", map[string]any{
		"scope":     "original Heart Service recovery fixture only",
		"accountID": f.account.Id, "spaceID": fullID.SpaceID, "objectID": objectID, "tableID": tableID,
		"operationID": recoveryCall.Capture().OperationID, "captureInputSHA256": recoveryCall.InputSHA256(),
		"requestSHA256": captured.RequestSHA256, "exactLostResponseReadRepeated": true,
		"differentCurrentFullSessionDiscardOnly": true, "sameTokenRecoveryApplyPromotion": false,
		"coldRetrievalCreatedCapture": false, "successfulApplyInvocations": 0,
		"originAsyncTableSelfEchoCount": tableSelfEcho.Load(), "otherSessionDeliveryQualified": false,
		"hostOutboxQualified": false, "publicCOrAppleOrSDKQualified": false,
		"runtimeQualified": false, "activated": false,
	})
}

func managedTableRecoveryDecode(t *testing.T, input []byte) contract.CaptureRecoveryCall {
	t.Helper()
	call, err := contract.DecodeCaptureRecoveryCall(string(input))
	if err != nil {
		t.Fatal("decode exact original capture input for recovery:", err)
	}
	return call
}

func managedTableRecoveryResult(t *testing.T, call contract.CaptureRecoveryCall, result *contract.CaptureRecoveryResult, state string) {
	t.Helper()
	if result == nil || result.State != state || !result.NativeOwnerAuthorized || result.ApplyEligible ||
		result.NativeMutationAttempted || result.ResponseEventAvailable || result.OtherSessionsOffered ||
		result.VerifiedACK || result.RuntimeQualified || result.Activated || result.Authority != contract.CaptureRetrievalAuthority {
		t.Fatal("recovery result admitted unsupported authority or outcome")
	}
	wire, err := contract.EncodeCaptureRecoveryResult(call, result)
	if err != nil {
		t.Fatal("closed recovery encoder refused:", err)
	}
	decoded, err := contract.DecodeCaptureRecoveryResult(call, wire)
	if err != nil || !reflect.DeepEqual(result, decoded) {
		t.Fatal("closed recovery bytes did not round trip:", err)
	}
	if state != contract.CaptureRetrievedForDiscard && (result.RetainedRequest != nil || result.RequestSHA256 != "") {
		t.Fatal("absence/uncertainty returned retained capture bytes")
	}
}
