#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Combine
import Darwin
import Foundation
import ImageIO
import QuickLook
import UIKit
import UniformTypeIdentifiers
import PinkhaAnyEngine
import PinkhaAnyHost
import Services
import UnifiedDocumentsSDK

/// Presentation metadata from the current native typed row. It is never put in
/// BlockFile.metadata.targetObjectId, FilesV2 or a Heart document cache.
struct ManagedAnyAssetRow: Sendable, Equatable {
    let reference: UnifiedDocumentReference
    let ownerGeneration: UUID
    let blockID: String
    let value: AnyStructuralManagedAssetReferenceValue
    let identity: String
    var name: String { value.assetRecord.asset.name }
    var mime: String { value.assetRecord.asset.mime }
    var size: Int64 { value.assetRecord.asset.size }

    init(observed: ManagedAnyCompleteReadObservation, row: AnyStructuralManagedAssetReferenceReadRow) throws {
        guard let read = observed.assetRead, row.supported, let value = row.reference,
              let actual = read.reference(for: row.blockID),
              try ManagedAnyCompleteEvidence.same(row.original, actual.original) else {
            throw AnyManagedCompleteEditorFailure.unsupportedBody(row.blockID)
        }
        try read.requireSameWindow(observed.read)
        try ManagedAnyCompleteAssetEvidence.requireScope(value.assetRecord, reference: observed.reference)
        reference = observed.reference; ownerGeneration = observed.ownerGeneration
        blockID = row.blockID; self.value = value
        identity = AnyContentDigest.sha256(try ManagedAnyCompleteEvidence.bytes(.object([
            "Window": observed.read.editor.original, "Row": row.original,
            "Generation": .string(observed.ownerGeneration.uuidString), "Run": .string(observed.engineStartedAt)
        ])))
    }
    static func == (a: Self, b: Self) -> Bool {
        a.reference == b.reference && a.ownerGeneration == b.ownerGeneration &&
            a.identity == b.identity && ManagedAnyCompleteEvidence.exact(a.blockID, b.blockID)
    }
}

@MainActor
struct EditorCapturedAssetSubmission {
    let perform: @MainActor () async throws -> Bool
}

/// Optional original EditorPage dependency. No Store, journal, client, engine,
/// upload service or permission token escapes into a file/image view model.
@MainActor
protocol EditorManagedAssetMediaServices: AnyObject {
    var invalidated: AnyPublisher<Void, Never> { get }
    var canAppend: Bool { get }
    func row(blockID: String) -> ManagedAnyAssetRow?
    func image(for row: ManagedAnyAssetRow) async throws -> UIImage
    func preview(for row: ManagedAnyAssetRow) async throws -> ManagedAnyAssetPreviewItem
    func append(fileURL: URL, name: String, mime: String, consent: Bool) async throws
    func captureRemove(blockIDs: [String]) throws -> EditorCapturedAssetSubmission
    func captureMove(blockIDs: [String], targetContextID: String, targetID: String,
                     position: BlockPosition) throws -> EditorCapturedAssetSubmission
    func trackTask(_ task: Task<Void, any Error>)
    func refuse(_ action: String)
    func report(_ error: any Error)
}

/// One exact verified local presentation copy. It has a random private path,
/// not a native identity; QuickLook can read it but cannot edit the source.
@MainActor
final class ManagedAnyAssetPreviewItem: NSObject, QLPreviewItem {
    private(set) var previewItemURL: URL?
    let previewItemTitle: String?
    let id = UUID()
    private let inode: UInt64
    private let digest: String
    private let directory: URL
    private var finished = false
    weak var controller: AnytypePreviewController?
    var onFinish: (@MainActor () -> Void)?

    init(url: URL, directory: URL, title: String, digest: String) throws {
        let attributes = try FileManager.default.attributesOfItem(atPath: url.path)
        guard url.deletingLastPathComponent() == directory,
              attributes[.type] as? FileAttributeType == .typeRegular,
              let inode = attributes[.systemFileNumber] as? NSNumber else {
            throw AnyManagedCompleteEditorFailure.unavailable
        }
        previewItemURL = url; previewItemTitle = title; self.directory = directory
        self.inode = inode.uint64Value; self.digest = digest
        super.init()
    }

    /// Called after actual dismissal, or by mount drain after dismiss completes.
    /// A changed/unknown path is retained; it is never deleted as an original.
    func finish() {
        guard !finished else { return }; finished = true
        if let url = previewItemURL,
           url.deletingLastPathComponent() == directory,
           let attributes = try? FileManager.default.attributesOfItem(atPath: url.path),
           attributes[.type] as? FileAttributeType == .typeRegular,
           (attributes[.systemFileNumber] as? NSNumber)?.uint64Value == inode,
           let size = attributes[.size] as? NSNumber,
           size.int64Value <= Int64(AnyManagedAssetSource.maximumBytes),
           let data = try? Data(contentsOf: url), AnyContentDigest.sha256(data) == digest {
            try? FileManager.default.removeItem(at: url)
        }
        previewItemURL = nil
        let callback = onFinish; onFinish = nil; callback?()
    }

    func close() async {
        if let controller, controller.presentingViewController != nil {
            controller.viewIfLoaded?.isHidden = true
            await withCheckedContinuation { continuation in
                controller.dismiss(animated: false) { continuation.resume() }
            }
        }
        finish()
    }
}

@MainActor
final class ManagedAnyCompleteAssetMedia: EditorManagedAssetMediaServices {
    private let document: ManagedAnyCompleteDocument
    private let provider: ManagedAnyCompleteOperationProvider
    private let owner: EditorDocumentWriteOwner
    private let receiver: ManagedAnyCompleteInputReceiver
    private let host: AnyManagedOriginalEditorHost
    private let invalidation = PassthroughSubject<Void, Never>()
    private var retired = false
    private var selecting = false
    private var tasks: [UUID: Task<Void, any Error>] = [:]
    private var reads: [UUID: Task<Data, any Error>] = [:]
    private var previews: [UUID: ManagedAnyAssetPreviewItem] = [:]
    private var previewDirectory: URL?
    private var previewUnavailable = false
    var invalidated: AnyPublisher<Void, Never> { invalidation.eraseToAnyPublisher() }
    var canAppend: Bool { !retired && !selecting && (try? document.assetSelectionBase(append: true)) != nil }

    init(document: ManagedAnyCompleteDocument, provider: ManagedAnyCompleteOperationProvider,
         owner: EditorDocumentWriteOwner, receiver: ManagedAnyCompleteInputReceiver,
         host: AnyManagedOriginalEditorHost) {
        self.document = document; self.provider = provider; self.owner = owner
        self.receiver = receiver; self.host = host
    }

    func row(blockID: String) -> ManagedAnyAssetRow? {
        guard !retired, (try? owner.validateDocument(document)) != nil,
              let observed = try? document.assetReadObservation(),
              let row = observed.assetRead?.reference(for: blockID) else { return nil }
        return try? .init(observed: observed, row: row)
    }

    private func require(_ selected: ManagedAnyAssetRow) throws {
        try Task.checkCancellation(); try owner.validateDocument(document)
        guard !retired, row(blockID: selected.blockID) == selected else {
            throw AnyManagedCompleteEditorFailure.staleCapture
        }
    }

    private func content(for selected: ManagedAnyAssetRow) async throws -> Data {
        try require(selected)
        guard reads.count < 2 else { throw AnyManagedCompleteEditorFailure.inputLimit }
        let id = UUID(), provider = provider, owner = owner, document = document
        let task = Task<Data, any Error> { @MainActor in
            try await owner.performRead(contextId: document.objectId, spaceId: document.spaceId) {
                try await provider.readAssetContent(selected.value.assetRecord)
            }
        }
        reads[id] = task; defer { reads.removeValue(forKey: id) }
        let data = try await withTaskCancellationHandler(operation: { try await task.value }, onCancel: { task.cancel() })
        try require(selected)
        return data
    }

    func image(for selected: ManagedAnyAssetRow) async throws -> UIImage {
        guard selected.value.presentation == .image else { throw AnyManagedCompleteEditorFailure.unsupportedAction("assetImage") }
        let data = try await content(for: selected)
        guard let source = CGImageSourceCreateWithData(data as CFData, nil),
              let image = CGImageSourceCreateThumbnailAtIndex(source, 0, [
                kCGImageSourceCreateThumbnailFromImageAlways: true,
                kCGImageSourceCreateThumbnailWithTransform: true,
                kCGImageSourceThumbnailMaxPixelSize: 2048,
                kCGImageSourceShouldCacheImmediately: true
              ] as CFDictionary) else { throw AnyManagedCompleteEditorFailure.unsupportedAction("assetImageDecode") }
        try require(selected)
        return UIImage(cgImage: image) // Display only; original bytes are unchanged.
    }

    func preview(for selected: ManagedAnyAssetRow) async throws -> ManagedAnyAssetPreviewItem {
        guard previews.isEmpty, !previewUnavailable else { throw AnyManagedCompleteEditorFailure.inputLimit }
        // Reserve this one-copy slot before the first suspension.
        previewUnavailable = true
        let data = try await content(for: selected)
        try require(selected)
        let directory: URL
        if let existing = previewDirectory { directory = existing }
        else {
            directory = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString, isDirectory: true)
            try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: false,
                attributes: [.posixPermissions: 0o700, .protectionKey: FileProtectionType.complete])
            previewDirectory = directory
        }
        // QuickLook receives only a system MIME-derived suffix. The random
        // basename never contains a native ID or the untrusted display name.
        let suffix = UTType(mimeType: selected.mime)?.preferredFilenameExtension
        let safeSuffix = suffix.flatMap { value -> String? in
            guard !value.isEmpty, value.utf8.count <= 16,
                  value.utf8.allSatisfy({ (48...57).contains($0) || (65...90).contains($0) || (97...122).contains($0) }) else { return nil }
            return value
        }
        let url = directory.appendingPathComponent(UUID().uuidString + (safeSuffix.map { "." + $0 } ?? ""))
        try data.write(to: url, options: [.withoutOverwriting, .completeFileProtection])
        try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: url.path)
        guard try Data(contentsOf: url) == data else { throw AnyManagedCompleteEditorFailure.invalidSavedEvidence }
        let item = try ManagedAnyAssetPreviewItem(url: url, directory: directory,
            title: selected.name, digest: selected.value.assetRecord.asset.sha256)
        previews[item.id] = item
        item.onFinish = { [weak self, weak item] in
            guard let self, let item else { return }
            previews.removeValue(forKey: item.id)
            // Failure paths retain the one-copy reservation. Only verified
            // presentation cleanup permits another copy within this mount.
            previewUnavailable = FileManager.default.fileExists(atPath: url.path)
        }
        return item
    }

    func append(fileURL: URL, name: String, mime: String, consent: Bool) async throws {
        guard canAppend else { throw AnyManagedCompleteEditorFailure.unavailable }
        let base = try document.assetSelectionBase(append: true)
        selecting = true; defer { selecting = false }
        let accessed = fileURL.startAccessingSecurityScopedResource()
        defer { if accessed { fileURL.stopAccessingSecurityScopedResource() } }
        let source = try await AnyManagedAssetSource.read(fileURL: fileURL)
        try Task.checkCancellation(); try owner.validateDocument(document)
        guard !retired else { throw AnyManagedCompleteEditorFailure.retired }
        let submission = try receiver.captureAssetAppend(source: source, name: name, mime: mime,
            consent: consent, base: base)
        if try await submission.perform() {
            try owner.validateDocument(document)
            try await document.refreshFromNative()
        }
    }

    func insert(record: AnyStructuralManagedAssetRecord, presentation: AnyStructuralManagedAssetPresentation,
                relativeTo targetID: String, placement: AnyStructuralRichPlacement) throws -> EditorCapturedAssetSubmission {
        try ManagedAnyCompleteAssetEvidence.requireScope(record, reference: document.reference)
        return try receiver.captureAssetReference(.insert(record, presentation: presentation,
            relativeTo: targetID, placement: placement))
    }
    func captureRemove(blockIDs: [String]) throws -> EditorCapturedAssetSubmission {
        guard blockIDs.count == 1, let id = blockIDs.first, row(blockID: id) != nil else {
            throw AnyManagedCompleteEditorFailure.unsupportedAction("assetSingleReferenceRemoval")
        }
        return try receiver.captureAssetReference(.remove(blockID: id))
    }

    func move(blockID: String, relativeTo targetID: String,
              placement: AnyStructuralRichPlacement) throws -> EditorCapturedAssetSubmission {
        guard row(blockID: blockID) != nil else {
            throw AnyManagedCompleteEditorFailure.unsupportedAction("assetSingleSameDocumentMove")
        }
        return try receiver.captureAssetReference(.move(blockID: blockID, relativeTo: targetID, placement: placement))
    }

    func recover(operationID: String, action: AnyManagedOriginalAssetRecovery) async throws {
        guard !retired else { throw AnyManagedCompleteEditorFailure.retired }
        if try await receiver.recoverAsset(operationID: operationID, action: action) {
            try owner.validateDocument(document)
            if document.hasRefreshFailure { try await document.refreshFromNative() }
        }
    }
    func captureMove(blockIDs: [String], targetContextID: String, targetID: String,
                     position: BlockPosition) throws -> EditorCapturedAssetSubmission {
        guard blockIDs.count == 1, let id = blockIDs.first, row(blockID: id) != nil,
              ManagedAnyCompleteEvidence.exact(targetContextID, document.objectId) else {
            throw AnyManagedCompleteEditorFailure.unsupportedAction("assetSingleSameDocumentMove")
        }
        return try receiver.captureAssetReference(.move(blockID: id, relativeTo: targetID,
            placement: ManagedAnyCompleteRichInput.placement(position)))
    }

    func trackTask(_ task: Task<Void, any Error>) {
        if retired { task.cancel() }
        let id = UUID(); tasks[id] = task; document.trackTextTask(task)
        Task { @MainActor [weak self] in
            let result = await task.result
            self?.tasks.removeValue(forKey: id)
            if case .failure(let error) = result { self?.report(error) }
        }
    }
    func refuse(_ action: String) { if !retired { host.onUnsupportedAction("managedAsset." + action) } }
    func report(_ error: any Error) { if !retired, document.isOpened { host.onError(error) } }

    func retire() {
        guard !retired else { return }; retired = true
        invalidation.send()
        for task in tasks.values { task.cancel() }
        for task in reads.values { task.cancel() }
        for item in previews.values { item.controller?.viewIfLoaded?.isHidden = true }
    }
    func drain() async {
        for task in Array(tasks.values) { _ = await task.result }
        for task in Array(reads.values) { _ = await task.result }
        for item in Array(previews.values) { await item.close() }
        if let directory = previewDirectory { _ = directory.path.withCString { rmdir($0) } }
        // rmdir removes only our empty private directory. Unknown/changed files
        // stay retained; no recursive removal, native/caller file or cache edit.
    }
}
#endif
