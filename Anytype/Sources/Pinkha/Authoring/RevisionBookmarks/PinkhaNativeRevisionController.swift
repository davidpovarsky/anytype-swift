import Foundation
import Observation
import Services
import ProtobufMessages
import PinkhaKit

typealias PinkhaNativeRevision = PinkhaRevisionHistoryEntry

/// A wrapper around the original history commands. No history files or document copies are stored here.
@MainActor
@Observable
final class PinkhaNativeRevisionController {
    struct RestorePlan: Sendable {
        let targetID: String
        let currentID: String
        fileprivate let current: ObjectViewModel
        fileprivate let target: ObjectViewModel
    }

    private var historyPage = PinkhaRevisionHistoryPage()
    private var historyGeneration = UUID()
    var versions: [PinkhaNativeRevision] { historyPage.entries }
    var canLoadOlderHistory: Bool { historyPage.nextCursor != nil }
    private(set) var isLoadingOlderHistory = false
    var editions: [PinkhaRevisionBookmark] = []
    var changes: [PinkhaRevisionTextChange] = []
    var busy = false
    private(set) var recoveryRevisionID: String?

    let objectID: String
    let spaceID: String
    @ObservationIgnored private let bookmarks: PinkhaRevisionBookmarkStore
    @ObservationIgnored private let canEdit: @MainActor () -> Bool
    @ObservationIgnored private weak var nativeOwner: EditorDocumentWriteOwner?
    @ObservationIgnored @Injected(\.historyVersionsService)
    private var history: any HistoryVersionsServiceProtocol
    @ObservationIgnored @Injected(\.objectLifecycleService)
    private var lifecycle: any ObjectLifecycleServiceProtocol

    init(objectID: String, spaceID: String, metadata: any PinkhaResearchMetadataStore,
         canEdit: @escaping @MainActor () -> Bool,
         nativeOwner: EditorDocumentWriteOwner? = nil) {
        self.objectID = objectID; self.spaceID = spaceID; self.canEdit = canEdit
        self.nativeOwner = nativeOwner
        self.bookmarks = PinkhaRevisionBookmarkStore(metadata: metadata, objectID: objectID)
    }

    func refresh(preservingSelection selectedIDs: [String] = []) async throws {
        let generation = UUID()
        historyGeneration = generation
        let owner = try requiredNativeOwner()
        let page = try await owner.performRead(contextId: objectID, spaceId: spaceID,
                                               rpcNames: ["HistoryGetVersions"]) { @MainActor [self] in
            try await history.getVersions(objectId: objectID, lastVersionId: "")
        }
        try Task.checkCancellation()
        guard generation == historyGeneration else { throw CancellationError() }
        try historyPage.replace(with: page.map {
            PinkhaNativeRevision(id: $0.id, date: Date(timeIntervalSince1970: TimeInterval($0.time)))
        }, preservingSelection: selectedIDs)
        let loadedEditions = try await bookmarks.list()
        try Task.checkCancellation()
        guard generation == historyGeneration else { throw CancellationError() }
        editions = loadedEditions
    }

    func loadOlderHistory() async throws {
        guard !isLoadingOlderHistory, let cursor = historyPage.nextCursor else { return }
        let owner = try requiredNativeOwner()
        let generation = historyGeneration
        isLoadingOlderHistory = true
        defer { isLoadingOlderHistory = false }
        let page = try await owner.performRead(contextId: objectID, spaceId: spaceID,
                                               rpcNames: ["HistoryGetVersions"]) { @MainActor [self] in
            try await history.getVersions(objectId: objectID, lastVersionId: cursor)
        }
        try Task.checkCancellation()
        guard generation == historyGeneration else { throw CancellationError() }
        try historyPage.append(page.map {
            PinkhaNativeRevision(id: $0.id, date: Date(timeIntervalSince1970: TimeInterval($0.time)))
        }, after: cursor)
    }

    func comparisonChoices(selectedIDs: [String]) -> [PinkhaRevisionHistoryChoice] {
        historyPage.choices(bookmarks: editions, selectedIDs: selectedIDs)
    }

    func nameCurrentEdition(_ name: String) async throws {
        try requireEditing()
        let current = try await durableCurrent()
        try requireEditing()
        _ = try await bookmarks.save(nativeRevisionID: current.id, name: name)
        editions = try await bookmarks.list()
    }

    func nameEdition(_ revisionID: String, name: String) async throws {
        try requireEditing()
        let snapshot = try await readVersion(revisionID)
        guard snapshot.rootID == objectID else { throw PinkhaRevisionError.missingNativeRevision }
        try requireEditing()
        _ = try await bookmarks.save(nativeRevisionID: revisionID, name: name)
        editions = try await bookmarks.list()
    }

    func compare(previous: String, current: String) async throws {
        guard !previous.isEmpty, !current.isEmpty, previous != current else { throw PinkhaRevisionError.invalidRevision }
        let owner = try requiredNativeOwner()
        changes = try await owner.performRead(contextId: objectID, spaceId: spaceID,
                                              rpcNames: ["HistoryDiffVersions", "HistoryShowVersion"]) { @MainActor [self] in
            // Native lineage and snapshots; the text comparison is display only.
            _ = try await history.diffVersions(objectId: objectID, spaceId: spaceID,
                                              currentVersionId: current, previousVersionId: previous)
            let before = try await history.showVersion(objectId: objectID, versionId: previous)
            let after = try await history.showVersion(objectId: objectID, versionId: current)
            guard before.rootID == objectID, after.rootID == objectID else { throw PinkhaRevisionError.invalidRevision }
            return try PinkhaRevisionComparison.changes(before: orderedText(before), after: orderedText(after))
        }
    }

    func prepareRestore(_ targetID: String) async throws -> RestorePlan {
        try requireEditing()
        let current = try await durableCurrent()
        let target = try await readVersion(targetID)
        guard target.rootID == objectID, targetID != current.id else { throw PinkhaRevisionError.invalidRevision }
        try requireEditing()
        return RestorePlan(targetID: targetID, currentID: current.id, current: current.snapshot, target: target)
    }

    /// Must be invoked only after the native confirmation dialog for this exact plan.
    /// Checks again after suspension; a concurrent edit cancels restoration rather than being overwritten.
    func restoreConfirmed(_ plan: RestorePlan, recoveryName: String) async throws {
        let owner = try requiredNativeOwner()
        try requireEditing()
        try await owner.performMutation(contextId: objectID,
                                        requiredPermissions: [.restoreVersionHistory]) { @MainActor [self] in
            try await restoreWithOriginalOwner(plan, recoveryName: recoveryName)
        }
    }

    private func restoreWithOriginalOwner(_ plan: RestorePlan, recoveryName: String) async throws {
        try requireEditing()
        let current = try await durableCurrent()
        guard current.id == plan.currentID, sameContent(current.snapshot, plan.current) else {
            throw PinkhaRevisionError.documentChanged
        }
        let recovery = try await bookmarks.save(nativeRevisionID: plan.currentID, name: recoveryName)
        recoveryRevisionID = recovery.nativeRevisionID
        let retainedNames = try await bookmarks.list()
        let beforeWrite = try await lifecycle.openForPreview(contextId: objectID, spaceId: spaceID)
        guard sameContent(beforeWrite, plan.current) else { throw PinkhaRevisionError.documentChanged }
        try requireEditing()
        try await history.setVersion(objectId: objectID, versionId: plan.targetID)
        let actual = try await lifecycle.openForPreview(contextId: objectID, spaceId: spaceID)
        guard sameContent(actual, plan.target) else { throw PinkhaRevisionError.restoreUnconfirmed }
        // Restoring native root fields also restores their old bookmark list. Merge names back without losing either list.
        try await bookmarks.merge(retainedNames)
        try await refresh()
    }

    private func requireEditing() throws {
        try Task.checkCancellation()
        _ = try requiredNativeOwner()
        guard canEdit() else { throw PinkhaRevisionError.permissionDenied }
    }

    private func durableCurrent() async throws -> (id: String, snapshot: ObjectViewModel) {
        let owner = try requiredNativeOwner()
        return try await owner.performRead(contextId: objectID, spaceId: spaceID,
                                            rpcNames: ["HistoryGetVersions", "HistoryShowVersion", "ObjectShow"]) { @MainActor [self] in
            guard let latest = try await history.getVersions(objectId: objectID, lastVersionId: "").first,
                  !latest.id.isEmpty else { throw PinkhaRevisionError.currentRevisionNotDurable }
            let saved = try await history.showVersion(objectId: objectID, versionId: latest.id)
            let live = try await lifecycle.openForPreview(contextId: objectID, spaceId: spaceID)
            guard saved.rootID == objectID, live.rootID == objectID, sameContent(saved, live) else {
                // Never label an older native revision as the current unsaved content.
                throw PinkhaRevisionError.currentRevisionNotDurable
            }
            return (latest.id, live)
        }
    }

    private func readVersion(_ revisionID: String) async throws -> ObjectViewModel {
        let owner = try requiredNativeOwner()
        return try await owner.performRead(contextId: objectID, spaceId: spaceID,
                                           rpcNames: ["HistoryShowVersion"]) { @MainActor [self] in
            try await history.showVersion(objectId: objectID, versionId: revisionID)
        }
    }

    private func requiredNativeOwner() throws -> EditorDocumentWriteOwner {
        guard let nativeOwner else { throw EditorDocumentWriteError.rejected(.unqualifiedDispatch) }
        try nativeOwner.validateOwnership()
        return nativeOwner
    }

    private func sameContent(_ lhs: ObjectViewModel, _ rhs: ObjectViewModel) -> Bool {
        guard lhs.rootID == objectID, rhs.rootID == objectID else { return false }
        func blocks(_ value: ObjectViewModel) -> [Anytype_Model_Block] {
            value.blocks.map { block in
                var result = block
                result.clearRestrictions() // Permissions are checked from the current live host, not historical restrictions.
                if result.id == objectID {
                    result.fields.fields.removeValue(forKey: PinkhaRevisionBookmarkStore.metadataKey)
                    if result.fields.fields.isEmpty { result.clearFields() }
                }
                return result
            }.sorted { $0.id < $1.id }
        }
        let volatile: Set<String> = ["lastOpenedDate", "lastModifiedDate", "lastModifiedBy", "lastUsedDate"]
        guard let left = lhs.details.first(where: { $0.id == objectID }),
              let right = rhs.details.first(where: { $0.id == objectID }) else { return false }
        return blocks(lhs) == blocks(rhs)
            && left.details.fields.filter { !volatile.contains($0.key) } == right.details.fields.filter { !volatile.contains($0.key) }
    }

    private func orderedText(_ value: ObjectViewModel) throws -> [PinkhaRevisionTextBlock] {
        guard Set(value.blocks.map(\.id)).count == value.blocks.count else { throw PinkhaRevisionError.invalidRevision }
        let blocks = Dictionary(uniqueKeysWithValues: value.blocks.map { ($0.id, $0) })
        var visited = Set<String>()
        var pending = [value.rootID]
        var result: [PinkhaRevisionTextBlock] = []
        while let id = pending.popLast() {
            guard visited.insert(id).inserted, let block = blocks[id] else { throw PinkhaRevisionError.invalidRevision }
            if case .text(let text) = block.content { result.append(.init(id: id, text: text.text)) }
            pending.append(contentsOf: block.childrenIds.reversed())
        }
        return result
    }
}
