package structural

import (
	"bytes"
	"encoding/json"
	"io"

	"github.com/anyproto/any-store/v2/anyenc"
	"github.com/anyproto/any-sync-sdk/internal/crdt"
)

const torahQuoteEventField = "torahQuoteInsertionV1"
const torahQuoteBirthField = "torahQuoteBirthV1"

// EncodeTorahQuoteRecords encodes only DATA. The existing native Object must
// create, authenticate and durably reserve the signed envelope. It cannot
// accept a caller's purported CID, final block ID or already-applied position.
func EncodeTorahQuoteRecords(scope Scope, input TorahQuoteGroup, limits Limits) ([]crdt.RecordChange, error) {
	if err := validateTorahQuoteGroup(scope, input, limits); err != nil {
		return nil, err
	}
	body, err := json.Marshal(input)
	if err != nil {
		return nil, err
	}
	if len(body) > limits.GroupBytes {
		return nil, ErrLimit
	}
	birth, err := json.Marshal(input.Group.Births[0])
	if err != nil {
		return nil, err
	}
	if len(birth) > limits.GroupBytes {
		return nil, ErrLimit
	}
	var arena anyenc.Arena
	return []crdt.RecordChange{
		{Upsert: true, Ops: []crdt.Op{{Type: crdt.OpSet, Path: []string{torahQuoteEventField}, Payload: arena.NewString(string(body))}}},
		{Upsert: true, Ops: []crdt.Op{{Type: crdt.OpSet, Path: []string{torahQuoteBirthField}, Payload: arena.NewString(string(birth))}}},
	}, nil
}

type torahQuoteDecoded struct {
	input        TorahQuoteGroup
	inputSHA256  string
	sourceSHA256 string
	sourceBytes  []byte
	finalBlockID string
	creator      string
	acl          string
	intentBytes  []byte
	ownedBytes   int
}

// A prepared candidate is explicitly unpositioned. Current history must have
// its original storage position; neither route invents OrderId or AddSeq.
func decodeTorahQuote(scope Scope, ch crdt.Change, limits Limits, prepared bool) (decoded, torahQuoteDecoded, int, error) {
	bad := func(err error) (decoded, torahQuoteDecoded, int, error) {
		return decoded{}, torahQuoteDecoded{}, 0, err
	}
	if !limits.valid() || !validScope(scope) || scope.Dataset != "editor_blocks" ||
		ch.SpaceId != scope.SpaceID || ch.ObjectId != scope.ObjectID || ch.Dataset != scope.Dataset ||
		ch.DataVersion != TorahQuoteDataVersion || ch.Local || ch.Injected ||
		!validID(ch.ChangeId) || !validID(ch.Creator) || !validID(ch.ACLHeadId) ||
		len(ch.PrevIds) == 0 || len(ch.PrevIds) > limits.Parents || len(ch.TraceIds) != 0 ||
		len(ch.Records) != 2 || len(ch.Records) > limits.Records {
		return bad(ErrTorahQuoteInput)
	}
	if prepared {
		if ch.VersionId != "" || ch.AddSeq != 0 {
			return bad(ErrTorahQuoteInput)
		}
	} else if ch.VersionId == "" || ch.AddSeq == 0 {
		return bad(ErrTorahQuoteInput)
	}
	metadata := len(ch.SpaceId) + len(ch.ObjectId) + len(ch.Dataset) + len(ch.ChangeId) + len(ch.Creator) + len(ch.ACLHeadId) + len(ch.DataVersion)
	parents := make(map[string]bool, len(ch.PrevIds))
	for _, id := range ch.PrevIds {
		if !validID(id) || id == ch.ChangeId || parents[id] {
			return bad(ErrTorahQuoteInput)
		}
		parents[id] = true
		metadata += len(id) + 32
	}
	ids, err := crdt.ResolveRecordIds(ch)
	if err != nil || len(ids) != 2 {
		return bad(ErrTorahQuoteInput)
	}
	for _, id := range ids {
		if !validID(id) {
			return bad(ErrTorahQuoteInput)
		}
		metadata += len(id) + 32
	}
	if metadata > limits.TotalBytes {
		return bad(ErrLimit)
	}
	body, err := nativeString(ch.Records[0], torahQuoteEventField, limits.GroupBytes)
	if err != nil {
		return bad(err)
	}
	var input TorahQuoteGroup
	d := json.NewDecoder(bytes.NewReader(body))
	d.DisallowUnknownFields()
	if d.Decode(&input) != nil {
		return bad(ErrTorahQuoteInput)
	}
	var trailing any
	if d.Decode(&trailing) != io.EOF {
		return bad(ErrTorahQuoteInput)
	}
	if err = validateTorahQuoteGroup(scope, input, limits); err != nil {
		return bad(err)
	}
	canonical, err := json.Marshal(input)
	if err != nil || !bytes.Equal(canonical, body) {
		return bad(ErrTorahQuoteInput)
	}
	if !sameNativeIDs(input.Baseline.NativeParents, ch.PrevIds) {
		return bad(ErrTorahQuoteInput)
	}
	birth, err := nativeString(ch.Records[1], torahQuoteBirthField, limits.GroupBytes)
	if err != nil {
		return bad(err)
	}
	expected, err := json.Marshal(input.Group.Births[0])
	if err != nil || !bytes.Equal(birth, expected) {
		return bad(ErrTorahQuoteInput)
	}
	// Scope, historical signer and all captured intent bytes participate. The
	// proposed CID, timestamp, ACL head and local counters do not: two genuine
	// signed candidates for one exact operation must not create two quotes.
	intent, err := json.Marshal(struct {
		Scope   Scope
		Creator string
		Body    []byte
	}{scope, ch.Creator, body})
	if err != nil {
		return bad(err)
	}
	source, err := json.Marshal(input.Source)
	if err != nil {
		return bad(err)
	}
	binding, err := json.Marshal(struct {
		Scope            Scope
		ID, Creator, ACL string
		Parents          []string
		Body             []byte
	}{scope, ch.ChangeId, ch.Creator, ch.ACLHeadId, ch.PrevIds, body})
	if err != nil {
		return bad(err)
	}
	used := len(body) + len(birth) + len(binding) + metadata
	if used > limits.TotalBytes {
		return bad(ErrLimit)
	}
	e := decoded{id: ch.ChangeId, dataset: ch.Dataset, creator: ch.Creator, acl: ch.ACLHeadId,
		parents: append([]string(nil), ch.PrevIds...), localVersion: ch.VersionId,
		group: &input.Group, birthIDs: append([]string(nil), ids[1:]...), nativeIDs: append([]string(nil), ids...), binding: binding}
	quote := torahQuoteDecoded{input: input, inputSHA256: torahQuoteDigest(intent), sourceSHA256: torahQuoteDigest(source),
		finalBlockID: ids[1], creator: ch.Creator, acl: ch.ACLHeadId, intentBytes: intent, sourceBytes: source,
		ownedBytes: len(body) + len(source) + len(input.QuoteUTF8) + len(intent) + 2048}
	return e, quote, used, nil
}

func ValidateTorahQuoteNativeChange(scope Scope, epoch, nativeDataType string, change crdt.Change, limits Limits) (TorahQuoteGroup, error) {
	if nativeDataType != TorahQuoteNativeDataType || !validID(epoch) {
		return TorahQuoteGroup{}, ErrTorahQuoteInput
	}
	_, quote, _, err := decodeTorahQuote(scope, change, limits, false)
	if err != nil {
		return TorahQuoteGroup{}, err
	}
	if quote.input.Group.Epoch != epoch {
		return TorahQuoteGroup{}, ErrTorahQuoteInput
	}
	return quote.input, nil
}

func ValidatePreparedTorahQuoteNativeChange(scope Scope, epoch, nativeDataType string, change crdt.Change, limits Limits) (TorahQuoteGroup, error) {
	if nativeDataType != TorahQuoteNativeDataType || !validID(epoch) {
		return TorahQuoteGroup{}, ErrTorahQuoteInput
	}
	_, quote, _, err := decodeTorahQuote(scope, change, limits, true)
	if err != nil {
		return TorahQuoteGroup{}, err
	}
	if quote.input.Group.Epoch != epoch {
		return TorahQuoteGroup{}, ErrTorahQuoteInput
	}
	return quote.input, nil
}

// TorahQuoteNativeEvidence reuses the one canonical decoder for an authenticated
// native envelope. The caller still owns signature/ACL/ancestry/storage checks.
// Local record status may use the unpositioned original reserved envelope;
// a current projection must use its actual stored version and sequence.
type TorahQuoteNativeEvidence struct {
    Input TorahQuoteGroup
    InputSHA256, SourceSHA256, FinalBlockID string
}
func InspectTorahQuoteNativeEvidence(scope Scope, epoch, nativeDataType string,
    change crdt.Change, limits Limits, prepared bool) (TorahQuoteNativeEvidence, error) {
    if nativeDataType != TorahQuoteNativeDataType || !validID(epoch) {
        return TorahQuoteNativeEvidence{}, ErrTorahQuoteInput
    }
    _, quote, _, err := decodeTorahQuote(scope, change, limits, prepared)
    if err != nil { return TorahQuoteNativeEvidence{}, err }
    if quote.input.Group.Epoch != epoch { return TorahQuoteNativeEvidence{}, ErrTorahQuoteInput }
    return TorahQuoteNativeEvidence{quote.input,quote.inputSHA256,quote.sourceSHA256,quote.finalBlockID},nil
}
