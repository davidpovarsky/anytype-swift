#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import UIKit
import XCTest
@testable import PinkhaAnyOriginalEditor

/// Original UIKit component fixtures for the NEW prepared presentation branch.
/// These do not establish a native read, mounted editor, signed host or PDF UI.
@MainActor
final class ManagedAnyMediaPresentationTests: XCTestCase {
    func testOriginalFileViewDisplaysExactPreparedMetadataAndClearsOnUnavailable() {
        let view = BlockFileView(frame: .zero)
        view.semanticContentAttribute = .forceRightToLeft
        let firstName = "מָקוֹר-e\u{0301}.pdf"
        view.update(with: BlockFileConfiguration(prepared: .init(
            name: firstName, mime: "application/pdf", sizeInBytes: 32769)))
        XCTAssertEqual(Data(view.titleView.text!.utf8), Data(firstName.utf8))
        XCTAssertNotNil(view.imageView.image)
        XCTAssertEqual(view.sizeView.text,
            ByteCountFormatter.fileFormatter.string(fromByteCount: 32769))

        view.update(with: BlockFileConfiguration(prepared: .init(
            name: "קובץ-é.txt", mime: "text/plain", sizeInBytes: 0)))
        XCTAssertEqual(Data(view.titleView.text!.utf8), Data("קובץ-é.txt".utf8))

        view.update(with: BlockFileConfiguration(prepared: nil))
        XCTAssertNil(view.titleView.text)
        XCTAssertNil(view.sizeView.text)
        XCTAssertNil(view.imageView.image)
    }

    func testOriginalImageViewUsesDirectPreparedImageAndClearsReusedContent() throws {
        let view = BlockImageContentView(frame: .zero)
        let first = try XCTUnwrap(UIImage(systemName: "photo"))
        let second = try XCTUnwrap(UIImage(systemName: "doc"))
        func configuration(_ image: EditorPreparedImagePresentation) -> BlockImageConfiguration {
            .init(blockId: "native-block-not-a-heart-file", maxWidth: 320,
                  alignment: .right, preparedImage: image, imageViewTapHandler: { _ in })
        }

        view.update(with: configuration(.image(first)))
        let imageView = try XCTUnwrap(view.subviews.compactMap { $0 as? UIImageView }.first)
        XCTAssertTrue(imageView.image === first)
        view.update(with: configuration(.image(second)))
        XCTAssertTrue(imageView.image === second)
        view.update(with: configuration(.unavailable))
        XCTAssertNil(imageView.image)
    }

    // Exercise the retained target of a late downloader/animation callback.
    // This is a UIKit ownership fixture, not a live Kingfisher network test.
    func testRetiredDownloaderViewCannotReplacePreparedOrUnavailablePixels() throws {
        let view = BlockImageContentView(frame: .zero)
        let retired = try XCTUnwrap(view.subviews.compactMap { $0 as? UIImageView }.first)
        let old = try XCTUnwrap(UIImage(systemName: "doc"))
        let prepared = try XCTUnwrap(UIImage(systemName: "photo"))
        retired.image = old
        func configuration(_ image: EditorPreparedImagePresentation) -> BlockImageConfiguration {
            .init(blockId: "native-block-not-a-heart-file", maxWidth: 320,
                  alignment: .right, preparedImage: image, imageViewTapHandler: { _ in })
        }

        view.update(with: configuration(.image(prepared)))
        let current = try XCTUnwrap(view.subviews.compactMap { $0 as? UIImageView }.first)
        XCTAssertFalse(current === retired)
        XCTAssertNil(retired.superview)
        XCTAssertTrue(retired.isHidden)
        retired.image = old
        retired.alpha = 0
        XCTAssertTrue(current.image === prepared)
        XCTAssertEqual(current.alpha, 1)

        view.update(with: configuration(.unavailable))
        retired.image = old
        XCTAssertNil(current.image)
        XCTAssertTrue(current.superview === view)
    }
}
#endif
