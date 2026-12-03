package space

import "context"

const StructuralRelationValueContract = "pinkha-structural-relation-value-v1"

// This is the existing application descriptor validator, compiled in process.
// The native Store resolves the complete current definition while holding its
// original ordered locks. No JSON field supplies a definition or authority.
type StructuralRelationValueValidator func(definition PropertyDef, values []string) error

type StructuralRelationValueOperation struct {
	Kind       string
	OwnerID    string
	PropertyID string
	Values     []string
}

type StructuralRelationValueCapture struct {
	Contract                 string
	ObjectID                 string
	EpochCID                 string
	OperationID              string
	ExpectedProjectionSHA256 string
	ExpectedNativeParents    []string
	Operation                StructuralRelationValueOperation
}

// These bytes are comparison DATA. The native reader and original definition
// locks remain authoritative. ValueCanonical is null exactly when absent.
type StructuralRelationValueComparison struct {
	ObjectRowSHA256         string
	OwnerKind               string
	DefinitionCanonicalJSON []byte
	DefinitionSHA256        string
	DefinitionHeads         map[string][]string
	ValuePresent            bool
	ValueCanonical          []byte
}

type StructuralRelationValueInput struct {
	Contract                 string
	Binding                  StructuralEditorBinding
	EpochCID                 string
	SeedActivationCID        string
	ExpectedSeedSHA256       string
	ExpectedProjectionSHA256 string
	ExpectedNativeParents    []string
	Operation                StructuralRelationValueOperation
	Comparison               StructuralRelationValueComparison
}

type StructuralRelationValueProposal struct {
	Contract                           string
	Request                            StructuralRelationValueCapture
	Input                              StructuralRelationValueInput
	CurrentStoreWriterCheckedAtCapture bool
	CurrentWriterLeaseGranted          bool
}

type StructuralRelationValueResult struct {
	Contract string
	Record   *StructuralEditorGroupReceipt
}

type StructuralRelationValueService interface {
	CaptureStructuralRelationValue(context.Context, StructuralRelationValueCapture, StructuralRelationValueValidator) (*StructuralRelationValueProposal, error)
	PrepareStructuralRelationValue(context.Context, StructuralRelationValueInput, StructuralRelationValueValidator) (*StructuralRelationValueResult, error)
	CommitStructuralRelationValue(context.Context, StructuralRelationValueInput, StructuralRelationValueValidator) (*StructuralRelationValueResult, error)
	StructuralRelationValueStatus(context.Context, StructuralRelationValueInput, StructuralRelationValueValidator) (*StructuralRelationValueResult, error)
}
