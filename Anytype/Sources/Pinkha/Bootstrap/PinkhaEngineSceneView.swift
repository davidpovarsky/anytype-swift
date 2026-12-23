#if PINKHA_DUAL_ENGINE_RUNTIME
import Foundation
import SwiftUI
import UIKit
import Observation
import Combine
import Factory
import PinkhaEngineHost
import PinkhaHanlinCore
import PinkhaSharing
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaAnyUI
import PinkhaTorahPresentation
import TorahInspectorUI

enum PinkhaAppEngine: String, CaseIterable, Identifiable {
    case heart, any
    var id: String { rawValue }
    var name: String { self == .heart ? "Heart" : "Any" }
}


/// Keeps only the latest requested engine navigation. The original MiniApps
/// routers retain every authenticated request and still own account matching,
/// document routing, result application and acknowledgement.
@MainActor
final class PinkhaEngineCallbackSelection {
    struct Selection: Equatable {
        let engine: PinkhaAppEngine
        let scene: String
    }

    private(set) var pending: Selection?
    private(set) var intent: UUID?
    private var observing: UUID?

    func readyForOrigin(_ holder: PinkhaEngineWindows.Registration,
                        readiness: @MainActor () -> Bool,
                        retry: @escaping @MainActor @Sendable () async -> Void) -> Bool {
        guard let intent, pending?.engine == .heart, origin == nil || origin == holder else { return false }
        origin = holder
        if readiness() {
            observing = nil
            return true
        }
        guard observing == nil else { return false }
        let observation = UUID()
        observing = observation
        // Observation calls back on willSet. Read again on MainActor after
        // the mutation and only for this exact, still outstanding intent.
        _ = withObservationTracking {
            readiness()
        } onChange: { [weak self] in
            Task { @MainActor in
                guard let self, self.observing == observation, self.intent == intent else { return }
                self.observing = nil
                await retry()
            }
        }
        return false
    }
    private(set) var receiver: PinkhaEngineWindows.Registration?
    private(set) var origin: PinkhaEngineWindows.Registration?

    func retain(_ engine: PinkhaAppEngine, for scene: String,
                receiver: PinkhaEngineWindows.Registration? = nil,
                origin: PinkhaEngineWindows.Registration? = nil) {
        guard !scene.isEmpty else { return }
        intent = UUID()
        observing = nil
        self.receiver = receiver
        self.origin = origin
        pending = Selection(engine: engine, scene: scene)
    }

    func bindFirstAppearance(_ registration: PinkhaEngineWindows.Registration) {
        if pending?.scene == registration.scene && receiver == nil { receiver = registration }
    }

    func retire(_ registration: PinkhaEngineWindows.Registration) {
        if receiver == registration || origin == registration { discard() }
    }

    func discard() {
        pending = nil
        intent = nil
        observing = nil
        receiver = nil
        origin = nil
    }

    func discard(for scene: String) {
        if pending?.scene == scene { discard() }
    }

    /// The original transition owns serialization. Take nothing while its
    /// native drain is busy or the callback's receiving scene is unavailable.
    func drain(
        transitionBusy: @MainActor () -> Bool,
        sceneVisible: @MainActor (String) -> Bool,
        select: @MainActor (PinkhaAppEngine, String) async -> Void
    ) async {
        guard !Task.isCancelled, !transitionBusy(),
              let selection = pending, sceneVisible(selection.scene) else { return }
        discard()
        await select(selection.engine, selection.scene)
    }

    /// Failure/cancellation stops automatic navigation, without removing the
    /// original callback from either engine's account-scoped result queue.
    func transitionFinished(succeeded: Bool, cancelled: Bool) -> Bool {
        guard succeeded, !cancelled else {
            discard()
            return false
        }
        return pending != nil
    }
}

/// One decision for this transition. No listener, service call or suspension
/// occurs under the lock. Account admission orders this decision against the
/// original account owner's retirement of the captured generation.
final class PinkhaHeartAdmission: @unchecked Sendable {
    private enum State { case pending, published, revoked }
    private let lock = NSLock()
    private var state = State.pending

    var published: Bool {
        lock.lock()
        defer { lock.unlock() }
        return state == .published
    }

    func revoke() {
        lock.lock()
        defer { lock.unlock() }
        if state == .pending { state = .revoked }
    }

    struct Account {
        let lifetime: EditorDocumentWriteLifetime
        let token: EditorDocumentWriteLifetime.Token
        struct Selection {
            let lifetime: EditorDocumentWriteLifetime
            let token: EditorDocumentWriteLifetime.Token
        }
        let selection: Selection
    }

    struct Source {
        let id: String
        let account: Account

        init(manager: any AccountManagerProtocol) throws {
            // Read the token before storage. No storage or subscriber lock is
            // taken under the publication lock, even for the signed-out screen.
            let selection = (manager as? AccountManager)?.engineSelectionLifetime
            let selectionToken = selection?.token()
            let lifetime = manager.editorWriteLifetime
            let token = lifetime?.token()
            let current = manager.account
            id = current.id
            guard let selection, let selectionToken, selection.isCurrent(selectionToken) else {
                throw PinkhaMigrationSelectionError.changedSelection
            }
            let snapshot = Account.Selection(lifetime: selection, token: selectionToken)
            if current.id.isEmpty {
                account = Account(lifetime: selection, token: selectionToken, selection: snapshot)
            } else {
                guard current.status == .active, let lifetime, let token, lifetime.isCurrent(token) else {
                    throw PinkhaMigrationSelectionError.changedSelection
                }
                account = Account(lifetime: lifetime, token: token, selection: snapshot)
            }
        }
    }

    func publish(_ account: Account) throws -> EditorDocumentWriteLifetime.Observation {
        var rejected: EditorDocumentWriteLifetime.Observation?
        lock.lock()
        defer {
            lock.unlock()
            rejected?.cancel()
        }
        guard state == .pending else { throw PinkhaMigrationSelectionError.changedSelection }
        try Task.checkCancellation()
        guard let operation = account.lifetime.admitOperation(account.token) else {
            throw PinkhaMigrationSelectionError.changedSelection
        }
        // Epochs cannot revive. A matching selection after write admission
        // proves both valid at admission, even across nested setter callbacks.
        // Neither lifetime lock nests under the other or reads storage.
        guard account.selection.lifetime.isCurrent(account.selection.token) else {
            rejected = operation
            throw PinkhaMigrationSelectionError.changedSelection
        }
        state = .published
        return operation
    }
}

/// SceneStorage identifies a logical window, not a particular appearance.
@MainActor @Observable
final class PinkhaEngineWindows {
    struct Registration: Equatable {
        let scene: String
        fileprivate let token: UUID

        fileprivate init(scene: String, token: UUID = UUID()) {
            self.scene = scene
            self.token = token
        }
    }

    private(set) var visible = Set<String>()
    var anyWindow: String?
    var switching = false
    @ObservationIgnored private var phases: [String: ScenePhase] = [:]
    // A native resume can be requested by mounting or by becoming active.
    // Keep that evidence across phase changes and removal of the registration.
    @ObservationIgnored private var leaseGeneration = UUID()
    let callbacks = PinkhaEngineCallbackSelection()
    @ObservationIgnored private var current: [String: UUID] = [:]

    private var restoring: Registration?
    private(set) var failedRestore: Registration?

    func beginRestore(_ window: Registration) {
        if owns(window) { restoring = window }
    }

    func finishRestore(_ window: Registration, succeeded: Bool) {
        guard restoring == window else { return }
        if !succeeded, owns(window), visible.contains(window.scene), anyWindow == window.scene {
            failedRestore = window
        }
        restoring = nil
    }

    func allowsForeground(_ window: Registration) -> Bool {
        isActive(window) && restoring != window && failedRestore != window
    }

    func clearRecovery() { failedRestore = nil }

    /// The Native hold is already acquired. Recheck window ownership and
    /// phase here, never the intentionally closed Native readiness signal.
    func consumeAfterDrain(_ intent: UUID, request: Registration, holder: Registration) -> Bool {
        guard callbacks.intent == intent, callbacks.pending?.engine == .heart,
              callbacks.pending?.scene == request.scene, callbacks.receiver == request,
              callbacks.origin == holder, anyWindow == holder.scene,
              isActive(request), allowsForeground(holder) else { return false }
        callbacks.discard()
        return true
    }

    func callbackReady(for scene: String, engine: PinkhaAppEngine) -> Bool {
        guard let receiver = callbacks.receiver, receiver.scene == scene, isActive(receiver) else { return false }
        if callbacks.pending?.engine == .heart, engine == .any, let anyWindow {
            guard let holder = registration(for: anyWindow),
                  callbacks.origin == nil || callbacks.origin == holder else { return false }
            return allowsForeground(holder)
        }
        return true
    }

    func register(_ scene: String, phase: ScenePhase) -> Registration {
        if let previous = self.registration(for: scene) { callbacks.retire(previous) }
        if failedRestore?.scene == scene { failedRestore = nil }
        let registration = Registration(scene: scene)
        callbacks.bindFirstAppearance(registration)
        current[scene] = registration.token
        phases[scene] = phase
        if anyWindow == scene { leaseGeneration = registration.token }
        visible.insert(scene)
        return registration
    }

    func registration(for scene: String) -> Registration? {
        guard let token = current[scene], visible.contains(scene) else { return nil }
        return Registration(scene: scene, token: token)
    }

    func owns(_ registration: Registration) -> Bool {
        current[registration.scene] == registration.token
    }

    func updatePhase(_ phase: ScenePhase, for registration: Registration) {
        guard owns(registration), visible.contains(registration.scene) else { return }
        if phase == .active, anyWindow == registration.scene {
            leaseGeneration = UUID()
        }
        phases[registration.scene] = phase
    }

    func isActive(_ registration: Registration) -> Bool {
        owns(registration) && visible.contains(registration.scene) && phases[registration.scene] == .active
    }

    func isBackground(_ registration: Registration) -> Bool {
        owns(registration) && visible.contains(registration.scene) && phases[registration.scene] == .background
    }

    enum Release { case skipped, detached, replacedDuringSuspension }

    func release(_ registration: Registration,
                 cleanup: @MainActor () async -> Void,
                 suspend: @MainActor () async -> Void) async -> Release {
        let scene = registration.scene
        guard owns(registration), visible.remove(scene) != nil else { return .skipped }
        defer {
            if owns(registration) { current[scene] = nil }
        }
        // The child's active callback can precede the parent's phase update.
        // Closing the holder during a drain also invalidates that drain.
        if anyWindow == scene { leaseGeneration = UUID() }
        phases[scene] = nil
        callbacks.retire(registration)
        if failedRestore == registration { failedRestore = nil }
        callbacks.discard(for: scene)
        await cleanup()
        guard owns(registration), anyWindow == scene, !switching else { return .skipped }
        switching = true
        defer { switching = false }
        while true {
            let generation = leaseGeneration
            await suspend()
            guard anyWindow == scene else { return .replacedDuringSuspension }
            // A live foreground replacement owns its own native resume.
            if visible.contains(scene), phases[scene] != .background {
                return .replacedDuringSuspension
            }
            // An intervening root can request foreground while the native
            // model drains. If it closed or went to background, drain again.
            if generation == leaseGeneration { break }
        }
        guard !visible.contains(scene) else { return .replacedDuringSuspension }
        callbacks.discard(for: scene)
        anyWindow = nil
        return .detached
    }
}

/// There is one native Any controller per process and one presentation lease.
/// Existing Heart scenes retain their coordinator, editor state and native account.
@MainActor @Observable
final class PinkhaEngineSceneOwner {
    static let shared = PinkhaEngineSceneOwner()
    private static let preferenceKey = "pinkha.app.selected-engine.v1"

    private(set) var engine = PinkhaAppEngine.heart
    private let windows = PinkhaEngineWindows()
    private(set) var anyWindow: String? {
        get { windows.anyWindow }
        set { windows.anyWindow = newValue }
    }
    private(set) var anyPresentation: PinkhaEmbeddedAnyPresentation?
    private(set) var switching: Bool {
        get { windows.switching }
        set { windows.switching = newValue }
    }
    private(set) var settingsGeneration = UUID()

    /// Routing identity only; never native authority or a persisted account.
    var settingsHeartAccount: Data? {
        guard engine == .heart else { return nil }
        let account = Container.shared.accountManager().account
        guard account.status == .active, !account.id.isEmpty else { return nil }
        return Data(account.id.utf8)
    }
    var problem: String?
    private var restored = false
    private var visibleScenes: Set<String> { windows.visible }
    private var heartMiniAppsHold: UUID?
    @ObservationIgnored private var heartAdmission: PinkhaHeartAdmission?
    private var activationRecovery = false
    var requiresAnyRecovery: Bool { activationRecovery || windows.failedRestore != nil }
    private var callbackSelection: PinkhaEngineCallbackSelection { windows.callbacks }

    // One source review owns one actual Full wallet session until native close
    // succeeds. A failed close retains that ownership for a visible retry.
    private(set) var currentSource: PinkhaHeartSourceSelection?
    private(set) var sourceReview: PinkhaEmbeddedHeartSourceReview?
    private(set) var sourceReviewPresented = false
    private(set) var sourceWindow: String?
    private(set) var sourceCapturing = false
    private(set) var sourceClosing = false
    private(set) var sourceProblem: String?
    private var sourceBinding: PinkhaHeartSourceSelection?
    @ObservationIgnored private var sourceController: PinkhaHeartSourceCaptureController?
    @ObservationIgnored private var sourceCaptureTask: Task<PinkhaEmbeddedHeartSourceReview, Error>?
    @ObservationIgnored private var sourceCleanup: Task<Void, Error>?
    @ObservationIgnored private var sourceTicket: UUID?

    private(set) var selectingMigrationDestination = false
    private(set) var migrationConfirmationPresented = false
    private(set) var migrationDestination: PinkhaEmbeddedAnyDestinationSelection?
    private(set) var migrationRunning = false
    private(set) var migrationNotice: String?
    private(set) var importedDocuments: PinkhaImportedDocumentsPresentation?
    private(set) var importedWindow: String?
    @ObservationIgnored private var migrationSelections: PinkhaMigrationSelectionStore?
    @ObservationIgnored private var migrationRun: PinkhaMigrationRunOwner?
    @ObservationIgnored private var migrationTask: Task<PinkhaMigrationSelectionStore.CompletedSelection, Error>?
    @ObservationIgnored private var importedOpenTicket: UUID?
    @ObservationIgnored private let importedPropertiesResolverID = UUID()

    var sourceSpaceName: String { sourceBinding?.spaceName ?? "" }
    var sourceAccountID: String { sourceBinding?.accountID ?? "" }
    var sourceSpaceID: String { sourceBinding?.spaceID ?? "" }

    private func selectionStore() throws -> PinkhaMigrationSelectionStore {
        if let migrationSelections { return migrationSelections }
        let store = try PinkhaMigrationSelectionStore(
            privateDirectory: PinkhaMigrationSelectionStore.privateDirectory())
        migrationSelections = store
        return store
    }

    /// Stable across SwiftUI renders. All reads use the current editor's own
    /// session and re-enter native imported-context admission through its reader.
    func importedPropertiesResolver(for scene: String) -> AnyNativeImportedPropertiesResolver {
        .init(id: importedPropertiesResolverID) { [weak self] objectID, workspace, client, session in
            guard let self, !self.switching, self.engine == .any, self.anyWindow == scene,
                  self.visibleScenes.contains(scene), let presentation = self.anyPresentation else {
                throw AnyHostError.sessionClosed
            }
            let destination = try await presentation.selectedDestination()
            guard !self.switching, self.engine == .any, self.anyWindow == scene,
                  self.visibleScenes.contains(scene), self.anyPresentation === presentation,
                  Data(destination.accountID.utf8) == Data(workspace.accountID.utf8),
                  Data(destination.spaceID.utf8) == Data(workspace.spaceID.utf8) else {
                throw AnyHostError.wrongWorkspace
            }
            let facts = try await PinkhaImportedPropertiesReader.read(
                destinationObjectID: objectID, networkID: destination.networkID,
                selections: try self.selectionStore(), client: client, session: session)
            try Task.checkCancellation()
            let current = try await presentation.selectedDestination()
            guard !self.switching, self.engine == .any, self.anyWindow == scene,
                  self.visibleScenes.contains(scene), self.anyPresentation === presentation,
                  Self.sameDestination(destination, current) else {
                throw AnyHostError.sessionClosed
            }
            return facts
        }
    }

    /// This is the only engine transition that retains an explicitly reviewed
    /// source. Ordinary switches still close it before changing engines.
    func chooseMigrationDestination(for scene: String) async {
        guard engine == .heart, !switching, !sourceCapturing, !sourceClosing,
              migrationRun == nil, sourceReview != nil,
              let ticket = sourceTicket, let bound = sourceBinding,
              Self.sameSource(bound, PinkhaHeartSourceSelection.current()),
              sourceWindow == scene, visibleScenes.contains(scene) else { return }
        sourceReviewPresented = false
        migrationNotice = nil
        await select(.any, for: scene, retainingSource: ticket)
        guard sourceTicket == ticket, sourceBinding != nil else { return }
        if engine == .any, anyWindow == scene, visibleScenes.contains(scene),
           Self.sameSource(bound, PinkhaHeartSourceSelection.current()) {
            selectingMigrationDestination = true
        } else {
            sourceReviewPresented = true
        }
    }

    func reviewMigrationDestination(for scene: String) async {
        guard selectingMigrationDestination, !migrationRunning, !sourceClosing,
              !switching, engine == .any, anyWindow == scene,
              visibleScenes.contains(scene), let ticket = sourceTicket,
              let bound = sourceBinding, sourceReview != nil,
              let presentation = anyPresentation else { return }
        do {
            let destination = try await presentation.selectedDestination()
            try Task.checkCancellation()
            guard sourceTicket == ticket, selectingMigrationDestination,
                  engine == .any, anyWindow == scene, anyPresentation === presentation,
                  visibleScenes.contains(scene),
                  Self.sameSource(bound, PinkhaHeartSourceSelection.current()) else {
                throw PinkhaMigrationSelectionError.changedSelection
            }
            migrationDestination = destination
            migrationConfirmationPresented = true
        } catch {
            guard !(error is CancellationError), sourceTicket == ticket,
                  selectingMigrationDestination, engine == .any,
                  anyWindow == scene, anyPresentation === presentation,
                  visibleScenes.contains(scene) else { return }
            problem = PinkhaMigrationText.text("Open the destination Space in Any, then choose it again.")
        }
    }

    func chooseAnotherMigrationDestination() {
        guard !migrationRunning, !sourceClosing else { return }
        migrationConfirmationPresented = false
        migrationDestination = nil
    }

    private static func sameDestination(_ first: PinkhaEmbeddedAnyDestinationSelection,
                                        _ second: PinkhaEmbeddedAnyDestinationSelection) -> Bool {
        Data(first.accountID.utf8) == Data(second.accountID.utf8)
            && Data(first.spaceID.utf8) == Data(second.spaceID.utf8)
            && Data(first.networkID.utf8) == Data(second.networkID.utf8)
    }

    /// The button confirming the displayed source and destination is the only
    /// caller. Re-read the selected scope before preparing any durable intent.
    func confirmMigration(for scene: String) async {
        guard migrationConfirmationPresented, selectingMigrationDestination,
              !migrationRunning, !sourceClosing, !switching,
              engine == .any, anyWindow == scene, visibleScenes.contains(scene),
              let ticket = sourceTicket, let bound = sourceBinding,
              let review = sourceReview, let controller = sourceController,
              let selected = migrationDestination, let presentation = anyPresentation else { return }
        migrationRunning = true
        defer {
            if sourceController === controller { migrationRunning = false }
        }
        do {
            let current = try await presentation.selectedDestination()
            try Task.checkCancellation()
            guard sourceTicket == ticket, migrationConfirmationPresented,
                  engine == .any, anyWindow == scene, anyPresentation === presentation,
                  visibleScenes.contains(scene),
                  Self.sameSource(bound, PinkhaHeartSourceSelection.current()),
                  Self.sameDestination(selected, current) else {
                throw PinkhaMigrationSelectionError.changedSelection
            }
            let run = PinkhaMigrationRunOwner(source: controller, review: review,
                destination: current, presentation: presentation, selections: try selectionStore())
            migrationRun = run
            migrationConfirmationPresented = false
            let task = Task { try await run.execute() }
            // Register the real invocation before suspension so account/engine
            // changes and cancellation join its late outcome retention too.
            migrationTask = task
            _ = try await task.value
            // An external drain may already have retired this source and
            // admitted a fresh review. This caller owns only its captured source.
            guard sourceController === controller else { return }
            let mayNotify = sourceTicket == ticket && !sourceClosing
                && engine == .any && anyWindow == scene && visibleScenes.contains(scene)
            try await endSourceReview(.release)
            if mayNotify, sourceController == nil,
               engine == .any, anyWindow == scene,
               anyPresentation === presentation, visibleScenes.contains(scene) {
                migrationNotice = PinkhaMigrationText.text("The import is saved. Open Imported documents to review the result.")
            }
        } catch {
            guard sourceController === controller else { return }
            // A failed native close retains this exact owner for a visible
            // retry. Do not turn it into an automatic second cleanup attempt.
            if sourceTicket != ticket, sourceBinding != nil, sourceProblem != nil {
                problem = sourceProblem
                return
            }
            let wasCancelled = error is CancellationError || sourceTicket != ticket || sourceClosing
            do { try await endSourceReview(.cancel) }
            catch {
                guard sourceController === controller else { return }
                problem = sourceProblem
                return
            }
            if !wasCancelled, sourceController == nil,
               engine == .any, anyWindow == scene,
               anyPresentation === presentation, visibleScenes.contains(scene) {
                problem = PinkhaMigrationText.text("The import did not finish. Saved progress and the original source are retained. Review Imported documents before trying again.")
            }
        }
    }

    func cancelMigration() async {
        migrationNotice = nil
        do { try await endSourceReview(.cancel) }
        catch { problem = sourceProblem }
    }

    func dismissMigrationNotice() { migrationNotice = nil }

    func showSavedImports(for scene: String) async {
        guard engine == .any, anyWindow == scene, !switching,
              visibleScenes.contains(scene), !migrationRunning, !sourceClosing,
              importedDocuments == nil, importedOpenTicket == nil,
              let presentation = anyPresentation else { return }
        let ticket = UUID()
        importedOpenTicket = ticket
        defer {
            if importedOpenTicket == ticket { importedOpenTicket = nil }
        }
        do {
            let destination = try await presentation.selectedDestination()
            try Task.checkCancellation()
            guard importedOpenTicket == ticket, engine == .any, anyWindow == scene,
                  anyPresentation === presentation, !switching,
                  visibleScenes.contains(scene) else { return }
            let model = PinkhaImportedDocumentsPresentation(presentation: presentation,
                destination: destination, selections: try selectionStore())
            importedDocuments = model
            importedWindow = scene
            migrationNotice = nil
            await model.loadSaved()
        } catch {
            guard importedOpenTicket == ticket else { return }
            problem = PinkhaMigrationText.text("Open the destination Space in Any to review its imported documents.")
        }
    }

    func dismissImportedDocuments() async {
        importedOpenTicket = nil
        guard let model = importedDocuments else {
            importedWindow = nil
            return
        }
        model.requestClose()
        await model.closeAndDrain()
        if importedDocuments === model {
            importedDocuments = nil
            importedWindow = nil
        }
    }

    func updatePhase(_ phase: ScenePhase, for registration: PinkhaEngineWindows.Registration) {
        windows.updatePhase(phase, for: registration)
        if phase == .active, windows.isActive(registration), callbackSelection.pending != nil {
            Task { [weak self] in await self?.drainCallbackSelection() }
        }
    }

    func suspendMigration(for registration: PinkhaEngineWindows.Registration) async {
        guard windows.isBackground(registration) else { return }
        let scene = registration.scene
        if importedWindow == scene {
            await dismissImportedDocuments()
            guard windows.isBackground(registration) else { return }
        }
        if sourceWindow == scene, selectingMigrationDestination || migrationRunning {
            do { try await endSourceReview(.cancel) }
            catch {
                guard windows.isBackground(registration) else { return }
                problem = sourceProblem
            }
        }
    }

    func captureSource(for scene: String) async {
        guard engine == .heart, !switching, !sourceClosing, visibleScenes.contains(scene) else { return }
        if sourceBinding != nil {
            sourceWindow = scene
            sourceReviewPresented = true
            return
        }
        guard let selected = PinkhaHeartSourceSelection.current() else {
            problem = PinkhaMigrationText.text("Open a Space in your Heart account before reviewing a migration source.")
            return
        }
        do {
            if sourceController == nil {
                sourceController = try PinkhaHeartSourceCaptureController(
                    privateDirectory: PinkhaHeartSourceSelection.privateDirectory(),
                    obtainSeed: { try Container.shared.seedService().obtainSeed() })
            }
            guard let controller = sourceController else { return }
            let ticket = UUID()
            sourceTicket = ticket
            sourceBinding = selected
            sourceWindow = scene
            sourceProblem = nil
            sourceReview = nil
            sourceReviewPresented = true
            sourceCapturing = true
            let task = Task { try await controller.capture(accountID: selected.accountID, spaceID: selected.spaceID) }
            sourceCaptureTask = task
            do {
                let review = try await task.value
                guard sourceTicket == ticket, engine == .heart,
                      Self.sameSource(selected, PinkhaHeartSourceSelection.current()) else {
                    if sourceTicket == ticket { try await endSourceReview(.accountChanged) }
                    return
                }
                sourceReview = review
            } catch {
                guard sourceTicket == ticket else { return }
                sourceProblem = PinkhaMigrationText.text("The source review could not be completed. Your original data is retained. Close the review and try again.")
            }
            if sourceTicket == ticket {
                sourceCaptureTask = nil
                sourceCapturing = false
            }
        } catch {
            sourceProblem = PinkhaMigrationText.text("The source review cannot be opened right now.")
            problem = sourceProblem
        }
    }

    private enum SourceEnd { case accountChanged, engineChanged, cancel, release }

    private func endSourceReview(_ reason: SourceEnd) async throws {
        if let cleanup = sourceCleanup {
            try await cleanup.value
            return
        }
        guard let controller = sourceController, sourceBinding != nil else {
            sourceReviewPresented = false
            sourceWindow = nil
            return
        }
        sourceTicket = nil
        migrationConfirmationPresented = false
        sourceClosing = true
        let pending = sourceCaptureTask
        let pendingMigration = migrationTask
        let run = migrationRun
        let task = Task {
            do {
                if let run {
                    let closeReason: PinkhaMigrationRunOwner.CloseReason
                    switch reason {
                    case .accountChanged: closeReason = .accountChanged
                    case .engineChanged: closeReason = .engineChanged
                    case .cancel: closeReason = .cancel
                    case .release: closeReason = .release
                    }
                    try await run.closeAndDrain(closeReason)
                } else {
                switch reason {
                case .accountChanged: try await controller.invalidate(reason: .accountChanged)
                case .engineChanged: try await controller.invalidate(reason: .engineChanged)
                case .cancel: try await controller.cancel()
                case .release: try await controller.release()
                }
                }
            } catch {
                _ = try? await pending?.value
                _ = try? await pendingMigration?.value
                throw error
            }
            _ = try? await pending?.value
            _ = try? await pendingMigration?.value
        }
        sourceCleanup = task
        defer {
            sourceCleanup = nil
            sourceClosing = false
            sourceCapturing = false
            sourceCaptureTask = nil
            migrationTask = nil
            migrationRunning = false
        }
        do {
            try await task.value
            // A later review gets a fresh owner after this complete drain.
            sourceController = nil
            migrationRun = nil
            selectingMigrationDestination = false
            migrationDestination = nil
            sourceReview = nil
            sourceBinding = nil
            sourceProblem = nil
            sourceReviewPresented = false
            sourceWindow = nil
        } catch {
            sourceReview = nil
            sourceProblem = PinkhaMigrationText.text("The source session could not be closed. It is retained for another close attempt; the engine switch did not complete.")
            throw error
        }
    }

    func dismissSourceReview() async {
        do { try await endSourceReview(sourceCapturing ? .cancel : .release) }
        catch { problem = sourceProblem }
    }

    // Called by the original authentication decorator before its native account
    // mutation. Stream observation below also invalidates externally changed UI.
    func prepareHeartAccountChange() async throws {
        // Revoke deferred Settings actions before native account work can suspend.
        heartAdmission?.revoke()
        if engine == .heart { settingsGeneration = UUID() }
        try await endSourceReview(.accountChanged)
    }

    private static func sameSource(_ first: PinkhaHeartSourceSelection,
                                   _ second: PinkhaHeartSourceSelection?) -> Bool {
        guard let second else { return false }
        return Data(first.accountID.utf8) == Data(second.accountID.utf8)
            && Data(first.spaceID.utf8) == Data(second.spaceID.utf8)
    }

    func refreshSourceSelection() async {
        let current = PinkhaHeartSourceSelection.current()
        if engine == .heart,
           currentSource.map({ Data($0.accountID.utf8) }) != current.map({ Data($0.accountID.utf8) }) ||
           currentSource.map({ Data($0.spaceID.utf8) }) != current.map({ Data($0.spaceID.utf8) }) {
            settingsGeneration = UUID()
        }
        currentSource = current
        guard let bound = sourceBinding, !Self.sameSource(bound, current) else { return }
        do { try await endSourceReview(.accountChanged) }
        catch { problem = sourceProblem }
    }

    func observeHeartAccount() async {
        await refreshSourceSelection()
        for await _ in Container.shared.accountManager().accountPublisher.values {
            if Task.isCancelled { return }
            await refreshSourceSelection()
        }
    }

    func observeHeartSpace() async {
        await refreshSourceSelection()
        for await _ in Container.shared.activeSpaceManager().workspaceInfoStream {
            if Task.isCancelled { return }
            await refreshSourceSelection()
        }
    }

    func ownsAnyPresentation(_ registration: PinkhaEngineWindows.Registration,
                             _ presentation: PinkhaEmbeddedAnyPresentation) -> Bool {
        !requiresAnyRecovery && windows.owns(registration) && visibleScenes.contains(registration.scene)
            && anyWindow == registration.scene && engine == .any && anyPresentation === presentation
    }

    func isAnyPresentationActive(_ registration: PinkhaEngineWindows.Registration,
                                 _ presentation: PinkhaEmbeddedAnyPresentation) -> Bool {
        ownsAnyPresentation(registration, presentation) && windows.allowsForeground(registration)
    }

    func registerWindow(_ scene: String, phase: ScenePhase) -> PinkhaEngineWindows.Registration {
        windows.register(scene, phase: phase)
    }

    func restore(_ registration: PinkhaEngineWindows.Registration) async {
        let scene = registration.scene
        guard windows.owns(registration), visibleScenes.contains(scene) else { return }
        await refreshSourceSelection()
        guard windows.owns(registration), visibleScenes.contains(scene) else { return }
        if !restored {
            restored = true
            // A cold callback can arrive before this scene is registered.
            // Its engine intent takes precedence over the saved preference.
            if callbackSelection.pending?.scene != scene,
               UserDefaults.standard.string(forKey: Self.preferenceKey) == PinkhaAppEngine.any.rawValue {
                await select(.any, for: scene, retainingSource: nil)
            }
        }
        guard windows.owns(registration), visibleScenes.contains(scene) else { return }
        await drainCallbackSelection()
    }

    /// Requests from Settings are consumed after its real dismissal.
    func performSettingsRequest(_ request: PinkhaEngineSettingsRequest, for scene: String) async {
        guard request.matches(engine: engine, scene: scene, generation: settingsGeneration,
                              heartAccount: settingsHeartAccount,
                              nativeGeneration: engine == .any ? anyPresentation?.settingsGeneration : nil),
              visibleScenes.contains(scene),
              !switching, engine != .any || anyWindow == scene else { return }
        switch request.action {
        case .select(let selected):
            guard selected != engine else { return }
            await select(selected, for: scene)
        case .reviewMigrationSource:
            guard engine == .heart, let expected = request.source,
                  Self.sameSource(expected, PinkhaHeartSourceSelection.current()) else { return }
            await captureSource(for: scene)
        case .importedDocuments:
            guard engine == .any else { return }
            await showSavedImports(for: scene)
        }
    }

    func select(_ selected: PinkhaAppEngine, for scene: String) async {
        // An explicit user selection supersedes only the queued navigation.
        // Original MiniApps results remain retained by their existing owners.
        callbackSelection.discard()
        await select(selected, for: scene, retainingSource: nil)
    }

    func selectForOpenURL(_ selected: PinkhaAppEngine, for scene: String,
                          registration: PinkhaEngineWindows.Registration?) {
        if let registration, windows.registration(for: scene) != registration { return }
        let receiver = registration ?? windows.registration(for: scene)
        let origin = selected == .heart && engine == .any ? anyWindow.flatMap { windows.registration(for: $0) } : nil
        callbackSelection.retain(selected, for: scene, receiver: receiver, origin: origin)
        Task { [weak self] in await self?.drainCallbackSelection() }
    }

    private struct CallbackPaused: Error {}

    private func drainCallbackSelection() async {
        guard !Task.isCancelled, !switching, let pending = callbackSelection.pending,
              windows.callbackReady(for: pending.scene, engine: engine) else { return }
        if pending.engine == .heart, engine == .any, let anyWindow {
            guard let holder = windows.registration(for: anyWindow),
                  let presentation = anyPresentation, isAnyPresentationActive(holder, presentation),
                  let intent = callbackSelection.intent,
                  callbackSelection.readyForOrigin(holder, readiness: { presentation.isReadyForEngineChange },
                      retry: { [weak self, weak presentation] in
                          guard let self, let presentation, self.ownsAnyPresentation(holder, presentation),
                                self.callbackSelection.intent == intent else { return }
                          await self.drainCallbackSelection()
                      }) else { return }
            // Keep the URL bound across document close and sharing reservation.
            await select(.heart, for: pending.scene, retainingSource: nil, callback: intent)
            return
        }
        await callbackSelection.drain(
            transitionBusy: { self.switching },
            sceneVisible: { self.windows.callbackReady(for: $0, engine: self.engine) },
            select: { selected, scene in
                await self.select(selected, for: scene, retainingSource: nil)
            })
    }

    private func finishEngineTransition(succeeded: Bool) {
        switching = false
        guard callbackSelection.transitionFinished(succeeded: succeeded, cancelled: Task.isCancelled) else { return }
        Task { [weak self] in await self?.drainCallbackSelection() }
    }

    private func select(_ selected: PinkhaAppEngine, for scene: String,
                        retainingSource: UUID?, callback: UUID? = nil) async {
        guard !Task.isCancelled, !switching, !scene.isEmpty,
              selected != engine || (selected == .any && (anyWindow != scene || requiresAnyRecovery)) || problem != nil else { return }
        let returning = selected == .heart && engine == .any
        let requestWindow = windows.registration(for: scene)
        let originWindow = anyWindow.flatMap { windows.registration(for: $0) }
        let originGeneration = anyPresentation?.settingsGeneration
        let admission = returning ? PinkhaHeartAdmission() : nil
        heartAdmission = admission
        defer { heartAdmission = nil }
        settingsGeneration = UUID()
        switching = true
        var completed = false
        var paused = false
        defer {
            // A cancelled or failed older transition cannot retire a newer
            // URL. Failed restoration still requires explicit recovery.
            let superseded = callback != nil && callbackSelection.intent != nil
                && callbackSelection.intent != callback
            if superseded || (paused && !Task.isCancelled) {
                switching = false
                if !requiresAnyRecovery, callbackSelection.pending != nil {
                    Task { [weak self] in await self?.drainCallbackSelection() }
                }
            } else {
                finishEngineTransition(succeeded: completed)
            }
        }
        UIApplication.shared.sendAction(#selector(UIResponder.resignFirstResponder),
                                        to: nil, from: nil, for: nil)
        do {
            let heartSource = try admission.map { _ in
                try PinkhaHeartAdmission.Source(manager: Container.shared.accountManager())
            }
            await dismissImportedDocuments()
            migrationNotice = nil
            if let retainingSource {
                guard selected == .any, engine == .heart,
                      sourceTicket == retainingSource, sourceReview != nil,
                      let bound = sourceBinding,
                      Self.sameSource(bound, PinkhaHeartSourceSelection.current()) else {
                    throw PinkhaMigrationSelectionError.changedSelection
                }
            } else {
                try await endSourceReview(.engineChanged)
            }
            switch selected {
            case .any:
                // Construct the private account store before changing the active UI.
                if anyPresentation == nil {
                    let configuration = try PinkhaEmbeddedAnyLaunchConfiguration.current()
                    let application = try PinkhaEmbeddedAnyApplication(
                        dataDirectory: configuration.dataDirectory,
                        credentialService: configuration.credentialService)
                    anyPresentation = PinkhaEmbeddedAnyPresentation(application: application)
                }
                if heartMiniAppsHold == nil {
                    heartMiniAppsHold = try await PinkhaMiniAppsCoordinator.shared.prepareEngineAccountChange()
                }
                try await PinkhaHanlinAccountOwner.shared.deactivateEngine(PinkhaHanlinEngineNamespace.heart)
                await PinkhaSharingAccountOwner.shared.closeAndDrain(engine: .heart)
                if engine == .any && anyWindow != scene {
                    await anyPresentation?.suspendAndWait()
                }
                if let retainingSource {
                    guard sourceTicket == retainingSource, sourceReview != nil,
                          let bound = sourceBinding,
                          Self.sameSource(bound, PinkhaHeartSourceSelection.current()) else {
                        throw PinkhaMigrationSelectionError.changedSelection
                    }
                }
                try Task.checkCancellation()
                try PinkhaHanlinAccountOwner.shared.activateEngine(PinkhaHanlinEngineNamespace.any)
                activationRecovery = false
                windows.clearRecovery()
                anyWindow = scene
                engine = .any
                anyPresentation?.resume()
            case .heart:
                if let admission {
                    if let callback, let originWindow, let presentation = anyPresentation {
                        try checkCallback(callback, holder: originWindow, presentation: presentation,
                                          generation: originGeneration)
                    }
                    guard let heartSource, let requestWindow, let presentation = anyPresentation,
                          presentation.settingsGeneration == originGeneration, !requiresAnyRecovery else {
                        throw PinkhaMigrationSelectionError.changedSelection
                    }
                    try await returnToHeart(admission, source: heartSource, request: requestWindow, origin: originWindow,
                                            presentation: presentation, callback: callback)
                    completed = true
                    return
                }
                try await resumeHeartServices()
            }
            if engine == .any, !visibleScenes.contains(scene) {
                await anyPresentation?.suspendAndWait()
                if anyWindow == scene { anyWindow = nil }
            }
            UserDefaults.standard.set(selected.rawValue, forKey: Self.preferenceKey)
            problem = nil
            completed = true
        } catch {
            paused = error is CallbackPaused
            // Never reinterpret an incomplete transition as a successful engine switch.
            // Data and native account credentials stay in their existing private stores.
            if !paused {
                problem = error is CancellationError ? nil : PinkhaMigrationText.text(
                    "The engine switch could not be completed. Wait for the operation to finish and try again.")
            }
            if returning {
                admission?.revoke()
                // Release may have observed switching before the native hold
                // was acquired. Never detach a replacement with the same ID.
                if let scene = anyWindow, !visibleScenes.contains(scene) {
                    await anyPresentation?.suspendAndWait()
                    if anyWindow == scene, !visibleScenes.contains(scene) { anyWindow = nil }
                }
            } else if engine == .heart {
                try? await resumeHeartServices()
            } else if !requiresAnyRecovery {
                do {
                    try PinkhaHanlinAccountOwner.shared.activateEngine(PinkhaHanlinEngineNamespace.any)
                    anyPresentation?.resume()
                } catch {
                    activationRecovery = true
                }
            }
        }
    }

    private func checkCallback(_ intent: UUID, holder: PinkhaEngineWindows.Registration,
                               presentation: PinkhaEmbeddedAnyPresentation, generation: UUID?) throws {
        try Task.checkCancellation()
        guard callbackSelection.intent == intent else { throw CallbackPaused() }
        guard callbackSelection.origin == holder, ownsAnyPresentation(holder, presentation),
              let receiver = callbackSelection.receiver, windows.owns(receiver) else {
            throw PinkhaMigrationSelectionError.changedSelection
        }
        guard windows.callbackReady(for: receiver.scene, engine: engine),
              presentation.isReadyForEngineChange, presentation.settingsGeneration == generation else {
            throw CallbackPaused()
        }
    }

    private func returnToHeart(_ decision: PinkhaHeartAdmission, source: PinkhaHeartAdmission.Source,
                               request: PinkhaEngineWindows.Registration, origin: PinkhaEngineWindows.Registration?,
                               presentation: PinkhaEmbeddedAnyPresentation, callback: UUID?) async throws {
        let sharing = PinkhaSharingAccountOwner.shared
        let hanlin = PinkhaHanlinAccountOwner.shared
        let any = PinkhaHanlinEngineNamespace.any
        guard windows.isActive(request), anyWindow == origin?.scene,
              origin.map({ isAnyPresentationActive($0, presentation) }) ?? true else {
            throw PinkhaMigrationSelectionError.changedSelection
        }
        let generation = presentation.settingsGeneration
        let permit = try hanlin.prepareEngineActivation(PinkhaHanlinEngineNamespace.heart,
            account: source.id, revoke: { decision.revoke() })
        var reservation: PinkhaSharingAccountOwner.EngineReservation?
        var ticket: UUID?
        var deactivating = false
        do {
            if !source.id.isEmpty {
                reservation = try await sharing.reserveForEngineChange(engine: .heart, accountID: source.id,
                    published: { decision.published }, revoke: { decision.revoke() })
            }
            try Task.checkCancellation()
            if let callback, let origin {
                try checkCallback(callback, holder: origin, presentation: presentation, generation: generation)
            }
            guard windows.isActive(request), presentation.settingsGeneration == generation else {
                throw PinkhaMigrationSelectionError.changedSelection
            }
            if let origin {
                do {
                    ticket = try await presentation.suspendForEngineChange(
                        ownsPresentation: { [weak self, weak presentation] in
                            guard let self, let presentation else { return false }
                            return self.ownsAnyPresentation(origin, presentation)
                        },
                        isForeground: { [weak self] in self?.windows.isActive(origin) == true })
                } catch {
                    // The workspace origin itself can suspend. Only a real
                    // generation/phase/readiness change permits deferral.
                    if let callback {
                        try checkCallback(callback, holder: origin, presentation: presentation, generation: generation)
                    }
                    throw error
                }
                if let callback {
                    // Keep ticket set on rejection so the existing rollback
                    // restores precisely this hold before any new drain.
                    guard !Task.isCancelled, ownsAnyPresentation(origin, presentation),
                          windows.consumeAfterDrain(callback, request: request, holder: origin) else {
                        throw CallbackPaused()
                    }
                }
            }
            deactivating = true
            try await hanlin.deactivateEngine(any)
            guard windows.isActive(request), anyWindow == origin?.scene,
                  Container.shared.accountManager().account.id.utf8.elementsEqual(source.id.utf8) else {
                throw PinkhaMigrationSelectionError.changedSelection
            }

            // Both MainActor owners finish validation before the one decision
            // shared with the sharing actor. Only infallible releases follow.
            var operation: EditorDocumentWriteLifetime.Observation?
            defer { operation?.cancel() }
            @MainActor func publish() throws {
                try hanlin.commitEngineActivation(permit) {
                    operation = try decision.publish(source.account)
                }
            }
            if let ticket {
                try presentation.commitEngineChange(ticket, publish: publish)
            } else {
                // A detached, already suspended Any window has no hold to release.
                try publish()
            }
            anyWindow = nil
            engine = .heart
            UserDefaults.standard.set(PinkhaAppEngine.heart.rawValue, forKey: Self.preferenceKey)
            problem = nil
            releaseHeartMiniApps()
        } catch {
            decision.revoke()
            hanlin.abortEngineActivation(permit)
            if let reservation { await sharing.finishEngineChange(reservation) }
            // The original task may be cancelled. Its restoration must still
            // drain before the next transition or a replacement can proceed.
            // Block the same incarnation's foreground callbacks across the
            // native hold release and the task-to-owner result handoff.
            if ticket != nil, let origin { windows.beginRestore(origin) }
            let restoration = Task { @MainActor [deactivating, ticket] in
                if deactivating {
                    do { try hanlin.activateEngine(any) }
                    catch {
                        self.activationRecovery = true
                        // Release the hold as unowned, suppressing a deferred mount.
                        if let ticket { _ = try? await presentation.restoreEngineChange(ticket) }
                        throw error
                    }
                }
                if let ticket {
                    let resumed = try await presentation.restoreEngineChange(ticket)
                    guard resumed == presentation.settingsGeneration else {
                        throw PinkhaMigrationSelectionError.changedSelection
                    }
                }
            }
            do {
                try await restoration.value
                if let origin { windows.finishRestore(origin, succeeded: true) }
            } catch {
                if let origin { windows.finishRestore(origin, succeeded: false) }
                if let origin, !visibleScenes.contains(origin.scene), anyWindow == origin.scene {
                    anyWindow = nil
                }
                throw PinkhaMigrationSelectionError.changedSelection
            }
            throw error
        }
        if let reservation { await sharing.finishEngineChange(reservation) }
    }

    private func resumeHeartServices() async throws {
        let account = Container.shared.accountManager().account.id
        if !account.isEmpty {
            try await PinkhaSharingAccountOwner.shared.didOpen(engine: .heart, accountID: account)
        }
        try PinkhaHanlinAccountOwner.shared.activateEngine(PinkhaHanlinEngineNamespace.heart)
        releaseHeartMiniApps()
    }

    private func releaseHeartMiniApps() {
        if let token = heartMiniAppsHold {
            PinkhaMiniAppsCoordinator.shared.resumeAfterAccountChange(token)
            heartMiniAppsHold = nil
        }
    }

    func releaseWindow(_ registration: PinkhaEngineWindows.Registration) async {
        let scene = registration.scene
        let result = await windows.release(registration, cleanup: {
            guard windows.owns(registration) else { return }
            if importedWindow == scene || anyWindow == scene {
                await dismissImportedDocuments()
                guard windows.owns(registration) else { return }
            }
            if sourceWindow == scene {
                do { try await endSourceReview(.cancel) }
                catch {
                    guard windows.owns(registration) else { return }
                    sourceWindow = nil
                    problem = sourceProblem
                }
            }
        }, suspend: {
            await anyPresentation?.suspendAndWait()
        })
        switch result {
        case .skipped: return
        case .detached: finishEngineTransition(succeeded: problem == nil)
        case .replacedDuringSuspension:
            // A failed or cancelled old release must not discard a replacement's route.
            await drainCallbackSelection()
        }
    }
}

enum PinkhaEngineSettingsAction: Equatable {
    case select(PinkhaAppEngine)
    case reviewMigrationSource
    case importedDocuments
}

struct PinkhaEngineSettingsRequest {
    let origin: PinkhaAppEngine
    let scene: String
    let generation: UUID
    let heartAccount: Data?
    let nativeGeneration: UUID?
    let action: PinkhaEngineSettingsAction
    let source: PinkhaHeartSourceSelection?

    func matches(engine: PinkhaAppEngine, scene: String, generation: UUID,
                 heartAccount: Data? = nil, nativeGeneration: UUID? = nil) -> Bool {
        !scene.isEmpty && self.scene == scene && origin == engine && self.generation == generation
            && self.heartAccount == heartAccount && self.nativeGeneration == nativeGeneration
            && (origin != .any || nativeGeneration != nil)
    }
}

@MainActor
struct PinkhaEngineSettingsContext {
    let owner: PinkhaEngineSceneOwner
    let scene: String

    func request(_ action: PinkhaEngineSettingsAction) -> PinkhaEngineSettingsRequest {
        .init(origin: owner.engine, scene: scene, generation: owner.settingsGeneration,
              heartAccount: owner.settingsHeartAccount,
              nativeGeneration: owner.engine == .any ? owner.anyPresentation?.settingsGeneration : nil,
              action: action,
              source: action == .reviewMigrationSource ? owner.currentSource : nil)
    }

    func perform(_ request: PinkhaEngineSettingsRequest) async {
        await owner.performSettingsRequest(request, for: scene)
    }
}

extension EnvironmentValues {
    @Entry var pinkhaEngineSettingsContext: PinkhaEngineSettingsContext? = nil
    @Entry var pinkhaEngineSettingsRequestHandler: (@MainActor (PinkhaEngineSettingsRequest) -> Void)? = nil
}

/// Use the existing Anytype settings row and keep selectors out of app chrome.
@MainActor
struct PinkhaEngineSettingsRows: View {
    let context: PinkhaEngineSettingsContext
    let onRequest: @MainActor (PinkhaEngineSettingsRequest) -> Void

    var body: some View {
        PinkhaSettingsChoice(
            title: PinkhaMigrationText.text("Engine"),
            imageAsset: .Settings.spaces,
            accessibilityPrefix: "pinkha.engine",
            choices: PinkhaAppEngine.allCases,
            selected: context.owner.engine,
            choiceTitle: { $0.name }
        ) { engine in
            guard !context.owner.switching else { return }
            onRequest(context.request(.select(engine)))
        }
        .disabled(context.owner.switching)
        PinkhaSourceEngineSettingsRow()
        if context.owner.engine == .heart {
            SettingsSectionItemView(
                name: PinkhaMigrationText.text("Review migration source"),
                imageAsset: .Settings.fileStorage,
                onTap: { onRequest(context.request(.reviewMigrationSource)) }
            )
            .accessibilityIdentifier("pinkha.engine.migration.review-source")
            .disabled(context.owner.currentSource == nil || context.owner.sourceClosing || context.owner.switching)
        } else {
            SettingsSectionItemView(
                name: PinkhaMigrationText.text("Imported documents"),
                imageAsset: .Settings.fileStorage,
                onTap: { onRequest(context.request(.importedDocuments)) }
            )
            .accessibilityIdentifier("pinkha.engine.migration.imported-documents")
            .disabled(context.owner.anyWindow != context.scene || context.owner.migrationRunning ||
                      context.owner.sourceClosing || context.owner.switching)
        }
    }
}

@MainActor
private struct PinkhaSourceEngineSettingsRow: View {
    private let preference = TorahSourceEnginePreference.shared

    var body: some View {
        PinkhaSettingsChoice(
            title: PinkhaMigrationText.text("Source engine"),
            imageAsset: .Settings.fileStorage,
            accessibilityPrefix: "pinkha.sources.engine",
            choices: TorahSourceEnginePreference.Provider.allCases,
            selected: preference.selected ?? .sefaria,
            choiceTitle: { provider in
                switch provider {
                case .sefaria: PinkhaMigrationText.text("Sefaria")
                case .otzaria: PinkhaMigrationText.text("Otzaria")
                }
            },
            onSelect: preference.select
        )
    }
}

@MainActor
private struct PinkhaSettingsChoice<Choice: Identifiable>: View where Choice.ID == String {
    let title: String
    let imageAsset: ImageAsset
    let accessibilityPrefix: String
    let choices: [Choice]
    let selected: Choice
    let choiceTitle: (Choice) -> String
    let onSelect: @MainActor (Choice) -> Void
    @State private var isPresented = false

    var body: some View {
        SettingsSectionItemView(name: title, imageAsset: imageAsset,
                                decoration: .arrow(text: choiceTitle(selected))) {
            isPresented = true
        }
        .accessibilityIdentifier(accessibilityPrefix + ".selector")
        .accessibilityValue(choiceTitle(selected))
        .popover(isPresented: $isPresented) {
            VStack(spacing: 0) {
                SectionHeaderView(title: title)
                ForEach(choices) { choice in
                    let isCurrent = choice.id == selected.id
                    SettingsSectionItemView(name: choiceTitle(choice), decoration: nil) {
                        isPresented = false
                        if !isCurrent { onSelect(choice) }
                    }
                    .overlay(alignment: .trailing) {
                        if isCurrent {
                            Image(asset: .X24.tick)
                                .foregroundStyle(Color.Control.primary)
                                .allowsHitTesting(false)
                                .accessibilityHidden(true)
                        }
                    }
                    .accessibilityAddTraits(isCurrent ? .isSelected : [])
                    .accessibilityIdentifier(accessibilityPrefix + ".select." + choice.id)
                }
            }
            .padding(.horizontal, 20)
            .padding(.bottom, 12)
            .frame(minWidth: 220)
            .background(Color.Background.primary)
        }
    }
}

/// The embedded Any account remains independent. Reuse the original settings
/// components without reading the inactive Heart profile.
@MainActor
private struct PinkhaEmbeddedEngineSettingsView: View {
    @Environment(\.dismiss) private var dismiss
    let context: PinkhaEngineSettingsContext
    let onRequest: @MainActor (PinkhaEngineSettingsRequest) -> Void

    var body: some View {
        VStack(spacing: 0) {
            PinkhaSheetHeader(title: Loc.settings, closeTitle: PinkhaMigrationText.text("Close"),
                              closeIdentifier: "pinkha.engine.settings.close") { dismiss() }
            ScrollView(showsIndicators: false) {
                VStack(spacing: 0) {
                    SectionHeaderView(title: Loc.application)
                    PinkhaHanlinLocalSettingsRows()
                    PinkhaMiniAppsSettingsRow()
                    PinkhaEngineSettingsRows(context: context) { request in
                        onRequest(request)
                        dismiss()
                    }
                }
                .padding(.horizontal, 20)
            }
        }
        .background(Color.Background.primary)
    }
}

@MainActor
struct PinkhaEngineSceneView<HeartContent: View>: View {
    @State private var owner = PinkhaEngineSceneOwner.shared
    @Environment(\.scenePhase) private var scenePhase
    @SceneStorage("pinkha.app.engine-window.v1") private var scene = UUID().uuidString
    @State private var registration: PinkhaEngineWindows.Registration?
    @State private var pendingAnySettingsRequest: (PinkhaEngineWindows.Registration, PinkhaEngineSettingsRequest)?
    private let heart: HeartContent
    private var settingsContext: PinkhaEngineSettingsContext { .init(owner: owner, scene: scene) }

    private func anySettingsDidDismiss(_ departing: PinkhaEngineWindows.Registration,
                                       presentation: PinkhaEmbeddedAnyPresentation) {
        guard let (window, request) = pendingAnySettingsRequest, window == departing else { return }
        pendingAnySettingsRequest = nil
        let context = settingsContext
        Task { @MainActor in
            guard owner.isAnyPresentationActive(window, presentation), !Task.isCancelled else { return }
            await context.perform(request)
        }
    }

    init(@ViewBuilder heart: () -> HeartContent) { self.heart = heart() }

    var body: some View {
        // Restore the native window chrome. Only a deliberately active
        // migration can occupy a contextual row above the original content.
        VStack(spacing: 0) {
            migrationBar
            engineContent
                .frame(maxWidth: .infinity, maxHeight: .infinity)
        }
        .disabled(owner.switching)
        .sheet(isPresented: Binding(
            get: { owner.sourceReviewPresented && owner.sourceWindow == scene },
            set: { showing in
                if !showing && owner.sourceReviewPresented {
                    Task { await owner.dismissSourceReview() }
                }
            }
        )) {
            sourceReviewSheet
            .interactiveDismissDisabled(true)
        }
        .sheet(isPresented: Binding(
            get: { owner.migrationConfirmationPresented && owner.sourceWindow == scene },
            set: { showing in if !showing { owner.chooseAnotherMigrationDestination() } }
        )) {
            migrationConfirmation
        }
        .sheet(isPresented: Binding(
            get: { owner.importedDocuments != nil && owner.importedWindow == scene },
            set: { showing in if !showing { Task { await owner.dismissImportedDocuments() } } }
        )) {
            if let model = owner.importedDocuments {
                PinkhaImportedDocumentsView(model: model,
                    onClose: { await owner.dismissImportedDocuments() })
            }
        }
        .alert(Loc.error, isPresented: Binding(
            get: { owner.problem != nil }, set: { if !$0 { owner.problem = nil } }
        )) {
            Button(PinkhaMigrationText.text("Close"), role: .cancel) { owner.problem = nil }
        } message: { Text(owner.problem ?? "") }
        .onAppear { registration = owner.registerWindow(scene, phase: scenePhase) }
        .task(id: registration) { [registration] in
            if let registration { await owner.restore(registration) }
        }
        .task { await owner.observeHeartAccount() }
        .task { await owner.observeHeartSpace() }
        .onDisappear {
            guard let departing = registration else { return }
            registration = nil
            Task { await owner.releaseWindow(departing) }
        }
        .onChange(of: scenePhase) { _, phase in
            guard let registration else { return }
            owner.updatePhase(phase, for: registration)
            if phase == .background { Task { await owner.suspendMigration(for: registration) } }
        }
        .onOpenURL { url in
            // An Any return is admitted only from its immutable local SDK request.
            // Other existing links keep the original Heart routing.
            let target: PinkhaAppEngine = PinkhaEmbeddedAnyMiniAppsReturnRouter.shared.receive(url) ? .any : .heart
            owner.selectForOpenURL(target, for: scene, registration: registration)
        }
        // Both engines show the source inspector with the same original components.
        .environment(\.pinkhaTorahInspectorTheme, .anytype)
    }

    @ViewBuilder
    private var migrationBar: some View {
        if owner.sourceWindow == scene,
           owner.selectingMigrationDestination || owner.migrationRunning || owner.sourceClosing {
            migrationBarRow {
                if owner.migrationRunning || owner.sourceClosing {
                    CircleLoadingView().frame(width: 24, height: 24)
                }
                AnytypeText(owner.sourceClosing
                     ? PinkhaMigrationText.text("Closing source…")
                     : owner.migrationRunning
                     ? PinkhaMigrationText.text("Importing…")
                     : PinkhaMigrationText.text("Destination Space"), style: .caption1Regular)
                    .foregroundStyle(Color.Text.primary)
                Spacer()
                if !owner.migrationRunning && !owner.sourceClosing {
                    StandardButton(PinkhaMigrationText.text("Use this Space"), style: .primaryXSmall) {
                        Task { await owner.reviewMigrationDestination(for: scene) }
                    }
                    .accessibilityIdentifier("pinkha.engine.migration.use-destination")
                }
                StandardButton(PinkhaMigrationText.text("Cancel"), style: .secondaryXSmall) {
                    Task { await owner.cancelMigration() }
                }
                .disabled(owner.sourceClosing)
                .accessibilityIdentifier("pinkha.engine.migration.cancel")
            }
        } else if owner.anyWindow == scene, let notice = owner.migrationNotice {
            migrationBarRow {
                AnytypeText(notice, style: .caption1Regular)
                    .foregroundStyle(Color.Text.primary)
                Spacer()
                StandardButton(PinkhaMigrationText.text("Imported documents"), style: .primaryXSmall) {
                    Task { await owner.showSavedImports(for: scene) }
                }
                StandardButton(PinkhaMigrationText.text("Close"), style: .secondaryXSmall) {
                    owner.dismissMigrationNotice()
                }
            }
        }
    }

    private func migrationBarRow<Content: View>(@ViewBuilder content: () -> Content) -> some View {
        HStack(spacing: 8, content: content)
            .padding(.horizontal, 16)
            .padding(.vertical, 8)
            .frame(minHeight: 44)
            .background(Color.Background.primary)
            .newDivider()
    }

    private var sourceReviewSheet: some View {
        VStack(spacing: 0) {
            PinkhaSheetHeader(
                title: PinkhaMigrationText.text("Review Heart source"),
                closeTitle: owner.sourceCapturing
                    ? PinkhaMigrationText.text("Cancel") : PinkhaMigrationText.text("Close"),
                closeIdentifier: "pinkha.engine.migration.close-review",
                isCloseDisabled: owner.sourceClosing
            ) {
                Task { await owner.dismissSourceReview() }
            }
            if let review = owner.sourceReview {
                PinkhaEmbeddedHeartSourceReviewView(review: review, spaceName: owner.sourceSpaceName)
            } else {
                VStack(spacing: 12) {
                    if owner.sourceCapturing || owner.sourceClosing {
                        CircleLoadingView().frame(width: 32, height: 32)
                    }
                    AnytypeText(owner.sourceSpaceName, style: .uxTitle2Medium)
                        .foregroundStyle(Color.Text.primary)
                    AnytypeText(owner.sourceProblem ?? PinkhaMigrationText.text("Reading source…"),
                                style: .uxCalloutRegular)
                        .foregroundStyle(Color.Text.secondary)
                }
                .multilineTextAlignment(.center)
                .padding(.horizontal, 20)
                .frame(maxWidth: .infinity, maxHeight: .infinity)
            }
            StandardButton(PinkhaMigrationText.text("Choose destination"), style: .primaryLarge) {
                Task { await owner.chooseMigrationDestination(for: scene) }
            }
            .disabled(owner.sourceReview == nil || owner.sourceCapturing || owner.sourceClosing)
            .accessibilityIdentifier("pinkha.engine.migration.choose-destination")
            .padding(.horizontal, 20)
            .padding(.vertical, 10)
        }
        .background(Color.Background.primary)
    }

    private var migrationConfirmation: some View {
        VStack(spacing: 0) {
            PinkhaSheetHeader(title: PinkhaMigrationText.text("Confirm import"),
                              closeTitle: PinkhaMigrationText.text("Cancel"),
                              closeIdentifier: "pinkha.engine.migration.confirm-cancel",
                              isCloseDisabled: owner.sourceClosing) {
                Task { await owner.cancelMigration() }
            }
            ScrollView {
                VStack(alignment: .leading, spacing: 0) {
                    SectionHeaderView(title: PinkhaMigrationText.text("Source"), increasedTopPadding: false)
                    migrationEndpoint(engine: "Heart", space: owner.sourceSpaceName,
                                      accountID: owner.sourceAccountID, spaceID: owner.sourceSpaceID)
                    if let destination = owner.migrationDestination {
                        SectionHeaderView(title: PinkhaMigrationText.text("Destination"))
                        migrationEndpoint(engine: "Any", space: destination.displayName,
                                          accountID: destination.accountID, spaceID: destination.spaceID)
                    }
                    PinkhaSheetMessage(text: PinkhaMigrationText.text("The original Heart source is retained. Import creates data in the displayed destination. Cancellation keeps saved progress for review."))
                        .padding(.top, 8)
                }
                .padding(.horizontal, 20)
            }
            .scrollIndicators(.never)
            VStack(spacing: 8) {
                StandardButton(PinkhaMigrationText.text("Import into this Space"), style: .primaryLarge) {
                    Task { await owner.confirmMigration(for: scene) }
                }
                .accessibilityIdentifier("pinkha.engine.migration.confirm")
                StandardButton(PinkhaMigrationText.text("Choose another Space"), style: .secondaryLarge) {
                    owner.chooseAnotherMigrationDestination()
                }
            }
            .disabled(owner.migrationRunning || owner.sourceClosing)
            .padding(.horizontal, 20)
            .padding(.vertical, 10)
        }
        .background(Color.Background.primary)
        .interactiveDismissDisabled(true)
    }

    // The exact identities stay visible: this screen authorizes a write into the destination.
    @ViewBuilder
    private func migrationEndpoint(engine: String, space: String, accountID: String, spaceID: String) -> some View {
        PinkhaSheetInfoRow(title: PinkhaMigrationText.text("Engine"), value: engine)
        if !space.isEmpty {
            PinkhaSheetInfoRow(title: PinkhaMigrationText.text("Space"), value: space)
        }
        PinkhaSheetInfoRow(title: PinkhaMigrationText.text("Account ID"), value: accountID)
        PinkhaSheetInfoRow(title: PinkhaMigrationText.text("Space ID"), value: spaceID)
    }

    private var claimWindowButton: some View {
        StandardButton(PinkhaMigrationText.text("Open in this window"), style: .secondarySmall) {
            Task { await owner.select(.any, for: scene) }
        }
        .accessibilityIdentifier("pinkha.engine.claim-window")
    }

    private var engineContent: some View {
        ZStack {
            // Keeping this subtree mounted preserves the original app's coordinator,
            // navigation, editor drafts and live native account while it is hidden.
            heart
                .environment(\.pinkhaEngineSettingsContext, settingsContext)
                .opacity(owner.engine == .heart ? 1 : 0)
                .allowsHitTesting(owner.engine == .heart && !owner.switching)
                .accessibilityHidden(owner.engine != .heart)
            if owner.engine == .any {
                if owner.requiresAnyRecovery {
                    claimWindowButton
                } else if owner.anyWindow == scene, let presentation = owner.anyPresentation {
                    if let registration {
                        PinkhaEmbeddedAnyRootView(session: presentation, ownsPresentation: { [registration, owner, presentation] in
                            owner.ownsAnyPresentation(registration, presentation)
                        }, isForeground: { [registration, owner, presentation] in
                            owner.isAnyPresentationActive(registration, presentation)
                        }, recordPhase: { [registration, owner] phase in
                            owner.updatePhase(phase, for: registration)
                        }, onSettingsDismissed: {
                            anySettingsDidDismiss(registration, presentation: presentation)
                        }) {
                            PinkhaEmbeddedEngineSettingsView(context: settingsContext) { request in
                                guard owner.isAnyPresentationActive(registration, presentation),
                                      pendingAnySettingsRequest?.0 != registration, request.origin == .any else { return }
                                pendingAnySettingsRequest = (registration, request)
                            }
                        }
                        .id(registration.token)
                        .environment(\.anyNativeImportedPropertiesResolver, owner.importedPropertiesResolver(for: scene))
                    }
                } else {
                    EmptyStateView(title: PinkhaMigrationText.text("This Space is open in another window"),
                                   style: .plain) { claimWindowButton }
                }
            }
        }
    }

}
#endif
