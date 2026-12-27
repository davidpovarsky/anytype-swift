import Foundation
import HanlinHostContracts
import HanlinPlatformContracts
import XCTest
@testable import PinkhaHanlinCore

final class PinkhaHanlinReadContinuityTests: XCTestCase {
    @MainActor
    func testAuthorizedPresentationContinuesReadingWithOriginalReceipts() async throws {
        let access = try ReadAccess()
        let adapter = try PinkhaHanlinHostAdapter(access: access)
        let catalog = try await adapter.catalog(for: access.session.context)
        let route = try XCTUnwrap(catalog.tools.first?.route)
        let run = UUID()

        func invocation(_ step: Int) throws -> HanlinHostInvocation {
            let id = try HanlinToolInvocationID(validating: UUID().uuidString.lowercased())
            return .init(request: .init(id: id, logicalToolID: route.logicalToolID,
                aliasUsed: route.alias, descriptorRevision: route.descriptorRevision,
                routingTableRevision: catalog.revision, arguments: .object([:]),
                origin: .assistantModel, idempotencyKey: id.rawValue,
                deadline: Date().addingTimeInterval(5),
                limits: try .init(timeoutMilliseconds: 5_000, maximumOutputBytes: 4_096)),
                session: access.session, runID: run, step: step,
                providerCallID: "read-\(step)", writeGuarantee: .readOnly)
        }

        let first = try invocation(0)
        for step in 0..<300 {
            let call = step == 0 ? first : try invocation(step)
            let result = try await adapter.execute(call) { _ in }
            XCTAssertEqual(result.effectState, .confirmedNoEffect)
            guard case .completed(let contents) = result.result.outcome else {
                return XCTFail("Read \(step) did not return the authorized source")
            }
            XCTAssertEqual(contents.count, 1)
        }
        XCTAssertEqual(access.readCount, 300)
        let firstReceipt = try XCTUnwrap(adapter.receipt(for: first.request.id))
        XCTAssertEqual(firstReceipt.context, first.session.context)
        XCTAssertEqual(firstReceipt.result.invocationID, first.request.id)
        guard case .completed(let contents) = firstReceipt.result.outcome else {
            return XCTFail("Original success receipt was lost")
        }
        XCTAssertTrue(contents.isEmpty)

        do {
            _ = try await adapter.execute(first) { _ in }
            XCTFail("Duplicate re-executed")
        } catch HanlinHostError.duplicateInvocation {}
        XCTAssertEqual(access.readCount, 300)

        let cancelled = try invocation(300)
        await adapter.cancel(cancelled.request.id)
        do {
            _ = try await adapter.execute(cancelled) { _ in }
            XCTFail("Cancelled invocation re-executed")
        } catch HanlinHostError.cancelled {}
        XCTAssertEqual(adapter.receipt(for: cancelled.request.id)?.effectState, .notDispatched)
        XCTAssertEqual(access.readCount, 300)

        access.authorized = false
        let denied = try await adapter.execute(invocation(301)) { _ in }
        XCTAssertEqual(denied.effectState, .notDispatched)
        XCTAssertEqual(access.readCount, 300)
    }
}

@MainActor
private final class ReadAccess: PinkhaHanlinHostAccess {
    let session: HanlinHostSession
    var readCount = 0
    var authorized = true

    init() throws {
        session = .init(conversationID: UUID(), context: .init(
            namespace: try .init(app: "anytype", account: "account", workspace: "space", space: "space"),
            sceneID: UUID(), generation: UUID(), objectReference: "document",
            selectionReferences: ["selected"], sourceRevision: "revision"))
    }

    func validate(_ context: HanlinHostContext) throws {
        guard context == session.context else { throw HanlinHostError.staleContext }
        guard authorized else { throw HanlinHostError.denied }
    }

    func validateRead(_ context: HanlinHostContext) throws {
        try validate(context)
    }

    func read(_ context: HanlinHostContext) async throws -> PinkhaHanlinTextSnapshot {
        try validateRead(context)
        readCount += 1
        return .init(objectReference: "document", spaceReference: "space", sourceRevision: "revision",
                     title: "כותרת", blocks: [.init(reference: "selected", text: "תורה")],
                     coverage: "selectedTextBlocksOnly")
    }

    func navigate(_ destination: HanlinHostDestination) throws -> HanlinHostNavigationResult {
        throw HanlinHostError.denied
    }
}
