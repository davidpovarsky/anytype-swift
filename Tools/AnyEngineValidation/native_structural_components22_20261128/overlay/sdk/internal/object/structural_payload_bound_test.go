package object

import (
	"bytes"
	"encoding/binary"
	"errors"
	"strings"
	"testing"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/klauspost/compress/s2"

	"github.com/anyproto/any-sync-sdk/internal/crdt"
)

// These small codec fixtures are not native histories, signatures, ACL grants,
// source-account captures or integration acceptance. Oversized headers below
// are never passed to Codec.Decode or s2.Decode.
func TestStructuralHistoryDecodeBoundUsesActualNativeCodec(t *testing.T) {
	for _, fixture := range []struct {
		name string
		text string
		compressed bool
	}{
		{"plain", "short", false},
		{"compressed", strings.Repeat("bounded-native-text-", 512), true},
	} {
		t.Run(fixture.name, func(t *testing.T) {
			var arena anyenc.Arena
			input := crdt.Change{Dataset: "editor_blocks", DataVersion: "editor_blocks-v1",
				Records: []crdt.RecordChange{{Id: "row", Ops: []crdt.Op{{
					Type: crdt.OpSet, Path: []string{"text"},
					Payload: arena.NewString(fixture.text),
				}}}}}
			encoded, err := NewCodec().Encode(&input)
			if err != nil { t.Fatalf("actual codec encode: %v", err) }
			if len(encoded) == 0 || (encoded[0] == byte(anyenc.TypeCompressedObjectS2)) != fixture.compressed {
				t.Fatalf("fixture did not reach intended native encoding: %x", encoded)
			}
			original := bytes.Clone(encoded)
			charge, err := structuralHistoryPayloadCharge(encoded, DefaultStructuralHistoryLimits().RawChangeBytes)
			if err != nil { t.Fatalf("valid native encoding refused: %v", err) }
			expectedCharge := len(encoded)
			decodedSize := len(encoded)
			if fixture.compressed {
				plain, err := s2.Decode(nil, encoded[5:])
				if err != nil { t.Fatalf("small fixture decompression: %v", err) }
				decodedSize = len(plain)
				expectedCharge += decodedSize
				if decodedSize <= len(encoded)+1 { t.Fatal("fixture does not distinguish decoded and encoded bounds") }
				if _, err := structuralHistoryPayloadCharge(encoded, decodedSize-1); !errors.Is(err, ErrStructuralHistoryBound) {
					t.Fatalf("decoded document one byte over its declared ceiling: %v", err)
				}
			}
			if charge != expectedCharge { t.Fatalf("byte-buffer charge %d, want %d", charge, expectedCharge) }
			decoded, err := NewCodec().Decode(encoded)
			if err != nil || decoded.Dataset != input.Dataset || decoded.DataVersion != input.DataVersion ||
				len(decoded.Records) != 1 || decoded.Records[0].Id != "row" ||
				len(decoded.Records[0].Ops) != 1 || decoded.Records[0].Ops[0].Payload.GetString() != fixture.text {
				t.Fatalf("actual native codec roundtrip changed: %#v, %v", decoded, err)
			}
			if !bytes.Equal(encoded, original) { t.Fatal("length admission or codec changed caller bytes") }
		})
	}
}

func TestStructuralHistoryDecodeBoundRefusesHostileHeadersBeforeCodec(t *testing.T) {
	frame := func(compressed []byte) []byte {
		out := []byte{byte(anyenc.TypeCompressedObjectS2), 0, 0, 0, 0}
		binary.BigEndian.PutUint32(out[1:5], uint32(len(compressed)))
		return append(out, compressed...)
	}
	ceiling := DefaultStructuralHistoryLimits().RawChangeBytes
	oversized := frame(binary.AppendUvarint(nil, uint64(ceiling)+1))
	invalidS2 := frame([]byte{0x80})
	truncated := []byte{byte(anyenc.TypeCompressedObjectS2), 0, 0, 0}
	mismatch := frame(binary.AppendUvarint(nil, 1))
	binary.BigEndian.PutUint32(mismatch[1:5], uint32(len(mismatch)-4))
	trailing := append(frame(binary.AppendUvarint(nil, 1)), 0)
	tooLarge := append([]byte{byte(anyenc.TypeObject)}, bytes.Repeat([]byte{1}, 32)...)
	for _, fixture := range []struct {
		name string
		raw []byte
		maximum int
		want error
	}{
		{"oversized-decoded", oversized, ceiling, ErrStructuralHistoryBound},
		{"malformed-s2-header", invalidS2, ceiling, ErrStructuralHistory},
		{"truncated-outer-header", truncated, ceiling, ErrStructuralHistory},
		{"outer-length-mismatch", mismatch, ceiling, ErrStructuralHistory},
		{"outer-trailing-byte", trailing, ceiling, ErrStructuralHistory},
		{"encoded-size-over-cap", tooLarge, 32, ErrStructuralHistoryBound},
	} {
		t.Run(fixture.name, func(t *testing.T) {
			original := bytes.Clone(fixture.raw)
			charge, err := structuralHistoryPayloadCharge(fixture.raw, fixture.maximum)
			if !errors.Is(err, fixture.want) || charge != 0 {
				t.Fatalf("predecode admission = %d, %v, want zero and %v", charge, err, fixture.want)
			}
			if !bytes.Equal(original, fixture.raw) { t.Fatal("refusal changed caller bytes") }
		})
	}
}
