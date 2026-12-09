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
    private(set) var navigation: PinkhaResearchExcerptFindNavigationSession?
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
            retireNavigation()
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

    func showMatches(from presentation: PinkhaResearchExcerptFindState.Presentation,
                     whileCurrent: @escaping @MainActor () -> Bool) {
        guard !Task.isCancelled, isCurrent(presentation, whileCurrent: whileCurrent) else { return }
        do {
            guard let result = state.result,
                  let origin = try state.beginNavigation(from: presentation.id, current: currentContext()) else { return }
            cancelWork()
            navigation = try PinkhaResearchExcerptFindNavigationSession(result: result, origin: origin,
                boundary: .init(
                    isCurrent: { [weak self] in
                        self?.isCurrentNavigation(origin, whileCurrent: whileCurrent) == true
                    },
                    validateSnapshot: { [weak self] input in
                        guard let self else { throw CancellationError() }
                        try self.model.validateTopicDocumentsSnapshot(input)
                    },
                    read: { [weak self] input in
                        guard let self else { throw CancellationError() }
                        try await self.model.validateTopicDocumentsRead(input)
                    },
                    currentContext: { [weak self] in
                        guard let self else { throw CancellationError() }
                        return try self.currentContext()
                    },
                    restore: { [weak self] current, matchID in
                        guard let self, self.isCurrentNavigation(origin, whileCurrent: whileCurrent) else {
                            throw CancellationError()
                        }
                        do {
                            guard try self.state.resume(origin, selecting: matchID, current: current) else {
                                throw CancellationError()
                            }
                            self.navigation = nil
                        } catch {
                            self.invalidate(error)
                            throw error
                        }
                    },
                    open: { [weak self] current, selection in
                        guard let self, self.isCurrentNavigation(origin, whileCurrent: whileCurrent) else {
                            throw CancellationError()
                        }
                        do {
                            guard try self.state.consumeNavigation(origin, current: current) else {
                                throw CancellationError()
                            }
                            self.isClosed = true
                            self.navigation = nil
                            self.cancelWork()
                            self.model.openSource(selection)
                        } catch {
                            self.invalidate(error)
                            throw error
                        }
                    },
                    invalidate: { [weak self] error in
                        guard let self, self.state.isCurrent(navigationID: origin.id) else { return }
                        self.invalidate(error)
                    }))
        } catch { invalidate(error) }
    }

    private func isCurrentNavigation(_ origin: PinkhaResearchExcerptFindState.NavigationOrigin,
                                     whileCurrent: @MainActor () -> Bool) -> Bool {
        !isClosed && whileCurrent() && state.isCurrent(navigationID: origin.id)
            && origin.context.query.utf8.elementsEqual(query.utf8)
            && origin.context.localeIdentifier.utf8.elementsEqual(localeIdentifier.utf8)
    }

    private func retireNavigation() {
        navigation?.retire()
        navigation = nil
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
        retireNavigation()
        state.discard(error: error)
        cancelWork()
    }

    /// An old review disappearing after Next, query editing or a new search
    /// cannot close its replacement. Sheet dismissal passes nil.
    func retire(presentationID: UUID? = nil) {
        if let presentationID, state.presentation?.id != presentationID { return }
        retireNavigation()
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

/// The production result navigator supplies the unchanged native group read and
/// original parent restore/open operations through this single tested boundary.
@MainActor
struct PinkhaResearchExcerptFindNavigationBoundary {
    let isCurrent: @MainActor () -> Bool
    let validateSnapshot: @MainActor (PinkhaResearchExcerptFind.Input) throws -> Void
    let read: @MainActor (PinkhaResearchExcerptFind.Input) async throws -> Void
    let currentContext: @MainActor () throws -> PinkhaResearchExcerptFind.Context
    let restore: @MainActor (PinkhaResearchExcerptFind.Context, PinkhaResearchExcerptFind.MatchID) throws -> Void
    let open: @MainActor (PinkhaResearchExcerptFind.Context, TorahInspectorSelection) throws -> Void
    let invalidate: @MainActor (Error) -> Void
}

@MainActor
@Observable
final class PinkhaResearchExcerptFindNavigationSession: Identifiable {
    typealias State = PinkhaResearchExcerptFindNavigationState
    let id: UUID
    private(set) var state: State
    private let boundary: PinkhaResearchExcerptFindNavigationBoundary
    private var operation = UUID()
    private var task: Task<Void, Never>?

    init(result: PinkhaResearchExcerptFind,
         origin: PinkhaResearchExcerptFindState.NavigationOrigin,
         boundary: PinkhaResearchExcerptFindNavigationBoundary) throws {
        id = origin.id
        state = try State(result: result, origin: origin)
        self.boundary = boundary
    }

    var isLive: Bool {
        !state.isRetired && boundary.isCurrent()
            && (try? boundary.validateSnapshot(state.result.context.input)) != nil
    }

    @discardableResult
    func select(_ matchID: PinkhaResearchExcerptFind.MatchID) -> Task<Void, Never>? {
        guard !Task.isCancelled, checkAdmission(), let request = state.beginSelection(matchID) else { return nil }
        return perform(request)
    }

    @discardableResult
    func compare(_ matchID: PinkhaResearchExcerptFind.MatchID) -> Task<Void, Never>? {
        guard !Task.isCancelled, checkAdmission(), let request = state.beginCompare(matchID) else { return nil }
        return perform(request)
    }

    @discardableResult
    func returnToOccurrence() -> Task<Void, Never>? {
        guard !Task.isCancelled, checkAdmission(), let request = state.beginReturn() else { return nil }
        return perform(request)
    }

    func recordReader(_ selection: TorahInspectorSelection, childID: UUID) {
        guard !Task.isCancelled, checkAdmission() else { return }
        _ = state.recordReader(selection, pairID: childID)
    }

    func hideChild(_ childID: UUID) { state.hide(childID) }

    @discardableResult
    func childDidDismiss(_ childID: UUID) -> Task<Void, Never>? {
        guard !Task.isCancelled, checkAdmission(), let request = state.didDismiss(childID) else { return nil }
        return perform(request)
    }

    func retire(error: Error? = nil) {
        cancelTask()
        state.retire(error: error)
    }

    private func checkAdmission() -> Bool {
        guard !state.isRetired else { return false }
        guard boundary.isCurrent() else { retire(); return false }
        do {
            try boundary.validateSnapshot(state.result.context.input)
            try state.result.validate(boundary.currentContext())
            return true
        } catch {
            retire(error: error)
            boundary.invalidate(error)
            return false
        }
    }

    @discardableResult
    private func perform(_ request: State.Request) -> Task<Void, Never> {
        cancelTask()
        operation = request.id
        let input = state.result.context.input
        let pending = Task { @MainActor [weak self] in
            guard let self else { return }
            defer { if operation == request.id { task = nil } }
            do {
                try Task.checkCancellation()
                guard boundary.isCurrent(), state.isCurrent(request) else { throw CancellationError() }
                try boundary.validateSnapshot(input)
                try state.result.validate(boundary.currentContext())
                try await boundary.read(input)
                try Task.checkCancellation()
                guard operation == request.id, boundary.isCurrent(), state.isCurrent(request) else {
                    throw CancellationError()
                }
                try boundary.validateSnapshot(input)
                let current = try boundary.currentContext()
                // No suspension after complete witness validation and before the
                // original parent restore or its consumed-once reader callback.
                switch request.action {
                case .compare:
                    _ = try state.completeCompare(request, current: current)
                case .select, .returnToOrigin:
                    if let matchID = try state.completeSelection(request, current: current) {
                        try boundary.restore(current, matchID)
                    }
                case .openReader:
                    if let selection = try state.consumeReader(request, current: current) {
                        try boundary.open(current, selection)
                    }
                }
            } catch {
                guard operation == request.id else { return }
                guard boundary.isCurrent() else { retire(); return }
                if state.isRetired {
                    boundary.invalidate(error)
                    return
                }
                do {
                    try boundary.validateSnapshot(input)
                    try state.result.validate(boundary.currentContext())
                } catch {
                    retire(error: error)
                    boundary.invalidate(error)
                    return
                }
                _ = state.fail(error, for: request)
                if state.isRetired { boundary.invalidate(error) }
            }
        }
        task = pending
        return pending
    }

    private func cancelTask() {
        operation = UUID()
        task?.cancel()
        task = nil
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
            if let navigation = session.navigation {
                PinkhaResearchExcerptFindNavigator(session: navigation,
                    repository: session.model.inspectorRepository,
                    closeFind: { session.retire(); dismiss() })
                    .id(navigation.id)
            } else if let presentation = session.state.presentation,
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
            Button(tr("כל המופעים והשוואה", "All occurrences and comparison"), systemImage: "list.bullet") {
                session.showMatches(from: presentation, whileCurrent: isCurrent)
            }
            .accessibilityIdentifier("pinkha-excerpt-find-show-results")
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


/// The original ExcerptFind sheet owns the result navigator. Only the unchanged
/// comparison renderer is a child sheet, with an actual matching dismissal ID.
private struct PinkhaResearchExcerptFindNavigator: View {
    let session: PinkhaResearchExcerptFindNavigationSession
    let repository: TorahInspectorRepository
    let closeFind: @MainActor () -> Void
    @Environment(\.locale) private var locale
    @State private var displayedChildID: UUID?

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }

    var body: some View {
        NavigationStack {
            List {
                Section {
                    Text(tr("חזרה למופע \(session.state.origin.index + 1) מתוך \(session.state.result.matches.count)",
                            "Return to occurrence \(session.state.origin.index + 1) of \(session.state.result.matches.count)"))
                        .accessibilityIdentifier("pinkha-excerpt-find-origin")
                    Text(session.state.result.context.query)
                        .textSelection(.enabled)
                        .accessibilityIdentifier("pinkha-excerpt-find-retained-query")
                    Text(tr("בחר מופע לקריאה, או השווה את הלכידה המקורית ללכידה אחרת שבה נמצא הביטוי. החזרה תבדוק מחדש את הקבוצה ואת הרשאת הקריאה.",
                            "Choose an occurrence to read, or compare the original capture with another capture containing the phrase. Returning checks the group and read access again."))
                        .foregroundStyle(Color.Text.secondary)
                }
                if let error = session.state.error {
                    Section {
                        AnytypeText(PinkhaResearchErrorText.message(error, hebrew: he), style: .bodyRegular)
                            .accessibilityIdentifier("pinkha-excerpt-find-navigation-error")
                        Text(tr("הכרטיס הישן אינו מורשה. בחירה או חזרה ינסו רק בדיקת קריאה חדשה.",
                                "The old card is not authorized. Choosing or returning performs only a fresh read check."))
                            .foregroundStyle(Color.Text.secondary)
                    }
                }
                if session.state.isLoading {
                    ProgressView(tr("בודק את קבוצת המקורות…", "Checking the collected group…"))
                        .accessibilityIdentifier("pinkha-excerpt-find-navigation-loading")
                }
                Section {
                    ForEach(session.state.result.matches) { match in
                        if let source = session.state.result.context.input.source(for: match.id.sourceID) {
                            VStack(alignment: .leading, spacing: 8) {
                                HStack(alignment: .firstTextBaseline) {
                                    AnytypeText(source.title(prefersHebrew: he), style: .bodyRegular)
                                        .fixedSize(horizontal: false, vertical: true)
                                    if match.id == session.state.origin.matchID {
                                        Image(systemName: "bookmark.fill")
                                            .accessibilityLabel(tr("המופע המקורי", "Origin occurrence"))
                                    }
                                }
                                Text(tr("מקור \(match.sourceIndex + 1), מופע \(match.id.occurrence + 1)",
                                        "Source \(match.sourceIndex + 1), occurrence \(match.id.occurrence + 1)"))
                                    .font(.caption)
                                Text(source.excerpt?.versionTitle
                                    ?? tr("שם המהדורה לא נשמר", "Edition title not recorded"))
                                    .font(.caption)
                                snippet(match.snippet)
                                    .fixedSize(horizontal: false, vertical: true)
                                    .textSelection(.enabled)
                                HStack {
                                    Button(tr("פתיחת המופע", "Open occurrence")) { session.select(match.id) }
                                        .disabled(!session.isLive || !session.state.canChoose)
                                        .accessibilityIdentifier("pinkha-excerpt-find-select-\(match.id.sourceID.uuidString)-\(match.id.occurrence)")
                                    Spacer()
                                    if session.state.canCompare(match.id) {
                                        Button(tr("השוואה למקור", "Compare with origin"),
                                               systemImage: "rectangle.split.2x1") { session.compare(match.id) }
                                            .disabled(!session.isLive || !session.state.canChoose)
                                            .accessibilityIdentifier("pinkha-excerpt-find-compare-\(match.id.sourceID.uuidString)-\(match.id.occurrence)")
                                    } else {
                                        Text(tr("אותה לכידה", "Same capture"))
                                            .font(.caption)
                                            .foregroundStyle(Color.Text.secondary)
                                    }
                                }
                                .buttonStyle(.borderless)
                            }
                            .padding(.vertical, 4)
                        }
                    }
                } header: {
                    Text(tr("המופעים לפי סדר האיסוף", "Occurrences in collected order"))
                } footer: {
                    VStack(alignment: .leading, spacing: 4) {
                        if session.state.result.isTruncated {
                            Text(tr("מוצגים \(PinkhaResearchExcerptFind.maximumMatches) המופעים הראשונים; נמצאו נוספים. צמצם את החיפוש.",
                                    "Showing the first \(PinkhaResearchExcerptFind.maximumMatches) occurrences; further matches exist. Refine the search."))
                        }
                        Text(tr("ההשוואה מציגה את הלכידות המלאות. טווח המופע מתייחס לטקסט השמור בלבד. כל הקבוצה, לרבות מקורות ללא התאמה או ללא טקסט, משתתפת בבדיקת הקריאה.",
                                "Comparison uses complete captures. Occurrence ranges refer only to saved text. The full group, including nonmatching sources and links without text, participates in the read check."))
                    }
                }
            }
            .listStyle(.insetGrouped)
            .navigationTitle(tr("תוצאות והשוואה", "Results and comparison"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(tr("חזרה למופע", "Return to occurrence")) { session.returnToOccurrence() }
                        .disabled(!session.isLive || !session.state.canReturn)
                        .accessibilityIdentifier("pinkha-excerpt-find-return")
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button(tr("סגירה", "Close"), action: closeFind)
                        .accessibilityIdentifier("pinkha-excerpt-find-navigation-close")
                }
            }
        }
        .sheet(item: Binding(
            get: { session.state.presentedPair },
            set: { value in
                if value == nil, let pair = session.state.pair { session.hideChild(pair.id) }
            }), onDismiss: {
                guard let childID = displayedChildID else { return }
                displayedChildID = nil
                session.childDidDismiss(childID)
            }) { pair in
                PinkhaSourceComparisonView(sources: pair.sources, repository: repository,
                    openSource: { session.recordReader($0, childID: pair.id) })
                    .id(pair.id)
                    .onAppear { displayedChildID = pair.id }
            }
        .accessibilityIdentifier("pinkha-excerpt-find-navigator")
    }

    private func snippet(_ value: PinkhaResearchExcerptFind.Snippet) -> Text {
        Text((value.omittedBefore ? "…" : "") + value.before)
            + Text(value.matched).bold()
            + Text(value.after + (value.omittedAfter ? "…" : ""))
    }
}
