import Foundation
import Observation
import PinkhaKit
import TorahInspectorCore

@Observable
@MainActor
final class PinkhaResearchWorkspaceModel {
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
    var pendingTransfer: TorahSourceTransfer?
    private var loadGeneration = UUID()
    private var dropGeneration = UUID()
    private var relatedGeneration = UUID()

    init(repository: PinkhaResearchRepository, inspectorRepository: TorahInspectorRepository,
         canEdit: @escaping () -> Bool, availableSources: @escaping () -> [TorahAssociationItem],
         selectedBlockID: @escaping () -> String?, selectedAnchor: @escaping () -> PinkhaSemanticTextAnchor?,
         openSource: @escaping (TorahInspectorSelection) -> Void,
         openRelated: @escaping (TorahInspectorSelection) -> Void,
         insertSource: @escaping (TorahSourceTransfer) async throws -> Void,
         openQuestion: @escaping (PinkhaOpenQuestion) -> Void,
         openDocument: @escaping (TorahRelatedDocument) -> Void,
         retentionPolicy: ((TorahSourceTransfer) -> Bool)? = nil) {
        self.repository = repository
        self.inspectorRepository = inspectorRepository
        self.canEdit = canEdit
        self.availableSources = availableSources
        self.selectedBlockID = selectedBlockID
        self.selectedAnchor = selectedAnchor
        self.openSource = openSource
        self.openRelated = openRelated
        self.insertSource = insertSource
        self.openQuestion = openQuestion
        self.openDocument = openDocument
        self.retentionPolicy = retentionPolicy
    }

    var groups: [String] { Array(Set(sources.map(\.group).filter { !$0.isEmpty })).sorted() }

    var filteredSources: [PinkhaCollectedSource] {
        sources.filter { item in
            (groupFilter.isEmpty || item.group == groupFilter)
                && (searchText.isEmpty || matches(item.association.labelHe + " " +
                    (item.association.labelEn ?? "") + " " + item.association.canonicalKey + " " + item.group))
        }
    }

    var filteredQuestions: [PinkhaOpenQuestion] {
        questions.filter {
            (showsResolved || $0.state == .open)
                && (searchText.isEmpty || matches($0.text + " " + $0.resolution))
        }
    }

    var board: PinkhaResearchBoardProjection {
        .init(spaceID: repository.spaceID, sources: filteredSources,
              questions: filteredQuestions, related: related)
    }

    var activeSource: PinkhaCollectedSource? {
        sources.first { $0.id == selectedSourceID } ?? sources.first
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
            let newSources = try await repository.sources()
            let newQuestions = try await repository.questions()
            try Task.checkCancellation()
            guard loadGeneration == generation else { return }
            sources = newSources
            questions = newQuestions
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
            related = nil; relatedError = nil; relatedIsLoading = false
            return
        }
        let sourceID = source.id
        related = nil
        relatedError = nil
        relatedIsLoading = true
        defer { if relatedGeneration == generation { relatedIsLoading = false } }
        do {
            let snapshot = try await inspectorRepository.relatedDocuments(for: source.selection, forceRefresh: force)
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

    func collect(_ item: TorahAssociationItem) async {
        await mutate {
            let retained = self.retainedExcerpt(from: item)
            let excerpt = retained.flatMap { self.canRetainExcerpt($0) ? $0 : nil }
            _ = try await self.repository.collect(PinkhaCollectedSource(association: item,
                excerpt: excerpt, permitsExcerptRetention: excerpt != nil))
        }
    }

    func collect(_ transfer: TorahSourceTransfer, permitsExcerptRetention: Bool) async {
        await mutate {
            guard !permitsExcerptRetention || self.canRetainExcerpt(transfer) else {
                throw PinkhaResearchError.excerptRetentionNotAllowed
            }
            let item = TorahAssociationItem(kind: .ref, role: .context,
                providerID: transfer.providerID, externalID: transfer.canonicalRef,
                canonicalKey: transfer.canonicalRef, labelHe: transfer.hebrewRef ?? "",
                labelEn: transfer.canonicalRef, createdAt: transfer.retrievedAt)
            _ = try await self.repository.collect(PinkhaCollectedSource(
                association: item, excerpt: permitsExcerptRetention ? transfer : nil,
                permitsExcerptRetention: permitsExcerptRetention))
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
        }
    }

    private func retainedExcerpt(from item: TorahAssociationItem) -> TorahSourceTransfer? {
        guard item.kind == .ref, item.role == .sourceQuote,
              let metadata = item.customMetadata, let text = metadata["snapshotText"], !text.isEmpty,
              let retainedAt = item.createdAt ?? item.updatedAt else {
            return nil
        }
        func value(_ key: String) -> String? { metadata[key].flatMap { $0.isEmpty ? nil : $0 } }
        return TorahSourceTransfer(providerID: item.providerID, canonicalRef: item.canonicalKey,
            hebrewRef: item.labelHe.isEmpty ? nil : item.labelHe, sectionRef: value("sectionRef"),
            text: text, versionTitle: value("versionTitle"), license: value("license"),
            direction: value("direction"), rawProviderPayload: item.providerPayload ?? "{}",
            retrievedAt: retainedAt)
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

    func setGroup(_ group: String, for source: PinkhaCollectedSource) async {
        await mutate { try await self.repository.groupSource(id: source.id, group: group) }
    }

    func toggle(_ question: PinkhaOpenQuestion) async {
        var updated = question
        updated.state = question.state == .open ? .resolved : .open
        updated.updatedAt = Date()
        await mutate { try await self.repository.updateQuestion(updated, expected: question) }
    }

    /// Returns only after durable native acknowledgement, so the sheet retains failed drafts.
    func saveQuestion(text: String, kind: PinkhaQuestionKind, resolution: String,
                      state: PinkhaQuestionState, expected: PinkhaOpenQuestion?) async throws {
        guard canEdit(), !isSaving else { throw PinkhaResearchError.readOnly }
        isSaving = true
        defer { isSaving = false }
        if let expected {
            var updated = expected
            updated.text = text
            updated.kind = kind
            updated.resolution = resolution
            updated.state = state
            updated.updatedAt = Date()
            try await repository.updateQuestion(updated, expected: expected)
        } else {
            guard let blockID = selectedBlockID() else { throw PinkhaResearchError.missingBlock }
            let question = try PinkhaOpenQuestion(spaceID: repository.spaceID, objectID: repository.objectID,
                blockID: blockID, anchor: selectedAnchor(), text: text, kind: kind,
                state: state, resolution: resolution)
            try await repository.addQuestion(question)
        }
        await reload()
    }

    func quote(_ source: PinkhaCollectedSource) async {
        guard let excerpt = source.excerpt else { return }
        await mutate { try await self.insertSource(excerpt) }
    }

    private func mutate(_ operation: () async throws -> Void) async {
        guard canEdit(), !isSaving else { error = PinkhaResearchError.readOnly; return }
        isSaving = true
        defer { isSaving = false }
        do {
            try await operation()
            await reload()
        } catch is CancellationError {
        } catch {
            self.error = error
        }
    }

    private func matches(_ value: String) -> Bool {
        value.range(of: searchText, options: [.caseInsensitive, .diacriticInsensitive]) != nil
    }
}
