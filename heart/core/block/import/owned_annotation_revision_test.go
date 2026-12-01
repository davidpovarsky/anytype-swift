package importer

import (
	"crypto/sha256"
	"encoding/json"
	"strings"
	"testing"

	"github.com/anyproto/anytype-heart/core/block/simple/text"
	"github.com/anyproto/anytype-heart/core/domain"
	"github.com/anyproto/anytype-heart/pb"
	"github.com/anyproto/anytype-heart/pkg/lib/pb/model"
	"github.com/gogo/protobuf/proto"
)

func TestAnnotationRevisionStrictEnvelope(t *testing.T) {
	valid := []byte(`{"schema":1,"operation":"read","target_root_id":"root","annotation_uuid":"D632FCE3-DC28-4B2D-ACF5-CE9B0343B83A"}`)
	if got, err := decodeAnnotationRevision(valid, sha256.Sum256(valid)); err != nil || got.Operation != "read" {
		t.Fatalf("valid read: %v", err)
	}
	cases := map[string][]byte{
		"duplicate":           []byte(`{"schema":1,"schema":1,"operation":"read","target_root_id":"root","annotation_uuid":"d632fce3-dc28-4b2d-acf5-ce9b0343b83a"}`),
		"unknown":             []byte(`{"schema":1,"operation":"read","target_root_id":"root","annotation_uuid":"d632fce3-dc28-4b2d-acf5-ce9b0343b83a","authority":true}`),
		"empty_uuid":          []byte(`{"schema":1,"operation":"read","target_root_id":"root","annotation_uuid":"00000000-0000-0000-0000-000000000000"}`),
		"unknown_operation":   []byte(`{"schema":1,"operation":"force","target_root_id":"root","annotation_uuid":"d632fce3-dc28-4b2d-acf5-ce9b0343b83a"}`),
		"version":             []byte(`{"schema":2,"operation":"read","target_root_id":"root","annotation_uuid":"d632fce3-dc28-4b2d-acf5-ce9b0343b83a"}`),
		"trailing":            append(append([]byte(nil), valid...), []byte("{}")...),
		"oversized":           []byte(strings.Repeat(" ", AnnotationRevisionEnvelopeMaximum+1)),
		"replace_empty_token": []byte(`{"schema":1,"operation":"replace","target_root_id":"root","annotation_uuid":"d632fce3-dc28-4b2d-acf5-ce9b0343b83a"}`),
		"read_with_token":     []byte(`{"schema":1,"operation":"read","target_root_id":"root","annotation_uuid":"d632fce3-dc28-4b2d-acf5-ce9b0343b83a","expected_heads":["head"]}`),
	}
	cases["case_alias"] = []byte(strings.Replace(string(valid), `"schema"`, `"Schema"`, 1))
	cases["case_duplicate"] = []byte(strings.Replace(string(valid), `"schema":1`, `"schema":1,"Schema":1`, 1))
	for name, raw := range cases {
		t.Run(name, func(t *testing.T) {
			if _, err := decodeAnnotationRevision(raw, sha256.Sum256(raw)); err == nil {
				t.Fatal("accepted invalid envelope")
			}
		})
	}
	t.Run("wrong_digest", func(t *testing.T) {
		if _, err := decodeAnnotationRevision(valid, [32]byte{}); err == nil {
			t.Fatal("accepted wrong digest")
		}
	})
	for name, heads := range map[string][]string{"empty": nil, "duplicate": {"a", "a"}, "unsorted": {"b", "a"}, "empty_member": {""}, "too_many": make([]string, 65)} {
		t.Run("heads_"+name, func(t *testing.T) {
			if revisionHeads(heads) {
				t.Fatal("accepted invalid native heads")
			}
		})
	}
	t.Run("bounded_success_JSON", func(t *testing.T) {
		raw, err := json.Marshal(annotationRevisionResult{Schema: 1, Status: "conflict", BeforeHeads: []string{"old"}, Heads: []string{"new"}})
		if err != nil || len(raw) == 0 {
			t.Fatal(err)
		}
		var decoded map[string]any
		if json.Unmarshal(raw, &decoded) != nil || decoded["native_write_observed"] != false || decoded["native_apply_attempted"] != false {
			t.Fatal("conflict flags not explicit")
		}
	})
}

func TestAnnotationRevisionCanonicalRootDigest(t *testing.T) {
	details := domain.NewDetails()
	details.SetString("name", "Native test")
	details.SetString("pinkhaTorahAnnotationUUID", "d632fce3-dc28-4b2d-acf5-ce9b0343b83a")
	value := &pb.SnapshotWithType{SbType: model.SmartBlockType_Page, Snapshot: &pb.ChangeSnapshot{Data: &model.SmartBlockSnapshotBase{
		Details: details.ToProto(), ObjectTypes: []string{"ot-pinkhatorahannotationv1"},
		Blocks: []*model.Block{
			{Id: "root", ChildrenIds: []string{"first", "second"}, Content: &model.BlockContentOfSmartblock{Smartblock: &model.BlockContentSmartblock{}}},
			{Id: "first", Content: &model.BlockContentOfText{Text: &model.BlockContentText{Text: "Native rich text"}}},
			{Id: "second", Content: &model.BlockContentOfText{Text: &model.BlockContentText{Text: "Second"}}},
		},
	}}}
	expected, err := revisionSnapshotDigest(value)
	if err != nil {
		t.Fatal(err)
	}
	t.Run("map_and_block_inventory_stable", func(t *testing.T) {
		for i := 0; i < 128; i++ {
			copy := proto.Clone(value).(*pb.SnapshotWithType)
			if i%2 == 0 {
				copy.Snapshot.Data.Blocks[1], copy.Snapshot.Data.Blocks[2] = copy.Snapshot.Data.Blocks[2], copy.Snapshot.Data.Blocks[1]
			}
			actual, err := revisionSnapshotDigest(copy)
			if err != nil || actual != expected {
				t.Fatal("root digest changed without semantic mutation")
			}
		}
	})
	t.Run("rich_body_changes_hash", func(t *testing.T) {
		copy := proto.Clone(value).(*pb.SnapshotWithType)
		copy.Snapshot.Data.Blocks[1].GetText().Text = "Changed"
		actual, err := revisionSnapshotDigest(copy)
		if err != nil || actual == expected {
			t.Fatal("body change was not bound")
		}
	})
	t.Run("child_order_changes_hash", func(t *testing.T) {
		copy := proto.Clone(value).(*pb.SnapshotWithType)
		copy.Snapshot.Data.Blocks[0].ChildrenIds = []string{"second", "first"}
		actual, err := revisionSnapshotDigest(copy)
		if err != nil || actual == expected {
			t.Fatal("child order was not bound")
		}
	})
}

func TestAnnotationRevisionNativeMarkInventory(t *testing.T) {
	marks := []*model.BlockContentTextMark{
		{Type: model.BlockContentTextMark_Link, Param: "https://example.org/native", Range: &model.Range{From: 1, To: 9}},
		{Type: model.BlockContentTextMark_Bold, Range: &model.Range{From: 0, To: 6}},
	}
	value := &pb.SnapshotWithType{SbType: model.SmartBlockType_Page, Snapshot: &pb.ChangeSnapshot{Data: &model.SmartBlockSnapshotBase{
		Blocks: []*model.Block{{Id: "native", Content: &model.BlockContentOfText{Text: &model.BlockContentText{Text: "Native rich text", Marks: &model.BlockContentTextMarks{Marks: marks}}}}},
	}}}
	reordered := proto.Clone(value).(*pb.SnapshotWithType)
	inventory := reordered.Snapshot.Data.Blocks[0].GetText().Marks.Marks
	inventory[0], inventory[1] = inventory[1], inventory[0]
	t.Run("actual_original_Diff_reorders_both_copies", func(t *testing.T) {
		old := text.NewText(proto.Clone(value.Snapshot.Data.Blocks[0]).(*model.Block))
		incoming := text.NewText(proto.Clone(reordered.Snapshot.Data.Blocks[0]).(*model.Block))
		if _, err := old.Diff("native-space", incoming); err != nil {
			t.Fatal(err)
		}
		if !proto.Equal(old.Model().GetText().Marks, incoming.Model().GetText().Marks) {
			t.Fatal("original native Diff did not normalize the same mark inventory")
		}
		if proto.Equal(value.Snapshot.Data.Blocks[0].GetText().Marks, old.Model().GetText().Marks) {
			t.Fatal("fixture did not exercise original reorder")
		}
	})
	expected, err := revisionSnapshotDigest(value)
	if err != nil {
		t.Fatal(err)
	}
	t.Run("complete_tuple_reordering_only", func(t *testing.T) {
		actual, err := revisionSnapshotDigest(reordered)
		if err != nil || actual != expected || !revisionSnapshotEqual(value, reordered) {
			t.Fatal("native mark inventory ordering changed semantic identity")
		}
		left, le := canonicalOwnedAnnotationSnapshot(value)
		right, re := canonicalOwnedAnnotationSnapshot(reordered)
		if le != nil || re != nil || proto.Equal(left, right) {
			t.Fatal("historical import-v1 comparator was changed")
		}
		if value.Snapshot.Data.Blocks[0].GetText().Marks.Marks[0].Type != model.BlockContentTextMark_Link {
			t.Fatal("canonicalization mutated input")
		}
	})
	mutations := map[string]func(*model.BlockContentTextMarks){
		"from":  func(m *model.BlockContentTextMarks) { m.Marks[0].Range.From++ },
		"to":    func(m *model.BlockContentTextMarks) { m.Marks[0].Range.To-- },
		"type":  func(m *model.BlockContentTextMarks) { m.Marks[0].Type = model.BlockContentTextMark_Bold },
		"param": func(m *model.BlockContentTextMarks) { m.Marks[0].Param += "/different" },
		"multiplicity": func(m *model.BlockContentTextMarks) {
			m.Marks = append(m.Marks, proto.Clone(m.Marks[0]).(*model.BlockContentTextMark))
		},
		"range_presence": func(m *model.BlockContentTextMarks) { m.Marks[0].Range = nil },
	}
	for name, mutate := range mutations {
		t.Run(name, func(t *testing.T) {
			changed := proto.Clone(value).(*pb.SnapshotWithType)
			mutate(changed.Snapshot.Data.Blocks[0].GetText().Marks)
			actual, err := revisionSnapshotDigest(changed)
			if err != nil || actual == expected || revisionSnapshotEqual(value, changed) {
				t.Fatal("semantic mark mutation was accepted")
			}
		})
	}
}
