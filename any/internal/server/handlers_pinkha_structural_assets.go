package server

import (
	"encoding/base64"
	"errors"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/labstack/echo/v4"
	"io"
	"net/http"
)

const structuralAssetHTTPPrefix = structuralHTTPPrefix + "/complete-rich/assets"
const structuralAssetInputHeader = "X-Pinkha-Structural-Asset-Input"

func structuralAssetBinaryInput(request *http.Request) (space.StructuralManagedAssetAppendInput, []byte, error) {
	var input space.StructuralManagedAssetAppendInput
	refuse := errors.New("exact structural managed asset binary input required")
	if request == nil || request.Body == nil || request.URL == nil || request.URL.RawQuery != "" || request.Header.Get("Content-Type") != "application/octet-stream" {
		return input, nil, refuse
	}
	headers := request.Header.Values(structuralAssetInputHeader)
	if len(headers) != 1 || len(headers[0]) == 0 || len(headers[0]) > 65536 {
		return input, nil, refuse
	}
	raw, err := base64.StdEncoding.Strict().DecodeString(headers[0])
	if err != nil || base64.StdEncoding.EncodeToString(raw) != headers[0] || structuralDecode(raw, &input) != nil || input.Contract != space.StructuralManagedAssetAppendContract || input.Upload.Validate() != nil {
		return input, nil, refuse
	}
	if request.ContentLength > space.ManagedAssetMaximumBytes || (request.ContentLength >= 0 && request.ContentLength != input.Upload.Size) {
		return input, nil, refuse
	}
	data, err := io.ReadAll(io.LimitReader(request.Body, input.Upload.Size+1))
	if err != nil || input.Upload.ValidateContent(data) != nil {
		return input, nil, refuse
	}
	return input, data, nil
}
func (d *deps) structuralManagedAssetHTTPCall(c echo.Context) error {
	services, response, done := d.structuralHTTPServices(c)
	if done {
		return response
	}
	if services.managedAssets == nil {
		return writeError(c, http.StatusNotImplemented, "structural.managed-assets-unavailable", "the current original object service lacks structural managed asset admission", nil)
	}
	refuse := func() error {
		return writeError(c, http.StatusBadRequest, "structural.input", "exact structural managed asset contract and captured bound input required", nil)
	}
	ctx := c.Request().Context()
	if c.Path() == "/v1"+structuralAssetHTTPPrefix+"/prepare" {
		input, data, err := structuralAssetBinaryInput(c.Request())
		if err != nil || !structuralHTTPBinding(c, input.Binding) {
			return refuse()
		}
		value, callError := services.managedAssets.PrepareStructuralManagedAsset(ctx, input, data)
		return structuralHTTPResult(c, value, callError)
	}
	raw, err := io.ReadAll(io.LimitReader(c.Request().Body, structuralHTTPRequestLimit+1))
	if err != nil || len(raw) > structuralHTTPRequestLimit {
		return refuse()
	}
	switch c.Path() {
	case "/v1" + structuralAssetHTTPPrefix + "/capture":
		var input space.StructuralManagedAssetAppendCapture
		if structuralDecode(raw, &input) != nil || input.Contract != space.StructuralManagedAssetAppendContract || input.ObjectID == "" || input.ObjectID != c.Param("objectId") {
			return refuse()
		}
		value, callError := services.managedAssets.CaptureStructuralManagedAsset(ctx, input)
		return structuralHTTPResult(c, value, callError)
	case "/v1" + structuralAssetHTTPPrefix + "/commit", "/v1" + structuralAssetHTTPPrefix + "/status":
		var input space.StructuralManagedAssetAppendInput
		if structuralDecode(raw, &input) != nil || input.Contract != space.StructuralManagedAssetAppendContract || !structuralHTTPBinding(c, input.Binding) {
			return refuse()
		}
		var value *space.StructuralManagedAssetAppendResult
		var callError error
		if c.Path() == "/v1"+structuralAssetHTTPPrefix+"/commit" {
			value, callError = services.managedAssets.CommitStructuralManagedAsset(ctx, input)
		} else {
			value, callError = services.managedAssets.StructuralManagedAssetStatus(ctx, input)
		}
		return structuralHTTPResult(c, value, callError)
	case "/v1" + structuralAssetHTTPPrefix + "/reference/capture":
		var input space.StructuralManagedAssetReferenceCapture
		if structuralDecode(raw, &input) != nil || input.Contract != space.StructuralManagedAssetReferenceContract || input.ObjectID == "" || input.ObjectID != c.Param("objectId") {
			return refuse()
		}
		value, callError := services.managedAssets.CaptureStructuralManagedAssetReference(ctx, input)
		return structuralHTTPResult(c, value, callError)
	case "/v1" + structuralAssetHTTPPrefix + "/reference/prepare", "/v1" + structuralAssetHTTPPrefix + "/reference/commit", "/v1" + structuralAssetHTTPPrefix + "/reference/status":
		var input space.StructuralManagedAssetReferenceInput
		if structuralDecode(raw, &input) != nil || input.Contract != space.StructuralManagedAssetReferenceContract || input.Input.Contract != space.StructuralEditorServiceContract || !structuralHTTPBinding(c, input.Input.Binding) {
			return refuse()
		}
		var value *space.StructuralManagedAssetReferenceResult
		var callError error
		switch c.Path() {
		case "/v1" + structuralAssetHTTPPrefix + "/reference/prepare":
			value, callError = services.managedAssets.PrepareStructuralManagedAssetReference(ctx, input)
		case "/v1" + structuralAssetHTTPPrefix + "/reference/commit":
			value, callError = services.managedAssets.CommitStructuralManagedAssetReference(ctx, input)
		case "/v1" + structuralAssetHTTPPrefix + "/reference/status":
			value, callError = services.managedAssets.StructuralManagedAssetReferenceStatus(ctx, input)
		}
		return structuralHTTPResult(c, value, callError)
	case "/v1" + structuralAssetHTTPPrefix + "/reference/read":
		var input space.StructuralManagedAssetReferenceReadRequest
		if structuralDecode(raw, &input) != nil || input.Contract != space.StructuralManagedAssetReferenceReadContract || input.ObjectID == "" || input.ObjectID != c.Param("objectId") {
			return refuse()
		}
		value, callError := services.managedAssets.ReadStructuralManagedAssetReferences(ctx, input)
		return structuralHTTPResult(c, value, callError)
	default:
		return refuse()
	}
}
