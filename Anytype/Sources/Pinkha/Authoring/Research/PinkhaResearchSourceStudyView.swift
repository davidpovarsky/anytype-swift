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

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }

    var body: some View {
        ZStack {
            if let presentation = session.state.presentation,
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

    private func controls(_ presentation: PinkhaResearchSourceStudyState.Presentation) -> some View {
        Section {
            Text(tr("קטע שמור \(presentation.index + 1) מתוך \(presentation.savedCount)",
                    "Saved excerpt \(presentation.index + 1) of \(presentation.savedCount)"))
                .accessibilityIdentifier("pinkha-source-study-position")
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
