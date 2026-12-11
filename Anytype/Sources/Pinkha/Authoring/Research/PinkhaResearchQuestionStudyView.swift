import SwiftUI
import Observation
import PinkhaKit

/// Presentation-only coordinator for a captured filtered set. The original
/// question reader, editor, repository and native write owner remain unchanged.
@Observable
@MainActor
final class PinkhaResearchQuestionStudySession {
    struct Presentation: Identifiable { let id: UUID }

    let model: PinkhaResearchWorkspaceModel
    private(set) var state: PinkhaResearchQuestionStudy
    private(set) var error: Error?
    private var task: Task<Void, Never>?
    private var taskID: UUID?
    private var closedReviewID: UUID?

    init(model: PinkhaResearchWorkspaceModel, state: PinkhaResearchQuestionStudy) {
        self.model = model
        self.state = state
    }

    var presentation: Presentation? { state.visibleReviewID.map { Presentation(id: $0) } }
    var isClosed: Bool { state.phase == .retired && closedReviewID == state.reviewID }
    var isCurrent: Bool {
        !state.needsRefresh && state.phase != .retired
            && (try? model.validateQuestionStudySnapshot(scope: state.scope, snapshotID: state.snapshotID)) != nil
    }
    var isBusy: Bool { state.phase != .reviewing }

    func hideReview(_ presentationID: UUID) {
        state.hideReview(presentationID)
        if state.phase == .retired { task?.cancel(); task = nil; taskID = nil }
    }

    func perform(_ kind: PinkhaResearchQuestionStudy.ActionKind) {
        guard isCurrent, kind != .edit || model.canEdit(),
              let request = state.begin(kind) else { return }
        error = nil
        taskID = request.id
        task = Task {
            defer {
                if taskID == request.id { task = nil; taskID = nil }
            }
            do {
                try await model.validateQuestionStudyAction(request)
                try Task.checkCancellation()
                if kind == .edit && !model.canEdit() { throw PinkhaResearchError.readOnly }
                guard state.accept(request) else { return }
                if kind == .open {
                    // The same original host/coordinator route as the question row.
                    model.openQuestion(request.target.question)
                }
            } catch {
                if state.fail(request) { self.error = error }
            }
        }
    }

    // Each card callback retains its own content identity. Returning from an
    // index to the same UUID/snapshot cannot revive the old card's callbacks.
    func performFromReview(_ kind: PinkhaResearchQuestionStudy.ActionKind, contentID: UUID) {
        guard acceptsReviewCallback(contentID) else { return }
        perform(kind)
    }

    func refreshFromReview(contentID: UUID) {
        guard acceptsReviewCallback(contentID) else { return }
        refresh()
    }

    func changeStateFromReview(contentID: UUID) {
        guard acceptsReviewCallback(contentID), isCurrent, model.canEdit(),
              let request = state.beginStateChange(from: contentID) else { return }
        error = nil
        taskID = request.id
        task = Task {
            defer {
                if taskID == request.id { task = nil; taskID = nil }
            }
            do {
                // Validate every captured question before the original write.
                try await model.validateQuestionStudyAction(request)
                try Task.checkCancellation()
                guard model.canEdit() else { throw PinkhaResearchError.readOnly }
                guard let updated = state.beginStateWrite(request, at: Date()) else { return }
                try await model.saveQuestion(updated, expected: request.source.question)
                // Do not reinterpret a returned acknowledgement as cancellation.
                // A retired session rejects it; a live session rereads unchanged.
                guard let refresh = state.completeStateWrite(request) else { return }
                reload(refresh)
            } catch {
                if state.fail(request) { self.error = error }
            }
        }
    }

    func removalCompleted(_ entry: PinkhaResearchQuestionStudy.Entry, contentID: UUID) {
        guard let request = state.beginRefreshAfterRemoval(of: entry, from: contentID) else { return }
        reload(request)
    }

    func showIndex(from contentID: UUID) {
        guard acceptsReviewCallback(contentID), isCurrent,
              state.beginNavigationIndex() != nil else { return }
        error = nil
    }

    func select(_ questionID: UUID, from ticket: PinkhaResearchQuestionStudy.NavigationIndex) {
        guard state.navigationIndex?.id == ticket.id else { return }
        guard isCurrent else {
            if state.invalidateNavigationIndex(ticket) { error = PinkhaResearchError.missingItem }
            return
        }
        guard let request = state.beginSelection(questionID, from: ticket) else { return }
        checkSelection(request)
    }

    /// Explicit focus admission uses the same original asynchronous native read
    /// as an ordinary index selection. A filter never becomes native authority.
    @discardableResult
    func beginFocusedStudy(_ projection: PinkhaResearchQuestionStudy.FilteredNavigationIndex,
                           filter: PinkhaResearchQuestionStudy.NavigationFilter) -> Bool {
        guard state.navigationIndex?.id == projection.index.id else { return false }
        guard isCurrent else {
            if state.invalidateNavigationIndex(projection.index) { error = PinkhaResearchError.missingItem }
            return false
        }
        do {
            guard let request = try state.beginFocusedStudy(from: projection, currentFilter: filter) else {
                return false
            }
            checkSelection(request)
            return true
        } catch {
            self.error = error
            return false
        }
    }

    private func checkSelection(_ request: PinkhaResearchQuestionStudy.Action) {
        error = nil
        taskID = request.id
        task = Task {
            defer {
                if taskID == request.id { task = nil; taskID = nil }
            }
            do {
                // The unchanged WorkspaceModel checks the same captured current
                // authority before and after its original authorized native read.
                try await model.validateQuestionStudyAction(request)
                try Task.checkCancellation()
                _ = state.accept(request)
            } catch {
                if state.fail(request) { self.error = error }
            }
        }
    }

    /// Used by every actual card Button/acknowledgement closure. Capture the
    /// rendered card before admission instead of sampling whichever card is now
    /// current when a retained callback eventually runs.
    func reviewAction(_ command: PinkhaResearchQuestionStudyCardActions.Command,
                      from card: PinkhaResearchQuestionStudy.RenderedCard) -> @MainActor () -> Void {
        PinkhaResearchQuestionStudyCardActions(boundary: .init(
            study: { [weak self] in self?.state },
            isCurrent: { [weak self] in self?.isCurrent == true },
            canEdit: { [weak self] in self?.model.canEdit() == true },
            perform: { [weak self] kind, content in self?.performFromReview(kind, contentID: content) },
            refresh: { [weak self] content in self?.refreshFromReview(contentID: content) },
            changeState: { [weak self] content in self?.changeStateFromReview(contentID: content) },
            showIndex: { [weak self] content in self?.showIndex(from: content) },
            removalCompleted: { [weak self] entry, content in self?.removalCompleted(entry, contentID: content) },
            clearFocus: { [weak self] rendered in _ = self?.state.clearFocusedWorkingSet(from: rendered) }
        )).action(command, from: card)
    }

    private func acceptsReviewCallback(_ contentID: UUID) -> Bool {
        contentID == state.reviewContentID && state.navigationIndex == nil
            && state.reviewIsVisible && state.phase == .reviewing
    }

    /// This is invoked by WorkspaceView's actual sheet onDismiss, not by
    /// onDisappear, a delay, a binding write or the original editor's save Task.
    func reviewDidDismiss(_ presentationID: UUID,
                          presentEditor: @escaping @MainActor (PinkhaResearchQuestionStudy.Editor) -> Bool) {
        guard presentationID == state.reviewID else { return }
        closedReviewID = presentationID
        guard let request = state.reviewDidDismiss(presentationID) else {
            if state.phase == .retired { task?.cancel(); task = nil; taskID = nil }
            return
        }
        taskID = request.id
        task = Task {
            defer {
                if taskID == request.id { task = nil; taskID = nil }
            }
            do {
                try await model.validateQuestionStudyAction(request)
                try Task.checkCancellation()
                guard model.canEdit() else { throw PinkhaResearchError.readOnly }
                guard let editor = state.admitEditor(request) else { return }
                if !presentEditor(editor) {
                    state.editorPresentationFailed(editor.id)
                    error = PinkhaResearchError.missingItem
                }
            } catch {
                if state.fail(request) { self.error = error }
            }
        }
    }

    func editorDidDismiss(_ editorID: UUID) {
        guard let request = state.editorDidDismiss(editorID) else { return }
        reload(request)
    }

    func refresh() {
        guard let request = state.beginRefresh() else { return }
        reload(request)
    }

    private func reload(_ request: PinkhaResearchQuestionStudy.Refresh) {
        error = nil
        taskID = request.id
        task = Task {
            defer {
                if taskID == request.id { task = nil; taskID = nil }
            }
            // Cancel and Save are deliberately indistinguishable here. Only this
            // fresh original read supplies the accepted values for continued study.
            await model.reload()
            do {
                try Task.checkCancellation()
                let snapshot = try model.questionStudySnapshot(in: state.scope)
                _ = try state.complete(request, questions: snapshot.questions,
                                       snapshotID: snapshot.id,
                                       spaceID: model.repository.spaceID, objectID: model.repository.objectID)
            } catch {
                if state.fail(request) { self.error = error }
            }
        }
    }

    func retire() {
        state.retire()
        task?.cancel()
        task = nil
        taskID = nil
    }
}

/// Optional controls injected into the original reader; no second NavigationStack.
struct PinkhaResearchQuestionStudyControls {
    let position: Int
    let count: Int
    let missingCount: Int
    let isMissing: Bool
    let isCurrent: Bool
    let isBusy: Bool
    let hasPrevious: Bool
    let hasNext: Bool
    let error: Error?
    let previous: () -> Void
    let next: () -> Void
    let open: () -> Void
    let edit: () -> Void
    let refresh: () -> Void
    var showIndex: (() -> Void)? = nil
    var removalCompleted: (() -> Void)? = nil
    var changeState: (() -> Void)? = nil
    var isSavingState = false
}

struct PinkhaResearchQuestionStudyView: View {
    let session: PinkhaResearchQuestionStudySession
    @Environment(\.locale) private var locale

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }

    private struct ContentID: Hashable {
        let question: UUID
        let snapshot: UUID
        let reviewContent: UUID
    }

    var body: some View {
        let state = session.state
        let contentID = state.reviewContentID
        let entry = state.current
        let card = state.renderedCard
        Group {
            if let ticket = state.navigationIndex {
                PinkhaResearchQuestionStudyIndexView(session: session, ticket: ticket)
                    .id(ticket.id)
            } else {
                VStack(spacing: 0) {
                    if let focus = state.focusedWorkingSet {
                        focusedSummary(focus, state: state, card: card)
                    }
                    PinkhaResearchQuestionReviewView(model: session.model, question: state.current.question,
                    study: .init(position: state.index + 1, count: state.entries.count,
                                 missingCount: state.missingCount, isMissing: state.current.isMissing,
                                 isCurrent: session.isCurrent, isBusy: session.isBusy,
                                 hasPrevious: state.hasPrevious, hasNext: state.hasNext, error: session.error,
                                 previous: session.reviewAction(.perform(.previous), from: card),
                                 next: session.reviewAction(.perform(.next), from: card),
                                 open: session.reviewAction(.perform(.open), from: card),
                                 edit: session.reviewAction(.perform(.edit), from: card),
                                 refresh: session.reviewAction(.refresh, from: card),
                                 showIndex: session.reviewAction(.showIndex, from: card),
                                 removalCompleted: session.reviewAction(.removalCompleted(entry), from: card),
                                 changeState: session.reviewAction(.changeState, from: card),
                                 isSavingState: state.phase == .savingState))
                    .id(ContentID(question: state.current.id, snapshot: state.snapshotID,
                                  reviewContent: contentID))
                }
            }
        }
        .accessibilityIdentifier("pinkha-question-study")
    }

    private func focusedSummary(_ focus: PinkhaResearchQuestionStudy.FocusedWorkingSet,
                                state: PinkhaResearchQuestionStudy,
                                card: PinkhaResearchQuestionStudy.RenderedCard) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            AnytypeText(tr("לימוד ממוקד: \(focus.questionIDs.count) מתוך \(focus.capturedCount)",
                           "Focused study: \(focus.questionIDs.count) of \(focus.capturedCount)"),
                        style: .caption1Regular)
                .accessibilityIdentifier("pinkha-question-study-focus-count")
            if let position = focus.position(of: state.current.id) {
                AnytypeText(tr("קושיה \(position + 1) בתוצאות הסינון",
                               "Question \(position + 1) in the matches"), style: .caption1Regular)
            } else {
                AnytypeText(focus.questionIDs.isEmpty
                    ? tr("אין התאמות בקריאה האחרונה. הקושיה הנוכחית והסבב המלא נשמרו.",
                         "No matches in the last accepted read. The current question and full working set are retained.")
                    : tr("הקושיה הנוכחית אינה תואמת לסינון. הקודם והבא עוברים להתאמות בסדר המקורי.",
                         "This question no longer matches. Previous and Next use matching questions in the original order."),
                    style: .caption1Regular)
                    .accessibilityIdentifier("pinkha-question-study-focus-outside")
            }
            AnytypeText(focusDescription(focus.filter), style: .caption1Regular)
                .foregroundStyle(Color.Text.secondary)
                .accessibilityIdentifier("pinkha-question-study-focus-criteria")
            Button(tr("חזרה לסבב המלא", "Return to full working set"),
                   action: session.reviewAction(.clearFocus, from: card))
                .disabled(session.isBusy || !session.isCurrent)
                .accessibilityIdentifier("pinkha-question-study-focus-clear")
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding()
    }

    private func focusDescription(_ filter: PinkhaResearchQuestionStudy.NavigationFilter) -> String {
        var parts: [String] = []
        if filter.query.contains(where: { !$0.isWhitespace }) { parts.append(filter.query) }
        if let kind = filter.questionKind {
            parts.append(PinkhaResearchQuestionKindText.label(kind, hebrew: he))
        } else { parts.append(tr("כל הסוגים", "All kinds")) }
        parts.append(filter.includesResolved
            ? tr("כולל קושיות שנפתרו", "Including resolved questions")
            : tr("קושיות פתוחות בלבד", "Open questions only"))
        switch filter.availability {
        case .all: parts.append(tr("כולל קושיות חסרות", "Including absent questions"))
        case .available: parts.append(tr("קיימות בקריאה האחרונה", "Present in the last read"))
        case .missing: parts.append(tr("חסרות בקריאה האחרונה", "Absent from the last read"))
        }
        return parts.joined(separator: " · ")
    }
}

/// The actual index View owns this presentation. Its boundary delegates selection
/// to the original Session.select; it never reads or writes native metadata.
@Observable
@MainActor
final class PinkhaResearchQuestionStudyFilterPresentation {
    typealias Study = PinkhaResearchQuestionStudy
    typealias Projection = Study.FilteredNavigationIndex
    typealias Filter = Study.NavigationFilter

    struct Boundary {
        let study: @MainActor () -> Study?
        let isCurrent: @MainActor () -> Bool
        /// True means the original session entered checking, not read acceptance.
        let select: @MainActor (UUID, Study.NavigationIndex) -> Bool
        var beginFocusedStudy: @MainActor (Projection, Filter) -> Bool = { _, _ in false }
    }

    private let boundary: Boundary
    private(set) var filter = Filter()
    private(set) var projection: Projection?
    private(set) var error: Error?
    private(set) var isAdmitting = false
    private(set) var isRetired = true
    private var indexID: UUID?
    private var visitID = UUID()

    init(boundary: Boundary) { self.boundary = boundary }

    func activate(_ index: Study.NavigationIndex) {
        guard !Task.isCancelled, let study = boundary.study(),
              study.navigationIndex?.id == index.id else { return }
        // Repeated appearance/body evaluation cannot renew old action authority.
        guard isRetired || indexID != index.id else { return }
        visitID = UUID()
        indexID = index.id
        isRetired = false
        isAdmitting = false
        error = nil
        if let focus = study.focusedWorkingSet { filter = focus.filter }
        rebuild(index, study: study)
    }

    var canEditFilter: Bool {
        guard !isRetired, !isAdmitting, let projection, let study = boundary.study() else { return false }
        return study.phase == .selecting && boundary.isCurrent()
            && projection.matchesPresentation(in: study)
    }

    /// Native continuous TextField/Picker editing belongs to this index visit.
    /// Each accepted value makes a new displayed projection, retiring row,
    /// Clear and Return actions; queued keystrokes need not borrow an old query.
    func queryChangeAction(in index: Study.NavigationIndex) -> @MainActor (String) -> Void {
        let visit = visitID
        return { [weak self] value in
            self?.update(in: index, visit: visit) { $0.query = value }
        }
    }

    func kindChangeAction(in index: Study.NavigationIndex) -> @MainActor (PinkhaQuestionKind?) -> Void {
        let visit = visitID
        return { [weak self] value in
            self?.update(in: index, visit: visit) { $0.questionKind = value }
        }
    }

    func includesResolvedChangeAction(in index: Study.NavigationIndex) -> @MainActor (Bool) -> Void {
        let visit = visitID
        return { [weak self] value in
            self?.update(in: index, visit: visit) { $0.includesResolved = value }
        }
    }

    func availabilityChangeAction(in index: Study.NavigationIndex) -> @MainActor (Study.NavigationAvailability) -> Void {
        let visit = visitID
        return { [weak self] value in
            self?.update(in: index, visit: visit) { $0.availability = value }
        }
    }

    /// This exact factory supplies the production row and Return Buttons.
    func selectionAction(_ target: Study.FilteredNavigationTarget,
                         from rendered: Projection) -> @MainActor () -> Void {
        let visit = visitID
        var used = false
        return { [weak self] in
            guard !used else { return }
            used = true
            guard !Task.isCancelled, let self,
                  self.accepts(rendered, visit: visit), !self.isAdmitting,
                  self.boundary.isCurrent(), let study = self.boundary.study() else { return }
            do {
                let id = try rendered.target(target, in: study, currentFilter: self.filter)
                self.error = nil
                // Consume presentation admission before the original session
                // begins its real authorized asynchronous read.
                self.isAdmitting = true
                if !self.boundary.select(id, rendered.index) {
                    self.isAdmitting = false
                    self.error = PinkhaResearchError.missingItem
                }
            } catch {
                if self.accepts(rendered, visit: visit) { self.error = error }
            }
        }
    }

    /// This exact factory supplies the explicit Study these matches Button.
    /// Ordinary row selection and Return retain their previous behavior.
    func focusedStudyAction(from rendered: Projection) -> @MainActor () -> Void {
        let visit = visitID
        var used = false
        return { [weak self] in
            guard !used else { return }
            used = true
            guard !Task.isCancelled, let self,
                  self.accepts(rendered, visit: visit), self.canEditFilter,
                  !rendered.entries.isEmpty, let study = self.boundary.study() else { return }
            do {
                try rendered.validate(in: study, currentFilter: self.filter)
                self.error = nil
                self.isAdmitting = true
                if !self.boundary.beginFocusedStudy(rendered, self.filter) {
                    self.isAdmitting = false
                    self.error = PinkhaResearchError.missingItem
                }
            } catch {
                if self.accepts(rendered, visit: visit) { self.error = error }
            }
        }
    }

    func resetAction(from rendered: Projection) -> @MainActor () -> Void {
        let visit = visitID
        var used = false
        return { [weak self] in
            guard !used else { return }
            used = true
            guard !Task.isCancelled, let self,
                  self.accepts(rendered, visit: visit), self.canEditFilter,
                  let study = self.boundary.study() else { return }
            do {
                try rendered.validate(in: study, currentFilter: self.filter)
                self.filter = Filter()
                self.error = nil
                self.rebuild(rendered.index, study: study)
            } catch {
                if self.accepts(rendered, visit: visit) { self.error = error }
            }
        }
    }

    /// Closing needs matching presentation identity, including while checking;
    /// it never requires read/write permission and never acknowledges a read.
    func closeAction(from rendered: Projection,
                     dismiss: @escaping @MainActor () -> Void) -> @MainActor () -> Void {
        let visit = visitID
        var used = false
        return { [weak self] in
            guard !used else { return }
            used = true
            guard let self, self.accepts(rendered, visit: visit),
                  let study = self.boundary.study(),
                  rendered.matchesPresentation(in: study) else { return }
            self.retire(in: rendered.index)
            dismiss()
        }
    }

    func retire(in index: Study.NavigationIndex) {
        guard indexID == index.id else { return }
        isRetired = true
        isAdmitting = false
        projection = nil
        indexID = nil
        visitID = UUID()
    }

    private func update(in index: Study.NavigationIndex, visit: UUID, change: (inout Filter) -> Void) {
        guard !Task.isCancelled, visitID == visit, indexID == index.id, canEditFilter,
              let study = boundary.study() else { return }
        var next = filter
        change(&next)
        guard next != filter else { return }
        filter = next
        error = nil
        rebuild(index, study: study)
    }

    private func rebuild(_ index: Study.NavigationIndex, study: Study) {
        do {
            projection = try Projection(study: study, index: index, filter: filter)
        } catch {
            projection = nil
            self.error = error
        }
    }

    private func accepts(_ rendered: Projection, visit: UUID) -> Bool {
        !isRetired && visitID == visit && indexID == rendered.index.id
            && projection?.id == rendered.id && filter == rendered.filter
    }
}

/// Replaces only the inner card while the same original outer review sheet stays
/// alive. The full working set stays in the original state; rows are a view of it.
private struct PinkhaResearchQuestionStudyIndexView: View {
    let session: PinkhaResearchQuestionStudySession
    let ticket: PinkhaResearchQuestionStudy.NavigationIndex
    @Environment(\.dismiss) private var dismiss
    @Environment(\.locale) private var locale
    @State private var navigation: PinkhaResearchQuestionStudyFilterPresentation

    init(session: PinkhaResearchQuestionStudySession,
         ticket: PinkhaResearchQuestionStudy.NavigationIndex) {
        self.session = session
        self.ticket = ticket
        _navigation = State(initialValue: PinkhaResearchQuestionStudyFilterPresentation(boundary: .init(
            study: { [weak session] in session?.state },
            isCurrent: { [weak session] in session?.isCurrent == true },
            select: { [weak session] id, index in
                guard let session else { return false }
                session.select(id, from: index)
                return session.state.phase == .checking
                    && session.state.navigationIndex?.id == index.id
            },
            beginFocusedStudy: { [weak session] projection, filter in
                session?.beginFocusedStudy(projection, filter: filter) == true
            })))
    }

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }

    var body: some View {
        let state = session.state
        let rendered = navigation.projection
        let canSelect = state.phase == .selecting && session.isCurrent && navigation.canEditFilter
        NavigationStack {
            List {
                Section {
                    AnytypeText(tr("\(state.entries.count) קושיות בסבב הנוכחי",
                                   "\(state.entries.count) questions in this working set"),
                                style: .bodyRegular)
                    if let rendered {
                        AnytypeText(tr("\(rendered.entries.count) מתוך \(rendered.capturedCount) בסינון הנוכחי",
                                       "\(rendered.entries.count) of \(rendered.capturedCount) match these filters"),
                                    style: .caption1Regular)
                            .foregroundStyle(Color.Text.secondary)
                            .accessibilityIdentifier("pinkha-question-study-filter-count")
                        Button(tr("לימוד תוצאות הסינון", "Study these matches"),
                               action: navigation.focusedStudyAction(from: rendered))
                            .disabled(!canSelect || rendered.entries.isEmpty)
                            .accessibilityIdentifier("pinkha-question-study-focus-begin")
                    }
                    if !session.isCurrent {
                        AnytypeText(tr("הרשימה השתנתה או אינה זמינה. חזור לקושיה ורענן את הסבב.",
                                       "The snapshot changed or is unavailable. Return to the question and refresh the working set."),
                                    style: .caption1Regular)
                            .foregroundStyle(Color.Text.secondary)
                            .accessibilityIdentifier("pinkha-question-study-index-stale")
                    }
                    if state.phase != .selecting {
                        ProgressView(tr("בודק את הקושיות…", "Checking questions…"))
                            .accessibilityIdentifier("pinkha-question-study-index-checking")
                    }
                    if let error = navigation.error {
                        AnytypeText(PinkhaResearchErrorText.message(error, hebrew: he), style: .caption1Regular)
                            .foregroundStyle(Color.Text.secondary)
                            .accessibilityIdentifier("pinkha-question-study-filter-error")
                    }
                } footer: {
                    Text(tr("מופיעות כאן רק הקושיות שנכללו בפתיחת הסבב, בסדר המקורי שלהן.",
                            "Only the questions captured when this working set opened appear here, in their original order."))
                }
                Section(tr("סינון בסבב", "Filter this working set")) {
                    TextField(tr("חיפוש בקושיה ובתירוץ", "Search question and resolution"), text: Binding(
                        get: { navigation.filter.query },
                        set: navigation.queryChangeAction(in: ticket)))
                        .accessibilityIdentifier("pinkha-question-study-filter-query")
                    Picker(tr("סוג", "Kind"), selection: Binding(
                        get: { navigation.filter.questionKind },
                        set: navigation.kindChangeAction(in: ticket))) {
                        Text(tr("כל הסוגים", "All kinds")).tag(Optional<PinkhaQuestionKind>.none)
                        ForEach(PinkhaResearchQuestionKindText.orderedKinds, id: \.self) { kind in
                            Text(PinkhaResearchQuestionKindText.label(kind, hebrew: he))
                                .tag(Optional(kind))
                        }
                    }
                    .accessibilityIdentifier("pinkha-question-study-filter-kind")
                    Toggle(tr("כולל קושיות שנפתרו", "Include resolved questions"), isOn: Binding(
                        get: { navigation.filter.includesResolved },
                        set: navigation.includesResolvedChangeAction(in: ticket)))
                        .accessibilityIdentifier("pinkha-question-study-filter-resolved")
                    Picker(tr("זמינות", "Availability"), selection: Binding(
                        get: { navigation.filter.availability },
                        set: navigation.availabilityChangeAction(in: ticket))) {
                        Text(tr("כולן", "All")).tag(PinkhaResearchQuestionStudy.NavigationAvailability.all)
                        Text(tr("קיימות בקריאה האחרונה", "Present in the last read"))
                            .tag(PinkhaResearchQuestionStudy.NavigationAvailability.available)
                        Text(tr("חסרות בקריאה האחרונה", "Absent from the last read"))
                            .tag(PinkhaResearchQuestionStudy.NavigationAvailability.missing)
                    }
                    .accessibilityIdentifier("pinkha-question-study-filter-availability")
                    if let rendered {
                        Button(tr("ניקוי הסינון", "Clear filters"),
                               action: navigation.resetAction(from: rendered))
                            .disabled(!navigation.filter.isActive)
                            .accessibilityIdentifier("pinkha-question-study-filter-clear")
                    }
                }
                .disabled(!canSelect)
                Section {
                    if let rendered {
                        if rendered.entries.isEmpty {
                            AnytypeText(tr("אין קושיות התואמות לסינון. הסבב המלא נשמר.",
                                           "No questions match these filters. The complete working set is retained."),
                                        style: .bodyRegular)
                                .accessibilityIdentifier("pinkha-question-study-filter-empty")
                        }
                        ForEach(rendered.entries) { entry in
                            Button(action: navigation.selectionAction(.question(entry.id), from: rendered)) {
                                HStack(alignment: .top, spacing: 12) {
                                    VStack(alignment: .leading, spacing: 6) {
                                        if let position = state.position(of: entry.id) {
                                            AnytypeText(tr("קושיה \(position + 1)", "Question \(position + 1)"),
                                                        style: .caption1Regular)
                                                .foregroundStyle(Color.Text.secondary)
                                        }
                                        AnytypeText(entry.question.text, style: .bodyRegular)
                                            .lineLimit(3)
                                            .fixedSize(horizontal: false, vertical: true)
                                        AnytypeText(PinkhaResearchQuestionKindText.label(entry.question.kind, hebrew: he),
                                                    style: .caption1Regular)
                                            .foregroundStyle(Color.Text.secondary)
                                        AnytypeText(entry.isMissing
                                            ? tr("אינה קיימת בקריאה העדכנית · הטקסט האחרון נשמר לעיון",
                                                 "Absent from the current read · last accepted text retained")
                                            : entry.question.state == .resolved
                                                ? tr("נפתר", "Resolved") : tr("פתוח", "Open"),
                                            style: .caption1Regular)
                                            .foregroundStyle(Color.Text.secondary)
                                    }
                                    .frame(maxWidth: .infinity, alignment: .leading)
                                    if entry.id == ticket.originQuestionID {
                                        Image(systemName: "checkmark")
                                            .accessibilityHidden(true)
                                    }
                                }
                                .contentShape(Rectangle())
                            }
                            .buttonStyle(.plain)
                            .disabled(!canSelect)
                            .accessibilityValue(entry.id == ticket.originQuestionID
                                ? tr("הקושיה הנוכחית", "Current question") : "")
                            .accessibilityIdentifier("pinkha-question-study-index-row-\(entry.id.uuidString)")
                        }
                    }
                }
            }
            .navigationTitle(tr("בחירת קושיה בסבב", "Choose a question"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    if let rendered {
                        Button(tr("חזרה לקושיה", "Return to question"),
                               action: navigation.selectionAction(.origin, from: rendered))
                            .disabled(!canSelect)
                            .accessibilityIdentifier("pinkha-question-study-index-cancel")
                    }
                }
                ToolbarItem(placement: .confirmationAction) {
                    if let rendered {
                        Button(tr("סגירת הסבב", "Close working set"),
                               action: navigation.closeAction(from: rendered, dismiss: { dismiss() }))
                            .accessibilityIdentifier("pinkha-question-study-index-close")
                    }
                }
            }
        }
        .onAppear { navigation.activate(ticket) }
        .onDisappear { navigation.retire(in: ticket) }
        .presentationDetents([.medium, .large])
        .accessibilityIdentifier("pinkha-question-study-index-list")
    }
}


/// Production callback factory used by the original Session and actual card
/// controls. A value boundary retains weak session closures, not a replacement
/// model or editor. Tests exercise this exact admission path with original Core.
@MainActor
struct PinkhaResearchQuestionStudyCardActions {
    typealias Study = PinkhaResearchQuestionStudy

    enum Command {
        case perform(Study.ActionKind), refresh, changeState, showIndex
        case removalCompleted(Study.Entry), clearFocus
    }

    struct Boundary {
        let study: @MainActor () -> Study?
        let isCurrent: @MainActor () -> Bool
        let canEdit: @MainActor () -> Bool
        let perform: @MainActor (Study.ActionKind, UUID) -> Void
        let refresh: @MainActor (UUID) -> Void
        let changeState: @MainActor (UUID) -> Void
        let showIndex: @MainActor (UUID) -> Void
        let removalCompleted: @MainActor (Study.Entry, UUID) -> Void
        let clearFocus: @MainActor (Study.RenderedCard) -> Void
    }

    private let boundary: Boundary
    init(boundary: Boundary) { self.boundary = boundary }

    func action(_ command: Command, from card: Study.RenderedCard) -> @MainActor () -> Void {
        let boundary = boundary
        var used = false
        return {
            guard !used else { return }
            used = true
            guard let study = boundary.study(), study.acceptsRenderedCard(card) else { return }
            if case .removalCompleted(let expected) = command {
                // This is the existing successful write callback, not a new
                // request. Cancellation never rewrites an acknowledged result.
                guard study.current == expected else { return }
                boundary.removalCompleted(expected, card.contentID)
                return
            }
            guard !Task.isCancelled else { return }
            if case .refresh = command {
                // A stale snapshot must still be able to request its real read.
                boundary.refresh(card.contentID)
                return
            }
            guard boundary.isCurrent(),
                  boundary.study()?.acceptsRenderedCard(card) == true else { return }
            switch command {
            case .perform(let kind):
                guard kind != .edit || boundary.canEdit() else { return }
                boundary.perform(kind, card.contentID)
            case .changeState:
                guard boundary.canEdit() else { return }
                boundary.changeState(card.contentID)
            case .showIndex:
                boundary.showIndex(card.contentID)
            case .clearFocus:
                boundary.clearFocus(card)
            case .refresh, .removalCompleted:
                break
            }
        }
    }
}
