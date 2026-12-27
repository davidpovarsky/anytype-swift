import Foundation
import Combine
import Services
import PhotosUI
import _PhotosUI_SwiftUI


@MainActor
final class ChatAttachmentState {

    private let preloadFile: @MainActor @Sendable (FileData) async throws -> String
    private let discardFile: @Sendable (String) async throws -> Void

    private struct Preload {
        let requestID: UUID
        let data: FileData
        let task: Task<Void, Never>
    }
    
    private let linkedObjectsSubject = CurrentValueSubject<[ChatLinkedObject], Never>([])
    private let attachmentsDownloadingSubject = CurrentValueSubject<Bool, Never>(false)
    private let photosItemsTaskSubject = CurrentValueSubject<UUID, Never>(UUID())
    private var linkPreviewTasks: [URL: AnyCancellable] = [:]
    private var preloadTasks: [Int: Preload] = [:]
    private var photosItems: [PhotosPickerItem] = []
    
    let spaceId: String

    nonisolated convenience init(spaceId: String) {
        let service = Container.shared.fileActionsService()
        self.init(spaceId: spaceId, preloadFile: { data in
            // ChatActionService supplies the actual context on final upload.
            try await service.preloadFileObject(spaceId: spaceId, data: data, origin: .none)
        }, discardFile: { fileId in
            try await service.discardPreloadFile(fileId: fileId, spaceId: spaceId)
        })
    }

    nonisolated init(
        spaceId: String,
        preloadFile: @escaping @MainActor @Sendable (FileData) async throws -> String,
        discardFile: @escaping @Sendable (String) async throws -> Void
    ) {
        self.spaceId = spaceId
        self.preloadFile = preloadFile
        self.discardFile = discardFile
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

    func preloadTask(for id: Int) -> Task<Void, Never>? {
        preloadTasks[id]?.task
    }
    
    func setLinkedObjects(_ objects: [ChatLinkedObject]) {
        publish(objects, preloading: nil)
    }

    private func publish(_ objects: [ChatLinkedObject], preloading object: ChatLinkedObject?) {
        let retired = preloadTasks.filter { id, request in
            id == object?.id || attachmentIndex(in: objects, id: id, data: request.data) == nil
        }
        for id in retired.keys {
            preloadTasks[id] = nil
        }
        if let object, let data = object.fileData,
           attachmentIndex(in: objects, id: object.id, data: data) != nil {
            startPreload(id: object.id, data: data)
        }

        // Subscribers can replace the same attachment synchronously during send.
        linkedObjectsSubject.send(objects)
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
        discardPreloadedFiles(linkedObjects.compactMap { $0.preloadFileId })
        setLinkedObjects([])

        linkPreviewTasks.values.forEach { $0.cancel() }
        linkPreviewTasks.removeAll()
        
        photosItems = []
        
        updatePhotosItemsTask()
    }

    func addLinkedObject(_ linkedObject: ChatLinkedObject) {
        publish(linkedObjects + [linkedObject], preloading: linkedObject)
    }

    func updateLinkedObject(at index: Int, with linkedObject: ChatLinkedObject) {
        var current = linkedObjects
        guard current.indices.contains(index) else { return }
        current[index] = linkedObject
        publish(current, preloading: linkedObject)
    }

    func removeLinkedObject(with id: Int) {
        if let objectToRemove = linkedObjects.first(where: { $0.id == id }) {
            discardPreloadedFile(from: objectToRemove)
        }
        setLinkedObjects(linkedObjects.filter { $0.id != id })
    }

    private func attachmentIndex(in objects: [ChatLinkedObject], id: Int, data: FileData) -> Int? {
        // IDs are hashes. Swift string equality also folds distinct path spellings.
        let matches = objects.indices.filter { objects[$0].id == id }
        guard matches.count == 1, let index = matches.first,
              objects[index].preloadFileId == nil,
              let current = objects[index].fileData, current == data,
              current.path.utf8.elementsEqual(data.path.utf8) else { return nil }
        return index
    }

    private func startPreload(id: Int, data: FileData) {
        let requestID = UUID()
        let task = Task { [weak self, preloadFile] in
            guard self?.preloadTasks[id]?.requestID == requestID else { return }
            let fileId = try? await preloadFile(data)
            self?.finishPreload(id: id, requestID: requestID, fileId: fileId)
        }
        preloadTasks[id] = Preload(requestID: requestID, data: data, task: task)
    }

    private func finishPreload(id: Int, requestID: UUID, fileId: String?) {
        guard let request = preloadTasks[id], request.requestID == requestID else { return }
        preloadTasks[id] = nil
        var linkedObjects = linkedObjectsSubject.value
        guard let preloadFileId = fileId,
              let index = attachmentIndex(in: linkedObjects, id: id, data: request.data) else { return }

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
    
    private func discardPreloadedFile(from linkedObject: ChatLinkedObject) {
        guard let preloadFileId = linkedObject.preloadFileId else { return }
        discardPreloadedFiles([preloadFileId])
    }

    private func discardPreloadedFiles(_ preloadFileIds: [String]) {
        for preloadFileId in preloadFileIds {
            Task {
                try await discardFile(preloadFileId)
            }
        }
    }
}
