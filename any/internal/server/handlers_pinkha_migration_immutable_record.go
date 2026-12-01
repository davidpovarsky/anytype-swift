package server

import (
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"fmt"
	"net/http"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/api"
	"github.com/labstack/echo/v4"
)

func registerPinkhaMigrationImmutableRecordRoutes(v1 *echo.Group, d *deps) {
	v1.GET("/spaces/:spaceId/pinkha/migration/immutable-record/capabilities", d.pinkhaMigrationImmutableRecordCapabilities)
	v1.GET("/spaces/:spaceId/pinkha/migration/immutable-record/schema", d.pinkhaMigrationImmutableRecordSchema)
	v1.PUT("/spaces/:spaceId/pinkha/migration/intents/:intentId/immutable-record/prepare", d.pinkhaMigrationImmutableRecordPrepare)
	v1.GET("/spaces/:spaceId/pinkha/migration/intents/:intentId/immutable-record", d.pinkhaMigrationImmutableRecordStatus)
	v1.POST("/spaces/:spaceId/pinkha/migration/intents/:intentId/immutable-record/commit", d.pinkhaMigrationImmutableRecordCommit)
}

func migrationImmutableRecordService(sp space.Space) (space.PreparedImmutableRecordService, error) {
	n, ok := sp.Objects().(space.PreparedImmutableRecordService)
	if !ok {
		return nil, space.ErrCurrentWriterUnavailable
	}
	return n, nil
}

func (d *deps) pinkhaMigrationImmutableRecordCapabilities(c echo.Context) error {
	sp, response, done := d.resolveSpace(c)
	if done {
		return response
	}
	n, err := migrationImmutableRecordService(sp)
	if err != nil {
		return migrationError(c, err)
	}
	r, err := n.MigrationImmutableRecordCapabilities(c.Request().Context())
	if err != nil {
		return migrationError(c, err)
	}
	return c.JSON(http.StatusOK, r)
}

func (d *deps) pinkhaMigrationImmutableRecordSchema(c echo.Context) error {
	sp, response, done := d.resolveSpace(c)
	if done {
		return response
	}
	n, err := migrationImmutableRecordService(sp)
	if err != nil {
		return migrationError(c, err)
	}
	r, err := n.MigrationImmutableRecordSchema(c.Request().Context(), c.QueryParam("ownerTypeId"), c.QueryParam("dataset"))
	if err != nil {
		return migrationError(c, err)
	}
	return c.JSON(http.StatusOK, r)
}

func migrationImmutableRecordInput(c echo.Context) (space.MigrationInput, space.MigrationImmutableRecordSpec, error) {
	var req api.MigrationPrepareRequest
	bad := func(reason string) (space.MigrationInput, space.MigrationImmutableRecordSpec, error) {
		return space.MigrationInput{}, space.MigrationImmutableRecordSpec{}, fmt.Errorf("%s", reason)
	}
	if err := readMigrationJSON(c, &req); err != nil {
		return bad(err.Error())
	}
	raw, err := base64.StdEncoding.Strict().DecodeString(req.SpecBase64)
	if err != nil || len(raw) == 0 || len(raw) > migrationSpecLimit || base64.StdEncoding.EncodeToString(raw) != req.SpecBase64 {
		return bad("invalid immutable record specification encoding")
	}
	h := sha256.Sum256(raw)
	if req.Contract != space.PreparedImmutableRecordContract || hex.EncodeToString(h[:]) != req.SpecSHA256 {
		return bad("immutable record contract or digest differs")
	}
	var spec space.MigrationImmutableRecordSpec
	// Keep UseNumber from strictMigrationJSON. A second json.Unmarshal would
	// lose integer identity before the native reservation sees the operation.
	if err = strictMigrationJSON(raw, &spec); err != nil {
		return bad(err.Error())
	}
	return space.MigrationInput{Contract: req.Contract, StoreID: req.StoreID, PlanID: req.PlanID, PlanSHA256: req.PlanSHA256, IntentID: c.Param("intentId"), SourceKey: req.SourceKey, SpecSHA256: req.SpecSHA256, SourceSpec: raw}, spec, nil
}

func (d *deps) pinkhaMigrationImmutableRecordPrepare(c echo.Context) error {
	in, spec, err := migrationImmutableRecordInput(c)
	if err != nil {
		return writeError(c, http.StatusBadRequest, "request.invalid_field", err.Error(), nil)
	}
	sp, response, done := d.resolveSpace(c)
	if done {
		return response
	}
	n, err := migrationImmutableRecordService(sp)
	if err != nil {
		return migrationError(c, err)
	}
	r, err := n.PrepareMigrationImmutableRecord(c.Request().Context(), in, spec)
	if err != nil {
		return migrationError(c, err)
	}
	return c.JSON(http.StatusOK, r)
}

func (d *deps) pinkhaMigrationImmutableRecordStatus(c echo.Context) error {
	sp, response, done := d.resolveSpace(c)
	if done {
		return response
	}
	n, err := migrationImmutableRecordService(sp)
	if err != nil {
		return migrationError(c, err)
	}
	r, err := n.MigrationImmutableRecordStatus(c.Request().Context(), c.Param("intentId"))
	if err != nil {
		return migrationError(c, err)
	}
	return c.JSON(http.StatusOK, r)
}

func (d *deps) pinkhaMigrationImmutableRecordCommit(c echo.Context) error {
	var in space.MigrationCommit
	if err := readMigrationJSON(c, &in); err != nil {
		return writeError(c, http.StatusBadRequest, "request.invalid_field", err.Error(), nil)
	}
	in.IntentID = c.Param("intentId")
	sp, response, done := d.resolveSpace(c)
	if done {
		return response
	}
	n, err := migrationImmutableRecordService(sp)
	if err != nil {
		return migrationError(c, err)
	}
	r, err := n.CommitMigrationImmutableRecord(c.Request().Context(), in)
	if err != nil {
		return migrationError(c, err)
	}
	return c.JSON(http.StatusOK, r)
}
