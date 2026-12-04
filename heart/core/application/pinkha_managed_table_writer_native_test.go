//go:build pinkha_loaded_account_witness && pinkha_loaded_account_witness_acceptance

package application

import (
	"bytes"
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"os"
	"path/filepath"
	"reflect"
	"slices"
	"sync/atomic"
	"testing"
	"time"

	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
	"github.com/gogo/protobuf/proto"

	"github.com/anyproto/anytype-heart/core/block"
	"github.com/anyproto/anytype-heart/core/block/editor"
	"github.com/anyproto/anytype-heart/core/block/object/objectcreator"
	"github.com/anyproto/anytype-heart/core/block/source/sourceimpl"
	"github.com/anyproto/anytype-heart/core/domain"
	"github.com/anyproto/anytype-heart/core/event"
	"github.com/anyproto/anytype-heart/core/session"
	"github.com/anyproto/anytype-heart/pb"
	"github.com/anyproto/anytype-heart/pkg/lib/bundle"
	"github.com/anyproto/anytype-heart/pkg/lib/pb/model"
	contract "github.com/anyproto/anytype-heart/pkg/lib/pinkha/managedtablecontract"
	"github.com/anyproto/anytype-heart/space"
)

// This selector exercises the original native Service boundary, not the public
// C/Apple/SDK or host outbox. All setup uses ordinary account, Space, Page and
// table services. It neither changes a private owner/provider/hook/flag nor
// installs a pending capture. Failure of a genuine Page is retained as a source
// failure. The original fixture's 180-second context and retained Stop remain.
func TestManagedTableWriterOriginalFullSessionSignedCommitAndColdStatus(t *testing.T) {
	f := newLoadedAccountFixture(t)
	actualApp := f.service.GetApp()
	spaces, ok := actualApp.Component(space.CName).(space.Service)
	if !ok { t.Fatal("actual original Space service is absent") }
	personalSpaceID := spaces.PersonalSpaceId()
	if personalSpaceID == "" { t.Fatal("original personal Space identity is absent") }
	loadedSpace, err := spaces.Wait(f.ctx, personalSpaceID)
	if err != nil || loadedSpace == nil || loadedSpace.Id() != personalSpaceID {
		t.Fatal("ordinary personal Space loading failed:", err)
	}
	creator, ok := actualApp.Component(objectcreator.CName).(objectcreator.Service)
	if !ok { t.Fatal("actual original object creator is absent") }
	blocks, ok := actualApp.Component(block.CName).(*block.Service)
	if !ok { t.Fatal("actual original block service is absent") }
	objectID, _, err := creator.CreateObject(f.ctx, loadedSpace.Id(), objectcreator.CreateObjectRequest{
		ObjectTypeKey: bundle.TypeKeyPage,
		Details: domain.NewDetailsFromMap(map[domain.RelationKey]domain.Value{
			bundle.RelationKeyName: domain.String("Original Heart row-header native fixture"),
		}),
	})
	if err != nil || objectID == "" { t.Fatal("ordinary Page creation failed:", err) }
	fullID := domain.FullID{SpaceID: loadedSpace.Id(), ObjectID: objectID}
	sctx := session.NewContext(session.WithSession(f.token))
	if _, err = blocks.OpenBlock(sctx, fullID, false); err != nil {
		t.Fatal("ordinary Page open failed:", err)
	}
	owner, err := blocks.GetObjectByFullID(f.ctx, fullID)
	if err != nil { t.Fatal("ordinary already-open Page lookup failed:", err) }
	page, ok := owner.(*editor.Page)
	if !ok || page == nil { t.Fatal("original factory did not return its real Page") }
	page.Lock()
	originalTree := page.Tree()
	originalIDsMatch := originalTree != nil && page.Id() == objectID && page.SpaceID() == fullID.SpaceID && page.RootId() == objectID
	page.Unlock()
	if !originalIDsMatch { t.Fatal("actual Page/tree/full native IDs differ") }
	tableID, err := blocks.CreateTableBlock(sctx, pb.RpcBlockTableCreateRequest{
		ContextId: objectID, TargetId: objectID, Position: model.Block_Inner,
		Rows: 3, Columns: 2, WithHeaderRow: false,
	})
	if err != nil || tableID == "" { t.Fatal("ordinary native table creation failed:", err) }
	observationRequest := contract.Request{Contract: contract.ObservationContract,
		AccountID: f.account.Id, SpaceID: fullID.SpaceID, ObjectID: objectID, TableID: tableID}
	before := managedTableNativeObserve(t, f.ctx, f.service, f.token, observationRequest)
	if !before.Snapshot.Supported || before.Snapshot.Topology == nil ||
		len(before.Snapshot.Topology.Rows) != 3 || len(before.Snapshot.Topology.ColumnIDs) != 2 {
		t.Fatal("ordinary table did not produce the supported original sparse topology")
	}
	rows := before.Snapshot.Topology.Rows
	for _, row := range rows {
		if row.ID == "" || row.IsHeader || len(row.Cells) != 0 {
			t.Fatal("ordinary sparse row setup differs")
		}
	}
	rowID := rows[2].ID // An actual native row; the edit must also reorder it.
	initialHistory := managedTableNativeHistory(t, f.ctx, originalTree)
	initialRecords := managedTableNativeRecordMap(t, initialHistory)
	// Install the original CallbackSender through its ordinary Service API.
	// Its other-session method is a no-op. A callback for this exact table edit
	// would reveal an accidental Broadcast/SendToSession self-echo, not prove
	// delivery to another session. No owner, Page provider or hook is changed.
	var tableSelfEcho atomic.Int64
	f.service.SetEventSender(event.NewCallbackSender(func(native *pb.Event) {
		if native == nil || native.ContextId != objectID { return }
		for _, message := range native.Messages {
			if message == nil { continue }
			row, order := message.GetBlockSetTableRow(), message.GetBlockSetChildrenIds()
			if (row != nil && row.Id == rowID) || (order != nil && order.Id == before.Snapshot.Topology.RowsLayoutID) { tableSelfEcho.Add(1) }
		}
	}))

	// Simulate only loss of the returned capture bytes, not network delivery.
	// Close the real issuing session; a fresh real Full session may recover the
	// exact unconsumed DATA for discard but must not inherit Apply authority.
	lostInput := managedTableNativeCaptureInput(t, observationRequest, rowID, true)
	lostCall := managedTableNativeDecode(t, contract.WriterCapture, lostInput)
	lostOutcome, err := f.service.ManageLoadedTable(f.ctx, f.token, lostCall)
	if err != nil { t.Fatal("real first capture refused:", err) }
	lost := managedTableNativeQuietOutcome(t, lostCall, lostOutcome)
	managedTableNativeResult(t, lost, "captured")
	lostBytes := bytes.Clone(lost.RetainedRequest)
	closedToken := f.token
	if err = f.service.CloseSession(&pb.RpcWalletCloseSessionRequest{Token: closedToken}); err != nil { t.Fatal(err) }
	f.token = f.newFullSession(t)
	if f.token == closedToken { t.Fatal("new native session reused the closed token") }
	recoveredOutcome, err := f.service.ManageLoadedTable(f.ctx, f.token, lostCall)
	if err != nil { t.Fatal("exact unconsumed capture retrieval refused:", err) }
	recovered := managedTableNativeQuietOutcome(t, lostCall, recoveredOutcome)
	managedTableNativeResult(t, recovered, "captured")
	if !bytes.Equal(lostBytes, recovered.RetainedRequest) || recovered.RequestSHA256 != lost.RequestSHA256 {
		t.Fatal("capture retrieval refreshed or rebound the retained request")
	}
	lostApply := managedTableNativeDecode(t, contract.WriterApply, recovered.RetainedRequest)
	refusedLostApply, applyErr := f.service.ManageLoadedTable(f.ctx, f.token, lostApply)
	managedTableNativeRefusedOutcome(t, lostApply, refusedLostApply)
	if !errors.Is(applyErr, contract.ErrWriterBinding) { t.Fatal("fresh Full token acquired another token's Apply authority:", applyErr) }
	if result, closedErr := f.service.ManageLoadedTable(f.ctx, closedToken, lostCall); result != nil || !errors.Is(closedErr, ErrLoadedAccountWitnessSession) {
		t.Fatal("closed native session was accepted:", closedErr)
	}
	discard := managedTableNativeDecode(t, contract.WriterDiscard, recovered.RetainedRequest)
	discardedOutcome, err := f.service.ManageLoadedTable(f.ctx, f.token, discard)
	if err != nil { t.Fatal("exact unconsumed discard refused:", err) }
	discarded := managedTableNativeQuietOutcome(t, discard, discardedOutcome)
	managedTableNativeResult(t, discarded, "capture-discarded")
	if got := managedTableNativeRecordMap(t, managedTableNativeHistory(t, f.ctx, originalTree)); !reflect.DeepEqual(initialRecords, got) {
		t.Fatal("capture/retrieval/refusals/discard appended or changed native history")
	}

	// The sole command attempt begins from a fresh operation after the explicit
	// discard. Preserve the exact returned bytes in a fixture-owned synced file
	// before Apply. This is NOT evidence of the SDK's durable host outbox.
	input := managedTableNativeCaptureInput(t, observationRequest, rowID, true)
	captureCall := managedTableNativeDecode(t, contract.WriterCapture, input)
	capturedOutcome, err := f.service.ManageLoadedTable(f.ctx, f.token, captureCall)
	if err != nil { t.Fatal("real command capture refused:", err) }
	captured := managedTableNativeQuietOutcome(t, captureCall, capturedOutcome)
	managedTableNativeResult(t, captured, "captured")
	if captured.OperationID == lost.OperationID { t.Fatal("independent fixture operation IDs collided") }
	retainedPath := filepath.Join(f.dir, "row-header-request.fixture-only.json")
	loadedFixtureWrite(t, retainedPath, captured.RetainedRequest)
	retained, err := os.ReadFile(retainedPath)
	if err != nil || !bytes.Equal(retained, captured.RetainedRequest) { t.Fatal("fixture-only request readback differs:", err) }
	_, intentCapture, err := contract.IntentForRetainedRequest(retained)
	if err != nil { t.Fatal(err) }
	if intentCapture.AccountID != f.account.Id || intentCapture.SpaceID != fullID.SpaceID ||
		intentCapture.ObjectID != objectID || intentCapture.RootID != before.Revision.RootID ||
		intentCapture.RootSHA256 != before.Revision.RootSHA256 || intentCapture.TableID != tableID ||
		!managedTableNativeSameIDs(intentCapture.ExpectedHeadIDs, before.Revision.HeadIDs) {
		t.Fatal("captured request did not bind the actual original owner/root/heads")
	}
	applyCall := managedTableNativeDecode(t, contract.WriterApply, retained)
	appliedOutcome, err := f.service.ManageLoadedTable(f.ctx, f.token, applyCall)
	if err != nil { t.Fatal("the one actual native command attempt failed; do not retry:", err) }
	managedTableNativeTransport(t, applyCall, appliedOutcome)
	ack := appliedOutcome.Result
	ackJSON := managedTableNativeResult(t, ack, "verified-row-header-commit")
	managedTableNativeRequireACK(t, ack)
	loadedFixtureWrite(t, filepath.Join(f.dir, "row-header-ack.private.json"), []byte(ackJSON))
	after := managedTableNativeObserve(t, f.ctx, f.service, f.token, observationRequest)
	managedTableNativeRequireTopology(t, before, after, rowID)
	managedTableNativeResponseEvent(t, appliedOutcome, after, rowID)
	loadedFixtureWrite(t, filepath.Join(f.dir, "row-header-response-event.private.pb"), appliedOutcome.ResponseEvent)
	loadedFixtureWrite(t, filepath.Join(f.dir, "row-header-transport.private.json"), []byte(contract.EncodeWriterTransportOutcome(applyCall, appliedOutcome)))
	committedHistory := managedTableNativeHistory(t, f.ctx, originalTree)
	committedRecords := managedTableNativeRecordMap(t, committedHistory)
	if len(committedRecords) != len(initialRecords)+1 { t.Fatal("the closed command did not append exactly one native record") }
	for id, digest := range initialRecords {
		if committedRecords[id] != digest { t.Fatal("command replaced an existing signed record") }
	}
	managedTableNativeRequireSignedRecord(t, committedHistory, retained, ack)
	statusCall := managedTableNativeDecode(t, contract.WriterStatus, retained)
	statusOutcome, err := f.service.ManageLoadedTable(f.ctx, f.token, statusCall)
	if err != nil { t.Fatal("warm exact status failed:", err) }
	status := managedTableNativeQuietOutcome(t, statusCall, statusOutcome)
	managedTableNativeResult(t, status, "verified-row-header-commit")
	managedTableNativeRequireACK(t, status)
	managedTableNativeSameReceipt(t, ack, status)
	// An exact warm already-attempted Apply is status-only, with no event replay
	// and no second native command. Keep the actual signed-history count below.
	repeatedOutcome, err := f.service.ManageLoadedTable(f.ctx, f.token, applyCall)
	if err != nil { t.Fatal("warm status-only repeated Apply failed:", err) }
	repeated := managedTableNativeQuietOutcome(t, applyCall, repeatedOutcome)
	managedTableNativeSameReceipt(t, ack, repeated)
	if got := managedTableNativeRecordMap(t, managedTableNativeHistory(t, f.ctx, originalTree)); !reflect.DeepEqual(committedRecords, got) {
		t.Fatal("status or already-attempted Apply appended or rewrote native history")
	}
	if tableSelfEcho.Load() != 0 { t.Fatal("managed response was echoed through the origin's asynchronous callback") }

	// Original Stop closes and drains the original application; a new Service
	// reopens the same native wallet/account. No object/source/pending state is
	// copied into it, and no signed bytes are seeded into the reopened store.
	if err = f.service.Stop(); err != nil { t.Fatal("original application Stop failed:", err) }
	f.stopped = true
	accountDirectory := filepath.Join(f.dir, f.account.Id)
	accountInfo, err := os.Lstat(accountDirectory)
	if err != nil || !accountInfo.IsDir() || accountInfo.Mode()&os.ModeSymlink != 0 {
		t.Fatal("original retained account directory is absent or replaced:", err)
	}
	accountEntries, err := os.ReadDir(accountDirectory)
	if err != nil || len(accountEntries) == 0 { t.Fatal("original retained account is empty:", err) }
	coldRetained, err := os.ReadFile(retainedPath)
	if err != nil || !bytes.Equal(coldRetained, retained) { t.Fatal("cold fixture request bytes changed:", err) }
	coldStatusCall := managedTableNativeDecode(t, contract.WriterStatus, coldRetained)
	coldApplyCall := managedTableNativeDecode(t, contract.WriterApply, coldRetained)
	cold := New()
	cold.SetClientVersion("pinkha-local-witness-acceptance", "1.0.0")
	cold.SetEventSender(event.NewCallbackSender(func(*pb.Event) {}))
	t.Cleanup(func() { if stopErr := cold.Stop(); stopErr != nil { t.Errorf("cold original application cleanup: %v", stopErr) } })
	if err = cold.WalletRecover(&pb.RpcWalletRecoverRequest{RootPath: f.dir, Mnemonic: f.mnemonic}); err != nil { t.Fatal("ordinary cold wallet recovery failed:", err) }
	coldAccount, err := cold.AccountSelect(f.ctx, &pb.RpcAccountSelectRequest{
		Id: f.account.Id, RootPath: f.dir, NetworkMode: pb.RpcAccount_LocalOnly, DisableLocalNetworkSync: true,
	})
	if err != nil || coldAccount == nil || coldAccount.Id != f.account.Id { t.Fatal("ordinary cold account selection failed:", err) }
	coldApp := cold.GetApp()
	if coldApp == nil || coldApp == actualApp { t.Fatal("cold application was not a new original lifecycle") }
	coldSession, err := cold.CreateSession(&pb.RpcWalletCreateSessionRequest{
		Auth: &pb.RpcWalletCreateSessionRequestAuthOfMnemonic{Mnemonic: f.mnemonic},
	})
	if err != nil || coldSession == nil || coldSession.AccountId != f.account.Id ||
		coldSession.AccountScope != model.AccountAuth_Full || coldSession.Token == "" { t.Fatal("cold registered Full session failed:", err) }
	coldSpaces, ok := coldApp.Component(space.CName).(space.Service)
	if !ok { t.Fatal("cold actual Space service absent") }
	if coldSpaces.PersonalSpaceId() != personalSpaceID { t.Fatal("cold original personal Space identity differs") }
	coldSpace, err := coldSpaces.Wait(f.ctx, personalSpaceID)
	if err != nil || coldSpace == nil || coldSpace.Id() != fullID.SpaceID { t.Fatal("cold original Space identity differs:", err) }
	coldBlocks, ok := coldApp.Component(block.CName).(*block.Service)
	if !ok { t.Fatal("cold actual block service absent") }
	if _, err = coldBlocks.OpenBlock(session.NewContext(session.WithSession(coldSession.Token)), fullID, false); err != nil { t.Fatal("ordinary cold Page open failed:", err) }
	coldOwner, err := coldBlocks.GetObjectByFullID(f.ctx, fullID)
	if err != nil { t.Fatal("cold already-open Page lookup failed:", err) }
	coldPage, ok := coldOwner.(*editor.Page)
	if !ok || coldPage == nil || coldPage == page { t.Fatal("cold Page reused the old live owner") }
	coldPage.Lock()
	coldTree := coldPage.Tree()
	coldIDsMatch := coldTree != nil && coldTree != originalTree && coldPage.Id() == objectID && coldPage.SpaceID() == fullID.SpaceID && coldPage.RootId() == objectID
	coldPage.Unlock()
	if !coldIDsMatch { t.Fatal("cold native tree/full IDs are not the original persisted object") }
	coldObservation := managedTableNativeObserve(t, f.ctx, cold, coldSession.Token, observationRequest)
	managedTableNativeRequireTopology(t, before, coldObservation, rowID)
	coldOutcome, err := cold.ManageLoadedTable(f.ctx, coldSession.Token, coldStatusCall)
	if err != nil { t.Fatal("cold exact signed status failed:", err) }
	coldStatus := managedTableNativeQuietOutcome(t, coldStatusCall, coldOutcome)
	coldJSON := managedTableNativeResult(t, coldStatus, "verified-row-header-commit")
	managedTableNativeRequireACK(t, coldStatus)
	managedTableNativeSameReceipt(t, ack, coldStatus)
	loadedFixtureWrite(t, filepath.Join(f.dir, "row-header-cold-status.private.json"), []byte(coldJSON))
	coldHistory := managedTableNativeHistory(t, f.ctx, coldTree)
	managedTableNativeRequireSignedRecord(t, coldHistory, coldRetained, coldStatus)
	coldRecords := managedTableNativeRecordMap(t, coldHistory)
	refusedColdApply, coldApplyErr := cold.ManageLoadedTable(f.ctx, coldSession.Token, coldApplyCall)
	managedTableNativeRefusedOutcome(t, coldApplyCall, refusedColdApply)
	if !errors.Is(coldApplyErr, contract.ErrWriterCaptureUnavailable) { t.Fatal("cold status recreated one-shot Apply authority:", coldApplyErr) }
	if result, staleErr := cold.ManageLoadedTable(f.ctx, f.token, coldStatusCall); result != nil || !errors.Is(staleErr, ErrLoadedAccountWitnessSession) {
		t.Fatal("old application token gained admission in the cold session service:", staleErr)
	}
	if got := managedTableNativeRecordMap(t, managedTableNativeHistory(t, f.ctx, coldTree)); !reflect.DeepEqual(coldRecords, got) {
		t.Fatal("cold refusals appended or rewrote native history")
	}
	f.privateNote(t, "row-header-native-service-result", map[string]any{
		"scope": "original Heart Service native fixture only",
		"accountID": f.account.Id, "spaceID": fullID.SpaceID, "objectID": objectID,
		"tableID": tableID, "rowID": rowID, "nativeChangeID": ack.SignedRecord.NativeChangeID,
		"requestSHA256": ack.RequestSHA256, "nativeRawSHA256": ack.SignedRecord.NativeRawSHA256,
		"fixtureSyncedExactRequestBeforeApply": true, "hostOutboxQualified": false,
		"fixtureNativeApplyRequests": 4, "soleAdmittedApplyCall": true, "coldApplyAuthority": false,
		"originalResponseEventRetained": true, "otherSessionsOfferAttempted": true, "otherSessionDeliveryQualified": false,
		"captureStatusDiscardAndRepeatedApplyEvents": false, "originAsyncTableSelfEchoCount": tableSelfEcho.Load(),
		"publicCOrAppleOrSDKQualified": false, "runtimeQualified": false, "activated": false,
	})
}

func managedTableNativeTransport(t *testing.T, call contract.WriterCall, outcome *contract.WriterTransportOutcome) {
	t.Helper()
	if outcome == nil || outcome.Contract != contract.RowHeaderTransportContract || outcome.Action != call.Action() ||
		outcome.RuntimeQualified || outcome.Activated { t.Fatal("native transport outcome absent or promoted") }
	digest := sha256.Sum256(call.Raw())
	if outcome.InputSHA256 != hex.EncodeToString(digest[:]) { t.Fatal("native carrier lost exact input correlation") }
	operationID := call.Capture().OperationID
	if call.Action() != contract.WriterCapture {
		_, retained, err := contract.IntentForRetainedRequest(call.Raw())
		if err != nil { t.Fatal(err) }
		operationID = retained.OperationID
	}
	if outcome.OperationID != operationID { t.Fatal("native carrier changed original operation identity") }
	raw := contract.EncodeWriterTransportOutcome(call, outcome)
	if len(raw) == 0 || len(raw) > contract.MaximumWriterTransportBytes { t.Fatal("bounded native transport absent") }
	var roundtrip contract.WriterTransportOutcome
	if err := json.Unmarshal([]byte(raw), &roundtrip); err != nil { t.Fatal(err) }
	if !reflect.DeepEqual(*outcome, roundtrip) {
		t.Fatal("actual native result/event carrier changed or failed its closed encoder")
	}
}

func managedTableNativeQuietOutcome(t *testing.T, call contract.WriterCall, outcome *contract.WriterTransportOutcome) *contract.WriterResult {
	t.Helper()
	managedTableNativeTransport(t, call, outcome)
	if outcome.Result == nil || outcome.AttemptState != "not-attempted" || len(outcome.ResponseEvent) != 0 ||
		outcome.ResponseEventState != "none" || outcome.OtherSessionsState != "not-attempted" || len(outcome.Errors) != 0 {
		t.Fatal("capture/status/discard/already-attempted Apply published or replayed an event")
	}
	return outcome.Result
}

func managedTableNativeRefusedOutcome(t *testing.T, call contract.WriterCall, outcome *contract.WriterTransportOutcome) {
	t.Helper()
	managedTableNativeTransport(t, call, outcome)
	if outcome.Result != nil || outcome.AttemptState != "not-attempted" || len(outcome.ResponseEvent) != 0 ||
		outcome.ResponseEventState != "none" || outcome.OtherSessionsState != "not-attempted" || len(outcome.Errors) == 0 {
		t.Fatal("refused fresh command acquired an event or lost its refusal outcome")
	}
}

func managedTableNativeResponseEvent(t *testing.T, outcome *contract.WriterTransportOutcome, after *contract.Observation, rowID string) {
	t.Helper()
	if outcome == nil || outcome.AttemptState != "attempted-succeeded" || outcome.ResponseEventState != "included" ||
		len(outcome.ResponseEvent) == 0 || len(outcome.ResponseEvent) > contract.MaximumWriterEventBytes ||
		outcome.OtherSessionsState != "attempted" || len(outcome.Errors) != 0 || after == nil || after.Snapshot.Topology == nil {
		t.Fatal("one original command did not retain its independent native response event")
	}
	var response pb.ResponseEvent
	if err := response.Unmarshal(outcome.ResponseEvent); err != nil { t.Fatal("original response codec refused native bytes:", err) }
	if response.ContextId != after.ObjectID || response.TraceId != "" || len(response.Messages) == 0 {
		t.Fatal("original response object/context or message sequence differs")
	}
	wantRows := make([]string, len(after.Snapshot.Topology.Rows))
	for i, row := range after.Snapshot.Topology.Rows { wantRows[i] = row.ID }
	rowEvents, orderEvents := 0, 0
	for _, message := range response.Messages {
		if message == nil || message.SpaceId != after.SpaceID { t.Fatal("native event lost original Space identity") }
		if row := message.GetBlockSetTableRow(); row != nil {
			if row.Id != rowID || row.IsHeader == nil || !row.IsHeader.Value { t.Fatal("original response row-header event differs") }
			rowEvents++
		}
		if order := message.GetBlockSetChildrenIds(); order != nil && order.Id == after.Snapshot.Topology.RowsLayoutID {
			if !slices.Equal(order.ChildrenIds, wantRows) { t.Fatal("original response row ordering differs from actual native post-read") }
			orderEvents++
		}
	}
	if rowEvents != 1 || orderEvents != 1 { t.Fatal("original row/header and row-container events were lost or duplicated") }
	// The complete actual native bytes, including their original order and any
	// ancillary messages, are retained by the caller. No event is reconstructed.
}

func managedTableNativeCaptureInput(t *testing.T, request contract.Request, rowID string, isHeader bool) []byte {
	t.Helper()
	var randomID [32]byte
	if _, err := rand.Read(randomID[:]); err != nil { t.Fatal(err) }
	raw, err := json.Marshal(contract.RowHeaderCaptureRequest{Contract: contract.RowHeaderCaptureContract,
		OperationID: hex.EncodeToString(randomID[:]), AccountID: request.AccountID,
		SpaceID: request.SpaceID, ObjectID: request.ObjectID, TableID: request.TableID,
		RowID: rowID, IsHeader: isHeader})
	if err != nil { t.Fatal(err) }
	return raw
}

func managedTableNativeDecode(t *testing.T, action contract.WriterAction, raw []byte) contract.WriterCall {
	t.Helper()
	call, err := contract.DecodeWriterCall(action, string(raw))
	if err != nil { t.Fatal("decode exact original writer request:", err) }
	return call
}

func managedTableNativeResult(t *testing.T, result *contract.WriterResult, state string) string {
	t.Helper()
	if result == nil || result.State != state { t.Fatal("unexpected native writer result state") }
	raw, err := contract.EncodeWriterResult(result)
	if err != nil { t.Fatal("native result failed its closed encoder:", err) }
	return raw
}

func managedTableNativeRequireACK(t *testing.T, result *contract.WriterResult) {
	t.Helper()
	if result == nil || !result.NativeOwnerAuthorized || !result.HistoryCompatibilityVerified ||
		!result.MatchedRecordEffectVerified || !result.VerifiedACK || result.SignedRecord == nil ||
		result.CurrentEffect == nil || result.CurrentEffect.State != "verified-current" ||
		result.CurrentEffect.DocumentChangeID == "" ||
		!slices.Equal(result.CurrentEffect.ObservedHeadIDs, []string{result.CurrentEffect.DocumentChangeID}) ||
		result.RuntimeQualified || result.Activated {
		t.Fatal("native signed record/effect/current projection are not all independently qualified")
	}
}

func managedTableNativeObserve(t *testing.T, ctx context.Context, service *Service, token string, request contract.Request) *contract.Observation {
	t.Helper()
	// Only the pure observer is retried for an original busy lock. Capture and
	// Apply are never retried or recaptured on an uncertain failure.
	ticker := time.NewTicker(25 * time.Millisecond)
	defer ticker.Stop()
	for {
		result, err := service.ObserveLoadedTable(ctx, token, request)
		if err == nil {
			if _, encodeErr := contract.EncodeObservation(result); encodeErr != nil { t.Fatal(encodeErr) }
			return result
		}
		if !errors.Is(err, contract.ErrBusy) { t.Fatal("original loaded table observation failed:", err) }
		select {
		case <-ctx.Done(): t.Fatal("original fixture deadline during observation:", ctx.Err())
		case <-ticker.C:
		}
	}
}

func managedTableNativeRequireTopology(t *testing.T, before, after *contract.Observation, rowID string) {
	t.Helper()
	if before == nil || after == nil || before.Snapshot.Topology == nil || after.Snapshot.Topology == nil ||
		!after.Snapshot.Supported || before.AccountID != after.AccountID || before.SpaceID != after.SpaceID ||
		before.ObjectID != after.ObjectID || before.TableID != after.TableID ||
		before.Revision.RootID != after.Revision.RootID || before.Revision.RootSHA256 != after.Revision.RootSHA256 ||
		!bytes.Equal(before.Revision.RootRaw, after.Revision.RootRaw) {
		t.Fatal("native owner/root or original table observation changed unexpectedly")
	}
	left, right := before.Snapshot.Topology, after.Snapshot.Topology
	if left.ColumnsLayoutID != right.ColumnsLayoutID || left.RowsLayoutID != right.RowsLayoutID ||
		!slices.Equal(left.ColumnIDs, right.ColumnIDs) || len(left.Rows) != 3 || len(right.Rows) != 3 {
		t.Fatal("unrelated native table topology changed")
	}
	want := []string{rowID, left.Rows[0].ID, left.Rows[1].ID}
	for i, row := range right.Rows {
		if row.ID != want[i] || row.IsHeader != (i == 0) || len(row.Cells) != 0 {
			t.Fatal("original RowSetHeader/stable partition or sparse cells differ")
		}
	}
}

func managedTableNativeHistory(t *testing.T, ctx context.Context, tree objecttree.ObjectTree) *objecttree.VerifiedRawHistory {
	t.Helper()
	// No owner/tree/ACL lock is held. This is the original native signature,
	// ACL and retained-history reader, not the new writer's result mapper.
	history, err := objecttree.ReadVerifiedStoredHistory(ctx, tree)
	if err != nil || history == nil { t.Fatal("original verified native history failed:", err) }
	if err = objecttree.ValidateVerifiedHistoryEnvelopes(history); err != nil { t.Fatal(err) }
	return history
}

func managedTableNativeRecordMap(t *testing.T, history *objecttree.VerifiedRawHistory) map[string]string {
	t.Helper()
	result := make(map[string]string, len(history.Records))
	for _, record := range history.Records {
		if record.Raw == nil || record.Change == nil || record.Raw.Id != record.Change.Id || record.Raw.Id == "" || result[record.Raw.Id] != "" {
			t.Fatal("native history record identity/uniqueness differs")
		}
		digest := sha256.Sum256(record.Raw.RawChange)
		result[record.Raw.Id] = hex.EncodeToString(digest[:])
	}
	return result
}

func managedTableNativeRequireSignedRecord(t *testing.T, history *objecttree.VerifiedRawHistory, retained []byte, ack *contract.WriterResult) {
	t.Helper()
	wanted, capture, err := contract.IntentForRetainedRequest(retained)
	if err != nil { t.Fatal(err) }
	operation, err := contract.DecodeRowHeaderOperation(capture.OperationBytes)
	if err != nil { t.Fatal(err) }
	matched := 0
	for _, record := range history.Records {
		if record.Raw.Id == history.RootID { continue }
		value, decodeErr := sourceimpl.UnmarshalChangeStrict(record.Change, record.Plaintext)
		if decodeErr != nil { t.Fatal("original native history decode failed:", decodeErr) }
		change, ok := value.(*pb.Change)
		if !ok || change == nil { t.Fatal("original native Change missing") }
		if change.ManagedTableIntent == nil || change.ManagedTableIntent.OperationId != wanted.OperationId { continue }
		matched++
		if !proto.Equal(change.ManagedTableIntent, wanted) || record.Change.Identity == nil ||
			record.Change.Identity.Account() != capture.AccountID || record.Raw.Id != ack.SignedRecord.NativeChangeID ||
			!bytes.Equal(record.Raw.RawChange, ack.SignedRecord.NativeRawChange) ||
			!managedTableNativeSameIDs(record.Change.PreviousIds, capture.ExpectedHeadIDs) ||
			!managedTableNativeSameIDs(record.Change.PreviousIds, ack.SignedRecord.NativeParentIDs) ||
			change.Timestamp != record.Change.Timestamp || record.Change.IsSnapshot || record.Change.IsDerived ||
			change.Snapshot != nil || len(change.FileKeys) != 0 || change.IntegrationName != "" ||
			change.ChangeType != domain.ChangeTypeUserChange.Raw() {
			t.Fatal("returned ACK differs from the actual signed native record/author/parents/intent")
		}
		rowEvents := 0
		for _, content := range change.Content {
			if update := content.GetBlockUpdate(); update != nil {
				for _, message := range update.Events {
					row := message.GetBlockSetTableRow()
					if row != nil && row.Id == operation.RowID && row.IsHeader != nil && row.IsHeader.Value == operation.IsHeader && message.SpaceId == capture.SpaceID { rowEvents++ }
				}
			}
		}
		if rowEvents != 1 { t.Fatal("matched signed Change does not contain the actual requested row event") }
	}
	if matched != 1 { t.Fatal("original full retained history does not contain exactly one immutable intent") }
}

func managedTableNativeSameReceipt(t *testing.T, first, next *contract.WriterResult) {
	t.Helper()
	if first == nil || next == nil || first.SignedRecord == nil || next.SignedRecord == nil ||
		first.OperationID != next.OperationID || first.RequestSHA256 != next.RequestSHA256 ||
		first.SignedRecord.NativeChangeID != next.SignedRecord.NativeChangeID ||
		first.SignedRecord.NativeRawSHA256 != next.SignedRecord.NativeRawSHA256 ||
		!bytes.Equal(first.SignedRecord.NativeRawChange, next.SignedRecord.NativeRawChange) ||
		!managedTableNativeSameIDs(first.SignedRecord.NativeParentIDs, next.SignedRecord.NativeParentIDs) {
		t.Fatal("warm/cold status changed the historical native receipt identity")
	}
}

func managedTableNativeSameIDs(left, right []string) bool {
	left, right = slices.Clone(left), slices.Clone(right)
	slices.Sort(left)
	slices.Sort(right)
	return slices.Equal(left, right)
}
