#if PINKHA_MANAGED_ORIGINAL_EDITOR && PINKHA_NATIVE_T2_AUTHORIZED_READ_V1
import Foundation
import Combine
import UIKit
import SwiftProtobuf
import XCTest
import ProtobufMessages
@testable import PinkhaAnyOriginalEditor

/// Passive original-event, row-selection and lifetime component coverage.
/// No Full token, native Apply, signed record, coordinator authority or loaded
/// account fixture is constructed here. All six authored methods are NOT_RUN.
@MainActor
final class HeartOriginalTableEditorTests: XCTestCase {
    func testOriginalResponseBytesAndModelMustAgreeWithoutDroppingUnknownFields() throws {
        let lifetime = EditorDocumentWriteLifetime()
        var event = Anytype_ResponseEvent(); event.contextID = "original-object"
        let raw = try event.serializedData() + Data([0xB8, 0x3E, 0x01])
        let withUnknown = try Anytype_ResponseEvent(serializedBytes: raw)
        let publication = try makePublication(lifetime: lifetime, event: withUnknown, bytes: raw)
        XCTAssertEqual(publication.originalBytes, raw)
        XCTAssertThrowsError(try makePublication(lifetime: lifetime, event: event, bytes: raw),
            "An otherwise matching known model cannot drop original unknown fields")
        var wrong = withUnknown; wrong.contextID = "other-object"
        publication.retainContext(for: wrong)
        XCTAssertNil(publication.withCurrentDocumentState(spaceID: "original-space", objectID: "original-object") { 1 })
        XCTAssertEqual(publication.originalBytes, raw, "Refusal retains the original wire DATA")
    }

    func testSynchronousSubscriberRetirementPreventsSubsequentEventPublication() throws {
        let lifetime = EditorDocumentWriteLifetime()
        let publication = try makePublication(lifetime: lifetime)
        let first = PassthroughSubject<Int, Never>()
        let second = PassthroughSubject<Int, Never>()
        var observed: [Int] = []
        let a = first.sink { value in observed.append(value); lifetime.markUnavailable() }
        let b = second.sink { observed.append($0) }
        let entered = publication.withCurrentMainDelivery(spaceID: "original-space", objectID: "original-object") {
            first.send(1)
            // This is the production passive gate used between original
            // publication stages, not a replacement event delivery helper.
            publication.withCurrentMainDelivery(spaceID: "original-space", objectID: "original-object") {
                second.send(2)
            }
        }
        XCTAssertTrue(entered)
        XCTAssertEqual(observed, [1])
        XCTAssertThrowsError(try publication.validateForOffer())
        withExtendedLifetime((a, b)) {}
    }

    func testCombineQueuedDeliveryRetainsContextAndRefusesAfterRevocation() async throws {
        let lifetime = EditorDocumentWriteLifetime()
        let publication = try makePublication(lifetime: lifetime)
        let source = PassthroughSubject<Int, Never>()
        var received: [Int] = []
        let subscription = source.pinkhaSinkHeartTableUpdates(spaceID: "original-space", objectID: "original-object",
            mountedOwnerIsCurrent: { true }, receiveValue: { received.append($0) })
        EditorHeartTableEventPublication.$current.withValue(publication) { source.send(1) }
        lifetime.markUnavailable()
        let drained = expectation(description: "Earlier original main queue delivery has completed")
        DispatchQueue.main.async { drained.fulfill() }
        await fulfillment(of: [drained], timeout: 2)
        XCTAssertTrue(received.isEmpty)
        withExtendedLifetime(subscription) {}
    }

    func testOrdinaryEmissionKeepsItsSinkAndMountedEventKeepsPassiveContext() async throws {
        let lifetime = EditorDocumentWriteLifetime()
        let publication = try makePublication(lifetime: lifetime)
        let source = PassthroughSubject<Int, Never>()
        var values: [Int] = []
        var contexts: [EditorHeartTableEventPublication?] = []
        let subscription = source.pinkhaSinkHeartTableUpdates(spaceID: "original-space", objectID: "original-object",
            mountedOwnerIsCurrent: { true }, receiveValue: {
                values.append($0); contexts.append(EditorHeartTableEventPublication.current)
            })
        source.send(1)
        EditorHeartTableEventPublication.$current.withValue(publication) { source.send(2) }
        let drained = expectation(description: "Original main deliveries completed")
        DispatchQueue.main.async { drained.fulfill() }
        await fulfillment(of: [drained], timeout: 2)
        XCTAssertEqual(values, [1, 2])
        XCTAssertEqual(contexts.count, 2)
        XCTAssertNil(contexts.first ?? nil)
        XCTAssertTrue(contexts.last.flatMap { $0 } === publication)
        XCTAssertFalse(publication.withCurrentMainDelivery(spaceID: "wrong-space", objectID: "original-object") {
            XCTFail("A matching object does not cross its original Space")
        })
        withExtendedLifetime(subscription) {}
    }

    func testAlreadyAdmittedConversionKeepsRealLifetimeLeaseUntilActualReturn() async throws {
        let lifetime = EditorDocumentWriteLifetime()
        let publication = try makePublication(lifetime: lifetime)
        let entered = expectation(description: "Original conversion admitted")
        let drainStarted = expectation(description: "Actual lifetime drain began")
        let bodyReturned = expectation(description: "Admitted conversion returned")
        let release = DispatchSemaphore(value: 0)
        let trace = HeartEventTrace()
        DispatchQueue.global().async {
            let result = publication.withCurrentDocumentState(spaceID: "original-space", objectID: "original-object") {
                trace.append("entered"); entered.fulfill()
                let released = release.wait(timeout: .now() + 5) == .success
                trace.append("body-returned")
                return released
            }
            trace.append(result == true ? "returned-original-value" : "refused-or-timeout")
            bodyReturned.fulfill()
        }
        await fulfillment(of: [entered], timeout: 2)
        let closing = lifetime.beginClosing()
        XCTAssertNil(lifetime.token())
        XCTAssertNil(publication.withCurrentDocumentState(spaceID: "original-space", objectID: "original-object") { 2 })
        let drain = Task {
            drainStarted.fulfill()
            await lifetime.waitForOperationsToDrain()
            trace.append("drained")
        }
        await fulfillment(of: [drainStarted], timeout: 2)
        release.signal()
        await fulfillment(of: [bodyReturned], timeout: 2)
        await drain.value
        let rows = trace.values
        XCTAssertTrue(rows.contains("returned-original-value"))
        XCTAssertLessThan(try XCTUnwrap(rows.firstIndex(of: "body-returned")),
                          try XCTUnwrap(rows.firstIndex(of: "drained")))
        closing.cancel()
        XCTAssertThrowsError(try publication.validateForOffer(), "A completed close lease cannot revive old event custody")
    }

    func testHeaderSelectionUsesOneOriginalRowAndRefusesMissingOrMixedRows() throws {
        let cells: [[ComputedTable.Cell]] = [
            [.init(rowId: "real-row-A", columnId: "real-col-A", isHeaderRow: false, blockInformation: nil),
             .init(rowId: "real-row-A", columnId: "real-col-B", isHeaderRow: false, blockInformation: nil)],
            [.init(rowId: "real-row-B", columnId: "real-col-A", isHeaderRow: true, blockInformation: nil)]
        ]
        let selected = [IndexPath(row: 0, section: 0), IndexPath(row: 1, section: 0)]
        let row = try XCTUnwrap(SimpleTableSelectionOptionHandler.originalSingleRow(selected: selected, cells: cells))
        XCTAssertEqual(row.id, "real-row-A")
        XCTAssertFalse(row.isHeader)
        XCTAssertNotEqual(row.id, cells[0][0].blockId, "Computed cell IDs never replace the original row identity")
        XCTAssertNil(SimpleTableSelectionOptionHandler.originalSingleRow(selected: [], cells: cells))
        XCTAssertNil(SimpleTableSelectionOptionHandler.originalSingleRow(selected: [IndexPath(row: 2, section: 0)], cells: cells))
        XCTAssertNil(SimpleTableSelectionOptionHandler.originalSingleRow(selected: [IndexPath(row: 0, section: 3)], cells: cells))
        XCTAssertNil(SimpleTableSelectionOptionHandler.originalSingleRow(
            selected: [IndexPath(row: 0, section: 0), IndexPath(row: 0, section: 1)], cells: cells))
        let inconsistent: [[ComputedTable.Cell]] = [[cells[0][0],
            .init(rowId: "real-row-A", columnId: "real-col-B", isHeaderRow: true, blockInformation: nil)]]
        XCTAssertNil(SimpleTableSelectionOptionHandler.originalSingleRow(selected: selected, cells: inconsistent))
    }

    private func makePublication(lifetime: EditorDocumentWriteLifetime,
                                 event: Anytype_ResponseEvent? = nil, bytes: Data? = nil) throws
        -> EditorHeartTableEventPublication {
        var actual = event ?? Anytype_ResponseEvent()
        if event == nil { actual.contextID = "original-object" }
        let raw = try bytes ?? actual.serializedData()
        return try EditorHeartTableEventPublication(originalBytes: raw, originalEvent: actual,
            spaceID: "original-space", objectID: "original-object",
            captures: [EditorDocumentWriteCapture(lifetime)], mountedOwnerIsCurrent: { true })
    }
}

private final class HeartEventTrace: @unchecked Sendable {
    private let lock = NSLock()
    private var rows: [String] = []
    func append(_ row: String) { lock.lock(); rows.append(row); lock.unlock() }
    var values: [String] { lock.lock(); defer { lock.unlock() }; return rows }
}
#endif
