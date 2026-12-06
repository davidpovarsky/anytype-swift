import Services
import Factory
import SwiftUI
import PhotosUI
import AsyncTools
import AnytypeCore
import os

protocol SpaceFileUploadServiceProtocol: AnyObject, Sendable {
    var uploadStateStream: AnyAsyncSequence<UploadState> { get async }
    
    func uploadPhotoItems(_ items: [PhotosPickerItem], spaceId: String)
    func uploadImagePickerMedia(type: ImagePickerMediaType, spaceId: String)
    func uploadFiles(_ urls: [URL], spaceId: String)
    
    func cancelAllUploads()
}

final class SpaceFileUploadService: SpaceFileUploadServiceProtocol {

    private let fileActionsService: any FileActionsServiceProtocol
    private let taskState = OSAllocatedUnfairLock(initialState: TaskState())

    var uploadStateStream: AnyAsyncSequence<UploadState> {
        uploadStateStreamInternal.eraseToAnyAsyncSequence()
    }
    private let uploadStateStreamInternal = AsyncToManyStream<UploadState>()

    init(fileActionsService: any FileActionsServiceProtocol) {
        self.fileActionsService = fileActionsService
    }

    // MARK: - SpaceFileUploadServiceProtocol

    func uploadPhotoItems(_ items: [PhotosPickerItem], spaceId: String) {
        runUploadTask(spaceId: spaceId) {
            try await withThrowingTaskGroup(of: Void.self) { group in
                for item in items {
                    group.addTask {
                        let data = try await self.fileActionsService.createFileData(photoItem: item)
                        _ = try await self.fileActionsService.uploadFileObject(spaceId: spaceId, data: data, origin: .none)
                    }
                }
                try await group.waitForAll()
            }
        }
    }

    func uploadFiles(_ urls: [URL], spaceId: String) {
        runUploadTask(spaceId: spaceId) {
            try await withThrowingTaskGroup(of: Void.self) { group in
                for url in urls {
                    group.addTask {
                        let data = try self.createFileDataWithSecurityScopedAccess(url)
                        _ = try await self.fileActionsService.uploadFileObject(spaceId: spaceId, data: data, origin: .none)
                    }
                }
                try await group.waitForAll()
            }
        }
    }

    func uploadImagePickerMedia(type: ImagePickerMediaType, spaceId: String) {
        runUploadTask(spaceId: spaceId) { [weak self] in
            guard let self else { return }
            let data: FileData
            switch type {
            case .image(let image, let type):
                data = try fileActionsService.createFileData(image: image, type: type)
            case .video(let file):
                data = try fileActionsService.createFileData(fileUrl: file)
            }
            _ = try await fileActionsService.uploadFileObject(spaceId: spaceId, data: data, origin: .none)
        }
    }

    func cancelAllUploads() {
        let cancellation = taskState.withLock { state in
            let tasks = Array(state.tasks)
            state.tasks.removeAll()
            for (identifier, _) in tasks {
                state.pendingStates.append(UploadState(
                    spaceId: identifier.spaceId, isFinished: true, error: CancellationError()
                ))
            }
            return (tasks, state.claimPublication())
        }

        // Task cancellation can invoke handlers. Keep both cancellation and
        // release of the captured tasks outside the registry lock.
        for (_, task) in cancellation.0 {
            task.cancel()
        }
        if cancellation.1 {
            publishPendingStates()
        }
    }

    // MARK: - Private

    private func createFileDataWithSecurityScopedAccess(_ url: URL) throws -> FileData {
        let hasSecurityScopedAccess = url.startAccessingSecurityScopedResource()
        defer {
            if hasSecurityScopedAccess {
                url.stopAccessingSecurityScopedResource()
            }
        }
        // A sandbox-local URL may need no additional grant. Let the original
        // copy and metadata read report the actual file-access outcome.
        return try fileActionsService.createFileData(fileUrl: url)
    }

    private func runUploadTask(spaceId: String, work: @Sendable @escaping () async throws -> Void) {
        let identifier = ActiveTaskIdentifier(spaceId: spaceId, taskId: UUID())
        taskState.withLock { state in
            // The new Task enters through the same lock, so it cannot finish
            // or be admitted to work before its handle is registered.
            state.tasks[identifier] = Task {
                guard beginUpload(identifier) else { return }
                do {
                    try Task.checkCancellation()
                    try await work()
                    finishUpload(identifier, error: nil)
                } catch {
                    finishUpload(identifier, error: error)
                }
            }
        }
    }

    private func beginUpload(_ identifier: ActiveTaskIdentifier) -> Bool {
        let admission = taskState.withLock { state in
            guard state.tasks[identifier] != nil else { return (false, false) }
            state.pendingStates.append(UploadState(
                spaceId: identifier.spaceId, isFinished: false, error: nil
            ))
            return (true, state.claimPublication())
        }
        if admission.1 {
            publishPendingStates()
        }
        return admission.0
    }

    private func finishUpload(_ identifier: ActiveTaskIdentifier, error: (any Error)?) {
        let completion = taskState.withLock { state -> (Task<Void, Never>?, Bool) in
            guard let task = state.tasks.removeValue(forKey: identifier) else {
                // Cancellation already owns this operation's terminal state.
                return (nil, false)
            }
            state.pendingStates.append(UploadState(
                spaceId: identifier.spaceId, isFinished: true, error: error
            ))
            return (task, state.claimPublication())
        }
        if completion.1 {
            publishPendingStates()
        }
        withExtendedLifetime(completion.0) {}
    }

    private func publishPendingStates() {
        while true {
            let pending = taskState.withLock { state in
                guard !state.pendingStates.isEmpty else {
                    state.isPublishing = false
                    return [UploadState]()
                }
                let pending = state.pendingStates
                state.pendingStates.removeAll(keepingCapacity: true)
                return pending
            }
            guard !pending.isEmpty else { return }
            // A single publisher preserves the registry's event order without
            // invoking the original stream or releasing event payloads in its lock.
            for state in pending {
                uploadStateStreamInternal.send(state)
            }
        }
    }

    private struct TaskState: Sendable {
        var tasks: [ActiveTaskIdentifier: Task<Void, Never>] = [:]
        var pendingStates: [UploadState] = []
        var isPublishing = false

        mutating func claimPublication() -> Bool {
            guard !isPublishing, !pendingStates.isEmpty else { return false }
            isPublishing = true
            return true
        }
    }
}

struct UploadState: Sendable {
    let spaceId: String
    let isFinished: Bool
    let error: (any Error)?
}

struct ActiveTaskIdentifier: Hashable {
    let spaceId: String
    let taskId: UUID
}
