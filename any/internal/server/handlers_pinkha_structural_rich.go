package server

import (
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/labstack/echo/v4"
	"io"
	"net/http"
)

// Reuse the original bound identity/run/Space gate, strict JSON decoder,
// original service worker and outer ACK. Availability is not activation.
func (d *deps) structuralRichHTTPCall(c echo.Context) error {
	services, response, done := d.structuralHTTPServices(c)
	if done {
		return response
	}
	if services.rich == nil {
		return writeError(c, http.StatusNotImplemented, "structural.complete-rich-unavailable", "the current object service lacks complete-rich admission", nil)
	}
	raw, err := io.ReadAll(io.LimitReader(c.Request().Body, structuralHTTPRequestLimit+1))
	if err != nil || len(raw) > structuralHTTPRequestLimit {
		return writeError(c, http.StatusBadRequest, "structural.input", "structural request exceeds its bound", nil)
	}
	refuse := func() error {
		return writeError(c, http.StatusBadRequest, "structural.input", "exact complete-rich contract, bound identity and immutable captured operation required", nil)
	}
	ctx := c.Request().Context()
	switch c.Path() {
	case "/v1" + structuralHTTPPrefix + "/complete-rich/capture":
		var input space.StructuralEditorRichCapture
		if structuralDecode(raw, &input) != nil || input.Contract != space.StructuralEditorCompleteRichContract || input.ObjectID == "" || input.ObjectID != c.Param("objectId") {
			return refuse()
		}
		value, callError := services.rich.CaptureStructuralEditorRich(ctx, input)
		return structuralHTTPResult(c, value, callError)
	case "/v1" + structuralHTTPPrefix + "/complete-rich/prepare", "/v1" + structuralHTTPPrefix + "/complete-rich/commit", "/v1" + structuralHTTPPrefix + "/complete-rich/status":
		var input space.StructuralEditorRichGroupInput
		if structuralDecode(raw, &input) != nil || input.Contract != space.StructuralEditorCompleteRichContract || input.Input.Contract != space.StructuralEditorServiceContract || !structuralHTTPBinding(c, input.Input.Binding) {
			return refuse()
		}
		var value *space.StructuralEditorRichGroupReceipt
		var callError error
		switch c.Path() {
		case "/v1" + structuralHTTPPrefix + "/complete-rich/prepare":
			value, callError = services.rich.PrepareStructuralEditorRichGroup(ctx, input)
		case "/v1" + structuralHTTPPrefix + "/complete-rich/commit":
			value, callError = services.rich.CommitStructuralEditorRichGroup(ctx, input)
		case "/v1" + structuralHTTPPrefix + "/complete-rich/status":
			value, callError = services.rich.StructuralEditorRichGroupStatus(ctx, input)
		}
		return structuralHTTPResult(c, value, callError)
	default:
		return refuse()
	}
}
