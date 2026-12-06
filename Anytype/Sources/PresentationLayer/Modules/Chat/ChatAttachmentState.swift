import Foundation
import Combine
import Services
import PhotosUI
import _PhotosUI_SwiftUI


@MainActor
final class ChatAttachmentState {

    private let fileActionsService: any FileActionsServiceProtocol
    
    private let linkedObjectsSubject = CurrentValueSubject<[ChatLinkedObject], Never>([])
    private let attachmentsDownloadingSubject = CurrentValueSubject<Bool, Never>(false)
    private let photosItemsTaskSubject = CurrentValueSubject<UUID, Never>(UUID())
    private var linkPreviewTasks: [URL: AnyCancellable] = [:]
    private struct PreloadTask {
        let requestID: UUID
        let data: FileData
        let task: Task<Void, Never>
    }
    private var preloadTasks: [Int: PreloadTask] = [:]
    private var photosItems: [PhotosPickerItem] = []
    
    let spaceId: String

    nonisolated init(spaceId: String, fileActionsService: any FileActionsServiceProtocol) {
        self.spaceId = spaceId
        self.fileActionsService = fileActionsService
    }
    
    var linkedObjectsPublisher: AnyPublisher<[ChatLinkedObject], Never> {
        linkedObjectsSubject.eraseToAnyPublisher()
    }
    
    var attachmentsDownloadingPublisher: AnyPublisher<Bool, Never> {
        attachmentsDownloadingSubject.eraseToAnyPublisher()
    }
    
    var photosItemsTaskPublisher: AnyPublisher<UUID, Never> {
        photosItemsTaskSubject.eraseToAnyPublisher()
    }
    
    var linkedObjects: [ChatLinkedObject] {
        linkedObjectsSubject.value
    }
    
    func setLinkedObjects(_ objects: [ChatLinkedObject]) {
        let retired = preloadTasks.filter { objectID, entry in
            !containsAttachment(objects, objectID: objectID, data: entry.data)
        }
        for objectID in retired.keys {
            preloadTasks[objectID] = nil
        }
        linkedObjectsSubject.send(objects)
        // Publication may synchronously add a new request. Cancel only the
        // handles retired before publication, never the replacement entries.
        retired.values.forEach { $0.task.cancel() }
    }
    
    func setAttachmentsDownloading(_ downloading: Bool) {
        attachmentsDownloadingSubject.send(downloading)
    }
    
    func updatePhotosItemsTask() {
        photosItemsTaskSubject.send(UUID())
    }
    
    func addLinkPreviewTask(for url: URL, task: AnyCancellable) {
        linkPreviewTasks[url] = task
    }
    
    func removeLinkPreviewTask(for url: URL) {
        linkPreviewTasks[url] = nil
    }
    
    func hasLinkPreviewTask(for url: URL) -> Bool {
        return linkPreviewTasks[url] != nil
    }
    
    func setPhotosItems(_ items: [PhotosPickerItem]) {
        photosItems = items
    }
    
    func getPhotosItems() -> [PhotosPickerItem] {
        return photosItems
    }
    
    func removePhotosItems(where predicate: (PhotosPickerItem) -> Bool) {
        photosItems.removeAll(where: predicate)
    }
    
    func clearState() {
        let retiredPreloads = Array(preloadTasks.values)
        preloadTasks.removeAll()
        
        discardPreloadedFiles(linkedObjects.compactMap { $0.preloadFileId })
        
        linkedObjectsSubject.send([])
        retiredPreloads.forEach { $0.task.cancel() }
        
        linkPreviewTasks.values.forEach { $0.cancel() }
        linkPreviewTasks.removeAll()
        
        photosItems = []
        
        updatePhotosItemsTask()
    }

    func addLinkedObject(_ linkedObject: ChatLinkedObject) {
        storeLinkedObject(linkedObject)
        startPreload(linkedObject: linkedObject)
    }

    func updateLinkedObject(at index: Int, with linkedObject: ChatLinkedObject) {
        guard updateLinkedObjectStorage(at: index, with: linkedObject) else { return }
        startPreload(linkedObject: linkedObject)
    }

    func removeLinkedObject(with id: Int) {
        let retiredPreload = preloadTasks.removeValue(forKey: id)
        if let objectToRemove = linkedObjects.first(where: { $0.id == id }) {
            discardPreloadedFile(from: objectToRemove)
        }
        removeLinkedObjectFromStorage(with: id)
        retiredPreload?.task.cancel()
    }

    private func storeLinkedObject(_ object: ChatLinkedObject) {
        var current = linkedObjectsSubject.value
        current.append(object)
        setLinkedObjects(current)
    }

    private func updateLinkedObjectStorage(at index: Int, with object: ChatLinkedObject) -> Bool {
        var current = linkedObjectsSubject.value
        guard current.indices.contains(index) else { return false }
        current[index] = object
        setLinkedObjects(current)
        return true
    }

    private func removeLinkedObjectFromStorage(with id: Int) {
        var current = linkedObjectsSubject.value
        current.removeAll { $0.id == id }
        setLinkedObjects(current)
    }

    // createdInContext is intentionally empty: middleware ignores it during preload (preloadOnly=true),
    // and the actual createdInContext is set during final upload in ChatActionService.
    private func startPreload(linkedObject: ChatLinkedObject) {
        guard let data = linkedObject.fileData,
              containsAttachment(linkedObjects, objectID: linkedObject.id, data: data) else { return }
        let requestID = UUID()

        let task = Task { [weak self, fileActionsService, spaceId] in
            guard !Task.isCancelled,
                  self?.isCurrentPreload(objectID: linkedObject.id, requestID: requestID, data: data) == true else { return }
            if let preloadFileId = try? await fileActionsService.preloadFileObject(spaceId: spaceId, data: data, origin: .none, createdInContext: "", createdInContextRef: "") {
                self?.updatePreloadFileId(for: linkedObject.id, requestID: requestID, data: data, preloadFileId: preloadFileId)
            }
            self?.removePreloadTask(objectId: linkedObject.id, requestID: requestID)
        }

        let replaced = preloadTasks.updateValue(
            PreloadTask(requestID: requestID, data: data, task: task), forKey: linkedObject.id
        )
        replaced?.task.cancel()
    }
    
    private func updatePreloadFileId(for objectId: Int, requestID: UUID, data: FileData, preloadFileId: String) {
        guard isCurrentPreload(objectID: objectId, requestID: requestID, data: data) else { return }
        var linkedObjects = linkedObjectsSubject.value
        guard let index = linkedObjects.firstIndex(where: { $0.id == objectId }) else { return }

        switch linkedObjects[index] {
        case .localPhotosFile(var file):
            file.data?.preloadFileId = preloadFileId
            linkedObjects[index] = .localPhotosFile(file)
        case .localBinaryFile(var file):
            file.preloadFileId = preloadFileId
            linkedObjects[index] = .localBinaryFile(file)
        default:
            return
        }

        linkedObjectsSubject.send(linkedObjects)
    }
    
    private func isCurrentPreload(objectID: Int, requestID: UUID, data: FileData) -> Bool {
        guard preloadTasks[objectID]?.requestID == requestID else { return false }
        return containsAttachment(linkedObjects, objectID: objectID, data: data)
    }

    private func containsAttachment(_ objects: [ChatLinkedObject], objectID: Int, data: FileData) -> Bool {
        let matching = objects.filter { $0.id == objectID }
        guard matching.count == 1, let current = matching[0].fileData else { return false }
        // IDs are hashes; require the original file payload as well. Preserve
        // the exact path bytes instead of equating Unicode spellings.
        return current.path.utf8.elementsEqual(data.path.utf8)
            && current.type == data.type
            && current.sizeInBytes == data.sizeInBytes
            && current.isTemporary == data.isTemporary
    }

    private func removePreloadTask(objectId: Int, requestID: UUID) {
        guard preloadTasks[objectId]?.requestID == requestID else { return }
        let finished = preloadTasks.removeValue(forKey: objectId)
        finished?.task.cancel()
    }

    private func discardPreloadedFile(from linkedObject: ChatLinkedObject) {
        guard let preloadFileId = linkedObject.preloadFileId else { return }
        discardPreloadedFiles([preloadFileId])
    }

    private func discardPreloadedFiles(_ preloadFileIds: [String]) {
        for preloadFileId in preloadFileIds {
            Task {
                try await fileActionsService.discardPreloadFile(fileId: preloadFileId, spaceId: spaceId)
            }
        }
    }
}
