package server

import (
	"io"
	"net/http"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/labstack/echo/v4"
)

// Only a thin binding to the actual original Space's optional native service.
// Existing bound account/run/Space/auth admission and outer ACK envelope are
// retained. Capture/status/read never compose separate claims or generic edits.
func (d *deps) torahQuoteHTTPCall(c echo.Context) error {
	services, response, done := d.structuralHTTPServices(c)
	if done {
		return response
	}
	if services.torahQuote == nil {
		return writeError(c, http.StatusNotImplemented, "structural.torah-quote-unavailable", "the current object service lacks the explicit native quote contract", nil)
	}
	raw, err := io.ReadAll(io.LimitReader(c.Request().Body, structuralHTTPRequestLimit+1))
	if err != nil || len(raw) > structuralHTTPRequestLimit {
		return writeError(c, http.StatusBadRequest, "structural.input", "structural request exceeds its bound", nil)
	}
	refuse := func() error {
		return writeError(c, http.StatusBadRequest, "structural.input", "exact native quote contract, object, account, Store and immutable operation input required", nil)
	}
	ctx := c.Request().Context()
	switch c.Path() {
	case "/v1" + structuralHTTPPrefix + "/torah-quote/capture":
		var input space.TorahQuoteInsertionCapture
		if structuralDecode(raw, &input) != nil || input.Contract != space.TorahQuoteInsertionContract ||
			input.ObjectID == "" || input.ObjectID != c.Param("objectId") {
			return refuse()
		}
		value, callError := services.torahQuote.CaptureTorahQuoteInsertion(ctx, input)
		return structuralHTTPResult(c, value, callError)
	case "/v1" + structuralHTTPPrefix + "/torah-quote/read":
		var input space.TorahQuoteInsertionReadRequest
		if structuralDecode(raw, &input) != nil || input.Contract != space.TorahQuoteInsertionContract ||
			input.ObjectID == "" || input.ObjectID != c.Param("objectId") {
			return refuse()
		}
		value, callError := services.torahQuote.ReadTorahQuoteInsertions(ctx, input)
		return structuralHTTPResult(c, value, callError)
	case "/v1" + structuralHTTPPrefix + "/torah-quote/prepare", "/v1" + structuralHTTPPrefix + "/torah-quote/commit", "/v1" + structuralHTTPPrefix + "/torah-quote/status":
		var input space.TorahQuoteInsertionInput
		if structuralDecode(raw, &input) != nil || input.Contract != space.TorahQuoteInsertionContract ||
			input.Compound.Contract != space.TorahQuoteInsertionContract || !structuralHTTPBinding(c, input.Binding) ||
			input.Binding.OperationID != input.Compound.OperationID {
			return refuse()
		}
		var value *space.TorahQuoteInsertionObservation
		var callError error
		switch c.Path() {
		case "/v1" + structuralHTTPPrefix + "/torah-quote/prepare":
			value, callError = services.torahQuote.PrepareTorahQuoteInsertion(ctx, input)
		case "/v1" + structuralHTTPPrefix + "/torah-quote/commit":
			value, callError = services.torahQuote.CommitTorahQuoteInsertion(ctx, input)
		case "/v1" + structuralHTTPPrefix + "/torah-quote/status":
			value, callError = services.torahQuote.TorahQuoteInsertionStatus(ctx, input)
		}
		return structuralHTTPResult(c, value, callError)
	default:
		return refuse()
	}
}
