import SwiftUI
import PinkhaKit
import TorahInspectorCore

/// Full, selectable question and resolution text is available without edit access.
/// The existing question editor and original row navigation remain separate.
struct PinkhaResearchQuestionReviewView: View {
    let model: PinkhaResearchWorkspaceModel
    let question: PinkhaOpenQuestion
    let study: PinkhaResearchQuestionStudyControls?

    init(model: PinkhaResearchWorkspaceModel, question: PinkhaOpenQuestion,
         study: PinkhaResearchQuestionStudyControls? = nil) {
        self.model = model
        self.question = question
        self.study = study
    }
    @Environment(\.dismiss) private var dismiss
    @Environment(\.locale) private var locale
    @State private var removal = PinkhaResearchQuestionRemoval()
    @State private var preparationError: Error?
    @State private var removalTask: Task<Void, Never>?
    @State private var sourceLoad = PinkhaResearchQuestionSourcesLoadState()
    @State private var sourceRetry = UUID()
    @State private var sourceNavigationID: UUID?
    @State private var sourceNavigationTask: Task<Void, Never>?

    private struct SourceReadID: Hashable {
        let snapshotID: UUID?
        let retry: UUID
    }

    private var activeSources: PinkhaResearchQuestionSources? {
        guard let input = sourceLoad.input, (try? model.validateQuestionSourcesInput(input)) != nil else { return nil }
        return sourceLoad.projection
    }

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }

    var body: some View {
        NavigationStack {
            Form {
                studyControls
                Section(tr("קושיה", "Question")) {
                    AnytypeText(question.text, style: .bodyRegular)
                        .textSelection(.enabled)
                        .fixedSize(horizontal: false, vertical: true)
                        .accessibilityIdentifier("pinkha-question-review-text")
                    AnytypeText(PinkhaResearchQuestionKindText.label(question.kind, hebrew: he),
                                style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                    AnytypeText(question.state == .resolved ? tr("נפתר", "Resolved") : tr("פתוח", "Open"),
                                style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                }
                Section(tr("תירוץ", "Resolution")) {
                    if question.resolution.isEmpty {
                        AnytypeText(tr("עדיין לא נשמר תירוץ.", "No resolution has been saved."),
                                    style: .bodyRegular)
                            .foregroundStyle(Color.Text.secondary)
                    } else {
                        AnytypeText(question.resolution, style: .bodyRegular)
                            .textSelection(.enabled)
                            .fixedSize(horizontal: false, vertical: true)
                            .accessibilityIdentifier("pinkha-question-review-resolution")
                    }
                }
                linkedSources
                if let error = removal.error ?? preparationError {
                    Section {
                        AnytypeText(PinkhaResearchErrorText.message(error, hebrew: he),
                                    style: .bodyRegular)
                            .foregroundStyle(Color.Text.secondary)
                        AnytypeText(tr("סגור את החלון ורענן את הלוח לפני ניסיון נוסף.",
                                       "Close this view and refresh the board before trying again."),
                                    style: .caption1Regular)
                            .foregroundStyle(Color.Text.secondary)
                    }
                    .accessibilityIdentifier("pinkha-question-removal-error")
                }
                Section {
                    Button(role: .destructive) {
                        guard !studyInteractionBlocked, removal.canBegin, model.canEdit(), !model.isSaving, !model.isLoading else { return }
                        cancelSourceNavigation()
                        do {
                            let request = try PinkhaResearchQuestionRemoval.Request(question: question)
                            preparationError = nil
                            removal.begin(request)
                        } catch {
                            preparationError = error
                        }
                    } label: {
                        Text(tr("הסרת הקושיה", "Remove question"))
                    }
                    .disabled(studyInteractionBlocked || !removal.canBegin || !model.canEdit() || model.isSaving || model.isLoading)
                    .accessibilityIdentifier("pinkha-question-remove")
                    if removal.isInFlight {
                        ProgressView(tr("מסיר את הקושיה…", "Removing question…"))
                            .accessibilityIdentifier("pinkha-question-removing")
                    }
                } footer: {
                    Text(tr("ההסרה כוללת את הקושיה והתירוץ שלה. הטקסט בבלוק והקשרים למקורות נשמרים.",
                            "Removal includes this question and its resolution. The block text and source links are preserved."))
                }
            }
            .navigationTitle(tr("הקושיה והתירוץ", "Question and resolution"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(tr("סגירה", "Close")) { dismiss() }
                        .disabled(removal.isInFlight)
                }
            }
            .confirmationDialog(tr("להסיר את הקושיה ואת התירוץ?", "Remove this question and its resolution?"),
                isPresented: Binding(
                    get: { removal.phase == .confirming },
                    set: { if !$0 { removal.cancelConfirmation() } }),
                titleVisibility: .visible, presenting: removal.request) { request in
                    Button(tr("הסרת הקושיה", "Remove question"), role: .destructive) {
                        guard !studyInteractionBlocked, removal.confirm(request) else { return }
                        removalTask = Task {
                            if await removal.perform(request, operation: { request in
                                try await model.removeQuestion(request)
                            }) {
                                if let removalCompleted = study?.removalCompleted {
                                    removalCompleted()
                                } else {
                                    dismiss()
                                }
                            }
                        }
                    }
                    .accessibilityIdentifier("pinkha-question-remove-confirm")
                    Button(tr("ביטול", "Cancel"), role: .cancel) {
                        removal.cancelConfirmation()
                    }
                } message: { _ in
                    Text(tr("פעולה זו מסירה רק את הקושיה שנבחרה. הבלוק המקורי לא יימחק.",
                            "This removes only the selected question. The original block will remain."))
                }
        }
        .interactiveDismissDisabled(removal.isInFlight)
        .presentationDetents([.medium, .large])
        .task(id: SourceReadID(snapshotID: model.questionTopicInput?.questionSnapshotID, retry: sourceRetry)) {
            await reloadSources()
        }
        .onReceive(NotificationCenter.default.publisher(for: .torahInspectorRelatedDocumentsAccessDidChange)) {
            sourceAccessDidChange($0)
        }
        .onDisappear {
            sourceLoad.discard()
            cancelSourceNavigation()
            removal.retire()
            removalTask?.cancel()
            removalTask = nil
        }
        .accessibilityIdentifier("pinkha-question-review")
    }


    private var studyInteractionBlocked: Bool {
        guard let study else { return false }
        return study.isBusy || !study.isCurrent || study.isMissing
    }

    @ViewBuilder
    private var studyControls: some View {
        if let study {
            Section {
                AnytypeText(tr("קושיה \(study.position) מתוך \(study.count)",
                               "Question \(study.position) of \(study.count)"), style: .bodyRegular)
                    .accessibilityIdentifier("pinkha-question-study-position")
                AnytypeText(tr("הסבב כולל את הקושיות שהוצגו בעת פתיחתו, בסדר המקורי שלהן.",
                               "This working set contains the questions displayed when it was opened, in their original order."),
                            style: .caption1Regular)
                    .foregroundStyle(Color.Text.secondary)
                if let showIndex = study.showIndex {
                    Button(tr("בחירת קושיה בסבב", "Choose a question"), systemImage: "list.number", action: showIndex)
                        .disabled(!study.isCurrent || study.isBusy)
                        .accessibilityIdentifier("pinkha-question-study-index")
                }
                HStack {
                    Button(tr("הקודמת", "Previous"), systemImage: "chevron.backward", action: study.previous)
                        .disabled(!study.hasPrevious || !study.isCurrent || study.isBusy)
                        .accessibilityIdentifier("pinkha-question-study-previous")
                    Spacer()
                    Button(tr("הבאה", "Next"), systemImage: "chevron.forward", action: study.next)
                        .disabled(!study.hasNext || !study.isCurrent || study.isBusy)
                        .accessibilityIdentifier("pinkha-question-study-next")
                }
                .buttonStyle(.borderless)
                Button(tr("למקום במסמך", "Go to document location"), action: study.open)
                    .disabled(studyInteractionBlocked)
                    .accessibilityIdentifier("pinkha-question-study-open")
                Button(tr("עריכת הקושיה והתירוץ", "Edit question and resolution"), action: study.edit)
                    .disabled(studyInteractionBlocked || !model.canEdit())
                    .accessibilityIdentifier("pinkha-question-study-edit")
                if let changeState = study.changeState {
                    Button(question.state == .resolved
                        ? tr("פתיחה מחדש", "Reopen")
                        : tr("סימון כנפתרה", "Resolve")) {
                        guard !studyInteractionBlocked, model.canEdit(),
                              !model.isSaving, !model.isLoading else { return }
                        cancelSourceNavigation()
                        changeState()
                    }
                    .disabled(studyInteractionBlocked || !model.canEdit() || model.isSaving || model.isLoading)
                    .accessibilityIdentifier("pinkha-question-study-change-state")
                }
                if study.isMissing {
                    AnytypeText(tr("הקושיה אינה קיימת בקריאה העדכנית. הטקסט האחרון שנקרא נשאר כאן לעיון.",
                                   "This question is absent from the current read. Its last accepted text remains available here."),
                                style: .bodyRegular).foregroundStyle(Color.Text.secondary)
                        .accessibilityIdentifier("pinkha-question-study-missing")
                } else if !study.isCurrent && !study.isSavingState {
                    AnytypeText(tr("הרשימה השתנתה או אינה זמינה. רענן את הסבב לפני מעבר או עריכה.",
                                   "The snapshot changed or is unavailable. Refresh this working set before navigating or editing."),
                                style: .bodyRegular).foregroundStyle(Color.Text.secondary)
                        .accessibilityIdentifier("pinkha-question-study-stale")
                }
                if study.missingCount > 0 {
                    AnytypeText(tr("\(study.missingCount) קושיות מן הסבב אינן קיימות בקריאה העדכנית.",
                                   "\(study.missingCount) questions in this working set are absent from the current read."),
                                style: .caption1Regular).foregroundStyle(Color.Text.secondary)
                }
                if let error = study.error {
                    AnytypeText(PinkhaResearchErrorText.message(error, hebrew: he), style: .bodyRegular)
                        .foregroundStyle(Color.Text.secondary)
                        .accessibilityIdentifier("pinkha-question-study-error")
                }
                if study.isSavingState {
                    ProgressView(tr("שומר את מצב הקושיה…", "Saving question status…"))
                        .accessibilityIdentifier("pinkha-question-study-saving-state")
                } else if study.isBusy {
                    ProgressView()
                }
                Button(tr("רענון הקושיות שבסבב", "Refresh this working set"), action: study.refresh)
                    .disabled(study.isBusy || model.isSaving)
                    .accessibilityIdentifier("pinkha-question-study-refresh")
            }
            .disabled(removal.isInFlight || removal.phase == .confirming || sourceNavigationID != nil)
        }
    }

    @ViewBuilder
    private var linkedSources: some View {
        Section(tr("מקורות מקושרים", "Linked sources")) {
            if sourceLoad.isLoading {
                ProgressView(tr("טוען מקורות…", "Loading sources…"))
                    .accessibilityIdentifier("pinkha-question-sources-loading")
            } else if let projection = activeSources {
                if projection.rows.isEmpty && projection.unavailableRecordCount == 0 {
                    AnytypeText(tr("לא נמצאו קישורים למקורות במסמך, בבלוק או בקטע של הקושיה.",
                                   "No source links were found for this question's document, block or excerpt."),
                                style: .bodyRegular)
                        .foregroundStyle(Color.Text.secondary)
                        .accessibilityIdentifier("pinkha-question-sources-empty")
                }
                ForEach(projection.rows) { row in
                    VStack(alignment: .leading, spacing: 8) {
                        AnytypeText(row.label(locale: locale), style: .bodyRegular)
                            .textSelection(.enabled)
                            .fixedSize(horizontal: false, vertical: true)
                        AnytypeText(scopeLabel(row.scope), style: .caption1Regular)
                            .foregroundStyle(Color.Text.secondary)
                        AnytypeText(row.record.item.providerID + " · " + row.record.item.canonicalKey,
                                    style: .caption1Regular)
                            .textSelection(.enabled)
                            .foregroundStyle(Color.Text.secondary)
                        if let edition = (try? TorahAssociationInspectorSelection.resolve(row.record.item))?.expectedSource?.editionID,
                           !edition.isEmpty {
                            AnytypeText(tr("מהדורה: ", "Edition: ") + edition, style: .caption1Regular)
                                .textSelection(.enabled)
                                .foregroundStyle(Color.Text.secondary)
                        }
                        if row.record.item.role == .sourceQuote {
                            AnytypeText(tr("ציטוט מקור", "Source quotation"), style: .caption1Regular)
                                .foregroundStyle(Color.Text.secondary)
                        }
                        Button(tr("פתיחת המקור", "Open source")) {
                            navigate(to: row, related: false)
                        }
                        .accessibilityIdentifier("pinkha-question-source-open")
                        Button(tr("היכן כתבתי על המקור הזה?", "Where have I written about this source?")) {
                            navigate(to: row, related: true)
                        }
                        .accessibilityIdentifier("pinkha-question-source-related")
                    }
                    .buttonStyle(.borderless)
                    .disabled(studyInteractionBlocked || sourceNavigationID != nil || removal.isInFlight || removal.phase == .confirming)
                }
                if projection.unavailableRecordCount > 0 {
                    AnytypeText(tr("חלק מקישורי המקורות אינם זמינים לפתיחה.",
                                   "Some source links are unavailable to open."), style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                        .accessibilityIdentifier("pinkha-question-sources-incomplete")
                }
                Button(tr("רענון מקורות", "Refresh sources")) { retrySources() }
                    .disabled(studyInteractionBlocked || removal.isInFlight || sourceNavigationID != nil)
                    .accessibilityIdentifier("pinkha-question-sources-refresh")
            } else {
                AnytypeText(sourceLoad.error.map { PinkhaResearchErrorText.message($0, hebrew: he) }
                            ?? tr("המקורות אינם זמינים. אפשר לנסות שוב לאחר רענון הלוח.",
                                  "Sources are unavailable. Try again after refreshing the board."),
                            style: .bodyRegular)
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityIdentifier("pinkha-question-sources-unavailable")
                Button(tr("ניסיון נוסף", "Try again")) { retrySources() }
                    .disabled(studyInteractionBlocked || model.isLoading || removal.isInFlight)
                    .accessibilityIdentifier("pinkha-question-sources-retry")
            }
            if sourceNavigationID != nil {
                ProgressView(tr("פותח מקור…", "Opening source…"))
                    .accessibilityIdentifier("pinkha-question-source-opening")
            }
        }
    }

    private func scopeLabel(_ scope: PinkhaResearchQuestionSources.Scope) -> String {
        switch scope {
        case .document: tr("קישור למסמך כולו", "Linked to the whole document")
        case .block: tr("קישור לבלוק של הקושיה", "Linked to the question's block")
        case .excerpt: tr("קישור לקטע המסומן של הקושיה", "Linked to the question's marked excerpt")
        }
    }

    private func reloadSources() async {
        guard !Task.isCancelled else { return }
        cancelSourceNavigation()
        let input: PinkhaResearchQuestionSources.Input
        do {
            input = try model.questionSourcesInput(for: question)
        } catch {
            sourceLoad.discard(error: error)
            return
        }
        let request = sourceLoad.begin(input)
        do {
            let projection = try await model.questionSources(for: input)
            try Task.checkCancellation()
            sourceLoad.complete(request, projection: projection)
        } catch {
            sourceLoad.fail(request, error: error is CancellationError ? nil : error)
        }
    }

    private func retrySources() {
        cancelSourceNavigation()
        sourceLoad.discard()
        sourceRetry = UUID()
    }

    private func navigate(to row: PinkhaResearchQuestionSources.Row, related: Bool) {
        guard !studyInteractionBlocked, sourceNavigationID == nil, !removal.isInFlight, removal.phase != .confirming,
              let visible = activeSources, (try? visible.selection(for: row)) != nil else { return }
        let input = visible.input
        let navigationID = UUID()
        sourceNavigationID = navigationID
        sourceNavigationTask = Task {
            defer {
                if sourceNavigationID == navigationID {
                    sourceNavigationID = nil
                    sourceNavigationTask = nil
                }
            }
            do {
                let current = try await model.questionSources(for: input)
                let selection = try current.selection(for: row)
                try Task.checkCancellation()
                guard !studyInteractionBlocked, sourceNavigationID == navigationID, sourceLoad.input == input,
                      !removal.isInFlight, removal.phase != .confirming,
                      let visible = activeSources else { return }
                _ = try visible.selection(for: row)
                try model.validateQuestionSourcesInput(input)
                if related { model.openRelated(selection) }
                else { model.openSource(selection) }
            } catch {
                guard sourceNavigationID == navigationID else { return }
                sourceLoad.discard(for: input, error: error is CancellationError ? nil : error)
            }
        }
    }

    private func cancelSourceNavigation() {
        sourceNavigationID = nil
        sourceNavigationTask?.cancel()
        sourceNavigationTask = nil
    }

    private func sourceAccessDidChange(_ notification: Notification) {
        guard let sender = notification.object as? TorahInspectorRepository,
              sender === model.inspectorRepository else { return }
        let failure = (notification.userInfo?["reason"] as? String)
            .flatMap(TorahRelatedDocumentsAccessError.init(rawValue:)) ?? .invalidated
        // A synchronous lifetime fence blocks both late rows and late navigation.
        cancelSourceNavigation()
        sourceLoad.discard(for: sourceLoad.input, error: failure)
    }
}
