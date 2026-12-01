package importer

import (
	"errors"
	"sort"
	"strings"

	"github.com/gogo/protobuf/proto"
	"github.com/google/uuid"

	"github.com/anyproto/anytype-heart/core/block/cache"
	"github.com/anyproto/anytype-heart/core/block/editor/smartblock"
	"github.com/anyproto/anytype-heart/core/block/editor/state"
	"github.com/anyproto/anytype-heart/core/block/editor/template"
	"github.com/anyproto/anytype-heart/core/block/import/common"
	"github.com/anyproto/anytype-heart/core/block/restriction"
	"github.com/anyproto/anytype-heart/core/block/simple"
	"github.com/anyproto/anytype-heart/core/converter/pbc"
	"github.com/anyproto/anytype-heart/core/domain"
	"github.com/anyproto/anytype-heart/pb"
	"github.com/anyproto/anytype-heart/pkg/lib/bundle"
	coresb "github.com/anyproto/anytype-heart/pkg/lib/core/smartblock"
	"github.com/anyproto/anytype-heart/pkg/lib/localstore/addr"
	"github.com/anyproto/anytype-heart/pkg/lib/pb/model"
)

// Resolve only identities actually present in the prior original export or
// the original registered schema. Missing page/file members are left unassigned
// for the ORIGINAL provider and fresh creator, never fabricated or reused.
func (o *OwnedAnnotationRevisionOperation) resolveReplacementIDs(target *ownedAnnotationArchive) (map[string]string, map[domain.RelationKey]int32, error) {
	g := o.owner
	ids := make(map[string]string)
	targets := make(map[string]string)
	formats := make(map[domain.RelationKey]int32)
	targetFiles := make(map[string]ownedAnnotationArchiveMember)
	for _, member := range target.members {
		if member.Kind == "file" {
			targetFiles[member.Name] = member
		}
	}
	for _, sourceID := range g.order {
		plan := g.members[sourceID]
		targetID := plan.expectedTarget
		switch plan.role {
		case ownedAnnotationFreshPage:
			if sourceID == o.sourceRootID {
				targetID = o.request.TargetRootID
			} else {
				sourceDetails := domain.NewDetailsFromProto(plan.snapshot.Snapshot.Data.Details)
				sourceUUID, err := uuid.Parse(sourceDetails.GetString("pinkhaTorahAnnotationUUID"))
				if err != nil || sourceUUID == uuid.Nil {
					return nil, nil, ErrAnnotationRevisionUnsupported
				}
				for id, candidate := range target.snapshots {
					if candidate.SbType != plan.snapshot.SbType {
						continue
					}
					actual := domain.NewDetailsFromProto(candidate.Snapshot.Data.Details)
					actualUUID, err := uuid.Parse(actual.GetString("pinkhaTorahAnnotationUUID"))
					if err == nil && actualUUID == sourceUUID && actual.GetString("pinkhaTorahAnnotationNamespace") == sourceDetails.GetString("pinkhaTorahAnnotationNamespace") {
						if targetID != "" {
							return nil, nil, ErrAnnotationRevisionUnsupported
						}
						targetID = id
					}
				}
			}
		case ownedAnnotationFixedSchema, ownedAnnotationBundledSchema, ownedAnnotationParticipant:
			if _, err := g.readOnlyContext(o.ctx, plan); err != nil {
				return nil, nil, err
			}
			if plan.nativeKey != nil && plan.nativeKey.SmartblockType() == coresb.SmartBlockTypeRelation {
				formats[domain.RelationKey(plan.nativeKey.InternalKey())] = int32(domain.NewDetailsFromProto(plan.snapshot.Snapshot.Data.Details).GetInt64(bundle.RelationKeyRelationFormat))
			}
		case ownedAnnotationFileObject:
			for id, candidate := range target.snapshots {
				if candidate.SbType != plan.snapshot.SbType {
					continue
				}
				details := domain.NewDetailsFromProto(candidate.Snapshot.Data.Details)
				binary, ok := targetFiles[details.GetString(bundle.RelationKeySource)]
				if ok && binary.Bytes == plan.fileBytes && binary.SHA256 == plan.fileDigest {
					if targetID != "" {
						return nil, nil, ErrAnnotationRevisionUnsupported
					}
					targetID = id
				}
			}
		default:
			return nil, nil, ErrAnnotationRevisionUnsupported
		}
		if targetID == "" {
			if plan.role == ownedAnnotationFreshPage || plan.role == ownedAnnotationFileObject {
				continue
			}
			return nil, nil, ErrAnnotationRevisionUnsupported
		}
		if targets[targetID] != "" {
			return nil, nil, ErrAnnotationRevisionUnsupported
		}
		ids[sourceID], targets[targetID] = targetID, sourceID
	}
	return ids, formats, g.requireCurrentWriter(o.ctx)
}

func (o *OwnedAnnotationRevisionOperation) compareRetainedRevisionMember(plan *ownedAnnotationMemberPlan, mapped *state.State, observed *pb.SnapshotWithType, targetID string) error {
	if observed == nil {
		return ErrAnnotationRevisionUnsupported
	}
	expected := &pb.SnapshotWithType{}
	if err := proto.Unmarshal(pbc.NewConverter(mapped, false).Convert(plan.snapshot.SbType), expected); err != nil {
		return err
	}
	if plan.role == ownedAnnotationFreshPage && domain.NewDetailsFromProto(plan.snapshot.Snapshot.Data.Details).GetInt64(bundle.RelationKeyCreatedDate) > 0 {
		// Original injectCreationInfo supplies AddedDate from the assigned tree
		// header when imported source metadata had none. Derive that exact
		// native value from the authenticated original header, never readback.
		err := cache.DoContextFullID(o.getter, o.ctx, domain.FullID{SpaceID: o.owner.spaceID, ObjectID: targetID}, func(b smartblock.SmartBlock) error {
			if b.Id() != targetID || b.SpaceID() != o.owner.spaceID || b.IsDeleted() || b.Tree() == nil {
				return ErrAnnotationRevisionConflict
			}
			current, _, err := revisionSnapshot(b)
			if err != nil {
				return err
			}
			if !revisionSnapshotEqual(current, observed) {
				return ErrAnnotationRevisionConflict
			}
			details := domain.NewDetailsFromProto(expected.Snapshot.Data.Details)
			if err := expectedOriginalImportedAddedDate(details, b.Tree().Header(), targetID, o.owner.spaceID); err != nil {
				return err
			}
			expected.Snapshot.Data.Details = details.ToProto()
			return o.owner.requireCurrentWriter(o.ctx)
		})
		if err != nil {
			return err
		}
	}
	if plan.role == ownedAnnotationFileObject {
		// Exact bytes and SHA already bind the genuine source/target binaries.
		if expected.Snapshot.Data.FileInfo == nil || observed.Snapshot.Data.FileInfo == nil {
			return ErrAnnotationRevisionUnsupported
		}
		if err := expectedOriginalFileMetadataBlocks(expected.Snapshot.Data, targetID); err != nil {
			return err
		}
		expected.Snapshot.Data.FileInfo.FileId = observed.Snapshot.Data.FileInfo.FileId
		ed, od := domain.NewDetailsFromProto(expected.Snapshot.Data.Details), domain.NewDetailsFromProto(observed.Snapshot.Data.Details)
		ed.Set(bundle.RelationKeyFileId, od.Get(bundle.RelationKeyFileId))
		ed.Set(bundle.RelationKeySource, od.Get(bundle.RelationKeySource))
		expected.Snapshot.Data.Details = ed.ToProto()
	}
	if !revisionSnapshotEqual(expected, observed) {
		return errors.Join(ErrAnnotationRevisionUnsupported, revisionComparisonError("retained_dependency_preflight", expected, observed))
	}
	return nil
}

func revisionMapState(snapshot *pb.SnapshotWithType, sourceID, targetID string, ids map[string]string, formats map[domain.RelationKey]int32) (*state.State, error) {
	raw := proto.Clone(snapshot).(*pb.SnapshotWithType)
	// The original root is renamed; all non-root block identifiers and child
	// ordering are retained, exactly as in the original importer.
	found := false
	for _, block := range raw.Snapshot.Data.Blocks {
		if block == nil || block.Id == "" {
			return nil, ErrAnnotationRevisionUnsupported
		}
		if block.Id == sourceID {
			block.Id = targetID
			found = true
		}
		for i, child := range block.ChildrenIds {
			if child == sourceID {
				block.ChildrenIds[i] = targetID
			}
		}
	}
	if !found {
		return nil, ErrAnnotationRevisionUnsupported
	}
	st, err := state.NewDocFromSnapshot(targetID, raw.Snapshot)
	if err != nil {
		return nil, err
	}
	if err := revisionReferences(st, ids, formats); err != nil {
		return nil, err
	}
	common.UpdateObjectIDsInRelations(st, ids, formats)
	if err := common.UpdateLinksToObjects(st, ids); err != nil {
		return nil, err
	}
	for key, value := range st.Details().Iterate() {
		if mapped, ok := ids[string(key)]; ok && mapped != string(key) {
			st.SetDetail(domain.RelationKey(mapped), value)
			if format, exists := formats[key]; exists {
				st.AddRelationLinks(&model.RelationLink{Key: mapped, Format: model.RelationFormat(format)})
			}
			st.RemoveRelation(key)
		}
	}
	if mapped, ok := ids[st.ObjectTypeKey().String()]; ok {
		st.SetObjectTypeKey(domain.TypeKey(mapped))
	}
	collection := st.GetStoreSlice(template.CollectionStoreKey)
	for i, id := range collection {
		if ids[id] == "" {
			return nil, ErrAnnotationRevisionUnsupported
		}
		collection[i] = ids[id]
	}
	if len(collection) != 0 {
		st.UpdateStoreSlice(template.CollectionStoreKey, collection)
	}
	if err := st.Validate(); err != nil {
		return nil, err
	}
	return st, nil
}

// This deliberately closed inventory refuses unsupported embedded Dataview or
// bookmark fetches. It never permits the generic importer's lossy missing-ID
// fallback. Normal rich text, marks, lists, tables, links, and existing files use
// the unchanged original typed remappers.
func revisionReferences(st *state.State, ids map[string]string, formats map[domain.RelationKey]int32) error {
	mapped := func(id string) bool { return id == "" || (id != addr.MissingObject && ids[id] != "") }
	var failure error
	err := st.Iterate(func(block simple.Block) bool {
		value := block.Model()
		if value.GetDataview() != nil {
			failure = ErrAnnotationRevisionUnsupported
			return false
		}
		if b := value.GetLink(); b != nil && !mapped(b.TargetBlockId) {
			failure = ErrAnnotationRevisionUnsupported
		}
		if b := value.GetBookmark(); b != nil && (b.TargetObjectId == "" || !mapped(b.TargetObjectId)) {
			failure = ErrAnnotationRevisionUnsupported
		}
		if b := value.GetFile(); b != nil && (b.TargetObjectId == "" || !mapped(b.TargetObjectId)) {
			failure = ErrAnnotationRevisionUnsupported
		}
		if b := value.GetText(); b != nil {
			if !mapped(b.IconImage) {
				failure = ErrAnnotationRevisionUnsupported
			}
			for _, mark := range b.GetMarks().GetMarks() {
				if mark == nil {
					failure = ErrAnnotationRevisionUnsupported
					break
				}
				if (mark.Type == model.BlockContentTextMark_Mention || mark.Type == model.BlockContentTextMark_Object) && !mapped(mark.Param) {
					failure = ErrAnnotationRevisionUnsupported
				}
			}
		}
		return failure == nil
	})
	if err != nil || failure != nil {
		return errors.Join(err, failure)
	}
	for key, value := range st.Details().Iterate() {
		format, known := formats[key]
		if !known {
			if relation, err := bundle.GetRelation(key); err == nil {
				format, known = int32(relation.Format), true
			}
		}
		if !known {
			return ErrAnnotationRevisionUnsupported
		}
		if !common.IsObjectRelation(key, format) {
			continue
		}
		if scalar, ok := value.TryString(); ok {
			if !mapped(scalar) {
				return ErrAnnotationRevisionUnsupported
			}
		} else {
			for _, id := range value.StringList() {
				if !mapped(id) {
					return ErrAnnotationRevisionUnsupported
				}
			}
		}
	}
	return nil
}

func (o *OwnedAnnotationRevisionOperation) bindReplacement(b smartblock.SmartBlock, desired *state.State, current *pb.SnapshotWithType) error {
	if desired == nil || desired.RootId() != b.Id() || desired.ObjectTypeKey().String() != "pinkhatorahannotationv1" {
		return ErrAnnotationRevisionUnsupported
	}
	prior := b.NewState()
	// A saved local Annotation remains the closed input format. Its body may
	// replace a separately verified manifest-bound Document, but never its
	// actual role/type/layout. No type conversion is requested by this operation.
	if o.request.Operation == "replace_promoted" {
		if o.request.DocumentRole == "" {
			return ErrAnnotationRevisionInvalid
		}
		desired.SetObjectTypeKeys(prior.ObjectTypeKeys())
		for _, key := range []domain.RelationKey{bundle.RelationKeyType, bundle.RelationKeyLayout, bundle.RelationKeyLayoutAlign, bundle.RelationKeyFeaturedRelations, bundle.RelationKeyInternalFlags, "pinkhaTorahAnnotationClassification"} {
			if value := prior.Details().Get(key); value.Ok() {
				desired.SetDetail(key, value)
			} else {
				desired.RemoveDetail(key)
			}
		}
	}
	// Creation identity is immutable. Preserve original bytes (UUID case too);
	// the UUID itself is compared semantically before this point.
	for key, value := range prior.Details().Iterate() {
		name := string(key)
		if strings.HasPrefix(name, "pinkhaTorahAnnotationCreation") || name == "pinkhaTorahAnnotationProtocol" || name == "pinkhaTorahAnnotationNamespace" {
			if !desired.Details().Get(key).Equal(value) {
				return ErrAnnotationRevisionUnsupported
			}
		}
		if strings.HasPrefix(name, "pinkhaTorahAnnotationCreation") || name == "pinkhaTorahAnnotationProtocol" || name == "pinkhaTorahAnnotationNamespace" || name == "pinkhaTorahAnnotationUUID" {
			desired.SetDetail(key, value)
		}
	}
	// Preserve destination-native bookkeeping; user details remain those from
	// the fully mapped saved source. Original Apply owns modification timestamps.
	nativeKeys := append([]domain.RelationKey(nil), bundle.LocalAndDerivedRelationKeys...)
	nativeKeys = append(nativeKeys, bundle.RelationKeyCreatedDate, bundle.RelationKeyCreator, bundle.RelationKeyOrigin, bundle.RelationKeyImportType, bundle.RelationKeyOldAnytypeID, bundle.RelationKeySourceFilePath)
	for _, key := range nativeKeys {
		if value := prior.Details().Get(key); value.Ok() {
			desired.SetDetail(key, value)
		} else {
			desired.RemoveDetail(key)
		}
	}
	desired.SetOriginalCreatedTimestamp(prior.OriginalCreatedTimestamp())
	desired.SetMigrationVersion(prior.MigrationVersion())
	desired.SetLocalDetails(prior.LocalDetails().Copy())
	desired.AddRelationLinks(prior.PickRelationLinks()...)
	for _, plan := range o.owner.members {
		if plan.nativeKey != nil && plan.nativeKey.SmartblockType() == coresb.SmartBlockTypeRelation {
			key := plan.nativeKey.InternalKey()
			if desired.Details().Has(domain.RelationKey(key)) {
				format := domain.NewDetailsFromProto(plan.snapshot.Snapshot.Data.Details).GetInt64(bundle.RelationKeyRelationFormat)
				desired.AddRelationLinks(&model.RelationLink{Key: key, Format: model.RelationFormat(format)})
			}
		}
	}
	keys := desired.AllRelationKeys()
	sort.Slice(keys, func(i, j int) bool { return keys[i] < keys[j] })
	desired.AddBundledRelationLinks(keys...)
	// Refuse any change/removal of an actually restricted existing block,
	// including blocks omitted from an incoming replacement.
	for _, old := range prior.Blocks() {
		rest := old.Restrictions
		if rest == nil || (!rest.Edit && !rest.Remove && !rest.Drag && !rest.DropOn) {
			continue
		}
		incoming := desired.Pick(old.Id)
		if incoming == nil || !proto.Equal(old, incoming.Model()) {
			return restriction.ErrRestricted
		}
	}
	desired.SetParent(prior.ParentState())
	if err := desired.CheckRestrictions(); err != nil {
		return err
	}
	return desired.Validate()
}

func (o *OwnedAnnotationRevisionOperation) verifyRevisionGraph(before, after *ownedAnnotationArchive, mappings []annotationRevisionMapping) error {
	if o.expansion != nil {
		return o.expansion.verifyFinal(after, o.expansion.rootAfterApply)
	}
	ids := make(map[string]string, len(mappings))
	expectedTargets := map[string]bool{}
	for _, row := range mappings {
		ids[row.SourceObjectID] = row.ObjectID
		expectedTargets[row.ObjectID] = true
	}
	binaries := map[string]ownedAnnotationArchiveMember{}
	for _, member := range after.members {
		if member.Kind == "file" {
			binaries[member.Name] = member
		}
	}
	for _, sourceID := range o.owner.order {
		plan, targetID := o.owner.members[sourceID], ids[sourceID]
		observed := after.snapshots[targetID]
		if observed == nil || observed.SbType != plan.snapshot.SbType {
			return ErrAnnotationRevisionUnconfirmed
		}
		switch plan.role {
		case ownedAnnotationFreshPage:
			if sourceID != o.sourceRootID && !revisionSnapshotEqual(before.snapshots[targetID], observed) {
				return ErrAnnotationRevisionUnconfirmed
			}
		case ownedAnnotationFileObject:
			if !revisionSnapshotEqual(before.snapshots[targetID], observed) {
				return ErrAnnotationRevisionUnconfirmed
			}
			binary, ok := binaries[domain.NewDetailsFromProto(observed.Snapshot.Data.Details).GetString(bundle.RelationKeySource)]
			if !ok || binary.Bytes != plan.fileBytes || binary.SHA256 != plan.fileDigest {
				return ErrAnnotationRevisionUnconfirmed
			}
		case ownedAnnotationFixedSchema, ownedAnnotationBundledSchema, ownedAnnotationParticipant:
			if _, err := o.owner.readOnlyContext(o.ctx, plan); err != nil {
				return err
			}
			if plan.role != ownedAnnotationParticipant {
				if err := o.owner.requireSchemaSnapshotCompatibility(o.ctx, plan, observed); err != nil {
					return err
				}
				if err := o.owner.compareObservedSchemaExport(o.ctx, plan, observed); err != nil {
					return err
				}
			}
		default:
			return ErrAnnotationRevisionUnsupported
		}
	}
	for id, observed := range after.snapshots {
		if expectedTargets[id] {
			continue
		}
		// Promoted observations explicitly export both native type objects.
		// Additional original dependencies are permitted only when the SAME
		// genuine pre-export already contained their complete unchanged snapshot.
		if o.request.Operation == "replace_promoted" {
			if previous := before.snapshots[id]; previous != nil && revisionSnapshotEqual(previous, observed) {
				continue
			}
		}
		plan := o.owner.additionalContext[id]
		if plan == nil || !o.owner.isOriginalImportMetadata(plan) {
			return ErrAnnotationRevisionUnconfirmed
		}
		if _, err := o.owner.readOnlyContext(o.ctx, plan); err != nil {
			return err
		}
		if err := o.owner.compareObservedSchemaExport(o.ctx, plan, observed); err != nil {
			return err
		}
	}
	return o.owner.requireCurrentWriter(o.ctx)
}
