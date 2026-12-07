import SwiftUI
import PinkhaKit
import TorahInspectorCore
import UniformTypeIdentifiers

/// Presented from the existing editor. Home, Spaces, collections and object types remain native.
struct PinkhaResearchWorkspaceView: View {
    @State var model: PinkhaResearchWorkspaceModel
    @Environment(\.locale) private var locale
    @Environment(\.dynamicTypeSize) private var dynamicTypeSize
    @State private var tab = 0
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
        let sourceDropDismissalID = model.sourceDropPresentationID
        let sourceStudySession = sourceStudy
        let excerptFindSession = excerptFind
        let studySession = questionStudy
        let studyDismissalID = studySession?.state.reviewID
        let studyEditor = questionStudyEditor
        let documentComparisonSession = documentReferenceComparison
        let documentComparisonDismissalID = documentComparisonSession?.id
        NavigationStack {
            VStack(spacing: 0) {
                Picker(tr("תצוגה", "View"), selection: $tab) {
                    Text(tr("לוח סוגיה", "Study board")).tag(0)
                    Text(tr("מקורות", "Sources")).tag(1)
                    Text(tr("צריך עיון", "Open questions")).tag(2)
                }
                .pickerStyle(.segmented)
                .accessibilityIdentifier("pinkha-research-tabs")
                .padding(.horizontal)
                .padding(.vertical, 8)

                GeometryReader { geometry in
                    if tab == 0 && geometry.size.width >= 760 && !dynamicTypeSize.isAccessibilitySize {
                        HStack(spacing: 0) {
                            List {
                                loadStatus
                                droppedSourcesSection
                                sourcesSection
                            }
                            .listStyle(.insetGrouped)
                            .refreshable { await refreshBoard() }
                            .frame(maxWidth: .infinity)
                            .accessibilityIdentifier("pinkha-study-board-sources-column")

                            List {
                                questionsSection
                                relatedSection
                            }
                            .listStyle(.insetGrouped)
                            .refreshable { await refreshBoard() }
                            .frame(maxWidth: .infinity)
                            .accessibilityIdentifier("pinkha-study-board-discussion-column")
                        }
                        .accessibilityIdentifier("pinkha-study-board-columns")
                    } else {
                        List {
                            loadStatus
                            if tab == 0 || tab == 1 {
                                droppedSourcesSection
                                sourcesSection
                            }
                            if tab == 0 || tab == 2 { questionsSection }
                            if tab == 0 { relatedSection }
                        }
                        .listStyle(.insetGrouped)
                        .refreshable { await refreshBoard() }
                        .accessibilityIdentifier("pinkha-study-board-single-column")
                    }
                }
                .searchable(text: $model.searchText, prompt: tr("חיפוש בלוח", "Search this board"))
                .onDrop(of: [UTType.torahSource.identifier], isTargeted: nil) { providers in
                    sourceStudy?.retire()
                    excerptFind?.retire()
                    return model.receiveSourceDrop(providers)
                }
            }
            .background(Color.Background.primary)
            .navigationTitle(tr("לימוד וכתיבה", "Study workspace"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItemGroup(placement: .primaryAction) {
                    Button(tr("השוואת מקורות", "Compare sources"), systemImage: "rectangle.split.2x1") {
                        retireDocumentReferenceComparison()
                        showsComparison = true
                    }
                    .disabled(model.sources.count < 2)
                    Button(tr("השוואת מקורות המסמך", "Compare document references"),
                           systemImage: "arrow.left.arrow.right.square") {
                        startDocumentReferenceComparison()
                    }
                    .disabled(model.isLoading || model.isSaving)
                    .accessibilityIdentifier("pinkha-research-document-comparison")
                    Button(tr("מראי מקום במסמך", "Document references"), systemImage: "quote.opening") {
                        retireDocumentReferenceComparison()
                        showsCitationReview = true
                    }
                    .disabled(model.isLoading || model.isSaving)
                    .accessibilityIdentifier("pinkha-research-citation-review")
                    Menu {
                        Button(tr("איסוף מקור", "Collect a source"), systemImage: "tray.and.arrow.down") {
                            sourcePickerError = nil
                            retireDocumentReferenceComparison()
                            showsSourcePicker = true
                        }
                        .disabled(model.availableSources().filter { $0.kind == .ref }.isEmpty)
                        .accessibilityIdentifier("pinkha-research-collect")
                        Button(tr("קושיה חדשה", "New question"), systemImage: "questionmark.bubble") {
                            editingQuestion = nil
                            retireDocumentReferenceComparison()
                            showsQuestionEditor = true
                        }
                        .disabled(model.selectedBlockID() == nil)
                        .accessibilityIdentifier("pinkha-research-new-question")
                    } label: { Image(systemName: "plus") }
                    .disabled(!model.canEdit() || model.isSaving)
                    .accessibilityLabel(tr("הוספה ללוח", "Add to study board"))
                    .accessibilityIdentifier("pinkha-research-add")
                }
            }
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
                }), onDismiss: {
                    guard sourceStudy === sourceStudySession else { return }
                    sourceStudySession?.retire()
                    sourceStudy = nil
                }) { session in
                    PinkhaResearchSourceStudyView(session: session) { admitsSourceStudy(session) }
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
                                          openSource: model.openSource, canInsert: { model.canEdit() && !model.isSaving },
                                          insertExcerpt: { try await model.insertComparisonExcerpt($0) },
                                          passageScope: { model.comparisonPassageScope() },
                                          makePassage: { try model.makeComparisonPassageRequest(source: $0,
                                              document: $1, segment: $2, context: $3) },
                                          insertPassage: { try await model.insertComparisonPassage($0) })
            }
            .sheet(item: $model.pendingSourceCapture, onDismiss: {
                model.sourceDropCaptureDidDismiss(sourceDropDismissalID)
            }) { review in
                PinkhaResearchSourceCaptureView(transfer: review.transfer, model: model, dropReview: review)
            }
            .task { await model.reload() }
            .task(id: model.relatedSelectionIdentity) { await model.reloadRelated() }
            .task(id: model.questionTopicInput) { await model.reloadQuestionTopics() }
            .onReceive(NotificationCenter.default.publisher(for: .torahInspectorRelatedDocumentsAccessDidChange)) {
                model.relatedAccessDidChange($0)
                model.questionTopicsAccessDidChange($0)
                model.sourceDropAccessDidChange()
                if let sender = $0.object as? TorahInspectorRepository, sender === model.inspectorRepository {
                    questionStudy?.retire()
                    documentReferenceComparison?.retire()
                    sourceStudy?.retire()
                    excerptFind?.retire()
                }
            }
            .onDisappear {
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
        documentReferenceComparison === session && session.presentation == nil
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
        documentReferenceComparison?.retire()
        sourceStudy?.retire()
        excerptFind?.retire()
    }

    private func admitsSourceStudy(_ session: PinkhaResearchSourceStudySession) -> Bool {
        sourceStudy === session && !session.isClosed && excerptFind?.presentation == nil
            && !showsSourcePicker && !showsQuestionEditor && questionStudyEditor == nil
            && reviewingQuestion == nil && groupingSource == nil && sourceForQuestions == nil
            && reviewingCollectedSource == nil && !showsComparison && !showsCitationReview
            && !showsSharedDocuments && !showsTopicDocuments && !showsTopicQuestions
            && model.pendingSourceCapture == nil && documentReferenceComparison?.presentation == nil
            && (questionStudy == nil || questionStudy?.isClosed == true)
    }

    private func admitsExcerptFind(_ session: PinkhaResearchExcerptFindSession) -> Bool {
        excerptFind === session && !session.isClosed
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
            Section {
                researchError(error)
                Button(tr("נסה שוב", "Retry")) { Task { await model.reload() } }
            }
        }
        if model.isLoading && model.sources.isEmpty && model.questions.isEmpty {
            ProgressView().frame(maxWidth: .infinity)
        }
    }

    private func refreshBoard() async {
        sourceStudy?.retire()
        excerptFind?.retire()
        await model.reload()
        await model.reloadRelated(force: true)
    }

    @ViewBuilder
    private var droppedSourcesSection: some View {
        if let batch = model.activeSourceDrop {
            Section {
                AnytypeText(tr("\(batch.savedCount) מתוך \(batch.entries.count) מקורות קיבלו אישור שמירה",
                               "\(batch.savedCount) of \(batch.entries.count) sources have confirmed saves"),
                            style: .caption1Regular)
                    .foregroundStyle(Color.Text.secondary)
                ForEach(batch.entries) { entry in
                    VStack(alignment: .leading, spacing: 6) {
                        if let transfer = entry.transfer {
                            AnytypeText(he ? transfer.hebrewRef ?? transfer.canonicalRef : transfer.canonicalRef,
                                        style: .bodyRegular)
                            AnytypeText([transfer.providerID, transfer.versionTitle].compactMap { $0 }.joined(separator: " · "),
                                        style: .caption1Regular).foregroundStyle(Color.Text.secondary)
                        } else {
                            AnytypeText(tr("מקור \(entry.position + 1)", "Source \(entry.position + 1)"),
                                        style: .bodyRegular)
                        }
                        AnytypeText(dropPhaseText(entry.phase), style: .caption1Regular)
                            .foregroundStyle(Color.Text.secondary)
                        if let failure = entry.failure {
                            AnytypeText(failure, style: .caption1Regular).foregroundStyle(Color.Text.secondary)
                        }
                        if entry.phase == .loading { ProgressView() }
                        HStack {
                            if entry.canReview {
                                Button(tr("סקירה ואיסוף", "Review and collect")) { retireDocumentReferenceComparison(); model.reviewDroppedSource(entry.id) }
                                    .disabled(!model.canEdit() || model.isSaving || batch.presentationID != nil)
                                    .accessibilityIdentifier("pinkha-drop-review-\(entry.id.uuidString)")
                            }
                            if entry.phase == .failed || entry.phase == .paused {
                                Button(tr("טעינה מחדש", "Retry loading")) { model.retrySourceDropLoad(entry.id) }
                                    .disabled(!model.canEdit() || model.isSaving)
                            }
                            if entry.canSkip {
                                Button(tr("דילוג", "Skip")) { model.skipDroppedSource(entry.id) }
                                    .disabled(model.isSaving || batch.presentationID != nil)
                            }
                        }
                        .buttonStyle(.borderless)
                    }
                }
                if batch.hasQueuedLoads {
                    Button(tr("עצירת הטעינה", "Stop loading")) { model.cancelPendingSourceDrop() }
                }
                if batch.hasPausedLoads {
                    Button(tr("המשך טעינת המקורות שנותרו", "Resume remaining sources")) { model.resumeStoppedSourceDrop() }
                        .disabled(!model.canEdit() || model.isSaving)
                        .accessibilityIdentifier("pinkha-drop-resume")
                }
                Button(tr("ניקוי רשימת הגרירה", "Clear this drop")) { model.clearSourceDrop() }
                    .disabled(!model.canClearSourceDrop)
                    .accessibilityIdentifier("pinkha-drop-clear")
            } header: {
                Text(tr("מקורות שנגררו", "Dropped sources"))
            } footer: {
                Text(tr("כל מקור נאסף רק באישור נפרד. ניקוי הרשימה משאיר את המקורות שכבר נאספו בסל.",
                        "Review and confirm each source separately. Clearing this list keeps sources already collected in the basket."))
            }
            .accessibilityIdentifier("pinkha-source-drop-review")
        } else if model.hasSourceDrop {
            Section {
                AnytypeText(tr("הסקירה אינה זמינה בהקשר הנוכחי.", "This review is unavailable in the current context."),
                            style: .bodyRegular)
                Button(tr("ניקוי רשימת הגרירה", "Clear this drop")) { model.clearSourceDrop() }
                    .disabled(!model.canClearSourceDrop)
            }
        }
    }

    private func dropPhaseText(_ phase: PinkhaResearchSourceDrop.Phase) -> String {
        switch phase {
        case .waiting: return tr("ממתין לטעינה", "Waiting to load")
        case .loading: return tr("טוען את המקור שנגרר", "Loading the dropped source")
        case .ready: return tr("מוכן לסקירה", "Ready for review")
        case .reviewing: return tr("בסקירה", "Under review")
        case .saving: return tr("ממתין לאישור השמירה", "Waiting for save acknowledgement")
        case .saved: return tr("השמירה אושרה", "Save confirmed")
        case .failed: return tr("טעינת המקור נכשלה", "Source loading failed")
        case .paused: return tr("הטעינה נעצרה; אפשר לנסות שוב", "Loading stopped; retry is available")
        case .skipped: return tr("דולג לפי בחירתך", "Skipped")
        case .unconfirmed: return tr("אין אישור שמירה; אפשר לסקור שוב", "No save acknowledgement; review again if needed")
        }
    }

    private var sourcesSection: some View {
        let visible = model.filteredSources
        return Section {
            if !model.groups.isEmpty {
                Picker(tr("סוגיה", "Topic"), selection: Binding(get: { model.groupFilter }, set: {
                    sourceStudy?.retire()
                    excerptFind?.retire()
                    model.groupFilter = $0
                })) {
                    Text(tr("הכול", "All")).tag("")
                    ForEach(model.groups, id: \.self) { Text($0).tag($0) }
                }
            }
            Button(tr("קריאת הקטעים השמורים בקבוצה", "Read saved excerpts in this group"),
                   systemImage: "book.pages") { startSourceStudy() }
                .disabled(model.isLoading || model.isSaving || !model.topicSources.contains { $0.excerpt != nil })
                .accessibilityIdentifier("pinkha-source-study-start")
            Button(tr("חיפוש בתוך הקטעים השמורים", "Find within saved excerpts"),
                   systemImage: "text.magnifyingglass") { startExcerptFind() }
                .disabled(model.isLoading || model.isSaving || !model.topicSources.contains { $0.excerpt != nil })
                .accessibilityIdentifier("pinkha-excerpt-find-start")

            if visible.isEmpty {
                AnytypeText(model.sources.isEmpty
                    ? tr("אין מקורות שנאספו", "No collected sources")
                    : tr("לא נמצאו מקורות מתאימים", "No matching sources"), style: .bodyRegular)
                    .foregroundStyle(Color.Text.secondary)
            }
            ForEach(visible) { source in
                sourceRow(source)
                    .contextMenu {
                        Button(tr("פתיחת מקור", "Open source")) { retireDocumentReferenceComparison(); model.openCollectedSource(source) }
                        Button(tr("איפה כבר כתבתי על זה?", "Where have I written about this?")) {
                            retireDocumentReferenceComparison()
                            model.openCollectedSource(source, related: true)
                        }
                        Button(tr("קושיות המקושרות למקור במסמך זה", "Questions linked to source in this document")) {
                            retireDocumentReferenceComparison()
                            sourceForQuestions = source
                        }
                        .disabled(model.isLoading)
                        .accessibilityIdentifier("pinkha-source-linked-questions")
                        if source.excerpt != nil {
                            Button(tr("קריאת הקטע שנשמר", "Read saved excerpt")) { retireDocumentReferenceComparison(); reviewingCollectedSource = source }
                                .disabled(model.isLoading)
                                .accessibilityIdentifier("pinkha-source-review-saved-excerpt")
                            Button(tr("הוספת ציטוט למסמך", "Insert quote into document")) {
                                Task { await model.quote(source) }
                            }.disabled(!model.canEdit())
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
                        Button(tr("הסרה מהסל", "Remove from basket"), role: .destructive) {
                            Task { await model.remove(source) }
                        }.disabled(!model.canEdit())
                    }
            }
        } header: {
            AnytypeText(tr("המקורות שאספתי", "Collected sources"), style: .caption1Regular)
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
            HStack(alignment: .top, spacing: 12) {
                Image(systemName: "text.book.closed")
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityHidden(true)
                VStack(alignment: .leading, spacing: 4) {
                    AnytypeText(choice.referenceTitle, style: .bodyRegular)
                    AnytypeText(choice.providerID + " · " + (choice.versionTitle
                        ?? tr("שם המהדורה לא נשמר", "Edition title not recorded")), style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                    if let license = choice.license {
                        AnytypeText(tr("רישיון: ", "License: ") + license, style: .caption1Regular)
                            .foregroundStyle(Color.Text.secondary)
                    }
                    if source.excerpt == nil {
                        AnytypeText(tr("קישור בלבד, ללא קטע שמור", "Link only, without a saved excerpt"),
                                    style: .caption1Regular)
                            .foregroundStyle(Color.Text.secondary)
                    }
                    if !source.group.isEmpty {
                        AnytypeText(source.group, style: .caption1Regular).foregroundStyle(Color.Text.secondary)
                    }
                    if let text = source.excerpt?.text, !text.isEmpty {
                        AnytypeText(text, style: .caption1Regular).lineLimit(3)
                            .foregroundStyle(Color.Text.secondary)
                    }
                }
                Spacer(minLength: 0)
                Image(systemName: "chevron.forward").font(.caption).accessibilityHidden(true)
            }
            .foregroundStyle(Color.Text.primary)
            .padding(.vertical, 4)
        }
        .accessibilityElement(children: .combine)
        .accessibilityIdentifier("pinkha-source-basket-\(source.id.uuidString)")
        .accessibilityAction(named: Text(tr("קושיות המקושרות למקור במסמך זה", "Questions linked to source in this document"))) {
            guard !model.isLoading else { return }
            retireDocumentReferenceComparison()
            sourceForQuestions = source
        }
        let accessibleRow = Group {
            if source.excerpt != nil {
                row.accessibilityAction(named: Text(tr("קריאת הקטע שנשמר", "Read saved excerpt"))) {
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

    private var questionsSection: some View {
        Section {
            Toggle(tr("כולל קושיות שנפתרו", "Include resolved"), isOn: Binding(
                get: { model.showsResolved }, set: { model.showsResolved = $0 }))
                .accessibilityIdentifier("pinkha-research-include-resolved")
            Picker(tr("סוג הקושיה", "Question kind"), selection: Binding(
                get: { model.questionKindFilter }, set: { model.questionKindFilter = $0 })) {
                Text(tr("כל הסוגים", "All kinds")).tag(PinkhaQuestionKind?.none)
                ForEach(PinkhaResearchQuestionKindText.orderedKinds, id: \.self) { kind in
                    Text(PinkhaResearchQuestionKindText.label(kind, hebrew: he)).tag(Optional(kind))
                }
            }
            .accessibilityIdentifier("pinkha-research-question-kind")
            questionTopicControls
            Button(tr("קושיות המקושרות לקבוצת המקורות", "Questions linked to collected group"),
                   systemImage: "link") {
                retireDocumentReferenceComparison()
                showsTopicQuestions = true
            }
            .disabled(model.topicSources.isEmpty || model.isLoading || model.isSaving)
            .accessibilityIdentifier("pinkha-topic-questions-start")
            if !model.filteredQuestions.isEmpty {
                Button(tr("סקירה רציפה של הקושיות המוצגות", "Review displayed questions"),
                       systemImage: "rectangle.stack") { startQuestionStudy() }
                    .disabled(model.isLoading || model.isSaving)
                    .accessibilityIdentifier("pinkha-question-study-start")
            }
            if model.filteredQuestions.isEmpty && (model.questionTopicFilter == nil || model.activeQuestionTopics != nil) {
                AnytypeText(model.hasSearchQuery || model.questionKindFilter != nil || model.questionTopicFilter != nil
                    ? tr("לא נמצאו קושיות מתאימות", "No matching questions")
                    : model.showsResolved ? tr("אין קושיות בלוח", "No questions on this board")
                    : tr("אין קושיות פתוחות", "No open questions"), style: .bodyRegular)
                    .foregroundStyle(Color.Text.secondary)
            }
            ForEach(model.filteredQuestions) { question in
                Button { retireDocumentReferenceComparison(); model.openQuestion(question) } label: {
                    HStack(alignment: .top, spacing: 12) {
                        Image(systemName: question.state == .resolved ? "checkmark.circle" : "questionmark.circle")
                            .foregroundStyle(Color.Text.secondary)
                            .accessibilityHidden(true)
                        VStack(alignment: .leading, spacing: 4) {
                            AnytypeText(question.text, style: .bodyRegular)
                            AnytypeText(PinkhaResearchQuestionKindText.label(question.kind, hebrew: he),
                                        style: .caption1Regular)
                                .foregroundStyle(Color.Text.secondary)
                            if !question.resolution.isEmpty {
                                AnytypeText(question.resolution, style: .caption1Regular)
                                    .foregroundStyle(Color.Text.secondary).lineLimit(3)
                            }
                        }
                        Spacer(minLength: 0)
                        Image(systemName: "chevron.forward").font(.caption).accessibilityHidden(true)
                    }
                    .foregroundStyle(Color.Text.primary)
                }
                .accessibilityValue(question.state == .resolved ? tr("נפתר", "Resolved") : tr("פתוח", "Open"))
                .accessibilityIdentifier("pinkha-open-question-\(question.id.uuidString)")
                .accessibilityAction(named: Text(tr("הצגת הקושיה והתירוץ", "View question and resolution"))) {
                    retireDocumentReferenceComparison()
                    reviewingQuestion = question
                }
                .contextMenu {
                    Button(tr("הצגת הקושיה והתירוץ", "View question and resolution")) {
                        retireDocumentReferenceComparison()
                        reviewingQuestion = question
                    }
                    Button(tr("סקירה רציפה מכאן", "Review from this question")) {
                        startQuestionStudy(at: question.id)
                    }
                    .disabled(model.isLoading || model.isSaving)
                    Button(tr("עריכה", "Edit")) {
                        editingQuestion = question
                        retireDocumentReferenceComparison()
                        showsQuestionEditor = true
                    }.disabled(!model.canEdit())
                    Button(question.state == .resolved ? tr("פתיחה מחדש", "Reopen") : tr("סימון כנפתר", "Resolve")) {
                        Task { await model.toggle(question) }
                    }.disabled(!model.canEdit())
                    Button(tr("למקום במסמך", "Go to document location")) { retireDocumentReferenceComparison(); model.openQuestion(question) }
                }
            }
        } header: {
            AnytypeText(tr("צריך עיון", "Open questions"), style: .caption1Regular)
        }
    }


    @ViewBuilder
    private var questionTopicControls: some View {
        if !model.questions.isEmpty || model.questionTopicFilter != nil {
            let projection = model.activeQuestionTopics
            let choices = projection?.choices ?? []
            Picker(tr("נושא מקושר", "Linked topic"), selection: Binding(
                get: { model.questionTopicFilter }, set: { model.questionTopicFilter = $0 })) {
                Text(tr("כל הנושאים", "All topics")).tag(PinkhaResearchQuestionTopics.TopicID?.none)
                ForEach(choices) { choice in
                    Text(choice.label(locale: locale) + " · " + choice.id.providerID + " / " + choice.id.canonicalKey)
                        .tag(Optional(choice.id))
                }
                if let selected = model.questionTopicFilter, !choices.contains(where: { $0.id == selected }) {
                    Text(tr("הנושא שנבחר", "Selected topic") + ": " + selected.canonicalKey)
                        .tag(Optional(selected))
                }
            }
            .accessibilityIdentifier("pinkha-research-question-topic")
            AnytypeText(tr("נושאים שכבר מקושרים למסמך, לבלוק או לקטע.",
                           "Existing topics linked to the document, block or excerpt."), style: .caption1Regular)
                .foregroundStyle(Color.Text.secondary)
            if model.questionTopicsAreLoading {
                ProgressView(tr("טוען נושאים מקושרים", "Loading linked topics"))
                    .accessibilityIdentifier("pinkha-research-question-topics-loading")
            } else if let projection {
                if projection.choices.isEmpty {
                    AnytypeText(projection.unavailableRecordCount == 0
                        ? tr("אין נושאים מקושרים לקושיות במסמך.", "No topics are linked to questions in this document.")
                        : tr("אין נושאים זמינים לסינון ברשימה העדכנית.", "No topics are available for filtering in the current list."),
                        style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                }
                if projection.unavailableRecordCount > 0 {
                    AnytypeText(tr("לא ניתן להשתמש בחלק מקשרי הנושאים לסינון.",
                                   "Some topic associations cannot be used for filtering."), style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                        .accessibilityIdentifier("pinkha-research-question-topics-incomplete")
                }
                if let selected = model.questionTopicFilter, !choices.contains(where: { $0.id == selected }) {
                    AnytypeText(tr("הנושא שנבחר אינו זמין ברשימה העדכנית.",
                                   "The selected topic is unavailable in the current list."), style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                }
            } else if !model.isLoading {
                AnytypeText(tr("לא ניתן לטעון את הנושאים המקושרים.", "Linked topics could not be loaded."),
                            style: .caption1Regular)
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityIdentifier("pinkha-research-question-topics-unavailable")
                if let error = model.questionTopicReadError { researchError(error) }
                Button(tr("טען שוב נושאים", "Reload topics")) {
                    questionTopicRetryTask?.cancel()
                    questionTopicRetryTask = Task { await model.reloadQuestionTopics() }
                }
                .disabled(model.questionTopicInput == nil)
                .accessibilityIdentifier("pinkha-research-question-topics-retry")
            }
        }
    }

    private var relatedSection: some View {
        Section {
            Button(tr("מסמכי קבוצת המקורות", "Documents for this collected group")) { retireDocumentReferenceComparison(); showsTopicDocuments = true }
                .disabled(model.topicSources.isEmpty || model.isLoading || model.isSaving)
                .accessibilityIdentifier("pinkha-study-topic-documents")
            Button(tr("מסמכים לשני מקורות", "Documents for two sources")) { retireDocumentReferenceComparison(); showsSharedDocuments = true }
                .disabled(model.sources.count < 2 || model.isLoading || model.isSaving)
                .accessibilityIdentifier("pinkha-study-shared-documents")
            if let source = model.activeSource {
                Picker(tr("מקור", "Source"), selection: Binding(
                    get: { model.activeSource?.id ?? source.id },
                    set: { model.selectedSourceID = $0 })) {
                    ForEach(model.topicSources) { Text($0.title(prefersHebrew: he)).tag($0.id) }
                }
                if model.relatedIsLoading {
                    ProgressView()
                    if model.activeRelated != nil {
                        AnytypeText(tr("מוצגות התוצאות האחרונות בזמן הרענון", "Showing previous results while refreshing"),
                                    style: .caption1Regular)
                            .foregroundStyle(Color.Text.secondary)
                            .accessibilityIdentifier("pinkha-related-previous-results")
                    }
                }
                if let error = model.activeRelatedError {
                    researchError(error)
                    Button(tr("נסה שוב", "Retry")) {
                        relatedRetryTask?.cancel()
                        relatedRetryTask = Task { await model.reloadRelated(force: true) }
                    }
                }
                if let snapshot = model.activeRelated {
                    let documents = model.relatedDocumentList.documents
                    relatedDocumentControls
                    if snapshot.coverage != .spaceWide || !snapshot.limitations.isEmpty {
                        AnytypeText(snapshot.coverage == .currentDocumentOnly
                            ? tr("תוצאות מהמסמך הנוכחי", "Results from this document")
                            : tr("מוצגים הקישורים הזמינים כעת", "Currently available links"),
                            style: .caption1Regular).foregroundStyle(Color.Text.secondary)
                    }
                    if documents.isEmpty && !model.relatedIsLoading {
                        AnytypeText(model.hasSearchQuery || model.hasRelatedDocumentFilters
                            ? tr("לא נמצאו קישורים התואמים לחיפוש ולסינון", "No links match this search and these filters")
                            : tr("לא נמצאו מסמכים מקושרים", "No linked documents found"), style: .bodyRegular)
                            .foregroundStyle(Color.Text.secondary)
                    }
                    ForEach(documents) { document in
                        Button { retireDocumentReferenceComparison(); model.openDocument(document) } label: {
                            HStack(alignment: .top, spacing: 12) {
                                if let emoji = document.iconEmoji { Text(emoji).accessibilityHidden(true) }
                                else { Image(systemName: "doc.text").accessibilityHidden(true) }
                                VStack(alignment: .leading, spacing: 4) {
                                    AnytypeText(document.title, style: .bodyRegular)
                                    relatedDocumentMetadata(document)
                                    if let snippet = document.snippet, !snippet.isEmpty {
                                        AnytypeText(snippet, style: .caption1Regular)
                                            .foregroundStyle(Color.Text.secondary).lineLimit(3)
                                    }
                                }
                                Spacer(minLength: 0)
                                Image(systemName: "chevron.forward").font(.caption).accessibilityHidden(true)
                            }
                            .foregroundStyle(Color.Text.primary)
                        }
                        .accessibilityIdentifier("pinkha-study-related-\(document.id)")
                    }
                }
                Button(tr("כל הקישורים למקור", "All links to source")) { retireDocumentReferenceComparison(); model.openCollectedSource(source, related: true) }
            } else {
                AnytypeText(model.sources.isEmpty
                    ? tr("יש לאסוף מקור כדי להציג מסמכים מקושרים", "Collect a source to show linked documents")
                    : tr("לא נמצאו מקורות בנושא שנבחר", "No sources in the selected topic"),
                    style: .bodyRegular)
                    .foregroundStyle(Color.Text.secondary)
            }
        } header: {
            AnytypeText(tr("מסמכים מקושרים", "Linked documents"), style: .caption1Regular)
        }
    }

    @ViewBuilder
    private var relatedDocumentControls: some View {
        Picker(tr("הצג", "Show"), selection: Binding(
            get: { model.relatedKindFilter }, set: { model.relatedKindFilter = $0 })) {
            Text(tr("מסמכים והערות", "Documents and notes")).tag(PinkhaResearchRelatedDocumentList.KindFilter.all)
            Text(tr("מסמכים", "Documents")).tag(PinkhaResearchRelatedDocumentList.KindFilter.documents)
            Text(tr("הערות", "Notes")).tag(PinkhaResearchRelatedDocumentList.KindFilter.notes)
        }
        .pickerStyle(.menu)
        .accessibilityIdentifier("pinkha-study-related-kind")
        Picker(tr("יעד הקישור", "Link target"), selection: Binding(
            get: { model.relatedTargetFilter }, set: { model.relatedTargetFilter = $0 })) {
            Text(tr("כל היעדים", "All targets")).tag(PinkhaResearchRelatedDocumentList.TargetFilter.all)
            Text(tr("מסמך שלם", "Whole document")).tag(PinkhaResearchRelatedDocumentList.TargetFilter.documents)
            Text(tr("קטע מקושר", "Linked passage")).tag(PinkhaResearchRelatedDocumentList.TargetFilter.passages)
        }
        .pickerStyle(.menu)
        .accessibilityIdentifier("pinkha-study-related-target")
        Picker(tr("מיון", "Sort"), selection: Binding(
            get: { model.relatedOrdering }, set: { model.relatedOrdering = $0 })) {
            Text(tr("לפי כותרת", "Title")).tag(PinkhaResearchRelatedDocumentList.Ordering.title)
            Text(tr("עודכן לאחרונה", "Recently updated")).tag(PinkhaResearchRelatedDocumentList.Ordering.recentlyUpdated)
        }
        .pickerStyle(.menu)
        .accessibilityIdentifier("pinkha-study-related-order")
        if model.hasRelatedDocumentFilters {
            Button(tr("נקה סינון קישורים", "Clear link filters")) { model.resetRelatedDocumentFilters() }
                .accessibilityIdentifier("pinkha-study-related-reset")
        }
    }

    @ViewBuilder
    private func relatedDocumentMetadata(_ document: TorahRelatedDocument) -> some View {
        HStack(spacing: 6) {
            AnytypeText(document.kind == .note ? tr("הערה", "Note") : tr("מסמך", "Document"),
                        style: .caption1Regular)
            if document.blockID?.isEmpty == false {
                AnytypeText("· " + tr("קטע מקושר", "Linked passage"), style: .caption1Regular)
            }
        }
        .foregroundStyle(Color.Text.secondary)
        if let updatedAt = document.updatedAt {
            AnytypeText(tr("עודכן: ", "Updated: ")
                + updatedAt.formatted(Date.FormatStyle(date: .numeric, time: .shortened).locale(locale)),
                style: .caption1Regular)
                .foregroundStyle(Color.Text.secondary)
        }
    }

    private var sourcePicker: some View {
        NavigationStack {
            List {
                if let error = sourcePickerError {
                    Section { researchError(error) }
                }
                ForEach(model.availableSources().filter { $0.kind == .ref }) { source in
                    Button {
                        collectSource(source)
                    } label: {
                        AnytypeText(TorahAssociationDisplayFormatter.label(for: source, locale: locale),
                                    style: .bodyRegular)
                    }
                    .disabled(!model.canEdit() || model.isSaving || sourcePickerSaving)
                    .accessibilityIdentifier("pinkha-research-source-choice-\(source.id)")
                }
                if sourcePickerSaving {
                    ProgressView(tr("שומר את המקור…", "Saving source…"))
                        .accessibilityIdentifier("pinkha-research-source-saving")
                }
            }
            .navigationTitle(tr("איסוף מקור", "Collect a source"))
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(tr("סגירה", "Close")) {
                        guard !sourcePickerSaving else { return }
                        showsSourcePicker = false
                    }
                    .disabled(sourcePickerSaving)
                }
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
                return hebrew ? "לא ניתן לאמת את השמירה. בדוק את המסמך לפני ניסיון נוסף."
                    : "Saving could not be verified. Check the document before trying again."
            case .conflict, .readbackFailed:
                return hebrew ? "המסמך השתנה. רענן כדי להמשיך." : "The document changed. Refresh to continue."
            case .closedDocument, .wrongScope:
                return hebrew ? "המסמך השתנה. פתח את כלי הכתיבה מחדש."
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
                return hebrew ? "המסמך השתנה. רענן כדי להמשיך." : "The document changed. Refresh to continue."
            case .readOnly:
                return hebrew ? "המסמך פתוח לקריאה בלבד." : "This document is read-only."
            case .missingBlock, .missingItem:
                return hebrew ? "המקום במסמך השתנה. רענן כדי להמשיך." : "This location changed. Refresh to continue."
            case .excerptRetentionNotAllowed:
                return hebrew ? "ניתן לשמור קישור למקור." : "You can save a source link."
            case .sourceEditionUnavailable:
                return hebrew ? "הקטע שנאסף נשמר, אך אין לו זהות מהדורה שניתן לפתוח מחדש. בחר את המהדורה המקורית דרך ספק המקור."
                    : "The collected excerpt is preserved, but its edition identity cannot be reopened. Select the original edition through the source provider."
            default:
                break
            }
        }
        if let localized = error as? LocalizedError, let message = localized.errorDescription {
            return message
        }
        return hebrew ? "לא ניתן להשלים כעת. נסה שוב." : "Unable to complete this now. Try again."
    }
}
