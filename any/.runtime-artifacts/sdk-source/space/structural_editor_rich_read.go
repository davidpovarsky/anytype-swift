package space

import (
	"context"
	"encoding/json"
)

// An opt-in typed observation of the original complete read. Neither contract
// changes the old paragraph-style projection or grants mutation authority.
const StructuralEditorCompleteRichReadContract = "pinkha-structural-editor-complete-rich-read-v1"
const StructuralEditorRichStyleContract = "pinkha-structural-rich-style-v1"

type StructuralEditorRichReadRequest struct {
	Contract string
	ObjectID string
	EpochCID string
}

type StructuralEditorRichBlockStyle struct {
	BlockID       string
	Type          string
	ContentSHA256 string
	Supported     bool
	// Supported absent style is {}. Unsupported whole style is null; native
	// never presents a known subset while hiding unknown fields.
	Style json.RawMessage
}

type StructuralEditorRichRead struct {
	Contract      string
	StyleContract string
	Window        *TorahQuoteAssociationRead
	// One row per Window.Editor.Blocks, in the same order; empty is [], not null.
	Styles []StructuralEditorRichBlockStyle
}

// This distinct optional interface leaves every original read and mutation
// interface unchanged. Availability is not Apple/UI/runtime qualification.
type StructuralEditorCompleteRichReadService interface {
	ReadStructuralEditorRich(context.Context, StructuralEditorRichReadRequest) (*StructuralEditorRichRead, error)
}
