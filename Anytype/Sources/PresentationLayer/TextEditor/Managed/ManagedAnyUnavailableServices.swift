#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import UIKit
import SwiftUI
import PhotosUI
import ProtobufMessages
import Services
import AnytypeCore

/// Explicit failure providers for original renderer capabilities that do not
/// yet have a qualified adapter to the borrowed Any owner. Construction has no
/// Container lookup, Heart RPC, subscription, persistence or synthetic data.
///
/// The prepared factory gates these actions before presentation. These methods
/// also fail if a programmatic/original renderer call reaches them. Nonthrowing
/// membership, type and subscription providers are optional in the dependency
/// bundle; this class deliberately does not fabricate values for those APIs.
final class ManagedAnyUnavailableServices: Sendable { }

extension ManagedAnyUnavailableServices: BlockServiceProtocol {
    func add(contextId: String, targetId: String, info: BlockInformation, position: BlockPosition) async throws -> String {
        throw ManagedAnyEditorError.unsupportedOperation("Block.add")
    }
    func addFirstBlock(contextId: String, info: BlockInformation) async throws -> String {
        throw ManagedAnyEditorError.unsupportedOperation("Block.addFirstBlock")
    }
    func delete(contextId: String, blockIds: [String]) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Block.delete")
    }
    func duplicate(contextId: String, targetId: String, blockIds: [String], position: BlockPosition) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Block.duplicate")
    }
    func move(contextId: String, blockIds: [String], targetContextID: String, dropTargetID: String, position: BlockPosition) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Block.move")
    }
    func setAlign(objectId: String, blockIds: [String], alignment: LayoutAlignment) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Block.setAlign")
    }
    func setBackgroundColor(objectId: String, blockIds: [String], color: MiddlewareColor) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Block.setBackgroundColor")
    }
    func setFields(objectId: String, blockId: String, fields: BlockFields) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Block.setFields")
    }
    func setBlockColor(objectId: String, blockIds: [String], color: MiddlewareColor) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Block.setBlockColor")
    }
    func replace(objectId: String, blockIds: [String], targetId: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Block.replace")
    }
    func replaceBlock(contextId: String, blockId: String, info: BlockInformation) async throws -> String {
        throw ManagedAnyEditorError.unsupportedOperation("Block.replaceBlock")
    }
    func move(objectId: String, blockId: String, targetId: String, position: Anytype_Model_Block.Position) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Block.move")
    }
    func moveToPage(objectId: String, blockIds: [String], pageId: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Block.moveToPage")
    }
    func setLinkAppearance(objectId: String, blockIds: [String], appearance: BlockLink.Appearance) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Block.setLinkAppearance")
    }
    func changeMarkup(objectId: String, blockIds: [String], markType: MarkupType) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Block.changeMarkup")
    }
    func lastBlockId(from objectId: String, spaceId: String) async throws -> String {
        throw ManagedAnyEditorError.unsupportedOperation("Block.lastBlockId")
    }
    func convertChildrenToObjects(
        contextId: String,
        blocksIds: [String],
        typeUniqueKey: ObjectTypeUniqueKey,
        templateId: String
    ) async throws -> [String] {
        throw ManagedAnyEditorError.unsupportedOperation("Block.convertChildrenToObjects")
    }
    func createBlockLink(
        contextId: String,
        targetId: String,
        spaceId: String,
        details: [BundledDetails],
        typeUniqueKey: ObjectTypeUniqueKey,
        position: BlockPosition,
        templateId: String
    ) async throws -> String {
        throw ManagedAnyEditorError.unsupportedOperation("Block.createBlockLink")
    }
}

extension ManagedAnyUnavailableServices: BlockTableServiceProtocol {
    func createTable(
        contextId: String,
        targetId: String,
        position: BlockPosition,
        rowsCount: Int,
        columnsCount: Int
    ) async throws -> String {
        throw ManagedAnyEditorError.unsupportedOperation("BlockTable.createTable")
    }
    func rowListFill(
        contextId: String,
        targetIds: [String]
    ) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("BlockTable.rowListFill")
    }
    func insertColumn(contextId: String, targetId: String, position: BlockPosition) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("BlockTable.insertColumn")
    }
    func deleteColumn(contextId: String, targetId: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("BlockTable.deleteColumn")
    }
    func columnDuplicate(contextId: String, targetId: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("BlockTable.columnDuplicate")
    }
    func columnSort(contextId: String, columnId: String, blocksSortType: BlocksSortType) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("BlockTable.columnSort")
    }
    func columnMove(contextId: String, targetId: String, dropTargetID: String, position: BlockPosition) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("BlockTable.columnMove")
    }
    func insertRow(contextId: String, targetId: String, position: BlockPosition) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("BlockTable.insertRow")
    }
    func deleteRow(contextId: String, targetId: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("BlockTable.deleteRow")
    }
    func rowDuplicate(contextId: String, targetId: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("BlockTable.rowDuplicate")
    }
    func rowMove(contextId: String, targetId: String, dropTargetID: String, position: BlockPosition) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("BlockTable.rowMove")
    }
    func clearContents(contextId: String, blockIds: [String]) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("BlockTable.clearContents")
    }
    func clearStyle(contextId: String, blocksIds: [String]) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("BlockTable.clearStyle")
    }
}

extension ManagedAnyUnavailableServices: BookmarkServiceProtocol {
    func fetchBookmark(objectId: String, blockID: String, url: AnytypeURL) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Bookmark.fetchBookmark")
    }
    func createAndFetchBookmark(
        objectId: String,
        targetID: String,
        position: BlockPosition,
        url: AnytypeURL
    ) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Bookmark.createAndFetchBookmark")
    }
    func createBookmarkObject(
        spaceId: String,
        url: AnytypeURL,
        templateId: String?,
        origin: ObjectOrigin,
        createdInContext: String,
        createdInContextRef: String
    ) async throws -> ObjectDetails {
        throw ManagedAnyEditorError.unsupportedOperation("Bookmark.createBookmarkObject")
    }
    func fetchBookmarkContent(bookmarkId: String, url: AnytypeURL) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Bookmark.fetchBookmarkContent")
    }
    func fetchLinkPreview(url: AnytypeURL) async throws -> LinkPreview {
        throw ManagedAnyEditorError.unsupportedOperation("Bookmark.fetchLinkPreview")
    }
}

extension ManagedAnyUnavailableServices: DefaultObjectCreationServiceProtocol {
    func createDefaultObject(
        name: String,
        shouldDeleteEmptyObject: Bool,
        spaceId: String
    ) async throws -> ObjectDetails {
        throw ManagedAnyEditorError.unsupportedOperation("DefaultObjectCreation.createDefaultObject")
    }
}

extension ManagedAnyUnavailableServices: DetailsServiceProtocol {
    func updateBundledDetails(objectId: String, bundledDetails: [BundledDetails]) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Details.updateBundledDetails")
    }
    func setLayout(objectId: String, detailsLayout: DetailsLayout) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Details.setLayout")
    }
    func updateDetails(contextId: String, relationKey: String, value: DataviewGroupValue) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Details.updateDetails")
    }
    func setCover(objectId: String, spaceId: String, source: FileUploadingSource, createdInContext: String, createdInContextRef: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Details.setCover")
    }
    func setCover(objectId: String, imageObjectId: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Details.setCover")
    }
}

extension ManagedAnyUnavailableServices: FileActionsServiceProtocol {
    func createFileData(source: FileUploadingSource) async throws -> FileData {
        throw ManagedAnyEditorError.unsupportedOperation("FileActions.createFileData")
    }
    func createFileData(photoItem: PhotosPickerItem) async throws -> FileData {
        throw ManagedAnyEditorError.unsupportedOperation("FileActions.createFileData")
    }
    func createFileData(image: UIImage, type: String) throws -> FileData {
        throw ManagedAnyEditorError.unsupportedOperation("FileActions.createFileData")
    }
    func createFileData(fileUrl: URL) throws -> FileData {
        throw ManagedAnyEditorError.unsupportedOperation("FileActions.createFileData")
    }
    func uploadDataAt(data: FileData, contextID: String, blockID: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("FileActions.uploadDataAt")
    }
    func uploadFileObject(spaceId: String, data: FileData, origin: ObjectOrigin, createdInContext: String, createdInContextRef: String) async throws -> FileDetails {
        throw ManagedAnyEditorError.unsupportedOperation("FileActions.uploadFileObject")
    }
    func preloadFileObject(spaceId: String, data: FileData, origin: ObjectOrigin, createdInContext: String, createdInContextRef: String) async throws -> String {
        throw ManagedAnyEditorError.unsupportedOperation("FileActions.preloadFileObject")
    }
    func uploadPreloadedFileObject(fileId: String, spaceId: String, data: FileData, origin: ObjectOrigin, createdInContext: String, createdInContextRef: String) async throws -> FileDetails {
        throw ManagedAnyEditorError.unsupportedOperation("FileActions.uploadPreloadedFileObject")
    }
    func discardPreloadFile(fileId: String, spaceId: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("FileActions.discardPreloadFile")
    }
    func uploadDataAt(source: FileUploadingSource, contextID: String, blockID: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("FileActions.uploadDataAt")
    }
    func uploadImage(spaceId: String, source: FileUploadingSource, origin: ObjectOrigin, createdInContext: String, createdInContextRef: String) async throws -> FileDetails {
        throw ManagedAnyEditorError.unsupportedOperation("FileActions.uploadImage")
    }
    func nodeUsage() async throws -> NodeUsageInfo {
        throw ManagedAnyEditorError.unsupportedOperation("FileActions.nodeUsage")
    }
    func clearCache() async throws {
        throw ManagedAnyEditorError.unsupportedOperation("FileActions.clearCache")
    }
}

extension ManagedAnyUnavailableServices: MentionObjectsServiceProtocol {
    func searchMentions(spaceId: String, text: String, excludedObjectIds: [String], limitLayout: [DetailsLayout]) async throws -> [MentionObject] {
        throw ManagedAnyEditorError.unsupportedOperation("MentionObjects.searchMentions")
    }
    func searchMentionById(spaceId: String, objectId: String) async throws -> MentionObject {
        throw ManagedAnyEditorError.unsupportedOperation("MentionObjects.searchMentionById")
    }
}

extension ManagedAnyUnavailableServices: SearchServiceProtocol {
    func search(text: String, spaceId: String) async throws -> [ObjectDetails] {
        throw ManagedAnyEditorError.unsupportedOperation("Search.search")
    }
    func searchFiles(text: String, excludedFileIds: [String],  spaceId: String) async throws -> [ObjectDetails] {
        throw ManagedAnyEditorError.unsupportedOperation("Search.searchFiles")
    }
    func searchImages(spaceId: String) async throws -> [ObjectDetails] {
        throw ManagedAnyEditorError.unsupportedOperation("Search.searchImages")
    }
    func search(text: String, spaceId: String, limitObjectIds: [String]) async throws -> [ObjectDetails] {
        throw ManagedAnyEditorError.unsupportedOperation("Search.search")
    }
    func searchObjects(spaceId: String, objectIds: [String]) async throws -> [ObjectDetails] {
        throw ManagedAnyEditorError.unsupportedOperation("Search.searchObjects")
    }
    func searchObjectsByTypes(text: String, typeIds: [String], excludedObjectIds: [String], spaceId: String) async throws -> [ObjectDetails] {
        throw ManagedAnyEditorError.unsupportedOperation("Search.searchObjectsByTypes")
    }
    func searchTemplates(for type: String, spaceId: String) async throws -> [ObjectDetails] {
        throw ManagedAnyEditorError.unsupportedOperation("Search.searchTemplates")
    }
    func searchObjects(
        text: String,
        excludedObjectIds: [String],
        excludedLayouts: [DetailsLayout],
        spaceId: String,
        sortRelationKey: BundledPropertyKey?
    ) async throws -> [ObjectDetails] {
        throw ManagedAnyEditorError.unsupportedOperation("Search.searchObjects")
    }
    func searchRelationOptions(text: String, relationKey: String, excludedObjectIds: [String], spaceId: String) async throws -> [PropertyOption] {
        throw ManagedAnyEditorError.unsupportedOperation("Search.searchRelationOptions")
    }
    func searchRelationOptions(optionIds: [String], spaceId: String) async throws -> [PropertyOption] {
        throw ManagedAnyEditorError.unsupportedOperation("Search.searchRelationOptions")
    }
    func searchRelations(text: String, excludedIds: [String], spaceId: String) async throws -> [PropertyDetails] {
        throw ManagedAnyEditorError.unsupportedOperation("Search.searchRelations")
    }
    func searchLibraryRelations(text: String, excludedIds: [String]) async throws -> [PropertyDetails] {
        throw ManagedAnyEditorError.unsupportedOperation("Search.searchLibraryRelations")
    }
    func searchArchiveObjectIds(spaceId: String) async throws -> [String] {
        throw ManagedAnyEditorError.unsupportedOperation("Search.searchArchiveObjectIds")
    }
    func searchObjectsWithLayouts(text: String, layouts: [DetailsLayout], excludedIds: [String], spaceId: String) async throws -> [ObjectDetails] {
        throw ManagedAnyEditorError.unsupportedOperation("Search.searchObjectsWithLayouts")
    }
    func searchAll(text: String, spaceId: String) async throws -> [ObjectDetails] {
        throw ManagedAnyEditorError.unsupportedOperation("Search.searchAll")
    }
}

extension ManagedAnyUnavailableServices: ObjectActionsServiceProtocol {
    func createObject(
        name: String,
        typeUniqueKey: ObjectTypeUniqueKey,
        shouldDeleteEmptyObject: Bool,
        shouldSelectType: Bool,
        shouldSelectTemplate: Bool,
        spaceId: String,
        origin: ObjectOrigin,
        templateId: String?,
        createdInContext: String,
        createdInContextRef: String,
        additionalDetails: [BundledDetails]
    ) async throws -> ObjectDetails {
        throw ManagedAnyEditorError.unsupportedOperation("ObjectActions.createObject")
    }
    func delete(objectIds: [String]) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("ObjectActions.delete")
    }
    func setArchive(objectIds: [String], _ isArchived: Bool) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("ObjectActions.setArchive")
    }
    func setPin(objectIds: [String], _ isPinned: Bool) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("ObjectActions.setPin")
    }
    func setLocked(_ isLocked: Bool, objectId: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("ObjectActions.setLocked")
    }
    func updateLayout(contextID: String, value: Int) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("ObjectActions.updateLayout")
    }
    func duplicate(objectId: String) async throws -> String {
        throw ManagedAnyEditorError.unsupportedOperation("ObjectActions.duplicate")
    }
    func applyTemplate(objectId: String, templateId: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("ObjectActions.applyTemplate")
    }
    func updateBundledDetails(contextID: String, details: [BundledDetails]) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("ObjectActions.updateBundledDetails")
    }
    func setInternalFlags(contextId: String, internalFlags: [Int]) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("ObjectActions.setInternalFlags")
    }
    func addObjectsToCollection(contextId: String, objectIds: [String]) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("ObjectActions.addObjectsToCollection")
    }
    func setObjectType(objectId: String, typeUniqueKey: ObjectTypeUniqueKey) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("ObjectActions.setObjectType")
    }
    func setObjectSetType(objectId: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("ObjectActions.setObjectSetType")
    }
    func setObjectCollectionType(objectId: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("ObjectActions.setObjectCollectionType")
    }
    func setSource(objectId: String, source: [String]) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("ObjectActions.setSource")
    }
    func undo(objectId: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("ObjectActions.undo")
    }
    func redo(objectId: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("ObjectActions.redo")
    }
    func move(dashboadId: String, blockId: String, dropPositionblockId: String, position: Anytype_Model_Block.Position) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("ObjectActions.move")
    }
    func createSet(name: String, iconEmoji: Emoji?, setOfObjectType: String, spaceId: String) async throws -> ObjectDetails {
        throw ManagedAnyEditorError.unsupportedOperation("ObjectActions.createSet")
    }
}

extension ManagedAnyUnavailableServices: ObjectDateByTimestampServiceProtocol {
    func objectDateByTimestamp(_ timestamp: Double, spaceId: String) async throws -> ObjectDetails {
        throw ManagedAnyEditorError.unsupportedOperation("ObjectDateByTimestamp.objectDateByTimestamp")
    }
}

extension ManagedAnyUnavailableServices: PublishingServiceProtocol {
    func create(spaceId: String, objectId: String, uri: String, joinSpace: Bool) async throws -> String {
        throw ManagedAnyEditorError.unsupportedOperation("Publishing.create")
    }
    func remove(spaceId: String, objectId: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Publishing.remove")
    }
    func list() async throws -> [PublishState] {
        throw ManagedAnyEditorError.unsupportedOperation("Publishing.list")
    }
    func list(spaceId: String) async throws -> [PublishState] {
        throw ManagedAnyEditorError.unsupportedOperation("Publishing.list")
    }
    func resolveUri(uri: String) async throws -> PublishState {
        throw ManagedAnyEditorError.unsupportedOperation("Publishing.resolveUri")
    }
    func getStatus(spaceId: String, objectId: String) async throws -> PublishState? {
        throw ManagedAnyEditorError.unsupportedOperation("Publishing.getStatus")
    }
}

extension ManagedAnyUnavailableServices: TemplatesServiceProtocol {
    func cloneTemplate(blockId: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Templates.cloneTemplate")
    }
    func createTemplateFromObjectType(objectTypeId: String, spaceId: String) async throws -> String {
        throw ManagedAnyEditorError.unsupportedOperation("Templates.createTemplateFromObjectType")
    }
    func createTemplateFromObject(objectId: String) async throws -> String {
        throw ManagedAnyEditorError.unsupportedOperation("Templates.createTemplateFromObject")
    }
    func deleteTemplate(templateId: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Templates.deleteTemplate")
    }
    func setTemplateAsDefaultForType(objectTypeId: String, templateId: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Templates.setTemplateAsDefaultForType")
    }
}

extension ManagedAnyUnavailableServices: TypesServiceProtocol {
    func createType(name: String, pluralName: String, icon: CustomIcon?, color: CustomIconColor?, spaceId: String) async throws -> ObjectType {
        throw ManagedAnyEditorError.unsupportedOperation("Types.createType")
    }
    func deleteType(typeId: String, spaceId: String) async throws {
        throw ManagedAnyEditorError.unsupportedOperation("Types.deleteType")
    }
    func searchObjectTypes(
        text: String,
        includePins: Bool,
        includeLists: Bool,
        includeBookmarks: Bool,
        includeFiles: Bool,
        includeChat: Bool,
        includeTemplates: Bool,
        incudeNotForCreation: Bool,
        spaceId: String
    ) async throws -> [ObjectDetails] {
        throw ManagedAnyEditorError.unsupportedOperation("Types.searchObjectTypes")
    }
    func searchListTypes(
        text: String,
        includePins: Bool,
        spaceId: String
    ) async throws -> [ObjectType] {
        throw ManagedAnyEditorError.unsupportedOperation("Types.searchListTypes")
    }
    func searchLibraryObjectTypes(
        text: String,
        includeInstalledTypes: Bool,
        spaceId: String
    ) async throws -> [ObjectDetails] {
        throw ManagedAnyEditorError.unsupportedOperation("Types.searchLibraryObjectTypes")
    }
    func searchPinnedTypes(
        text: String,
        spaceId: String
    ) async throws -> [ObjectType] {
        throw ManagedAnyEditorError.unsupportedOperation("Types.searchPinnedTypes")
    }
    func addPinedType(_ type: ObjectType, spaceId: String) throws {
        throw ManagedAnyEditorError.unsupportedOperation("Types.addPinedType")
    }
    func removePinedType(typeId: String, spaceId: String) throws {
        throw ManagedAnyEditorError.unsupportedOperation("Types.removePinedType")
    }
    func getPinnedTypes(spaceId: String) throws -> [ObjectType] {
        throw ManagedAnyEditorError.unsupportedOperation("Types.getPinnedTypes")
    }
}

#endif
