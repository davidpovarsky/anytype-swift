package server

import (
	"io"
	"net/http"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/editor"
	"github.com/labstack/echo/v4"
)

// The existing bound native account/run/Space/Object admission and outer ACK
// remain in force. The closed outer contract selects full-window admission;
// its inner candidate is the unchanged original v2 Group and immutable input.
func (d *deps) structuralCompleteHTTPCall(c echo.Context) error {
	services, response, done := d.structuralHTTPServices(c)
	if done {
		return response
	}
	if services.complete == nil {
		return writeError(c, http.StatusNotImplemented, "structural.complete-window-unavailable", "the current object service lacks complete-window editor admission", nil)
	}
	raw, err := io.ReadAll(io.LimitReader(c.Request().Body, structuralHTTPRequestLimit+1))
	if err != nil || len(raw) > structuralHTTPRequestLimit {
		return writeError(c, http.StatusBadRequest, "structural.input", "structural request exceeds its bound", nil)
	}
	refuse := func() error {
		return writeError(c, http.StatusBadRequest, "structural.input", "exact complete-window contract, bound identity and immutable original v2 input required", nil)
	}
	ctx := c.Request().Context()
	switch c.Path() {
	case "/v1" + structuralHTTPPrefix + "/complete/capture":
		var input space.StructuralEditorCompleteCapture
		if structuralDecode(raw, &input) != nil || input.Contract != space.StructuralEditorCompleteWindowContract ||
			input.ObjectID == "" || input.ObjectID != c.Param("objectId") {
			return refuse()
		}
		value, callError := services.complete.CaptureStructuralEditorCompletePreparation(ctx, input)
		return structuralHTTPResult(c, value, callError)
	case "/v1" + structuralHTTPPrefix + "/complete/keyboard":
		var input editor.StructuralKeyboardCompleteRequest
		if structuralDecode(raw, &input) != nil || input.Contract != space.StructuralEditorCompleteWindowContract ||
			input.Request.Contract != editor.StructuralKeyboardContract || input.Request.ObjectID == "" ||
			input.Request.ObjectID != c.Param("objectId") {
			return refuse()
		}
		value, callError := editor.CaptureStructuralCompleteKeyboard(ctx, services.complete, input)
		return structuralHTTPResult(c, value, callError)
	case "/v1" + structuralHTTPPrefix + "/complete/prepare", "/v1" + structuralHTTPPrefix + "/complete/commit", "/v1" + structuralHTTPPrefix + "/complete/status":
		var input space.StructuralEditorCompleteGroupInput
		if structuralDecode(raw, &input) != nil || input.Contract != space.StructuralEditorCompleteWindowContract ||
			input.Input.Contract != space.StructuralEditorServiceContract || !structuralHTTPBinding(c, input.Input.Binding) {
			return refuse()
		}
		var value *space.StructuralEditorCompleteGroupReceipt
		var callError error
		switch c.Path() {
		case "/v1" + structuralHTTPPrefix + "/complete/prepare":
			value, callError = services.complete.PrepareStructuralEditorCompleteGroup(ctx, input)
		case "/v1" + structuralHTTPPrefix + "/complete/commit":
			value, callError = services.complete.CommitStructuralEditorCompleteGroup(ctx, input)
		case "/v1" + structuralHTTPPrefix + "/complete/status":
			value, callError = services.complete.StructuralEditorCompleteGroupStatus(ctx, input)
		}
		return structuralHTTPResult(c, value, callError)
	default:
		return refuse()
	}
}
