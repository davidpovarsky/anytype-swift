import SwiftUI
import PinkhaKit
import TorahInspectorCore

/// Explicit review of current-document questions linked to the collected group.
/// The existing QuestionReview and native question route remain the consumers.
struct PinkhaResearchTopicQuestionsView: View {
    let model: PinkhaResearchWorkspaceModel
    @Environment(\.dismiss) private var dismiss
    @Environment(\.locale) private var locale
    @State private var state = PinkhaResearchTopicQuestionsState()
    @State private var workID: UUID?
    @State private var workTask: Task<Void, Never>?
    @State private var reviewingQuestion: PinkhaOpenQuestion?
    @State private var query = ""
    @State private var questionKind: PinkhaQuestionKind?
    @State private var includesResolved = true
    @State private var sourceID: UUID?
    @State private var questionStudy: PinkhaResearchQuestionStudySession?
    @State private var questionStudyEditor: PinkhaResearchQuestionStudy.Editor?
    @State private var showsQuestionEditor = false
    @State private var editingQuestion: PinkhaOpenQuestion?

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }

    private var activeQuestions: PinkhaResearchTopicQuestions? {
        guard let projection = state.projection,
              (try? model.validateTopicQuestionsSnapshot(projection.input)) != nil else { return nil }
        return projection
    }

    private var canPresentQuestion: Bool {
        reviewingQuestion == nil && !showsQuestionEditor && questionStudyEditor == nil
            && (questionStudy == nil || questionStudy?.isClosed == true)
    }

    var body: some View {
        let projection = activeQuestions
        let studySession = questionStudy
        let studyDismissalID = studySession?.state.reviewID
        let studyEditor = questionStudyEditor
        NavigationStack {
            List {
                Section {
                    AnytypeText(model.groupFilter.isEmpty ? tr("כל המקורות שנאספו", "All collected sources")
                        : model.groupFilter, style: .bodyRegular)
                        .textSelection(.enabled)
                    AnytypeText(tr("\(model.topicSources.count) מקורות בקבוצה",
                                   "\(model.topicSources.count) captures in this group"), style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                    Button(tr(projection == nil ? "קריאת הקושיות המקושרות" : "רענון הקישורים",
                              projection == nil ? "Read linked questions" : "Refresh links")) { readQuestions() }
                        .disabled(state.isLoading || state.isOpening || model.isLoading || model.isSaving
                                  || model.topicSources.isEmpty || !canPresentQuestion)
                        .accessibilityIdentifier("pinkha-topic-questions-read")
                    if state.isLoading || state.isOpening {
                        ProgressView(state.isOpening ? tr("בודק את הקושיה…", "Checking question…")
                            : tr("קורא קישורים…", "Reading links…"))
                        Button(tr("ביטול הקריאה", "Cancel read")) { retire() }
                            .accessibilityIdentifier("pinkha-topic-questions-cancel")
                    }
                } footer: {
                    Text(tr("הקריאה כוללת את כל הקושיות המקושרות במסמך, לרבות קושיות שנפתרו. המסננים המקומיים למטה משפיעים על הרשימה בלבד; מסנני הלוח אינם מועתקים לכאן. קישור למסמך כולו חל על כל קושיותיו; ההתאמה היא למראה המקום, ולא למהדורה מסוימת.",
                            "The read includes all linked questions in this document, including resolved questions. The local filters below affect only this list; the board's filters are not copied here. A document-wide link applies to every question; matching uses the canonical reference, not a particular edition."))
                }
                if let projection {
                    filters(projection)
                    questions(projection)
                    coverage(projection)
                } else if !state.isLoading {
                    Section {
                        AnytypeText(state.error.map { PinkhaResearchErrorText.message($0, hebrew: he) }
                            ?? tr("בחר קריאה כדי לבדוק את הקישורים של קבוצת המקורות הנוכחית.",
                                  "Choose Read to check the current collected group's links."),
                            style: .bodyRegular)
                            .foregroundStyle(Color.Text.secondary)
                            .accessibilityIdentifier("pinkha-topic-questions-unavailable")
                    }
                }
            }
            .listStyle(.insetGrouped)
            .navigationTitle(tr("קושיות של קבוצת המקורות", "Collected group's questions"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(tr("סגירה", "Close")) { retire(); questionStudy?.retire(); dismiss() }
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
            .sheet(item: $reviewingQuestion, onDismiss: {
                // Preserve the original review/save lifetime. Dismissal requests
                // a fresh read; it is never treated as a successful write.
                retire()
                Task { await model.reload() }
            }) { question in
                PinkhaResearchQuestionReviewView(model: model, question: question)
            }
        }
        .presentationDetents([.medium, .large])
        .onChange(of: state.projection?.id) { _, _ in resetFilters() }
        .onChange(of: model.sourceSnapshotID) { _, _ in retire() }
        .onChange(of: model.questionTopicInput?.questionSnapshotID) { _, _ in retire() }
        .onChange(of: Data(model.groupFilter.utf8)) { _, _ in retire() }
        .onChange(of: model.isLoading) { _, value in if value { retire() } }
        .onChange(of: model.isSaving) { _, value in if value { retire() } }
        .onReceive(NotificationCenter.default.publisher(for: .torahInspectorRelatedDocumentsAccessDidChange)) {
            guard let sender = $0.object as? TorahInspectorRepository,
                  sender === model.inspectorRepository else { return }
            let error = ($0.userInfo?["reason"] as? String)
                .flatMap(TorahRelatedDocumentsAccessError.init(rawValue:)) ?? .invalidated
            retire(error: error)
            questionStudy?.retire()
        }
        .onDisappear { retire(); questionStudy?.retire() }
        .accessibilityIdentifier("pinkha-topic-questions")
    }

    @ViewBuilder
    private func filters(_ projection: PinkhaResearchTopicQuestions) -> some View {
        Section {
            TextField(tr("חיפוש בקושיה או בתירוץ", "Search question or resolution"), text: $query)
                .accessibilityIdentifier("pinkha-topic-questions-query")
            Picker(tr("סוג קושיה", "Question kind"), selection: $questionKind) {
                Text(tr("כל הסוגים", "All kinds")).tag(Optional<PinkhaQuestionKind>.none)
                ForEach(PinkhaQuestionKind.allCases, id: \.rawValue) { kind in
                    Text(PinkhaResearchQuestionKindText.label(kind, hebrew: he)).tag(Optional(kind))
                }
            }
            .accessibilityIdentifier("pinkha-topic-questions-kind")
            Toggle(tr("כולל קושיות שנפתרו", "Include resolved questions"), isOn: $includesResolved)
                .accessibilityIdentifier("pinkha-topic-questions-resolved")
            Picker(tr("לכידת מקור", "Source capture"), selection: $sourceID) {
                Text(tr("כל המקורות בקבוצה", "All captures in group")).tag(Optional<UUID>.none)
                ForEach(Array(projection.input.sources.enumerated()), id: \.element.id) { ordinal, source in
                    Text(sourceLabel(source, ordinal: ordinal)).tag(Optional(source.id))
                }
            }
            .accessibilityIdentifier("pinkha-topic-questions-source")
            Button(tr("איפוס המסננים המקומיים", "Clear local filters")) { resetFilters() }
                .disabled(query.isEmpty && questionKind == nil && includesResolved && sourceID == nil)
                .accessibilityIdentifier("pinkha-topic-questions-clear-filters")
        } header: {
            Text(tr("סינון הרשימה הזאת", "Filter this list"))
        } footer: {
            Text(tr("החיפוש בודק את טקסט הקושיה והתירוץ. בחירת מקור מסננת לפי הלכידה שנבחרה, ושומרת גם את שאר המקורות התואמים בכל קושיה. נתוני הכיסוי וכל הקישורים נשארים מלאים; פתיחת קושיה בודקת אותם מחדש.",
                    "Search matches question and resolution text. Selecting a capture filters by that saved capture and keeps the other matching sources on each question. Coverage and link data remain complete; opening a question checks them again."))
        }
        .disabled(state.isOpening || state.isLoading || model.isLoading || model.isSaving
                  || !canPresentQuestion)
    }

    private func resetFilters() {
        query = ""
        questionKind = nil
        includesResolved = true
        sourceID = nil
    }

    @ViewBuilder
    private func questions(_ projection: PinkhaResearchTopicQuestions) -> some View {
        let visibleRows = projection.filteredRows(query: query, questionKind: questionKind,
                                                   includesResolved: includesResolved, sourceID: sourceID)
        Section(tr("קושיות מקושרות במסמך", "Linked questions in this document")) {
            AnytypeText(tr("\(visibleRows.count) מתוך \(projection.rows.count) קושיות מקושרות",
                           "\(visibleRows.count) of \(projection.rows.count) linked questions"), style: .caption1Regular)
                .foregroundStyle(Color.Text.secondary)
                .accessibilityIdentifier("pinkha-topic-questions-filter-count")
            if !visibleRows.isEmpty {
                Button(tr("לימוד קושיות הקבוצה המוצגות", "Study displayed group questions")) {
                    startStudy()
                }
                .disabled(state.isOpening || state.isLoading || model.isLoading || model.isSaving
                          || !canPresentQuestion)
                .accessibilityIdentifier("pinkha-topic-questions-start-study")
                AnytypeText(tr("הסבב שומר את הקושיות המוצגות בסדר הזה, כולל בחירת לכידת המקור. רענון בסבב מעדכן את תוכנן ואת זמינותן בלי להוסיף קושיות או לעקוב אחר שינויים בקישורי הקבוצה.",
                               "The working set captures the displayed questions in this order, including the selected capture filter. Refreshing it updates their content and availability without adding questions or following changes to the group's links."),
                            style: .caption1Regular)
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityIdentifier("pinkha-topic-questions-study-scope")
            }
            if projection.rows.isEmpty {
                AnytypeText(tr("לא נמצאו קושיות מקושרות בקריאה הזאת.",
                               "No linked questions were found in this read."), style: .bodyRegular)
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityIdentifier("pinkha-topic-questions-empty")
            } else if visibleRows.isEmpty {
                AnytypeText(tr("אין קושיות התואמות למסננים המקומיים. אפשר לשנות אותם או לאפס את הסינון.",
                               "No questions match the local filters. Change them or clear the filters."), style: .bodyRegular)
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityIdentifier("pinkha-topic-questions-filter-empty")
            }
            ForEach(visibleRows) { row in
                VStack(alignment: .leading, spacing: 8) {
                    AnytypeText(row.question.text, style: .bodyRegular).lineLimit(4)
                    AnytypeText(PinkhaResearchQuestionKindText.label(row.question.kind, hebrew: he)
                        + " · " + (row.question.state == .resolved ? tr("נפתר", "Resolved") : tr("פתוח", "Open")),
                        style: .caption1Regular).foregroundStyle(Color.Text.secondary)
                    ForEach(row.matches) { match in
                        if let source = projection.input.groupInput.source(for: match.sourceID) {
                            VStack(alignment: .leading, spacing: 2) {
                                AnytypeText(sourceLabel(source, ordinal: match.sourceOrdinal), style: .caption1Regular)
                                AnytypeText(match.scopes.map(scopeLabel).joined(separator: " · "),
                                            style: .caption1Regular)
                            }
                            .foregroundStyle(Color.Text.secondary)
                        }
                    }
                    Button(tr("הקושיה והתירוץ המלאים", "Full question and resolution")) {
                        navigate(to: row, review: true)
                    }
                    .accessibilityIdentifier("pinkha-topic-question-review")
                    Button(tr("לימוד מהקושיה הזאת", "Study from this question")) {
                        startStudy(at: row.id)
                    }
                    .accessibilityIdentifier("pinkha-topic-question-study-from")
                    Button(tr("מעבר למקום במסמך", "Go to location in document")) {
                        navigate(to: row, review: false)
                    }
                    .accessibilityIdentifier("pinkha-topic-question-open")
                }
                .buttonStyle(.borderless)
                .disabled(state.isOpening || state.isLoading || model.isLoading || model.isSaving
                          || !canPresentQuestion)
            }
        }
    }

    @ViewBuilder
    private func coverage(_ projection: PinkhaResearchTopicQuestions) -> some View {
        Section {
            ForEach(projection.coverage) { coverage in
                if let source = projection.input.groupInput.source(for: coverage.sourceID) {
                    VStack(alignment: .leading, spacing: 4) {
                        AnytypeText(sourceLabel(source, ordinal: coverage.sourceOrdinal), style: .caption1Regular)
                        AnytypeText(tr("\(coverage.questionCount) קושיות מקושרות",
                                       "\(coverage.questionCount) linked questions"), style: .caption1Regular)
                        if coverage.unavailableRecordCount > 0 {
                            AnytypeText(tr("\(coverage.unavailableRecordCount) קישורים אינם זמינים לבדיקה עבור מקור זה. ייתכן שחסרות קושיות.",
                                           "\(coverage.unavailableRecordCount) links cannot be reviewed for this capture. Questions may be missing."),
                                        style: .caption1Regular)
                                .accessibilityIdentifier("pinkha-topic-questions-incomplete")
                        }
                    }
                    .foregroundStyle(Color.Text.secondary)
                }
            }
        } header: {
            Text(tr("המקורות שנבדקו", "Captures checked"))
        } footer: {
            Text(tr("הסדר והמקורות החוזרים נשמרים. ספירת קישורים שאינם זמינים היא לכל מקור בנפרד. הבדיקה מוגבלת למסמך הזה.",
                    "Capture order and repeated sources are preserved. Unavailable links are counted separately for each capture. This review covers only this document."))
        }
    }

    private func sourceLabel(_ source: PinkhaCollectedSource, ordinal: Int) -> String {
        let edition = source.sourceContext?.editionID ?? source.excerpt?.versionTitle
        return "\(ordinal + 1). " + source.title(prefersHebrew: he)
            + " · " + source.association.providerID
            + (edition.map { " · " + $0 } ?? "")
    }

    private func scopeLabel(_ scope: PinkhaResearchSourceQuestions.Scope) -> String {
        switch scope {
        case .document: tr("קישור למסמך כולו", "Linked to whole document")
        case .block: tr("קישור לבלוק הקושיה", "Linked to question's block")
        case .excerpt: tr("קישור לקטע המסומן", "Linked to marked excerpt")
        }
    }

    private func readQuestions() {
        retire()
        let input: PinkhaResearchTopicQuestions.Input
        do { input = try model.topicQuestionsInput() }
        catch { state.discard(error: error); return }
        let request = state.begin(input)
        let operation = UUID()
        workID = operation
        workTask = Task {
            defer { finishWork(operation) }
            do {
                let projection = try await model.topicQuestions(for: input)
                try Task.checkCancellation()
                guard workID == operation else { return }
                try model.validateTopicQuestionsInput(input)
                state.complete(request, projection: projection)
            } catch {
                guard workID == operation else { return }
                state.fail(request, error: error is CancellationError ? nil : error)
            }
        }
    }

    private func navigate(to row: PinkhaResearchTopicQuestions.Row, review: Bool) {
        guard !state.isOpening, !state.isLoading, canPresentQuestion,
              let visible = activeQuestions else { return }
        let request: PinkhaResearchTopicQuestionsState.ActionRequest
        do {
            try model.validateTopicQuestionsInput(visible.input)
            request = try state.beginAction(row)
        } catch { retire(error: error); return }
        let operation = UUID()
        workID = operation
        workTask = Task {
            defer { finishWork(operation) }
            do {
                let current = try await model.topicQuestions(for: request.input)
                try Task.checkCancellation()
                guard workID == operation, canPresentQuestion, state.accepts(request) else { return }
                try model.validateTopicQuestionsInput(request.input)
                guard let question = try state.completeAction(request, fresh: current) else { return }
                // No suspension between the current owner/payload check and the
                // unchanged original review/native question route.
                if review { reviewingQuestion = question }
                else { model.openQuestion(question) }
            } catch {
                guard workID == operation else { return }
                state.failAction(request, error: error is CancellationError ? nil : error)
            }
        }
    }

    private func startStudy(at questionID: UUID? = nil) {
        guard !state.isOpening, !state.isLoading, canPresentQuestion,
              let visible = activeQuestions else { return }
        let selection: PinkhaResearchTopicQuestions.StudyRequest
        let action: PinkhaResearchTopicQuestionsState.ActionRequest
        do {
            try model.validateTopicQuestionsInput(visible.input)
            selection = try visible.prepareStudy(query: query, questionKind: questionKind,
                includesResolved: includesResolved, sourceID: sourceID, startingAt: questionID)
            guard let row = visible.rows.first(where: { $0.id == selection.startingQuestionID }) else {
                throw PinkhaResearchError.missingItem
            }
            // Reuse the original once-only action and busy state. A replacement
            // read or retirement invalidates this admission before any await.
            action = try state.beginAction(row)
        } catch { retire(error: error); return }
        let operation = UUID()
        workID = operation
        workTask = Task {
            defer { finishWork(operation) }
            do {
                let current = try await model.topicQuestions(for: action.input)
                try Task.checkCancellation()
                guard workID == operation, canPresentQuestion, state.accepts(action) else { return }
                try model.validateTopicQuestionsInput(action.input)
                let study = try current.study(for: selection)
                guard try state.completeAction(action, fresh: current) != nil else { return }
                // No suspension between original action consumption and handing
                // the captured questions to the unchanged original study owner.
                questionStudy = PinkhaResearchQuestionStudySession(model: model, state: study)
            } catch {
                guard workID == operation else { return }
                state.failAction(action, error: error is CancellationError ? nil : error)
            }
        }
    }

    /// The original review's actual dismissal and second authorized read admit
    /// its editor. A binding update or cancellation cannot stand in for that.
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

    private func finishWork(_ operation: UUID) {
        guard workID == operation else { return }
        workID = nil
        workTask = nil
    }

    /// Retire only this list's pending entry/read. The existing Study session
    /// owns its captured refresh and acknowledged writes; model reload/save
    /// notifications must not cancel that original continuation.
    private func retire(error: (any Error)? = nil) {
        workID = nil
        workTask?.cancel()
        workTask = nil
        state.discard(error: error)
    }
}
