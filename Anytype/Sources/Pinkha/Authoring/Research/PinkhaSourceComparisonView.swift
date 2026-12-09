import SwiftUI
import Observation
import PinkhaKit
import TorahInspectorCore

/// Uses the same Inspector repository and its request cache as the editor's reader.
struct PinkhaSourceComparisonView: View {
    let sources: [PinkhaCollectedSource]
    let openSource: (TorahInspectorSelection) -> Void
    private let canInsert: () -> Bool
    private let insertExcerpt: (@MainActor @Sendable (PinkhaSourceComparisonInsertion.Request) async throws -> Void)?
    private let passageScope: () -> PinkhaSourceComparisonPassage.Scope?
    private let makePassage: ((PinkhaCollectedSource, TorahTextDocument, TorahTextSegment,
                              PinkhaSourceComparisonPassage.Context) throws -> PinkhaSourceComparisonPassage.Request)?
    private let insertPassage: (@MainActor @Sendable (PinkhaSourceComparisonPassage.Request) async throws -> Void)?
    @Environment(\.locale) private var locale
    @Environment(\.dismiss) private var dismiss
    @State private var leftID: UUID?
    @State private var rightID: UUID?
    @State private var leftPane: PinkhaSourceComparisonPane
    @State private var rightPane: PinkhaSourceComparisonPane
    @State private var leftVisibleSegment: String?
    @State private var rightVisibleSegment: String?
    @State private var synchronizesScroll = false
    @State private var navigationError: Error?
    @State private var leftRetryGeneration = 0
    @State private var rightRetryGeneration = 0
    @State private var choosingPane: ChoosingPane?
    @State private var showsTextDifferences = false
    @State private var differencePresentation = PinkhaSourceComparisonDifferences.Presentation()
    @State private var differenceReview = PinkhaSourceComparisonDifferenceReviewPresentation()
    @State private var showsDifferenceReviewMatches = false
    @State private var showsDifferenceReviewText = true
    @State private var insertion = PinkhaSourceComparisonInsertion()
    @State private var passage = PinkhaSourceComparisonPassage.Presentation()
    @State private var leftPassageGeneration = UUID()
    @State private var rightPassageGeneration = UUID()
    @State private var showsPassageText = true
    @State private var showsFind = false
    @State private var findQuery = ""
    @State private var findGeneration = UUID()
    @State private var findPresentation = PinkhaSourceComparisonFind.Presentation()
    @State private var findTask: Task<Void, Never>?
    @State private var findTaskID: UUID?
    @State private var selectedFindID: String?
    @State private var showsFindMatches = false
    @State private var showsAlignment = false
    @State private var showsAlignmentMatches = false
    @State private var alignmentGeneration = UUID()
    @State private var alignmentPresentation = PinkhaSourceComparisonAlignment.Presentation()
    @State private var alignmentTask: Task<Void, Never>?
    @State private var alignmentTaskID: UUID?
    @State private var selectedAlignmentID: String?

    private typealias Differences = PinkhaSourceComparisonDifferences
    private typealias Find = PinkhaSourceComparisonFind
    private typealias Passage = PinkhaSourceComparisonPassage
    private typealias Alignment = PinkhaSourceComparisonAlignment

    private enum ChoosingPane: String, Identifiable {
        case first, second
        var id: String { rawValue }
    }

    init(sources: [PinkhaCollectedSource], repository: TorahInspectorRepository,
         openSource: @escaping (TorahInspectorSelection) -> Void,
         canInsert: @escaping () -> Bool = { false },
         insertExcerpt: (@MainActor @Sendable (PinkhaSourceComparisonInsertion.Request) async throws -> Void)? = nil,
         passageScope: @escaping () -> PinkhaSourceComparisonPassage.Scope? = { nil },
         makePassage: ((PinkhaCollectedSource, TorahTextDocument, TorahTextSegment,
                        PinkhaSourceComparisonPassage.Context) throws -> PinkhaSourceComparisonPassage.Request)? = nil,
         insertPassage: (@MainActor @Sendable (PinkhaSourceComparisonPassage.Request) async throws -> Void)? = nil) {
        self.sources = sources
        self.openSource = openSource
        self.canInsert = canInsert
        self.insertExcerpt = insertExcerpt
        self.passageScope = passageScope
        self.makePassage = makePassage
        self.insertPassage = insertPassage
        _leftID = State(initialValue: sources.first?.id)
        _rightID = State(initialValue: sources.dropFirst().first?.id)
        _leftPane = State(initialValue: PinkhaSourceComparisonPane(repository: repository))
        _rightPane = State(initialValue: PinkhaSourceComparisonPane(repository: repository))
    }

    private var anyInsertionInFlight: Bool { insertion.isInFlight || passage.isInFlight }
    private var currentPassageScope: Passage.Scope? { passageScope() }

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }
    private var left: PinkhaCollectedSource? { sources.first { $0.id == leftID } }
    private var right: PinkhaCollectedSource? { sources.first { $0.id == rightID } }
    private struct ReadRequestID: Equatable {
        let input: PinkhaSourceComparisonInput?
        let retry: Int
    }

    private var leftRequestID: ReadRequestID {
        .init(input: left.map(PinkhaSourceComparisonInput.init), retry: leftRetryGeneration)
    }

    private var rightRequestID: ReadRequestID {
        .init(input: right.map(PinkhaSourceComparisonInput.init), retry: rightRetryGeneration)
    }
    private var leftDocument: TorahTextDocument? {
        leftPane.matches(left) ? leftPane.document : nil
    }
    private var rightDocument: TorahTextDocument? {
        rightPane.matches(right) ? rightPane.document : nil
    }
    private var alignmentContext: Alignment.Context {
        .init(left: leftRequestID.input, right: rightRequestID.input,
              leftRetry: leftRetryGeneration, rightRetry: rightRetryGeneration,
              generation: alignmentGeneration)
    }

    private var activeAlignment: Alignment? {
        guard !anyInsertionInFlight, !leftPane.isLoading, !rightPane.isLoading,
              leftPane.error == nil, rightPane.error == nil,
              leftDocument != nil, rightDocument != nil else { return nil }
        return alignmentPresentation.result(context: alignmentContext)
    }

    private var activeAlignmentNavigation: Alignment.NavigationSnapshot? {
        guard !anyInsertionInFlight, !leftPane.isLoading, !rightPane.isLoading,
              leftPane.error == nil, rightPane.error == nil,
              leftDocument != nil, rightDocument != nil else { return nil }
        return alignmentPresentation.navigationSnapshot(context: alignmentContext)
    }

    private var differencePair: Differences.Pair? {
        guard let leftInput = leftRequestID.input, let rightInput = rightRequestID.input else { return nil }
        return .init(left: leftInput, right: rightInput,
                     leftRetry: leftRetryGeneration, rightRetry: rightRetryGeneration)
    }

    private var activeDifferences: Differences? {
        guard showsTextDifferences, !leftPane.isLoading, !rightPane.isLoading,
              leftDocument != nil, rightDocument != nil, let pair = differencePair else { return nil }
        return differencePresentation.result(for: pair)
    }

    private var differenceReviewContext: PinkhaSourceComparisonDifferenceReviewPresentation.Context {
        .init(pair: differencePair, left: leftDocument, right: rightDocument,
              isEnabled: showsTextDifferences,
              isLoading: leftPane.isLoading || rightPane.isLoading,
              hasError: leftPane.error != nil || rightPane.error != nil,
              insertionInFlight: anyInsertionInFlight)
    }

    private var activeDifferenceReview: Differences.Review? {
        guard differenceReviewContext.permitsReview, let pair = differencePair,
              let current = differencePresentation.review(for: pair),
              current.comparison.isAvailable, differenceReview.id != nil,
              differenceReview.review?.id == current.id else { return nil }
        return differenceReview.review
    }

    private var findContext: Find.Context {
        .init(left: leftRequestID.input, right: rightRequestID.input,
              leftRetry: leftRetryGeneration, rightRetry: rightRetryGeneration,
              generation: findGeneration, localeIdentifier: locale.identifier)
    }

    private var findLeftDocument: TorahTextDocument? { leftPane.isLoading ? nil : leftDocument }
    private var findRightDocument: TorahTextDocument? { rightPane.isLoading ? nil : rightDocument }
    private var activeFind: Find? {
        showsFind ? findPresentation.result(context: findContext, query: findQuery) : nil
    }

    var body: some View {
        let comparison = activeDifferences
        let alignmentNavigation = activeAlignmentNavigation
        let hasAlignedSegments = alignmentNavigation?.isEmpty == false
        return NavigationStack {
            VStack(spacing: 0) {
                HStack {
                    sourcePicker(source: left, pane: .first, label: tr("מקור ראשון", "First source"))
                    sourcePicker(source: right, pane: .second, label: tr("מקור שני", "Second source"))
                }
                .padding()
                if showsFind { findControls.padding(.horizontal).padding(.bottom, 8) }
                if showsAlignment { alignmentControls.padding(.horizontal).padding(.bottom, 8) }
                if showsTextDifferences {
                    differenceStatus(comparison)
                        .padding(.horizontal).padding(.bottom, 8)
                }
                if passage.request != nil { passageReview.padding(.horizontal).padding(.bottom, 8) }
                if insertion.isInFlight {
                    ProgressView(tr("מוסיף את הקטע שנאסף…", "Adding the collected excerpt…"))
                        .accessibilityIdentifier("pinkha-comparison-inserting")
                        .padding(.horizontal).padding(.bottom, 8)
                }
                if let error = insertion.error {
                    VStack(alignment: .leading, spacing: 6) {
                        Text(comparisonErrorMessage(error))
                        Text(tr("אפשר לסגור ולבדוק את המסמך.", "You can close this view and check the document."))
                            .foregroundStyle(Color.Text.secondary)
                    }
                    .accessibilityIdentifier("pinkha-comparison-insertion-error")
                    .padding()
                }
                if let navigationError {
                    VStack {
                        Text(comparisonErrorMessage(navigationError))
                        Button(tr("סגירה", "Dismiss")) { self.navigationError = nil }
                    }.padding()
                }
                GeometryReader { geometry in
                    if geometry.size.width >= 700 {
                        HStack(spacing: 0) {
                            pane(state: leftPane, source: left, visible: $leftVisibleSegment,
                                 id: "first", differences: comparison, alignment: alignmentNavigation) {
                                leftRetryGeneration += 1
                            }
                            Divider()
                            pane(state: rightPane, source: right, visible: $rightVisibleSegment,
                                 id: "second", differences: comparison, alignment: alignmentNavigation) {
                                rightRetryGeneration += 1
                            }
                        }
                    } else {
                        VStack(spacing: 0) {
                            pane(state: leftPane, source: left, visible: $leftVisibleSegment,
                                 id: "first", differences: comparison, alignment: alignmentNavigation) {
                                leftRetryGeneration += 1
                            }
                            Divider()
                            pane(state: rightPane, source: right, visible: $rightVisibleSegment,
                                 id: "second", differences: comparison, alignment: alignmentNavigation) {
                                rightRetryGeneration += 1
                            }
                        }
                    }
                }
            }
            .background(Color.Background.primary)
            .navigationTitle(tr("השוואת מקורות", "Compare sources"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(tr("סגירה", "Close")) {
                        guard !anyInsertionInFlight else { return }
                        differenceReview.retire()
                        dismiss()
                    }
                    .disabled(anyInsertionInFlight)
                }
                ToolbarItem(placement: .primaryAction) {
                    Toggle(isOn: $showsFind) { Image(systemName: "magnifyingglass") }
                        .toggleStyle(.button)
                        .disabled(anyInsertionInFlight)
                        .accessibilityLabel(tr("חיפוש בקטעים הטעונים", "Find in loaded passages"))
                        .accessibilityIdentifier("pinkha-comparison-find-toggle")
                }
                ToolbarItem(placement: .primaryAction) {
                    Toggle(isOn: $showsAlignment) { Image(systemName: "arrow.left.arrow.right") }
                        .toggleStyle(.button)
                        .disabled(anyInsertionInFlight)
                        .accessibilityLabel(tr("ניווט בקטעים משותפים", "Navigate shared passages"))
                        .accessibilityIdentifier("pinkha-comparison-alignment-toggle")
                }
                ToolbarItem(placement: .primaryAction) {
                    Toggle(isOn: $synchronizesScroll) { Image(systemName: "link") }
                        .toggleStyle(.button)
                        .disabled(!hasAlignedSegments)
                        .accessibilityLabel(tr("גלילה מתואמת", "Synchronized scrolling"))
                }
                ToolbarItem(placement: .primaryAction) {
                    Toggle(isOn: $showsTextDifferences) { Image(systemName: "text.magnifyingglass") }
                        .toggleStyle(.button)
                        .disabled(leftPane.isLoading || rightPane.isLoading
                                  || leftDocument == nil || rightDocument == nil)
                        .accessibilityLabel(tr("סימון הבדלי נוסח", "Mark text differences"))
                        .accessibilityIdentifier("pinkha-comparison-differences")
                }
            }
            // Tasks live outside the adaptive layout so rotation does not refetch.
            .task(id: leftRequestID) { await loadLeft() }
            .task(id: rightRequestID) { await loadRight() }
            .onDisappear {
                retireFind()
                retireAlignment()
                insertion.retire()
                passage.retire()
                differenceReview.retire()
                differencePresentation.invalidate()
                leftPane.invalidate()
                rightPane.invalidate()
            }
            .onChange(of: showsFind) { _, enabled in if !enabled { retireFind() } }
            .onChange(of: findQuery) { _, _ in retireFind() }
            .onChange(of: locale.identifier) { _, value in
                retireFind()
                if let id = differenceReview.id { differenceReview.setLocale(value, presentationID: id) }
            }
            .onChange(of: anyInsertionInFlight) { _, active in
                if active { retireFind(); retireAlignment(); differenceReview.retire() }
                else { refreshAlignment(); refreshDifferenceReview() }
            }
            .onChange(of: showsAlignment) { _, enabled in if enabled { refreshAlignment() } }
            .onChange(of: currentPassageScope) { _, scope in
                // save() retires its own accepted snapshot before the original
                // write. That transient nil cannot stand in for a failed write.
                passage.invalidate(scope: scope)
            }
            .onChange(of: showsTextDifferences) { _, enabled in
                if enabled { refreshDifferences(); refreshDifferenceReview() }
                else { differenceReview.retire() }
            }
            .onChange(of: hasAlignedSegments) { _, aligned in
                if !aligned { synchronizesScroll = false }
            }
            .onChange(of: leftVisibleSegment) { _, id in synchronizeAlignment(from: .first, segmentID: id) }
            .onChange(of: rightVisibleSegment) { _, id in synchronizeAlignment(from: .second, segmentID: id) }
            .sheet(item: $choosingPane) { pane in
                PinkhaSourceComparisonChoiceView(sources: sources,
                    selection: pane == .first ? $leftID : $rightID,
                    title: pane == .first ? tr("מקור ראשון", "First source") : tr("מקור שני", "Second source"))
            }
            .interactiveDismissDisabled(anyInsertionInFlight)
            .accessibilityIdentifier("pinkha-source-comparison")
        }
    }

    @ViewBuilder
    private var passageReview: some View {
        if let request = passage.request {
            VStack(alignment: .leading, spacing: 8) {
                AnytypeText(tr("הקטע שנבחר להוספה", "Passage selected for insertion"), style: .uxTitle2Semibold)
                AnytypeText(
                    (request.context.side == .first ? tr("מקור ראשון", "First source") : tr("מקור שני", "Second source"))
                    + " · " + (he ? request.segment.hebrewRef ?? request.segment.canonicalRef : request.segment.canonicalRef),
                    style: .caption1Regular)
                AnytypeText(he ? request.document.version.versionTitleInHebrew ?? request.document.version.versionTitle
                            : request.document.version.versionTitle, style: .caption1Regular)
                AnytypeText(request.document.providerID, style: .caption1Regular)
                if let license = request.document.version.license, !license.isEmpty {
                    AnytypeText(license, style: .caption1Regular)
                }
                DisclosureGroup(isExpanded: $showsPassageText) {
                    ScrollView {
                        AnytypeText(request.segment.text, style: .uxBodyRegular)
                            .textSelection(.enabled)
                            .fixedSize(horizontal: false, vertical: true)
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .padding(.vertical, 4)
                    }
                    .frame(maxHeight: 180)
                    .environment(\.layoutDirection, request.document.version.direction == "rtl" ? .rightToLeft : .leftToRight)
                    .accessibilityIdentifier("pinkha-comparison-selected-passage-text")
                } label: {
                    AnytypeText(tr("הטקסט המלא של הקטע", "Full passage text"), style: .caption1Regular)
                }
                if passage.isInFlight {
                    ProgressView(tr("מוסיף את הקטע למסמך…", "Adding the passage to the document…"))
                        .accessibilityIdentifier("pinkha-comparison-passage-inserting")
                } else if let error = passage.error {
                    AnytypeText(comparisonErrorMessage(error), style: .bodyRegular)
                    AnytypeText(tr("אפשר לסגור ולבדוק את המסמך לפני ניסיון נוסף.",
                                   "You can close this view and check the document before another attempt."),
                                style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                } else if passage.isReviewing {
                    HStack {
                        Button(tr("הוספת הקטע למסמך", "Insert passage into document"), systemImage: "text.badge.plus") {
                            insertSelectedPassage(request)
                        }
                        .disabled(!insertion.canBegin || !canInsert() || currentPassageScope != request.scope)
                        .accessibilityIdentifier("pinkha-comparison-passage-insert")
                        Button(tr("ביטול הבחירה", "Cancel selection")) { passage.clearReview() }
                            .accessibilityIdentifier("pinkha-comparison-passage-clear")
                    }
                }
            }
            .accessibilityIdentifier("pinkha-comparison-passage-review")
        }
    }

    private func comparisonErrorMessage(_ error: Error) -> String {
        guard let failure = error as? Passage.Failure else {
            return PinkhaResearchErrorText.message(error, hebrew: he)
        }
        switch failure {
        case .changedScope:
            return tr("המסמך או רשימת המקורות השתנו. יש לבחור את הקטע מחדש.", failure.localizedDescription)
        case .changedSource:
            return tr("המקור שנבחר השתנה. יש לבחור את הקטע מחדש.", failure.localizedDescription)
        case .changedDocument:
            return tr("הקטע הטעון או המהדורה השתנו. יש לבחור את הקטע מחדש.", failure.localizedDescription)
        case .ambiguousSegment:
            return tr("המקור אינו מזהה את הקטע הזה באופן חד־משמעי.", failure.localizedDescription)
        case .unavailablePassage:
            return tr("הקטע הטעון אינו זמין להוספה הזאת.", failure.localizedDescription)
        }
    }

    private func passageContext(pane: PinkhaSourceComparisonPane,
                                source: PinkhaCollectedSource) -> Passage.Context {
        let first = pane === leftPane
        return .init(side: first ? .first : .second, input: .init(source),
                     retry: first ? leftRetryGeneration : rightRetryGeneration,
                     generation: first ? leftPassageGeneration : rightPassageGeneration)
    }

    private func selectPassage(document: TorahTextDocument, pane: PinkhaSourceComparisonPane,
                               source: PinkhaCollectedSource, segment: TorahTextSegment) {
        guard insertion.canBegin, passage.canSelect, canInsert(), let makePassage,
              insertPassage != nil else { return }
        do {
            let current = try transferSource(document: document, pane: pane, source: source)
            let request = try makePassage(current, document, segment, passageContext(pane: pane, source: current))
            guard passage.select(request) else { return }
            showsPassageText = true
            navigationError = nil
        } catch { navigationError = error }
    }

    private func validatePassage(_ request: Passage.Request) throws {
        let pane = request.context.side == .first ? leftPane : rightPane
        let source = request.context.side == .first ? left : right
        guard let scope = currentPassageScope, let source, let document = pane.document,
              !pane.isLoading, pane.error == nil, pane.sourceID == source.id, pane.matches(source) else {
            throw Passage.Failure.changedDocument
        }
        try request.validate(scope: scope, context: passageContext(pane: pane, source: source),
                             source: source, document: document)
    }

    private func insertSelectedPassage(_ request: Passage.Request) {
        guard insertion.canBegin, canInsert(), let insertPassage else { return }
        do {
            try validatePassage(request)
            guard passage.begin(request) else { return }
            Task { @MainActor in
                let acknowledged = await passage.perform(request) { request in
                    guard canInsert() else { throw PinkhaResearchError.readOnly }
                    try validatePassage(request)
                    try await insertPassage(request)
                }
                if acknowledged { dismiss() }
            }
        } catch {
            passage.clearReview()
            navigationError = error
        }
    }

    private var alignmentControls: some View {
        VStack(alignment: .leading, spacing: 8) {
            AnytypeText(tr("קטעים משותפים", "Shared passages"), style: .uxTitle2Semibold)
            AnytypeText(tr(
                "ההתאמה משתמשת במזהים קנוניים זהים של אותו ספק ובהקשר ספר תואם. היא מוגבלת לקטעים שכבר נטענו ואינה קובעת שהטקסטים זהים.",
                "Alignment uses identical canonical references from the same provider and compatible book context. It covers only loaded passages and does not imply identical text."),
                style: .caption1Regular)
                .foregroundStyle(Color.Text.secondary)
            if alignmentPresentation.isPreparing(context: alignmentContext) {
                ProgressView(tr("מכין ניווט בקטעים הטעונים", "Preparing loaded-passage navigation"))
            } else if let error = alignmentPresentation.failure(context: alignmentContext) {
                AnytypeText(comparisonErrorMessage(error), style: .caption1Regular)
                Button(tr("ניסיון נוסף", "Try again")) { refreshAlignment() }
            } else if let result = activeAlignment {
                if let reason = result.unavailableReason {
                    AnytypeText(alignmentUnavailableText(reason), style: .caption1Regular)
                        .accessibilityIdentifier("pinkha-comparison-alignment-unavailable")
                } else {
                    ForEach(Alignment.Side.allCases) { side in
                        AnytypeText(alignmentCoverage(result, side: side), style: .caption1Regular)
                            .foregroundStyle(Color.Text.secondary)
                    }
                    if result.matches.isEmpty {
                        AnytypeText(tr("אין מזהי קטעים משותפים בטקסטים הטעונים.",
                                       "The loaded texts have no shared passage references."), style: .bodyRegular)
                            .accessibilityIdentifier("pinkha-comparison-alignment-empty")
                    } else {
                        HStack {
                            Button(tr("הקטע הקודם", "Previous passage")) { moveAlignment(.previous, in: result) }
                                .accessibilityIdentifier("pinkha-comparison-alignment-previous")
                            AnytypeText(tr("\(result.position(of: selectedAlignmentID) ?? 0) מתוך \(result.matches.count)",
                                           "\(result.position(of: selectedAlignmentID) ?? 0) of \(result.matches.count)"),
                                        style: .caption1Regular)
                                .accessibilityIdentifier("pinkha-comparison-alignment-position")
                            Button(tr("הקטע הבא", "Next passage")) { moveAlignment(.next, in: result) }
                                .accessibilityIdentifier("pinkha-comparison-alignment-next")
                        }
                        DisclosureGroup(isExpanded: $showsAlignmentMatches) {
                            ScrollView {
                                LazyVStack(alignment: .leading, spacing: 8) {
                                    ForEach(result.matches) { match in
                                        Button { selectAlignment(match, resultID: result.id) } label: {
                                            HStack {
                                                AnytypeText(he ? match.first.hebrewRef ?? match.first.canonicalRef
                                                            : match.first.canonicalRef, style: .bodyRegular)
                                                    .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
                                                if match.id == selectedAlignmentID { Image(systemName: "checkmark") }
                                            }
                                            .foregroundStyle(Color.Text.primary)
                                        }
                                        .accessibilityIdentifier("pinkha-comparison-alignment-match-\(match.id)")
                                    }
                                }
                            }
                            .frame(maxHeight: 180)
                        } label: {
                            AnytypeText(tr("כל הקטעים המשותפים, בסדר המקור הראשון (\(result.matches.count))",
                                           "Shared passages in first-source order (\(result.matches.count))"),
                                        style: .caption1Regular)
                        }
                    }
                }
            } else {
                AnytypeText(tr("יש לטעון את שני המקורות כדי להכין ניווט משותף.",
                               "Load both sources to prepare shared navigation."), style: .caption1Regular)
            }
        }
        .disabled(anyInsertionInFlight)
        .accessibilityIdentifier("pinkha-comparison-alignment")
    }

    private func alignmentCoverage(_ result: Alignment, side: Alignment.Side) -> String {
        let name = side == .first ? tr("מקור ראשון", "First source") : tr("מקור שני", "Second source")
        let version = result.document(for: side)?.version
        let edition = version.map { he ? $0.versionTitleInHebrew ?? $0.versionTitle : $0.versionTitle } ?? ""
        let unmatched = result.unmatchedCount(for: side) ?? 0
        return name + (edition.isEmpty ? "" : " · " + edition) + ": "
            + tr("\(result.matches.count) קטעים משותפים מתוך \(result.loadedCount(for: side)); \(unmatched) ללא מקביל טעון.",
                 "\(result.matches.count) shared of \(result.loadedCount(for: side)) loaded; \(unmatched) without a loaded counterpart.")
    }

    private func alignmentUnavailableText(_ reason: Alignment.UnavailableReason) -> String {
        switch reason {
        case .notLoaded:
            tr("יש לטעון את שני המקורות.", "Both sources must be loaded.")
        case .noSegments:
            tr("אין קטעים טעונים באחד המקורות.", "One source has no loaded passages.")
        case .missingProvenance:
            tr("פרטי זיהוי המקור אינם מספיקים לניווט משותף.", "Source identity is insufficient for shared navigation.")
        case .incompatibleSources:
            tr("המקורות אינם מאותו ספק ובהקשר ספר תואם.", "The sources do not share a provider and compatible book context.")
        case .ambiguousTargets:
            tr("מזהי הקטעים אינם חד־משמעיים; אפשר להשתמש בקורא המקורי.",
               "Passage targets are ambiguous; the original reader remains available.")
        }
    }

    private func refreshAlignment() {
        guard !anyInsertionInFlight, !leftPane.isLoading, !rightPane.isLoading,
              leftPane.error == nil, rightPane.error == nil,
              let leftDocument, let rightDocument else { return }
        let context = alignmentContext
        guard alignmentPresentation.result(context: context) == nil,
              !alignmentPresentation.isPreparing(context: context) else { return }
        alignmentTask?.cancel()
        let request = alignmentPresentation.begin(context: context)
        let worker = Task.detached(priority: .userInitiated) {
            try Alignment(context: context, left: leftDocument, right: rightDocument)
        }
        alignmentTaskID = request.id
        alignmentTask = Task { @MainActor in
            defer {
                if alignmentTaskID == request.id { alignmentTask = nil; alignmentTaskID = nil }
            }
            do {
                let result = try await withTaskCancellationHandler {
                    try await worker.value
                } onCancel: {
                    worker.cancel()
                }
                try Task.checkCancellation()
                guard alignmentContext == context, !leftPane.isLoading, !rightPane.isLoading,
                      leftPane.error == nil, rightPane.error == nil else { return }
                _ = alignmentPresentation.complete(result, for: request)
            } catch {
                _ = alignmentPresentation.fail(error, for: request)
            }
        }
    }

    private func retireAlignment() {
        alignmentGeneration = UUID()
        alignmentTask?.cancel()
        alignmentTask = nil
        alignmentTaskID = nil
        selectedAlignmentID = nil
        alignmentPresentation.invalidate()
    }

    private func moveAlignment(_ direction: Alignment.Direction, in result: Alignment) {
        guard let next = result.moving(direction, after: selectedAlignmentID) else { return }
        selectAlignment(next, resultID: result.id)
    }

    private func selectAlignment(_ expected: Alignment.Match, resultID: UUID,
                                 counterpartOf side: Alignment.Side? = nil) {
        guard !anyInsertionInFlight, let current = activeAlignment, current.id == resultID else { return }
        do {
            let match = try current.validatedMatch(expected.id, context: alignmentContext,
                                                    left: leftDocument, right: rightDocument)
            selectedAlignmentID = match.id
            if side != .first { leftVisibleSegment = match.first.id }
            if side != .second { rightVisibleSegment = match.second.id }
        } catch {
            retireAlignment()
            navigationError = error
        }
    }

    private func synchronizeAlignment(from side: Alignment.Side, segmentID: String?) {
        guard synchronizesScroll, let segmentID, let snapshot = activeAlignmentNavigation,
              let match = snapshot.match(for: segmentID, on: side) else { return }
        selectedAlignmentID = match.id
        if side == .first {
            if rightVisibleSegment?.utf8.elementsEqual(match.second.id.utf8) != true {
                rightVisibleSegment = match.second.id
            }
        } else if leftVisibleSegment?.utf8.elementsEqual(match.first.id.utf8) != true {
            leftVisibleSegment = match.first.id
        }
    }

    private var findControls: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                TextField(tr("ביטוי לחיפוש בקטעים", "Find text in passages"), text: $findQuery)
                    .textFieldStyle(.roundedBorder)
                    .textInputAutocapitalization(.never)
                    .autocorrectionDisabled()
                    .submitLabel(.search)
                    .onSubmit { performFind() }
                    .accessibilityIdentifier("pinkha-comparison-find-query")
                Button(tr("חיפוש", "Find")) { performFind() }
                    .disabled(Find.normalizedQuery(findQuery).isEmpty
                              || (findLeftDocument == nil && findRightDocument == nil))
                    .accessibilityIdentifier("pinkha-comparison-find-submit")
            }
            AnytypeText(tr(
                "החיפוש מוגבל לטקסטים שכבר נטענו ומתעלם מניקוד ומגודל האות. כל תוצאה היא קטע, גם אם הביטוי מופיע בו כמה פעמים.",
                "Search covers already loaded text and ignores diacritics and letter case. Each result is a passage, even if the phrase occurs in it more than once."),
                style: .caption1Regular)
                .foregroundStyle(Color.Text.secondary)
            if findPresentation.isSearching(context: findContext, query: findQuery) {
                HStack {
                    ProgressView(tr("מחפש בקטעים הטעונים", "Finding loaded passages"))
                    Button(tr("ביטול", "Cancel")) { retireFind() }
                        .accessibilityIdentifier("pinkha-comparison-find-cancel")
                }
            }
            if let error = findPresentation.failure(context: findContext, query: findQuery) {
                AnytypeText(comparisonErrorMessage(error), style: .caption1Regular)
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityIdentifier("pinkha-comparison-find-error")
            }
            if let result = activeFind {
                ForEach(Find.Side.allCases) { side in
                    AnytypeText(findCoverage(result, side: side), style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                }
                if result.matches.isEmpty {
                    AnytypeText(tr("לא נמצאו קטעים תואמים בטקסטים שנבדקו.",
                                   "No matching passages were found in the text searched."), style: .bodyRegular)
                        .accessibilityIdentifier("pinkha-comparison-find-empty")
                } else {
                    HStack {
                        Button(tr("הקודם", "Previous")) { moveFind(.previous, in: result) }
                            .keyboardShortcut("g", modifiers: [.command, .shift])
                            .accessibilityIdentifier("pinkha-comparison-find-previous")
                        AnytypeText(findPosition(in: result), style: .caption1Regular)
                            .accessibilityIdentifier("pinkha-comparison-find-position")
                        Button(tr("הבא", "Next")) { moveFind(.next, in: result) }
                            .keyboardShortcut("g", modifiers: .command)
                            .accessibilityIdentifier("pinkha-comparison-find-next")
                    }
                    if let selected = result.matches.first(where: { $0.id == selectedFindID }) {
                        AnytypeText(findTitle(selected), style: .caption1Regular)
                        Button(tr("פתיחת הקטע בקורא המקורי", "Open passage in original reader")) {
                            selectFind(selected, in: result, openReader: true)
                        }
                        .accessibilityIdentifier("pinkha-comparison-find-open")
                    }
                    DisclosureGroup(isExpanded: $showsFindMatches) {
                        ScrollView {
                            LazyVStack(alignment: .leading, spacing: 8) {
                                ForEach(result.matches) { match in
                                    Button { selectFind(match, in: result) } label: {
                                        HStack(alignment: .top) {
                                            VStack(alignment: .leading, spacing: 4) {
                                                AnytypeText(findTitle(match), style: .caption1Regular)
                                                AnytypeText(match.snippet, style: .bodyRegular).lineLimit(3)
                                            }
                                            .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
                                            if match.id == selectedFindID { Image(systemName: "checkmark") }
                                        }
                                        .foregroundStyle(Color.Text.primary)
                                    }
                                    .accessibilityIdentifier("pinkha-comparison-find-match-\(match.id)")
                                }
                            }
                        }
                        .frame(maxHeight: 180)
                    } label: {
                        AnytypeText(tr("כל הקטעים התואמים (\(result.matches.count))",
                                       "Matching passages (\(result.matches.count))"), style: .caption1Regular)
                    }
                }
            }
        }
        .disabled(anyInsertionInFlight)
        .accessibilityIdentifier("pinkha-comparison-find")
    }

    private func findTitle(_ match: Find.Match) -> String {
        let side = match.side == .first ? tr("מקור ראשון", "First source") : tr("מקור שני", "Second source")
        let reference = he ? match.segment.hebrewRef ?? match.segment.canonicalRef : match.segment.canonicalRef
        return side + " · " + reference
    }

    private func findPosition(in result: Find) -> String {
        let index = result.matches.firstIndex { $0.id == selectedFindID }.map { $0 + 1 } ?? 0
        return tr("\(index) מתוך \(result.matches.count)", "\(index) of \(result.matches.count)")
    }

    private func findCoverage(_ result: Find, side: Find.Side) -> String {
        let name = side == .first ? tr("מקור ראשון", "First source") : tr("מקור שני", "Second source")
        let version = result.document(for: side)?.version
        let edition = version.map { he ? $0.versionTitleInHebrew ?? $0.versionTitle : $0.versionTitle } ?? ""
        let detail: String
        switch result.availability(for: side) {
        case .notLoaded:
            detail = tr("לא נבדק: אין כעת טקסט טעון זמין.", "Not searched: no loaded text is available.")
        case .noSegments:
            detail = tr("אין קטעים טעונים.", "No passages are loaded.")
        case .ambiguousTargets:
            detail = tr("יעדי הקטעים אינם חד־משמעיים; השתמש בקורא המקורי.",
                        "Passage targets are ambiguous; use the original reader.")
        case .searched(let count):
            detail = tr("נבדקו \(count) קטעים טעונים.", "Searched \(count) loaded passages.")
        }
        return name + (edition.isEmpty ? "" : " · " + edition) + ": " + detail
    }

    private func performFind() {
        guard showsFind, !anyInsertionInFlight else { return }
        findTask?.cancel()
        selectedFindID = nil
        guard !Find.normalizedQuery(findQuery).isEmpty else { retireFind(); return }
        let context = findContext
        let request = findPresentation.begin(context: context, query: findQuery)
        let left = findLeftDocument, right = findRightDocument
        // Only immutable, already accepted DTOs cross to this cancellable worker.
        // No Pane, repository, provider or native owner is called by the scan.
        let worker = Task.detached(priority: .userInitiated) {
            try Find(query: request.query, context: context, left: left, right: right)
        }
        findTaskID = request.id
        findTask = Task { @MainActor in
            defer {
                if findTaskID == request.id { findTask = nil; findTaskID = nil }
            }
            do {
                let result = try await withTaskCancellationHandler {
                    try await worker.value
                } onCancel: {
                    worker.cancel()
                }
                try Task.checkCancellation()
                guard findContext == context else { return }
                if findPresentation.complete(result, for: request), let first = result.matches.first {
                    selectFind(first, in: result)
                }
            } catch {
                _ = findPresentation.fail(error, for: request)
            }
        }
    }

    private func moveFind(_ direction: Find.Direction, in result: Find) {
        guard let next = result.moving(direction, after: selectedFindID) else { return }
        selectFind(next, in: result)
    }

    private func selectFind(_ expected: Find.Match, in result: Find, openReader: Bool = false) {
        guard !anyInsertionInFlight, let current = activeFind, current.id == result.id else { return }
        do {
            let match = try current.validatedMatch(expected.id, context: findContext, query: findQuery,
                                                   left: findLeftDocument, right: findRightDocument)
            selectedFindID = match.id
            if match.side == .first { leftVisibleSegment = match.segment.id }
            else { rightVisibleSegment = match.segment.id }
            if openReader {
                let pane = match.side == .first ? leftPane : rightPane
                let source = match.side == .first ? left : right
                guard let document = match.side == .first ? findLeftDocument : findRightDocument else {
                    throw Find.Failure.changedDocument
                }
                open(document: document, pane: pane, source: source, segmentRef: match.segment.canonicalRef)
            }
        } catch {
            retireFind()
            navigationError = error
        }
    }

    private func retireFind() {
        findGeneration = UUID()
        findTask?.cancel()
        findTask = nil
        findTaskID = nil
        selectedFindID = nil
        findPresentation.invalidate()
    }

    private func sourcePicker(source: PinkhaCollectedSource?, pane: ChoosingPane, label: String) -> some View {
        let choice = source.map { PinkhaSourceComparisonChoice(source: $0, locale: locale) }
        return Button {
            guard !anyInsertionInFlight else { return }
            choosingPane = pane
        } label: {
            HStack(alignment: .top, spacing: 8) {
                VStack(alignment: .leading, spacing: 4) {
                    AnytypeText(label, style: .caption1Regular).foregroundStyle(Color.Text.secondary)
                    AnytypeText(choice?.referenceTitle ?? tr("בחר מקור", "Choose a source"), style: .bodyRegular)
                    if let choice {
                        AnytypeText(choice.versionTitle
                            ?? tr("שם המהדורה אינו זמין", "Edition title unavailable"),
                                    style: .caption1Regular)
                            .foregroundStyle(Color.Text.secondary)
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
                Image(systemName: "chevron.up.chevron.down")
                    .font(.caption)
                    .accessibilityHidden(true)
            }
            .foregroundStyle(Color.Text.primary)
        }
        .buttonStyle(.plain)
        .disabled(anyInsertionInFlight)
        .accessibilityLabel(label)
        .accessibilityValue(choice.map {
            [$0.referenceTitle, $0.versionTitle ?? tr("שם המהדורה אינו זמין", "Edition title unavailable"),
             $0.providerID].joined(separator: ", ")
        } ?? "")
        .accessibilityIdentifier("pinkha-comparison-\(pane.rawValue)-choose")
    }

    @ViewBuilder
    private func differenceStatus(_ comparison: Differences?) -> some View {
        if let comparison {
            if let reason = comparison.unavailableReason {
                Text(differenceUnavailableText(reason))
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityIdentifier("pinkha-comparison-differences-unavailable")
            } else {
                VStack(alignment: .leading, spacing: 6) {
                    if comparison.languageContext == .unspecified {
                        Text(tr("השוואת הטקסט כפי שנטען. שפת המקור לא צוינה.",
                                "Comparing the loaded text literally. Source language unspecified."))
                            .foregroundStyle(Color.Text.secondary)
                            .accessibilityIdentifier("pinkha-comparison-language-unspecified")
                    }
                    Text(comparison.changedSegmentCount == 0
                         ? tr("בקטעים שנטענו לא נמצאו הבדלי נוסח.", "No text differences in the loaded segments.")
                         : tr("הבדלי נוסח ב־\(comparison.changedSegmentCount) מתוך \(comparison.loadedSegmentCount) הקטעים שנטענו.",
                              "Text differs in \(comparison.changedSegmentCount) of \(comparison.loadedSegmentCount) loaded segments."))
                        .foregroundStyle(Color.Text.secondary)
                        .accessibilityIdentifier("pinkha-comparison-differences-summary")
                    if comparison.changedSegmentCount > 0 {
                        Text(tr("הקטעים שהשתנו מסומנים בקו תחתי.", "Changed passages are underlined."))
                            .foregroundStyle(Color.Text.secondary)
                            .accessibilityIdentifier("pinkha-comparison-differences-legend")
                        differenceReviewControls
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
            }
        } else {
            Text(tr("ממתין לטעינת שני המקורות כדי להשוות.", "Waiting for both sources before comparing."))
                .foregroundStyle(Color.Text.secondary)
        }
    }


    @ViewBuilder
    private var differenceReviewControls: some View {
        if let review = activeDifferenceReview, let presentationID = differenceReview.id,
           let navigation = differenceReview.navigation {
            VStack(alignment: .leading, spacing: 8) {
                HStack {
                    TextField(tr("חיפוש בהבדלים", "Search changed passages"), text: Binding(
                        get: { differenceReview.id == presentationID ? differenceReview.query : "" },
                        set: { differenceReview.setQuery($0, presentationID: presentationID,
                                                         localeIdentifier: locale.identifier) }))
                        .textFieldStyle(.roundedBorder)
                        .accessibilityIdentifier("pinkha-difference-review-query")
                    Button(tr("ניקוי", "Clear")) {
                        differenceReview.setQuery("", presentationID: presentationID,
                                                  localeIdentifier: locale.identifier)
                    }
                    .disabled(differenceReview.query.isEmpty)
                    .accessibilityIdentifier("pinkha-difference-review-reset")
                }
                Text(tr("\(navigation.rows.count) מתוך \(review.rows.count) קטעים שהשתנו. החיפוש חל על שני הנוסחים ועל ההפניות, רק בקטעים שהשתנו.",
                        "\(navigation.rows.count) of \(review.rows.count) changed passages. Search covers both texts and references, only in changed passages."))
                    .font(.caption)
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityIdentifier("pinkha-difference-review-coverage")
                HStack {
                    Button(tr("ההבדל הקודם", "Previous difference")) {
                        moveDifferenceReview(.previous, presentationID: presentationID, navigationID: navigation.id)
                    }
                    .accessibilityIdentifier("pinkha-difference-review-previous")
                    Spacer()
                    Text(tr("\(navigation.position ?? 0) מתוך \(navigation.rows.count)",
                            "\(navigation.position ?? 0) of \(navigation.rows.count)"))
                        .font(.caption)
                        .accessibilityIdentifier("pinkha-difference-review-position")
                    Spacer()
                    Button(tr("ההבדל הבא", "Next difference")) {
                        moveDifferenceReview(.next, presentationID: presentationID, navigationID: navigation.id)
                    }
                    .accessibilityIdentifier("pinkha-comparison-next-difference")
                }
                .disabled(navigation.rows.isEmpty)
                if navigation.rows.isEmpty && !review.rows.isEmpty {
                    Text(tr("אין קטעים שהשתנו התואמים לחיפוש. אפשר לנקות את החיפוש.",
                            "No changed passages match this search. Clear the query to see all differences."))
                        .foregroundStyle(Color.Text.secondary)
                        .accessibilityIdentifier("pinkha-difference-review-filtered-empty")
                }
                DisclosureGroup(tr("בחירת קטע שהשתנה", "Choose a changed passage"),
                                isExpanded: $showsDifferenceReviewMatches) {
                    ScrollView {
                        LazyVStack(alignment: .leading, spacing: 8) {
                            ForEach(navigation.rows) { row in
                                Button {
                                    selectDifferenceReview(row.id, presentationID: presentationID,
                                                           navigationID: navigation.id)
                                } label: {
                                    HStack(alignment: .top, spacing: 8) {
                                        VStack(alignment: .leading, spacing: 4) {
                                            Text(he ? row.first.hebrewRef ?? row.first.canonicalRef
                                                    : row.first.canonicalRef)
                                            Text(row.first.text).lineLimit(2)
                                            Text(row.second.text).lineLimit(2)
                                        }
                                        .frame(maxWidth: .infinity, alignment: .leading)
                                        if navigation.selectedID == row.id {
                                            Image(systemName: "checkmark").accessibilityHidden(true)
                                        }
                                    }
                                    .contentShape(Rectangle())
                                }
                                .buttonStyle(.plain)
                                .accessibilityValue(navigation.selectedID == row.id
                                                    ? tr("נבחר", "Selected") : "")
                                .accessibilityIdentifier("pinkha-difference-review-row-\(row.id)")
                            }
                        }
                    }
                    .frame(maxHeight: 150)
                }
                .accessibilityIdentifier("pinkha-difference-review-list")
                if let selected = navigation.selected {
                    DisclosureGroup(tr("שני הנוסחים המלאים", "Both complete texts"),
                                    isExpanded: $showsDifferenceReviewText) {
                        ScrollView {
                            VStack(alignment: .leading, spacing: 12) {
                                differenceReviewText(review: review, row: selected, side: .first,
                                                     presentationID: presentationID, navigationID: navigation.id)
                                Divider()
                                differenceReviewText(review: review, row: selected, side: .second,
                                                     presentationID: presentationID, navigationID: navigation.id)
                            }
                        }
                        .frame(maxHeight: 220)
                    }
                    .accessibilityIdentifier("pinkha-difference-review-full-text")
                }
            }
            .disabled(anyInsertionInFlight)
        } else if let error = differenceReview.error {
            Text(differenceReviewError(error))
                .foregroundStyle(Color.Text.secondary)
                .accessibilityIdentifier("pinkha-difference-review-error")
        } else if anyInsertionInFlight {
            Text(tr("סקירת ההבדלים תתחדש לאחר סיום הפעולה הנוכחית.",
                    "Difference review resumes after the current operation finishes."))
                .foregroundStyle(Color.Text.secondary)
        } else if let pair = differencePair, differencePresentation.reviewError(for: pair) != nil {
            Text(tr("לא ניתן לאמת את מלוא הטקסטים לסקירה. אפשר לטעון את המקורות מחדש.",
                    "The complete texts could not be validated for review. You can reload the sources."))
                .foregroundStyle(Color.Text.secondary)
                .accessibilityIdentifier("pinkha-difference-review-unavailable")
        }
    }

    private func differenceReviewText(review: Differences.Review, row: Differences.Review.Row,
                                      side: Differences.Review.Side, presentationID: UUID,
                                      navigationID: UUID) -> some View {
        let document = review.document(for: side)
        let segment = row.segment(for: side)
        let first = side == .first
        return VStack(alignment: .leading, spacing: 6) {
            Text(first ? tr("נוסח ראשון", "First text") : tr("נוסח שני", "Second text"))
                .font(.caption).foregroundStyle(Color.Text.secondary)
            Text(he ? document.version.versionTitleInHebrew ?? document.version.versionTitle
                    : document.version.versionTitle)
                .font(.caption)
            Text(document.providerID).font(.caption).foregroundStyle(Color.Text.secondary)
            if let license = document.version.license, !license.isEmpty {
                Text(license).font(.caption).foregroundStyle(Color.Text.secondary)
            }
            comparisonText(segment.text, changes: row.changes, firstPane: first)
                .textSelection(.enabled)
                .frame(maxWidth: .infinity, alignment: .leading)
                .environment(\.layoutDirection, document.version.direction == "rtl" ? .rightToLeft : .leftToRight)
                .accessibilityIdentifier("pinkha-difference-review-\(side.rawValue)-text")
            Button(first ? tr("פתיחת הקטע הראשון במקור", "Open first original passage")
                         : tr("פתיחת הקטע השני במקור", "Open second original passage")) {
                openDifferenceReview(row.id, side: side, presentationID: presentationID, navigationID: navigationID)
            }
            .accessibilityIdentifier("pinkha-difference-review-\(side.rawValue)-open")
        }
    }

    private func refreshDifferenceReview() {
        let context = differenceReviewContext
        let review = context.pair.flatMap { differencePresentation.review(for: $0) }
        differenceReview.install(review, context: context, localeIdentifier: locale.identifier)
    }

    private func selectDifferenceReview(_ rowID: String, presentationID: UUID, navigationID: UUID) {
        guard activeDifferenceReview != nil else {
            differenceReview.retire(presentationID: presentationID)
            return
        }
        do {
            let row = try differenceReview.select(rowID, presentationID: presentationID,
                                                  navigationID: navigationID, context: differenceReviewContext)
            leftVisibleSegment = row.first.id
            rightVisibleSegment = row.second.id
        } catch {
            // The actual presentation owns errors only for its matching identity.
        }
    }

    private func moveDifferenceReview(_ direction: Differences.Review.Direction,
                                      presentationID: UUID, navigationID: UUID) {
        guard activeDifferenceReview != nil else {
            differenceReview.retire(presentationID: presentationID)
            return
        }
        do {
            if let row = try differenceReview.move(direction, presentationID: presentationID,
                                                   navigationID: navigationID, context: differenceReviewContext) {
                leftVisibleSegment = row.first.id
                rightVisibleSegment = row.second.id
            }
        } catch {
            // A stale callback must not publish an error into its successor.
        }
    }

    private func openDifferenceReview(_ rowID: String, side: Differences.Review.Side,
                                     presentationID: UUID, navigationID: UUID) {
        guard activeDifferenceReview != nil else {
            differenceReview.retire(presentationID: presentationID)
            return
        }
        let context = differenceReviewContext
        do {
            let row = try differenceReview.consumeReader(rowID, presentationID: presentationID,
                                                         navigationID: navigationID, context: context)
            if side == .first, let document = context.left {
                open(document: document, pane: leftPane, source: left, segmentRef: row.first.canonicalRef)
            } else if side == .second, let document = context.right {
                open(document: document, pane: rightPane, source: right, segmentRef: row.second.canonicalRef)
            }
        } catch {
            // Current validation failures are already retained by the presentation.
        }
    }

    private func differenceReviewError(_ failure: Differences.Review.Failure) -> String {
        switch failure {
        case .changedPresentation, .changedPair, .changedDocument, .missingRow:
            tr("המקורות או הסקירה השתנו. יש לפתוח מחדש את סקירת ההבדלים לפני ניווט.",
               "The sources or review changed. Reopen difference review before navigating.")
        case .invalidDocumentPayload:
            tr("לא ניתן לאמת את מלוא הטקסטים לסקירה.", "The complete texts could not be validated for review.")
        }
    }

    private func differenceUnavailableText(_ reason: Differences.UnavailableReason) -> String {
        switch reason {
        case .missingProvenance:
            tr("אין די פרטי זיהוי של המהדורות להשוואת נוסח.",
               "Edition identity is incomplete, so text comparison is unavailable.")
        case .incompatibleSources:
            tr("סימון הבדלים זמין למהדורות של אותו מקור ובאותו טווח.",
               "Difference marking requires editions of the same source and range.")
        case .differentLanguages:
            tr("סימון הבדלי נוסח זמין למקורות באותה שפה.",
               "Text difference marking requires sources in the same language.")
        case .incompatibleSegments:
            tr("מבנה הקטעים אינו תואם באופן חד־משמעי להשוואת נוסח.",
               "The segments do not align uniquely for text comparison.")
        case .missingText:
            tr("חסר טקסט באחד הקטעים, ולכן ההשוואה אינה זמינה.",
               "Text is missing from a segment, so comparison is unavailable.")
        }
    }

    private func refreshDifferences() {
        guard showsTextDifferences, !leftPane.isLoading, !rightPane.isLoading,
              let pair = differencePair, let leftDocument, let rightDocument,
              let request = differencePresentation.request(for: pair),
              request.pair == pair, differencePresentation.result(for: pair) == nil else { return }
        differencePresentation.complete(request, left: leftDocument, right: rightDocument)
        refreshDifferenceReview()
    }

    private func jumpToNextDifference() {
        // Recheck the current accepted pair at the action, not the last rendered summary.
        guard let comparison = activeDifferences,
              let next = comparison.nextDifference(after: leftVisibleSegment ?? rightVisibleSegment) else { return }
        leftVisibleSegment = next
        rightVisibleSegment = next
    }

    @ViewBuilder
    private func pane(state: PinkhaSourceComparisonPane, source: PinkhaCollectedSource?,
                      visible: Binding<String?>, id: String, differences: Differences?,
                      alignment: Alignment.NavigationSnapshot?,
                      retry: @escaping () -> Void) -> some View {
        let document = state.matches(source) ? state.document : nil
        if let document {
            VStack(alignment: .leading, spacing: 8) {
                Button {
                    guard !anyInsertionInFlight else { return }
                    open(document: document, pane: state, source: source, segmentRef: visible.wrappedValue)
                } label: {
                    AnytypeText(he ? document.hebrewRef ?? document.canonicalRef : document.canonicalRef,
                                style: .uxTitle2Semibold)
                }
                .disabled(anyInsertionInFlight)
                .padding(.horizontal)
                VStack(alignment: .leading, spacing: 2) {
                    if source?.excerpt != nil {
                        AnytypeText(tr("הקטע שנאסף", "Collected excerpt"), style: .caption1Regular)
                    }
                    AnytypeText(he ? document.version.versionTitleInHebrew ?? document.version.versionTitle
                                : document.version.versionTitle, style: .caption1Regular)
                    if let license = document.version.license, !license.isEmpty {
                        AnytypeText(license, style: .caption1Regular)
                    }
                    AnytypeText(document.providerID, style: .caption1Regular)
                }
                .foregroundStyle(Color.Text.secondary)
                .padding(.horizontal)
                if let source, (try? source.transferForInsertion()) != nil {
                    transferControls(document: document, pane: state, source: source, paneID: id)
                        .padding(.horizontal)
                }
                ScrollView {
                    LazyVStack(alignment: .leading, spacing: 16) {
                        ForEach(document.segments) { segment in
                            VStack(alignment: .leading, spacing: 6) {
                                if differences?.hasDifference(at: segment.canonicalRef) == true {
                                    Label(tr("הבדל נוסח", "Different text"), systemImage: "text.magnifyingglass")
                                        .font(.caption)
                                        .foregroundStyle(Color.Text.secondary)
                                        .accessibilityIdentifier("pinkha-comparison-\(id)-difference-\(segment.id)")
                                }
                                AnytypeText(he ? segment.hebrewRef ?? segment.canonicalRef : segment.canonicalRef,
                                            style: .caption1Regular)
                                    .foregroundStyle(Color.Text.secondary)
                                comparisonText(segment.text,
                                    changes: differences?.textDifferences(at: segment.canonicalRef),
                                    firstPane: id == "first")
                                    .textSelection(.enabled)
                                    .fixedSize(horizontal: false, vertical: true)
                                if let source, source.excerpt == nil, makePassage != nil, insertPassage != nil {
                                    Button(tr("בחירת קטע להוספה", "Select passage to insert"), systemImage: "text.badge.plus") {
                                        selectPassage(document: document, pane: state, source: source, segment: segment)
                                    }
                                    .font(.caption)
                                    .disabled(!insertion.canBegin || !passage.canSelect || !canInsert()
                                              || state.isLoading || currentPassageScope == nil)
                                    .accessibilityIdentifier("pinkha-comparison-\(id)-select-passage-\(segment.id)")
                                }
                            }
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .id(segment.id)
                            .contextMenu {
                                if let alignment,
                                   let match = alignment.match(for: segment.id, on: id == "first" ? .first : .second) {
                                    Button(tr("הצגת הקטע המקביל", "Show counterpart")) {
                                        selectAlignment(match, resultID: alignment.id, counterpartOf: id == "first" ? .first : .second)
                                    }
                                    .disabled(anyInsertionInFlight)
                                    .accessibilityIdentifier("pinkha-comparison-\(id)-counterpart-\(segment.id)")
                                }
                                Button(tr("פתיחת קטע", "Open segment")) {
                                    guard !anyInsertionInFlight else { return }
                                    open(document: document, pane: state, source: source, segmentRef: segment.canonicalRef)
                                }
                                .disabled(anyInsertionInFlight)
                            }
                        }
                    }
                    .scrollTargetLayout()
                    .padding()
                }
                .scrollPosition(id: visible, anchor: .top)
                .environment(\.layoutDirection, document.version.direction == "rtl" ? .rightToLeft : .leftToRight)
            }
            .padding(.vertical)
            .frame(maxWidth: .infinity, maxHeight: .infinity)
        } else if let source {
            VStack(spacing: 12) {
                AnytypeText(source.title(prefersHebrew: he), style: .uxTitle2Semibold)
                if !state.matches(source) || state.isLoading {
                    ProgressView(tr("טוען מקור", "Loading source"))
                        .accessibilityIdentifier("pinkha-source-comparison-\(id)-loading")
                } else if let error = state.error {
                    Text(comparisonErrorMessage(error))
                        .accessibilityIdentifier("pinkha-source-comparison-\(id)-error")
                    Button(tr("נסה שוב", "Retry"), action: retry)
                        .accessibilityLabel("\(tr("נסה שוב", "Retry")): \(source.title(prefersHebrew: he))")
                        .accessibilityIdentifier("pinkha-source-comparison-\(id)-retry")
                }
            }
            .padding()
            .frame(maxWidth: .infinity, maxHeight: .infinity)
        } else {
            Color.clear.frame(maxWidth: .infinity, maxHeight: .infinity)
                .accessibilityHidden(true)
        }
    }

    /// Preserve the original Anytype text component, selection and exact source bytes.
    /// Underlining is a display attribute only and also works without color perception.
    private func comparisonText(_ text: String, changes: PinkhaSourceComparisonTextDifferences?,
                                firstPane: Bool) -> AnytypeText {
        guard let changes else { return AnytypeText(text, style: .uxBodyRegular) }
        let runs = firstPane ? changes.left : changes.right
        return runs.reduce(AnytypeText("", style: .uxBodyRegular)) { result, run in
            result + AnytypeText(run.text, style: .uxBodyRegular).underline(run.isChanged)
        }
    }

    @ViewBuilder
    private func transferControls(document: TorahTextDocument, pane: PinkhaSourceComparisonPane,
                                  source: PinkhaCollectedSource, paneID: String) -> some View {
        HStack(spacing: 12) {
            if let insertExcerpt {
                Button(tr("הוספת הקטע שנאסף למסמך", "Insert collected excerpt into document"),
                       systemImage: "text.badge.plus") {
                    insertCollectedExcerpt(document: document, pane: pane, source: source,
                                           operation: insertExcerpt)
                }
                .disabled(!insertion.canBegin || !passage.canSelect || !canInsert() || pane.isLoading)
                .accessibilityIdentifier("pinkha-comparison-\(paneID)-insert")
            }
            Label(tr("גרירת הקטע שנאסף", "Drag collected excerpt"), systemImage: "hand.draw")
                .font(.caption)
                .foregroundStyle(Color.Text.secondary)
                .onDrag {
                    guard insertion.canBegin, passage.canSelect else { return NSItemProvider() }
                    do {
                        let current = try transferSource(document: document, pane: pane, source: source)
                        return try PinkhaSourceComparisonInsertion.Request(source: current).transfer.itemProvider
                    } catch {
                        navigationError = error
                        return NSItemProvider()
                    }
                }
                .accessibilityLabel(tr("גרירת הקטע שנאסף למסמך", "Drag the collected excerpt into a document"))
                .accessibilityIdentifier("pinkha-comparison-\(paneID)-drag")
        }
        .disabled(anyInsertionInFlight)
    }

    private func transferSource(document: TorahTextDocument, pane: PinkhaSourceComparisonPane,
                                source: PinkhaCollectedSource) throws -> PinkhaCollectedSource {
        let currentID = pane === leftPane ? leftID : rightID
        let currentSource = pane === leftPane ? left : right
        guard let currentSource, currentID == source.id, pane.sourceID == source.id,
              pane.matches(source), pane.matches(currentSource),
              pane.document == document, !pane.isLoading else {
            throw PinkhaResearchError.missingItem
        }
        return currentSource
    }

    private func insertCollectedExcerpt(
        document: TorahTextDocument, pane: PinkhaSourceComparisonPane, source: PinkhaCollectedSource,
        operation: @escaping @MainActor @Sendable (PinkhaSourceComparisonInsertion.Request) async throws -> Void
    ) {
        guard insertion.canBegin, passage.canSelect, canInsert() else { return }
        do {
            let current = try transferSource(document: document, pane: pane, source: source)
            let request = try PinkhaSourceComparisonInsertion.Request(source: current)
            guard insertion.begin(request) else { return }
            passage.clearReview()
            Task { @MainActor in
                let acknowledged = await insertion.perform(request) { request in
                    guard canInsert() else { throw PinkhaResearchError.readOnly }
                    let current = try transferSource(document: document, pane: pane, source: source)
                    guard request.matches(current) else { throw PinkhaResearchError.missingItem }
                    try await operation(request)
                }
                if acknowledged { dismiss() }
            }
        } catch {
            navigationError = error
        }
    }

    private func loadLeft() async {
        guard !Task.isCancelled else { return }
        differenceReview.retire()
        leftPassageGeneration = UUID()
        passage.invalidate(side: .first)
        retireFind()
        retireAlignment()
        differencePresentation.begin(differencePair)
        let request = leftRequestID
        let source = left
        navigationError = nil
        leftVisibleSegment = nil
        await leftPane.load(source)
        guard !Task.isCancelled, leftRequestID == request,
              leftPane.matches(source) else { return }
        retireFind()
        retireAlignment()
        leftVisibleSegment = source?.excerpt?.canonicalRef ?? leftPane.document?.segments.first?.id
        refreshDifferences()
        refreshAlignment()
    }

    private func loadRight() async {
        guard !Task.isCancelled else { return }
        differenceReview.retire()
        rightPassageGeneration = UUID()
        passage.invalidate(side: .second)
        retireFind()
        retireAlignment()
        differencePresentation.begin(differencePair)
        let request = rightRequestID
        let source = right
        navigationError = nil
        rightVisibleSegment = nil
        await rightPane.load(source)
        guard !Task.isCancelled, rightRequestID == request,
              rightPane.matches(source) else { return }
        retireFind()
        retireAlignment()
        rightVisibleSegment = source?.excerpt?.canonicalRef ?? rightPane.document?.segments.first?.id
        refreshDifferences()
        refreshAlignment()
    }

    private func open(document: TorahTextDocument, pane: PinkhaSourceComparisonPane,
                      source: PinkhaCollectedSource?, segmentRef: String?) {
        do {
            let currentID = pane === leftPane ? leftID : rightID
            let currentSource = pane === leftPane ? left : right
            guard let source, currentID == source.id, pane.sourceID == source.id,
                  pane.matches(source), pane.matches(currentSource),
                  pane.document == document, !pane.isLoading else {
                throw PinkhaResearchError.missingItem
            }
            let selection = try source.readingSelection(document: document,
                                                       preferredSegmentRef: segmentRef)
            openSource(selection)
            dismiss()
        } catch { navigationError = error }
    }
}

/// Owns only the transient difference-review UI. The caller supplies the real
/// pane context at admission and every action; no provider or write is invoked.
@MainActor
@Observable
final class PinkhaSourceComparisonDifferenceReviewPresentation {
    typealias Review = PinkhaSourceComparisonDifferences.Review
    typealias Pair = PinkhaSourceComparisonDifferences.Pair

    struct Context {
        let pair: Pair?
        let left: TorahTextDocument?
        let right: TorahTextDocument?
        var isEnabled = true
        var isLoading = false
        var hasError = false
        var insertionInFlight = false

        var permitsReview: Bool {
            isEnabled && !isLoading && !hasError && !insertionInFlight
                && pair != nil && left != nil && right != nil
        }
    }

    private(set) var id: UUID?
    private(set) var review: Review?
    private(set) var navigation: Review.Navigation?
    private(set) var query = ""
    private(set) var error: Review.Failure?

    func install(_ review: Review?, context: Context, localeIdentifier: String) {
        guard context.permitsReview, let review, review.comparison.isAvailable,
              let pair = context.pair else { retire(); return }
        do {
            try review.validate(pair: pair, left: context.left, right: context.right)
        } catch {
            retire(error: (error as? Review.Failure) ?? .invalidDocumentPayload)
            return
        }
        if self.review?.id == review.id, id != nil {
            if navigation?.localeIdentifier != localeIdentifier {
                navigation = .init(review: review, query: query, localeIdentifier: localeIdentifier,
                                   selectedID: navigation?.selectedID)
            }
            return
        }
        // Reopening even the same cached Core review gets a new UI identity.
        id = UUID()
        self.review = review
        query = ""
        navigation = .init(review: review, query: "", localeIdentifier: localeIdentifier)
        error = nil
    }

    func setQuery(_ query: String, presentationID: UUID, localeIdentifier: String) {
        guard id == presentationID, let review else { return }
        self.query = query
        navigation = .init(review: review, query: query, localeIdentifier: localeIdentifier,
                           selectedID: navigation?.selectedID)
    }

    func setLocale(_ localeIdentifier: String, presentationID: UUID) {
        guard id == presentationID, navigation?.localeIdentifier != localeIdentifier else { return }
        setQuery(query, presentationID: presentationID, localeIdentifier: localeIdentifier)
    }

    @discardableResult
    func select(_ rowID: String, presentationID: UUID, navigationID: UUID,
                context: Context) throws -> Review.Row {
        guard id == presentationID, let review, var navigation,
              navigation.id == navigationID else { throw Review.Failure.changedPresentation }
        do {
            guard context.permitsReview else { throw Review.Failure.changedPresentation }
            guard let pair = context.pair else { throw Review.Failure.changedPair }
            let row = try review.validatedRow(rowID, pair: pair, left: context.left, right: context.right)
            guard navigation.select(rowID) else { throw Review.Failure.missingRow }
            self.navigation = navigation
            return row
        } catch {
            let failure = (error as? Review.Failure) ?? .invalidDocumentPayload
            retire(presentationID: presentationID, error: failure)
            throw failure
        }
    }

    @discardableResult
    func move(_ direction: Review.Direction, presentationID: UUID, navigationID: UUID,
              context: Context) throws -> Review.Row? {
        guard id == presentationID, let navigation,
              navigation.id == navigationID else { throw Review.Failure.changedPresentation }
        guard let row = navigation.moving(direction) else { return nil }
        return try select(row.id, presentationID: presentationID, navigationID: navigationID, context: context)
    }

    /// Consumes the current UI before the View enters its unchanged original
    /// reader callback. A second invocation cannot reuse this admission.
    func consumeReader(_ rowID: String, presentationID: UUID, navigationID: UUID,
                       context: Context) throws -> Review.Row {
        let row = try select(rowID, presentationID: presentationID, navigationID: navigationID, context: context)
        retire(presentationID: presentationID)
        return row
    }

    /// A delayed cleanup from an old presentation cannot retire a replacement.
    /// This never cancels or clears an original admitted insertion operation.
    func retire(presentationID: UUID? = nil, error: Review.Failure? = nil) {
        if let presentationID, id != presentationID { return }
        id = nil
        review = nil
        navigation = nil
        query = ""
        self.error = error
    }
}
