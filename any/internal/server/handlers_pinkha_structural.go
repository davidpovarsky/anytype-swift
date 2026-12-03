package server

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"unicode/utf8"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/config"
	"github.com/anyproto/any/internal/editor"
	"github.com/labstack/echo/v4"
)

// This transport exposes the existing optional DATA service. It does not
// implicitly activate an editor/select an epoch or grant a current writer lease.
// The explicit activation endpoints call only the original public services.
const structuralHTTPContract = "pinkha-structural-editor-http-v1"
const structuralHTTPPrefix = "/pinkha/bound/spaces/:spaceId/objects/:objectId/structural"
const structuralHTTPRequestLimit = 1 << 20
const structuralHTTPResponseLimit = 16 << 20

type structuralHTTPError struct {
	Kind string `json:"kind"`
	Message string `json:"message"`
	Conflict *space.StructuralEditorConflict `json:"conflict"`
}

type structuralHTTPEnvelope struct {
	Contract string `json:"contract"`
	Result any `json:"result"`
	Error *structuralHTTPError `json:"error"`
}

func structuralHTTPRoute(path string) bool {
	switch path {
	case "/v1"+structuralHTTPPrefix+"/relation-value/capture", "/v1"+structuralHTTPPrefix+"/relation-value/prepare", "/v1"+structuralHTTPPrefix+"/relation-value/commit", "/v1"+structuralHTTPPrefix+"/relation-value/status":
		return true
	case "/v1"+structuralHTTPPrefix+"/complete-table/capture", "/v1"+structuralHTTPPrefix+"/complete-table/prepare", "/v1"+structuralHTTPPrefix+"/complete-table/commit", "/v1"+structuralHTTPPrefix+"/complete-table/status":
		return true
 case "/v1"+structuralAssetHTTPPrefix+"/capture", "/v1"+structuralAssetHTTPPrefix+"/prepare", "/v1"+structuralAssetHTTPPrefix+"/commit", "/v1"+structuralAssetHTTPPrefix+"/status", "/v1"+structuralAssetHTTPPrefix+"/reference/capture", "/v1"+structuralAssetHTTPPrefix+"/reference/prepare", "/v1"+structuralAssetHTTPPrefix+"/reference/commit", "/v1"+structuralAssetHTTPPrefix+"/reference/status", "/v1"+structuralAssetHTTPPrefix+"/reference/read":
  return true
	case "/v1"+structuralHTTPPrefix+"/complete-rich/read":
		return true
	case "/v1"+structuralHTTPPrefix+"/complete-rich/capture", "/v1"+structuralHTTPPrefix+"/complete-rich/prepare", "/v1"+structuralHTTPPrefix+"/complete-rich/commit", "/v1"+structuralHTTPPrefix+"/complete-rich/status":
		return true
    case "/v1"+structuralHTTPPrefix+"/complete/capture",
        "/v1"+structuralHTTPPrefix+"/complete/keyboard",
        "/v1"+structuralHTTPPrefix+"/complete/prepare",
        "/v1"+structuralHTTPPrefix+"/complete/commit",
        "/v1"+structuralHTTPPrefix+"/complete/status":
        return true
    case "/v1"+structuralHTTPPrefix+"/torah-quote/capture",
        "/v1"+structuralHTTPPrefix+"/torah-quote/prepare",
        "/v1"+structuralHTTPPrefix+"/torah-quote/commit",
        "/v1"+structuralHTTPPrefix+"/torah-quote/status",
        "/v1"+structuralHTTPPrefix+"/torah-quote/read",
        "/v1"+structuralHTTPPrefix+"/capabilities",
		"/v1"+structuralHTTPPrefix+"/discover",
		"/v1"+structuralHTTPPrefix+"/activation/capture",
		"/v1"+structuralHTTPPrefix+"/activation/prepare",
		"/v1"+structuralHTTPPrefix+"/activation/commit",
		"/v1"+structuralHTTPPrefix+"/activation/status",
		"/v1"+structuralHTTPPrefix+"/keyboard/capture",
		"/v1"+structuralHTTPPrefix+"/read",
		"/v1"+structuralHTTPPrefix+"/source",
		"/v1"+structuralHTTPPrefix+"/capture",
		"/v1"+structuralHTTPPrefix+"/epoch/prepare",
		"/v1"+structuralHTTPPrefix+"/epoch/commit",
		"/v1"+structuralHTTPPrefix+"/epoch/status",
		"/v1"+structuralHTTPPrefix+"/group/prepare",
		"/v1"+structuralHTTPPrefix+"/group/commit",
		"/v1"+structuralHTTPPrefix+"/group/status",
		"/v1"+structuralHTTPPrefix+"/inverse/read",
		"/v1"+structuralHTTPPrefix+"/inverse/capture":
		return true
	}
	return false
}

func registerPinkhaStructuralRoutes(g *echo.Group, d *deps) {
	for _, role := range []string{"capture", "prepare", "commit", "status"} { g.POST(structuralHTTPPrefix+"/complete-table/"+role, d.structuralTableHTTPCall) }
	for _, role := range []string{"capture", "prepare", "commit", "status"} { g.POST(structuralHTTPPrefix+"/relation-value/"+role, d.structuralRelationHTTPCall) }
 for _,role:=range []string{"capture","prepare","commit","status","reference/capture","reference/prepare","reference/commit","reference/status","reference/read"}{g.POST(structuralAssetHTTPPrefix+"/"+role,d.structuralManagedAssetHTTPCall)}
	g.POST(structuralHTTPPrefix+"/complete-rich/read", d.structuralRichReadHTTPCall)
	for _, role := range []string{"capture", "prepare", "commit", "status"} { g.POST(structuralHTTPPrefix+"/complete-rich/"+role, d.structuralRichHTTPCall) }
    for _,role:=range []string{"capture","keyboard","prepare","commit","status"} {
        g.POST(structuralHTTPPrefix+"/complete/"+role,d.structuralCompleteHTTPCall)
    }
    for _,role:=range []string{"capture","prepare","commit","status","read"} {
        g.POST(structuralHTTPPrefix+"/torah-quote/"+role,d.torahQuoteHTTPCall)
    }
	g.GET(structuralHTTPPrefix+"/capabilities", d.structuralHTTPCapabilities)
	for _, role := range []string{"discover","activation/capture","activation/prepare","activation/commit","activation/status",
		"keyboard/capture","read","source","capture","epoch/prepare","epoch/commit","epoch/status",
		"group/prepare","group/commit","group/status","inverse/read","inverse/capture"} {
		g.POST(structuralHTTPPrefix+"/"+role, d.structuralHTTPCall)
	}
}

// Use only the Space from the already captured account/run gate. The optional
// interface belongs to that Space's actual object service and parent Store.
type structuralHTTPServiceSet struct {
	table space.StructuralEditorCompleteTableService
	relation space.StructuralRelationValueService
 managedAssets space.StructuralManagedAssetsService
	richRead space.StructuralEditorCompleteRichReadService
	rich space.StructuralEditorCompleteRichService
    complete space.StructuralEditorCompleteService
    torahQuote space.TorahQuoteInsertionService
	editor space.StructuralEditorService
	activation space.StructuralActivationRecordService
	discovery space.StructuralEditorDiscoveryService
	inverse space.StructuralEditorInverseService
}

func (d *deps) structuralHTTPServices(c echo.Context) (*structuralHTTPServiceSet,error,bool) {
	sp,response,done:=d.prepareBoundSpace(c)
	if done { return nil,response,true }
	editor,ok:=sp.Objects().(space.StructuralEditorService)
	activation,hasActivation:=sp.Objects().(space.StructuralActivationRecordService)
	discovery,hasDiscovery:=sp.Objects().(space.StructuralEditorDiscoveryService)
	if !ok || !hasActivation || !hasDiscovery {
		return nil,writeError(c,http.StatusNotImplemented,"structural.unavailable",
			"the current object service lacks the complete explicit structural contracts",nil),true
	}
	inverse,_:=sp.Objects().(space.StructuralEditorInverseService)
    torahQuote,_:=sp.Objects().(space.TorahQuoteInsertionService)
    complete,_:=sp.Objects().(space.StructuralEditorCompleteService)
	table,_:=sp.Objects().(space.StructuralEditorCompleteTableService)
	relation,_:=sp.Objects().(space.StructuralRelationValueService)
	rich,_:=sp.Objects().(space.StructuralEditorCompleteRichService)
	managedAssets,_:=sp.Objects().(space.StructuralManagedAssetsService)
	richRead,_:=sp.Objects().(space.StructuralEditorCompleteRichReadService)
	return &structuralHTTPServiceSet{editor:editor,activation:activation,discovery:discovery,inverse:inverse,torahQuote:torahQuote,complete:complete,table:table,relation:relation,rich:rich,richRead:richRead,managedAssets:managedAssets},nil,false
}

// structuralExperimentalWriterAdmission is explicit per-run configuration
// observed only after the existing account/run/Space gate. It is not a native
// writer lease, signed qualification, current object classification or a claim
// that any test/artifact/UI was accepted. Old qualification flags remain false.
type structuralExperimentalWriterAdmission struct {
	policy    string
	admitted  bool
	contracts []string
}

func (d *deps) experimentalStructuralWriterAdmission(services *structuralHTTPServiceSet) structuralExperimentalWriterAdmission {
	admission := structuralExperimentalWriterAdmission{contracts: []string{}}
	policy := d.cfg.ManagedStructuralWriterPolicy
	if policy == "" || config.ValidateManagedStructuralWriterPolicy(policy, d.cfg.Mode, d.controlToken) != nil {
		return admission
	}
	admission.policy = policy
	if services == nil || services.editor == nil || services.activation == nil || services.discovery == nil {
		return admission
	}
	admission.admitted = true
	admission.contracts = append(admission.contracts, editor.StructuralKeyboardContract)
	if services.complete != nil {
		admission.contracts = append(admission.contracts, space.StructuralEditorCompleteWindowContract)
	}
	if services.rich != nil && services.richRead != nil {
		admission.contracts = append(admission.contracts, space.StructuralEditorCompleteRichContract)
	}
	if services.managedAssets != nil {
		admission.contracts = append(admission.contracts, space.StructuralManagedAssetAppendContract, space.StructuralManagedAssetReferenceContract)
	}
	if services.table != nil {
		admission.contracts = append(admission.contracts, space.StructuralEditorCompleteTableContract)
	}
	if services.relation != nil {
		admission.contracts = append(admission.contracts, space.StructuralRelationValueContract)
	}
	return admission
}
func (d *deps) structuralHTTPCapabilities(c echo.Context) error {
	services,response,done:=d.structuralHTTPServices(c)
	if done { return response }
	experiment := d.experimentalStructuralWriterAdmission(services)
	return c.JSON(http.StatusOK,map[string]any{
		"managedExperimentalStructuralWriterPolicy":experiment.policy,
		"managedExperimentalStructuralWriterAdmitted":experiment.admitted,
		"managedExperimentalStructuralWriterContracts":experiment.contracts,
		"contract":structuralHTTPContract,
        "structuralManagedAssetAppendContract":space.StructuralManagedAssetAppendContract,
        "structuralManagedAssetReferenceContract":space.StructuralManagedAssetReferenceContract,
        "structuralManagedAssetReferenceReadContract":space.StructuralManagedAssetReferenceReadContract,
        "structuralManagedAssetAppendServiceAvailable":services.managedAssets!=nil,
        "structuralManagedAssetReferenceServiceAvailable":services.managedAssets!=nil,
        "structuralManagedAssetMaximumUploadBytes":4194304,
        "structuralManagedAssetMaximumEnvelopeBytes":1048576,
        "structuralManagedAssetMaximumDecodedPayloadBytes":1048576,
        "structuralManagedAssetMaximumHistoryBytes":8388608,
        "structuralManagedAssetAllMaximumSizeUploadsSupported":false,
        "structuralManagedAssetCrossDatasetAtomic":false,
        "structuralManagedAssetRuntimeQualified":false,
        "structuralManagedAssetActivated":false,

		"structuralRelationValueContract":space.StructuralRelationValueContract,
		"structuralRelationValueOperations":[]string{"set-relation-values"},
		"structuralRelationValueWritableScopes":[]string{"synced"},
		"structuralRelationValueServiceAvailable":services.relation!=nil,
		"structuralRelationValueDefinitionEditing":false,
		"structuralRelationValueTargetLivenessVerified":false,
		"structuralRelationValueCrossObjectAtomic":false,
		"structuralRelationValueRuntimeQualified":false,
		"structuralRelationValueActivated":false,
		"completeTableSourceContract":space.StructuralEditorCompleteTableContract,
		"completeTableSourceOperations":[]string{"replace-source"},
		"completeTableSourceWritableForms":[]string{"any-markdown-table-v1"},
		"completeTableSourceServiceAvailable":services.table!=nil,
		"completeTableSourceCellEditing":false,
		"completeTableSourceRowColumnEditing":false,
		"completeTableSourceHeartTopologyEditing":false,
		"completeTableSourceRuntimeQualified":false,
		"completeTableSourceActivated":false,
		"completeRichReadContract":space.StructuralEditorCompleteRichReadContract,
		"completeRichStyleContract":space.StructuralEditorRichStyleContract,
		"completeRichReadServiceAvailable":services.richRead!=nil,
		"completeRichContract":space.StructuralEditorCompleteRichContract,
		"completeRichOperations":[]string{"set-inline", "set-style", "insert", "move", "remove"},
		"completeRichServiceAvailable":services.rich!=nil,
		"completeRichRuntimeQualified":false,
		"completeRichActivated":false,
		"completeRichSemanticMarkerEditing":false,
		"serviceContract":space.StructuralEditorServiceContract,
		"activationContract":space.StructuralActivationRecordServiceContract,
		"discoveryContract":space.StructuralEditorDiscoveryContract,
		"groupGrammar":"pinkha-structural-editor-v2",
		"keyboardContract":editor.StructuralKeyboardContract,
		"inverse":services.inverse!=nil,
		"requiresExplicitEpoch":true,
		// Source availability is deliberately separate from accepted native
		// and consumer execution. Root binds a qualified release explicitly.
		"runtimeQualified":false,
		"keyboardActivated":false,
        "torahQuoteContract":space.TorahQuoteInsertionContract,
        "torahQuoteGrammar":space.TorahQuoteEditorGrammar,
        "torahQuoteServiceAvailable":services.torahQuote!=nil,
        "torahQuoteRuntimeQualified":false,
        "torahQuoteActivated":false,
        "completeWindowContract":space.StructuralEditorCompleteWindowContract,
        "completeWindowGroupGrammar":"pinkha-structural-editor-v2",
        "completeWindowReadGrammar":space.TorahQuoteEditorGrammar,
        "completeWindowServiceAvailable":services.complete!=nil,
        "completeWindowRuntimeQualified":false,
        "completeWindowActivated":false,
	})
}

// Reject duplicate keys before decoding, including nested public Group values.
// Requiring the full public struct shape also rejects case-insensitive aliases,
// omitted fields and null substituted for a scalar. No generic ANY mutation is
// used to reconstruct a rejected/unsupported service operation.
func structuralUniqueJSON(dec *json.Decoder, depth int) error {
	if depth > 64 { return fmt.Errorf("JSON depth exceeds structural transport bound") }
	token, err := dec.Token()
	if err != nil { return err }
	delim, container := token.(json.Delim)
	if !container { return nil }
	switch delim {
	case '{':
		keys := map[string]bool{}
		for dec.More() {
			keyToken, err := dec.Token()
			if err != nil { return err }
			key, ok := keyToken.(string)
			if !ok || keys[key] { return fmt.Errorf("duplicate or invalid structural key") }
			keys[key] = true
			if err = structuralUniqueJSON(dec, depth+1); err != nil { return err }
		}
		end, err := dec.Token()
		if err != nil || end != json.Delim('}') { return fmt.Errorf("invalid structural object") }
	case '[':
		for dec.More() { if err := structuralUniqueJSON(dec, depth+1); err != nil { return err } }
		end, err := dec.Token()
		if err != nil || end != json.Delim(']') { return fmt.Errorf("invalid structural array") }
	default:
		return fmt.Errorf("invalid structural JSON delimiter")
	}
	return nil
}

func structuralJSONShape(raw []byte) ([]byte,error) {
	dec := json.NewDecoder(bytes.NewReader(raw)); dec.UseNumber()
	var value any
	if err := dec.Decode(&value); err != nil { return nil,err }
	return json.Marshal(value)
}

func structuralDecode(raw []byte, target any) error {
	if !utf8.Valid(raw) || len(raw)==0 || len(raw)>structuralHTTPRequestLimit { return fmt.Errorf("structural input byte bound") }
	unique := json.NewDecoder(bytes.NewReader(raw)); unique.UseNumber()
	if err := structuralUniqueJSON(unique,0); err != nil { return err }
	if _,err := unique.Token(); err != io.EOF { return fmt.Errorf("trailing structural input") }
	dec := json.NewDecoder(bytes.NewReader(raw)); dec.DisallowUnknownFields()
	if err := dec.Decode(target); err != nil { return err }
	canonical,err := json.Marshal(target)
	if err != nil { return err }
	before,err := structuralJSONShape(raw); if err != nil { return err }
	after,err := structuralJSONShape(canonical); if err != nil { return err }
	if !bytes.Equal(before,after) { return fmt.Errorf("complete case-sensitive public structural input required") }
	return nil
}

func structuralHTTPResult(c echo.Context, value any, callError error) error {
	var failure *structuralHTTPError
	if callError != nil {
		kind := "native"
		switch {
		case errors.Is(callError,space.ErrStructuralEditorProtocol), errors.Is(callError,space.ErrStructuralActivationProtocol): kind="protocol"
		case errors.Is(callError,space.ErrStructuralEditorInverseUnavailable): kind="inverse-unavailable"
		case errors.Is(callError,space.ErrStructuralEditorUnavailable), errors.Is(callError,space.ErrStructuralActivationUnavailable): kind="unavailable"
		case errors.Is(callError,context.Canceled): kind="cancelled"
		case errors.Is(callError,context.DeadlineExceeded): kind="deadline"
		case errors.Is(callError,space.ErrStructuralEditorRejected): kind="rejected"
		}
		var conflict *space.StructuralEditorConflict
		errors.As(callError,&conflict)
		failure=&structuralHTTPError{Kind:kind,Message:callError.Error(),Conflict:conflict}
	}
	// HTTP success means the bound service call was delivered. The envelope
	// retains BOTH a native receipt and native error; it never certifies an
	// applied projection. This also preserves an acknowledgment after cancel.
	raw,err := json.Marshal(structuralHTTPEnvelope{Contract:structuralHTTPContract,Result:value,Error:failure})
	if err != nil { return err }
	if len(raw)>structuralHTTPResponseLimit { return fmt.Errorf("structural response byte bound") }
	return c.Blob(http.StatusOK,echo.MIMEApplicationJSON,raw)
}

func structuralHTTPIdentity(c echo.Context, contract, objectID string) bool {
	return contract==space.StructuralEditorServiceContract && objectID!="" &&
		objectID==c.Param("objectId")
}

func structuralHTTPBinding(c echo.Context, binding space.StructuralEditorBinding) bool {
	engine := boundRequestEngine(c)
	return engine!=nil && binding.AccountID==engine.account &&
		binding.SpaceID==c.Param("spaceId") && binding.ObjectID==c.Param("objectId") &&
		binding.StoreID!="" && binding.OperationID!=""
}

func (d *deps) structuralHTTPCall(c echo.Context) error {
	services,response,done := d.structuralHTTPServices(c)
	if done { return response }
	service,inverse:=services.editor,services.inverse
	raw,err := io.ReadAll(io.LimitReader(c.Request().Body,structuralHTTPRequestLimit+1))
	if err != nil || len(raw)>structuralHTTPRequestLimit {
		return writeError(c,http.StatusBadRequest,"structural.input","structural request exceeds its bound",nil)
	}
	refuse := func() error { return writeError(c,http.StatusBadRequest,"structural.input",
		"exact public contract, object, account, Store and operation input required",nil) }
	ctx := c.Request().Context()
	switch c.Path() {
	case "/v1"+structuralHTTPPrefix+"/discover":
		var in space.StructuralEditorDiscoveryRequest
		if structuralDecode(raw,&in)!=nil || in.Contract!=space.StructuralEditorDiscoveryContract ||
			in.ObjectID=="" || in.ObjectID!=c.Param("objectId") { return refuse() }
		value,err:=services.discovery.DiscoverStructuralEditor(ctx,in)
		return structuralHTTPResult(c,value,err)
	case "/v1"+structuralHTTPPrefix+"/activation/capture":
		var in space.StructuralActivationCapture
		if structuralDecode(raw,&in)!=nil || in.Contract!=space.StructuralActivationRecordServiceContract ||
			in.ObjectID=="" || in.ObjectID!=c.Param("objectId") { return refuse() }
		value,err:=services.activation.CaptureStructuralActivation(ctx,in)
		return structuralHTTPResult(c,value,err)
	case "/v1"+structuralHTTPPrefix+"/activation/prepare",
		"/v1"+structuralHTTPPrefix+"/activation/commit":
		var in space.StructuralActivationInput
		if structuralDecode(raw,&in)!=nil || in.Contract!=space.StructuralActivationRecordServiceContract ||
			!structuralHTTPBinding(c,space.StructuralEditorBinding{StoreID:in.Binding.StoreID,AccountID:in.Binding.AccountID,
				SpaceID:in.Binding.SpaceID,ObjectID:in.Binding.ObjectID,OperationID:in.Binding.OperationID}) { return refuse() }
		var value *space.StructuralActivationReceipt
		if c.Path()=="/v1"+structuralHTTPPrefix+"/activation/prepare" {
			value,err=services.activation.PrepareStructuralActivation(ctx,in)
		} else { value,err=services.activation.CommitStructuralActivation(ctx,in) }
		return structuralHTTPResult(c,value,err)
	case "/v1"+structuralHTTPPrefix+"/activation/status":
		var in space.StructuralActivationStatusRequest
		if structuralDecode(raw,&in)!=nil || in.Contract!=space.StructuralActivationRecordServiceContract ||
			!structuralHTTPBinding(c,space.StructuralEditorBinding{StoreID:in.Binding.StoreID,AccountID:in.Binding.AccountID,
				SpaceID:in.Binding.SpaceID,ObjectID:in.Binding.ObjectID,OperationID:in.Binding.OperationID}) { return refuse() }
		value,err:=services.activation.StructuralActivationStatus(ctx,in)
		return structuralHTTPResult(c,value,err)
	case "/v1"+structuralHTTPPrefix+"/keyboard/capture":
		var in editor.StructuralKeyboardRequest
		if structuralDecode(raw,&in)!=nil || in.Contract!=editor.StructuralKeyboardContract ||
			in.ObjectID=="" || in.ObjectID!=c.Param("objectId") { return refuse() }
		value,err:=editor.CaptureStructuralKeyboard(ctx,service,in)
		return structuralHTTPResult(c,value,err)
	case "/v1"+structuralHTTPPrefix+"/read":
		var in space.StructuralEditorReadRequest
		if structuralDecode(raw,&in)!=nil || !structuralHTTPIdentity(c,in.Contract,in.ObjectID) { return refuse() }
		value,err := service.ReadStructuralEditor(ctx,in)
		return structuralHTTPResult(c,value,err)
	case "/v1"+structuralHTTPPrefix+"/source":
		var in space.StructuralEditorSourceRequest
		if structuralDecode(raw,&in)!=nil || !structuralHTTPIdentity(c,in.Contract,in.ObjectID) { return refuse() }
		value,err := service.ReadStructuralEditorSource(ctx,in)
		return structuralHTTPResult(c,value,err)
	case "/v1"+structuralHTTPPrefix+"/capture":
		var in space.StructuralEditorPreparationCapture
		if structuralDecode(raw,&in)!=nil || !structuralHTTPIdentity(c,in.Contract,in.ObjectID) { return refuse() }
		value,err := service.CaptureStructuralEditorPreparation(ctx,in)
		return structuralHTTPResult(c,value,err)
	case "/v1"+structuralHTTPPrefix+"/epoch/prepare",
		"/v1"+structuralHTTPPrefix+"/epoch/commit", "/v1"+structuralHTTPPrefix+"/epoch/status":
		var in space.StructuralEditorEpochInput
		if structuralDecode(raw,&in)!=nil || !structuralHTTPIdentity(c,in.Contract,in.Binding.ObjectID) ||
			!structuralHTTPBinding(c,space.StructuralEditorBinding{StoreID:in.Binding.StoreID,AccountID:in.Binding.AccountID,
				SpaceID:in.Binding.SpaceID,ObjectID:in.Binding.ObjectID,OperationID:in.Binding.OperationID}) { return refuse() }
		var value *space.StructuralEditorEpochReceipt
		switch c.Path() {
		case "/v1"+structuralHTTPPrefix+"/epoch/prepare": value,err=service.PrepareStructuralEditorEpoch(ctx,in)
		case "/v1"+structuralHTTPPrefix+"/epoch/commit": value,err=service.CommitStructuralEditorEpoch(ctx,in)
		default: value,err=service.StructuralEditorEpochStatus(ctx,in)
		}
		return structuralHTTPResult(c,value,err)
	case "/v1"+structuralHTTPPrefix+"/group/prepare",
		"/v1"+structuralHTTPPrefix+"/group/commit", "/v1"+structuralHTTPPrefix+"/group/status":
		var in space.StructuralEditorGroupInput
		if structuralDecode(raw,&in)!=nil || !structuralHTTPIdentity(c,in.Contract,in.Binding.ObjectID) ||
			!structuralHTTPBinding(c,in.Binding) { return refuse() }
		var value *space.StructuralEditorGroupReceipt
		switch c.Path() {
		case "/v1"+structuralHTTPPrefix+"/group/prepare": value,err=service.PrepareStructuralEditorGroup(ctx,in)
		case "/v1"+structuralHTTPPrefix+"/group/commit": value,err=service.CommitStructuralEditorGroup(ctx,in)
		default: value,err=service.StructuralEditorGroupStatus(ctx,in)
		}
		return structuralHTTPResult(c,value,err)
	case "/v1"+structuralHTTPPrefix+"/inverse/read":
		if inverse==nil { return structuralHTTPResult(c,nil,space.ErrStructuralEditorInverseUnavailable) }
		var in space.StructuralEditorInverseRequest
		if structuralDecode(raw,&in)!=nil || !structuralHTTPIdentity(c,in.Contract,in.ObjectID) { return refuse() }
		value,err := inverse.ReadStructuralEditorInverse(ctx,in)
		return structuralHTTPResult(c,value,err)
	case "/v1"+structuralHTTPPrefix+"/inverse/capture":
		if inverse==nil { return structuralHTTPResult(c,nil,space.ErrStructuralEditorInverseUnavailable) }
		var in space.StructuralEditorInversePreparationCapture
		if structuralDecode(raw,&in)!=nil || !structuralHTTPIdentity(c,in.Contract,in.ObjectID) { return refuse() }
		value,err := inverse.CaptureStructuralEditorInversePreparation(ctx,in)
		return structuralHTTPResult(c,value,err)
	}
	return refuse()
}
