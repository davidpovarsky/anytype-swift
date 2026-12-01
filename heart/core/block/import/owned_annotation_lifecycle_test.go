package importer

import (
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"strings"
	"testing"

	"github.com/anyproto/anytype-heart/core/domain"
	"github.com/anyproto/anytype-heart/pb"
	"github.com/anyproto/anytype-heart/pkg/lib/pb/model"
	"github.com/gogo/protobuf/proto"
)

func lifecycleEnvelope(operation string) map[string]any {
	r := map[string]any{"schema": 1, "operation": operation, "target_root_id": "root", "annotation_uuid": "d632fce3-dc28-4b2d-acf5-ce9b0343b83a"}
	if operation == "archive" || operation == "restore" || operation == "promote" || operation == "revert_promotion" || operation == "replace_promoted" {
		r["expected_heads"] = []string{"root-head"}
		r["expected_root_sha256"] = strings.Repeat("a", 64)
		r["expected_archive_id"] = "archive"
		r["expected_archive_heads"] = []string{"archive-head"}
		r["expected_is_archived"] = false
	}
	if operation == "read_promoted" {
		r["document_role"] = "article"
	}
	if operation == "promote" || operation == "revert_promotion" || operation == "replace_promoted" {
		if operation == "promote" {
			r["promotion_role"] = "chiddush"
		} else {
			r["document_role"] = "chiddush"
		}
		r["expected_annotation_type_id"] = "annotation-type"
		r["expected_annotation_type_unique_key"] = "ot-pinkhatorahannotationv1"
		r["expected_annotation_type_heads"] = []string{"annotation-type-head"}
		r["expected_manifest_id"] = "manifest"
		r["expected_manifest_sha256"] = strings.Repeat("b", 64)
		r["expected_manifest_heads"] = []string{"manifest-head"}
		r["expected_destination_type_id"] = "native-type"
		r["expected_destination_type_unique_key"] = "ot-native-type"
		r["expected_destination_type_heads"] = []string{"type-head"}
	}
	if operation == "replace_promoted" {
		body := []byte(strings.Repeat("genuine-archive-parser-is-a-later-gate", 2))
		hash := sha256.Sum256(body)
		r["desired_archive"] = body
		r["desired_archive_sha256"] = hex.EncodeToString(hash[:])
	}
	return r
}
func TestAnnotationLifecycleStrictEnvelope(t *testing.T) {
	for _, op := range []string{"read_lifecycle", "read_promoted", "archive", "restore", "promote", "revert_promotion", "replace_promoted"} {
		t.Run("valid_"+op, func(t *testing.T) {
			raw, err := json.Marshal(lifecycleEnvelope(op))
			if err != nil {
				t.Fatal(err)
			}
			got, err := decodeAnnotationRevision(raw, sha256.Sum256(raw))
			if err != nil || got.Operation != op {
				t.Fatal(err)
			}
		})
	}
	negatives := map[string]struct {
		operation string
		mutate    func(map[string]any)
	}{
		"archive_missing_heads":                  {"archive", func(r map[string]any) { delete(r, "expected_archive_heads") }},
		"archive_unsorted_heads":                 {"archive", func(r map[string]any) { r["expected_archive_heads"] = []string{"z", "a"} }},
		"archive_duplicate_heads":                {"archive", func(r map[string]any) { r["expected_archive_heads"] = []string{"a", "a"} }},
		"archive_missing_membership":             {"archive", func(r map[string]any) { delete(r, "expected_is_archived") }},
		"archive_null_membership":                {"archive", func(r map[string]any) { r["expected_is_archived"] = nil }},
		"archive_wrong_membership_type":          {"archive", func(r map[string]any) { r["expected_is_archived"] = "false" }},
		"archive_missing_identity":               {"archive", func(r map[string]any) { delete(r, "expected_archive_id") }},
		"archive_arbitrary_role":                 {"archive", func(r map[string]any) { r["document_role"] = "note" }},
		"archive_promotion_role":                 {"archive", func(r map[string]any) { r["promotion_role"] = "article" }},
		"archive_manifest_witness":               {"archive", func(r map[string]any) { r["expected_manifest_id"] = "injected" }},
		"read_lifecycle_mutation_heads":          {"read_lifecycle", func(r map[string]any) { r["expected_heads"] = []string{"head"} }},
		"read_lifecycle_membership":              {"read_lifecycle", func(r map[string]any) { r["expected_is_archived"] = false }},
		"read_lifecycle_document":                {"read_lifecycle", func(r map[string]any) { r["document_role"] = "article" }},
		"read_promoted_missing_role":             {"read_promoted", func(r map[string]any) { delete(r, "document_role") }},
		"read_promoted_both_roles":               {"read_promoted", func(r map[string]any) { r["promotion_role"] = "research" }},
		"promote_missing_annotation_id":          {"promote", func(r map[string]any) { delete(r, "expected_annotation_type_id") }},
		"revert_missing_annotation_heads":        {"revert_promotion", func(r map[string]any) { delete(r, "expected_annotation_type_heads") }},
		"revert_wrong_annotation_key":            {"revert_promotion", func(r map[string]any) { r["expected_annotation_type_unique_key"] = "ot-arbitrary" }},
		"revert_missing_role":                    {"revert_promotion", func(r map[string]any) { delete(r, "document_role") }},
		"replace_promoted_missing_archive":       {"replace_promoted", func(r map[string]any) { delete(r, "desired_archive") }},
		"replace_promoted_corrupt_digest":        {"replace_promoted", func(r map[string]any) { r["desired_archive_sha256"] = strings.Repeat("c", 64) }},
		"replace_promoted_missing_native_type":   {"replace_promoted", func(r map[string]any) { delete(r, "expected_destination_type_heads") }},
		"replace_promoted_missing_archive_heads": {"replace_promoted", func(r map[string]any) { delete(r, "expected_archive_heads") }},
		"promote_missing_manifest_heads":         {"promote", func(r map[string]any) { delete(r, "expected_manifest_heads") }},
		"promote_missing_type_heads":             {"promote", func(r map[string]any) { delete(r, "expected_destination_type_heads") }},
		"promote_missing_type_id":                {"promote", func(r map[string]any) { delete(r, "expected_destination_type_id") }},
		"promote_missing_type_key":               {"promote", func(r map[string]any) { delete(r, "expected_destination_type_unique_key") }},
		"promote_missing_manifest_hash":          {"promote", func(r map[string]any) { delete(r, "expected_manifest_sha256") }},
		"promote_unknown_role":                   {"promote", func(r map[string]any) { r["promotion_role"] = "page" }},
		"promote_both_roles":                     {"promote", func(r map[string]any) { r["document_role"] = "article" }},
		"promote_archive_payload":                {"promote", func(r map[string]any) { r["desired_archive"] = []byte("not allowed") }},
		"old_read_rejects_new_fields":            {"read", func(r map[string]any) { r["expected_is_archived"] = false }},
	}
	for name, test := range negatives {
		t.Run(name, func(t *testing.T) {
			r := lifecycleEnvelope(test.operation)
			test.mutate(r)
			raw, err := json.Marshal(r)
			if err != nil {
				t.Fatal(err)
			}
			if _, err = decodeAnnotationRevision(raw, sha256.Sum256(raw)); err == nil {
				t.Fatal("accepted invalid lifecycle authority")
			}
		})
	}
}
func TestAnnotationLifecycleArchiveWitnessCannotBeReplacedByRoot(t *testing.T) {
	token := lifecycleEnvelope("archive")
	raw, _ := json.Marshal(token)
	request, err := decodeAnnotationRevision(raw, sha256.Sum256(raw))
	if err != nil {
		t.Fatal(err)
	}
	archived := false
	observation := annotationRevisionResult{Heads: []string{"root-head"}, RootSnapshotSHA256: strings.Repeat("a", 64), ArchiveObjectID: "archive", ArchiveHeads: []string{"archive-head"}, IsArchived: &archived}
	operation := OwnedAnnotationRevisionOperation{request: request}
	if !operation.lifecyclePrecondition(observation, nil) {
		t.Fatal("valid root plus Archive witness rejected")
	}
	observation.ArchiveHeads = []string{"other-archive-head"}
	if operation.lifecyclePrecondition(observation, nil) {
		t.Fatal("unchanged root accepted changed Archive")
	}
	observation.ArchiveHeads = []string{"archive-head"}
	archived = true
	if operation.lifecyclePrecondition(observation, nil) {
		t.Fatal("root accepted changed native membership")
	}
}
func TestAnnotationPromotionRetainsCompleteRichPayload(t *testing.T) {
	details := domain.NewDetails()
	details.SetString("pinkhaTorahAnnotationUUID", "d632fce3-dc28-4b2d-acf5-ce9b0343b83a")
	details.SetString("pinkhaTorahAnnotationClassification", "annotation")
	details.SetString("anchor-source", "stable-link")
	before := &pb.SnapshotWithType{SbType: model.SmartBlockType_Page, Snapshot: &pb.ChangeSnapshot{Data: &model.SmartBlockSnapshotBase{
		Details: details.ToProto(), ObjectTypes: []string{"ot-pinkhatorahannotationv1"},
		Blocks: []*model.Block{
			{Id: "root", ChildrenIds: []string{"rich"}, Content: &model.BlockContentOfSmartblock{Smartblock: &model.BlockContentSmartblock{}}},
			{Id: "rich", Content: &model.BlockContentOfText{Text: &model.BlockContentText{Text: "native body", Marks: &model.BlockContentTextMarks{Marks: []*model.BlockContentTextMark{{Type: model.BlockContentTextMark_Link, Param: "https://source.example/1", Range: &model.Range{From: 0, To: 6}}}}}}},
		},
	}}}
	after := proto.Clone(before).(*pb.SnapshotWithType)
	after.Snapshot.Data.ObjectTypes = []string{"ot-article"}
	d := domain.NewDetailsFromProto(after.Snapshot.Data.Details)
	d.SetString("pinkhaTorahAnnotationClassification", "article")
	after.Snapshot.Data.Details = d.ToProto()
	if !revisionPromotionPayloadEqual(before, after) {
		t.Fatal("exact type/classification-only transition rejected")
	}
	for name, mutate := range map[string]func(*pb.SnapshotWithType){
		"body":           func(v *pb.SnapshotWithType) { v.Snapshot.Data.Blocks[1].GetText().Text += " changed" },
		"link":           func(v *pb.SnapshotWithType) { v.Snapshot.Data.Blocks[1].GetText().Marks.Marks[0].Param += "different" },
		"range":          func(v *pb.SnapshotWithType) { v.Snapshot.Data.Blocks[1].GetText().Marks.Marks[0].Range.To++ },
		"child_identity": func(v *pb.SnapshotWithType) { v.Snapshot.Data.Blocks[1].Id = "different" },
		"anchor": func(v *pb.SnapshotWithType) {
			d := domain.NewDetailsFromProto(v.Snapshot.Data.Details)
			d.SetString("anchor-source", "different")
			v.Snapshot.Data.Details = d.ToProto()
		},
		"uuid": func(v *pb.SnapshotWithType) {
			d := domain.NewDetailsFromProto(v.Snapshot.Data.Details)
			d.SetString("pinkhaTorahAnnotationUUID", "different")
			v.Snapshot.Data.Details = d.ToProto()
		},
	} {
		t.Run(name, func(t *testing.T) {
			changed := proto.Clone(after).(*pb.SnapshotWithType)
			mutate(changed)
			if revisionPromotionPayloadEqual(before, changed) {
				t.Fatal("promotion changed preserved payload")
			}
		})
	}
}

func TestAnnotationRevisionArchiveCASClosedEnvelope(t *testing.T) {
	makeRequest := func() map[string]any {
		r := lifecycleEnvelope("archive")
		r["operation"] = "replace"
		body := []byte(strings.Repeat("archive-envelope-only", 2))
		digest := sha256.Sum256(body)
		r["desired_archive"] = body
		r["desired_archive_sha256"] = hex.EncodeToString(digest[:])
		return r
	}
	raw, _ := json.Marshal(makeRequest())
	if _, err := decodeAnnotationRevision(raw, sha256.Sum256(raw)); err != nil {
		t.Fatal(err)
	}
	for _, key := range []string{"expected_archive_id", "expected_archive_heads", "expected_is_archived"} {
		t.Run(key, func(t *testing.T) {
			r := makeRequest()
			delete(r, key)
			raw, _ := json.Marshal(r)
			if _, err := decodeAnnotationRevision(raw, sha256.Sum256(raw)); err == nil {
				t.Fatal("ordinary replacement accepted no Archive CAS witness")
			}
		})
	}
}
func TestAnnotationLifecycleRestrictionComparisonPreservesEveryFlag(t *testing.T) {
	value := &pb.SnapshotWithType{SbType: model.SmartBlockType_Page, Snapshot: &pb.ChangeSnapshot{Data: &model.SmartBlockSnapshotBase{Blocks: []*model.Block{{Id: "root", Content: &model.BlockContentOfSmartblock{Smartblock: &model.BlockContentSmartblock{}}}}}}}
	empty := proto.Clone(value).(*pb.SnapshotWithType)
	empty.Snapshot.Data.Blocks[0].Restrictions = &model.BlockRestrictions{}
	if !revisionSnapshotEqual(value, empty) {
		t.Fatal("original nil/all-false restriction normalization rejected")
	}
	for name, restriction := range map[string]*model.BlockRestrictions{"edit": {Edit: true}, "remove": {Remove: true}, "drag": {Drag: true}, "drop": {DropOn: true}} {
		t.Run(name, func(t *testing.T) {
			changed := proto.Clone(empty).(*pb.SnapshotWithType)
			changed.Snapshot.Data.Blocks[0].Restrictions = restriction
			if revisionSnapshotEqual(value, changed) {
				t.Fatal("nonempty original restriction disappeared")
			}
		})
	}
	if value.Snapshot.Data.Blocks[0].Restrictions != nil {
		t.Fatal("comparison mutated input")
	}
}
