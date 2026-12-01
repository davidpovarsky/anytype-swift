package server

import (
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"fmt"
	"net/http"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/api"
	"github.com/labstack/echo/v4"
	"github.com/valyala/fastjson"
)

func registerPinkhaMigrationPropertyUpdateRoutes(v1 *echo.Group, d *deps) {
	v1.GET("/spaces/:spaceId/pinkha/migration/property-update/capabilities", d.pinkhaMigrationPropertyUpdateCapabilities)
	v1.PUT("/spaces/:spaceId/pinkha/migration/intents/:intentId/property-update/prepare", d.pinkhaMigrationPropertyUpdatePrepare)
	v1.GET("/spaces/:spaceId/pinkha/migration/intents/:intentId/property-update", d.pinkhaMigrationPropertyUpdateStatus)
	v1.POST("/spaces/:spaceId/pinkha/migration/intents/:intentId/property-update/commit", d.pinkhaMigrationPropertyUpdateCommit)
}
func migrationPropertyUpdateService(sp space.Space) (space.PreparedPropertyUpdateService, error) {
	n, ok := sp.Objects().(space.PreparedPropertyUpdateService)
	if !ok {
		return nil, space.ErrCurrentWriterUnavailable
	}
	return n, nil
}
func migrationPropertyValidation(owner string, patch map[string]any, defs []space.PropertyDef) error {
	// Durable SDK specifications use normalized JSON maps/scalars. The ordinary
	// HTTP descriptor validator consumes fastjson values; passing Go scalars
	// directly would silently skip those checks. Reconstitute the bounded exact
	// values here, while current native definitions remain locked.
	raw, err := json.Marshal(patch)
	if err != nil {
		return err
	}
	value, err := fastjson.ParseBytes(raw)
	if err != nil {
		return err
	}
	fields, err := value.Object()
	if err != nil {
		return err
	}
	wire := make(map[string]any, len(patch))
	fields.Visit(func(key []byte, v *fastjson.Value) { wire[string(key)] = v })
	if violation := validatePinkhaPresentationPatch(owner, wire); violation != nil {
		return &pinkhaPropertyDescriptorError{violation: violation}
	}
	return pinkhaValidatePropertyDescriptors(defs, wire)
}
func (d *deps) pinkhaMigrationPropertyUpdateCapabilities(c echo.Context) error {
	sp, response, done := d.resolveSpace(c)
	if done {
		return response
	}
	n, err := migrationPropertyUpdateService(sp)
	if err != nil {
		return migrationError(c, err)
	}
	r, err := n.MigrationPropertyUpdateCapabilities(c.Request().Context())
	if err != nil {
		return migrationError(c, err)
	}
	return c.JSON(http.StatusOK, r)
}
func migrationPropertyUpdateInput(c echo.Context) (space.MigrationInput, space.MigrationPropertyUpdateSpec, error) {
	var req api.MigrationPrepareRequest
	bad := func(reason string) (space.MigrationInput, space.MigrationPropertyUpdateSpec, error) {
		return space.MigrationInput{}, space.MigrationPropertyUpdateSpec{}, fmt.Errorf("%s", reason)
	}
	if err := readMigrationJSON(c, &req); err != nil {
		return bad(err.Error())
	}
	raw, err := base64.StdEncoding.Strict().DecodeString(req.SpecBase64)
	if err != nil || len(raw) == 0 || len(raw) > 256<<10 || base64.StdEncoding.EncodeToString(raw) != req.SpecBase64 {
		return bad("invalid property update specification encoding")
	}
	h := sha256.Sum256(raw)
	if req.Contract != space.PreparedPropertyUpdateContract || hex.EncodeToString(h[:]) != req.SpecSHA256 {
		return bad("property update contract or digest differs")
	}
	var spec space.MigrationPropertyUpdateSpec
	if err = strictMigrationJSON(raw, &spec); err != nil {
		return bad(err.Error())
	}
	// Exact numbers, duplicate and case-sensitive closed-field checks run above.
	if err = json.Unmarshal(raw, &spec); err != nil {
		return bad(err.Error())
	}
	return space.MigrationInput{Contract: req.Contract, StoreID: req.StoreID, PlanID: req.PlanID, PlanSHA256: req.PlanSHA256, IntentID: c.Param("intentId"), SourceKey: req.SourceKey, SpecSHA256: req.SpecSHA256, SourceSpec: raw}, spec, nil
}
func (d *deps) pinkhaMigrationPropertyUpdatePrepare(c echo.Context) error {
	in, spec, err := migrationPropertyUpdateInput(c)
	if err != nil {
		return writeError(c, http.StatusBadRequest, "request.invalid_field", err.Error(), nil)
	}
	sp, response, done := d.resolveSpace(c)
	if done {
		return response
	}
	n, err := migrationPropertyUpdateService(sp)
	if err != nil {
		return migrationError(c, err)
	}
	r, err := n.PrepareMigrationPropertyUpdate(c.Request().Context(), in, spec, migrationPropertyValidation)
	if err != nil {
		return migrationError(c, err)
	}
	return c.JSON(http.StatusOK, r)
}
func (d *deps) pinkhaMigrationPropertyUpdateStatus(c echo.Context) error {
	sp, response, done := d.resolveSpace(c)
	if done {
		return response
	}
	n, err := migrationPropertyUpdateService(sp)
	if err != nil {
		return migrationError(c, err)
	}
	r, err := n.MigrationPropertyUpdateStatus(c.Request().Context(), c.Param("intentId"), migrationPropertyValidation)
	if err != nil {
		return migrationError(c, err)
	}
	return c.JSON(http.StatusOK, r)
}
func (d *deps) pinkhaMigrationPropertyUpdateCommit(c echo.Context) error {
	var in space.MigrationCommit
	if err := readMigrationJSON(c, &in); err != nil {
		return writeError(c, http.StatusBadRequest, "request.invalid_field", err.Error(), nil)
	}
	in.IntentID = c.Param("intentId")
	sp, response, done := d.resolveSpace(c)
	if done {
		return response
	}
	n, err := migrationPropertyUpdateService(sp)
	if err != nil {
		return migrationError(c, err)
	}
	r, err := n.CommitMigrationPropertyUpdate(c.Request().Context(), in, migrationPropertyValidation)
	if err != nil {
		return migrationError(c, err)
	}
	return c.JSON(http.StatusOK, r)
}
