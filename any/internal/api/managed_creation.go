package api

// ManagedDocumentCreationRequest is the explicit v2 native creation contract.
// The SDK computes the account/Space-bound fingerprint; caller hashes, root
// IDs, signed bytes, admission modes and arbitrary metadata are not accepted.
type ManagedDocumentCreationRequest struct {
	ManagedPlaintext bool   `json:"managedPlaintext"`
	LogicalID        string `json:"logicalId"`
	Title            string `json:"title"`
	InitialParagraph string `json:"initialParagraph"`
}
