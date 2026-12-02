package object

import (
	"bytes"
	"encoding/json"
	"errors"
	"sort"
	"unicode/utf8"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
	"github.com/anyproto/any-sync-sdk/internal/migrationintent"
	"github.com/anyproto/any-sync-sdk/internal/structural"
	"github.com/anyproto/any-sync/commonspace/object/tree/objecttree"
)

var ErrTorahQuoteNative = errors.New("object: exact native Torah quote join refused")

// This is the existing native inline parser, not an escape/Markdown producer.
// The original host owns escapeLiteral; the signed birth owns its exact output.
func torahQuoteInline(raw, visible []byte) (structuralEditorInline, error) {
	if len(raw) == 0 || len(raw) > structural.TorahQuoteTextBytes ||
		len(visible) == 0 || len(visible) > structural.TorahQuoteTextBytes ||
		!utf8.Valid(raw) || !utf8.Valid(visible) || bytes.IndexByte(raw, 0) >= 0 || bytes.IndexByte(visible, 0) >= 0 {
		return structuralEditorInline{}, ErrTorahQuoteNative
	}
	parsed, err := structuralParseEditorInline(string(raw), false)
	if err != nil {
		return structuralEditorInline{}, err
	}
	if !parsed.Editable || parsed.Literal || parsed.observedFormat || len(parsed.Marks) != 0 ||
		!bytes.Equal([]byte(parsed.Display), visible) {
		return structuralEditorInline{}, ErrTorahQuoteNative
	}
	return parsed, nil
}

// Build the original quote's complete native field cells using the original
// canonical anyenc encoder and seed-cell path encoding. No ID, metadata writer,
// annotation UUID, copied paragraph style or synthetic _ver is created here.
func torahQuoteBirth(raw string, direction structural.TorahQuoteDirection, parent, pos string,
	seedLimits crdt.StructuralSeedLimits, limits structural.Limits) (structural.Birth, error) {
	var out structural.Birth
	if direction != structural.TorahQuoteDirectionNatural && direction != structural.TorahQuoteDirectionLeftToRight &&
		direction != structural.TorahQuoteDirectionRightToLeft {
		return out, ErrTorahQuoteNative
	}
	if (parent != "" && !structuralHistoryID(parent)) || len(pos) == 0 || len(pos) > 512 ||
		!utf8.ValidString(pos) || bytes.IndexByte([]byte(pos), 0) >= 0 {
		return out, ErrTorahQuoteNative
	}
	arena := &anyenc.Arena{}
	add := func(kind string, path []string, value *anyenc.Value) error {
		name, err := structuralSeedCellName(kind, path)
		if err != nil {
			return err
		}
		bounded := seedLimits
		if bounded.RowBytes > limits.ValueBytes {
			bounded.RowBytes = limits.ValueBytes
		}
		encoded, err := crdt.CanonicalStructuralSeedValue(value, bounded)
		if err != nil {
			return err
		}
		out.Fields = append(out.Fields, structural.Value{Name: name, Present: true, Bytes: encoded})
		return nil
	}
	for _, path := range [][]string{nil, {"nav"}, {"style"}} {
		if err := add("object", path, arena.NewObject()); err != nil {
			return structural.Birth{}, err
		}
	}
	fields := []struct {
		path  []string
		value string
	}{
		{[]string{"type"}, "quote"}, {[]string{"text"}, raw},
		{[]string{"nav", "parentId"}, parent}, {[]string{"nav", "pos"}, pos},
		{[]string{"style", "pinkhaWritingDirection"}, string(direction)},
		{[]string{"style", "pinkhaTextAlignment"}, "natural"},
	}
	for _, field := range fields {
		if err := add("value", field.path, arena.NewString(field.value)); err != nil {
			return structural.Birth{}, err
		}
	}
	sort.Slice(out.Fields, func(i, j int) bool { return out.Fields[i].Name < out.Fields[j].Name })
	return out, nil
}

func torahQuoteBirthContent(input structural.TorahQuoteGroup, seedLimits crdt.StructuralSeedLimits,
	limits structural.Limits) (raw, parent, pos string, err error) {
	if len(input.Group.Births) != 1 {
		return "", "", "", ErrTorahQuoteNative
	}
	values := make(map[string]structural.Value, len(input.Group.Births[0].Fields))
	for _, field := range input.Group.Births[0].Fields {
		if _, exists := values[field.Name]; exists {
			return "", "", "", ErrTorahQuoteNative
		}
		values[field.Name] = field
	}
	stringAt := func(path ...string) (string, error) {
		name, err := structuralSeedCellName("value", path)
		if err != nil {
			return "", err
		}
		field, ok := values[name]
		if !ok || !field.Present {
			return "", ErrTorahQuoteNative
		}
		value, err := structuralEditorCellValue(field.Bytes, "value", seedLimits, limits)
		if err != nil || value == nil || value.Type() != anyenc.TypeString {
			return "", ErrTorahQuoteNative
		}
		return value.GetString(), nil
	}
	if raw, err = stringAt("text"); err != nil {
		return
	}
	if parent, err = stringAt("nav", "parentId"); err != nil {
		return
	}
	if pos, err = stringAt("nav", "pos"); err != nil {
		return
	}
	if _, err = torahQuoteInline([]byte(raw), input.QuoteUTF8); err != nil {
		return
	}
	expected, buildErr := torahQuoteBirth(raw, input.QuoteDirection, parent, pos, seedLimits, limits)
	if buildErr != nil {
		err = buildErr
		return
	}
	actualBytes, encodeErr := json.Marshal(input.Group.Births[0])
	if encodeErr != nil {
		err = encodeErr
		return
	}
	expectedBytes, encodeErr := json.Marshal(expected)
	if encodeErr != nil || !bytes.Equal(actualBytes, expectedBytes) {
		err = ErrTorahQuoteNative
		return
	}
	return
}

// The surrounding signed-envelope inspector has already authenticated scope
// facts. This reuses the SINGLE canonical compound decoder and then joins its
// birth to the original native quote/inline/style shape. Historical ancestry,
// ACL and the complete source bootstrap remain the caller's separate proof.
func inspectManagedTorahQuotePayload(proof ManagedStructuralPayloadProof, scope structural.Scope,
	change *objecttree.Change) (ManagedStructuralPayloadProof, error) {
	var empty ManagedStructuralPayloadProof
	if len(change.Data) == 0 || len(change.Data) > migrationintent.StructuralEditorGroupPayloadBytes {
		return empty, ErrManagedStructuralPayload
	}
	if _, err := structuralHistoryPayloadCharge(change.Data, DefaultStructuralHistoryLimits().RawChangeBytes); err != nil {
		return empty, err
	}
	decoded, err := NewCodec().Decode(change.Data)
	if err != nil || len(decoded.Records) == 0 || len(decoded.Records[0].Ops) != 1 ||
		decoded.Records[0].Ops[0].Payload == nil || decoded.Records[0].Ops[0].Payload.Type() != anyenc.TypeString {
		return empty, ErrManagedStructuralPayload
	}
	body := decoded.Records[0].Ops[0].Payload.GetStringBytes()
	if len(body) == 0 || len(body) > structural.DefaultLimits().GroupBytes {
		return empty, ErrManagedStructuralPayload
	}
	var prefix struct{ Group struct{ Epoch string } }
	if json.Unmarshal(body, &prefix) != nil || prefix.Group.Epoch == scope.ObjectID || prefix.Group.Epoch == change.Id {
		return empty, ErrManagedStructuralPayload
	}
	decoded.SpaceId, decoded.ObjectId, decoded.ChangeId = scope.SpaceID, scope.ObjectID, change.Id
	decoded.Creator, decoded.ACLHeadId = proof.AccountID, change.AclHeadId
	decoded.PrevIds = append([]string(nil), change.PreviousIds...)
	decoded.VersionId, decoded.AddSeq = "", 0
	input, err := structural.ValidatePreparedTorahQuoteNativeChange(scope, prefix.Group.Epoch,
		change.DataType, decoded, structural.DefaultLimits())
	if err != nil {
		return empty, err
	}
	if _, _, _, err = torahQuoteBirthContent(input, crdt.DefaultStructuralSeedLimits(), structural.DefaultLimits()); err != nil {
		return empty, err
	}
	proof.Kind, proof.OperationID, proof.EpochCID = ManagedStructuralTorahQuote, input.OperationID, input.Group.Epoch
	proof.SeedActivationCID, proof.SeedSHA256 = input.Baseline.SeedActivationCID, input.Baseline.SeedSHA256
	proof.Group = &input.Group
	return proof, nil
}
