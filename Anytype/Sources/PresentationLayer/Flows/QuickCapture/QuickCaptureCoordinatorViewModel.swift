import Foundation
import Factory
import Services
import SwiftUI
import DeepLinks
import AnytypeCore

struct QuickCaptureCreatedBanner: Equatable, Sendable {
    let objectId: String
    let spaceId: String
    let spaceName: String
    let typeName: String
}

// A dialog action belongs to the draft that was reviewed, even if SwiftUI keeps
// its action closure after the coordinator has opened a different draft.
struct QuickCaptureSpaceSwitchConfirmation {
    let target: SpaceView
    fileprivate let id: UUID
    fileprivate let sourceObjectId: String
    fileprivate let sourceSpaceId: String
    fileprivate let sourceDocument: ObjectIdentifier
    fileprivate let generation: Int
}

struct QuickCaptureClearDraftConfirmation {
    fileprivate let id: UUID
    fileprivate let sourceObjectId: String
    fileprivate let sourceSpaceId: String
    fileprivate let sourceDocument: ObjectIdentifier
    fileprivate let generation: Int
}

private struct QuickCaptureSendSource {
    let objectId: String
    let spaceId: String
    let document: ObjectIdentifier
    let spaceName: String
    let typeName: String
    let analyticsType: AnalyticsObjectType
}

// This local observation identity conveys no document write authority. It is
// frozen when the View request key is created, before a queued task can run.
private struct QuickCaptureDraftSubscriptionSource: Sendable {
    let requestKey: UUID
    let objectId: String
    let spaceId: String
    let document: ObjectIdentifier
    let generation: Int
}

@MainActor
@Observable
final class QuickCaptureCoordinatorViewModel {

    // MARK: - DI

    @ObservationIgnored @Injected(\.quickCaptureService)
    private var quickCaptureService: any QuickCaptureServiceProtocol
    @ObservationIgnored @Injected(\.participantSpacesStorage)
    private var participantSpacesStorage: any ParticipantSpacesStorageProtocol
    @ObservationIgnored @Injected(\.spaceRecencyStorage)
    private var spaceRecencyStorage: any SpaceRecencyStorageProtocol
    @ObservationIgnored @Injected(\.appActionStorage)
    private var appActionStorage: AppActionStorage
    @ObservationIgnored @Injected(\.accountManager)
    private var accountManager: any AccountManagerProtocol
    @ObservationIgnored @Injected(\.quickCaptureTypeSuggestionService)
    private var typeSuggestionService: any QuickCaptureTypeSuggestionServiceProtocol
    @ObservationIgnored
    private let openDocumentProvider: any OpenedDocumentsProviderProtocol = Container.shared.openedDocumentProvider()

    // MARK: - State

    var spaceView: SpaceView?
    var editorData: EditorPageObject?
    var isNotEmpty = false
    var isProcessing = false
    var draftLoadFailed = false
    private(set) var hasPublished = false
    private(set) var draftSpaceIds = Set<String>()
    var showSpacePicker = false
    var showClearDraftConfirmation = false
    private(set) var pendingClearDraftConfirmation: QuickCaptureClearDraftConfirmation?
    var pendingSpaceSwitch: SpaceView?
    private(set) var pendingSpaceSwitchConfirmation: QuickCaptureSpaceSwitchConfirmation?
    var toastBarData: ToastBarData?
    var syncStatusData: SyncStatusData?
    private(set) var draftSubscriptionKey: UUID?
    var syncStatusSpaceId: StringIdentifiable?
    var undoRedoObjectId: StringIdentifiable?

    @ObservationIgnored
    var dismiss: DismissAction?
    @ObservationIgnored
    private let onCreated: (QuickCaptureCreatedBanner) -> Void
    @ObservationIgnored
    private let preferredSpaceID: String?
    @ObservationIgnored
    private var document: (any BaseDocumentProtocol)?
    @ObservationIgnored
    private var hasTypedThisSession = false
    @ObservationIgnored
    private let inputObserver = QuickCaptureInputObserver()
    @ObservationIgnored
    private var cleanupTasks = [String: Task<Void, Never>]()
    // Only the newest draft operation may write state - a slower predecessor must
    // never land on top of the draft the user is looking at now
    @ObservationIgnored
    private var draftGeneration = 0
    @ObservationIgnored
    private var hasDismissed = false
    @ObservationIgnored
    private var spaceDraftTasks = [UUID: Task<Void, Never>]()
    @ObservationIgnored
    private var spaceDraftOperationId: UUID?
    @ObservationIgnored
    private var spaceDraftOperationGeneration: Int?
    @ObservationIgnored
    private var spaceDraftOperationOwnsBusy = false
    @ObservationIgnored
    private var clearDraftTasks = [UUID: Task<Void, Never>]()
    @ObservationIgnored
    private var clearDraftOperationId: UUID?
    @ObservationIgnored
    private var clearDraftOperationGeneration: Int?
    @ObservationIgnored
    private var sendTasks = [UUID: Task<Void, Never>]()
    @ObservationIgnored
    private var sendOperationId: UUID?
    @ObservationIgnored
    private var sendOperationGeneration: Int?
    @ObservationIgnored
    private var draftSubscriptionSource: QuickCaptureDraftSubscriptionSource?
    @ObservationIgnored
    private var draftSubscriptionTasks = [UUID: Task<Void, Never>]()
    @ObservationIgnored
    private var draftSubscriptionOperationId: UUID?
    @ObservationIgnored
    private var draftDiscoveryTasks = [UUID: Task<Void, Never>]()
    @ObservationIgnored
    private var draftDiscoveryOperationId: UUID?

    @ObservationIgnored
    lazy var pageNavigation = PageNavigation(
        open: { [weak self] in
            self?.handleOpenObject(data: $0)
        },
        pushHome: { },
        pop: { },
        popToFirstInSpace: { },
        replace: { _ in },
        replaceHome: { _, _ in }
    )

    init(preferredSpaceID: String? = nil, onCreated: @escaping (QuickCaptureCreatedBanner) -> Void) {
        self.preferredSpaceID = preferredSpaceID
        self.onCreated = onCreated
    }

    var isInteractionLocked: Bool {
        hasDismissed || isProcessing || hasPublished || showClearDraftConfirmation || pendingSpaceSwitch != nil || editorData == nil
    }

    var hasDraftsInOtherSpaces: Bool {
        draftSpaceIds.contains { $0 != spaceView?.targetSpaceId }
    }

    // Picker order only. Spaces holding unsent text come first so the dot is never buried;
    // the opening space is still chosen from `sortedEditableSpaces`, because discovery must
    // never decide where the sheet opens.
    var pickerSpaces: [SpaceView] {
        let spaces = sortedEditableSpaces
        let withDrafts = spaces.filter { draftSpaceIds.contains($0.targetSpaceId) }
        return withDrafts + spaces.filter { !draftSpaceIds.contains($0.targetSpaceId) }
    }

    var sortedEditableSpaces: [SpaceView] {
        let recency = spaceRecencyStorage.lastInteractionDates()
        return participantSpacesStorage.activeParticipantSpaces
            .filter(\.canEdit)
            .map(\.spaceView)
            .enumerated()
            .sorted { lhs, rhs in
                // 1:1 chats are conversations, not capture targets - never auto-selected, always last
                if lhs.element.isOneToOne != rhs.element.isOneToOne {
                    return !lhs.element.isOneToOne
                }
                switch (recency[lhs.element.targetSpaceId], recency[rhs.element.targetSpaceId]) {
                case let (lhsDate?, rhsDate?):
                    return lhsDate > rhsDate
                case (_?, nil):
                    return true
                case (nil, _?):
                    return false
                case (nil, nil):
                    // Keep the storage order (pinned first, then join date)
                    return lhs.offset < rhs.offset
                }
            }
            .map(\.element)
    }

    // MARK: - Lifecycle

    func onAppear() async {
        guard !Task.isCancelled, !hasDismissed, !hasPublished, editorData.isNil, !isProcessing else { return }
        let operation = beginSpaceDraftOperation(ownsBusy: true)
        draftLoadFailed = false
        let task = Task {
            defer {
                finishSpaceDraftOperation(generation: operation.generation, operationId: operation.id)
            }
            guard isCurrentSpaceDraftOperation(generation: operation.generation, operationId: operation.id),
                  !Task.isCancelled else { return }
            typeSuggestionService.prewarm()
            let spaces = sortedEditableSpaces
            let targetSpace: SpaceView
            if let preferredSpaceID {
                guard let preferred = spaces.first(where: {
                    $0.targetSpaceId.utf8.elementsEqual(preferredSpaceID.utf8)
                }) else {
                    draftLoadFailed = true
                    toastBarData = ToastBarData(PinkhaAuthoringStrings.text(
                        "המרחב של המסמך אינו זמין ליצירה.", "The document’s Space is unavailable for capture."),
                        type: .failure)
                    return
                }
                targetSpace = preferred
            } else {
                guard let fallback = lastCaptureSpace(in: spaces) ?? spaces.first else {
                    dismiss?()
                    return
                }
                targetSpace = fallback
            }
            // Continue this admission; the public entry would supersede it.
            await continueOpeningDraft(
                spaceId: targetSpace.targetSpaceId,
                generation: operation.generation,
                operationId: operation.id
            )
        }
        spaceDraftTasks[operation.id] = task
        await withTaskCancellationHandler {
            await task.value
        } onCancel: {
            task.cancel()
        }
    }

    func discoverDrafts() async {
        guard !Task.isCancelled, !hasDismissed, !hasPublished else { return }
        retireDraftDiscovery()
        let operationId = UUID()
        draftDiscoveryOperationId = operationId
        let task = Task {
            await runDraftDiscovery(operationId: operationId)
        }
        draftDiscoveryTasks[operationId] = task
        // Cancel this caller's observer only. An obsolete View task must not
        // cancel a later sheet-wide discovery admitted by the same coordinator.
        await withTaskCancellationHandler {
            await task.value
        } onCancel: {
            task.cancel()
        }
    }

    private func runDraftDiscovery(operationId: UUID) async {
        defer {
            draftDiscoveryTasks.removeValue(forKey: operationId)
            if draftDiscoveryOperationId == operationId {
                draftDiscoveryOperationId = nil
            }
        }
        // This observer belongs to the sheet, not a particular draft generation.
        // Opening, clearing or moving a draft must not restart its search.
        while isCurrentDraftDiscovery(operationId) {
            do {
                let discovery = try await quickCaptureService.discoverDrafts()
                guard isCurrentDraftDiscovery(operationId) else { return }
                if discovery.isComplete {
                    draftSpaceIds = discovery.spaceIdsWithContent
                } else {
                    draftSpaceIds.formUnion(discovery.spaceIdsWithContent)
                }
                updateCurrentDraftIndicator()
            } catch is CancellationError {
                return
            } catch {
                // Existing indicators survive unavailable stores; absence isn't evidence.
            }
            guard isCurrentDraftDiscovery(operationId) else { return }
            do { try await Task.sleep(for: .seconds(3)) } catch { return }
        }
    }

    private func isCurrentDraftDiscovery(_ operationId: UUID) -> Bool {
        !Task.isCancelled && !hasDismissed && !hasPublished &&
            draftDiscoveryOperationId == operationId
    }

    private func retireDraftDiscovery() {
        draftDiscoveryOperationId = nil
        // Keep every unfinished handle until its actual completion. Dismissal
        // must also drain searches that were superseded by another caller.
        for task in draftDiscoveryTasks.values { task.cancel() }
    }

    // Preserve the original direct entry. The View passes its already captured
    // key through the overload, so an obsolete task cannot bind a newer source.
    func subscribeOnDraft() async {
        let requestKey = draftSubscriptionKey
        await subscribeOnDraft(requestKey: requestKey)
    }

    func subscribeOnDraft(requestKey: UUID?) async {
        guard !Task.isCancelled, let requestKey,
              let source = draftSubscriptionSource, source.requestKey == requestKey,
              matchesDraftSubscriptionSource(source), let document else { return }

        cancelDraftSubscriptionTasks()
        let operationId = UUID()
        draftSubscriptionOperationId = operationId
        let task = Task {
            await observeDraft(document: document, source: source, operationId: operationId)
        }
        draftSubscriptionTasks[operationId] = task
        // Capture this pair, never a mutable "current" handle. Cancelling an
        // older View task cannot cancel the replacement's observation.
        await withTaskCancellationHandler {
            await task.value
        } onCancel: {
            task.cancel()
        }
    }

    private func observeDraft(
        document: any BaseDocumentProtocol,
        source: QuickCaptureDraftSubscriptionSource,
        operationId: UUID
    ) async {
        defer {
            draftSubscriptionTasks.removeValue(forKey: operationId)
            if draftSubscriptionOperationId == operationId {
                draftSubscriptionOperationId = nil
            }
        }
        guard isCurrentDraftSubscription(source, operationId: operationId) else { return }
        await withTaskGroup(of: Void.self) { group in
            group.addTask {
                await self.subscribeOnContent(document: document, source: source, operationId: operationId)
            }
            group.addTask {
                await self.subscribeOnSyncStatus(document: document, source: source, operationId: operationId)
            }
            // A finished or rejected stream must not leave its sibling waiting.
            // Structured completion still waits for both original consumers.
            _ = await group.next()
            group.cancelAll()
            await group.waitForAll()
        }
    }

    func onDismiss() async {
        // Preserve the original cleanup decision before draining an owned
        // operation. Its completion must not turn a busy dismissal into cleanup.
        let canCleanUp = !hasDismissed && !hasPublished && !isProcessing && !hasTypedThisSession
        hasDismissed = true
        retireDraftDiscovery()
        _ = beginDraftOperation()
        inputObserver.stopObserving()
        if canCleanUp, let document {
            scheduleEmptyDraftCleanup(document: document)
        }
        let spaceTasks = Array(spaceDraftTasks.values)
        let clearingTasks = Array(clearDraftTasks.values)
        let sendingTasks = Array(sendTasks.values)
        let observingTasks = Array(draftSubscriptionTasks.values)
        let discoveringTasks = Array(draftDiscoveryTasks.values)
        for task in spaceTasks { task.cancel() }
        for task in clearingTasks { task.cancel() }
        for task in sendingTasks { task.cancel() }
        for task in observingTasks { task.cancel() }
        for task in spaceTasks { await task.value }
        for task in clearingTasks { await task.value }
        for task in sendingTasks { await task.value }
        for task in observingTasks { await task.value }
        for task in discoveringTasks { await task.value }
        for task in cleanupTasks.values { await task.value }
    }

    func onTapSyncStatus() {
        guard let spaceId = spaceView?.targetSpaceId else { return }
        syncStatusSpaceId = spaceId.identifiable
    }

    // MARK: - Actions

    func onTextEditingBegan(_ notification: Foundation.Notification) {
        guard !hasTypedThisSession, let textView = currentEditorTextView(notification) else { return }
        inputObserver.observe(textView) { [weak self] in
            self?.onUserInput()
        }
    }

    func onTextChanged(_ notification: Foundation.Notification) {
        guard !hasTypedThisSession, currentEditorTextView(notification) != nil else { return }
        onUserInput()
        inputObserver.stopObserving()
    }

    func onUserInput() {
        hasTypedThisSession = true
    }

    private func currentEditorTextView(_ notification: Foundation.Notification) -> UITextView? {
        guard let editorData, let textView = notification.object as? UITextView,
              textView.isFirstResponder else { return nil }
        var responder: UIResponder? = textView
        while let current = responder {
            if let editor = current as? EditorPageController {
                guard editor.viewModel?.document.objectId == editorData.objectId,
                      editor.viewModel?.document.spaceId == editorData.spaceId else { return nil }
                return textView
            }
            responder = current.next
        }
        return nil
    }

    func onTapSend() {
        guard !Task.isCancelled, !isInteractionLocked, isNotEmpty,
              let spaceView, let document, let editorData,
              document.objectId.utf8.elementsEqual(editorData.objectId.utf8),
              document.spaceId.utf8.elementsEqual(editorData.spaceId.utf8),
              document.spaceId.utf8.elementsEqual(spaceView.targetSpaceId.utf8) else { return }

        let source = QuickCaptureSendSource(
            objectId: document.objectId,
            spaceId: document.spaceId,
            document: ObjectIdentifier(document),
            spaceName: spaceView.title,
            typeName: document.details?.objectType.displayName ?? Loc.PasteMenu.object,
            analyticsType: document.details?.analyticsType ?? .custom
        )
        // The original Void entry still admits one action synchronously. Retire
        // retained dialog reviews before scheduling its owned service consumer.
        let generation = beginDraftOperation()
        let operationId = UUID()
        sendOperationId = operationId
        sendOperationGeneration = generation
        isProcessing = true
        finishEditing()
        let task = Task {
            await sendDraft(source, generation: generation, operationId: operationId)
        }
        sendTasks[operationId] = task
    }

    private func matchesSendSource(_ source: QuickCaptureSendSource) -> Bool {
        guard let document, let editorData, let spaceView else { return false }
        return ObjectIdentifier(document) == source.document &&
            document.objectId.utf8.elementsEqual(source.objectId.utf8) &&
            document.spaceId.utf8.elementsEqual(source.spaceId.utf8) &&
            editorData.objectId.utf8.elementsEqual(source.objectId.utf8) &&
            editorData.spaceId.utf8.elementsEqual(source.spaceId.utf8) &&
            spaceView.targetSpaceId.utf8.elementsEqual(source.spaceId.utf8)
    }

    private func sendDraft(
        _ source: QuickCaptureSendSource,
        generation: Int,
        operationId: UUID
    ) async {
        defer {
            // A retired RPC still owns its handle until it actually completes,
            // but it no longer owns the current editor's shared busy state.
            let ownsBusyState = sendOperationId == operationId &&
                sendOperationGeneration == generation && draftGeneration == generation
            sendTasks.removeValue(forKey: operationId)
            if sendOperationId == operationId {
                sendOperationId = nil
                sendOperationGeneration = nil
            }
            // Successful publication keeps the original busy/dismiss behavior.
            if ownsBusyState && !hasPublished { isProcessing = false }
        }
        func isCurrentSource() -> Bool {
            sendOperationId == operationId && isCurrentDraftOperation(generation) &&
                !hasPublished && matchesSendSource(source)
        }

        do {
            guard isCurrentSource(), !Task.isCancelled else { return }
            try await quickCaptureService.commitDraft(objectId: source.objectId, spaceId: source.spaceId)
        } catch {
            guard isCurrentSource(), !Task.isCancelled, !(error is CancellationError) else { return }
            // No positive original publication ACK reached this consumer.
            toastBarData = ToastBarData(error.localizedDescription, type: .failure)
            return
        }

        // Original commit ACK and pointer retirement survive late cancellation.
        // Only the still-current source may publish its banner or close a sheet.
        guard isCurrentSource() else { return }
        hasPublished = true
        retireDraftSubscriptions()
        retireDraftDiscovery()
        spaceRecencyStorage.markInteraction(spaceId: source.spaceId)
        AnytypeAnalytics.instance().logCreateObject(
            objectType: source.analyticsType,
            spaceId: source.spaceId,
            route: .quickCapture
        )
        UINotificationFeedbackGenerator().notificationOccurred(.success)
        onCreated(QuickCaptureCreatedBanner(
            objectId: source.objectId,
            spaceId: source.spaceId,
            spaceName: source.spaceName,
            typeName: source.typeName
        ))
        dismiss?()
    }

    func onTapClearDraft() {
        guard !isInteractionLocked, let confirmation = makeClearDraftConfirmation() else { return }
        // A new explicit review supersedes a previously hidden space dialog.
        onCancelSpaceSwitch()
        pendingClearDraftConfirmation = confirmation
        showClearDraftConfirmation = true
    }

    // Preserve the original direct entry point. A presented review keeps its
    // earlier source; callers without a dialog capture the source at entry.
    func onConfirmClearDraft() {
        let requiresPendingConfirmation = pendingClearDraftConfirmation != nil
        guard let confirmation = pendingClearDraftConfirmation ?? makeClearDraftConfirmation() else { return }
        _ = admitClearDraft(confirmation, requiresPendingConfirmation: requiresPendingConfirmation)
    }

    @discardableResult
    func onConfirmClearDraft(_ confirmation: QuickCaptureClearDraftConfirmation) -> Task<Void, Never>? {
        admitClearDraft(confirmation, requiresPendingConfirmation: true)
    }

    func onClearDraftPresentationDismissed() {
        // The original SwiftUI dialog also closes this binding for a selected
        // action. Explicit Cancel, a new draft or dismissal retires the review.
        showClearDraftConfirmation = false
    }

    func onCancelClearDraft(_ confirmation: QuickCaptureClearDraftConfirmation) {
        guard pendingClearDraftConfirmation?.id == confirmation.id else { return }
        onCancelClearDraft()
    }

    private func onCancelClearDraft() {
        showClearDraftConfirmation = false
        pendingClearDraftConfirmation = nil
    }

    private func makeClearDraftConfirmation() -> QuickCaptureClearDraftConfirmation? {
        guard !hasDismissed, let document, let editorData, let spaceView,
              document.objectId.utf8.elementsEqual(editorData.objectId.utf8),
              document.spaceId.utf8.elementsEqual(editorData.spaceId.utf8),
              document.spaceId.utf8.elementsEqual(spaceView.targetSpaceId.utf8) else { return nil }
        return QuickCaptureClearDraftConfirmation(
            id: UUID(),
            sourceObjectId: document.objectId,
            sourceSpaceId: document.spaceId,
            sourceDocument: ObjectIdentifier(document),
            generation: draftGeneration
        )
    }

    private func matchesClearDraftSource(_ confirmation: QuickCaptureClearDraftConfirmation) -> Bool {
        guard let document, let editorData, let spaceView else { return false }
        return ObjectIdentifier(document) == confirmation.sourceDocument &&
            document.objectId.utf8.elementsEqual(confirmation.sourceObjectId.utf8) &&
            document.spaceId.utf8.elementsEqual(confirmation.sourceSpaceId.utf8) &&
            editorData.objectId.utf8.elementsEqual(confirmation.sourceObjectId.utf8) &&
            editorData.spaceId.utf8.elementsEqual(confirmation.sourceSpaceId.utf8) &&
            spaceView.targetSpaceId.utf8.elementsEqual(confirmation.sourceSpaceId.utf8)
    }

    private func admitClearDraft(
        _ confirmation: QuickCaptureClearDraftConfirmation,
        requiresPendingConfirmation: Bool
    ) -> Task<Void, Never>? {
        guard !Task.isCancelled, !isProcessing, !hasPublished, pendingSpaceSwitch == nil,
              isCurrentDraftOperation(confirmation.generation), matchesClearDraftSource(confirmation),
              !requiresPendingConfirmation || pendingClearDraftConfirmation?.id == confirmation.id else { return nil }

        // Admission consumes the reviewed source before scheduling any work.
        let generation = beginDraftOperation()
        let operationId = UUID()
        clearDraftOperationId = operationId
        clearDraftOperationGeneration = generation
        isProcessing = true
        finishEditing()
        let task = Task {
            await clearReviewedDraft(confirmation, generation: generation, operationId: operationId)
        }
        clearDraftTasks[operationId] = task
        return task
    }

    private func clearReviewedDraft(
        _ confirmation: QuickCaptureClearDraftConfirmation,
        generation: Int,
        operationId: UUID
    ) async {
        defer {
            // The clear may have reopened a fresh document in this generation.
            // Its busy lease belongs to the operation, not the deleted document.
            let ownsBusyState = clearDraftOperationId == operationId &&
                clearDraftOperationGeneration == generation && draftGeneration == generation
            clearDraftTasks.removeValue(forKey: operationId)
            if clearDraftOperationId == operationId {
                clearDraftOperationId = nil
                clearDraftOperationGeneration = nil
            }
            // A retired clear cannot unlock a newer action or a published sheet.
            if ownsBusyState && !hasPublished { isProcessing = false }
        }
        func isCurrentOperation() -> Bool {
            clearDraftOperationId == operationId && isCurrentDraftOperation(generation) && !hasPublished
        }

        do {
            guard isCurrentOperation(), matchesClearDraftSource(confirmation), !Task.isCancelled else { return }
            try await quickCaptureService.clearDraft(
                objectId: confirmation.sourceObjectId,
                spaceId: confirmation.sourceSpaceId
            )
        } catch {
            guard isCurrentOperation(), matchesClearDraftSource(confirmation),
                  !Task.isCancelled, !(error is CancellationError) else { return }
            // No successful deletion was acknowledged to this consumer.
            toastBarData = ToastBarData(Loc.QuickCapture.clearDraftFailed, type: .failure)
            return
        }

        // A positive original ACK is not undone by late task cancellation.
        // Retired owners publish nothing; a current owner stops displaying the
        // deleted draft before attempting a separately fallible fresh lookup.
        guard isCurrentOperation(), matchesClearDraftSource(confirmation) else { return }
        resetDraftState()
        draftLoadFailed = false

        do {
            guard !Task.isCancelled else {
                draftLoadFailed = true
                return
            }
            await cleanupTasks[confirmation.sourceSpaceId]?.value
            guard isCurrentOperation() else { return }
            guard !Task.isCancelled else {
                draftLoadFailed = true
                return
            }
            // Keep this admitted generation while reopening. Calling the public
            // openDraft entry would retire/cancel this same owned operation.
            let details = try await quickCaptureService.obtainDraft(spaceId: confirmation.sourceSpaceId)
            guard isCurrentOperation() else { return }
            guard !Task.isCancelled else {
                draftLoadFailed = true
                return
            }
            setupDraft(details: details, spaceId: confirmation.sourceSpaceId)
            draftLoadFailed = false
        } catch {
            guard isCurrentOperation() else { return }
            // The clear already succeeded. The original retry placeholder only
            // retries opening a draft; it must never dispatch clear again.
            draftLoadFailed = true
            if !Task.isCancelled, !(error is CancellationError) {
                toastBarData = ToastBarData(error.localizedDescription, type: .failure)
            }
        }
    }

    func onTapSpaceChip() {
        guard !isInteractionLocked else { return }
        showSpacePicker = true
    }

    func onSelectSpace(_ selected: SpaceView) {
        guard !Task.isCancelled, !isInteractionLocked else { return }
        showSpacePicker = false
        guard let currentSpaceId = spaceView?.targetSpaceId, selected.targetSpaceId != currentSpaceId,
              let source = makeSpaceSwitchConfirmation(selected),
              source.sourceSpaceId.utf8.elementsEqual(currentSpaceId.utf8) else { return }
        let operation = beginSpaceDraftOperation(ownsBusy: true)
        finishEditing()
        let task = Task {
            defer {
                finishSpaceDraftOperation(generation: operation.generation, operationId: operation.id)
            }
            @MainActor func isCurrentSource() -> Bool {
                isCurrentSpaceDraftOperation(generation: operation.generation, operationId: operation.id) &&
                    matchesSource(source)
            }
            guard isCurrentSource(), !Task.isCancelled else { return }
            do {
                if QuickCaptureSpaceSwitch.action(hasContent: isNotEmpty, hasLocalEdits: hasTypedThisSession, targetHasContent: false) == .openTarget {
                    await continueOpeningDraft(
                        spaceId: selected.targetSpaceId,
                        generation: operation.generation,
                        operationId: operation.id
                    )
                    return
                }
                let targetHoldsDraft = try await quickCaptureService.hasDraftWithContent(spaceId: selected.targetSpaceId)
                guard isCurrentSource(), !Task.isCancelled else { return }
                // Keep the original live content/local-edit decision after the
                // query. The frozen witness identifies the source, not its text.
                switch QuickCaptureSpaceSwitch.action(hasContent: isNotEmpty, hasLocalEdits: hasTypedThisSession, targetHasContent: targetHoldsDraft) {
                case .openTarget:
                    await continueOpeningDraft(
                        spaceId: selected.targetSpaceId,
                        generation: operation.generation,
                        operationId: operation.id
                    )
                case .move:
                    await moveDraft(
                        to: selected, source: source,
                        generation: operation.generation, operationId: operation.id
                    )
                case .confirm:
                    presentSpaceSwitch(selected, generation: operation.generation)
                }
            } catch {
                guard isCurrentSource(), !Task.isCancelled else { return }
                toastBarData = ToastBarData(Loc.QuickCapture.operationFailed, type: .failure)
            }
        }
        spaceDraftTasks[operation.id] = task
    }

    // Keep the original direct-call API. Its source is captured at entry; the UI
    // uses the reviewed confirmation overloads below to capture it even earlier.
    func onKeepBothDrafts(_ selected: SpaceView) async {
        await resolveSpaceConflict(selected: selected, discardCurrent: false)
    }

    func onDiscardCurrentDraft(_ selected: SpaceView) async {
        await resolveSpaceConflict(selected: selected, discardCurrent: true)
    }

    @discardableResult
    func onKeepBothDrafts(_ confirmation: QuickCaptureSpaceSwitchConfirmation) -> Task<Void, Never>? {
        admitSpaceConflict(confirmation, discardCurrent: false, requiresPendingConfirmation: true)
    }

    @discardableResult
    func onDiscardCurrentDraft(_ confirmation: QuickCaptureSpaceSwitchConfirmation) -> Task<Void, Never>? {
        admitSpaceConflict(confirmation, discardCurrent: true, requiresPendingConfirmation: true)
    }

    private func resolveSpaceConflict(selected: SpaceView, discardCurrent: Bool) async {
        guard let confirmation = makeSpaceSwitchConfirmation(selected),
              let task = admitSpaceConflict(confirmation, discardCurrent: discardCurrent, requiresPendingConfirmation: false) else { return }
        await withTaskCancellationHandler {
            await task.value
        } onCancel: {
            task.cancel()
        }
    }

    private func admitSpaceConflict(
        _ confirmation: QuickCaptureSpaceSwitchConfirmation,
        discardCurrent: Bool,
        requiresPendingConfirmation: Bool
    ) -> Task<Void, Never>? {
        guard !Task.isCancelled, !isProcessing, !hasPublished,
              isCurrentDraftOperation(confirmation.generation),
              matchesSource(confirmation),
              !confirmation.target.targetSpaceId.utf8.elementsEqual(confirmation.sourceSpaceId.utf8),
              !requiresPendingConfirmation || pendingSpaceSwitchConfirmation?.id == confirmation.id else { return nil }

        // Claim and consume the review synchronously, before creating a task.
        // A second tap or retained action cannot enter the service a second time.
        let operation = beginSpaceDraftOperation(ownsBusy: true)
        finishEditing()
        let task = Task {
            await resolveSpaceConflict(
                confirmation,
                discardCurrent: discardCurrent,
                generation: operation.generation,
                operationId: operation.id
            )
        }
        spaceDraftTasks[operation.id] = task
        return task
    }

    private func resolveSpaceConflict(
        _ confirmation: QuickCaptureSpaceSwitchConfirmation,
        discardCurrent: Bool,
        generation: Int,
        operationId: UUID
    ) async {
        defer {
            finishSpaceDraftOperation(generation: generation, operationId: operationId)
        }
        func isCurrentSource() -> Bool {
            isCurrentSpaceDraftOperation(generation: generation, operationId: operationId) &&
                matchesSource(confirmation)
        }
        do {
            guard isCurrentSource(), !Task.isCancelled else { return }
            // Resolve the destination before giving up anything in the reviewed
            // source. Recheck after each suspension, before service admission.
            await cleanupTasks[confirmation.target.targetSpaceId]?.value
            guard isCurrentSource(), !Task.isCancelled else { return }
            let target = try await quickCaptureService.obtainDraft(spaceId: confirmation.target.targetSpaceId)
            guard isCurrentSource(), !Task.isCancelled else { return }
            if discardCurrent {
                try await quickCaptureService.clearDraft(
                    objectId: confirmation.sourceObjectId,
                    spaceId: confirmation.sourceSpaceId
                )
                // A positive original deletion ACK remains true if cancellation
                // arrived during that RPC. Do not leave a current editor on the
                // deleted source; a dismissed/replaced coordinator still retires.
                guard isCurrentSource() else { return }
            }
            setupDraft(details: target, spaceId: confirmation.target.targetSpaceId)
        } catch {
            guard isCurrentSource(), !Task.isCancelled, !(error is CancellationError) else { return }
            toastBarData = ToastBarData(Loc.QuickCapture.operationFailed, type: .failure)
        }
    }

    func onSpaceSwitchPresentationDismissed() {
        // SwiftUI also sets this binding to false when an action is selected.
        // Keep its immutable review until the synchronous action or explicit
        // cancel handles it; a new draft operation/dismissal retires it as well.
        pendingSpaceSwitch = nil
    }

    func onCancelSpaceSwitch(_ confirmation: QuickCaptureSpaceSwitchConfirmation) {
        guard pendingSpaceSwitchConfirmation?.id == confirmation.id else { return }
        onCancelSpaceSwitch()
    }

    func onCancelSpaceSwitch() {
        pendingSpaceSwitch = nil
        pendingSpaceSwitchConfirmation = nil
    }

    private func presentSpaceSwitch(_ selected: SpaceView, generation: Int) {
        guard isCurrentDraftOperation(generation),
              let confirmation = makeSpaceSwitchConfirmation(selected) else { return }
        pendingSpaceSwitchConfirmation = confirmation
        pendingSpaceSwitch = selected
    }

    private func makeSpaceSwitchConfirmation(_ selected: SpaceView) -> QuickCaptureSpaceSwitchConfirmation? {
        guard !hasDismissed, let document else { return nil }
        return QuickCaptureSpaceSwitchConfirmation(
            target: selected,
            id: UUID(),
            sourceObjectId: document.objectId,
            sourceSpaceId: document.spaceId,
            sourceDocument: ObjectIdentifier(document),
            generation: draftGeneration
        )
    }

    private func matchesSource(_ confirmation: QuickCaptureSpaceSwitchConfirmation) -> Bool {
        guard let document else { return false }
        return ObjectIdentifier(document) == confirmation.sourceDocument &&
            document.objectId.utf8.elementsEqual(confirmation.sourceObjectId.utf8) &&
            document.spaceId.utf8.elementsEqual(confirmation.sourceSpaceId.utf8)
    }

    // MARK: - Private

    // Capture reopens where capture left off, even in a 1:1 channel: the rule against
    // 1:1 is about never picking one for the user, not about forgetting one they picked
    private func lastCaptureSpace(in spaces: [SpaceView]) -> SpaceView? {
        guard let spaceId = quickCaptureService.lastCaptureSpaceId() else { return nil }
        return spaces.first { $0.targetSpaceId == spaceId }
    }

    private func moveDraft(
        to selected: SpaceView,
        source: QuickCaptureSpaceSwitchConfirmation,
        generation: Int,
        operationId: UUID
    ) async {
        func isCurrentSource() -> Bool {
            isCurrentSpaceDraftOperation(generation: generation, operationId: operationId) &&
                matchesSource(source)
        }
        guard isCurrentSource(), !Task.isCancelled else { return }
        do {
            await cleanupTasks[selected.targetSpaceId]?.value
            guard isCurrentSource(), !Task.isCancelled else { return }
            let details = try await quickCaptureService.moveDraft(
                objectId: source.sourceObjectId,
                from: source.sourceSpaceId,
                to: selected.targetSpaceId
            )
            // Preserve the current positive original ACK after late cancellation.
            // This consumer adds no native move/deletion authority.
            guard isCurrentSource() else { return }
            setupDraft(details: details, spaceId: selected.targetSpaceId)
        } catch QuickCaptureError.targetHasContent {
            guard isCurrentSource(), !Task.isCancelled else { return }
            presentSpaceSwitch(selected, generation: generation)
        } catch {
            guard isCurrentSource(), !Task.isCancelled else { return }
            // The source draft is untouched on failure - the user stays on their text
            toastBarData = ToastBarData(Loc.QuickCapture.moveFailed, type: .failure)
        }
    }

    // The document's own children list drops the contents of collapsed toggles, and
    // carries the title and featured properties that the new draft recreates itself
    private func copyableBlocks(document: any BaseDocumentProtocol) -> [BlockInformation] {
        guard let root = document.infoContainer.get(id: document.objectId) else { return [] }
        var result = [BlockInformation]()
        appendCopyableBlocks(of: root, container: document.infoContainer, into: &result)
        return result
    }

    private func appendCopyableBlocks(
        of info: BlockInformation,
        container: any InfoContainerProtocol,
        into result: inout [BlockInformation]
    ) {
        for child in container.children(of: info.id) {
            if child.kind == .block, !isObjectLevelBlock(child) {
                result.append(child)
            }
            switch child.content {
            case .tableRow, .tableColumn:
                // Table internals travel with the table block itself
                break
            default:
                appendCopyableBlocks(of: child, container: container, into: &result)
            }
        }
    }

    private func isObjectLevelBlock(_ info: BlockInformation) -> Bool {
        switch info.content {
        case .featuredRelations:
            return true
        case .text(let text):
            return text.contentType == .title || text.contentType == .description
        default:
            return false
        }
    }

    private func beginDraftOperation() -> Int {
        onCancelSpaceSwitch()
        onCancelClearDraft()
        retireSpaceDraftOperations()
        retireClearDraftOperations()
        retireSendOperations()
        draftGeneration += 1
        refreshDraftSubscriptions()
        return draftGeneration
    }

    private func beginSpaceDraftOperation(ownsBusy: Bool) -> (id: UUID, generation: Int) {
        // Only external entries supersede a generation. Internal open/move
        // continuations carry this admission instead of retiring themselves.
        let generation = beginDraftOperation()
        let operationId = UUID()
        spaceDraftOperationId = operationId
        spaceDraftOperationGeneration = generation
        spaceDraftOperationOwnsBusy = ownsBusy
        if ownsBusy { isProcessing = true }
        return (operationId, generation)
    }

    private func isCurrentSpaceDraftOperation(generation: Int, operationId: UUID) -> Bool {
        spaceDraftOperationId == operationId && spaceDraftOperationGeneration == generation &&
            isCurrentDraftOperation(generation) && !hasPublished
    }

    private func finishSpaceDraftOperation(generation: Int, operationId: UUID) {
        // Successful setup can change the document in the same generation.
        // This busy lease belongs to the admitted operation, not the old editor.
        let ownsBusyState = spaceDraftOperationId == operationId &&
            spaceDraftOperationGeneration == generation && draftGeneration == generation &&
            spaceDraftOperationOwnsBusy
        spaceDraftTasks.removeValue(forKey: operationId)
        if spaceDraftOperationId == operationId {
            spaceDraftOperationId = nil
            spaceDraftOperationGeneration = nil
            spaceDraftOperationOwnsBusy = false
        }
        if ownsBusyState && !hasPublished { isProcessing = false }
    }

    private func retireSpaceDraftOperations() {
        // Replacement becomes usable without waiting for an obsolete RPC.
        // Keep every unfinished handle until its actual completion for dismissal.
        if spaceDraftOperationId != nil, spaceDraftOperationGeneration == draftGeneration,
           spaceDraftOperationOwnsBusy, !hasPublished {
            isProcessing = false
        }
        spaceDraftOperationId = nil
        spaceDraftOperationGeneration = nil
        spaceDraftOperationOwnsBusy = false
        for task in spaceDraftTasks.values { task.cancel() }
    }

    private func retireClearDraftOperations() {
        // Replacing the draft must not stay busy while a cancelled original
        // clear/reopen RPC is still finishing. Retire only this clear's lease.
        if clearDraftOperationId != nil, clearDraftOperationGeneration == draftGeneration, !hasPublished {
            isProcessing = false
        }
        clearDraftOperationId = nil
        clearDraftOperationGeneration = nil
        // Actual completion removes each handle; dismissal still owns all of
        // them even when another clear has been admitted on a replacement.
        for task in clearDraftTasks.values { task.cancel() }
    }

    private func retireSendOperations() {
        // A public draft replacement must not stay busy until an old native RPC
        // cooperates with cancellation. Release only this Send's current lease
        // before the successor advances generation or claims its own busy flag.
        if sendOperationId != nil, sendOperationGeneration == draftGeneration, !hasPublished {
            isProcessing = false
        }
        sendOperationId = nil
        sendOperationGeneration = nil
        // Keep every unfinished handle, including previously retired sends.
        // Actual completion removes only its entry; dismissal drains them all.
        for task in sendTasks.values { task.cancel() }
    }

    private func isCurrentDraftOperation(_ generation: Int) -> Bool {
        !hasDismissed && draftGeneration == generation
    }

    private func refreshDraftSubscriptions() {
        retireDraftSubscriptions()
        // A pending or failed action can leave this original editor visible.
        // Busy state must not silence its live content and sync status.
        guard !hasDismissed, !hasPublished, let document, let editorData, let spaceView,
              document.objectId.utf8.elementsEqual(editorData.objectId.utf8),
              document.spaceId.utf8.elementsEqual(editorData.spaceId.utf8),
              document.spaceId.utf8.elementsEqual(spaceView.targetSpaceId.utf8) else { return }
        let key = UUID()
        draftSubscriptionSource = QuickCaptureDraftSubscriptionSource(
            requestKey: key,
            objectId: document.objectId,
            spaceId: document.spaceId,
            document: ObjectIdentifier(document),
            generation: draftGeneration
        )
        draftSubscriptionKey = key
    }

    private func retireDraftSubscriptions() {
        draftSubscriptionKey = nil
        draftSubscriptionSource = nil
        cancelDraftSubscriptionTasks()
    }

    private func cancelDraftSubscriptionTasks() {
        draftSubscriptionOperationId = nil
        // Keep retired handles until their actual pair completion. A replacement
        // must not lose the coordinator's ownership of an unfinished observer.
        for task in draftSubscriptionTasks.values { task.cancel() }
    }

    private func matchesDraftSubscriptionSource(_ source: QuickCaptureDraftSubscriptionSource) -> Bool {
        guard !hasDismissed, !hasPublished, draftGeneration == source.generation,
              draftSubscriptionKey == source.requestKey,
              let document, let editorData, let spaceView else { return false }
        return ObjectIdentifier(document) == source.document &&
            document.objectId.utf8.elementsEqual(source.objectId.utf8) &&
            document.spaceId.utf8.elementsEqual(source.spaceId.utf8) &&
            editorData.objectId.utf8.elementsEqual(source.objectId.utf8) &&
            editorData.spaceId.utf8.elementsEqual(source.spaceId.utf8) &&
            spaceView.targetSpaceId.utf8.elementsEqual(source.spaceId.utf8)
    }

    private func isCurrentDraftSubscription(
        _ source: QuickCaptureDraftSubscriptionSource,
        operationId: UUID
    ) -> Bool {
        !Task.isCancelled && draftSubscriptionOperationId == operationId &&
            matchesDraftSubscriptionSource(source)
    }

    // Emptiness comes from what is actually written, not from the editorDeleteEmpty
    // flag: that flag is one-way and any details write clears it
    private func subscribeOnContent(
        document: any BaseDocumentProtocol,
        source: QuickCaptureDraftSubscriptionSource,
        operationId: UUID
    ) async {
        guard isCurrentDraftSubscription(source, operationId: operationId) else { return }
        for await _ in document.syncPublisher.values {
            guard isCurrentDraftSubscription(source, operationId: operationId) else { return }
            isNotEmpty = hasContent(document: document)
            updateCurrentDraftIndicator()
        }
    }

    private func hasContent(document: any BaseDocumentProtocol) -> Bool {
        if document.details?.name.isNotEmpty == true || document.details?.description.isNotEmpty == true { return true }
        return copyableBlocks(document: document).contains { info in
            if case let .text(text) = info.content { return text.text.isNotEmpty }
            return true
        }
    }

    private func subscribeOnSyncStatus(
        document: any BaseDocumentProtocol,
        source: QuickCaptureDraftSubscriptionSource,
        operationId: UUID
    ) async {
        guard isCurrentDraftSubscription(source, operationId: operationId) else { return }
        for await _ in document.subscibeFor(update: [.syncStatus]).values {
            guard isCurrentDraftSubscription(source, operationId: operationId) else { return }
            guard let status = document.syncStatus else { continue }
            syncStatusData = SyncStatusData(
                status: status,
                networkId: accountManager.account.info.networkId,
                isHidden: false
            )
        }
    }

    func openDraft(spaceId: String) async {
        guard !hasDismissed, !hasPublished, !Task.isCancelled else { return }
        // External open remains nonbusy; it retires only the superseded
        // operation's busy lease rather than acquiring one of its own.
        let operation = beginSpaceDraftOperation(ownsBusy: false)
        let task = Task {
            defer {
                finishSpaceDraftOperation(generation: operation.generation, operationId: operation.id)
            }
            await continueOpeningDraft(
                spaceId: spaceId,
                generation: operation.generation,
                operationId: operation.id
            )
        }
        spaceDraftTasks[operation.id] = task
        // An old caller cancels its captured task, never a successor's handle.
        await withTaskCancellationHandler {
            await task.value
        } onCancel: {
            task.cancel()
        }
    }

    private func continueOpeningDraft(spaceId: String, generation: Int, operationId: UUID) async {
        guard isCurrentSpaceDraftOperation(generation: generation, operationId: operationId),
              !Task.isCancelled else { return }
        // Name the destination while it loads instead of showing an empty chip
        if editorData == nil { spaceView = findSpaceView(spaceId: spaceId) }
        do {
            await cleanupTasks[spaceId]?.value
            guard isCurrentSpaceDraftOperation(generation: generation, operationId: operationId),
                  !Task.isCancelled else { return }
            let details = try await quickCaptureService.obtainDraft(spaceId: spaceId)
            guard isCurrentSpaceDraftOperation(generation: generation, operationId: operationId),
                  !Task.isCancelled else { return }
            let previousDocument = document
            let canCleanUpPrevious = !hasTypedThisSession
            setupDraft(details: details, spaceId: spaceId)
            if canCleanUpPrevious, let previousDocument, previousDocument.objectId != details.id {
                scheduleEmptyDraftCleanup(document: previousDocument)
            }
        } catch {
            guard isCurrentSpaceDraftOperation(generation: generation, operationId: operationId),
                  !Task.isCancelled, !(error is CancellationError) else { return }
            toastBarData = ToastBarData(error.localizedDescription, type: .failure)
            draftLoadFailed = editorData == nil
        }
    }

    private func setupDraft(details: ObjectDetails, spaceId: String) {
        resetDraftState()
        spaceView = findSpaceView(spaceId: spaceId)
        document = openDocumentProvider.document(objectId: details.id, spaceId: spaceId)
        // First guess from the search details; the content subscription refines it
        // once the document is open
        isNotEmpty = details.name.isNotEmpty || details.snippet.isNotEmpty
        updateCurrentDraftIndicator()
        // EditorPageObject directly, without EditorCoordinatorView/SpaceLoadingContainerView:
        // activating the space here would make SpaceHubCoordinator navigate under the sheet
        editorData = EditorPageObject(
            objectId: details.id,
            spaceId: spaceId,
            // Clearance for the sheet's own glass bar rather than for a navigation bar
            // the editor never draws here
            usecase: .sheet,
            quickCapture: true,
            // Drafts carry no cover or icon, so without the hint the placeholder would
            // shimmer a full-height cover and collapse the moment the document opens
            headerHint: ObjectHeaderExpectedLayout(details: details)
        )
        refreshDraftSubscriptions()
    }

    private func scheduleEmptyDraftCleanup(document: any BaseDocumentProtocol) {
        cleanupTasks[document.spaceId] = Task {
            await deleteDraftIfEmpty(document: document)
        }
    }

    private func deleteDraftIfEmpty(document: any BaseDocumentProtocol) async {
        guard !hasContent(document: document) else { return }
        do {
            if try await quickCaptureService.deleteDraftIfEmpty(objectId: document.objectId, spaceId: document.spaceId) {
                draftSpaceIds.remove(document.spaceId)
            }
        } catch is CancellationError {
            return
        } catch {
            anytypeAssertionFailure("Unable to clean up an empty quick capture draft", info: ["error": error.localizedDescription])
        }
    }

    private func findSpaceView(spaceId: String) -> SpaceView? {
        participantSpacesStorage.activeParticipantSpaces
            .first { $0.spaceView.targetSpaceId == spaceId }?.spaceView
    }

    private func resetDraftState() {
        retireDraftSubscriptions()
        inputObserver.stopObserving()
        hasTypedThisSession = false
        editorData = nil
        document = nil
        isNotEmpty = false
        syncStatusData = nil
    }

    private func finishEditing() {
        UIApplication.shared.sendAction(#selector(UIResponder.resignFirstResponder), to: nil, from: nil, for: nil)
        if let document { isNotEmpty = hasContent(document: document) }
    }

    private func updateCurrentDraftIndicator() {
        guard let spaceId = spaceView?.targetSpaceId else { return }
        if isNotEmpty && !hasPublished { draftSpaceIds.insert(spaceId) }
    }

    private func handleOpenObject(data: ScreenData) {
        guard let editorScreenData = data.editorScreenData, let objectId = editorScreenData.objectId else { return }
        // The draft survives dismissal, so navigation away loses nothing
        appActionStorage.action = .deepLink(.object(objectId: objectId, spaceId: editorScreenData.spaceId), .internal)
        dismiss?()
    }
}

// Settings menu output - only the actions the trimmed quick capture menu can trigger
extension QuickCaptureCoordinatorViewModel: ObjectSettingsCoordinatorOutput {
    func closeEditor() { }
    func showEditorScreen(data: ScreenData) {
        handleOpenObject(data: data)
    }
    func didCreateLinkToItself(selfName: String, data: ScreenData) { }
    func didCreateTemplate(templateId: String) { }
    func didTapUseTemplateAsDefault(templateId: String) { }
    func didUndoRedo() {
        undoRedoObjectId = editorData?.objectId.identifiable
    }
    func versionRestored(_ text: String) { }
}
