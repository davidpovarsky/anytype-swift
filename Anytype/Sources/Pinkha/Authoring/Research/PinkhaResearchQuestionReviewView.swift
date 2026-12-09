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
    @State private var sourceCitations = PinkhaResearchCitationReview.Presentation()
    @State private var sourceCitationInput: PinkhaResearchQuestionSources.Input?
    @State private var sourceCitationStyle = TorahReferenceFormatStyle.localized
    @State private var selectedSourceIDs: Set<PinkhaResearchQuestionSources.Row.ID> = []
    @State private var sourceSelectionReviewID: UUID?
    @State private var sourceCopyID: UUID?
    @State private var sourceCopyTask: Task<Void, Never>?
    @State private var sourceComparison: PinkhaDocumentReferenceComparisonSession?
    @State private var sourceComparisonID: UUID?
    @State private var sourceComparisonTask: Task<Void, Never>?
    @State private var sourceComparisonError: Error?

    private struct SourceReadID: Hashable {
        let snapshotID: UUID?
        let retry: UUID
    }

    private var activeSources: PinkhaResearchQuestionSources? {
        guard let input = sourceLoad.input, (try? model.validateQuestionSourcesInput(input)) != nil else { return nil }
        return sourceLoad.projection
    }

    private var activeSourceCitationReview: PinkhaResearchCitationReview.Review? {
        guard let projection = activeSources, projection.input == sourceCitationInput,
              let review = sourceCitations.review,
              (try? model.citationReviewScope()) == review.input.scope else { return nil }
        return review
    }

    private var sourceComparisonActive: Bool {
        sourceComparisonID != nil || sourceComparison?.state.isClosed == false
    }

    private var sourceCopyControlsBlocked: Bool {
        studyInteractionBlocked || sourceNavigationID != nil || sourceCopyID != nil || sourceComparisonActive
            || removal.isInFlight || removal.phase == .confirming || model.isLoading || model.isSaving
    }

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }

    var body: some View {
        let comparisonSession = sourceComparison
        let comparisonID = comparisonSession?.id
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
                        guard !studyInteractionBlocked, sourceCopyID == nil, !sourceComparisonActive, removal.canBegin, model.canEdit(), !model.isSaving, !model.isLoading else { return }
                        cancelSourceNavigation()
                        retireSourceCitations()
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
                    .disabled(studyInteractionBlocked || sourceCopyID != nil || sourceComparisonActive || !removal.canBegin || !model.canEdit() || model.isSaving || model.isLoading)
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
                    Button(tr("סגירה", "Close")) { retireSourceCitations(); dismiss() }
                        .disabled(removal.isInFlight)
                }
            }
            .confirmationDialog(tr("להסיר את הקושיה ואת התירוץ?", "Remove this question and its resolution?"),
                isPresented: Binding(
                    get: { removal.phase == .confirming },
                    set: { if !$0 { removal.cancelConfirmation() } }),
                titleVisibility: .visible, presenting: removal.request) { request in
                    Button(tr("הסרת הקושיה", "Remove question"), role: .destructive) {
                        guard !studyInteractionBlocked, sourceCopyID == nil, !sourceComparisonActive, removal.confirm(request) else { return }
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
        .sheet(item: Binding(
            get: { sourceComparison?.presentation },
            set: { value in
                if value == nil, let session = comparisonSession, let id = comparisonID,
                   sourceComparison === session {
                    session.hide(id)
                }
            }), onDismiss: {
                guard let session = comparisonSession, let id = comparisonID,
                      sourceComparison === session else { return }
                session.didDismiss(id) { admitsSourceComparisonReader(session) }
            }) { session in
                PinkhaDocumentReferenceComparisonView(session: session)
                    .presentationDetents([.large])
            }
        .interactiveDismissDisabled(removal.isInFlight)
        .presentationDetents([.medium, .large])
        .task(id: SourceReadID(snapshotID: model.questionTopicInput?.questionSnapshotID, retry: sourceRetry)) {
            await reloadSources()
        }
        .onReceive(NotificationCenter.default.publisher(for: .torahInspectorRelatedDocumentsAccessDidChange)) {
            sourceAccessDidChange($0)
        }
        .onChange(of: question.id) { _, _ in retireSourceCitations() }
        .onChange(of: study?.isCurrent) { _, current in if current == false { retireSourceCitations() } }
        .onChange(of: study?.isBusy) { _, busy in if busy == true { retireSourceCitations() } }
        .onChange(of: sourceCitationStyle) { _, _ in reformatSourceCitations() }
        .onChange(of: Data(locale.identifier.utf8)) { _, _ in reformatSourceCitations() }
        .onChange(of: model.sourceSnapshotID) { _, _ in retireSourceCitations() }
        .onChange(of: model.isLoading) { _, value in if value { retireSourceCitations() } }
        .onChange(of: model.isSaving) { _, value in if value { retireSourceCitations() } }
        .onDisappear {
            retireSourceCitations()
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
                        guard !studyInteractionBlocked, !sourceComparisonActive, model.canEdit(),
                              !model.isSaving, !model.isLoading else { return }
                        cancelSourceNavigation()
                        retireSourceCitations()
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
            .disabled(removal.isInFlight || removal.phase == .confirming || sourceNavigationID != nil || sourceCopyID != nil || sourceComparisonActive)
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
                if !projection.rows.isEmpty {
                    sourceCitationControls(projection)
                }
                ForEach(projection.rows) { row in
                    VStack(alignment: .leading, spacing: 8) {
                        if let review = activeSourceCitationReview {
                            Toggle(tr("בחירה להעתקה או להשוואה", "Select for copying or comparison"), isOn: Binding(
                                get: {
                                    sourceSelectionReviewID == review.id && selectedSourceIDs.contains(row.id)
                                },
                                set: { setSourceSelected($0, row: row, reviewID: review.id) }))
                                .disabled(sourceCopyControlsBlocked)
                                .accessibilityLabel(Text(tr("בחירת מקור: ", "Select source: ") + row.label(locale: locale)))
                                .accessibilityIdentifier("pinkha-question-source-select")
                        }
                        AnytypeText(TorahAssociationDisplayFormatter.label(for: row.record.item,
                            locale: locale, style: sourceCitationStyle), style: .bodyRegular)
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
                    .disabled(studyInteractionBlocked || sourceNavigationID != nil || sourceCopyID != nil || sourceComparisonActive || removal.isInFlight || removal.phase == .confirming)
                }
                if projection.unavailableRecordCount > 0 {
                    AnytypeText(tr("חלק מקישורי המקורות אינם זמינים לפתיחה.",
                                   "Some source links are unavailable to open."), style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                        .accessibilityIdentifier("pinkha-question-sources-incomplete")
                }
                Button(tr("רענון מקורות", "Refresh sources")) { retrySources() }
                    .disabled(studyInteractionBlocked || removal.isInFlight || sourceNavigationID != nil || sourceCopyID != nil || sourceComparisonActive)
                    .accessibilityIdentifier("pinkha-question-sources-refresh")
            } else {
                AnytypeText(sourceLoad.error.map { PinkhaResearchErrorText.message($0, hebrew: he) }
                            ?? tr("המקורות אינם זמינים. אפשר לנסות שוב לאחר רענון הלוח.",
                                  "Sources are unavailable. Try again after refreshing the board."),
                            style: .bodyRegular)
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityIdentifier("pinkha-question-sources-unavailable")
                Button(tr("ניסיון נוסף", "Try again")) { retrySources() }
                    .disabled(studyInteractionBlocked || model.isLoading || removal.isInFlight || sourceCopyID != nil || sourceComparisonActive)
                    .accessibilityIdentifier("pinkha-question-sources-retry")
            }
            if sourceNavigationID != nil {
                ProgressView(tr("פותח מקור…", "Opening source…"))
                    .accessibilityIdentifier("pinkha-question-source-opening")
            }
        }
    }

    @ViewBuilder
    private func sourceCitationControls(_ projection: PinkhaResearchQuestionSources) -> some View {
        Picker(tr("פורמט מראי המקום", "Reference format"), selection: $sourceCitationStyle) {
            ForEach(TorahReferenceFormatStyle.allCases, id: \.self) { value in
                Text(sourceCitationStyleTitle(value)).tag(value)
            }
        }
        .disabled(sourceCopyControlsBlocked)
        .accessibilityIdentifier("pinkha-question-source-citation-style")
        if let review = activeSourceCitationReview {
            let selected = sourceSelectionReviewID == review.id ? selectedSourceIDs.count : 0
            HStack {
                Button(tr("בחירת הכול", "Select all")) {
                    guard !sourceCopyControlsBlocked, activeSourceCitationReview?.id == review.id else { return }
                    sourceSelectionReviewID = review.id
                    selectedSourceIDs = Set(projection.rows.map(\.id))
                }
                Button(tr("ניקוי הבחירה", "Clear selection")) {
                    guard !sourceCopyControlsBlocked, activeSourceCitationReview?.id == review.id else { return }
                    sourceSelectionReviewID = nil
                    selectedSourceIDs = []
                }
                .disabled(selected == 0)
            }
            .buttonStyle(.borderless)
            .disabled(sourceCopyControlsBlocked)
            AnytypeText(tr("\(selected) מתוך \(projection.rows.count) מקורות זמינים נבחרו.",
                           "\(selected) of \(projection.rows.count) available sources selected."),
                        style: .caption1Regular)
                .foregroundStyle(Color.Text.secondary)
                .accessibilityIdentifier("pinkha-question-source-selected-count")
            Button(tr("העתקת מראי המקום שנבחרו", "Copy selected references")) {
                copySelectedSources(reviewID: review.id)
            }
            .disabled(sourceCopyControlsBlocked || selected == 0)
            .accessibilityIdentifier("pinkha-question-source-copy-selected")
            Button(tr("השוואת שני המקורות שנבחרו", "Compare the two selected sources"),
                   systemImage: "rectangle.split.2x1") {
                compareSelectedSources(reviewID: review.id)
            }
            .disabled(sourceCopyControlsBlocked || selected != 2)
            .accessibilityIdentifier("pinkha-question-source-compare-selected")
            AnytypeText(tr("להשוואה יש לבחור בדיוק שני מופעים. הם יוצגו בסדר המקורות, גם אם שניהם מפנים לאותו מקום.",
                           "Select exactly two occurrences to compare. They appear in source order, even when both refer to the same passage."),
                        style: .caption1Regular)
                .foregroundStyle(Color.Text.secondary)
        } else {
            AnytypeText(tr("רענן את המקורות כדי לבחור מראי מקום להעתקה או להשוואה.",
                           "Refresh the sources to select references for copying or comparison."),
                        style: .caption1Regular)
                .foregroundStyle(Color.Text.secondary)
        }
        if sourceCopyID != nil {
            ProgressView(tr("בודק ומעתיק את מראי המקום…", "Checking and copying references…"))
                .accessibilityIdentifier("pinkha-question-source-copying")
        }
        if let count = sourceCitations.copiedCount {
            AnytypeText(tr("\(count) מראי מקום הועתקו.", "\(count) references copied."),
                        style: .caption1Regular)
                .accessibilityIdentifier("pinkha-question-source-copied")
        }
        if sourceCitations.error != nil {
            AnytypeText(tr("לא ניתן להשלים את ההעתקה. רענן את המקורות ובחר אותם מחדש.",
                           "Copy could not be completed. Refresh the sources and select them again."),
                        style: .caption1Regular)
                .foregroundStyle(Color.Text.secondary)
                .accessibilityIdentifier("pinkha-question-source-copy-error")
        }
        if sourceComparisonID != nil {
            ProgressView(tr("מאמת את זוג המקורות…", "Checking the selected pair…"))
                .accessibilityIdentifier("pinkha-question-source-comparison-checking")
            Button(tr("ביטול ההשוואה", "Cancel comparison")) { retireSourceComparison() }
                .accessibilityIdentifier("pinkha-question-source-comparison-cancel")
        }
        if sourceComparisonError != nil {
            AnytypeText(tr("לא ניתן לפתוח את ההשוואה. רענן את המקורות ובחר את הזוג מחדש.",
                           "Comparison could not open. Refresh the sources and select the pair again."),
                        style: .caption1Regular)
                .foregroundStyle(Color.Text.secondary)
                .accessibilityIdentifier("pinkha-question-source-comparison-error")
        }
        AnytypeText(tr("ההעתקה כוללת רק את הבחירה, בסדר המקורות המוצג ובפורמט שנבחר.",
                       "Copy includes only the selection, in the displayed source order and chosen format."),
                    style: .caption1Regular)
            .foregroundStyle(Color.Text.secondary)
    }

    private func compareSelectedSources(reviewID: UUID) {
        guard !sourceCopyControlsBlocked, let projection = activeSources,
              let review = activeSourceCitationReview, review.id == reviewID,
              sourceSelectionReviewID == reviewID else { return }
        do {
            let selectedIDs = selectedSourceIDs
            let selection = try projection.comparisonSelection(for: selectedIDs, scope: model.citationReviewScope())
            guard review.input.matches(selection.citationSelection.citationInput) else {
                throw PinkhaDocumentReferenceComparison.Failure.changed
            }
            retireSourceComparison()
            let operation = UUID()
            sourceComparisonID = operation
            sourceComparisonTask = Task { @MainActor in
                defer {
                    if sourceComparisonID == operation {
                        sourceComparisonID = nil
                        sourceComparisonTask = nil
                    }
                }
                do {
                    let fresh = try await model.questionSources(for: selection.questionInput)
                    try Task.checkCancellation()
                    guard sourceComparisonID == operation else { return }
                    guard !studyInteractionBlocked, sourceNavigationID == nil, sourceCopyID == nil,
                          !removal.isInFlight, removal.phase != .confirming,
                          !model.isLoading, !model.isSaving,
                          activeSources?.input == selection.questionInput,
                          activeSourceCitationReview?.id == reviewID,
                          sourceSelectionReviewID == reviewID, selectedSourceIDs == selectedIDs else {
                        throw PinkhaDocumentReferenceComparison.Failure.changed
                    }
                    try model.validateQuestionSourcesInput(selection.questionInput)
                    // No suspension follows the fresh complete witness and owner
                    // checks before installing the original comparison session.
                    sourceComparison = try PinkhaDocumentReferenceComparisonSession(
                        model: model, questionSelection: selection, current: fresh)
                } catch {
                    guard sourceComparisonID == operation else { return }
                    sourceComparisonError = error is CancellationError ? nil : error
                }
            }
        } catch { sourceComparisonError = error }
    }

    private func admitsSourceComparisonReader(_ session: PinkhaDocumentReferenceComparisonSession) -> Bool {
        guard sourceComparison === session, sourceComparisonID == nil,
              sourceNavigationID == nil, sourceCopyID == nil,
              !studyInteractionBlocked, !removal.isInFlight, removal.phase != .confirming,
              !model.isLoading, !model.isSaving,
              let input = session.questionInput, activeSources?.input == input,
              (try? model.validateQuestionSourcesInput(input)) != nil else { return false }
        return true
    }

    private func retireSourceComparison() {
        sourceComparisonID = nil
        sourceComparisonTask?.cancel()
        sourceComparisonTask = nil
        sourceComparison?.retire()
        sourceComparison = nil
        sourceComparisonError = nil
    }

    private func setSourceSelected(_ selected: Bool, row: PinkhaResearchQuestionSources.Row,
                                   reviewID: UUID) {
        guard !sourceCopyControlsBlocked, activeSourceCitationReview?.id == reviewID,
              activeSources?.rows.contains(where: { $0.id == row.id }) == true else { return }
        if sourceSelectionReviewID != reviewID {
            sourceSelectionReviewID = reviewID
            selectedSourceIDs = []
        }
        if selected { selectedSourceIDs.insert(row.id) }
        else { selectedSourceIDs.remove(row.id) }
    }

    private func prepareSourceCitations(_ projection: PinkhaResearchQuestionSources,
                                       scope: PinkhaResearchCitationReview.Scope) {
        retireSourceCitations()
        do {
            try model.validateQuestionSourcesInput(projection.input)
            try model.validateCitationReviewScope(scope)
            let input = try projection.citationInput(scope: scope)
            let request = sourceCitations.beginRead(scope: scope, locale: locale, style: sourceCitationStyle)
            if try sourceCitations.completeRead(input.records, for: request, currentScope: model.citationReviewScope()) {
                sourceCitationInput = projection.input
            }
        } catch { retireSourceCitations(error: error) }
    }

    private func reformatSourceCitations() {
        guard !sourceComparisonActive else { retireSourceCitations(); return }
        guard sourceCopyID == nil else { retireSourceCitations(); return }
        guard activeSourceCitationReview != nil else { retireSourceCitations(); return }
        selectedSourceIDs = []
        sourceSelectionReviewID = nil
        do {
            try sourceCitations.reformat(style: sourceCitationStyle, locale: locale,
                                        currentScope: model.citationReviewScope())
        } catch { retireSourceCitations(error: error) }
    }

    private func copySelectedSources(reviewID: UUID) {
        guard !sourceCopyControlsBlocked, let projection = activeSources,
              let review = activeSourceCitationReview, review.id == reviewID,
              sourceSelectionReviewID == reviewID else { return }
        do {
            let selection = try projection.citationSelection(for: selectedSourceIDs,
                                                            scope: model.citationReviewScope())
            guard review.input.matches(selection.citationInput) else {
                throw PinkhaResearchCitationReview.Failure.changed
            }
            let request = try sourceCitations.beginCopy(selection.target, reviewID: reviewID,
                currentScope: model.citationReviewScope(), locale: locale, style: sourceCitationStyle)
            let operation = UUID()
            sourceCopyID = operation
            sourceCopyTask = Task { @MainActor in
                defer {
                    if sourceCopyID == operation {
                        sourceCopyID = nil
                        sourceCopyTask = nil
                    }
                }
                do {
                    let fresh = try await model.questionSources(for: selection.questionInput)
                    try Task.checkCancellation()
                    guard sourceCopyID == operation else { return }
                    guard !studyInteractionBlocked, !sourceComparisonActive, sourceNavigationID == nil,
                          !removal.isInFlight, removal.phase != .confirming,
                          activeSources?.input == selection.questionInput else {
                        throw PinkhaResearchCitationReview.Failure.changed
                    }
                    try model.validateQuestionSourcesInput(selection.questionInput)
                    let current = try fresh.validateCitationSelection(selection, scope: model.citationReviewScope())
                    let text = try sourceCitations.copyText(for: request, current: current,
                                                          locale: locale, style: sourceCitationStyle)
                    // No await separates the complete question/source witness,
                    // the real current owner check and the original clipboard.
                    try model.copyCitationText(text, scope: request.scope)
                    _ = sourceCitations.completeCopy(request)
                } catch {
                    guard sourceCopyID == operation else { return }
                    if error is CancellationError {
                        retireSourceCitations()
                    } else {
                        _ = sourceCitations.failCopy(error, for: request)
                        sourceCitationInput = nil
                        selectedSourceIDs = []
                        sourceSelectionReviewID = nil
                    }
                }
            }
        } catch { retireSourceCitations(error: error) }
    }

    private func retireSourceCitations(error: Error? = nil) {
        retireSourceComparison()
        sourceCopyID = nil
        sourceCopyTask?.cancel()
        sourceCopyTask = nil
        sourceCitations.discard(error: error)
        sourceCitationInput = nil
        selectedSourceIDs = []
        sourceSelectionReviewID = nil
    }

    private func sourceCitationStyleTitle(_ style: TorahReferenceFormatStyle) -> String {
        switch style {
        case .localized: tr("לפי שפת הממשק", "Interface language")
        case .canonical: tr("זהות קנונית", "Canonical reference")
        case .qualified: tr("תווית מקור מורחבת", "Qualified source label")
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
        retireSourceCitations()
        let input: PinkhaResearchQuestionSources.Input
        do {
            input = try model.questionSourcesInput(for: question)
        } catch {
            sourceLoad.discard(error: error)
            return
        }
        let request = sourceLoad.begin(input)
        let citationScope = try? model.citationReviewScope()
        do {
            let projection = try await model.questionSources(for: input)
            try Task.checkCancellation()
            if sourceLoad.complete(request, projection: projection) {
                if let citationScope {
                    prepareSourceCitations(projection, scope: citationScope)
                } else {
                    retireSourceCitations(error: PinkhaResearchCitationReview.Failure.unavailable)
                }
            }
        } catch {
            sourceLoad.fail(request, error: error is CancellationError ? nil : error)
        }
    }

    private func retrySources() {
        cancelSourceNavigation()
        retireSourceCitations()
        sourceLoad.discard()
        sourceRetry = UUID()
    }

    private func navigate(to row: PinkhaResearchQuestionSources.Row, related: Bool) {
        guard !studyInteractionBlocked, sourceNavigationID == nil, sourceCopyID == nil, !sourceComparisonActive, !removal.isInFlight, removal.phase != .confirming,
              let visible = activeSources, (try? visible.selection(for: row)) != nil else { return }
        let input = visible.input
        retireSourceCitations()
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
                guard !studyInteractionBlocked, !sourceComparisonActive, sourceNavigationID == navigationID, sourceLoad.input == input,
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
        retireSourceCitations(error: failure)
        sourceLoad.discard(for: sourceLoad.input, error: failure)
    }
}
