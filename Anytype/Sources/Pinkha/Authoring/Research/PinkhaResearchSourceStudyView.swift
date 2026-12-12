import SwiftUI
import Observation
import PinkhaKit
import TorahInspectorCore

/// Original index actions capture the displayed visit and raw query revision.
/// Matching runs once per accepted query; the full read witness is unchanged.
@MainActor
final class PinkhaResearchSourceStudyIndexAction {
    private var consumed = false
    private let admits: @MainActor () -> Bool
    private let perform: @MainActor () -> Void

    init(admits: @escaping @MainActor () -> Bool, perform: @escaping @MainActor () -> Void) {
        self.admits = admits
        self.perform = perform
    }

    @discardableResult
    func invoke() -> Bool {
        guard !consumed else { return false }
        consumed = true
        guard !Task.isCancelled, admits() else { return false }
        perform()
        return true
    }
}

@MainActor
@Observable
final class PinkhaResearchSourceStudyIndexNavigation {
    enum Command: Equatable {
        case select(UUID), focusMatches, includeAll, returnToOrigin, clearQuery, close
    }

    private(set) var query = ""
    private(set) var sources: [PinkhaCollectedSource] = []
    private(set) var matchingSavedIDs: [UUID] = []
    private(set) var indexID: UUID?
    private var study: PinkhaResearchSourceStudy?
    private var revision = UUID()
    private var matchingSavedSet = Set<UUID>()

    func present(study: PinkhaResearchSourceStudy,
                 index: PinkhaResearchSourceStudyState.IndexPresentation) {
        guard indexID != index.id else { return }
        self.study = study
        indexID = index.id
        query = study.focusedQuery ?? ""
        revision = UUID()
        rebuildMatches()
    }

    func setQuery(_ value: String, from indexID: UUID) {
        guard self.indexID == indexID, study != nil,
              !query.utf8.elementsEqual(value.utf8) else { return }
        query = value
        revision = UUID()
        rebuildMatches()
    }

    private func rebuildMatches() {
        guard let study else { return }
        sources = study.indexSources(matching: query)
        matchingSavedIDs = sources.compactMap { study.savedIndex(for: $0.id) == nil ? nil : $0.id }
        matchingSavedSet = Set(matchingSavedIDs)
    }

    func action(_ command: Command, from index: PinkhaResearchSourceStudyState.IndexPresentation,
                isCurrent: @escaping @MainActor (PinkhaResearchSourceStudy.Input) -> Bool,
                perform: @escaping @MainActor (Command, String) -> Void) -> PinkhaResearchSourceStudyIndexAction? {
        guard indexID == index.id, let study else { return nil }
        switch command {
        case .select(let sourceID):
            guard matchingSavedSet.contains(sourceID) else { return nil }
        case .focusMatches:
            guard query.contains(where: { !$0.isWhitespace }), !matchingSavedIDs.isEmpty else { return nil }
        case .includeAll:
            guard study.focusedQuery != nil else { return nil }
        case .clearQuery:
            guard !query.isEmpty else { return nil }
        case .returnToOrigin, .close:
            break
        }
        let capturedIndex = index.id
        let capturedRevision = revision
        let capturedQuery = query
        let input = study.input
        return .init(admits: { [weak self] in
            guard let self, indexID == capturedIndex, revision == capturedRevision,
                  query.utf8.elementsEqual(capturedQuery.utf8) else { return false }
            return isCurrent(input)
        }, perform: { [weak self] in
            guard let self else { return }
            if command == .clearQuery {
                setQuery("", from: capturedIndex)
            } else {
                perform(command, capturedQuery)
            }
        })
    }

    func retire() {
        revision = UUID()
        indexID = nil
        study = nil
        query = ""
        sources = []
        matchingSavedIDs = []
        matchingSavedSet = []
    }
}

/// One sheet, one immutable original group, and one current saved capture.
/// Authorized reads remain in the original workspace Model.
@MainActor
@Observable
final class PinkhaResearchSourceStudySession: Identifiable {
    let id = UUID()
    let model: PinkhaResearchWorkspaceModel
    private(set) var state = PinkhaResearchSourceStudyState()
    let indexNavigation = PinkhaResearchSourceStudyIndexNavigation()
    private(set) var isClosed = false
    private(set) var comparison: PinkhaResearchSourceStudyComparisonSession?
    private(set) var questions: PinkhaResearchSourceStudyQuestionsController?
    private(set) var documents: PinkhaResearchSourceStudyDocumentsController?
    private let initialRequest: PinkhaResearchSourceStudyState.Request
    private var started = false
    private var loadTask: Task<Void, Never>?
    private var loadRequestID: UUID?

    var presentation: PinkhaResearchSourceStudySession? { isClosed ? nil : self }

    init(model: PinkhaResearchWorkspaceModel) throws {
        self.model = model
        let study = try PinkhaResearchSourceStudy(input: model.topicDocumentsInput())
        var initialState = PinkhaResearchSourceStudyState()
        initialRequest = initialState.begin(study)
        state = initialState
        questions = makeQuestionsController()
        documents = makeDocumentsController()
    }

    private func makeQuestionsController() -> PinkhaResearchSourceStudyQuestionsController {
        PinkhaResearchSourceStudyQuestionsController(boundary: .init(
            validateCard: { [weak self] study, presentation in
                guard let self, !isClosed, let accepted = state.study,
                      accepted.input == study.input,
                      state.isCurrent(presentationID: presentation.id, sourceID: presentation.source.id) else {
                    throw CancellationError()
                }
                try model.validateTopicDocumentsSnapshot(accepted.input)
            },
            retireCard: { [weak self] presentationID, sourceID in
                guard let self, !isClosed,
                      state.isCurrent(presentationID: presentationID, sourceID: sourceID) else { return false }
                cancelLoad()
                comparison?.retire()
                comparison = nil
                documents?.retire()
                state.discard()
                return true
            },
            validateSnapshot: { [model] in try model.validateTopicDocumentsSnapshot($0) },
            read: { [model] in try await model.validateTopicDocumentsRead($0) },
            currentInput: { [model] in try model.topicDocumentsInput() },
            validateQuestionsSource: { [model] source in _ = try model.sourceQuestionsInput(for: source) },
            restore: { [weak self] origin, current in
                guard let self, !isClosed,
                      questions?.handoff?.origin.id == origin.id,
                      questions?.handoff?.isConsumed == true else { throw CancellationError() }
                try model.validateTopicDocumentsSnapshot(current)
                let request = try state.beginQuestionReturn(origin, current: current)
                guard try state.complete(request, current: current) else { throw CancellationError() }
                // Questions return already requires the actual visible parent.
                documents = makeDocumentsController()
                _ = documents?.parentDidAppear()
            },
            restorationFailed: { [weak self] error in self?.invalidate(error) }))
    }

    /// A rendered quote action can retire only this exact card, and only after
    /// the original parent has accepted its matching pending preparation intent.
    func quotePreparationAction(_ selection: PinkhaResearchSourceStudyQuotePreparation.Selection,
                                from presentation: PinkhaResearchSourceStudyState.Presentation,
                                whileCurrent: @escaping @MainActor () -> Bool,
                                stage: @escaping PinkhaResearchSourceStudyQuoteAction.Stage)
        -> PinkhaResearchSourceStudyQuoteAction? {
        .make(selection, from: presentation, state: { [weak self] in self?.state },
            isCurrent: { [weak self] in
                self?.isCurrent(presentation, whileCurrent: whileCurrent) == true
            }, retire: { [weak self] in
                guard let self, isCurrent(presentation, whileCurrent: whileCurrent) else { return false }
                retire(presentationID: presentation.id)
                return isClosed
            }, stage: stage)
    }

    func questionAction(from presentation: PinkhaResearchSourceStudyState.Presentation,
                        whileCurrent: @escaping @MainActor () -> Bool) -> PinkhaResearchSourceStudyQuestionAction? {
        guard let study = state.study else { return nil }
        return questions?.action(study: study, presentation: presentation, parentIsCurrent: whileCurrent)
    }

    private func makeDocumentsController() -> PinkhaResearchSourceStudyDocumentsController {
        PinkhaResearchSourceStudyDocumentsController(boundary: .init(
            validateCard: { [weak self] study, presentation in
                guard let self, !isClosed, let accepted = state.study,
                      accepted.input == study.input,
                      state.isCurrent(presentationID: presentation.id, sourceID: presentation.source.id) else {
                    throw CancellationError()
                }
                try model.validateTopicDocumentsSnapshot(accepted.input)
            },
            retireCard: { [weak self] presentationID, sourceID in
                guard let self, !isClosed,
                      state.isCurrent(presentationID: presentationID, sourceID: sourceID) else { return false }
                cancelLoad()
                comparison?.retire()
                comparison = nil
                questions?.retire()
                state.discard()
                return true
            },
            validateSnapshot: { [model] in try model.validateTopicDocumentsSnapshot($0) },
            read: { [model] in try await model.validateTopicDocumentsRead($0) },
            currentInput: { [model] in try model.topicDocumentsInput() },
            restore: { [weak self] origin, current in
                guard let self, !isClosed,
                      documents?.handoff?.origin.id == origin.id,
                      documents?.handoff?.isConsumed == true else { throw CancellationError() }
                try model.validateTopicDocumentsSnapshot(current)
                let request = try state.beginDocumentReturn(origin, current: current)
                guard try state.complete(request, current: current) else { throw CancellationError() }
                // The return controller already required the real visible parent.
                // A new card gets a new Questions visit, never an old callback.
                questions = makeQuestionsController()
                _ = questions?.parentDidAppear()
            },
            restorationFailed: { [weak self] error in self?.invalidate(error) },
            retireParentForNativeOpen: { [weak self] in self?.retire() }))
    }

    func documentAction(from presentation: PinkhaResearchSourceStudyState.Presentation,
                        whileCurrent: @escaping @MainActor () -> Bool) -> PinkhaResearchSourceStudyDocumentAction? {
        guard let study = state.study else { return nil }
        return documents?.action(study: study, presentation: presentation, parentIsCurrent: whileCurrent)
    }

    func parentDidAppear() {
        _ = questions?.parentDidAppear()
        _ = documents?.parentDidAppear()
    }

    func parentDidDisappear() {
        let holdsQuestions = questions?.parentDidDisappear() == true
        let holdsDocuments = documents?.parentDidDisappear() == true
        if !holdsQuestions && !holdsDocuments { retire() }
    }

    func start(whileCurrent: @escaping @MainActor () -> Bool) {
        guard !started, !isClosed else { return }
        started = true
        read(initialRequest, whileCurrent: whileCurrent)
    }

    func isCurrent(_ presentation: PinkhaResearchSourceStudyState.Presentation,
                   whileCurrent: @MainActor () -> Bool) -> Bool {
        guard !isClosed, whileCurrent(),
              state.isCurrent(presentationID: presentation.id, sourceID: presentation.source.id),
              let input = state.study?.input else { return false }
        return (try? model.validateTopicDocumentsSnapshot(input)) != nil
    }

    func validate(_ presentation: PinkhaResearchSourceStudyState.Presentation,
                  whileCurrent: @MainActor () -> Bool) async throws {
        try Task.checkCancellation()
        guard isCurrent(presentation, whileCurrent: whileCurrent), let input = state.study?.input else {
            throw CancellationError()
        }
        do {
            try await model.validateTopicDocumentsRead(input)
            try Task.checkCancellation()
            guard isCurrent(presentation, whileCurrent: whileCurrent) else { throw CancellationError() }
        } catch {
            if state.isCurrent(presentationID: presentation.id, sourceID: presentation.source.id) {
                invalidate(error)
            }
            throw error
        }
    }

    func move(_ direction: PinkhaResearchSourceStudyState.Direction,
              from presentation: PinkhaResearchSourceStudyState.Presentation,
              whileCurrent: @escaping @MainActor () -> Bool) {
        guard isCurrent(presentation, whileCurrent: whileCurrent),
              let request = state.move(direction, from: presentation.id) else { return }
        // state.move retired the prior card before creating this Task.
        read(request, whileCurrent: whileCurrent)
    }

    func refresh(_ presentation: PinkhaResearchSourceStudyState.Presentation,
                 whileCurrent: @escaping @MainActor () -> Bool) {
        guard isCurrent(presentation, whileCurrent: whileCurrent),
              let request = state.refresh(from: presentation.id) else { return }
        read(request, whileCurrent: whileCurrent)
    }

    func isCurrent(_ index: PinkhaResearchSourceStudyState.IndexPresentation,
                   whileCurrent: @MainActor () -> Bool) -> Bool {
        guard !isClosed, whileCurrent(), state.isCurrent(indexID: index.id),
              let input = state.study?.input else { return false }
        return (try? model.validateTopicDocumentsSnapshot(input)) != nil
    }

    func showIndex(from presentation: PinkhaResearchSourceStudyState.Presentation,
                   whileCurrent: @MainActor () -> Bool) {
        guard isCurrent(presentation, whileCurrent: whileCurrent), let study = state.study,
              let index = state.beginIndex(from: presentation.id) else { return }
        // Old card/reader callbacks have already lost authority synchronously.
        cancelLoad()
        indexNavigation.present(study: study, index: index)
    }

    func updateIndexQuery(_ query: String, from index: PinkhaResearchSourceStudyState.IndexPresentation,
                          whileCurrent: @MainActor () -> Bool) {
        guard isCurrent(index, whileCurrent: whileCurrent) else { return }
        indexNavigation.setQuery(query, from: index.id)
    }

    /// Every actual index button, including Close, uses this rendered factory.
    func indexAction(_ command: PinkhaResearchSourceStudyIndexNavigation.Command,
                     from index: PinkhaResearchSourceStudyState.IndexPresentation,
                     whileCurrent: @escaping @MainActor () -> Bool,
                     closeStudy: @escaping @MainActor () -> Void = {}) -> PinkhaResearchSourceStudyIndexAction? {
        indexNavigation.action(command, from: index, isCurrent: { [weak self] input in
            guard let self, state.study?.input == input else { return false }
            return isCurrent(index, whileCurrent: whileCurrent)
        }, perform: { [weak self] command, query in
            guard let self else { return }
            switch command {
            case .select(let sourceID):
                select(sourceID: sourceID, from: index, whileCurrent: whileCurrent)
            case .focusMatches:
                guard isCurrent(index, whileCurrent: whileCurrent),
                      let request = state.focus(matching: query, from: index.id) else { return }
                read(request, whileCurrent: whileCurrent)
            case .includeAll:
                guard isCurrent(index, whileCurrent: whileCurrent),
                      let request = state.includeAllSavedSources(fromIndex: index.id) else { return }
                read(request, whileCurrent: whileCurrent)
            case .returnToOrigin:
                returnFromIndex(index, whileCurrent: whileCurrent)
            case .close:
                retire()
                closeStudy()
            case .clearQuery:
                break
            }
        })
    }

    func includeAllSavedSources(from presentation: PinkhaResearchSourceStudyState.Presentation,
                                whileCurrent: @escaping @MainActor () -> Bool) {
        guard isCurrent(presentation, whileCurrent: whileCurrent),
              let request = state.includeAllSavedSources(from: presentation.id) else { return }
        read(request, whileCurrent: whileCurrent)
    }

    func select(sourceID: UUID, from index: PinkhaResearchSourceStudyState.IndexPresentation,
                whileCurrent: @escaping @MainActor () -> Bool) {
        guard isCurrent(index, whileCurrent: whileCurrent),
              let request = state.select(sourceID: sourceID, from: index.id) else { return }
        read(request, whileCurrent: whileCurrent)
    }

    func returnFromIndex(_ index: PinkhaResearchSourceStudyState.IndexPresentation,
                         whileCurrent: @escaping @MainActor () -> Bool) {
        guard isCurrent(index, whileCurrent: whileCurrent),
              let request = state.returnFromIndex(index.id) else { return }
        // Returning to the origin uses the same original authorized read.
        read(request, whileCurrent: whileCurrent)
    }


    func showComparison(from presentation: PinkhaResearchSourceStudyState.Presentation,
                        whileCurrent: @escaping @MainActor () -> Bool) {
        guard !Task.isCancelled, isCurrent(presentation, whileCurrent: whileCurrent),
              let study = state.study,
              let origin = state.beginComparison(from: presentation.id) else { return }
        cancelLoad()
        do {
            comparison = try PinkhaResearchSourceStudyComparisonSession(study: study, origin: origin,
                boundary: .init(
                    isCurrent: { [weak self] in
                        guard let self else { return false }
                        return !isClosed && whileCurrent() && comparison?.id == origin.id
                            && state.isCurrent(comparisonID: origin.id)
                    },
                    validateSnapshot: { [model] in try model.validateTopicDocumentsSnapshot($0) },
                    read: { [model] in try await model.validateTopicDocumentsRead($0) },
                    currentInput: { [model] in try model.topicDocumentsInput() },
                    restore: { [weak self] current in
                        guard let self, !isClosed, whileCurrent(),
                              comparison?.id == origin.id,
                              state.isCurrent(comparisonID: origin.id) else { throw CancellationError() }
                        try model.validateTopicDocumentsSnapshot(current)
                        guard try state.completeComparisonReturn(origin.id, current: current) else {
                            throw CancellationError()
                        }
                        comparison = nil
                    },
                    open: { [weak self] current, selection in
                        guard let self, !isClosed, whileCurrent(),
                              comparison?.id == origin.id,
                              state.isCurrent(comparisonID: origin.id) else { throw CancellationError() }
                        try model.validateTopicDocumentsSnapshot(current)
                        guard try state.consumeComparisonReader(origin.id, current: current) else {
                            throw CancellationError()
                        }
                        isClosed = true
                        cancelLoad()
                        comparison = nil
                        model.openSource(selection)
                    },
                    invalidate: { [weak self] error in
                        guard let self, state.isCurrent(comparisonID: origin.id) else { return }
                        invalidate(error)
                    }))
        } catch { invalidate(error) }
    }

    func retry(whileCurrent: @escaping @MainActor () -> Bool) {
        guard !isClosed, whileCurrent(), let request = state.retry() else { return }
        read(request, whileCurrent: whileCurrent)
    }

    /// Called synchronously by the original saved-excerpt view after both its
    /// selected-capture read and our full-group reread. No new reader route.
    func consumeReader(_ presentation: PinkhaResearchSourceStudyState.Presentation,
                       selected: PinkhaCollectedSourceReview.Input,
                       whileCurrent: @MainActor () -> Bool) throws {
        guard isCurrent(presentation, whileCurrent: whileCurrent) else { throw CancellationError() }
        let current = try model.topicDocumentsInput()
        guard try state.consumeReader(from: presentation.id, current: current, selected: selected) else {
            throw CancellationError()
        }
        isClosed = true
        cancelLoad()
    }

    func validateSnapshot() {
        guard !isClosed, let input = state.study?.input else { return }
        do { try model.validateTopicDocumentsSnapshot(input) }
        catch { invalidate(error) }
    }

    func invalidate(_ error: Error) {
        guard !isClosed else { return }
        questions?.retire(error: error)
        documents?.retire(error: error)
        comparison?.retire(error: error)
        comparison = nil
        state.discard(error: error)
        indexNavigation.retire()
        cancelLoad()
    }

    /// A disappearing old card cannot retire its replacement or a pending move.
    /// Closing the sheet itself passes nil and retires the whole session.
    func retire(presentationID: UUID? = nil) {
        if let presentationID, state.presentation?.id != presentationID { return }
        questions?.retire()
        documents?.retire()
        comparison?.retire()
        comparison = nil
        state.discard()
        indexNavigation.retire()
        isClosed = true
        cancelLoad()
    }

    private func read(_ request: PinkhaResearchSourceStudyState.Request,
                      whileCurrent: @escaping @MainActor () -> Bool) {
        cancelLoad()
        guard !isClosed, state.isCurrent(request), let input = state.study?.input else { return }
        indexNavigation.retire()
        loadRequestID = request.id
        loadTask = Task {
            defer {
                if loadRequestID == request.id {
                    loadRequestID = nil
                    loadTask = nil
                }
            }
            do {
                try Task.checkCancellation()
                guard whileCurrent(), state.isCurrent(request) else { throw CancellationError() }
                try model.validateTopicDocumentsSnapshot(input)
                try await model.validateTopicDocumentsRead(input)
                try Task.checkCancellation()
                guard !isClosed, whileCurrent(), state.isCurrent(request) else { throw CancellationError() }
                let current = try model.topicDocumentsInput()
                _ = try state.complete(request, current: current)
            } catch {
                if state.isCurrent(request) {
                    validateSnapshot()
                    if error is PinkhaResearchTopicDocuments.Failure { invalidate(error) }
                }
                _ = state.fail(error, for: request)
            }
        }
    }

    private func cancelLoad() {
        loadRequestID = nil
        loadTask?.cancel()
        loadTask = nil
    }
}


/// The actual read/navigation boundary used by the Study comparison consumer.
/// Production wires only the existing Workspace methods. Controlled fixtures
/// supply reads and callbacks here without creating an Editor owner or provider.
@MainActor
struct PinkhaResearchSourceStudyComparisonBoundary {
    let isCurrent: @MainActor () -> Bool
    let validateSnapshot: @MainActor (PinkhaResearchSourceStudy.Input) throws -> Void
    let read: @MainActor (PinkhaResearchSourceStudy.Input) async throws -> Void
    let currentInput: @MainActor () throws -> PinkhaResearchSourceStudy.Input
    let restore: @MainActor (PinkhaResearchSourceStudy.Input) throws -> Void
    let open: @MainActor (PinkhaResearchSourceStudy.Input, TorahInspectorSelection) throws -> Void
    let invalidate: @MainActor (Error) -> Void
}

/// Retained by the original Study, including through the child's real dismissal.
/// Cancellation fences publication; it does not claim the provider read drained.
@MainActor
@Observable
final class PinkhaResearchSourceStudyComparisonSession: Identifiable {
    typealias State = PinkhaResearchSourceStudyComparisonState
    let id: UUID
    private(set) var state: State
    private let boundary: PinkhaResearchSourceStudyComparisonBoundary
    private var operation = UUID()
    private var task: Task<Void, Never>?

    init(study: PinkhaResearchSourceStudy,
         origin: PinkhaResearchSourceStudyState.ComparisonOrigin,
         boundary: PinkhaResearchSourceStudyComparisonBoundary) throws {
        id = origin.id
        state = try State(study: study, origin: origin)
        self.boundary = boundary
    }

    var isLive: Bool {
        !state.isRetired && boundary.isCurrent()
            && (try? boundary.validateSnapshot(state.study.input)) != nil
    }

    func positionText(hebrew: Bool) -> String {
        hebrew
            ? "קטע שמור \(state.origin.index + 1) מתוך \(state.study.savedCount)"
            : "Saved excerpt \(state.origin.index + 1) of \(state.study.savedCount)"
    }

    func partnerDetail(_ source: PinkhaCollectedSource, hebrew: Bool) -> String {
        if let excerpt = source.excerpt {
            return excerpt.versionTitle ?? (hebrew ? "שם המהדורה לא נשמר" : "Edition title not recorded")
        }
        return hebrew
            ? "קישור ללא טקסט שמור — ייטען באמצעות הקורא המקורי"
            : "Link without saved text — loaded by the original reader"
    }

    @discardableResult
    func select(partnerID: UUID) -> Task<Void, Never>? {
        guard !Task.isCancelled, checkAdmission(),
              let request = state.beginCompare(partnerID: partnerID) else { return nil }
        return perform(request)
    }

    @discardableResult
    func returnToExcerpt() -> Task<Void, Never>? {
        guard !Task.isCancelled, checkAdmission(),
              let request = state.beginReturn() else { return nil }
        return perform(request)
    }

    func recordReader(_ selection: TorahInspectorSelection, childID: UUID) {
        guard !Task.isCancelled, checkAdmission() else { return }
        _ = state.recordReader(selection, pairID: childID)
    }

    func hideChild(_ childID: UUID) { state.hide(childID) }

    @discardableResult
    func childDidDismiss(_ childID: UUID) -> Task<Void, Never>? {
        guard !Task.isCancelled, checkAdmission(),
              let request = state.didDismiss(childID) else { return nil }
        return perform(request)
    }

    func retire(error: Error? = nil) {
        cancelTask()
        state.retire(error: error)
    }

    private func checkAdmission() -> Bool {
        guard !state.isRetired else { return false }
        guard boundary.isCurrent() else { retire(); return false }
        do {
            try boundary.validateSnapshot(state.study.input)
            return true
        } catch {
            retire(error: error)
            boundary.invalidate(error)
            return false
        }
    }

    @discardableResult
    private func perform(_ request: State.Request) -> Task<Void, Never> {
        cancelTask()
        operation = request.id
        let input = state.study.input
        let pending = Task { @MainActor [weak self] in
            guard let self else { return }
            defer { if operation == request.id { task = nil } }
            do {
                try Task.checkCancellation()
                guard boundary.isCurrent(), state.isCurrent(request) else { throw CancellationError() }
                try boundary.validateSnapshot(input)
                try await boundary.read(input)
                try Task.checkCancellation()
                guard operation == request.id, boundary.isCurrent(), state.isCurrent(request) else {
                    throw CancellationError()
                }
                try boundary.validateSnapshot(input)
                let current = try boundary.currentInput()
                // No suspension between complete witness validation, the final
                // original parent/owner check and its actual restore/open callback.
                switch request.action {
                case .compare:
                    _ = try state.completeCompare(request, current: current)
                case .returnToOrigin:
                    if try state.completeReturn(request, current: current) {
                        try boundary.restore(current)
                    }
                case .openReader:
                    if let selection = try state.consumeReader(request, current: current) {
                        try boundary.open(current, selection)
                    }
                }
            } catch {
                guard operation == request.id else { return }
                guard boundary.isCurrent() else { retire(); return }
                if state.isRetired {
                    boundary.invalidate(error)
                    return
                }
                do { try boundary.validateSnapshot(input) }
                catch {
                    retire(error: error)
                    boundary.invalidate(error)
                    return
                }
                _ = state.fail(error, for: request)
                if state.isRetired { boundary.invalidate(error) }
            }
        }
        task = pending
        return pending
    }

    private func cancelTask() {
        operation = UUID()
        task?.cancel()
        task = nil
    }
}

struct PinkhaResearchSourceStudyView: View {
    let session: PinkhaResearchSourceStudySession
    let isCurrent: @MainActor () -> Bool
    let quotePreparationStage: PinkhaResearchSourceStudyQuoteAction.Stage?

    init(session: PinkhaResearchSourceStudySession,
         quotePreparationStage: PinkhaResearchSourceStudyQuoteAction.Stage? = nil,
         isCurrent: @escaping @MainActor () -> Bool) {
        self.session = session
        self.quotePreparationStage = quotePreparationStage
        self.isCurrent = isCurrent
    }
    @Environment(\.dismiss) private var dismiss
    @Environment(\.locale) private var locale

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }

    var body: some View {
        let questionController = session.questions
        let questionChildID = questionController?.handoff?.child?.id
        let documentController = session.documents
        let documentChildID = documentController?.handoff?.child?.id
        return ZStack {
            if let flow = documentController, flow.hasHandoff {
                documentHandoff(flow)
            } else if let flow = questionController, flow.hasHandoff {
                questionHandoff(flow)
            } else if let comparison = session.comparison {
                PinkhaResearchSourceStudyComparisonChooser(session: comparison,
                    repository: session.model.inspectorRepository,
                    closeStudy: { session.retire(); dismiss() })
                    .id(comparison.id)
            } else if let index = session.state.indexPresentation,
               session.isCurrent(index, whileCurrent: isCurrent) {
                captureIndex(index)
            } else if let presentation = session.state.presentation,
               session.isCurrent(presentation, whileCurrent: isCurrent) {
                PinkhaCollectedSourceReviewView(model: session.model, source: presentation.source,
                    presentation: .init(
                        controls: AnyView(controls(presentation)),
                        isCurrent: { session.isCurrent(presentation, whileCurrent: isCurrent) },
                        validate: { try await session.validate(presentation, whileCurrent: isCurrent) },
                        readerWillOpen: {
                            try session.consumeReader(presentation, selected: $0, whileCurrent: isCurrent)
                        },
                        retry: { session.refresh(presentation, whileCurrent: isCurrent) },
                        retire: { session.retire(presentationID: presentation.id) }))
                    .id(presentation.id)
            } else {
                NavigationStack {
                    List {
                        if session.state.isLoading {
                            ProgressView(tr("בודק את קבוצת המקורות…", "Checking the collected group…"))
                                .accessibilityIdentifier("pinkha-source-study-loading")
                        } else {
                            Section {
                                AnytypeText(session.state.error.map {
                                    PinkhaResearchErrorText.message($0, hebrew: he)
                                } ?? tr("הרצף אינו זמין. סגור ורענן את הלוח לפני פתיחה נוספת.",
                                        "This study is unavailable. Close it and refresh the board before reopening."),
                                    style: .bodyRegular)
                                if session.state.canRetry {
                                    Button(tr("ניסיון נוסף", "Try again")) {
                                        session.retry(whileCurrent: isCurrent)
                                    }
                                    .accessibilityIdentifier("pinkha-source-study-retry")
                                }
                            }
                        }
                    }
                    .listStyle(.insetGrouped)
                    .navigationTitle(tr("קריאת קטעים שמורים", "Read saved excerpts"))
                    .navigationBarTitleDisplayMode(.inline)
                    .toolbar {
                        ToolbarItem(placement: .cancellationAction) {
                            Button(tr("סגירה", "Close")) {
                                session.retire()
                                dismiss()
                            }
                        }
                    }
                }
            }
        }
        .presentationDetents([.medium, .large])
        .sheet(item: Binding(
            get: { questionController?.presentedChild },
            set: { value in
                if case nil = value, let questionChildID { questionController?.hideChild(questionChildID) }
            }), onDismiss: {
                if let questionChildID { _ = questionController?.childDidDismiss(questionChildID) }
            }) { child in
                PinkhaResearchSourceQuestionsView(model: session.model, source: child.source)
                    .id(child.id)
            }
        .sheet(item: Binding(
            get: { documentController?.presentedChild },
            set: { value in
                if case nil = value, let documentChildID { documentController?.hideChild(documentChildID) }
            }), onDismiss: {
                if let documentChildID { _ = documentController?.childDidDismiss(documentChildID) }
            }) { child in
                if let entry = documentController?.embeddedEntry, entry.id == child.id {
                    PinkhaResearchTopicDocumentsView(model: session.model, embeddedEntry: entry)
                        .id(child.id)
                }
            }
        .task { session.start(whileCurrent: isCurrent) }
        .onChange(of: session.model.sourceSnapshotID) { _, _ in session.validateSnapshot() }
        .onChange(of: Data(session.model.groupFilter.utf8)) { _, _ in session.validateSnapshot() }
        .onChange(of: session.model.isLoading) { _, _ in session.validateSnapshot() }
        .onChange(of: session.model.isSaving) { _, _ in session.validateSnapshot() }
        .onReceive(NotificationCenter.default.publisher(for: .torahInspectorRelatedDocumentsAccessDidChange)) {
            guard let sender = $0.object as? TorahInspectorRepository,
                  sender === session.model.inspectorRepository else { return }
            let error = ($0.userInfo?["reason"] as? String)
                .flatMap(TorahRelatedDocumentsAccessError.init(rawValue:)) ?? .invalidated
            session.invalidate(error)
        }
        .onAppear { session.parentDidAppear() }
        .onDisappear { session.parentDidDisappear() }
        .accessibilityIdentifier("pinkha-source-study")
    }


    private func documentHandoff(_ flow: PinkhaResearchSourceStudyDocumentsController) -> some View {
        NavigationStack {
            List {
                if let handoff = flow.handoff {
                    Section {
                        Text(handoff.origin.source.title(prefersHebrew: he))
                        Text(tr("בחזרה נבדוק את כל קבוצת המקורות ונשוב לאותה לכידה שמורה.",
                                "On return, the complete source group is checked before restoring this saved capture."))
                            .foregroundStyle(.secondary)
                    }
                    if handoff.isLoading {
                        ProgressView(handoff.child == nil
                            ? tr("בודק את המקור לפני פתיחת המסמכים…", "Checking the source before opening documents…")
                            : tr("בודק מחדש את המקור לפני החזרה…", "Checking the source before returning…"))
                    } else if let error = handoff.error {
                        Text(PinkhaResearchErrorText.message(error, hebrew: he))
                    } else if handoff.hasActuallyDismissed {
                        Text(tr("ממתין לחזרת תצוגת הלימוד.", "Waiting for the study view to return."))
                    } else if handoff.child != nil {
                        Text(tr("מסמכי הקבוצה פתוחים. פתיחת מסמך תסיים את סבב הלימוד הזה.",
                                "Group documents are open. Opening a document will end this study."))
                    }
                    if flow.canRetryReturn {
                        Button(tr("בדיקה וחזרה למקור", "Check and return to the source")) {
                            _ = flow.retryReturn()
                        }
                        .accessibilityIdentifier("pinkha-source-study-document-return")
                    }
                }
            }
            .listStyle(.insetGrouped)
            .navigationTitle(tr("מסמכים הקשורים למקור", "Documents related to this source"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(tr("סגירת הלימוד", "Close study"), action: flow.closeStudyAction {
                        session.retire()
                        dismiss()
                    })
                }
            }
        }
        .accessibilityIdentifier("pinkha-source-study-document-handoff")
    }

    private func questionHandoff(_ flow: PinkhaResearchSourceStudyQuestionsController) -> some View {
        NavigationStack {
            List {
                if let handoff = flow.handoff {
                    Section {
                        Text(handoff.origin.source.title(prefersHebrew: he))
                        Text(tr("החזרה תשמור את המקום בקבוצת המקורות לאחר בדיקה עדכנית.",
                                "Returning will keep your place after checking the current source group."))
                            .foregroundStyle(.secondary)
                    }
                    if handoff.isLoading {
                        ProgressView(handoff.child == nil
                            ? tr("בודק את המקור לפני פתיחת הקושיות…", "Checking the source before opening its questions…")
                            : tr("בודק מחדש את המקור לפני החזרה…", "Checking the source before returning…"))
                    } else if let error = handoff.error {
                        Text(PinkhaResearchErrorText.message(error, hebrew: he))
                    } else if handoff.hasActuallyDismissed {
                        Text(tr("ממתין לחזרת תצוגת הלימוד.", "Waiting for the study view to return."))
                    } else if handoff.child != nil {
                        Text(tr("הקושיות פתוחות בתצוגה המקורית.", "Questions are open in the original view."))
                    }
                    if flow.canRetryReturn {
                        Button(tr("בדיקה וחזרה למקור", "Check and return to the source")) {
                            _ = flow.retryReturn()
                        }
                        .accessibilityIdentifier("pinkha-source-study-question-return")
                    }
                }
            }
            .listStyle(.insetGrouped)
            .navigationTitle(tr("קושיות המקור", "Questions for this source"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(tr("סגירת הלימוד", "Close study")) { session.retire(); dismiss() }
                }
            }
        }
        .accessibilityIdentifier("pinkha-source-study-question-handoff")
    }

    private func captureIndex(_ index: PinkhaResearchSourceStudyState.IndexPresentation) -> some View {
        let navigation = session.indexNavigation
        let query = navigation.query
        let returnAction = session.indexAction(.returnToOrigin, from: index, whileCurrent: isCurrent)
        let closeAction = session.indexAction(.close, from: index, whileCurrent: isCurrent) { dismiss() }
        return NavigationStack {
            ScrollViewReader { proxy in
                List {
                    if let study = session.state.study {
                        let sources = navigation.sources
                        let focusAction = session.indexAction(.focusMatches, from: index, whileCurrent: isCurrent)
                        let clearAction = session.indexAction(.clearQuery, from: index, whileCurrent: isCurrent)
                        let allAction = session.indexAction(.includeAll, from: index, whileCurrent: isCurrent)
                        Section {
                            Text(tr("\(study.savedCount) קטעים שמורים מתוך \(study.totalCount) מקורות. בחירה תבדוק מחדש את הקבוצה ואת הרשאת הקריאה.",
                                    "\(study.savedCount) saved excerpts among \(study.totalCount) sources. Selecting one checks the group and read access again."))
                                .foregroundStyle(Color.Text.secondary)
                            if let focusedQuery = study.focusedQuery {
                                Text(tr("הלימוד ממוקד ב־\(study.navigationCount) קטעים עבור: \(focusedQuery)",
                                        "Studying \(study.navigationCount) matching captures for: \(focusedQuery)"))
                                    .accessibilityIdentifier("pinkha-source-study-index-active-focus")
                                Button(tr("חזרה לכל הקטעים השמורים", "Return to all saved captures")) {
                                    _ = allAction?.invoke()
                                }
                                .disabled(allAction == nil)
                                .accessibilityIdentifier("pinkha-source-study-index-include-all")
                            }
                        }
                        if query.contains(where: { !$0.isWhitespace }) {
                            Section {
                                Text(tr("\(sources.count) מתוך \(study.totalCount) מקורות",
                                        "\(sources.count) of \(study.totalCount) sources"))
                                    .accessibilityIdentifier("pinkha-source-study-search-count")
                                Text(tr("\(navigation.matchingSavedIDs.count) התאמות כוללות טקסט שמור",
                                        "\(navigation.matchingSavedIDs.count) matches contain saved text"))
                                    .accessibilityIdentifier("pinkha-source-study-matching-saved-count")
                                Button(tr("לימוד הקטעים התואמים", "Study these matching captures")) {
                                    _ = focusAction?.invoke()
                                }
                                .disabled(focusAction == nil)
                                .accessibilityIdentifier("pinkha-source-study-focus-matches")
                                Button(tr("ניקוי החיפוש", "Clear search")) { _ = clearAction?.invoke() }
                                    .accessibilityIdentifier("pinkha-source-study-search-clear")
                                if !sources.isEmpty && navigation.matchingSavedIDs.isEmpty {
                                    Text(tr("התוצאות הן קישורים ללא טקסט שמור; אין קטע שמור שאפשר ללמוד מתוך חיפוש זה.",
                                            "These matches are links without saved text; this search has no saved capture to study."))
                                        .accessibilityIdentifier("pinkha-source-study-matches-link-only")
                                }
                            } footer: {
                                VStack(alignment: .leading, spacing: 4) {
                                    Text(tr("החיפוש כולל את שמות המקורות, המהדורות והטקסט שנשמר בקבוצה.",
                                            "Search includes source names, editions and text saved in this group."))
                                    if !navigation.matchingSavedIDs.isEmpty
                                        && !navigation.matchingSavedIDs.contains(index.originSourceID) {
                                        Text(tr("לימוד ההתאמות יתחיל בקטע השמור הראשון שתואם לחיפוש.",
                                                "Studying these matches starts at the first matching saved capture."))
                                    }
                                }
                            }
                        }
                        Section {
                            if sources.isEmpty {
                                Text(tr("לא נמצאו מקורות התואמים לחיפוש.",
                                        "No sources match this search."))
                                    .foregroundStyle(Color.Text.secondary)
                                    .accessibilityIdentifier("pinkha-source-study-search-empty")
                            } else {
                                ForEach(sources) { source in
                                    let position = study.savedIndex(for: source.id)
                                    let selectAction = session.indexAction(.select(source.id), from: index,
                                                                          whileCurrent: isCurrent)
                                    Button { _ = selectAction?.invoke() } label: {
                                        indexRow(source, savedIndex: position,
                                                 isOrigin: source.id == index.originSourceID)
                                    }
                                    .disabled(position == nil || selectAction == nil)
                                    .accessibilityIdentifier(position == nil
                                        ? "pinkha-source-study-link-only-\(source.id.uuidString)"
                                        : "pinkha-source-study-select-\(source.id.uuidString)")
                                }
                            }
                        } header: {
                            Text(tr("המקורות לפי סדר האיסוף", "Sources in collected order"))
                        }
                    }
                }
                .listStyle(.insetGrouped)
                .searchable(text: Binding(get: { navigation.query },
                    set: { session.updateIndexQuery($0, from: index, whileCurrent: isCurrent) }),
                    placement: .navigationBarDrawer(displayMode: .always),
                    prompt: tr("שם מקור, מהדורה או טקסט שמור", "Source, edition or saved text"))
                .onAppear {
                    if session.state.isCurrent(indexID: index.id) {
                        proxy.scrollTo(index.originSourceID, anchor: .center)
                    }
                }
            }
            .navigationTitle(tr("בחירת קטע שמור", "Choose a saved excerpt"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(tr("חזרה לקטע", "Return to excerpt")) { _ = returnAction?.invoke() }
                        .accessibilityIdentifier("pinkha-source-study-index-return")
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button(tr("סגירה", "Close")) { _ = closeAction?.invoke() }
                }
            }
        }
        .accessibilityIdentifier("pinkha-source-study-index")
    }

    private func indexRow(_ source: PinkhaCollectedSource, savedIndex: Int?, isOrigin: Bool) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack(alignment: .firstTextBaseline) {
                AnytypeText(source.title(prefersHebrew: he), style: .bodyRegular)
                    .fixedSize(horizontal: false, vertical: true)
                if isOrigin {
                    Image(systemName: "bookmark.fill")
                        .accessibilityLabel(tr("הקטע הנוכחי", "Current excerpt"))
                }
            }
            if let savedIndex {
                Text(tr("קטע שמור \(savedIndex + 1)", "Saved excerpt \(savedIndex + 1)"))
                    .font(.caption)
                Text(source.excerpt?.versionTitle
                    ?? tr("שם המהדורה לא נשמר", "Edition title not recorded"))
                    .font(.caption)
            } else {
                Text(tr("קישור ללא טקסט שמור — זמין ברשימת המקורות",
                        "Link without saved text — available in the source list"))
                    .font(.caption)
            }
            Text(source.collectedAt,
                 format: Date.FormatStyle(date: .abbreviated, time: .shortened).locale(locale))
                .font(.caption)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .accessibilityElement(children: .combine)
    }

    private func controls(_ presentation: PinkhaResearchSourceStudyState.Presentation) -> some View {
        let questionAction = session.questionAction(from: presentation, whileCurrent: isCurrent)
        let documentAction = session.documentAction(from: presentation, whileCurrent: isCurrent)
        let currentQuoteAction = quotePreparationStage.flatMap {
            session.quotePreparationAction(.currentCapture, from: presentation, whileCurrent: isCurrent, stage: $0)
        }
        let focusedQuoteAction = quotePreparationStage.flatMap {
            session.quotePreparationAction(.focusedCaptures, from: presentation, whileCurrent: isCurrent, stage: $0)
        }
        return Section {
            Text(tr("קטע שמור \(presentation.index + 1) מתוך \(presentation.savedCount)",
                    "Saved excerpt \(presentation.index + 1) of \(presentation.savedCount)"))
                .accessibilityIdentifier("pinkha-source-study-position")
            if let query = presentation.focusedQuery {
                if let position = presentation.navigationIndex {
                    Text(tr("התאמה \(position + 1) מתוך \(presentation.navigationCount) — \(query)",
                            "Match \(position + 1) of \(presentation.navigationCount) — \(query)"))
                        .accessibilityIdentifier("pinkha-source-study-focused-position")
                } else {
                    Text(tr("הקטע הנוכחי אינו בקבוצת הלימוד הממוקדת. בחר התאמה או חזור לכל הקטעים.",
                            "This capture is outside the focused study. Choose a match or return to all captures."))
                        .accessibilityIdentifier("pinkha-source-study-outside-focus")
                }
                Button(tr("חזרה לכל הקטעים השמורים", "Return to all saved captures")) {
                    session.includeAllSavedSources(from: presentation, whileCurrent: isCurrent)
                }
                .accessibilityIdentifier("pinkha-source-study-include-all")
            }
            Button(tr("בחירת קטע מהקבוצה", "Choose an excerpt from the group"), systemImage: "list.bullet") {
                session.showIndex(from: presentation, whileCurrent: isCurrent)
            }
            .accessibilityIdentifier("pinkha-source-study-show-index")
            Button(tr("השוואה עם לכידה נוספת", "Compare with another capture"), systemImage: "rectangle.split.2x1") {
                session.showComparison(from: presentation, whileCurrent: isCurrent)
            }
            .accessibilityIdentifier("pinkha-source-study-show-comparison")
            Button(tr("קושיות המקור", "Questions for this source"), systemImage: "questionmark.bubble") {
                _ = questionAction?.invoke()
            }
            .disabled(questionAction == nil)
            .accessibilityIdentifier("pinkha-source-study-show-questions")
            Button(tr("מסמכים הקשורים למקור", "Documents related to this source"), systemImage: "doc.on.doc") {
                _ = documentAction?.invoke()
            }
            .disabled(documentAction == nil)
            .accessibilityIdentifier("pinkha-source-study-show-documents")
            if quotePreparationStage != nil {
                Button(tr("הכנת הקטע הנוכחי לציטוט", "Prepare this capture for quotation"),
                       systemImage: "text.badge.checkmark") {
                    if currentQuoteAction?.invoke() == true { dismiss() }
                }
                .disabled(currentQuoteAction == nil)
                .accessibilityIdentifier("pinkha-source-study-prepare-current-quote")
                if presentation.focusedQuery != nil {
                    Button(tr("הכנת \(presentation.navigationCount) ההתאמות לציטוט",
                              "Prepare \(presentation.navigationCount) matching captures")) {
                        if focusedQuoteAction?.invoke() == true { dismiss() }
                    }
                    .disabled(focusedQuoteAction == nil)
                    .accessibilityIdentifier("pinkha-source-study-prepare-focused-quotes")
                }
                Text(tr("סגירת הלימוד תחזיר להכנת הציטוטים. קטעים שאינם כשירים יסומנו; כל הכנסה למסמך תדרוש פעולה נפרדת.",
                        "Closing Study returns to quotation preparation. Unavailable captures are identified; each insertion needs a separate action."))
                    .font(.caption).foregroundStyle(Color.Text.secondary)
            }
            HStack {
                Button(tr("הקודם", "Previous"), systemImage: "chevron.backward") {
                    session.move(.previous, from: presentation, whileCurrent: isCurrent)
                }
                .disabled(!presentation.canMovePrevious)
                .accessibilityIdentifier("pinkha-source-study-previous")
                Spacer()
                Button(tr("הבא", "Next"), systemImage: "chevron.forward") {
                    session.move(.next, from: presentation, whileCurrent: isCurrent)
                }
                .disabled(!presentation.canMoveNext)
                .accessibilityIdentifier("pinkha-source-study-next")
            }
            .buttonStyle(.borderless)
        } header: {
            Text(tr("קריאת הקטעים השמורים בקבוצה", "Read saved excerpts in this group"))
        } footer: {
            Text(tr("\(presentation.savedCount) קטעים שמורים מתוך \(presentation.totalCount) מקורות בקבוצה. \(presentation.linkOnlyCount) קישורים ללא טקסט שמור נפתחים מרשימת המקורות.",
                    "\(presentation.savedCount) saved excerpts among \(presentation.totalCount) collected sources. \(presentation.linkOnlyCount) links without saved text can be opened from the source list."))
        }
    }
}


/// The chooser remains in the Study sheet; only the unchanged renderer is a
/// child sheet. Its matching onDismiss, not a nil binding, resumes the origin.
private struct PinkhaResearchSourceStudyComparisonChooser: View {
    let session: PinkhaResearchSourceStudyComparisonSession
    let repository: TorahInspectorRepository
    let closeStudy: @MainActor () -> Void
    @Environment(\.locale) private var locale
    @State private var query = ""
    @State private var displayedChildID: UUID?

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }

    var body: some View {
        NavigationStack {
            List {
                Section {
                    if let origin = session.state.originSource {
                        AnytypeText(origin.title(prefersHebrew: he), style: .bodyRegular)
                        Text(session.positionText(hebrew: he))
                            .accessibilityIdentifier("pinkha-source-study-comparison-origin")
                    }
                    Text(tr("בחר לכידה נוספת מהקבוצה. סגירת ההשוואה תבדוק שוב את הקבוצה ואת הרשאת הקריאה ותחזיר לאותו קטע.",
                            "Choose another capture from this group. Closing comparison checks the group and read access again, then returns to this excerpt."))
                        .foregroundStyle(Color.Text.secondary)
                }
                if let error = session.state.error {
                    Section {
                        AnytypeText(PinkhaResearchErrorText.message(error, hebrew: he), style: .bodyRegular)
                            .accessibilityIdentifier("pinkha-source-study-comparison-error")
                        Text(tr("הקטע הישן לא ייפתח מחדש. אפשר לחזור אליו לאחר בדיקה חדשה או לסגור את הלימוד.",
                                "The old card will not reopen. Return through a new check or close this study."))
                            .foregroundStyle(Color.Text.secondary)
                    }
                }
                if session.state.isLoading {
                    ProgressView(tr("מאמת את קבוצת המקורות…", "Checking the collected group…"))
                        .accessibilityIdentifier("pinkha-source-study-comparison-loading")
                }
                let candidates = session.state.candidates(matching: query)
                Section {
                    Text(tr("\(candidates.count) מתוך \(session.state.study.totalCount - 1) לכידות נוספות",
                            "\(candidates.count) of \(session.state.study.totalCount - 1) other captures"))
                        .accessibilityIdentifier("pinkha-source-study-comparison-count")
                    if !query.isEmpty {
                        Button(tr("ניקוי החיפוש", "Clear search")) { query = "" }
                    }
                    if candidates.isEmpty {
                        Text(session.state.study.totalCount == 1
                            ? tr("אין בקבוצה לכידה נוספת להשוואה.", "This group has no other capture to compare.")
                            : tr("לא נמצאו לכידות המתאימות לחיפוש.", "No captures match this search."))
                            .foregroundStyle(Color.Text.secondary)
                            .accessibilityIdentifier("pinkha-source-study-comparison-empty")
                    }
                    ForEach(candidates) { source in
                        Button {
                            session.select(partnerID: source.id)
                        } label: {
                            VStack(alignment: .leading, spacing: 6) {
                                AnytypeText(source.title(prefersHebrew: he), style: .bodyRegular)
                                    .fixedSize(horizontal: false, vertical: true)
                                Text(session.partnerDetail(source, hebrew: he)).font(.caption)
                                Text(source.collectedAt,
                                     format: Date.FormatStyle(date: .abbreviated, time: .shortened).locale(locale))
                                    .font(.caption)
                            }
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .accessibilityElement(children: .combine)
                        }
                        .disabled(!session.isLive || !session.state.canChoose)
                        .accessibilityIdentifier("pinkha-source-study-compare-\(source.id.uuidString)")
                    }
                } header: {
                    Text(tr("לכידות נוספות לפי סדר האיסוף", "Other captures in collected order"))
                } footer: {
                    Text(tr("החיפוש משנה רק את הרשימה. גם הלכידות המוסתרות והקישורים ללא טקסט משתתפים באימות הקבוצה המלאה. ההשוואה אינה משנה את המקורות השמורים.",
                            "Search changes only this list. Hidden captures and links without text still participate in full-group validation. Comparison does not change saved sources."))
                }
            }
            .listStyle(.insetGrouped)
            .searchable(text: $query, placement: .navigationBarDrawer(displayMode: .always),
                        prompt: tr("שם מקור, מהדורה או טקסט שמור", "Source, edition or saved text"))
            .navigationTitle(tr("השוואה מתוך הלימוד", "Compare from study"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(tr("חזרה לקטע", "Return to excerpt")) { session.returnToExcerpt() }
                        .disabled(!session.isLive || !session.state.canReturn)
                        .accessibilityIdentifier("pinkha-source-study-comparison-return")
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button(tr("סגירה", "Close"), action: closeStudy)
                        .accessibilityIdentifier("pinkha-source-study-comparison-close")
                }
            }
        }
        .sheet(item: Binding(
            get: { session.state.presentedPair },
            set: { newValue in
                if newValue == nil, let pair = session.state.pair { session.hideChild(pair.id) }
            }), onDismiss: {
                guard let childID = displayedChildID else { return }
                displayedChildID = nil
                session.childDidDismiss(childID)
            }) { pair in
                PinkhaSourceComparisonView(sources: pair.sources, repository: repository,
                    openSource: { session.recordReader($0, childID: pair.id) })
                    .id(pair.id)
                    .onAppear { displayedChildID = pair.id }
            }
        .accessibilityIdentifier("pinkha-source-study-comparison-chooser")
    }
}


/// Production boundary for the question handoff. It delegates exclusively to
/// the existing Study/Workspace. Tests control this actual consumer's reads and
/// callbacks without manufacturing a native owner or replacing its suppliers.
@MainActor
struct PinkhaResearchSourceStudyQuestionsBoundary {
    let validateCard: @MainActor (PinkhaResearchSourceStudy,
        PinkhaResearchSourceStudyState.Presentation) throws -> Void
    let retireCard: @MainActor (UUID, UUID) -> Bool
    let validateSnapshot: @MainActor (PinkhaResearchSourceStudy.Input) throws -> Void
    let read: @MainActor (PinkhaResearchSourceStudy.Input) async throws -> Void
    let currentInput: @MainActor () throws -> PinkhaResearchSourceStudy.Input
    let validateQuestionsSource: @MainActor (PinkhaCollectedSource) throws -> Void
    let restore: @MainActor (PinkhaResearchSourceStudyQuestionHandoff.Origin,
        PinkhaResearchSourceStudy.Input) throws -> Void
    let restorationFailed: @MainActor (Error) -> Void
}

/// This exact object is captured by the real Button. Its visit and card belong
/// to the rendered presentation, not to whichever card exists when invoked.
@MainActor
final class PinkhaResearchSourceStudyQuestionAction {
    fileprivate weak var controller: PinkhaResearchSourceStudyQuestionsController?
    fileprivate let visit: UUID
    fileprivate let study: PinkhaResearchSourceStudy
    fileprivate let presentation: PinkhaResearchSourceStudyState.Presentation
    fileprivate let parentIsCurrent: @MainActor () -> Bool

    fileprivate init(controller: PinkhaResearchSourceStudyQuestionsController, visit: UUID,
                     study: PinkhaResearchSourceStudy,
                     presentation: PinkhaResearchSourceStudyState.Presentation,
                     parentIsCurrent: @escaping @MainActor () -> Bool) {
        self.controller = controller
        self.visit = visit
        self.study = study
        self.presentation = presentation
        self.parentIsCurrent = parentIsCurrent
    }

    @discardableResult
    func invoke() -> Task<Void, Never>? { controller?.begin(self) }
}

@MainActor
@Observable
final class PinkhaResearchSourceStudyQuestionsController: Identifiable {
    typealias State = PinkhaResearchSourceStudyQuestionHandoff
    let id = UUID()
    private(set) var handoff: State?
    private(set) var parentIsVisible = false
    private(set) var isRetired = false
    private let boundary: PinkhaResearchSourceStudyQuestionsBoundary
    private var visit = UUID()
    private var operation = UUID()
    private var parentIsCurrent: (@MainActor () -> Bool)?
    private var task: Task<Void, Never>?

    init(boundary: PinkhaResearchSourceStudyQuestionsBoundary) { self.boundary = boundary }

    var hasHandoff: Bool { handoff != nil && !isRetired }
    var presentedChild: State.Child? {
        guard !isRetired, parentIsCurrent?() == true else { return nil }
        return handoff?.presentedChild
    }
    var canRetryReturn: Bool {
        !isRetired && parentIsVisible && parentIsCurrent?() == true
            && handoff?.canRetryReturn == true
    }

    func action(study: PinkhaResearchSourceStudy,
                presentation: PinkhaResearchSourceStudyState.Presentation,
                parentIsCurrent: @escaping @MainActor () -> Bool) -> PinkhaResearchSourceStudyQuestionAction {
        .init(controller: self, visit: visit, study: study,
              presentation: presentation, parentIsCurrent: parentIsCurrent)
    }

    @discardableResult
    func parentDidAppear() -> Task<Void, Never>? {
        guard !isRetired else { return nil }
        parentIsVisible = true
        handoff?.parentDidAppear()
        return beginReturnIfReady(explicitRetry: false)
    }

    /// Only a known child lifetime may cover the parent without closing Study.
    /// The original outer sheet's close/replacement still calls retire().
    @discardableResult
    func parentDidDisappear() -> Bool {
        let retainedChild = !isRetired && handoff?.holdsChildLifetime == true
        parentIsVisible = false
        visit = UUID()
        cancelTask()
        handoff?.parentDidDisappear()
        if !retainedChild { retire() }
        return retainedChild
    }

    @discardableResult
    fileprivate func begin(_ action: PinkhaResearchSourceStudyQuestionAction) -> Task<Void, Never>? {
        guard !Task.isCancelled, !isRetired, parentIsVisible, handoff == nil,
              action.controller === self, action.visit == visit, action.parentIsCurrent() else { return nil }
        do {
            try boundary.validateCard(action.study, action.presentation)
            var next = try State(study: action.study, presentation: action.presentation, parentIsVisible: true)
            // No suspension between rendered-card validation and its retirement.
            guard action.parentIsCurrent(),
                  boundary.retireCard(action.presentation.id, action.presentation.source.id) else { return nil }
            handoff = next
            parentIsCurrent = action.parentIsCurrent
            guard let request = next.beginEntry() else { return nil }
            handoff = next
            return perform(request)
        } catch {
            // A refused pre-admission action cannot replace or retire a new card.
            return nil
        }
    }

    func hideChild(_ childID: UUID) { handoff?.hide(childID) }

    @discardableResult
    func childDidDismiss(_ childID: UUID) -> Task<Void, Never>? {
        guard !isRetired, parentIsCurrent?() == true else { retire(); return nil }
        guard handoff?.didDismiss(childID) == true else { return nil }
        return beginReturnIfReady(explicitRetry: false)
    }

    @discardableResult
    func retryReturn() -> Task<Void, Never>? {
        guard !Task.isCancelled, canRetryReturn else { return nil }
        return beginReturnIfReady(explicitRetry: true)
    }

    func retire(error: Error? = nil) {
        cancelTask()
        visit = UUID()
        parentIsVisible = false
        isRetired = true
        handoff?.retire(error: error)
        parentIsCurrent = nil
    }

    private func beginReturnIfReady(explicitRetry: Bool) -> Task<Void, Never>? {
        guard !Task.isCancelled, !isRetired, parentIsVisible,
              parentIsCurrent?() == true,
              let request = handoff?.beginReturn(explicitRetry: explicitRetry) else { return nil }
        return perform(request)
    }

    private func admits(_ request: State.Request) -> Bool {
        !isRetired && parentIsVisible && parentIsCurrent?() == true
            && operation == request.id && handoff?.isCurrent(request) == true
    }

    @discardableResult
    private func perform(_ request: State.Request) -> Task<Void, Never> {
        cancelTask()
        operation = request.id
        let pending = Task { @MainActor [weak self] in
            guard let self else { return }
            defer { if operation == request.id { task = nil } }
            do {
                try Task.checkCancellation()
                guard admits(request), let origin = handoff?.origin else { throw CancellationError() }
                let input: PinkhaResearchSourceStudy.Input
                switch request.action {
                case .enterQuestions:
                    input = origin.study.input
                    try boundary.validateSnapshot(input)
                case .returnToSource:
                    input = try boundary.currentInput()
                    _ = try origin.replacementStudy(current: input)
                    try boundary.validateSnapshot(input)
                }
                try await boundary.read(input)
                try Task.checkCancellation()
                guard admits(request) else { throw CancellationError() }
                try boundary.validateSnapshot(input)
                let current = try boundary.currentInput()
                guard current == input else { throw PinkhaResearchError.missingItem }
                switch request.action {
                case .enterQuestions:
                    try boundary.validateQuestionsSource(origin.source)
                    guard admits(request) else { throw CancellationError() }
                    _ = try handoff?.completeEntry(request, current: current)
                case .returnToSource:
                    guard let consumed = try handoff?.completeReturn(request, current: current) else {
                        throw CancellationError()
                    }
                    // No await after consuming the handoff. A failure in this
                    // original local restore callback must never replay it.
                    guard !isRetired, parentIsVisible, parentIsCurrent?() == true,
                          operation == request.id else { throw CancellationError() }
                    try boundary.restore(consumed, current)
                    handoff = nil
                    parentIsCurrent = nil
                }
            } catch {
                guard operation == request.id else { return }
                guard !isRetired, parentIsCurrent?() == true else { retire(); return }
                if handoff?.isConsumed == true {
                    retire(error: error)
                    boundary.restorationFailed(error)
                } else {
                    _ = handoff?.fail(request, error: error)
                }
            }
        }
        task = pending
        return pending
    }

    private func cancelTask() {
        operation = UUID()
        task?.cancel()
        task = nil
    }
}


/// The document child uses the same original Workspace reads as Study and the
/// unchanged TopicDocuments View. This boundary contains no alternate provider.
@MainActor
struct PinkhaResearchSourceStudyDocumentsBoundary {
    let validateCard: @MainActor (PinkhaResearchSourceStudy, PinkhaResearchSourceStudyState.Presentation) throws -> Void
    let retireCard: @MainActor (UUID, UUID) -> Bool
    let validateSnapshot: @MainActor (PinkhaResearchSourceStudy.Input) throws -> Void
    let read: @MainActor (PinkhaResearchSourceStudy.Input) async throws -> Void
    let currentInput: @MainActor () throws -> PinkhaResearchSourceStudy.Input
    let restore: @MainActor (PinkhaResearchSourceStudyDocumentHandoff.Origin,
        PinkhaResearchSourceStudy.Input) throws -> Void
    let restorationFailed: @MainActor (Error) -> Void
    let retireParentForNativeOpen: @MainActor () -> Void
}

/// Created while rendering the real saved-capture Button. It cannot sample a
/// later visit or presentation when a retained callback eventually runs.
@MainActor
final class PinkhaResearchSourceStudyDocumentAction {
    fileprivate weak var controller: PinkhaResearchSourceStudyDocumentsController?
    fileprivate let visit: UUID
    fileprivate let study: PinkhaResearchSourceStudy
    fileprivate let presentation: PinkhaResearchSourceStudyState.Presentation
    fileprivate let parentIsCurrent: @MainActor () -> Bool

    fileprivate init(controller: PinkhaResearchSourceStudyDocumentsController, visit: UUID,
                     study: PinkhaResearchSourceStudy,
                     presentation: PinkhaResearchSourceStudyState.Presentation,
                     parentIsCurrent: @escaping @MainActor () -> Bool) {
        self.controller = controller
        self.visit = visit
        self.study = study
        self.presentation = presentation
        self.parentIsCurrent = parentIsCurrent
    }

    @discardableResult
    func invoke() -> Task<Void, Never>? { controller?.begin(self) }
}

@MainActor
@Observable
final class PinkhaResearchSourceStudyDocumentsController: Identifiable {
    typealias State = PinkhaResearchSourceStudyDocumentHandoff
    let id = UUID()
    private(set) var handoff: State?
    private(set) var embeddedEntry: PinkhaResearchTopicDocumentsStudyEntry?
    private(set) var parentIsVisible = false
    private(set) var isRetired = false
    private let boundary: PinkhaResearchSourceStudyDocumentsBoundary
    private var visit = UUID()
    private var operation = UUID()
    private var parentIsCurrent: (@MainActor () -> Bool)?
    private var task: Task<Void, Never>?

    init(boundary: PinkhaResearchSourceStudyDocumentsBoundary) { self.boundary = boundary }

    var hasHandoff: Bool { handoff != nil && !isRetired }
    var presentedChild: State.Child? {
        guard !isRetired, parentIsCurrent?() == true else { return nil }
        return handoff?.presentedChild
    }
    var canRetryReturn: Bool {
        !isRetired && parentIsCurrent?() == true && handoff?.canRetryReturn == true
    }

    func action(study: PinkhaResearchSourceStudy,
                presentation: PinkhaResearchSourceStudyState.Presentation,
                parentIsCurrent: @escaping @MainActor () -> Bool) -> PinkhaResearchSourceStudyDocumentAction {
        PinkhaResearchSourceStudyDocumentAction(controller: self, visit: visit, study: study,
            presentation: presentation, parentIsCurrent: parentIsCurrent)
    }

    @discardableResult
    func parentDidAppear() -> Task<Void, Never>? {
        guard !isRetired else { return nil }
        parentIsVisible = true
        handoff?.parentDidAppear()
        return beginReturnIfReady()
    }

    /// Parent visibility is independent of the sheet binding and onDismiss.
    /// An admitted child survives its own covering of Study, not a new visit.
    @discardableResult
    func parentDidDisappear() -> Bool {
        let retainedChild = !isRetired && handoff?.holdsChildLifetime == true
        parentIsVisible = false
        visit = UUID()
        cancelTask()
        handoff?.parentDidDisappear()
        if !retainedChild { retire() }
        return retainedChild
    }

    fileprivate func begin(_ action: PinkhaResearchSourceStudyDocumentAction) -> Task<Void, Never>? {
        guard !Task.isCancelled, !isRetired, parentIsVisible, handoff == nil,
              action.controller === self, action.visit == visit, action.parentIsCurrent() else { return nil }
        do {
            try boundary.validateCard(action.study, action.presentation)
            var next = try State(study: action.study, presentation: action.presentation, parentIsVisible: true)
            guard action.parentIsCurrent(),
                  boundary.retireCard(action.presentation.id, action.presentation.source.id) else { return nil }
            // Retire the actual card before the first await.
            parentIsCurrent = action.parentIsCurrent
            guard let request = next.beginEntry() else { return nil }
            handoff = next
            return perform(request)
        } catch {
            // A rejected old action has no ownership of the replacement card.
            return nil
        }
    }

    func hideChild(_ id: UUID) { handoff?.hide(id) }

    @discardableResult
    func childDidDismiss(_ id: UUID) -> Task<Void, Never>? {
        guard !isRetired, parentIsCurrent?() == true else { retire(); return nil }
        guard handoff?.didDismiss(id) == true else { return nil }
        return beginReturnIfReady()
    }

    @discardableResult
    func retryReturn() -> Task<Void, Never>? { beginReturnIfReady(explicitRetry: true) }

    /// Captured by the handoff screen's real Close button. An old handoff cannot
    /// close a restored card, a replacement controller or a replacement Study.
    func closeStudyAction(perform: @escaping @MainActor () -> Void) -> @MainActor () -> Void {
        let renderedOriginID = handoff?.origin.id
        let renderedVisit = visit
        return { [weak self] in
            guard let self, let renderedOriginID, !isRetired,
                  visit == renderedVisit, handoff?.origin.id == renderedOriginID,
                  parentIsCurrent?() == true else { return }
            retire()
            perform()
        }
    }

    func retire(error: Error? = nil) {
        cancelTask()
        visit = UUID()
        parentIsVisible = false
        isRetired = true
        handoff?.retire(error: error)
        embeddedEntry = nil
        parentIsCurrent = nil
    }

    private func childIsCurrent(_ id: UUID) -> Bool {
        !isRetired && parentIsCurrent?() == true && handoff?.isCurrent(childID: id) == true
    }

    /// The View calls this only after its original complete target read. This
    /// consumes the Study route before the unchanged Coordinator gets control.
    private func consumeNativeOpen(childID: UUID, input: PinkhaResearchSourceStudy.Input) throws {
        guard childIsCurrent(childID) else { throw CancellationError() }
        try boundary.validateSnapshot(input)
        guard try handoff?.consumeNativeOpen(childID: childID, current: input) == true else {
            throw CancellationError()
        }
        boundary.retireParentForNativeOpen()
    }

    private func makeEntry(_ child: State.Child) -> PinkhaResearchTopicDocumentsStudyEntry {
        PinkhaResearchTopicDocumentsStudyEntry(id: child.id, input: child.input, sourceID: child.source.id,
            whileOwned: { [weak self] in self?.childIsCurrent(child.id) == true },
            validateOriginal: { [weak self] input in
                guard let self, childIsCurrent(child.id) else { throw CancellationError() }
                try boundary.validateSnapshot(input)
            },
            requestClose: { [weak self] id in self?.hideChild(id) },
            beforeNativeOpen: { [weak self] id, input in
                guard let self else { throw CancellationError() }
                try consumeNativeOpen(childID: id, input: input)
            })
    }

    private func beginReturnIfReady(explicitRetry: Bool = false) -> Task<Void, Never>? {
        guard !Task.isCancelled, !isRetired, parentIsVisible, parentIsCurrent?() == true,
              let request = handoff?.beginReturn(explicitRetry: explicitRetry) else { return nil }
        return perform(request)
    }

    private func admits(_ request: State.Request) -> Bool {
        !isRetired && parentIsVisible && parentIsCurrent?() == true
            && operation == request.id && handoff?.isCurrent(request) == true
    }

    private func perform(_ request: State.Request) -> Task<Void, Never> {
        cancelTask()
        operation = request.id
        let result = Task { @MainActor [weak self] in
            guard let self else { return }
            defer { if operation == request.id { task = nil } }
            do {
                try Task.checkCancellation()
                guard admits(request), let origin = handoff?.origin else { throw CancellationError() }
                let input: PinkhaResearchSourceStudy.Input
                if request.action == .enterDocuments {
                    input = origin.study.input
                } else {
                    input = try boundary.currentInput()
                    _ = try origin.replacementStudy(current: input)
                }
                try boundary.validateSnapshot(input)
                try await boundary.read(input)
                try Task.checkCancellation()
                guard admits(request) else { throw CancellationError() }
                try boundary.validateSnapshot(input)
                guard try boundary.currentInput() == input else { throw CancellationError() }
                if request.action == .enterDocuments {
                    guard try handoff?.completeEntry(request, current: input) == true,
                          let child = handoff?.child else { throw CancellationError() }
                    embeddedEntry = makeEntry(child)
                } else {
                    guard let consumed = try handoff?.completeReturn(request, current: input),
                          !isRetired, parentIsVisible, parentIsCurrent?() == true,
                          operation == request.id else { throw CancellationError() }
                    try boundary.restore(consumed, input)
                    handoff = nil
                    embeddedEntry = nil
                    parentIsCurrent = nil
                }
            } catch {
                guard operation == request.id else { return }
                guard !isRetired, parentIsCurrent?() == true else { retire(); return }
                if handoff?.isConsumed == true {
                    retire(error: error)
                    boundary.restorationFailed(error)
                } else {
                    _ = handoff?.fail(request, error: error)
                }
            }
        }
        task = result
        return result
    }

    private func cancelTask() {
        operation = UUID()
        task?.cancel()
        task = nil
    }
}


/// The actual Study Buttons and lifetime fixtures invoke this one-use factory.
/// A true result is only a local accepted handoff/retirement, never a native ACK
/// or proof that the sheet has finished dismissing.
@MainActor
final class PinkhaResearchSourceStudyQuoteAction {
    typealias Origin = PinkhaResearchSourceStudyQuotePreparation
    typealias Stage = @MainActor (Origin, @MainActor () -> Bool) -> Bool

    let origin: Origin
    private let admits: @MainActor () -> Bool
    private let perform: @MainActor (Origin) -> Bool
    private(set) var hasBeenInvoked = false

    static func make(_ selection: Origin.Selection,
                     from presentation: PinkhaResearchSourceStudyState.Presentation,
                     state: @escaping @MainActor () -> PinkhaResearchSourceStudyState?,
                     isCurrent: @escaping @MainActor () -> Bool,
                     retire: @escaping @MainActor () -> Bool,
                     stage: @escaping Stage) -> PinkhaResearchSourceStudyQuoteAction? {
        guard !Task.isCancelled, isCurrent(), let current = state(),
              let origin = Origin(state: current, from: presentation.id, selection: selection) else { return nil }
        return .init(origin: origin, admits: {
            guard let current = state() else { return false }
            return origin.isCurrent(in: current) && isCurrent()
        }, perform: { origin in
            stage(origin, {
                guard let current = state(), origin.isCurrent(in: current), isCurrent() else { return false }
                return retire()
            })
        })
    }

    init(origin: Origin, admits: @escaping @MainActor () -> Bool,
         perform: @escaping @MainActor (Origin) -> Bool) {
        self.origin = origin
        self.admits = admits
        self.perform = perform
    }

    @discardableResult
    func invoke() -> Bool {
        guard !hasBeenInvoked else { return false }
        hasBeenInvoked = true
        guard !Task.isCancelled, admits() else { return false }
        return perform(origin)
    }
}
