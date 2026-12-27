import Factory
import Foundation
import Observation
import PinkhaKit
import TorahInspectorCore

@Observable
@MainActor
final class PinkhaResearchWorkspaceModel {
    private enum Failure: Error { case missingNativeOwner, missingTopicReader }
    let repository: PinkhaResearchRepository
    let inspectorRepository: TorahInspectorRepository
    let canEdit: () -> Bool
    /// Quoting a source writes document text, which ordinary documents do not allow from here.
    let canInsertIntoDocument: () -> Bool
    let availableSources: () -> [TorahAssociationItem]
    let selectedBlockID: () -> String?
    /// Where a new question goes: the selected row, or the row whose footnote was just opened.
    let questionBlockID: () -> String?
    let selectedAnchor: () -> PinkhaSemanticTextAnchor?
    let openSource: (TorahInspectorSelection) -> Void
    let openRelated: (TorahInspectorSelection) -> Void
    let insertSource: (TorahSourceTransfer) async throws -> Void
    let openQuestion: (PinkhaOpenQuestion) -> Void
    let openDocument: (TorahRelatedDocument) -> Void
    private let retentionPolicy: ((TorahSourceTransfer) -> Bool)?
    private let nativeOwner: EditorDocumentWriteOwner?
    private let readQuestionTopics: (@MainActor @Sendable () async throws -> [TorahStoredAssociationRecord])?

    private(set) var sources: [PinkhaCollectedSource] = []
    private(set) var sourceSnapshotID: UUID?
    private(set) var questions: [PinkhaOpenQuestion] = []
    private(set) var isLoading = false
    private(set) var isSaving = false
    var error: Error?
    var selectedSourceID: UUID?
    var searchText = ""
    var groupFilter = ""
    var showsResolved = false
    var questionKindFilter: PinkhaQuestionKind?
    var questionTopicFilter: PinkhaResearchQuestionTopics.TopicID?
    var relatedKindFilter = PinkhaResearchRelatedDocumentList.KindFilter.all
    var relatedTargetFilter = PinkhaResearchRelatedDocumentList.TargetFilter.all
    var relatedOrdering = PinkhaResearchRelatedDocumentList.Ordering.title
    private(set) var questionTopicInput: PinkhaResearchQuestionTopics.Input?
    private var questionTopicLoad = PinkhaResearchQuestionTopicsLoadState()
    var pendingSourceCapture: PinkhaResearchSourceDrop.Review?
    private var sourceDrop: PinkhaResearchSourceDrop?
    private var sourceDropProviders: [UUID: NSItemProvider] = [:]
    private var sourceDropProgress: [UUID: (requestID: UUID, progress: Progress)] = [:]
    private var loadGeneration = UUID()
    private var relatedLoad = PinkhaResearchRelatedLoadState()

    init(repository: PinkhaResearchRepository, inspectorRepository: TorahInspectorRepository,
         canEdit: @escaping () -> Bool, canInsertIntoDocument: (() -> Bool)? = nil,
         availableSources: @escaping () -> [TorahAssociationItem],
         selectedBlockID: @escaping () -> String?, questionBlockID: (() -> String?)? = nil,
         selectedAnchor: @escaping () -> PinkhaSemanticTextAnchor?,
         openSource: @escaping (TorahInspectorSelection) -> Void,
         openRelated: @escaping (TorahInspectorSelection) -> Void,
         insertSource: @escaping (TorahSourceTransfer) async throws -> Void,
         openQuestion: @escaping (PinkhaOpenQuestion) -> Void,
         openDocument: @escaping (TorahRelatedDocument) -> Void,
         retentionPolicy: ((TorahSourceTransfer) -> Bool)? = nil,
         nativeOwner: EditorDocumentWriteOwner? = nil,
         readQuestionTopics: (@MainActor @Sendable () async throws -> [TorahStoredAssociationRecord])? = nil) {
        self.repository = repository
        self.inspectorRepository = inspectorRepository
        self.canEdit = { nativeOwner?.isRetired == false && canEdit() }
        let canInsert = canInsertIntoDocument ?? canEdit
        self.canInsertIntoDocument = { nativeOwner?.isRetired == false && canInsert() }
        self.availableSources = availableSources
        self.selectedBlockID = selectedBlockID
        self.questionBlockID = questionBlockID ?? selectedBlockID
        self.selectedAnchor = selectedAnchor
        self.openSource = openSource
        self.openRelated = openRelated
        self.insertSource = insertSource
        self.openQuestion = openQuestion
        self.openDocument = openDocument
        self.retentionPolicy = retentionPolicy
        self.nativeOwner = nativeOwner
        self.readQuestionTopics = readQuestionTopics
    }

    var groups: [String] { Array(Set(sources.map(\.group).filter { !$0.isEmpty })).sorted() }

    var hasSearchQuery: Bool { searchText.contains { !$0.isWhitespace } }
    var filteredSources: [PinkhaCollectedSource] { board.sources }
    var filteredQuestions: [PinkhaOpenQuestion] {
        let visible = board.questions
        guard let questionTopicFilter else { return visible }
        guard let projection = activeQuestionTopics else { return [] }
        return projection.filtering(visible, by: questionTopicFilter)
    }
    var topicSources: [PinkhaCollectedSource] {
        PinkhaResearchBoardProjection.sources(inTopic: groupFilter, from: sources)
    }



    var activeQuestionTopics: PinkhaResearchQuestionTopics? {
        guard let input = questionTopicInput, questionTopicLoad.input == input,
              let nativeOwner, (try? nativeOwner.validateOwnership()) != nil else { return nil }
        return questionTopicLoad.projection
    }

    var questionTopicsAreLoading: Bool {
        questionTopicLoad.input == questionTopicInput && questionTopicLoad.isLoading
    }

    var questionTopicReadError: Error? {
        questionTopicLoad.input == questionTopicInput ? questionTopicLoad.error : nil
    }

    var relatedSelectionIdentity: PinkhaResearchRelatedLoadState.Identity? {
        guard let source = activeSource else { return nil }
        return relatedIdentity(for: source,
            selection: try? TorahAssociationInspectorSelection.resolve(source.association))
    }

    var relatedIsLoading: Bool {
        relatedLoad.identity == relatedSelectionIdentity && relatedLoad.isLoading
    }

    var activeRelated: TorahRelatedDocumentsSnapshot? {
        guard nativeOwner?.isRetired == false,
              relatedLoad.identity == relatedSelectionIdentity else { return nil }
        return relatedLoad.snapshot
    }

    var activeRelatedError: Error? {
        relatedLoad.identity == relatedSelectionIdentity ? relatedLoad.error : nil
    }

    private func relatedIdentity(for source: PinkhaCollectedSource, selection: TorahInspectorSelection?)
        -> PinkhaResearchRelatedLoadState.Identity {
        .init(spaceID: repository.spaceID, objectID: repository.objectID,
              captureID: source.id, selection: selection)
    }

    var board: PinkhaResearchBoardProjection {
        .init(spaceID: repository.spaceID, sources: sources, questions: questions,
              related: activeRelated, query: searchText, group: groupFilter, includesResolved: showsResolved,
              questionKind: questionKindFilter)
    }

    var relatedDocumentList: PinkhaResearchRelatedDocumentList {
        .init(documents: board.documents, kind: relatedKindFilter,
              target: relatedTargetFilter, ordering: relatedOrdering)
    }

    var hasRelatedDocumentFilters: Bool {
        relatedKindFilter != .all || relatedTargetFilter != .all
    }

    func resetRelatedDocumentFilters() {
        relatedKindFilter = .all
        relatedTargetFilter = .all
    }

    var activeSource: PinkhaCollectedSource? {
        PinkhaResearchBoardProjection.activeSource(preferredID: selectedSourceID,
                                                   inTopic: groupFilter, from: sources)
    }

    private var sourceDropScope: PinkhaResearchSourceDrop.Scope {
        .init(spaceID: repository.spaceID, objectID: repository.objectID)
    }

    private var sourceDropOwnerIsCurrent: Bool {
        guard let nativeOwner else { return false }
        return (try? nativeOwner.validateOwnership()) != nil
    }

    var activeSourceDrop: PinkhaResearchSourceDrop? {
        guard sourceDropOwnerIsCurrent, let sourceDrop, !sourceDrop.isRetired,
              sourceDrop.scope == sourceDropScope else { return nil }
        return sourceDrop
    }

    var hasSourceDrop: Bool { sourceDrop != nil }
    var sourceDropPresentationID: UUID? { sourceDrop?.presentationID }
    var canClearSourceDrop: Bool {
        sourceDrop?.canClear == true && pendingSourceCapture == nil && !isSaving
    }

    /// One explicit drop starts the original typed representation for every
    /// conforming provider in its original order, without identity-based dedup.
    func receiveSourceDrop(_ providers: [NSItemProvider]) -> Bool {
        guard canEdit(), !isSaving, sourceDropOwnerIsCurrent,
              sourceDrop == nil, pendingSourceCapture == nil else { return false }
        let accepted = providers.filter { PinkhaResearchSourceDrop.supports($0) }
        guard !accepted.isEmpty else { return false }
        let batch = PinkhaResearchSourceDrop(scope: sourceDropScope, count: accepted.count)
        sourceDrop = batch
        sourceDropProviders = Dictionary(uniqueKeysWithValues: zip(batch.entries, accepted).map { entry, provider in (entry.id, provider) })
        resumeSourceDropLoads()
        return true
    }

    func retrySourceDropLoad(_ entryID: UUID) {
        guard canEdit(), sourceDropOwnerIsCurrent,
              sourceDrop?.enqueueRetry(entryID, in: sourceDropScope) == true else { return }
        resumeSourceDropLoads()
    }

    func resumeStoppedSourceDrop() {
        guard canEdit(), sourceDropOwnerIsCurrent else { return }
        sourceDrop?.resumePausedLoads(in: sourceDropScope)
        resumeSourceDropLoads()
    }

    /// Loading is sequential, without imposing a source-count cap. Completion,
    /// skip and the original save's terminal path all return the one read slot.
    private func resumeSourceDropLoads() {
        guard canEdit(), sourceDropOwnerIsCurrent, activeSourceDrop != nil,
              sourceDropProgress.isEmpty else { return }
        while let request = sourceDrop?.dequeueLoad(in: sourceDropScope, canStart: !isSaving) {
            guard let provider = sourceDropProviders[request.entryID] else {
                _ = sourceDrop?.receive(.failure(PinkhaResearchError.missingItem),
                                        for: request, in: sourceDropScope)
                continue
            }
            let entryID = request.entryID
            let progress = PinkhaResearchSourceDrop.load(provider) { [weak self] result in
                Task { @MainActor [weak self] in
                    guard let self, self.sourceDropProgress[entryID]?.requestID == request.id else { return }
                    self.sourceDropProgress.removeValue(forKey: entryID)
                    guard self.sourceDropOwnerIsCurrent else {
                        self.retireSourceDrop()
                        return
                    }
                    guard self.canEdit() else {
                        self.cancelPendingSourceDrop()
                        return
                    }
                    _ = self.sourceDrop?.receive(result, for: request, in: self.sourceDropScope)
                    self.resumeSourceDropLoads()
                }
            }
            // This MainActor method has no suspension. A synchronous native
            // callback enters its queued MainActor task only after Progress is retained.
            sourceDropProgress[entryID] = (request.id, progress)
            return
        }
    }

    func reviewDroppedSource(_ entryID: UUID) {
        guard canEdit(), !isSaving, sourceDropOwnerIsCurrent,
              pendingSourceCapture == nil,
              let review = sourceDrop?.beginReview(entryID, in: sourceDropScope) else { return }
        pendingSourceCapture = review
    }

    func isSourceDropReviewCurrent(_ review: PinkhaResearchSourceDrop.Review) -> Bool {
        sourceDropOwnerIsCurrent && sourceDrop?.isRetired == false
            && sourceDrop?.scope == sourceDropScope
            && pendingSourceCapture?.id == review.id && sourceDrop?.isPresenting(review.id) == true
    }

    func mayDismissSourceDropReview(_ review: PinkhaResearchSourceDrop.Review?) -> Bool {
        guard let review else { return true }
        return pendingSourceCapture?.id == review.id && sourceDrop?.isPresenting(review.id) == true
    }

    /// Called by the real sheet onDismiss, never by a timer or a load callback.
    func sourceDropCaptureDidDismiss(_ reviewID: UUID?) {
        guard let reviewID, sourceDrop?.isPresenting(reviewID) == true,
              pendingSourceCapture == nil || pendingSourceCapture?.id == reviewID else { return }
        pendingSourceCapture = nil
        _ = sourceDrop?.didDismiss(reviewID)
    }

    func skipDroppedSource(_ entryID: UUID) {
        guard !isSaving, sourceDropOwnerIsCurrent,
              sourceDrop?.skip(entryID) == true else { return }
        let progress = sourceDropProgress.removeValue(forKey: entryID)?.progress
        progress?.cancel()
        resumeSourceDropLoads()
    }

    /// Also used when the workspace disappears. Pause only outstanding reads;
    /// a presented capture and an original write keep their own real lifetime.
    func cancelPendingSourceDrop() {
        sourceDrop?.pauseLoads()
        let progress = sourceDropProgress.values.map(\.progress)
        sourceDropProgress.removeAll()
        progress.forEach { $0.cancel() }
    }

    func clearSourceDrop() {
        guard canClearSourceDrop else { return }
        cancelPendingSourceDrop()
        sourceDrop = nil
        sourceDropProviders.removeAll()
    }

    func sourceDropAccessDidChange() {
        if !sourceDropOwnerIsCurrent { retireSourceDrop() }
    }

    private func retireSourceDrop() {
        sourceDrop?.retire()
        cancelPendingSourceDrop()
    }

    func reload() async {
        let generation = UUID()
        loadGeneration = generation
        isLoading = true
        sourceSnapshotID = nil
        questionTopicInput = nil
        questionTopicLoad.discard()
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
            sourceSnapshotID = generation
            questions = newQuestions
            // Build the exact location input once per accepted native question
            // snapshot, not on every SwiftUI body or row read in a long document.
            questionTopicInput = .init(
                spaceID: repository.spaceID, objectID: repository.objectID,
                questions: newQuestions, questionSnapshotID: generation)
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
        // A queued, already-cancelled retry must not retire a newer request.
        guard !Task.isCancelled else { return }
        guard let source = activeSource else {
            cancelRelatedLoad()
            return
        }
        let resolved = Result { try TorahAssociationInspectorSelection.resolve(source.association) }
        let identity = relatedIdentity(for: source, selection: try? resolved.get())
        let selection: TorahInspectorSelection
        let request: PinkhaResearchRelatedLoadState.Request
        do {
            guard let nativeOwner else { throw Failure.missingNativeOwner }
            // Keeping previous rows while loading needs the original current
            // owner, even before the unchanged performRead admission below.
            try nativeOwner.validateOwnership()
            selection = try resolved.get()
            request = relatedLoad.begin(for: identity)
        } catch {
            relatedLoad.discard(for: identity, error: error is CancellationError ? nil : error)
            return
        }
        do {
            let snapshot = try await readNative { [inspectorRepository] in
                // T5 queries the original canonical relation; it does not fetch an edition's text.
                try await inspectorRepository.relatedDocuments(for: selection, forceRefresh: force)
            }
            try Task.checkCancellation()
            guard relatedSelectionIdentity == identity else {
                relatedLoad.cancel(request)
                return
            }
            // The transient state verifies every returned Space ID byte for byte.
            try relatedLoad.complete(snapshot, for: request)
        } catch is CancellationError {
            relatedLoad.cancel(request)
        } catch {
            // The native error contract has no safely distinguishable transient
            // failure. Unknown errors cannot authorize keeping accepted rows.
            relatedLoad.fail(error, for: request)
        }
    }

    func cancelRelatedLoad() {
        relatedLoad.discard()
    }

    func relatedAccessDidChange(_ notification: Notification) {
        guard let sender = notification.object as? TorahInspectorRepository,
              sender === inspectorRepository else { return }
        let failure = (notification.userInfo?["reason"] as? String)
            .flatMap(TorahRelatedDocumentsAccessError.init(rawValue:)) ?? .invalidated
        // This original repository notification is a synchronous lifetime fence;
        // do not defer the clearing into a Task that a late read could overtake.
        relatedLoad.discard(for: relatedSelectionIdentity, error: failure)
    }


    func reloadQuestionTopics() async {
        // A cancelled older task must not retire a newer presentation request.
        guard !Task.isCancelled else { return }
        guard let input = questionTopicInput else {
            questionTopicLoad.discard()
            return
        }
        let request = questionTopicLoad.begin(input)
        do {
            guard let nativeOwner else { throw Failure.missingNativeOwner }
            guard let readQuestionTopics else { throw Failure.missingTopicReader }
            try nativeOwner.validateOwnership()
            let records = try await readNative { try await readQuestionTopics() }
            try Task.checkCancellation()
            try nativeOwner.validateOwnership()
            guard questionTopicInput == request.input else {
                questionTopicLoad.fail(request, error: nil)
                return
            }
            questionTopicLoad.complete(request, records: records)
        } catch {
            questionTopicLoad.fail(request, error: error is CancellationError ? nil : error)
        }
    }

    func cancelQuestionTopicLoad() { questionTopicLoad.discard() }

    func questionTopicsAccessDidChange(_ notification: Notification) {
        guard let sender = notification.object as? TorahInspectorRepository,
              sender === inspectorRepository else { return }
        let failure = (notification.userInfo?["reason"] as? String)
            .flatMap(TorahRelatedDocumentsAccessError.init(rawValue:)) ?? .invalidated
        // Clear synchronously; a late original read cannot publish across this fence.
        questionTopicLoad.discard(for: questionTopicInput, error: failure)
    }



    /// Capture the currently filtered, accepted working set only. Topic-filter
    /// loading cannot masquerade as an empty or complete set.
    func makeQuestionStudy(startingAt questionID: UUID? = nil) throws -> PinkhaResearchQuestionStudy {
        guard questionTopicFilter == nil || activeQuestionTopics != nil else {
            throw PinkhaResearchError.missingItem
        }
        let scope = PinkhaResearchQuestionStudy.Scope(spaceID: repository.spaceID, objectID: repository.objectID)
        let snapshot = try questionStudySnapshot(in: scope)
        return try .init(questions: filteredQuestions, spaceID: scope.spaceID, objectID: scope.objectID,
                         snapshotID: snapshot.id, startingAt: questionID)
    }

    /// Cheap presentation fence. Full original question witnesses are validated
    /// at capture and each explicit action, not JSON-encoded in SwiftUI body.
    func validateQuestionStudySnapshot(scope: PinkhaResearchQuestionStudy.Scope, snapshotID: UUID) throws {
        guard let nativeOwner else { throw Failure.missingNativeOwner }
        try nativeOwner.validateOwnership()
        guard scope == .init(spaceID: repository.spaceID, objectID: repository.objectID),
              !isLoading, !isSaving, questionTopicInput?.questionSnapshotID == snapshotID else {
            throw PinkhaResearchError.missingItem
        }
    }

    func questionStudySnapshot(in scope: PinkhaResearchQuestionStudy.Scope) throws
        -> (questions: [PinkhaOpenQuestion], id: UUID) {
        guard let snapshotID = questionTopicInput?.questionSnapshotID else {
            throw PinkhaResearchError.missingItem
        }
        try validateQuestionStudySnapshot(scope: scope, snapshotID: snapshotID)
        return (questions, snapshotID)
    }

    func validateQuestionStudyAction(_ request: PinkhaResearchQuestionStudy.Action) async throws {
        try Task.checkCancellation()
        try validateQuestionStudySnapshot(scope: request.scope, snapshotID: request.snapshotID)
        try request.validate(questions: questions, spaceID: repository.spaceID, objectID: repository.objectID)
        let current = try await readNative { [repository] in try await repository.questions() }
        try Task.checkCancellation()
        try request.validate(questions: current, spaceID: repository.spaceID, objectID: repository.objectID)
        try validateQuestionStudySnapshot(scope: request.scope, snapshotID: request.snapshotID)
        try request.validate(questions: questions, spaceID: repository.spaceID, objectID: repository.objectID)
    }

    func questionSourcesInput(for question: PinkhaOpenQuestion) throws -> PinkhaResearchQuestionSources.Input {
        guard let snapshotID = questionTopicInput?.questionSnapshotID else {
            throw PinkhaResearchError.missingItem
        }
        let input = try PinkhaResearchQuestionSources.Input(question: question, questionSnapshotID: snapshotID)
        try validateQuestionSourcesInput(input)
        return input
    }

    func validateQuestionSourcesInput(_ input: PinkhaResearchQuestionSources.Input) throws {
        guard let nativeOwner else { throw Failure.missingNativeOwner }
        try nativeOwner.validateOwnership()
        guard !isLoading, questionTopicInput?.questionSnapshotID == input.questionSnapshotID else {
            throw PinkhaResearchError.missingItem
        }
        try input.validate(questions: questions, spaceID: repository.spaceID, objectID: repository.objectID)
    }

    /// The existing coordinator supplier returns the complete original canonical
    /// association read. Reuse its read authorization, without a second producer.
    /// Bracket that read with actual question metadata, including at action time.
    func questionSources(for input: PinkhaResearchQuestionSources.Input) async throws -> PinkhaResearchQuestionSources {
        try Task.checkCancellation()
        try validateQuestionSourcesInput(input)
        guard let readQuestionTopics else { throw Failure.missingTopicReader }
        let records = try await readNative { [repository] in
            let before = try await repository.questions()
            try input.validate(questions: before, spaceID: repository.spaceID, objectID: repository.objectID)
            let records = try await readQuestionTopics()
            try Task.checkCancellation()
            let after = try await repository.questions()
            try input.validate(questions: after, spaceID: repository.spaceID, objectID: repository.objectID)
            return records
        }
        try Task.checkCancellation()
        try validateQuestionSourcesInput(input)
        return .init(input: input, records: records)
    }

    func topicQuestionsInput() throws -> PinkhaResearchTopicQuestions.Input {
        guard let sourceSnapshotID, let questionSnapshotID = questionTopicInput?.questionSnapshotID else {
            throw PinkhaResearchError.missingItem
        }
        let input = try PinkhaResearchTopicQuestions.Input(sources: sources, questions: questions,
            group: groupFilter, spaceID: repository.spaceID, objectID: repository.objectID,
            sourceSnapshotID: sourceSnapshotID, questionSnapshotID: questionSnapshotID)
        try validateTopicQuestionsInput(input)
        return input
    }

    /// The original private source/question arrays and their accepted generations
    /// govern presentation. No body evaluation reads the repository or an index.
    func validateTopicQuestionsSnapshot(_ input: PinkhaResearchTopicQuestions.Input) throws {
        guard let nativeOwner else { throw Failure.missingNativeOwner }
        try nativeOwner.validateOwnership()
        guard !isLoading, !isSaving else { throw PinkhaResearchError.missingItem }
        try input.validatePresentationSnapshot(spaceID: repository.spaceID, objectID: repository.objectID,
            group: groupFilter, sourceSnapshotID: sourceSnapshotID,
            questionSnapshotID: questionTopicInput?.questionSnapshotID)
    }

    func validateTopicQuestionsInput(_ input: PinkhaResearchTopicQuestions.Input) throws {
        try validateTopicQuestionsSnapshot(input)
        try input.validate(sources: sources, questions: questions, spaceID: repository.spaceID,
                           objectID: repository.objectID, group: groupFilter)
    }

    /// One authorized canonical read for the captured group. Original native
    /// source/question reads bracket the unchanged full-record supplier. The
    /// bounded sequential resolver runs off the main actor and is cancellable.
    func topicQuestions(for input: PinkhaResearchTopicQuestions.Input) async throws
        -> PinkhaResearchTopicQuestions {
        try Task.checkCancellation()
        try validateTopicQuestionsInput(input)
        guard let readQuestionTopics else { throw Failure.missingTopicReader }
        let records = try await readNative { [repository] in
            let sourcesBefore = try await repository.sources()
            let questionsBefore = try await repository.questions()
            try input.validate(sources: sourcesBefore, questions: questionsBefore,
                spaceID: repository.spaceID, objectID: repository.objectID, group: input.group)
            let records = try await readQuestionTopics()
            try Task.checkCancellation()
            let sourcesAfter = try await repository.sources()
            let questionsAfter = try await repository.questions()
            try input.validate(sources: sourcesAfter, questions: questionsAfter,
                spaceID: repository.spaceID, objectID: repository.objectID, group: input.group)
            return records
        }
        try Task.checkCancellation()
        try validateTopicQuestionsInput(input)
        let scan = Task.detached(priority: .userInitiated) {
            try PinkhaResearchTopicQuestions(input: input, records: records)
        }
        let projection = try await withTaskCancellationHandler {
            try await scan.value
        } onCancel: {
            scan.cancel()
        }
        try Task.checkCancellation()
        try validateTopicQuestionsInput(input)
        return projection
    }

    func sourceQuestionsInput(for source: PinkhaCollectedSource) throws -> PinkhaResearchSourceQuestions.Input {
        guard let snapshotID = questionTopicInput?.questionSnapshotID else {
            throw PinkhaResearchError.missingItem
        }
        let input = try PinkhaResearchSourceQuestions.Input(source: source, questions: questions,
            spaceID: repository.spaceID, objectID: repository.objectID, questionSnapshotID: snapshotID)
        try validateSourceQuestionsInput(input)
        return input
    }

    /// Body reads need only the original owner and the accepted snapshot key.
    /// The private source/question arrays change only in reload(), and save()
    /// retires this key before awaiting any mutation, including uncertain writes.
    func validateSourceQuestionsSnapshot(_ input: PinkhaResearchSourceQuestions.Input) throws {
        guard let nativeOwner else { throw Failure.missingNativeOwner }
        try nativeOwner.validateOwnership()
        guard !isLoading, !isSaving else { throw PinkhaResearchError.missingItem }
        try input.validatePresentationSnapshot(spaceID: repository.spaceID, objectID: repository.objectID,
            questionSnapshotID: questionTopicInput?.questionSnapshotID)
    }

    func validateSourceQuestionsInput(_ input: PinkhaResearchSourceQuestions.Input) throws {
        try validateSourceQuestionsSnapshot(input)
        try input.validate(sources: sources, questions: questions,
                           spaceID: repository.spaceID, objectID: repository.objectID)
    }

    /// Read through the same original authorized supplier as question→source
    /// navigation. Both the selected capture and the complete question snapshot
    /// must survive actual native reads before and after the association read.
    func sourceQuestions(for input: PinkhaResearchSourceQuestions.Input) async throws -> PinkhaResearchSourceQuestions {
        try Task.checkCancellation()
        try validateSourceQuestionsInput(input)
        guard let readQuestionTopics else { throw Failure.missingTopicReader }
        let records = try await readNative { [repository] in
            let sourcesBefore = try await repository.sources()
            let questionsBefore = try await repository.questions()
            try input.validate(sources: sourcesBefore, questions: questionsBefore,
                               spaceID: repository.spaceID, objectID: repository.objectID)
            let records = try await readQuestionTopics()
            try Task.checkCancellation()
            let sourcesAfter = try await repository.sources()
            let questionsAfter = try await repository.questions()
            try input.validate(sources: sourcesAfter, questions: questionsAfter,
                               spaceID: repository.spaceID, objectID: repository.objectID)
            return records
        }
        try Task.checkCancellation()
        try validateSourceQuestionsInput(input)
        return .init(input: input, records: records)
    }

    func collectedSourceReviewInput(for source: PinkhaCollectedSource) throws -> PinkhaCollectedSourceReview.Input {
        guard let sourceSnapshotID else { throw PinkhaResearchError.missingItem }
        let input = try PinkhaCollectedSourceReview.Input(source: source,
            spaceID: repository.spaceID, objectID: repository.objectID, sourceSnapshotID: sourceSnapshotID)
        try validateCollectedSourceReviewSnapshot(input)
        _ = try input.source(in: sources, spaceID: repository.spaceID, objectID: repository.objectID)
        return input
    }

    /// Sources are replaced only by reload(), which retires this generation
    /// synchronously and publishes it only after accepting the original read.
    /// Body validation therefore does not re-encode the basket or retained text.
    func validateCollectedSourceReviewSnapshot(_ input: PinkhaCollectedSourceReview.Input) throws {
        guard let nativeOwner else { throw Failure.missingNativeOwner }
        try nativeOwner.validateOwnership()
        guard !isLoading, !isSaving, sourceSnapshotID == input.sourceSnapshotID else {
            throw PinkhaResearchError.missingItem
        }
        try input.validateScope(spaceID: repository.spaceID, objectID: repository.objectID)
    }

    func collectedSourceReview(for input: PinkhaCollectedSourceReview.Input) async throws -> PinkhaCollectedSourceReview {
        try Task.checkCancellation()
        try validateCollectedSourceReviewSnapshot(input)
        _ = try input.source(in: sources, spaceID: repository.spaceID, objectID: repository.objectID)
        let current = try await readNative { [repository] in try await repository.sources() }
        let review = try PinkhaCollectedSourceReview(input: input, sources: current,
            spaceID: repository.spaceID, objectID: repository.objectID)
        try Task.checkCancellation()
        try validateCollectedSourceReviewSnapshot(input)
        _ = try input.source(in: sources, spaceID: repository.spaceID, objectID: repository.objectID)
        return review
    }

    func citationReviewScope() throws -> PinkhaResearchCitationReview.Scope {
        guard let nativeOwner else { throw Failure.missingNativeOwner }
        try nativeOwner.validateOwnership()
        guard !isLoading, !isSaving, let sourceSnapshotID else { throw PinkhaResearchError.missingItem }
        return try .init(spaceID: repository.spaceID, objectID: repository.objectID,
                         snapshotID: sourceSnapshotID)
    }

    func validateCitationReviewScope(_ scope: PinkhaResearchCitationReview.Scope) throws {
        guard try citationReviewScope() == scope else { throw PinkhaResearchCitationReview.Failure.changed }
    }

    /// Reuse the full original canonical supplier, including per-location
    /// records/custom labels. availableSources() is a different deduped picker.
    func citationReviewInput(_ scope: PinkhaResearchCitationReview.Scope) async throws
        -> PinkhaResearchCitationReview.Input {
        try Task.checkCancellation()
        try validateCitationReviewScope(scope)
        guard let readQuestionTopics else { throw Failure.missingTopicReader }
        let records = try await readNative { try await readQuestionTopics() }
        try Task.checkCancellation()
        try validateCitationReviewScope(scope)
        return try .init(scope: scope, records: records)
    }

    /// The View calls this synchronously after its full fresh-record/format/
    /// request validation. No suspension separates the last owner check and the
    /// original clipboard invocation. This does not modify document metadata.
    func copyCitationText(_ text: String, scope: PinkhaResearchCitationReview.Scope) throws {
        try validateCitationReviewScope(scope)
        Container.shared.pasteboardHelper().setItems(textSlot: text, htmlSlot: nil, blocksSlots: nil)
    }


    /// Same full canonical supplier and original read owner as citation review.
    /// No basket collection or provider-text request occurs at this boundary.
    func documentReferenceComparisonInput(_ scope: PinkhaDocumentReferenceComparison.Scope) async throws
        -> PinkhaDocumentReferenceComparison.Input {
        try await citationReviewInput(scope)
    }

    /// Called after actual comparison-sheet dismissal and a fresh full-record
    /// comparison. Preserve the original renderer's exact source selection.
    func openDocumentReferenceComparison(_ selection: TorahInspectorSelection,
                                         scope: PinkhaDocumentReferenceComparison.Scope) throws {
        try validateCitationReviewScope(scope)
        openSource(selection)
    }

    func topicDocumentsInput() throws -> PinkhaResearchTopicDocuments.Input {
        guard let sourceSnapshotID else { throw PinkhaResearchError.missingItem }
        let input = try PinkhaResearchTopicDocuments.Input(sources: sources, group: groupFilter,
            spaceID: repository.spaceID, objectID: repository.objectID, sourceSnapshotID: sourceSnapshotID)
        try validateTopicDocumentsSnapshot(input)
        return input
    }

    /// Body uses the original accepted generation and current owner/group fence.
    /// Every explicit read/action additionally binds the full ordered captures.
    func validateTopicDocumentsSnapshot(_ input: PinkhaResearchTopicDocuments.Input) throws {
        guard let nativeOwner else { throw Failure.missingNativeOwner }
        try nativeOwner.validateOwnership()
        guard !isLoading, !isSaving, sourceSnapshotID == input.sourceSnapshotID else {
            throw PinkhaResearchError.missingItem
        }
        try input.validateScope(spaceID: repository.spaceID, objectID: repository.objectID, group: groupFilter)
    }

    func validateTopicDocumentsRead(_ input: PinkhaResearchTopicDocuments.Input) async throws {
        try Task.checkCancellation()
        try validateTopicDocumentsSnapshot(input)
        try input.validateSources(sources, spaceID: repository.spaceID, objectID: repository.objectID,
                                  group: groupFilter)
        let current = try await readNative { [repository] in try await repository.sources() }
        try Task.checkCancellation()
        try input.validateSources(current, spaceID: repository.spaceID, objectID: repository.objectID,
                                  group: groupFilter)
        try validateTopicDocumentsSnapshot(input)
    }

    func topicDocumentsSnapshot(_ input: PinkhaResearchTopicDocuments.Input,
                                sourceID: UUID) async throws -> TorahRelatedDocumentsSnapshot {
        try Task.checkCancellation()
        try validateTopicDocumentsSnapshot(input)
        try input.validateSources(sources, spaceID: repository.spaceID, objectID: repository.objectID,
                                  group: groupFilter)
        let selection = try input.selection(for: sourceID)
        let snapshot = try await readNative { [repository, inspectorRepository] in
            let current = try await repository.sources()
            try input.validateSources(current, spaceID: repository.spaceID, objectID: repository.objectID,
                                      group: input.group)
            try Task.checkCancellation()
            let snapshot = try await inspectorRepository.relatedDocuments(for: selection, forceRefresh: true)
            let after = try await repository.sources()
            try input.validateSources(after, spaceID: repository.spaceID, objectID: repository.objectID,
                                      group: input.group)
            return snapshot
        }
        try Task.checkCancellation()
        try validateTopicDocumentsSnapshot(input)
        try input.validateSources(sources, spaceID: repository.spaceID, objectID: repository.objectID,
                                  group: groupFilter)
        try PinkhaResearchTopicDocuments.validate(snapshot, input: input, sourceID: sourceID)
        return snapshot
    }

    func topicDocumentForOpening(_ expected: TorahRelatedDocument, sourceID: UUID,
                                 input: PinkhaResearchTopicDocuments.Input) async throws -> TorahRelatedDocument {
        let current = try await topicDocumentsSnapshot(input, sourceID: sourceID)
        try Task.checkCancellation()
        try validateTopicDocumentsSnapshot(input)
        return try PinkhaResearchTopicDocuments.validatedTarget(expected, in: current,
                                                               input: input, sourceID: sourceID)
    }

    func sharedDocumentsInput(firstID: UUID, secondID: UUID) throws -> PinkhaResearchSharedDocuments.Input {
        guard let sourceSnapshotID,
              let first = sources.first(where: { $0.id == firstID }),
              let second = sources.first(where: { $0.id == secondID }) else {
            throw PinkhaResearchError.missingItem
        }
        let input = try PinkhaResearchSharedDocuments.Input(first: first, second: second,
            spaceID: repository.spaceID, objectID: repository.objectID, sourceSnapshotID: sourceSnapshotID)
        try validateSharedDocumentsSnapshot(input)
        try input.validateSources(sources, spaceID: repository.spaceID, objectID: repository.objectID)
        return input
    }

    /// Cheap accepted-generation presentation check. Explicit reads and actions
    /// additionally validate both complete captures against original storage.
    func validateSharedDocumentsSnapshot(_ input: PinkhaResearchSharedDocuments.Input) throws {
        guard let nativeOwner else { throw Failure.missingNativeOwner }
        try nativeOwner.validateOwnership()
        guard !isLoading, !isSaving, sourceSnapshotID == input.sourceSnapshotID else {
            throw PinkhaResearchError.missingItem
        }
        try input.validateScope(spaceID: repository.spaceID, objectID: repository.objectID)
    }

    func validateSharedDocumentsRead(_ input: PinkhaResearchSharedDocuments.Input) async throws {
        try Task.checkCancellation()
        try validateSharedDocumentsSnapshot(input)
        try input.validateSources(sources, spaceID: repository.spaceID, objectID: repository.objectID)
        let current = try await readNative { [repository] in try await repository.sources() }
        try Task.checkCancellation()
        try input.validateSources(current, spaceID: repository.spaceID, objectID: repository.objectID)
        try validateSharedDocumentsSnapshot(input)
    }

    func sharedDocumentsSnapshot(_ input: PinkhaResearchSharedDocuments.Input,
                                 side: PinkhaResearchSharedDocuments.Side) async throws -> TorahRelatedDocumentsSnapshot {
        try Task.checkCancellation()
        try validateSharedDocumentsSnapshot(input)
        try input.validateSources(sources, spaceID: repository.spaceID, objectID: repository.objectID)
        let snapshot = try await readNative { [repository, inspectorRepository] in
            let current = try await repository.sources()
            try input.validateSources(current, spaceID: repository.spaceID, objectID: repository.objectID)
            // Explicit user action only. The unchanged provider performs its
            // canonical query and current access checks; no text edition fetch.
            let snapshot = try await inspectorRepository.relatedDocuments(
                for: input.selection(for: side), forceRefresh: true)
            let after = try await repository.sources()
            try input.validateSources(after, spaceID: repository.spaceID, objectID: repository.objectID)
            return snapshot
        }
        try Task.checkCancellation()
        try validateSharedDocumentsSnapshot(input)
        try input.validateSources(sources, spaceID: repository.spaceID, objectID: repository.objectID)
        try PinkhaResearchSharedDocuments.validate(snapshot, input: input, side: side)
        return snapshot
    }

    func sharedDocumentForOpening(_ expected: TorahRelatedDocument, side: PinkhaResearchSharedDocuments.Side,
                                  input: PinkhaResearchSharedDocuments.Input) async throws -> TorahRelatedDocument {
        let first = try await sharedDocumentsSnapshot(input, side: .first)
        let second = try await sharedDocumentsSnapshot(input, side: .second)
        let current = try PinkhaResearchSharedDocuments(input: input, first: first, second: second)
        try Task.checkCancellation()
        try validateSharedDocumentsSnapshot(input)
        try input.validateSources(sources, spaceID: repository.spaceID, objectID: repository.objectID)
        return try current.validatedTarget(expected, side: side)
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
    func collect(_ transfer: TorahSourceTransfer, permitsExcerptRetention: Bool,
                 dropReview: PinkhaResearchSourceDrop.Review? = nil) async throws {
        let submission: PinkhaResearchSourceDrop.Submission?
        if let dropReview {
            guard canEdit(), sourceDropOwnerIsCurrent, isSourceDropReviewCurrent(dropReview),
                  let request = try sourceDrop?.beginSubmission(dropReview, transfer: transfer, in: sourceDropScope) else {
                throw PinkhaResearchError.missingItem
            }
            submission = request
        } else {
            submission = nil
        }
        do {
            try await save(requiredPermissions: [.editRelationValues]) {
                if let submission {
                    guard self.canEdit(), self.sourceDropOwnerIsCurrent, let batch = self.sourceDrop else {
                        throw PinkhaResearchError.missingItem
                    }
                    try batch.validate(submission, transfer: transfer, in: self.sourceDropScope)
                }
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
            if let submission {
                _ = sourceDrop?.finish(submission, acknowledged: true)
                resumeSourceDropLoads()
            }
        } catch {
            if let submission {
                _ = sourceDrop?.finish(submission, acknowledged: false, failure: error.localizedDescription)
                resumeSourceDropLoads()
            }
            throw error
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

    /// Called synchronously by the row action, before its asynchronous mutation starts.
    func moveIntent(for source: PinkhaCollectedSource, by offset: Int) -> PinkhaResearchRepository.SourceMove? {
        guard (offset == -1 || offset == 1), canEdit(), !isSaving else { return nil }
        let visible = filteredSources
        guard let index = visible.firstIndex(where: { $0.id == source.id }),
              visible.indices.contains(index + offset) else { return nil }
        return .init(sourceID: source.id, neighborID: visible[index + offset].id,
                     placement: offset < 0 ? .before : .after)
    }

    func move(_ intent: PinkhaResearchRepository.SourceMove) async {
        await mutate { try await self.repository.moveSource(intent) }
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

    /// Delete only the exact reviewed question, under the same original native
    /// mutation receipt and current permission checks used by the editor.
    func removeQuestion(_ request: PinkhaResearchQuestionRemoval.Request) async throws {
        try await save { @MainActor [self, repository] in
            let current = try await repository.questions()
            try Task.checkCancellation()
            guard canEdit() else { throw PinkhaResearchError.readOnly }
            let expected = try request.validatedQuestion(
                in: current, spaceID: repository.spaceID, objectID: repository.objectID)
            try await repository.removeQuestion(expected)
        }
        guard nativeOwner?.isRetired == false else { throw Failure.missingNativeOwner }
    }

    func quote(_ source: PinkhaCollectedSource) async {
        guard source.excerpt != nil else { return }
        await mutate(requiredPermissions: [.editRelationValues]) {
            try await self.insertSource(source.transferForInsertion())
        }
    }

    /// The comparison submits one frozen original transfer, not a new excerpt.
    /// Cheap current-owner/snapshot fence for an explicit loaded-passage action.
    /// No provider read or full source serialization occurs during body rendering.
    func comparisonPassageScope() -> PinkhaSourceComparisonPassage.Scope? {
        guard let nativeOwner, (try? nativeOwner.validateOwnership()) != nil,
              canInsertIntoDocument(), !isLoading, !isSaving, let sourceSnapshotID else { return nil }
        return .init(spaceID: repository.spaceID, objectID: repository.objectID,
                     snapshotID: sourceSnapshotID)
    }

    func makeComparisonPassageRequest(source: PinkhaCollectedSource, document: TorahTextDocument,
        segment: TorahTextSegment, context: PinkhaSourceComparisonPassage.Context) throws
        -> PinkhaSourceComparisonPassage.Request {
        guard let scope = comparisonPassageScope() else { throw PinkhaResearchError.readOnly }
        let request = try PinkhaSourceComparisonPassage.Request(scope: scope, context: context,
            source: source, document: document, segment: segment)
        try request.validateSources(sources, spaceID: repository.spaceID, objectID: repository.objectID)
        return request
    }

    func insertComparisonPassage(_ request: PinkhaSourceComparisonPassage.Request) async throws {
        guard comparisonPassageScope() == request.scope else {
            throw PinkhaSourceComparisonPassage.Failure.changedScope
        }
        try request.validateSources(sources, spaceID: repository.spaceID, objectID: repository.objectID)
        try await save(requiredPermissions: [.editRelationValues]) {
            let current = try await self.repository.sources()
            try Task.checkCancellation()
            guard self.canEdit() else { throw PinkhaResearchError.readOnly }
            try request.validateSources(current, spaceID: self.repository.spaceID,
                                        objectID: self.repository.objectID)
            // Unchanged original receipt/verifier/editor remains the sole writer
            // and acknowledgement authority. No automatic retry follows an error.
            try await self.insertSource(request.transfer)
        }
    }

    /// Fresh repository input and the unchanged original native receipt both
    /// have to agree before this throwing acknowledgement reaches the sheet.
    func insertComparisonExcerpt(_ request: PinkhaSourceComparisonInsertion.Request) async throws {
        try await save(requiredPermissions: [.editRelationValues]) {
            let current = try await self.repository.sources().filter { $0.id == request.sourceID }
            try Task.checkCancellation()
            guard self.canEdit() else { throw PinkhaResearchError.readOnly }
            guard current.count == 1, request.matches(current[0]) else {
                throw PinkhaResearchError.missingItem
            }
            try await self.insertSource(request.transfer)
        }
    }

    /// A modal must await this result, rather than infer success from the shared
    /// error that unrelated reads can replace. Cancellation remains a failure.
    /// Retire both accepted and in-flight source/question reads. An earlier reload
    /// cannot publish its pre-mutation snapshot, and a thrown native mutation is
    /// not evidence that the old metadata remained unchanged.
    private func retireResearchSnapshot() {
        loadGeneration = UUID()
        sourceSnapshotID = nil
        questionTopicInput = nil
        questionTopicLoad.discard()
        isLoading = false
    }

    private func save(requiredPermissions: Set<EditorDocumentWritePermission> = [],
                      _ operation: @escaping @MainActor @Sendable () async throws -> Void) async throws {
        guard canEdit(), !isSaving else { throw PinkhaResearchError.readOnly }
        isSaving = true
        retireResearchSnapshot()
        defer {
            isSaving = false
            // A load may have completed while the original mutation was pending.
            // This only resumes user-queued reads; explicit pause stays paused.
            resumeSourceDropLoads()
        }
        do {
            guard let nativeOwner else { throw Failure.missingNativeOwner }
            // Adding a source must reuse the existing schema: provisioning a Space is a
            // different write and is not part of this save.
            let manifest = Container.shared.pinkhaBootstrapService().manifest(forSpaceId: repository.spaceID)
            let schema = manifest?.isFullyProvisioned == true ? manifest
                : BootstrapTorahAssociationManifestProvider.readOnlyManifest
            try await BootstrapTorahAssociationManifestProvider.$readOnlyManifest.withValue(schema) {
                try await nativeOwner.performAuthoringSave(.studyBoard, contextId: repository.objectID,
                    requiredPermissions: requiredPermissions, operation: operation)
            }
        } catch {
            // A concurrent refresh may have started while the write was pending.
            // Retire that generation too; preserve the actual failure/uncertainty.
            retireResearchSnapshot()
            throw error
        }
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
