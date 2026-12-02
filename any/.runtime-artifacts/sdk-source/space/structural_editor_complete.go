package space

import "context"

// Complete-window admission is a caller-selected protocol, not a writer lease
// or a new replicated payload. Its candidate is the unchanged original v2 Group;
// its current source includes the complete quote-aware native window.
const StructuralEditorCompleteWindowContract = "pinkha-structural-editor-complete-window-v1"

type StructuralEditorCompleteCapture struct {
	Contract                        string
	ObjectID, EpochCID, OperationID string
	RowIDs                          []string
}

type StructuralEditorCompletePreparationSource struct {
	Contract                           string
	Binding                            StructuralEditorBinding
	Window                             *TorahQuoteAssociationRead
	Guards                             []StructuralEditorGuard
	GuardLogicalBytes                  int
	CurrentStoreWriterCheckedAtCapture bool
	CurrentWriterLeaseGranted          bool
}

// The original v2 input is owned as one immutable request. The outer contract
// selects the separate journal format; neither route may adopt the other's
// first reservation. Status accepts this same input and never recaptures it.
type StructuralEditorCompleteGroupInput struct {
	Contract string
	Input    StructuralEditorGroupInput
}

// A small original signed-record observation, separate from the complete
// current read. Record.Grammar remains v2. This outer contract identifies the
// complete-window admission and supplies no remote or global ACK claim.
type StructuralEditorCompleteGroupReceipt struct {
	Contract string
	Record   *StructuralEditorGroupReceipt
}

type StructuralEditorCompleteService interface {
	CaptureStructuralEditorCompletePreparation(context.Context, StructuralEditorCompleteCapture) (*StructuralEditorCompletePreparationSource, error)
	PrepareStructuralEditorCompleteGroup(context.Context, StructuralEditorCompleteGroupInput) (*StructuralEditorCompleteGroupReceipt, error)
	CommitStructuralEditorCompleteGroup(context.Context, StructuralEditorCompleteGroupInput) (*StructuralEditorCompleteGroupReceipt, error)
	StructuralEditorCompleteGroupStatus(context.Context, StructuralEditorCompleteGroupInput) (*StructuralEditorCompleteGroupReceipt, error)
}
