package object

import (
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
)

// Controls retain the original typed structural codec bounds. All ordinary
// source/asset payloads use the single original source grammar implementation.
func managedSourcePayloadCharge(raw []byte, dataset string) (int, error) {
	if managedsource.StructuralEnvelopeType(dataset) {
		return managedSourceStructuralCharge(raw, dataset)
	}
	return managedsource.PayloadCharge(raw, dataset)
}

func decodeManagedSourcePayload(raw []byte, dataset string) (crdt.Change, int, error) {
	return managedsource.DecodePayload(raw, dataset)
}

// Bound the original native codec before its compressed-buffer allocation.
func ValidateManagedSourcePayload(raw []byte, dataset string) error {
	_, _, err := decodeManagedSourcePayload(raw, dataset)
	return err
}
