import XCTest
import Combine
@testable import Anytype

/// Original-App regression. This executes the same native event publisher used
/// by the sidebar; a standalone Combine diagnostic is not this acceptance gate.
@MainActor
final class PinkhaSidebarUpdatePublisherTests: XCTestCase {
    func testPureSyncStatusCannotReplaceAPendingNativeBlockUpdate() {
        let subject = PassthroughSubject<[BaseDocumentUpdate], Never>()
        let block = BaseDocumentUpdate.block(blockId: "original-sidebar-fixture")
        let updated = expectation(description: "Native block invalidation survives the later status batch")
        updated.assertForOverFulfill = true
        var output: [[BaseDocumentUpdate]] = []
        var seeded = false
        let subscription = PinkhaSidebarUpdatePublisher.coalesced(subject.eraseToAnyPublisher())
            .sink { updates in
                XCTAssertTrue(Thread.isMainThread)
                output.append(updates)
                if updates == [.general], !seeded {
                    seeded = true
                    // Establish the real throttle window before queuing its
                    // pending update and the unrelated native status event.
                    // receiveOnMain retains the original asynchronous delivery.
                    subject.send([block])
                    subject.send([.syncStatus])
                }
                if updates == [block] { updated.fulfill() }
            }
        defer { subscription.cancel() }

        subject.send([.general])
        wait(for: [updated], timeout: 1)

        XCTAssertEqual(output, [[.general], [block]])
        XCTAssertFalse(output.contains { $0.contains(.syncStatus) })
    }
}
