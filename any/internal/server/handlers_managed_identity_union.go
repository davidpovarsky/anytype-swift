package server

// This union is admitted only on the original captured-engine HTTP route.
// Creation-v2 retains its original verifier; source-v1 requires its separate
// signed bootstrap proof and the same actual account/network/Space authority.
import (
	"errors"

	"github.com/anyproto/any-sync-sdk/space"
	"github.com/labstack/echo/v4"
)

func verifiedBoundManagedDocument(c echo.Context, sp space.Space, id string) (bool, *space.ManagedSourceResult, error) {
	eng := boundRequestEngine(c)
	if eng == nil || sp == nil || sp != boundRequestSpace(c) {
		return false, nil, space.ErrManagedSourceScope
	}
	oldClass, err := space.IsManagedPlaintextDocument(c.Request().Context(), sp, id)
	if err != nil || oldClass {
		return oldClass, nil, err
	}
	source, err := space.InspectManagedSource(c.Request().Context(), sp, id)
	if errors.Is(err, space.ErrManagedSourceNotDocument) {
		return false, nil, nil
	}
	if err != nil {
		return false, nil, err
	}
	scope := source.Identity.Scope
	if source.Identity.Validate() != nil || source.Contract != source.Identity.Contract ||
		scope.AccountID != eng.account || scope.NetworkID != eng.networkID || scope.SpaceID != sp.Id() ||
		source.Reference.ObjectID != id || source.Reference.LogicalID != source.Identity.LogicalID ||
		source.Reference.ProjectionID != source.Identity.ProjectionID || source.Reference.Revision == "" ||
		source.State != "inspected" || source.EvidenceChangeID == "" ||
		source.ChangeID != "" || source.Acknowledgement != "" || source.OperationID != "" {
		return false, nil, space.ErrManagedSourceCorrupt
	}
	return true, &source, nil
}

func readBoundManagedIdentity(c echo.Context, sp space.Space, id string) (string, any, error) {
	managed, source, err := verifiedBoundManagedDocument(c, sp, id)
	if err != nil {
		return "", nil, err
	}
	if !managed {
		return "", nil, space.ErrManagedLogicalIdentityAbsent
	}
	if source != nil {
		return source.Identity.LogicalID, *source, nil
	}
	identity, err := space.ReadManagedDocumentIdentity(c.Request().Context(), sp, id)
	if err != nil {
		return "", nil, err
	}
	if identity.ObjectID != id {
		return "", nil, space.ErrManagedCreationCorrupt
	}
	return identity.LogicalID, identity, nil
}

func boundManagedIdentityError(c echo.Context, err error) error {
	if errors.Is(err, space.ErrManagedLogicalIdentityAbsent) || errors.Is(err, space.ErrManagedCreationCorrupt) {
		return managedCreationError(c, err, space.ManagedDocumentCreation{})
	}
	return managedSourceOperationError(c, err, "", false)
}
