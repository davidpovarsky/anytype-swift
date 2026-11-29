package object

import (
	"encoding/binary"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/klauspost/compress/s2"
)

// structuralHistoryPayloadCharge validates the complete top-level compressed
// frame before the existing Codec can allocate its decoded buffer. The caller
// has already validated its limits and counts the owned decrypted bytes too.
// The returned charge covers the parser's encoded copy and, for S2, its decoded
// byte buffer. Parsed Value objects and Storage.Get's transient allocation are
// not represented as a measured peak-memory guarantee.
//
// anyenc v2.5.0 permits compressed objects only at the top level and otherwise
// allows a decoded size up to 1 GiB. This capture admits only its original
// per-record ceiling, including transparent foreign nodes; an unsupported or
// malformed compressed frame refuses capture rather than being decoded first.
// No plaintext, signature, native authorization or payload semantics are
// invented by this length admission. Codec.Decode remains the actual decoder.
func structuralHistoryPayloadCharge(raw []byte, maximum int) (int, error) {
	if maximum <= 0 || maximum > DefaultStructuralHistoryLimits().RawChangeBytes ||
		len(raw) > maximum {
		return 0, ErrStructuralHistoryBound
	}
	if len(raw) == 0 || raw[0] != byte(anyenc.TypeCompressedObjectS2) {
		return len(raw), nil
	}
	if len(raw) < 5 || uint64(binary.BigEndian.Uint32(raw[1:5])) != uint64(len(raw)-5) {
		return 0, ErrStructuralHistory
	}
	decoded, err := s2.DecodedLen(raw[5:])
	if err != nil || decoded == 0 {
		return 0, ErrStructuralHistory
	}
	if decoded > maximum {
		return 0, ErrStructuralHistoryBound
	}
	return len(raw) + decoded, nil
}
