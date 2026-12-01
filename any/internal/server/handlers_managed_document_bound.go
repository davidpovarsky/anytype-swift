package server

import (
	"bytes"
	"encoding/json"
	"errors"
	"io"
	"net/http"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/api"
	"github.com/labstack/echo/v4"
)

const managedBoundBase = "/v1/pinkha/bound/spaces/:spaceId/managed-documents"

func managedDocumentBindingRoute(path string) bool {
	if managedSourceBindingRoute(path) {
		return true
	}
	switch path {
	case managedBoundBase, managedBoundBase + "/query", managedBoundBase + "/:objectId",
		managedBoundBase + "/capabilities", managedBoundBase + "/:objectId/mutations",
		managedBoundBase + "/:objectId/history/query", managedBoundBase + "/:objectId/history/view",
		managedBoundBase + "/creations", managedBoundBase + "/creations/:logicalId", managedBoundBase + "/:objectId/identity",
		managedBoundBase + "/creations/:logicalId/resume", managedBoundBase + "/:objectId/editor-mode",
		managedBoundBase + managedAssetsSuffix, managedBoundBase + managedAssetContentSuffix,
		managedBoundBase + "/:objectId/object", managedBoundBase + "/:objectId/query",
		managedBoundBase + "/:objectId/editor/:collection/markdown",
		managedBoundBase + "/:objectId/editor/:collection/blocks",
		managedBoundBase + "/:objectId/editor/:collection/blocks/:blockId":
		return true
	}
	return false
}

func registerManagedDocumentBoundRoutes(v1 *echo.Group, d *deps) {
	registerUnifiedManagedSourceRoutes(v1, d)
	const base = "/pinkha/bound/spaces/:spaceId/managed-documents"
	v1.GET(base+"/capabilities", d.unifiedManagedCapabilities)
	v1.POST(base+"/:objectId/mutations", d.unifiedManagedMutate)
	v1.POST(base+"/:objectId/history/query", d.unifiedManagedHistory)
	v1.POST(base+"/:objectId/history/view", d.unifiedManagedHistoryView)
	v1.GET(base+managedAssetsSuffix, d.managedAssetList)
	v1.POST(base+managedAssetsSuffix, d.managedAssetAttach)
	v1.GET(base+managedAssetContentSuffix, d.managedAssetContent)
	v1.POST(base, d.boundManagedDocumentCreate)
	v1.POST(base+"/creations", d.boundManagedCreation)
	v1.GET(base+"/creations/:logicalId", d.boundManagedCreationStatus)
	v1.POST(base+"/creations/:logicalId/resume", d.boundManagedCreationResume)
	v1.GET(base+"/:objectId/identity", d.boundManagedLogicalIdentity)
	v1.GET(base+"/:objectId/editor-mode", d.boundManagedEditorMode)
	v1.POST(base+"/query", d.boundManagedWorkspaceQuery)
	v1.GET(base+"/:objectId", func(c echo.Context) error { return d.managedBoundRead(c, false, d.pinkhaManagedDocument) })
	v1.GET(base+"/:objectId/object", func(c echo.Context) error { return d.managedBoundRead(c, true, d.objectGet) })
	v1.GET(base+"/:objectId/editor/:collection/markdown", func(c echo.Context) error { return d.managedBoundRead(c, true, d.markdownGet) })
	v1.POST(base+"/:objectId/query", d.boundManagedDocumentQuery)
	v1.POST(base+"/:objectId/editor/:collection/blocks", func(c echo.Context) error {
		if response, done := d.prepareManagedDocument(c, true); done {
			return response
		}
		if response, done := requireLegacyManagedEditor(c); done {
			return response
		}
		return d.pinkhaBlocksCreate(c)
	})
	v1.PATCH(base+"/:objectId/editor/:collection/blocks/:blockId", func(c echo.Context) error {
		if response, done := d.prepareManagedDocument(c, true); done {
			return response
		}
		if response, done := requireLegacyManagedEditor(c); done {
			return response
		}
		req, ok := bindBodyStrict[api.BlockPatchRequest](c, "")
		if !ok {
			return nil
		}
		if req.IfVersion == "" || req.IfStartedAt == "" {
			return writeError(c, http.StatusBadRequest, "blocks.precondition_required",
				"managed document edits require ifVersion and ifStartedAt", nil)
		}
		canonical, err := json.Marshal(req)
		if err != nil {
			return err
		}
		c.Request().Body = io.NopCloser(bytes.NewReader(canonical))
		return d.blocksPatch(c)
	})
}

func (d *deps) prepareManagedDocument(c echo.Context, requireManaged bool) (error, bool) {
	sp, response, done := d.prepareBoundSpace(c)
	if done {
		return response, true
	}
	if collection := c.Param("collection"); collection != "" && collection != "editor_blocks" {
		return writeError(c, http.StatusBadRequest, "managed_document.invalid_collection", "managed documents use editor_blocks", nil), true
	}
	if requireManaged {
		_, id, response, done := d.resolveSpaceObject(c)
		if done {
			return response, true
		}
		managed, _, err := verifiedBoundManagedDocument(c, sp, id)
		if err != nil {
			return boundManagedIdentityError(c, err), true
		}
		if !managed {
			return writeError(c, http.StatusConflict, "managed_document.required", "the object is not an explicit managed document", nil), true
		}
	}
	return nil, false
}

func (d *deps) boundManagedDocumentCreate(c echo.Context) error {
	if response, done := d.prepareManagedDocument(c, false); done {
		return response
	}
	body, err := readBody(c)
	if err != nil || len(body) > 1<<20 {
		return writeError(c, http.StatusBadRequest, "request.bad_json", "invalid managed document request", nil)
	}
	var value map[string]json.RawMessage
	if json.Unmarshal(body, &value) != nil || string(value["managedPlaintext"]) != "true" {
		return writeError(c, http.StatusBadRequest, "managed_document.explicit_opt_in", "managedPlaintext must be explicitly true", nil)
	}
	// Re-encoding prevents duplicate JSON keys from being interpreted differently
	// by the explicit-opt-in check and the existing native create parser.
	canonical, err := json.Marshal(value)
	if err != nil {
		return err
	}
	c.Request().Body = io.NopCloser(bytes.NewReader(canonical))
	return d.pinkhaObjectCreate(c)
}

func (d *deps) boundManagedDocumentQuery(c echo.Context) error {
	body, err := readBody(c)
	if err != nil || len(body) > 1<<20 {
		return writeError(c, http.StatusBadRequest, "request.bad_json", "invalid managed document query", nil)
	}
	var query struct {
		ObjectID     string   `json:"objectId"`
		Dataset      string   `json:"dataset"`
		Limit        int      `json:"limit"`
		IncludeTotal bool     `json:"includeTotal"`
		Sort         []string `json:"sort"`
	}
	decoder := json.NewDecoder(bytes.NewReader(body))
	decoder.DisallowUnknownFields()
	if decoder.Decode(&query) != nil || query.ObjectID != c.Param("objectId") ||
		query.Dataset != "editor_blocks" || query.Limit < 1 || query.Limit > 10001 ||
		!query.IncludeTotal || len(query.Sort) != 2 || query.Sort[0] != "nav.pos" || query.Sort[1] != "id" {
		return writeError(c, http.StatusBadRequest, "managed_document.invalid_query", "query must name this managed document and its editor blocks", nil)
	}
	var extra any
	if decoder.Decode(&extra) != io.EOF {
		return writeError(c, http.StatusBadRequest, "request.bad_json", "one query required", nil)
	}
	canonical, err := json.Marshal(query)
	if err != nil {
		return err
	}
	c.Request().Body = io.NopCloser(bytes.NewReader(canonical))
	return d.managedBoundRead(c, true, d.spaceQuery)
}

var errManagedReadLimit = errors.New("managed document response exceeds bound")

type managedReadBuffer struct {
	header http.Header
	body   bytes.Buffer
	status int
	err    error
}

func (b *managedReadBuffer) Header() http.Header { return b.header }
func (b *managedReadBuffer) WriteHeader(code int) {
	if b.status == 0 {
		b.status = code
	}
}
func (b *managedReadBuffer) Write(data []byte) (int, error) {
	if b.body.Len()+len(data) > 32<<20 {
		b.err = errManagedReadLimit
		return 0, b.err
	}
	if b.status == 0 {
		b.status = http.StatusOK
	}
	return b.body.Write(data)
}

// Only bounded JSON reads are buffered. Recheck current signed read authority
// before releasing their bytes; mutation acknowledgments retain their native run.
func (d *deps) managedBoundRead(c echo.Context, requireManaged bool, handler echo.HandlerFunc) error {
	if response, done := d.prepareManagedDocument(c, requireManaged); done {
		return response
	}
	legacyProjection := managedLegacyProjectionRoute(c.Path())
	if legacyProjection {
		if response, done := requireLegacyManagedEditor(c); done {
			return response
		}
	}
	original := c.Response()
	buffer := &managedReadBuffer{header: make(http.Header)}
	c.SetResponse(echo.NewResponse(buffer, c.Echo()))
	err := handler(c)
	c.SetResponse(original)
	if err != nil {
		return err
	}
	if buffer.err != nil {
		return writeError(c, http.StatusRequestEntityTooLarge, "managed_document.read_limit", "managed document response is too large", nil)
	}
	current, ok := boundRequestSpace(c).(space.CurrentReaderAuthority)
	if !ok {
		return writeError(c, http.StatusNotImplemented, "auth.binding_unsupported", "current reader unavailable", nil)
	}
	if err := current.CheckCurrentReader(c.Request().Context()); err != nil {
		return sdkOpError(c, err, nil)
	}
	if legacyProjection {
		if response, done := requireLegacyManagedEditor(c); done {
			return response
		}
	}
	for name, values := range buffer.header {
		original.Header()[name] = append([]string(nil), values...)
	}
	if buffer.status == 0 {
		buffer.status = http.StatusOK
	}
	return c.Blob(buffer.status, buffer.header.Get(echo.HeaderContentType), buffer.body.Bytes())
}
