package space

import (
	"context"
	"errors"
)

// This optional candidate surface manages only an activation RECORD in one
// actual SDK object. It does not enable structural editing, a new projection,
// generic read certification or HTTP routes. Old ObjectService is unchanged.
// A runtime which does not implement this interface cannot supply this record
// service; callers must refuse it rather than synthesize an empty success.
const StructuralActivationRecordServiceContract = "pinkha-structural-record-service-v1"

var (
	ErrStructuralActivationProtocol = errors.New("space: unsupported structural activation record contract")
	ErrStructuralActivationUnavailable = errors.New("space: structural activation native owner is unavailable")
)

// Binding is immutable comparison data, never a native authority token. StoreID
// identifies the real projection/journal generation; it is not a global wire ID.
type StructuralActivationBinding struct {
	StoreID string `json:"storeId"`
	AccountID string `json:"accountId"`
	SpaceID string `json:"spaceId"`
	ObjectID string `json:"objectId"`
	OperationID string `json:"operationId"`
}

type StructuralActivationCapture struct {
	Contract string `json:"contract"`
	ObjectID string `json:"objectId"`
	OperationID string `json:"operationId"`
}

// Source is a reviewed-seed comparison. It contains no caller-provided native
// envelope, Object, journal, account key or replacement checkpoint. Preparing
// and committing recapture the actual signed history and native projection.
type StructuralActivationSource struct {
	Contract string `json:"contract"`
	Binding StructuralActivationBinding `json:"binding"`
	SeedSHA256 string `json:"seedSHA256"`
	NativeParents []string `json:"nativeParents"`
	CurrentWriterCheckedAtCapture bool `json:"currentWriterCheckedAtCapture"`
	ProjectionQualified bool `json:"projectionQualified"`
}

type StructuralActivationInput struct {
	Contract string `json:"contract"`
	Binding StructuralActivationBinding `json:"binding"`
	ExpectedSeedSHA256 string `json:"expectedSeedSHA256"`
}

type StructuralActivationStatusRequest struct {
	Contract string `json:"contract"`
	Binding StructuralActivationBinding `json:"binding"`
}

// Receipt reports prepared, obsolete, outcome-pending or
// stored-awaiting-projection. ProjectionQualified is always false for this
// service. Record presence cannot be used as a current editor projection,
// structural-operation admission or a retained current-writer lease.
// A nonnil receipt with an error retains an uncertain/observed native effect;
// the caller must reconcile the same binding instead of allocating a new one.
type StructuralActivationReceipt struct {
	Contract string `json:"contract"`
	Binding StructuralActivationBinding `json:"binding"`
	SeedSHA256 string `json:"seedSHA256"`
	ChangeID string `json:"changeId"`
	RawSHA256 string `json:"rawSHA256"`
	PayloadSHA256 string `json:"payloadSHA256"`
	NativeParents []string `json:"nativeParents"`
	State string `json:"state"`
	NativeRecordObserved bool `json:"nativeRecordObserved"`
	CurrentWriterCheckedAtAdmission bool `json:"currentWriterCheckedAtAdmission"`
	ProjectionQualified bool `json:"projectionQualified"`
}

type StructuralActivationRecordService interface {
	CaptureStructuralActivation(ctx context.Context, request StructuralActivationCapture) (*StructuralActivationSource, error)
	PrepareStructuralActivation(ctx context.Context, input StructuralActivationInput) (*StructuralActivationReceipt, error)
	CommitStructuralActivation(ctx context.Context, input StructuralActivationInput) (*StructuralActivationReceipt, error)
	StructuralActivationStatus(ctx context.Context, request StructuralActivationStatusRequest) (*StructuralActivationReceipt, error)
}
