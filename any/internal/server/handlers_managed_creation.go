package server

import (
	"errors"
	"net/http"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/api"
	"github.com/labstack/echo/v4"
)

func managedCreationError(c echo.Context, err error, result space.ManagedDocumentCreation) error {
	details := map[string]any{"creation": result}
	switch {
	case errors.Is(err, space.ErrManagedCreationIntentAbsent):
		return writeError(c, http.StatusConflict, "managed_creation.intent_absent", "no original native creation preparation exists in this store", details)
	case errors.Is(err, space.ErrManagedLogicalIdentityAbsent):
		return writeError(c, http.StatusNotFound, "managed_creation.identity_absent", "this legacy managed root has no logical creation identity", nil)
	case errors.Is(err, space.ErrManagedCreationInvalid):
		return writeError(c, http.StatusBadRequest, "managed_creation.invalid_input", "a canonical logical UUID and bounded title/paragraph are required", details)
	case errors.Is(err, space.ErrManagedCreationCollision):
		return writeError(c, http.StatusConflict, "managed_creation.identity_conflict", "this logical UUID already binds different creation input", details)
	case errors.Is(err, space.ErrManagedCreationObsolete):
		return writeError(c, http.StatusConflict, "managed_creation.obsolete", "native history changed; the original creation must not be reapplied", details)
	case errors.Is(err, space.ErrManagedCreationCorrupt):
		return writeError(c, http.StatusInternalServerError, "managed_creation.invalid_history", "the saved native creation could not be verified", details)
	default:
		return sdkOpError(c, err, details)
	}
}
func (d *deps) boundManagedCreation(c echo.Context) error {
	return d.managedCreationMutation(c, false)
}
func (d *deps) boundManagedCreationResume(c echo.Context) error {
	return d.managedCreationMutation(c, true)
}
func (d *deps) managedCreationMutation(c echo.Context, existingOnly bool) error {
	if response, done := d.prepareManagedDocument(c, false); done {
		return response
	}
	req, ok := bindBodyStrict[api.ManagedDocumentCreationRequest](c, "")
	if !ok {
		return nil
	}
	if !req.ManagedPlaintext {
		return writeError(c, http.StatusBadRequest, "managed_document.explicit_opt_in", "managedPlaintext must be explicitly true", nil)
	}
	if existingOnly && req.LogicalID != c.Param("logicalId") {
		return writeError(c, http.StatusBadRequest, "managed_creation.identity_mismatch", "resume must name the same original logical UUID", nil)
	}
	sp, response, done := d.resolveSpace(c)
	if done {
		return response
	}
	create := space.CreateManagedDocument
	if existingOnly {
		create = space.ResumeManagedDocument
	}
	result, err := create(c.Request().Context(), sp, space.ManagedDocumentCreateInput{
		LogicalID: req.LogicalID, Title: req.Title, InitialParagraph: req.InitialParagraph})
	if err != nil {
		return managedCreationError(c, err, result)
	}
	return c.JSON(http.StatusCreated, result)
}
func (d *deps) boundManagedCreationStatus(c echo.Context) error {
	return d.managedBoundRead(c, false, func(c echo.Context) error {
		sp, response, done := d.resolveSpace(c)
		if done {
			return response
		}
		result, err := space.ManagedDocumentCreationStatus(c.Request().Context(), sp, c.Param("logicalId"))
		if err != nil {
			return managedCreationError(c, err, result)
		}
		return c.JSON(http.StatusOK, result)
	})
}
func (d *deps) boundManagedLogicalIdentity(c echo.Context) error {
	return d.managedBoundRead(c, true, func(c echo.Context) error {
		sp, id, response, done := d.resolveSpaceObject(c)
		if done {
			return response
		}
		result, err := space.ReadManagedDocumentIdentity(c.Request().Context(), sp, id)
		if err != nil {
			return managedCreationError(c, err, space.ManagedDocumentCreation{})
		}
		return c.JSON(http.StatusOK, result)
	})
}
