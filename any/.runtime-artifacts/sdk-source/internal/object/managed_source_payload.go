package object

import (
	"encoding/binary"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/commitguard"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
	"github.com/klauspost/compress/s2"
)

// This bound belongs only to the separately verified source class. The original
// structural/encrypted history ceiling is unchanged.
func managedSourcePayloadCharge(raw []byte, dataset string) (int, error) {
	if managedsource.StructuralEnvelopeType(dataset) {
		return managedSourceStructuralCharge(raw, dataset)
	}
	if !managedsource.AllowedDataset(dataset) {
		return 0, managedsource.ErrCorrupt
	}
	maximum := 1 << 20
	if dataset == commitguard.ManagedAssetDataset {
		maximum = managedsource.MaxAssetPayloadBytes
	}
	if len(raw) == 0 || len(raw) > maximum {
		return 0, managedsource.ErrCorrupt
	}
	if raw[0] != byte(anyenc.TypeCompressedObjectS2) {
		return len(raw), nil
	}
	if len(raw) < 5 || uint64(binary.BigEndian.Uint32(raw[1:5])) != uint64(len(raw)-5) {
		return 0, managedsource.ErrCorrupt
	}
	decoded, err := s2.DecodedLen(raw[5:])
	if err != nil || decoded <= 0 || decoded > maximum {
		return 0, managedsource.ErrCorrupt
	}
	return len(raw) + decoded, nil
}
func decodeManagedSourcePayload(raw []byte, dataset string) (crdt.Change, int, error) {
	// Native controls must use their typed, scoped inspector instead.
	if !managedsource.AllowedDataset(dataset) {
		return crdt.Change{}, 0, managedsource.ErrCorrupt
	}
	charge, err := managedSourcePayloadCharge(raw, dataset)
	if err != nil {
		return crdt.Change{}, 0, err
	}
	change, err := NewCodec().Decode(raw)
	if err != nil || change.Dataset != dataset || change.DataVersion == "" || len(change.Records) == 0 ||
		len(change.Records) > 1000 || change.Local || change.Injected {
		return crdt.Change{}, 0, managedsource.ErrCorrupt
	}
	return change, charge, nil
}

// Bound the original native codec before its compressed-buffer allocation.
func ValidateManagedSourcePayload(raw []byte, dataset string) error {
	_, _, err := decodeManagedSourcePayload(raw, dataset)
	return err
}
