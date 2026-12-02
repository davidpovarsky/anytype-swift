package managedsource

import (
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
)

// StructuralEnvelopeType names only the ORIGINAL signed native control/group
// headers. It is not a generic CRDT dataset allowlist or a plaintext-write flag.
func StructuralEnvelopeType(dataType string) bool {
	return dataType == migrationintent.StructuralActivationDataset ||
		dataType == structural.EditorEpochNativeDataType ||
		dataType == structural.EditorLifecycleNativeDataType ||
		dataType == structural.TorahQuoteNativeDataType
}

// AllowedEnvelopeType is envelope admission only. Object must still invoke the
// canonical typed payload inspector and the complete source/bootstrap/linkage
// proof. Ordinary source CRDT payloads keep AllowedDataset unchanged.
func AllowedEnvelopeType(dataType string) bool {
	return AllowedDataset(dataType) || StructuralEnvelopeType(dataType)
}
