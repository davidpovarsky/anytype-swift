package managedtablecontract

import (
	"bytes"
	"context"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"reflect"
	"slices"

	"github.com/anyproto/any-sync/app"
	gogoproto "github.com/gogo/protobuf/proto"

	"github.com/anyproto/anytype-heart/core/session"
	"github.com/anyproto/anytype-heart/pb"
)

const (
	RowHeaderCaptureContract = "pinkha-heart-owned-table-row-header-capture-v1"
	RowHeaderResultContract = "pinkha-heart-owned-table-row-header-result-v1"
	MaximumWriterCaptureBytes = 16 << 10
	MaximumWriterResultBytes = 8 << 20
	// Equal to the original observation bound, without importing symbols
	// compiled only under the observation's independent build condition.
	MaximumWriterNativeRootBytes = 256 << 10
)

var (
	ErrWriterBinding = errors.New("Heart table writer: original full-session lifecycle binding required")
	ErrWriterPending = errors.New("Heart table writer: unresolved original capture; exact status or unconsumed discard required")
	ErrWriterCollision = errors.New("Heart table writer: immutable operation identity or request differs")
	ErrWriterCaptureUnavailable = errors.New("Heart table writer: original one-shot capture unavailable; status only")
)

// WriterAction is selected by a distinct native entry, never by a callback or
// authority field in the caller's JSON. None of these DATA values is admission.
type WriterAction string

const (
	WriterCapture WriterAction = "capture"
	WriterApply WriterAction = "apply"
	WriterStatus WriterAction = "status"
	WriterDiscard WriterAction = "discard-capture"
)

type WriterScope struct {
	AccountID string
	SpaceID string
	ObjectID string
	TableID string
}

type RowHeaderCaptureRequest struct {
	Contract string `json:"contract"`
	OperationID string `json:"operationID"`
	AccountID string `json:"accountID"`
	SpaceID string `json:"spaceID"`
	ObjectID string `json:"objectID"`
	TableID string `json:"tableID"`
	RowID string `json:"rowID"`
	IsHeader bool `json:"isHeader"`
}

type WriterCall struct {
	action WriterAction
	raw []byte
	capture RowHeaderCaptureRequest
	intent IntentCapture
}

func DecodeWriterCall(action WriterAction, raw string) (WriterCall, error) {
	call := WriterCall{action: action}
	if action == WriterCapture {
		if len(raw) == 0 || len(raw) > MaximumWriterCaptureBytes { return WriterCall{}, ErrIntent }
		fields, err := closedIntentObject([]byte(raw), "contract", "operationID", "accountID", "spaceID", "objectID", "tableID", "rowID", "isHeader")
		if err != nil { return WriterCall{}, err }
		destinations := map[string]*string{
			"contract": &call.capture.Contract, "operationID": &call.capture.OperationID,
			"accountID": &call.capture.AccountID, "spaceID": &call.capture.SpaceID,
			"objectID": &call.capture.ObjectID, "tableID": &call.capture.TableID, "rowID": &call.capture.RowID,
		}
		for name, destination := range destinations {
			*destination, err = intentString(fields[name])
			if err != nil { return WriterCall{}, err }
		}
		if call.capture.Contract != RowHeaderCaptureContract || !lowerSHA256(call.capture.OperationID) { return WriterCall{}, ErrIntent }
		if !bytes.Equal(fields["isHeader"], []byte("true")) && !bytes.Equal(fields["isHeader"], []byte("false")) { return WriterCall{}, ErrIntent }
		call.capture.IsHeader = bytes.Equal(fields["isHeader"], []byte("true"))
	} else {
		if action != WriterApply && action != WriterStatus && action != WriterDiscard { return WriterCall{}, ErrIntent }
		_, capture, err := IntentForRetainedRequest([]byte(raw))
		if err != nil { return WriterCall{}, err }
		call.intent = capture
	}
	call.raw = []byte(raw)
	return call, nil
}

func (call WriterCall) Validate() error {
	_, err := DecodeWriterCall(call.action, string(call.raw))
	return err
}

func (call WriterCall) Action() WriterAction { return call.action }
func (call WriterCall) Raw() []byte { return bytes.Clone(call.raw) }
func (call WriterCall) Capture() RowHeaderCaptureRequest { return call.capture }
func (call WriterCall) Scope() WriterScope {
	if call.action == WriterCapture {
		return WriterScope{AccountID: call.capture.AccountID, SpaceID: call.capture.SpaceID, ObjectID: call.capture.ObjectID, TableID: call.capture.TableID}
	}
	return WriterScope{AccountID: call.intent.AccountID, SpaceID: call.intent.SpaceID, ObjectID: call.intent.ObjectID, TableID: call.intent.TableID}
}

// WriterSessionBinding is internal native plumbing. Only the original private
// application implementation below is accepted. Its getters expose original
// objects for identity comparison, never a checker callback or wire authority.
// A public native client cannot construct or receive this object.
type WriterSessionBinding interface {
	NativeTableApplication() *app.App
	NativeTableSessions() session.Service
	NativeTableTokenDigest() [sha256.Size]byte
	NativeTableEventContext() session.Context
	NativeTableCallObservation() *WriterNativeCallObservation
}

func RequireOriginalWriterSession(binding WriterSessionBinding) error {
	actual := reflect.TypeOf(binding)
	if actual == nil || actual.Kind() != reflect.Pointer || reflect.ValueOf(binding).IsNil() ||
		actual.Elem().PkgPath() != "github.com/anyproto/anytype-heart/core/application" ||
		actual.Elem().Name() != "managedTableWriterSession" { return ErrWriterBinding }
	service := binding.NativeTableSessions()
	actualService := reflect.TypeOf(service)
	if binding.NativeTableApplication() == nil || actualService == nil || actualService.Kind() != reflect.Pointer || reflect.ValueOf(service).IsNil() ||
		actualService.Elem().PkgPath() != "github.com/anyproto/anytype-heart/core/session" || actualService.Elem().Name() != "service" { return ErrWriterBinding }
	ctx := binding.NativeTableEventContext()
	if ctx == nil || ctx.ID() == "" || sha256.Sum256([]byte(ctx.ID())) != binding.NativeTableTokenDigest() { return ErrWriterBinding }
	if binding.NativeTableCallObservation() == nil { return ErrWriterBinding }
	return nil
}

// EncodeCapturedRowHeader constructs the existing signed-intent request once.
// Original owner/root/head/model capture remains separate; these are DATA.
// Recovery retains these exact returned bytes instead of invoking this encoder.
func EncodeCapturedRowHeader(input RowHeaderCaptureRequest, rootID, rootSHA string, heads []string, comparisons []byte) ([]byte, error) {
	operation := struct {
		Kind string `json:"kind"`
		RowID string `json:"rowID"`
		IsHeader bool `json:"isHeader"`
	}{RowHeaderOperation, input.RowID, input.IsHeader}
	request := struct {
		Contract string `json:"contract"`
		OperationID string `json:"operationID"`
		AccountID string `json:"accountID"`
		SpaceID string `json:"spaceID"`
		ObjectID string `json:"objectID"`
		RootID string `json:"rootID"`
		RootSHA256 string `json:"rootSHA256"`
		ExpectedHeadIDs []string `json:"expectedHeadIDs"`
		TableID string `json:"tableID"`
		Operation any `json:"operation"`
		Comparisons json.RawMessage `json:"knownModelComparisons"`
	}{RowHeaderContract, input.OperationID, input.AccountID, input.SpaceID, input.ObjectID, rootID, rootSHA, append([]string(nil), heads...), input.TableID, operation, bytes.Clone(comparisons)}
	if input.Contract != RowHeaderCaptureContract { return nil, ErrIntent }
	raw, err := json.Marshal(request)
	if err != nil { return nil, err }
	if _, _, err = IntentForRetainedRequest(raw); err != nil { return nil, err }
	return raw, nil
}

type WriterSignedRecord struct {
	NativeChangeID string `json:"nativeChangeID"`
	NativeRawChange []byte `json:"nativeRawChange"`
	NativeRawSHA256 string `json:"nativeRawSHA256"`
	NativeParentIDs []string `json:"nativeParentIDs"`
	ObservedHeadIDs []string `json:"observedHeadIDs"`
}

type WriterCurrentEffect struct {
	State string `json:"state"`
	ObservedHeadIDs []string `json:"observedHeadIDs"`
	DocumentChangeID string `json:"documentChangeID"`
	Scope string `json:"scope"`
}

// Signed identity, the matched record's native effect, and today's effect are
// deliberately separate. A tag in a signed record does not establish an ACK.
type WriterResult struct {
	Contract string `json:"contract"`
	State string `json:"state"`
	OperationID string `json:"operationID"`
	RequestSHA256 string `json:"requestSHA256"`
	RetainedRequest []byte `json:"retainedRequest"`
	SignedRecord *WriterSignedRecord `json:"signedRecord"`
	HistoryCompatibilityVerified bool `json:"historyCompatibilityVerified"`
	MatchedRecordEffectVerified bool `json:"matchedRecordEffectVerified"`
	CurrentEffect *WriterCurrentEffect `json:"currentEffect"`
	VerifiedACK bool `json:"verifiedACK"`
	NativeOwnerAuthorized bool `json:"nativeOwnerAuthorized"`
	RuntimeQualified bool `json:"runtimeQualified"`
	Activated bool `json:"activated"`
}

func NewWriterResult(state string, retained []byte) (*WriterResult, error) {
	_, capture, err := IntentForRetainedRequest(retained)
	if err != nil { return nil, err }
	digest := sha256.Sum256(retained)
	return &WriterResult{Contract: RowHeaderResultContract, State: state, OperationID: capture.OperationID,
		RequestSHA256: hex.EncodeToString(digest[:])}, nil
}

func EncodeWriterResult(result *WriterResult) (string, error) {
	if result == nil || result.Contract != RowHeaderResultContract || !lowerSHA256(result.OperationID) || !lowerSHA256(result.RequestSHA256) ||
		!result.NativeOwnerAuthorized || result.RuntimeQualified || result.Activated { return "", ErrWriterBinding }
	switch result.State {
	case "captured":
		_, capture, err := IntentForRetainedRequest(result.RetainedRequest)
		digest := sha256.Sum256(result.RetainedRequest)
		if err != nil || capture.OperationID != result.OperationID || hex.EncodeToString(digest[:]) != result.RequestSHA256 ||
			result.SignedRecord != nil || result.CurrentEffect != nil || result.VerifiedACK || result.MatchedRecordEffectVerified || result.HistoryCompatibilityVerified { return "", ErrIntent }
	case "capture-discarded", "outcome-pending":
		if len(result.RetainedRequest) != 0 || result.SignedRecord != nil || result.CurrentEffect != nil || result.VerifiedACK || result.MatchedRecordEffectVerified || result.HistoryCompatibilityVerified { return "", ErrIntent }
	case "signed-record-observed", "verified-row-header-commit":
		if len(result.RetainedRequest) != 0 || result.SignedRecord == nil || result.CurrentEffect == nil || !result.HistoryCompatibilityVerified { return "", ErrIntent }
		record := result.SignedRecord
		digest := sha256.Sum256(record.NativeRawChange)
		if !validIntentIdentifier(record.NativeChangeID) || len(record.NativeRawChange) == 0 || len(record.NativeRawChange) > 10<<20 ||
			hex.EncodeToString(digest[:]) != record.NativeRawSHA256 || !validIntentHeads(record.NativeParentIDs) || !validIntentHeads(record.ObservedHeadIDs) ||
			!validIntentHeads(result.CurrentEffect.ObservedHeadIDs) || !slices.Equal(result.CurrentEffect.ObservedHeadIDs, record.ObservedHeadIDs) ||
			len(result.CurrentEffect.DocumentChangeID) > maximumIntentIdentifierBytes || result.CurrentEffect.Scope != "complete-captured-known-model-graph" { return "", ErrIntent }
		if result.CurrentEffect.State != "verified-current" && result.CurrentEffect.State != "not-current" && result.CurrentEffect.State != "unavailable" { return "", ErrIntent }
		if (result.State == "verified-row-header-commit") != result.VerifiedACK || result.VerifiedACK != result.MatchedRecordEffectVerified ||
			(result.CurrentEffect.State == "verified-current" && !result.MatchedRecordEffectVerified) { return "", ErrIntent }
	default:
		return "", ErrIntent
	}
	raw, err := json.Marshal(result)
	if err != nil { return "", err }
	if len(raw) > MaximumWriterResultBytes { return "", ErrIntent }
	return string(raw), nil
}

const (
	RowHeaderTransportContract = "pinkha-heart-owned-table-row-header-transport-v1"
	MaximumWriterEventBytes = 8 << 20
	MaximumWriterTransportBytes = 24 << 20
)

var ErrWriterEventSender = errors.New("Heart table writer: original native event sender required")

// WriterNativeCallObservation is DATA owned by one newly constructed private
// application binding. It is neither pending capture authority nor a replay
// record. Only that binding's observation is consumed by Service. The original
// binding/context is admitted and retained BEFORE Apply; later owner checks
// must not prevent retaining the actual command outcome or event bytes.
type WriterNativeCallObservation struct {
	recorded bool
	attempted bool
	applyErr error
	event *pb.ResponseEvent
	eventBytes []byte
	eventCode string
}

func (observation *WriterNativeCallObservation) CanRecord() bool {
	return observation != nil && !observation.recorded
}

// RecordApply is called once immediately after the actual bridge.Apply, while
// its original owner lock is still held. The context is the same private native
// context captured before that call. No post-command authority check, callback
// or second capture can erase this observation. Original Apply failure may
// follow a live State merge; its populated context is deliberately suppressed.
func (observation *WriterNativeCallObservation) RecordApply(attempted bool, applyErr error, nativeContext session.Context) {
	if observation == nil || observation.recorded { return }
	observation.recorded, observation.attempted, observation.applyErr = true, attempted, applyErr
	if !attempted || applyErr != nil { return }
	if nativeContext == nil { observation.eventCode = "native-event-unavailable"; return }
	original := nativeContext.GetResponseEvent()
	if original == nil { observation.eventCode = "native-event-unavailable"; return }
	// The original protobuf clone detaches all message/model DATA before the
	// owner lock unwinds. Native other-session eligibility does not depend on
	// successful wire encoding or its cap; it uses this original detached event.
	observation.event, _ = gogoproto.Clone(original).(*pb.ResponseEvent)
	if observation.event == nil { observation.eventCode = "native-event-unavailable"; return }
	if observation.event.Size() > MaximumWriterEventBytes { observation.eventCode = "native-event-bounds"; return }
	raw, err := observation.event.Marshal()
	if err != nil { observation.eventCode = "native-event-encode-failed"; return }
	if len(raw) == 0 || len(raw) > MaximumWriterEventBytes { observation.eventCode = "native-event-bounds"; return }
	observation.eventBytes = raw
}

func (observation *WriterNativeCallObservation) Attempted() bool {
	return observation != nil && observation.recorded && observation.attempted
}

func (observation *WriterNativeCallObservation) CommandSucceeded() bool {
	return observation.Attempted() && observation.applyErr == nil
}

func (observation *WriterNativeCallObservation) CommandError() error {
	if !observation.Attempted() { return nil }
	return observation.applyErr
}

// OriginalResponseEvent is detached native DATA, not a publication lease.
// Service must perform its independent current sender/lifecycle fence.
func (observation *WriterNativeCallObservation) OriginalResponseEvent() *pb.ResponseEvent {
	if observation == nil || !observation.CommandSucceeded() { return nil }
	return observation.event
}

type WriterTransportError struct {
	Stage string `json:"stage"`
	Code string `json:"code"`
}

// This carrier is separate from the signed-result DTO. Included event bytes
// and an attempted original sender call never mean delivered or verified ACK.
type WriterTransportOutcome struct {
	Contract string `json:"contract"`
	Action WriterAction `json:"action"`
	OperationID string `json:"operationID"`
	InputSHA256 string `json:"inputSHA256"`
	AttemptState string `json:"attemptState"`
	Result *WriterResult `json:"result"`
	ResponseEvent []byte `json:"responseEvent"`
	ResponseEventState string `json:"responseEventState"`
	OtherSessionsState string `json:"otherSessionsState"`
	Errors []WriterTransportError `json:"errors"`
	RuntimeQualified bool `json:"runtimeQualified"`
	Activated bool `json:"activated"`
}

func NewWriterTransportOutcome(call WriterCall, observation *WriterNativeCallObservation) *WriterTransportOutcome {
	digest := sha256.Sum256(call.raw)
	operation := call.intent.OperationID
	if call.action == WriterCapture { operation = call.capture.OperationID }
	outcome := &WriterTransportOutcome{Contract: RowHeaderTransportContract, Action: call.action,
		OperationID: operation, InputSHA256: hex.EncodeToString(digest[:]), AttemptState: "not-attempted",
		ResponseEventState: "none", OtherSessionsState: "not-attempted", Errors: []WriterTransportError{}}
	if observation != nil && observation.Attempted() {
		outcome.AttemptState = "attempted-failed"
		if observation.CommandSucceeded() {
			outcome.AttemptState = "attempted-succeeded"
			outcome.ResponseEvent = bytes.Clone(observation.eventBytes)
			outcome.ResponseEventState = "unavailable"
			if len(outcome.ResponseEvent) != 0 { outcome.ResponseEventState = "included" }
			if observation.eventCode != "" { outcome.AddError("event-encoding", observation.eventCode) }
		} else { outcome.AddError("command", "original-apply-failed") }
	}
	return outcome
}

func writerTransportErrorAllowed(stage, code string) bool {
	switch stage {
	case "operation":
		switch code {
		case "canceled", "deadline-exceeded", "writer-binding-refused", "capture-pending", "operation-collision", "capture-unavailable", "intent-refused", "compatibility-refused", "native-refused": return true
		}
	case "command": return code == "original-apply-failed"
	case "owner": return code == "native-owner-refused"
	case "publication": return code == "native-owner-refused" || code == "native-sender-refused" || code == "native-event-unavailable"
	case "event-encoding": return code == "native-event-unavailable" || code == "native-event-bounds" || code == "native-event-encode-failed"
	case "result-encoding": return code == "native-result-refused"
	case "transport-encoding": return code == "native-outcome-refused" || code == "native-outcome-bounds" || code == "native-outcome-encode-failed"
	}
	return false
}

func (outcome *WriterTransportOutcome) AddError(stage, code string) {
	if outcome == nil { return }
	if !writerTransportErrorAllowed(stage, code) { stage, code = "transport-encoding", "native-outcome-refused" }
	for _, prior := range outcome.Errors { if prior.Stage == stage { return } }
	outcome.Errors = append(outcome.Errors, WriterTransportError{Stage: stage, Code: code})
}

func (outcome *WriterTransportOutcome) AddOperationError(err error) {
	if err == nil { return }
	code := "native-refused"
	switch {
	case errors.Is(err, context.Canceled): code = "canceled"
	case errors.Is(err, context.DeadlineExceeded): code = "deadline-exceeded"
	case errors.Is(err, ErrWriterBinding): code = "writer-binding-refused"
	case errors.Is(err, ErrWriterPending): code = "capture-pending"
	case errors.Is(err, ErrWriterCollision): code = "operation-collision"
	case errors.Is(err, ErrWriterCaptureUnavailable): code = "capture-unavailable"
	case errors.Is(err, ErrIntent): code = "intent-refused"
	case errors.Is(err, ErrCompatibility): code = "compatibility-refused"
	}
	outcome.AddError("operation", code)
}

// EncodeWriterTransportOutcome has no Go-error-only post-attempt fallback. Its
// correlation comes from the already decoded immutable native input; result
// validation reuses EncodeWriterResult without altering that function. A whole
// refused component is labeled; event bytes are never silently truncated. The
// successful sender offer is independent of these later representation checks.
func EncodeWriterTransportOutcome(call WriterCall, outcome *WriterTransportOutcome) string {
	wire := NewWriterTransportOutcome(call, nil)
	if outcome == nil { wire.AddError("transport-encoding", "native-outcome-refused") } else {
		wire.AttemptState, wire.OtherSessionsState = outcome.AttemptState, outcome.OtherSessionsState
		for _, failure := range outcome.Errors { wire.AddError(failure.Stage, failure.Code) }
		if outcome.Contract != wire.Contract || outcome.Action != wire.Action || outcome.OperationID != wire.OperationID ||
			outcome.InputSHA256 != wire.InputSHA256 || outcome.RuntimeQualified || outcome.Activated {
			wire.AddError("transport-encoding", "native-outcome-refused")
		}
		if wire.AttemptState != "not-attempted" && wire.AttemptState != "attempted-failed" && wire.AttemptState != "attempted-succeeded" {
			wire.AttemptState = "not-attempted"; wire.AddError("transport-encoding", "native-outcome-refused")
		}
		if wire.OtherSessionsState != "not-attempted" && wire.OtherSessionsState != "attempted" {
			wire.OtherSessionsState = "not-attempted"; wire.AddError("transport-encoding", "native-outcome-refused")
		}
		if call.Action() != WriterApply && wire.AttemptState != "not-attempted" {
			wire.AttemptState = "not-attempted"; wire.AddError("transport-encoding", "native-outcome-refused")
		}
		if wire.AttemptState == "attempted-succeeded" && call.Action() == WriterApply {
			wire.ResponseEventState = "unavailable"
			if len(outcome.ResponseEvent) > 0 && len(outcome.ResponseEvent) <= MaximumWriterEventBytes {
				wire.ResponseEvent, wire.ResponseEventState = bytes.Clone(outcome.ResponseEvent), "included"
			} else if len(outcome.ResponseEvent) > MaximumWriterEventBytes { wire.AddError("event-encoding", "native-event-bounds") }
		} else {
			if len(outcome.ResponseEvent) != 0 || wire.OtherSessionsState != "not-attempted" || (call.Action() != WriterApply && wire.AttemptState != "not-attempted") {
				wire.AddError("transport-encoding", "native-outcome-refused")
			}
			wire.ResponseEvent, wire.ResponseEventState, wire.OtherSessionsState = nil, "none", "not-attempted"
		}
		if outcome.ResponseEventState != wire.ResponseEventState { wire.AddError("transport-encoding", "native-outcome-refused") }
		if outcome.Result != nil {
			_, err := EncodeWriterResult(outcome.Result)
			if err != nil || outcome.Result.OperationID != wire.OperationID || (call.Action() != WriterCapture && outcome.Result.RequestSHA256 != wire.InputSHA256) {
				wire.AddError("result-encoding", "native-result-refused")
			} else { wire.Result = outcome.Result }
		}
	}
	raw, err := json.Marshal(wire)
	if err != nil || len(raw) > MaximumWriterTransportBytes {
		// Both individually bounded components fit below24MiB, including base64
		// and the closed metadata. This guard still retains an explicit outcome
		// if a future shape violates that arithmetic; no Go error drops an event.
		wire.Result = nil
		code := "native-outcome-bounds"; if err != nil { code = "native-outcome-encode-failed" }
		wire.AddError("transport-encoding", code)
		raw, _ = json.Marshal(wire) // fixed scalar/byte/error fields; no custom marshaler or cycle
	}
	return string(raw)
}
