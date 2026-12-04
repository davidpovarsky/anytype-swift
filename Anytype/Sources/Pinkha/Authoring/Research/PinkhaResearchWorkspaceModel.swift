import Foundation
import Observation
import PinkhaKit
import TorahInspectorCore

@Observable
@MainActor
final class PinkhaResearchWorkspaceModel {
    private enum Failure: Error { case missingNativeOwner }
    let repository: PinkhaResearchRepository
    let inspectorRepository: TorahInspectorRepository
    let canEdit: () -> Bool
    let availableSources: () -> [TorahAssociationItem]
    let selectedBlockID: () -> String?
    let selectedAnchor: () -> PinkhaSemanticTextAnchor?
    let openSource: (TorahInspectorSelection) -> Void
    let openRelated: (TorahInspectorSelection) -> Void
    let insertSource: (TorahSourceTransfer) async throws -> Void
    let openQuestion: (PinkhaOpenQuestion) -> Void
    let openDocument: (TorahRelatedDocument) -> Void
    private let retentionPolicy: ((TorahSourceTransfer) -> Bool)?
    private let nativeOwner: EditorDocumentWriteOwner?

    private(set) var sources: [PinkhaCollectedSource] = []
    private(set) var questions: [PinkhaOpenQuestion] = []
    private(set) var related: TorahRelatedDocumentsSnapshot?
    private(set) var isLoading = false
    private(set) var isSaving = false
    private(set) var relatedIsLoading = false
    var error: Error?
    var relatedError: Error?
    var selectedSourceID: UUID?
    var searchText = ""
    var groupFilter = ""
    var showsResolved = false
    var questionKindFilter: PinkhaQuestionKind?
    var pendingTransfer: TorahSourceTransfer?
    private var loadGeneration = UUID()
    private var dropGeneration = UUID()
    private var relatedGeneration = UUID()
    private var relatedSourceID: UUID?

    init(repository: PinkhaResearchRepository, inspectorRepository: TorahInspectorRepository,
         canEdit: @escaping () -> Bool, availableSources: @escaping () -> [TorahAssociationItem],
         selectedBlockID: @escaping () -> String?, selectedAnchor: @escaping () -> PinkhaSemanticTextAnchor?,
         openSource: @escaping (TorahInspectorSelection) -> Void,
         openRelated: @escaping (TorahInspectorSelection) -> Void,
         insertSource: @escaping (TorahSourceTransfer) async throws -> Void,
         openQuestion: @escaping (PinkhaOpenQuestion) -> Void,
         openDocument: @escaping (TorahRelatedDocument) -> Void,
         retentionPolicy: ((TorahSourceTransfer) -> Bool)? = nil,
         nativeOwner: EditorDocumentWriteOwner? = nil) {
        self.repository = repository
        self.inspectorRepository = inspectorRepository
        self.canEdit = { nativeOwner?.isRetired == false && canEdit() }
        self.availableSources = availableSources
        self.selectedBlockID = selectedBlockID
        self.selectedAnchor = selectedAnchor
        self.openSource = openSource
        self.openRelated = openRelated
        self.insertSource = insertSource
        self.openQuestion = openQuestion
        self.openDocument = openDocument
        self.retentionPolicy = retentionPolicy
        self.nativeOwner = nativeOwner
    }

    var groups: [String] { Array(Set(sources.map(\.group).filter { !$0.isEmpty })).sorted() }

    var hasSearchQuery: Bool { searchText.contains { !$0.isWhitespace } }
    var filteredSources: [PinkhaCollectedSource] { board.sources }
    var filteredQuestions: [PinkhaOpenQuestion] { board.questions }
    var topicSources: [PinkhaCollectedSource] {
        PinkhaResearchBoardProjection.sources(inTopic: groupFilter, from: sources)
    }

    var activeRelated: TorahRelatedDocumentsSnapshot? {
        relatedSourceID == activeSource?.id ? related : nil
    }

    var activeRelatedError: Error? {
        relatedSourceID == activeSource?.id ? relatedError : nil
    }

    var board: PinkhaResearchBoardProjection {
        .init(spaceID: repository.spaceID, sources: sources, questions: questions,
              related: activeRelated, query: searchText, group: groupFilter, includesResolved: showsResolved,
              questionKind: questionKindFilter)
    }

    var activeSource: PinkhaCollectedSource? {
        PinkhaResearchBoardProjection.activeSource(preferredID: selectedSourceID,
                                                   inTopic: groupFilter, from: sources)
    }

    func prepareSourceDrop() -> UUID? {
        guard canEdit(), !isSaving, pendingTransfer == nil else { return nil }
        dropGeneration = UUID()
        return dropGeneration
    }

    func receiveSourceDrop(_ transfer: TorahSourceTransfer, generation: UUID) {
        guard dropGeneration == generation, canEdit(), pendingTransfer == nil else { return }
        pendingTransfer = transfer
    }

    func cancelPendingSourceDrop() { dropGeneration = UUID() }

    func reload() async {
        let generation = UUID()
        loadGeneration = generation
        isLoading = true
        defer { if loadGeneration == generation { isLoading = false } }
        do {
            let (newSources, newQuestions) = try await readNative { [repository] in
                let sources = try await repository.sources()
                let questions = try await repository.questions()
                return (sources, questions)
            }
            try Task.checkCancellation()
            guard loadGeneration == generation else { return }
            sources = newSources
            questions = newQuestions
            if !groupFilter.isEmpty && !sources.contains(where: { $0.group == groupFilter }) {
                groupFilter = ""
            }
            if !sources.contains(where: { $0.id == selectedSourceID }) { selectedSourceID = sources.first?.id }
            error = nil
        } catch is CancellationError {
        } catch {
            guard loadGeneration == generation else { return }
            self.error = error
        }
    }

    func reloadRelated(force: Bool = false) async {
        let generation = UUID()
        relatedGeneration = generation
        guard let source = activeSource else {
            related = nil; relatedError = nil; relatedIsLoading = false; relatedSourceID = nil
            return
        }
        let sourceID = source.id
        relatedSourceID = sourceID
        related = nil
        relatedError = nil
        relatedIsLoading = true
        defer { if relatedGeneration == generation { relatedIsLoading = false } }
        do {
            let snapshot = try await readNative { [inspectorRepository] in
                // T5 queries the original canonical relation; it does not fetch an edition's text.
                try await inspectorRepository.relatedDocuments(
                    for: TorahAssociationInspectorSelection.resolve(source.association), forceRefresh: force)
            }
            try Task.checkCancellation()
            guard relatedGeneration == generation, activeSource?.id == sourceID else { return }
            // A current-Space view never expands another Space's results.
            guard snapshot.documents.allSatisfy({ $0.spaceID == repository.spaceID }) else {
                throw PinkhaResearchError.invalidScope
            }
            related = snapshot
        } catch is CancellationError {
        } catch {
            guard relatedGeneration == generation, activeSource?.id == sourceID else { return }
            relatedError = error
        }
    }

    func openCollectedSource(_ source: PinkhaCollectedSource, related: Bool = false) {
        do {
            let selection = try source.selection
            if related { openRelated(selection) }
            else { openSource(selection) }
        } catch { self.error = error }
    }

    /// Returns the original durable acknowledgement to the collection picker.
    func collect(_ item: TorahAssociationItem) async throws {
        try await save(requiredPermissions: [.editRelationValues]) {
            let retained = self.retainedExcerpt(from: item)
            let excerpt = retained.flatMap { self.canRetainExcerpt($0) ? $0 : nil }
            _ = try await self.repository.collect(PinkhaCollectedSource(association: item,
                excerpt: excerpt, permitsExcerptRetention: excerpt != nil))
        }
    }

    /// Modal callers receive the original durable acknowledgement or the actual failure.
    func collect(_ transfer: TorahSourceTransfer, permitsExcerptRetention: Bool) async throws {
        try await save(requiredPermissions: [.editRelationValues]) {
            guard !permitsExcerptRetention || self.canRetainExcerpt(transfer) else {
                throw PinkhaResearchError.excerptRetentionNotAllowed
            }
            let item = TorahAssociationItem(kind: .ref, role: .context,
                providerID: transfer.providerID, externalID: transfer.canonicalRef,
                canonicalKey: transfer.canonicalRef, labelHe: transfer.hebrewRef ?? "",
                labelEn: transfer.canonicalRef, createdAt: transfer.retrievedAt)
            _ = try await self.repository.collect(PinkhaCollectedSource(
                association: item, excerpt: permitsExcerptRetention ? transfer : nil,
                permitsExcerptRetention: permitsExcerptRetention, sourceContext: transfer.sourceContext))
        }
    }

    /// Provider policy can explicitly permit or deny retention. Until the host
    /// supplies that capability, only an exact excerpt already retained by the
    /// original native quote action may be retained again. Consent alone is not
    /// treated as a provider permission, and a license label is never guessed.
    func canRetainExcerpt(_ transfer: TorahSourceTransfer) -> Bool {
        if let retentionPolicy { return retentionPolicy(transfer) }
        return availableSources().contains { item in
            guard let stored = retainedExcerpt(from: item) else { return false }
            return stored.providerID.utf8.elementsEqual(transfer.providerID.utf8)
                && stored.canonicalRef.utf8.elementsEqual(transfer.canonicalRef.utf8)
                && stored.text.utf8.elementsEqual(transfer.text.utf8)
                && Data((stored.versionTitle ?? "").utf8) == Data((transfer.versionTitle ?? "").utf8)
                && Data((stored.license ?? "").utf8) == Data((transfer.license ?? "").utf8)
                && stored.sourceContext == transfer.sourceContext
        }
    }

    private func retainedExcerpt(from item: TorahAssociationItem) -> TorahSourceTransfer? {
        guard item.kind == .ref, item.role == .sourceQuote,
              let metadata = item.customMetadata, let text = metadata["snapshotText"], !text.isEmpty,
              let retainedAt = item.createdAt ?? item.updatedAt else {
            return nil
        }
        guard let selection = try? TorahAssociationInspectorSelection.resolve(item) else { return nil }
        func value(_ key: String) -> String? { metadata[key].flatMap { $0.isEmpty ? nil : $0 } }
        return TorahSourceTransfer(providerID: item.providerID, canonicalRef: item.canonicalKey,
            hebrewRef: item.labelHe.isEmpty ? nil : item.labelHe, sectionRef: value("sectionRef"),
            text: text, versionTitle: value("versionTitle"), license: value("license"),
            direction: value("direction"), rawProviderPayload: item.providerPayload ?? "{}",
            retrievedAt: retainedAt, sourceContext: selection.expectedSource ?? selection.sourceContext)
    }

    func remove(_ source: PinkhaCollectedSource) async {
        await mutate { try await self.repository.removeSource(id: source.id) }
    }

    func move(_ source: PinkhaCollectedSource, by offset: Int) async {
        guard let index = sources.firstIndex(where: { $0.id == source.id }) else { return }
        let destination = index + offset
        guard sources.indices.contains(destination) else { return }
        await mutate { try await self.repository.moveSource(id: source.id, to: destination) }
    }

    func saveGroup(_ group: String, for source: PinkhaCollectedSource) async throws {
        try await save { try await self.repository.groupSource(id: source.id, group: group) }
    }

    func toggle(_ question: PinkhaOpenQuestion) async {
        var updated = question
        updated.state = question.state == .open ? .resolved : .open
        updated.updatedAt = Date()
        let submitted = updated
        await mutate { try await self.repository.updateQuestion(submitted, expected: question) }
    }

    /// Returns only after durable native acknowledgement, so the sheet retains failed drafts.
    func saveQuestion(_ submitted: PinkhaOpenQuestion, expected: PinkhaOpenQuestion?) async throws {
        try await save { @MainActor [repository] in
            if let expected { try await repository.updateQuestion(submitted, expected: expected) }
            else { try await repository.addQuestion(submitted) }
        }
    }

    func quote(_ source: PinkhaCollectedSource) async {
        guard source.excerpt != nil else { return }
        await mutate(requiredPermissions: [.editRelationValues]) {
            try await self.insertSource(source.transferForInsertion())
        }
    }

    /// A modal must await this result, rather than infer success from the shared
    /// error that unrelated reads can replace. Cancellation remains a failure.
    private func save(requiredPermissions: Set<EditorDocumentWritePermission> = [],
                      _ operation: @escaping @MainActor @Sendable () async throws -> Void) async throws {
        guard canEdit(), !isSaving else { throw PinkhaResearchError.readOnly }
        isSaving = true
        defer { isSaving = false }
        guard let nativeOwner else { throw Failure.missingNativeOwner }
        try await nativeOwner.performMutation(contextId: repository.objectID,
            requiredPermissions: requiredPermissions, operation: operation)
        await reload()
    }

    private func mutate(requiredPermissions: Set<EditorDocumentWritePermission> = [],
                        _ operation: @escaping @MainActor @Sendable () async throws -> Void) async {
        do {
            try await save(requiredPermissions: requiredPermissions, operation)
        } catch is CancellationError {
        } catch {
            self.error = error
        }
    }

    private func readNative<Value: Sendable>(
        _ operation: @escaping @MainActor @Sendable () async throws -> Value
    ) async throws -> Value {
        guard let nativeOwner else { throw Failure.missingNativeOwner }
        return try await nativeOwner.performRead(contextId: repository.objectID, spaceId: repository.spaceID,
            rpcNames: ["ObjectShow", "ObjectSearch", "ObjectSearchWithMeta"], operation: operation)
    }
}
