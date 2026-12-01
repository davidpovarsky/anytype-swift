import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyHost
@testable import UnifiedDocumentsSDK

@MainActor
final class NativeDocumentObservationTests: XCTestCase {
    func testAwaitedObservationDrainsNativeReadAndCallbackAndPropagatesRetirement() async throws {
        for phase in ObservationSuspension.allCases {
            let arrived = XCTestExpectation(description: "observation \(phase) entered")
            let gate = ObservationSuspensionGate(arrived: arrived)
            let probe = ObservationLifetimeProbe(phase: phase, gate: gate)
            let backend = AwaitedObservationBackend(base: SDKFixtureBackend(), probe: probe)
            let adapter = try ManagedDocumentsAdapter(backend: backend, workspaceID: "workspace")
            let document = try await adapter.resolve(nativeObjectID: "object")
            let observation = Task {
                let outcome: ObservationOutcome
                do {
                    try await adapter.observe(documents: [document], pollingInterval: .milliseconds(250)) {
                        try await probe.receive($0)
                    }
                    outcome = .returned
                } catch is CancellationError {
                    outcome = .cancelled
                } catch ObservationRetirement.retired {
                    outcome = .retired
                } catch {
                    outcome = .otherFailure
                }
                await probe.finished()
                return outcome
            }

            let arrival = await XCTWaiter.fulfillment(of: [arrived], timeout: 3)
            XCTAssertEqual(arrival, .completed)
            let arrivedInTime = await gate.hasArrived()
            XCTAssertTrue(arrivedInTime)
            if phase != .retiringCallback || !arrivedInTime { observation.cancel() }
            let held = await probe.snapshot()
            XCTAssertFalse(held.finished, "borrowed observation returned while its operation was still suspended")

            // The fixture intentionally ignores cancellation until released:
            // cancellation alone must not report that the owner is drained.
            await gate.release()
            let outcome = await observation.value
            XCTAssertEqual(outcome, phase == .retiringCallback ? .retired : .cancelled)
            let drained = await probe.snapshot()
            XCTAssertTrue(drained.finished)
            XCTAssertTrue(drained.operationReturnedBeforeFinish)
            XCTAssertEqual(drained.callbacks, phase == .nativeRead ? 0 : 1)
            if phase != .nativeRead {
                XCTAssertEqual(drained.requests, held.requests, "a cancelled/retired callback must not begin another native read")
                XCTAssertEqual(drained.change?.document, document)
                XCTAssertNil(drained.change?.operationID)
                XCTAssertEqual(drained.change?.origin, .nativeProvider)
                XCTAssertEqual(drained.change?.acknowledgementStrength, .nativeReadbackVerified)
            }
        }
    }
}

private enum ObservationSuspension: CaseIterable, Equatable, Sendable {
    case nativeRead, callback, retiringCallback
}

private enum ObservationOutcome: Equatable, Sendable {
    case returned, cancelled, retired, otherFailure
}

private enum ObservationRetirement: Error { case retired }

private actor ObservationSuspensionGate {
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

private actor ObservationLifetimeProbe {
    let phase: ObservationSuspension
    let gate: ObservationSuspensionGate
    private var requests = 0
    private var callbacks = 0
    private var change: UnifiedDocumentChange?
    private var didFinish = false
    private var operationReturned = false
    private var operationReturnedBeforeFinish = false

    init(phase: ObservationSuspension, gate: ObservationSuspensionGate) {
        self.phase = phase; self.gate = gate
    }

    func beforeRequest(method: String, path: [String]) async {
        requests += 1
        if phase == .nativeRead, method == "GET", path.last == "markdown", !operationReturned {
            await gate.suspend()
            operationReturned = true
        }
    }

    func receive(_ value: UnifiedDocumentChange) async throws {
        callbacks += 1; change = value
        if phase != .nativeRead {
            await gate.suspend()
            operationReturned = true
            if phase == .retiringCallback { throw ObservationRetirement.retired }
        }
    }

    func finished() {
        operationReturnedBeforeFinish = operationReturned
        didFinish = true
    }

    func snapshot() -> (requests: Int, callbacks: Int, change: UnifiedDocumentChange?,
                        finished: Bool, operationReturnedBeforeFinish: Bool) {
        (requests, callbacks, change, didFinish, operationReturnedBeforeFinish)
    }
}

/// The existing protocol fixture supplies all native shapes. This wrapper only
/// holds one read open to verify the caller's actual cancellation boundary.
private struct AwaitedObservationBackend: ManagedDocumentsBackend {
    let base: SDKFixtureBackend
    let probe: ObservationLifetimeProbe
    var accountID: String { base.accountID }
    var spaceID: String { base.spaceID }
    var engineStartedAt: String { base.engineStartedAt }
    var generation: UUID { base.generation }

    func validate() async throws { try await base.validate() }
    func request(method: String, path: [String], body: Data?) async throws -> Data {
        await probe.beforeRequest(method: method, path: path)
        return try await base.request(method: method, path: path, body: body)
    }
    func list(after: String?) async throws -> ManagedBackendPage { try await base.list(after: after) }
    func create(_ intent: UnifiedDocumentCreationIntent) async throws -> AnyManagedWorkspaceCreationReceipt {
        try await base.create(intent)
    }
    func creationRecovery(_ logicalID: UUID) async throws -> UnifiedCreationStatus {
        try await base.creationRecovery(logicalID)
    }
    func resumeOriginalCreation(_ intent: UnifiedDocumentCreationIntent) async throws -> AnyManagedWorkspaceCreationReceipt {
        try await base.resumeOriginalCreation(intent)
    }
    func pendingCreations() async throws -> [AnyManagedWorkspacePendingCreation] { try await base.pendingCreations() }
    func listAssets(objectID: String, after: String?) async throws -> UnifiedAssetPage {
        try await base.listAssets(objectID: objectID, after: after)
    }
    func attachAsset(objectID: String, ifVersion: String, mutationID: UUID, fileURL: URL,
                     name: String, mime: String, consent: Bool) async throws -> AnyManagedAssetReference {
        try await base.attachAsset(objectID: objectID, ifVersion: ifVersion, mutationID: mutationID,
                                   fileURL: fileURL, name: name, mime: mime, consent: consent)
    }
    func readAsset(_ asset: AnyManagedAssetReference) async throws -> Data { try await base.readAsset(asset) }
}
