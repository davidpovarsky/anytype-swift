package editor

import (
	"context"

	"github.com/anyproto/any-sync-sdk/space"
)

// Request retains the original immutable visible input. Only the explicit
// outer admission differs; there is no implicit fallback to the v2 route.
type StructuralKeyboardCompleteRequest struct {
	Contract string
	Request  StructuralKeyboardRequest
}

type StructuralKeyboardCompleteProposal struct {
	Contract                           string
	Request                            StructuralKeyboardCompleteRequest
	Input                              space.StructuralEditorCompleteGroupInput
	FocusID                            string
	FocusBirth                         *int
	FocusUTF16                         int
	CurrentStoreWriterCheckedAtCapture bool
	CurrentWriterLeaseGranted          bool
}

func CaptureStructuralCompleteKeyboard(ctx context.Context, service space.StructuralEditorCompleteService,
	input StructuralKeyboardCompleteRequest) (*StructuralKeyboardCompleteProposal, error) {
	if service == nil || input.Contract != space.StructuralEditorCompleteWindowContract {
		return nil, structuralKeyboardRefusal("complete-window admission")
	}
	in := input.Request
	rowIDs, err := structuralKeyboardCaptureRows(in)
	if err != nil {
		return nil, err
	}
	captured, err := service.CaptureStructuralEditorCompletePreparation(ctx, space.StructuralEditorCompleteCapture{
		Contract: space.StructuralEditorCompleteWindowContract, ObjectID: in.ObjectID, EpochCID: in.EpochCID,
		OperationID: in.OperationID, RowIDs: rowIDs})
	if err != nil {
		return nil, err
	}
	if captured == nil || captured.Contract != space.StructuralEditorCompleteWindowContract || captured.Window == nil ||
		captured.Window.Contract != space.TorahQuoteInsertionContract || !captured.Window.CompleteOperationClosureVerified ||
		captured.Window.Editor == nil || !captured.CurrentStoreWriterCheckedAtCapture || captured.CurrentWriterLeaseGranted {
		return nil, space.ErrStructuralEditorUnavailable
	}
	read := captured.Window.Editor
	// Paragraph-only structural gestures. The actual native preflight also
	// refuses quote-owned lifecycle/type changes by effect and lineage, even
	// when a caller bypasses this keyboard adapter with a direct Group.
	for _, block := range read.Blocks {
		if block.ID != in.BlockID && block.ID != in.PreviousID {
			continue
		}
		if in.Action == "edit" {
			if block.Type != "paragraph" && block.Type != "quote" {
				return nil, structuralKeyboardRefusal("complete-window text type")
			}
		} else if block.Type != "paragraph" {
			return nil, structuralKeyboardRefusal("complete-window paragraph gesture")
		}
	}
	proposal, err := structuralKeyboardFromRead(in, read, captured.Binding, captured.Guards, space.TorahQuoteEditorGrammar)
	if err != nil {
		return nil, err
	}
	return &StructuralKeyboardCompleteProposal{Contract: space.StructuralEditorCompleteWindowContract, Request: input,
		Input:   space.StructuralEditorCompleteGroupInput{Contract: space.StructuralEditorCompleteWindowContract, Input: proposal.Input},
		FocusID: proposal.FocusID, FocusBirth: proposal.FocusBirth, FocusUTF16: proposal.FocusUTF16,
		CurrentStoreWriterCheckedAtCapture: true, CurrentWriterLeaseGranted: false}, nil
}
