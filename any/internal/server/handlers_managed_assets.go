package server

import (
	"bytes"
	"encoding/base64"
	"encoding/json"
	"errors"
	"io"
	"mime"
	"net/http"
	"net/url"
	"strconv"
	"time"
	"unicode/utf8"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/markdown"
	"github.com/labstack/echo/v4"
)

const (
	managedAssetsSuffix        = "/:objectId/assets"
	managedAssetContentSuffix  = managedAssetsSuffix + "/:fileId/content"
	managedAssetMetadataHeader = "X-Pinkha-Managed-Asset"
	managedAssetDigestHeader   = "X-Pinkha-Asset-SHA256"
)

type managedAssetMetadata struct {
	MutationID    string `json:"mutationId"`
	Name          string `json:"name"`
	Mime          string `json:"mime"`
	Size          *int64 `json:"size"`
	SHA256        string `json:"sha256"`
	IfVersion     string `json:"ifVersion"`
	IfStartedAt   string `json:"ifStartedAt"`
	Consent       bool   `json:"consent"`
	ReconcileOnly bool   `json:"reconcileOnly"`
}

func managedAssetInput(h http.Header) (managedAssetMetadata, space.ManagedAssetUpload, error) {
	var metadata managedAssetMetadata
	values := h.Values(managedAssetMetadataHeader)
	if len(values) != 1 || len(values[0]) > 4096 || h.Get(echo.HeaderContentType) != "application/octet-stream" {
		return metadata, space.ManagedAssetUpload{}, space.ErrManagedAssetInvalid
	}
	raw, err := base64.StdEncoding.Strict().DecodeString(values[0])
	if err != nil || !utf8.Valid(raw) {
		return metadata, space.ManagedAssetUpload{}, space.ErrManagedAssetInvalid
	}
	// Decode once with the native unknown/duplicate-key checks to keep
	// the explicitly consented envelope unambiguous.
	fields := json.NewDecoder(bytes.NewReader(raw))
	start, err := fields.Token()
	if err != nil || start != json.Delim('{') {
		return metadata, space.ManagedAssetUpload{}, space.ErrManagedAssetInvalid
	}
	seen := make(map[string]struct{}, 9)
	for fields.More() {
		token, err := fields.Token()
		key, ok := token.(string)
		if err != nil || !ok {
			return metadata, space.ManagedAssetUpload{}, space.ErrManagedAssetInvalid
		}
		switch key {
		case "mutationId", "name", "mime", "size", "sha256", "ifVersion", "ifStartedAt", "consent", "reconcileOnly":
		default:
			return metadata, space.ManagedAssetUpload{}, space.ErrManagedAssetInvalid
		}
		if _, duplicate := seen[key]; duplicate {
			return metadata, space.ManagedAssetUpload{}, space.ErrManagedAssetInvalid
		}
		seen[key] = struct{}{}
		var value json.RawMessage
		if fields.Decode(&value) != nil ||
			((key == "consent" || key == "reconcileOnly") && string(value) != "true" && string(value) != "false") {
			return metadata, space.ManagedAssetUpload{}, space.ErrManagedAssetInvalid
		}
	}
	decoder := json.NewDecoder(bytes.NewReader(raw))
	decoder.DisallowUnknownFields()
	if len(seen) != 9 || decoder.Decode(&metadata) != nil || decoder.Decode(new(any)) != io.EOF ||
		metadata.Size == nil || len(metadata.IfStartedAt) == 0 || len(metadata.IfStartedAt) > 128 {
		return metadata, space.ManagedAssetUpload{}, space.ErrManagedAssetInvalid
	}
	upload := space.ManagedAssetUpload{MutationID: metadata.MutationID, Name: metadata.Name,
		Mime: metadata.Mime, Size: *metadata.Size, SHA256: metadata.SHA256,
		IfVersion: metadata.IfVersion, Consent: metadata.Consent}
	return metadata, upload, upload.Validate()
}

func (d *deps) prepareManagedAssets(c echo.Context) (space.Space, space.ManagedDocumentAssets, string, error, bool) {
	sp, response, done := d.prepareBoundSpace(c)
	if done {
		return nil, nil, "", response, true
	}
	// A managed asset route never resolves short aliases or looks beyond the
	// captured Space. Classify the verified native root before reading a body.
	root := c.Param("objectId")
	if root == "" || len(root) > 1024 || sp.Id() != c.Param("spaceId") {
		return nil, nil, "", managedAssetError(c, space.ErrNotFound), true
	}
	managed, _, err := verifiedBoundManagedDocument(c, sp, root)
	if err != nil {
		return nil, nil, "", managedAssetError(c, err), true
	}
	if !managed {
		return nil, nil, "", writeError(c, http.StatusConflict, "managed_document.required", "the object is not an explicit managed document", nil), true
	}
	assets, ok := sp.(space.ManagedDocumentAssets)
	if !ok {
		return nil, nil, "", writeError(c, http.StatusNotImplemented, "managed_asset.unsupported", "managed assets unavailable", nil), true
	}
	c.Response().Header().Set("Cache-Control", "no-store")
	return sp, assets, root, nil, false
}

func (d *deps) managedAssetList(c echo.Context) error {
	_, assets, root, response, done := d.prepareManagedAssets(c)
	if done {
		return response
	}
	params, err := url.ParseQuery(c.Request().URL.RawQuery)
	if err != nil {
		return managedAssetError(c, space.ErrManagedAssetInvalid)
	}
	for key, values := range params {
		if (key != "afterId" && key != "limit") || len(values) != 1 || values[0] == "" {
			return managedAssetError(c, space.ErrManagedAssetInvalid)
		}
	}
	limit := space.ManagedAssetMaximumPage
	if value := params.Get("limit"); value != "" {
		limit, err = strconv.Atoi(value)
		if err != nil || limit < 1 || limit > space.ManagedAssetMaximumPage || strconv.Itoa(limit) != value {
			return managedAssetError(c, space.ErrManagedAssetInvalid)
		}
	}
	after := params.Get("afterId")
	if after != "" && !space.ValidManagedAssetID(after) {
		return managedAssetError(c, space.ErrManagedAssetInvalid)
	}
	page, err := assets.ListManagedAssets(c.Request().Context(), root, after, limit)
	if err != nil {
		return managedAssetError(c, err)
	}
	if err := currentManagedAssetReader(c); err != nil {
		return managedAssetError(c, err)
	}
	return c.JSON(http.StatusOK, page)
}

func (d *deps) managedAssetAttach(c echo.Context) error {
	sp, assets, root, response, done := d.prepareManagedAssets(c)
	if done {
		return response
	}
	req := c.Request()
	metadata, upload, err := managedAssetInput(req.Header)
	if err != nil || req.URL.RawQuery != "" || (req.ContentLength >= 0 && req.ContentLength != upload.Size) {
		return managedAssetError(c, space.ErrManagedAssetInvalid)
	}
	started := d.startedAt.Format(time.RFC3339Nano)
	if metadata.IfStartedAt != started {
		return managedAssetError(c, space.ErrManagedAssetStale)
	}

	ctx := req.Context()
	var sequence *uint64
	if !metadata.ReconcileOnly {
		doc, seq, err := markdown.GetWithSequence(ctx, sp, root, "editor_blocks")
		if err != nil {
			return managedAssetError(c, err)
		}
		if doc.Version == metadata.IfVersion {
			sequence = &seq
		}
	}
	// Stream only the declared body plus one detection byte. Native repeats
	// content and version validation at the same lock that appends the row.
	data, err := io.ReadAll(io.LimitReader(req.Body, upload.Size+1))
	if err != nil || upload.ValidateContent(data) != nil {
		return managedAssetError(c, space.ErrManagedAssetInvalid)
	}
	ref, err := assets.AttachManagedAsset(ctx, root, upload, data, sequence)
	if err != nil {
		return managedAssetError(c, err)
	}
	if ref.ObjectID != root || !space.ValidManagedAssetID(ref.FileID) || ref.Name != upload.Name ||
		ref.Mime != upload.Mime || ref.Size != upload.Size || ref.SHA256 != upload.SHA256 {
		return writeError(c, http.StatusConflict, "managed_asset.uncertain", "managed asset readback differs", nil)
	}
	return c.JSON(http.StatusOK, ref)
}

func (d *deps) managedAssetContent(c echo.Context) error {
	_, assets, root, response, done := d.prepareManagedAssets(c)
	if done {
		return response
	}
	id := c.Param("fileId")
	if !space.ValidManagedAssetID(id) || c.Request().URL.RawQuery != "" ||
		c.Request().Header.Get("Range") != "" {
		return managedAssetError(c, space.ErrManagedAssetInvalid)
	}
	ref, data, err := assets.ReadManagedAsset(c.Request().Context(), root, id)
	if err != nil {
		return managedAssetError(c, err)
	}
	if ref.ObjectID != root || ref.FileID != id ||
		(space.ManagedAssetUpload{Size: ref.Size, SHA256: ref.SHA256}).ValidateContent(data) != nil ||
		len(data) > space.ManagedAssetMaximumBytes {
		return writeError(c, http.StatusConflict, "managed_asset.uncertain", "managed asset readback differs", nil)
	}
	if err := currentManagedAssetReader(c); err != nil {
		return managedAssetError(c, err)
	}
	h := c.Response().Header()
	h.Set("Content-Disposition", mime.FormatMediaType("attachment", map[string]string{"filename": ref.Name}))
	h.Set("Content-Length", strconv.Itoa(len(data)))
	h.Set("X-Content-Type-Options", "nosniff")
	h.Set(managedAssetDigestHeader, ref.SHA256)
	return c.Blob(http.StatusOK, ref.Mime, data)
}

func currentManagedAssetReader(c echo.Context) error {
	current, ok := boundRequestSpace(c).(space.CurrentReaderAuthority)
	if !ok {
		return space.ErrUnsupported
	}
	return current.CheckCurrentReader(c.Request().Context())
}

func managedAssetError(c echo.Context, err error) error {
	switch {
	case errors.Is(err, space.ErrManagedSourceCapacity):
		return writeError(c, http.StatusRequestEntityTooLarge, "managed_source.capacity",
			"native source proof capacity exceeded; preserve the original intent and earlier receipts",
			map[string]any{"originalIntentRequired": true})
	case errors.Is(err, space.ErrNotFound), errors.Is(err, space.ErrObjectNotFound):
		return writeError(c, http.StatusNotFound, "managed_asset.not_found", "managed document or attachment is unavailable", nil)
	case errors.Is(err, space.ErrManagedAssetInvalid):
		return writeError(c, http.StatusBadRequest, "managed_asset.invalid", "invalid managed asset request or bytes", nil)
	case errors.Is(err, space.ErrManagedAssetStale):
		return writeError(c, http.StatusConflict, "managed_asset.stale_or_unknown", "document changed or the original asset intent is unavailable", nil)
	case errors.Is(err, space.ErrManagedAssetConflict):
		return writeError(c, http.StatusConflict, "managed_asset.conflict", "managed asset intent does not match", nil)
	default:
		return sdkOpError(c, err, nil)
	}
}
