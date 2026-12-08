import SwiftUI
import Observation
import PinkhaKit
import TorahInspectorCore

/// One sheet, one immutable original group, and one current saved capture.
/// Authorized reads remain in the original workspace Model.
@MainActor
@Observable
final class PinkhaResearchSourceStudySession: Identifiable {
    let id = UUID()
    let model: PinkhaResearchWorkspaceModel
    private(set) var state = PinkhaResearchSourceStudyState()
    private(set) var isClosed = false
    private let initialRequest: PinkhaResearchSourceStudyState.Request
    private var started = false
    private var loadTask: Task<Void, Never>?
    private var loadRequestID: UUID?

    var presentation: PinkhaResearchSourceStudySession? { isClosed ? nil : self }

    init(model: PinkhaResearchWorkspaceModel) throws {
        self.model = model
        let study = try PinkhaResearchSourceStudy(input: model.topicDocumentsInput())
        var initialState = PinkhaResearchSourceStudyState()
        initialRequest = initialState.begin(study)
        state = initialState
    }

    func start(whileCurrent: @escaping @MainActor () -> Bool) {
        guard !started, !isClosed else { return }
        started = true
        read(initialRequest, whileCurrent: whileCurrent)
    }

    func isCurrent(_ presentation: PinkhaResearchSourceStudyState.Presentation,
                   whileCurrent: @MainActor () -> Bool) -> Bool {
        guard !isClosed, whileCurrent(),
              state.isCurrent(presentationID: presentation.id, sourceID: presentation.source.id),
              let input = state.study?.input else { return false }
        return (try? model.validateTopicDocumentsSnapshot(input)) != nil
    }

    func validate(_ presentation: PinkhaResearchSourceStudyState.Presentation,
                  whileCurrent: @MainActor () -> Bool) async throws {
        try Task.checkCancellation()
        guard isCurrent(presentation, whileCurrent: whileCurrent), let input = state.study?.input else {
            throw CancellationError()
        }
        do {
            try await model.validateTopicDocumentsRead(input)
            try Task.checkCancellation()
            guard isCurrent(presentation, whileCurrent: whileCurrent) else { throw CancellationError() }
        } catch {
            if state.isCurrent(presentationID: presentation.id, sourceID: presentation.source.id) {
                invalidate(error)
            }
            throw error
        }
    }

    func move(_ direction: PinkhaResearchSourceStudyState.Direction,
              from presentation: PinkhaResearchSourceStudyState.Presentation,
              whileCurrent: @escaping @MainActor () -> Bool) {
        guard isCurrent(presentation, whileCurrent: whileCurrent),
              let request = state.move(direction, from: presentation.id) else { return }
        // state.move retired the prior card before creating this Task.
        read(request, whileCurrent: whileCurrent)
    }

    func refresh(_ presentation: PinkhaResearchSourceStudyState.Presentation,
                 whileCurrent: @escaping @MainActor () -> Bool) {
        guard isCurrent(presentation, whileCurrent: whileCurrent),
              let request = state.refresh(from: presentation.id) else { return }
        read(request, whileCurrent: whileCurrent)
    }

    func isCurrent(_ index: PinkhaResearchSourceStudyState.IndexPresentation,
                   whileCurrent: @MainActor () -> Bool) -> Bool {
        guard !isClosed, whileCurrent(), state.isCurrent(indexID: index.id),
              let input = state.study?.input else { return false }
        return (try? model.validateTopicDocumentsSnapshot(input)) != nil
    }

    func showIndex(from presentation: PinkhaResearchSourceStudyState.Presentation,
                   whileCurrent: @MainActor () -> Bool) {
        guard isCurrent(presentation, whileCurrent: whileCurrent),
              state.beginIndex(from: presentation.id) != nil else { return }
        // Old card/reader callbacks have already lost authority synchronously.
        cancelLoad()
    }

    func select(sourceID: UUID, from index: PinkhaResearchSourceStudyState.IndexPresentation,
                whileCurrent: @escaping @MainActor () -> Bool) {
        guard isCurrent(index, whileCurrent: whileCurrent),
              let request = state.select(sourceID: sourceID, from: index.id) else { return }
        read(request, whileCurrent: whileCurrent)
    }

    func returnFromIndex(_ index: PinkhaResearchSourceStudyState.IndexPresentation,
                         whileCurrent: @escaping @MainActor () -> Bool) {
        guard isCurrent(index, whileCurrent: whileCurrent),
              let request = state.returnFromIndex(index.id) else { return }
        // Returning to the origin uses the same original authorized read.
        read(request, whileCurrent: whileCurrent)
    }

    func retry(whileCurrent: @escaping @MainActor () -> Bool) {
        guard !isClosed, whileCurrent(), let request = state.retry() else { return }
        read(request, whileCurrent: whileCurrent)
    }

    /// Called synchronously by the original saved-excerpt view after both its
    /// selected-capture read and our full-group reread. No new reader route.
    func consumeReader(_ presentation: PinkhaResearchSourceStudyState.Presentation,
                       selected: PinkhaCollectedSourceReview.Input,
                       whileCurrent: @MainActor () -> Bool) throws {
        guard isCurrent(presentation, whileCurrent: whileCurrent) else { throw CancellationError() }
        let current = try model.topicDocumentsInput()
        guard try state.consumeReader(from: presentation.id, current: current, selected: selected) else {
            throw CancellationError()
        }
        isClosed = true
        cancelLoad()
    }

    func validateSnapshot() {
        guard !isClosed, let input = state.study?.input else { return }
        do { try model.validateTopicDocumentsSnapshot(input) }
        catch { invalidate(error) }
    }

    func invalidate(_ error: Error) {
        guard !isClosed else { return }
        state.discard(error: error)
        cancelLoad()
    }

    /// A disappearing old card cannot retire its replacement or a pending move.
    /// Closing the sheet itself passes nil and retires the whole session.
    func retire(presentationID: UUID? = nil) {
        if let presentationID, state.presentation?.id != presentationID { return }
        state.discard()
        isClosed = true
        cancelLoad()
    }

    private func read(_ request: PinkhaResearchSourceStudyState.Request,
                      whileCurrent: @escaping @MainActor () -> Bool) {
        cancelLoad()
        guard !isClosed, state.isCurrent(request), let input = state.study?.input else { return }
        loadRequestID = request.id
        loadTask = Task {
            defer {
                if loadRequestID == request.id {
                    loadRequestID = nil
                    loadTask = nil
                }
            }
            do {
                try Task.checkCancellation()
                guard whileCurrent(), state.isCurrent(request) else { throw CancellationError() }
                try model.validateTopicDocumentsSnapshot(input)
                try await model.validateTopicDocumentsRead(input)
                try Task.checkCancellation()
                guard !isClosed, whileCurrent(), state.isCurrent(request) else { throw CancellationError() }
                let current = try model.topicDocumentsInput()
                _ = try state.complete(request, current: current)
            } catch {
                if state.isCurrent(request) {
                    validateSnapshot()
                    if error is PinkhaResearchTopicDocuments.Failure { invalidate(error) }
                }
                _ = state.fail(error, for: request)
            }
        }
    }

    private func cancelLoad() {
        loadRequestID = nil
        loadTask?.cancel()
        loadTask = nil
    }
}

struct PinkhaResearchSourceStudyView: View {
    let session: PinkhaResearchSourceStudySession
    let isCurrent: @MainActor () -> Bool
    @Environment(\.dismiss) private var dismiss
    @Environment(\.locale) private var locale
    @State private var indexQuery = ""

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }

    var body: some View {
        ZStack {
            if let index = session.state.indexPresentation,
               session.isCurrent(index, whileCurrent: isCurrent) {
                captureIndex(index)
            } else if let presentation = session.state.presentation,
               session.isCurrent(presentation, whileCurrent: isCurrent) {
                PinkhaCollectedSourceReviewView(model: session.model, source: presentation.source,
                    presentation: .init(
                        controls: AnyView(controls(presentation)),
                        isCurrent: { session.isCurrent(presentation, whileCurrent: isCurrent) },
                        validate: { try await session.validate(presentation, whileCurrent: isCurrent) },
                        readerWillOpen: {
                            try session.consumeReader(presentation, selected: $0, whileCurrent: isCurrent)
                        },
                        retry: { session.refresh(presentation, whileCurrent: isCurrent) },
                        retire: { session.retire(presentationID: presentation.id) }))
                    .id(presentation.id)
            } else {
                NavigationStack {
                    List {
                        if session.state.isLoading {
                            ProgressView(tr("בודק את קבוצת המקורות…", "Checking the collected group…"))
                                .accessibilityIdentifier("pinkha-source-study-loading")
                        } else {
                            Section {
                                AnytypeText(session.state.error.map {
                                    PinkhaResearchErrorText.message($0, hebrew: he)
                                } ?? tr("הרצף אינו זמין. סגור ורענן את הלוח לפני פתיחה נוספת.",
                                        "This study is unavailable. Close it and refresh the board before reopening."),
                                    style: .bodyRegular)
                                if session.state.canRetry {
                                    Button(tr("ניסיון נוסף", "Try again")) {
                                        session.retry(whileCurrent: isCurrent)
                                    }
                                    .accessibilityIdentifier("pinkha-source-study-retry")
                                }
                            }
                        }
                    }
                    .listStyle(.insetGrouped)
                    .navigationTitle(tr("קריאת קטעים שמורים", "Read saved excerpts"))
                    .navigationBarTitleDisplayMode(.inline)
                    .toolbar {
                        ToolbarItem(placement: .cancellationAction) {
                            Button(tr("סגירה", "Close")) {
                                session.retire()
                                dismiss()
                            }
                        }
                    }
                }
            }
        }
        .presentationDetents([.medium, .large])
        .task { session.start(whileCurrent: isCurrent) }
        .onChange(of: session.state.indexPresentation?.id) { _, _ in indexQuery = "" }
        .onChange(of: session.model.sourceSnapshotID) { _, _ in session.validateSnapshot() }
        .onChange(of: Data(session.model.groupFilter.utf8)) { _, _ in session.validateSnapshot() }
        .onChange(of: session.model.isLoading) { _, _ in session.validateSnapshot() }
        .onChange(of: session.model.isSaving) { _, _ in session.validateSnapshot() }
        .onReceive(NotificationCenter.default.publisher(for: .torahInspectorRelatedDocumentsAccessDidChange)) {
            guard let sender = $0.object as? TorahInspectorRepository,
                  sender === session.model.inspectorRepository else { return }
            let error = ($0.userInfo?["reason"] as? String)
                .flatMap(TorahRelatedDocumentsAccessError.init(rawValue:)) ?? .invalidated
            session.invalidate(error)
        }
        .onDisappear { session.retire() }
        .accessibilityIdentifier("pinkha-source-study")
    }

    private func captureIndex(_ index: PinkhaResearchSourceStudyState.IndexPresentation) -> some View {
        NavigationStack {
            ScrollViewReader { proxy in
                List {
                    if let study = session.state.study {
                        let sources = study.indexSources(matching: indexQuery)
                        Section {
                            Text(tr("\(study.savedCount) קטעים שמורים מתוך \(study.totalCount) מקורות. בחירה תבדוק מחדש את הקבוצה ואת הרשאת הקריאה.",
                                    "\(study.savedCount) saved excerpts among \(study.totalCount) sources. Selecting one checks the group and read access again."))
                                .foregroundStyle(Color.Text.secondary)
                        }
                        if indexQuery.contains(where: { !$0.isWhitespace }) {
                            Section {
                                Text(tr("\(sources.count) מתוך \(study.totalCount) מקורות",
                                        "\(sources.count) of \(study.totalCount) sources"))
                                    .accessibilityIdentifier("pinkha-source-study-search-count")
                                Button(tr("ניקוי החיפוש", "Clear search")) { indexQuery = "" }
                                    .accessibilityIdentifier("pinkha-source-study-search-clear")
                            } footer: {
                                Text(tr("החיפוש כולל את שמות המקורות, המהדורות והטקסט שנשמר בקבוצה.",
                                        "Search includes source names, editions and text saved in this group."))
                            }
                        }
                        Section {
                            if sources.isEmpty {
                                Text(tr("לא נמצאו מקורות התואמים לחיפוש.",
                                        "No sources match this search."))
                                    .foregroundStyle(Color.Text.secondary)
                                    .accessibilityIdentifier("pinkha-source-study-search-empty")
                            } else {
                                // Filtering preserves original UUIDs and saved positions.
                                // Selection still reads the complete unfiltered group.
                                ForEach(sources) { source in
                                    let position = study.savedIndex(for: source.id)
                                    Button {
                                        session.select(sourceID: source.id, from: index, whileCurrent: isCurrent)
                                    } label: {
                                        indexRow(source, savedIndex: position,
                                                 isOrigin: source.id == index.originSourceID)
                                    }
                                    .disabled(position == nil)
                                    .accessibilityIdentifier(position == nil
                                        ? "pinkha-source-study-link-only-\(source.id.uuidString)"
                                        : "pinkha-source-study-select-\(source.id.uuidString)")
                                }
                            }
                        } header: {
                            Text(tr("המקורות לפי סדר האיסוף", "Sources in collected order"))
                        }
                    }
                }
                .listStyle(.insetGrouped)
                .searchable(text: $indexQuery, placement: .navigationBarDrawer(displayMode: .always),
                            prompt: tr("שם מקור, מהדורה או טקסט שמור", "Source, edition or saved text"))
                .onAppear {
                    if session.state.isCurrent(indexID: index.id) {
                        proxy.scrollTo(index.originSourceID, anchor: .center)
                    }
                }
            }
            .navigationTitle(tr("בחירת קטע שמור", "Choose a saved excerpt"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(tr("חזרה לקטע", "Return to excerpt")) {
                        session.returnFromIndex(index, whileCurrent: isCurrent)
                    }
                    .accessibilityIdentifier("pinkha-source-study-index-return")
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button(tr("סגירה", "Close")) {
                        session.retire()
                        dismiss()
                    }
                }
            }
        }
        .accessibilityIdentifier("pinkha-source-study-index")
    }

    private func indexRow(_ source: PinkhaCollectedSource, savedIndex: Int?, isOrigin: Bool) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack(alignment: .firstTextBaseline) {
                AnytypeText(source.title(prefersHebrew: he), style: .bodyRegular)
                    .fixedSize(horizontal: false, vertical: true)
                if isOrigin {
                    Image(systemName: "bookmark.fill")
                        .accessibilityLabel(tr("הקטע הנוכחי", "Current excerpt"))
                }
            }
            if let savedIndex {
                Text(tr("קטע שמור \(savedIndex + 1)", "Saved excerpt \(savedIndex + 1)"))
                    .font(.caption)
                Text(source.excerpt?.versionTitle
                    ?? tr("שם המהדורה לא נשמר", "Edition title not recorded"))
                    .font(.caption)
            } else {
                Text(tr("קישור ללא טקסט שמור — זמין ברשימת המקורות",
                        "Link without saved text — available in the source list"))
                    .font(.caption)
            }
            Text(source.collectedAt,
                 format: Date.FormatStyle(date: .abbreviated, time: .shortened).locale(locale))
                .font(.caption)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .accessibilityElement(children: .combine)
    }

    private func controls(_ presentation: PinkhaResearchSourceStudyState.Presentation) -> some View {
        Section {
            Text(tr("קטע שמור \(presentation.index + 1) מתוך \(presentation.savedCount)",
                    "Saved excerpt \(presentation.index + 1) of \(presentation.savedCount)"))
                .accessibilityIdentifier("pinkha-source-study-position")
            Button(tr("בחירת קטע מהקבוצה", "Choose an excerpt from the group"), systemImage: "list.bullet") {
                session.showIndex(from: presentation, whileCurrent: isCurrent)
            }
            .accessibilityIdentifier("pinkha-source-study-show-index")
            HStack {
                Button(tr("הקודם", "Previous"), systemImage: "chevron.backward") {
                    session.move(.previous, from: presentation, whileCurrent: isCurrent)
                }
                .disabled(!presentation.canMovePrevious)
                .accessibilityIdentifier("pinkha-source-study-previous")
                Spacer()
                Button(tr("הבא", "Next"), systemImage: "chevron.forward") {
                    session.move(.next, from: presentation, whileCurrent: isCurrent)
                }
                .disabled(!presentation.canMoveNext)
                .accessibilityIdentifier("pinkha-source-study-next")
            }
            .buttonStyle(.borderless)
        } header: {
            Text(tr("קריאת הקטעים השמורים בקבוצה", "Read saved excerpts in this group"))
        } footer: {
            Text(tr("\(presentation.savedCount) קטעים שמורים מתוך \(presentation.totalCount) מקורות בקבוצה. \(presentation.linkOnlyCount) קישורים ללא טקסט שמור נפתחים מרשימת המקורות.",
                    "\(presentation.savedCount) saved excerpts among \(presentation.totalCount) collected sources. \(presentation.linkOnlyCount) links without saved text can be opened from the source list."))
        }
    }
}
