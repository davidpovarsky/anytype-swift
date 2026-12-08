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
                    Button(tr("סגירה", "Close")) { dismiss() }
                }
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
            load.discard()
        }
        .accessibilityIdentifier("pinkha-source-questions")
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
                        Button(tr("מעבר למקום במסמך", "Go to location in document")) {
                            navigate(to: row, review: false)
                        }
                        .accessibilityIdentifier("pinkha-source-question-open")
                    }
                    .buttonStyle(.borderless)
                    .disabled(navigationID != nil || model.isLoading)
                }
                if projection.unavailableRecordCount > 0 {
                    AnytypeText(tr("חלק מקישורי המקור אינם זמינים לבדיקה. ייתכן שחסרות קושיות בתצוגה.",
                                   "Some source links are unavailable to review. Questions may be missing from this view."),
                                style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                        .accessibilityIdentifier("pinkha-source-questions-incomplete")
                }
                Button(tr("רענון הקישורים", "Refresh links")) { retryQuestions() }
                    .disabled(navigationID != nil || model.isLoading)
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
        guard navigationID == nil, let visible = activeQuestions,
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
                guard navigationID == operationID, load.input == input,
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
        load.discard(for: load.input, error: error)
    }
}
