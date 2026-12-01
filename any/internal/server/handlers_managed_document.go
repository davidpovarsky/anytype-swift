package server

import (
	"net/http"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/labstack/echo/v4"
)

func (d *deps) pinkhaManagedDocument(c echo.Context) error {
	sp, objectID, errResp, done := d.resolveSpaceObject(c)
	if done {
		return errResp
	}
	var managed bool
	var err error
	if boundRequestEngine(c) != nil {
		managed, _, err = verifiedBoundManagedDocument(c, sp, objectID)
	} else {
		// The older unbound endpoint retains its original class admission.
		managed, err = space.IsManagedPlaintextDocument(c.Request().Context(), sp, objectID)
	}
	if err != nil {
		return sdkOpError(c, err, map[string]any{"spaceId": sp.Id(), "objectId": objectID})
	}
	return c.JSON(http.StatusOK, map[string]any{"objectId": objectID, "spaceId": sp.Id(), "managedPlaintext": managed})
}
