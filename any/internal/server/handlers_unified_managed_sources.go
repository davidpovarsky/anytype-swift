package server

// Explicit bound adapters over the original native source API. No HTTP-owned
// document IDs, content store or journal. Source-v1 is distinct from creation-v2.
import (
	"errors"
	"net/http"
	"time"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/labstack/echo/v4"
)

const managedSourceBoundBase = "/v1/pinkha/bound/spaces/:spaceId/managed-sources"

func managedSourceBindingRoute(path string) bool {
	switch path {
	case managedSourceBoundBase + "/commit", managedSourceBoundBase + "/recover",
		managedSourceBoundBase + "/resolve", managedSourceBoundBase + "/:objectId/identity":
		return true
	default:
		return false
	}
}

func registerUnifiedManagedSourceRoutes(v1 *echo.Group, d *deps) {
	const base = "/pinkha/bound/spaces/:spaceId/managed-sources"
	v1.POST(base+"/commit", d.boundManagedSourceCommit)
	v1.POST(base+"/recover", func(c echo.Context) error {
		return d.managedBoundRead(c, false, d.boundManagedSourceRecover)
	})
	v1.POST(base+"/resolve", func(c echo.Context) error {
		return d.managedBoundRead(c, false, d.boundManagedSourceResolve)
	})
	v1.GET(base+"/:objectId/identity", func(c echo.Context) error {
		return d.managedBoundRead(c, false, d.boundManagedSourceIdentity)
	})
}

type unifiedManagedSourceRequest struct {
	Input                 space.ManagedSourceInput `json:"input"`
	IfStartedAt           string                   `json:"ifStartedAt"`
	ServerReadableConsent bool                     `json:"serverReadableConsent"`
}
type unifiedManagedSourceResolveRequest struct {
	Source space.ManagedSourceKey `json:"source"`
}

func bindUnifiedManagedSourceRequest(c echo.Context) (unifiedManagedSourceRequest, bool) {
	req, ok := bindUnifiedBody[unifiedManagedSourceRequest](c)
	if !ok {
		return req, false
	}
	if !req.ServerReadableConsent || req.IfStartedAt == "" || len(req.IfStartedAt) > 128 {
		_ = writeError(c, http.StatusBadRequest, "managed_source.explicit_intent_required",
			"the original intent, native run capture and explicit server-readable consent are required", nil)
		return req, false
	}
	if _, err := time.Parse(time.RFC3339Nano, req.IfStartedAt); err != nil {
		_ = writeError(c, http.StatusBadRequest, "managed_source.invalid_run_capture",
			"the original native startedAt capture is required", nil)
		return req, false
	}
	return req, true
}

func managedSourceOperationError(c echo.Context, err error, operationID string, dispatched bool) error {
	status, code, message := http.StatusConflict, "managed_source.unresolved", "native outcome remains unresolved"
	switch {
	case errors.Is(err, space.ErrManagedSourceUnavailable):
		status, code, message = http.StatusNotImplemented, "managed_source.unavailable", "native source binding is unavailable"
	case errors.Is(err, space.ErrManagedSourceCapacity):
		status, code, message = http.StatusRequestEntityTooLarge, "managed_source.capacity",
			"native source proof capacity exceeded; preserve the original intent and earlier receipts"
	case errors.Is(err, space.ErrManagedSourceInvalid):
		status, code, message = http.StatusBadRequest, "managed_source.invalid_intent", "native source intent is invalid"
	case errors.Is(err, space.ErrManagedSourceScope):
		code, message = "managed_source.identity_mismatch", "original source scope or previous native identity differs"
	case errors.Is(err, space.ErrManagedSourceCollision):
		code, message = "managed_source.operation_collision", "operation identity is bound to different immutable input"
	case errors.Is(err, space.ErrManagedSourceConflict):
		code, message = "managed_source.conflict", "native source or projection has conflicting signed history"
	case errors.Is(err, space.ErrManagedSourceUnknown):
		code, message = "managed_source.unresolved", "no complete matching outcome is observable; preserve the original intent"
	case errors.Is(err, space.ErrManagedSourceObsolete):
		code, message = "managed_source.obsolete_intent", "the original prepared envelope is obsolete; do not refresh it silently"
	case errors.Is(err, space.ErrManagedSourceCorrupt):
		code, message = "managed_source.invalid_proof", "the native source identity or signed evidence is invalid"
	default:
		return sdkOpError(c, err, map[string]any{"operationId": operationID, "writeDispatched": dispatched})
	}
	// A refusal after dispatch is not a statement that no stage committed.
	return writeError(c, status, code, message, map[string]any{
		"operationId": operationID, "writeDispatched": dispatched, "originalIntentRequired": true,
	})
}

func (d *deps) boundManagedSourceCommit(c echo.Context) error {
	sp, response, done := d.prepareBoundSpace(c)
	if done {
		return response
	}
	req, ok := bindUnifiedManagedSourceRequest(c)
	if !ok {
		return nil
	}
	// Historical recovery is permitted after restart. The original input/CAS
	// remains immutable and this first call never dispatches another write.
	recovered, err := space.RecoverManagedSource(c.Request().Context(), sp, req.Input)
	if err == nil {
		return finishManagedSourceResult(c, sp, recovered)
	}
	if !errors.Is(err, space.ErrManagedSourceUnknown) {
		return managedSourceOperationError(c, err, req.Input.OperationID, false)
	}
	if req.IfStartedAt != d.startedAt.Format(time.RFC3339Nano) {
		return writeError(c, http.StatusConflict, "managed_source.engine_restarted",
			"recover the original intent; a new write needs explicit current-owner preparation", nil)
	}
	result, err := space.CommitManagedSource(c.Request().Context(), sp, req.Input)
	if err != nil {
		return managedSourceOperationError(c, err, req.Input.OperationID, true)
	}
	return finishManagedSourceResult(c, sp, result)
}

func (d *deps) boundManagedSourceRecover(c echo.Context) error {
	req, ok := bindUnifiedManagedSourceRequest(c)
	if !ok {
		return nil
	}
	sp := boundRequestSpace(c)
	result, err := space.RecoverManagedSource(c.Request().Context(), sp, req.Input)
	if err != nil {
		return managedSourceOperationError(c, err, req.Input.OperationID, false)
	}
	return finishManagedSourceResult(c, sp, result)
}

func (d *deps) boundManagedSourceResolve(c echo.Context) error {
	req, ok := bindUnifiedBody[unifiedManagedSourceResolveRequest](c)
	if !ok {
		return nil
	}
	sp := boundRequestSpace(c)
	result, err := space.ResolveManagedSource(c.Request().Context(), sp, req.Source)
	if err != nil {
		return managedSourceOperationError(c, err, "", false)
	}
	return finishManagedSourceResult(c, sp, result)
}

func (d *deps) boundManagedSourceIdentity(c echo.Context) error {
	id := c.Param("objectId")
	if !managedWorkspaceID(id) {
		return writeError(c, http.StatusBadRequest, "managed_source.invalid_object", "one bounded native object ID is required", nil)
	}
	sp := boundRequestSpace(c)
	result, err := space.InspectManagedSource(c.Request().Context(), sp, id)
	if err != nil {
		return managedSourceOperationError(c, err, "", false)
	}
	if result.Reference.ObjectID != id {
		return writeError(c, http.StatusConflict, "managed_source.identity_mismatch", "native inspection returned another object", nil)
	}
	return finishManagedSourceResult(c, sp, result)
}

func finishManagedSourceResult(c echo.Context, sp space.Space, result space.ManagedSourceResult) error {
	eng := boundRequestEngine(c)
	if eng == nil || sp == nil || result.Identity.Scope.AccountID != eng.account ||
		result.Identity.Scope.NetworkID != eng.networkID || result.Identity.Scope.SpaceID != sp.Id() ||
		result.Reference.LogicalID != result.Identity.LogicalID ||
		result.Reference.ProjectionID != result.Identity.ProjectionID {
		return writeError(c, http.StatusConflict, "managed_source.identity_mismatch",
			"native source identity differs from the captured account, network or Space", nil)
	}
	reader, ok := sp.(space.CurrentReaderAuthority)
	if !ok {
		return writeError(c, http.StatusNotImplemented, "auth.binding_unsupported", "current reader unavailable", nil)
	}
	if err := reader.CheckCurrentReader(c.Request().Context()); err != nil {
		return sdkOpError(c, err, nil)
	}
	// The native result separately labels signed commits and local adoption.
	// The adapter does not promote either proof to a remote/global ACK.
	return c.JSON(http.StatusOK, result)
}
