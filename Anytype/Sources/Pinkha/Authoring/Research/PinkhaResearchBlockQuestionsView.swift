import Foundation
import SwiftUI
import Observation
import Combine
import PinkhaKit

/// Presentation identity only. Keeping the dismissed child until UIKit/SwiftUI
/// reports its actual matching dismissal prevents a stale callback or a second
/// tap from opening another original editor on top of the old one.
struct PinkhaBlockQuestionPresentation: Sendable {
    enum Destination: Sendable {
        case create
        case review(PinkhaOpenQuestion)
        case edit(PinkhaOpenQuestion)
    }

    struct Child: Identifiable, Sendable {
        let id: UUID
        let destination: Destination
    }

    private(set) var child: Child?
    private(set) var isVisible = false
    private(set) var isRetired = false
    private(set) var readID: UUID?
    var presentedChild: Child? { isVisible ? child : nil }

    mutating func beginRead(id: UUID = UUID()) -> UUID? {
        guard !isRetired, child == nil, readID == nil else { return nil }
        readID = id
        return id
    }

    func acceptsRead(_ id: UUID) -> Bool {
        !isRetired && child == nil && readID == id
    }

    @discardableResult
    mutating func finishRead(_ id: UUID) -> Bool {
        guard !isRetired, readID == id else { return false }
        readID = nil
        return true
    }

    @discardableResult
    mutating func present(_ destination: Destination, id: UUID = UUID()) -> Bool {
        guard !isRetired, child == nil, readID == nil else { return false }
        child = .init(id: id, destination: destination)
        isVisible = true
        return true
    }

    mutating func hide(_ id: UUID) {
        guard !isRetired, child?.id == id else { return }
        isVisible = false
    }

    @discardableResult
    mutating func didDismiss(_ id: UUID) -> Bool {
        guard !isRetired, child?.id == id else { return false }
        child = nil
        isVisible = false
        return true
    }

    mutating func retire() {
        isRetired = true
        readID = nil
        child = nil
        isVisible = false
    }
}

/// Owns UI reads and presentation only. Every read and write remains in the
/// original model/repository, under its actual original native writer owner.
@Observable
@MainActor
final class PinkhaResearchBlockQuestionsSession {
    let controller: PinkhaAuthoringController
    let model: PinkhaResearchWorkspaceModel
    let capturedBlock: PinkhaNativeBlockQuestions.CapturedBlock
    private(set) var projection: PinkhaResearchBlockQuestions?
    private(set) var presentation = PinkhaBlockQuestionPresentation()
    var isBusy: Bool { presentation.readID != nil }
    private(set) var isRetired = false
    private(set) var error: Error?
    var presenterIsCurrent: @MainActor () -> Bool = { false }

    private enum Action: Sendable {
        case refresh, create
        case review(PinkhaResearchQuestionSources.Input)
        case edit(PinkhaResearchQuestionSources.Input)
    }

    private var didStart = false
    private var readTask: Task<Void, Never>?
    private var documentChanges: AnyCancellable?

    init(controller: PinkhaAuthoringController, model: PinkhaResearchWorkspaceModel,
         capturedBlock: PinkhaNativeBlockQuestions.CapturedBlock) {
        self.controller = controller
        self.model = model
        self.capturedBlock = capturedBlock
        capturedBlock.didRetire = { [weak self] in self?.retire() }
        // Use the original document's publication. No replacement event source,
        // timer, cache or question index is installed. Action-time reads below
        // still revalidate the full current original repository snapshot.
        documentChanges = capturedBlock.document.syncPublisher
            .debounce(for: .milliseconds(100), scheduler: DispatchQueue.main)
            .sink { [weak self] _ in
                Task { @MainActor [weak self] in self?.documentDidChange() }
            }
    }

    deinit { readTask?.cancel() }

    var canInteract: Bool {
        !isRetired && !isBusy && presentation.child == nil
            && !model.isSaving && capturedBlock.isCurrent && presenterIsCurrent()
    }

    var canCreate: Bool { canInteract && projection != nil && model.canEdit() }

    func start() {
        guard !didStart, !isRetired else { return }
        didStart = true
        perform(.refresh)
    }

    func refresh() { perform(.refresh) }
    func create() { guard canCreate else { return }; perform(.create) }

    func review(_ row: PinkhaResearchBlockQuestions.Row) {
        guard canInteract else { return }
        perform(.review(row.input))
    }

    func edit(_ row: PinkhaResearchBlockQuestions.Row) {
        guard canInteract, model.canEdit() else { return }
        perform(.edit(row.input))
    }

    func hideChild(_ id: UUID) { presentation.hide(id) }

    func childDidDismiss(_ id: UUID) {
        guard presentation.didDismiss(id), !isRetired else { return }
        controller.presentationDidDisappear()
        // Neither a dismissal request nor the editor closing is a write receipt.
        // The original editor owns save/ACK; display rereads its repository.
        perform(.refresh)
    }

    func returnToBlock() {
        guard canInteract else { return }
        do {
            try validate()
            try capturedBlock.validateFullHierarchy()
            controller.navigate(capturedBlock.scope.blockID)
        } catch {
            self.error = error
        }
    }

    func close() {
        // An explicit user close cancels even a queued intentional navigation,
        // exactly as the original authoring workspace's Close action does.
        controller.cancelPendingNavigation()
        retire()
    }

    func retire() {
        guard !isRetired else { return }
        isRetired = true
        // The original method retains its intentional dismissal handoff
        // exception. No replacement navigation generation is introduced.
        controller.presentationDidDisappear()
        readTask?.cancel()
        readTask = nil
        documentChanges?.cancel()
        documentChanges = nil
        projection = nil
        presentation.retire()
        capturedBlock.retire()
    }

    private func validate() throws {
        try Task.checkCancellation()
        guard !isRetired, presenterIsCurrent() else {
            throw PinkhaNativeBlockQuestions.Failure.retired
        }
        try capturedBlock.validate()
        try controller.authorizeRead()
    }

    private func documentDidChange() {
        guard didStart, !isRetired else { return }
        do {
            try validate()
            try capturedBlock.validateFullHierarchy()
        } catch {
            // A stale block/owner/window retires the whole route, including the
            // original model's explicit-block canEdit gate. A later wake cannot
            // revive it. Ordinary metadata writes retain the same native path.
            retire()
        }
    }

    private func perform(_ action: Action) {
        guard canInteract else { return }
        let expectedProjection = projection
        do {
            try validate()
            switch action {
            case .create:
                guard model.canEdit(), projection != nil else { throw PinkhaResearchError.readOnly }
            case .review(let input), .edit(let input):
                guard let expectedProjection else { throw PinkhaResearchError.missingItem }
                _ = try expectedProjection.validatedQuestion(for: input, in: model.questions)
                try model.validateQuestionSourcesInput(input)
            case .refresh:
                break
            }
        } catch {
            self.error = error
            return
        }
        guard let requestID = presentation.beginRead() else { return }
        error = nil
        projection = nil
        readTask = Task { @MainActor [weak self] in
            guard let self else { return }
            defer {
                if presentation.finishRead(requestID) { readTask = nil }
            }
            do {
                try validate()
                try capturedBlock.validateFullHierarchy()
                await model.reload()
                try Task.checkCancellation()
                guard presentation.acceptsRead(requestID), !isRetired else { return }
                try validate()
                try capturedBlock.validateFullHierarchy()
                guard let snapshotID = model.sourceSnapshotID,
                      !model.isLoading, !model.isSaving else {
                    throw model.error ?? PinkhaResearchError.missingItem
                }
                let fresh = try PinkhaResearchBlockQuestions(scope: capturedBlock.scope,
                    questions: model.questions, snapshotID: snapshotID)
                projection = fresh
                let destination: PinkhaBlockQuestionPresentation.Destination?
                switch action {
                case .refresh:
                    destination = nil
                case .create:
                    guard model.canEdit(),
                          model.selectedBlockID()?.utf8.elementsEqual(capturedBlock.scope.blockID.utf8) == true else {
                        throw PinkhaResearchError.readOnly
                    }
                    destination = .create
                case .review(let input), .edit(let input):
                    guard let expectedProjection else { throw PinkhaResearchError.missingItem }
                    let question = try expectedProjection.validatedQuestion(for: input, in: model.questions)
                    // Use the original accepted snapshot gate after the fresh read.
                    _ = try model.questionSourcesInput(for: question)
                    if case .edit = action {
                        guard model.canEdit() else { throw PinkhaResearchError.readOnly }
                        destination = .edit(question)
                    } else {
                        destination = .review(question)
                    }
                }
                guard presentation.finishRead(requestID), !isRetired else { return }
                readTask = nil
                if let destination { _ = presentation.present(destination) }
            } catch {
                guard !Task.isCancelled, presentation.acceptsRead(requestID), !isRetired else { return }
                self.error = error
                if !capturedBlock.isCurrent { retire() }
            }
        }
    }
}

struct PinkhaResearchBlockQuestionsView: View {
    let session: PinkhaResearchBlockQuestionsSession
    @ObservedObject private var controller: PinkhaAuthoringController
    @Environment(\.dismiss) private var dismiss
    @Environment(\.locale) private var locale

    init(session: PinkhaResearchBlockQuestionsSession) {
        self.session = session
        _controller = ObservedObject(wrappedValue: session.controller)
    }

    private var he: Bool { locale.language.languageCode?.identifier == "he" }
    private func tr(_ hebrew: String, _ english: String) -> String { he ? hebrew : english }

    var body: some View {
        let dismissalID = session.presentation.child?.id
        NavigationStack {
            List {
                if let message = controller.message {
                    Section {
                        Text(message)
                            .foregroundStyle(Color.Text.secondary)
                            .accessibilityIdentifier("pinkha-block-questions-native-message")
                    }
                }
                if session.isRetired {
                    Section {
                        Text(tr("הבלוק או המסמך אינם זמינים עוד בחלון זה. סגור ובחר שוב את הבלוק.",
                                "The block or document is no longer available in this window. Close and select the block again."))
                            .accessibilityIdentifier("pinkha-block-questions-retired")
                    }
                } else {
                    Section {
                        Button(action: session.create) {
                            Label(tr("קושיה חדשה לבלוק", "New question for this block"), systemImage: "plus")
                        }
                        .disabled(!session.canCreate)
                        .accessibilityIdentifier("pinkha-block-questions-new")
                        Button(tr("חזרה לבלוק במסמך", "Return to the block in the document"),
                               action: session.returnToBlock)
                            .disabled(!session.canInteract)
                            .accessibilityIdentifier("pinkha-block-questions-return")
                    } footer: {
                        Text(tr("הקושיות נשמרות על הבלוק שנבחר. תוכן המסמך אינו מועתק.",
                                "Questions are attached to the selected block. The document text is not copied."))
                    }
                    if session.isBusy || (session.projection == nil && session.error == nil) {
                        Section {
                            ProgressView(tr("טוען קושיות…", "Loading questions…"))
                                .accessibilityIdentifier("pinkha-block-questions-loading")
                        }
                    }
                    if let projection = session.projection {
                        if projection.rows.isEmpty {
                            Section {
                                Text(tr("אין עדיין קושיות על הבלוק הזה.", "There are no questions on this block yet."))
                                    .foregroundStyle(Color.Text.secondary)
                                    .accessibilityIdentifier("pinkha-block-questions-empty")
                            }
                        } else {
                            questionSection(projection.rows.filter { $0.question.state == .open },
                                title: tr("פתוחות", "Open"), count: projection.openCount)
                            questionSection(projection.rows.filter { $0.question.state == .resolved },
                                title: tr("נפתרו", "Resolved"), count: projection.resolvedCount)
                        }
                    }
                    if let error = session.error {
                        Section {
                            Text(PinkhaResearchErrorText.message(error, hebrew: he))
                                .foregroundStyle(Color.Text.secondary)
                                .accessibilityIdentifier("pinkha-block-questions-error")
                            Text(tr("רענן את הרשימה לפני ניסיון נוסף.", "Refresh the list before trying again."))
                                .font(.caption)
                                .foregroundStyle(Color.Text.secondary)
                        }
                    }
                    if !session.model.canEdit() {
                        Section {
                            Text(tr("אפשר לעיין בקושיות. עריכה דורשת הרשאת עריכה למסמך.",
                                    "Questions can be reviewed. Editing requires permission to edit this document."))
                                .foregroundStyle(Color.Text.secondary)
                                .accessibilityIdentifier("pinkha-block-questions-readonly")
                        }
                    }
                }
            }
            .navigationTitle(tr("קושיות לבלוק", "Block questions"))
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button(tr("סגירה", "Close")) { session.close(); dismiss() }
                        .disabled(session.model.isSaving)
                }
                ToolbarItem(placement: .primaryAction) {
                    Button(tr("רענון", "Refresh"), action: session.refresh)
                        .disabled(!session.canInteract)
                        .accessibilityIdentifier("pinkha-block-questions-refresh")
                }
            }
        }
        .interactiveDismissDisabled(session.model.isSaving)
        .sheet(item: Binding(
            get: { session.presentation.presentedChild },
            set: { value in
                if case nil = value, let dismissalID { session.hideChild(dismissalID) }
            }),
            onDismiss: {
                if let dismissalID { session.childDidDismiss(dismissalID) }
            }) { child in
                switch child.destination {
                case .create:
                    PinkhaResearchQuestionEditor(model: session.model, expected: nil)
                        .id(child.id)
                case .edit(let question):
                    PinkhaResearchQuestionEditor(model: session.model, expected: question)
                        .id(child.id)
                case .review(let question):
                    PinkhaResearchQuestionReviewView(model: session.model, question: question)
                        .id(child.id)
                        .presentationDetents([.large])
                }
            }
        .accessibilityIdentifier("pinkha-block-questions")
    }

    @ViewBuilder
    private func questionSection(_ rows: [PinkhaResearchBlockQuestions.Row], title: String, count: Int) -> some View {
        if !rows.isEmpty {
            Section("\(title) · \(count)") {
                ForEach(rows) { row in
                    VStack(alignment: .leading, spacing: 8) {
                        Button { session.review(row) } label: {
                            VStack(alignment: .leading, spacing: 4) {
                                Text(row.question.text)
                                    .font(.body)
                                    .foregroundStyle(Color.Text.primary)
                                    .lineLimit(3)
                                    .fixedSize(horizontal: false, vertical: true)
                                Text(PinkhaResearchQuestionKindText.label(row.question.kind, hebrew: he))
                                    .font(.caption)
                                    .foregroundStyle(Color.Text.secondary)
                            }
                            .frame(maxWidth: .infinity, alignment: .leading)
                        }
                        .buttonStyle(.plain)
                        .disabled(!session.canInteract)
                        .accessibilityLabel(tr("עיון בקושיה", "Review question") + ": " + row.question.text)
                        .accessibilityIdentifier("pinkha-block-question-review-" + row.id.uuidString)
                        Button(tr("עריכת הקושיה והתירוץ", "Edit question and resolution")) { session.edit(row) }
                            .buttonStyle(.borderless)
                            .disabled(!session.canInteract || !session.model.canEdit())
                            .accessibilityIdentifier("pinkha-block-question-edit-" + row.id.uuidString)
                    }
                }
            }
        }
    }
}
