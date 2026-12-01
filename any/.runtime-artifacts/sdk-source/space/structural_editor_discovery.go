package space

import "context"

const StructuralEditorDiscoveryContract = "pinkha-structural-editor-discovery-v1"

type StructuralEditorDiscoveryRequest struct {
	Contract string
	ObjectID string
}

// Absence is an observation of a complete signed history, never an empty
// successful structural Read. Binding contains the actual local Store and
// account provenance, but no operation and no continuing writer lease.
type StructuralEditorDiscovery struct {
	Contract string
	Binding StructuralActivationBinding
	EpochAbsent bool
	HistorySHA256 string
	NativeFrontier []string
	Read *StructuralEditorRead
	CurrentSignedFrontierVerified bool
	CurrentStoreWriterCheckedAtCapture bool
	CurrentWriterLeaseGranted bool
}

// This separate optional extension does not alter the existing service method
// set. A cold client obtains the sole actual signed epoch, never a local _ver.
type StructuralEditorDiscoveryService interface {
	DiscoverStructuralEditor(ctx context.Context, request StructuralEditorDiscoveryRequest) (*StructuralEditorDiscovery,error)
}
