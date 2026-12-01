package object

import (
	"github.com/anyproto/any-sync-sdk/internal/managedsource"
)

// Bound the original native codec before its compressed-buffer allocation.
func ValidateManagedSourcePayload(raw []byte, dataset string) error {
	if !managedsource.AllowedDataset(dataset) {
		return managedsource.ErrCorrupt
	}
	if _, err := structuralHistoryPayloadCharge(raw, 1<<20); err != nil {
		return managedsource.ErrCorrupt
	}
	change, err := NewCodec().Decode(raw)
	if err != nil || change.Dataset != dataset || change.DataVersion == "" || len(change.Records) == 0 ||
		len(change.Records) > 1000 || change.Local || change.Injected {
		return managedsource.ErrCorrupt
	}
	return nil
}
