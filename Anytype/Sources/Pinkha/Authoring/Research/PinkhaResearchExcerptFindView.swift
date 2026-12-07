import SwiftUI
import Observation
import PinkhaKit
import TorahInspectorCore

@MainActor
@Observable
final class PinkhaResearchExcerptFindSession: Identifiable {
    let id = UUID()
    let model: PinkhaResearchWorkspaceModel
    let savedSourceCount: Int
    let totalSourceCount: Int
    private(set) var query = ""
    private(set) var localeIdentifier: String
    private(set) var state = PinkhaResearchExcerptFindState()
    private(set) var isClosed = false
    private let input: PinkhaResearchExcerptFind.Input
    private var workTask: Task<Void, Never>?
    private var workID: UUID?

    var presentation: PinkhaResearchExcerptFindSession? { isClosed ? nil : self }

    init(model: PinkhaResearchWorkspaceModel, localeIdentifier: String) throws {
        let input = try model.topicDocumentsInput()
        self.model = model
        self.input = input
        self.localeIdentifier = localeIdentifier
        savedSourceCount = input.sources.filter { $0.excerpt != nil }.count
        totalSourceCount = input.sources.count
    }

    func setQuery(_ value: String) {
        guard !isClosed, !query.utf8.elementsEqual(value.utf8) else { return }
        invalidate()
        query = value
    }

    func setLocale(_ value: String) {
        guard !isClosed, !localeIdentifier.utf8.elementsEqual(value.utf8) else { return }
        invalidate()
        localeIdentifier = value
    }

    func search(whileCurrent: @escaping @MainActor () -> Bool) {
        guard !isClosed, whileCurrent() else { return }
        do {
            let context = try currentContext()
            guard context.input == input else { throw PinkhaResearchExcerptFind.Failure.changedInput }
            let request = state.begin(context)
            cancelWork()
            workID = request.id
            workTask = Task {
                defer { finishWork(request.id) }
                do {
                    try Task.checkCancellation()
                    guard whileCurrent(), state.isCurrent(request) else { throw CancellationError() }
                    try await model.validateTopicDocumentsRead(input)
                    try Task.checkCancellation()
                    guard !isClosed, whileCurrent(), state.isCurrent(request) else { throw CancellationError() }
                    let worker = Task.detached(priority: .userInitiated) {
                        try PinkhaResearchExcerptFind(context: context)
                    }
                    let result = try await withTaskCancellationHandler {
                        try await worker.value
                    } onCancel: {
                        worker.cancel()
                    }
                    try Task.checkCancellation()
                    guard !isClosed, whileCurrent(), state.isCurrent(request) else { throw CancellationError() }
                    _ = try state.complete(result, for: request, current: currentContext())
                } catch {
                    _ = state.fail(error, for: request)
                }
            }
        } catch {
            invalidate(error)
        }
    }

    func isCurrent(_ presentation: PinkhaResearchExcerptFindState.Presentation,
                   whileCurrent: @MainActor () -> Bool) -> Bool {
        guard !isClosed, whileCurrent(),
              state.isCurrent(presentationID: presentation.id, sourceID: presentation.source.id),
              let context = state.context,
              context.query.utf8.elementsEqual(query.utf8),
              context.localeIdentifier.utf8.elementsEqual(localeIdentifier.utf8) else { return false }
        return (try? model.validateTopicDocumentsSnapshot(input)) != nil
    }

    func validate(_ presentation: PinkhaResearchExcerptFindState.Presentation,
                  whileCurrent: @MainActor () -> Bool) async throws {
        try Task.checkCancellation()
        guard isCurrent(presentation, whileCurrent: whileCurrent) else { throw CancellationError() }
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

    func move(_ direction: PinkhaResearchExcerptFindState.Direction,
              from presentation: PinkhaResearchExcerptFindState.Presentation,
              whileCurrent: @escaping @MainActor () -> Bool) {
        guard isCurrent(presentation, whileCurrent: whileCurrent) else { return }
        do {
            guard let request = try state.move(direction, from: presentation.id, current: currentContext()) else { return }
            read(request, whileCurrent: whileCurrent)
        } catch { invalidate(error) }
    }

    func refresh(_ presentation: PinkhaResearchExcerptFindState.Presentation,
                 whileCurrent: @escaping @MainActor () -> Bool) {
        guard isCurrent(presentation, whileCurrent: whileCurrent) else { return }
        do {
            guard let request = try state.refresh(from: presentation.id, current: currentContext()) else { return }
            read(request, whileCurrent: whileCurrent)
        } catch { invalidate(error) }
    }

    /// The unchanged saved-excerpt view has just performed its selected-capture
    /// read and our full-group read. No await follows this one-use authority check.
    func consumeReader(_ presentation: PinkhaResearchExcerptFindState.Presentation,
                       selected: PinkhaCollectedSourceReview.Input,
                       whileCurrent: @MainActor () -> Bool) throws {
        guard isCurrent(presentation, whileCurrent: whileCurrent) else { throw CancellationError() }
        do {
            guard try state.consumeReader(from: presentation.id, current: currentContext(), selected: selected) else {
                throw CancellationError()
            }
            isClosed = true
            cancelWork()
        } catch {
            if state.isCurrent(presentationID: presentation.id, sourceID: presentation.source.id) {
                invalidate(error)
            }
            throw error
        }
    }

    func validateSnapshot() {
        guard !isClosed else { return }
        do { try model.validateTopicDocumentsSnapshot(input) }
        catch { invalidate(error) }
    }

    func invalidate(_ error: Error? = nil) {
        guard !isClosed else { return }
        state.discard(error: error)
        cancelWork()
    }

    /// An old review disappearing after Next, query editing or a new search
    /// cannot close its replacement. Sheet dismissal passes nil.
    func retire(presentationID: UUID? = nil) {
        if let presentationID, state.presentation?.id != presentationID { return }
        state.discard()
        isClosed = true
        cancelWork()
    }

    private func currentContext() throws -> PinkhaResearchExcerptFind.Context {
        try .init(input: model.topicDocumentsInput(), query: query, localeIdentifier: localeIdentifier)
    }

    private func read(_ request: PinkhaResearchExcerptFindState.ReadRequest,
                      whileCurrent: @escaping @MainActor () -> Bool) {
        cancelWork()
        guard !isClosed, state.isCurrent(request) else { return }
        workID = request.id
        workTask = Task {
            defer { finishWork(request.id) }
            do {
                try Task.checkCancellation()
                guard whileCurrent(), state.isCurrent(request) else { throw CancellationError() }
                try await model.validateTopicDocumentsRead(input)
                try Task.checkCancellation()
                guard !isClosed, whileCurrent(), state.isCurrent(request) else { throw CancellationError() }
                _ = try state.complete(request, current: currentContext())
            } catch {
                _ = state.fail(error, for: request)
            }
        }
    }

    private func finishWork(_ id: UUID) {
        if workID == id {
            workID = nil
            workTask = nil
        }
    }

    private func cancelWork() {
        workID = nil
        workTask?.cancel()
        workTask = nil
    }
}

struct PinkhaResearchExcerptFindView: View {
    let session: PinkhaResearchExcerptFindSession
    let isCurrent: @MainActor () -> Bool
    @Environment(\.dismiss) private var dismiss
    @Environment(\.locale) private var locale

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }

    var body: some View {
        ZStack {
            if let presentation = session.state.presentation,
               session.isCurrent(presentation, whileCurrent: isCurrent) {
                PinkhaCollectedSourceReviewView(model: session.model, source: presentation.source,
                    presentation: .init(
                        controls: AnyView(matchControls(presentation)),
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
                        Section {
                            if session.state.isLoading {
                                ProgressView(tr("בודק את הקבוצה ומחפש בקטעים…",
                                                "Checking the group and searching saved excerpts…"))
                                    .accessibilityIdentifier("pinkha-excerpt-find-loading")
                            } else if let error = session.state.error {
                                AnytypeText(message(error), style: .bodyRegular)
                                    .accessibilityIdentifier("pinkha-excerpt-find-error")
                            } else if let result = session.state.result, result.matches.isEmpty {
                                AnytypeText(tr("לא נמצאו מופעים בקטעים השמורים.",
                                               "No occurrences were found in the saved excerpts."), style: .bodyRegular)
                                    .accessibilityIdentifier("pinkha-excerpt-find-empty")
                            } else {
                                AnytypeText(tr("הקלד מילה או ביטוי כדי לעבור בין המופעים בקטעים שנשמרו בקבוצה.",
                                               "Enter a word or phrase to navigate its occurrences in this group's saved excerpts."),
                                            style: .bodyRegular)
                            }
                        } footer: {
                            coverage
                        }
                    }
                    .listStyle(.insetGrouped)
                    .navigationTitle(tr("חיפוש בקטעים שמורים", "Find in saved excerpts"))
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
        // The field stays in one stable host when an old review is retired.
        // Editing never needs to leave a stale review authorized to preserve focus.
        .safeAreaInset(edge: .bottom, spacing: 0) { searchControls }
        .presentationDetents([.medium, .large])
        .onChange(of: locale.identifier) { _, identifier in session.setLocale(identifier) }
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
        .accessibilityIdentifier("pinkha-excerpt-find")
    }

    private var searchControls: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                TextField(tr("מילה או ביטוי בקטע השמור", "Word or phrase in saved text"),
                          text: Binding(get: { session.query }, set: { session.setQuery($0) }))
                    .textFieldStyle(.roundedBorder)
                    .textInputAutocapitalization(.never)
                    .autocorrectionDisabled()
                    .submitLabel(.search)
                    .onSubmit { session.search(whileCurrent: isCurrent) }
                    .accessibilityIdentifier("pinkha-excerpt-find-query")
                Button(tr("חיפוש", "Find")) { session.search(whileCurrent: isCurrent) }
                    .disabled(PinkhaResearchExcerptFind.normalizedQuery(session.query).isEmpty
                              || session.state.isLoading || session.model.isLoading || session.model.isSaving)
                    .accessibilityIdentifier("pinkha-excerpt-find-submit")
            }
            Text(tr("החיפוש מתעלם מהבדלי אותיות גדולות וניקוד. הוא חל על הקטעים השמורים בקבוצה.",
                    "Case and diacritics are ignored. Search covers this group's saved excerpts."))
                .font(.caption)
                .foregroundStyle(Color.Text.secondary)
        }
        .padding(.horizontal)
        .padding(.vertical, 10)
        .background(Color.Background.primary)
    }

    private func matchControls(_ presentation: PinkhaResearchExcerptFindState.Presentation) -> some View {
        Section {
            Text(tr("מופע \(presentation.index + 1) מתוך \(presentation.matchCount)",
                    "Occurrence \(presentation.index + 1) of \(presentation.matchCount)"))
                .accessibilityIdentifier("pinkha-excerpt-find-position")
            snippet(presentation.match.snippet)
                .textSelection(.enabled)
                .fixedSize(horizontal: false, vertical: true)
                .accessibilityIdentifier("pinkha-excerpt-find-context")
            HStack {
                Button(tr("הקודם", "Previous"), systemImage: "chevron.backward") {
                    session.move(.previous, from: presentation, whileCurrent: isCurrent)
                }
                .disabled(!presentation.canMovePrevious)
                .accessibilityIdentifier("pinkha-excerpt-find-previous")
                Spacer()
                Button(tr("הבא", "Next"), systemImage: "chevron.forward") {
                    session.move(.next, from: presentation, whileCurrent: isCurrent)
                }
                .disabled(!presentation.canMoveNext)
                .accessibilityIdentifier("pinkha-excerpt-find-next")
            }
            .buttonStyle(.borderless)
        } header: {
            Text(tr("המופע בקטע השמור", "Occurrence in the saved excerpt"))
        } footer: {
            VStack(alignment: .leading, spacing: 4) {
                if presentation.isTruncated {
                    Text(tr("מוצגים \(PinkhaResearchExcerptFind.maximumMatches) המופעים הראשונים; נמצאו מופעים נוספים. צמצם את החיפוש.",
                            "Showing the first \(PinkhaResearchExcerptFind.maximumMatches) occurrences; further matches exist. Refine the search."))
                }
                coverage
            }
        }
    }

    private func snippet(_ value: PinkhaResearchExcerptFind.Snippet) -> Text {
        Text((value.omittedBefore ? "…" : "") + value.before)
            + Text(value.matched).bold()
            + Text(value.after + (value.omittedAfter ? "…" : ""))
    }

    private var coverage: some View {
        Text(tr("\(session.savedSourceCount) קטעים שמורים מתוך \(session.totalSourceCount) מקורות בקבוצה. קישורים ללא טקסט שמור אינם נכללים בחיפוש.",
                "\(session.savedSourceCount) saved excerpts among \(session.totalSourceCount) sources in the group. Links without retained text are not searched."))
    }

    private func message(_ error: Error) -> String {
        if let failure = error as? PinkhaResearchExcerptFind.Failure {
            switch failure {
            case .emptyQuery:
                return tr("הקלד מילה או ביטוי לחיפוש.", "Enter a word or phrase to find.")
            case .noSavedExcerpts:
                return tr("אין בקבוצה קטעים שמורים לחיפוש.", "This group has no saved excerpts to search.")
            case .zeroLengthMatch:
                return tr("הזן ביטוי הכולל אות או סימן לחיפוש.", "Enter a searchable letter or symbol.")
            case .changedInput, .changedPresentation, .invalidPosition:
                return tr("החיפוש אינו עדכני. סגור ורענן את הלוח לפני פתיחה נוספת.",
                          "This search is no longer current. Close it and refresh the board before reopening.")
            }
        }
        return PinkhaResearchErrorText.message(error, hebrew: he)
    }
}
