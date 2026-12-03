package space

import (
	"context"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

// Additive source availability, not runtime qualification or activation.
const StructuralEditorCompleteRichContract = "pinkha-structural-editor-complete-rich-v1"

type StructuralEditorRichOperation = structural.CompleteRichOperation
type StructuralEditorRichInline = structural.CompleteRichInline
type StructuralEditorRichStyle = structural.CompleteRichStyle
type StructuralEditorRichInsert = structural.CompleteRichInsert
type StructuralEditorRichMove = structural.CompleteRichMove
type StructuralEditorRichRemove = structural.CompleteRichRemove

type StructuralEditorRichCapture struct {
	Contract                 string
	ObjectID                 string
	EpochCID                 string
	OperationID              string
	ExpectedProjectionSHA256 string
	ExpectedNativeParents    []string
	Operation                StructuralEditorRichOperation
}

type StructuralEditorRichGroupInput struct {
	Contract  string
	Operation StructuralEditorRichOperation
	Input     StructuralEditorGroupInput
}

type StructuralEditorRichProposal struct {
	Contract                           string
	Request                            StructuralEditorRichCapture
	Input                              StructuralEditorRichGroupInput
	FocusID                            string
	FocusBirth                         *int
	CurrentStoreWriterCheckedAtCapture bool
	CurrentWriterLeaseGranted          bool
}

type StructuralEditorRichGroupReceipt struct {
	Contract string
	Record   *StructuralEditorGroupReceipt
}

type StructuralEditorCompleteRichService interface {
	CaptureStructuralEditorRich(context.Context, StructuralEditorRichCapture) (*StructuralEditorRichProposal, error)
	PrepareStructuralEditorRichGroup(context.Context, StructuralEditorRichGroupInput) (*StructuralEditorRichGroupReceipt, error)
	CommitStructuralEditorRichGroup(context.Context, StructuralEditorRichGroupInput) (*StructuralEditorRichGroupReceipt, error)
	StructuralEditorRichGroupStatus(context.Context, StructuralEditorRichGroupInput) (*StructuralEditorRichGroupReceipt, error)
}
