import Foundation
import XCTest
import PinkhaAnyEngine
@testable import PinkhaAnyHost
@testable import UnifiedDocumentsSDK

/// Protocol fixtures only: native mode authentication/ACL/history acceptance
/// remains with the original native/Host gates. No fake content or write path
/// can make these tests pass; every request except original identity is refused.
@MainActor
final class DocumentEditorModeObservationTests: XCTestCase {
    func testModeTransitionPreservesReferenceAndNeverReadsLegacyContentOrWrites() async throws {
        let probe = EditorModeObservationProbe(steps: [
            .value(.legacy, ["head-a"]),
            .value(.legacy, ["head-a"]),
            .value(.structuralRequired, ["head-b"]),
            .value(.structuralRequired, ["head-b"]),
            .value(.structuralRequired, ["head-c"]),
            .unavailable
        ])
        let base = SDKFixtureBackend()
        let backend = EditorModeObservationBackend(base: base, probe: probe)
        let workspaceID = "מרחב/e\u{0301}/é"
        let adapter = try ManagedDocumentsAdapter(backend: backend, workspaceID: workspaceID)
        let document = try await adapter.resolve(nativeObjectID: "object")
        do {
            try await adapter.observeEditorModes(documents: [document], pollingInterval: .milliseconds(250)) {
                try await probe.receive($0)
            }
            XCTFail("Unavailable mode capability must terminate observation.")
        } catch AnyEngineError.incompatibleSchema(let name) {
            XCTAssertEqual(name, "fixture editor-mode capability unavailable")
        }
        let observed = await probe.snapshot()
        XCTAssertEqual(observed.modeReads, 6)
        XCTAssertEqual(observed.events.map(\.mode), [.legacy, .structuralRequired, .structuralRequired])
        XCTAssertEqual(observed.events.map(\.nativeFrontier), [["head-a"], ["head-b"], ["head-c"]])
        for event in observed.events {
            XCTAssertEqual(event.document, document)
            XCTAssertEqual(Data(event.document.scope.workspaceID.utf8), Data(workspaceID.utf8))
            XCTAssertEqual(event.ownerGeneration, backend.generation)
            XCTAssertEqual(event.engineStartedAt, backend.engineStartedAt)
        }
        let native = await base.state.stats()
        XCTAssertEqual(native.writes, 0)
        XCTAssertTrue(native.sent.isEmpty)
        XCTAssertEqual(native.assetReads, 0)
        XCTAssertEqual(observed.requests, 7, "One identity resolution plus one per mode lookup.")

        // A foreign host mapping is refused before reading any native identity
        // or publishing an otherwise matching Space/object mode.
        let foreignScope = try UnifiedDocumentScope(accountID: document.scope.accountID,
            workspaceID: workspaceID + "/foreign", spaceID: document.scope.spaceID)
        let foreign = try UnifiedDocumentReference(scope: foreignScope,
            logicalID: document.logicalID, nativeObjectID: document.nativeObjectID)
        do {
            try await adapter.observeEditorModes(documents: [foreign]) { try await probe.receive($0) }
            XCTFail("A foreign reference must not be observed.")
        } catch UnifiedDocumentFailure.wrongOwner {}
        let afterForeign = await probe.snapshot()
        XCTAssertEqual(afterForeign.requests, observed.requests)
        XCTAssertEqual(afterForeign.modeReads, observed.modeReads)
        XCTAssertEqual(afterForeign.events, observed.events)
    }

    func testModeObservationJoinsReadAndCallbackAndPropagatesRetirement() async throws {
        for phase in EditorModeObservationSuspension.allCases {
            let arrived = XCTestExpectation(description: "mode observation \(phase) entered")
            let gate = EditorModeObservationGate(arrived: arrived)
            let probe = EditorModeObservationProbe(
                steps: [.value(.legacy, ["head-a"])], phase: phase, gate: gate)
            let backend = EditorModeObservationBackend(base: SDKFixtureBackend(), probe: probe)
            let adapter = try ManagedDocumentsAdapter(backend: backend, workspaceID: "workspace")
            let document = try await adapter.resolve(nativeObjectID: "object")
            let operation = Task {
                let outcome: EditorModeObservationOutcome
                do {
                    try await adapter.observeEditorModes(documents: [document], pollingInterval: .milliseconds(250)) {
                        try await probe.receive($0)
                    }
                    outcome = .returned
                } catch is CancellationError {
                    outcome = .cancelled
                } catch EditorModeObservationFailure.retired {
                    outcome = .retired
                } catch {
                    outcome = .otherFailure
                }
                await probe.finished()
                return outcome
            }
            let arrival = await XCTWaiter.fulfillment(of: [arrived], timeout: 3)
            XCTAssertEqual(arrival, .completed)
            let entered = await gate.hasArrived()
            XCTAssertTrue(entered)
            if phase != .retiringCallback || !entered { operation.cancel() }
            let held = await probe.snapshot()
            XCTAssertFalse(held.finished, "The borrowed operation is still inside its native lookup or callback.")

            // The fixture deliberately ignores cancellation until released.
            await gate.release()
            let outcome = await operation.value
            XCTAssertEqual(outcome, phase == .retiringCallback ? .retired : .cancelled)
            let drained = await probe.snapshot()
            XCTAssertTrue(drained.finished)
            XCTAssertTrue(drained.operationReturnedBeforeFinish)
            XCTAssertEqual(drained.modeReads, 1)
            XCTAssertEqual(drained.requests, held.requests)
            XCTAssertEqual(drained.events.count, phase == .nativeModeRead ? 0 : 1)
            if let event = drained.events.first {
                XCTAssertEqual(event.document, document)
                XCTAssertEqual(event.mode, .legacy)
                XCTAssertEqual(event.nativeFrontier, ["head-a"])
            }
        }
    }
}

private enum EditorModeObservationStep: Sendable {
    case value(AnyManagedDocumentEditorMode, [String])
    case unavailable
}

private enum EditorModeObservationSuspension: CaseIterable, Equatable, Sendable {
    case nativeModeRead, callback, retiringCallback
}

private enum EditorModeObservationOutcome: Equatable, Sendable {
    case returned, cancelled, retired, otherFailure
}

private enum EditorModeObservationFailure: Error {
    case retired, unexpectedOperation
}

private actor EditorModeObservationGate {
    let arrived: XCTestExpectation
    private var continuation: CheckedContinuation<Void, Never>?
    private var released = false
    private var didArrive = false

    init(arrived: XCTestExpectation) { self.arrived = arrived }

    func suspend() async {
        didArrive = true
        arrived.fulfill()
        if released { return }
        await withCheckedContinuation { continuation = $0 }
    }

    func hasArrived() -> Bool { didArrive }

    func release() {
        released = true
        continuation?.resume()
        continuation = nil
    }
}

private actor EditorModeObservationProbe {
    let steps: [EditorModeObservationStep]
    let phase: EditorModeObservationSuspension?
    let gate: EditorModeObservationGate?
    private var requests = 0
    private var modeReads = 0
    private var events: [UnifiedDocumentEditorModeObservation] = []
    private var didFinish = false
    private var operationReturned = false
    private var operationReturnedBeforeFinish = false

    init(steps: [EditorModeObservationStep],
         phase: EditorModeObservationSuspension? = nil,
         gate: EditorModeObservationGate? = nil) {
        self.steps = steps; self.phase = phase; self.gate = gate
    }

    func requireIdentityRequest(method: String, path: [String], body: Data?) throws {
        requests += 1
        guard method == "GET", path.last == "identity", body == nil else {
            throw EditorModeObservationFailure.unexpectedOperation
        }
    }

    func mode(spaceID: String, objectID: String) async throws -> AnyManagedDocumentEditorModeObservation {
        let index = modeReads
        modeReads += 1
        if phase == .nativeModeRead, let gate {
            await gate.suspend()
            operationReturned = true
        }
        guard index < steps.count else { throw EditorModeObservationFailure.unexpectedOperation }
        switch steps[index] {
        case .unavailable:
            throw AnyEngineError.incompatibleSchema("fixture editor-mode capability unavailable")
        case .value(let mode, let frontier):
            return try AnyManagedDocumentEditorModeObservation.decode(.object([
                "contract": .string(AnyManagedDocumentEditorModeObservation.contract),
                "spaceId": .string(spaceID), "objectId": .string(objectID),
                "mode": .string(mode.rawValue),
                "nativeFrontier": .array(frontier.map(AnyJSON.string)),
                "hasStructuralControls": .bool(mode == .structuralRequired),
                "currentReaderCheckedAtObservation": .bool(true)
            ]), spaceID: spaceID, objectID: objectID)
        }
    }

    func receive(_ observation: UnifiedDocumentEditorModeObservation) async throws {
        events.append(observation)
        if phase == .callback || phase == .retiringCallback, let gate {
            await gate.suspend()
            operationReturned = true
            if phase == .retiringCallback { throw EditorModeObservationFailure.retired }
        }
    }

    func finished() {
        operationReturnedBeforeFinish = operationReturned
        didFinish = true
    }

    func snapshot() -> (requests: Int, modeReads: Int, events: [UnifiedDocumentEditorModeObservation],
                        finished: Bool, operationReturnedBeforeFinish: Bool) {
        (requests, modeReads, events, didFinish, operationReturnedBeforeFinish)
    }
}

private struct EditorModeObservationBackend: ManagedDocumentsBackend {
    let base: SDKFixtureBackend
    let probe: EditorModeObservationProbe
    var accountID: String { base.accountID }
    var spaceID: String { base.spaceID }
    var engineStartedAt: String { base.engineStartedAt }
    var generation: UUID { base.generation }

    func validate() async throws { try await base.validate() }
    func request(method: String, path: [String], body: Data?) async throws -> Data {
        try await probe.requireIdentityRequest(method: method, path: path, body: body)
        return try await base.request(method: method, path: path, body: body)
    }
    func editorMode(objectID: String) async throws -> AnyManagedDocumentEditorModeObservation {
        try await probe.mode(spaceID: spaceID, objectID: objectID)
    }
    func list(after: String?) async throws -> ManagedBackendPage { throw EditorModeObservationFailure.unexpectedOperation }
    func create(_ intent: UnifiedDocumentCreationIntent) async throws -> AnyManagedWorkspaceCreationReceipt {
        throw EditorModeObservationFailure.unexpectedOperation
    }
    func creationRecovery(_ logicalID: UUID) async throws -> UnifiedCreationStatus {
        throw EditorModeObservationFailure.unexpectedOperation
    }
    func resumeOriginalCreation(_ intent: UnifiedDocumentCreationIntent) async throws -> AnyManagedWorkspaceCreationReceipt {
        throw EditorModeObservationFailure.unexpectedOperation
    }
    func pendingCreations() async throws -> [AnyManagedWorkspacePendingCreation] {
        throw EditorModeObservationFailure.unexpectedOperation
    }
    func listAssets(objectID: String, after: String?) async throws -> UnifiedAssetPage {
        throw EditorModeObservationFailure.unexpectedOperation
    }
    func attachAsset(objectID: String, ifVersion: String, mutationID: UUID, fileURL: URL,
                     name: String, mime: String, consent: Bool) async throws -> AnyManagedAssetReference {
        throw EditorModeObservationFailure.unexpectedOperation
    }
    func readAsset(_ asset: AnyManagedAssetReference) async throws -> Data {
        throw EditorModeObservationFailure.unexpectedOperation
    }
}
