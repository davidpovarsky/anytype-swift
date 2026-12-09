import SwiftUI
import PinkhaKit
import TorahInspectorCore

/// User-triggered, sequential reads over the existing collected-group filter.
/// Opening or rendering this sheet never performs a provider query.
@MainActor
struct PinkhaResearchTopicDocumentsView: View {
    @State var model: PinkhaResearchWorkspaceModel
    @Environment(\.locale) private var locale
    @Environment(\.dismiss) private var dismiss
    @State private var load = PinkhaResearchTopicDocumentsLoadState()
    @State private var task: Task<Void, Never>?
    @State private var generation = UUID()
    @State private var isOpening = false
    @State private var documentQuery = ""
    @State private var documentSourceID: UUID?

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }
    private var contextIsCurrent: Bool {
        guard let input = load.input else { return false }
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
                    Button(tr("קריאת מסמכי הקבוצה", "Read documents for this group")) { beginRead() }
                        .disabled(model.topicSources.isEmpty || model.isLoading || model.isSaving
                                  || load.hasPendingReads || isOpening)
                        .accessibilityIdentifier("pinkha-topic-documents-read")
                    if load.hasPendingReads || isOpening {
                        ProgressView(isOpening
                            ? tr("בודק את הקישור לפני הפתיחה", "Checking the link before opening")
                            : tr("קורא את המקורות בזה אחר זה", "Reading sources one at a time"))
                        Button(tr("ביטול הקריאה", "Cancel read")) { retire() }
                            .accessibilityIdentifier("pinkha-topic-documents-cancel")
                    }
                }
                if let error = load.error { errorRow(error) }
                if load.input != nil && !contextIsCurrent {
                    AnytypeText(tr("הקבוצה או סביבת הקריאה השתנתה. קרא מחדש כדי להמשיך.",
                                   "The group or reading context changed. Read again to continue."),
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
                        if !review.documents.isEmpty {
                            documentFilters(review, visibleCount: visibleDocuments.count)
                        }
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
                                    Button { open(target, review: review) } label: {
                                        targetLabel(target, input: input)
                                    }
                                    .disabled(isOpening || load.hasPendingReads)
                                    .accessibilityIdentifier("pinkha-topic-document-\(document.id)-\(index)")
                                }
                            } header: {
                                AnytypeText(document.title, style: .caption1Regular)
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
                    Button(tr("סיום", "Done")) { retire(); dismiss() }
                }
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
            .onDisappear { retire() }
            .accessibilityIdentifier("pinkha-topic-documents")
        }
    }

    @ViewBuilder
    private func documentFilters(_ review: PinkhaResearchTopicDocuments,
                                 visibleCount: Int) -> some View {
        Section {
            TextField(tr("חיפוש בכותרות, בקטעים ובהפניות", "Search titles, passages and references"),
                      text: $documentQuery)
                .textInputAutocapitalization(.never)
                .autocorrectionDisabled()
                .submitLabel(.search)
                .accessibilityIdentifier("pinkha-topic-documents-search")
            Picker(tr("מקור שנאסף", "Collected source"), selection: $documentSourceID) {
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
                    Button(tr("ניקוי הסינון", "Clear filters")) {
                        documentQuery = ""
                        documentSourceID = nil
                    }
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
        .disabled(isOpening || load.hasPendingReads)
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
                Button(tr("קריאה חוזרת של מקור זה", "Retry this source")) { retry(source.id) }
                    .disabled(load.hasPendingReads || isOpening)
                    .accessibilityIdentifier("pinkha-topic-source-retry-\(source.id.uuidString)")
            case nil:
                EmptyView()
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

    private func beginRead() {
        retire()
        do {
            load.begin(try model.topicDocumentsInput())
            readQueuedSources()
        } catch { load.discard(error: error) }
    }

    private func retry(_ sourceID: UUID) {
        guard contextIsCurrent, !isOpening, let input = load.input else { return }
        do {
            try model.validateTopicDocumentsSnapshot(input)
            guard load.retry(sourceID) else { return }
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
                    let snapshot = try await model.topicDocumentsSnapshot(input, sourceID: request.sourceID)
                    try Task.checkCancellation()
                    guard generation == operation, load.isCurrent(request) else { return }
                    try model.validateTopicDocumentsSnapshot(input)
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
                        try await model.validateTopicDocumentsRead(input)
                        try Task.checkCancellation()
                        guard generation == operation else { return }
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
                _ = try review.validatedTarget(target.record, sourceID: target.sourceID)
                let current = try await model.topicDocumentForOpening(target.record,
                    sourceID: target.sourceID, input: review.input)
                try Task.checkCancellation()
                guard generation == operation, load.review?.id == review.id else { return }
                try model.validateTopicDocumentsSnapshot(review.input)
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
        generation = UUID()
        task?.cancel()
        task = nil
        isOpening = false
        documentQuery = ""
        documentSourceID = nil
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
