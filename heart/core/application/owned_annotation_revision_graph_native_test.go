package application_test

import (
	"archive/zip"
	"bytes"
	"encoding/json"
	"io"
	"os"
	"path/filepath"
	"reflect"
	"slices"
	"testing"

	"github.com/anyproto/anytype-heart/core/block"
	"github.com/anyproto/anytype-heart/core/domain"
	"github.com/anyproto/anytype-heart/core/domain/objectorigin"
	"github.com/anyproto/anytype-heart/pb"
	"github.com/anyproto/anytype-heart/pkg/lib/bundle"
	"github.com/anyproto/anytype-heart/pkg/lib/database"
	"github.com/anyproto/anytype-heart/pkg/lib/pb/model"
	"github.com/gogo/protobuf/proto"
)

func graphImportedIDs(t *testing.T, f *ownedClosedFixture, source string) []string {
	t.Helper()
	rows, err := f.store.SpaceIndex(f.spc.Id()).QueryRaw(&database.Filters{FilterObj: database.FiltersOr{
		database.FilterEq{Key: bundle.RelationKeyOldAnytypeID, Value: domain.String(source)},
		database.FilterEq{Key: bundle.RelationKeyId, Value: domain.String(source)},
	}}, 0, 0)
	ownedClosedNoError(t, err)
	ids := make([]string, 0, len(rows))
	for _, row := range rows {
		ids = append(ids, row.Details.GetString(bundle.RelationKeyId))
	}
	return ids
}

func TestOtzariaNativeConditionalAnnotationGraphExpansion(t *testing.T) {
	f := newOwnedClosedFixture(t)
	source := f.produce(t, "format")
	target := f.target(t, "graph-revision", source)
	operation, stage := target.prepare(t, source)
	target.start(operation)
	imported := target.wait(t, "graph-initial-import", operation)
	target.stageRemoved(t, stage)
	target.assertRoundTrip(t, source, imported)
	mapping, ok := imported.NativeMappingObservation()
	if !ok {
		t.Fatal("initial native mapping absent")
	}
	root := ""
	for _, row := range mapping.SourceAssignments() {
		if row.SourceObjectID == source.RootID {
			root = row.NativeID
		}
	}
	if root == "" || root == source.RootID {
		t.Fatal("initial native root identity")
	}
	annotationUUID := lifecycleUUID(t, source)
	initial, err := revisionNativeCall(t, target, "graph-before", root, annotationUUID, nil, nativeRevisionWire{})
	ownedClosedNoError(t, err)
	readonly := target.readOnlyHeads(t, source)
	desired := *source
	desired.Kind = "graph-saved"
	desired.Expected = map[string]*model.Block{}
	for id, value := range source.Expected {
		desired.Expected[id] = value
	}
	desired.LinkedID = f.annotation(t, "New native referenced annotation")
	childBlock := f.text(t, &desired, desired.LinkedID, "", "New referenced native body", model.BlockContentText_Paragraph,
		&model.BlockContentTextMarks{Marks: []*model.BlockContentTextMark{{Type: model.BlockContentTextMark_Bold, Range: &model.Range{From: 0, To: 3}}}})
	linkBlock := f.expectedBlock(t, &desired, source.RootID, "", &model.Block{Content: &model.BlockContentOfLink{Link: &model.BlockContentLink{TargetBlockId: desired.LinkedID}}})
	desired.AttachmentBytes = []byte("New native attachment, exact bytes\nHebrew and English graph witness\n")
	input := filepath.Join(f.directory, "graph-new-attachment.txt")
	ownedClosedNoError(t, os.WriteFile(input, desired.AttachmentBytes, 0600))
	fileID, kind, _, err := f.blocks.UploadFile(f.ctx, f.spc.Id(), block.FileUploadRequest{
		RpcFileUploadRequest: pb.RpcFileUploadRequest{SpaceId: f.spc.Id(), LocalPath: input, Type: model.BlockContentFile_File, Style: model.BlockContentFile_Link, CreatedInContext: source.RootID},
		ObjectOrigin:         objectorigin.None(), Name: "graph-new-attachment.txt",
	})
	ownedClosedNoError(t, err)
	if fileID == "" {
		t.Fatal("original file upload did not return identity")
	}
	desired.AttachmentID = fileID
	fileBlock := f.expectedBlock(t, &desired, source.RootID, "", &model.Block{Content: &model.BlockContentOfFile{File: &model.BlockContentFile{
		TargetObjectId: fileID, Type: kind, State: model.BlockContentFile_Done, Style: model.BlockContentFile_Link, Name: "graph-new-attachment.txt", Size_: int64(len(desired.AttachmentBytes)),
	}}})
	anchorBlock := f.text(t, &desired, source.RootID, "", "source anchor", model.BlockContentText_Paragraph,
		&model.BlockContentTextMarks{Marks: []*model.BlockContentTextMark{{Type: model.BlockContentTextMark_Link, Param: "https://example.org/book/1#source-anchor", Range: &model.Range{From: 0, To: 6}}}})
	f.export(t, &desired)
	// An actual independent original write makes the old root token stale.
	target.text(t, &ownedClosedSpecimen{Expected: map[string]*model.Block{}}, root, "", "Independent native peer state", model.BlockContentText_Paragraph, nil)
	beforeConflict := target.pageHeads(t, root)
	refused, err := revisionNativeCall(t, target, "graph-stale", root, annotationUUID, &desired, initial)
	lifecycleAssertNoEffects(t, nativeLifecycleWire{nativeRevisionWire: refused}, err)
	if !slices.Equal(beforeConflict, target.pageHeads(t, root)) || len(graphImportedIDs(t, target, desired.LinkedID)) != 0 || len(graphImportedIDs(t, target, fileID)) != 0 {
		t.Fatal("stale token created a dependency or changed native root")
	}
	fresh, err := revisionNativeCall(t, target, "graph-fresh", root, annotationUUID, nil, nativeRevisionWire{})
	ownedClosedNoError(t, err)
	applied, err := revisionNativeCall(t, target, "graph-applied", root, annotationUUID, &desired, fresh)
	ownedClosedNoError(t, err)
	if applied.Status != "applied" || !applied.NativeApplyAttempted || !applied.NativeWriteObserved || applied.RootID != root {
		t.Fatal("full original graph update was not confirmed")
	}
	raw, err := os.ReadFile(filepath.Join(target.evidence, "graph-applied-revision.json"))
	ownedClosedNoError(t, err)
	var result struct {
		Mappings []struct {
			SourceSpaceID  string `json:"source_space_id"`
			SourceObjectID string `json:"source_object_id"`
			ObjectID       string `json:"object_id"`
		} `json:"mappings"`
	}
	ownedClosedNoError(t, json.Unmarshal(raw, &result))
	ids := map[string]string{}
	seen := map[string]bool{}
	for _, row := range result.Mappings {
		if row.SourceSpaceID != desired.SourceSpace || row.SourceObjectID == "" || row.ObjectID == "" || ids[row.SourceObjectID] != "" || seen[row.ObjectID] {
			t.Fatal("incomplete/non-injective native graph mapping")
		}
		ids[row.SourceObjectID] = row.ObjectID
		seen[row.ObjectID] = true
	}
	if len(ids) != len(desired.Snapshots) || ids[desired.RootID] != root || ids[desired.LinkedID] == "" || ids[desired.LinkedID] == desired.LinkedID || ids[fileID] == "" || ids[fileID] == fileID {
		t.Fatal("fresh original dependency assignment missing")
	}
	actual := revisionNativeRoot(t, applied.NativeArchive, target.spc.Id(), root)
	blocks := map[string]*model.Block{}
	for _, b := range actual.Snapshot.Data.Blocks {
		blocks[b.Id] = b
	}
	for id := range source.Expected {
		if blocks[id] == nil {
			t.Fatal("existing child block identity lost")
		}
	}
	if blocks[linkBlock] == nil || blocks[linkBlock].GetLink() == nil || blocks[linkBlock].GetLink().TargetBlockId != ids[desired.LinkedID] {
		t.Fatal("new linked object not mapped in actual root")
	}
	if blocks[fileBlock] == nil || blocks[fileBlock].GetFile() == nil || blocks[fileBlock].GetFile().TargetObjectId != ids[fileID] {
		t.Fatal("new original file reference missing")
	}
	if blocks[anchorBlock] == nil || !bytes.Equal(mustGraphBlock(t, blocks[anchorBlock]), mustGraphBlock(t, desired.Expected[anchorBlock])) {
		t.Fatal("text anchor/source link changed")
	}
	child := revisionNativeRoot(t, applied.NativeArchive, target.spc.Id(), ids[desired.LinkedID])
	found := false
	for _, b := range child.Snapshot.Data.Blocks {
		if b.Id == childBlock {
			found = bytes.Equal(mustGraphBlock(t, b), mustGraphBlock(t, desired.Expected[childBlock]))
		}
	}
	if !found {
		t.Fatal("new annotation rich body/mark identity differs")
	}
	archive, err := zip.NewReader(bytes.NewReader(applied.NativeArchive), int64(len(applied.NativeArchive)))
	ownedClosedNoError(t, err)
	binaryCount := 0
	for _, entry := range archive.File {
		if entry.FileInfo().IsDir() {
			continue
		}
		reader, err := entry.Open()
		ownedClosedNoError(t, err)
		data, err := io.ReadAll(reader)
		ownedClosedNoError(t, err)
		ownedClosedNoError(t, reader.Close())
		if bytes.Equal(data, desired.AttachmentBytes) {
			binaryCount++
		}
	}
	if binaryCount != 1 {
		t.Fatal("exact uploaded file bytes missing or repeated")
	}
	if !reflect.DeepEqual(readonly, target.readOnlyHeads(t, source)) {
		t.Fatal("readonly native schema changed")
	}
	reopened, err := revisionNativeCall(t, target, "graph-reopen", root, annotationUUID, nil, nativeRevisionWire{})
	ownedClosedNoError(t, err)
	if reopened.RootSHA != applied.RootSHA || !slices.Equal(reopened.Heads, applied.Heads) {
		t.Fatal("reopened graph differs")
	}
	unchanged, err := revisionNativeCall(t, target, "graph-idempotent", root, annotationUUID, &desired, reopened)
	ownedClosedNoError(t, err)
	if unchanged.Status != "unchanged" || unchanged.NativeApplyAttempted || unchanged.NativeWriteObserved {
		t.Fatal("same saved graph created duplicate dependencies")
	}
	if len(graphImportedIDs(t, target, desired.LinkedID)) != 1 || len(graphImportedIDs(t, target, fileID)) != 1 {
		t.Fatal("duplicate native dependency")
	}
	target.receipt(t, "conditional-native-graph-acceptance.json", map[string]any{
		"original_converter_provider_fresh_creator_and_file_uploader": true, "stable_original_root_and_prior_child_ids": true,
		"new_referenced_annotation_rich_body": true, "new_file_exact_bytes": true, "complete_injective_actual_mapping": true,
		"source_link_and_text_anchor_preserved": true, "stale_root_refused_before_dependency_creation": true,
		"same_saved_graph_no_duplicate_or_apply": true, "readonly_schema_heads_unchanged": true,
		"independent_remote_network_ack": false, "cold_account_reopen": false,
	})
}

func mustGraphBlock(t *testing.T, b *model.Block) []byte {
	t.Helper()
	canonical := lifecycleRichBlocks(t, []*model.Block{b})
	raw, err := proto.Marshal(canonical[0])
	ownedClosedNoError(t, err)
	return raw
}
