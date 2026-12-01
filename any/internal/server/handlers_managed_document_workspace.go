package server

import (
	"errors"
	"net/http"
	"strings"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/labstack/echo/v4"
)

type managedWorkspaceQueryRequest struct {
	AfterID string `json:"afterId,omitempty"`
	Limit   int    `json:"limit"`
}

type managedWorkspaceDocument struct {
	ObjectID string `json:"objectId"`
	Title    string `json:"title"`
}

type managedWorkspacePage struct {
	Documents   []managedWorkspaceDocument `json:"documents"`
	NextAfterID *string                    `json:"nextAfterId"`
}

func managedWorkspaceID(id string) bool {
	if id == "" || id == "." || id == ".." || len(id) > 1024 || strings.ContainsAny(id, "/\\?#%") {
		return false
	}
	for i := range id {
		if id[i] < 0x21 || id[i] > 0x7e {
			return false
		}
	}
	return true
}

// The cursor is the last SCANNED native object ID, not the last displayed row.
// Each call scans a bounded keyset window, then classifies immutable roots. This
// permits empty intermediate pages without returning ordinary title/body rows.
// The continuation can contain an ordinary root ID in the authorized Space.
// It is a live listing, not a cross-request snapshot or an authorization token.
func (d *deps) boundManagedWorkspaceQuery(c echo.Context) error {
	req, ok := bindBodyStrict[managedWorkspaceQueryRequest](c, "")
	if !ok {
		return nil
	}
	if req.Limit < 1 || req.Limit > 100 || (req.AfterID != "" && !managedWorkspaceID(req.AfterID)) {
		return writeError(c, http.StatusBadRequest, "managed_document.invalid_page", "a bounded managed document page is required", nil)
	}
	return d.managedBoundRead(c, false, func(c echo.Context) error {
		sp, response, done := d.resolveSpace(c)
		if done {
			return response
		}
		filter := map[string]any{
			"any.type":        "page",
			"any.collections": map[string]any{"$nin": []string{"bin", "template"}},
		}
		if req.AfterID != "" {
			filter["id"] = map[string]any{"$gt": req.AfterID}
		}
		result, err := sp.QueryObjects().Filter(filter).Sort("id").Limit(req.Limit+1).
			Snapshot(c.Request().Context(), space.QueryOpts{})
		if err != nil {
			return sdkOpError(c, err, nil)
		}
		rows := result.Initial
		hasNext := len(rows) > req.Limit
		if hasNext {
			rows = rows[:req.Limit]
		}
		out := managedWorkspacePage{Documents: make([]managedWorkspaceDocument, 0, len(rows))}
		previous := req.AfterID
		for _, row := range rows {
			id := row.GetString("id")
			if !managedWorkspaceID(id) || id <= previous {
				return writeError(c, http.StatusInternalServerError, "managed_document.invalid_record", "native document ordering is invalid", nil)
			}
			previous = id
			managed, err := space.IsManagedPlaintextDocument(c.Request().Context(), sp, id)
			if err != nil {
				// A live page may lose a row while immutable classification loads
				// its tree. Advancing over a deleted row cannot expose its content.
				if errors.Is(err, space.ErrNotFound) || errors.Is(err, space.ErrObjectDeleted) {
					continue
				}
				return sdkOpError(c, err, nil)
			}
			if !managed {
				continue
			}
			title := row.GetString("any", "name")
			if len(title) > 16384 {
				return writeError(c, http.StatusRequestEntityTooLarge, "managed_document.read_limit", "managed document title is too large", nil)
			}
			out.Documents = append(out.Documents, managedWorkspaceDocument{ObjectID: id, Title: title})
		}
		if hasNext {
			out.NextAfterID = &previous
		}
		// managedBoundRead buffers this page and rechecks the captured Space's
		// current signed read authority before any response bytes are released.
		return c.JSON(http.StatusOK, out)
	})
}
