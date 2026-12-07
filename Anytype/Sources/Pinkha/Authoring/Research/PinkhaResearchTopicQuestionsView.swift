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

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }

    private var activeQuestions: PinkhaResearchTopicQuestions? {
        guard let projection = state.projection,
              (try? model.validateTopicQuestionsSnapshot(projection.input)) != nil else { return nil }
        return projection
    }

    var body: some View {
        let projection = activeQuestions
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
                                  || model.topicSources.isEmpty || reviewingQuestion != nil)
                        .accessibilityIdentifier("pinkha-topic-questions-read")
                    if state.isLoading || state.isOpening {
                        ProgressView(state.isOpening ? tr("בודק את הקושיה…", "Checking question…")
                            : tr("קורא קישורים…", "Reading links…"))
                        Button(tr("ביטול הקריאה", "Cancel read")) { retire() }
                            .accessibilityIdentifier("pinkha-topic-questions-cancel")
                    }
                } footer: {
                    Text(tr("כל הקושיות במסמך הנוכחי המקושרות למקורות שבקבוצה, לרבות קושיות שנפתרו. סינון החיפוש והסוג בלוח אינו חל כאן. קישור למסמך כולו חל על כל קושיותיו; ההתאמה היא למראה המקום, ולא למהדורה מסוימת.",
                            "All questions in the current document linked to this group's sources, including resolved questions. The board's search and kind filters do not apply here. A document-wide link applies to every question; matching uses the canonical reference, not a particular edition."))
                }
                if let projection {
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
                    Button(tr("סגירה", "Close")) { retire(); dismiss() }
                }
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
        }
        .onDisappear { retire() }
        .accessibilityIdentifier("pinkha-topic-questions")
    }

    @ViewBuilder
    private func questions(_ projection: PinkhaResearchTopicQuestions) -> some View {
        Section(tr("קושיות מקושרות במסמך", "Linked questions in this document")) {
            if projection.rows.isEmpty {
                AnytypeText(tr("לא נמצאו קושיות מקושרות בקריאה הזאת.",
                               "No linked questions were found in this read."), style: .bodyRegular)
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityIdentifier("pinkha-topic-questions-empty")
            }
            ForEach(projection.rows) { row in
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
                    Button(tr("מעבר למקום במסמך", "Go to location in document")) {
                        navigate(to: row, review: false)
                    }
                    .accessibilityIdentifier("pinkha-topic-question-open")
                }
                .buttonStyle(.borderless)
                .disabled(state.isOpening || state.isLoading || model.isLoading || model.isSaving
                          || reviewingQuestion != nil)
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
        guard !state.isOpening, !state.isLoading, reviewingQuestion == nil,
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
                guard workID == operation, reviewingQuestion == nil, state.accepts(request) else { return }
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

    private func finishWork(_ operation: UUID) {
        guard workID == operation else { return }
        workID = nil
        workTask = nil
    }

    private func retire(error: (any Error)? = nil) {
        workID = nil
        workTask?.cancel()
        workTask = nil
        state.discard(error: error)
    }
}
