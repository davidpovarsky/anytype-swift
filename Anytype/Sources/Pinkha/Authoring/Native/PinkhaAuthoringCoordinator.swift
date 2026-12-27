import Foundation
import SwiftUI
import UIKit
import Combine
import Factory
import Services
import PinkhaKit
import TorahInspectorCore
#if PINKHA_NATIVE_T2_AUTHORIZED_READ_V1 && PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1
import ProtobufMessages
#endif

enum PinkhaAuthoringAction: String {
    case research, references, history, quickIdeas, footnotes, footnoteNavigator, export
    case sourceSearch, linkExisting

    var title: String {
        switch self {
        case .research: PinkhaName.studyBoard.text
        case .references: PinkhaHeartAuthoringStrings.text("Recognize references")
        case .history: PinkhaHeartAuthoringStrings.text("Editions and revision comparison")
        case .quickIdeas: PinkhaName.quickIdea.text
        case .footnotes: PinkhaHeartAuthoringStrings.text("Footnotes")
        case .footnoteNavigator: PinkhaHeartAuthoringStrings.text("Footnote navigator")
        case .export: PinkhaHeartAuthoringStrings.text("Export and citation format")
        case .sourceSearch: PinkhaHeartAuthoringStrings.text("Find a Torah source")
        case .linkExisting: PinkhaHeartAuthoringStrings.text("Link existing writing")
        }
    }

    var icon: String {
        switch self {
        case .research: "rectangle.split.3x1"
        case .references: "text.magnifyingglass"
        case .history: "clock.arrow.circlepath"
        case .quickIdeas: "square.and.pencil"
        case .footnotes: "text.append"
        case .footnoteNavigator: "list.number"
        case .export: "square.and.arrow.up"
        case .sourceSearch: "magnifyingglass"
        case .linkExisting: "link"
        }
    }
}

@MainActor
enum PinkhaAuthoringCoordinator {
    static func selectionMenuActions(from editor: EditorPageController, input: UITextView,
                                     range: NSRange) -> [UIMenuElement] {
        guard input.isFirstResponder, input.selectedRange == range,
              input.window === editor.viewIfLoaded?.window,
              let controller = makeController(from: editor, selectedInput: input),
              controller.currentSelection() != nil else { return [] }
        var actions: [PinkhaAuthoringAction] = []
        if controller.session != nil, controller.canEdit { actions.append(.references) }
        if controller.canSave(.footnote) { actions.append(.footnotes) }
        return actions.map { action in
            UIAction(title: action.title, image: UIImage(systemName: action.icon),
                     identifier: .init("pinkha.authoring.open.\(action.rawValue)")) { [weak editor] _ in
                guard let editor, controller.currentSelection() != nil else { return }
                present(action, from: editor, controller: controller)
            }
        }
    }

    static func makeController(from editor: EditorPageController,
                               selectedInput: UITextView? = nil) -> PinkhaAuthoringController? {
        guard let windowID = editor.viewIfLoaded?.window?.windowScene?.session.persistentIdentifier,
              !windowID.isEmpty, let model = editor.viewModel, model.document.isOpened,
              model.document.mode.isHandling else { return nil }
        return PinkhaAuthoringController(editor: editor, windowID: windowID, selectedInput: selectedInput)
    }

    static func present(_ action: PinkhaAuthoringAction, from editor: EditorPageController,
                        controller supplied: PinkhaAuthoringController? = nil) {
        guard editor.presentedViewController == nil,
              let controller = supplied ?? makeController(from: editor) else { return }
        if let session = controller.session {
            guard session.selection == nil, !session.isSearchPresented, !session.isInspectorPending else { return }
        }
        do {
            try controller.authorizeRead()
            switch action {
            case .sourceSearch:
                controller.searchSources()
                return
            case .linkExisting:
                try controller.authorizeWrite()
                controller.linkExistingWriting()
                return
            case .export:
                do {
                    try controller.finishEditingForExport()
                } catch {
                    // Keep the editing window and its active input in place.
                    Container.shared.legacyToastPresenter().show(message: PinkhaAuthoringMessages.message(for: error))
                    return
                }
            default:
                break
            }
            let panel = try PinkhaAuthoringPanel(action: action, controller: controller)
            let host = UIHostingController(rootView: panel)
            controller.presentation = host
            editor.present(host, animated: true)
        } catch {
            controller.showNativeMessage(PinkhaAuthoringMessages.message(for: error), title: action.title)
        }
    }
}

/// Additions supplied to the original document menu's composition closure.
@MainActor
struct PinkhaAuthoringDocumentMenu: View {
    @Environment(\.locale) private var locale
    let editor: () -> EditorPageController?

    var body: some View {
        Button {
            guard let editor = editor() else { return }
            editor.pinkhaAuthoringHost?.showDocumentContents(from: editor)
        } label: {
            Label {
                Text(PinkhaName.documentContents.text(locale: locale))
            } icon: {
                Image(systemName: "list.bullet")
                    .foregroundStyle(Color.Text.primary)
            }
        }
        .accessibilityIdentifier("pinkha.authoring.open.sidebar")

        ForEach([PinkhaAuthoringAction.research, .quickIdeas, .export],
                id: \.rawValue) { action in
            Button {
                guard let editor = editor() else { return }
                PinkhaAuthoringCoordinator.present(action, from: editor)
            } label: {
                Label {
                    Text(action.title)
                } icon: {
                    Image(systemName: action.icon)
                        .foregroundStyle(Color.Text.primary)
                }
            }
            .accessibilityIdentifier("pinkha.authoring.open.\(action.rawValue)")
        }
    }
}

@MainActor
final class PinkhaAuthoringController: ObservableObject {
    enum Failure: LocalizedError {
        case staleDocument, permissionDenied, unsavedText, composingText, selectExcerpt, nativeAnchorUnavailable
        case missingAnchor, ambiguousAnchor, insertionUnconfirmed, navigationUnavailable

        var errorDescription: String? {
            switch self {
            case .staleDocument: PinkhaHeartAuthoringStrings.text("The document or Space changed. Reopen the writing tools.")
            case .permissionDenied: PinkhaHeartAuthoringStrings.text("You cannot edit this document.")
            case .unsavedText: PinkhaHeartAuthoringStrings.text("The latest edit is still saving. Return to the document and try again after it is saved.")
            case .composingText: PinkhaHeartAuthoringStrings.text("Finish composing the text before exporting.")
            case .selectExcerpt: PinkhaHeartAuthoringStrings.text("First select an excerpt in the document, then open the writing tools.")
            case .nativeAnchorUnavailable: PinkhaHeartAuthoringStrings.text("The native anchor service is unavailable in this build.")
            case .missingAnchor: PinkhaHeartAuthoringStrings.text("The referenced excerpt was deleted. The note body is still available.")
            case .ambiguousAnchor: PinkhaHeartAuthoringStrings.text("Multiple copies of this anchor were found. Review them in the document.")
            case .insertionUnconfirmed: PinkhaHeartAuthoringStrings.text("The source insertion could not be confirmed. Check the document before retrying.")
            case .navigationUnavailable: PinkhaHeartAuthoringStrings.text("The requested excerpt cannot be displayed right now. Open the document and try again.")
            }
        }
    }

    @MainActor private final class SelectedExcerpt {
        weak var input: UITextView?
        weak var content: TextBlockContentView?
#if PINKHA_NATIVE_T2_AUTHORIZED_READ_V1 && PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1
        let nativeInputOwner: ObjectIdentifier?
#endif
        let block: BlockInformation
        let text: String
        let range: NSRange
        let selection: PinkhaReferenceSelection

        init(input: UITextView, block: BlockInformation, spaceID: String, objectID: String) throws {
            let text = input.textStorage.string
            let range = input.selectedRange
            guard input.markedTextRange == nil, range.location != NSNotFound,
                  range.length > 0, Range(range, in: text) != nil else { throw Failure.selectExcerpt }
            self.input = input; self.block = block; self.text = text; self.range = range
            content = PinkhaAuthoringController.containingTextContent(input)
#if PINKHA_NATIVE_T2_AUTHORIZED_READ_V1 && PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1
            nativeInputOwner = content?.pinkhaSemanticAnchorContext?.owner
#endif
            // This UUID identifies a frozen UI observation, never a native CAS/revision.
            selection = .init(spaceID: spaceID, objectID: objectID, blockID: block.id,
                revision: UUID().uuidString, text: (text as NSString).substring(with: range))
        }
    }

    @Published var message: String?
    let document: any BaseDocumentProtocol
    let metadata: AnytypePinkhaResearchMetadataStore
    let nativeOwner: EditorDocumentWriteOwner?
    let session: TorahEditorSession?
    weak var presentation: UIViewController?
    private weak var editor: EditorPageController?
    private weak var originalModel: (any EditorPageViewModelProtocol)?
    private let accountStorage: any BasicUserInfoStorageProtocol
    private let accountID: String
    private let windowID: String
    private let excerpt: SelectedExcerpt?
    private let blockIDAtEntry: String?
    private let tappedBlockIDAtEntry: String?
    private let explicitBlockSelection: PinkhaNativeBlockQuestions.CapturedBlock?
    private var exportText: (blockID: String, text: String)?
    private let associations = AnytypeTorahAssociationRepository()
    private var navigationTask: Task<Void, Never>?
    private var navigationGeneration: UInt64 = 0
    private var dismissalHandoffGeneration: UInt64?

    init(editor: EditorPageController, windowID: String,
         explicitBlockSelection: PinkhaNativeBlockQuestions.CapturedBlock? = nil,
         selectedInput: UITextView? = nil) {
        self.explicitBlockSelection = explicitBlockSelection
        self.editor = editor
        self.windowID = windowID
        let model = editor.viewModel!
        originalModel = model
        document = model.document
        nativeOwner = model.pinkhaOriginalWriteOwner
        session = model.torahSession
        accountStorage = Container.shared.basicUserInfoStorage()
        accountID = accountStorage.usersId
        metadata = AnytypePinkhaResearchMetadataStore(document: model.document, writeOwner: nativeOwner)
        // A block-menu entry never borrows a later cursor or fabricates a text anchor.
        let input = explicitBlockSelection == nil ? (selectedInput ?? editor.firstResponderView as? UITextView) : nil
        let blockID = explicitBlockSelection?.scope.blockID
            ?? input.flatMap { Self.blockID(input: $0, editor: editor) }
            ?? editor.collectionView.indexPathsForSelectedItems?.first.flatMap {
                guard let item = editor.dataSource.itemIdentifier(for: $0),
                      case .block(let block) = item else { return nil }
                return block.blockId
            }
        blockIDAtEntry = blockID
        // A block-menu entry owns its block; a tapped footnote must not replace it.
        tappedBlockIDAtEntry = explicitBlockSelection == nil ? editor.pinkhaTappedMarkerBlockID : nil
        if let input, let blockID, let block = model.document.infoContainer.get(id: blockID) {
            excerpt = try? SelectedExcerpt(input: input, block: block,
                spaceID: model.document.spaceId, objectID: model.document.objectId)
        } else { excerpt = nil }
    }

    deinit { navigationTask?.cancel() }

    var selectedBlockID: String? {
        if let explicitBlockSelection, !explicitBlockSelection.isCurrent { return nil }
        guard (try? authorizeRead()) != nil, let blockIDAtEntry,
              document.infoContainer.get(id: blockIDAtEntry) != nil else { return nil }
        return blockIDAtEntry
    }

    /// Tapping a word with a footnote jumps to the note without focusing the row, so the
    /// board had no row for a new question. Only the board uses this fallback: inserting
    /// and searching keep their own target.
    var questionBlockID: String? {
        if let selectedBlockID { return selectedBlockID }
        guard blockIDAtEntry == nil, (try? authorizeRead()) != nil, let tappedBlockIDAtEntry,
              document.infoContainer.get(id: tappedBlockIDAtEntry) != nil else { return nil }
        return tappedBlockIDAtEntry
    }

    var canEdit: Bool {
        PinkhaNativeBlockQuestions.admitsEdit(
            explicitCaptureIsCurrent: explicitBlockSelection.map { $0.isCurrent },
            originalAuthorization: (try? authorizeWrite()) != nil)
    }

    func authorizeRead() throws {
        try Task.checkCancellation()
        guard let editor, let originalModel, editor.viewModel === originalModel,
              editor.viewIfLoaded?.window?.windowScene?.session.persistentIdentifier == windowID,
              originalModel.document === document,
              !accountID.isEmpty, accountStorage.usersId == accountID,
              document.isOpened, document.mode.isHandling, document.details?.isDeleted != true else {
            throw Failure.staleDocument
        }
        if let nativeOwner {
            guard originalModel.pinkhaOriginalWriteOwner === nativeOwner else { throw Failure.staleDocument }
            try nativeOwner.validateDocument(document)
        }
    }

    func canSave(_ save: EditorDocumentAuthoringSave) -> Bool {
        PinkhaNativeBlockQuestions.admitsEdit(
            explicitCaptureIsCurrent: explicitBlockSelection.map { $0.isCurrent },
            originalAuthorization: (try? authorizeSave(save)) != nil)
    }

    func authorizeWrite() throws {
        // Ordinary documents have a read-only owner: its presence is not write permission.
        try authorize { !$0.isReadOnly }
    }

    /// The study board and footnotes may also save in ordinary documents.
    func authorizeSave(_ save: EditorDocumentAuthoringSave) throws {
        try authorize { $0.allows(save) }
    }

    private func authorize(_ admits: (EditorDocumentWriteOwner) -> Bool) throws {
        try authorizeRead()
        guard let nativeOwner, admits(nativeOwner) else {
            throw EditorDocumentWriteError.rejected(.unqualifiedDispatch)
        }
        try nativeOwner.validateDocument(document)
        guard document.permissions.canEditBlocks, !document.isLocked,
              document.details?.isReadonly == false, document.details?.isArchived != true else {
            throw Failure.permissionDenied
        }
    }

    func currentSelection() -> PinkhaReferenceSelection? {
        guard (try? authorizeRead()) != nil, let excerpt, let input = excerpt.input,
              input.markedTextRange == nil, input.selectedRange == excerpt.range,
              input.textStorage.string.utf8.elementsEqual(excerpt.text.utf8),
              let nativeBlock = document.infoContainer.get(id: excerpt.block.id), nativeBlock == excerpt.block,
              nativeBlock.textContent?.text.utf8.elementsEqual(excerpt.text.utf8) == true,
              let editor, Self.blockID(input: input, editor: editor) == excerpt.block.id,
              input.window === editor.viewIfLoaded?.window else { return nil }
#if PINKHA_NATIVE_T2_AUTHORIZED_READ_V1 && PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1
        guard let originalOwner = excerpt.nativeInputOwner,
              let binding = excerpt.content?.pinkhaSemanticAnchorContext,
              binding.owner == originalOwner, binding.blockID == excerpt.block.id else { return nil }
#endif
        return excerpt.selection
    }

    func selectedAnchor() -> PinkhaSemanticTextAnchor? {
        guard currentSelection() != nil, let excerpt, let input = excerpt.input,
              let attributed = input.attributedText,
              excerpt.range.location < attributed.length else { return nil }
        return PinkhaSemanticAnchorUI.selectedAnchor(in: attributed, range: excerpt.range,
            spaceID: document.spaceId, objectID: document.objectId)
    }

    /// Only footnotes create anchors here.
    func createAnchor() async throws -> PinkhaSemanticTextAnchor {
        try authorizeSave(.footnote)
        if let anchor = selectedAnchor() { return anchor }
        guard currentSelection() != nil, let excerpt, let input = excerpt.input,
              input.isEditable, let text = excerpt.block.textContent,
              (input as? TextViewWithPlaceholder)?.isLockedForEditing != true,
              BlockRestrictionsBuilder.build(textContentType: text.contentType).canApplyOtherMarkup,
              text.contentType != .title, text.contentType != .description else { throw Failure.selectExcerpt }
#if PINKHA_NATIVE_T2_AUTHORIZED_READ_V1 && PINKHA_NATIVE_SEMANTIC_ANCHOR_PAGE154_V1
        let anchor = try PinkhaSemanticTextAnchor(spaceID: document.spaceId, objectID: document.objectId)
        let lease = try PinkhaNativeReadLifetime.shared.lease(forOpenedSpaceID: document.spaceId)
        let service = AnytypeHeartSemanticAnchorService()
        let pending = try await service.prepareVisibleSelection(anchor: anchor, blockID: excerpt.block.id,
            visibleText: excerpt.text, selection: excerpt.range, lease: lease)
        try authorizeSave(.footnote)
        guard currentSelection() == excerpt.selection else { throw Failure.selectExcerpt }
        let capture = try await service.apply(pending)
        try authorizeSave(.footnote)
        try lease.validate()
        guard capture.generation == lease.generation else { throw Failure.staleDocument }
        return anchor
#else
        throw Failure.nativeAnchorUnavailable
#endif
    }

    func revisionHistoryModel() -> PinkhaNativeRevisionController {
        PinkhaNativeRevisionController(objectID: document.objectId, spaceID: document.spaceId,
            metadata: metadata, canEdit: { [self] in
                canEdit && document.permissions.canRestoreVersionHistory
            }, nativeOwner: nativeOwner)
    }

    func finishEditingForExport() throws {
        try authorizeRead()
        // Refuse before ending the user's editing.
        guard nativeOwner != nil else {
            throw PinkhaNativeExportSnapshot.Failure.unavailableDocument
        }
        guard let editor, let input = editor.firstResponderView, input.isFirstResponder else { return }
        guard let textView = input as? UITextView else { throw Failure.unsavedText }
        guard textView.markedTextRange == nil else { throw Failure.composingText }
        guard let blockID = Self.blockID(input: textView, editor: editor) else { throw Failure.unsavedText }
        let text = AttributedTextConverter.asMiddleware(attributedText: textView.attributedText).text
        // The original end-edit delegate submits deferred input to its serial writer.
        guard editor.view.endEditing(true) else { throw Failure.unsavedText }
        exportText = (blockID, text)
    }

    func snapshot(locale: Locale = .current, style: TorahReferenceFormatStyle = .localized,
                  forNavigation: Bool = false) async throws -> PinkhaDocumentExportSnapshot {
        guard nativeOwner?.isReadOnly == true, !forNavigation else {
            return try await captureSnapshot(locale: locale, style: style, forNavigation: forNavigation)
        }
        return try await PinkhaNativeExportSnapshot.whenSaved {
            try await captureSnapshot(locale: locale, style: style, forNavigation: false)
        }
    }

    private func captureSnapshot(locale: Locale, style: TorahReferenceFormatStyle,
                                 forNavigation: Bool) async throws -> PinkhaDocumentExportSnapshot {
        try authorizeRead()
        if (forNavigation || exportText == nil), let excerpt,
           let native = document.infoContainer.get(id: excerpt.block.id)?.textContent,
           !native.text.utf8.elementsEqual(excerpt.text.utf8) { throw Failure.unsavedText }
        let snapshot = try await PinkhaNativeExportSnapshot.capture(document: document,
            locale: locale, citationStyle: style, associations: associations, accountStorage: accountStorage,
            forNavigation: forNavigation, nativeOwner: nativeOwner)
        try authorizeRead()
        if !forNavigation, let exportText {
            // Compare against the native export snapshot after all accepted writes drain.
            // A blank virtual table cell has no text and may have no native block yet.
            let nativeText = snapshot.blocks.first { $0.id.utf8.elementsEqual(exportText.blockID.utf8) }?.text.text ?? ""
            guard nativeText.utf8.elementsEqual(exportText.text.utf8) else { throw Failure.unsavedText }
        }
        return snapshot
    }

    func researchModel() throws -> PinkhaResearchWorkspaceModel {
        try authorizeRead()
        guard let session else { throw Failure.staleDocument }
        let repository = try PinkhaResearchRepository(spaceID: document.spaceId,
            objectID: document.objectId, store: metadata, associations: associations)
        return PinkhaResearchWorkspaceModel(repository: repository, inspectorRepository: session.repository,
            canEdit: { [weak self] in self?.canSave(.studyBoard) == true },
            canInsertIntoDocument: { [weak self] in self?.canEdit == true },
            availableSources: { [weak session] in
                var ids = Set<String>()
                return (session?.associationRecords.map(\.item) ?? []).filter { ids.insert($0.id).inserted }
            }, selectedBlockID: { [weak self] in self?.selectedBlockID },
            questionBlockID: { [weak self] in self?.questionBlockID },
            selectedAnchor: { [weak self] in self?.selectedAnchor() },
            openSource: { [weak self] in self?.openSource($0, related: false) },
            openRelated: { [weak self] in self?.openSource($0, related: true) },
            insertSource: { [weak self] transfer in
                guard let self, let editor = self.editor, let nativeOwner = self.nativeOwner else { throw Failure.staleDocument }
                try self.authorizeWrite()
                _ = try await PinkhaSourceInsertionReceipt.insert(transfer: transfer, from: editor,
                    nativeOwner: nativeOwner, targetBlockID: self.selectedBlockID)
                try self.authorizeWrite()
            }, openQuestion: { [weak self] in self?.openQuestion($0) },
            openDocument: { [weak self] in self?.openObject($0.objectID, spaceID: $0.spaceID, blockID: $0.blockID) },
            nativeOwner: nativeOwner,
            readQuestionTopics: { [weak self] in
                guard let self else { throw Failure.staleDocument }
                try self.authorizeRead()
                let records = try await self.associations.listAssociationRecords(
                    objectId: self.document.objectId, spaceId: self.document.spaceId)
                try self.authorizeRead()
                return records
            })
    }

    func openSource(_ selection: TorahInspectorSelection, related: Bool) {
        performAfterDismiss { [weak self] in
            guard let self else { return }
            self.session?.openResolvedReferenceFromStandaloneSearch(selection)
            if related { self.session?.selectedTool = .relatedDocuments }
        }
    }

    func searchSources() {
        performAfterDismiss { [weak self] in
            guard let self else { return }
            self.session?.presentSearch(scope: self.selectedBlockID.map { .block($0) } ?? .document)
        }
    }

    func linkExistingWriting() {
        performAfterDismiss { [self] in
            guard let editor else { return }
            PinkhaLinkedWriting.presentPicker(from: editor,
                authorize: { [self] in try authorizeWrite() },
                report: { [self] in showNativeMessage($0) })
        }
    }

    func refreshSources() async throws {
        try authorizeRead()
        guard let nativeOwner else { throw EditorDocumentWriteError.rejected(.unqualifiedDispatch) }
        guard let session, originalModel?.torahSession === session else { throw Failure.staleDocument }
        let context = session.associationContext
        guard let manifest = Container.shared.pinkhaBootstrapService().manifest(forSpaceId: document.spaceId),
              manifest.spaceId.utf8.elementsEqual(document.spaceId.utf8), manifest.isFullyProvisioned,
              !manifest.documentAssociationsPropertyKey.isEmpty else {
            throw PinkhaNativeDocumentAssociation.Failure.unavailable
        }
        try await nativeOwner.performRead(contextId: document.objectId, spaceId: document.spaceId,
                                         rpcNames: ["ObjectShow"]) {
            try await BootstrapTorahAssociationManifestProvider.$readOnlyManifest.withValue(manifest) {
                _ = try await session.associationSnapshot(for: context)
            }
        }
        try authorizeRead()
    }

    func showNativeMessage(_ text: String, title: String = PinkhaHeartAuthoringStrings.text("Document")) {
        message = text
        guard let editor, editor.presentedViewController == nil,
              (try? authorizeRead()) != nil else { return }
        if let session, session.selection != nil || session.isSearchPresented || session.isInspectorPending {
            return
        }
        let alert = UIAlertController(title: title, message: text, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: PinkhaHeartAuthoringStrings.text("Close"), style: .default))
        editor.present(alert, animated: true)
    }

    func openObject(_ objectID: String, spaceID: String, blockID: String? = nil) {
        guard spaceID == document.spaceId, !objectID.isEmpty else { return }
        performAfterDismiss { [weak self] in
            self?.editor?.viewModel.router.showEditorScreen(data: .editor(.page(.init(
                objectId: objectID, spaceId: spaceID, blockId: blockID))))
        }
    }

    func navigate(_ blockID: String) {
        let generation = beginNavigation()
        guard document.infoContainer.get(id: blockID) != nil else { return }
        reveal(blockID, generation: generation, reference: nil)
    }

    /// A child hands off identity, never a projected range detached from the
    /// native text that produced it. The root owns cancellation and dismissal.
    func navigateReference(_ anchor: PinkhaSemanticTextAnchor, bodyBlockID: String) {
        navigateAnchor(anchor, bodyBlockID: bodyBlockID)
    }

    private struct ReferenceTarget {
        let anchor: PinkhaSemanticTextAnchor
        let range: NSRange
        let text: String
        let source: PinkhaNativeFootnoteSourceFence
        let witness: PinkhaNativeFootnoteSourceFence
        let bodyBlockID: String?
    }

    private func navigateAnchor(_ anchor: PinkhaSemanticTextAnchor, bodyBlockID: String?) {
        let generation = beginNavigation()
        do {
            try authorizeRead()
            guard let editor else { throw Failure.staleDocument }
            // Keep the accepted presentation identity across snapshot awaits;
            // a newly reserved Inspector must never be dismissed by this request.
            let acceptedContext = try PinkhaNativeBlockNavigation.Context(editor: editor, presentation: .unchanged)
            guard anchor.belongsTo(spaceID: document.spaceId, objectID: document.objectId) else {
                throw Failure.staleDocument
            }
            if let bodyBlockID {
                _ = try PinkhaNativeFootnoteSourceFence.validateBody(anchor: anchor,
                    bodyBlockID: bodyBlockID, in: document)
            }
            // Freeze at the accepted user action, before this Task can suspend.
            // The fence ignores disclosure state, but retains native text, marks,
            // child order and note identity through the ensuing snapshot read.
            let source = try PinkhaNativeFootnoteSourceFence(document: document)
            navigationTask = Task { @MainActor [weak self] in
                guard let self else { return }
                do {
                    let current = try await self.snapshot(forNavigation: true)
                    try self.authorizeRead()
                    try acceptedContext.validate()
                    try source.validate(in: self.document)
                    guard generation == self.navigationGeneration else { throw CancellationError() }
                    let fragments: [PinkhaSemanticTextAnchorResolver.Fragment]
                    if let bodyBlockID {
                        let projected = try await PinkhaNativeFootnoteProjection.make(current)
                        try self.authorizeRead()
                        try acceptedContext.validate()
                        try source.validate(in: self.document)
                        guard generation == self.navigationGeneration else { throw CancellationError() }
                        guard let body = current.blocks.first(where: { $0.id == bodyBlockID }),
                              body.footnoteAnchor == anchor,
                              let entry = projected.entries.first(where: {
                                  $0.anchor == anchor && $0.bodyBlocks.contains(where: { $0.id == bodyBlockID })
                              }) else { throw Failure.missingAnchor }
                        fragments = entry.fragments
                    } else {
                        let work = Task.detached(priority: .userInitiated) {
                            try Task.checkCancellation()
                            return try PinkhaSemanticTextAnchorResolver.resolve(anchor,
                                spaceID: current.spaceID, objectID: current.objectID,
                                blocks: current.blocks.map { .init(id: $0.id, content: $0.text) })
                        }
                        let result = try await withTaskCancellationHandler {
                            try await work.value
                        } onCancel: { work.cancel() }
                        try self.authorizeRead()
                        try acceptedContext.validate()
                        try source.validate(in: self.document)
                        guard generation == self.navigationGeneration else { throw CancellationError() }
                        switch result {
                        case .resolved(let resolved): fragments = resolved
                        case .missing: throw Failure.missingAnchor
                        case .ambiguous: throw Failure.ambiguousAnchor
                        }
                    }
                    // A second live copy of this anchor can lie outside the
                    // resolved fragments. Compare the entire native projection
                    // once, including original child order and note fields.
                    try PinkhaNativeFootnoteSourceFence.validateProjection(current, in: self.document)
                    guard let fragment = bodyBlockID == nil ? fragments.first : fragments.last,
                          let block = current.blocks.first(where: { $0.id == fragment.blockID }),
                          Range(fragment.range, in: block.text.text) != nil else {
                        throw Failure.missingAnchor
                    }
                    let relevantIDs = fragments.map(\.blockID) + (bodyBlockID.map { [$0] } ?? [])
                    let witness = try source.witness(for: relevantIDs, in: self.document)
                    let reference = ReferenceTarget(anchor: anchor, range: fragment.range,
                        text: block.text.text, source: source, witness: witness, bodyBlockID: bodyBlockID)
                    // The child no longer dismisses itself. Only this actual
                    // handoff may survive the workspace's onDismiss callback.
                    self.navigationTask = nil
                    self.reveal(fragment.blockID, generation: generation, reference: reference)
                } catch is CancellationError {
                    if generation == self.navigationGeneration { self.navigationTask = nil }
                } catch {
                    guard generation == self.navigationGeneration else { return }
                    self.navigationTask = nil
                    self.message = PinkhaAuthoringMessages.message(for: error)
                }
            }
        } catch {
            message = PinkhaAuthoringMessages.message(for: error)
        }
    }

    private func reveal(_ blockID: String, generation: UInt64, reference: ReferenceTarget?) {
        performAfterDismiss(forNavigation: generation) { [self] in
            guard generation == navigationGeneration, let editor else { return }
            // Only the closing sheet owns this controller. Held weakly, it could be gone before
            // the task starts, and the jump was dropped without a message. Ends within seconds.
            navigationTask = Task { @MainActor [self, weak editor] in
                guard let editor else { return }
                defer {
                    if generation == self.navigationGeneration {
                        self.navigationTask = nil
                        self.dismissalHandoffGeneration = nil
                    }
                }
                let jump = editor.beginPinkhaJump()
                do {
                    try self.authorizeRead()
                    let context = try PinkhaNativeBlockNavigation.Context(editor: editor, presentation: .uncovered)
                    try await PinkhaNativeBlockNavigation.reveal(blockID: blockID, from: editor, jump: jump,
                        validateTarget: {
                            try self.authorizeRead()
                            guard generation == self.navigationGeneration else { throw CancellationError() }
                            if let reference {
                                try reference.witness.validate(in: self.document)
                                if let bodyBlockID = reference.bodyBlockID {
                                    _ = try PinkhaNativeFootnoteSourceFence.validateBody(anchor: reference.anchor,
                                        bodyBlockID: bodyBlockID, in: self.document)
                                }
                            }
                        })
                    try Task.checkCancellation()
                    try self.authorizeRead()
                    // Actor resumption follows the helper's final check. A new
                    // presentation may have reserved the editor in between.
                    try context.validate()
                    guard generation == self.navigationGeneration, editor.pinkhaJump == jump else { throw CancellationError() }
                    guard let reference else { return }
                    // One whole-source check after the layout wait also rejects
                    // a newly duplicated anchor outside the small target witness.
                    try reference.source.validate(in: self.document)
                    let range = reference.range
                    let expectedText = reference.text
                    guard self.document.infoContainer.get(id: blockID)?.textContent?.text.utf8.elementsEqual(expectedText.utf8) == true,
                          Range(range, in: expectedText) != nil else { throw Failure.staleDocument }
                    editor.collectionView.layoutIfNeeded()
                    for cell in editor.collectionView.visibleCells {
                        guard let content = Self.textContent(in: cell, blockID: blockID) else { continue }
                        let input = content.textView.textView
                        guard input.window === editor.viewIfLoaded?.window,
                              input.markedTextRange == nil,
                              input.textStorage.string.utf8.elementsEqual(expectedText.utf8),
                              PinkhaSemanticAnchorUI.selectedAnchor(in: input.textStorage, range: range,
                                  spaceID: self.document.spaceId, objectID: self.document.objectId) == reference.anchor else {
                            throw Failure.staleDocument
                        }
                        input.selectedRange = range
                        input.scrollRangeToVisible(range)
                        UIAccessibility.post(notification: .layoutChanged, argument: input)
                        return
                    }
                    throw Failure.navigationUnavailable
                } catch is CancellationError {
                    // A newer navigation or retired editor owns the next action.
                } catch {
                    guard generation == self.navigationGeneration, editor.pinkhaJump == jump else { return }
                    self.showNativeMessage(PinkhaAuthoringMessages.message(for: error))
                }
            }
        }
    }

    @discardableResult
    private func beginNavigation() -> UInt64 {
        navigationTask?.cancel()
        navigationTask = nil
        dismissalHandoffGeneration = nil
        navigationGeneration &+= 1
        return navigationGeneration
    }

    func cancelPendingNavigation() { beginNavigation() }

    /// Closing a sheet retires unresolved requests. The sole exception is the
    /// explicit current action handoff that initiated its own dismissal.
    func presentationDidDisappear() {
        guard dismissalHandoffGeneration != navigationGeneration else { return }
        cancelPendingNavigation()
    }

    private func openQuestion(_ question: PinkhaOpenQuestion) {
        guard question.spaceID == document.spaceId, question.objectID == document.objectId else { return }
        guard let anchor = question.anchor else { navigate(question.blockID); return }
        navigateAnchor(anchor, bodyBlockID: nil)
    }

    private func performAfterDismiss(forNavigation generation: UInt64? = nil,
                                     _ action: @escaping @MainActor () -> Void) {
        if let generation {
            guard generation == navigationGeneration else { return }
        } else {
            // Inspector, Library, another document and linking are competing
            // user actions; an older anchor resolution must not dismiss them.
            cancelPendingNavigation()
        }
        let actionGeneration = navigationGeneration
        dismissalHandoffGeneration = actionGeneration
        do { try authorizeRead() } catch {
            dismissalHandoffGeneration = nil
            message = PinkhaAuthoringMessages.message(for: error)
            return
        }
        let complete: () -> Void = { [self] in
            guard actionGeneration == navigationGeneration,
                  (try? self.authorizeRead()) != nil else { return }
            action()
            if generation == nil, actionGeneration == navigationGeneration {
                dismissalHandoffGeneration = nil
            }
        }
        if let presentation, presentation.presentingViewController != nil {
            presentation.dismiss(animated: true, completion: complete)
        } else if editor?.presentedViewController == nil {
            complete()
        } else {
            dismissalHandoffGeneration = nil
        }
    }

    var isPanelPresented: Bool { presentation?.presentingViewController != nil }

    func makeFootnoteNavigator(
        id: UUID,
        presentationIsCurrent: @escaping @MainActor () -> Bool
    ) throws -> PinkhaNativeFootnoteNavigator {
        try authorizeRead()
        guard let editor else { throw Failure.staleDocument }
        return try PinkhaNativeFootnoteNavigator(id: id, controller: self, editor: editor,
            presentationIsCurrent: presentationIsCurrent,
            navigateBody: { [weak self] request in
                guard let self else { throw Failure.staleDocument }
                try self.navigateFootnoteNavigatorBody(request)
            })
    }

    private func navigateFootnoteNavigatorBody(
        _ request: PinkhaNativeFootnoteNavigator.BodyNavigation
    ) throws {
        try authorizeRead()
        try request.validateBeforeDismissal()
        let generation = beginNavigation()
        performAfterDismiss(forNavigation: generation) { [self] in
            guard generation == navigationGeneration else { return }
            navigationTask = Task { @MainActor [weak self] in
                guard let self else { return }
                defer {
                    if generation == self.navigationGeneration {
                        self.navigationTask = nil
                        self.dismissalHandoffGeneration = nil
                    }
                }
                do {
                    try await request.revealAfterActualDismissal {
                        try self.authorizeRead()
                        guard generation == self.navigationGeneration else {
                            throw CancellationError()
                        }
                    }
                } catch is CancellationError {
                    // The existing owner cancellation remains authoritative.
                } catch {
                    guard generation == self.navigationGeneration else { return }
                    self.showNativeMessage(PinkhaAuthoringMessages.message(for: error))
                }
            }
        }
    }

    private static func blockID(input: UIView, editor: EditorPageController) -> String? {
        var parent: UIView? = input
        while let current = parent {
            // Native text components know their exact identity, including a
            // text cell inside a table. The outer table row is not that identity.
            if let content = current as? TextBlockContentView { return content.pinkhaMiniAppsBlockID }
            if let cell = current as? UICollectionViewCell,
               let index = editor.collectionView.indexPath(for: cell),
               let item = editor.dataSource.itemIdentifier(for: index),
               case .block(let block) = item { return block.blockId }
            parent = current.superview
        }
        return nil
    }

    private static func textContent(in view: UIView, blockID: String) -> TextBlockContentView? {
        if let content = view as? TextBlockContentView, content.pinkhaMiniAppsBlockID == blockID { return content }
        for child in view.subviews {
            if let content = textContent(in: child, blockID: blockID) { return content }
        }
        return nil
    }

    private static func containingTextContent(_ input: UIView) -> TextBlockContentView? {
        var parent: UIView? = input
        while let view = parent {
            if let content = view as? TextBlockContentView { return content }
            parent = view.superview
        }
        return nil
    }
}

extension EnvironmentValues {
    @Entry var pinkhaAuthoringEditor: (@MainActor () -> EditorPageController?)? = nil
}

@MainActor
struct PinkhaAuthoringVersionHistory<Content: View>: View {
    @Environment(\.pinkhaAuthoringEditor) private var editor
    @State private var editionPresentation: EditionPresentation?
    let data: VersionHistoryData
    let content: Content

    init(data: VersionHistoryData, @ViewBuilder content: () -> Content) {
        self.data = data
        self.content = content()
    }

    var body: some View {
        content
            .safeAreaInset(edge: .bottom, spacing: 0) {
                if editor != nil {
                    StandardButton(PinkhaAuthoringAction.history.title, style: .secondaryMedium) {
                        guard let editor = editor?(), let controller = PinkhaAuthoringCoordinator.makeController(from: editor),
                              controller.document.objectId.utf8.elementsEqual(data.objectId.utf8),
                              controller.document.spaceId.utf8.elementsEqual(data.spaceId.utf8),
                              (try? controller.authorizeRead()) != nil else { return }
                        editionPresentation = EditionPresentation(controller: controller)
                    }
                    .accessibilityIdentifier("pinkha.authoring.open.history")
                    .padding(.vertical, 16)
                    .padding(.horizontal, 20)
                    .overlay(alignment: .top) { AnytypeDivider() }
                    .background(Color.Background.secondary)
                }
            }
            .sheet(item: $editionPresentation) { presentation in
                PinkhaRevisionHistoryView(model: presentation.controller.revisionHistoryModel())
            }
    }

    private struct EditionPresentation: Identifiable {
        let id = UUID()
        let controller: PinkhaAuthoringController
    }
}

private struct PinkhaAuthoringPanel: View {
    @ObservedObject var controller: PinkhaAuthoringController
    let action: PinkhaAuthoringAction
    private let research: PinkhaResearchWorkspaceModel?
    private let footnoteNavigator: PinkhaNativeFootnoteNavigator?

    init(action: PinkhaAuthoringAction, controller: PinkhaAuthoringController) throws {
        self.action = action
        self.controller = controller
        research = action == .research ? try controller.researchModel() : nil
        footnoteNavigator = action == .footnoteNavigator
            ? try controller.makeFootnoteNavigator(id: UUID(), presentationIsCurrent: { [weak controller] in
                controller?.isPanelPresented == true
            }) : nil
        if action == .references, controller.currentSelection() == nil {
            throw PinkhaAuthoringController.Failure.selectExcerpt
        }
    }

    var body: some View {
        destinationView(action)
            .onDisappear { controller.presentationDidDisappear() }
    }

    @ViewBuilder private func destinationView(_ destination: PinkhaAuthoringAction) -> some View {
        switch destination {
        case .research:
            if let research { PinkhaResearchWorkspaceView(model: research) }
        case .references:
            if let selection = controller.currentSelection(), let session = controller.session {
                PinkhaReferenceRecognitionView(selection: selection,
                    currentSelection: { controller.currentSelection() }, confirm: { candidate, frozen in
                        try controller.authorizeWrite()
                        guard let owner = controller.nativeOwner else {
                            throw EditorDocumentWriteError.rejected(.unqualifiedDispatch)
                        }
                        try await owner.performMutation(contextId: controller.document.objectId,
                            requiredPermissions: [.editRelationValues]) {
                                try await PinkhaReferenceAssociationBridge.confirm(candidate: candidate,
                                    selection: frozen, session: session,
                                    isCurrentSelection: { controller.currentSelection() == frozen })
                            }
                    })
            }
        case .history:
            PinkhaRevisionHistoryView(model: controller.revisionHistoryModel())
        case .quickIdeas:
            PinkhaQuickIdeaCaptureView(parentObjectID: controller.document.objectId,
                spaceID: controller.document.spaceId, source: controller.session?.currentAssociations.first,
                metadata: controller.metadata, authorize: { try controller.authorizeWrite() },
                openObject: { controller.openObject($0, spaceID: $1) }, nativeOwner: controller.nativeOwner,
                startsInNativeCapture: true)
        case .footnoteNavigator:
            if let footnoteNavigator {
                PinkhaFootnoteNavigatorView(session: footnoteNavigator)
            }
        case .footnotes:
            PinkhaNativeFootnotesView(model: PinkhaNativeFootnotesController(
                objectID: controller.document.objectId, spaceID: controller.document.spaceId,
                snapshot: { try await controller.snapshot(forNavigation: true) }, createAnchor: { try await controller.createAnchor() },
                selectedBlockID: { controller.selectedBlockID }, navigate: { controller.navigate($0) },
                authorize: { try controller.authorizeSave(.footnote) },
                navigateReference: { controller.navigateReference($0, bodyBlockID: $1) }, nativeOwner: controller.nativeOwner))
        case .sourceSearch, .linkExisting:
            EmptyView()
        case .export:
            PinkhaAuthoringExportView(controller: controller)
        }
    }


}

private struct PinkhaAuthoringExportView: View {
    private struct ExportOptions: Equatable {
        var language = "he"
        var style: TorahReferenceFormatStyle = .localized
    }

    let controller: PinkhaAuthoringController
    @Environment(\.locale) private var locale
    @Environment(\.dismiss) private var dismiss
    @State private var options = ExportOptions()
    @State private var didInitializeOptions = false
    @State private var presentation = PinkhaDocumentExportPresentation<ExportOptions>()
    @State private var message: String?
    @State private var operation: Task<Void, Never>?
    @State private var showsShare = false

    var body: some View {
        VStack(spacing: 0) {
            PinkhaSheetHeader(title: tr("Export document"), closeTitle: tr("Close"),
                              closeIdentifier: "pinkha.authoring.export.close") { dismiss() }
            ScrollView {
                VStack(alignment: .leading, spacing: 0) {
                    SectionHeaderView(title: tr("Citation format"), increasedTopPadding: false)
                    PinkhaSheetMenuRow(title: tr("Export language"),
                                       value: options.language == "he" ? "עברית" : "English") {
                        Picker(tr("Export language"), selection: languageSelection) {
                            Text("עברית").tag("he"); Text("English").tag("en")
                        }
                        .pickerStyle(.inline)
                        .labelsHidden()
                    }
                    PinkhaSheetMenuRow(title: tr("Display"), value: styleTitle(options.style)) {
                        Picker(tr("Display"), selection: styleSelection) {
                            ForEach([TorahReferenceFormatStyle.localized, .canonical, .qualified], id: \.self) { style in
                                Text(styleTitle(style)).tag(style)
                            }
                        }
                        .pickerStyle(.inline)
                        .labelsHidden()
                    }
                    if let message { PinkhaSheetMessage(text: message) }
                    VStack(spacing: 8) {
                        StandardButton("DOCX", style: .secondaryMedium) { export(.docx) }
                            .accessibilityIdentifier("pinkha.authoring.export.docx")
                        StandardButton("PDF", style: .secondaryMedium) { export(.pdf) }
                            .accessibilityIdentifier("pinkha.authoring.export.pdf")
                        if presentation.isExporting {
                            CircleLoadingView().frame(width: 32, height: 32)
                        }
                        if presentation.resultURL != nil {
                            StandardButton(tr("Save or share"), style: .primaryMedium) { showsShare = true }
                        }
                    }
                    .frame(maxWidth: .infinity)
                    .padding(.top, 20)
                }
                .padding(.horizontal, 20)
                .padding(.bottom, 20)
                .disabled(presentation.isExporting)
            }
            .scrollIndicators(.never)
        }
        .background(Color.Background.secondary)
        .sheet(isPresented: $showsShare) {
            if let url = presentation.resultURL { ActivityView(activityItems: [url]) }
        }
        .onAppear {
            guard !didInitializeOptions else { return }
            didInitializeOptions = true
            updateOptions(ExportOptions(language: locale.language.languageCode?.identifier == "he" ? "he" : "en"))
        }
        .onDisappear { operation?.cancel() }
    }

    private func styleTitle(_ style: TorahReferenceFormatStyle) -> String {
        switch style {
        case .canonical: tr("Canonical")
        case .qualified: tr("Qualified")
        default: tr("Localized")
        }
    }

    private var languageSelection: Binding<String> {
        Binding(get: { options.language }, set: { updateOptions(ExportOptions(language: $0, style: options.style)) })
    }

    private var styleSelection: Binding<TorahReferenceFormatStyle> {
        Binding(get: { options.style }, set: { updateOptions(ExportOptions(language: options.language, style: $0)) })
    }

    private func updateOptions(_ value: ExportOptions) {
        guard !presentation.isExporting, value != options else { return }
        options = value
        presentation.optionsChanged(to: value)
        message = nil
    }

    private func export(_ format: PinkhaNativeDocumentExporter.Format) {
        guard let request = presentation.begin(options: options) else { return }
        message = nil
        operation = Task { @MainActor in
            var produced: URL?
            do {
                let snapshot = try await controller.snapshot(
                    locale: Locale(identifier: request.options.language), style: request.options.style)
                // Formatting reads the immutable snapshot; canonical source data is never rewritten.
                let work = Task.detached(priority: .userInitiated) {
                    try PinkhaNativeDocumentExporter.export(snapshot, format: format)
                }
                let output = try await withTaskCancellationHandler {
                    try await work.value
                } onCancel: { work.cancel() }
                produced = output
                try Task.checkCancellation()
                try controller.authorizeRead()
                guard presentation.complete(request, result: output, currentOptions: options) else {
                    try? FileManager.default.removeItem(at: output.deletingLastPathComponent())
                    return
                }
            } catch {
                if let produced { try? FileManager.default.removeItem(at: produced.deletingLastPathComponent()) }
                guard presentation.fail(request) else { return }
                if !(error is CancellationError) { message = PinkhaAuthoringMessages.message(for: error) }
            }
        }
    }

    private func tr(_ key: String.LocalizationValue) -> String { PinkhaHeartAuthoringStrings.text(key, locale: locale) }
}
