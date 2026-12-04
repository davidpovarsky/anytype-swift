#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import SwiftUI
import UIKit
import Services
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaAnyNative
import UnifiedDocumentsSDK

@MainActor
private final class ManagedAnyCompleteDrain {
    private var waiters: [CheckedContinuation<Void, Never>] = []
    func complete() {
        let current = waiters; waiters.removeAll()
        for waiter in current { waiter.resume() }
    }
    func wait(for owner: EditorDocumentWriteOwner) async {
        if owner.isDrained { return }
        await withCheckedContinuation { waiters.append($0) }
    }
}

@MainActor
private final class ManagedAnyCompleteLifetime {
    let document: ManagedAnyCompleteDocument
    let owner: EditorDocumentWriteOwner
    let drained: ManagedAnyCompleteDrain
    weak var viewController: UIViewController?
    private(set) var retired = false
    var observationTask: Task<Void, Never>?
    var hostInteraction: EditorHostInteraction?
    var assetMedia: ManagedAnyCompleteAssetMedia?

    init(document: ManagedAnyCompleteDocument, owner: EditorDocumentWriteOwner,
         drained: ManagedAnyCompleteDrain) {
        self.document = document; self.owner = owner; self.drained = drained
    }
    func revoke() {
        guard !retired else { return }
        retired = true; observationTask?.cancel()
        hostInteraction?.retire()
        assetMedia?.retire()
        viewController?.viewIfLoaded?.isUserInteractionEnabled = false
        owner.retire(); document.retire()
    }
    func drain() async {
        await document.drain()
        await drained.wait(for: owner)
        if let observationTask { await observationTask.value }
        await assetMedia?.drain()
    }
}

/// The CURRENT original EditorPage and UITextView, explicitly using the complete
/// window after a Torah compound. This mount never starts an engine or creates a
/// second account/session/journal. The caller retains its original workspace.
///
/// Supports plain paragraph/quote body edits, paragraph Return and Backspace
/// across an eligible adjacent paragraph boundary. Native capture independently
/// refuses protected lineage, bindings, children and incompatible opaque fields.
/// Exact editable IDs and actual UTF-16/IME validation narrow the static types.
/// A structural key while a body draft is unsent is explicitly refused. After
/// that body drains, a fresh user key captures its actual current native base;
/// this mount does not automatically replay or rebase the refused gesture.
/// Every unsupported block and opaque field remains in retainedState.currentRead.
/// Ordinary opening requires the REAL native production qualification/activation
/// gates. The explicit selected overload separately requires its genuine bound
/// native owner; neither a source profile nor DATA vector enables either route.
@MainActor
public final class AnyManagedCompleteOriginalEditorMount {
    public static let capabilities = UnifiedEditorCapabilities(
        editorID: "pinkha.original.complete-window.body.v1",
        editableNativeBlockKinds: ["paragraph", "quote"],
        readableFormats: ["native-blocks", "inline-markdown"],
        preservesOpaquePayloads: true)
    /// Source-supported grammar, not native qualification or activation.
    public static let supportsParagraphReturn = true
    public static let supportsBlockMerge = true
    public static let supportsRichBodyEditing = false
    /// Explicit rich grammar selection. These source capabilities do not grant
    /// native qualification; ordinary openRich still requires the real gates.
    public static let richCapabilities = UnifiedEditorCapabilities(
        editorID: "pinkha.original.complete-window.rich.v1",
        editableNativeBlockKinds: ["paragraph", "heading", "list_item", "check_list_item", "quote"],
        readableFormats: ["native-blocks", "inline-markdown"], preservesOpaquePayloads: true)
    public var usesRichEditing: Bool { lifetime.document.isRichMode }
    public var usesManagedAssets: Bool { lifetime.document.isAssetMode }
    public var permitsAssetAppend: Bool { lifetime.assetMedia?.canAppend ?? false }
    /// The caller's explicit route selection, never native owner authority.
    public var selectedWriterPolicy: AnyManagedStructuralWriterPolicy? { provider.selectedWriterPolicy }

    public let reference: UnifiedDocumentReference
    public var viewController: UIViewController { state.viewController }
    public var editableNativeBlockIDs: Set<String> { lifetime.document.editableBlockIDs }
    public var pendingOperationID: String? { lifetime.document.pendingOperationID }
    public var hasUndispatchedDraft: Bool { lifetime.document.hasDrafts }
    public var hasRefreshFailure: Bool { lifetime.document.hasRefreshFailure }
    public var isCurrent: Bool {
        !closed && !lifetime.retired && workspace.isCurrent && lifetime.document.isOpened
    }
    public var isObservingNativeChanges: Bool { observing && isCurrent }

    private let workspace: AnyNativeManagedWorkspace
    private let provider: ManagedAnyCompleteOperationProvider
    private let lifetime: ManagedAnyCompleteLifetime
    private let state: EditorPageViewState
    private let hostUI: ManagedAnyHostUI
    private let onChange: @MainActor (UnifiedDocumentEditorModeObservation) -> Void
    private let onAssetChange: (@MainActor (AnyManagedCompleteEditorRetainedState) -> Void)?
    private var registration: UUID?
    private var closed = false
    private var observing = false
    private let checkpointIdentity = UUID()
    private var checkpointInProgress = false
    private var switchRelease: (checkpoint: AnyManagedCompleteEditorCheckpoint,
                                handoff: AnyManagedCompleteEditorHandoff,
                                drain: Task<Void, Never>)?

    private init(reference: UnifiedDocumentReference, workspace: AnyNativeManagedWorkspace,
                 provider: ManagedAnyCompleteOperationProvider, lifetime: ManagedAnyCompleteLifetime,
                 state: EditorPageViewState, hostUI: ManagedAnyHostUI, registration: UUID,
                 onChange: @escaping @MainActor (UnifiedDocumentEditorModeObservation) -> Void,
                 onAssetChange: (@MainActor (AnyManagedCompleteEditorRetainedState) -> Void)? = nil) {
        self.reference = reference; self.workspace = workspace; self.provider = provider
        self.lifetime = lifetime; self.state = state; self.hostUI = hostUI
        self.registration = registration; self.onChange = onChange
        self.onAssetChange = onAssetChange
    }

    public static func open(
        reference: UnifiedDocumentReference,
        workspace: AnyNativeManagedWorkspace,
        host: AnyManagedOriginalEditorHost,
        displayTitle: String,
        onSaved: @escaping @MainActor (AnyManagedCompleteEditorSaved) -> Void,
        onChange: @escaping @MainActor (UnifiedDocumentEditorModeObservation) -> Void = { _ in }
    ) async throws -> AnyManagedCompleteOriginalEditorMount {
        let provider = try ManagedAnyCompleteOperationProvider(workspace: workspace, reference: reference)
        return try await assemble(reference: reference, workspace: workspace, provider: provider,
            host: host, displayTitle: displayTitle, onSaved: onSaved, onChange: onChange)
    }

    public static func openRich(
        reference: UnifiedDocumentReference, workspace: AnyNativeManagedWorkspace,
        host: AnyManagedOriginalEditorHost, displayTitle: String,
        onSaved: @escaping @MainActor (AnyManagedCompleteEditorSaved) -> Void,
        onChange: @escaping @MainActor (UnifiedDocumentEditorModeObservation) -> Void = { _ in }
    ) async throws -> AnyManagedCompleteOriginalEditorMount {
        let provider = try ManagedAnyCompleteOperationProvider(workspace: workspace,
            reference: reference, mode: .rich)
        return try await assemble(reference: reference, workspace: workspace, provider: provider,
            host: host, displayTitle: displayTitle, onSaved: onSaved, onChange: onChange)
    }

    /// Original file/image/PDF views over the mutation-independent typed read.
    /// epochCID must come from the caller's genuine native document observation;
    /// this entry neither bootstraps a Store nor guesses an epoch. Text remains
    /// read-only in this separate mode. The default never enters a writer Store.
    public static func openAssets(
        workspace: AnyNativeManagedWorkspace, reference: UnifiedDocumentReference,
        epochCID: String, host: AnyManagedOriginalEditorHost, displayTitle: String,
        policy: AnyManagedOriginalAssetPolicy = .readOnly,
        onAssetEvent: @escaping @MainActor (AnyManagedOriginalAssetEvent) -> Void = { _ in },
        onSaved: @escaping @MainActor (AnyManagedCompleteEditorSaved) -> Void,
        onChange: @escaping @MainActor (AnyManagedCompleteEditorRetainedState) -> Void = { _ in }
    ) async throws -> AnyManagedCompleteOriginalEditorMount {
        let provider = try ManagedAnyCompleteOperationProvider(workspace: workspace, reference: reference,
            mode: .assets, assetEpochCID: epochCID, assetPolicy: policy)
        return try await assemble(reference: reference, workspace: workspace, provider: provider,
            host: host, displayTitle: displayTitle, onSaved: onSaved, onChange: { _ in },
            onAssetEvent: onAssetEvent, onAssetChange: onChange)
    }

    /// One original mounted editor with independently checked rich and asset
    /// operations. This is the ordinary authenticated Store path, never a native
    /// acceptance exception. The explicit epoch comes from a genuine current read.
    public static func openRichAssets(
        workspace: AnyNativeManagedWorkspace, reference: UnifiedDocumentReference, epochCID: String,
        host: AnyManagedOriginalEditorHost, displayTitle: String,
        assetPolicy: AnyManagedOriginalAssetPolicy = .readOnly,
        onAssetEvent: @escaping @MainActor (AnyManagedOriginalAssetEvent) -> Void = { _ in },
        onSaved: @escaping @MainActor (AnyManagedCompleteEditorSaved) -> Void,
        onChange: @escaping @MainActor (UnifiedDocumentEditorModeObservation) -> Void = { _ in },
        onAssetChange: @escaping @MainActor (AnyManagedCompleteEditorRetainedState) -> Void = { _ in }
    ) async throws -> AnyManagedCompleteOriginalEditorMount {
        let provider = try ManagedAnyCompleteOperationProvider(workspace: workspace, reference: reference,
            mode: .richAssets, assetEpochCID: epochCID, assetPolicy: assetPolicy)
        return try await assemble(reference: reference, workspace: workspace, provider: provider,
            host: host, displayTitle: displayTitle, onSaved: onSaved, onChange: onChange,
            onAssetEvent: onAssetEvent, onAssetChange: onAssetChange)
    }

    /// Explicit selected-owner route on the same original mounted editor. The
    /// workspace must supply its genuinely bound native owner on every borrow;
    /// this overload creates no owner, profile, activation or writer exception.
    public static func openRichAssets(
        workspace: AnyNativeManagedWorkspace, reference: UnifiedDocumentReference, epochCID: String,
        host: AnyManagedOriginalEditorHost, displayTitle: String,
        assetPolicy: AnyManagedOriginalAssetPolicy = .readOnly,
        selectedWriterPolicy: AnyManagedStructuralWriterPolicy,
        authorizeSelectedWriter: @escaping @Sendable () async throws -> Void,
        onAssetEvent: @escaping @MainActor (AnyManagedOriginalAssetEvent) -> Void = { _ in },
        onSaved: @escaping @MainActor (AnyManagedCompleteEditorSaved) -> Void,
        onChange: @escaping @MainActor (UnifiedDocumentEditorModeObservation) -> Void = { _ in },
        onAssetChange: @escaping @MainActor (AnyManagedCompleteEditorRetainedState) -> Void = { _ in }
    ) async throws -> AnyManagedCompleteOriginalEditorMount {
        let provider = try ManagedAnyCompleteOperationProvider(workspace: workspace, reference: reference,
            mode: .richAssets, assetEpochCID: epochCID, assetPolicy: assetPolicy,
            selectedWriterPolicy: selectedWriterPolicy, authorizeSelectedWriter: authorizeSelectedWriter)
        return try await assemble(reference: reference, workspace: workspace, provider: provider,
            host: host, displayTitle: displayTitle, onSaved: onSaved, onChange: onChange,
            onAssetEvent: onAssetEvent, onAssetChange: onAssetChange)
    }

    /// Restore local input on the SAME authenticated workspace. Opening reads
    /// its current original journal/window; it does not submit, recapture,
    /// reconcile, acknowledge or claim saved. A failed attempt leaves the opaque
    /// handoff usable for a later explicit call, with the original journal intact.
    public static func openRestoring(
        workspace: AnyNativeManagedWorkspace, handoff: AnyManagedCompleteEditorHandoff,
        host: AnyManagedOriginalEditorHost,
        onAssetEvent: @escaping @MainActor (AnyManagedOriginalAssetEvent) -> Void = { _ in },
        onSaved: @escaping @MainActor (AnyManagedCompleteEditorSaved) -> Void,
        onChange: @escaping @MainActor (UnifiedDocumentEditorModeObservation) -> Void = { _ in },
        onAssetChange: @escaping @MainActor (AnyManagedCompleteEditorRetainedState) -> Void = { _ in }
    ) async throws -> AnyManagedCompleteOriginalEditorMount {
        try ManagedAnyCompleteSelectedWriterEvidence.requireRoute(observed: handoff.selectedWriterPolicy, selected: nil)
        return try await restore(workspace: workspace, handoff: handoff, host: host,
            selectedWriterPolicy: nil, authorizeSelectedWriter: nil, onAssetEvent: onAssetEvent,
            onSaved: onSaved, onChange: onChange, onAssetChange: onAssetChange)
    }

    /// A fresh caller callback is required before beginning consumption. The
    /// handoff retains policy DATA only. Failed authorization leaves it ready;
    /// later owner/read/family failures retain the original recoverable ticket.
    public static func openRestoring(
        workspace: AnyNativeManagedWorkspace, handoff: AnyManagedCompleteEditorHandoff,
        host: AnyManagedOriginalEditorHost,
        selectedWriterPolicy: AnyManagedStructuralWriterPolicy,
        authorizeSelectedWriter: @escaping @Sendable () async throws -> Void,
        onAssetEvent: @escaping @MainActor (AnyManagedOriginalAssetEvent) -> Void = { _ in },
        onSaved: @escaping @MainActor (AnyManagedCompleteEditorSaved) -> Void,
        onChange: @escaping @MainActor (UnifiedDocumentEditorModeObservation) -> Void = { _ in },
        onAssetChange: @escaping @MainActor (AnyManagedCompleteEditorRetainedState) -> Void = { _ in }
    ) async throws -> AnyManagedCompleteOriginalEditorMount {
        try await ManagedAnyCompleteSelectedWriterEvidence.authorizeRestore(
            retained: handoff.selectedWriterPolicy, selected: selectedWriterPolicy, authorize: authorizeSelectedWriter)
        return try await restore(workspace: workspace, handoff: handoff, host: host,
            selectedWriterPolicy: selectedWriterPolicy, authorizeSelectedWriter: authorizeSelectedWriter,
            onAssetEvent: onAssetEvent, onSaved: onSaved, onChange: onChange, onAssetChange: onAssetChange)
    }

    private static func restore(
        workspace: AnyNativeManagedWorkspace, handoff: AnyManagedCompleteEditorHandoff,
        host: AnyManagedOriginalEditorHost, selectedWriterPolicy: AnyManagedStructuralWriterPolicy?,
        authorizeSelectedWriter: (@Sendable () async throws -> Void)?,
        onAssetEvent: @escaping @MainActor (AnyManagedOriginalAssetEvent) -> Void,
        onSaved: @escaping @MainActor (AnyManagedCompleteEditorSaved) -> Void,
        onChange: @escaping @MainActor (UnifiedDocumentEditorModeObservation) -> Void,
        onAssetChange: @escaping @MainActor (AnyManagedCompleteEditorRetainedState) -> Void
    ) async throws -> AnyManagedCompleteOriginalEditorMount {
        let attempt = try handoff.beginRestore(workspace: workspace)
        var created: AnyManagedCompleteOriginalEditorMount?
        do {
            let payload = handoff.payload
            guard workspace.isCurrent, workspace.scope.generation == payload.observed.ownerGeneration,
                  ManagedAnyCompleteEvidence.exact(workspace.scope.engineStartedAt, payload.observed.engineStartedAt) else {
                throw UnifiedDocumentFailure.wrongOwner
            }
            let provider = try ManagedAnyCompleteOperationProvider(workspace: workspace,
                reference: payload.reference, mode: payload.mode,
                assetEpochCID: payload.mode.includesAssets ? payload.observed.read.editor.epochCID : nil,
                assetPolicy: payload.assetPolicy, selectedWriterPolicy: selectedWriterPolicy,
                authorizeSelectedWriter: authorizeSelectedWriter)
            let mount = try await assemble(reference: payload.reference, workspace: workspace, provider: provider,
                host: host, displayTitle: payload.title, onSaved: onSaved, onChange: onChange,
                onAssetEvent: onAssetEvent, onAssetChange: onAssetChange, restoring: payload)
            created = mount
            try mount.requireCurrent(); try mount.lifetime.owner.validateDocument(mount.lifetime.document)
            try handoff.completedRestore(attempt)
            return mount
        } catch {
            if let created {
                created.lifetime.revoke(); await created.lifetime.drain()
                if let registration = created.registration {
                    workspace.unregister(registration); created.registration = nil
                }
                created.closed = true
            }
            handoff.failedRestore(attempt)
            throw error
        }
    }

    #if DEBUG && PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
    static func openForManagedCompleteRichNativeAcceptance(
        reference: UnifiedDocumentReference, workspace: AnyNativeManagedWorkspace,
        admission: ManagedAnyCompleteNativeAdmission,
        host: AnyManagedOriginalEditorHost, displayTitle: String,
        onSaved: @escaping @MainActor (AnyManagedCompleteEditorSaved) -> Void
    ) async throws -> AnyManagedCompleteOriginalEditorMount {
        var created: AnyManagedCompleteOriginalEditorMount?
        do {
            try admission.requireRichScope(reference: reference, workspace: workspace)
            try await admission.validate()
            let provider = try ManagedAnyCompleteOperationProvider(workspace: workspace,
                reference: reference, richNativeAdmission: admission)
            let mount = try await assemble(reference: reference, workspace: workspace, provider: provider,
                host: host, displayTitle: displayTitle, onSaved: onSaved, onChange: { _ in })
            created = mount
            try await admission.validate()
            return mount
        } catch {
            admission.retire()
            if let created {
                created.lifetime.revoke(); await created.lifetime.drain()
                if let registration = created.registration {
                    workspace.unregister(registration); created.registration = nil
                }
                created.closed = true
            }
            throw error
        }
    }
    #endif

    #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
    static func openForManagedCompleteNativeAcceptance(
        reference: UnifiedDocumentReference, workspace: AnyNativeManagedWorkspace,
        admission: ManagedAnyCompleteNativeAdmission,
        host: AnyManagedOriginalEditorHost, displayTitle: String,
        onSaved: @escaping @MainActor (AnyManagedCompleteEditorSaved) -> Void
    ) async throws -> AnyManagedCompleteOriginalEditorMount {
        var created: AnyManagedCompleteOriginalEditorMount?
        do {
            try admission.requireScope(reference: reference, workspace: workspace)
            try await admission.validate()
            let provider = try ManagedAnyCompleteOperationProvider(workspace: workspace,
                reference: reference, nativeAdmission: admission)
            let mount = try await assemble(reference: reference, workspace: workspace, provider: provider,
                host: host, displayTitle: displayTitle, onSaved: onSaved, onChange: { _ in })
            created = mount
            try await admission.validate()
            return mount
        } catch {
            admission.retire()
            if let created {
                created.lifetime.revoke(); await created.lifetime.drain()
                if let registration = created.registration {
                    workspace.unregister(registration); created.registration = nil
                }
                created.closed = true
            }
            throw error
        }
    }
    #endif

    private static func assemble(
        reference: UnifiedDocumentReference, workspace: AnyNativeManagedWorkspace,
        provider: ManagedAnyCompleteOperationProvider, host: AnyManagedOriginalEditorHost,
        displayTitle: String, onSaved: @escaping @MainActor (AnyManagedCompleteEditorSaved) -> Void,
        onChange: @escaping @MainActor (UnifiedDocumentEditorModeObservation) -> Void,
        onAssetEvent: @escaping @MainActor (AnyManagedOriginalAssetEvent) -> Void = { _ in },
        onAssetChange: (@MainActor (AnyManagedCompleteEditorRetainedState) -> Void)? = nil,
        restoring: ManagedAnyCompleteCheckpointPayload? = nil
    ) async throws -> AnyManagedCompleteOriginalEditorMount {
        let document = try ManagedAnyCompleteDocument(reference: reference, provider: provider,
            displayTitle: displayTitle, onSaved: onSaved, onAssetEvent: onAssetEvent)
        try await document.open()
        let data = EditorPageObject(objectId: reference.nativeObjectID, spaceId: reference.scope.spaceID)
        let drained = ManagedAnyCompleteDrain()
        let owner: EditorDocumentWriteOwner
        do {
            owner = try EditorDocumentWriteOwner(data: data, lifetimeDocument: document,
                onDrained: { drained.complete() })
        } catch {
            document.retire(); await document.drain(); throw error
        }
        let lifetime = ManagedAnyCompleteLifetime(document: document, owner: owner, drained: drained)
        var registration: UUID?
        var restorationPause: ManagedAnyCompleteDocument.CheckpointPause?
        defer { if let restorationPause { document.endCheckpointPause(restorationPause) } }
        do {
            registration = try workspace.register(revoke: { lifetime.revoke() },
                                                   drain: { await lifetime.drain() })
            if let restoring {
                restorationPause = try document.beginCheckpointPause()
                try await owner.withExclusiveRead(contextId: reference.nativeObjectID,
                    spaceId: reference.scope.spaceID, rpcNames: []) {
                    try await document.restoreCheckpoint(restoring)
                }
            }
            guard let actualNetworkID = document.boundNetworkID else {
                throw AnyManagedCompleteEditorFailure.unavailable
            }
            try Task.checkCancellation(); try owner.validateDocument(document)
            let ui = ManagedAnyHostUI(host: host)
            let interaction = ui.makeInteraction(reference: reference,
                ownerGeneration: workspace.scope.generation) { [weak lifetime] in
                    guard let lifetime, !lifetime.retired, workspace.isCurrent,
                          lifetime.document.isOpened else { return false }
                    return (try? lifetime.owner.validateDocument(lifetime.document)) != nil
                }
            lifetime.hostInteraction = interaction
            let unavailable = ManagedAnyUnavailableServices()
            let input = ManagedAnyCompleteInputReceiver(document: document, owner: owner, host: host)
            let assetMedia = provider.mode.includesAssets ? ManagedAnyCompleteAssetMedia(
                document: document, provider: provider, owner: owner, receiver: input, host: host) : nil
            lifetime.assetMedia = assetMedia
            let presentation = EditorPreparedPresentation(
                settingsMenu: AnyView(EmptyView()),
                onUnsupportedAction: host.onUnsupportedAction,
                onBack: host.onCloseRequested, onBackToRoot: host.onCloseRequested,
                onTitle: { host.onUnsupportedAction("documentTitleAction") },
                onSyncStatus: { host.onUnsupportedAction("peerConvergenceStatus") },
                onAppear: { _ in }, onDisappear: { _ in }, onHanlin: nil, onMiniApps: nil)
            var services = EditorPageServiceDependencies(
                networkID: { actualNetworkID },
                audioSessionService: AudioSessionService(),
                blockService: unavailable, blockTableService: unavailable,
                bookmarkService: unavailable, defaultObjectCreationService: unavailable,
                detailsService: unavailable,
                destinationDocument: { _, _ in
                    throw AnyManagedCompleteEditorFailure.unsupportedAction("crossDocumentWrite")
                },
                fileActionsService: unavailable,
                keyboardInsertedBlocksStorage: KeyboardInsertedBlocksStorage(),
                legacyNavigationContext: ui, legacySetObjectCreationSettingsCoordinator: ui,
                legacyTemplatesCoordinator: ui, legacyToastPresenter: ui,
                objectActionsService: unavailable, objectDateByTimestampService: unavailable,
                objectHeaderUploadingService: nil, objectTypeProvider: nil, participantsStorage: nil,
                pasteboardBlockDocumentService: nil, pasteboardBlockService: nil,
                publishedUrlBuilder: nil, publishingService: unavailable, searchService: unavailable,
                templatesService: unavailable, templatesSubscription: nil, textServiceHandler: input,
                typesService: unavailable, quickCaptureTypeSuggestionService: nil,
                mentionObjectsService: unavailable, spaceViewsStorage: nil, presentation: presentation,
                localEvents: input, localTextDrafts: input,
                blockPublicationLifetime: document.editorWriteLifetime,
                permitsEmptyBlockIdentityFork: false, permitsBlockCreation: false, textRowObjectLinks: nil, hostInteraction: interaction)
            services.managedAssets = assetMedia
            let state = try EditorPageModuleAssembly().buildStateModel(
                data: data, preparedDocument: document, owner: owner,
                serviceDependencies: services, output: ui, showHeader: true, torahSession: nil)
            try Task.checkCancellation(); try owner.validateDocument(document)
            guard workspace.isCurrent, let registration else { throw AnyManagedCompleteEditorFailure.retired }
            ui.presenter = state.viewController; lifetime.viewController = state.viewController
            let mount = AnyManagedCompleteOriginalEditorMount(reference: reference, workspace: workspace,
                provider: provider, lifetime: lifetime, state: state, hostUI: ui,
                registration: registration, onChange: onChange, onAssetChange: onAssetChange)
            if let restoring {
                try document.restoreCheckpointSelection(restoring)
                try owner.validateDocument(document)
            }
            mount.startObserving()
            return mount
        } catch {
            lifetime.revoke(); await lifetime.drain()
            if let registration { workspace.unregister(registration) }
            throw error
        }
    }

    public func retainedState() throws -> AnyManagedCompleteEditorRetainedState {
        try lifetime.document.retainedState()
    }

    /// Nonterminal DATA checkpoint through the actual original owner. Active
    /// IME stays in the old editor; this never unmarks or invents a marked range.
    public func checkpointDraft() async throws -> AnyManagedCompleteEditorCheckpoint {
        try requireCurrent()
        guard !checkpointInProgress, switchRelease == nil else { throw AnyManagedCompleteEditorFailure.unresolvedInput }
        try requireNoMarkedInput()
        let document = lifetime.document, owner = lifetime.owner
        try owner.validateDocument(document)
        let pause = try document.beginCheckpointPause()
        checkpointInProgress = true
        let view = lifetime.viewController?.viewIfLoaded
        let wasInteractive = view?.isUserInteractionEnabled
        view?.isUserInteractionEnabled = false
        defer {
            document.endCheckpointPause(pause); checkpointInProgress = false
            if let wasInteractive, isCurrent, (try? owner.validateDocument(document)) != nil {
                view?.isUserInteractionEnabled = wasInteractive
            }
        }
        try await document.drainForCheckpoint(pause)
        try requireNoMarkedInput()
        let snapshot = try await owner.withExclusiveRead(contextId: reference.nativeObjectID,
            spaceId: reference.scope.spaceID, rpcNames: []) {
            try await document.checkpointSnapshot(pause)
        }
        try requireCurrent(); try owner.validateDocument(document)
        try document.requireCheckpoint(snapshot.1, pause: pause)
        try requireNoMarkedInput()
        return .init(sourceMount: checkpointIdentity, workspace: workspace,
                     payload: snapshot.0, fence: snapshot.1)
    }

    /// Explicitly retire ONLY this presentation after an unchanged checkpoint.
    /// The same native workspace/journal remain owned by their original caller.
    /// Cancellation still awaits actual drain; releasedHandoff retains its DATA.
    public func releaseForSwitch(_ checkpoint: AnyManagedCompleteEditorCheckpoint) async throws
        -> AnyManagedCompleteEditorHandoff {
        guard checkpoint.sourceMount == checkpointIdentity,
              checkpoint.workspaceIdentity == ObjectIdentifier(workspace),
              checkpoint.matches(workspace: workspace),
              checkpoint.reference == reference else { throw AnyManagedCompleteEditorFailure.wrongDocument }
        if let release = switchRelease {
            guard release.checkpoint === checkpoint else { throw AnyManagedCompleteEditorFailure.staleCapture }
            await release.drain.value
            try Task.checkCancellation()
            guard release.handoff.isReleased else { throw AnyManagedCompleteEditorFailure.unresolvedInput }
            return release.handoff
        }
        try requireCurrent()
        guard !checkpointInProgress, checkpoint.releasedHandoff == nil else {
            throw AnyManagedCompleteEditorFailure.unresolvedInput
        }
        try requireNoMarkedInput()
        let document = lifetime.document, owner = lifetime.owner
        let pause = try document.beginCheckpointPause()
        checkpointInProgress = true
        let view = lifetime.viewController?.viewIfLoaded
        let wasInteractive = view?.isUserInteractionEnabled
        view?.isUserInteractionEnabled = false
        defer {
            document.endCheckpointPause(pause); checkpointInProgress = false
            if let wasInteractive, isCurrent, (try? owner.validateDocument(document)) != nil {
                view?.isUserInteractionEnabled = wasInteractive
            }
        }
        try document.requireCheckpoint(checkpoint.fence, pause: pause)
        try await document.drainForCheckpoint(pause)
        try await owner.withExclusiveRead(contextId: reference.nativeObjectID,
            spaceId: reference.scope.spaceID, rpcNames: []) {
            try await document.requireCheckpoint(checkpoint.fence, pause: pause)
        }
        // No await between the final same-generation/version checks and revoke.
        // Keeping retirement outside the exclusive callback lets a stale final
        // check refuse without irreversibly retiring a still-recoverable editor.
        try requireCurrent(); try owner.validateDocument(document)
        try document.requireCheckpoint(checkpoint.fence, pause: pause)
        try requireNoMarkedInput()
        let handoff = AnyManagedCompleteEditorHandoff(workspace: workspace, payload: checkpoint.payload)
        try checkpoint.retainRelease(handoff)
        lifetime.revoke()
        let drain = Task<Void, Never> { @MainActor [self] in
            await lifetime.drain()
            if let registration { workspace.unregister(registration); self.registration = nil }
            closed = true
            // This local state transition follows actual original drain, not
            // cancellation, owner retirement alone or an inferred native ACK.
            _ = try? handoff.didDrain()
        }
        switchRelease = (checkpoint, handoff, drain)
        await drain.value
        try Task.checkCancellation()
        guard handoff.isReleased else { throw AnyManagedCompleteEditorFailure.unresolvedInput }
        return handoff
    }

    private func requireNoMarkedInput() throws {
        guard let root = lifetime.viewController?.viewIfLoaded else { return }
        var pending: [UIView] = [root], visited = 0
        while let view = pending.popLast() {
            visited += 1
            guard visited <= 4096, pending.count + view.subviews.count <= 4096 else {
                throw AnyManagedCompleteEditorFailure.inputLimit
            }
            if let text = view as? UITextView, text.markedTextRange != nil {
                throw AnyManagedCompleteEditorFailure.unresolvedInput
            }
            pending.append(contentsOf: view.subviews)
        }
    }

    /// Reads the selected file once. Native progress is delivered as an asset
    /// event; only storedUnreferenced is a verified append completion. This
    /// method never inserts a reference or emits onSaved for the byte append.
    public func appendAsset(fileURL: URL, name: String, mime: String, consent: Bool) async throws {
        try requireCurrent()
        guard let media = lifetime.assetMedia else { throw AnyManagedCompleteEditorFailure.unavailable }
        let task = Task { @MainActor in try await media.append(fileURL: fileURL, name: name, mime: mime, consent: consent) }
        media.trackTask(task)
        try await withTaskCancellationHandler(operation: { try await task.value }, onCancel: { task.cancel() })
        try requireCurrent(); onAssetChange?(try lifetime.document.retainedState())
    }

    /// A separate explicit gesture after append/refresh. Native capture creates
    /// the signed block identity; the UI supplies only an actual current anchor.
    public func insertAssetReference(record: AnyStructuralManagedAssetRecord,
        presentation: AnyStructuralManagedAssetPresentation, relativeTo targetID: String,
        placement: AnyStructuralRichPlacement) async throws -> Bool {
        try requireCurrent()
        guard let media = lifetime.assetMedia else { throw AnyManagedCompleteEditorFailure.unavailable }
        let submission = try media.insert(record: record, presentation: presentation,
            relativeTo: targetID, placement: placement)
        return try await performAsset(submission, media: media)
    }

    public func moveAssetReference(blockID: String, relativeTo targetID: String,
                                   placement: AnyStructuralRichPlacement) async throws -> Bool {
        try requireCurrent()
        guard let media = lifetime.assetMedia else { throw AnyManagedCompleteEditorFailure.unavailable }
        let submission = try media.move(blockID: blockID, relativeTo: targetID, placement: placement)
        return try await performAsset(submission, media: media)
    }

    /// Removes only the structural reference; the stored binary is preserved.
    public func removeAssetReference(blockID: String) async throws -> Bool {
        try requireCurrent()
        guard let media = lifetime.assetMedia else { throw AnyManagedCompleteEditorFailure.unavailable }
        return try await performAsset(media.captureRemove(blockIDs: [blockID]), media: media)
    }

    public func recoverAsset(operationID: String, action: AnyManagedOriginalAssetRecovery) async throws {
        try requireCurrent()
        guard let media = lifetime.assetMedia else { throw AnyManagedCompleteEditorFailure.unavailable }
        let task = Task { @MainActor in try await media.recover(operationID: operationID, action: action) }
        media.trackTask(task)
        try await withTaskCancellationHandler(operation: { try await task.value }, onCancel: { task.cancel() })
        try requireCurrent(); onAssetChange?(try lifetime.document.retainedState())
    }

    private func performAsset(_ submission: EditorCapturedAssetSubmission,
                              media: ManagedAnyCompleteAssetMedia) async throws -> Bool {
        // Track the same actual task through original owner drain. The result
        // cell is presentation state only, not another writer or native ACK.
        var completed = false
        let task = Task { @MainActor in completed = try await submission.perform() }
        media.trackTask(task)
        try await withTaskCancellationHandler(operation: { try await task.value }, onCancel: { task.cancel() })
        try requireCurrent(); onAssetChange?(try lifetime.document.retainedState())
        return completed
    }

    #if DEBUG && PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
    /// Read-only witness of the ACTUAL original control models. The caller can
    /// exercise their existing action methods; this is not a hit-tested SwiftUI
    /// button tap, a replacement model, or an alternate mutation entry point.
    func mountedRichControlsForNativeAcceptance() async throws
        -> (markup: MarkupAccessoryViewModel, selection: SelectionOptionsViewModel) {
        try requireCurrent()
        guard let admission = provider.completeNativeAdmission else {
            throw AnyManagedCompleteEditorFailure.unavailable
        }
        try admission.requireRichScope(reference: reference, workspace: workspace)
        try await admission.validate()
        try requireCurrent(); try lifetime.owner.validateDocument(lifetime.document)
        return try lifetime.document.mountedRichControls()
    }
    #endif

    #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
    /// Regression observation only: the unchanged original owner must drain
    /// and accept an exclusive read. No native RPC, mutation or save is supplied.
    func retainedStateThroughExclusiveNativeAcceptanceRead() async throws
        -> AnyManagedCompleteEditorRetainedState {
        try requireCurrent()
        guard let admission = provider.completeNativeAdmission else {
            throw AnyManagedCompleteEditorFailure.unavailable
        }
        try await admission.validate()
        let document = lifetime.document
        try lifetime.owner.validateDocument(document)
        let retained = try await lifetime.owner.withExclusiveRead(
            contextId: reference.nativeObjectID, spaceId: reference.scope.spaceID, rpcNames: []
        ) {
            try await document.retainedState()
        }
        try requireCurrent(); try lifetime.owner.validateDocument(document)
        return retained
    }
    #endif

    public func refresh() async throws {
        try requireCurrent(); try lifetime.owner.validateDocument(lifetime.document)
        try await lifetime.document.refreshFromNative()
        try requireCurrent(); try lifetime.owner.validateDocument(lifetime.document)
    }

    /// Uses only the original journal's retained request/proposal and native
    /// status. A captured/refused/absent operation remains unresolved.
    public func reconcilePendingKeyboard(operationID: String) async throws {
        try await reconcilePendingBodyEdit(operationID: operationID)
    }

    /// Retained for compatibility; status applies to the exact captured action,
    /// including Return/Backspace. It never recaptures or refreshes the CAS.
    public func reconcilePendingBodyEdit(operationID: String) async throws {
        try requireCurrent(); try lifetime.owner.validateDocument(lifetime.document)
        let document = lifetime.document
        let attempt = ManagedAnyCompleteOperationAdmission.Attempt(.reconciliation)
        defer { document.finishReconciliation(attempt) }
        let observed = try await lifetime.owner.performRead(
            contextId: reference.nativeObjectID, spaceId: reference.scope.spaceID
        ) {
            try await document.reconcilePending(operationID: operationID, attempt: attempt)
        }
        try requireCurrent(); try lifetime.owner.validateDocument(document)
        _ = try document.accept(.observed(observed), attempt: attempt)
    }

    public func reconcilePendingRichOperation(operationID: String) async throws {
        try requireCurrent(); try lifetime.owner.validateDocument(lifetime.document)
        let document = lifetime.document
        let attempt = ManagedAnyCompleteOperationAdmission.Attempt(.reconciliation)
        defer { document.finishReconciliation(attempt) }
        let observed = try await lifetime.owner.performRead(
            contextId: reference.nativeObjectID, spaceId: reference.scope.spaceID
        ) {
            try await document.reconcilePendingRich(operationID: operationID, attempt: attempt)
        }
        try requireCurrent(); try lifetime.owner.validateDocument(document)
        _ = try document.acceptRich(.observed(observed), attempt: attempt)
    }

    public func resumeObservationAfterReconnect() async throws {
        try requireCurrent(); try await provider.validate(); try requireCurrent()
        if pendingOperationID == nil && !hasUndispatchedDraft { try await refresh() }
        if !observing { startObserving() }
    }

    public func close() async throws {
        guard !closed else { return }
        guard pendingOperationID == nil, !hasUndispatchedDraft else {
            throw AnyManagedCompleteEditorFailure.retainedInputRequiresResolution
        }
        lifetime.revoke(); await lifetime.drain()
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
                try await provider.observe { [weak self] observed in
                    guard let self else { throw AnyManagedCompleteEditorFailure.retired }
                    try await self.receive(observed)
                }
            } catch is CancellationError {
                // The existing presentation owner awaits this task during drain.
            } catch {
                guard let self, isCurrent else { return }
                hostUI.report(error)
            }
        }
    }

    private func receive(_ observed: UnifiedDocumentEditorModeObservation) async throws {
        try requireCurrent()
        try await lifetime.document.receiveMode(observed)
        try requireCurrent()
        onChange(observed)
        if isCurrent { onAssetChange?(try lifetime.document.retainedState()) }
    }

    private func requireCurrent() throws {
        try Task.checkCancellation()
        guard isCurrent else { throw AnyManagedCompleteEditorFailure.retired }
    }
}
#endif
