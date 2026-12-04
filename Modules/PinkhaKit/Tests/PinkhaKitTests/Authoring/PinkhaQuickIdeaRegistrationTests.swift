import Foundation
import XCTest
@testable import PinkhaKit

@MainActor
final class PinkhaQuickIdeaRegistrationTests: XCTestCase {
    func testFailedRegistrationRetainsExactPublishedIdentityForExplicitRetry() async {
        let objectID = "published-e\u{301}"
        let spaceID = "space-\u{e9}"
        let registration = PinkhaQuickIdeaRegistration(objectID: objectID, spaceID: spaceID)
        let recorder = RegistrationRecorder()

        let failed = await registration.register { objectID, spaceID in
            recorder.identities.append([objectID, spaceID])
            throw RegistrationFailure.unavailable
        }
        XCTAssertFalse(failed)
        XCTAssertEqual(registration.state, .needsRetry)
        XCTAssertTrue(registration.requiresRegistration)
        XCTAssertEqual(Data(registration.objectID.utf8), Data(objectID.utf8))
        XCTAssertEqual(Data(registration.spaceID.utf8), Data(spaceID.utf8))
        XCTAssertEqual(recorder.identities.count, 1)

        let retried = await registration.register { objectID, spaceID in
            recorder.identities.append([objectID, spaceID])
        }
        XCTAssertTrue(retried)
        XCTAssertEqual(registration.state, .registered)
        XCTAssertFalse(registration.requiresRegistration)
        XCTAssertEqual(recorder.identities.count, 2)
        for identity in recorder.identities {
            XCTAssertEqual(identity.map { Data($0.utf8) }, [Data(objectID.utf8), Data(spaceID.utf8)])
        }
    }

    func testConcurrentRegistrationDoesNotStartAnotherWriteOrAcknowledgePendingWork() async {
        let registration = PinkhaQuickIdeaRegistration(objectID: "published", spaceID: "space")
        let gate = RegistrationGate()
        let first = Task { @MainActor in
            await registration.register { objectID, spaceID in
                try await gate.perform(objectID, spaceID)
            }
        }
        await gate.waitUntilStarted()
        XCTAssertEqual(registration.state, .registering)
        XCTAssertTrue(registration.requiresRegistration)

        let concurrent = await registration.register { objectID, spaceID in
            try await gate.perform(objectID, spaceID)
        }
        XCTAssertFalse(concurrent)
        XCTAssertEqual(gate.identities.count, 1)
        XCTAssertEqual(registration.state, .registering)

        gate.finish(.success(()))
        let acknowledged = await first.value
        XCTAssertTrue(acknowledged)
        XCTAssertEqual(registration.state, .registered)
        let alreadyRegistered = await registration.register { objectID, spaceID in
            try await gate.perform(objectID, spaceID)
        }
        XCTAssertTrue(alreadyRegistered)
        XCTAssertEqual(gate.identities.count, 1)
    }

    func testCancellationFailurePreservesPublishedIdentityAndAllowsExplicitRetry() async {
        let registration = PinkhaQuickIdeaRegistration(objectID: "published", spaceID: "space")
        let gate = RegistrationGate()
        let attempt = Task { @MainActor in
            await registration.register { objectID, spaceID in
                try await gate.perform(objectID, spaceID)
            }
        }
        await gate.waitUntilStarted()
        attempt.cancel()
        gate.finish(.failure(CancellationError()))
        let acknowledged = await attempt.value
        XCTAssertFalse(acknowledged)
        XCTAssertEqual(registration.state, .needsRetry)
        XCTAssertTrue(registration.requiresRegistration)
        XCTAssertEqual(registration.objectID, "published")
        XCTAssertEqual(registration.spaceID, "space")

        let recorder = RegistrationRecorder()
        let retried = await registration.register { objectID, spaceID in
            recorder.identities.append([objectID, spaceID])
        }
        XCTAssertTrue(retried)
        XCTAssertEqual(recorder.identities, [["published", "space"]])
    }

    func testCancellationBeforeDispatchDoesNotCallRegistration() async {
        let registration = PinkhaQuickIdeaRegistration(objectID: "published", spaceID: "space")
        let recorder = RegistrationRecorder()
        let attempt = Task { @MainActor in
            withUnsafeCurrentTask { $0?.cancel() }
            return await registration.register { objectID, spaceID in
                recorder.identities.append([objectID, spaceID])
            }
        }
        let acknowledged = await attempt.value
        XCTAssertFalse(acknowledged)
        XCTAssertTrue(recorder.identities.isEmpty)
        XCTAssertEqual(registration.state, .needsRetry)
        XCTAssertTrue(registration.requiresRegistration)
    }

    func testReceivedAcknowledgementSurvivesCancellationAfterDispatch() async {
        let registration = PinkhaQuickIdeaRegistration(objectID: "published", spaceID: "space")
        let gate = RegistrationGate()
        let attempt = Task { @MainActor in
            await registration.register { objectID, spaceID in
                try await gate.perform(objectID, spaceID)
            }
        }
        await gate.waitUntilStarted()
        attempt.cancel()
        // The original operation has still acknowledged its durable write.
        gate.finish(.success(()))
        let acknowledged = await attempt.value
        XCTAssertTrue(acknowledged)
        XCTAssertEqual(registration.state, .registered)
        XCTAssertFalse(registration.requiresRegistration)
        XCTAssertEqual(gate.identities, [["published", "space"]])
    }
}

private enum RegistrationFailure: Error {
    case unavailable
    case duplicate
}

@MainActor
private final class RegistrationRecorder {
    var identities: [[String]] = []
}

/// Suspends the actual production registration callback, not a replacement
/// native owner, publisher, metadata store or SDK.
@MainActor
private final class RegistrationGate {
    private(set) var identities: [[String]] = []
    private var completion: CheckedContinuation<Void, any Error>?
    private var started: CheckedContinuation<Void, Never>?

    func perform(_ objectID: String, _ spaceID: String) async throws {
        identities.append([objectID, spaceID])
        guard completion == nil else { throw RegistrationFailure.duplicate }
        try await withCheckedThrowingContinuation { continuation in
            completion = continuation
            started?.resume()
            started = nil
        }
    }

    func waitUntilStarted() async {
        guard identities.isEmpty else { return }
        await withCheckedContinuation { started = $0 }
    }

    func finish(_ result: Result<Void, any Error>) {
        precondition(completion != nil)
        let continuation = completion
        completion = nil
        continuation?.resume(with: result)
    }
}
