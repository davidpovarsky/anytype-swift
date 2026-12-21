#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import SwiftUI
import UIKit
import Services
import ProtobufMessages
import PinkhaAnyNative
import UnifiedDocumentsSDK
#if canImport(UnifiedBoardDocuments) && canImport(iTorahBoardApple) && canImport(iTorahBoardKit)
import UnifiedBoardDocuments
import iTorahBoardApple
import iTorahBoardKit
#endif

public enum AnyManagedOriginalEditorFailure: Error, Sendable {
    case retired
    case retainedDraftsRequireResolution
}

/// Original UIKit input that has not been sent to native storage. The exact
/// original protobuf marks and original native base stay available for an
/// explicit host resolution. This value creates neither a second document nor
/// a new authority to write its content.
public struct AnyManagedOriginalEditorDraft: Sendable {
    public let base: UnifiedDocumentSnapshot
    public let nativeBlockID: String
    public let text: String
    public let originalMarks: Data
}

public struct AnyManagedOriginalEditorRetainedState: Sendable {
    public let snapshot: UnifiedDocumentSnapshot?
    public let pendingEdit: UnifiedTextEdit?
    public let undispatchedDrafts: [AnyManagedOriginalEditorDraft]
    public let lastAcknowledgement: UnifiedAcknowledgement?
}

@MainActor
private final class ManagedAnyOriginalDrain {
    private var completed = false
    private var waiters: [CheckedContinuation<Void, Never>] = []

    func complete() {
        completed = true
        let values = waiters
        waiters.removeAll()
        for value in values { value.resume() }
    }

    func wait(for owner: EditorDocumentWriteOwner) async {
        if completed || owner.isDrained { return }
        await withCheckedContinuation { waiters.append($0) }
    }
}

/// Original renderer lifetime separate from the public facade, so account
/// revocation can retire/drain admitted UI writes even after a host drops its
/// visible reference. It never boots, closes or replaces the native engine.
@MainActor
private final class ManagedAnyOriginalLifetime {
    let document: ManagedAnyDocument
    let owner: EditorDocumentWriteOwner
    let drained: ManagedAnyOriginalDrain
    weak var viewController: UIViewController?
    private(set) var retired = false
    var observationTask: Task<Void, Never>?
    var hostInteraction: EditorHostInteraction?
    #if canImport(UnifiedBoardDocuments) && canImport(iTorahBoardApple) && canImport(iTorahBoardKit)
    var boardTask: Task<Void, Never>?
    weak var boardController: UIViewController?
    var retainBoard: (() -> Void)?
    #endif

    init(document: ManagedAnyDocument, owner: EditorDocumentWriteOwner,
         drained: ManagedAnyOriginalDrain) {
        self.document = document
        self.owner = owner
        self.drained = drained
    }

    func revoke() {
        guard !retired else { return }
        retired = true
        #if canImport(UnifiedBoardDocuments) && canImport(iTorahBoardApple) && canImport(iTorahBoardKit)
        boardTask?.cancel()
        retainBoard?()
        retainBoard = nil
        boardController?.viewIfLoaded?.isHidden = true
        boardController?.dismiss(animated: false)
        #endif
        observationTask?.cancel()
        hostInteraction?.retire()
        viewController?.viewIfLoaded?.isUserInteractionEnabled = false
        owner.retire()
        document.retire()
    }

    func drain() async {
        #if canImport(UnifiedBoardDocuments) && canImport(iTorahBoardApple) && canImport(iTorahBoardKit)
        await boardTask?.value
        #endif
        await document.drain()
        await drained.wait(for: owner)
        // This task never closes/drains its own workspace. Revocation cancelled
        // it synchronously; joining it retains the borrow until its final read
        // and callback have returned.
        if let observationTask { await observationTask.value }
    }
}

/// Embeds the CURRENT original EditorPageController, text cells, selection and
/// toolbar. Native document work borrows the supplied existing Any workspace.
/// No Heart account, local annotation UUID, second Go engine or storage owner
/// is constructed by this facade.
///
/// Keep the mount until close succeeds. A pending native intention or a newer
/// undispatched UIKit draft prevents ordinary close. Forced account revocation
/// still retires/drains the original owners and retains the original intention.
/// Headings, code, tables, attachments and other unqualified rich blocks remain
/// preserved/read-only in the first adapter; their original renderer types do
/// not by themselves qualify a managed write capability.
@MainActor
public final class AnyManagedOriginalEditorMount {
    public static let capabilities = UnifiedEditorCapabilities(
        editorID: "pinkha.original.any-managed.v1",
        editableNativeBlockKinds: ["paragraph"],
        readableFormats: ["native-blocks", "inline-markdown"],
        preservesOpaquePayloads: true)

    public let reference: UnifiedDocumentReference
    public var viewController: UIViewController { state.viewController }
    public var editableNativeBlockIDs: Set<String> { lifetime.document.editableBlockIDs }
    public var pendingOperationID: UUID? { lifetime.document.pendingTextEdit?.operationID }
    public var hasUndispatchedDraft: Bool { !lifetime.document.undispatchedTextDrafts.isEmpty }
    public var isCurrent: Bool { !closed && !lifetime.retired && workspace.isCurrent }
    public var hasRefreshFailure: Bool { lifetime.document.hasRefreshFailure }
    public var isObservingNativeChanges: Bool { observing && isCurrent }

    private let workspace: AnyNativeManagedWorkspace
    private let provider: ManagedAnyEditorOperationProvider
    private let lifetime: ManagedAnyOriginalLifetime
    private let state: EditorPageViewState
    private let hostUI: ManagedAnyHostUI
    private var registration: UUID?
    private var closed = false
    private var observing = false
    private var lastObservationRevision: String?
    private let onChange: @MainActor (UnifiedDocumentChange) -> Void

    private init(reference: UnifiedDocumentReference,
                 workspace: AnyNativeManagedWorkspace,
                 provider: ManagedAnyEditorOperationProvider,
                 lifetime: ManagedAnyOriginalLifetime,
                 state: EditorPageViewState, hostUI: ManagedAnyHostUI,
                 registration: UUID,
                 onChange: @escaping @MainActor (UnifiedDocumentChange) -> Void) {
        self.reference = reference
        self.workspace = workspace
        self.provider = provider
        self.lifetime = lifetime
        self.state = state
        self.hostUI = hostUI
        self.registration = registration
        self.onChange = onChange
        self.lastObservationRevision = try? lifetime.document.retainedSnapshot?.observationRevision()
    }

    public static func open(
        reference: UnifiedDocumentReference,
        workspace: AnyNativeManagedWorkspace,
        host: AnyManagedOriginalEditorHost,
        onSaved: @escaping @MainActor (UnifiedAcknowledgement) -> Void,
        onChange: @escaping @MainActor (UnifiedDocumentChange) -> Void = { _ in }
    ) async throws -> AnyManagedOriginalEditorMount {
        let provider = try ManagedAnyEditorOperationProvider(
            workspace: workspace, reference: reference, onAcknowledgement: onSaved)
        try await provider.requireNoPendingIntentionBeforeMount()
        let document = try ManagedAnyDocument(reference: reference, operations: provider.operations())
        try await document.open()
        let data = EditorPageObject(objectId: reference.nativeObjectID,
                                    spaceId: reference.scope.spaceID)
        let drained = ManagedAnyOriginalDrain()
        let owner: EditorDocumentWriteOwner
        do {
            owner = try EditorDocumentWriteOwner(data: data, lifetimeDocument: document,
                                                 onDrained: { drained.complete() })
        } catch {
            document.retire()
            await document.drain()
            throw error
        }
        let lifetime = ManagedAnyOriginalLifetime(document: document, owner: owner, drained: drained)
        var registration: UUID?
        do {
            registration = try workspace.register(revoke: { lifetime.revoke() },
                                                   drain: { await lifetime.drain() })
            let networkID = try await workspace.performEditorOperation { service, _ in service.networkID }
            try Task.checkCancellation()
            try owner.validateDocument(document)
            let ui = ManagedAnyHostUI(host: host)
            let interaction = ui.makeInteraction(reference: reference,
                ownerGeneration: workspace.scope.generation) { [weak lifetime] in
                    guard let lifetime, !lifetime.retired, workspace.isCurrent,
                          lifetime.document.isOpened else { return false }
                    return (try? lifetime.owner.validateDocument(lifetime.document)) != nil
                }
            lifetime.hostInteraction = interaction
            let unavailable = ManagedAnyUnavailableServices()
            let localEvents = ManagedAnyLocalEvents(document: document)
            let text = ManagedAnyOwnedTextService(owner: owner,
                                                  service: ManagedAnyTextService(document: document))
            let presentation = EditorPreparedPresentation(
                settingsMenu: AnyView(EmptyView()),
                onUnsupportedAction: host.onUnsupportedAction,
                onBack: host.onCloseRequested,
                onBackToRoot: host.onCloseRequested,
                onTitle: { host.onUnsupportedAction("documentTitleAction") },
                onSyncStatus: { host.onUnsupportedAction("peerConvergenceStatus") },
                onAppear: { _ in }, onDisappear: { _ in },
                onHanlin: nil, onMiniApps: nil)
            let services = EditorPageServiceDependencies(
                networkID: { networkID },
                audioSessionService: AudioSessionService(),
                blockService: unavailable,
                blockTableService: unavailable,
                bookmarkService: unavailable,
                defaultObjectCreationService: unavailable,
                detailsService: unavailable,
                destinationDocument: { _, _ in
                    throw ManagedAnyEditorError.unsupportedOperation("crossDocumentWrite")
                },
                fileActionsService: unavailable,
                keyboardInsertedBlocksStorage: KeyboardInsertedBlocksStorage(),
                legacyNavigationContext: ui,
                legacySetObjectCreationSettingsCoordinator: ui,
                legacyTemplatesCoordinator: ui,
                legacyToastPresenter: ui,
                objectActionsService: unavailable,
                objectDateByTimestampService: unavailable,
                objectHeaderUploadingService: nil,
                objectTypeProvider: nil,
                participantsStorage: nil,
                pasteboardBlockDocumentService: nil,
                pasteboardBlockService: nil,
                publishedUrlBuilder: nil,
                publishingService: unavailable,
                searchService: unavailable,
                templatesService: unavailable,
                templatesSubscription: nil,
                textServiceHandler: text,
                typesService: unavailable,
                quickCaptureTypeSuggestionService: nil,
                mentionObjectsService: unavailable,
                spaceViewsStorage: nil,
                presentation: presentation,
                localEvents: localEvents,
                localTextDrafts: localEvents,
                blockPublicationLifetime: document.editorWriteLifetime,
                permitsEmptyBlockIdentityFork: false,
                permitsBlockCreation: false,
                textRowObjectLinks: nil, hostInteraction: interaction)
            let state = try EditorPageModuleAssembly().buildStateModel(
                data: data, preparedDocument: document, owner: owner,
                serviceDependencies: services, output: ui,
                showHeader: true, torahSession: nil)
            try Task.checkCancellation()
            try owner.validateDocument(document)
            guard workspace.isCurrent, let registration else {
                throw AnyManagedOriginalEditorFailure.retired
            }
            ui.presenter = state.viewController
            lifetime.viewController = state.viewController
            let mount = AnyManagedOriginalEditorMount(reference: reference, workspace: workspace,
                provider: provider, lifetime: lifetime, state: state, hostUI: ui,
                registration: registration, onChange: onChange)
            mount.startObserving()
            return mount
        } catch {
            lifetime.revoke()
            await lifetime.drain()
            if let registration { workspace.unregister(registration) }
            throw error
        }
    }

    /// Refreshes through the same current native owner; pending/newer local
    /// input is never replaced by a remote snapshot.
    public func refresh() async throws {
        try requireCurrent()
        try lifetime.owner.validateDocument(lifetime.document)
        try await lifetime.document.refreshFromNative()
        try requireCurrent()
        try lifetime.owner.validateDocument(lifetime.document)
    }

    /// Status lookup for the exact retained operation only. This never applies
    /// an absent/captured intention, changes its UUID, or refreshes its CAS.
    public func reconcilePendingTextEdit(operationID: UUID) async throws {
        try requireCurrent()
        try lifetime.owner.validateDocument(lifetime.document)
        try await lifetime.document.reconcilePendingTextEdit(operationID: operationID)
        try requireCurrent()
    }

    /// Re-enters the SAME owner after a transient network failure. Identity,
    /// generation and retained intentions are never replaced automatically.
    public func resumeObservationAfterReconnect() async throws {
        try requireCurrent()
        try await workspace.validate()
        try requireCurrent()
        if pendingOperationID == nil && !hasUndispatchedDraft { try await refresh() }
        if !observing { startObserving() }
    }

    public func retainedState() throws -> AnyManagedOriginalEditorRetainedState {
        let pending = lifetime.document.pendingTextEdit.map {
            UnifiedTextEdit(operationID: $0.operationID, original: $0.base,
                            blockID: $0.blockID, text: $0.inlineSource)
        }
        let drafts = try lifetime.document.undispatchedTextDrafts.map {
            AnyManagedOriginalEditorDraft(base: $0.base, nativeBlockID: $0.blockID,
                text: $0.value.text, originalMarks: try $0.value.marks.serializedData())
        }
        return .init(snapshot: lifetime.document.retainedSnapshot, pendingEdit: pending,
            undispatchedDrafts: drafts, lastAcknowledgement: lifetime.document.lastAcknowledgement)
    }

    /// Does not close the host's account/Space. That lifetime remains owned by
    /// the caller and may contain other documents.
    public func close() async throws {
        guard !closed else { return }
        #if canImport(UnifiedBoardDocuments) && canImport(iTorahBoardApple) && canImport(iTorahBoardKit)
        if !lifetime.retired, lifetime.boardTask != nil || lifetime.boardController != nil {
            throw AnyManagedOriginalEditorFailure.retainedDraftsRequireResolution
        }
        #endif
        if let pending = pendingOperationID {
            throw UnifiedDocumentFailure.unresolvedWrite(pending)
        }
        guard !hasUndispatchedDraft else {
            throw AnyManagedOriginalEditorFailure.retainedDraftsRequireResolution
        }
        lifetime.revoke()
        await lifetime.drain()
        try await lifetime.document.close()
        if let registration { workspace.unregister(registration); self.registration = nil }
        closed = true
    }

    private func startObserving() {
        guard !observing else { return }
        observing = true
        let provider = provider
        lifetime.observationTask = Task { @MainActor [weak self] in
            defer { self?.observing = false }
            do {
                try await provider.observe { [weak self] change in
                    guard let self else { throw AnyManagedOriginalEditorFailure.retired }
                    try await self.receive(change)
                }
            } catch is CancellationError {
                // Native owner drain is awaiting the cancelled operation.
            } catch {
                guard let self, isCurrent else { return }
                hostUI.report(error)
            }
        }
    }

    private func receive(_ change: UnifiedDocumentChange) async throws {
        try requireCurrent()
        guard change.document == reference else { throw UnifiedDocumentFailure.wrongOwner }
        if change.observationRevision == lastObservationRevision { return }
        if pendingOperationID == nil && !hasUndispatchedDraft {
            try await refresh()
            lastObservationRevision = try lifetime.document.retainedSnapshot?.observationRevision()
        } else {
            // Notify the host without publishing remote data over local input.
            lastObservationRevision = change.observationRevision
        }
        try requireCurrent()
        onChange(change)
    }

    private func requireCurrent() throws {
        try Task.checkCancellation()
        guard isCurrent else { throw AnyManagedOriginalEditorFailure.retired }
    }
}

#if canImport(UnifiedBoardDocuments) && canImport(iTorahBoardApple) && canImport(iTorahBoardKit)
/// The authenticated host resolves a link to an enrolled native reference, never to
/// a title, an unscoped object ID, or a new document. Consent is never inferred.
@available(iOS 27, *)
@MainActor
public struct ManagedBoardAttachmentAccess {
    public typealias Resolve = @MainActor (UUID) async throws -> UnifiedDocumentReference
    public typealias Permission = @MainActor (UnifiedDocumentReference) async throws -> Bool
    public typealias Load = @MainActor (UnifiedDocumentReference, BoardDocument) async throws -> [String:Data]
    public typealias Stage = @MainActor (UnifiedDocumentReference, [String:Data]) async throws -> Void
    public typealias Retain = @MainActor (BoardDocumentSession.Revision, BoardPaperSession, BoardOperation?) -> Void
    let resolve: Resolve
    let mayWriteWithConsent: Permission
    let loadAssets: Load
    let stageAssets: Stage
    let retainDraft: Retain

    public init(resolve: @escaping Resolve, mayWriteWithConsent: @escaping Permission,
                loadAssets: @escaping Load, stageAssets: @escaping Stage, retainDraft: @escaping Retain) {
        self.resolve = resolve
        self.mayWriteWithConsent = mayWriteWithConsent
        self.loadAssets = loadAssets
        self.stageAssets = stageAssets
        self.retainDraft = retainDraft
    }
}

@available(iOS 27, *)
extension AnyManagedOriginalEditorMount {
    /// Called by the existing owner when the board products are linked. Unconfigured
    /// mounts keep rejecting unqualified custom URLs.
    public func enableBoardAttachments(_ access: ManagedBoardAttachmentAccess) throws {
        try requireCurrent()
        hostUI.openBoard = { [weak self] id in self?.openBoardAttachment(id: id, access: access) }
    }

    /// Also used by a native attachment action with the exact logical UUID.
    public func openBoardAttachment(id: UUID, access: ManagedBoardAttachmentAccess) {
        guard isCurrent, lifetime.boardTask == nil, lifetime.boardController == nil,
              viewController.presentedViewController == nil else { return }
        lifetime.boardTask = Task { @MainActor [weak self] in
            guard let self else { return }
            defer { lifetime.boardTask = nil }
            do {
                let target = try await access.resolve(id)
                try requireCurrent()
                guard target.logicalID == id, target.scope == reference.scope else {
                    throw UnifiedDocumentFailure.wrongOwner
                }
                let original = try await workspace.performEditorOperation { service, _ in
                    let adapter = try ManagedDocumentsAdapter(service: service, workspaceID: target.scope.workspaceID)
                    let session = try BoardDocumentSession(store: adapter, reference: target)
                    guard let revision = try await session.read() else { throw BoardFailure.unsupported }
                    return revision
                }
                try requireCurrent()
                let assets = try await access.loadAssets(target, original.board)
                try requireCurrent()
                let editable = try await canWriteBoard(target, access: access)
                try requireCurrent()
                guard viewController.presentedViewController == nil, viewController.viewIfLoaded?.window != nil
                else { throw BoardFailure.conflict }
                let paper = try BoardPaperSession(document: original.board, editable: editable, assets: assets)
                let attachment = ManagedBoardAttachment(original: original, paper: paper, access: access)
                let controller = UIHostingController(rootView: ManagedBoardSheet(attachment: attachment, mount: self))
                controller.isModalInPresentation = true
                lifetime.boardController = controller
                lifetime.retainBoard = { [attachment] in attachment.retainIfNeeded() }
                hostUI.present(controller, animated: true, completion: nil)
            } catch {
                if isCurrent { hostUI.report(error) }
            }
        }
    }

    private func canWriteBoard(_ target: UnifiedDocumentReference, access: ManagedBoardAttachmentAccess) async throws -> Bool {
        guard pendingOperationID == nil, !hasUndispatchedDraft,
              try await access.mayWriteWithConsent(target) else { return false }
        try requireCurrent()
        return try await workspace.hasCurrentWriteAccess()
    }

    fileprivate func closeBoard() {
        guard lifetime.boardTask == nil else { return }
        lifetime.retainBoard = nil
        lifetime.boardController?.dismiss(animated: true)
        lifetime.boardController = nil
    }

    fileprivate func saveBoard(_ attachment: ManagedBoardAttachment) {
        guard isCurrent, lifetime.boardTask == nil, lifetime.boardController != nil,
              attachment.paper.editable else { return }
        attachment.saving = true
        lifetime.boardTask = Task { @MainActor [weak self] in
            guard let self else { return }
            let target = attachment.original.native.reference
            do {
                try await attachment.prepare()
                try requireCurrent()
                if let operation = attachment.operation {
                    guard try await canWriteBoard(target, access: attachment.access) else { throw BoardFailure.invalidScope }
                    try requireCurrent()
                    if !attachment.assets.isEmpty {
                        try await attachment.access.stageAssets(target, attachment.assets)
                    }
                    try requireCurrent()
                    guard try await canWriteBoard(target, access: attachment.access),
                          pendingOperationID == nil, !hasUndispatchedDraft else { throw BoardFailure.invalidScope }
                    try requireCurrent()
                    let original = attachment.original
                    let saved = try await workspace.performEditorOperation { service, _ in
                        let adapter = try ManagedDocumentsAdapter(service: service, workspaceID: target.scope.workspaceID)
                        let session = try BoardDocumentSession(store: adapter, reference: target)
                        return try await session.apply(operation, against: original,
                            editableKinds: BoardDocument.portableKinds, serverReadableConsent: true)
                    }
                    try requireCurrent()
                    guard saved.board.id == original.board.id, saved.board.revision == original.board.revision + 1
                    else { throw BoardFailure.conflict }
                }
                lifetime.boardTask = nil
                closeBoard()
            } catch {
                lifetime.boardTask = nil
                attachment.saving = false
                if isCurrent { hostUI.report(error) }
            }
        }
    }
}

@available(iOS 27, *)
@MainActor
fileprivate final class ManagedBoardAttachment: ObservableObject {
    let original: BoardDocumentSession.Revision
    let paper: BoardPaperSession
    let access: ManagedBoardAttachmentAccess
    @Published var saving = false
    @Published private(set) var operation: BoardOperation?
    private(set) var assets: [String:Data] = [:]

    init(original: BoardDocumentSession.Revision, paper: BoardPaperSession, access: ManagedBoardAttachmentAccess) {
        self.original = original
        self.paper = paper
        self.access = access
    }

    func retainIfNeeded() {
        if paper.changeCount > 0 || operation != nil { access.retainDraft(original, paper, operation) }
    }

    func prepare() async throws {
        guard operation == nil else { return } // Never retry an uncertain write under a fresh UUID.
        let draft = try await paper.draft()
        let base = original.board
        let old = Dictionary(uniqueKeysWithValues: base.elements.map { ($0.id,$0) })
        let ids = Set(draft.document.elements.map(\.id))
        let changed = draft.document.elements.filter { old[$0.id] != $0 }
        let removed = base.elements.map(\.id).filter { !ids.contains($0) }
        guard !changed.isEmpty || !removed.isEmpty else { return }
        let edit = BoardOperation(operationID: UUID().uuidString, boardID: base.id,
                                  expectedRevision: base.revision, upsert: changed, remove: removed)
        _ = try base.applying(edit, editableKinds: BoardDocument.portableKinds)
        assets = draft.assets
        operation = edit
    }
}

@available(iOS 27, *)
private struct ManagedBoardSheet: View {
    @ObservedObject var attachment: ManagedBoardAttachment
    let mount: AnyManagedOriginalEditorMount

    var body: some View {
        NavigationStack {
            BoardPaperEditor(session: attachment.paper)
                .disabled(attachment.saving || attachment.operation != nil)
                .navigationTitle("Board · \(attachment.original.board.revision)")
                .toolbar {
                    ToolbarItem(placement: .cancellationAction) {
                        Button("Close") {
                            attachment.retainIfNeeded()
                            mount.closeBoard()
                        }.disabled(attachment.saving)
                    }
                    if attachment.paper.editable {
                        ToolbarItem(placement: .confirmationAction) {
                            Button("Save") { mount.saveBoard(attachment) }.disabled(attachment.saving)
                        }
                    }
                }
        }.interactiveDismissDisabled()
    }
}
#endif
#endif
