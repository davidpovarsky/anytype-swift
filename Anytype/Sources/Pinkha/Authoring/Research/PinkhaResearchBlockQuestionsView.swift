import Foundation
import SwiftUI
import Observation
import Combine
import PinkhaKit

/// Presentation identity only. Keeping the dismissed child until UIKit/SwiftUI
/// reports its actual matching dismissal prevents a stale callback or a second
/// tap from opening another original editor on top of the old one.
struct PinkhaBlockQuestionPresentation: Sendable {
    enum Destination: Sendable {
        case create
        case review(PinkhaOpenQuestion)
        case edit(PinkhaOpenQuestion)
    }

    struct Child: Identifiable, Sendable {
        let id: UUID
        let destination: Destination
    }

    private(set) var child: Child?
    private(set) var isVisible = false
    private(set) var isRetired = false
    private(set) var readID: UUID?
    private(set) var studySessionID: UUID?
    var presentedChild: Child? { isVisible ? child : nil }

    mutating func beginRead(id: UUID = UUID()) -> UUID? {
        guard !isRetired, child == nil, readID == nil, studySessionID == nil else { return nil }
        readID = id
        return id
    }

    func acceptsRead(_ id: UUID) -> Bool {
        !isRetired && child == nil && studySessionID == nil && readID == id
    }

    @discardableResult
    mutating func finishRead(_ id: UUID) -> Bool {
        guard !isRetired, readID == id else { return false }
        readID = nil
        return true
    }

    @discardableResult
    mutating func present(_ destination: Destination, id: UUID = UUID()) -> Bool {
        guard !isRetired, child == nil, readID == nil, studySessionID == nil else { return false }
        child = .init(id: id, destination: destination)
        isVisible = true
        return true
    }

    /// Reserve the parent's modal slot for the already-admitted original
    /// Study. This is presentation ownership, not new read/write authority.
    mutating func beginStudy(_ study: PinkhaResearchQuestionStudy) -> Bool {
        guard !isRetired, child == nil, readID == nil, studySessionID == nil,
              study.phase == .reviewing, study.visibleReviewID != nil else { return false }
        studySessionID = study.id
        return true
    }

    /// Visible review, its intentional edit dismissal, or a matching observed
    /// hide awaiting actual dismissal are the only Study-owned modal lifetimes.
    func ownsStudyReview(_ study: PinkhaResearchQuestionStudy, hidingReviewID: UUID?) -> Bool {
        guard !isRetired, studySessionID == study.id else { return false }
        return study.visibleReviewID == study.reviewID || study.phase == .dismissingReview
            || (study.phase == .retired && hidingReviewID == study.reviewID)
    }

    /// The original state exposes this ticket only after its actual review
    /// dismissal and second original authorized read. Keep the complete input.
    mutating func presentStudyEditor(_ editor: PinkhaResearchQuestionStudy.Editor,
                                     from study: PinkhaResearchQuestionStudy) -> Bool {
        guard !isRetired, child == nil, readID == nil, studySessionID == study.id,
              editor.sessionID == study.id, study.phase == .editing,
              let original = study.editor, original.id == editor.id,
              original.sessionID == editor.sessionID, original.input == editor.input else { return false }
        child = .init(id: editor.id, destination: .edit(editor.input.question))
        isVisible = true
        return true
    }

    /// Called only after the original session confirms a matching actual closed
    /// review. A pending editor keeps this reservation until its own dismissal.
    mutating func finishStudy(_ id: UUID) -> Bool {
        guard !isRetired, studySessionID == id, child == nil, readID == nil else { return false }
        studySessionID = nil
        return true
    }

    mutating func hide(_ id: UUID) {
        guard !isRetired, child?.id == id else { return }
        isVisible = false
    }

    @discardableResult
    mutating func didDismiss(_ id: UUID) -> Bool {
        guard !isRetired, child?.id == id else { return false }
        child = nil
        isVisible = false
        return true
    }

    mutating func retire() {
        isRetired = true
        readID = nil
        studySessionID = nil
        child = nil
        isVisible = false
    }
}

/// Owns UI reads and presentation only. Every read and write remains in the
/// original model/repository, under its actual original native writer owner.
@Observable
@MainActor
final class PinkhaResearchBlockQuestionsSession {
    let controller: PinkhaAuthoringController
    let model: PinkhaResearchWorkspaceModel
    let capturedBlock: PinkhaNativeBlockQuestions.CapturedBlock
    private(set) var projection: PinkhaResearchBlockQuestions?
    private(set) var presentation = PinkhaBlockQuestionPresentation()
    var isBusy: Bool { presentation.readID != nil }
    private(set) var isRetired = false
    private(set) var error: Error?
    private(set) var searchText = ""
    private(set) var includesResolved = true
    private(set) var questionKind: PinkhaQuestionKind?
    private(set) var questionStudy: PinkhaResearchQuestionStudySession?
    private var questionStudyEditor: PinkhaResearchQuestionStudy.Editor?
    private var hidingStudyReviewID: UUID?
    var presenterIsCurrent: @MainActor () -> Bool = { false }

    private enum Action: Sendable {
        case refresh, create
        case review(PinkhaResearchQuestionSources.Input)
        case edit(PinkhaResearchQuestionSources.Input)
        case study(PinkhaResearchBlockQuestions.StudyRequest)
    }

    private var didStart = false
    private var readTask: Task<Void, Never>?
    private var documentChanges: AnyCancellable?

    init(controller: PinkhaAuthoringController, model: PinkhaResearchWorkspaceModel,
         capturedBlock: PinkhaNativeBlockQuestions.CapturedBlock) {
        self.controller = controller
        self.model = model
        self.capturedBlock = capturedBlock
        capturedBlock.didRetire = { [weak self] in self?.retire() }
        // Use the original document's publication. No replacement event source,
        // timer, cache or question index is installed. Action-time reads below
        // still revalidate the full current original repository snapshot.
        documentChanges = capturedBlock.document.syncPublisher
            .debounce(for: .milliseconds(100), scheduler: DispatchQueue.main)
            .sink { [weak self] _ in
                Task { @MainActor [weak self] in self?.documentDidChange() }
            }
    }

    isolated deinit { readTask?.cancel() }

    var canInteract: Bool {
        !isRetired && !isBusy && presentation.child == nil && presentation.studySessionID == nil
            && !model.isSaving && capturedBlock.isCurrent && presenterIsCurrent()
    }

    var canCreate: Bool { canInteract && projection != nil && model.canEdit() }
    var canChangeFilters: Bool { canInteract && projection != nil }
    var hasFilters: Bool { searchText.contains { !$0.isWhitespace } || !includesResolved || questionKind != nil }
    var visibleRows: [PinkhaResearchBlockQuestions.Row] {
        projection?.filteredRows(query: searchText, includesResolved: includesResolved, kind: questionKind) ?? []
    }

    /// The native host permits only the actual owned child lifetime. Retaining
    /// an arbitrary or already-closed Study object does not admit another modal.
    var hasManagedChildPresentation: Bool {
        if presentation.child != nil { return true }
        guard let study = questionStudy else { return false }
        return presentation.ownsStudyReview(study.state, hidingReviewID: hidingStudyReviewID)
    }

    func setSearchText(_ value: String) { guard canChangeFilters else { return }; searchText = value }
    func setIncludesResolved(_ value: Bool) { guard canChangeFilters else { return }; includesResolved = value }
    func setQuestionKind(_ value: PinkhaQuestionKind?) { guard canChangeFilters else { return }; questionKind = value }

    func resetFilters() {
        guard canChangeFilters else { return }
        searchText = ""
        includesResolved = true
        questionKind = nil
    }

    func startStudy(at questionID: UUID? = nil) {
        guard canInteract, let projection else { return }
        do {
            let request = try projection.prepareStudy(query: searchText, includesResolved: includesResolved,
                                                       kind: questionKind, startingAt: questionID)
            perform(.study(request))
        } catch {
            self.error = error
        }
    }

    func start() {
        guard !didStart, !isRetired else { return }
        didStart = true
        perform(.refresh)
    }

    func refresh() { perform(.refresh) }
    func create() { guard canCreate else { return }; perform(.create) }

    func review(_ row: PinkhaResearchBlockQuestions.Row) {
        guard canInteract else { return }
        perform(.review(row.input))
    }

    func edit(_ row: PinkhaResearchBlockQuestions.Row) {
        guard canInteract, model.canEdit() else { return }
        perform(.edit(row.input))
    }

    func hideChild(_ id: UUID) { presentation.hide(id) }

    func childDidDismiss(_ id: UUID) {
        guard presentation.didDismiss(id), !isRetired else { return }
        controller.presentationDidDisappear()
        if let study = questionStudy, let editor = questionStudyEditor,
           presentation.studySessionID == study.state.id, editor.id == id,
           editor.sessionID == study.state.id {
            questionStudyEditor = nil
            // Original Cancel/Save reconciliation: no second parent reload,
            // no inferred save acknowledgement, and no replacement cohort.
            study.editorDidDismiss(id)
            return
        }
        // Neither a dismissal request nor the editor closing is a write receipt.
        // The original editor owns save/ACK; display rereads its repository.
        perform(.refresh)
    }

    func hideStudyReview(_ id: UUID, session: PinkhaResearchQuestionStudySession) {
        guard !isRetired, questionStudy === session,
              presentation.studySessionID == session.state.id, session.state.reviewID == id,
              session.presentation?.id == id || session.state.phase == .dismissingReview
                || hidingStudyReviewID == id else { return }
        hidingStudyReviewID = id
        session.hideReview(id)
    }

    func studyReviewDidDismiss(_ id: UUID, session: PinkhaResearchQuestionStudySession) {
        guard !isRetired, questionStudy === session,
              presentation.studySessionID == session.state.id, session.state.reviewID == id,
              presentation.ownsStudyReview(session.state, hidingReviewID: hidingStudyReviewID) else { return }
        if hidingStudyReviewID == id { hidingStudyReviewID = nil }
        controller.presentationDidDisappear()
        session.reviewDidDismiss(id) { [weak self, weak session] editor in
            guard let self, let session, !self.isRetired, self.questionStudy === session,
                  self.presentation.studySessionID == session.state.id,
                  self.questionStudyEditor == nil else { return false }
            do {
                try self.validate()
                try self.capturedBlock.validateFullHierarchy()
                guard self.model.canEdit(),
                      self.presentation.presentStudyEditor(editor, from: session.state) else { return false }
                self.questionStudyEditor = editor
                return true
            } catch {
                self.error = error
                return false
            }
        }
        if session.isClosed, presentation.finishStudy(session.state.id) {
            questionStudy = nil
            questionStudyEditor = nil
            perform(.refresh)
        }
    }

    func returnToBlock() {
        guard canInteract else { return }
        do {
            try validate()
            try capturedBlock.validateFullHierarchy()
            controller.navigate(capturedBlock.scope.blockID)
        } catch {
            self.error = error
        }
    }

    func close() {
        // An explicit user close cancels even a queued intentional navigation,
        // exactly as the original authoring workspace's Close action does.
        controller.cancelPendingNavigation()
        retire()
    }

    func retire() {
        guard !isRetired else { return }
        isRetired = true
        // The original method retains its intentional dismissal handoff
        // exception. No replacement navigation generation is introduced.
        controller.presentationDidDisappear()
        readTask?.cancel()
        readTask = nil
        documentChanges?.cancel()
        documentChanges = nil
        questionStudy?.retire()
        questionStudy = nil
        questionStudyEditor = nil
        hidingStudyReviewID = nil
        projection = nil
        presentation.retire()
        capturedBlock.retire()
    }

    private func validate() throws {
        try Task.checkCancellation()
        guard !isRetired, presenterIsCurrent() else {
            throw PinkhaNativeBlockQuestions.Failure.retired
        }
        try capturedBlock.validate()
        try controller.authorizeRead()
    }

    private func documentDidChange() {
        guard didStart, !isRetired else { return }
        do {
            try validate()
            try capturedBlock.validateFullHierarchy()
        } catch {
            // A stale block/owner/window retires the whole route, including the
            // original model's explicit-block canEdit gate. A later wake cannot
            // revive it. Ordinary metadata writes retain the same native path.
            retire()
        }
    }

    private func perform(_ action: Action) {
        guard canInteract else { return }
        let expectedProjection = projection
        do {
            try validate()
            switch action {
            case .create:
                guard model.canEdit(), projection != nil else { throw PinkhaResearchError.readOnly }
            case .review(let input), .edit(let input):
                guard let expectedProjection else { throw PinkhaResearchError.missingItem }
                _ = try expectedProjection.validatedQuestion(for: input, in: model.questions)
                try model.validateQuestionSourcesInput(input)
            case .study(let request):
                guard let expectedProjection, expectedProjection.scope == request.scope,
                      expectedProjection.snapshotID == request.snapshotID else {
                    throw PinkhaResearchError.missingItem
                }
                try model.validateQuestionStudySnapshot(
                    scope: .init(spaceID: request.scope.spaceID, objectID: request.scope.objectID),
                    snapshotID: request.snapshotID)
            case .refresh:
                break
            }
        } catch {
            self.error = error
            return
        }
        guard let requestID = presentation.beginRead() else { return }
        error = nil
        projection = nil
        readTask = Task { @MainActor [weak self] in
            guard let self else { return }
            defer {
                if presentation.finishRead(requestID) { readTask = nil }
            }
            do {
                try validate()
                try capturedBlock.validateFullHierarchy()
                await model.reload()
                try Task.checkCancellation()
                guard presentation.acceptsRead(requestID), !isRetired else { return }
                try validate()
                try capturedBlock.validateFullHierarchy()
                guard let snapshotID = model.sourceSnapshotID,
                      !model.isLoading, !model.isSaving else {
                    throw model.error ?? PinkhaResearchError.missingItem
                }
                let fresh = try PinkhaResearchBlockQuestions(scope: capturedBlock.scope,
                    questions: model.questions, snapshotID: snapshotID)
                projection = fresh
                let destination: PinkhaBlockQuestionPresentation.Destination?
                var studyState: PinkhaResearchQuestionStudy?
                switch action {
                case .refresh:
                    destination = nil
                case .study(let request):
                    let state = try fresh.study(for: request)
                    try model.validateQuestionStudySnapshot(scope: state.scope, snapshotID: state.snapshotID)
                    studyState = state
                    destination = nil
                case .create:
                    guard model.canEdit(),
                          model.selectedBlockID()?.utf8.elementsEqual(capturedBlock.scope.blockID.utf8) == true else {
                        throw PinkhaResearchError.readOnly
                    }
                    destination = .create
                case .review(let input), .edit(let input):
                    guard let expectedProjection else { throw PinkhaResearchError.missingItem }
                    let question = try expectedProjection.validatedQuestion(for: input, in: model.questions)
                    // Use the original accepted snapshot gate after the fresh read.
                    _ = try model.questionSourcesInput(for: question)
                    if case .edit = action {
                        guard model.canEdit() else { throw PinkhaResearchError.readOnly }
                        destination = .edit(question)
                    } else {
                        destination = .review(question)
                    }
                }
                guard presentation.finishRead(requestID), !isRetired else { return }
                readTask = nil
                if let studyState, presentation.beginStudy(studyState) {
                    questionStudy = PinkhaResearchQuestionStudySession(model: model, state: studyState)
                    hidingStudyReviewID = nil
                } else if let destination {
                    _ = presentation.present(destination)
                }
            } catch {
                guard !Task.isCancelled, presentation.acceptsRead(requestID), !isRetired else { return }
                self.error = error
                if !capturedBlock.isCurrent { retire() }
            }
        }
    }
}

struct PinkhaResearchBlockQuestionsView: View {
    let session: PinkhaResearchBlockQuestionsSession
    @ObservedObject private var controller: PinkhaAuthoringController
    @Environment(\.dismiss) private var dismiss
    @Environment(\.locale) private var locale

    init(session: PinkhaResearchBlockQuestionsSession) {
        self.session = session
        _controller = ObservedObject(wrappedValue: session.controller)
    }

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }

    var body: some View {
        let dismissalID = session.presentation.child?.id
        let studySession = session.questionStudy
        let studyDismissalID = studySession?.state.reviewID
        NavigationStack {
            List {
                if let message = controller.message {
                    Section {
                        Text(message)
                            .foregroundStyle(Color.Text.secondary)
                            .accessibilityIdentifier("pinkha-block-questions-native-message")
                    }
                }
                if session.isRetired {
                    Section {
                        Text(tr("הבלוק או המסמך אינם זמינים עוד בחלון זה. סגור ובחר שוב את הבלוק.",
                                "The block or document is no longer available in this window. Close and select the block again."))
                            .accessibilityIdentifier("pinkha-block-questions-retired")
                    }
                } else {
                    Section {
                        Button(action: session.create) {
                            Label(tr("קושיה חדשה לבלוק", "New question for this block"), systemImage: "plus")
                        }
                        .disabled(!session.canCreate)
                        .accessibilityIdentifier("pinkha-block-questions-new")
                        Button(tr("חזרה לבלוק במסמך", "Return to the block in the document"),
                               action: session.returnToBlock)
                            .disabled(!session.canInteract)
                            .accessibilityIdentifier("pinkha-block-questions-return")
                    } footer: {
                        Text(tr("הקושיות נשמרות על הבלוק שנבחר. תוכן המסמך אינו מועתק.",
                                "Questions are attached to the selected block. The document text is not copied."))
                    }
                    filterControls
                    if session.isBusy || (session.projection == nil && session.error == nil) {
                        Section {
                            ProgressView(tr("טוען קושיות…", "Loading questions…"))
                                .accessibilityIdentifier("pinkha-block-questions-loading")
                        }
                    }
                    if let projection = session.projection {
                        let rows = session.visibleRows
                        Section {
                            Text(tr("מוצגות \(rows.count) מתוך \(projection.rows.count) קושיות לבלוק.",
                                    "Showing \(rows.count) of \(projection.rows.count) block questions."))
                                .font(.caption)
                                .foregroundStyle(Color.Text.secondary)
                                .accessibilityIdentifier("pinkha-block-questions-filter-count")
                            if !rows.isEmpty {
                                Button(tr("לימוד הקושיות המוצגות", "Study displayed questions")) {
                                    session.startStudy()
                                }
                                .disabled(!session.canInteract)
                                .accessibilityIdentifier("pinkha-block-questions-start-study")
                                Text(tr("הסבב שומר את קבוצת הקושיות שמוצגת עכשיו ובאותו סדר. רענון בסבב מעדכן את תוכנן בלי להוסיף קושיות לקבוצה.",
                                        "The working set captures the questions shown now in this order. Refresh updates their content without adding questions to the set."))
                                    .font(.caption)
                                    .foregroundStyle(Color.Text.secondary)
                                    .accessibilityIdentifier("pinkha-block-questions-study-scope")
                            }
                        }
                        if projection.rows.isEmpty {
                            Section {
                                Text(tr("אין עדיין קושיות על הבלוק הזה.", "There are no questions on this block yet."))
                                    .foregroundStyle(Color.Text.secondary)
                                    .accessibilityIdentifier("pinkha-block-questions-empty")
                            }
                        } else if rows.isEmpty {
                            Section {
                                Text(tr("אין קושיות התואמות למסננים. אפשר לנקות אותם כדי לראות את כל קושיות הבלוק.",
                                        "No questions match these filters. Clear them to see all block questions."))
                                    .foregroundStyle(Color.Text.secondary)
                                    .accessibilityIdentifier("pinkha-block-questions-filter-empty")
                            }
                        } else {
                            // Display exactly the native order captured by Study,
                            // including interleaved open and resolved questions.
                            questionSection(rows, title: tr("קושיות הבלוק", "Block questions"), count: rows.count)
                        }
                    }
                    if let error = session.error {
                        Section {
                            Text(PinkhaResearchErrorText.message(error, hebrew: he))
                                .foregroundStyle(Color.Text.secondary)
                                .accessibilityIdentifier("pinkha-block-questions-error")
                            Text(tr("רענן את הרשימה לפני ניסיון נוסף.", "Refresh the list before trying again."))
                                .font(.caption)
                                .foregroundStyle(Color.Text.secondary)
                        }
                    }
                    if !session.model.canEdit() {
                        Section {
                            Text(tr("אפשר לעיין בקושיות. עריכה דורשת הרשאת עריכה למסמך.",
                                    "Questions can be reviewed. Editing requires permission to edit this document."))
                                .foregroundStyle(Color.Text.secondary)
                                .accessibilityIdentifier("pinkha-block-questions-readonly")
                        }
                    }
                }
            }
            .navigationTitle(tr("קושיות לבלוק", "Block questions"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(tr("סגירה", "Close")) { session.close(); dismiss() }
                        .disabled(session.model.isSaving)
                }
                ToolbarItem(placement: .primaryAction) {
                    Button(tr("רענון", "Refresh"), action: session.refresh)
                        .disabled(!session.canInteract)
                        .accessibilityIdentifier("pinkha-block-questions-refresh")
                }
            }
        }
        .interactiveDismissDisabled(session.model.isSaving)
        .sheet(item: Binding(
            get: { session.presentation.presentedChild },
            set: { value in
                if case nil = value, let dismissalID { session.hideChild(dismissalID) }
            }),
            onDismiss: {
                if let dismissalID { session.childDidDismiss(dismissalID) }
            }) { child in
                switch child.destination {
                case .create:
                    PinkhaResearchQuestionEditor(model: session.model, expected: nil)
                        .id(child.id)
                case .edit(let question):
                    PinkhaResearchQuestionEditor(model: session.model, expected: question)
                        .id(child.id)
                case .review(let question):
                    PinkhaResearchQuestionReviewView(model: session.model, question: question)
                        .id(child.id)
                        .presentationDetents([.large])
                }
            }
        .sheet(item: Binding(
            get: { session.questionStudy?.presentation },
            set: { value in
                if case nil = value, let studySession, let studyDismissalID {
                    session.hideStudyReview(studyDismissalID, session: studySession)
                }
            }), onDismiss: {
                if let studySession, let studyDismissalID {
                    session.studyReviewDidDismiss(studyDismissalID, session: studySession)
                }
            }) { _ in
                if let studySession { PinkhaResearchQuestionStudyView(session: studySession) }
            }
        .accessibilityIdentifier("pinkha-block-questions")
    }

    private var filterControls: some View {
        Section {
            TextField(tr("חיפוש בקושיה או בתירוץ", "Search question or resolution"),
                      text: Binding(get: { session.searchText }, set: session.setSearchText))
                .textInputAutocapitalization(.never)
                .autocorrectionDisabled()
                .accessibilityIdentifier("pinkha-block-questions-query")
            Picker(tr("סוג קושיה", "Question kind"),
                   selection: Binding(get: { session.questionKind }, set: session.setQuestionKind)) {
                Text(tr("כל הסוגים", "All kinds")).tag(Optional<PinkhaQuestionKind>.none)
                ForEach(PinkhaQuestionKind.allCases, id: \.self) { kind in
                    Text(PinkhaResearchQuestionKindText.label(kind, hebrew: he)).tag(Optional(kind))
                }
            }
            .pickerStyle(.menu)
            .accessibilityIdentifier("pinkha-block-questions-kind")
            Toggle(tr("הצגת קושיות שנפתרו", "Show resolved questions"),
                   isOn: Binding(get: { session.includesResolved }, set: session.setIncludesResolved))
                .accessibilityIdentifier("pinkha-block-questions-resolved")
            if session.hasFilters {
                Button(tr("ניקוי המסננים", "Clear filters"), action: session.resetFilters)
                    .accessibilityIdentifier("pinkha-block-questions-clear-filters")
            }
        } header: {
            Text(tr("סינון קושיות הבלוק", "Filter block questions"))
        } footer: {
            Text(tr("הסינון מקומי לבלוק הנבחר ואינו משנה את מסנני לוח הסוגיה.",
                    "These filters apply to the selected block and do not change the study board's filters."))
        }
        .disabled(!session.canChangeFilters)
    }

    @ViewBuilder
    private func questionSection(_ rows: [PinkhaResearchBlockQuestions.Row], title: String, count: Int) -> some View {
        if !rows.isEmpty {
            Section("\(title) · \(count)") {
                ForEach(rows) { row in
                    VStack(alignment: .leading, spacing: 8) {
                        Button { session.review(row) } label: {
                            VStack(alignment: .leading, spacing: 4) {
                                Text(row.question.text)
                                    .font(.body)
                                    .foregroundStyle(Color.Text.primary)
                                    .lineLimit(3)
                                    .fixedSize(horizontal: false, vertical: true)
                                Text(PinkhaResearchQuestionKindText.label(row.question.kind, hebrew: he)
                                    + " · " + (row.question.state == .resolved ? tr("נפתר", "Resolved") : tr("פתוח", "Open")))
                                    .font(.caption)
                                    .foregroundStyle(Color.Text.secondary)
                            }
                            .frame(maxWidth: .infinity, alignment: .leading)
                        }
                        .buttonStyle(.plain)
                        .disabled(!session.canInteract)
                        .accessibilityLabel(tr("עיון בקושיה", "Review question") + ": " + row.question.text)
                        .accessibilityIdentifier("pinkha-block-question-review-" + row.id.uuidString)
                        Button(tr("לימוד מהקושיה הזאת", "Study from this question")) { session.startStudy(at: row.id) }
                            .buttonStyle(.borderless)
                            .disabled(!session.canInteract)
                            .accessibilityIdentifier("pinkha-block-question-study-from-" + row.id.uuidString)
                        Button(tr("עריכת הקושיה והתירוץ", "Edit question and resolution")) { session.edit(row) }
                            .buttonStyle(.borderless)
                            .disabled(!session.canInteract || !session.model.canEdit())
                            .accessibilityIdentifier("pinkha-block-question-edit-" + row.id.uuidString)
                    }
                }
            }
        }
    }
}
