#if canImport(UIKit)
import UIKit
import XCTest
@testable import PinkhaAnyUI

@MainActor
final class AnyStructuralUIKitBoundaryTests: XCTestCase {
    func testReturnAndLeadingBackspaceUseOptionalBoundariesWithoutLocalMutation() {
        let input = AnyNativeTextView(); input.text = "אב 🌱"
        var returns = 0, backspaces = 0
        input.onPlainReturn = { returns += 1; return true }
        input.onPlainBackspace = { backspaces += 1; return true }
        input.selectedRange = NSRange(location: input.text.utf16.count, length: 0)
        input.insertText("\n")
        XCTAssertEqual(returns, 1); XCTAssertEqual(input.text, "אב 🌱")
        input.selectedRange = NSRange(location: 0, length: 0); input.deleteBackward()
        XCTAssertEqual(backspaces, 1); XCTAssertEqual(input.text, "אב 🌱")
        input.selectedRange = NSRange(location: 1, length: 0); input.deleteBackward()
        XCTAssertEqual(backspaces, 1, "ordinary non-boundary deletion remains UIKit-owned")
    }

    func testMarkedCompositionNeverDispatchesAStructuralBoundary() {
        let input = AnyNativeTextView(); input.text = "ש"; input.selectedRange = NSRange(location: 1, length: 0)
        var boundaries = 0, proposals = 0, captures = 0
        input.onPlainReturn = { boundaries += 1; return true }
        input.onPlainBackspace = { boundaries += 1; return true }
        input.onMarkedBegin = { _ in true }
        input.onMarkedProposal = { _, _, _ in proposals += 1; return true }
        input.onMarkedChanged = { _ in captures += 1 }
        input.onMarkedEnd = { _, _ in }
        input.setMarkedText("ָ", selectedRange: NSRange(location: 1, length: 0))
        XCTAssertTrue(input.isComposingMarkedText)
        input.deleteBackward()
        XCTAssertEqual(boundaries, 0)
        input.captureCompositionForRecovery()
        XCTAssertFalse(input.isComposingMarkedText)
        XCTAssertGreaterThan(proposals, 0); XCTAssertGreaterThan(captures, 0)
    }

    func testUnregisteredOrdinaryTextViewKeepsItsOriginalReturnBehavior() {
        let input = AnyNativeTextView(); input.text = "text"; input.selectedRange = NSRange(location: 4, length: 0)
        input.insertText("\n")
        XCTAssertEqual(input.text, "text\n")
        XCTAssertNil(input.onPlainReturn); XCTAssertNil(input.onPlainBackspace)
    }
}
#endif
