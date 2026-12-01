package api

// Prepared definitions preserve ordinary Any type/property validation and use
// a separate crash-idempotent SDK contract. Exactly one seed must be present.
type MigrationDefinitionSpec struct {
	Kind          string                    `json:"kind"`
	OwnerObjectID string                    `json:"ownerObjectId,omitempty"`
	Type          *TypesCreateRequest       `json:"type,omitempty"`
	Collection    *CollectionsCreateRequest `json:"collection,omitempty"`
	Property      *AddPropertyRequest       `json:"property,omitempty"`
	Part          *PartDraftRequest         `json:"part,omitempty"`
}
