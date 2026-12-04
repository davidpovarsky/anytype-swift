package managedtablecontract

import (
	"bytes"
	"compress/gzip"
	"crypto/sha256"
	"encoding/hex"
	"errors"
	"fmt"
	"io"
	"math"
	"sync"
	"unicode/utf8"

	gogoproto "github.com/gogo/protobuf/proto"
	"google.golang.org/protobuf/encoding/protowire"
	googleproto "google.golang.org/protobuf/proto"
	"google.golang.org/protobuf/reflect/protodesc"
	"google.golang.org/protobuf/reflect/protoreflect"
	"google.golang.org/protobuf/reflect/protoregistry"
	"google.golang.org/protobuf/types/descriptorpb"
	"google.golang.org/protobuf/types/dynamicpb"

	"github.com/anyproto/anytype-heart/pb"
	"github.com/anyproto/anytype-heart/pkg/lib/pb/model"
)

var ErrCompatibility = errors.New("Heart table: unsupported original wire or model; retain read-only")

const (
	maximumCompatibilityDepth = 64
	maximumCompatibilityFields = 1 << 20
	maximumDescriptorBytes = 1 << 20
)

// This is a veto using the linked original descriptors and protobuf libraries.
// It never builds editor state, repairs a model, or becomes a source decoder.
// The ordinary full Change decoder and original model-roundtrip comparison
// remain mandatory after it. ChangeNoSnapshot is never used here.
var compatibilityDescriptors struct {
	sync.Once
	files *protoregistry.Files
	err error
}

func originalCompatibilityFiles() (*protoregistry.Files, error) {
	compatibilityDescriptors.Do(func() {
		pins := map[string]string{
			"pb/protos/events.proto": "cbc1083a4f2e7b887db81e6bf7e0669d7c5a0ffa4828ce69778b217b20733168",
			"pkg/lib/pb/model/protos/models.proto": "83c8e1c3fc37752fcc80d1b19761070d723de757d4b9dafb35ca249f93392520",
			"pkg/lib/pb/model/protos/export_report.proto": "e6efaa2d7653c1383529be96952de7811290f2c889fbaa6f11a572d8b47c88b5",
			"google/protobuf/struct.proto": "40df47c1e60487ef45cd844369370c4d27d41749736a3fba2c752d8565a8e6e8",
		}
		set := &descriptorpb.FileDescriptorSet{}
		for _, name := range []string{"pb/protos/changes.proto", "pb/protos/events.proto", "pkg/lib/pb/model/protos/models.proto", "pkg/lib/pb/model/protos/export_report.proto", "google/protobuf/struct.proto"} {
			raw, file, err := readOriginalDescriptor(gogoproto.FileDescriptor(name))
			if err != nil || file.GetName() != name {
				compatibilityDescriptors.err = ErrCompatibility
				return
			}
			if name == "pb/protos/changes.proto" {
				if err = validateIntentDescriptorOnly(file); err != nil {
					compatibilityDescriptors.err = err
					return
				}
			} else {
				digest := sha256.Sum256(raw)
				if hex.EncodeToString(digest[:]) != pins[name] {
					compatibilityDescriptors.err = ErrCompatibility
					return
				}
			}
			set.File = append(set.File, file)
		}
		compatibilityDescriptors.files, compatibilityDescriptors.err = protodesc.NewFiles(set)
	})
	return compatibilityDescriptors.files, compatibilityDescriptors.err
}

func readOriginalDescriptor(compressed []byte) ([]byte, *descriptorpb.FileDescriptorProto, error) {
	if len(compressed) == 0 || len(compressed) > maximumDescriptorBytes {
		return nil, nil, ErrCompatibility
	}
	r, err := gzip.NewReader(bytes.NewReader(compressed))
	if err != nil { return nil, nil, err }
	raw, err := io.ReadAll(io.LimitReader(r, maximumDescriptorBytes+1))
	closeErr := r.Close()
	if err != nil || closeErr != nil || len(raw) > maximumDescriptorBytes {
		return nil, nil, ErrCompatibility
	}
	file := &descriptorpb.FileDescriptorProto{}
	if err := (googleproto.UnmarshalOptions{RecursionLimit: maximumCompatibilityDepth}).Unmarshal(raw, file); err != nil {
		return nil, nil, err
	}
	return raw, file, nil
}

// The four other files remain byte pinned. Changes may differ only by the
// already reviewed optional tag11 and its exact ten-field message. The original
// descriptor is comparison-only DATA, extracted from the pinned original file;
// no generated .pb.go file is edited or synthesized by this source.
func validateIntentDescriptorOnly(file *descriptorpb.FileDescriptorProto) error {
	compressed, err := hex.DecodeString(originalChangesDescriptorGzipHex)
	if err != nil { return ErrCompatibility }
	raw, original, err := readOriginalDescriptor(compressed)
	if err != nil { return err }
	digest := sha256.Sum256(raw)
	if hex.EncodeToString(digest[:]) != "4038c705da6e9dde926db2c20639342c48c2eee88918a4287bba35b2e2ef95b0" {
		return ErrCompatibility
	}
	if googleproto.Equal(file, original) { return nil }
	comparison := googleproto.Clone(file).(*descriptorpb.FileDescriptorProto)
	added := 0
	var retained []*descriptorpb.DescriptorProto
	for _, message := range comparison.MessageType {
		if message.GetName() == "ManagedTableIntent" {
			if added != 0 || !exactIntentMessageDescriptor(message) { return ErrCompatibility }
			added++
			continue
		}
		if message.GetName() == "Change" || message.GetName() == "ChangeNoSnapshot" {
			var fields []*descriptorpb.FieldDescriptorProto
			found := false
			for _, field := range message.Field {
				if field.GetNumber() != 11 { fields = append(fields, field); continue }
				if found || field.GetName() != "managedTableIntent" || field.GetJsonName() != "managedTableIntent" || field.GetExtendee() != "" || field.GetTypeName() != ".anytype.ManagedTableIntent" || field.GetType() != descriptorpb.FieldDescriptorProto_TYPE_MESSAGE || field.GetLabel() != descriptorpb.FieldDescriptorProto_LABEL_OPTIONAL || field.OneofIndex != nil || field.GetProto3Optional() || field.Options != nil || field.GetDefaultValue() != "" || len(field.ProtoReflect().GetUnknown()) != 0 {
					return ErrCompatibility
				}
				found = true
			}
			if !found { return ErrCompatibility }
			message.Field = fields
		}
		retained = append(retained, message)
	}
	comparison.MessageType = retained
	if added != 1 || !googleproto.Equal(comparison, original) { return ErrCompatibility }
	return nil
}

func exactIntentMessageDescriptor(message *descriptorpb.DescriptorProto) bool {
	names := []string{"contract", "operationId", "requestSha256", "accountId", "spaceId", "objectId", "rootId", "expectedHeadIds", "tableId", "operationBytes"}
	if len(message.Field) != len(names) || len(message.NestedType)+len(message.EnumType)+len(message.Extension)+len(message.ExtensionRange)+len(message.OneofDecl)+len(message.ReservedRange)+len(message.ReservedName) != 0 || message.Options != nil || len(message.ProtoReflect().GetUnknown()) != 0 { return false }
	for i, field := range message.Field {
		kind, label := descriptorpb.FieldDescriptorProto_TYPE_STRING, descriptorpb.FieldDescriptorProto_LABEL_OPTIONAL
		if i == 2 || i == 9 { kind = descriptorpb.FieldDescriptorProto_TYPE_BYTES }
		if i == 7 { label = descriptorpb.FieldDescriptorProto_LABEL_REPEATED }
		if field.GetName() != names[i] || field.GetJsonName() != names[i] || field.GetExtendee() != "" || field.GetNumber() != int32(i+1) || field.GetType() != kind || field.GetLabel() != label || field.GetTypeName() != "" || field.OneofIndex != nil || field.GetProto3Optional() || field.Options != nil || field.GetDefaultValue() != "" || len(field.ProtoReflect().GetUnknown()) != 0 { return false }
	}
	return true
}

// ValidateOriginalChangeWire walks only the original full Change descriptor.
// Unknown fields at every nested/repeated/map-entry level, unknown enum numbers,
// duplicate singular/oneof fields and malformed wire refuse before native decode.
func ValidateOriginalChangeWire(raw []byte) error {
	return validateOriginalWire("anytype.Change", raw)
}

func ValidateOriginalRootPayload(raw []byte) error {
	if err := validateOriginalWire("anytype.model.Object.ChangePayload", raw); err != nil { return err }
	payload := &model.ObjectChangePayload{}
	if err := gogoproto.Unmarshal(raw, payload); err != nil { return err }
	encoded, err := gogoproto.Marshal(payload)
	if err != nil || !bytes.Equal(raw, encoded) { return ErrCompatibility }
	return nil
}

func ValidateOriginalBlockModel(block *model.Block) error {
	if block == nil { return ErrCompatibility }
	raw, err := gogoproto.Marshal(block)
	if err != nil { return err }
	if err = validateOriginalWire("anytype.model.Block", raw); err != nil { return err }
	copy := gogoproto.Clone(block)
	gogoproto.DiscardUnknown(copy)
	if !gogoproto.Equal(block, copy) { return ErrCompatibility }
	return nil
}

func DecodeOriginalBlockComparison(raw []byte) (*model.Block, error) {
	if len(raw) == 0 || len(raw) > 256 << 10 { return nil, ErrCompatibility }
	if err := validateOriginalWire("anytype.model.Block", raw); err != nil { return nil, err }
	block := &model.Block{}
	if err := gogoproto.Unmarshal(raw, block); err != nil { return nil, err }
	if err := requireOriginalModelRoundtrip(block, &model.Block{}); err != nil { return nil, err }
	return block, nil
}

func validateOriginalWire(name protoreflect.FullName, raw []byte) error {
	if len(raw) > 10 << 20 { return ErrCompatibility }
	files, err := originalCompatibilityFiles()
	if err != nil { return err }
	descriptor, err := files.FindDescriptorByName(name)
	if err != nil { return err }
	message, ok := descriptor.(protoreflect.MessageDescriptor)
	if !ok { return ErrCompatibility }
	remaining := maximumCompatibilityFields
	return checkOriginalWire(message, raw, 0, &remaining)
}

// protowire supplies framing; descriptors supply every permitted field/type and
// enum value. This function produces no replacement message or editor model.
func checkOriginalWire(message protoreflect.MessageDescriptor, raw []byte, depth int, remaining *int) error {
	if depth > maximumCompatibilityDepth { return ErrCompatibility }
	seen, oneofs := map[protoreflect.FieldNumber]bool{}, map[protoreflect.FullName]bool{}
	mapKeys := map[protoreflect.FieldNumber]map[string]bool{}
	for len(raw) != 0 {
		if *remaining <= 0 { return ErrCompatibility }
		(*remaining)--
		number, wire, tagBytes := protowire.ConsumeTag(raw)
		if tagBytes < 0 { return ErrCompatibility }
		field := message.Fields().ByNumber(number)
		if field == nil || field.IsExtension() || field.Kind() == protoreflect.GroupKind { return ErrCompatibility }
		if !field.IsList() && !field.IsMap() && seen[number] { return ErrCompatibility }
		seen[number] = true
		if oneof := field.ContainingOneof(); oneof != nil {
			if oneofs[oneof.FullName()] { return ErrCompatibility }
			oneofs[oneof.FullName()] = true
		}
		raw = raw[tagBytes:]
		consumed, err := checkOriginalField(field, wire, raw, depth, remaining)
		if err != nil || consumed <= 0 || consumed > len(raw) { return ErrCompatibility }
		if field.IsMap() {
			// Framing, every entry field and the complete nested value were
			// checked above. Use the existing descriptor/dynamic-message
			// library solely to identify duplicate original map keys.
			if field.MapKey().Kind() != protoreflect.StringKind { return ErrCompatibility }
			entryBytes, n := protowire.ConsumeBytes(raw)
			if n != consumed { return ErrCompatibility }
			entry := dynamicpb.NewMessage(field.Message())
			if err := (googleproto.UnmarshalOptions{RecursionLimit: maximumCompatibilityDepth}).Unmarshal(entryBytes, entry); err != nil { return ErrCompatibility }
			key := entry.Get(field.MapKey()).String()
			if mapKeys[number] == nil { mapKeys[number] = map[string]bool{} }
			if mapKeys[number][key] { return ErrCompatibility }
			mapKeys[number][key] = true
		}
		raw = raw[consumed:]
	}
	return nil
}

func checkOriginalField(field protoreflect.FieldDescriptor, wire protowire.Type, raw []byte, depth int, remaining *int) (int, error) {
	kind := field.Kind()
	if wire == protowire.BytesType && field.IsList() && kind != protoreflect.StringKind && kind != protoreflect.BytesKind && kind != protoreflect.MessageKind {
		packed, n := protowire.ConsumeBytes(raw)
		if n < 0 { return 0, ErrCompatibility }
		for len(packed) != 0 {
			if *remaining <= 0 { return 0, ErrCompatibility }
			(*remaining)--
			m, err := checkOriginalScalar(field, originalScalarWire(kind), packed)
			if err != nil || m <= 0 { return 0, ErrCompatibility }
			packed = packed[m:]
		}
		return n, nil
	}
	if kind == protoreflect.MessageKind || kind == protoreflect.StringKind || kind == protoreflect.BytesKind {
		if wire != protowire.BytesType { return 0, ErrCompatibility }
		value, n := protowire.ConsumeBytes(raw)
		if n < 0 { return 0, ErrCompatibility }
		if kind == protoreflect.MessageKind {
			if err := checkOriginalWire(field.Message(), value, depth+1, remaining); err != nil { return 0, err }
		} else if kind == protoreflect.StringKind && !utf8.Valid(value) { return 0, ErrCompatibility }
		return n, nil
	}
	return checkOriginalScalar(field, wire, raw)
}

func originalScalarWire(kind protoreflect.Kind) protowire.Type {
	switch kind {
	case protoreflect.DoubleKind, protoreflect.Fixed64Kind, protoreflect.Sfixed64Kind: return protowire.Fixed64Type
	case protoreflect.FloatKind, protoreflect.Fixed32Kind, protoreflect.Sfixed32Kind: return protowire.Fixed32Type
	default: return protowire.VarintType
	}
}

func checkOriginalScalar(field protoreflect.FieldDescriptor, wire protowire.Type, raw []byte) (int, error) {
	if wire != originalScalarWire(field.Kind()) { return 0, ErrCompatibility }
	switch wire {
	case protowire.Fixed32Type:
		value, n := protowire.ConsumeFixed32(raw)
		if n < 0 || (field.Kind() == protoreflect.FloatKind && (math.IsNaN(float64(math.Float32frombits(value))) || math.IsInf(float64(math.Float32frombits(value)), 0))) { return 0, ErrCompatibility }
		return n, nil
	case protowire.Fixed64Type:
		value, n := protowire.ConsumeFixed64(raw)
		if n < 0 || (field.Kind() == protoreflect.DoubleKind && (math.IsNaN(math.Float64frombits(value)) || math.IsInf(math.Float64frombits(value), 0))) { return 0, ErrCompatibility }
		return n, nil
	case protowire.VarintType:
		value, n := protowire.ConsumeVarint(raw)
		if n < 0 || !bytes.Equal(raw[:n], protowire.AppendVarint(nil, value)) { return 0, ErrCompatibility }
		if field.Kind() == protoreflect.BoolKind && value > 1 { return 0, ErrCompatibility }
		if (field.Kind() == protoreflect.Uint32Kind || field.Kind() == protoreflect.Sint32Kind) && value > math.MaxUint32 { return 0, ErrCompatibility }
		if field.Kind() == protoreflect.Int32Kind && uint64(int64(int32(value))) != value { return 0, ErrCompatibility }
		if field.Kind() == protoreflect.EnumKind {
			number := protoreflect.EnumNumber(int32(value))
			if uint64(int64(number)) != value || field.Enum().Values().ByNumber(number) == nil { return 0, ErrCompatibility }
		}
		return n, nil
	}
	return 0, ErrCompatibility
}

// Retained signed bytes remain untouched. Original gogo map output is unordered;
// compare the entire original model after one native encode/decode instead of
// falsely treating byte order as canonical. The independent descriptor veto
// has already rejected unknown fields, duplicates and scalar truncation.
func RequireOriginalChangeCompatibility(raw []byte, change *pb.Change) error {
	if change == nil { return ErrCompatibility }
	if err := ValidateOriginalChangeWire(raw); err != nil { return err }
	return requireOriginalModelRoundtrip(change, &pb.Change{})
}

func requireOriginalModelRoundtrip(message, result gogoproto.Message) error {
	stripped := gogoproto.Clone(message)
	gogoproto.DiscardUnknown(stripped)
	if !gogoproto.Equal(message, stripped) { return ErrCompatibility }
	encoded, err := gogoproto.Marshal(message)
	if err != nil { return err }
	if err = gogoproto.Unmarshal(encoded, result); err != nil { return err }
	if !gogoproto.Equal(message, result) { return fmt.Errorf("%w: original model cannot roundtrip", ErrCompatibility) }
	return nil
}
