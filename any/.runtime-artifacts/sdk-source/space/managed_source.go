package space

import (
	"context"
	"errors"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
)

type ManagedSourceKey = managedsource.Key
type ManagedSourceInput = managedsource.Input
type ManagedSourceReference = managedsource.Reference
type ManagedSourceIdentity = managedsource.Identity

type ManagedSourceResult struct {
	Contract         string                  `json:"contract"`
	Identity         ManagedSourceIdentity   `json:"identity"`
	Reference        ManagedSourceReference  `json:"reference"`
	OperationID      string                  `json:"operationId"`
	PayloadHash      string                  `json:"payloadHash"`
	SourceHash       string                  `json:"sourceHash"`
	Fingerprint      string                  `json:"fingerprint"`
	State            string                  `json:"state"`
	ChangeID         string                  `json:"changeId,omitempty"`
	Replayed         bool                    `json:"replayed"`
	Acknowledgement  string                  `json:"acknowledgement,omitempty"`
	EvidenceChangeID string                  `json:"evidenceChangeId,omitempty"`
	CurrentReference *ManagedSourceReference `json:"currentReference,omitempty"`
	CurrentState     string                  `json:"currentState"`
}

type managedSourceService interface {
	CommitManagedSource(context.Context, ManagedSourceInput, bool) (ManagedSourceResult, error)
	ResolveManagedSource(context.Context, ManagedSourceKey) (ManagedSourceResult, error)
	InspectManagedSource(context.Context, string) (ManagedSourceResult, error)
}

var ErrManagedSourceUnavailable = errors.New("space: native managed source binding unavailable")
var (
	ErrManagedSourceCapacity        = managedsource.ErrCapacity
	ErrManagedSourceHistoryCapacity = managedsource.ErrHistoryCapacity
	ErrManagedSourceReadCapacity    = managedsource.ErrReadCapacity
	ErrManagedSourceNotDocument     = managedsource.ErrNotDocument
	ErrManagedSourceInvalid         = managedsource.ErrInvalid
	ErrManagedSourceScope           = managedsource.ErrScope
	ErrManagedSourceCollision       = managedsource.ErrCollision
	ErrManagedSourceConflict        = managedsource.ErrConflict
	ErrManagedSourceUnknown         = managedsource.ErrUnknown
	ErrManagedSourceCorrupt         = managedsource.ErrCorrupt
	ErrManagedSourceObsolete        = managedsource.ErrObsolete
)

// CommitManagedSource requires explicit consent to server-readable content at the host.
func CommitManagedSource(ctx context.Context, sp Space, input ManagedSourceInput) (ManagedSourceResult, error) {
	if sp == nil {
		return ManagedSourceResult{}, ErrManagedSourceUnavailable
	}
	service, ok := sp.Objects().(managedSourceService)
	if !ok {
		return ManagedSourceResult{}, ErrManagedSourceUnavailable
	}
	return service.CommitManagedSource(ctx, input, false)
}

// RecoverManagedSource is read-only: absence never authorizes another dispatch.
func RecoverManagedSource(ctx context.Context, sp Space, input ManagedSourceInput) (ManagedSourceResult, error) {
	if sp == nil {
		return ManagedSourceResult{}, ErrManagedSourceUnavailable
	}
	service, ok := sp.Objects().(managedSourceService)
	if !ok {
		return ManagedSourceResult{}, ErrManagedSourceUnavailable
	}
	return service.CommitManagedSource(ctx, input, true)
}
func ResolveManagedSource(ctx context.Context, sp Space, key ManagedSourceKey) (ManagedSourceResult, error) {
	if sp == nil {
		return ManagedSourceResult{}, ErrManagedSourceUnavailable
	}
	service, ok := sp.Objects().(managedSourceService)
	if !ok {
		return ManagedSourceResult{}, ErrManagedSourceUnavailable
	}
	return service.ResolveManagedSource(ctx, key)
}

// InspectManagedSource verifies this separate class against the loaded native
// account/network/Space and its original signed bootstrap. Root JSON alone is not proof.
func InspectManagedSource(ctx context.Context, sp Space, objectID string) (ManagedSourceResult, error) {
	if sp == nil {
		return ManagedSourceResult{}, ErrManagedSourceUnavailable
	}
	service, ok := sp.Objects().(managedSourceService)
	if !ok {
		return ManagedSourceResult{}, ErrManagedSourceUnavailable
	}
	return service.InspectManagedSource(ctx, objectID)
}
