import SwiftUI
import Observation
import PinkhaKit

/// Presentation-only coordinator for a captured filtered set. The original
/// question reader, editor, repository and native write owner remain unchanged.
@Observable
@MainActor
final class PinkhaResearchQuestionStudySession {
    struct Presentation: Identifiable { let id: UUID }

    let model: PinkhaResearchWorkspaceModel
    private(set) var state: PinkhaResearchQuestionStudy
    private(set) var error: Error?
    private var task: Task<Void, Never>?
    private var taskID: UUID?
    private var closedReviewID: UUID?

    init(model: PinkhaResearchWorkspaceModel, state: PinkhaResearchQuestionStudy) {
        self.model = model
        self.state = state
    }

    var presentation: Presentation? { state.visibleReviewID.map { Presentation(id: $0) } }
    var isClosed: Bool { state.phase == .retired && closedReviewID == state.reviewID }
    var isCurrent: Bool {
        !state.needsRefresh && state.phase != .retired
            && (try? model.validateQuestionStudySnapshot(scope: state.scope, snapshotID: state.snapshotID)) != nil
    }
    var isBusy: Bool { state.phase != .reviewing }

    func hideReview(_ presentationID: UUID) {
        state.hideReview(presentationID)
        if state.phase == .retired { task?.cancel(); task = nil; taskID = nil }
    }

    func perform(_ kind: PinkhaResearchQuestionStudy.ActionKind) {
        guard isCurrent, kind != .edit || model.canEdit(),
              let request = state.begin(kind) else { return }
        error = nil
        taskID = request.id
        task = Task {
            defer {
                if taskID == request.id { task = nil; taskID = nil }
            }
            do {
                try await model.validateQuestionStudyAction(request)
                try Task.checkCancellation()
                if kind == .edit && !model.canEdit() { throw PinkhaResearchError.readOnly }
                guard state.accept(request) else { return }
                if kind == .open {
                    // The same original host/coordinator route as the question row.
                    model.openQuestion(request.target.question)
                }
            } catch {
                if state.fail(request) { self.error = error }
            }
        }
    }

    // Each card callback retains its own content identity. Returning from an
    // index to the same UUID/snapshot cannot revive the old card's callbacks.
    func performFromReview(_ kind: PinkhaResearchQuestionStudy.ActionKind, contentID: UUID) {
        guard acceptsReviewCallback(contentID) else { return }
        perform(kind)
    }

    func refreshFromReview(contentID: UUID) {
        guard acceptsReviewCallback(contentID) else { return }
        refresh()
    }

    func changeStateFromReview(contentID: UUID) {
        guard acceptsReviewCallback(contentID), isCurrent, model.canEdit(),
              let request = state.beginStateChange(from: contentID) else { return }
        error = nil
        taskID = request.id
        task = Task {
            defer {
                if taskID == request.id { task = nil; taskID = nil }
            }
            do {
                // Validate every captured question before the original write.
                try await model.validateQuestionStudyAction(request)
                try Task.checkCancellation()
                guard model.canEdit() else { throw PinkhaResearchError.readOnly }
                guard let updated = state.beginStateWrite(request, at: Date()) else { return }
                try await model.saveQuestion(updated, expected: request.source.question)
                // Do not reinterpret a returned acknowledgement as cancellation.
                // A retired session rejects it; a live session rereads unchanged.
                guard let refresh = state.completeStateWrite(request) else { return }
                reload(refresh)
            } catch {
                if state.fail(request) { self.error = error }
            }
        }
    }

    func removalCompleted(_ entry: PinkhaResearchQuestionStudy.Entry, contentID: UUID) {
        guard let request = state.beginRefreshAfterRemoval(of: entry, from: contentID) else { return }
        reload(request)
    }

    func showIndex(from contentID: UUID) {
        guard acceptsReviewCallback(contentID), isCurrent,
              state.beginNavigationIndex() != nil else { return }
        error = nil
    }

    func select(_ questionID: UUID, from ticket: PinkhaResearchQuestionStudy.NavigationIndex) {
        guard state.navigationIndex?.id == ticket.id else { return }
        guard isCurrent else {
            if state.invalidateNavigationIndex(ticket) { error = PinkhaResearchError.missingItem }
            return
        }
        guard let request = state.beginSelection(questionID, from: ticket) else { return }
        error = nil
        taskID = request.id
        task = Task {
            defer {
                if taskID == request.id { task = nil; taskID = nil }
            }
            do {
                // The unchanged WorkspaceModel checks the same captured current
                // authority before and after its original authorized native read.
                try await model.validateQuestionStudyAction(request)
                try Task.checkCancellation()
                _ = state.accept(request)
            } catch {
                if state.fail(request) { self.error = error }
            }
        }
    }

    private func acceptsReviewCallback(_ contentID: UUID) -> Bool {
        contentID == state.reviewContentID && state.navigationIndex == nil
            && state.reviewIsVisible && state.phase == .reviewing
    }

    /// This is invoked by WorkspaceView's actual sheet onDismiss, not by
    /// onDisappear, a delay, a binding write or the original editor's save Task.
    func reviewDidDismiss(_ presentationID: UUID,
                          presentEditor: @escaping @MainActor (PinkhaResearchQuestionStudy.Editor) -> Bool) {
        guard presentationID == state.reviewID else { return }
        closedReviewID = presentationID
        guard let request = state.reviewDidDismiss(presentationID) else {
            if state.phase == .retired { task?.cancel(); task = nil; taskID = nil }
            return
        }
        taskID = request.id
        task = Task {
            defer {
                if taskID == request.id { task = nil; taskID = nil }
            }
            do {
                try await model.validateQuestionStudyAction(request)
                try Task.checkCancellation()
                guard model.canEdit() else { throw PinkhaResearchError.readOnly }
                guard let editor = state.admitEditor(request) else { return }
                if !presentEditor(editor) {
                    state.editorPresentationFailed(editor.id)
                    error = PinkhaResearchError.missingItem
                }
            } catch {
                if state.fail(request) { self.error = error }
            }
        }
    }

    func editorDidDismiss(_ editorID: UUID) {
        guard let request = state.editorDidDismiss(editorID) else { return }
        reload(request)
    }

    func refresh() {
        guard let request = state.beginRefresh() else { return }
        reload(request)
    }

    private func reload(_ request: PinkhaResearchQuestionStudy.Refresh) {
        error = nil
        taskID = request.id
        task = Task {
            defer {
                if taskID == request.id { task = nil; taskID = nil }
            }
            // Cancel and Save are deliberately indistinguishable here. Only this
            // fresh original read supplies the accepted values for continued study.
            await model.reload()
            do {
                try Task.checkCancellation()
                let snapshot = try model.questionStudySnapshot(in: state.scope)
                _ = try state.complete(request, questions: snapshot.questions,
                                       snapshotID: snapshot.id,
                                       spaceID: model.repository.spaceID, objectID: model.repository.objectID)
            } catch {
                if state.fail(request) { self.error = error }
            }
        }
    }

    func retire() {
        state.retire()
        task?.cancel()
        task = nil
        taskID = nil
    }
}

/// Optional controls injected into the original reader; no second NavigationStack.
struct PinkhaResearchQuestionStudyControls {
    let position: Int
    let count: Int
    let missingCount: Int
    let isMissing: Bool
    let isCurrent: Bool
    let isBusy: Bool
    let hasPrevious: Bool
    let hasNext: Bool
    let error: Error?
    let previous: () -> Void
    let next: () -> Void
    let open: () -> Void
    let edit: () -> Void
    let refresh: () -> Void
    var showIndex: (() -> Void)? = nil
    var removalCompleted: (() -> Void)? = nil
    var changeState: (() -> Void)? = nil
    var isSavingState = false
}

struct PinkhaResearchQuestionStudyView: View {
    let session: PinkhaResearchQuestionStudySession

    private struct ContentID: Hashable {
        let question: UUID
        let snapshot: UUID
        let reviewContent: UUID
    }

    var body: some View {
        let state = session.state
        let contentID = state.reviewContentID
        let entry = state.current
        Group {
            if let ticket = state.navigationIndex {
                PinkhaResearchQuestionStudyIndexView(session: session, ticket: ticket)
            } else {
                PinkhaResearchQuestionReviewView(model: session.model, question: state.current.question,
                    study: .init(position: state.index + 1, count: state.entries.count,
                                 missingCount: state.missingCount, isMissing: state.current.isMissing,
                                 isCurrent: session.isCurrent, isBusy: session.isBusy,
                                 hasPrevious: state.hasPrevious, hasNext: state.hasNext, error: session.error,
                                 previous: { session.performFromReview(.previous, contentID: contentID) },
                                 next: { session.performFromReview(.next, contentID: contentID) },
                                 open: { session.performFromReview(.open, contentID: contentID) },
                                 edit: { session.performFromReview(.edit, contentID: contentID) },
                                 refresh: { session.refreshFromReview(contentID: contentID) },
                                 showIndex: { session.showIndex(from: contentID) },
                                 removalCompleted: { session.removalCompleted(entry, contentID: contentID) },
                                 changeState: { session.changeStateFromReview(contentID: contentID) },
                                 isSavingState: state.phase == .savingState))
                    .id(ContentID(question: state.current.id, snapshot: state.snapshotID,
                                  reviewContent: contentID))
            }
        }
        .accessibilityIdentifier("pinkha-question-study")
    }
}

/// Replaces only the inner card while the same original outer review sheet stays
/// alive. List instantiates visible rows lazily; stable UUIDs remain the identity.
private struct PinkhaResearchQuestionStudyIndexView: View {
    let session: PinkhaResearchQuestionStudySession
    let ticket: PinkhaResearchQuestionStudy.NavigationIndex
    @Environment(\.dismiss) private var dismiss
    @Environment(\.locale) private var locale

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }

    var body: some View {
        let state = session.state
        let canSelect = state.phase == .selecting
        NavigationStack {
            List {
                Section {
                    AnytypeText(tr("\(state.entries.count) קושיות בסבב הנוכחי",
                                   "\(state.entries.count) questions in this working set"),
                                style: .bodyRegular)
                    if !session.isCurrent {
                        AnytypeText(tr("הרשימה השתנתה או אינה זמינה. חזור לקושיה ורענן את הסבב.",
                                       "The snapshot changed or is unavailable. Return to the question and refresh the working set."),
                                    style: .caption1Regular)
                            .foregroundStyle(Color.Text.secondary)
                            .accessibilityIdentifier("pinkha-question-study-index-stale")
                    }
                    if !canSelect {
                        ProgressView(tr("בודק את הקושיות…", "Checking questions…"))
                            .accessibilityIdentifier("pinkha-question-study-index-checking")
                    }
                } footer: {
                    Text(tr("מופיעות כאן רק הקושיות שנכללו בפתיחת הסבב, בסדר המקורי שלהן.",
                            "Only the questions captured when this working set opened appear here, in their original order."))
                }
                Section {
                    ForEach(state.entries) { entry in
                        Button {
                            session.select(entry.id, from: ticket)
                        } label: {
                            HStack(alignment: .top, spacing: 12) {
                                VStack(alignment: .leading, spacing: 6) {
                                    if let position = state.position(of: entry.id) {
                                        AnytypeText(tr("קושיה \(position + 1)", "Question \(position + 1)"),
                                                    style: .caption1Regular)
                                            .foregroundStyle(Color.Text.secondary)
                                    }
                                    AnytypeText(entry.question.text, style: .bodyRegular)
                                        .lineLimit(3)
                                        .fixedSize(horizontal: false, vertical: true)
                                    AnytypeText(PinkhaResearchQuestionKindText.label(entry.question.kind, hebrew: he),
                                                style: .caption1Regular)
                                        .foregroundStyle(Color.Text.secondary)
                                    AnytypeText(entry.isMissing
                                        ? tr("אינה קיימת בקריאה העדכנית · הטקסט האחרון נשמר לעיון",
                                             "Absent from the current read · last accepted text retained")
                                        : entry.question.state == .resolved
                                            ? tr("נפתר", "Resolved") : tr("פתוח", "Open"),
                                        style: .caption1Regular)
                                        .foregroundStyle(Color.Text.secondary)
                                }
                                .frame(maxWidth: .infinity, alignment: .leading)
                                if entry.id == ticket.originQuestionID {
                                    Image(systemName: "checkmark")
                                        .accessibilityHidden(true)
                                }
                            }
                            .contentShape(Rectangle())
                        }
                        .buttonStyle(.plain)
                        .disabled(!canSelect || !session.isCurrent)
                        .accessibilityValue(entry.id == ticket.originQuestionID
                            ? tr("הקושיה הנוכחית", "Current question") : "")
                        .accessibilityIdentifier("pinkha-question-study-index-row-\(entry.id.uuidString)")
                    }
                }
            }
            .navigationTitle(tr("בחירת קושיה בסבב", "Choose a question"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(tr("חזרה לקושיה", "Return to question")) {
                        session.select(ticket.originQuestionID, from: ticket)
                    }
                    .disabled(!canSelect)
                    .accessibilityIdentifier("pinkha-question-study-index-cancel")
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button(tr("סגירת הסבב", "Close working set")) { dismiss() }
                        .accessibilityIdentifier("pinkha-question-study-index-close")
                }
            }
        }
        .presentationDetents([.medium, .large])
        .accessibilityIdentifier("pinkha-question-study-index-list")
    }
}
