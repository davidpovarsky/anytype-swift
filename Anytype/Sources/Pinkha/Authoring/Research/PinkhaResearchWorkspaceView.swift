import AnytypeCore
import SwiftUI
import Observation
import PinkhaKit
import TorahInspectorCore
import UniformTypeIdentifiers

/// Presented from the existing editor. Home, Spaces, collections and object types remain native.
struct PinkhaResearchWorkspaceView: View {
    @State var model: PinkhaResearchWorkspaceModel
    @State private var quotePlan = PinkhaResearchQuotePlanPresentation()
    @State private var studyQuotePreparation = PinkhaResearchSourceStudyQuoteHandoff()
    @Environment(\.dismiss) private var dismiss
    @Environment(\.locale) private var locale
    /// Related documents open from the tools menu in place of the two tabs.
    private static let sourcesTab = 0, questionsTab = 1, relatedTab = 2
    @State private var tab = PinkhaResearchWorkspaceView.sourcesTab
    @State private var showsSourcePicker = false
    @State private var sourcePickerSaving = false
    @State private var sourcePickerError: Error?
    @State private var showsQuestionEditor = false
    @State private var editingQuestion: PinkhaOpenQuestion?
    @State private var reviewingQuestion: PinkhaOpenQuestion?
    @State private var questionStudy: PinkhaResearchQuestionStudySession?
    @State private var questionStudyEditor: PinkhaResearchQuestionStudy.Editor?
    @State private var groupingSource: PinkhaCollectedSource?
    @State private var sourceForQuestions: PinkhaCollectedSource?
    @State private var reviewingCollectedSource: PinkhaCollectedSource?
    @State private var sourceStudy: PinkhaResearchSourceStudySession?
    @State private var excerptFind: PinkhaResearchExcerptFindSession?
    @State private var showsComparison = false
    @State private var showsCitationReview = false
    @State private var documentReferenceComparison: PinkhaDocumentReferenceComparisonSession?
    @State private var showsSharedDocuments = false
    @State private var showsTopicDocuments = false
    @State private var showsTopicQuestions = false
    @State private var relatedRetryTask: Task<Void, Never>?
    @State private var questionTopicRetryTask: Task<Void, Never>?

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }

    var body: some View {
        @Bindable var model = model
        let quotePlanChild = quotePlan.preview
        let quotePlanDismissalID = quotePlanChild?.id ?? quotePlan.dismissingPreviewID
        let sourceDropDismissalID = model.sourceDropPresentationID
        let sourceStudySession = sourceStudy
        let excerptFindSession = excerptFind
        let studySession = questionStudy
        let studyDismissalID = studySession?.state.reviewID
        let studyEditor = questionStudyEditor
        let documentComparisonSession = documentReferenceComparison
        let documentComparisonDismissalID = documentComparisonSession?.id
        NavigationStack {
            let board = VStack(spacing: 0) {
                if tab != Self.relatedTab {
                    PinkhaStudyTabs(titles: [tr("מקורות", "Sources"), tr("קושיות", "Questions")], selection: $tab)
                        .accessibilityElement(children: .contain)
                        .accessibilityIdentifier("pinkha-research-tabs")
                }
                if showsSearch {
                    SearchBar(text: $model.searchText, focused: false, placeholder: tr("חיפוש", "Search"))
                }

                PinkhaStudyList {
                    loadStatus
                    switch tab {
                    case Self.relatedTab:
                        relatedSection
                    case Self.questionsTab:
                        questionsSection
                    default:
                        droppedSourcesSection
                        sourcesSection
                        linkedSourcesSection
                        if showsQuotePlan { quotePlanSection }
                    }
                }
                .refreshable { await refreshBoard() }
                .accessibilityIdentifier("pinkha-study-board-single-column")
                .onDrop(of: [UTType.torahSource.identifier], isTargeted: nil) { providers in
                    studyQuotePreparation.retire()
                    quotePlan.retire()
                    sourceStudy?.retire()
                    excerptFind?.retire()
                    return model.receiveSourceDrop(providers)
                }
            }
            .pinkhaStudyHeader(tab == Self.relatedTab ? tr("היכן כתבתי על זה", "Where I wrote about this")
                                                      : tr("לוח הלימוד", "Study board")) {
                if tab == Self.relatedTab {
                    PinkhaStudyHeaderBack(tr("חזרה", "Back")) { tab = Self.sourcesTab }
                } else {
                    PinkhaStudyHeaderButton(tr("סגירה", "Close")) { dismiss() }
                }
            } trailing: {
                HStack(spacing: 8) {
                    Menu {
                        Button(tr("השוואת מקורות", "Compare sources")) {
                            retireDocumentReferenceComparison()
                            showsComparison = true
                        }
                        .disabled(model.sources.count < 2)
                        Button(tr("השוואת מראי מקומות", "Compare document references")) {
                            startDocumentReferenceComparison()
                        }
                        .disabled(model.isLoading || model.isSaving)
                        .accessibilityIdentifier("pinkha-research-document-comparison")
                        Button(tr("מראי מקומות במסמך", "Document references")) {
                            retireDocumentReferenceComparison()
                            showsCitationReview = true
                        }
                        .disabled(model.isLoading || model.isSaving)
                        .accessibilityIdentifier("pinkha-research-citation-review")
                        Button(tr("קושיות על המקורות", "Questions on these sources")) {
                            retireDocumentReferenceComparison()
                            showsTopicQuestions = true
                        }
                        .disabled(model.topicSources.isEmpty || model.isLoading || model.isSaving)
                        .accessibilityIdentifier("pinkha-topic-questions-start")
                        Button(tr("היכן כתבתי על זה", "Where I wrote about this")) {
                            retireDocumentReferenceComparison()
                            tab = Self.relatedTab
                        }
                        .disabled(model.sources.isEmpty)
                        .accessibilityIdentifier("pinkha-research-related")
                    } label: { PinkhaStudyHeaderGlyph(asset: .X24.more) }
                    .accessibilityLabel(tr("כלי לימוד", "Study tools"))
                    .accessibilityIdentifier("pinkha-research-tools")
                    Menu {
                        Button(tr("הוספת מקור", "Collect a source")) {
                            sourcePickerError = nil
                            retireDocumentReferenceComparison()
                            showsSourcePicker = true
                        }
                        .disabled(model.availableSources().filter { $0.kind == .ref }.isEmpty)
                        .accessibilityIdentifier("pinkha-research-collect")
                        Button(tr("קושיה חדשה", "New question")) {
                            startNewQuestion()
                        }
                        .disabled(model.selectedBlockID() == nil)
                        .accessibilityIdentifier("pinkha-research-new-question")
                    } label: { PinkhaStudyHeaderGlyph(asset: .X24.plus) }
                    .disabled(!model.canEdit() || model.isSaving)
                    .accessibilityLabel(tr("הוספה ללוח", "Add to study board"))
                    .accessibilityIdentifier("pinkha-research-add")
                }
            }

            let questionSheets = board
            .sheet(isPresented: $showsSourcePicker) {
                sourcePicker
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

            let sourceSheets = questionSheets
            .sheet(item: $sourceForQuestions, onDismiss: { Task { await model.reload() } }) { source in
                PinkhaResearchSourceQuestionsView(model: model, source: source)
            }
            .sheet(item: $reviewingCollectedSource) { source in
                PinkhaCollectedSourceReviewView(model: model, source: source)
            }
            .sheet(item: Binding(
                get: { sourceStudy?.presentation },
                set: { value in
                    if case nil = value, sourceStudy === sourceStudySession {
                        sourceStudySession?.retire()
                    }
                }), onDismiss: studyQuotePreparation.outerDismissAction(
                    study: sourceStudySession, studyID: sourceStudySession?.id,
                    currentStudy: { sourceStudy }, retire: { sourceStudySession?.retire() },
                    clear: { sourceStudy = nil }, presentation: quotePlan, binding: quotePlanBinding)) { session in
                    PinkhaResearchSourceStudyView(session: session,
                        quotePreparationStage: studyQuotePreparation.stageAction(
                            study: session, studyID: session.id, presentation: quotePlan,
                            binding: quotePlanBinding, isCurrentStudy: { admitsSourceStudy(session) })) {
                        admitsSourceStudy(session)
                    }
                }
            .sheet(item: Binding(
                get: { excerptFind?.presentation },
                set: { value in
                    if case nil = value, excerptFind === excerptFindSession {
                        excerptFindSession?.retire()
                    }
                }), onDismiss: {
                    guard excerptFind === excerptFindSession else { return }
                    excerptFindSession?.retire()
                    excerptFind = nil
                }) { session in
                    PinkhaResearchExcerptFindView(session: session) { admitsExcerptFind(session) }
                }
            .sheet(item: $groupingSource) { source in
                PinkhaResearchGroupEditor(model: model, source: source)
            }

            let referenceSheets = sourceSheets
            .sheet(item: Binding(
                get: { documentReferenceComparison?.presentation },
                set: { value in
                    if case nil = value, let documentComparisonDismissalID,
                       documentReferenceComparison === documentComparisonSession {
                        documentComparisonSession?.hide(documentComparisonDismissalID)
                    }
                }), onDismiss: {
                    guard let documentComparisonDismissalID, let documentComparisonSession,
                          documentReferenceComparison === documentComparisonSession else { return }
                    documentComparisonSession.didDismiss(documentComparisonDismissalID) {
                        admitsDocumentReferenceReader(documentComparisonSession)
                    }
                }) { session in
                    PinkhaDocumentReferenceComparisonView(session: session)
                }
            .sheet(isPresented: $showsCitationReview) {
                PinkhaResearchCitationReviewView(model: model)
            }
            .sheet(isPresented: $showsTopicDocuments) {
                PinkhaResearchTopicDocumentsView(model: model)
            }
            .sheet(isPresented: $showsTopicQuestions) {
                PinkhaResearchTopicQuestionsView(model: model)
            }
            .sheet(isPresented: $showsSharedDocuments) {
                PinkhaResearchSharedDocumentsView(model: model)
            }
            .sheet(isPresented: $showsComparison) {
                PinkhaSourceComparisonView(sources: model.sources, repository: model.inspectorRepository,
                                          openSource: model.openSource, canInsert: { model.canInsertIntoDocument() && !model.isSaving },
                                          insertExcerpt: { try await model.insertComparisonExcerpt($0) },
                                          passageScope: { model.comparisonPassageScope() },
                                          makePassage: { try model.makeComparisonPassageRequest(source: $0,
                                              document: $1, segment: $2, context: $3) },
                                          insertPassage: { try await model.insertComparisonPassage($0) })
            }

            referenceSheets
            .sheet(item: $model.pendingSourceCapture, onDismiss: {
                model.sourceDropCaptureDidDismiss(sourceDropDismissalID)
            }) { review in
                PinkhaResearchSourceCaptureView(transfer: review.transfer, model: model, dropReview: review)
            }
            .sheet(item: Binding(get: { quotePlan.preview }, set: { value in
                if value == nil, let quotePlanChild { quotePlan.closePreview(quotePlanChild) }
            }), onDismiss: { quotePlan.previewDidDismiss(quotePlanDismissalID, binding: quotePlanBinding) }) { child in
                quotePlanReview(child)
            }
            .onAppear {
                quotePlan.appear(quotePlanBinding)
                studyQuotePreparation.observe(quotePlanContext, study: sourceStudy, studyID: sourceStudy?.id)
            }
            .onChange(of: quotePlanContext) { _, context in
                quotePlan.observe(context)
                studyQuotePreparation.observe(context, study: sourceStudy, studyID: sourceStudy?.id)
            }
            .onChange(of: sourceStudy?.id) { _, _ in
                studyQuotePreparation.observe(quotePlanContext, study: sourceStudy, studyID: sourceStudy?.id)
            }
            .task { await model.reload() }
            .task(id: model.relatedSelectionIdentity) { await model.reloadRelated() }
            .task(id: model.questionTopicInput) { await model.reloadQuestionTopics() }
            .onReceive(NotificationCenter.default.publisher(for: .torahInspectorRelatedDocumentsAccessDidChange)) {
                model.relatedAccessDidChange($0)
                model.questionTopicsAccessDidChange($0)
                model.sourceDropAccessDidChange()
                if let sender = $0.object as? TorahInspectorRepository, sender === model.inspectorRepository {
                    studyQuotePreparation.retire()
                    quotePlan.retire()
                    questionStudy?.retire()
                    documentReferenceComparison?.retire()
                    sourceStudy?.retire()
                    excerptFind?.retire()
                }
            }
            .onDisappear {
                studyQuotePreparation.retire()
                quotePlan.disappear()
                relatedRetryTask?.cancel()
                relatedRetryTask = nil
                model.cancelRelatedLoad()
                questionTopicRetryTask?.cancel()
                questionTopicRetryTask = nil
                model.cancelQuestionTopicLoad()
                model.cancelPendingSourceDrop()
                questionStudy?.retire()
                documentReferenceComparison?.retire()
                sourceStudy?.retire()
                excerptFind?.retire()
            }
            .accessibilityIdentifier("pinkha-research-workspace")
        }
    }


    /// Called at the final handoff, after the original full-record read returns.
    /// A hidden comparison session is not authority over a newer modal/reader.
    private func admitsDocumentReferenceReader(_ session: PinkhaDocumentReferenceComparisonSession) -> Bool {
        !quotePlan.isActive && documentReferenceComparison === session && session.presentation == nil
            && !showsSourcePicker && !showsQuestionEditor && questionStudyEditor == nil
            && reviewingQuestion == nil && groupingSource == nil && sourceForQuestions == nil
            && reviewingCollectedSource == nil && sourceStudy?.presentation == nil && excerptFind?.presentation == nil
            && !showsComparison && !showsCitationReview
            && !showsSharedDocuments && !showsTopicDocuments && !showsTopicQuestions && model.pendingSourceCapture == nil
            && (questionStudy == nil || questionStudy?.isClosed == true)
    }

    /// New workspace actions also retire a pending saved-source reader before
    /// presenting another original route.
    private func retireDocumentReferenceComparison() {
        studyQuotePreparation.retire()
        quotePlan.retire()
        documentReferenceComparison?.retire()
        sourceStudy?.retire()
        excerptFind?.retire()
    }

    private func admitsSourceStudy(_ session: PinkhaResearchSourceStudySession) -> Bool {
        !quotePlan.isActive && sourceStudy === session && !session.isClosed && excerptFind?.presentation == nil
            && !showsSourcePicker && !showsQuestionEditor && questionStudyEditor == nil
            && reviewingQuestion == nil && groupingSource == nil && sourceForQuestions == nil
            && reviewingCollectedSource == nil && !showsComparison && !showsCitationReview
            && !showsSharedDocuments && !showsTopicDocuments && !showsTopicQuestions
            && model.pendingSourceCapture == nil && documentReferenceComparison?.presentation == nil
            && (questionStudy == nil || questionStudy?.isClosed == true)
    }

    private func admitsExcerptFind(_ session: PinkhaResearchExcerptFindSession) -> Bool {
        !quotePlan.isActive && excerptFind === session && !session.isClosed
            && !showsSourcePicker && !showsQuestionEditor && questionStudyEditor == nil
            && reviewingQuestion == nil && groupingSource == nil && sourceForQuestions == nil
            && reviewingCollectedSource == nil && !showsComparison && !showsCitationReview
            && !showsSharedDocuments && !showsTopicDocuments && !showsTopicQuestions
            && model.pendingSourceCapture == nil && documentReferenceComparison?.presentation == nil
            && sourceStudy?.presentation == nil
            && (questionStudy == nil || questionStudy?.isClosed == true)
    }

    private func startExcerptFind() {
        guard !showsSourcePicker, !showsQuestionEditor, questionStudyEditor == nil,
              reviewingQuestion == nil, groupingSource == nil, sourceForQuestions == nil,
              reviewingCollectedSource == nil, !showsComparison, !showsCitationReview,
              !showsSharedDocuments, !showsTopicDocuments, !showsTopicQuestions,
              model.pendingSourceCapture == nil, documentReferenceComparison?.presentation == nil,
              questionStudy == nil || questionStudy?.isClosed == true,
              sourceStudy?.presentation == nil, excerptFind?.presentation == nil else { return }
        retireDocumentReferenceComparison()
        do { excerptFind = try PinkhaResearchExcerptFindSession(model: model, localeIdentifier: locale.identifier) }
        catch { model.error = error }
    }

    private func startSourceStudy() {
        guard !showsSourcePicker, !showsQuestionEditor, questionStudyEditor == nil,
              reviewingQuestion == nil, groupingSource == nil, sourceForQuestions == nil,
              reviewingCollectedSource == nil, !showsComparison, !showsCitationReview,
              !showsSharedDocuments, !showsTopicDocuments, !showsTopicQuestions,
              model.pendingSourceCapture == nil, documentReferenceComparison?.presentation == nil,
              questionStudy == nil || questionStudy?.isClosed == true,
              sourceStudy?.presentation == nil && excerptFind?.presentation == nil else { return }
        retireDocumentReferenceComparison()
        do { sourceStudy = try PinkhaResearchSourceStudySession(model: model) }
        catch { model.error = error }
    }

    private func startDocumentReferenceComparison() {
        guard !showsSourcePicker, !showsQuestionEditor, questionStudyEditor == nil,
              reviewingQuestion == nil, groupingSource == nil, sourceForQuestions == nil,
              reviewingCollectedSource == nil, !showsComparison, !showsCitationReview,
              !showsSharedDocuments, !showsTopicDocuments, !showsTopicQuestions, model.pendingSourceCapture == nil,
              questionStudy == nil || questionStudy?.isClosed == true,
              sourceStudy?.presentation == nil && excerptFind?.presentation == nil,
              documentReferenceComparison?.presentation == nil else { return }
        do {
            _ = try model.citationReviewScope()
            documentReferenceComparison?.retire()
            documentReferenceComparison = PinkhaDocumentReferenceComparisonSession(model: model)
        } catch { model.error = error }
    }

    private func startNewQuestion() {
        editingQuestion = nil
        retireDocumentReferenceComparison()
        tab = Self.questionsTab
        showsQuestionEditor = true
    }

    private func startQuestionStudy(at questionID: UUID? = nil) {
        guard !showsQuestionEditor, questionStudyEditor == nil, reviewingQuestion == nil,
              !showsSourcePicker, groupingSource == nil, sourceForQuestions == nil,
              reviewingCollectedSource == nil, !showsComparison, !showsSharedDocuments, !showsTopicQuestions,
              model.pendingSourceCapture == nil, documentReferenceComparison?.presentation == nil,
              sourceStudy?.presentation == nil && excerptFind?.presentation == nil,
              questionStudy == nil || questionStudy?.isClosed == true else { return }
        retireDocumentReferenceComparison()
        do {
            let state = try model.makeQuestionStudy(startingAt: questionID)
            questionStudy = PinkhaResearchQuestionStudySession(model: model, state: state)
        } catch {
            model.error = error
        }
    }

    private func questionStudyDidDismiss(_ presentationID: UUID?,
                                         session: PinkhaResearchQuestionStudySession?) {
        guard let presentationID, let session, questionStudy === session else { return }
        session.reviewDidDismiss(presentationID) { editor in
            guard questionStudy === session, !showsQuestionEditor, questionStudyEditor == nil,
                  reviewingQuestion == nil, !showsSourcePicker, groupingSource == nil,
                  sourceForQuestions == nil, reviewingCollectedSource == nil,
                  !showsComparison, !showsSharedDocuments, !showsTopicQuestions, model.pendingSourceCapture == nil,
                  documentReferenceComparison?.presentation == nil, sourceStudy?.presentation == nil && excerptFind?.presentation == nil else { return false }
            editingQuestion = editor.input.question
            questionStudyEditor = editor
            retireDocumentReferenceComparison()
            showsQuestionEditor = true
            return true
        }
    }

    private func questionEditorDidDismiss(_ editor: PinkhaResearchQuestionStudy.Editor?,
                                          session: PinkhaResearchQuestionStudySession?) {
        if let editor, let session {
            guard questionStudy === session, questionStudyEditor?.id == editor.id else { return }
            questionStudyEditor = nil
            session.editorDidDismiss(editor.id)
        } else if questionStudyEditor == nil {
            Task { await model.reload() }
        }
    }

    @ViewBuilder
    private var loadStatus: some View {
        if let error = model.error {
            PinkhaStudySection {
                researchError(error)
                PinkhaStudyButton(tr("נסו שוב", "Retry")) { Task { await model.reload() } }
            }
        }
        if model.isLoading && model.sources.isEmpty && model.questions.isEmpty {
            PinkhaStudyLoading().frame(maxWidth: .infinity)
        }
    }

    private func refreshBoard() async {
        studyQuotePreparation.retire()
        quotePlan.retire()
        sourceStudy?.retire()
        excerptFind?.retire()
        await model.reload()
        await model.reloadRelated(force: true)
    }

    @ViewBuilder
    private var droppedSourcesSection: some View {
        if let batch = model.activeSourceDrop {
            PinkhaStudySection {
                AnytypeText(tr("נוספו \(batch.savedCount) מתוך \(batch.entries.count) מקורות",
                               "\(batch.savedCount) of \(batch.entries.count) sources have confirmed saves"),
                            style: .caption1Regular)
                    .foregroundStyle(Color.Text.secondary)
                ForEach(batch.entries) { entry in
                    VStack(alignment: .leading, spacing: 8) {
                        PinkhaStudyRowText(
                            entry.transfer.map { he ? $0.hebrewRef ?? $0.canonicalRef : $0.canonicalRef }
                                ?? tr("מקור \(entry.position + 1)", "Source \(entry.position + 1)"),
                            details: [entry.transfer?.providerID, entry.transfer?.versionTitle,
                                      dropPhaseText(entry.phase), entry.failure])
                        if entry.phase == .loading { PinkhaStudyLoading() }
                        if entry.canReview || entry.canSkip || entry.phase == .failed || entry.phase == .paused {
                            HStack(spacing: 8) {
                                if entry.canReview {
                                    PinkhaStudyButton(tr("עיון והוספה", "Review and collect")) { retireDocumentReferenceComparison(); model.reviewDroppedSource(entry.id) }
                                        .disabled(!model.canEdit() || model.isSaving || batch.presentationID != nil)
                                        .accessibilityIdentifier("pinkha-drop-review-\(entry.id.uuidString)")
                                }
                                if entry.phase == .failed || entry.phase == .paused {
                                    PinkhaStudyButton(tr("טעינה מחדש", "Retry loading")) { model.retrySourceDropLoad(entry.id) }
                                        .disabled(!model.canEdit() || model.isSaving)
                                }
                                if entry.canSkip {
                                    PinkhaStudyButton(tr("דילוג", "Skip")) { model.skipDroppedSource(entry.id) }
                                        .disabled(model.isSaving || batch.presentationID != nil)
                                }
                            }
                        }
                    }
                    .pinkhaStudyCell()
                }
                if batch.hasQueuedLoads {
                    PinkhaStudyButton(tr("עצירת הטעינה", "Stop loading")) { model.cancelPendingSourceDrop() }
                }
                if batch.hasPausedLoads {
                    PinkhaStudyButton(tr("המשך הטעינה", "Resume remaining sources")) { model.resumeStoppedSourceDrop() }
                        .disabled(!model.canEdit() || model.isSaving)
                        .accessibilityIdentifier("pinkha-drop-resume")
                }
                PinkhaStudyButton(tr("ניקוי הרשימה", "Clear this drop")) { model.clearSourceDrop() }
                    .disabled(!model.canClearSourceDrop)
                    .accessibilityIdentifier("pinkha-drop-clear")
            } header: {
                PinkhaStudySectionTitle(tr("מקורות שנגררו", "Dropped sources"))
            }
            .accessibilityIdentifier("pinkha-source-drop-review")
        } else if model.hasSourceDrop {
            PinkhaStudySection {
                AnytypeText(tr("אי אפשר להציג את המקורות שנגררו כאן.", "This review is unavailable in the current context."),
                            style: .bodyRegular)
                PinkhaStudyButton(tr("ניקוי הרשימה", "Clear this drop")) { model.clearSourceDrop() }
                    .disabled(!model.canClearSourceDrop)
            }
        }
    }

    private func dropPhaseText(_ phase: PinkhaResearchSourceDrop.Phase) -> String {
        switch phase {
        case .waiting: return tr("ממתין", "Waiting to load")
        case .loading: return tr("טוען…", "Loading the dropped source")
        case .ready: return tr("אפשר להוסיף", "Ready for review")
        case .reviewing: return tr("בעיון", "Under review")
        case .saving: return tr("שומר…", "Waiting for save acknowledgement")
        case .saved: return tr("נוסף ללוח", "Save confirmed")
        case .failed: return tr("טעינת המקור נכשלה", "Source loading failed")
        case .paused: return tr("הטעינה נעצרה", "Loading stopped; retry is available")
        case .skipped: return tr("דילגתם", "Skipped")
        case .unconfirmed: return tr("לא ברור אם נשמר. בדקו שוב", "No save acknowledgement; review again if needed")
        }
    }

    private var sourcesSection: some View {
        let visible = model.filteredSources
        return PinkhaStudySection {
            if !model.groups.isEmpty {
                PinkhaStudyPicker(tr("סוגיה", "Topic"), value: model.groupFilter.isEmpty ? tr("הכול", "All") : model.groupFilter, selection: Binding(get: { model.groupFilter }, set: {
                    studyQuotePreparation.retire()
                    quotePlan.retire()
                    sourceStudy?.retire()
                    excerptFind?.retire()
                    model.groupFilter = $0
                })) {
                    Text(tr("הכול", "All")).tag("")
                    ForEach(model.groups, id: \.self) { Text($0).tag($0) }
                }
            }
            if model.topicSources.contains(where: { $0.excerpt != nil }) {
            PinkhaStudyActionRow(tr("לימוד המקורות ברצף", "Read saved excerpts in this group"),
                   icon: .X24.text) { startSourceStudy() }
                .disabled(model.isLoading || model.isSaving)
                .accessibilityIdentifier("pinkha-source-study-start")
            PinkhaStudyActionRow(tr("חיפוש בלשון המקורות", "Find within saved excerpts"),
                   icon: .X24.search) { startExcerptFind() }
                .disabled(model.isLoading || model.isSaving)
                .accessibilityIdentifier("pinkha-excerpt-find-start")
            }

            if visible.isEmpty && !model.isLoading {
                if !model.sources.isEmpty {
                    PinkhaStudyMessage(tr("לא נמצאו מקורות", "No sources found"))
                } else if model.activeSourceDrop == nil && model.error == nil {
                    EmptyStateView(
                        title: tr("עדיין אין כאן מקורות", "No sources here yet"),
                        subtitle: !model.canEdit() ? viewOnlyText : linkedSources.isEmpty
                            ? tr("מקורות שתוסיפו למסמך יופיעו כאן. אפשר גם לגרור לכאן מקור.",
                                 "Sources you add to the document appear here. You can also drag a source here.")
                            : tr("הוסיפו מקורות מהמסמך, כדי ללמוד אותם יחד, להשוות ולכתוב עליהם.",
                                 "Add sources from the document to study, compare and write about them together."),
                        style: .plain)
                }
            }
            ForEach(visible) { source in
                sourceRow(source)
                    .pinkhaStudyRow()
                    .contextMenu {
                        Button(tr("פתיחת מקור", "Open source")) { retireDocumentReferenceComparison(); model.openCollectedSource(source) }
                        Button(tr("היכן כתבתי על זה", "Where have I written about this?")) {
                            retireDocumentReferenceComparison()
                            model.openCollectedSource(source, related: true)
                        }
                        Button(tr("קושיות על המקור", "Questions linked to source in this document")) {
                            retireDocumentReferenceComparison()
                            sourceForQuestions = source
                        }
                        .disabled(model.isLoading)
                        .accessibilityIdentifier("pinkha-source-linked-questions")
                        if source.excerpt != nil {
                            Button(tr("לשון המקור", "Read saved excerpt")) { retireDocumentReferenceComparison(); reviewingCollectedSource = source }
                                .disabled(model.isLoading)
                                .accessibilityIdentifier("pinkha-source-review-saved-excerpt")
                            if model.canInsertIntoDocument() {
                                Button(tr("הוספת ציטוט למסמך", "Insert quote into document")) {
                                    Task { await model.quote(source) }
                                }
                            }
                        }
                        Button(tr("שיוך לסוגיה", "Group by topic")) { retireDocumentReferenceComparison(); groupingSource = source }
                            .disabled(!model.canEdit())
                        Button(tr("הזזה למעלה", "Move up")) {
                            guard let intent = model.moveIntent(for: source, by: -1) else { return }
                            Task { await model.move(intent) }
                        }
                        .disabled(!model.canEdit() || model.isSaving || visible.first?.id == source.id)
                        Button(tr("הזזה למטה", "Move down")) {
                            guard let intent = model.moveIntent(for: source, by: 1) else { return }
                            Task { await model.move(intent) }
                        }
                        .disabled(!model.canEdit() || model.isSaving || visible.last?.id == source.id)
                        Button(tr("הסרה מהלוח", "Remove from basket"), role: .destructive) {
                            Task { await model.remove(source) }
                        }.disabled(!model.canEdit())
                    }
            }
        }
    }

    private var viewOnlyText: String {
        tr("כרגע אפשר כאן רק לעיין, בלי להוסיף.", "You can only read here for now, not add.")
    }

    private var showsSearch: Bool {
        if model.hasSearchQuery { return true }
        switch tab {
        case Self.relatedTab: return model.activeRelated?.documents.isEmpty == false
        case Self.questionsTab: return model.questions.count > 1
        default: return model.sources.count > 1
        }
    }

    /// An unfinished or unconfirmed preparation stays visible even without excerpts.
    private var showsQuotePlan: Bool {
        quotePlan.isActive || quotePlan.plan != nil || quotePlan.error != nil || studyQuotePreparation.error != nil
            || (model.canInsertIntoDocument() && model.topicSources.contains { $0.excerpt != nil })
    }

    /// Sources already linked in the document that are not on the board yet.
    private var linkedSources: [TorahAssociationItem] {
        model.availableSources().filter { item in
            item.kind == .ref && !model.sources.contains {
                $0.association.providerID == item.providerID && $0.association.canonicalKey == item.canonicalKey
            }
        }
    }

    @ViewBuilder
    private var linkedSourcesSection: some View {
        let linked = linkedSources
        if !linked.isEmpty && !model.hasSearchQuery && model.canEdit() && !(model.isLoading && model.sources.isEmpty) {
            PinkhaStudySection {
                if let error = sourcePickerError, !showsSourcePicker { researchError(error) }
                ForEach(linked) { source in
                    PinkhaStudyActionRow(TorahAssociationDisplayFormatter.label(for: source, locale: locale),
                                         icon: .X24.plus, opensScreen: false) { collectSource(source) }
                        .disabled(model.isLoading || model.isSaving || sourcePickerSaving)
                        .accessibilityHint(tr("הוספה ללוח", "Add to study board"))
                        .accessibilityIdentifier("pinkha-research-linked-source-\(source.id)")
                }
            } header: {
                PinkhaStudySectionTitle(tr("מקורות שבמסמך", "Sources in this document"))
            }
        }
    }

    @ViewBuilder
    private func sourceRow(_ source: PinkhaCollectedSource) -> some View {
        let choice = PinkhaSourceComparisonChoice(source: source, locale: locale)
        let row = Button {
            model.selectedSourceID = source.id
            retireDocumentReferenceComparison()
            model.openCollectedSource(source)
        } label: {
            HStack(spacing: 12) {
                PinkhaStudyRowText(choice.referenceTitle, details: [
                    choice.versionTitle,
                    source.group
                ], snippet: source.excerpt?.text)
                PinkhaStudyDisclosure()
            }
            .pinkhaStudyCell()
        }
        .buttonStyle(.plain)
        .accessibilityElement(children: .combine)
        .accessibilityIdentifier("pinkha-source-basket-\(source.id.uuidString)")
        .accessibilityAction(named: Text(tr("קושיות על המקור", "Questions linked to source in this document"))) {
            guard !model.isLoading else { return }
            retireDocumentReferenceComparison()
            sourceForQuestions = source
        }
        let accessibleRow = Group {
            if source.excerpt != nil {
                row.accessibilityAction(named: Text(tr("לשון המקור", "Read saved excerpt"))) {
                    guard !model.isLoading else { return }
                    retireDocumentReferenceComparison()
                    reviewingCollectedSource = source
                }
            } else {
                row
            }
        }
        if let transfer = try? source.transferForInsertion() {
            accessibleRow.onDrag { transfer.itemProvider }
        } else {
            accessibleRow
        }
    }


    private var quotePlanContext: PinkhaResearchQuotePlanPresentation.Context {
        .init(owner: model, spaceID: model.repository.spaceID, objectID: model.repository.objectID,
              group: model.groupFilter, targetBlockID: model.selectedBlockID(),
              snapshotID: model.sourceSnapshotID, canEdit: model.canInsertIntoDocument(),
              isLoading: model.isLoading, isSaving: model.isSaving,
              modalFree: tab == Self.sourcesTab && !showsSourcePicker && !showsQuestionEditor
                && questionStudyEditor == nil && reviewingQuestion == nil && groupingSource == nil
                && sourceForQuestions == nil && reviewingCollectedSource == nil
                && sourceStudy == nil && excerptFind?.presentation == nil
                && documentReferenceComparison?.presentation == nil
                && !showsComparison && !showsCitationReview && !showsSharedDocuments
                && !showsTopicDocuments && !showsTopicQuestions && model.pendingSourceCapture == nil
                && (questionStudy == nil || questionStudy?.isClosed == true))
    }

    private var quotePlanBinding: PinkhaResearchQuotePlanPresentation.Binding {
        let original = model
        return .init(context: { quotePlanContext },
                     input: { try original.topicDocumentsInput() },
                     validateSnapshot: { try original.validateTopicDocumentsSnapshot($0) },
                     read: { try await original.validateTopicDocumentsRead($0) },
                     insert: { try await original.insertComparisonExcerpt($0) })
    }

    @ViewBuilder
    private var quotePlanSection: some View {
        let binding = quotePlanBinding
        PinkhaStudySection {
            if let error = studyQuotePreparation.error { researchError(error) }
            if quotePlan.isPreparing {
                PinkhaStudyLoading(tr("טוען…", "Checking the collected group…"))
            } else if quotePlan.plan?.phase == .retired || quotePlan.plan == nil {
                PinkhaStudyActionRow(tr("הוספת ציטוטים למסמך", "Prepare quotations for writing"),
                       icon: .X24.tick, action: quotePlan.prepareAction(binding))
                    .disabled(!quotePlan.canStart || model.topicSources.isEmpty)
                    .accessibilityIdentifier("pinkha-quote-plan-prepare")
                if quotePlan.hasUnconfirmedInsertion {
                    AnytypeText(tr("לא ברור אם הציטוט הקודם נוסף. בדקו במסמך לפני שתוסיפו שוב.",
                            "A previous insertion is unconfirmed. This window will not resubmit it; inspect the original document."), style: .uxBodyRegular)
                        .accessibilityIdentifier("pinkha-quote-plan-uncertain-barrier")
                } else if let error = quotePlan.error { researchError(error) }
            }
            if let plan = quotePlan.plan, plan.phase != .retired {
                AnytypeText(tr("אפשר לצטט \(plan.eligibleCount) מתוך \(plan.input.sources.count) מקורות.",
                        "\(plan.eligibleCount) of \(plan.input.sources.count) captures in this group can be prepared."), style: .caption1Regular).foregroundStyle(Color.Text.secondary)
                if plan.phase == .selecting {
                    if !quotePlan.preparationRequestedIDs.isEmpty {
                        AnytypeText(tr("בחרתם \(quotePlan.preparationRequestedIDs.count) מקורות. \(quotePlan.unavailablePreparationIDs.count) מהם אי אפשר לצטט, והם מסומנים ברשימה.",
                                "\(quotePlan.preparationRequestedIDs.count) captures were requested from source study; \(quotePlan.unavailablePreparationIDs.count) are unavailable for insertion and remain identified below."), style: .caption1Regular).foregroundStyle(Color.Text.secondary)
                            .accessibilityIdentifier("pinkha-quote-plan-study-selection")
                    }
                    ForEach(plan.input.sources) { source in
                        Button(action: quotePlan.action(.toggle(source.id), binding: binding)) {
                            HStack(spacing: 12) {
                                AnytypeCircleCheckbox(checked: plan.selectedIDs.contains(source.id))
                                quotePlanSourceLabel(source)
                            }
                            .pinkhaStudyCell()
                        }
                        .buttonStyle(.plain)
                        .pinkhaStudyRow()
                        .accessibilityAddTraits(plan.selectedIDs.contains(source.id) ? .isSelected : [])
                        .disabled(!quotePlan.canAct || !plan.canSelect(source.id))
                        .accessibilityIdentifier("pinkha-quote-plan-choice-\(source.id.uuidString)")
                        if quotePlan.unavailablePreparationIDs.contains(source.id) {
                            AnytypeText(tr("את המקור הזה אי אפשר לצטט כאן.",
                                    "This requested study capture could not be selected for insertion."), style: .caption1Regular).foregroundStyle(Color.Text.secondary)
                                .accessibilityIdentifier("pinkha-quote-plan-study-unavailable-\(source.id.uuidString)")
                        }
                        if !plan.canSelect(source.id) {
                            AnytypeText(tr("לא ידוע מאיזו מהדורה הלשון, ולכן אי אפשר לצטט.",
                                    "No retained capture with a qualified edition is available for insertion."), style: .caption1Regular).foregroundStyle(Color.Text.secondary)
                        }
                    }
                    if !plan.selectedIDs.isEmpty {
                        PinkhaStudySectionTitle(tr("סדר הציטוטים", "Preparation order"))
                        ForEach(plan.selectedIDs, id: \.self) { id in
                            if let source = plan.input.source(for: id) {
                                HStack(spacing: 8) {
                                    quotePlanSourceLabel(source)
                                    PinkhaStudyButton(tr("למעלה", "Up"),
                                           action: quotePlan.action(.move(id, -1), binding: binding))
                                        .disabled(plan.selectedIDs.first == id || !quotePlan.canAct)
                                    PinkhaStudyButton(tr("למטה", "Down"),
                                           action: quotePlan.action(.move(id, 1), binding: binding))
                                        .disabled(plan.selectedIDs.last == id || !quotePlan.canAct)
                                }
                            }
                        }
                    }
                    PinkhaStudyButton(tr("המשך", "Review selected quotations"),
                           action: quotePlan.action(.beginReview, binding: binding))
                        .disabled(plan.selectedIDs.isEmpty || !quotePlan.canAct)
                        .accessibilityIdentifier("pinkha-quote-plan-review")
                } else {
                    ForEach(plan.selectedIDs, id: \.self) { id in
                        if let source = plan.input.source(for: id) {
                            Button(action: quotePlan.action(.select(id), binding: binding)) {
                                HStack(spacing: 12) {
                                    quotePlanSourceLabel(source)
                                    AnytypeText(quotePlanOutcome(plan.outcomes[id] ?? .pending), style: .relation2Regular)
                                        .foregroundStyle(Color.Text.secondary)
                                    if plan.currentID == id { PinkhaStudyCheckmark() }
                                }
                                .pinkhaStudyCell()
                            }
                            .buttonStyle(.plain)
                            .pinkhaStudyRow()
                            .accessibilityAddTraits(plan.currentID == id ? .isSelected : [])
                            .disabled(!quotePlan.canAct || plan.phase != .reviewing)
                            .accessibilityIdentifier("pinkha-quote-plan-review-choice-\(id.uuidString)")
                        }
                    }
                    if let source = plan.currentSource {
                        if let excerpt = source.excerpt {
                            AnytypeText(excerpt.text, style: .bodyRegular).lineLimit(8).textSelection(.enabled)
                                .accessibilityIdentifier("pinkha-quote-plan-retained-preview")
                        }
                        PinkhaStudyButton(tr("הציטוט המלא", "Read the complete retained excerpt"),
                               action: quotePlan.action(.preview(source.id), binding: binding))
                            .disabled(!quotePlan.canAct || plan.phase != .reviewing)
                            .accessibilityIdentifier("pinkha-quote-plan-read")
                        HStack {
                            PinkhaStudyButton(tr("הקודם", "Previous"), action: quotePlan.action(.step(-1), binding: binding))
                                .disabled(plan.selectedIDs.first == source.id || !quotePlan.canAct)
                            Spacer()
                            PinkhaStudyButton(tr("הבא", "Next"), action: quotePlan.action(.step(1), binding: binding))
                                .disabled(plan.selectedIDs.last == source.id || !quotePlan.canAct)
                        }
                        PinkhaStudyActionRow(tr("הוספת הציטוט למסמך", "Insert this quotation into the document"),
                               icon: .X24.plusRounded,
                               action: quotePlan.action(.insert, binding: binding))
                            .disabled(!quotePlan.canAct || plan.phase != .reviewing || plan.outcomes[source.id] != .pending)
                            .accessibilityIdentifier("pinkha-quote-plan-insert")
                        PinkhaStudyButton(tr("דילוג", "Skip this quotation"),
                               action: quotePlan.action(.skip, binding: binding))
                            .disabled(!quotePlan.canAct || plan.phase != .reviewing || plan.outcomes[source.id] != .pending)
                    }
                    AnytypeText(tr("נוספו \(plan.confirmedCount) ציטוטים.", "\(plan.confirmedCount) insertions were acknowledged."), style: .caption1Regular).accessibilityIdentifier("pinkha-quote-plan-acknowledged")
                    if plan.phase == .stopped {
                        AnytypeText(tr("ההוספה נעצרה. בדקו במסמך מה כבר נוסף לפני שתתחילו שוב.",
                                "The plan stopped. Check the document and sources before preparing again. An unconfirmed insertion will not be resubmitted from this plan."), style: .uxBodyRegular)
                            .foregroundStyle(Color.Text.secondary)
                            .accessibilityIdentifier("pinkha-quote-plan-stopped")
                    }
                }
                PinkhaStudyButton(tr("סיום", "Close preparation plan"), action: quotePlan.closeAction(binding))
                    .accessibilityIdentifier("pinkha-quote-plan-close")
            }
            if quotePlan.plan?.isBusy == true {
                PinkhaStudyLoading(tr("מוסיף…", "Waiting for the original operation to return…"))
                    .accessibilityIdentifier("pinkha-quote-plan-operation-pending")
            } else if quotePlan.isReturning {
                PinkhaStudyLoading(tr("רק רגע…", "Checking return to the same collected group…"))
            }
        } header: {
            PinkhaStudySectionTitle(tr("ציטוטים", "Quotations for writing"))
        }
        .accessibilityIdentifier("pinkha-quote-plan")
    }

    private func quotePlanSourceLabel(_ source: PinkhaCollectedSource) -> some View {
        let choice = PinkhaSourceComparisonChoice(source: source, locale: locale)
        return PinkhaStudyRowText(choice.referenceTitle, details: [choice.providerID, choice.versionTitle, choice.license])
    }

    private func quotePlanOutcome(_ outcome: PinkhaResearchQuotePlan.Outcome) -> String {
        switch outcome {
        case .pending: tr("טרם נוסף", "Pending")
        case .confirmed: tr("נוסף", "Insertion acknowledged")
        case .unconfirmed: tr("לא ברור אם נוסף", "Insertion unconfirmed")
        case .skipped: tr("דילגתם", "Skipped")
        }
    }

    private func quotePlanReview(_ child: PinkhaResearchQuotePlanPresentation.Preview) -> some View {
        let binding = quotePlanBinding
        return PinkhaCollectedSourceReviewView(model: model, source: child.source, presentation: .init(
            controls: AnyView(PinkhaStudyNote(tr("לעיון בלבד. חזרו לרשימה כדי להוסיף את הציטוט.",
                                      "Read only; return to the plan to insert a quotation."))),
            isCurrent: { quotePlan.previewIsCurrent(child, binding: binding) },
            validate: { try await quotePlan.validatePreview(child, binding: binding) },
            readerWillOpen: { try quotePlan.readerWillOpen(child, input: $0, binding: binding) },
            retry: { quotePlan.retryPreview(child, binding: binding) },
            retire: { quotePlan.closePreview(child) }))
            .id(child.renderID)
    }

    private var questionsSection: some View {
        PinkhaStudySection {
            if !model.questions.isEmpty {
                PinkhaStudyToggle(tr("גם קושיות מיושבות", "Include resolved"), isOn: Binding(
                    get: { model.showsResolved }, set: { model.showsResolved = $0 }))
                    .accessibilityIdentifier("pinkha-research-include-resolved")
            }
            if model.questions.count > 1 || model.questionKindFilter != nil || model.questionTopicFilter != nil {
                PinkhaStudyPicker(tr("סוג הקושיה", "Question kind"), value: PinkhaResearchQuestionKindText.filterLabel(model.questionKindFilter, hebrew: he), selection: Binding(
                    get: { model.questionKindFilter }, set: { model.questionKindFilter = $0 })) {
                    Text(tr("כל הסוגים", "All kinds")).tag(PinkhaQuestionKind?.none)
                    ForEach(PinkhaResearchQuestionKindText.orderedKinds, id: \.self) { kind in
                        Text(PinkhaResearchQuestionKindText.label(kind, hebrew: he)).tag(Optional(kind))
                    }
                }
                .accessibilityIdentifier("pinkha-research-question-kind")
                questionTopicControls
            }
            if model.filteredQuestions.count > 1 {
                PinkhaStudyActionRow(tr("לימוד הקושיות ברצף", "Review displayed questions"),
                       icon: .X24.View.gallery) { startQuestionStudy() }
                    .disabled(model.isLoading || model.isSaving)
                    .accessibilityIdentifier("pinkha-question-study-start")
            }
            if model.questions.isEmpty && !model.isLoading && model.error == nil {
                EmptyStateView(
                    title: tr("עדיין אין כאן קושיות", "No questions here yet"),
                    subtitle: !model.canEdit() ? viewOnlyText : tr("עמדו על שורה במסמך וכתבו עליה קושיה. אפשר להוסיף תירוץ אחר כך.",
                                 "Place the cursor on a line in the document and write a question about it. You can add an answer later."),
                    style: .plain,
                    buttonData: model.canEdit() && model.selectedBlockID() != nil
                        ? .init(title: tr("קושיה חדשה", "New question")) { startNewQuestion() } : nil)
            } else if model.filteredQuestions.isEmpty && !model.questions.isEmpty
                        && (model.questionTopicFilter == nil || model.activeQuestionTopics != nil) {
                PinkhaStudyMessage(model.hasSearchQuery || model.questionKindFilter != nil || model.questionTopicFilter != nil
                    ? tr("לא נמצאו קושיות", "No matching questions")
                    : tr("כל הקושיות מיושבות", "All questions are resolved"))
            }
            ForEach(model.filteredQuestions) { question in
                Button { retireDocumentReferenceComparison(); model.openQuestion(question) } label: {
                    HStack(spacing: 12) {
                        PinkhaStudyRowText(question.text, details: [
                            PinkhaResearchQuestionKindText.label(question.kind, hebrew: he)
                                + (question.state == .resolved ? " · " + tr("מיושבת", "Resolved") : "")
                        ], snippet: question.resolution, titleLineLimit: 4)
                        PinkhaStudyDisclosure()
                    }
                    .pinkhaStudyCell()
                }
                .buttonStyle(.plain)
                .pinkhaStudyRow()
                .accessibilityValue(question.state == .resolved ? tr("מיושבת", "Resolved") : tr("פתוחה", "Open"))
                .accessibilityIdentifier("pinkha-open-question-\(question.id.uuidString)")
                .accessibilityAction(named: Text(tr("הקושיה והתירוץ", "View question and resolution"))) {
                    retireDocumentReferenceComparison()
                    reviewingQuestion = question
                }
                .contextMenu {
                    Button(tr("הקושיה והתירוץ", "View question and resolution")) {
                        retireDocumentReferenceComparison()
                        reviewingQuestion = question
                    }
                    Button(tr("לימוד ברצף מכאן", "Review from this question")) {
                        startQuestionStudy(at: question.id)
                    }
                    .disabled(model.isLoading || model.isSaving)
                    Button(tr("עריכה", "Edit")) {
                        editingQuestion = question
                        retireDocumentReferenceComparison()
                        showsQuestionEditor = true
                    }.disabled(!model.canEdit())
                    Button(question.state == .resolved ? tr("החזרה לעיון", "Reopen") : tr("סימון כמיושבת", "Resolve")) {
                        Task { await model.toggle(question) }
                    }.disabled(!model.canEdit())
                    Button(tr("למקום במסמך", "Go to document location")) { retireDocumentReferenceComparison(); model.openQuestion(question) }
                }
            }
        }
    }


    @ViewBuilder
    private var questionTopicControls: some View {
        if !model.questions.isEmpty || model.questionTopicFilter != nil {
            let projection = model.activeQuestionTopics
            let choices = projection?.choices ?? []
            let labels = choices.map { $0.label(locale: locale) }
            if !choices.isEmpty || model.questionTopicFilter != nil {
            PinkhaStudyPicker(tr("נושא", "Linked topic"), value: model.questionTopicFilter.map { selected in
                choices.first { $0.id == selected }?.label(locale: locale) ?? tr("הנושא שנבחר", "Selected topic")
            } ?? tr("כל הנושאים", "All topics"), selection: Binding(
                get: { model.questionTopicFilter }, set: { model.questionTopicFilter = $0 })) {
                Text(tr("כל הנושאים", "All topics")).tag(PinkhaResearchQuestionTopics.TopicID?.none)
                ForEach(choices) { choice in
                    Text(choice.label(locale: locale) + (labels.filter { $0 == choice.label(locale: locale) }.count > 1
                        ? " · " + choice.id.providerID : ""))
                        .tag(Optional(choice.id))
                }
                if let selected = model.questionTopicFilter, !choices.contains(where: { $0.id == selected }) {
                    Text(tr("הנושא שנבחר", "Selected topic"))
                        .tag(Optional(selected))
                }
            }
            .accessibilityIdentifier("pinkha-research-question-topic")
            }
            if model.questionTopicsAreLoading {
                PinkhaStudyLoading(tr("טוען נושאים…", "Loading linked topics"))
                    .accessibilityIdentifier("pinkha-research-question-topics-loading")
            } else if let projection {
                if projection.unavailableRecordCount > 0 {
                    AnytypeText(tr("חלק מהנושאים אינם מוצגים.",
                                   "Some topic associations cannot be used for filtering."), style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                        .accessibilityIdentifier("pinkha-research-question-topics-incomplete")
                }
                if let selected = model.questionTopicFilter, !choices.contains(where: { $0.id == selected }) {
                    AnytypeText(tr("הנושא שבחרתם כבר אינו מופיע.",
                                   "The selected topic is unavailable in the current list."), style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                }
            } else if !model.isLoading {
                AnytypeText(tr("הנושאים לא נטענו.", "Linked topics could not be loaded."),
                            style: .caption1Regular)
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityIdentifier("pinkha-research-question-topics-unavailable")
                if let error = model.questionTopicReadError { researchError(error) }
                PinkhaStudyButton(tr("נסו שוב", "Reload topics")) {
                    questionTopicRetryTask?.cancel()
                    questionTopicRetryTask = Task { await model.reloadQuestionTopics() }
                }
                .disabled(model.questionTopicInput == nil)
                .accessibilityIdentifier("pinkha-research-question-topics-retry")
            }
        }
    }

    private var relatedSection: some View {
        PinkhaStudySection {
            PinkhaStudyActionRow(tr("מסמכים על המקורות האלה", "Documents for this collected group"), icon: .X24.objects) { retireDocumentReferenceComparison(); showsTopicDocuments = true }
                .disabled(model.topicSources.isEmpty || model.isLoading || model.isSaving)
                .accessibilityIdentifier("pinkha-study-topic-documents")
            PinkhaStudyActionRow(tr("מסמכים על שני מקורות יחד", "Documents for two sources"), icon: .X24.object) { retireDocumentReferenceComparison(); showsSharedDocuments = true }
                .disabled(model.sources.count < 2 || model.isLoading || model.isSaving)
                .accessibilityIdentifier("pinkha-study-shared-documents")
            if let source = model.activeSource {
                PinkhaStudyPicker(tr("מקור", "Source"), value: source.title(prefersHebrew: he), selection: Binding(
                    get: { model.activeSource?.id ?? source.id },
                    set: { model.selectedSourceID = $0 })) {
                    ForEach(model.topicSources) { Text($0.title(prefersHebrew: he)).tag($0.id) }
                }
                if model.relatedIsLoading {
                    PinkhaStudyLoading()
                    if model.activeRelated != nil {
                        AnytypeText(tr("מתעדכן…", "Showing previous results while refreshing"),
                                    style: .caption1Regular)
                            .foregroundStyle(Color.Text.secondary)
                            .accessibilityIdentifier("pinkha-related-previous-results")
                    }
                }
                if let error = model.activeRelatedError {
                    researchError(error)
                    PinkhaStudyButton(tr("נסו שוב", "Retry")) {
                        relatedRetryTask?.cancel()
                        relatedRetryTask = Task { await model.reloadRelated(force: true) }
                    }
                }
                if let snapshot = model.activeRelated {
                    let documents = model.relatedDocumentList.documents
                    relatedDocumentControls
                    if snapshot.coverage != .spaceWide || !snapshot.limitations.isEmpty {
                        AnytypeText(snapshot.coverage == .currentDocumentOnly
                            ? tr("מהמסמך הזה בלבד", "Results from this document")
                            : tr("ייתכן שיש עוד", "Currently available links"),
                            style: .caption1Regular).foregroundStyle(Color.Text.secondary)
                    }
                    if documents.isEmpty && !model.relatedIsLoading {
                        AnytypeText(model.hasSearchQuery || model.hasRelatedDocumentFilters
                            ? tr("לא נמצאו מסמכים", "No links match this search and these filters")
                            : tr("עדיין לא כתבתם על המקור הזה", "No linked documents found"), style: .bodyRegular)
                            .foregroundStyle(Color.Text.secondary)
                    }
                    ForEach(documents) { document in
                        Button { retireDocumentReferenceComparison(); model.openDocument(document) } label: {
                            HStack(spacing: 12) {
                                IconView(icon: Emoji(document.iconEmoji).map { Icon.object(.emoji($0)) } ?? .asset(.X24.object))
                                    .frame(width: 48, height: 48)
                                    .accessibilityHidden(true)
                                PinkhaStudyRowText(document.title, details: relatedDocumentDetails(document),
                                                   snippet: document.snippet)
                                PinkhaStudyDisclosure()
                            }
                            .pinkhaStudyCell()
                        }
                        .buttonStyle(.plain)
                        .pinkhaStudyRow()
                        .accessibilityIdentifier("pinkha-study-related-\(document.id)")
                    }
                }
                PinkhaStudyActionRow(tr("כל מה שכתבתי על המקור", "All links to source"), icon: .X24.linkToExistingObject) { retireDocumentReferenceComparison(); model.openCollectedSource(source, related: true) }
            } else {
                AnytypeText(model.sources.isEmpty
                    ? tr("הוסיפו מקור כדי לראות היכן כתבתם עליו", "Collect a source to show linked documents")
                    : tr("אין מקורות בסוגיה הזאת", "No sources in the selected topic"),
                    style: .bodyRegular)
                    .foregroundStyle(Color.Text.secondary)
            }
        }
    }

    private var relatedKindLabel: String {
        switch model.relatedKindFilter {
        case .all: tr("מסמכים והערות", "Documents and notes")
        case .documents: tr("מסמכים", "Documents")
        case .notes: tr("הערות", "Notes")
        }
    }

    private var relatedTargetLabel: String {
        switch model.relatedTargetFilter {
        case .all: tr("הכול", "All targets")
        case .documents: tr("המסמך כולו", "Whole document")
        case .passages: tr("קטע במסמך", "Linked passage")
        }
    }

    @ViewBuilder
    private var relatedDocumentControls: some View {
        PinkhaStudyPicker(tr("הצג", "Show"), value: relatedKindLabel, selection: Binding(
            get: { model.relatedKindFilter }, set: { model.relatedKindFilter = $0 })) {
            Text(tr("מסמכים והערות", "Documents and notes")).tag(PinkhaResearchRelatedDocumentList.KindFilter.all)
            Text(tr("מסמכים", "Documents")).tag(PinkhaResearchRelatedDocumentList.KindFilter.documents)
            Text(tr("הערות", "Notes")).tag(PinkhaResearchRelatedDocumentList.KindFilter.notes)
        }
        .accessibilityIdentifier("pinkha-study-related-kind")
        PinkhaStudyPicker(tr("מה מקושר", "Link target"), value: relatedTargetLabel, selection: Binding(
            get: { model.relatedTargetFilter }, set: { model.relatedTargetFilter = $0 })) {
            Text(tr("הכול", "All targets")).tag(PinkhaResearchRelatedDocumentList.TargetFilter.all)
            Text(tr("המסמך כולו", "Whole document")).tag(PinkhaResearchRelatedDocumentList.TargetFilter.documents)
            Text(tr("קטע במסמך", "Linked passage")).tag(PinkhaResearchRelatedDocumentList.TargetFilter.passages)
        }
        .accessibilityIdentifier("pinkha-study-related-target")
        PinkhaStudyPicker(tr("מיון", "Sort"), value: model.relatedOrdering == .title
            ? tr("לפי כותרת", "Title") : tr("עודכן לאחרונה", "Recently updated"), selection: Binding(
            get: { model.relatedOrdering }, set: { model.relatedOrdering = $0 })) {
            Text(tr("לפי כותרת", "Title")).tag(PinkhaResearchRelatedDocumentList.Ordering.title)
            Text(tr("עודכן לאחרונה", "Recently updated")).tag(PinkhaResearchRelatedDocumentList.Ordering.recentlyUpdated)
        }
        .accessibilityIdentifier("pinkha-study-related-order")
        if model.hasRelatedDocumentFilters {
            PinkhaStudyButton(tr("ניקוי הסינון", "Clear link filters")) { model.resetRelatedDocumentFilters() }
                .accessibilityIdentifier("pinkha-study-related-reset")
        }
    }

    private func relatedDocumentDetails(_ document: TorahRelatedDocument) -> [String?] {
        [
            (document.kind == .note ? tr("הערה", "Note") : tr("מסמך", "Document"))
                + (document.blockID?.isEmpty == false ? " · " + tr("קטע במסמך", "Linked passage") : ""),
            document.updatedAt.map {
                tr("עודכן: ", "Updated: ")
                    + $0.formatted(Date.FormatStyle(date: .numeric, time: .shortened).locale(locale))
            }
        ]
    }

    private var sourcePicker: some View {
        NavigationStack {
            PinkhaStudyList {
                if let error = sourcePickerError {
                    PinkhaStudySection { researchError(error) }
                }
                ForEach(model.availableSources().filter { $0.kind == .ref }) { source in
                    Button {
                        collectSource(source)
                    } label: {
                        PinkhaStudyRowText(TorahAssociationDisplayFormatter.label(for: source, locale: locale))
                            .pinkhaStudyCell()
                    }
                    .buttonStyle(.plain)
                    .disabled(!model.canEdit() || model.isSaving || sourcePickerSaving)
                    .accessibilityIdentifier("pinkha-research-source-choice-\(source.id)")
                }
                if sourcePickerSaving {
                    PinkhaStudyLoading(tr("שומר…", "Saving source…"))
                        .accessibilityIdentifier("pinkha-research-source-saving")
                }
            }
            .pinkhaStudyHeader(tr("הוספת מקור", "Collect a source")) {
                PinkhaStudyHeaderButton(tr("סגירה", "Close")) {
                    guard !sourcePickerSaving else { return }
                    showsSourcePicker = false
                }
                .disabled(sourcePickerSaving)
            }
        }
        .presentationDetents([.medium, .large])
        .interactiveDismissDisabled(sourcePickerSaving)
    }

    private func collectSource(_ source: TorahAssociationItem) {
        guard !sourcePickerSaving, !model.isSaving, model.canEdit() else { return }
        // Latch admission before scheduling, and keep this modal's result local.
        sourcePickerSaving = true
        sourcePickerError = nil
        Task { @MainActor in
            defer { sourcePickerSaving = false }
            do {
                try await model.collect(source)
                // The original save returned its acknowledgement. A later
                // cancelled refresh must not turn that success into a retry.
                showsSourcePicker = false
            } catch {
                sourcePickerError = error
            }
        }
    }

    private func researchError(_ error: Error) -> some View {
        AnytypeText(PinkhaResearchErrorText.message(error, hebrew: he), style: .bodyRegular)
            .foregroundStyle(Color.Text.secondary)
            .accessibilityIdentifier("pinkha-research-error")
    }
}

enum PinkhaResearchErrorText {
    static func message(_ error: Error, hebrew: Bool) -> String {
        if let value = error as? AnytypePinkhaResearchMetadataStore.Failure {
            switch value {
            case .writeUncertain:
                return hebrew ? "לא ברור אם זה נשמר. בדקו במסמך לפני שתנסו שוב."
                    : "Saving could not be verified. Check the document before trying again."
            case .conflict, .readbackFailed:
                return hebrew ? "המסמך השתנה. רעננו כדי להמשיך." : "The document changed. Refresh to continue."
            case .closedDocument, .wrongScope:
                return hebrew ? "המסמך השתנה. סגרו את הלוח ופתחו אותו שוב."
                    : "The document changed. Reopen the writing tools."
            case .permissionDenied:
                return hebrew ? "אין כעת הרשאה לשנות את המסמך." : "You cannot currently edit this document."
            default:
                break
            }
        }
        if let value = error as? PinkhaResearchError {
            switch value {
            case .writeConflict:
                return hebrew ? "המסמך השתנה. רעננו כדי להמשיך." : "The document changed. Refresh to continue."
            case .readOnly:
                return hebrew ? "המסמך פתוח לקריאה בלבד." : "This document is read-only."
            case .missingBlock, .missingItem:
                return hebrew ? "המקום במסמך השתנה. רעננו כדי להמשיך." : "This location changed. Refresh to continue."
            case .excerptRetentionNotAllowed:
                return hebrew ? "אפשר לשמור כאן רק את מראה המקום." : "You can save a source link."
            case .sourceEditionUnavailable:
                return hebrew ? "לשון המקור שמורה, אבל לא ידוע מאיזו מהדורה היא. בחרו את המהדורה מתוך המקור עצמו."
                    : "The collected excerpt is preserved, but its edition identity cannot be reopened. Select the original edition through the source provider."
            default:
                break
            }
        }
        if let localized = error as? LocalizedError, let message = localized.errorDescription {
            return message
        }
        return hebrew ? "משהו השתבש. נסו שוב." : "Unable to complete this now. Try again."
    }
}


@Observable
@MainActor
final class PinkhaResearchQuotePlanPresentation {
    typealias Plan = PinkhaResearchQuotePlan
    typealias Input = Plan.Input

    struct Context: Equatable {
        let owner: ObjectIdentifier
        let space: Data
        let object: Data
        let group: Data
        let target: Data?
        let snapshotID: UUID?
        let canEdit: Bool
        let isLoading: Bool
        let isSaving: Bool
        let modalFree: Bool

        init(owner: AnyObject, spaceID: String, objectID: String, group: String,
             targetBlockID: String?, snapshotID: UUID?, canEdit: Bool,
             isLoading: Bool, isSaving: Bool, modalFree: Bool) {
            self.owner = ObjectIdentifier(owner)
            space = Data(spaceID.utf8)
            object = Data(objectID.utf8)
            self.group = Data(group.utf8)
            target = targetBlockID.map { Data($0.utf8) }
            self.snapshotID = snapshotID
            self.canEdit = canEdit
            self.isLoading = isLoading
            self.isSaving = isSaving
            self.modalFree = modalFree
        }

        var ready: Bool { canEdit && !isLoading && !isSaving && modalFree && snapshotID != nil }
        func sameScope(as other: Self) -> Bool {
            owner == other.owner && space == other.space && object == other.object
                && group == other.group && target == other.target
        }
    }

    /// This adapter calls the existing model/owner. Injected fixture closures
    /// exercise this consumer, not native authorization or persistence.
    @MainActor
    final class Binding {
        let context: () -> Context
        let input: () throws -> Input
        let validateSnapshot: (Input) throws -> Void
        let read: (Input) async throws -> Void
        let insert: (Plan.Request) async throws -> Void

        init(context: @escaping () -> Context, input: @escaping () throws -> Input,
             validateSnapshot: @escaping (Input) throws -> Void,
             read: @escaping (Input) async throws -> Void,
             insert: @escaping (Plan.Request) async throws -> Void) {
            self.context = context
            self.input = input
            self.validateSnapshot = validateSnapshot
            self.read = read
            self.insert = insert
        }
    }

    enum Command {
        case toggle(UUID), move(UUID, Int), beginReview, select(UUID), step(Int), skip, insert, preview(UUID)
        var sourceID: UUID? {
            switch self {
            case .toggle(let id), .move(let id, _), .select(let id), .preview(let id): id
            default: nil
            }
        }
    }

    struct Preview: Identifiable {
        let id: UUID
        let renderID: UUID
        let planID: UUID
        let input: Input
        let source: PinkhaCollectedSource
    }

    private(set) var plan: Plan?
    private(set) var preparationRequestedIDs: [UUID] = []
    private(set) var unavailablePreparationIDs: [UUID] = []
    private(set) var isPreparing = false
    private(set) var error: Error?
    private(set) var preview: Preview?
    private(set) var dismissingPreviewID: UUID?
    private(set) var isReturning = false
    private(set) var visible = false
    private var epoch = UUID()
    private var current: Context?
    private var prepareID: UUID?
    private var returnID: UUID?
    private var pendingPreview: Preview?
    @ObservationIgnored private var readTask: Task<Void, Never>?
    @ObservationIgnored private var writeTask: Task<Void, Never>?

    var isBusy: Bool { isPreparing || isReturning || plan?.isBusy == true }
    var isActive: Bool { isPreparing || hasPreview || (plan != nil && plan?.phase != .retired) }
    var hasPreview: Bool { preview != nil || dismissingPreviewID != nil || isReturning }
    var hasUnconfirmedInsertion: Bool { plan?.outcomes.values.contains(.unconfirmed) == true }
    var canStart: Bool {
        visible && current?.ready == true && !isBusy && !hasPreview && !hasUnconfirmedInsertion
            && (plan == nil || plan?.phase == .retired || plan?.phase == .stopped)
    }
    /// The actual Study is still retained here. Its outer dismissal is required
    /// before canStart or the shared original preparation path can be admitted.
    func canStageStudyPreparation(_ context: Context) -> Bool {
        visible && !isActive && !isBusy && !hasPreview && !hasUnconfirmedInsertion
            && context.canEdit && !context.isLoading && !context.isSaving
            && context.snapshotID != nil && current?.sameScope(as: context) == true
            && current?.snapshotID == context.snapshotID
    }

    var canAct: Bool {
        visible && current?.ready == true && !isBusy && !hasPreview
            && plan?.phase != .retired && plan?.phase != .stopped
    }

    func appear(_ binding: Binding) {
        if visible { observe(binding.context()); return }
        retire()
        visible = true
        current = binding.context()
    }

    func observe(_ context: Context) {
        guard visible else { return }
        if let current, current != context {
            let ownWrite = plan?.isBusy == true
                && (plan?.phase == .inserting || plan?.phase == .refreshing)
            if !(ownWrite && current.sameScope(as: context) && context.canEdit && context.modalFree) {
                retire()
            }
        }
        current = context
    }

    func disappear() {
        visible = false
        retire()
    }

    func retire() {
        epoch = UUID()
        prepareID = nil
        returnID = nil
        isPreparing = false
        isReturning = false
        readTask?.cancel()
        readTask = nil
        plan?.retire()
        preparationRequestedIDs = []
        unavailablePreparationIDs = []
        if let preview {
            pendingPreview = preview
            dismissingPreviewID = preview.id
        }
        preview = nil
        // The write Task and original Plan reservation are intentionally retained
        // until the actual operation returns. UI cancellation is not a drain.
    }

    func prepareAction(_ binding: Binding,
                       origin: PinkhaResearchSourceStudyQuotePreparation? = nil) -> () -> Void {
        let renderedEpoch = epoch
        let renderedContext = binding.context()
        return { [weak self] in
            guard let self, self.epoch == renderedEpoch, self.canStart,
                  self.current == renderedContext, binding.context() == renderedContext else { return }
            let input: Input
            do {
                input = try binding.input()
                try binding.validateSnapshot(input)
                try origin?.validate(input)
                guard input.sourceSnapshotID == renderedContext.snapshotID else { return }
            } catch {
                self.error = error
                return
            }
            self.plan?.retire()
            self.epoch = UUID()
            let admittedEpoch = self.epoch
            let requestID = UUID()
            self.prepareID = requestID
            self.isPreparing = true
            self.error = nil
            self.preparationRequestedIDs = []
            self.unavailablePreparationIDs = []
            self.readTask = Task { @MainActor [weak self] in
                defer {
                    if let self, self.prepareID == requestID {
                        self.prepareID = nil
                        self.isPreparing = false
                        self.readTask = nil
                    }
                }
                do {
                    try Task.checkCancellation()
                    try await binding.read(input)
                    try Task.checkCancellation()
                    guard let self, self.visible, self.epoch == admittedEpoch,
                          self.prepareID == requestID,
                          binding.context() == renderedContext else { return }
                    try binding.validateSnapshot(input)
                    if let origin { try origin.validate(try binding.input()) }
                    let prepared = Plan(input: input)
                    var unavailable: [UUID] = []
                    if let origin {
                        for sourceID in origin.requestedIDs {
                            if prepared.canSelect(sourceID) {
                                guard prepared.toggle(prepared.action(for: sourceID)) else {
                                    throw Plan.Failure.staleAction
                                }
                            } else {
                                unavailable.append(sourceID)
                            }
                        }
                    }
                    self.plan = prepared
                    self.preparationRequestedIDs = origin?.requestedIDs ?? []
                    self.unavailablePreparationIDs = unavailable
                    self.current = binding.context()
                } catch {
                    if let self, self.epoch == admittedEpoch, self.prepareID == requestID {
                        self.error = error
                    }
                }
            }
        }
    }

    /// Both the production Buttons and the fixtures use this exact factory.
    /// Retained actions carry the rendered plan, visit, scope and revision.
    func action(_ command: Command, binding: Binding) -> () -> Void {
        let renderedPlan = plan
        let renderedEpoch = epoch
        let renderedContext = binding.context()
        let action = plan?.action(for: command.sourceID ?? plan?.currentID)
        return { [weak self, weak renderedPlan] in
            guard let self, let renderedPlan, let action,
                  self.plan === renderedPlan, self.epoch == renderedEpoch, self.canAct,
                  self.current == renderedContext, binding.context() == renderedContext,
                  renderedPlan.accepts(action) else { return }
            do { try binding.validateSnapshot(renderedPlan.input) }
            catch { self.error = error; self.retire(); return }
            switch command {
            case .toggle: _ = renderedPlan.toggle(action)
            case .move(_, let distance): _ = renderedPlan.move(action, by: distance)
            case .beginReview: _ = renderedPlan.beginReview(action)
            case .select: _ = renderedPlan.select(action)
            case .step(let distance): _ = renderedPlan.step(action, by: distance)
            case .skip: _ = renderedPlan.skip(action)
            case .insert:
                guard let attempt = renderedPlan.reserve(action) else { return }
                self.startInsertion(attempt, plan: renderedPlan, epoch: renderedEpoch,
                                    scope: renderedContext, binding: binding)
            case .preview(let sourceID):
                guard let source = renderedPlan.input.source(for: sourceID), source.capturedDocument != nil else { return }
                renderedPlan.invalidateActions()
                self.preview = Preview(id: UUID(), renderID: UUID(), planID: renderedPlan.id,
                                       input: renderedPlan.input, source: source)
            }
        }
    }

    private func startInsertion(_ attempt: Plan.Attempt, plan: Plan, epoch: UUID,
                                scope: Context, binding: Binding) {
        writeTask = Task { @MainActor [self] in
            await plan.perform(attempt, validate: { [weak self] in
                guard let self, self.currentAttempt(plan, epoch: epoch, scope: scope, binding: binding,
                                                   allowsOwnSaving: false) else { throw Plan.Failure.staleAction }
                try binding.validateSnapshot(attempt.input)
                try await binding.read(attempt.input)
                try Task.checkCancellation()
                guard self.currentAttempt(plan, epoch: epoch, scope: scope, binding: binding,
                                          allowsOwnSaving: false) else { throw Plan.Failure.staleAction }
                try binding.validateSnapshot(attempt.input)
            }, operation: { [weak self] request in
                guard let self, self.currentAttempt(plan, epoch: epoch, scope: scope, binding: binding,
                                                   allowsOwnSaving: false) else { throw Plan.Failure.staleAction }
                try binding.validateSnapshot(attempt.input)
                try await binding.insert(request)
            }, refresh: { [weak self] in
                guard let self, self.currentAttempt(plan, epoch: epoch, scope: scope, binding: binding,
                                                   allowsOwnSaving: true) else { throw Plan.Failure.staleAction }
                let input = try binding.input()
                try binding.validateSnapshot(input)
                try attempt.input.validateSources(input.sources, spaceID: input.spaceID,
                                                   objectID: input.objectID, group: input.group)
                try await binding.read(input)
                try Task.checkCancellation()
                guard self.currentAttempt(plan, epoch: epoch, scope: scope, binding: binding,
                                          allowsOwnSaving: true) else { throw Plan.Failure.staleAction }
                try binding.validateSnapshot(input)
                self.current = binding.context()
                return input
            })
            if self.plan === plan {
                self.current = binding.context()
                self.error = plan.error
            }
            self.writeTask = nil
        }
    }

    private func currentAttempt(_ plan: Plan, epoch: UUID, scope: Context,
                                binding: Binding, allowsOwnSaving: Bool) -> Bool {
        let now = binding.context()
        guard visible, self.epoch == epoch, self.plan === plan, plan.phase != .retired,
              !hasPreview, now.sameScope(as: scope), now.canEdit, now.modalFree else { return false }
        if allowsOwnSaving { return now.ready }
        return now == scope && now.ready
    }

    func previewIsCurrent(_ child: Preview, binding: Binding) -> Bool {
        guard visible, preview?.id == child.id, preview?.renderID == child.renderID,
              plan?.id == child.planID, plan?.phase != .retired,
              plan?.input == child.input, current == binding.context(), current?.ready == true else { return false }
        return (try? binding.validateSnapshot(child.input)) != nil
    }

    func validatePreview(_ child: Preview, binding: Binding) async throws {
        guard previewIsCurrent(child, binding: binding) else { throw Plan.Failure.staleAction }
        try await binding.read(child.input)
        try Task.checkCancellation()
        guard previewIsCurrent(child, binding: binding) else { throw Plan.Failure.staleAction }
        try binding.validateSnapshot(child.input)
    }

    func retryPreview(_ child: Preview, binding: Binding) {
        guard previewIsCurrent(child, binding: binding) else { return }
        preview = Preview(id: child.id, renderID: UUID(), planID: child.planID,
                          input: child.input, source: child.source)
    }

    func closePreview(_ child: Preview) {
        guard preview?.id == child.id, preview?.renderID == child.renderID else { return }
        pendingPreview = child
        dismissingPreviewID = child.id
        preview = nil
        plan?.invalidateActions()
    }

    func previewDidDismiss(_ id: UUID?, binding: Binding) {
        guard let id, dismissingPreviewID == id, let child = pendingPreview, child.id == id else { return }
        dismissingPreviewID = nil
        pendingPreview = nil
        guard visible, let plan, plan.id == child.planID, plan.phase != .retired,
              plan.input == child.input, current == binding.context(), current?.ready == true else { return }
        let request = UUID()
        let capturedEpoch = epoch
        returnID = request
        isReturning = true
        readTask = Task { @MainActor [weak self, weak plan] in
            defer {
                if let self, self.returnID == request {
                    self.returnID = nil
                    self.isReturning = false
                    self.readTask = nil
                }
            }
            do {
                try await binding.read(child.input)
                try Task.checkCancellation()
                guard let self, let plan, self.returnID == request, self.epoch == capturedEpoch,
                      self.visible, self.plan === plan, self.current == binding.context() else { return }
                try binding.validateSnapshot(child.input)
                plan.invalidateActions()
            } catch {
                if let self, self.returnID == request, self.epoch == capturedEpoch {
                    self.error = error
                    self.retire()
                }
            }
        }
    }


    /// A retained Close belongs to the rendered plan and visit. It remains
    /// available during a real admitted operation, but cannot retire its successor.
    func closeAction(_ binding: Binding) -> () -> Void {
        let renderedPlan = plan
        let renderedEpoch = epoch
        let renderedOwner = binding.context().owner
        return { [weak self, weak renderedPlan] in
            guard let self, let renderedPlan, self.visible,
                  self.plan === renderedPlan, self.epoch == renderedEpoch,
                  binding.context().owner == renderedOwner else { return }
            self.retire()
        }
    }

    func readerWillOpen(_ child: Preview, input: PinkhaCollectedSourceReview.Input,
                        binding: Binding) throws {
        guard previewIsCurrent(child, binding: binding), input.sourceID == child.source.id,
              input.sourceSnapshotID == child.input.sourceSnapshotID else {
            throw Plan.Failure.staleAction
        }
        _ = try input.source(in: child.input.sources, spaceID: child.input.spaceID, objectID: child.input.objectID)
        try binding.validateSnapshot(child.input)
        retire()
        // The unchanged renderer immediately calls its original model.openSource.
    }
}


/// Only the original outer Study onDismiss calls outerDismissAction. A nil
/// presentation, child return or disappearing card is not a preparation receipt.
@Observable
@MainActor
final class PinkhaResearchSourceStudyQuoteHandoff {
    typealias Origin = PinkhaResearchSourceStudyQuotePreparation
    typealias Presentation = PinkhaResearchQuotePlanPresentation

    private struct StudyObservation: Equatable {
        let context: Presentation.Context
        let study: ObjectIdentifier?
        let studyID: UUID?
    }

    private struct Pending {
        let origin: Origin
        let study: ObjectIdentifier
        let studyID: UUID
        let context: Presentation.Context
    }

    private var epoch = UUID()
    private var observation: StudyObservation?
    private var pending: Pending?
    private(set) var error: Error?

    var pendingID: UUID? { pending?.origin.id }
    var pendingRequestedIDs: [UUID] { pending?.origin.requestedIDs ?? [] }

    func observe(_ context: Presentation.Context, study: AnyObject?, studyID: UUID?) {
        let next = StudyObservation(context: context, study: study.map(ObjectIdentifier.init), studyID: studyID)
        // A newly retained Study already has its own captured instance/UUID gate.
        // Do not invalidate its first rendered action merely for observing entry.
        if let observation, observation.study == next.study, observation.studyID == next.studyID,
           observation.context != next.context {
            epoch = UUID()
        }
        observation = next
        if let pending, pending.study != next.study || pending.studyID != next.studyID
            || pending.context != next.context {
            self.pending = nil
            error = Presentation.Plan.Failure.staleAction
        }
    }

    func retire() {
        epoch = UUID()
        pending = nil
        observation = nil
        error = nil
    }

    /// This is the parent half of the same actual source-card Button factory.
    /// It accepts an intent before retirement and never starts a read or write.
    func stageAction(study: AnyObject, studyID: UUID, presentation: Presentation,
                     binding: Presentation.Binding,
                     isCurrentStudy: @escaping @MainActor () -> Bool)
        -> PinkhaResearchSourceStudyQuoteAction.Stage {
        let renderedEpoch = epoch
        let renderedContext = binding.context()
        let renderedStudy = ObjectIdentifier(study)
        var consumed = false
        return { [weak self, weak study, weak presentation] origin, retireCard in
            guard !consumed else { return false }
            consumed = true
            guard let self, let study, let presentation, !Task.isCancelled,
                  epoch == renderedEpoch, pending == nil, ObjectIdentifier(study) == renderedStudy,
                  isCurrentStudy(), binding.context() == renderedContext, !renderedContext.modalFree,
                  presentation.canStageStudyPreparation(renderedContext) else { return false }
            do {
                let current = try binding.input()
                try binding.validateSnapshot(current)
                try origin.validate(current)
                guard current.sourceSnapshotID == renderedContext.snapshotID else { return false }
            } catch {
                self.error = error
                return false
            }
            pending = Pending(origin: origin, study: renderedStudy, studyID: studyID, context: renderedContext)
            error = nil
            epoch = UUID()
            guard retireCard() else {
                if pending?.origin.id == origin.id { pending = nil }
                return false
            }
            return true
        }
    }

    /// The real outer callback retains its rendered Study. Ordinary Close still
    /// retires/clears that Study; it creates no plan when no intent was accepted.
    func outerDismissAction(study: AnyObject?, studyID: UUID?,
                            currentStudy: @escaping @MainActor () -> AnyObject?,
                            retire: @escaping @MainActor () -> Void,
                            clear: @escaping @MainActor () -> Void,
                            presentation: Presentation, binding: Presentation.Binding) -> () -> Void {
        return { [weak self, weak study, weak presentation] in
            guard let study, currentStudy() === study else { return }
            retire()
            clear()
            guard let self, let studyID, let presentation else { return }
            completeDismissal(study: study, studyID: studyID, currentStudy: currentStudy(),
                              presentation: presentation, binding: binding)
        }
    }

    private func completeDismissal(study: AnyObject, studyID: UUID, currentStudy: AnyObject?,
                                   presentation: Presentation, binding: Presentation.Binding) {
        guard let pending, pending.study == ObjectIdentifier(study), pending.studyID == studyID else { return }
        self.pending = nil
        epoch = UUID()
        let context = binding.context()
        guard currentStudy == nil, context.ready, context.sameScope(as: pending.context),
              context.snapshotID == pending.context.snapshotID,
              presentation.canStageStudyPreparation(context) else {
            error = Presentation.Plan.Failure.staleAction
            return
        }
        do {
            let current = try binding.input()
            try binding.validateSnapshot(current)
            try pending.origin.validate(current)
        } catch {
            self.error = error
            return
        }
        presentation.observe(context)
        guard presentation.canStart else {
            error = Presentation.Plan.Failure.staleAction
            return
        }
        error = nil
        presentation.prepareAction(binding, origin: pending.origin)()
    }
}
