package application_test

import (
	"archive/zip"
	"bytes"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"github.com/anyproto/anytype-heart/core/block/simple/base"
	"github.com/anyproto/anytype-heart/pb"
	"io"
	"reflect"
	"slices"
	"sort"
	"strings"
	"testing"
	"time"

	importer "github.com/anyproto/anytype-heart/core/block/import"
	"github.com/anyproto/anytype-heart/core/block/object/objectcreator"
	"github.com/anyproto/anytype-heart/core/domain"
	annotationschema "github.com/anyproto/anytype-heart/core/pinkha/annotationschema/definition"
	torah "github.com/anyproto/anytype-heart/core/pinkha/torah"
	"github.com/anyproto/anytype-heart/pkg/lib/bundle"
	coresb "github.com/anyproto/anytype-heart/pkg/lib/core/smartblock"
	"github.com/anyproto/anytype-heart/pkg/lib/database"
	"github.com/anyproto/anytype-heart/pkg/lib/pb/model"
	"github.com/gogo/protobuf/proto"
)

type nativeLifecycleWire struct {
	AnnotationTypeID    string   `json:"annotation_type_id"`
	AnnotationTypeKey   string   `json:"annotation_type_unique_key"`
	AnnotationTypeHeads []string `json:"annotation_type_heads"`
	nativeRevisionWire
	MutationID          string   `json:"mutation_object_id"`
	BeforeMutationHeads []string `json:"before_mutation_heads"`
	MutationHeads       []string `json:"mutation_heads"`
	Classification      string   `json:"classification"`
	DocumentRole        string   `json:"document_role"`
	DocumentTypeID      string   `json:"document_type_id"`
	DocumentTypeKey     string   `json:"document_type_unique_key"`
	ManifestID          string   `json:"manifest_object_id"`
	ManifestSHA         string   `json:"manifest_sha256"`
	ManifestJSON        string   `json:"manifest_json"`
	ManifestHeads       []string `json:"manifest_heads"`
	PromotionRole       string   `json:"promotion_role"`
	PromotionTypeID     string   `json:"promotion_type_id"`
	PromotionTypeKey    string   `json:"promotion_type_unique_key"`
	PromotionTypeHeads  []string `json:"promotion_type_heads"`
}

func lifecycleNativeCall(t *testing.T, f *ownedClosedFixture, label, operation, root, annotationUUID, role string, base nativeLifecycleWire) (nativeLifecycleWire, error) {
	return lifecycleNativeCallSource(t, f, label, operation, root, annotationUUID, role, base, nil)
}
func lifecycleNativeCallSource(t *testing.T, f *ownedClosedFixture, label, operation, root, annotationUUID, role string, base nativeLifecycleWire, source *ownedClosedSpecimen) (nativeLifecycleWire, error) {
	t.Helper()
	request := map[string]any{"schema": 1, "operation": operation, "target_root_id": root, "annotation_uuid": strings.ToUpper(annotationUUID)}
	switch operation {
	case "read_lifecycle":
		if role != "" {
			request["promotion_role"] = role
		}
	case "read_promoted":
		request["document_role"] = role
	case "archive", "restore", "promote", "revert_promotion", "replace_promoted":
		request["expected_heads"] = base.Heads
		request["expected_root_sha256"] = base.RootSHA
		request["expected_archive_id"] = base.ArchiveID
		request["expected_archive_heads"] = base.ArchiveHeads
		request["expected_is_archived"] = base.IsArchived
		if operation == "promote" || operation == "revert_promotion" || operation == "replace_promoted" {
			if operation == "promote" {
				request["promotion_role"] = role
			} else {
				request["document_role"] = role
			}
			request["expected_annotation_type_id"] = base.AnnotationTypeID
			request["expected_annotation_type_unique_key"] = base.AnnotationTypeKey
			request["expected_annotation_type_heads"] = base.AnnotationTypeHeads
			request["expected_manifest_id"] = base.ManifestID
			request["expected_manifest_sha256"] = base.ManifestSHA
			request["expected_manifest_heads"] = base.ManifestHeads
			request["expected_destination_type_id"] = base.PromotionTypeID
			request["expected_destination_type_unique_key"] = base.PromotionTypeKey
			request["expected_destination_type_heads"] = base.PromotionTypeHeads
		} else if role != "" {
			request["document_role"] = role
		}
	default:
		t.Fatal("invalid test operation")
	}
	sourceRoot, sourceSpace := root, f.spc.Id()
	if source != nil {
		if operation != "replace_promoted" {
			t.Fatal("unexpected saved source")
		}
		request["desired_archive"] = source.Raw
		request["desired_archive_sha256"] = hex.EncodeToString(source.Digest[:])
		sourceRoot, sourceSpace = source.RootID, source.SourceSpace
	}
	raw, err := revisionNativeJSONCall(t, f, label, root, sourceRoot, sourceSpace, request)
	var value nativeLifecycleWire
	ownedClosedNoError(t, json.Unmarshal(raw, &value))
	if err == nil {
		if value.ArchiveID != f.spc.DerivedIDs().Archive || len(value.ArchiveHeads) == 0 || value.IsArchived == nil {
			t.Fatal("actual Archive witness missing")
		}
		if role != "" {
			digest := sha256.Sum256([]byte(value.ManifestJSON))
			if value.ManifestID == "" || len(value.ManifestHeads) == 0 || hex.EncodeToString(digest[:]) != value.ManifestSHA ||
				value.PromotionRole != role || value.PromotionTypeID == "" || value.PromotionTypeKey == "" || len(value.PromotionTypeHeads) == 0 || value.AnnotationTypeID == "" || value.AnnotationTypeKey != annotationschema.TypeUniqueKey || len(value.AnnotationTypeHeads) == 0 {
				t.Fatal("actual original manifest/type observation missing")
			}
			lifecycleNativeSchema(t, value.NativeArchive, value.AnnotationTypeID, value.AnnotationTypeKey)
			lifecycleNativeSchema(t, value.NativeArchive, value.PromotionTypeID, value.PromotionTypeKey)
		}
	}
	return value, err
}
func lifecycleUUID(t *testing.T, s *ownedClosedSpecimen) string {
	t.Helper()
	return domain.NewDetailsFromProto(s.Snapshots[s.RootID].Snapshot.Data.Details).GetString("pinkhaTorahAnnotationUUID")
}
func lifecycleAssertNoEffects(t *testing.T, value nativeLifecycleWire, err error) {
	t.Helper()
	if !errors.Is(err, importer.ErrAnnotationRevisionConflict) || value.Status != "conflict" || value.NativeApplyAttempted || value.NativeWriteObserved {
		t.Fatalf("lifecycle conflict was not an explicit no-effects refusal: %s %v", value.Status, err)
	}
}
func TestOtzariaNativeAnnotationArchiveRestore(t *testing.T) {
	f := newOwnedClosedFixture(t)
	source := f.produce(t, "format")
	root, annotationUUID := source.RootID, lifecycleUUID(t, source)
	before, err := lifecycleNativeCall(t, f, "lifecycle-before", "read_lifecycle", root, annotationUUID, "", nativeLifecycleWire{})
	ownedClosedNoError(t, err)
	if before.Status != "read_lifecycle" || *before.IsArchived || before.NativeApplyAttempted || before.NativeWriteObserved {
		t.Fatal("invalid initial actual read")
	}
	archived, err := lifecycleNativeCall(t, f, "archive", "archive", root, annotationUUID, "", before)
	ownedClosedNoError(t, err)
	if archived.Status != "archived" || !*archived.IsArchived || !archived.NativeApplyAttempted || !archived.NativeWriteObserved ||
		archived.MutationID != before.ArchiveID || slices.Equal(archived.ArchiveHeads, before.ArchiveHeads) ||
		!slices.Equal(archived.Heads, before.Heads) || archived.RootSHA != before.RootSHA {
		t.Fatal("archive changed content or lacks actual collection mutation")
	}
	strict, strictErr := revisionNativeCall(t, f, "archived-strict-read", root, annotationUUID, nil, nativeRevisionWire{})
	if strictErr == nil || strict.NativeApplyAttempted || strict.NativeWriteObserved {
		t.Fatal("ordinary reader accepted archived Annotation")
	}
	staleReplace, replaceErr := revisionNativeCall(t, f, "archive-invalidates-saved-update", root, annotationUUID, source, before.nativeRevisionWire)
	if !errors.Is(replaceErr, importer.ErrAnnotationRevisionConflict) || staleReplace.NativeApplyAttempted || staleReplace.NativeWriteObserved {
		t.Fatal("Archive change was not part of root update CAS")
	}
	freshArchived, replaceErr := revisionNativeCall(t, f, "archived-fresh-update-refused", root, annotationUUID, source, archived.nativeRevisionWire)
	if replaceErr == nil || freshArchived.NativeApplyAttempted || freshArchived.NativeWriteObserved {
		t.Fatal("fresh archived token permitted ordinary body update")
	}
	observed, err := lifecycleNativeCall(t, f, "archived-read", "read_lifecycle", root, annotationUUID, "", nativeLifecycleWire{})
	ownedClosedNoError(t, err)
	if !*observed.IsArchived || observed.RootSHA != before.RootSHA {
		t.Fatal("archived Annotation could not be read")
	}
	again, err := lifecycleNativeCall(t, f, "archive-idempotent", "archive", root, annotationUUID, "", observed)
	ownedClosedNoError(t, err)
	if again.Status != "unchanged" || again.NativeApplyAttempted || again.NativeWriteObserved {
		t.Fatal("idempotent archive mutated")
	}
	stale, err := lifecycleNativeCall(t, f, "stale-root-archive", "restore", root, annotationUUID, "", before)
	lifecycleAssertNoEffects(t, stale, err)
	restored, err := lifecycleNativeCall(t, f, "restore", "restore", root, annotationUUID, "", again)
	ownedClosedNoError(t, err)
	if restored.Status != "restored" || *restored.IsArchived || !restored.NativeApplyAttempted || !restored.NativeWriteObserved ||
		!slices.Equal(restored.Heads, before.Heads) || restored.RootSHA != before.RootSHA {
		t.Fatal("restore did not preserve the original rich object")
	}
	stale, err = lifecycleNativeCall(t, f, "stale-after-cycle", "archive", root, annotationUUID, "", before)
	lifecycleAssertNoEffects(t, stale, err)
	// An unrelated original Archive mutation also invalidates a captured token.
	second := f.annotation(t, "Another actual original Annotation")
	secondRead, err := lifecycleNativeCall(t, f, "second-read", "read_lifecycle", second, f.detailsUUID(t, second), "", nativeLifecycleWire{})
	ownedClosedNoError(t, err)
	_, err = lifecycleNativeCall(t, f, "second-archive", "archive", second, f.detailsUUID(t, second), "", secondRead)
	ownedClosedNoError(t, err)
	stale, err = lifecycleNativeCall(t, f, "other-archive-change", "archive", root, annotationUUID, "", restored)
	lifecycleAssertNoEffects(t, stale, err)
	current, err := lifecycleNativeCall(t, f, "final-read", "read_lifecycle", root, annotationUUID, "", nativeLifecycleWire{})
	ownedClosedNoError(t, err)
	if current.RootSHA != before.RootSHA || *current.IsArchived || !slices.Equal(current.Heads, before.Heads) {
		t.Fatal("refused lifecycle intent altered the root")
	}
	f.receipt(t, "native-archive-restore-acceptance.json", map[string]any{
		"actual_native_archive_collection_apply": true, "root_and_complete_rich_content_unchanged": true,
		"read_archived_annotation": true, "archive_restore_idempotence": true, "root_unchanged_archive_cas_conflict": true,
		"unrelated_archive_change_conflicts": true, "original_projection_observed": true,
		"remote_network_ack": false, "permanent_purge": false,
	})
}
func (f *ownedClosedFixture) detailsUUID(t *testing.T, id string) string {
	t.Helper()
	details, err := f.store.SpaceIndex(f.spc.Id()).GetDetails(id)
	ownedClosedNoError(t, err)
	if details == nil {
		t.Fatal("actual object details missing")
	}
	value := details.GetString("pinkhaTorahAnnotationUUID")
	if value == "" {
		t.Fatal("actual UUID missing")
	}
	return value
}

type nativeLifecycleManifest struct {
	ID, Raw     string
	Types, Keys map[string]string
}

func lifecycleCreate(t *testing.T, f *ownedClosedFixture, key domain.TypeKey, name string, values map[domain.RelationKey]domain.Value) (string, *domain.Details) {
	t.Helper()
	d := domain.NewDetails()
	d.SetString(bundle.RelationKeyName, name)
	for k, v := range values {
		d.Set(k, v)
	}
	id, created, err := f.creator.CreateObject(f.ctx, f.spc.Id(), objectcreator.CreateObjectRequest{ObjectTypeKey: key, Details: d})
	ownedClosedNoError(t, err)
	if id == "" || created == nil {
		t.Fatal("original native creator returned no object")
	}
	return id, created
}
func lifecycleOriginalManifest(t *testing.T, f *ownedClosedFixture) nativeLifecycleManifest {
	t.Helper()
	result := nativeLifecycleManifest{Types: map[string]string{}, Keys: map[string]string{}}
	templates := map[string]string{}
	for _, role := range []string{"chiddush", "article", "research"} {
		id, d := lifecycleCreate(t, f, bundle.TypeKeyObjectType, "Native "+role, map[domain.RelationKey]domain.Value{bundle.RelationKeyRecommendedLayout: domain.Int64(model.ObjectType_basic)})
		result.Types[role], result.Keys[role] = id, d.GetString(bundle.RelationKeyUniqueKey)
		template, _ := lifecycleCreate(t, f, bundle.TypeKeyTemplate, "Default "+role, map[domain.RelationKey]domain.Value{bundle.RelationKeyTargetObjectType: domain.String(id)})
		templates[role] = template
	}
	canonical, cd := lifecycleCreate(t, f, bundle.TypeKeyRelation, "Document associations", map[domain.RelationKey]domain.Value{bundle.RelationKeyRelationFormat: domain.Int64(model.RelationFormat_longtext)})
	parent, pd := lifecycleCreate(t, f, bundle.TypeKeyRelation, "Parent", map[domain.RelationKey]domain.Value{bundle.RelationKeyRelationFormat: domain.Int64(model.RelationFormat_object)})
	order, od := lifecycleCreate(t, f, bundle.TypeKeyRelation, "Order", map[domain.RelationKey]domain.Value{bundle.RelationKeyRelationFormat: domain.Int64(model.RelationFormat_longtext)})
	folder, _ := lifecycleCreate(t, f, bundle.TypeKeyObjectType, "Folder", nil)
	bookFolder, _ := lifecycleCreate(t, f, bundle.TypeKeyObjectType, "Book folder", nil)
	raw, err := json.Marshal(map[string]any{
		"schemaVersion": 1, "spaceId": f.spc.Id(), "provisioningState": "complete",
		"documentAssociationsPropertyId": canonical, "documentAssociationsPropertyKey": cd.GetString(bundle.RelationKeyRelationKey),
		"parentPropertyId": parent, "parentPropertyKey": pd.GetString(bundle.RelationKeyRelationKey),
		"orderPropertyId": order, "orderPropertyKey": od.GetString(bundle.RelationKeyRelationKey),
		"folderTypeId": folder, "bookFolderTypeId": bookFolder, "registeredDocumentTypes": result.Types, "defaultTemplateIds": templates,
	})
	ownedClosedNoError(t, err)
	result.Raw = string(raw)
	result.ID, _ = lifecycleCreate(t, f, bundle.TypeKeyPage, torah.ManifestUniqueKey, map[domain.RelationKey]domain.Value{bundle.RelationKeyDescription: domain.String(result.Raw)})
	// Wait for the original indexing pipeline, never fabricate an index entry.
	deadline := time.Now().Add(10 * time.Second)
	for {
		rows, err := f.store.SpaceIndex(f.spc.Id()).QueryRaw(&database.Filters{FilterObj: database.FilterEq{Key: bundle.RelationKeyName, Value: domain.String(torah.ManifestUniqueKey)}}, 2, 0)
		ownedClosedNoError(t, err)
		if len(rows) == 1 && rows[0].Details.GetString(bundle.RelationKeyId) == result.ID {
			return result
		}
		if time.Now().After(deadline) {
			t.Fatal("actual manifest index did not converge")
		}
		select {
		case <-f.ctx.Done():
			t.Fatal(f.ctx.Err())
		case <-time.After(20 * time.Millisecond):
		}
	}
}
func lifecycleQueryContains(t *testing.T, f *ownedClosedFixture, id string, condition model.BlockContentDataviewFilterCondition) bool {
	t.Helper()
	rows, err := f.store.SpaceIndex(f.spc.Id()).Query(database.Query{Filters: []database.FilterRequest{
		{RelationKey: bundle.RelationKeyId, Condition: model.BlockContentDataviewFilter_Equal, Value: domain.String(id)},
		{RelationKey: "type.uniqueKey", Condition: condition, Value: domain.String(annotationschema.TypeUniqueKey)},
	}, Limit: 2})
	ownedClosedNoError(t, err)
	return len(rows) == 1 && rows[0].Details.GetString(bundle.RelationKeyId) == id
}
func lifecycleQueryExpect(t *testing.T, f *ownedClosedFixture, id string, include bool) {
	t.Helper()
	deadline := time.Now().Add(10 * time.Second)
	for {
		hiddenDefault := lifecycleQueryContains(t, f, id, model.BlockContentDataviewFilter_NotEqual)
		explicitAnnotation := lifecycleQueryContains(t, f, id, model.BlockContentDataviewFilter_Equal)
		if hiddenDefault == !include && explicitAnnotation == include {
			return
		}
		if time.Now().After(deadline) {
			t.Fatalf("actual nested type.uniqueKey index differs: default=%v explicit=%v expectedAnnotation=%v", hiddenDefault, explicitAnnotation, include)
		}
		select {
		case <-f.ctx.Done():
			t.Fatal(f.ctx.Err())
		case <-time.After(20 * time.Millisecond):
		}
	}
}
func TestOtzariaNativeAnnotationPromotionAndVisibility(t *testing.T) {
	f := newOwnedClosedFixture(t)
	manifest := lifecycleOriginalManifest(t, f)
	for _, role := range []string{"chiddush", "article", "research"} {
		t.Run(role, func(t *testing.T) {
			source := &ownedClosedSpecimen{Kind: "promotion-" + role, RootID: f.annotation(t, "Native promotion "+role), Expected: map[string]*model.Block{}}
			f.text(t, source, source.RootID, "", "Native heading", model.BlockContentText_Header2, nil)
			f.text(t, source, source.RootID, "", "Saved native rich source", model.BlockContentText_Paragraph, &model.BlockContentTextMarks{Marks: []*model.BlockContentTextMark{
				{Type: model.BlockContentTextMark_Link, Param: "https://example.org/native-source", Range: &model.Range{From: 0, To: 5}},
				{Type: model.BlockContentTextMark_Bold, Range: &model.Range{From: 6, To: 12}},
			}})
			f.export(t, source)
			root, annotationUUID := source.RootID, lifecycleUUID(t, source)
			// Actual original materialization into another Space supplies the saved
			// local Annotation input; no protobuf archive is fabricated for the update.
			local := f.target(t, "promoted-local-"+role, source)
			localOp, stage := local.prepare(t, source)
			local.start(localOp)
			imported := local.wait(t, role+"-local-materialized", localOp)
			local.stageRemoved(t, stage)
			local.assertRoundTrip(t, source, imported)
			mappings, ok := imported.NativeMappingObservation()
			if !ok {
				t.Fatal("local mapping missing")
			}
			localRoot := ""
			for _, row := range mappings.SourceAssignments() {
				if row.SourceObjectID == source.RootID {
					localRoot = row.NativeID
				}
			}
			if localRoot == "" || localRoot == source.RootID {
				t.Fatal("local root not materialized")
			}
			saved := &ownedClosedSpecimen{Kind: role + "-saved-local-document-input", RootID: localRoot, Expected: map[string]*model.Block{}}
			added := local.text(t, saved, localRoot, "", "Explicit saved Document replacement", model.BlockContentText_Paragraph, &model.BlockContentTextMarks{Marks: []*model.BlockContentTextMark{{Type: model.BlockContentTextMark_Bold, Range: &model.Range{From: 0, To: 8}}}})
			local.export(t, saved)
			lifecycleQueryExpect(t, f, root, true)
			read, err := lifecycleNativeCall(t, f, role+"-promotion-read", "read_lifecycle", root, annotationUUID, role, nativeLifecycleWire{})
			ownedClosedNoError(t, err)
			if read.ManifestID != manifest.ID || read.ManifestJSON != manifest.Raw || read.PromotionTypeID != manifest.Types[role] || read.PromotionTypeKey != manifest.Keys[role] {
				t.Fatal("promotion did not bind the actual original manifest role")
			}
			tampered := read
			tampered.PromotionTypeID = manifest.Types[map[string]string{"chiddush": "article", "article": "research", "research": "chiddush"}[role]]
			refused, err := lifecycleNativeCall(t, f, role+"-wrong-role-witness", "promote", root, annotationUUID, role, tampered)
			lifecycleAssertNoEffects(t, refused, err)
			promoted, err := lifecycleNativeCall(t, f, role+"-promoted", "promote", root, annotationUUID, role, read)
			ownedClosedNoError(t, err)
			if promoted.Status != "promoted" || !promoted.NativeApplyAttempted || !promoted.NativeWriteObserved || promoted.RootID != root ||
				promoted.DocumentRole != role || promoted.DocumentTypeID != manifest.Types[role] || promoted.DocumentTypeKey != manifest.Keys[role] ||
				promoted.Classification != "promoted_document" || slices.Equal(promoted.Heads, read.Heads) {
				t.Fatal("missing actual same-object promotion")
			}
			oldRoot := revisionNativeRoot(t, read.NativeArchive, f.spc.Id(), root)
			newRoot := revisionNativeRoot(t, promoted.NativeArchive, f.spc.Id(), root)
			if !reflect.DeepEqual(lifecycleRichBlocks(t, oldRoot.Snapshot.Data.Blocks), lifecycleRichBlocks(t, newRoot.Snapshot.Data.Blocks)) {
				t.Fatal("promotion changed rich block/mark/anchor inventory")
			}
			oldDetails, newDetails := domain.NewDetailsFromProto(oldRoot.Snapshot.Data.Details), domain.NewDetailsFromProto(newRoot.Snapshot.Data.Details)
			for _, key := range []domain.RelationKey{"pinkhaTorahAnnotationUUID", "pinkhaTorahAnnotationNamespace", "pinkhaTorahAnnotationCreationDestination", "pinkhaTorahAnnotationCreationAccount", "pinkhaTorahAnnotationCreationSpace"} {
				if !oldDetails.Get(key).Equal(newDetails.Get(key)) {
					t.Fatalf("promotion changed identity %s", key)
				}
			}
			if newDetails.GetString("pinkhaTorahAnnotationClassification") != role {
				t.Fatal("original role classification missing")
			}
			if len(newRoot.Snapshot.Data.ObjectTypes) != 1 || newRoot.Snapshot.Data.ObjectTypes[0] != manifest.Keys[role] {
				t.Fatal("original native Document type missing")
			}
			// A promoted Document never becomes acceptable to the strict Annotation reader.
			strict, err := revisionNativeCall(t, f, role+"-strict-refusal", root, annotationUUID, nil, nativeRevisionWire{})
			if err == nil || strict.NativeApplyAttempted || strict.NativeWriteObserved {
				t.Fatal("promoted Document weakened Annotation verifier")
			}
			observed, err := lifecycleNativeCall(t, f, role+"-promoted-read", "read_promoted", root, annotationUUID, role, nativeLifecycleWire{})
			ownedClosedNoError(t, err)
			if observed.RootSHA != promoted.RootSHA || !slices.Equal(observed.Heads, promoted.Heads) {
				t.Fatal("separate promoted Document read differs")
			}
			lifecycleQueryExpect(t, f, root, false)
			updated, err := lifecycleNativeCallSource(t, f, role+"-saved-document-update", "replace_promoted", root, annotationUUID, role, observed, saved)
			ownedClosedNoError(t, err)
			if updated.Status != "applied" || !updated.NativeApplyAttempted || !updated.NativeWriteObserved || updated.RootID != root || updated.DocumentRole != role || updated.MutationID != root {
				t.Fatal("actual promoted replacement missing")
			}
			updatedRoot := revisionNativeRoot(t, updated.NativeArchive, f.spc.Id(), root)
			expectedBlocks := lifecycleRichBlocks(t, saved.Snapshots[saved.RootID].Snapshot.Data.Blocks)
			for _, b := range expectedBlocks {
				if b.Id == saved.RootID {
					b.Id = root
				}
				for i, id := range b.ChildrenIds {
					if id == saved.RootID {
						b.ChildrenIds[i] = root
					}
				}
			}
			if !reflect.DeepEqual(lifecycleRichBlocks(t, expectedBlocks), lifecycleRichBlocks(t, updatedRoot.Snapshot.Data.Blocks)) {
				t.Fatal("promoted replacement lost saved rich content or stable child IDs")
			}
			found := false
			for _, b := range updatedRoot.Snapshot.Data.Blocks {
				if b.Id == added && b.GetText() != nil && b.GetText().Text == saved.Expected[added].GetText().Text {
					found = true
				}
			}
			if !found {
				t.Fatal("saved rich addition missing")
			}
			if domain.NewDetailsFromProto(updatedRoot.Snapshot.Data.Details).GetString("pinkhaTorahAnnotationClassification") != role || len(updatedRoot.Snapshot.Data.ObjectTypes) != 1 || updatedRoot.Snapshot.Data.ObjectTypes[0] != manifest.Keys[role] {
				t.Fatal("body update changed actual Document role")
			}
			conflict, conflictErr := lifecycleNativeCallSource(t, f, role+"-stale-document-update", "replace_promoted", root, annotationUUID, role, observed, saved)
			lifecycleAssertNoEffects(t, conflict, conflictErr)
			observed = updated
			archived, err := lifecycleNativeCall(t, f, role+"-document-archive", "archive", root, annotationUUID, role, observed)
			ownedClosedNoError(t, err)
			if !*archived.IsArchived || archived.DocumentRole != role {
				t.Fatal("promoted archive lost classification")
			}
			archivedRead, err := lifecycleNativeCall(t, f, role+"-archived-document-read", "read_promoted", root, annotationUUID, role, nativeLifecycleWire{})
			ownedClosedNoError(t, err)
			restored, err := lifecycleNativeCall(t, f, role+"-document-restore", "restore", root, annotationUUID, role, archivedRead)
			ownedClosedNoError(t, err)
			if *restored.IsArchived || restored.RootSHA != updated.RootSHA {
				t.Fatal("promoted restore changed saved body")
			}
			reverted, err := lifecycleNativeCall(t, f, role+"-revert-promotion", "revert_promotion", root, annotationUUID, role, restored)
			ownedClosedNoError(t, err)
			if reverted.Status != "reverted" || reverted.Classification != "annotation" || reverted.DocumentRole != "" || reverted.RootID != root || !reverted.NativeApplyAttempted || !reverted.NativeWriteObserved {
				t.Fatal("same-object original Annotation revert missing")
			}
			revertedRoot := revisionNativeRoot(t, reverted.NativeArchive, f.spc.Id(), root)
			if !reflect.DeepEqual(lifecycleRichBlocks(t, updatedRoot.Snapshot.Data.Blocks), lifecycleRichBlocks(t, revertedRoot.Snapshot.Data.Blocks)) {
				t.Fatal("revert changed saved payload")
			}
			if len(revertedRoot.Snapshot.Data.ObjectTypes) != 1 || revertedRoot.Snapshot.Data.ObjectTypes[0] != annotationschema.TypeUniqueKey || domain.NewDetailsFromProto(revertedRoot.Snapshot.Data.Details).GetString("pinkhaTorahAnnotationClassification") != "annotation" {
				t.Fatal("registered original Annotation type/classification not restored")
			}
			strictAgain, err := revisionNativeCall(t, f, role+"-reverted-strict-read", root, annotationUUID, nil, nativeRevisionWire{})
			ownedClosedNoError(t, err)
			if strictAgain.RootSHA != reverted.RootSHA {
				t.Fatal("strict Annotation read after revert differs")
			}
			wrongDocument, wrongErr := lifecycleNativeCall(t, f, role+"-reverted-document-refusal", "read_promoted", root, annotationUUID, role, nativeLifecycleWire{})
			if wrongErr == nil || wrongDocument.NativeApplyAttempted || wrongDocument.NativeWriteObserved {
				t.Fatal("reverted Annotation accepted as Document")
			}
			lifecycleQueryExpect(t, f, root, true)
		})
	}
	f.receipt(t, "native-promotion-visibility-acceptance.json", map[string]any{
		"actual_original_manifest_and_role_types": true, "all_three_document_roles": true, "same_root_and_annotation_uuid": true,
		"rich_blocks_marks_links_and_creation_identity_preserved": true, "wrong_role_witness_no_effect_conflict": true,
		"separate_promoted_verifier": true, "saved_original_annotation_updates_promoted_document": true, "promoted_update_stale_conflict_no_effects": true, "same_object_revert_to_registered_annotation": true, "promoted_archive_restore_and_read": true,
		"actual_native_nested_type_unique_key_default_exclusion_and_explicit_inclusion": true,
		"swift_visibility_callers_verified":                                             false, "original_ui_visibility_test": false, "remote_network_ack": false,
	})
}

func lifecycleRichBlocks(t *testing.T, blocks []*model.Block) []*model.Block {
	t.Helper()
	out := make([]*model.Block, 0, len(blocks))
	seen := map[string]bool{}
	for _, block := range blocks {
		if block == nil || block.Id == "" || seen[block.Id] {
			t.Fatal("invalid native block inventory")
		}
		seen[block.Id] = true
		value := proto.Clone(block).(*model.Block)
		twin := proto.Clone(value).(*model.Block)
		changes, err := base.NewBase(value).Diff("", base.NewBase(twin))
		ownedClosedNoError(t, err)
		if len(changes) != 0 {
			t.Fatal("original self comparison changed content")
		}
		if text := value.GetText(); text != nil && text.Marks != nil {
			sort.SliceStable(text.Marks.Marks, func(i, j int) bool {
				a, err := proto.Marshal(text.Marks.Marks[i])
				ownedClosedNoError(t, err)
				b, err := proto.Marshal(text.Marks.Marks[j])
				ownedClosedNoError(t, err)
				return bytes.Compare(a, b) < 0
			})
		}
		out = append(out, value)
	}
	sort.Slice(out, func(i, j int) bool { return out[i].Id < out[j].Id })
	return out
}

// A receipt's type authority is also present in the genuine original ZIP.
func lifecycleNativeSchema(t *testing.T, raw []byte, id, key string) {
	t.Helper()
	z, err := zip.NewReader(bytes.NewReader(raw), int64(len(raw)))
	ownedClosedNoError(t, err)
	count := 0
	for _, entry := range z.File {
		if entry.Name != "types/"+id+".pb" && entry.Name != "objects/"+id+".pb" {
			continue
		}
		r, err := entry.Open()
		ownedClosedNoError(t, err)
		data, err := io.ReadAll(r)
		ownedClosedNoError(t, err)
		ownedClosedNoError(t, r.Close())
		value := &pb.SnapshotWithType{}
		ownedClosedNoError(t, value.Unmarshal(data))
		expected, keyErr := domain.UnmarshalUniqueKey(key)
		if keyErr != nil || expected.SmartblockType() != coresb.SmartBlockTypeObjectType ||
			value.SbType != expected.SmartblockType().ToProto() || value.Snapshot == nil || value.Snapshot.Data == nil ||
			value.Snapshot.Data.Key != expected.InternalKey() {
			t.Fatal("exported native type authority differs")
		}
		count++
	}
	if count != 1 {
		t.Fatalf("native type %s missing or repeated in genuine ZIP", id)
	}
}
