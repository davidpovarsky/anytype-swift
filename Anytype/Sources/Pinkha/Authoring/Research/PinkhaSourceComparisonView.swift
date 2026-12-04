import SwiftUI
import PinkhaKit
import TorahInspectorCore

/// Uses the same Inspector repository and its request cache as the editor's reader.
struct PinkhaSourceComparisonView: View {
    let sources: [PinkhaCollectedSource]
    let repository: TorahInspectorRepository
    let openSource: (TorahInspectorSelection) -> Void
    @Environment(\.locale) private var locale
    @Environment(\.dismiss) private var dismiss
    @State private var leftID: UUID?
    @State private var rightID: UUID?
    @State private var leftDocument: TorahTextDocument?
    @State private var rightDocument: TorahTextDocument?
    @State private var leftVisibleSegment: String?
    @State private var rightVisibleSegment: String?
    @State private var synchronizesScroll = false
    @State private var error: Error?
    @State private var isLoading = false
    @State private var retryGeneration = 0
    @State private var loadedRequestID: String?

    init(sources: [PinkhaCollectedSource], repository: TorahInspectorRepository,
         openSource: @escaping (TorahInspectorSelection) -> Void) {
        self.sources = sources
        self.repository = repository
        self.openSource = openSource
        _leftID = State(initialValue: sources.first?.id)
        _rightID = State(initialValue: sources.dropFirst().first?.id)
    }

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }
    private var left: PinkhaCollectedSource? { sources.first { $0.id == leftID } }
    private var right: PinkhaCollectedSource? { sources.first { $0.id == rightID } }
    private var requestID: String {
        "\(leftID?.uuidString ?? "")|\(rightID?.uuidString ?? "")|\(retryGeneration)"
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
                    sourcePicker(selection: $leftID, label: tr("מקור ראשון", "First source"))
                    Spacer()
                    sourcePicker(selection: $rightID, label: tr("מקור שני", "Second source"))
                }
                .padding()
                if isLoading { ProgressView().padding() }
                if let error {
                    VStack {
                        Text(PinkhaResearchErrorText.message(error, hebrew: he))
                        Button(tr("נסה שוב", "Retry")) { retryGeneration += 1 }
                    }.padding()
                }
                GeometryReader { geometry in
                    if geometry.size.width >= 700 {
                        HStack(spacing: 0) {
                            pane(document: leftDocument, source: left, visible: $leftVisibleSegment)
                            Divider()
                            pane(document: rightDocument, source: right, visible: $rightVisibleSegment)
                        }
                    } else {
                        VStack(spacing: 0) {
                            pane(document: leftDocument, source: left, visible: $leftVisibleSegment)
                            Divider()
                            pane(document: rightDocument, source: right, visible: $rightVisibleSegment)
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
            .task(id: requestID) { await load() }
            .onChange(of: leftVisibleSegment) { _, id in
                if synchronizesScroll, let id, rightDocument?.segments.contains(where: { $0.id == id }) == true,
                   rightVisibleSegment != id { rightVisibleSegment = id }
            }
            .onChange(of: rightVisibleSegment) { _, id in
                if synchronizesScroll, let id, leftDocument?.segments.contains(where: { $0.id == id }) == true,
                   leftVisibleSegment != id { leftVisibleSegment = id }
            }
            .accessibilityIdentifier("pinkha-source-comparison")
        }
    }

    private func sourcePicker(selection: Binding<UUID?>, label: String) -> some View {
        Picker(label, selection: selection) {
            ForEach(sources) { source in
                Text(source.title(prefersHebrew: he)).tag(Optional(source.id))
            }
        }
        .pickerStyle(.menu)
        .accessibilityLabel(label)
    }

    @ViewBuilder
    private func pane(document: TorahTextDocument?, source: PinkhaCollectedSource?,
                      visible: Binding<String?>) -> some View {
        if let document {
            VStack(alignment: .leading, spacing: 8) {
                Button {
                    open(document: document, source: source, segmentRef: visible.wrappedValue)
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
                                    open(document: document, source: source, segmentRef: segment.canonicalRef)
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
        } else {
            Color.clear.frame(maxWidth: .infinity, maxHeight: .infinity)
                .accessibilityHidden(true)
        }
    }

    private func load() async {
        guard let left, let right else { return }
        let generation = requestID
        isLoading = true
        loadedRequestID = nil
        error = nil
        leftDocument = nil
        rightDocument = nil
        defer { if requestID == generation { isLoading = false } }
        do {
            // The original repository coalesces identical references across both panes.
            async let first = document(for: left)
            async let second = document(for: right)
            let documents = try await (first, second)
            try Task.checkCancellation()
            guard requestID == generation else { return }
            leftDocument = documents.0
            rightDocument = documents.1
            loadedRequestID = generation
            leftVisibleSegment = left.excerpt?.canonicalRef ?? documents.0.segments.first?.id
            rightVisibleSegment = right.excerpt?.canonicalRef ?? documents.1.segments.first?.id
            if !hasAlignedSegments { synchronizesScroll = false }
        } catch is CancellationError {
        } catch {
            guard requestID == generation else { return }
            self.error = error
        }
    }

    private func open(document: TorahTextDocument, source: PinkhaCollectedSource?,
                      segmentRef: String?) {
        do {
            guard loadedRequestID == requestID, let source else {
                throw PinkhaResearchError.missingItem
            }
            let selection = try source.readingSelection(document: document,
                                                       preferredSegmentRef: segmentRef)
            openSource(selection)
            dismiss()
        } catch { self.error = error }
    }

    private func document(for source: PinkhaCollectedSource) async throws -> TorahTextDocument {
        if let captured = source.capturedDocument { return captured }
        return try await repository.document(for: source.selection)
    }
}
