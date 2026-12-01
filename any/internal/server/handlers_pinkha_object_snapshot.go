package server

import (
	"net/http"
	"time"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/anyproto/any/internal/pinkha/claims"
	"github.com/labstack/echo/v4"
)

func (d *deps) pinkhaObjectClaimsSnapshot(c echo.Context) error {
	sp, response, done := d.resolveSpace(c)
	if done {
		return response
	}
	limit, err := pinkhaLimit(c, claims.MaxSnapshotRecords, claims.MaxSnapshotRecords)
	if err != nil {
		return pinkhaReadError(c, err, sp.Id())
	}
	root, err := pinkhaRoot(c, sp)
	if err != nil {
		return pinkhaReadError(c, err, sp.Id())
	}
	snapshot, err := claims.ReadObjectSnapshot(c.Request().Context(), sp, root, c.Param("objectId"), limit, "")
	if err != nil {
		return pinkhaReadError(c, err, sp.Id())
	}
	return c.JSON(http.StatusOK, snapshot)
}

// This distinct stream never labels a scoped closure as a complete workspace.
// Both carrier changes and target/editor changes invalidate the generation.
// Subscription precedes the initial fenced snapshot; heartbeat also rechecks
// current authority and deletion even when no native notification arrives.
func (d *deps) pinkhaObjectClaimsWatch(c echo.Context) error {
	sp, response, done := d.resolveSpace(c)
	if done {
		return response
	}
	limit, err := pinkhaLimit(c, claims.MaxSnapshotRecords, claims.MaxSnapshotRecords)
	if err != nil {
		return pinkhaReadError(c, err, sp.Id())
	}
	root, err := pinkhaRoot(c, sp)
	if err != nil {
		return pinkhaReadError(c, err, sp.Id())
	}
	objectID := c.Param("objectId")
	ctx, cancelContext := mergeCtx(c.Request().Context(), d.shutdownCtx)
	defer cancelContext()
	dirty := make(chan struct{}, 1)
	cancel := sp.Changes().Subscribe(func(ch space.ObjectChange) {
		if ch.ObjectId == root || ch.ObjectId == objectID {
			select {
			case dirty <- struct{}{}:
			default:
			}
		}
	})
	defer cancel()
	initial, err := claims.ReadObjectSnapshot(ctx, sp, root, objectID, limit, "")
	if err != nil {
		return pinkhaReadError(c, err, sp.Id())
	}
	w := c.Response()
	w.Header().Set(echo.HeaderContentType, "text/event-stream")
	w.Header().Set(echo.HeaderCacheControl, "no-cache")
	w.Header().Set("X-Accel-Buffering", "no")
	w.WriteHeader(http.StatusOK)
	emit := func(snapshot *claims.ObjectSnapshot) error {
		if err := writeSSEEvent(w, "snapshot", snapshot.Readiness.Generation, snapshot); err != nil {
			return err
		}
		flush(w)
		return nil
	}
	if err := emit(initial); err != nil {
		return err
	}
	generation := initial.Readiness.Generation
	heartbeat := time.NewTicker(time.Second)
	defer heartbeat.Stop()
	for {
		select {
		case <-ctx.Done():
			return nil
		case <-dirty:
		case <-heartbeat.C:
		}
		snapshot, err := claims.ReadObjectSnapshot(ctx, sp, root, objectID, limit, generation)
		if err != nil {
			_ = writeSSEEvent(w, "error", "", map[string]any{"code": "pinkha.snapshot_unavailable", "scope": claims.ObjectSnapshotScope, "targetObjectId": objectID, "complete": false})
			flush(w)
			return nil
		}
		if snapshot == nil {
			if _, err := w.Write([]byte(": authority rechecked\n\n")); err != nil {
				return err
			}
			flush(w)
			continue
		}
		if err := emit(snapshot); err != nil {
			return err
		}
		generation = snapshot.Readiness.Generation
	}
}
