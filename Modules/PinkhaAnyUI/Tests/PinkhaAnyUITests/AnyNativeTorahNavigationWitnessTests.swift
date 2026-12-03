#if canImport(UIKit)
import Testing
import UIKit
@testable import PinkhaAnyUI

@Suite @MainActor
struct AnyNativeTorahNavigationWitnessTests {
    @Test func actualSameWindowUnclippedViewHasItsOriginalFrame() {
        let window = UIWindow(frame: CGRect(x: 0, y: 0, width: 320, height: 640))
        window.isHidden = false
        defer { window.isHidden = true }
        let view = UIView(frame: CGRect(x: 20, y: 30, width: 120, height: 44))
        window.addSubview(view)
        #expect(AnyNativeTorahInspectorNavigation.visibleFrame(of: view, in: window) == view.frame)
    }

    @Test(arguments: [true, false])
    func hiddenOrTransparentOriginalAncestorHasNoWitness(hidden: Bool) {
        let window = UIWindow(frame: CGRect(x: 0, y: 0, width: 320, height: 640))
        window.isHidden = false
        defer { window.isHidden = true }
        let ancestor = UIView(frame: window.bounds)
        let view = UIView(frame: CGRect(x: 20, y: 30, width: 120, height: 44))
        window.addSubview(ancestor); ancestor.addSubview(view)
        if hidden { ancestor.isHidden = true } else { ancestor.alpha = 0 }
        #expect(AnyNativeTorahInspectorNavigation.visibleFrame(of: view, in: window) == nil)
    }

    @Test func partlyClippedOriginalRowHasNoWitness() {
        let window = UIWindow(frame: CGRect(x: 0, y: 0, width: 320, height: 640))
        window.isHidden = false
        defer { window.isHidden = true }
        let scroll = UIScrollView(frame: CGRect(x: 10, y: 10, width: 100, height: 100))
        scroll.clipsToBounds = true
        let view = UIView(frame: CGRect(x: 0, y: 80, width: 80, height: 44))
        window.addSubview(scroll); scroll.addSubview(view)
        #expect(AnyNativeTorahInspectorNavigation.visibleFrame(of: view, in: window) == nil)
    }

    @Test func originalRowInAnotherWindowCannotSatisfyRetainedWindow() {
        let first = UIWindow(frame: CGRect(x: 0, y: 0, width: 320, height: 640))
        let second = UIWindow(frame: first.frame)
        first.isHidden = false; second.isHidden = false
        defer { first.isHidden = true; second.isHidden = true }
        let view = UIView(frame: CGRect(x: 20, y: 30, width: 120, height: 44))
        first.addSubview(view)
        #expect(AnyNativeTorahInspectorNavigation.visibleFrame(of: view, in: first) != nil)
        second.addSubview(view)
        #expect(AnyNativeTorahInspectorNavigation.visibleFrame(of: view, in: first) == nil)
    }
}
#endif
