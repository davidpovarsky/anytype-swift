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
        if state.phase == .retired { task?.cancel(); task = nil }
    }

    func perform(_ kind: PinkhaResearchQuestionStudy.ActionKind) {
        guard isCurrent, kind != .edit || model.canEdit(),
              let request = state.begin(kind) else { return }
        error = nil
        task = Task {
            defer { task = nil }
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

    /// This is invoked by WorkspaceView's actual sheet onDismiss, not by
    /// onDisappear, a delay, a binding write or the original editor's save Task.
    func reviewDidDismiss(_ presentationID: UUID,
                          presentEditor: @escaping @MainActor (PinkhaResearchQuestionStudy.Editor) -> Bool) {
        guard presentationID == state.reviewID else { return }
        closedReviewID = presentationID
        guard let request = state.reviewDidDismiss(presentationID) else {
            if state.phase == .retired { task?.cancel(); task = nil }
            return
        }
        task = Task {
            defer { task = nil }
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
        task = Task {
            defer { task = nil }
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
}

struct PinkhaResearchQuestionStudyView: View {
    let session: PinkhaResearchQuestionStudySession

    private struct ContentID: Hashable {
        let question: UUID
        let snapshot: UUID
    }

    var body: some View {
        let state = session.state
        PinkhaResearchQuestionReviewView(model: session.model, question: state.current.question,
            study: .init(position: state.index + 1, count: state.entries.count,
                         missingCount: state.missingCount, isMissing: state.current.isMissing,
                         isCurrent: session.isCurrent, isBusy: session.isBusy,
                         hasPrevious: state.hasPrevious, hasNext: state.hasNext, error: session.error,
                         previous: { session.perform(.previous) }, next: { session.perform(.next) },
                         open: { session.perform(.open) }, edit: { session.perform(.edit) },
                         refresh: { session.refresh() }))
            .id(ContentID(question: state.current.id, snapshot: state.snapshotID))
            .accessibilityIdentifier("pinkha-question-study")
    }
}
