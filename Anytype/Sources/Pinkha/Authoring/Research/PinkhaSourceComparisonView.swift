import SwiftUI
import PinkhaKit
import TorahInspectorCore

/// Uses the same Inspector repository and its request cache as the editor's reader.
struct PinkhaSourceComparisonView: View {
    let sources: [PinkhaCollectedSource]
    let openSource: (TorahInspectorSelection) -> Void
    private let canInsert: () -> Bool
    private let insertExcerpt: (@MainActor @Sendable (PinkhaSourceComparisonInsertion.Request) async throws -> Void)?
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
    @State private var insertion = PinkhaSourceComparisonInsertion()

    private typealias Differences = PinkhaSourceComparisonDifferences

    private enum ChoosingPane: String, Identifiable {
        case first, second
        var id: String { rawValue }
    }

    init(sources: [PinkhaCollectedSource], repository: TorahInspectorRepository,
         openSource: @escaping (TorahInspectorSelection) -> Void,
         canInsert: @escaping () -> Bool = { false },
         insertExcerpt: (@MainActor @Sendable (PinkhaSourceComparisonInsertion.Request) async throws -> Void)? = nil) {
        self.sources = sources
        self.openSource = openSource
        self.canInsert = canInsert
        self.insertExcerpt = insertExcerpt
        _leftID = State(initialValue: sources.first?.id)
        _rightID = State(initialValue: sources.dropFirst().first?.id)
        _leftPane = State(initialValue: PinkhaSourceComparisonPane(repository: repository))
        _rightPane = State(initialValue: PinkhaSourceComparisonPane(repository: repository))
    }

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
    private var hasAlignedSegments: Bool {
        guard let leftDocument, let rightDocument,
              leftDocument.providerID == rightDocument.providerID else { return false }
        return !Set(leftDocument.segments.map(\.canonicalRef))
            .isDisjoint(with: rightDocument.segments.map(\.canonicalRef))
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

    var body: some View {
        let comparison = activeDifferences
        return NavigationStack {
            VStack(spacing: 0) {
                HStack {
                    sourcePicker(source: left, pane: .first, label: tr("מקור ראשון", "First source"))
                    sourcePicker(source: right, pane: .second, label: tr("מקור שני", "Second source"))
                }
                .padding()
                if showsTextDifferences {
                    differenceStatus(comparison)
                        .padding(.horizontal).padding(.bottom, 8)
                }
                if insertion.isInFlight {
                    ProgressView(tr("מוסיף את הקטע שנאסף…", "Adding the collected excerpt…"))
                        .accessibilityIdentifier("pinkha-comparison-inserting")
                        .padding(.horizontal).padding(.bottom, 8)
                }
                if let error = insertion.error {
                    VStack(alignment: .leading, spacing: 6) {
                        Text(PinkhaResearchErrorText.message(error, hebrew: he))
                        Text(tr("אפשר לסגור ולבדוק את המסמך.", "You can close this view and check the document."))
                            .foregroundStyle(Color.Text.secondary)
                    }
                    .accessibilityIdentifier("pinkha-comparison-insertion-error")
                    .padding()
                }
                if let navigationError {
                    VStack {
                        Text(PinkhaResearchErrorText.message(navigationError, hebrew: he))
                        Button(tr("סגירה", "Dismiss")) { self.navigationError = nil }
                    }.padding()
                }
                GeometryReader { geometry in
                    if geometry.size.width >= 700 {
                        HStack(spacing: 0) {
                            pane(state: leftPane, source: left, visible: $leftVisibleSegment,
                                 id: "first", differences: comparison) {
                                leftRetryGeneration += 1
                            }
                            Divider()
                            pane(state: rightPane, source: right, visible: $rightVisibleSegment,
                                 id: "second", differences: comparison) {
                                rightRetryGeneration += 1
                            }
                        }
                    } else {
                        VStack(spacing: 0) {
                            pane(state: leftPane, source: left, visible: $leftVisibleSegment,
                                 id: "first", differences: comparison) {
                                leftRetryGeneration += 1
                            }
                            Divider()
                            pane(state: rightPane, source: right, visible: $rightVisibleSegment,
                                 id: "second", differences: comparison) {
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
                        guard !insertion.isInFlight else { return }
                        dismiss()
                    }
                    .disabled(insertion.isInFlight)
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
                insertion.retire()
                differencePresentation.invalidate()
                leftPane.invalidate()
                rightPane.invalidate()
            }
            .onChange(of: showsTextDifferences) { _, enabled in
                if enabled { refreshDifferences() }
            }
            .onChange(of: hasAlignedSegments) { _, aligned in
                if !aligned { synchronizesScroll = false }
            }
            .onChange(of: leftVisibleSegment) { _, id in
                if synchronizesScroll, let id, rightDocument?.segments.contains(where: { $0.id == id }) == true,
                   rightVisibleSegment != id { rightVisibleSegment = id }
            }
            .onChange(of: rightVisibleSegment) { _, id in
                if synchronizesScroll, let id, leftDocument?.segments.contains(where: { $0.id == id }) == true,
                   leftVisibleSegment != id { leftVisibleSegment = id }
            }
            .sheet(item: $choosingPane) { pane in
                PinkhaSourceComparisonChoiceView(sources: sources,
                    selection: pane == .first ? $leftID : $rightID,
                    title: pane == .first ? tr("מקור ראשון", "First source") : tr("מקור שני", "Second source"))
            }
            .interactiveDismissDisabled(insertion.isInFlight)
            .accessibilityIdentifier("pinkha-source-comparison")
        }
    }

    private func sourcePicker(source: PinkhaCollectedSource?, pane: ChoosingPane, label: String) -> some View {
        let choice = source.map { PinkhaSourceComparisonChoice(source: $0, locale: locale) }
        return Button {
            guard !insertion.isInFlight else { return }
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
        .disabled(insertion.isInFlight)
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
                        Button(tr("ההבדל הבא", "Next difference"), action: jumpToNextDifference)
                            .accessibilityIdentifier("pinkha-comparison-next-difference")
                    }
                }
                .frame(maxWidth: .infinity, alignment: .leading)
            }
        } else {
            Text(tr("ממתין לטעינת שני המקורות כדי להשוות.", "Waiting for both sources before comparing."))
                .foregroundStyle(Color.Text.secondary)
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
                      retry: @escaping () -> Void) -> some View {
        let document = state.matches(source) ? state.document : nil
        if let document {
            VStack(alignment: .leading, spacing: 8) {
                Button {
                    guard !insertion.isInFlight else { return }
                    open(document: document, pane: state, source: source, segmentRef: visible.wrappedValue)
                } label: {
                    AnytypeText(he ? document.hebrewRef ?? document.canonicalRef : document.canonicalRef,
                                style: .uxTitle2Semibold)
                }
                .disabled(insertion.isInFlight)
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
                            }
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .id(segment.id)
                            .contextMenu {
                                Button(tr("פתיחת קטע", "Open segment")) {
                                    guard !insertion.isInFlight else { return }
                                    open(document: document, pane: state, source: source, segmentRef: segment.canonicalRef)
                                }
                                .disabled(insertion.isInFlight)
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
                    Text(PinkhaResearchErrorText.message(error, hebrew: he))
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
                .disabled(!insertion.canBegin || !canInsert() || pane.isLoading)
                .accessibilityIdentifier("pinkha-comparison-\(paneID)-insert")
            }
            Label(tr("גרירת הקטע שנאסף", "Drag collected excerpt"), systemImage: "hand.draw")
                .font(.caption)
                .foregroundStyle(Color.Text.secondary)
                .onDrag {
                    guard insertion.canBegin else { return NSItemProvider() }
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
        .disabled(insertion.isInFlight)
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
        guard insertion.canBegin, canInsert() else { return }
        do {
            let current = try transferSource(document: document, pane: pane, source: source)
            let request = try PinkhaSourceComparisonInsertion.Request(source: current)
            guard insertion.begin(request) else { return }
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
        differencePresentation.begin(differencePair)
        let request = leftRequestID
        let source = left
        navigationError = nil
        leftVisibleSegment = nil
        await leftPane.load(source)
        guard !Task.isCancelled, leftRequestID == request,
              leftPane.matches(source) else { return }
        leftVisibleSegment = source?.excerpt?.canonicalRef ?? leftPane.document?.segments.first?.id
        refreshDifferences()
    }

    private func loadRight() async {
        guard !Task.isCancelled else { return }
        differencePresentation.begin(differencePair)
        let request = rightRequestID
        let source = right
        navigationError = nil
        rightVisibleSegment = nil
        await rightPane.load(source)
        guard !Task.isCancelled, rightRequestID == request,
              rightPane.matches(source) else { return }
        rightVisibleSegment = source?.excerpt?.canonicalRef ?? rightPane.document?.segments.first?.id
        refreshDifferences()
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
