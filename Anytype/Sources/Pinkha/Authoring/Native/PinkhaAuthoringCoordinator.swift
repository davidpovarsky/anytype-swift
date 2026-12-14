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

/// One downstream entry point from the original editor. Every destination below
/// operates on that editor's original account, Space, object and native services.
@MainActor
enum PinkhaAuthoringCoordinator {
    static var menuTitle: String { PinkhaAuthoringStrings.text("כתיבה ולימוד", "Writing & study") }

    static func present(from editor: EditorPageController, pageNavigation: PageNavigation? = nil) {
        guard editor.presentedViewController == nil,
              let windowID = editor.viewIfLoaded?.window?.windowScene?.session.persistentIdentifier,
              !windowID.isEmpty,
              let model = editor.viewModel, model.document.isOpened,
              model.document.mode.isHandling else { return }
        // The original Inspector reserves its child slot before UIKit has a
        // presented controller. This also applies to the direct menu path when
        // no inline authoring host is mounted.
        if let session = model.torahSession {
            guard session.selection == nil, !session.isSearchPresented,
                  !session.isInspectorPending else { return }
        }
        let pageNavigation = pageNavigation ?? editor.pinkhaAuthoringHost?.pageNavigation
        let controller = PinkhaAuthoringController(editor: editor, windowID: windowID)
        // End native editing through its existing delegate. Snapshot generation
        // still refuses a visible text/native-model mismatch; this is not an ack.
        editor.view.endEditing(true)
        let content = PinkhaAuthoringWorkspaceView(controller: controller, hasLibraryNavigation: pageNavigation != nil)
        let host: UIViewController
        if let pageNavigation { host = UIHostingController(rootView: content.pageNavigation(pageNavigation)) }
        else { host = UIHostingController(rootView: content) }
        host.modalPresentationStyle = .pageSheet
        if let sheet = host.sheetPresentationController {
            sheet.detents = [.large()]
            sheet.prefersGrabberVisible = true
        }
        editor.present(host, animated: true)
    }
}

@MainActor
final class PinkhaAuthoringController: ObservableObject {
    enum Failure: LocalizedError {
        case staleDocument, permissionDenied, unsavedText, selectExcerpt, nativeAnchorUnavailable
        case missingAnchor, ambiguousAnchor, insertionUnconfirmed, navigationUnavailable

        var errorDescription: String? {
            switch self {
            case .staleDocument: PinkhaAuthoringStrings.text("המסמך או המרחב השתנו. פתח את כלי הכתיבה מחדש.", "The document or Space changed. Reopen the writing tools.")
            case .permissionDenied: PinkhaAuthoringStrings.text("אין הרשאה לערוך את המסמך הזה.", "You cannot edit this document.")
            case .unsavedText: PinkhaAuthoringStrings.text("העריכה האחרונה עדיין נשמרת. חזור למסמך ונסה שוב לאחר השמירה.", "The latest edit is still saving. Return to the document and try again after it is saved.")
            case .selectExcerpt: PinkhaAuthoringStrings.text("בחר תחילה קטע טקסט במסמך, ואז פתח את כלי הכתיבה.", "First select an excerpt in the document, then open the writing tools.")
            case .nativeAnchorUnavailable: PinkhaAuthoringStrings.text("שירות העוגנים המקורי אינו זמין בבנייה זו.", "The native anchor service is unavailable in this build.")
            case .missingAnchor: PinkhaAuthoringStrings.text("הקטע שאליו הפנתה ההערה נמחק. אפשר לפתוח את גוף ההערה.", "The referenced excerpt was deleted. The note body is still available.")
            case .ambiguousAnchor: PinkhaAuthoringStrings.text("נמצאו כמה עותקים של העוגן. יש לבדוק אותם במסמך.", "Multiple copies of this anchor were found. Review them in the document.")
            case .insertionUnconfirmed: PinkhaAuthoringStrings.text("לא ניתן לאמת את הוספת המקור. בדוק את המסמך לפני ניסיון נוסף.", "The source insertion could not be confirmed. Check the document before retrying.")
            case .navigationUnavailable: PinkhaAuthoringStrings.text("לא ניתן להציג כעת את הקטע המבוקש. פתח את המסמך ונסה שוב.", "The requested excerpt cannot be displayed right now. Open the document and try again.")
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

    /// The fallback sidebar uses the same cancellable navigation as the mounted
    /// editor, without retaining the controller through its own callback.
    @MainActor private final class SidebarNavigationTarget {
        weak var controller: PinkhaAuthoringController?
        func navigate(_ blockID: String) { controller?.navigate(blockID) }
    }

    @Published var message: String?
    let document: any BaseDocumentProtocol
    let metadata: AnytypePinkhaResearchMetadataStore
    let nativeOwner: EditorDocumentWriteOwner?
    let session: TorahEditorSession?
    let sidebar: PinkhaAuthoringSidebarModel
    private weak var editor: EditorPageController?
    private weak var originalModel: (any EditorPageViewModelProtocol)?
    private let accountStorage: any BasicUserInfoStorageProtocol
    private let accountID: String
    private let windowID: String
    private let excerpt: SelectedExcerpt?
    private let blockIDAtEntry: String?
    private let explicitBlockSelection: PinkhaNativeBlockQuestions.CapturedBlock?
    private let associations = AnytypeTorahAssociationRepository()
    private var navigationTask: Task<Void, Never>?
    private var navigationGeneration: UInt64 = 0
    private var dismissalHandoffGeneration: UInt64?

    init(editor: EditorPageController, windowID: String,
         explicitBlockSelection: PinkhaNativeBlockQuestions.CapturedBlock? = nil) {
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
        let input = explicitBlockSelection == nil ? editor.firstResponderView as? UITextView : nil
        let blockID = explicitBlockSelection?.scope.blockID
            ?? input.flatMap { Self.blockID(input: $0, editor: editor) }
            ?? editor.collectionView.indexPathsForSelectedItems?.first.flatMap {
                guard let item = editor.dataSource.itemIdentifier(for: $0),
                      case .block(let block) = item else { return nil }
                return block.blockId
            }
        blockIDAtEntry = blockID
        if let input, let blockID, let block = model.document.infoContainer.get(id: blockID) {
            excerpt = try? SelectedExcerpt(input: input, block: block,
                spaceID: model.document.spaceId, objectID: model.document.objectId)
        } else { excerpt = nil }
        let originalDocument = model.document
        let originalAccount = accountStorage
        let originalAccountID = accountID
        let originalOwner = nativeOwner
        let isOriginalContextCurrent: () -> Bool = { [weak editor, weak model] in
            guard let editor, let model, editor.viewModel === model,
                  model.document === originalDocument, originalDocument.isOpened,
                  originalDocument.mode.isHandling,
                  editor.viewIfLoaded?.window?.windowScene?.session.persistentIdentifier == windowID,
                  !originalAccountID.isEmpty, originalAccount.usersId == originalAccountID else { return false }
            if let originalOwner {
                guard model.pinkhaOriginalWriteOwner === originalOwner,
                      (try? originalOwner.validateDocument(originalDocument)) != nil else { return false }
            }
            return true
        }
        if let mountedSidebar = editor.pinkhaAuthoringHost?.sidebar {
            sidebar = mountedSidebar
        } else {
            let target = SidebarNavigationTarget()
            sidebar = PinkhaAuthoringSidebarModel(document: model.document, accountID: accountID,
                windowID: windowID, isCurrent: isOriginalContextCurrent,
                canNavigate: { originalDocument.infoContainer.get(id: $0) != nil },
                makeSearchContext: { [weak editor] in
                    guard isOriginalContextCurrent(), let editor else {
                        throw PinkhaNativeBlockNavigationError.staleContext
                    }
                    return try PinkhaNativeBlockNavigation.Context(editor: editor, presentation: .unchanged)
                },
                jump: { [target] blockID in target.navigate(blockID) })
            target.controller = self
        }
    }

    deinit { navigationTask?.cancel() }

    var selectedBlockID: String? {
        if let explicitBlockSelection, !explicitBlockSelection.isCurrent { return nil }
        guard (try? authorizeRead()) != nil, let blockIDAtEntry,
              document.infoContainer.get(id: blockIDAtEntry) != nil else { return nil }
        return blockIDAtEntry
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

    func authorizeWrite() throws {
        try authorizeRead()
        guard let nativeOwner else { throw EditorDocumentWriteError.rejected(.unqualifiedDispatch) }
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

    func createAnchor() async throws -> PinkhaSemanticTextAnchor {
        try authorizeWrite()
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
        try authorizeWrite()
        guard currentSelection() == excerpt.selection else { throw Failure.selectExcerpt }
        let capture = try await service.apply(pending)
        try authorizeWrite()
        try lease.validate()
        guard capture.generation == lease.generation else { throw Failure.staleDocument }
        return anchor
#else
        throw Failure.nativeAnchorUnavailable
#endif
    }

    func snapshot(locale: Locale = .current, style: TorahReferenceFormatStyle = .localized,
                  forNavigation: Bool = false) async throws -> PinkhaDocumentExportSnapshot {
        try authorizeRead()
        if let excerpt, let native = document.infoContainer.get(id: excerpt.block.id)?.textContent,
           !native.text.utf8.elementsEqual(excerpt.text.utf8) { throw Failure.unsavedText }
        let snapshot = try await PinkhaNativeExportSnapshot.capture(document: document,
            locale: locale, citationStyle: style, associations: associations, accountStorage: accountStorage,
            forNavigation: forNavigation, nativeOwner: nativeOwner)
        try authorizeRead()
        return snapshot
    }

    func researchModel() throws -> PinkhaResearchWorkspaceModel {
        try authorizeRead()
        guard let session else { throw Failure.staleDocument }
        let repository = try PinkhaResearchRepository(spaceID: document.spaceId,
            objectID: document.objectId, store: metadata, associations: associations)
        return PinkhaResearchWorkspaceModel(repository: repository, inspectorRepository: session.repository,
            canEdit: { [weak self] in self?.canEdit == true },
            availableSources: { [weak session] in
                var ids = Set<String>()
                return (session?.associationRecords.map(\.item) ?? []).filter { ids.insert($0.id).inserted }
            }, selectedBlockID: { [weak self] in self?.selectedBlockID },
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

    func openDocumentAssociation(_ request: PinkhaNativeDocumentAssociation.Request) {
        performAfterDismiss { [weak self] in
            guard let self, let editor = self.editor else { return }
            do { try request.open(from: editor) }
            catch { self.showNativeMessage(PinkhaAuthoringMessages.message(for: error)) }
        }
    }

    func openLinkedDocument(_ request: PinkhaNativeLinkedDocument.Request) {
        performAfterDismiss { [weak self] in
            guard let self, let editor = self.editor else { return }
            do { try request.open(from: editor) }
            catch { self.showNativeMessage(PinkhaAuthoringMessages.message(for: error)) }
        }
    }

    func openAttachmentPreview(_ request: PinkhaNativeAttachmentPreview.Request) {
        performAfterDismiss { [weak self] in
            guard let self, let editor = self.editor else { return }
            do { try request.open(from: editor) }
            catch { self.showNativeMessage(PinkhaAuthoringMessages.message(for: error)) }
        }
    }

    func openBacklinks(_ request: PinkhaNativeBacklinks.Request) {
        performAfterDismiss { [weak self] in
            guard let self, let editor = self.editor else { return }
            do { try request.open(from: editor) }
            catch { self.showNativeMessage(PinkhaAuthoringMessages.message(for: error)) }
        }
    }

    func showOriginalLibrary() {
        performAfterDismiss { [self] in editor?.viewModel.showWidgets() }
    }

    /// The mounted host retains the original Library navigation and scene state.
    /// A detached tools sheet falls back to its existing modal outline.
    func showInlineSidebar() -> Bool {
        guard let host = editor?.pinkhaAuthoringHost, host.pageNavigation != nil else { return false }
        performAfterDismiss { [weak host] in host?.showSidebar() }
        return true
    }

    func linkExistingWriting() {
        performAfterDismiss { [self] in
            guard let editor else { return }
            PinkhaLinkedWriting.presentPicker(from: editor,
                authorize: { [self] in try authorizeWrite() },
                report: { [self] in showNativeMessage($0) })
        }
    }

    func refreshSources() async {
        do {
            guard let nativeOwner else { throw EditorDocumentWriteError.rejected(.unqualifiedDispatch) }
            try await nativeOwner.performRead(contextId: document.objectId, spaceId: document.spaceId,
                rpcNames: ["ObjectShow", "ObjectSearch", "ObjectSearchWithMeta"]) { [self] in
                    await session?.refreshAssociationSnapshot()
                }
        } catch { message = PinkhaAuthoringMessages.message(for: error) }
    }

    private func showNativeMessage(_ text: String) {
        message = text
        guard let editor, editor.presentedViewController == nil,
              (try? authorizeRead()) != nil else { return }
        if let session, session.selection != nil || session.isSearchPresented || session.isInspectorPending {
            return
        }
        let alert = UIAlertController(title: PinkhaAuthoringCoordinator.menuTitle, message: text, preferredStyle: .alert)
        alert.addAction(UIAlertAction(title: PinkhaAuthoringStrings.text("סגור", "Close"), style: .default))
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
            navigationTask = Task { @MainActor [weak self, weak editor] in
                guard let self, let editor else { return }
                defer {
                    if generation == self.navigationGeneration {
                        self.navigationTask = nil
                        self.dismissalHandoffGeneration = nil
                    }
                }
                do {
                    try self.authorizeRead()
                    let context = try PinkhaNativeBlockNavigation.Context(editor: editor, presentation: .uncovered)
                    try await PinkhaNativeBlockNavigation.reveal(blockID: blockID, from: editor,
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
                    guard generation == self.navigationGeneration else { throw CancellationError() }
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
                    guard generation == self.navigationGeneration else { return }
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
        editor?.dismiss(animated: true) { [self] in
            guard actionGeneration == navigationGeneration,
                  (try? self.authorizeRead()) != nil else { return }
            action()
            if generation == nil, actionGeneration == navigationGeneration {
                dismissalHandoffGeneration = nil
            }
        }
    }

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

private enum PinkhaAuthoringDestination: String, Identifiable {
    case research, references, history, quickIdeas, footnotes, sidebar, export
    case footnoteNavigator
    var id: Self { self }
}

private struct PinkhaAuthoringWorkspaceView: View {
    @StateObject var controller: PinkhaAuthoringController
    let hasLibraryNavigation: Bool
    @Environment(\.locale) private var locale
    @Environment(\.dismiss) private var dismiss
    @State private var destination: PinkhaAuthoringDestination?
    @State private var research: PinkhaResearchWorkspaceModel?
    @State private var footnoteNavigator: PinkhaNativeFootnoteNavigator?

    var body: some View {
        NavigationStack {
            List {
                if let message = controller.message { Section { Text(message).foregroundStyle(.secondary) } }
                Section(tr("לימוד", "Study")) {
                    item(.research, "לוח סוגיה, מקורות וצריך עיון", "Study board, sources and questions", "rectangle.split.3x1")
                    Button { controller.searchSources() } label: { Label(tr("חפש מקור תורני", "Find a Torah source"), systemImage: "magnifyingglass") }
                        .disabled(controller.session == nil)
                    item(.references, "זיהוי מראי מקומות בקטע שנבחר", "Recognize references in selected text", "text.magnifyingglass")
                }
                Section(tr("כתיבה", "Writing")) {
                    item(.footnotes, "הערות שוליים", "Footnotes", "text.append")
                    Button {
                        guard destination == nil else { return }
                        controller.cancelPendingNavigation()
                        let id = UUID()
                        let currentDestination = $destination
                        let currentNavigator = $footnoteNavigator
                        do {
                            let next = try controller.makeFootnoteNavigator(id: id,
                                presentationIsCurrent: {
                                    currentDestination.wrappedValue == .footnoteNavigator
                                        && currentNavigator.wrappedValue?.id == id
                                        && currentNavigator.wrappedValue?.isRetired == false
                                })
                            footnoteNavigator = next
                            destination = .footnoteNavigator
                        } catch {
                            controller.message = PinkhaAuthoringMessages.message(for: error)
                        }
                    } label: {
                        Label(tr("ניווט בהערות שוליים", "Footnote navigator"),
                              systemImage: "list.number")
                    }
                    .accessibilityIdentifier("pinkha.authoring.open.footnoteNavigator")
                    Button { controller.linkExistingWriting() } label: {
                        Label(tr("שלב חידוש או מסמך קיים", "Link existing writing"), systemImage: "link")
                    }
                    .disabled(!controller.canEdit)
                    .accessibilityIdentifier("pinkha.authoring.linkExisting")
                    item(.history, "מהדורות והשוואת נוסחים", "Editions and revision comparison", "clock.arrow.circlepath")
                    item(.quickIdeas, "תיבת רעיונות", "Quick ideas", "square.and.pencil")
                    item(.sidebar, "ספרייה ותוכן עניינים", "Library and outline", "sidebar.leading")
                    item(.export, "ייצוא ועיצוב מראי מקומות", "Export and citation format", "square.and.arrow.up")
                }
            }
            .navigationTitle(tr("כתיבה ולימוד", "Writing & study"))
            .toolbar { ToolbarItem(placement: .cancellationAction) {
                Button(tr("סגור", "Close")) {
                    controller.cancelPendingNavigation()
                    dismiss()
                }
            } }
            .task { await controller.refreshSources() }
        }
        .sheet(item: $destination, onDismiss: { controller.presentationDidDisappear() }) { destination in
            destinationView(destination)
        }
        .onDisappear { controller.presentationDidDisappear() }
    }

    private func item(_ destination: PinkhaAuthoringDestination, _ he: String, _ en: String, _ image: String) -> some View {
        Button {
            controller.cancelPendingNavigation()
            if destination == .sidebar, controller.showInlineSidebar() { return }
            if destination == .research {
                do { research = try controller.researchModel() }
                catch { controller.message = PinkhaAuthoringMessages.message(for: error); return }
            }
            if destination == .references, controller.currentSelection() == nil {
                controller.message = PinkhaAuthoringController.Failure.selectExcerpt.localizedDescription; return
            }
            self.destination = destination
        } label: { Label(tr(he, en), systemImage: image) }
        .accessibilityIdentifier("pinkha.authoring.open.\(destination.rawValue)")
    }

    @ViewBuilder private func destinationView(_ destination: PinkhaAuthoringDestination) -> some View {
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
            PinkhaRevisionHistoryView(model: PinkhaNativeRevisionController(
                objectID: controller.document.objectId, spaceID: controller.document.spaceId,
                metadata: controller.metadata, canEdit: { controller.canEdit && controller.document.permissions.canRestoreVersionHistory },
                nativeOwner: controller.nativeOwner))
        case .quickIdeas:
            PinkhaQuickIdeaCaptureView(parentObjectID: controller.document.objectId,
                spaceID: controller.document.spaceId, source: controller.session?.currentAssociations.first,
                metadata: controller.metadata, authorize: { try controller.authorizeWrite() },
                openObject: { controller.openObject($0, spaceID: $1) }, nativeOwner: controller.nativeOwner)
        case .footnoteNavigator:
            if let footnoteNavigator {
                PinkhaFootnoteNavigatorView(session: footnoteNavigator)
            }
        case .footnotes:
            PinkhaNativeFootnotesView(model: PinkhaNativeFootnotesController(
                objectID: controller.document.objectId, spaceID: controller.document.spaceId,
                snapshot: { try await controller.snapshot(forNavigation: true) }, createAnchor: { try await controller.createAnchor() },
                selectedBlockID: { controller.selectedBlockID }, navigate: { controller.navigate($0) },
                authorize: { try controller.authorizeWrite() },
                navigateReference: { controller.navigateReference($0, bodyBlockID: $1) }, nativeOwner: controller.nativeOwner))
        case .sidebar:
            PinkhaAuthoringSidebarView(model: controller.sidebar,
                openAssociation: { controller.openDocumentAssociation($0) },
                openBacklinks: { controller.openBacklinks($0) },
                openLinkedDocument: { controller.openLinkedDocument($0) },
                openAttachmentPreview: { controller.openAttachmentPreview($0) }) {
                if hasLibraryNavigation {
                    HomeWidgetsCoordinatorView(data: HomeWidgetData(spaceId: controller.document.spaceId), context: .navigation)
                } else {
                    Button { controller.showOriginalLibrary() } label: {
                        Label(tr("פתח ספרייה", "Open library"), systemImage: "books.vertical")
                            .frame(maxWidth: .infinity, maxHeight: .infinity)
                    }
                    .accessibilityIdentifier("pinkha.authoring.openNativeLibrary")
                }
            }
        case .export:
            PinkhaAuthoringExportView(controller: controller)
        }
    }

    private func tr(_ he: String, _ en: String) -> String { PinkhaAuthoringStrings.text(he, en, locale: locale) }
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

    var body: some View {
        NavigationStack {
            Form {
                Section(tr("מראי מקומות", "Citation format")) {
                    Picker(tr("שפת הייצוא", "Export language"), selection: languageSelection) {
                        Text("עברית").tag("he"); Text("English").tag("en")
                    }
                    Picker(tr("תצוגה", "Display"), selection: styleSelection) {
                        Text(tr("לפי שפה", "Localized")).tag(TorahReferenceFormatStyle.localized)
                        Text(tr("מראה מקום קנוני", "Canonical")).tag(TorahReferenceFormatStyle.canonical)
                        Text(tr("כולל ייחוס", "Qualified")).tag(TorahReferenceFormatStyle.qualified)
                    }
                }
                .disabled(presentation.isExporting)
                Section {
                    Button("DOCX") { export(.docx) }.accessibilityIdentifier("pinkha.authoring.export.docx")
                    Button("PDF") { export(.pdf) }.accessibilityIdentifier("pinkha.authoring.export.pdf")
                    if presentation.isExporting { ProgressView() }
                    if let url = presentation.resultURL {
                        ShareLink(item: url) { Label(tr("שמור או שתף", "Save or share"), systemImage: "square.and.arrow.up") }
                    }
                    if let message { Text(message).foregroundStyle(.secondary) }
                }
                .disabled(presentation.isExporting)
            }
            .navigationTitle(tr("ייצוא מסמך", "Export document"))
            .toolbar { ToolbarItem(placement: .cancellationAction) { Button(tr("סגור", "Close")) { dismiss() } } }
            .onAppear {
                guard !didInitializeOptions else { return }
                didInitializeOptions = true
                updateOptions(ExportOptions(language: locale.language.languageCode?.identifier == "he" ? "he" : "en"))
            }
        }
        .onDisappear { operation?.cancel() }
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

    private func tr(_ he: String, _ en: String) -> String { PinkhaAuthoringStrings.text(he, en, locale: locale) }
}
