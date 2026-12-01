package server

import (
	"crypto/sha256"
	"encoding/base64"
	"encoding/hex"
	"errors"
	"fmt"
	"net/http"
	"strings"
	"unicode/utf8"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/api"
	"github.com/labstack/echo/v4"
)

func registerPinkhaMigrationRenditionRoutes(v1 *echo.Group, d *deps) {
	v1.GET("/spaces/:spaceId/pinkha/migration/rendition/capabilities", d.pinkhaMigrationRenditionCapabilities)
	v1.PUT("/spaces/:spaceId/pinkha/migration/intents/:intentId/rendition/prepare", d.pinkhaMigrationRenditionPrepare)
	v1.GET("/spaces/:spaceId/pinkha/migration/intents/:intentId/rendition", d.pinkhaMigrationRenditionStatus)
	v1.POST("/spaces/:spaceId/pinkha/migration/intents/:intentId/rendition/commit", d.pinkhaMigrationRenditionCommit)
}

func migrationRenditionService(sp space.Space) (space.PreparedRenditionService, error) {
	native, ok := sp.Files().(space.PreparedRenditionService)
	if !ok {
		return nil, space.ErrCurrentWriterUnavailable
	}
	return native, nil
}

func renditionError(c echo.Context, err error) error {
	if cancelled := c.Request().Context().Err(); cancelled != nil {
		return migrationError(c, cancelled)
	}
	if errors.Is(err, space.ErrMigrationFileContent) {
		return writeError(c, http.StatusBadRequest, "request.invalid_field", "rendition content length or SHA-256 differs", nil)
	}
	if errors.Is(err, space.ErrMigrationRenditionAmbiguous) {
		return writeError(c, http.StatusConflict, "pinkha.migration_rendition_ambiguous",
			"the original and rendition tag do not name one unique current native row", nil)
	}
	return migrationError(c, err)
}

func (d *deps) pinkhaMigrationRenditionCapabilities(c echo.Context) error {
	sp, response, done := d.prepareBoundSpace(c)
	if done {
		return response
	}
	if _, err := migrationRenditionService(sp); err != nil {
		return renditionError(c, err)
	}
	native, err := migrationService(sp)
	if err != nil {
		return renditionError(c, err)
	}
	base, err := native.MigrationCapabilities(c.Request().Context())
	if err != nil {
		return renditionError(c, err)
	}
	return c.JSON(http.StatusOK, api.MigrationRenditionCapabilities{
		Contract: base.Contract, RenditionContract: space.PreparedRenditionContract,
		StoreID: base.StoreID, AccountID: base.AccountID, SpaceID: base.SpaceID,
		PreparedRendition: 1, MaximumBytes: api.MigrationFileMaximumBytes, MaximumInlineBytes: 4095,
		SamePlanOriginalOnly: true, ObservedUniqueTag: true, NetworkVerified: false, ImageType: 0,
	})
}

func renditionWireDigest(value string) bool {
	raw, err := hex.DecodeString(value)
	return err == nil && len(raw) == 32 && hex.EncodeToString(raw) == value
}

func renditionWireString(value string, maximum int, nonempty bool) bool {
	return (!nonempty || value != "") && len(value) <= maximum && utf8.ValidString(value) &&
		!strings.ContainsRune(value, 0)
}

// No metadata parse touches the caller's byte stream. Both nested original
// identity and the rendition fields are closed, case-sensitive JSON objects.
func migrationRenditionInput(c echo.Context) (space.MigrationInput, space.MigrationRenditionSpec, error) {
	bad := func() (space.MigrationInput, space.MigrationRenditionSpec, error) {
		return space.MigrationInput{}, space.MigrationRenditionSpec{}, fmt.Errorf("prepared rendition metadata, original binding, digest or body bounds differ")
	}
	values := c.Request().Header.Values(api.MigrationFileMetadataHeader)
	if len(values) != 1 || len(values[0]) == 0 || len(values[0]) > api.MigrationFileMetadataMaximumBytes {
		return bad()
	}
	raw, err := base64.StdEncoding.Strict().DecodeString(values[0])
	if err != nil || base64.StdEncoding.EncodeToString(raw) != values[0] {
		return bad()
	}
	var request api.MigrationPrepareRequest
	if strictMigrationJSON(raw, &request) != nil {
		return bad()
	}
	encoded, err := base64.StdEncoding.Strict().DecodeString(request.SpecBase64)
	if err != nil || len(encoded) == 0 || len(encoded) > 8<<10 || base64.StdEncoding.EncodeToString(encoded) != request.SpecBase64 {
		return bad()
	}
	hash := sha256.Sum256(encoded)
	if request.Contract != space.PreparedMigrationContract || hex.EncodeToString(hash[:]) != request.SpecSHA256 {
		return bad()
	}
	var wire api.MigrationRenditionSpec
	if strictMigrationJSON(encoded, &wire) != nil || wire.OwnerObjectID == nil || wire.Original == nil ||
		wire.Variant == nil || wire.Name == nil || wire.Mime == nil || wire.Size == nil || wire.ContentSHA256 == nil {
		return bad()
	}
	original := wire.Original
	if original.Kind == nil || original.IntentID == nil || original.Fingerprint == nil ||
		original.FileID == nil || original.SourceKey == nil || original.SpecSHA256 == nil {
		return bad()
	}
	if (*original.Kind != "file" && *original.Kind != "inlineFile") ||
		!renditionWireDigest(*original.IntentID) || !renditionWireDigest(*original.Fingerprint) ||
		!renditionWireDigest(*original.SpecSHA256) || !renditionWireDigest(*wire.ContentSHA256) ||
		!renditionWireString(*original.FileID, 512, true) || !renditionWireString(*original.SourceKey, 4096, true) ||
		!renditionWireString(*wire.OwnerObjectID, 256, true) ||
		!renditionWireString(*wire.Name, 1024, false) || !renditionWireString(*wire.Mime, 255, false) ||
		!renditionWireString(*wire.Variant, 128, true) || *wire.Variant == "original" ||
		*wire.Size < 0 || *wire.Size > api.MigrationFileMaximumBytes || c.Request().ContentLength != *wire.Size ||
		bareType(c.Request().Header.Get(echo.HeaderContentType)) != "application/octet-stream" {
		return bad()
	}
	for _, r := range *wire.Variant {
		if r < 0x20 || r == 0x7f {
			return bad()
		}
	}
	input := space.MigrationInput{Contract: request.Contract, StoreID: request.StoreID,
		PlanID: request.PlanID, PlanSHA256: request.PlanSHA256, IntentID: c.Param("intentId"),
		SourceKey: request.SourceKey, SpecSHA256: request.SpecSHA256, SourceSpec: encoded}
	spec := space.MigrationRenditionSpec{OwnerObjectID: *wire.OwnerObjectID, Variant: *wire.Variant,
		Name: *wire.Name, Mime: *wire.Mime, Size: *wire.Size, ContentSHA256: *wire.ContentSHA256,
		Original: space.MigrationRenditionOriginal{Kind: *original.Kind, IntentID: *original.IntentID,
			Fingerprint: *original.Fingerprint, FileID: *original.FileID,
			SourceKey: *original.SourceKey, SpecSHA256: *original.SpecSHA256}}
	return input, spec, nil
}

func (d *deps) pinkhaMigrationRenditionPrepare(c echo.Context) error {
	input, spec, err := migrationRenditionInput(c)
	if err != nil {
		return writeError(c, http.StatusBadRequest, "request.invalid_field", err.Error(), nil)
	}
	sp, response, done := d.prepareBoundSpace(c)
	if done {
		return response
	}
	native, err := migrationRenditionService(sp)
	if err != nil {
		return renditionError(c, err)
	}
	result, err := native.PrepareMigrationRendition(c.Request().Context(), input, spec, c.Request().Body)
	if err != nil {
		return renditionError(c, err)
	}
	return c.JSON(http.StatusOK, result)
}

func (d *deps) pinkhaMigrationRenditionStatus(c echo.Context) error {
	sp, response, done := d.prepareBoundSpace(c)
	if done {
		return response
	}
	native, err := migrationRenditionService(sp)
	if err != nil {
		return renditionError(c, err)
	}
	result, err := native.MigrationRenditionStatus(c.Request().Context(), c.Param("intentId"))
	if err != nil {
		return renditionError(c, err)
	}
	return c.JSON(http.StatusOK, result)
}

func (d *deps) pinkhaMigrationRenditionCommit(c echo.Context) error {
	var request space.MigrationCommit
	if err := readMigrationJSON(c, &request); err != nil {
		return writeError(c, http.StatusBadRequest, "request.invalid_field", err.Error(), nil)
	}
	request.IntentID = c.Param("intentId")
	sp, response, done := d.prepareBoundSpace(c)
	if done {
		return response
	}
	native, err := migrationRenditionService(sp)
	if err != nil {
		return renditionError(c, err)
	}
	result, err := native.CommitMigrationRendition(c.Request().Context(), request)
	if err != nil {
		return renditionError(c, err)
	}
	return c.JSON(http.StatusOK, result)
}
