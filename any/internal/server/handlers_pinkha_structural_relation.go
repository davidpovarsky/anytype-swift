package server

import (
	"encoding/json"
	"errors"
	"github.com/anyproto/any-sync-sdk/space"
	"github.com/labstack/echo/v4"
	"github.com/valyala/fastjson"
	"io"
	"net/http"
)

// The original descriptor and bare-any URI parser remain the authority. The
// public Go function is a pure compiled binding, not a JSON-selected validator.
// A null Items is original dynamic-definition DATA, not authority: Object
// separately requires its original locked dynamic-owner discriminator.
// Fastjson is intentional: passing []string to validateDescriptorValues would
// skip its existing validation branch.
func ValidateStructuralRelationValue(definition space.PropertyDef, values []string) error {
	refuse := func() error { return errors.New("structural relation does not fit its current native descriptor") }
	if definition.Kind != space.PropertyKindArray || (definition.Items != nil && definition.Items.Kind != space.PropertyKindString) || definition.Scope != space.ScopeSynced || xfSlug(definition.XFormat) != slugRelation || values == nil {
		return refuse()
	}
	raw, err := json.Marshal(definition.XFormat)
	if err != nil || len(raw) > 65536 {
		return refuse()
	}
	if _, code, _ := validateDescriptor(raw, "array"); code != "" {
		return refuse()
	}
	raw, err = json.Marshal(values)
	if err != nil || len(raw) > 65536 {
		return refuse()
	}
	var parser fastjson.Parser
	value, err := parser.ParseBytes(raw)
	if err != nil || value.Type() != fastjson.TypeArray {
		return refuse()
	}
	if checkDescriptorValue(slugRelation, definition.XFormat, value) != "" {
		return refuse()
	}
	return nil
}

func (d *deps) structuralRelationHTTPCall(c echo.Context) error {
	services, response, done := d.structuralHTTPServices(c)
	if done {
		return response
	}
	if services.relation == nil {
		return writeError(c, http.StatusNotImplemented, "structural.relation-value-unavailable", "the current object service lacks structural relation admission", nil)
	}
	raw, err := io.ReadAll(io.LimitReader(c.Request().Body, structuralHTTPRequestLimit+1))
	if err != nil || len(raw) > structuralHTTPRequestLimit {
		return writeError(c, http.StatusBadRequest, "structural.input", "structural request exceeds its bound", nil)
	}
	refuse := func() error {
		return writeError(c, http.StatusBadRequest, "structural.input", "exact relation contract, bound identity and immutable captured comparison required", nil)
	}
	ctx := c.Request().Context()
	switch c.Path() {
	case "/v1" + structuralHTTPPrefix + "/relation-value/capture":
		var in space.StructuralRelationValueCapture
		if structuralDecode(raw, &in) != nil || in.Contract != space.StructuralRelationValueContract || in.ObjectID == "" || in.ObjectID != c.Param("objectId") {
			return refuse()
		}
		value, callError := services.relation.CaptureStructuralRelationValue(ctx, in, ValidateStructuralRelationValue)
		return structuralHTTPResult(c, value, callError)
	case "/v1" + structuralHTTPPrefix + "/relation-value/prepare", "/v1" + structuralHTTPPrefix + "/relation-value/commit", "/v1" + structuralHTTPPrefix + "/relation-value/status":
		var in space.StructuralRelationValueInput
		if structuralDecode(raw, &in) != nil || in.Contract != space.StructuralRelationValueContract || !structuralHTTPBinding(c, in.Binding) {
			return refuse()
		}
		var value *space.StructuralRelationValueResult
		var callError error
		switch c.Path() {
		case "/v1" + structuralHTTPPrefix + "/relation-value/prepare":
			value, callError = services.relation.PrepareStructuralRelationValue(ctx, in, ValidateStructuralRelationValue)
		case "/v1" + structuralHTTPPrefix + "/relation-value/commit":
			value, callError = services.relation.CommitStructuralRelationValue(ctx, in, ValidateStructuralRelationValue)
		case "/v1" + structuralHTTPPrefix + "/relation-value/status":
			value, callError = services.relation.StructuralRelationValueStatus(ctx, in, ValidateStructuralRelationValue)
		}
		return structuralHTTPResult(c, value, callError)
	default:
		return refuse()
	}
}
