package space

import (
	"context"
	"errors"
	"github.com/anyproto/any-sync-sdk/internal/managedintent"
)

var ErrManagedCreationUnavailable = errors.New("space: native managed creation v2 unavailable")

type ManagedDocumentCreateInput struct {
	LogicalID        string `json:"logicalId"`
	Title            string `json:"title"`
	InitialParagraph string `json:"initialParagraph"`
}
type ManagedDocumentCreation struct {
	Contract         string `json:"contract"`
	LogicalID        string `json:"logicalId"`
	Fingerprint      string `json:"fingerprint,omitempty"`
	ObjectID         string `json:"objectId,omitempty"`
	FirstParagraphID string `json:"firstParagraphId,omitempty"`
	State            string `json:"state"`
}
type ManagedDocumentIdentity struct {
	Contract    string `json:"contract"`
	LogicalID   string `json:"logicalId"`
	Fingerprint string `json:"fingerprint"`
	ObjectID    string `json:"objectId"`
}
type managedDocumentCreationService interface {
	CreateManagedDocument(context.Context, ManagedDocumentCreateInput) (ManagedDocumentCreation, error)
	ResumeManagedDocument(context.Context, ManagedDocumentCreateInput) (ManagedDocumentCreation, error)
	ManagedDocumentCreationStatus(context.Context, string) (ManagedDocumentCreation, error)
	ManagedDocumentIdentity(context.Context, string) (ManagedDocumentIdentity, error)
}

// CreateManagedDocument is a separate, account/Space-local write-ahead creation
// contract. Same-ID retries reconcile exact native history; obsolete preparation
// refuses. This is not cross-device global uniqueness or an automatic retry API.
func CreateManagedDocument(ctx context.Context, sp Space, input ManagedDocumentCreateInput) (ManagedDocumentCreation, error) {
	if sp == nil {
		return ManagedDocumentCreation{}, ErrManagedCreationUnavailable
	}
	service, ok := sp.Objects().(managedDocumentCreationService)
	if !ok {
		return ManagedDocumentCreation{}, ErrManagedCreationUnavailable
	}
	return service.CreateManagedDocument(ctx, input)
}

// Status never reserves an intent or appends a native change. "absent" describes
// only this native database; it is not proof no other device submitted the UUID.
func ManagedDocumentCreationStatus(ctx context.Context, sp Space, id string) (ManagedDocumentCreation, error) {
	if sp == nil {
		return ManagedDocumentCreation{}, ErrManagedCreationUnavailable
	}
	service, ok := sp.Objects().(managedDocumentCreationService)
	if !ok {
		return ManagedDocumentCreation{}, ErrManagedCreationUnavailable
	}
	return service.ManagedDocumentCreationStatus(ctx, id)
}
func ReadManagedDocumentIdentity(ctx context.Context, sp Space, id string) (ManagedDocumentIdentity, error) {
	if sp == nil {
		return ManagedDocumentIdentity{}, ErrManagedCreationUnavailable
	}
	service, ok := sp.Objects().(managedDocumentCreationService)
	if !ok {
		return ManagedDocumentIdentity{}, ErrManagedCreationUnavailable
	}
	return service.ManagedDocumentIdentity(ctx, id)
}

var (
	ErrManagedCreationInvalid   = managedintent.ErrInvalid
	ErrManagedCreationCollision = managedintent.ErrCollision
	ErrManagedCreationObsolete  = managedintent.ErrObsolete
	ErrManagedCreationCorrupt   = managedintent.ErrCorrupt
)

var ErrManagedLogicalIdentityAbsent = managedintent.ErrNoIdentity

// ResumeManagedDocument requires an existing native reservation under the same
// creation lock. Absence can never allocate another root, even after a preceding
// status GET; all input and exact-envelope fences remain authoritative.
func ResumeManagedDocument(ctx context.Context, sp Space, input ManagedDocumentCreateInput) (ManagedDocumentCreation, error) {
	if sp == nil {
		return ManagedDocumentCreation{}, ErrManagedCreationUnavailable
	}
	service, ok := sp.Objects().(managedDocumentCreationService)
	if !ok {
		return ManagedDocumentCreation{}, ErrManagedCreationUnavailable
	}
	return service.ResumeManagedDocument(ctx, input)
}

var ErrManagedCreationIntentAbsent = managedintent.ErrNotFound
