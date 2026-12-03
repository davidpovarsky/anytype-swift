package server

import (
	"io"
	"net/http"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/labstack/echo/v4"
)

func (d *deps) structuralRichReadHTTPCall(c echo.Context) error {
	services, response, done := d.structuralHTTPServices(c)
	if done {
		return response
	}
	if services.richRead == nil {
		return writeError(c, http.StatusNotImplemented, "structural.unavailable", "complete-rich read service unavailable", nil)
	}
	raw, err := io.ReadAll(io.LimitReader(c.Request().Body, structuralHTTPRequestLimit+1))
	if err != nil || len(raw) > structuralHTTPRequestLimit {
		return writeError(c, http.StatusBadRequest, "structural.input", "structural request exceeds its bound", nil)
	}
	var input space.StructuralEditorRichReadRequest
	if structuralDecode(raw, &input) != nil || input.Contract != space.StructuralEditorCompleteRichReadContract ||
		input.ObjectID == "" || input.ObjectID != c.Param("objectId") {
		return writeError(c, http.StatusBadRequest, "structural.input", "exact complete-rich read contract and bound object required", nil)
	}
	value, err := services.richRead.ReadStructuralEditorRich(c.Request().Context(), input)
	return structuralHTTPResult(c, value, err)
}
