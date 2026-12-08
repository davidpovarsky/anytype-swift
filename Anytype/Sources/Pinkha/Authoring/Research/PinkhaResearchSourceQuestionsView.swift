import SwiftUI
import PinkhaKit
import TorahInspectorCore

/// Reverse navigation inside this document, using the same original canonical
/// read and question routes as the study workspace.
struct PinkhaResearchSourceQuestionsView: View {
    let model: PinkhaResearchWorkspaceModel
    let source: PinkhaCollectedSource
    @Environment(\.dismiss) private var dismiss
    @Environment(\.locale) private var locale
    @State private var load = PinkhaResearchSourceQuestionsLoadState()
    @State private var retry = UUID()
    @State private var navigationID: UUID?
    @State private var navigationTask: Task<Void, Never>?
    @State private var reviewingQuestion: PinkhaOpenQuestion?
    @State private var query = ""
    @State private var includesResolved = true
    @State private var questionKind: PinkhaQuestionKind?
    @State private var questionStudy: PinkhaResearchQuestionStudySession?
    @State private var questionStudyEditor: PinkhaResearchQuestionStudy.Editor?
    @State private var showsQuestionEditor = false
    @State private var editingQuestion: PinkhaOpenQuestion?

    private struct ReadID: Hashable {
        let snapshotID: UUID?
        let retry: UUID
    }

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }

    private var activeQuestions: PinkhaResearchSourceQuestions? {
        guard let input = load.input, (try? model.validateSourceQuestionsSnapshot(input)) != nil else { return nil }
        return load.projection
    }

    var body: some View {
        let studySession = questionStudy
        let studyDismissalID = studySession?.state.reviewID
        let studyEditor = questionStudyEditor
        NavigationStack {
            List {
                Section {
                    AnytypeText(source.title(prefersHebrew: he), style: .bodyRegular)
                        .textSelection(.enabled)
                        .fixedSize(horizontal: false, vertical: true)
                    AnytypeText(source.association.providerID + " · " + source.association.canonicalKey,
                                style: .caption1Regular)
                        .textSelection(.enabled)
                        .foregroundStyle(Color.Text.secondary)
                } footer: {
                    Text(tr("הקישורים למראה המקום במסמך הנוכחי. קישור למסמך כולו חל על כל הקושיות שבמסמך.",
                            "Links for this reference in the current document. A document-wide link applies to every question in that document."))
                }
                filterControls
                linkedQuestions
            }
            .listStyle(.insetGrouped)
            .navigationTitle(tr("קושיות על המקור", "Questions linked to source"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(tr("סגירה", "Close")) {
                        cancelNavigation()
                        questionStudy?.retire()
                        dismiss()
                    }
                }
            }
            .sheet(isPresented: $showsQuestionEditor, onDismiss: {
                questionEditorDidDismiss(studyEditor, session: studySession)
            }) {
                PinkhaResearchQuestionEditor(model: model, expected: editingQuestion)
            }
            .sheet(item: Binding(
                get: { questionStudy?.presentation },
                set: { value in
                    if case nil = value, let studyDismissalID, questionStudy === studySession {
                        studySession?.hideReview(studyDismissalID)
                    }
                }), onDismiss: {
                    questionStudyDidDismiss(studyDismissalID, session: studySession)
                }) { _ in
                    if let studySession { PinkhaResearchQuestionStudyView(session: studySession) }
                }
            .sheet(item: $reviewingQuestion, onDismiss: { Task { await model.reload() } }) { question in
                PinkhaResearchQuestionReviewView(model: model, question: question)
            }
        }
        .presentationDetents([.medium, .large])
        .task(id: ReadID(snapshotID: model.questionTopicInput?.questionSnapshotID, retry: retry)) {
            await reloadQuestions()
        }
        .onReceive(NotificationCenter.default.publisher(for: .torahInspectorRelatedDocumentsAccessDidChange)) {
            accessDidChange($0)
        }
        .onDisappear {
            cancelNavigation()
            questionStudy?.retire()
            load.discard()
        }
        .accessibilityIdentifier("pinkha-source-questions")
    }

    private var canPresentQuestion: Bool {
        reviewingQuestion == nil && !showsQuestionEditor && questionStudyEditor == nil
            && (questionStudy == nil || questionStudy?.isClosed == true)
    }

    private var hasFilters: Bool {
        query.contains { !$0.isWhitespace } || !includesResolved || questionKind != nil
    }

    private var filterControls: some View {
        Section {
            TextField(tr("חיפוש בקושיה או בתירוץ", "Search question or resolution"),
                      text: Binding(get: { query }, set: { value in
                          cancelNavigation()
                          query = value
                      }))
                .textInputAutocapitalization(.never)
                .autocorrectionDisabled()
                .accessibilityIdentifier("pinkha-source-questions-query")
            Picker(tr("סוג קושיה", "Question kind"),
                   selection: Binding(get: { questionKind }, set: { value in
                       cancelNavigation()
                       questionKind = value
                   })) {
                Text(tr("כל הסוגים", "All kinds")).tag(Optional<PinkhaQuestionKind>.none)
                ForEach(PinkhaQuestionKind.allCases, id: \.self) { kind in
                    Text(PinkhaResearchQuestionKindText.label(kind, hebrew: he))
                        .tag(Optional(kind))
                }
            }
            .pickerStyle(.menu)
            .accessibilityIdentifier("pinkha-source-questions-kind")
            Toggle(tr("הצגת קושיות שנפתרו", "Show resolved questions"),
                   isOn: Binding(get: { includesResolved }, set: { value in
                       cancelNavigation()
                       includesResolved = value
                   }))
                .accessibilityIdentifier("pinkha-source-questions-resolved")
            if hasFilters {
                Button(tr("ניקוי המסננים", "Clear filters")) {
                    cancelNavigation()
                    query = ""
                    includesResolved = true
                    questionKind = nil
                }
                .accessibilityIdentifier("pinkha-source-questions-clear-filters")
            }
        } header: {
            Text(tr("סינון קושיות המקור", "Filter this source's questions"))
        } footer: {
            Text(tr("המסננים המקומיים חלים רק על הקושיות המקושרות למקור הזה במסמך הנוכחי. הם נפרדים ממסנני הלוח.",
                    "These local filters apply only to this source's linked questions in the current document. They are separate from the board filters."))
        }
    }

    @ViewBuilder
    private var linkedQuestions: some View {
        Section(tr("קושיות במסמך", "Questions in this document")) {
            if load.isLoading {
                ProgressView(tr("טוען קושיות…", "Loading questions…"))
                    .accessibilityIdentifier("pinkha-source-questions-loading")
            } else if let projection = activeQuestions {
                let visibleRows = projection.filteredRows(query: query, includesResolved: includesResolved,
                                                          kind: questionKind)
                AnytypeText(tr("מוצגות \(visibleRows.count) מתוך \(projection.rows.count) קושיות מקושרות.",
                               "Showing \(visibleRows.count) of \(projection.rows.count) linked questions."),
                            style: .caption1Regular)
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityIdentifier("pinkha-source-questions-filter-count")
                if !visibleRows.isEmpty {
                    Button(tr("לימוד הקושיות המוצגות", "Study displayed questions")) {
                        startStudy()
                    }
                    .disabled(navigationID != nil || model.isLoading || !canPresentQuestion)
                    .accessibilityIdentifier("pinkha-source-questions-start-study")
                    AnytypeText(tr("הסבב יכלול את הקושיות שמוצגות עכשיו, בסדר הזה. רענון בסבב מעדכן את תוכנן בלי להוסיף קושיות לקבוצה.",
                                   "The working set captures the questions shown now, in this order. Refreshing it updates their content without adding questions to the set."),
                                style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                        .accessibilityIdentifier("pinkha-source-questions-study-scope")
                }
                if projection.rows.isEmpty && projection.unavailableRecordCount == 0 {
                    AnytypeText(tr("לא נמצאו קושיות המקושרות למקור הזה במסמך הנוכחי.",
                                   "No questions linked to this source were found in the current document."),
                                style: .bodyRegular)
                        .foregroundStyle(Color.Text.secondary)
                        .accessibilityIdentifier("pinkha-source-questions-empty")
                } else if !projection.rows.isEmpty && visibleRows.isEmpty {
                    AnytypeText(tr("אין קושיות התואמות למסננים המקומיים. אפשר לנקות אותם כדי לראות את כל הקושיות המקושרות.",
                                   "No questions match these local filters. Clear them to see all linked questions."),
                                style: .bodyRegular)
                        .foregroundStyle(Color.Text.secondary)
                        .accessibilityIdentifier("pinkha-source-questions-filter-empty")
                }
                ForEach(visibleRows) { row in
                    VStack(alignment: .leading, spacing: 8) {
                        AnytypeText(row.question.text, style: .bodyRegular)
                            .lineLimit(4)
                        AnytypeText(PinkhaResearchQuestionKindText.label(row.question.kind, hebrew: he)
                            + " · " + (row.question.state == .resolved ? tr("נפתר", "Resolved") : tr("פתוח", "Open")),
                            style: .caption1Regular)
                            .foregroundStyle(Color.Text.secondary)
                        AnytypeText(row.scopes.map(scopeLabel).joined(separator: " · "), style: .caption1Regular)
                            .foregroundStyle(Color.Text.secondary)
                        Button(tr("הקושיה והתירוץ המלאים", "Full question and resolution")) {
                            navigate(to: row, review: true)
                        }
                        .accessibilityIdentifier("pinkha-source-question-review")
                        Button(tr("לימוד מהקושיה הזאת", "Study from this question")) {
                            startStudy(at: row.id)
                        }
                        .accessibilityIdentifier("pinkha-source-question-study-from")
                        Button(tr("מעבר למקום במסמך", "Go to location in document")) {
                            navigate(to: row, review: false)
                        }
                        .accessibilityIdentifier("pinkha-source-question-open")
                    }
                    .buttonStyle(.borderless)
                    .disabled(navigationID != nil || model.isLoading || !canPresentQuestion)
                }
                if projection.unavailableRecordCount > 0 {
                    AnytypeText(tr("חלק מקישורי המקור אינם זמינים לבדיקה. ייתכן שחסרות קושיות בתצוגה.",
                                   "Some source links are unavailable to review. Questions may be missing from this view."),
                                style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                        .accessibilityIdentifier("pinkha-source-questions-incomplete")
                }
                Button(tr("רענון הקישורים", "Refresh links")) { retryQuestions() }
                    .disabled(navigationID != nil || model.isLoading || !canPresentQuestion)
                    .accessibilityIdentifier("pinkha-source-questions-refresh")
            } else {
                AnytypeText(load.error.map { PinkhaResearchErrorText.message($0, hebrew: he) }
                    ?? tr("הקושיות אינן זמינות. סגור את החלון ורענן את הלוח לפני ניסיון נוסף.",
                          "Questions are unavailable. Close this view and refresh the board before trying again."),
                    style: .bodyRegular)
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityIdentifier("pinkha-source-questions-unavailable")
                Button(tr("ניסיון נוסף", "Try again")) { retryQuestions() }
                    .disabled(model.isLoading)
                    .accessibilityIdentifier("pinkha-source-questions-retry")
            }
            if navigationID != nil {
                ProgressView(tr("פותח קושיה…", "Opening question…"))
                    .accessibilityIdentifier("pinkha-source-question-opening")
            }
        }
    }

    private func scopeLabel(_ scope: PinkhaResearchSourceQuestions.Scope) -> String {
        switch scope {
        case .document: tr("קישור למסמך כולו", "Linked to whole document")
        case .block: tr("קישור לבלוק של הקושיה", "Linked to question's block")
        case .excerpt: tr("קישור לקטע המסומן של הקושיה", "Linked to question's marked excerpt")
        }
    }

    private func reloadQuestions() async {
        guard !Task.isCancelled else { return }
        cancelNavigation()
        let input: PinkhaResearchSourceQuestions.Input
        do {
            input = try model.sourceQuestionsInput(for: source)
        } catch {
            load.discard(error: error)
            return
        }
        let request = load.begin(input)
        do {
            let projection = try await model.sourceQuestions(for: input)
            try Task.checkCancellation()
            load.complete(request, projection: projection)
        } catch {
            load.fail(request, error: error is CancellationError ? nil : error)
        }
    }

    private func retryQuestions() {
        cancelNavigation()
        load.discard()
        retry = UUID()
    }

    private func navigate(to row: PinkhaResearchSourceQuestions.Row, review: Bool) {
        guard navigationID == nil, canPresentQuestion, let visible = activeQuestions,
              (try? visible.question(for: row)) != nil else { return }
        let input = visible.input
        let operationID = UUID()
        navigationID = operationID
        navigationTask = Task {
            defer {
                if navigationID == operationID {
                    navigationID = nil
                    navigationTask = nil
                }
            }
            do {
                let current = try await model.sourceQuestions(for: input)
                let question = try current.question(for: row)
                try Task.checkCancellation()
                guard navigationID == operationID, canPresentQuestion, load.input == input,
                      let visible = activeQuestions else { return }
                _ = try visible.question(for: row)
                try model.validateSourceQuestionsInput(input)
                if review { reviewingQuestion = question }
                else { model.openQuestion(question) }
            } catch {
                guard navigationID == operationID else { return }
                load.discard(for: input, error: error is CancellationError ? nil : error)
            }
        }
    }

    private func startStudy(at questionID: UUID? = nil) {
        guard navigationID == nil, canPresentQuestion, let visible = activeQuestions else { return }
        let request: PinkhaResearchSourceQuestions.StudyRequest
        do {
            request = try visible.prepareStudy(query: query, includesResolved: includesResolved,
                                               kind: questionKind, startingAt: questionID)
        } catch {
            load.discard(for: visible.input, error: error)
            return
        }
        let operationID = UUID()
        navigationID = operationID
        navigationTask = Task {
            defer {
                if navigationID == operationID {
                    navigationID = nil
                    navigationTask = nil
                }
            }
            do {
                let current = try await model.sourceQuestions(for: request.input)
                let state = try current.study(for: request)
                try Task.checkCancellation()
                guard navigationID == operationID, canPresentQuestion,
                      load.input == request.input, activeQuestions != nil else { return }
                try model.validateSourceQuestionsInput(request.input)
                questionStudy = PinkhaResearchQuestionStudySession(model: model, state: state)
            } catch {
                guard navigationID == operationID else { return }
                load.discard(for: request.input, error: error is CancellationError ? nil : error)
            }
        }
    }

    /// Reuse the original actual dismissal -> second authorized read -> editor
    /// handoff. A binding write or a cancelled launch never presents an editor.
    private func questionStudyDidDismiss(_ presentationID: UUID?,
                                         session: PinkhaResearchQuestionStudySession?) {
        guard let presentationID, let session, questionStudy === session else { return }
        session.reviewDidDismiss(presentationID) { editor in
            guard questionStudy === session, !showsQuestionEditor, questionStudyEditor == nil,
                  reviewingQuestion == nil else { return false }
            editingQuestion = editor.input.question
            questionStudyEditor = editor
            showsQuestionEditor = true
            return true
        }
    }

    private func questionEditorDidDismiss(_ editor: PinkhaResearchQuestionStudy.Editor?,
                                          session: PinkhaResearchQuestionStudySession?) {
        guard let editor, let session, questionStudy === session,
              questionStudyEditor?.id == editor.id else { return }
        questionStudyEditor = nil
        editingQuestion = nil
        session.editorDidDismiss(editor.id)
    }

    private func cancelNavigation() {
        navigationID = nil
        navigationTask?.cancel()
        navigationTask = nil
    }

    private func accessDidChange(_ notification: Notification) {
        guard let sender = notification.object as? TorahInspectorRepository,
              sender === model.inspectorRepository else { return }
        let error = (notification.userInfo?["reason"] as? String)
            .flatMap(TorahRelatedDocumentsAccessError.init(rawValue:)) ?? .invalidated
        cancelNavigation()
        questionStudy?.retire()
        load.discard(for: load.input, error: error)
    }
}
