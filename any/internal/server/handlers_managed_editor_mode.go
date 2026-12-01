package server

import (
	"errors"
	"net/http"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/labstack/echo/v4"
)

func managedLegacyProjectionRoute(path string) bool {
	switch path {
	case managedBoundBase + "/:objectId/object",
		managedBoundBase + "/:objectId/query",
		managedBoundBase + "/:objectId/editor/:collection/markdown":
		return true
	}
	return false
}

func managedEditorModeError(c echo.Context, err error) error {
	if errors.Is(err, space.ErrManagedDocumentEditorModeUnavailable) {
		return writeError(c, http.StatusConflict, "managed_document.editor_mode_unavailable",
			"the current native editor mode cannot be verified; keep the draft", nil)
	}
	return sdkOpError(c, err, map[string]any{"spaceId": c.Param("spaceId"), "objectId": c.Param("objectId")})
}

// This is an observation only. Account/run binding, native class/source
// admission and the final original current-reader fence all remain mandatory.
func (d *deps) boundManagedEditorMode(c echo.Context) error {
	// Inspect the original URL. Parsed QueryParams silently drops malformed pairs.
	if hasBody(c.Request()) || c.Request().URL.ForceQuery || c.Request().URL.RawQuery != "" {
		return writeError(c, http.StatusBadRequest, "request.invalid_field",
			"editor mode observation takes no body or query parameters", nil)
	}
	return d.managedBoundRead(c, true, func(c echo.Context) error {
		value, err := space.ObserveManagedDocumentEditorMode(c.Request().Context(), boundRequestSpace(c), c.Param("objectId"))
		if err != nil {
			return managedEditorModeError(c, err)
		}
		return c.JSON(http.StatusOK, value)
	})
}

// A structural-required result never gets translated into a legacy _ver or
// synthetic CAS. Identity, historical receipts and immutable asset reads use
// their original routes. The final native append guard is authoritative even
// if the frontier changes after this read.
func requireLegacyManagedEditor(c echo.Context) (error, bool) {
	value, err := space.ObserveManagedDocumentEditorMode(c.Request().Context(), boundRequestSpace(c), c.Param("objectId"))
	if err != nil {
		return managedEditorModeError(c, err), true
	}
	if value.Mode != space.ManagedDocumentEditorModeLegacy {
		return writeError(c, http.StatusConflict, "managed_document.structural_editor_required",
			"this document requires a compatible original structural editor; keep the draft", nil), true
	}
	return nil, false
}
