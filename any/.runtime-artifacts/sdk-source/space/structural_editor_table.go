package space

import (
	"context"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

const StructuralEditorCompleteTableContract = "pinkha-complete-table-source-v1"

type StructuralEditorTableOperation = structural.CompleteTableOperation
type StructuralEditorTableSourceValidator = structural.TableSourceValidator

type StructuralEditorTableCapture struct {
	Contract                 string
	ObjectID                 string
	EpochCID                 string
	OperationID              string
	ExpectedProjectionSHA256 string
	ExpectedNativeParents    []string
	Operation                StructuralEditorTableOperation
}

type StructuralEditorTableInput struct {
	Contract  string
	Operation StructuralEditorTableOperation
	Input     StructuralEditorGroupInput
}

type StructuralEditorTableProposal struct {
	Contract                           string
	Request                            StructuralEditorTableCapture
	Input                              StructuralEditorTableInput
	FocusID                            string
	CurrentStoreWriterCheckedAtCapture bool
	CurrentWriterLeaseGranted          bool
}

type StructuralEditorTableResult struct {
	Contract string
	Record   *StructuralEditorGroupReceipt
}

// The non-wire validator must be the host's compiled original ANY classifier.
// Stored exact replay never calls it or reconstructs against a newer snapshot.
type StructuralEditorCompleteTableService interface {
	CaptureStructuralEditorTable(context.Context, StructuralEditorTableCapture, StructuralEditorTableSourceValidator) (*StructuralEditorTableProposal, error)
	PrepareStructuralEditorTable(context.Context, StructuralEditorTableInput, StructuralEditorTableSourceValidator) (*StructuralEditorTableResult, error)
	CommitStructuralEditorTable(context.Context, StructuralEditorTableInput, StructuralEditorTableSourceValidator) (*StructuralEditorTableResult, error)
	StructuralEditorTableStatus(context.Context, StructuralEditorTableInput, StructuralEditorTableSourceValidator) (*StructuralEditorTableResult, error)
}
