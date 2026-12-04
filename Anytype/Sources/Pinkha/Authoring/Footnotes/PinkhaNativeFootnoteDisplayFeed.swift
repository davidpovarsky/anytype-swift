import Foundation
import UIKit
import Combine
import Factory
import Services
import SwiftProtobuf
import PinkhaKit

/// Implemented only by the ORIGINAL text content view. Binding is idempotent;
/// the consumer clears its adornments on reuse/unmount or when the feed is nil.
@MainActor
protocol PinkhaNativeFootnoteDisplayConsumerV1: AnyObject {
    func bindPinkhaFootnoteDisplayV1(_ feed: PinkhaNativeFootnoteDisplayFeed?)
}

/// One mounted editor's ephemeral presentation feed. No alternate document,
/// ordinal persistence, text replacement or per-glyph native request exists here.
@MainActor
final class PinkhaNativeFootnoteDisplayFeed {
    private struct CachedDisplay {
        let value: PinkhaFootnoteDisplayV1
        let originalMarks: Data
    }

    /// Temporary original-input fence, discarded when this one refresh ends.
    /// Native marks/fields use their EXISTING protobuf codec, never a new parser.
    private struct BlockFence: Equatable {
        let id: Data
        let children: [Data]
        let text: Data?
        let marks: Data?
        let note: Data?
    }

    private weak var editor: EditorPageController?
    private weak var model: (any EditorPageViewModelProtocol)?
    private weak var window: UIWindow?
    private weak var nativeOwner: EditorDocumentWriteOwner?
    private let document: any BaseDocumentProtocol
    private let accountStorage: any BasicUserInfoStorageProtocol
    private let accountID: String
    private let spaceID: String
    private let objectID: String
    private let windowID: String
    private let hostIsCurrent: @MainActor () -> Bool
    private let changed = PassthroughSubject<Void, Never>()
    private var subscription: AnyCancellable?
    private var refreshTask: Task<Void, Never>?
    private var generation: UInt64 = 0
    private var readyGeneration: UInt64?
    private var cached: [String: CachedDisplay] = [:]
    private var retired = false
    private(set) var lastFailure: Error?

    var changes: AnyPublisher<Void, Never> { changed.eraseToAnyPublisher() }
    var isCurrent: Bool { (try? validate()) != nil }

    init(editor: EditorPageController,
         accountStorage: any BasicUserInfoStorageProtocol = Container.shared.basicUserInfoStorage(),
         isCurrent: @escaping @MainActor () -> Bool) throws {
        guard let model = editor.viewModel, let window = editor.viewIfLoaded?.window,
              let windowID = window.windowScene?.session.persistentIdentifier,
              !windowID.isEmpty, !accountStorage.usersId.isEmpty else {
            throw PinkhaNativeBlockNavigationError.staleContext
        }
        guard let owner = model.pinkhaOriginalWriteOwner else {
            throw EditorDocumentWriteError.rejected(.unqualifiedDispatch)
        }
        self.editor = editor; self.model = model; self.window = window
        nativeOwner = owner; document = model.document
        self.accountStorage = accountStorage; accountID = accountStorage.usersId
        spaceID = document.spaceId; objectID = document.objectId; self.windowID = windowID
        hostIsCurrent = isCurrent
        _ = try validate()
        subscription = document.syncPublisher
            .filter { updates in updates.contains { $0 != .syncStatus } }
            .receiveOnMain()
            .sink { [weak self] _ in self?.requestRefresh() }
        requestRefresh()
    }

    /// A synchronous, byte-validated cache read for the ORIGINAL renderer.
    /// The caller supplies its current native input state, not a model estimate.
    func display(blockID: String, currentText: String, isComposing: Bool,
                 hasPendingLocalChanges: Bool) -> PinkhaFootnoteDisplayV1? {
        guard !isComposing, !hasPendingLocalChanges, readyGeneration == generation,
              (try? validate()) != nil, let item = cached[blockID],
              item.value.matches(blockID: blockID, currentText: currentText),
              let block = document.infoContainer.get(id: blockID),
              block.id.utf8.elementsEqual(blockID.utf8), let text = block.textContent,
              text.text.utf8.elementsEqual(currentText.utf8),
              let marks = try? text.marks.serializedData(), marks == item.originalMarks else { return nil }
        return item.value
    }

    func invalidate() {
        guard !retired else { return }
        retired = true; generation &+= 1; readyGeneration = nil
        refreshTask?.cancel(); refreshTask = nil
        subscription = nil; cached.removeAll()
        changed.send()
    }

    /// Called by the original cell attachment path and by our mounted host for
    /// already-visible cells. This binds existing native views; it draws nothing.
    static func bind(in view: UIView, feed: PinkhaNativeFootnoteDisplayFeed?) {
        var pending = [view]
        while let next = pending.popLast() {
            if let consumer = next as? any PinkhaNativeFootnoteDisplayConsumerV1 {
                consumer.bindPinkhaFootnoteDisplayV1(feed)
            }
            pending.append(contentsOf: next.subviews)
        }
    }

    private func requestRefresh() {
        guard !retired else { return }
        refreshTask?.cancel(); generation &+= 1
        let requested = generation
        readyGeneration = nil
        let hadDisplay = !cached.isEmpty
        cached.removeAll()
        if hadDisplay { changed.send() }
        refreshTask = Task { @MainActor [weak self] in
            do {
                // Coalesce original native publications; an edit cancels an
                // older snapshot/projection instead of racing its late result.
                try await Task.sleep(for: .milliseconds(120))
                guard let self else { return }
                try await self.refresh(requested)
            } catch is CancellationError {
                // Superseded native publication or retired original host.
            } catch {
                guard let self, !self.retired, self.generation == requested else { return }
                self.lastFailure = error; self.readyGeneration = nil
                self.cached.removeAll(); self.changed.send()
            }
            if let self, self.generation == requested { self.refreshTask = nil }
        }
    }

    private func refresh(_ requested: UInt64) async throws {
        let owner = try validate(requested)
        let original = try PinkhaNativeBlockTraversal(rootID: objectID, container: document.infoContainer).orderedBlocks
        // A document without native note-body markers needs no snapshot RPC.
        guard original.contains(where: { $0.fields[PinkhaFootnoteMetadata.key] != nil }) else {
            _ = try validate(requested)
            readyGeneration = requested; lastFailure = nil
            return
        }
        let before = try Self.fence(original)
        let snapshot = try await PinkhaNativeExportSnapshot.capture(document: document,
            accountStorage: accountStorage, forNavigation: true, nativeOwner: owner)
        _ = try validate(requested)
        guard snapshot.spaceID.utf8.elementsEqual(spaceID.utf8),
              snapshot.objectID.utf8.elementsEqual(objectID.utf8),
              try currentFence() == before else { throw PinkhaNativeBlockNavigationError.staleContext }
        let projected = try await Self.project(snapshot)
        _ = try validate(requested)
        guard try currentFence() == before else { throw PinkhaNativeBlockNavigationError.staleContext }
        var next: [String: CachedDisplay] = [:]
        for (id, value) in projected {
            try Task.checkCancellation()
            guard let block = document.infoContainer.get(id: id), let text = block.textContent,
                  value.matches(blockID: block.id, currentText: text.text) else {
                throw PinkhaNativeBlockNavigationError.staleContext
            }
            next[id] = .init(value: value, originalMarks: try text.marks.serializedData())
        }
        _ = try validate(requested)
        cached = next; readyGeneration = requested; lastFailure = nil
        changed.send()
    }

    private func validate(_ requested: UInt64? = nil) throws -> EditorDocumentWriteOwner {
        try Task.checkCancellation()
        guard !retired, requested == nil || requested == generation, hostIsCurrent(),
              let editor, let model, let window, let nativeOwner,
              editor.viewModel === model, model.document === document,
              model.pinkhaOriginalWriteOwner === nativeOwner,
              editor.viewIfLoaded?.window === window,
              document.isOpened, document.mode.isHandling, document.details?.isDeleted != true,
              accountStorage.usersId.utf8.elementsEqual(accountID.utf8),
              document.spaceId.utf8.elementsEqual(spaceID.utf8),
              document.objectId.utf8.elementsEqual(objectID.utf8),
              window.windowScene?.session.persistentIdentifier.utf8.elementsEqual(windowID.utf8) == true else {
            throw PinkhaNativeBlockNavigationError.staleContext
        }
        try nativeOwner.validateDocument(document)
        return nativeOwner
    }

    private func currentFence() throws -> [BlockFence] {
        try Self.fence(PinkhaNativeBlockTraversal(rootID: objectID, container: document.infoContainer).orderedBlocks)
    }

    private static func fence(_ blocks: [BlockInformation]) throws -> [BlockFence] {
        try blocks.map { block in
            try Task.checkCancellation()
            return .init(id: Data(block.id.utf8), children: block.childrenIds.map { Data($0.utf8) },
                text: block.textContent.map { Data($0.text.utf8) },
                marks: try block.textContent?.marks.serializedData(),
                note: try block.fields[PinkhaFootnoteMetadata.key]?.serializedData())
        }
    }

    nonisolated private static func project(_ snapshot: PinkhaDocumentExportSnapshot) async throws
        -> [String: PinkhaFootnoteDisplayV1] {
        try Task.checkCancellation()
        let work = Task.detached(priority: .userInitiated) {
            try PinkhaFootnoteDisplayV1.make(snapshot: snapshot)
        }
        return try await withTaskCancellationHandler {
            let value = try await work.value
            try Task.checkCancellation()
            return value
        } onCancel: {
            work.cancel()
        }
    }
}
