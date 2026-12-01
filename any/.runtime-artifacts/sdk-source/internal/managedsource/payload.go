package managedsource

import (
	"encoding/binary"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/nativewire"
	"github.com/klauspost/compress/s2"
)

// PayloadCharge is the original separately verified source payload bound.
// It does not admit structural controls. The exact original 1 MiB ordinary
// and native 4 MiB asset codec bounds remain unchanged.
func PayloadCharge(raw []byte, dataset string) (int, error) {
	if !AllowedDataset(dataset) {
		return 0, ErrCorrupt
	}
	maximum := 1 << 20
	if dataset == "managed_document_assets" {
		maximum = MaxAssetPayloadBytes
	}
	if len(raw) == 0 || len(raw) > maximum {
		return 0, ErrCorrupt
	}
	if raw[0] != byte(anyenc.TypeCompressedObjectS2) {
		return len(raw), nil
	}
	if len(raw) < 5 || uint64(binary.BigEndian.Uint32(raw[1:5])) != uint64(len(raw)-5) {
		return 0, ErrCorrupt
	}
	decoded, err := s2.DecodedLen(raw[5:])
	if err != nil || decoded <= 0 || decoded > maximum {
		return 0, ErrCorrupt
	}
	return len(raw) + decoded, nil
}

func DecodePayload(raw []byte, dataset string) (crdt.Change, int, error) {
	if !AllowedDataset(dataset) {
		return crdt.Change{}, 0, ErrCorrupt
	}
	charge, err := PayloadCharge(raw, dataset)
	if err != nil {
		return crdt.Change{}, 0, err
	}
	change, err := nativewire.NewCodec().Decode(raw)
	if err != nil || change.Dataset != dataset || change.DataVersion == "" || len(change.Records) == 0 ||
		len(change.Records) > 1000 || change.Local || change.Injected {
		return crdt.Change{}, 0, ErrCorrupt
	}
	return change, charge, nil
}
