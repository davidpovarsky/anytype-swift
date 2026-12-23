import XCTest
@testable import Anytype

@MainActor
final class PinkhaBlockFlashViewTests: XCTestCase {
    func testFlashStaysBehindRowsAndNeverTakesTouches() {
        let collection = makeCollection()
        let row = UIView(frame: CGRect(x: 0, y: 40, width: 300, height: 30))
        collection.addSubview(row)
        let flash = PinkhaBlockFlashView.show(frame: row.frame, in: collection)
        XCTAssertEqual(flash.frame, row.frame)
        XCTAssertFalse(flash.isUserInteractionEnabled)
        XCTAssertEqual(flash.backgroundColor, .Background.Chat.bubbleFlash)
        let order = collection.subviews
        XCTAssertLessThan(order.firstIndex(of: flash)!, order.firstIndex(of: row)!)
    }

    func testRepeatedTapKeepsOneFlashAndItDisappears() async throws {
        let collection = makeCollection()
        PinkhaBlockFlashView.show(frame: CGRect(x: 0, y: 0, width: 300, height: 30), in: collection)
        weak var last = PinkhaBlockFlashView.show(frame: CGRect(x: 0, y: 60, width: 300, height: 30), in: collection)
        XCTAssertEqual(flashes(in: collection).count, 1)
        XCTAssertEqual(last?.frame.minY, 60)
        try await Task.sleep(for: .seconds(2))
        XCTAssertTrue(flashes(in: collection).isEmpty)
    }

    private func flashes(in collection: UICollectionView) -> [UIView] {
        collection.subviews.filter { $0 is PinkhaBlockFlashView }
    }

    private func makeCollection() -> UICollectionView {
        UICollectionView(frame: CGRect(x: 0, y: 0, width: 300, height: 400),
                         collectionViewLayout: UICollectionViewFlowLayout())
    }
}
