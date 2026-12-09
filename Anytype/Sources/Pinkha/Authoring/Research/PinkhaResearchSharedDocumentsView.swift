import SwiftUI
import PinkhaKit
import TorahInspectorCore

/// Explicit, read-only review of the original links returned for two captures.
/// Opening the sheet, selecting sources and rendering its body perform no query.
@MainActor
struct PinkhaResearchSharedDocumentsView: View {
    @State var model: PinkhaResearchWorkspaceModel
    @Environment(\.locale) private var locale
    @Environment(\.dismiss) private var dismiss
    @State private var firstID: UUID?
    @State private var secondID: UUID?
    @State private var load = PinkhaResearchSharedDocumentsLoadState()
    @State private var task: Task<Void, Never>?
    @State private var generation = UUID()
    @State private var isOpening = false

    init(model: PinkhaResearchWorkspaceModel) {
        _model = State(initialValue: model)
        let first = model.activeSource ?? model.sources.first
        _firstID = State(initialValue: first?.id)
        _secondID = State(initialValue: model.sources.first { $0.id != first?.id }?.id)
    }

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }

    private var contextIsCurrent: Bool {
        guard let input = load.input else { return false }
        return (try? model.validateSharedDocumentsSnapshot(input)) != nil
    }

    var body: some View {
        NavigationStack {
            List {
                Section {
                    sourcePicker(.first, selection: $firstID)
                    sourcePicker(.second, selection: $secondID)
                    Button(tr("בדיקת מסמכים משותפים", "Find shared documents")) { beginRead() }
                        .disabled(firstID == nil || secondID == nil || load.isLoading || isOpening
                                  || model.isLoading || model.isSaving)
                        .accessibilityIdentifier("pinkha-shared-documents-read")
                    if load.isLoading || isOpening {
                        ProgressView(isOpening
                            ? tr("בודק את הקישור לפני הפתיחה", "Checking the link before opening")
                            : tr("קורא את הקשרים המקוריים", "Reading original links"))
                        Button(tr("ביטול הקריאה", "Cancel read")) { retire() }
                            .accessibilityIdentifier("pinkha-shared-documents-cancel")
                    }
                    AnytypeText(tr(
                        "יוצגו מסמכים שמופיעים בשתי תוצאות הקשרים. הקריאות נפרדות; הכיסוי והמגבלות של כל מקור נשמרים.",
                        "Shows documents appearing in both returned link sets. The reads are separate; each source keeps its own coverage and limitations."),
                        style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                }
                if let error = load.error { errorRow(error) }
                if load.input != nil && !contextIsCurrent {
                    AnytypeText(tr("סביבת הקריאה השתנתה. טען מחדש כדי להמשיך.",
                                   "The reading context changed. Read again to continue."), style: .bodyRegular)
                        .foregroundStyle(Color.Text.secondary)
                }
                if contextIsCurrent, let input = load.input {
                    ForEach(PinkhaResearchSharedDocuments.Side.allCases) { side in
                        sourceStatus(side, input: input)
                    }
                    if let review = load.review {
                        if review.matches.isEmpty {
                            AnytypeText(tr("לא נמצאה חפיפה בתוצאות שהתקבלו. אין בכך הוכחה שאין קשרים נוספים.",
                                           "No overlap was found in the returned results. Additional links may still exist."),
                                        style: .bodyRegular)
                                .foregroundStyle(Color.Text.secondary)
                                .accessibilityIdentifier("pinkha-shared-documents-empty")
                        }
                        ForEach(review.matches) { match in
                            Section {
                                ForEach(PinkhaResearchSharedDocuments.Side.allCases) { side in
                                    ForEach(Array(match.records(for: side).enumerated()), id: \.offset) { index, record in
                                        Button { open(record, side: side, review: review) } label: {
                                            VStack(alignment: .leading, spacing: 4) {
                                                AnytypeText(sideTitle(side), style: .caption1Regular)
                                                    .foregroundStyle(Color.Text.secondary)
                                                AnytypeText(record.title, style: .bodyRegular)
                                                AnytypeText(record.kind == .note
                                                    ? tr("הערה", "Note") : tr("מסמך", "Document"), style: .caption1Regular)
                                                if record.blockID?.isEmpty == false {
                                                    AnytypeText(tr("פתיחת הקטע המקושר", "Open the linked passage"),
                                                                style: .caption1Regular)
                                                }
                                                if let snippet = record.snippet, !snippet.isEmpty {
                                                    AnytypeText(snippet, style: .caption1Regular).lineLimit(3)
                                                        .foregroundStyle(Color.Text.secondary)
                                                }
                                            }
                                            .foregroundStyle(Color.Text.primary)
                                            .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
                                        }
                                        .disabled(isOpening || load.isLoading)
                                        .accessibilityIdentifier("pinkha-shared-document-\(match.id)-\(side.rawValue)-\(index)")
                                    }
                                }
                            } header: {
                                AnytypeText(match.first.first?.title ?? "", style: .caption1Regular)
                            }
                        }
                    } else if !load.isLoading {
                        AnytypeText(tr("יש להשלים את הקריאה של שני המקורות כדי להציג מסמכים משותפים.",
                                       "Both source reads must complete before shared documents can be shown."),
                                    style: .bodyRegular)
                            .foregroundStyle(Color.Text.secondary)
                    }
                }
            }
            .listStyle(.insetGrouped)
            .navigationTitle(tr("מסמכים לשני מקורות", "Documents for two sources"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(tr("סיום", "Done")) { retire(); dismiss() }
                }
            }
            .onChange(of: firstID) { _, _ in retire() }
            .onChange(of: secondID) { _, _ in retire() }
            .onChange(of: model.sourceSnapshotID) { _, _ in
                retire()
                if !model.sources.contains(where: { $0.id == firstID }) { firstID = nil }
                if !model.sources.contains(where: { $0.id == secondID }) { secondID = nil }
            }
            .onChange(of: model.isSaving) { _, saving in if saving { retire() } }
            .onReceive(NotificationCenter.default.publisher(for: .torahInspectorRelatedDocumentsAccessDidChange)) {
                guard let sender = $0.object as? TorahInspectorRepository,
                      sender === model.inspectorRepository else { return }
                retire(error: TorahRelatedDocumentsAccessError.invalidated)
            }
            .onDisappear { retire() }
            .accessibilityIdentifier("pinkha-shared-documents")
        }
    }

    private func sourcePicker(_ side: PinkhaResearchSharedDocuments.Side,
                              selection: Binding<UUID?>) -> some View {
        Picker(sideTitle(side), selection: selection) {
            Text(tr("בחירת מקור", "Choose a source")).tag(UUID?.none)
            ForEach(model.sources) { source in
                let choice = PinkhaSourceComparisonChoice(source: source, locale: locale)
                Text(choice.referenceTitle + " · " + choice.providerID
                     + (choice.versionTitle.map { " · " + $0 } ?? ""))
                    .tag(Optional(source.id))
            }
        }
        .disabled(load.isLoading || isOpening)
        .accessibilityIdentifier("pinkha-shared-documents-source-\(side.rawValue)")
    }

    @ViewBuilder
    private func sourceStatus(_ side: PinkhaResearchSharedDocuments.Side,
                              input: PinkhaResearchSharedDocuments.Input) -> some View {
        Section {
            let source = input.source(for: side)
            AnytypeText(source.title(prefersHebrew: he), style: .bodyRegular)
            if load.isLoading(side) { ProgressView() }
            if let error = load.failure(for: side) {
                errorRow(error)
                if load.canRetry(side) {
                    Button(tr("ניסיון חוזר למקור זה", "Retry this source")) { retry(side) }
                        .disabled(isOpening || model.isLoading || model.isSaving)
                        .accessibilityIdentifier("pinkha-shared-documents-retry-\(side.rawValue)")
                    AnytypeText(tr(
                        "הניסיון החוזר קורא מקור זה בלבד. תוצאה מוצלחת של המקור האחר נשמרת מהקריאה הקודמת; פתיחת מסמך בודקת שוב את שני המקורות.",
                        "Retry reads only this source. Any successful result for the other source is kept from its earlier read; opening a document checks both sources again."),
                        style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                }
            }
            if let snapshot = load.snapshot(for: side) {
                AnytypeText(coverageText(snapshot.coverage), style: .caption1Regular)
                    .foregroundStyle(Color.Text.secondary)
                ForEach(Array(snapshot.limitations.enumerated()), id: \.offset) { _, limitation in
                    AnytypeText(limitationText(limitation), style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                }
            }
        } header: {
            AnytypeText(sideTitle(side), style: .caption1Regular)
        }
    }

    private func beginRead() {
        retire()
        guard let firstID, let secondID else { return }
        do {
            let input = try model.sharedDocumentsInput(firstID: firstID, secondID: secondID)
            let request = load.begin(input)
            let operation = generation
            task = Task { @MainActor in
                defer { if generation == operation { task = nil } }
                for side in PinkhaResearchSharedDocuments.Side.allCases {
                    do {
                        let snapshot = try await model.sharedDocumentsSnapshot(input, side: side)
                        try Task.checkCancellation()
                        guard generation == operation, load.isCurrent(request) else { return }
                        try model.validateSharedDocumentsSnapshot(input)
                        _ = try load.complete(snapshot, side: side, for: request)
                    } catch is CancellationError {
                        if generation == operation { _ = load.cancel(request) }
                        return
                    } catch {
                        guard generation == operation else { return }
                        if error is TorahRelatedDocumentsAccessError {
                            load.discard(error: error)
                            return
                        }
                        do {
                            // An ordinary failure cannot authorize keeping the
                            // other side. Re-admit the real native read first.
                            try await model.validateSharedDocumentsRead(input)
                            guard generation == operation else { return }
                            _ = load.fail(error, side: side, for: request)
                        } catch {
                            if generation == operation { load.discard(error: error) }
                            return
                        }
                    }
                }
            }
        } catch { load.discard(error: error) }
    }

    private func retry(_ side: PinkhaResearchSharedDocuments.Side) {
        guard contextIsCurrent, !isOpening, !load.isLoading, let input = load.input,
              let request = load.beginRetry(side, input: input) else { return }
        task?.cancel()
        let operation = UUID()
        generation = operation
        task = Task { @MainActor in
            defer { if generation == operation { task = nil } }
            do {
                // The original method freshly authorizes this read and checks
                // both complete captures around the unchanged provider call.
                let snapshot = try await model.sharedDocumentsSnapshot(input, side: side)
                try Task.checkCancellation()
                guard generation == operation, load.isCurrent(request) else { return }
                try model.validateSharedDocumentsSnapshot(input)
                _ = try load.complete(snapshot, for: request)
            } catch is CancellationError {
                if generation == operation { _ = load.cancel(request) }
            } catch {
                guard generation == operation, load.isCurrent(request) else { return }
                if error is TorahRelatedDocumentsAccessError {
                    load.discard(error: error)
                    return
                }
                do {
                    // A retry failure cannot authorize retaining the other
                    // result. Re-admit the original complete pair first.
                    try await model.validateSharedDocumentsRead(input)
                    try Task.checkCancellation()
                    guard generation == operation, load.isCurrent(request) else { return }
                    _ = load.fail(error, for: request)
                } catch {
                    if generation == operation { load.discard(error: error) }
                }
            }
        }
    }

    private func open(_ record: TorahRelatedDocument, side: PinkhaResearchSharedDocuments.Side,
                      review: PinkhaResearchSharedDocuments) {
        guard contextIsCurrent, !isOpening, !load.isLoading, load.review?.input == review.input else { return }
        task?.cancel()
        let operation = UUID()
        generation = operation
        isOpening = true
        task = Task { @MainActor in
            defer {
                if generation == operation { task = nil; isOpening = false }
            }
            do {
                _ = try review.validatedTarget(record, side: side)
                let target = try await model.sharedDocumentForOpening(record, side: side, input: review.input)
                try Task.checkCancellation()
                guard generation == operation, load.review?.input == review.input else { return }
                try model.validateSharedDocumentsSnapshot(review.input)
                // The existing Coordinator dismisses its real presentation and
                // re-authorizes the original object/block route in its completion.
                model.openDocument(target)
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
        load.discard(error: error)
    }

    private func sideTitle(_ side: PinkhaResearchSharedDocuments.Side) -> String {
        side == .first ? tr("מקור ראשון", "First source") : tr("מקור שני", "Second source")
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
        if let failure = error as? PinkhaResearchSharedDocuments.Failure {
            message = switch failure {
            case .chooseDifferentSources:
                tr("יש לבחור שני מקורות קנוניים שונים.", "Choose two different canonical sources.")
            case .changedSource:
                tr("המקורות שנבחרו השתנו. טען את הלוח מחדש.", "The selected captures changed. Reload the board.")
            case .invalidReturnedRecord:
                tr("לא ניתן לאמת את תוצאת הקשרים.", "The returned link records could not be verified.")
            case .changedRelationship:
                tr("הקישור השתנה או אינו מופיע עוד בשתי התוצאות. קרא את הקשרים מחדש.",
                   "The link changed or no longer appears in both results. Read the links again.")
            }
        } else if error is TorahRelatedDocumentsAccessError {
            message = tr("הגישה לקשרים השתנתה. פתח את כלי הלימוד מחדש.",
                         "Access to these links changed. Reopen the study tools.")
        } else {
            message = PinkhaResearchErrorText.message(error, hebrew: he)
        }
        return AnytypeText(message, style: .bodyRegular)
            .foregroundStyle(Color.Text.secondary)
            .accessibilityIdentifier("pinkha-shared-documents-error")
    }
}
