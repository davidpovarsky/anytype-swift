package space

import (
	"context"
	"errors"

	"github.com/anyproto/any-sync-sdk/internal/structural"
)

type StructuralEditorInverseKind = structural.Kind

var ErrStructuralEditorInverseUnavailable = errors.New("space: retained structural editor inverse unavailable")

// Only Undo and Redo are accepted. TargetChangeID is the actual signed native
// group to invert, not a mutable row ID, local apply counter or caller receipt.
type StructuralEditorInverseRequest struct {
	Contract                           string
	ObjectID, EpochCID, TargetChangeID string
	Kind                               StructuralEditorInverseKind
}

type StructuralEditorInversePreparationCapture struct {
	Contract                                        string
	ObjectID, EpochCID, TargetChangeID, OperationID string
	Kind                                            StructuralEditorInverseKind
}

// This is a proposal reconstructed from an applied receipt retained in the
// exact authenticated current window. It is not an eligibility promise:
// subsequent or already-observed edits, an earlier inverse or a permanent
// delete can make the exact proposal refuse at native Prepare/Commit.
type StructuralEditorInverseSource struct {
	Contract                           string
	Read                               *StructuralEditorRead
	TargetChangeID                     string
	Kind                               StructuralEditorInverseKind
	Group                              StructuralEditorGroup
	RetainedAppliedReceiptVerified     bool
	CandidateSemanticsCheckedAtCapture bool
	CurrentWriterLeaseGranted          bool
}

// Input is ready to submit, unchanged, to the existing GROUP Prepare/Commit/
// Status methods. The stable operation ID and actual Store generation remain
// caller-visible for uncertain-reply reconciliation. Capture reserves nothing.
type StructuralEditorInversePreparationSource struct {
	Contract                           string
	Read                               *StructuralEditorRead
	TargetChangeID                     string
	Kind                               StructuralEditorInverseKind
	Input                              StructuralEditorGroupInput
	RetainedAppliedReceiptVerified     bool
	CandidateSemanticsCheckedAtCapture bool
	CurrentStoreWriterCheckedAtCapture bool
	CurrentWriterLeaseGranted          bool
}

// Separate optional extension: the existing StructuralEditorService method
// set is unchanged. Inverse-source readers need no local journal or signer;
// capture for a new write additionally checks the actual current Store owner.
// Cross-checkpoint Undo history and automatic retries are not provided.
type StructuralEditorInverseService interface {
	ReadStructuralEditorInverse(ctx context.Context, request StructuralEditorInverseRequest) (*StructuralEditorInverseSource, error)
	CaptureStructuralEditorInversePreparation(ctx context.Context, request StructuralEditorInversePreparationCapture) (*StructuralEditorInversePreparationSource, error)
}
