import SwiftUI
import Observation
import PinkhaKit
import TorahInspectorCore

/// Original document associations, reviewed on explicit Read and re-read before
/// Copy. This sheet does not fetch provider text or persist a format preference.
@MainActor
struct PinkhaResearchCitationReviewView: View {
    @State var model: PinkhaResearchWorkspaceModel
    @State private var comparison: PinkhaResearchCitationComparisonSession

    init(model: PinkhaResearchWorkspaceModel) {
        _model = State(initialValue: model)
        _comparison = State(initialValue: PinkhaResearchCitationComparisonSession(model: model))
    }
    @Environment(\.locale) private var locale
    @Environment(\.dismiss) private var dismiss
    @State private var style = TorahReferenceFormatStyle.localized
    @State private var state = PinkhaResearchCitationReview.Presentation()
    @State private var task: Task<Void, Never>?
    @State private var generation = UUID()
    @State private var selectionReviewID: UUID?
    @State private var selectedRowIDs: Set<Int> = []

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }
    private var currentScope: PinkhaResearchCitationReview.Scope? { try? model.citationReviewScope() }
    private var isBusy: Bool {
        state.isLoading || state.isCopying || comparison.blocksParent || !comparison.isParentVisible
    }

    var body: some View {
        let scope = currentScope
        let childID = comparison.retainedChildID
        NavigationStack {
            List {
                Section {
                    AnytypeText(tr(
                        "מראי המקום המקושרים למסמך הנוכחי, לפי הרשומות המקוריות שהוחזרו. הסדר והמופעים החוזרים נשמרים.",
                        "References linked to this document, from the returned original records. Order and repeated occurrences are preserved."),
                        style: .bodyRegular)
                    AnytypeText(tr(
                        "הפורמט משפיע על התצוגה וההעתקה בסקירה זו בלבד. ההעתקה קוראת שוב את הרשומות לפני השימוש בהן.",
                        "The format applies to this review and its copied text only. Copy reads the records again before using them."),
                        style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                    Picker(tr("פורמט", "Format"), selection: $style) {
                        ForEach(TorahReferenceFormatStyle.allCases, id: \.self) { value in
                            Text(styleTitle(value)).tag(value)
                        }
                    }
                    .disabled(isBusy)
                    .accessibilityIdentifier("pinkha-citation-format")
                    Button(state.review == nil
                        ? tr("קריאת מראי המקום במסמך", "Read document references")
                        : tr("קריאה מחדש", "Read again")) { read() }
                        .disabled(scope == nil || isBusy)
                        .accessibilityIdentifier("pinkha-citation-read")
                    if state.isLoading || state.isCopying {
                        ProgressView(state.isCopying
                            ? tr("מאמת את הרשומות לפני ההעתקה", "Checking records before copying")
                            : tr("קורא את מראי המקום", "Reading references"))
                        Button(tr("ביטול", "Cancel")) { retire() }
                            .accessibilityIdentifier("pinkha-citation-cancel")
                    }
                }
                if let error = state.error { errorRow(error) }
                if let error = comparison.error { errorRow(error) }
                if comparison.isChecking || comparison.isReturning {
                    ProgressView(tr("מאמת את הרשומות המלאות להשוואה או לחזרה",
                                    "Checking the complete records for comparison or return"))
                    Button(tr("ביטול", "Cancel")) { retire() }
                        .accessibilityIdentifier("pinkha-citation-comparison-cancel")
                }
                if scope == nil {
                    AnytypeText(tr("סביבת הקריאה אינה זמינה. טען את הלוח מחדש או פתח אותו שוב.",
                                   "The reading context is unavailable. Reload or reopen the study workspace."),
                                style: .bodyRegular)
                        .foregroundStyle(Color.Text.secondary)
                }
                if let review = state.review, review.input.scope == scope {
                    Section {
                        AnytypeText(tr("מראי מקום שהוחזרו: ", "Returned references: ")
                            + "\(review.rows.count)", style: .bodyRegular)
                        if review.otherKindCount > 0 {
                            AnytypeText(tr("קשרים מסוגים אחרים אינם נכללים בסקירה: ",
                                           "Other kinds of links excluded from this review: ")
                                + "\(review.otherKindCount)", style: .caption1Regular)
                                .foregroundStyle(Color.Text.secondary)
                        }
                        if review.rows.isEmpty {
                            AnytypeText(tr("לא הוחזרו מראי מקום למסמך זה.",
                                           "No references were returned for this document."), style: .bodyRegular)
                        } else {
                            Button(tr("העתקת כל מראי המקום המוצגים", "Copy all displayed references"),
                                   systemImage: "doc.on.doc") {
                                copy(.all, reviewID: review.id)
                            }
                            .disabled(isBusy)
                            .accessibilityIdentifier("pinkha-citation-copy-all")
                            AnytypeText(tr("נבחרו להעתקה: ", "Selected for copying: ")
                                + "\(selectedIDs(in: review).count)", style: .caption1Regular)
                                .accessibilityIdentifier("pinkha-citation-selected-count")
                            HStack {
                                Button(tr("בחירת הכול", "Select all")) { selectAll(in: review) }
                                    .disabled(isBusy || selectedIDs(in: review).count == review.rows.count)
                                    .accessibilityIdentifier("pinkha-citation-select-all")
                                Spacer()
                                Button(tr("ניקוי הבחירה", "Clear selection")) {
                                    clearSelection(reviewID: review.id)
                                }
                                .disabled(isBusy || selectedIDs(in: review).isEmpty)
                                .accessibilityIdentifier("pinkha-citation-clear-selection")
                            }
                            .buttonStyle(.borderless)
                            Button(tr("העתקת מראי המקום שנבחרו", "Copy selected references"),
                                   systemImage: "doc.on.doc") {
                                copy(.rows(selectedIDs(in: review).sorted()), reviewID: review.id)
                            }
                            .disabled(isBusy || selectedIDs(in: review).isEmpty)
                            .accessibilityIdentifier("pinkha-citation-copy-selected")
                            let compareAction = comparison.renderedAction(review: review,
                                selectedRowIDs: selectedIDs(in: review).sorted(), locale: locale, style: style,
                                current: { currentComparisonContext() },
                                prepareParent: { discardForComparison() })
                            Button(tr("השוואת שני מראי המקום שנבחרו", "Compare the two selected references"),
                                   systemImage: "rectangle.split.2x1") {
                                compareAction?.invoke()
                            }
                            .disabled(isBusy || compareAction == nil)
                            .accessibilityIdentifier("pinkha-citation-compare-selected")
                            AnytypeText(tr("בחר שני מופעים. ההשוואה והחזרה מאמתות מחדש את רשומות המסמך; הפתיחה בקורא נשארת דרך ההשוואה המקורית.",
                                           "Select two occurrences. Comparison and return recheck the document records; reader opening uses the original comparison."),
                                        style: .caption1Regular)
                                .foregroundStyle(Color.Text.secondary)
                        }
                        if let count = state.copiedCount {
                            AnytypeText(tr("נשלחו ללוח ההעתקה: ", "Sent to clipboard: ") + "\(count)",
                                        style: .caption1Regular)
                                .accessibilityIdentifier("pinkha-citation-copied")
                        }
                    }
                    ForEach(review.rows) { row in
                        Section {
                            Toggle(isOn: Binding(
                                get: { selectedIDs(in: review).contains(row.id) },
                                set: { setSelected($0, rowID: row.id, reviewID: review.id) }
                            )) {
                                Text(tr("בחירה להעתקה", "Select for copying"))
                            }
                            .disabled(isBusy)
                            .accessibilityLabel(tr("בחירת מראה מקום: ", "Select reference: ") + row.label)
                            .accessibilityIdentifier("pinkha-citation-select-\(row.id)")
                            AnytypeText(row.label, style: .bodyRegular)
                            AnytypeText(row.record.item.providerID + " · " + row.record.item.canonicalKey,
                                        style: .caption1Regular)
                                .foregroundStyle(Color.Text.secondary)
                            AnytypeText(locationTitle(row), style: .caption1Regular)
                                .foregroundStyle(Color.Text.secondary)
                            DisclosureGroup(tr("נתוני המקור שנשמרו", "Retained source details")) {
                                AnytypeText(row.record.item.externalID, style: .caption1Regular)
                                AnytypeText(row.record.item.role == .sourceQuote
                                    ? tr("ציטוט מקור", "Source quotation") : tr("מקור בהקשר", "Context reference"),
                                    style: .caption1Regular)
                                if let raw = row.record.item.rawInput, !raw.isEmpty {
                                    AnytypeText(raw, style: .caption1Regular)
                                }
                                if let payload = row.record.item.providerPayload, !payload.isEmpty {
                                    AnytypeText(payload, style: .caption1Regular)
                                }
                                let metadata = row.record.item.customMetadata ?? [:]
                                ForEach(metadata.keys.sorted(), id: \.self) { key in
                                    AnytypeText(key + ": " + (metadata[key] ?? ""), style: .caption1Regular)
                                }
                            }
                            Button(tr("העתקת מראה מקום זה", "Copy this reference"), systemImage: "doc.on.doc") {
                                copy(.row(row.id), reviewID: review.id)
                            }
                            .disabled(isBusy)
                            .accessibilityIdentifier("pinkha-citation-copy-\(row.id)")
                        }
                    }
                }
            }
            .listStyle(.insetGrouped)
            .navigationTitle(tr("מראי מקום במסמך", "Document references"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(tr("סיום", "Done")) { retire(); dismiss() }
                }
            }
            .onChange(of: state.review?.id) { _, id in
                if selectionReviewID != id {
                    selectionReviewID = nil
                    selectedRowIDs = []
                }
            }
            .sheet(item: Binding(
                get: { comparison.sheet },
                set: { if $0 == nil, let childID { comparison.hide(childID) } }
            ), onDismiss: {
                if let childID { comparison.childDidDismiss(childID) }
            }) { sheet in
                PinkhaCitationSelectedComparisonView(sheet: sheet, session: comparison,
                                                     repository: model.inspectorRepository)
            }
            .onChange(of: comparison.restoration?.id) { _, id in
                guard let id else { return }
                comparison.applyRestoration(id) { restored in
                    generation = UUID()
                    task?.cancel(); task = nil
                    state = restored.presentation
                    selectionReviewID = state.review?.id
                    selectedRowIDs = Set(restored.selectedRowIDs)
                }
            }
            .onChange(of: style) { _, _ in reformat() }
            .onChange(of: Data(locale.identifier.utf8)) { _, _ in reformat() }
            .onChange(of: model.sourceSnapshotID) { _, _ in retire() }
            .onChange(of: model.isLoading) { _, value in if value { retire() } }
            .onChange(of: model.isSaving) { _, value in if value { retire() } }
            .onReceive(NotificationCenter.default.publisher(for: .torahInspectorRelatedDocumentsAccessDidChange)) {
                guard let sender = $0.object as? TorahInspectorRepository,
                      sender === model.inspectorRepository else { return }
                retire(error: TorahRelatedDocumentsAccessError.invalidated)
            }
            .onAppear { comparison.parentDidAppear() }
            .onDisappear {
                comparison.parentDidDisappear()
                if !comparison.blocksParent { retire() }
            }
            .accessibilityIdentifier("pinkha-citation-review")
        }
    }

    private func selectedIDs(in review: PinkhaResearchCitationReview.Review) -> Set<Int> {
        guard state.review?.id == review.id, selectionReviewID == review.id else { return [] }
        return selectedRowIDs
    }

    private func setSelected(_ selected: Bool, rowID: Int, reviewID: UUID) {
        guard !isBusy, let review = state.review, review.id == reviewID,
              review.rows.contains(where: { $0.id == rowID }) else { return }
        if selectionReviewID != reviewID {
            selectionReviewID = reviewID
            selectedRowIDs = []
        }
        if selected { selectedRowIDs.insert(rowID) }
        else { selectedRowIDs.remove(rowID) }
    }

    private func selectAll(in review: PinkhaResearchCitationReview.Review) {
        guard !isBusy, state.review?.id == review.id else { return }
        selectionReviewID = review.id
        selectedRowIDs = Set(review.rows.map(\.id))
    }

    private func clearSelection(reviewID: UUID) {
        guard !isBusy, state.review?.id == reviewID else { return }
        selectionReviewID = nil
        selectedRowIDs = []
    }

    private func read() {
        guard comparison.isParentVisible, !comparison.blocksParent else { return }
        retire()
        do {
            let request = state.beginRead(scope: try model.citationReviewScope(), locale: locale, style: style)
            let operation = UUID()
            generation = operation
            task = Task { @MainActor in
                defer { if generation == operation { task = nil } }
                do {
                    let input = try await model.citationReviewInput(request.scope)
                    try Task.checkCancellation()
                    guard generation == operation else { return }
                    _ = try state.completeRead(input.records, for: request, currentScope: model.citationReviewScope())
                } catch {
                    guard generation == operation else { return }
                    if error is CancellationError { state.discard() }
                    else { _ = state.failRead(error, for: request) }
                }
            }
        } catch { retire(error: error) }
    }

    private func reformat() {
        if isBusy { retire(); return }
        guard state.review != nil else { return }
        do {
            try state.reformat(style: style, locale: locale, currentScope: model.citationReviewScope())
        } catch { retire(error: error) }
    }

    private func copy(_ target: PinkhaResearchCitationReview.Target, reviewID: UUID) {
        guard !isBusy else { return }
        do {
            let request = try state.beginCopy(target, reviewID: reviewID,
                currentScope: model.citationReviewScope(), locale: locale, style: style)
            let operation = UUID()
            generation = operation
            task = Task { @MainActor in
                defer { if generation == operation { task = nil } }
                do {
                    let current = try await model.citationReviewInput(request.scope)
                    try Task.checkCancellation()
                    guard generation == operation else { return }
                    let text = try state.copyText(for: request, current: current, locale: locale, style: style)
                    // No await occurs between the full current witness, the
                    // final real native-owner check and the original helper.
                    try model.copyCitationText(text, scope: request.scope)
                    _ = state.completeCopy(request)
                } catch {
                    guard generation == operation else { return }
                    if error is CancellationError { state.discard() }
                    else { _ = state.failCopy(error, for: request) }
                }
            }
        } catch { retire(error: error) }
    }

    private func retire(error: Error? = nil) {
        comparison.invalidate()
        generation = UUID()
        task?.cancel(); task = nil
        state.discard(error: error)
    }

    private func currentComparisonContext() -> PinkhaResearchCitationComparisonSession.Context? {
        guard let review = state.review else { return nil }
        // Only original read/copy activity belongs here. The comparison's own
        // admitted check is already fenced by its operation generation.
        return .init(review: review, selectedRowIDs: selectedIDs(in: review).sorted(),
                     locale: locale, style: style,
                     isBusy: state.isLoading || state.isCopying)
    }

    private func discardForComparison() {
        generation = UUID()
        task?.cancel(); task = nil
        state.discard()
        selectionReviewID = nil
        selectedRowIDs = []
    }

    private func styleTitle(_ value: TorahReferenceFormatStyle) -> String {
        switch value {
        case .localized: tr("לפי שפת הממשק", "Interface language")
        case .canonical: tr("זהות קנונית", "Canonical reference")
        case .qualified: tr("תווית מקור מורחבת", "Qualified source label")
        }
    }

    private func locationTitle(_ row: PinkhaResearchCitationReview.Row) -> String {
        switch row.location {
        case .document: tr("קשר ברמת המסמך", "Document link")
        case .block: tr("קשר לבלוק: ", "Block link: ") + (row.record.blockId ?? "")
        case .semantic: tr("קשר לעוגן טקסט סמנטי", "Semantic text anchor link")
        case .invalidSemantic:
            tr("נתוני העוגן שנשמרו אינם תקינים; מראה המקום נשמר כמות שהוא.",
               "The retained anchor data is invalid; the reference is shown unchanged.")
        }
    }

    private func errorRow(_ error: Error) -> some View {
        let message: String
        if let failure = error as? PinkhaResearchCitationReview.Failure {
            message = switch failure {
            case .changed:
                tr("מראי המקום או סביבת הקריאה השתנו. קרא מחדש לפני ההעתקה.",
                   "The references or reading context changed. Read again before copying.")
            case .invalidScope, .foreignRecord, .unavailable:
                tr("לא ניתן לאמת את הרשומות למסמך הנוכחי. פתח את הסקירה מחדש.",
                   "The records cannot be verified for this document. Reopen the review.")
            case .emptyLabel:
                tr("חסרה תווית באחד ממראי המקום שנבחרו. לא בוצעה העתקה.",
                   "A selected reference has no label. Nothing was copied.")
            }
        } else if let failure = error as? PinkhaDocumentReferenceComparison.Failure {
            message = switch failure {
            case .chooseTwo:
                tr("בחר בדיוק שני מופעים להשוואה.", "Select exactly two occurrences to compare.")
            case .invalidReference:
                tr("אחד המופעים אינו ניתן לפתיחה בהשוואה המקורית.", "One occurrence cannot be opened by the original comparison.")
            case .changed, .unavailable:
                tr("הסקירה או סביבת הקריאה השתנו. קרא שוב לפני ההשוואה.",
                   "The review or reading context changed. Read again before comparing.")
            }
        } else if error is TorahRelatedDocumentsAccessError {
            message = tr("הגישה השתנתה. פתח את כלי הלימוד מחדש.",
                         "Access changed. Reopen the study tools.")
        } else {
            message = PinkhaResearchErrorText.message(error, hebrew: he)
        }
        return AnytypeText(message, style: .bodyRegular)
            .foregroundStyle(Color.Text.secondary)
            .accessibilityIdentifier("pinkha-citation-error")
    }
}


/// The real CitationReview consumer owns this continuation. The production
/// initializer uses only the original Workspace scope/read/open methods; the
/// per-instance initializer lets fixtures exercise this same state machine.
@Observable @MainActor
final class PinkhaResearchCitationComparisonSession {
    typealias Citation = PinkhaResearchCitationReview
    typealias Comparison = PinkhaDocumentReferenceComparison

    struct Context {
        let review: Citation.Review
        let selectedRowIDs: [Int]
        let locale: Locale
        let style: TorahReferenceFormatStyle
        let isBusy: Bool
    }

    @MainActor
    struct RenderedAction {
        fileprivate weak var owner: PinkhaResearchCitationComparisonSession?
        fileprivate let visit: UUID
        fileprivate let selection: Citation.ComparisonSelection
        fileprivate let current: @MainActor () -> Context?
        fileprivate let prepareParent: @MainActor () -> Void

        /// This exact callback is captured by the production Button.
        func invoke() { owner?.begin(self) }
    }

    struct Sheet: Identifiable {
        let id: UUID
        let pair: Comparison.Pair
    }

    struct Restoration: Identifiable {
        let id = UUID()
        let presentation: Citation.Presentation
        let selectedRowIDs: [Int]
        let scope: Citation.Scope
    }

    private(set) var sheet: Sheet?
    private(set) var retainedChildID: UUID?
    private(set) var isParentVisible = false
    private(set) var isChecking = false
    private(set) var isReturning = false
    private(set) var restoration: Restoration?
    private(set) var error: Error?
    var blocksParent: Bool {
        isChecking || isReturning || retainedChildID != nil || restoration != nil
    }

    private let currentScope: @MainActor () throws -> Citation.Scope
    private let readInput: @MainActor (Citation.Scope) async throws -> Citation.Input
    private let openReader: @MainActor (TorahInspectorSelection, Citation.Scope) throws -> Void
    private var visit = UUID()
    private var operation = UUID()
    private var task: Task<Void, Never>?
    // Read-only handle to the actual owned task, also used by finite fixtures.
    var pendingRead: Task<Void, Never>? { task }
    private var expected: Citation.ComparisonSelection?
    private var comparison: Comparison.Presentation?
    private var readerRequest: Comparison.OpenRequest?
    private var observedDismissal = false

    convenience init(model: PinkhaResearchWorkspaceModel) {
        self.init(currentScope: { try model.citationReviewScope() },
                  readInput: { try await model.documentReferenceComparisonInput($0) },
                  openReader: { try model.openDocumentReferenceComparison($0, scope: $1) })
    }

    init(currentScope: @escaping @MainActor () throws -> Citation.Scope,
         readInput: @escaping @MainActor (Citation.Scope) async throws -> Citation.Input,
         openReader: @escaping @MainActor (TorahInspectorSelection, Citation.Scope) throws -> Void) {
        self.currentScope = currentScope
        self.readInput = readInput
        self.openReader = openReader
    }

    func renderedAction(review: Citation.Review, selectedRowIDs: [Int], locale: Locale,
                        style: TorahReferenceFormatStyle,
                        current: @escaping @MainActor () -> Context?,
                        prepareParent: @escaping @MainActor () -> Void) -> RenderedAction? {
        guard isParentVisible, !blocksParent,
              let scope = try? currentScope(),
              let selection = try? Citation.ComparisonSelection(review: review,
                selectedRowIDs: selectedRowIDs, reviewID: review.id, currentScope: scope,
                locale: locale, style: style) else { return nil }
        return RenderedAction(owner: self, visit: visit, selection: selection,
                              current: current, prepareParent: prepareParent)
    }

    private func begin(_ action: RenderedAction) {
        guard !Task.isCancelled, action.owner === self, action.visit == visit,
              isParentVisible, !blocksParent else { return }
        do {
            try validate(action)
            // Consume the rendered visit before the first suspension. A second
            // invocation of this very same captured action cannot be admitted.
            visit = UUID()
            let id = UUID()
            operation = id
            expected = action.selection
            error = nil
            isChecking = true
            task = Task { @MainActor [weak self] in
                guard let self else { return }
                defer { if operation == id { task = nil; isChecking = false } }
                do {
                    let current = try await readInput(action.selection.scope)
                    try Task.checkCancellation()
                    guard operation == id, isParentVisible, retainedChildID == nil else { return }
                    try validate(action)
                    let prepared = try action.selection.comparisonPresentation(
                        current: current, currentScope: currentScope())
                    guard let pair = prepared.pair else { throw Citation.Failure.changed }
                    action.prepareParent()
                    guard operation == id, isParentVisible, retainedChildID == nil else { return }
                    comparison = prepared
                    observedDismissal = false
                    readerRequest = nil
                    retainedChildID = prepared.id
                    sheet = Sheet(id: prepared.id, pair: pair)
                } catch {
                    guard operation == id else { return }
                    expected = nil
                    comparison = nil
                    if !(error is CancellationError) { self.error = error }
                }
            }
        } catch { self.error = error }
    }

    private func validate(_ action: RenderedAction) throws {
        guard let context = action.current(), !context.isBusy else { throw Citation.Failure.changed }
        try action.selection.validateRenderedReview(context.review,
            selectedRowIDs: context.selectedRowIDs, currentScope: currentScope(),
            locale: context.locale, style: context.style)
    }

    func parentDidAppear() {
        isParentVisible = true
        visit = UUID()
        finishIfReady()
    }

    func parentDidDisappear() {
        isParentVisible = false
        visit = UUID()
        if retainedChildID == nil { invalidate(); return }
        // A child covering the parent is not proof that the parent returned.
        // Any in-progress return read loses its generation; a later real
        // onAppear must start a fresh read rather than accept that completion.
        if isReturning {
            cancelRead()
            isReturning = false
        }
    }

    func hide(_ childID: UUID) {
        guard retainedChildID == childID, sheet?.id == childID else { return }
        sheet = nil
        comparison?.hide(childID)
    }

    func requestReader(_ selection: TorahInspectorSelection, childID: UUID, pairID: UUID) {
        guard !Task.isCancelled, retainedChildID == childID, sheet?.id == childID,
              comparison?.pair?.id == pairID, !observedDismissal else { return }
        do {
            readerRequest = try comparison?.beginReaderOpen(selection, pairID: pairID,
                                                            currentScope: currentScope())
            guard readerRequest != nil else { throw Citation.Failure.changed }
            hide(childID)
        } catch { invalidate(error: error) }
    }

    /// Called only by the actual matching SwiftUI sheet onDismiss. Binding nil,
    /// a stale callback, and a hidden parent cannot by themselves restore/open.
    func childDidDismiss(_ childID: UUID) {
        guard retainedChildID == childID, sheet == nil, !observedDismissal else { return }
        observedDismissal = true
        do {
            if readerRequest != nil {
                guard let request = try comparison?.didDismiss(childID, currentScope: currentScope()) else {
                    throw Citation.Failure.changed
                }
                readerRequest = request
            }
            if expected == nil { consume(); return }
            finishIfReady()
        } catch { invalidate(error: error) }
    }

    private func finishIfReady() {
        guard !Task.isCancelled, isParentVisible, let childID = retainedChildID, sheet == nil,
              observedDismissal, !isReturning, let selection = expected else { return }
        let id = UUID()
        operation = id
        isReturning = true
        task = Task { @MainActor [weak self] in
            guard let self else { return }
            defer { if operation == id { task = nil; isReturning = false } }
            do {
                let scope = try currentScope()
                guard scope == selection.scope else { throw Citation.Failure.changed }
                let current = try await readInput(scope)
                try Task.checkCancellation()
                guard operation == id, isParentVisible, retainedChildID == childID,
                      observedDismissal, sheet == nil else { return }
                try selection.validateCurrent(current, currentScope: currentScope())
                if let request = readerRequest {
                    guard let result = try comparison?.readerSelection(
                        for: request, current: current, currentScope: currentScope()) else {
                        throw Citation.Failure.changed
                    }
                    // Both the original comparison handoff and this consumer
                    // continuation are consumed before a reentrant native call.
                    consume()
                    let consumed = operation
                    do { try openReader(result, scope) }
                    catch { if operation == consumed { self.error = error } }
                } else {
                    let restored = try selection.restoredReview(current: current, currentScope: currentScope())
                    consume()
                    restoration = Restoration(presentation: restored.presentation,
                        selectedRowIDs: restored.selectedRowIDs, scope: scope)
                }
            } catch {
                guard operation == id else { return }
                consume()
                if !(error is CancellationError) { self.error = error }
            }
        }
    }

    /// No retained Copy request is resumed. The View installs this new original
    /// presentation synchronously; consumption precedes its callback.
    func applyRestoration(_ id: UUID, apply: @MainActor (Restoration) -> Void) {
        guard !Task.isCancelled, isParentVisible, let value = restoration, value.id == id else { return }
        do {
            guard try currentScope() == value.scope else { throw Citation.Failure.changed }
            restoration = nil
            visit = UUID()
            apply(value)
        } catch { invalidate(error: error) }
    }

    func invalidate(error: Error? = nil) {
        visit = UUID()
        cancelRead()
        comparison?.retire()
        expected = nil
        readerRequest = nil
        restoration = nil
        sheet = nil
        isChecking = false
        isReturning = false
        self.error = error
        // Do not release a presented child's identity before its real dismiss.
        if observedDismissal || retainedChildID == nil {
            retainedChildID = nil
            comparison = nil
            observedDismissal = false
        }
    }

    private func cancelRead() {
        operation = UUID()
        task?.cancel()
        task = nil
    }

    private func consume() {
        // The completed read task is allowed to return naturally. Do not mark
        // the synchronous original reader callback as Task-cancelled.
        operation = UUID()
        task = nil
        visit = UUID()
        expected = nil
        comparison = nil
        readerRequest = nil
        sheet = nil
        retainedChildID = nil
        observedDismissal = false
        isChecking = false
        isReturning = false
        restoration = nil
    }
}

@MainActor
private struct PinkhaCitationSelectedComparisonView: View {
    let sheet: PinkhaResearchCitationComparisonSession.Sheet
    let session: PinkhaResearchCitationComparisonSession
    let repository: TorahInspectorRepository
    @Environment(\.locale) private var locale

    var body: some View {
        let he = locale.language.languageCode?.identifier == "he"
        // The unchanged renderer owns its original NavigationStack, Close and
        // reader actions. This consumer adds only an explicit return affordance.
        PinkhaSourceComparisonView(sources: sheet.pair.sources, repository: repository,
            openSource: { selection in
                session.requestReader(selection, childID: sheet.id, pairID: sheet.pair.id)
            })
            .id(sheet.pair.id)
            .safeAreaInset(edge: .bottom) {
                Button(he ? "חזרה לסקירת מראי המקום" : "Return to reference review") {
                    session.hide(sheet.id)
                }
                .padding()
                .frame(maxWidth: .infinity)
                .background(Color.Background.primary)
                .accessibilityIdentifier("pinkha-citation-comparison-return")
            }
    }
}
