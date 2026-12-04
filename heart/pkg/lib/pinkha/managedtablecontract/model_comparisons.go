package managedtablecontract

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"slices"

	"github.com/gogo/protobuf/proto"

	"github.com/anyproto/anytype-heart/pkg/lib/pb/model"
)

// OriginalModelComparison is detached native comparison DATA. It cannot be
// installed as a document or used as an original-owner admission.
type OriginalModelComparison struct {
	ID string
	ParentID string
	ChildrenIDs []string
	Model *model.Block
}

// EncodeOriginalModelComparisons is used once under the original owner lock.
// Native IDs, parent links and original model bytes are comparison DATA. This
// encoder never replaces a block or constructs authority from a caller model.
func EncodeOriginalModelComparisons(models map[string]*model.Block, parents map[string]string) ([]byte, error) {
	if len(models) == 0 || len(models) > maximumIntentComparisons || len(parents) != len(models) { return nil, ErrIntent }
	type entry struct {
		ID string `json:"id"`
		ParentID string `json:"parentID"`
		ChildrenIDs []string `json:"childrenIDs"`
		ModelProto []byte `json:"modelProto"`
		ModelSHA256 string `json:"modelSHA256"`
	}
	ids := make([]string, 0, len(models))
	for id := range models { ids = append(ids, id) }
	slices.Sort(ids)
	entries, total := make([]entry, 0, len(ids)), 0
	for _, id := range ids {
		block := models[id]
		if block == nil || block.Id != id { return nil, ErrIntent }
		if err := ValidateOriginalBlockModel(block); err != nil { return nil, err }
		raw, err := proto.Marshal(block)
		if err != nil || len(raw) > 256<<10 || total > (4<<20)-len(raw) { return nil, ErrIntent }
		total += len(raw)
		digest := sha256.Sum256(raw)
		entries = append(entries, entry{id, parents[id], append([]string{}, block.ChildrenIds...), raw, hex.EncodeToString(digest[:])})
	}
	raw, err := json.Marshal(entries)
	if err != nil { return nil, err }
	if _, err = DecodeOriginalModelComparisons(raw); err != nil { return nil, err }
	return raw, nil
}

func DecodeOriginalModelComparisons(raw []byte) ([]OriginalModelComparison, error) {
	if len(raw) == 0 || len(raw) > MaximumIntentRequestBytes { return nil, ErrIntent }
	var entries []json.RawMessage
	if json.Unmarshal(raw, &entries) != nil || len(entries) == 0 || len(entries) > maximumIntentComparisons { return nil, ErrIntent }
	result := make([]OriginalModelComparison, 0, len(entries))
	seen, total := map[string]bool{}, 0
	for _, entry := range entries {
		fields, err := closedIntentObject(entry, "id", "parentID", "childrenIDs", "modelProto", "modelSHA256")
		if err != nil { return nil, err }
		id, err := intentString(fields["id"])
		if err != nil || seen[id] { return nil, ErrIntent }
		var parent string
		if len(fields["parentID"]) < 2 || fields["parentID"][0] != '"' || json.Unmarshal(fields["parentID"], &parent) != nil || (parent != "" && !validIntentIdentifier(parent)) { return nil, ErrIntent }
		var children []string
		if len(fields["childrenIDs"]) < 2 || fields["childrenIDs"][0] != '[' || json.Unmarshal(fields["childrenIDs"], &children) != nil || len(children) > maximumIntentComparisons { return nil, ErrIntent }
		childSet := map[string]bool{}
		for _, child := range children {
			if !validIntentIdentifier(child) || childSet[child] { return nil, ErrIntent }
			childSet[child] = true
		}
		var original []byte
		if len(fields["modelProto"]) < 2 || fields["modelProto"][0] != '"' || json.Unmarshal(fields["modelProto"], &original) != nil || len(original) > 256 << 10 || total > (4 << 20)-len(original) { return nil, ErrIntent }
		total += len(original)
		claimed, err := intentString(fields["modelSHA256"])
		digest := sha256.Sum256(original)
		if err != nil || claimed != hex.EncodeToString(digest[:]) { return nil, ErrIntent }
		block, err := DecodeOriginalBlockComparison(original)
		if err != nil || block.Id != id || !slices.Equal(block.ChildrenIds, children) { return nil, ErrIntent }
		seen[id] = true
		result = append(result, OriginalModelComparison{ID: id, ParentID: parent, ChildrenIDs: children, Model: block})
	}
	return result, nil
}
