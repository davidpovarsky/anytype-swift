import Foundation
import XCTest
@testable import UnifiedDocumentsSDK

@MainActor
final class LocalChangeBusLifetimeTests: XCTestCase {
    func testFinalAdapterReleaseDrainsBothLocalChangeStreams() async throws {
        let backend = SDKFixtureBackend()
        await backend.state.configure(unified: true)
        var adapter: ManagedDocumentsAdapter? = try .init(backend: backend, workspaceID: "workspace")
        var lastOwner = adapter
        weak var bus = adapter?.localEvents
        let first = try await XCTUnwrap(adapter).localChanges()
        let second = try await XCTUnwrap(adapter).localChanges()

        adapter = nil
        XCTAssertNotNil(bus)
        let operation = UUID()
        try await publish(using: XCTUnwrap(lastOwner), operation: operation)
        lastOwner = nil
        XCTAssertNil(bus)

        async let firstEvents = completedOperations(in: first)
        async let secondEvents = completedOperations(in: second)
        let (firstOperations, secondOperations) = await (firstEvents, secondEvents)
        XCTAssertEqual(firstOperations, [operation])
        XCTAssertEqual(secondOperations, [operation])
    }

    private func publish(using adapter: ManagedDocumentsAdapter, operation: UUID) async throws {
        let document = try await adapter.resolve(nativeObjectID: "object")
        let original = try await adapter.read(document)
        let edit = try adapter.prepareTextEdit(in: original, blockID: "p", text: "local event", operationID: operation)
        _ = try await adapter.apply(edit)
    }

    private func completedOperations(in stream: AsyncStream<UnifiedDocumentChange>) async -> [UUID]? {
        await withTaskGroup(of: [UUID]?.self) { group in
            group.addTask {
                var operations: [UUID] = []
                for await change in stream {
                    guard let operation = change.operationID else { return nil }
                    operations.append(operation)
                }
                return operations
            }
            group.addTask {
                try? await Task.sleep(for: .seconds(2))
                return nil
            }
            let result = await group.next() ?? nil
            group.cancelAll()
            return result
        }
    }
}
