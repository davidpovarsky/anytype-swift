#if DEBUG && PINKHA_STRUCTURAL_COMPLETE_HTTP_ACCEPTANCE && canImport(Darwin)
import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyIntegration
@testable import PinkhaAnyHost

final class NativeStructuralCompleteHTTPTests: XCTestCase {
    private typealias Bridge = NativeStructuralCompleteHTTPBridge

    func testActualCompleteStatusAndOwnerDrainRetainFirstACK() async throws {
        let input = try Bridge.load()
        let h = input.handshake
        let control = Bridge.Control(input: input)
        var owner: AnyApplicationSession?
        var phase = "original-managed-owner-connect"
        var result: [String: AnyJSON] = [
            "protocol": .string(Bridge.protocolName), "nonce": .string(h.nonce),
            "handshakeSHA256": .string(input.handshakeSHA256),
            "nativeSourceCommit": .string(h.nativeSourceCommit),
            "gateInputSHA256": .string(h.gateInputSHA256),
            "completed": .bool(false), "productionActivation": .bool(false),
            "journalPath": .string(input.journalParent.path)
        ]
        do {
            let workspace = try AnyTorahWorkspace(accountID: h.accountID, spaceID: h.spaceID)
            let client = try AnyHTTPClient(baseURL: input.endpoint, expectedAccountID: h.accountID,
                                          authorization: AnyHTTPAuthorization(token: h.controlToken))
            let session = try await AnyApplicationSession.connect(client: client, workspace: workspace)
            owner = session
            phase = "real-status-delivery-and-document-retirement"
            let observed = try await session.perform { lease in
                try await Self.exercise(client: client, session: session, input: input, control: control,
                                        authorize: { try await lease.validate() })
            }
            phase = "cold-protected-journal-status-only-reconciliation"
            // exercise returned without a Store, journal or Task reference. The
            // original file owner must therefore release flock before this open.
            let current = try await session.perform { lease in
                try await Self.reopen(client: client, session: session, input: input, observed: observed,
                                      authorize: { try await lease.validate() })
            }
            try Bridge.require(await session.isActive, "document drain revoked the borrowed application owner")
            try await session.perform { lease in try await lease.validate() }
            let final = try await control.status()
            try Bridge.require(final["statusRequests"]?.integer == 2 &&
                               final["mutationRequests"]?.integer == 0 &&
                               final["statusDelivered"]?.bool == true &&
                               final["postflightDelivered"]?.bool == true &&
                               final["failure"]?.string == "",
                               "cold recovery did not remain status-only")
            result.merge([
                "completed": .bool(true), "phase": .string("complete"),
                "operationID": .string(h.operationID), "changeID": .string(observed.changeID),
                "retainedRequest": observed.request, "retainedProposal": observed.proposal,
                "acknowledgement": observed.acknowledgement, "current": current,
                "statusBodySHA256": .string(observed.responseSHA256),
                "waitingBeforeRelease": .bool(true),
                "acknowledgementBeforePostflightRelease": .bool(true),
                "publicRetirementObserved": .bool(true), "retiredDeliveryRefused": .bool(true),
                "ownDrainCompleted": .bool(true), "coldJournalRetainedFirstACK": .bool(true),
                "originalOwnerActiveAfterReopen": .bool(true), "statusOnlyReconciliation": .bool(true)
            ], uniquingKeysWith: { _, new in new })
            await session.revokeAndDrain()
            try Bridge.write(.object(result), to: input.result)
        } catch {
            // These controls release only this owned response barrier. They
            // cannot start/stop/reconfigure any shared service or forge an ACK.
            await control.releaseAll()
            if let owner { await owner.revokeAndDrain() }
            result["completed"] = .bool(false)
            result["phase"] = .string(phase)
            result["errorType"] = .string(String(reflecting: type(of: error)))
            try? Bridge.write(.object(result), to: input.result)
            throw error
        }
    }

    private struct Observation: Sendable {
        let request, proposal, acknowledgement: AnyJSON
        let changeID, responseSHA256: String
    }

    private static func exercise(client: AnyHTTPClient, session: AnyApplicationSession,
                                 input: Bridge.Input, control: Bridge.Control,
                                 authorize: @escaping @Sendable () async throws -> Void) async throws -> Observation {
        let h = input.handshake
        let journal = try AnyStructuralIntentJournal.openForTesting(workspace: session.workspace,
            networkID: h.networkID, parent: input.journalParent)
        var publicRefused = false
        do {
            _ = try await AnyStructuralDocumentStore.connect(client: client, session: session,
                objectID: h.objectID, networkID: h.networkID, journal: journal, authorize: authorize)
        } catch AnyStructuralEditorError.unqualifiedRuntime { publicRefused = true }
        try Bridge.require(publicRefused, "public production capability admission changed")
        let store = try await AnyStructuralDocumentStore.connectForOwnedCompleteStatusAcceptance(
            client: client, session: session, objectID: h.objectID, networkID: h.networkID,
            journal: journal, nonce: h.nonce, authorize: authorize)
        // These are the actual Go request and complete native proposal. No
        // outcome/receipt is in the handshake and no observation is installed.
        try journal.reserve(objectID: h.objectID, operationID: h.operationID,
                            kind: AnyStructuralCompleteWindowContract.contract, request: h.request)
        try journal.bindInput(h.proposal, role: AnyStructuralCompleteWindowContract.proposalRole,
                              operationID: h.operationID)
        let untouched = try journal.entry(h.operationID)
        try Bridge.require(untouched.observations.isEmpty && untouched.state == "captured",
                           "cold status input must have no local native ACK")
        var operation: Task<AnyStructuralCompleteOperationObservation, Error>?
        var retirement: Task<Void, Never>?
        do {
            var prepareRefused = false, commitRefused = false, activationRefused = false
            do { _ = try await store.prepareCompleteKeyboard(operationID: h.operationID) }
            catch AnyStructuralEditorError.unqualifiedRuntime { prepareRefused = true }
            do { _ = try await store.commitCompleteKeyboard(operationID: h.operationID) }
            catch AnyStructuralEditorError.unqualifiedRuntime { commitRefused = true }
            do { _ = try await store.activate() }
            catch AnyStructuralEditorError.unqualifiedRuntime { activationRefused = true }
            try Bridge.require(prepareRefused && commitRefused && activationRefused,
                               "status-only fixture owner admitted a mutation")
            try Bridge.require(try journal.entry(h.operationID).observations.isEmpty,
                               "refused mutation appended an observation")
            let progress = Bridge.Progress()
            let pending = Task<AnyStructuralCompleteOperationObservation, Error> {
                do {
                    let value = try await store.completeKeyboardStatus(operationID: h.operationID)
                    await progress.operationFinished()
                    return value
                } catch {
                    await progress.operationFinished()
                    throw error
                }
            }
            operation = pending
            let held = try await control.wait { $0["statusHeld"]?.bool == true }
            try Bridge.require(held["statusRequests"]?.integer == 1 &&
                               held["statusDelivered"]?.bool == false &&
                               held["deliveredResponse"] == .null,
                               "original status response was not held before delivery")
            try Bridge.require(try journal.entry(h.operationID).observations.isEmpty,
                               "undelivered response acquired a journal ACK")
            let draining = Task {
                await store.revokeAndDrain()
                await progress.drainFinished()
            }
            retirement = draining
            var retired = false
            let deadline = ContinuousClock.now.advanced(by: .seconds(5))
            while ContinuousClock.now < deadline {
                do {
                    _ = try await store.readTorahQuoteInsertions(epochCID: h.epochCID)
                    throw Bridge.Failure("busy or retired Store admitted a new read")
                } catch AnyStructuralEditorError.sessionClosed {
                    retired = true
                    break
                } catch AnyStructuralEditorError.unresolvedOperation {
                    try await Task.sleep(nanoseconds: 25_000_000)
                }
            }
            try Bridge.require(retired, "public retirement entry was not observed")
            let waiting = await progress.snapshot()
            try Bridge.require(!waiting.operationDone && !waiting.drained,
                               "retirement returned while actual status was withheld")
            let stillHeld = try await control.status()
            try Bridge.require(stillHeld["statusHeld"]?.bool == true &&
                               stillHeld["statusDelivered"]?.bool == false &&
                               stillHeld["deliveredResponse"] == .null &&
                               (try journal.entry(h.operationID)).observations.isEmpty,
                               "pre-delivery no-ACK boundary was not preserved")
            try await control.releaseStatus()
            // The barrier is now INSIDE the original health endpoint used by
            // AnyApplicationSession's awaited post-response lease validation.
            // It does not replace verifyRun, client, sender or journal behavior.
            let postflight = try await control.wait { $0["postflightHeld"]?.bool == true }
            try Bridge.require(postflight["statusDelivered"]?.bool == true &&
                               postflight["postflightDelivered"]?.bool == false,
                               "original awaited post-response check was not held")
            let first = try journal.entry(h.operationID)
            try Bridge.require(first.observations.count == 1 &&
                               first.observations[0].role == "complete/status" &&
                               first.state == "captured",
                               "first real status ACK was not retained before the await")
            let acknowledgement = first.observations[0].body
            let delivered = try XCTUnwrap(postflight["deliveredResponse"])
            try Bridge.require(try AnyStructuralContract.same(acknowledgement, delivered),
                               "retained ACK differs from the actual delivered native body")
            let record = try XCTUnwrap(acknowledgement["result"]?["Record"])
            let changeID = try AnyStructuralContract.id(record.requireString("ChangeID"))
            try Bridge.require(record["NativeRecordObserved"]?.bool == true &&
                               record["ProjectionQualified"]?.bool == false &&
                               record["CurrentWriterLeaseGranted"]?.bool == false,
                               "actual original status receipt is not a native observed record")
            let responseSHA = try AnyStructuralContract.digest(postflight.requireString("bodySHA256"))
            let afterACK = await progress.snapshot()
            try Bridge.require(!afterACK.operationDone && !afterACK.drained,
                               "ACK check did not precede completion of the awaited lease check")
            try await control.releasePostflight()
            var deliveryRefused = false
            do { _ = try await pending.value }
            catch AnyStructuralEditorError.sessionClosed { deliveryRefused = true }
            try Bridge.require(deliveryRefused, "retired Store delivered a successful status observation")
            await draining.value
            let completed = await progress.snapshot()
            try Bridge.require(completed.operationDone && completed.drained,
                               "drain did not join the admitted status operation")
            let retained = try journal.entry(h.operationID)
            try Bridge.require(try AnyStructuralContract.same(retained.request, h.request),
                               "original complete request changed")
            try Bridge.require(try AnyStructuralContract.same(retained.inputs["complete-window"] ?? .null, h.proposal),
                               "original complete proposal or CAS changed")
            try Bridge.require(retained.observations.count == 1 &&
                               (try AnyStructuralContract.same(retained.observations[0].body, acknowledgement)),
                               "retirement changed the first durable ACK")
            try Bridge.require(await session.isActive, "document drain revoked its borrowed application owner")
            return .init(request: retained.request, proposal: h.proposal,
                         acknowledgement: acknowledgement, changeID: changeID,
                         responseSHA256: responseSHA)
        } catch {
            await control.releaseAll()
            operation?.cancel()
            if let operation { _ = try? await operation.value }
            await store.revokeAndDrain()
            if let retirement { await retirement.value }
            throw error
        }
    }

    private static func reopen(client: AnyHTTPClient, session: AnyApplicationSession,
                               input: Bridge.Input, observed: Observation,
                               authorize: @escaping @Sendable () async throws -> Void) async throws -> AnyJSON {
        let h = input.handshake
        let journal = try AnyStructuralIntentJournal.openForTesting(workspace: session.workspace,
            networkID: h.networkID, parent: input.journalParent)
        let cold = try journal.entry(h.operationID)
        try Bridge.require(cold.observations.count == 1 && cold.observations[0].role == "complete/status" &&
                           cold.state == "captured", "cold journal lost the unresolved first native ACK")
        try Bridge.require(try AnyStructuralContract.same(cold.request, observed.request),
                           "cold original request changed")
        try Bridge.require(try AnyStructuralContract.same(cold.inputs["complete-window"] ?? .null, observed.proposal),
                           "cold original proposal changed")
        try Bridge.require(try AnyStructuralContract.same(cold.observations[0].body, observed.acknowledgement),
                           "cold original ACK changed")
        let store = try await AnyStructuralDocumentStore.connectForOwnedCompleteStatusAcceptance(
            client: client, session: session, objectID: h.objectID, networkID: h.networkID,
            journal: journal, nonce: h.nonce, authorize: authorize)
        do {
            let recovered = try await store.completeKeyboardStatus(operationID: h.operationID)
            try Bridge.require(recovered.operationID == h.operationID &&
                               recovered.historicalChangeID == observed.changeID &&
                               recovered.phase == .verifiedProvisional &&
                               recovered.nativeFailure == nil && recovered.currentReadError == nil,
                               "status-only recovery did not join the original ACK and current read")
            let current = try XCTUnwrap(recovered.current)
            let request = try XCTUnwrap(h.request["Request"])
            let blockID = try request.requireString("BlockID")
            let draft = try request.requireString("DraftText")
            let block = try XCTUnwrap(current.editor.block(blockID))
            try Bridge.require(block.type == "quote" &&
                               block.rawText.utf8.elementsEqual(draft.utf8) &&
                               current.native.effects.count == 1,
                               "actual complete read lost the edited quote or historical effect")
            let terminal = try journal.entry(h.operationID)
            try Bridge.require(terminal.state == "verified-provisional" &&
                               terminal.observations.count == 2 &&
                               terminal.observations.allSatisfy { $0.role == "complete/status" },
                               "reconciliation changed the original journal route")
            try Bridge.require(try AnyStructuralContract.same(terminal.observations[0].body, observed.acknowledgement),
                               "reconciliation rewrote the first native ACK")
            await store.revokeAndDrain()
            return current.native.original
        } catch {
            await store.revokeAndDrain()
            throw error
        }
    }
}
#endif
