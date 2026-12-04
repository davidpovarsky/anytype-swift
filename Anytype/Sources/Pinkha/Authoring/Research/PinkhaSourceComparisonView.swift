import SwiftUI
import PinkhaKit
import TorahInspectorCore

/// Uses the same Inspector repository and its request cache as the editor's reader.
struct PinkhaSourceComparisonView: View {
    let sources: [PinkhaCollectedSource]
    let openSource: (TorahInspectorSelection) -> Void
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

    private enum ChoosingPane: String, Identifiable {
        case first, second
        var id: String { rawValue }
    }

    init(sources: [PinkhaCollectedSource], repository: TorahInspectorRepository,
         openSource: @escaping (TorahInspectorSelection) -> Void) {
        self.sources = sources
        self.openSource = openSource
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

    var body: some View {
        NavigationStack {
            VStack(spacing: 0) {
                HStack {
                    sourcePicker(source: left, pane: .first, label: tr("מקור ראשון", "First source"))
                    sourcePicker(source: right, pane: .second, label: tr("מקור שני", "Second source"))
                }
                .padding()
                if let navigationError {
                    VStack {
                        Text(PinkhaResearchErrorText.message(navigationError, hebrew: he))
                        Button(tr("סגירה", "Dismiss")) { self.navigationError = nil }
                    }.padding()
                }
                GeometryReader { geometry in
                    if geometry.size.width >= 700 {
                        HStack(spacing: 0) {
                            pane(state: leftPane, source: left, visible: $leftVisibleSegment, id: "first") {
                                leftRetryGeneration += 1
                            }
                            Divider()
                            pane(state: rightPane, source: right, visible: $rightVisibleSegment, id: "second") {
                                rightRetryGeneration += 1
                            }
                        }
                    } else {
                        VStack(spacing: 0) {
                            pane(state: leftPane, source: left, visible: $leftVisibleSegment, id: "first") {
                                leftRetryGeneration += 1
                            }
                            Divider()
                            pane(state: rightPane, source: right, visible: $rightVisibleSegment, id: "second") {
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
                ToolbarItem(placement: .cancellationAction) { Button(tr("סגירה", "Close")) { dismiss() } }
                ToolbarItem(placement: .primaryAction) {
                    Toggle(isOn: $synchronizesScroll) { Image(systemName: "link") }
                        .toggleStyle(.button)
                        .disabled(!hasAlignedSegments)
                        .accessibilityLabel(tr("גלילה מתואמת", "Synchronized scrolling"))
                }
            }
            // Tasks live outside the adaptive layout so rotation does not refetch.
            .task(id: leftRequestID) { await loadLeft() }
            .task(id: rightRequestID) { await loadRight() }
            .onDisappear {
                leftPane.invalidate()
                rightPane.invalidate()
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
            .accessibilityIdentifier("pinkha-source-comparison")
        }
    }

    private func sourcePicker(source: PinkhaCollectedSource?, pane: ChoosingPane, label: String) -> some View {
        let choice = source.map { PinkhaSourceComparisonChoice(source: $0, locale: locale) }
        return Button {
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
        .accessibilityLabel(label)
        .accessibilityValue(choice.map {
            [$0.referenceTitle, $0.versionTitle ?? tr("שם המהדורה אינו זמין", "Edition title unavailable"),
             $0.providerID].joined(separator: ", ")
        } ?? "")
        .accessibilityIdentifier("pinkha-comparison-\(pane.rawValue)-choose")
    }

    @ViewBuilder
    private func pane(state: PinkhaSourceComparisonPane, source: PinkhaCollectedSource?,
                      visible: Binding<String?>, id: String, retry: @escaping () -> Void) -> some View {
        let document = state.matches(source) ? state.document : nil
        if let document {
            VStack(alignment: .leading, spacing: 8) {
                Button {
                    open(document: document, pane: state, source: source, segmentRef: visible.wrappedValue)
                } label: {
                    AnytypeText(he ? document.hebrewRef ?? document.canonicalRef : document.canonicalRef,
                                style: .uxTitle2Semibold)
                }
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
                ScrollView {
                    LazyVStack(alignment: .leading, spacing: 16) {
                        ForEach(document.segments) { segment in
                            VStack(alignment: .leading, spacing: 6) {
                                AnytypeText(he ? segment.hebrewRef ?? segment.canonicalRef : segment.canonicalRef,
                                            style: .caption1Regular)
                                    .foregroundStyle(Color.Text.secondary)
                                AnytypeText(segment.text, style: .uxBodyRegular)
                                    .textSelection(.enabled)
                                    .fixedSize(horizontal: false, vertical: true)
                            }
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .id(segment.id)
                            .contextMenu {
                                Button(tr("פתיחת קטע", "Open segment")) {
                                    open(document: document, pane: state, source: source, segmentRef: segment.canonicalRef)
                                }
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

    private func loadLeft() async {
        let request = leftRequestID
        let source = left
        navigationError = nil
        leftVisibleSegment = nil
        await leftPane.load(source)
        guard !Task.isCancelled, leftRequestID == request,
              leftPane.matches(source) else { return }
        leftVisibleSegment = source?.excerpt?.canonicalRef ?? leftPane.document?.segments.first?.id
    }

    private func loadRight() async {
        let request = rightRequestID
        let source = right
        navigationError = nil
        rightVisibleSegment = nil
        await rightPane.load(source)
        guard !Task.isCancelled, rightRequestID == request,
              rightPane.matches(source) else { return }
        rightVisibleSegment = source?.excerpt?.canonicalRef ?? rightPane.document?.segments.first?.id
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
