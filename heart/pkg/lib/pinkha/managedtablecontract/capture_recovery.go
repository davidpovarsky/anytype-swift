package managedtablecontract

import (
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
)

const (
	RowHeaderCaptureRecoveryContract    = "pinkha-heart-owned-table-row-header-recovery-transport-v1"
	RowHeaderCaptureRetrievalCapability = "pinkha-heart-owned-table-row-header-retrieval-v1"
	CaptureRetrievalAction              = "retrieve-capture-for-discard"
	CaptureRetrievalAuthority           = "discard-and-status-only"
	CaptureRetrievedForDiscard          = "capture-available-for-discard"
	CaptureRetrievalUnavailable         = "capture-unavailable"
	CaptureRetrievalPending             = "outcome-pending"
	// The sole variable-sized value is the same base64 retained request as in
	// the original bounded captured WriterResult. All additional envelope values
	// are closed ASCII constants, two 64-hex hashes, an operation ID and booleans.
	// The extra 4 KiB admits that fixed envelope without truncating original bytes.
	MaximumCaptureRecoveryBytes = MaximumWriterResultBytes + (4 << 10)
)

// CaptureRecoveryCall is a distinct DATA family. The existing strict capture
// parser supplies its exact original input, but no WriterCall is exposed and
// no original capture/Apply dispatch is selected by this type.
type CaptureRecoveryCall struct {
	input WriterCall
}

func DecodeCaptureRecoveryCall(raw string) (CaptureRecoveryCall, error) {
	input, err := DecodeWriterCall(WriterCapture, raw)
	if err != nil {
		return CaptureRecoveryCall{}, err
	}
	return CaptureRecoveryCall{input: input}, nil
}

func (call CaptureRecoveryCall) Validate() error {
	if call.input.Action() != WriterCapture {
		return ErrIntent
	}
	return call.input.Validate()
}

func (call CaptureRecoveryCall) Raw() []byte                      { return call.input.Raw() }
func (call CaptureRecoveryCall) Capture() RowHeaderCaptureRequest { return call.input.Capture() }
func (call CaptureRecoveryCall) Scope() WriterScope               { return call.input.Scope() }
func (call CaptureRecoveryCall) InputSHA256() string {
	digest := sha256.Sum256(call.input.raw)
	return hex.EncodeToString(digest[:])
}

// This result is not a live-capture Apply ticket. Its authority remains
// discard/status-only even for the original token. A read neither revokes
// independently held original-token authority nor creates/rebinds any authority.
// No native response event, sender offer, mutation or signed ACK is represented.
type CaptureRecoveryResult struct {
	Contract                string `json:"contract"`
	Capability              string `json:"capability"`
	Action                  string `json:"action"`
	State                   string `json:"state"`
	OperationID             string `json:"operationID"`
	CaptureInputSHA256      string `json:"captureInputSHA256"`
	Authority               string `json:"authority"`
	RetainedRequest         []byte `json:"retainedRequest"`
	RequestSHA256           string `json:"requestSHA256"`
	NativeOwnerAuthorized   bool   `json:"nativeOwnerAuthorized"`
	ApplyEligible           bool   `json:"applyEligible"`
	NativeMutationAttempted bool   `json:"nativeMutationAttempted"`
	ResponseEventAvailable  bool   `json:"responseEventAvailable"`
	OtherSessionsOffered    bool   `json:"otherSessionsOffered"`
	VerifiedACK             bool   `json:"verifiedACK"`
	RuntimeQualified        bool   `json:"runtimeQualified"`
	Activated               bool   `json:"activated"`
}

func NewCaptureRecoveryResult(call CaptureRecoveryCall, state string, retained []byte) (*CaptureRecoveryResult, error) {
	if err := call.Validate(); err != nil {
		return nil, err
	}
	if len(retained) > MaximumIntentRequestBytes {
		return nil, ErrIntent
	}
	result := &CaptureRecoveryResult{
		Contract: RowHeaderCaptureRecoveryContract, Capability: RowHeaderCaptureRetrievalCapability,
		Action: CaptureRetrievalAction, State: state, OperationID: call.Capture().OperationID,
		CaptureInputSHA256: call.InputSHA256(), Authority: CaptureRetrievalAuthority,
		RetainedRequest: bytes.Clone(retained),
	}
	if len(retained) != 0 {
		digest := sha256.Sum256(retained)
		result.RequestSHA256 = hex.EncodeToString(digest[:])
	}
	if err := validateCaptureRecoveryResult(call, result); err != nil {
		return nil, err
	}
	return result, nil
}

func validateCaptureRecoveryResult(call CaptureRecoveryCall, result *CaptureRecoveryResult) error {
	if err := call.Validate(); err != nil {
		return err
	}
	if result == nil || result.Contract != RowHeaderCaptureRecoveryContract ||
		result.Capability != RowHeaderCaptureRetrievalCapability || result.Action != CaptureRetrievalAction ||
		result.Authority != CaptureRetrievalAuthority || result.OperationID != call.Capture().OperationID ||
		result.CaptureInputSHA256 != call.InputSHA256() || result.ApplyEligible || result.NativeMutationAttempted ||
		result.ResponseEventAvailable || result.OtherSessionsOffered || result.VerifiedACK || result.RuntimeQualified || result.Activated {
		return ErrWriterBinding
	}
	switch result.State {
	case CaptureRetrievedForDiscard:
		_, captured, err := IntentForRetainedRequest(result.RetainedRequest)
		if err != nil {
			return err
		}
		operation, err := DecodeRowHeaderOperation(captured.OperationBytes)
		input := call.Capture()
		digest := sha256.Sum256(result.RetainedRequest)
		if err != nil || captured.OperationID != input.OperationID || captured.AccountID != input.AccountID ||
			captured.SpaceID != input.SpaceID || captured.ObjectID != input.ObjectID || captured.TableID != input.TableID ||
			operation.RowID != input.RowID || operation.IsHeader != input.IsHeader ||
			result.RequestSHA256 != hex.EncodeToString(digest[:]) {
			return ErrWriterCollision
		}
	case CaptureRetrievalUnavailable, CaptureRetrievalPending:
		if result.RetainedRequest != nil || result.RequestSHA256 != "" {
			return ErrIntent
		}
	default:
		return ErrIntent
	}
	return nil
}

func EncodeCaptureRecoveryResult(call CaptureRecoveryCall, result *CaptureRecoveryResult) (string, error) {
	if err := validateCaptureRecoveryResult(call, result); err != nil {
		return "", err
	}
	if !result.NativeOwnerAuthorized {
		return "", ErrWriterBinding
	}
	raw, err := json.Marshal(result)
	if err != nil {
		return "", err
	}
	if len(raw) > MaximumCaptureRecoveryBytes {
		return "", ErrIntent
	}
	return string(raw), nil
}

// Closed lexical validation precedes Go decoding: duplicate/unknown keys,
// null/noncanonical authority booleans and a non-string byte carrier refuse.
// This decodes bounded DATA only and cannot establish a native owner or ticket.
func DecodeCaptureRecoveryResult(call CaptureRecoveryCall, raw string) (*CaptureRecoveryResult, error) {
	if len(raw) == 0 || len(raw) > MaximumCaptureRecoveryBytes {
		return nil, ErrIntent
	}
	fields, err := closedIntentObject([]byte(raw), "contract", "capability", "action", "state", "operationID",
		"captureInputSHA256", "authority", "retainedRequest", "requestSHA256", "nativeOwnerAuthorized",
		"applyEligible", "nativeMutationAttempted", "responseEventAvailable", "otherSessionsOffered",
		"verifiedACK", "runtimeQualified", "activated")
	if err != nil {
		return nil, err
	}
	if !bytes.Equal(fields["nativeOwnerAuthorized"], []byte("true")) {
		return nil, ErrWriterBinding
	}
	for _, name := range []string{"applyEligible", "nativeMutationAttempted", "responseEventAvailable", "otherSessionsOffered", "verifiedACK", "runtimeQualified", "activated"} {
		if !bytes.Equal(fields[name], []byte("false")) {
			return nil, ErrWriterBinding
		}
	}
	for _, name := range []string{"contract", "capability", "action", "state", "operationID", "captureInputSHA256", "authority", "requestSHA256"} {
		if len(fields[name]) < 2 || fields[name][0] != '"' {
			return nil, ErrIntent
		}
	}
	carrier := fields["retainedRequest"]
	if !bytes.Equal(carrier, []byte("null")) && (len(carrier) < 2 || carrier[0] != '"') {
		return nil, ErrIntent
	}
	var result CaptureRecoveryResult
	if err := json.Unmarshal([]byte(raw), &result); err != nil {
		return nil, ErrIntent
	}
	canonicalCarrier, err := json.Marshal(result.RetainedRequest)
	if err != nil || !bytes.Equal(carrier, canonicalCarrier) {
		return nil, ErrIntent
	}
	if err := validateCaptureRecoveryResult(call, &result); err != nil {
		return nil, err
	}
	return &result, nil
}
