#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import SwiftUI
import UIKit
import Services
import PinkhaAnyHost
import PinkhaAnyNative
import UnifiedDocumentsSDK

/// Retained historical observation, not a current permission or save receipt.
/// Pending native operations and complete opaque payloads remain unchanged.
public struct AnyManagedOriginalStructuralPreviewState: Sendable {
    public let reference: UnifiedDocumentReference
    public let ownerGeneration: UUID
    public let engineStartedAt: String
    public let networkID: String
    public let read: AnyStructuralRead
    public let pendingOperationID: String?
    public let pendingPhase: String?
}

@MainActor
private final class ManagedAnyStructuralPreviewDrain {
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

/// Retained by the parent's actual presentation registration, independently of
/// the public mount. Revocation stops publication before any awaited drain.
@MainActor
private final class ManagedAnyStructuralPreviewLifetime {
    let document: ManagedAnyStructuralDocument
    let owner: EditorDocumentWriteOwner
    let drained: ManagedAnyStructuralPreviewDrain
    weak var viewController: UIViewController?
    private(set) var retired = false
    var observationTask: Task<Void, Never>?
    var hostInteraction: EditorHostInteraction?

    init(document: ManagedAnyStructuralDocument, owner: EditorDocumentWriteOwner,
         drained: ManagedAnyStructuralPreviewDrain) {
        self.document = document
        self.owner = owner
        self.drained = drained
    }

    func revoke() {
        guard !retired else { return }
        retired = true
        observationTask?.cancel()
        hostInteraction?.retire()
        viewController?.viewIfLoaded?.isUserInteractionEnabled = false
        owner.retire()
        document.retire()
    }

    func drain() async {
        await document.drain()
        await drained.wait(for: owner)
        if let observationTask { await observationTask.value }
    }
}

/// Read-only structural presentation using the CURRENT original EditorPage,
/// block models, cells and selection. This facade does not start an engine,
/// create another storage owner, activate an epoch or resolve pending writes.
///
/// Opening still requires the original production structural capabilities.
/// An unqualified candidate fails explicitly; there is no legacy fallback or
/// test-admission path in this mount. Keep the mount until close completes.
@MainActor
public final class AnyManagedOriginalStructuralPreviewMount {
    public static let capabilities = UnifiedEditorCapabilities(
        editorID: "pinkha.original.structural.preview.v1",
        editableNativeBlockKinds: [],
        readableFormats: ["native-blocks", "inline-markdown"],
        preservesOpaquePayloads: true)

    public let reference: UnifiedDocumentReference
    public var viewController: UIViewController { state.viewController }
    public var isCurrent: Bool {
        !closed && !lifetime.retired && workspace.isCurrent && lifetime.document.isOpened
    }
    public var hasRefreshFailure: Bool { lifetime.document.hasRefreshFailure }
    public var isObservingNativeChanges: Bool { observing && isCurrent }

    private let workspace: AnyNativeManagedWorkspace
    private let provider: ManagedAnyStructuralOperationProvider
    private let lifetime: ManagedAnyStructuralPreviewLifetime
    private let state: EditorPageViewState
    private let hostUI: ManagedAnyHostUI
    private let onChange: @MainActor (UnifiedDocumentEditorModeObservation) -> Void
    private var registration: UUID?
    private var closed = false
    private var observing = false

    private init(reference: UnifiedDocumentReference, workspace: AnyNativeManagedWorkspace,
                 provider: ManagedAnyStructuralOperationProvider,
                 lifetime: ManagedAnyStructuralPreviewLifetime, state: EditorPageViewState,
                 hostUI: ManagedAnyHostUI, registration: UUID,
                 onChange: @escaping @MainActor (UnifiedDocumentEditorModeObservation) -> Void) {
        self.reference = reference
        self.workspace = workspace
        self.provider = provider
        self.lifetime = lifetime
        self.state = state
        self.hostUI = hostUI
        self.registration = registration
        self.onChange = onChange
    }

    public static func open(
        reference: UnifiedDocumentReference,
        workspace: AnyNativeManagedWorkspace,
        displayTitle: String,
        host: AnyManagedOriginalEditorHost,
        onChange: @escaping @MainActor (UnifiedDocumentEditorModeObservation) -> Void = { _ in }
    ) async throws -> AnyManagedOriginalStructuralPreviewMount {
        let provider = try ManagedAnyStructuralOperationProvider(workspace: workspace, reference: reference)
        let document = try ManagedAnyStructuralDocument(
            reference: reference, provider: provider, displayTitle: displayTitle)
        try await document.open()
        let data = EditorPageObject(objectId: reference.nativeObjectID,
                                    spaceId: reference.scope.spaceID, mode: .preview)
        let drained = ManagedAnyStructuralPreviewDrain()
        let owner: EditorDocumentWriteOwner
        do {
            owner = try EditorDocumentWriteOwner(data: data, lifetimeDocument: document,
                                                 onDrained: { drained.complete() })
        } catch {
            try await document.close()
            throw error
        }
        let lifetime = ManagedAnyStructuralPreviewLifetime(document: document, owner: owner, drained: drained)
        var registration: UUID?
        do {
            registration = try workspace.register(revoke: { lifetime.revoke() },
                                                   drain: { await lifetime.drain() })
            guard let observation = document.retainedObservation else {
                throw AnyStructuralEditorError.unavailable
            }
            let networkID = observation.networkID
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
            let readOnly = ManagedAnyStructuralPreviewServices(document: document, host: host)
            let presentation = EditorPreparedPresentation(
                settingsMenu: AnyView(EmptyView()),
                onUnsupportedAction: host.onUnsupportedAction,
                onBack: host.onCloseRequested, onBackToRoot: host.onCloseRequested,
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
                textServiceHandler: readOnly,
                typesService: unavailable,
                quickCaptureTypeSuggestionService: nil,
                mentionObjectsService: unavailable,
                spaceViewsStorage: nil,
                presentation: presentation,
                localEvents: readOnly,
                localTextDrafts: nil,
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
            let mount = AnyManagedOriginalStructuralPreviewMount(
                reference: reference, workspace: workspace, provider: provider,
                lifetime: lifetime, state: state, hostUI: ui,
                registration: registration, onChange: onChange)
            mount.startObserving()
            return mount
        } catch {
            lifetime.revoke()
            try await document.close()
            await lifetime.drain()
            if let registration { workspace.unregister(registration) }
            throw error
        }
    }

    public func retainedState() -> AnyManagedOriginalStructuralPreviewState? {
        guard let value = lifetime.document.retainedObservation else { return nil }
        return .init(reference: value.reference, ownerGeneration: value.ownerGeneration,
            engineStartedAt: value.engineStartedAt, networkID: value.networkID, read: value.read,
            pendingOperationID: value.pendingOperationID, pendingPhase: value.pendingPhase)
    }

    public func refresh() async throws {
        try requireCurrent()
        try lifetime.owner.validateDocument(lifetime.document)
        try await lifetime.document.refreshFromNative()
        try requireCurrent()
        try lifetime.owner.validateDocument(lifetime.document)
    }

    public func resumeObservationAfterReconnect() async throws {
        try requireCurrent()
        try await provider.validate()
        try await refresh()
        if !observing { startObserving() }
    }

    /// Closes this child presentation only. The parent's account, Space,
    /// original journal and pending native intentions retain their own lifetime.
    public func close() async throws {
        guard !closed else { return }
        lifetime.revoke()
        try await lifetime.document.close()
        await lifetime.drain()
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
                try await provider.observe { [weak self] observed in
                    guard let self else { throw AnyManagedOriginalEditorFailure.retired }
                    try await self.receive(observed)
                }
            } catch is CancellationError {
                // The parent/child retirement path joins this actual borrow.
            } catch {
                guard let self, !closed, workspace.isCurrent else { return }
                hostUI.report(error)
            }
        }
    }

    private func receive(_ observed: UnifiedDocumentEditorModeObservation) async throws {
        try requireCurrent()
        guard observed.document == reference else {
            lifetime.revoke()
            throw UnifiedDocumentFailure.wrongOwner
        }
        guard observed.mode == .structuralRequired else {
            // Report the authenticated mode change so the host can choose its
            // next explicit editor. This facade never swaps providers itself.
            lifetime.revoke()
            onChange(observed)
            throw AnyStructuralEditorError.unavailable
        }
        try await lifetime.document.receiveModeObservation(observed)
        try requireCurrent()
        try lifetime.owner.validateDocument(lifetime.document)
        onChange(observed)
    }

    private func requireCurrent() throws {
        try Task.checkCancellation()
        guard isCurrent else { throw AnyManagedOriginalEditorFailure.retired }
    }
}
#endif
