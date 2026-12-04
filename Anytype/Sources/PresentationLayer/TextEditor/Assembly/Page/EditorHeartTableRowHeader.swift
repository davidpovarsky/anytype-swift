#if PINKHA_NATIVE_T2_AUTHORIZED_READ_V1
import Foundation
import Services
import PinkhaAnyHost
import PinkhaAnyEngine
@_spi(HeartTableOriginalEditor) import ProtobufMessages

enum EditorHeartTableError: Error, Sendable, Equatable {
    case originalOwnerUnavailable, invalidFullSession, sessionCloseFailed
    case alreadyAttached, unsupportedSelection, busy, uncertainCaptureReadOnly
    case invalidCaptureResult, eventUnavailable, retentionFailed
}

enum EditorHeartTableEventOffer: Sendable { case withheld, handlerReturned }
struct HeartTableHeaderOutcome: Sendable {
    let operationID: HeartTableOperationID
    let action: HeartTableAction
    let resultState: String?
    let verifiedACK: Bool
    let resultComponentRefused: Bool
    let eventOffer: EditorHeartTableEventOffer
    let errors: [HeartTableTransportError]
}

struct HeartTableCaptureRecoveryOutcome: Sendable {
    let operationID: HeartTableOperationID
    let state: HeartTableCaptureRecoveryState
    let inputAvailableForDiscardOrStatus: Bool
}

enum EditorHeartTableReport: Sendable {
    case outcome(HeartTableHeaderOutcome)
    case captureRecovery(HeartTableCaptureRecoveryOutcome)
    case refused(operationID: HeartTableOperationID?, reason: String)
}

@MainActor
protocol EditorHeartTableRowHeaderCommands: AnyObject {
    func schedule(tableID: String, rowID: String, isHeader: Bool) throws -> EditorHeartTableScheduledHeader
    func reportRefusal(_ error: any Error)
}

/// The existing owner's scheduled write is created synchronously before the UI
/// creates its Task. Dropping this wrapper drops that same one-use reservation.
@MainActor
final class EditorHeartTableScheduledHeader {
    private var original: EditorDocumentScheduledWrite?
    private let coordinator: EditorHeartTableRowHeaderCoordinator
    private let input: HeartTableCaptureInput
    fileprivate init(original: EditorDocumentScheduledWrite, coordinator: EditorHeartTableRowHeaderCoordinator,
                     input: HeartTableCaptureInput) {
        self.original = original; self.coordinator = coordinator; self.input = input
    }
    func run() async throws -> HeartTableHeaderOutcome {
        guard let original else { throw EditorDocumentWriteError.rejected(.invalidLease) }
        self.original = nil
        return try await original.run { [coordinator, input] in try await coordinator.runOriginalHeader(input) }
    }
}

/// One explicit attachment to the original BaseDocument. The session, original
/// owner and this single protected outbox stay retained through uncertain native
/// work or failed cleanup. There is no ANY authority or replacement store.
@MainActor
final class EditorHeartTableRowHeaderCoordinator: EditorHeartTableRowHeaderCommands {
    let owner: EditorDocumentWriteOwner
    let session: PinkhaHeartTableSession
    private weak var document: BaseDocument?
    private var outbox: AnyHeartTableIntentOutbox?
    private let onReport: @MainActor (EditorHeartTableReport) -> Void
    private var mountedOwnerIsCurrent: (@MainActor @Sendable () -> Bool)?
    private var activeOperation: HeartTableOperationID?
    private var retirementTask: Task<Void, Error>?
    // Retain an actual packet on an unexpected physical retention failure. No
    // publication or replay may proceed; this reference is not a durable ACK.
    private var retainedFailure: PinkhaHeartTableRetentionFailure?
    private var publications: [WeakPublication] = []

    private init(document: BaseDocument, owner: EditorDocumentWriteOwner,
                 session: PinkhaHeartTableSession,
                 onReport: @escaping @MainActor (EditorHeartTableReport) -> Void) {
        self.document = document; self.owner = owner; self.session = session; self.onReport = onReport
    }

    static func attach(document: BaseDocument, data: EditorPageObject,
                       onReport: @escaping @MainActor (EditorHeartTableReport) -> Void) async throws -> Self {
        guard document.heartTableRowHeader == nil else { throw EditorHeartTableError.alreadyAttached }
        let (session, owner) = try PinkhaHeartTableSession.prepare(document: document, data: data)
        let value = Self(document: document, owner: owner, session: session, onReport: onReport)
        // The real document retains cleanup uncertainty, including a late mint,
        // before the first suspension. No second attachment may be opened.
        try document.attachHeartTableRowHeader(value)
        do {
            let scope = try HeartTableStorageScope(networkID: session.networkID, accountID: session.accountID,
                                                   spaceID: session.spaceID)
            value.outbox = try await AnyHeartTableIntentOutbox.open(scope: scope)
            try await session.open()
            try owner.validateDocument(document)
            return value
        } catch {
            let original = error
            try await value.retireAndDrainThenClose()
            throw original
        }
    }

    func bindMountedOwner(_ isCurrent: @escaping @MainActor @Sendable () -> Bool) throws {
        guard mountedOwnerIsCurrent == nil, let document else { throw EditorHeartTableError.alreadyAttached }
        try owner.validateDocument(document)
        mountedOwnerIsCurrent = isCurrent
    }

    func validateDocument(_ candidate: any BaseDocumentProtocol) throws {
        guard let document, document === candidate else { throw EditorHeartTableError.originalOwnerUnavailable }
        try owner.validateDocument(candidate); try session.validateOriginalSelection()
    }

    private func current(requireMount: Bool = true) throws -> BaseDocument {
        guard retainedFailure == nil, retirementTask == nil, let document else {
            throw EditorHeartTableError.originalOwnerUnavailable
        }
        try validateDocument(document)
        if requireMount, mountedOwnerIsCurrent?() != true { throw EditorHeartTableError.originalOwnerUnavailable }
        return document
    }

    func schedule(tableID: String, rowID: String, isHeader: Bool) throws -> EditorHeartTableScheduledHeader {
        let document = try current()
        guard activeOperation == nil else { throw EditorHeartTableError.busy }
        try Self.requireOriginalRow(document: document, tableID: tableID, rowID: rowID)
        var random = SystemRandomNumberGenerator()
        let bytes = (0..<32).map { _ in UInt8.random(in: .min ... .max, using: &random) }
        let operation = try HeartTableOperationID(bytes.map { String(format: "%02x", $0) }.joined())
        let scope = try HeartTableScope(networkID: session.networkID, accountID: session.accountID,
            spaceID: document.spaceId, objectID: document.objectId, tableID: tableID)
        let input = try HeartTableCaptureInput(operationID: operation, scope: scope, rowID: rowID, isHeader: isHeader)
        let original = try owner.scheduleMutation(contextId: document.objectId)
        return EditorHeartTableScheduledHeader(original: original, coordinator: self, input: input)
    }

    fileprivate func runOriginalHeader(_ input: HeartTableCaptureInput) async throws -> HeartTableHeaderOutcome {
        let document = try current()
        guard activeOperation == nil, let outbox else { throw EditorHeartTableError.busy }
        activeOperation = input.operationID
        defer { activeOperation = nil }
        try Self.requireOriginalRow(document: document, tableID: input.scope.tableID, rowID: input.rowID)
        try PinkhaHeartTableNative.requireCaptureRecoveryAvailable()
        let capture = try outbox.reserveRecoverableCapture(input)
        _ = try await send(capture, input: input.originalBytes)
        // The native request is never rebuilt from the view model. A capture
        // failure/uncertainty leaves its same retained ID visible to recovery.
        let retained = try outbox.retainedInput(input.operationID)
        _ = try current()
        guard retained.scope == input.scope, retained.rowID.utf8.elementsEqual(input.rowID.utf8),
              retained.isHeader == input.isHeader else { throw EditorHeartTableError.invalidCaptureResult }
        let apply = try outbox.reserveDispatch(operationID: input.operationID, action: .apply, exactInput: retained.requestBytes)
        let result = try await send(apply, input: retained.requestBytes)
        try reportCurrent(result)
        return result
    }

    /// Explicit recovery of a PROVEN not-dispatched capture. The same durable
    /// ID/selection is read from the original outbox. This ends after capture;
    /// it does not automatically Apply, create a new ID or recapture uncertainty.
    func retryNotDispatchedCapture(operationID: HeartTableOperationID) async throws -> HeartTableHeaderOutcome {
        let document = try current()
        guard activeOperation == nil, let outbox else { throw EditorHeartTableError.busy }
        let input = try outbox.captureInput(operationID)
        guard input.scope.objectID.utf8.elementsEqual(document.objectId.utf8) else { throw HeartTableOutboxError.wrongScope }
        activeOperation = operationID; defer { activeOperation = nil }
        return try await owner.performMutation(contextId: document.objectId) { [self, outbox, input] in
            try await self.retryCapturedInput(input, outbox: outbox)
        }
    }

    private func retryCapturedInput(_ input: HeartTableCaptureInput, outbox: AnyHeartTableIntentOutbox) async throws -> HeartTableHeaderOutcome {
        _ = try current()
        // This exact reviewed gate refuses every begun/partial/unknown case.
        let ticket = try outbox.reserveNotDispatchedCaptureRetry(operationID: input.operationID, exactInput: input.originalBytes)
        let result = try await send(ticket, input: input.originalBytes)
        try reportCurrent(result)
        return result
    }

    func status(operationID: HeartTableOperationID) async throws -> HeartTableHeaderOutcome {
        try await readRetained(operationID, action: .status, rpcName: "PinkhaLoadedTableRowHeaderStatus")
    }

    func discardUnconsumedCapture(operationID: HeartTableOperationID) async throws -> HeartTableHeaderOutcome {
        try await readRetained(operationID, action: .discardCapture, rpcName: "PinkhaDiscardLoadedTableRowHeaderCapture")
    }

    /// Explicitly retrieve the existing native capture for discard/status only.
    /// Ends after retention/reporting; never recaptures, Applies or auto-discards.
    func retrieveUncertainCaptureForDiscard(operationID: HeartTableOperationID) async throws -> HeartTableCaptureRecoveryOutcome {
        let document = try current()
        guard activeOperation == nil, let outbox else { throw EditorHeartTableError.busy }
        try PinkhaHeartTableNative.requireCaptureRecoveryAvailable()
        let input = try outbox.captureInput(operationID)
        guard input.scope.objectID.utf8.elementsEqual(document.objectId.utf8) else { throw HeartTableOutboxError.wrongScope }
        activeOperation = operationID; defer { activeOperation = nil }
        return try await owner.performRead(contextId: document.objectId, spaceId: document.spaceId,
            rpcNames: ["PinkhaRetrieveLoadedTableRowHeaderCapture"]) { [self, outbox, input] in
            try await self.retrieveOriginalCapture(input, outbox: outbox)
        }
    }

    private func retrieveOriginalCapture(_ input: HeartTableCaptureInput, outbox: AnyHeartTableIntentOutbox)
        async throws -> HeartTableCaptureRecoveryOutcome {
        _ = try current()
        let ticket = try outbox.reserveCaptureRecovery(operationID: input.operationID, exactCaptureInput: input.originalBytes)
        do {
            _ = try await session.dispatchCaptureRecovery(input: input.originalBytes,
                beforeNative: { try outbox.beginCaptureRecovery(ticket) },
                retainResponse: { try outbox.retainResponse(ticket, originalBytes: $0) },
                retainNoResponse: { reason in
                    try outbox.retainNoResponse(ticket, reason: reason == .notDispatched ? .notDispatched : .nativeReturnedWithoutPacket)
                })
        } catch let failure as PinkhaHeartTableRetentionFailure {
            retainedFailure = failure
            throw EditorHeartTableError.retentionFailed
        }
        let observed: HeartTableCaptureRecoveryObservation
        do { observed = try outbox.captureRecoveryObservation(ticket) }
        catch {
            try outbox.finishCaptureRecovery(ticket)
            throw error
        }
        try outbox.finishCaptureRecovery(ticket)
        let result = HeartTableCaptureRecoveryOutcome(operationID: input.operationID, state: observed.state,
            inputAvailableForDiscardOrStatus: observed.inputForDiscardOrStatus != nil)
        _ = try current()
        onReport(.captureRecovery(result))
        return result
    }

    func retainedStates() throws -> [HeartTableRetainedState] {
        guard let document, let outbox else { throw HeartTableOutboxError.unavailable }
        try session.accountCapture.validate()
        // Local retained DATA remains readable when a session is retired. The
        // protected core still checks exact account/scope/physical owner custody.
        return try outbox.unresolved().filter { $0.scope.objectID.utf8.elementsEqual(document.objectId.utf8) }
    }

    private func readRetained(_ operationID: HeartTableOperationID, action: HeartTableAction,
                              rpcName: String) async throws -> HeartTableHeaderOutcome {
        let document = try current()
        guard activeOperation == nil, let outbox else { throw EditorHeartTableError.busy }
        // Includes exact retrieved DATA only for these explicit read/discard
        // operations. runOriginalHeader still requires capture-only input.
        let input: HeartTableDiscardOnlyInput
        do { input = try outbox.inputForStatusOrDiscard(operationID) }
        catch HeartTableOutboxError.missingRetainedInput { throw EditorHeartTableError.uncertainCaptureReadOnly }
        guard input.scope.objectID.utf8.elementsEqual(document.objectId.utf8) else { throw HeartTableOutboxError.wrongScope }
        activeOperation = operationID; defer { activeOperation = nil }
        return try await owner.performRead(contextId: document.objectId, spaceId: document.spaceId,
                                            rpcNames: [rpcName]) { [self, outbox, input] in
            let ticket = try outbox.reserveDispatch(operationID: operationID, action: action, exactInput: input.requestBytes)
            let result = try await self.send(ticket, input: input.requestBytes)
            try await self.reportCurrent(result)
            return result
        }
    }

    private func send(_ ticket: HeartTableRetentionTicket, input: Data) async throws -> HeartTableHeaderOutcome {
        guard let outbox else { throw HeartTableOutboxError.unavailable }
        let action: PinkhaHeartTableNativeAction
        switch ticket.action {
        case .capture: action = .capture
        case .apply: action = .apply
        case .status: action = .status
        case .discardCapture: action = .discardCapture
        }
        let reply: PinkhaHeartQueuedReply
        do {
            reply = try await session.dispatch(action: action, input: input,
                beforeNative: { try outbox.beginDispatch(ticket) },
                retainResponse: { try outbox.retainResponse(ticket, originalBytes: $0) },
                retainNoResponse: { reason in
                    try outbox.retainNoResponse(ticket, reason: reason == .notDispatched ? .notDispatched : .nativeReturnedWithoutPacket)
                })
        } catch let failure as PinkhaHeartTableRetentionFailure {
            retainedFailure = failure
            throw EditorHeartTableError.retentionFailed
        }
        let observation: HeartTableTransportObservation
        do { observation = try outbox.observation(ticket) }
        catch {
            try outbox.withholdOriginOffer(ticket, reason: .invalidEnvelope)
            throw error
        }
        let offer = try await offerOriginalEvent(observation, reply: reply, ticket: ticket, outbox: outbox)
        let resultState: String?, verified: Bool, refused: Bool
        switch observation.result {
        case .none: resultState = nil; verified = false; refused = false
        case .decoded(let result): resultState = result.state; verified = result.verifiedACK; refused = false
        case .refused: resultState = nil; verified = false; refused = true
        }
        return HeartTableHeaderOutcome(operationID: ticket.operationID, action: ticket.action,
            resultState: resultState, verifiedACK: verified, resultComponentRefused: refused,
            eventOffer: offer, errors: observation.errors)
    }

    private func offerOriginalEvent(_ observation: HeartTableTransportObservation, reply: PinkhaHeartQueuedReply,
                                    ticket: HeartTableRetentionTicket, outbox: AnyHeartTableIntentOutbox)
        async throws -> EditorHeartTableEventOffer {
        guard observation.hasFreshSuccessfulCommandEvent, let bytes = observation.responseEventBytes else {
            try outbox.withholdOriginOffer(ticket, reason: .noEligibleEvent); return .withheld
        }
        guard let binding = reply.committedEventBinding else {
            try outbox.withholdOriginOffer(ticket, reason: .missingCommittedBinding); return .withheld
        }
        guard let handler = InvocationSettings.handler else {
            try outbox.withholdOriginOffer(ticket, reason: .missingEventHandler); return .withheld
        }
        let publication: EditorHeartTableEventPublication
        let event: Anytype_ResponseEvent
        do {
            let document = try current()
            event = try PinkhaHeartTableNative.decodeOriginalResponseEvent(bytes)
            let captures = try session.publicationCaptures()
            publication = try EditorHeartTableEventPublication(originalBytes: bytes, originalEvent: event,
                spaceID: document.spaceId, objectID: document.objectId, captures: captures,
                mountedOwnerIsCurrent: { [weak self] in self?.mountedOwnerIsCurrent?() == true })
            try publication.validateForOffer()
        } catch {
            try outbox.withholdOriginOffer(ticket, reason: .invalidEvent); return .withheld
        }
        publications.removeAll { $0.value == nil }; publications.append(WeakPublication(publication))
        try outbox.beginOriginOffer(ticket, responseSHA256: AnyContentDigest.sha256(reply.originalBytes))
        // Exactly one fresh-command offer to the ORIGINAL handler. No native
        // other-session broadcast, status replay, or synthetic event is made.
        await InvocationDispatchContext.$binding.withValue(binding) {
            await EditorHeartTableEventPublication.$current.withValue(publication) {
                await handler.eventHandler(event: event)
            }
        }
        try outbox.finishOriginOffer(ticket, handlerReturned: true)
        return .handlerReturned
    }

    private func reportCurrent(_ outcome: HeartTableHeaderOutcome) throws {
        _ = try current()
        onReport(.outcome(outcome))
        // A synchronous consumer may close/revoke the original document.
        // Nothing after this callback reports an additional success.
    }

    func reportRefusal(_ error: any Error) {
        // A late UI Task cannot report into a detached or replaced editor. Its
        // durable/memory recovery state remains attached independently of UI.
        guard (try? current()) != nil else { return }
        let reason: String
        switch error {
        case is CancellationError: reason = "cancelled-retained"
        case HeartTableOutboxError.invalidTransition: reason = "capture-retry-refused-original-attempt"
        case HeartTableOutboxError.full: reason = "protected-journal-capacity"
        case EditorHeartTableError.uncertainCaptureReadOnly: reason = "uncertain-capture-read-only"
        case EditorHeartTableError.retentionFailed: reason = "raw-response-retention-failed"
        case PinkhaHeartTableDispatchError.unavailableGeneratedABI: reason = "qualified-generated-binding-unavailable"
        default: reason = "original-owner-or-native-operation-refused"
        }
        onReport(.refused(operationID: activeOperation, reason: reason))
    }

    func retireAndDrainThenClose() async throws {
        for value in publications { value.value?.retire() }
        session.retire(); owner.retire()
        if let retirementTask { try await retirementTask.value; return }
        let task = Task { @MainActor [session] in try await session.retireAndDrainThenClose() }
        retirementTask = task
        do { try await task.value }
        catch { retirementTask = nil; throw error }
        // A raw packet that failed durable retention must not be dropped by
        // ordinary close. Token cleanup is complete, but the exact attachment
        // remains read-only with its memory DATA until explicit recovery exists.
        guard retainedFailure == nil else {
            retirementTask = nil
            throw EditorHeartTableError.retentionFailed
        }
        document?.detachHeartTableRowHeader(self)
        outbox = nil
    }

    static func requireOriginalRow(document: BaseDocument, tableID: String, rowID: String) throws {
        guard let table = document.infoContainer.get(id: tableID),
              let computed = ComputedTable(blockInformation: table, infoContainer: document.infoContainer),
              computed.allRowIds.contains(where: { $0.utf8.elementsEqual(rowID.utf8) }) else {
            throw EditorHeartTableError.unsupportedSelection
        }
    }

    private final class WeakPublication {
        weak var value: EditorHeartTableEventPublication?
        init(_ value: EditorHeartTableEventPublication) { self.value = value }
    }
}
#endif
