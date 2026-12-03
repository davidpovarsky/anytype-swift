package server

import (
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/markdown"
	"github.com/labstack/echo/v4"
	"io"
	"net/http"
)

// Reuse the original bound identity/run/Space gate, strict JSON decoder,
// original service worker and outer ACK. Availability is not activation.
func (d *deps) structuralTableHTTPCall(c echo.Context) error {
	services, response, done := d.structuralHTTPServices(c)
	if done {
		return response
	}
	if services.table == nil {
		return writeError(c, http.StatusNotImplemented, "structural.complete-table-unavailable", "the current object service lacks complete-table admission", nil)
	}
	raw, err := io.ReadAll(io.LimitReader(c.Request().Body, structuralHTTPRequestLimit+1))
	if err != nil || len(raw) > structuralHTTPRequestLimit {
		return writeError(c, http.StatusBadRequest, "structural.input", "structural request exceeds its bound", nil)
	}
	refuse := func() error {
		return writeError(c, http.StatusBadRequest, "structural.input", "exact complete-table contract, bound identity and immutable captured operation required", nil)
	}
	ctx := c.Request().Context()
	switch c.Path() {
	case "/v1" + structuralHTTPPrefix + "/complete-table/capture":
		var input space.StructuralEditorTableCapture
		if structuralDecode(raw, &input) != nil || input.Contract != space.StructuralEditorCompleteTableContract || input.ObjectID == "" || input.ObjectID != c.Param("objectId") {
			return refuse()
		}
		value, callError := services.table.CaptureStructuralEditorTable(ctx, input, markdown.ValidateStructuralTableSource)
		return structuralHTTPResult(c, value, callError)
	case "/v1" + structuralHTTPPrefix + "/complete-table/prepare", "/v1" + structuralHTTPPrefix + "/complete-table/commit", "/v1" + structuralHTTPPrefix + "/complete-table/status":
		var input space.StructuralEditorTableInput
		if structuralDecode(raw, &input) != nil || input.Contract != space.StructuralEditorCompleteTableContract || input.Input.Contract != space.StructuralEditorServiceContract || !structuralHTTPBinding(c, input.Input.Binding) {
			return refuse()
		}
		var value *space.StructuralEditorTableResult
		var callError error
		switch c.Path() {
		case "/v1" + structuralHTTPPrefix + "/complete-table/prepare":
			value, callError = services.table.PrepareStructuralEditorTable(ctx, input, markdown.ValidateStructuralTableSource)
		case "/v1" + structuralHTTPPrefix + "/complete-table/commit":
			value, callError = services.table.CommitStructuralEditorTable(ctx, input, markdown.ValidateStructuralTableSource)
		case "/v1" + structuralHTTPPrefix + "/complete-table/status":
			value, callError = services.table.StructuralEditorTableStatus(ctx, input, markdown.ValidateStructuralTableSource)
		}
		return structuralHTTPResult(c, value, callError)
	default:
		return refuse()
	}
}
