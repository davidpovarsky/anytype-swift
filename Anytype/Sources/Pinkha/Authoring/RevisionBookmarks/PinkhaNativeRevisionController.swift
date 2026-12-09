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
    private var originalOperationBusy = false
    /// Existing callers still own only their original busy flag. This consumer's
    /// separate lease cannot clear a newer original operation's busy state.
    var busy: Bool {
        get { originalOperationBusy || editionNameRemovalBusyID != nil }
        set { originalOperationBusy = newValue }
    }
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


    enum EditionNameRemovalFailure: Error {
        case changedReview, refreshRequired
    }

    private struct EditionNameRemovalAuthority {
        let reviewID: UUID
        let ownerID: ObjectIdentifier
        let source: EditorDocumentWriteSourceBinding
    }

    private(set) var editionNameRemoval = PinkhaRevisionNameRemovalPresentation()
    private(set) var editionNameRemovalFailure: Error?
    @ObservationIgnored private let editionNameRemovalControllerID = UUID()
    private var editionNameRemovalPresentationID: UUID?
    private var editionNameRemovalBusyID: UUID?
    @ObservationIgnored private var editionNameRemovalAuthority: EditionNameRemovalAuthority?
    @ObservationIgnored private var editionNameRemovalTasks: [UUID: Task<Void, Never>] = [:]

    var editionNameRemovalHistoryGeneration: UUID { historyGeneration }
    var isEditionNameRemovalActive: Bool { editionNameRemovalBusyID != nil }

    var canPrepareEditionNameRemoval: Bool {
        guard !busy, !editionNameRemoval.requiresRefresh,
              editionNameRemovalPresentationID != nil, canEdit(), let nativeOwner else { return false }
        do {
            let source = try nativeOwner.childSourceBinding()
            try source.validate()
            return true
        } catch { return false }
    }

    func enterEditionNameRemovalPresentation(_ presentationID: UUID) {
        guard editionNameRemovalPresentationID != presentationID else { return }
        retireEditionNameRemovalPresentation()
        editionNameRemovalPresentationID = presentationID
    }

    func leaveEditionNameRemovalPresentation(_ presentationID: UUID) {
        guard editionNameRemovalPresentationID == presentationID else { return }
        editionNameRemovalPresentationID = nil
        retireEditionNameRemovalPresentation()
    }

    func retireEditionNameRemovalIfHistoryChanged(_ presentationID: UUID) {
        guard editionNameRemovalPresentationID == presentationID,
              let review = editionNameRemoval.review,
              review.scope.historyGeneration != historyGeneration else { return }
        retireEditionNameRemovalPresentation()
    }

    func prepareEditionNameRemoval(_ bookmark: PinkhaRevisionBookmark,
                                   presentationID: UUID) throws {
        guard !busy, editionNameRemovalPresentationID == presentationID else {
            throw EditionNameRemovalFailure.changedReview
        }
        guard !editionNameRemoval.requiresRefresh else {
            throw EditionNameRemovalFailure.refreshRequired
        }
        try requireEditing()
        let owner = try requiredNativeOwner()
        // Borrow the real original source/account generations and parent
        // retirement. This does not construct a writer or a new source binding.
        let source = try owner.childSourceBinding()
        try source.validate()
        let scope = editionNameRemovalScope(presentationID)
        guard let review = editionNameRemoval.present(bookmark, scope: scope,
                                                       displayedBookmarks: editions) else {
            throw EditionNameRemovalFailure.changedReview
        }
        editionNameRemovalAuthority = .init(
            reviewID: review.id, ownerID: ObjectIdentifier(owner), source: source)
        editionNameRemovalFailure = nil
    }

    func cancelEditionNameRemovalConfirmation(
        _ review: PinkhaRevisionNameRemovalPresentation.Review, presentationID: UUID
    ) {
        guard editionNameRemovalPresentationID == presentationID,
              editionNameRemoval.cancelConfirmation(review) else { return }
        editionNameRemovalAuthority = nil
        editionNameRemovalFailure = nil
    }

    /// Exact review admission and the owned busy lease are synchronous, before
    /// creating a Task. A late native dialog-dismiss callback cannot undo this.
    func removeEditionName(_ review: PinkhaRevisionNameRemovalPresentation.Review,
                           presentationID: UUID) throws {
        guard !busy, editionNameRemovalTasks.isEmpty,
              editionNameRemovalPresentationID == presentationID,
              let authority = editionNameRemovalAuthority else {
            throw EditionNameRemovalFailure.changedReview
        }
        try validateEditionNameRemoval(review, authority: authority, writing: true)
        guard PinkhaRevisionNameRemovalPresentation.containsExactBookmark(
            review.bookmark, in: editions),
              let request = editionNameRemoval.begin(review) else {
            throw EditionNameRemovalFailure.changedReview
        }
        editionNameRemovalBusyID = request.id
        editionNameRemovalFailure = nil
        let task = Task { @MainActor [self] in
            await performEditionNameRemoval(request, authority: authority)
        }
        editionNameRemovalTasks[request.id] = task
    }

    /// A retry after an uncertain write or failed post-ACK read only lists the
    /// original names. It never dispatches remove, setVersion or another save.
    func refreshEditionNamesAfterRemoval(
        _ review: PinkhaRevisionNameRemovalPresentation.Review, presentationID: UUID
    ) throws {
        guard !busy, editionNameRemovalTasks.isEmpty,
              editionNameRemovalPresentationID == presentationID,
              let authority = editionNameRemovalAuthority else {
            throw EditionNameRemovalFailure.changedReview
        }
        try validateEditionNameRemoval(review, authority: authority, writing: false)
        guard let request = editionNameRemoval.beginRefresh(
            review, scope: editionNameRemovalScope(presentationID)) else {
            throw EditionNameRemovalFailure.changedReview
        }
        editionNameRemovalBusyID = request.id
        editionNameRemovalFailure = nil
        let task = Task { @MainActor [self] in
            defer { finishEditionNameRemovalTask(request.id) }
            await performEditionNameRefresh(request, authority: authority)
        }
        editionNameRemovalTasks[request.id] = task
    }

    private func editionNameRemovalScope(_ presentationID: UUID)
        -> PinkhaRevisionNameRemovalPresentation.Scope {
        .init(controllerID: editionNameRemovalControllerID, presentationID: presentationID,
              historyGeneration: historyGeneration, objectID: objectID, spaceID: spaceID)
    }

    /// Consumer identity checks intentionally do not reinterpret Task
    /// cancellation as loss of a positive original acknowledgement.
    private func editionNameRemovalScopeIsCurrent(
        _ scope: PinkhaRevisionNameRemovalPresentation.Scope
    ) -> Bool {
        guard let presentationID = editionNameRemovalPresentationID else { return false }
        return scope == editionNameRemovalScope(presentationID)
    }

    private func validateEditionNameRemoval(
        _ review: PinkhaRevisionNameRemovalPresentation.Review,
        authority: EditionNameRemovalAuthority, writing: Bool
    ) throws {
        guard editionNameRemovalScopeIsCurrent(review.scope),
              editionNameRemoval.review == review,
              authority.reviewID == review.id,
              editionNameRemovalAuthority?.reviewID == review.id else {
            throw EditionNameRemovalFailure.changedReview
        }
        if writing { try requireEditing() }
        let owner = try requiredNativeOwner()
        guard ObjectIdentifier(owner) == authority.ownerID else {
            throw EditionNameRemovalFailure.changedReview
        }
        try authority.source.validate()
    }

    private func performEditionNameRemoval(
        _ request: PinkhaRevisionNameRemovalPresentation.Request,
        authority: EditionNameRemovalAuthority
    ) async {
        defer { finishEditionNameRemovalTask(request.id) }
        do {
            try validateEditionNameRemoval(request.review, authority: authority, writing: true)
            guard editionNameRemoval.isCurrent(request) else {
                throw EditionNameRemovalFailure.changedReview
            }
            let fresh = try await bookmarks.list()
            try validateEditionNameRemoval(request.review, authority: authority, writing: true)
            guard editionNameRemoval.isCurrent(request),
                  PinkhaRevisionNameRemovalPresentation.containsExactBookmark(
                    request.review.bookmark, in: fresh),
                  editionNameRemoval.markOriginalOperationStarted(request) else {
                throw EditionNameRemovalFailure.changedReview
            }
            // The original store accepts id only, then rereads/CASes internally.
            // This consumer witness does not make that API atomic across clients
            // or change its existing String-ID comparison contract.
            try await bookmarks.remove(id: request.review.bookmark.id)
        } catch {
            if !editionNameRemovalScopeIsCurrent(request.review.scope) {
                editionNameRemoval.retire()
            }
            if editionNameRemoval.fail(request) { editionNameRemovalFailure = error }
            return
        }

        // Observe actual normal return before any later cancellation/read check.
        // An original completedWithoutOwnership throw took the failure path.
        if !editionNameRemovalScopeIsCurrent(request.review.scope) {
            editionNameRemoval.retire()
        }
        guard editionNameRemoval.acknowledge(request) else { return }
        editionNameRemovalFailure = nil
        guard let refresh = editionNameRemoval.beginRefresh(
            request.review, scope: request.review.scope) else { return }
        await performEditionNameRefresh(refresh, authority: authority)
    }

    private func performEditionNameRefresh(
        _ request: PinkhaRevisionNameRemovalPresentation.RefreshRequest,
        authority: EditionNameRemovalAuthority
    ) async {
        do {
            try validateEditionNameRemoval(request.review, authority: authority, writing: false)
            guard editionNameRemoval.isCurrent(request) else {
                throw EditionNameRemovalFailure.changedReview
            }
            let fresh = try await bookmarks.list()
            try validateEditionNameRemoval(request.review, authority: authority, writing: false)
            guard editionNameRemoval.isCurrent(request),
                  editionNameRemoval.completeRefresh(request, bookmarks: fresh) else {
                throw EditionNameRemovalFailure.changedReview
            }
            // Only this actual, current original read replaces the displayed list.
            editions = fresh
            editionNameRemovalFailure = nil
        } catch {
            if !editionNameRemovalScopeIsCurrent(request.review.scope) {
                editionNameRemoval.retire()
            }
            if editionNameRemoval.failRefresh(request) { editionNameRemovalFailure = error }
        }
    }

    private func retireEditionNameRemovalPresentation() {
        editionNameRemoval.retire()
        editionNameRemovalAuthority = nil
        editionNameRemovalFailure = nil
        // Cancellation is cooperative. Keep every actual unfinished own handle;
        // the normal task finalizer alone releases its busy lease and retention.
        for task in editionNameRemovalTasks.values { task.cancel() }
    }

    private func finishEditionNameRemovalTask(_ id: UUID) {
        editionNameRemovalTasks.removeValue(forKey: id)
        if editionNameRemovalBusyID == id { editionNameRemovalBusyID = nil }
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
