package space

const ManagedDocumentEditorModeContract = "unified-managed-document-editor-mode-v1"
const ManagedDocumentEditorModeLegacy = "legacy"
const ManagedDocumentEditorModeStructuralRequired = "structural-required"

// ManagedDocumentEditorModeObservation is DATA about the original signed
// native frontier, not a lease, write authorization, current editor projection
// or operation acknowledgement. A structural-required observation only means
// ordinary legacy row editing must refuse; the original structural service
// must independently verify the complete typed epoch and projection.
//
// Identity admission stays separate: creation-v2 uses its original signed
// creation identity; source-v1 additionally requires its original complete
// signed bootstrap and actual native account/network/Space binding.
type ManagedDocumentEditorModeObservation struct {
	Contract                          string   `json:"contract"`
	SpaceID                           string   `json:"spaceId"`
	ObjectID                          string   `json:"objectId"`
	Mode                              string   `json:"mode"`
	NativeFrontier                    []string `json:"nativeFrontier"`
	HasStructuralControls             bool     `json:"hasStructuralControls"`
	CurrentReaderCheckedAtObservation bool     `json:"currentReaderCheckedAtObservation"`
}
