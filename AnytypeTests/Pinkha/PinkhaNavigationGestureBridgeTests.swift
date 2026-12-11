import Testing
import SwiftUI
import UIKit
@testable import Anytype

@Suite("Pinkha navigation gesture bridge", .serialized)
@MainActor
struct PinkhaNavigationGestureBridgeTests {
    @Test("Application direction and observer setup preserve UIKit's public recognizers and delegates")
    func applicationDirectionPreservesOriginalRecognizers() throws {
        let controller = FullScreenSwipeNavigationController()
        controller.loadViewIfNeeded()
        controller.setViewControllers([UIViewController(), UIViewController()], animated: false)

        let recognizers = try systemRecognizers(in: controller)
        let originalDelegates = recognizers.map(\.delegate)
        let originalEnabled = recognizers.map(\.isEnabled)
        let originalIdentities = Set((controller.view.gestureRecognizers ?? []).map(ObjectIdentifier.init))
        for recognizer in recognizers {
            #expect(recognizer.delegate != nil, "UIKit must retain ownership of gesture eligibility")
            #expect(recognizer.delegate !== controller)
            #expect(controller.view.gestureRecognizers?.contains { $0 === recognizer } == true)
        }

        controller.setupFullScreenSwipe()
        controller.setupFullScreenSwipe()
        #expect(Set((controller.view.gestureRecognizers ?? []).map(ObjectIdentifier.init)) == originalIdentities,
                "Observing native gestures must not install a competing full-screen recognizer")

        PinkhaNavigationGestureBridge.update(
            controller: controller,
            layoutDirection: .rightToLeft
        )

        #expect(controller.view.semanticContentAttribute == .forceRightToLeft)
        #expect(controller.view.effectiveUserInterfaceLayoutDirection == .rightToLeft)
        for (index, recognizer) in recognizers.enumerated() {
            #expect(recognizer.isEnabled == originalEnabled[index])
            #expect(recognizer.delegate === originalDelegates[index])
            #expect(try systemRecognizers(in: controller)[index] === recognizer)
        }

        PinkhaNavigationGestureBridge.update(
            controller: controller,
            layoutDirection: .leftToRight
        )

        #expect(controller.view.semanticContentAttribute == .forceLeftToRight)
        #expect(controller.view.effectiveUserInterfaceLayoutDirection == .leftToRight)
        for (index, recognizer) in recognizers.enumerated() {
            #expect(recognizer.isEnabled == originalEnabled[index])
            #expect(recognizer.delegate === originalDelegates[index])
            #expect(try systemRecognizers(in: controller)[index] === recognizer)
        }
    }

    @Test("Native hidden-bar stack changes retain UIKit's ownership of gesture eligibility")
    func liveStackAndDirectionDecideEligibility() throws {
        let controller = FullScreenSwipeNavigationController()
        controller.setNavigationBarHidden(true, animated: false)
        controller.loadViewIfNeeded()
        let root = UIViewController()
        controller.setViewControllers([root], animated: false)
        let recognizers = try systemRecognizers(in: controller)
        let delegates = recognizers.map(\.delegate)

        // This checks real UIKit stack/ownership behavior. Touch-driven cancellation
        // and completion remain in the unchanged application acceptance journey.
        for direction in [LayoutDirection.leftToRight, .rightToLeft] {
            PinkhaNavigationGestureBridge.update(controller: controller, layoutDirection: direction)
            #expect(controller.popViewController(animated: false) == nil)
            let destination = UIViewController()
            controller.pushViewController(destination, animated: false)
            #expect(controller.topViewController === destination)
            #expect(controller.viewControllers.count == 2)
            #expect(controller.isNavigationBarHidden)
            for (index, recognizer) in recognizers.enumerated() {
                #expect(try systemRecognizers(in: controller)[index] === recognizer)
                #expect(recognizer.delegate != nil)
                #expect(recognizer.delegate === delegates[index])
                #expect(recognizer.delegate !== controller)
            }
            #expect(controller.popViewController(animated: false) === destination)
            #expect(controller.topViewController === root)
            #expect(controller.viewControllers.count == 1)
        }
    }

    @Test("Progress follows effective application direction without document gates")
    func progressFollowsEffectiveDirection() {
        let controller = FullScreenSwipeNavigationController()
        controller.loadViewIfNeeded()

        PinkhaNavigationGestureBridge.update(
            controller: controller,
            layoutDirection: .leftToRight
        )
        #expect(PinkhaNavigationGestureBridge.normalizedProgress(
            controller: controller,
            translationX: 80,
            containerWidth: 320
        ) == 0.25)

        PinkhaNavigationGestureBridge.update(
            controller: controller,
            layoutDirection: .rightToLeft
        )
        #expect(PinkhaNavigationGestureBridge.normalizedProgress(
            controller: controller,
            translationX: -80,
            containerWidth: 320
        ) == 0.25)
    }

    private func systemRecognizers(
        in controller: FullScreenSwipeNavigationController
    ) throws -> [UIGestureRecognizer] {
        var recognizers = [try #require(controller.interactivePopGestureRecognizer)]
        if #available(iOS 26.0, *) {
            let content = try #require(controller.interactiveContentPopGestureRecognizer)
            #expect(content !== recognizers[0])
            recognizers.append(content)
        }
        return recognizers
    }
}
