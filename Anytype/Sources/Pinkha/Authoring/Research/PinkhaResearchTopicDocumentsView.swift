import SwiftUI
import Observation
import PinkhaKit
import TorahInspectorCore

/// User-triggered, sequential reads over the existing collected-group filter.
/// Opening or rendering this sheet never performs a provider query.
@MainActor
struct PinkhaResearchTopicDocumentsView: View {
    @State var model: PinkhaResearchWorkspaceModel
    let embeddedEntry: PinkhaResearchTopicDocumentsStudyEntry?
    @Environment(\.locale) private var locale
    @Environment(\.dismiss) private var dismiss
    @State private var load = PinkhaResearchTopicDocumentsLoadState()
    @State private var task: Task<Void, Never>?
    @State private var generation = UUID()
    @State private var isOpening = false
    @State private var documentQuery = ""
    @State private var documentSourceID: UUID?
    @State private var overlap = PinkhaResearchTopicDocumentOverlapPresentation()
    @State private var captureReview = PinkhaResearchTopicDocumentCaptureController()

    init(model: PinkhaResearchWorkspaceModel,
         embeddedEntry: PinkhaResearchTopicDocumentsStudyEntry? = nil) {
        _model = State(initialValue: model)
        self.embeddedEntry = embeddedEntry
    }

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }
    private var contextIsCurrent: Bool {
        guard let input = load.input, embeddedEntry?.isCurrent != false else { return false }
        return (try? model.validateTopicDocumentsSnapshot(input)) != nil
    }

    var body: some View {
        NavigationStack {
            List {
                Section {
                    AnytypeText(model.groupFilter.isEmpty
                        ? tr("כל המקורות שנאספו במסמך", "All sources collected in this document")
                        : tr("קבוצת המקורות: ", "Collected group: ") + model.groupFilter, style: .bodyRegular)
                    AnytypeText(tr(
                        "הסקירה משתמשת בקבוצה הקיימת של המקורות שנאספו. הקריאות נפרדות; ייתכנו קשרים נוספים מעבר לכיסוי המדווח.",
                        "This review uses the existing collected-source group. Reads are separate; additional links may exist beyond the reported coverage."),
                        style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                    if embeddedEntry != nil {
                        AnytypeText(tr(
                            "הקריאה כוללת את כל הקבוצה. בתחילה מוצגים המסמכים הקשורים ללכידה שממנה הגעת; ניתן להרחיב את הסינון.",
                            "The read covers the whole group. Documents initially match the capture you came from; you can widen the filter."),
                            style: .caption1Regular)
                            .foregroundStyle(Color.Text.secondary)
                    }
                    Button(tr("קריאת מסמכי הקבוצה", "Read documents for this group"),
                           action: embeddedAction { beginRead() })
                        .disabled(model.topicSources.isEmpty || model.isLoading || model.isSaving
                                  || load.hasPendingReads || isOpening || captureReview.hasHandoff
                                  || embeddedEntry?.isCurrent == false)
                        .accessibilityIdentifier("pinkha-topic-documents-read")
                    if load.hasPendingReads || isOpening {
                        ProgressView(isOpening
                            ? tr("בודק את הקישור לפני הפתיחה", "Checking the link before opening")
                            : tr("קורא את המקורות בזה אחר זה", "Reading sources one at a time"))
                        Button(tr("ביטול הקריאה", "Cancel read"), action: embeddedAction { retire() })
                            .accessibilityIdentifier("pinkha-topic-documents-cancel")
                    }
                }
                if let error = load.error { errorRow(error) }
                captureHandoffStatus
                if load.input != nil && !contextIsCurrent {
                    AnytypeText(embeddedEntry == nil
                        ? tr("הקבוצה או סביבת הקריאה השתנתה. קרא מחדש כדי להמשיך.",
                             "The group or reading context changed. Read again to continue.")
                        : tr("הקבוצה או סביבת הקריאה השתנתה. חזור ללימוד כדי לבדוק מחדש את הלכידה המקורית.",
                             "The group or reading context changed. Return to study to check the original capture again."),
                                style: .bodyRegular)
                        .foregroundStyle(Color.Text.secondary)
                }
                if contextIsCurrent, let input = load.input {
                    Section {
                        AnytypeText(tr("מקורות שנקראו: ", "Sources read: ")
                            + "\(load.loadedSourceCount)/\(input.sources.count)", style: .bodyRegular)
                        if load.failedSourceCount > 0 {
                            AnytypeText(tr("חלק מהמקורות לא נקראו. התוצאות חלקיות.",
                                           "Some source reads failed. These results are partial."),
                                        style: .bodyRegular)
                                .foregroundStyle(Color.Text.secondary)
                                .accessibilityIdentifier("pinkha-topic-documents-partial")
                        }
                        ForEach(input.sources) { source in
                            sourceStatus(source)
                        }
                    } header: {
                        AnytypeText(tr("כיסוי לכל מקור", "Coverage for each source"), style: .caption1Regular)
                    }
                    if let review = load.review {
                        let visibleDocuments = review.filteredDocuments(matching: documentQuery,
                            sourceID: documentSourceID, locale: locale)
                        let showsConnections = overlap.isCurrent(review.id) && overlap.mode == .connections
                        let connectionRows = overlap.visibleDocuments(reviewID: review.id, query: documentQuery,
                            sourceID: documentSourceID, locale: locale)
                        if !review.documents.isEmpty {
                            documentFilters(review, visibleCount: showsConnections
                                ? connectionRows.count : visibleDocuments.count)
                        }
                        connectionControls(review)
                        if showsConnections {
                            connectionResults(review, documents: connectionRows)
                        } else {
                            if review.documents.isEmpty {
                                AnytypeText(review.loadedSourceCount == 0
                                    ? tr("לא התקבלה אף קריאת קשרים. נסה שוב מקור שנכשל.",
                                         "No link read succeeded. Retry a failed source.")
                                    : tr("לא הוחזרו מסמכים בקריאות שהושלמו. אין בכך הוכחה שאין קשרים נוספים.",
                                         "Completed reads returned no documents. Additional links may still exist."),
                                    style: .bodyRegular)
                                    .foregroundStyle(Color.Text.secondary)
                                    .accessibilityIdentifier("pinkha-topic-documents-empty")
                            } else if visibleDocuments.isEmpty {
                                AnytypeText(tr("אין מסמכים מתאימים בסינון הנוכחי. ניתן לנקות את הסינון כדי לראות את כל התוצאות שנקראו.",
                                               "No documents match these filters. Clear them to see all results already read."),
                                            style: .bodyRegular)
                                    .foregroundStyle(Color.Text.secondary)
                                    .accessibilityIdentifier("pinkha-topic-documents-filter-empty")
                            }
                            ForEach(visibleDocuments) { document in
                                Section {
                                    ForEach(Array(document.targets.enumerated()), id: \.offset) { index, target in
                                        Button(action: embeddedAction { open(target, review: review) }) {
                                            targetLabel(target, input: input)
                                        }
                                        .disabled(isOpening || load.hasPendingReads || captureReview.hasHandoff)
                                        .accessibilityIdentifier("pinkha-topic-document-\(document.id)-\(index)")
                                    }
                                } header: {
                                    AnytypeText(document.title, style: .caption1Regular)
                                }
                            }
                        }
                    } else if load.hasPendingReads {
                        AnytypeText(tr("המסמכים יוצגו לאחר סיום סבב הקריאה, יחד עם כל כשל ומגבלה.",
                                       "Documents appear when this read batch ends, together with every failure and limitation."),
                                    style: .caption1Regular)
                            .foregroundStyle(Color.Text.secondary)
                    }
                }
            }
            .listStyle(.insetGrouped)
            .navigationTitle(tr("מסמכי קבוצת המקורות", "Documents for collected sources"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(embeddedEntry == nil ? tr("סיום", "Done") : tr("חזרה ללימוד", "Return to study"),
                           action: captureReview.closeParentAction(perform:
                               PinkhaResearchTopicDocumentsStudyEntry.closeAction(for: embeddedEntry) {
                                   retire()
                                   dismiss()
                               }))
                }
            }
            .onChange(of: load.review?.id) { _, _ in
                if let review = load.review, contextIsCurrent { overlap.accept(review) }
                else { overlap.retire() }
            }
            .onChange(of: Data(model.groupFilter.utf8)) { _, _ in retire() }
            .onChange(of: model.sourceSnapshotID) { _, _ in retire() }
            .onChange(of: model.isLoading) { _, value in if value { retire() } }
            .onChange(of: model.isSaving) { _, value in if value { retire() } }
            .onReceive(NotificationCenter.default.publisher(for: .torahInspectorRelatedDocumentsAccessDidChange)) {
                guard let sender = $0.object as? TorahInspectorRepository,
                      sender === model.inspectorRepository else { return }
                retire(error: TorahRelatedDocumentsAccessError.invalidated)
            }
            .onAppear { _ = captureReview.parentDidAppear() }
            .onDisappear {
                if !captureReview.parentDidDisappear() { retire() }
            }
            .accessibilityIdentifier("pinkha-topic-documents")
        }
        .sheet(item: captureSheetBinding, onDismiss: captureReview.dismissAction()) { child in
            if let hooks = captureReview.hooks(for: child, controls: AnyView(captureChildControls(child))) {
                PinkhaCollectedSourceReviewView(model: model, source: child.source, presentation: hooks)
                    .id(child.rendererID)
            }
        }
    }


    private var captureSheetBinding: Binding<PinkhaResearchTopicDocumentCaptureReview.Child?> {
        let hide = captureReview.hideAction()
        return Binding(get: { captureReview.presentedChild }, set: { value in
            if case nil = value { hide() }
        })
    }

    @ViewBuilder
    private func captureReviewButton(_ source: PinkhaCollectedSource,
                                     review: PinkhaResearchTopicDocuments) -> some View {
        if source.excerpt != nil {
            let action = captureAction(source, review: review)
            Button(tr("סקירת הלכידה השמורה", "Review saved capture")) { _ = action.invoke() }
                .disabled(isOpening || load.hasPendingReads || captureReview.hasHandoff)
                .accessibilityIdentifier("pinkha-topic-capture-review-\(source.id.uuidString)")
        } else {
            AnytypeText(tr("טקסט שמור לא נאסף עבור לכידה זו.", "No retained text was collected for this capture."),
                        style: .caption1Regular)
                .foregroundStyle(Color.Text.secondary)
                .accessibilityIdentifier("pinkha-topic-capture-unavailable-\(source.id.uuidString)")
        }
    }

    private func captureAction(_ source: PinkhaCollectedSource,
                               review: PinkhaResearchTopicDocuments) -> PinkhaResearchTopicDocumentCaptureAction {
        let renderedGeneration = generation
        let renderedModel = model
        let entry = embeddedEntry
        return captureReview.action(review: review, sourceID: source.id,
            parentIsCurrent: {
                model === renderedModel && generation == renderedGeneration
                    && load.review?.id == review.id && !load.hasPendingReads && !isOpening
                    && contextIsCurrent
            },
            boundary: .init(
                currentReview: {
                    guard model === renderedModel, generation == renderedGeneration,
                          let current = load.review else { throw CancellationError() }
                    return current
                },
                validateSnapshot: { input in
                    try entry?.validate(input)
                    try renderedModel.validateTopicDocumentsSnapshot(input)
                },
                readCapture: { input in try await renderedModel.collectedSourceReview(for: input) },
                validateGroup: { input in
                    try entry?.validate(input)
                    try await renderedModel.validateTopicDocumentsRead(input)
                    try entry?.validate(input)
                },
                beforeNativeOpen: { input in
                    try renderedModel.validateTopicDocumentsSnapshot(input)
                    try entry?.consumeNativeOpen(input)
                },
                retireParent: { error in
                    // A late old boundary may never clear a replacement review.
                    guard model === renderedModel, generation == renderedGeneration,
                          load.review?.id == review.id else { return }
                    retire(error: error)
                }))
    }

    private func captureChildControls(_ child: PinkhaResearchTopicDocumentCaptureReview.Child) -> some View {
        Section {
            AnytypeText(tr("לכידה מתוך סקירת מסמכי הקבוצה", "Capture from the group-document review"),
                        style: .bodyRegular)
            AnytypeText(tr(
                "הסגירה תחזור לאותה סקירת קשרים לאחר בדיקת קבוצת המקורות. פתיחה בקורא המקורי תסיים סקירה זו.",
                "Closing returns to the same link review after checking the source group. Opening the original reader ends this review."),
                style: .caption1Regular)
                .foregroundStyle(Color.Text.secondary)
        }
        .accessibilityIdentifier("pinkha-topic-capture-origin-\(child.id.uuidString)")
    }

    @ViewBuilder
    private var captureHandoffStatus: some View {
        if let state = captureReview.handoff {
            Section {
                AnytypeText(sourceTitle(state.origin.source), style: .bodyRegular)
                if state.isLoading {
                    ProgressView(state.child == nil
                        ? tr("בודק את הלכידה השמורה…", "Checking saved capture…")
                        : tr("בודק מחדש את הקבוצה לפני החזרה…", "Checking the group before returning…"))
                } else if let error = state.error {
                    errorRow(error)
                } else if state.hasActuallyDismissed {
                    AnytypeText(tr("ממתין לחזרת סקירת המסמכים.", "Waiting for the document review to return."),
                                style: .caption1Regular)
                } else {
                    AnytypeText(tr("הלכידה השמורה פתוחה.", "The saved capture is open."),
                                style: .caption1Regular)
                }
                if captureReview.canRetry {
                    Button(tr("בדיקה חוזרת", "Check again"), action: captureReview.retryAction())
                        .accessibilityIdentifier("pinkha-topic-capture-retry")
                }
                Button(tr("ביטול סקירה זו", "Discard this review"), action: captureReview.discardAction())
                    .accessibilityIdentifier("pinkha-topic-capture-discard")
            }
            .accessibilityIdentifier("pinkha-topic-capture-handoff")
        }
    }

    private func parentValueAction<Value>(_ action: @escaping @MainActor (Value) -> Void)
        -> @MainActor (Value) -> Void {
        let renderedGeneration = generation
        let renderedModel = model
        return captureReview.valueAction(whileCurrent: {
            model === renderedModel && generation == renderedGeneration && embeddedEntry?.isCurrent != false
        }, perform: action)
    }

    @ViewBuilder
    private func connectionControls(_ review: PinkhaResearchTopicDocuments) -> some View {
        Section {
            Picker(tr("תצוגת מסמכים", "Document view"), selection: Binding(
                get: { overlap.mode },
                set: parentValueAction { _ = overlap.setMode($0, reviewID: review.id) })) {
                Text(tr("כל המסמכים", "All documents"))
                    .tag(PinkhaResearchTopicDocumentOverlapPresentation.Mode.allDocuments)
                Text(tr("קשרים בין מקורות", "Source connections"))
                    .tag(PinkhaResearchTopicDocumentOverlapPresentation.Mode.connections)
            }
            .pickerStyle(.segmented)
            .accessibilityIdentifier("pinkha-topic-connections-mode")
            if overlap.mode == .connections {
                ForEach(overlap.sources) { source in
                    Toggle(isOn: Binding(
                        get: { overlap.selectedSourceIDs.contains(source.id) },
                        set: parentValueAction { _ = overlap.setSelected($0, sourceID: source.id, reviewID: review.id) })) {
                        VStack(alignment: .leading, spacing: 4) {
                            AnytypeText(source.reference + " · " + source.providerID, style: .bodyRegular)
                            ForEach(source.captures) { capture in
                                AnytypeText("\(capture.ordinal). " + sourceTitle(capture.source),
                                            style: .caption1Regular)
                                    .foregroundStyle(Color.Text.secondary)
                            }
                        }
                    }
                    .accessibilityIdentifier("pinkha-topic-connections-source-\(source.id.stableID)")
                }
                AnytypeText(tr("מקורות שונים שנבחרו: ", "Different sources selected: ")
                    + "\(overlap.selectedSourceIDs.count)/\(overlap.sources.count)", style: .caption1Regular)
                    .foregroundStyle(Color.Text.secondary)
                if !overlap.selectedSourceIDs.isEmpty {
                    Button(tr("ניקוי הבחירה וחזרה לכל המסמכים", "Clear selection and show all documents"),
                           action: embeddedAction {
                               _ = overlap.clear(reviewID: review.id)
                           })
                    .accessibilityIdentifier("pinkha-topic-connections-clear")
                }
            }
        } header: {
            AnytypeText(tr("מסמכים הקושרים בין מקורות", "Documents connecting sources"),
                        style: .caption1Regular)
        } footer: {
            if overlap.mode == .connections {
                AnytypeText(tr(
                    "בחר לפחות שני מקורות שונים. מהדורות ומופעים חוזרים של אותה הפניה נספרים כמקור אחד, והראיות לכל מופע נשמרות. החיפוש וסינון המופע שמעל חלים גם כאן. הקריאות נפרדות והכיסוי אינו מורחב.",
                    "Choose at least two different sources. Editions and repeated captures of one reference count as one source, with each capture's evidence retained. The search and capture filter above also apply here. Reads remain separate and coverage is not expanded."),
                    style: .caption1Regular)
            }
        }
        .disabled(isOpening || load.hasPendingReads || captureReview.hasHandoff || !overlap.isCurrent(review.id))
    }

    @ViewBuilder
    private func connectionResults(_ review: PinkhaResearchTopicDocuments,
                                   documents: [PinkhaResearchTopicDocumentOverlap.Document]) -> some View {
        if overlap.selectedSourceIDs.count < 2 {
            AnytypeText(tr(
                "בחר שני מקורות שונים או יותר כדי לבדוק אילו מסמכים מקשרים ביניהם.",
                "Choose two or more different sources to review documents connecting them."),
                style: .bodyRegular)
                .foregroundStyle(Color.Text.secondary)
                .accessibilityIdentifier("pinkha-topic-connections-choose")
        } else if overlap.error != nil {
            AnytypeText(tr("לא ניתן לאמת את בחירת המקורות. קרא מחדש את מסמכי הקבוצה.",
                           "The source selection could not be verified. Read the group documents again."),
                        style: .bodyRegular)
                .foregroundStyle(Color.Text.secondary)
                .accessibilityIdentifier("pinkha-topic-connections-error")
        } else if documents.isEmpty {
            AnytypeText(tr(
                "לא הוחזרו ראיות לקשרים התואמים לבחירה ולסינון. קריאות חסרות או כיסוי מוגבל אינם מוכיחים שאין קשרים נוספים.",
                "No connection evidence matched this selection and filter. Missing reads or limited coverage do not prove that additional links are absent."),
                style: .bodyRegular)
                .foregroundStyle(Color.Text.secondary)
                .accessibilityIdentifier("pinkha-topic-connections-empty")
        } else {
            let complete = documents.filter(\.isObservedForEverySelectedSource)
            let other = documents.filter { !$0.isObservedForEverySelectedSource }
            if !complete.isEmpty {
                Section {
                    AnytypeText(tr("נמצאו קישורים לכל המקורות שנבחרו: ", "Observed for every selected source: ")
                        + "\(complete.count)", style: .bodyRegular)
                }
                ForEach(complete) { document in
                    connectionDocument(document, review: review)
                }
            }
            if !other.isEmpty {
                Section {
                    AnytypeText(tr("ראיות נוספות מהמקורות שנבחרו: ", "Other evidence from selected sources: ")
                        + "\(other.count)", style: .bodyRegular)
                    AnytypeText(tr(
                        "לכל מקור מוצג אם הוחזר קישור, לא הוחזרה רשומה, או שהקריאה לא הושלמה. אין כאן קביעה שהמסמך אינו מקושר.",
                        "Each source shows a returned link, no returned record, or an unavailable read. This does not establish that the document is unlinked."),
                        style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                }
                ForEach(other) { document in
                    connectionDocument(document, review: review)
                }
            }
        }
    }

    private func connectionDocument(_ document: PinkhaResearchTopicDocumentOverlap.Document,
                                    review: PinkhaResearchTopicDocuments) -> some View {
        Section {
            AnytypeText(tr("מקורות עם קישור שהוחזר: ", "Sources with an observed link: ")
                + "\(document.observedSourceCount)/\(document.evidence.count)", style: .bodyRegular)
            ForEach(document.evidence) { evidence in
                VStack(alignment: .leading, spacing: 8) {
                    AnytypeText(evidence.source.reference + " · " + evidence.source.providerID,
                                style: .bodyRegular)
                    ForEach(evidence.observations) { observation in
                        VStack(alignment: .leading, spacing: 4) {
                            AnytypeText("\(observation.capture.ordinal). " + sourceTitle(observation.capture.source),
                                        style: .caption1Regular)
                            captureReviewButton(observation.capture.source, review: review)
                            switch observation.state {
                            case .linked:
                                AnytypeText(tr("קישורים שהוחזרו: ", "Returned links: ")
                                    + "\(observation.targets.count)", style: .caption1Regular)
                            case .returnedWithoutRecord:
                                AnytypeText(tr("בקריאה זו לא הוחזרה רשומה למסמך.",
                                               "This read returned no record for the document."),
                                            style: .caption1Regular)
                            case .unavailable:
                                AnytypeText(tr("אין תוצאה מאושרת מקריאה זו. ראה את מצב המקור למעלה.",
                                               "This read has no accepted result. See its source status above."),
                                            style: .caption1Regular)
                            }
                            if let snapshot = observation.snapshot {
                                AnytypeText(coverageText(snapshot.coverage), style: .caption1Regular)
                                ForEach(Array(snapshot.limitations.enumerated()), id: \.offset) { _, limitation in
                                    AnytypeText(limitationText(limitation), style: .caption1Regular)
                                }
                            }
                        }
                        .foregroundStyle(Color.Text.secondary)
                        .accessibilityElement(children: .contain)
                    }
                }
            }
            AnytypeText(tr("כל הקישורים המקוריים של המסמך", "All original links for this document"),
                        style: .caption1Regular)
                .foregroundStyle(Color.Text.secondary)
            ForEach(Array(document.original.targets.enumerated()), id: \.offset) { index, target in
                Button(action: embeddedAction {
                    guard let original = overlap.target(documentID: document.id, index: index,
                                                        reviewID: review.id) else { return }
                    open(original, review: review)
                }) {
                    targetLabel(target, input: review.input)
                }
                .disabled(isOpening || load.hasPendingReads || captureReview.hasHandoff)
                .accessibilityIdentifier("pinkha-topic-connection-target-\(document.id)-\(index)")
            }
        } header: {
            AnytypeText(document.original.title, style: .caption1Regular)
        }
        .accessibilityIdentifier("pinkha-topic-connection-\(document.id)")
    }

    @ViewBuilder
    private func documentFilters(_ review: PinkhaResearchTopicDocuments,
                                 visibleCount: Int) -> some View {
        Section {
            TextField(tr("חיפוש בכותרות, בקטעים ובהפניות", "Search titles, passages and references"),
                      text: Binding(get: { documentQuery }, set: parentValueAction { documentQuery = $0 }))
                .textInputAutocapitalization(.never)
                .autocorrectionDisabled()
                .submitLabel(.search)
                .accessibilityIdentifier("pinkha-topic-documents-search")
            Picker(tr("מקור שנאסף", "Collected source"),
                   selection: Binding(get: { documentSourceID }, set: parentValueAction { documentSourceID = $0 })) {
                Text(tr("כל המקורות", "All sources")).tag(UUID?.none)
                ForEach(Array(review.input.sources.enumerated()), id: \.element.id) { index, source in
                    Text("\(index + 1). " + sourceTitle(source)).tag(Optional(source.id))
                }
            }
            .accessibilityIdentifier("pinkha-topic-documents-source-filter")
            HStack {
                AnytypeText(tr("מסמכים מוצגים: ", "Documents shown: ")
                    + "\(visibleCount)/\(review.documents.count)", style: .caption1Regular)
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityIdentifier("pinkha-topic-documents-filter-count")
                Spacer()
                if !documentQuery.isEmpty || documentSourceID != nil {
                    Button(tr("ניקוי הסינון", "Clear filters"), action: embeddedAction {
                        documentQuery = ""
                        documentSourceID = nil
                    })
                    .accessibilityIdentifier("pinkha-topic-documents-clear-filters")
                }
            }
        } header: {
            AnytypeText(tr("סינון המסמכים שנקראו", "Filter the documents read"),
                        style: .caption1Regular)
        } footer: {
            AnytypeText(tr(
                "בחירת מקור מחפשת בקישורים של אותו מופע. כל הקישורים של כל מסמך מתאים נשארים מוצגים.",
                "Choosing a source searches that capture's links. All links for each matching document remain visible."),
                style: .caption1Regular)
        }
        .disabled(isOpening || load.hasPendingReads || captureReview.hasHandoff)
    }

    @ViewBuilder
    private func sourceStatus(_ source: PinkhaCollectedSource) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            AnytypeText(sourceTitle(source), style: .bodyRegular)
            switch load.status(for: source.id) {
            case .waiting:
                AnytypeText(tr("ממתין לקריאה", "Waiting to read"), style: .caption1Regular)
            case .loading:
                ProgressView()
            case .loaded:
                if let snapshot = load.snapshot(for: source.id) {
                    AnytypeText(coverageText(snapshot.coverage), style: .caption1Regular)
                    AnytypeText(tr("רשומות שהוחזרו: ", "Returned records: ")
                        + "\(snapshot.documents.count)", style: .caption1Regular)
                    ForEach(Array(snapshot.limitations.enumerated()), id: \.offset) { _, limitation in
                        AnytypeText(limitationText(limitation), style: .caption1Regular)
                    }
                }
            case .failed:
                if let error = load.failure(for: source.id) { errorRow(error) }
                Button(tr("קריאה חוזרת של מקור זה", "Retry this source"),
                       action: embeddedAction { retry(source.id) })
                    .disabled(load.hasPendingReads || isOpening || captureReview.hasHandoff)
                    .accessibilityIdentifier("pinkha-topic-source-retry-\(source.id.uuidString)")
            case nil:
                EmptyView()
            }
            if let review = load.review {
                captureReviewButton(source, review: review)
            }
        }
        .foregroundStyle(Color.Text.secondary)
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    private func targetLabel(_ target: PinkhaResearchTopicDocuments.Target,
                             input: PinkhaResearchTopicDocuments.Input) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            AnytypeText(target.record.title, style: .bodyRegular)
            if let source = input.source(for: target.sourceID) {
                AnytypeText(sourceTitle(source), style: .caption1Regular)
                    .foregroundStyle(Color.Text.secondary)
            }
            AnytypeText(target.record.kind == .note ? tr("הערה", "Note") : tr("מסמך", "Document"),
                        style: .caption1Regular)
            if target.record.blockID?.isEmpty == false {
                AnytypeText(tr("פתיחת הקטע המקושר", "Open the linked passage"), style: .caption1Regular)
            }
            if let snippet = target.record.snippet, !snippet.isEmpty {
                AnytypeText(snippet, style: .caption1Regular).lineLimit(3)
                    .foregroundStyle(Color.Text.secondary)
            }
        }
        .foregroundStyle(Color.Text.primary)
        .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
    }

    private func embeddedAction(_ action: @escaping @MainActor () -> Void) -> @MainActor () -> Void {
        let renderedGeneration = generation
        let renderedModel = model
        return captureReview.parentAction(whileCurrent: {
            model === renderedModel && generation == renderedGeneration
        }, perform: PinkhaResearchTopicDocumentsStudyEntry.action(for: embeddedEntry,
            whileCurrent: { generation == renderedGeneration }, perform: action))
    }

    private func beginRead() {
        retire()
        do {
            let input = try model.topicDocumentsInput()
            try embeddedEntry?.validate(input)
            load.begin(input)
            documentSourceID = embeddedEntry?.sourceID
            readQueuedSources()
        } catch { load.discard(error: error) }
    }

    private func retry(_ sourceID: UUID) {
        guard contextIsCurrent, !isOpening, let input = load.input else { return }
        do {
            try model.validateTopicDocumentsSnapshot(input)
            try embeddedEntry?.validate(input)
            guard load.retry(sourceID) else { return }
            overlap.retire()
            readQueuedSources()
        } catch { retire(error: error) }
    }

    private func readQueuedSources() {
        guard task == nil, !isOpening, let input = load.input else { return }
        let operation = UUID()
        generation = operation
        task = Task { @MainActor in
            defer { if generation == operation { task = nil } }
            while generation == operation, let request = load.next() {
                do {
                    try embeddedEntry?.validate(input)
                    let snapshot = try await model.topicDocumentsSnapshot(input, sourceID: request.sourceID)
                    try Task.checkCancellation()
                    guard generation == operation, load.isCurrent(request) else { return }
                    try model.validateTopicDocumentsSnapshot(input)
                    try embeddedEntry?.validate(input)
                    _ = try load.complete(snapshot, for: request)
                } catch is CancellationError {
                    if generation == operation { load.discard() }
                    return
                } catch {
                    guard generation == operation else { return }
                    if error is TorahRelatedDocumentsAccessError {
                        load.discard(error: error)
                        return
                    }
                    do {
                        // Keeping successful sources after an ordinary failure
                        // still requires the actual native read authority.
                        try embeddedEntry?.validate(input)
                        try await model.validateTopicDocumentsRead(input)
                        try Task.checkCancellation()
                        guard generation == operation else { return }
                        try embeddedEntry?.validate(input)
                        _ = load.fail(error, for: request)
                    } catch {
                        if generation == operation { load.discard(error: error) }
                        return
                    }
                }
            }
        }
    }

    private func open(_ target: PinkhaResearchTopicDocuments.Target,
                      review: PinkhaResearchTopicDocuments) {
        guard contextIsCurrent, !isOpening, !load.hasPendingReads, load.review?.id == review.id else { return }
        task?.cancel()
        let operation = UUID()
        generation = operation
        isOpening = true
        task = Task { @MainActor in
            defer { if generation == operation { task = nil; isOpening = false } }
            do {
                try embeddedEntry?.validate(review.input)
                _ = try review.validatedTarget(target.record, sourceID: target.sourceID)
                let current = try await model.topicDocumentForOpening(target.record,
                    sourceID: target.sourceID, input: review.input)
                try Task.checkCancellation()
                guard generation == operation, load.review?.id == review.id else { return }
                try model.validateTopicDocumentsSnapshot(review.input)
                try embeddedEntry?.consumeNativeOpen(review.input)
                // The unchanged Coordinator owns real dismissal and rechecks the
                // original account/window/object/block route in its completion.
                model.openDocument(current)
            } catch is CancellationError {
                if generation == operation { load.discard() }
            } catch {
                if generation == operation { load.discard(error: error) }
            }
        }
    }

    private func retire(error: Error? = nil) {
        captureReview.retire()
        generation = UUID()
        task?.cancel()
        task = nil
        isOpening = false
        documentQuery = ""
        documentSourceID = nil
        overlap.retire()
        load.discard(error: error)
    }

    private func sourceTitle(_ source: PinkhaCollectedSource) -> String {
        let choice = PinkhaSourceComparisonChoice(source: source, locale: locale)
        return choice.referenceTitle + " · " + choice.providerID
            + (choice.versionTitle.map { " · " + $0 } ?? "")
    }

    private func coverageText(_ value: TorahRelatedDocumentsCoverage) -> String {
        switch value {
        case .spaceWide: tr("כיסוי הספק: המרחב", "Provider coverage: this Space")
        case .currentDocumentOnly: tr("כיסוי הספק: המסמך הנוכחי", "Provider coverage: this document")
        case .indexedDocumentsOnly: tr("כיסוי הספק: מסמכים מאונדקסים", "Provider coverage: indexed documents")
        case .indexedTargetsOnly: tr("כיסוי הספק: יעדים מאונדקסים", "Provider coverage: indexed targets")
        }
    }

    private func limitationText(_ value: TorahRelatedDocumentsLimitation) -> String {
        switch value {
        case .blockAssociationsNotIndexed: tr("קשרי בלוקים אינם מאונדקסים", "Block links are not indexed")
        case .sourceQuotesNotIndexed: tr("ציטוטי מקורות אינם מאונדקסים", "Source quotes are not indexed")
        case .indexFreshnessUnverified: tr("עדכניות האינדקס לא אומתה", "Index freshness is unverified")
        case .resultLimitReached: tr("התקבלה תוצאה מוגבלת", "The result limit was reached")
        case .staleCandidates: tr("חלק מהמועמדים אינם עדכניים", "Some candidates are stale")
        }
    }

    private func errorRow(_ error: Error) -> some View {
        let message: String
        if let failure = error as? PinkhaResearchTopicDocuments.Failure {
            message = switch failure {
            case .emptyGroup: tr("אין מקורות בקבוצה שנבחרה.", "The selected group has no sources.")
            case .ambiguousCapture: tr("זהות המקורות אינה חד־משמעית. טען את הלוח מחדש.",
                                      "The capture identities are ambiguous. Reload the board.")
            case .changedGroup, .changedSources:
                tr("הקבוצה או המקורות שנאספו השתנו. טען את הלוח מחדש.",
                   "The group or collected sources changed. Reload the board.")
            case .invalidReturnedRecord:
                tr("לא ניתן לאמת את רשומות הקשרים שהוחזרו.", "The returned link records could not be verified.")
            case .changedRelationship:
                tr("הקישור השתנה או הוסר. קרא את הקשרים מחדש.", "The link changed or was removed. Read the links again.")
            }
        } else if error is TorahRelatedDocumentsAccessError {
            message = tr("הגישה לקשרים השתנתה. פתח את כלי הלימוד מחדש.",
                         "Access to these links changed. Reopen the study tools.")
        } else {
            message = PinkhaResearchErrorText.message(error, hebrew: he)
        }
        return AnytypeText(message, style: .bodyRegular)
            .foregroundStyle(Color.Text.secondary)
            .accessibilityIdentifier("pinkha-topic-documents-error")
    }
}


/// Actual local presentation used by the original group-documents view.
/// Selection grants no read/open authority. The existing host validates and
/// rereads every target through its unchanged original open path.
@MainActor
struct PinkhaResearchTopicDocumentOverlapPresentation {
    typealias Overlap = PinkhaResearchTopicDocumentOverlap

    enum Mode: String, CaseIterable, Hashable {
        case allDocuments
        case connections
    }

    private(set) var reviewID: UUID?
    private(set) var mode = Mode.allDocuments
    private(set) var sources: [Overlap.Source] = []
    private(set) var selectedSourceIDs = Set<Overlap.SourceID>()
    private(set) var projection: Overlap?
    private(set) var error: Error?
    private var review: PinkhaResearchTopicDocuments?

    init() {}

    mutating func accept(_ review: PinkhaResearchTopicDocuments) {
        guard reviewID != review.id else { return }
        retire()
        do {
            sources = try Overlap.sources(in: review.input)
            self.review = review
            reviewID = review.id
        } catch { self.error = error }
    }

    func isCurrent(_ id: UUID) -> Bool { reviewID == id && review != nil }

    @discardableResult
    mutating func setMode(_ value: Mode, reviewID id: UUID) -> Bool {
        guard isCurrent(id) else { return false }
        mode = value
        return true
    }

    @discardableResult
    mutating func setSelected(_ selected: Bool, sourceID: Overlap.SourceID,
                              reviewID id: UUID) -> Bool {
        guard isCurrent(id), sources.contains(where: { $0.id == sourceID }), let review else { return false }
        if selected { selectedSourceIDs.insert(sourceID) }
        else { selectedSourceIDs.remove(sourceID) }
        projection = nil
        error = nil
        if selectedSourceIDs.count >= 2 {
            do { projection = try .init(review: review, selectedSourceIDs: selectedSourceIDs) }
            catch { self.error = error }
        }
        return true
    }

    @discardableResult
    mutating func clear(reviewID id: UUID) -> Bool {
        guard isCurrent(id) else { return false }
        selectedSourceIDs = []
        projection = nil
        error = nil
        mode = .allDocuments
        return true
    }

    func visibleDocuments(reviewID id: UUID, query: String, sourceID: UUID?,
                          locale: Locale) -> [Overlap.Document] {
        guard isCurrent(id), mode == .connections else { return [] }
        return projection?.filteredDocuments(matching: query, sourceID: sourceID, locale: locale) ?? []
    }

    /// Returns the exact stored record/capture pair, never a reconstructed route.
    /// The caller still uses the original fresh authorized target read.
    func target(documentID: String, index: Int, reviewID id: UUID) -> PinkhaResearchTopicDocuments.Target? {
        guard isCurrent(id), mode == .connections,
              let document = projection?.documents.first(where: { $0.id == documentID }),
              document.original.targets.indices.contains(index) else { return nil }
        return document.original.targets[index]
    }

    mutating func retire() {
        reviewID = nil
        review = nil
        sources = []
        selectedSourceIDs = []
        projection = nil
        error = nil
        mode = .allDocuments
    }
}


/// The original TopicDocuments View can also be one child of a saved-source
/// Study. This owns only that child lifetime; the original model still validates
/// account, document, full group, access and the actual target before opening.
@MainActor
@Observable
final class PinkhaResearchTopicDocumentsStudyEntry {
    typealias Input = PinkhaResearchTopicDocuments.Input

    let id: UUID
    let input: Input
    let sourceID: UUID
    private(set) var closeRequested = false
    private(set) var wasConsumed = false

    private let whileOwned: @MainActor () -> Bool
    private let validateOriginal: @MainActor (Input) throws -> Void
    private let requestClose: @MainActor (UUID) -> Void
    private let beforeNativeOpen: @MainActor (UUID, Input) throws -> Void

    init(id: UUID, input: Input, sourceID: UUID,
         whileOwned: @escaping @MainActor () -> Bool,
         validateOriginal: @escaping @MainActor (Input) throws -> Void,
         requestClose: @escaping @MainActor (UUID) -> Void,
         beforeNativeOpen: @escaping @MainActor (UUID, Input) throws -> Void) {
        self.id = id
        self.input = input
        self.sourceID = sourceID
        self.whileOwned = whileOwned
        self.validateOriginal = validateOriginal
        self.requestClose = requestClose
        self.beforeNativeOpen = beforeNativeOpen
    }

    /// Closing remains possible after the original group changes. This is a
    /// local child-lifetime check, never a substitute for validateOriginal.
    var isCurrent: Bool { !closeRequested && !wasConsumed && whileOwned() }

    func validate(_ current: Input) throws {
        guard isCurrent, current == input,
              input.sources.contains(where: { $0.id == sourceID }) else {
            throw CancellationError()
        }
        try validateOriginal(current)
    }

    /// The actual View calls this factory while rendering each action. A saved
    /// callback retains its own entry and generation, not a later presentation.
    static func action(for entry: PinkhaResearchTopicDocumentsStudyEntry?,
                       whileCurrent: @escaping @MainActor () -> Bool,
                       perform: @escaping @MainActor () -> Void) -> @MainActor () -> Void {
        guard let entry else { return perform }
        return { [weak entry] in
            guard let entry, entry.isCurrent, whileCurrent() else { return }
            perform()
        }
    }

    /// Done only requests hiding this exact child. The parent's real onDismiss
    /// supplies the separate receipt needed to return to the original capture.
    static func closeAction(for entry: PinkhaResearchTopicDocumentsStudyEntry?,
                            perform: @escaping @MainActor () -> Void) -> @MainActor () -> Void {
        guard let entry else { return perform }
        return { [weak entry] in
            guard let entry, entry.isCurrent else { return }
            entry.closeRequested = true
            entry.requestClose(entry.id)
            perform()
        }
    }

    func consumeNativeOpen(_ current: Input) throws {
        try validate(current)
        try beforeNativeOpen(id, current)
        wasConsumed = true
    }
}


/// Original native/read boundaries supplied by the actual TopicDocuments View.
/// Fixtures suspend these same consumer closures; they provide no replacement
/// repository, link query, renderer or native ownership contract.
@MainActor
struct PinkhaResearchTopicDocumentCaptureBoundary {
    let currentReview: @MainActor () throws -> PinkhaResearchTopicDocuments
    let validateSnapshot: @MainActor (PinkhaResearchTopicDocuments.Input) throws -> Void
    let readCapture: @MainActor (PinkhaCollectedSourceReview.Input) async throws -> PinkhaCollectedSourceReview
    let validateGroup: @MainActor (PinkhaResearchTopicDocuments.Input) async throws -> Void
    let beforeNativeOpen: @MainActor (PinkhaResearchTopicDocuments.Input) throws -> Void
    let retireParent: @MainActor (Error?) -> Void
}

/// The real row Button retains this action before admission. It cannot sample a
/// replacement review or a later visit when eventually invoked.
@MainActor
struct PinkhaResearchTopicDocumentCaptureAction {
    fileprivate weak var controller: PinkhaResearchTopicDocumentCaptureController?
    fileprivate let visit: UUID
    fileprivate let review: PinkhaResearchTopicDocuments
    fileprivate let sourceID: UUID
    fileprivate let parentIsCurrent: @MainActor () -> Bool
    fileprivate let boundary: PinkhaResearchTopicDocumentCaptureBoundary

    @discardableResult
    func invoke() -> Task<Void, Never>? { controller?.begin(self) }
}

@MainActor
@Observable
final class PinkhaResearchTopicDocumentCaptureController {
    typealias State = PinkhaResearchTopicDocumentCaptureReview

    private(set) var handoff: State?
    private(set) var parentIsVisible = false
    private var visit = UUID()
    private var operation = UUID()
    private var boundary: PinkhaResearchTopicDocumentCaptureBoundary?
    private var parentIsCurrent: (@MainActor () -> Bool)?
    private var task: Task<Void, Never>?

    var hasHandoff: Bool { handoff != nil }
    var presentedChild: State.Child? {
        guard parentIsCurrent?() == true else { return nil }
        return handoff?.presentedChild
    }
    var canRetry: Bool {
        parentIsCurrent?() == true && handoff?.canRetry == true
    }

    func action(review: PinkhaResearchTopicDocuments, sourceID: UUID,
                parentIsCurrent: @escaping @MainActor () -> Bool,
                boundary: PinkhaResearchTopicDocumentCaptureBoundary) -> PinkhaResearchTopicDocumentCaptureAction {
        .init(controller: self, visit: visit, review: review, sourceID: sourceID,
              parentIsCurrent: parentIsCurrent, boundary: boundary)
    }

    /// Used by original parent controls as well as text/facet bindings. Disabled
    /// appearance alone cannot reject a retained callback while a child owns it.
    func parentAction(whileCurrent: @escaping @MainActor () -> Bool,
                      perform: @escaping @MainActor () -> Void) -> @MainActor () -> Void {
        let renderedVisit = visit
        return { [weak self] in
            guard let self, parentIsVisible, handoff == nil, visit == renderedVisit,
                  whileCurrent() else { return }
            perform()
        }
    }

    func valueAction<Value>(whileCurrent: @escaping @MainActor () -> Bool,
                            perform: @escaping @MainActor (Value) -> Void) -> @MainActor (Value) -> Void {
        let renderedVisit = visit
        return { [weak self] value in
            guard let self, parentIsVisible, handoff == nil, visit == renderedVisit,
                  whileCurrent() else { return }
            perform(value)
        }
    }

    /// Done may cancel an in-flight entry, but a Done callback from a prior
    /// parent visit cannot close a later presentation.
    func closeParentAction(perform: @escaping @MainActor () -> Void) -> @MainActor () -> Void {
        let renderedVisit = visit
        return { [weak self] in
            guard let self, parentIsVisible, visit == renderedVisit else { return }
            retire()
            perform()
        }
    }

    @discardableResult
    func parentDidAppear() -> Task<Void, Never>? {
        parentIsVisible = true
        handoff?.parentDidAppear()
        return beginReturnIfReady()
    }

    @discardableResult
    func parentDidDisappear() -> Bool {
        let holdsChild = handoff?.holdsChildLifetime == true
        parentIsVisible = false
        visit = UUID()
        cancelTask()
        handoff?.parentDidDisappear()
        if !holdsChild { retire() }
        return holdsChild
    }

    fileprivate func begin(_ action: PinkhaResearchTopicDocumentCaptureAction) -> Task<Void, Never>? {
        guard !Task.isCancelled, action.controller === self, visit == action.visit,
              parentIsVisible, handoff == nil, action.parentIsCurrent() else { return nil }
        do {
            var state = try State(review: action.review, sourceID: action.sourceID, parentIsVisible: true)
            try state.origin.validate(action.boundary.currentReview())
            try action.boundary.validateSnapshot(action.review.input)
            guard action.parentIsCurrent(), let request = state.beginEntry() else { return nil }
            // Invalidate every rendered parent action before the first await.
            visit = UUID()
            boundary = action.boundary
            parentIsCurrent = action.parentIsCurrent
            handoff = state
            return perform(request)
        } catch {
            // Rejected stale/unavailable rows own no replacement presentation.
            return nil
        }
    }

    /// The actual Binding setter and onDismiss each retain the child that was
    /// rendered. A delayed A receipt cannot adopt the current child B.
    func hideAction() -> @MainActor () -> Void {
        let originID = handoff?.origin.id
        let childID = handoff?.child?.id
        return { [weak self] in
            guard let self, let originID, let childID, handoff?.origin.id == originID else { return }
            _ = handoff?.hide(childID)
        }
    }

    func dismissAction() -> @MainActor () -> Void {
        let originID = handoff?.origin.id
        let childID = handoff?.child?.id
        return { [weak self] in
            guard let self, let originID, let childID, handoff?.origin.id == originID else { return }
            _ = childDidDismiss(childID)
        }
    }

    @discardableResult
    func childDidDismiss(_ id: UUID) -> Task<Void, Never>? {
        guard parentIsCurrent?() == true else { retire(); return nil }
        guard handoff?.didDismiss(id) == true else { return nil }
        return beginReturnIfReady()
    }

    func retryAction() -> @MainActor () -> Void {
        let originID = handoff?.origin.id
        let renderedVisit = visit
        return { [weak self] in
            guard let self, let originID, visit == renderedVisit,
                  handoff?.origin.id == originID, canRetry else { return }
            if handoff?.child == nil {
                guard let request = handoff?.beginEntry(explicitRetry: true) else { return }
                _ = perform(request)
            } else {
                _ = beginReturnIfReady(explicitRetry: true)
            }
        }
    }

    func discardAction() -> @MainActor () -> Void {
        let originID = handoff?.origin.id
        let renderedVisit = visit
        return { [weak self] in
            guard let self, let originID, visit == renderedVisit,
                  handoff?.origin.id == originID, parentIsVisible else { return }
            let original = boundary
            let ownsParent = parentIsCurrent?() == true
            retire()
            if ownsParent { original?.retireParent(nil) }
        }
    }

    func hooks(for child: State.Child, controls: AnyView) -> PinkhaCollectedSourceReviewView.PresentationHooks? {
        guard childIsCurrent(child) else { return nil }
        return .init(
            controls: controls,
            isCurrent: { [weak self] in self?.childIsCurrent(child) == true },
            validate: { [weak self] in
                guard let self else { throw CancellationError() }
                try await validateChild(child)
            },
            readerWillOpen: { [weak self] input in
                guard let self else { throw CancellationError() }
                try consumeReader(child, input: input)
            },
            retry: { [weak self] in
                guard let self, childIsCurrent(child) else { return }
                _ = handoff?.retryRenderer(childID: child.id, rendererID: child.rendererID)
            },
            retire: { [weak self] in
                guard let self, handoff?.origin.id == child.originID,
                      handoff?.isCurrent(childID: child.id, rendererID: child.rendererID) == true else { return }
                _ = handoff?.hide(child.id)
            })
    }

    func retire() {
        cancelTask()
        visit = UUID()
        handoff?.retire()
        handoff = nil
        boundary = nil
        parentIsCurrent = nil
    }

    private func childIsCurrent(_ child: State.Child) -> Bool {
        parentIsCurrent?() == true && handoff?.origin.id == child.originID
            && handoff?.isCurrent(childID: child.id, rendererID: child.rendererID) == true
    }

    private func validateChild(_ child: State.Child) async throws {
        guard childIsCurrent(child), let boundary, let origin = handoff?.origin else {
            throw CancellationError()
        }
        try boundary.validateSnapshot(origin.review.input)
        try origin.validate(boundary.currentReview())
        try await boundary.validateGroup(origin.review.input)
        try Task.checkCancellation()
        guard childIsCurrent(child) else { throw CancellationError() }
        try boundary.validateSnapshot(origin.review.input)
        try origin.validate(boundary.currentReview())
    }

    private func consumeReader(_ child: State.Child, input: PinkhaCollectedSourceReview.Input) throws {
        guard childIsCurrent(child), let boundary, let origin = handoff?.origin else {
            throw CancellationError()
        }
        try boundary.validateSnapshot(origin.review.input)
        guard try handoff?.consumeReader(childID: child.id, rendererID: child.rendererID,
            input: input, current: boundary.currentReview()) == true else { throw CancellationError() }
        do {
            // Local one-use consumption precedes the original R54 entry and
            // parent-retirement callbacks. The unchanged renderer opens next.
            try boundary.beforeNativeOpen(origin.review.input)
            boundary.retireParent(nil)
            retire()
        } catch {
            boundary.retireParent(error)
            retire()
            throw error
        }
    }

    private func beginReturnIfReady(explicitRetry: Bool = false) -> Task<Void, Never>? {
        guard !Task.isCancelled, parentIsVisible, parentIsCurrent?() == true,
              let request = handoff?.beginReturn(explicitRetry: explicitRetry) else { return nil }
        return perform(request)
    }

    private func admits(_ request: State.Request) -> Bool {
        parentIsVisible && parentIsCurrent?() == true && operation == request.id
            && handoff?.isCurrent(request) == true
    }

    private func perform(_ request: State.Request) -> Task<Void, Never> {
        cancelTask()
        operation = request.id
        let result = Task { @MainActor [weak self] in
            guard let self else { return }
            defer { if operation == request.id { task = nil } }
            do {
                try Task.checkCancellation()
                guard admits(request), let boundary, let origin = handoff?.origin else {
                    throw CancellationError()
                }
                try boundary.validateSnapshot(origin.review.input)
                try origin.validate(boundary.currentReview())
                let capture: PinkhaCollectedSourceReview?
                if request.action == .enterCapture {
                    capture = try await boundary.readCapture(origin.captureInput)
                    try Task.checkCancellation()
                    guard admits(request) else { throw CancellationError() }
                } else {
                    capture = nil
                }
                // The complete group, including hidden captures, is re-read
                // after the capture read and again on actual child return.
                try await boundary.validateGroup(origin.review.input)
                try Task.checkCancellation()
                guard admits(request) else { throw CancellationError() }
                try boundary.validateSnapshot(origin.review.input)
                let current = try boundary.currentReview()
                if request.action == .enterCapture {
                    guard let capture,
                          try handoff?.completeEntry(request, current: current, capture: capture) == true else {
                        throw CancellationError()
                    }
                } else {
                    guard try handoff?.completeReturn(request, current: current) != nil else {
                        throw CancellationError()
                    }
                    handoff = nil
                    self.boundary = nil
                    parentIsCurrent = nil
                    visit = UUID()
                }
            } catch {
                guard operation == request.id else { return }
                guard parentIsCurrent?() == true else { retire(); return }
                _ = handoff?.fail(request, error: error)
            }
        }
        task = result
        return result
    }

    private func cancelTask() {
        operation = UUID()
        task?.cancel()
        task = nil
    }
}
