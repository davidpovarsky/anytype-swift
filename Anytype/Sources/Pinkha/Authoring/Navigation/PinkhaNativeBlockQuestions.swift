import Foundation
import UIKit
import SwiftUI
import SwiftProtobuf
import Services
import PinkhaKit

/// A downstream selection route. It borrows the original document writer and
/// original question UI; it cannot construct a writer or admit a managed host.
@MainActor
enum PinkhaNativeBlockQuestions {
    enum Failure: Error, LocalizedError {
        case unavailable, staleSelection, retired

        var errorDescription: String? {
            switch self {
            case .unavailable:
                PinkhaAuthoringStrings.text("לא ניתן לפתוח כעת קושיות לבלוק הזה.",
                    "Questions are not available for this block right now.")
            case .staleSelection:
                PinkhaAuthoringStrings.text("הבלוק או הבחירה השתנו. בחר שוב את הבלוק.",
                    "The block or selection changed. Select the block again.")
            case .retired:
                PinkhaAuthoringStrings.text("המסמך או החלון השתנו. פתח שוב את הקושיות מהבלוק.",
                    "The document or window changed. Reopen questions from the block.")
            }
        }
    }

    /// Native conversion and configuration are retained separately. A title,
    /// display string or canonical-equivalent ID is not a native block witness.
    struct Snapshot {
        let scope: PinkhaResearchBlockQuestions.Scope
        let path: [String]
        let block: BlockInformation
        private let nativeValue: Data
        private let configurationParent: Data?
        private let configurationBackground: Data?
        private let background: Data?

        init(spaceID: String, objectID: String, selected: [BlockInformation],
             traversal: PinkhaNativeBlockTraversal) throws {
            guard selected.count == 1, let block = selected.first,
                  traversal.rootID.utf8.elementsEqual(objectID.utf8) else {
                throw Failure.staleSelection
            }
            scope = try .init(spaceID: spaceID, objectID: objectID, blockID: block.id)
            let nativePath = try traversal.path(to: block.id)
            guard nativePath.count > 1, let current = nativePath.last else {
                throw Failure.staleSelection
            }
            let selectedValue = try Self.value(block)
            guard selectedValue == (try Self.value(current)) else { throw Failure.staleSelection }
            self.block = block
            path = nativePath.map(\.id)
            nativeValue = selectedValue.native
            configurationParent = selectedValue.parent
            configurationBackground = selectedValue.configurationBackground
            background = selectedValue.background
        }

        func matches(_ current: Self) -> Bool {
            scope == current.scope
                && path.map { Data($0.utf8) } == current.path.map { Data($0.utf8) }
                && nativeValue == current.nativeValue
                && configurationParent == current.configurationParent
                && configurationBackground == current.configurationBackground
                && background == current.background
        }

        /// After admission, legitimate question metadata writes change the block
        /// payload. Identity and original edges remain required; that write is
        /// not treated as a replacement of the captured document.
        func validateLivePath(_ traversal: PinkhaNativeBlockTraversal) throws {
            guard traversal.rootID.utf8.elementsEqual(scope.objectID.utf8),
                  try traversal.path(to: scope.blockID).map({ Data($0.id.utf8) })
                    == path.map({ Data($0.utf8) }) else {
                throw Failure.staleSelection
            }
        }

        private struct Value: Equatable {
            let native: Data
            let parent: Data?
            let configurationBackground: Data?
            let background: Data?
        }

        private static func value(_ block: BlockInformation) throws -> Value {
            switch block.content {
            case .featuredRelations, .unsupported, .widget, .chat, .embed: throw Failure.unavailable
            default: break
            }
            guard let native = BlockInformationConverter.convert(information: block) else {
                throw Failure.unavailable
            }
            var options = BinaryEncodingOptions()
            options.useDeterministicOrdering = true
            return Value(native: try native.serializedData(options: options),
                parent: block.configurationData.parentId.map { Data($0.utf8) },
                configurationBackground: block.configurationData.backgroundColor.map { Data($0.rawValue.utf8) },
                background: block.backgroundColor.map { Data($0.rawValue.utf8) })
        }
    }

    /// This is only a once-consumed UI observation, never a native operation lease.
    struct MenuRequest {
        let snapshot: Snapshot
        let generation: UUID
        private(set) var isRetired = false

        mutating func consume(current: Snapshot, generation: UUID, selectedIDs: [String]) throws {
            defer { isRetired = true }
            guard !isRetired, self.generation == generation,
                  selectedIDs.count == 1,
                  selectedIDs[0].utf8.elementsEqual(snapshot.scope.blockID.utf8),
                  snapshot.matches(current) else {
                throw Failure.staleSelection
            }
        }

        mutating func retire() { isRetired = true }
    }

    /// The existing controller uses this exact guard. An absent explicit block
    /// keeps its original write authorization; a retired block cannot reach it.
    static func admitsEdit(explicitCaptureIsCurrent: Bool?,
                           originalAuthorization: @autoclosure () -> Bool) -> Bool {
        guard explicitCaptureIsCurrent != false else { return false }
        return originalAuthorization()
    }

    @MainActor
    final class CapturedBlock {
        let snapshot: Snapshot
        var scope: PinkhaResearchBlockQuestions.Scope { snapshot.scope }
        let context: PinkhaNativeBlockNavigation.Context
        let document: BaseDocument
        private let sourceBinding: EditorDocumentWriteSourceBinding
        private var observations: [EditorDocumentWriteLifetime.Observation] = []
        private(set) var isRetired = false
        var didRetire: (@MainActor () -> Void)?
        fileprivate var presentationIsCurrent: (@MainActor () -> Bool)?

        fileprivate init(snapshot: Snapshot, editor: EditorPageController,
                         owner: EditorDocumentWriteOwner) throws {
            guard let document = editor.viewModel?.document as? BaseDocument,
                  editor.viewModel?.pinkhaOriginalWriteOwner === owner else {
                throw Failure.unavailable
            }
            guard document.spaceId.utf8.elementsEqual(snapshot.scope.spaceID.utf8),
                  document.objectId.utf8.elementsEqual(snapshot.scope.objectID.utf8) else {
                throw Failure.staleSelection
            }
            try owner.validateDocument(document)
            let binding = try owner.childSourceBinding()
            try binding.validate()
            self.document = document
            self.snapshot = snapshot
            sourceBinding = binding
            context = try .init(editor: editor, presentation: .documentOnly)
            try validate()
            for capture in binding.captures {
                observations.append(capture.source.observe(capture.token) { [weak self] in
                    Task { @MainActor [weak self] in self?.retire() }
                })
            }
        }

        isolated deinit { observations.forEach { $0.cancel() } }

        var isCurrent: Bool { (try? validate()) != nil }

        func validate() throws {
            try Task.checkCancellation()
            guard !isRetired, presentationIsCurrent?() != false else { throw Failure.retired }
            _ = try context.validate()
            try sourceBinding.validate()
            try context.validate(path: snapshot.path)
        }

        /// Full traversal runs at admission/read boundaries, not once per row
        /// while SwiftUI asks the original canEdit gate. Every gate still checks
        /// the exact live original path, document, source and owner above.
        func validateFullHierarchy() throws {
            try validate()
            let traversal = try PinkhaNativeBlockTraversal(rootID: scope.objectID,
                container: document.infoContainer)
            try snapshot.validateLivePath(traversal)
        }

        fileprivate func validateAdmission() throws {
            try validate()
            let traversal = try PinkhaNativeBlockTraversal(rootID: scope.objectID,
                container: document.infoContainer)
            guard let current = document.infoContainer.get(id: scope.blockID) else {
                throw Failure.staleSelection
            }
            let currentSnapshot = try Snapshot(spaceID: document.spaceId, objectID: document.objectId,
                selected: [current], traversal: traversal)
            guard snapshot.matches(currentSnapshot) else { throw Failure.staleSelection }
        }

        func retire() {
            guard !isRetired else { return }
            isRetired = true
            observations.forEach { $0.cancel() }
            observations.removeAll()
            let notify = didRetire
            didRetire = nil
            notify?()
        }
    }

    static func option(
        from editor: EditorPageController,
        document: any BaseDocumentProtocol,
        usesPreparedServices: Bool,
        selectedBlocks: [BlockInformation],
        generation: UUID,
        currentSelection: @escaping @MainActor () -> [String]?
    ) -> SelectionOptionsItemViewModel? {
        guard !usesPreparedServices, let original = document as? BaseDocument,
              let model = editor.viewModel, model.document === original,
              model.torahSession != nil, let owner = model.pinkhaOriginalWriteOwner,
              selectedBlocks.count == 1 else { return nil }
        do {
            try owner.validateDocument(original)
            try owner.childSourceBinding().validate()
            let context = try PinkhaNativeBlockNavigation.Context(editor: editor, presentation: .uncovered)
            let traversal = try PinkhaNativeBlockTraversal(rootID: original.objectId,
                container: original.infoContainer)
            let snapshot = try Snapshot(spaceID: original.spaceId, objectID: original.objectId,
                selected: selectedBlocks, traversal: traversal)
            try context.validate(path: snapshot.path)
            var request = MenuRequest(snapshot: snapshot, generation: generation)
            return SelectionOptionsItemViewModel(
                id: "pinkha-block-questions",
                title: PinkhaAuthoringStrings.text("קושיות לבלוק", "Block questions"),
                imageAsset: .X32.View.view
            ) { [weak editor, weak model, weak owner] in
                guard let editor, let model, let owner,
                      editor.viewModel === model, model.document === original,
                      model.pinkhaOriginalWriteOwner === owner,
                      let selectedIDs = currentSelection() else {
                    request.retire()
                    return
                }
                do {
                    _ = try context.validate()
                    let currentTraversal = try PinkhaNativeBlockTraversal(rootID: original.objectId,
                        container: original.infoContainer)
                    guard let block = original.infoContainer.get(id: snapshot.scope.blockID) else {
                        throw Failure.staleSelection
                    }
                    let current = try Snapshot(spaceID: original.spaceId, objectID: original.objectId,
                        selected: [block], traversal: currentTraversal)
                    try request.consume(current: current, generation: generation, selectedIDs: selectedIDs)
                    let captured = try CapturedBlock(snapshot: snapshot, editor: editor, owner: owner)
                    try present(captured, from: editor)
                } catch {
                    request.retire()
                }
            }
        } catch {
            return nil
        }
    }

    private static func present(_ captured: CapturedBlock, from editor: EditorPageController) throws {
        let uncovered = try PinkhaNativeBlockNavigation.Context(editor: editor, presentation: .uncovered)
        try uncovered.validate(path: captured.snapshot.path)
        try captured.validate()
        guard let windowID = editor.viewIfLoaded?.window?.windowScene?.session.persistentIdentifier else {
            throw Failure.unavailable
        }
        let controller = PinkhaAuthoringController(editor: editor, windowID: windowID,
            explicitBlockSelection: captured)
        let model = try controller.researchModel()
        let session = PinkhaResearchBlockQuestionsSession(
            controller: controller, model: model, capturedBlock: captured)
        let host = Host(session: session)
        controller.presentation = host
        session.presenterIsCurrent = { [weak host, weak editor, weak session] in
            guard let host, let editor, let session, host.presentingViewController != nil,
                  !host.isBeingDismissed,
                  host.viewIfLoaded?.window === editor.viewIfLoaded?.window else { return false }
            return host.presentedViewController == nil || session.hasManagedChildPresentation
        }
        host.modalPresentationStyle = .pageSheet
        if let sheet = host.sheetPresentationController {
            sheet.detents = [.large()]
            sheet.prefersGrabberVisible = true
        }
        editor.view.endEditing(true)
        _ = try uncovered.validate()
        try captured.validateAdmission()
        captured.presentationIsCurrent = { [weak host, weak editor] in
            guard let host, let editor else { return false }
            return host.presentingViewController != nil && !host.isBeingDismissed
                && host.viewIfLoaded?.window === editor.viewIfLoaded?.window
        }
        editor.present(host, animated: true) { [weak host] in
            guard let host else { return }
            host.presentationController?.delegate = host
            host.session.start()
        }
        host.presentationController?.delegate = host
    }

    private final class Host: UIHostingController<PinkhaResearchBlockQuestionsView>,
                              UIAdaptivePresentationControllerDelegate {
        let session: PinkhaResearchBlockQuestionsSession

        init(session: PinkhaResearchBlockQuestionsSession) {
            self.session = session
            super.init(rootView: PinkhaResearchBlockQuestionsView(session: session))
        }

        @available(*, unavailable)
        required dynamic init?(coder aDecoder: NSCoder) { fatalError("init(coder:) is unavailable") }

        override func viewDidDisappear(_ animated: Bool) {
            super.viewDidDisappear(animated)
            if isBeingDismissed || presentingViewController == nil { session.retire() }
        }

        func presentationControllerDidDismiss(_ presentationController: UIPresentationController) {
            session.retire()
        }
    }
}
