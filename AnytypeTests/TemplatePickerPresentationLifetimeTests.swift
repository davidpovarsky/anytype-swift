import XCTest
import Foundation
import UIKit
import SwiftUI
import Services
@testable import Anytype

@MainActor
final class TemplatePickerPresentationLifetimeTests: XCTestCase {
    func testUnpresentedHostCannotAuthorizeReadOrDismiss() async {
        let h = TemplateFixtureHarness()
        h.model.presentationDidAppear(expectedModel: h.model.identity)
        XCTAssertFalse(h.lifetime.mayRead)
        XCTAssertFalse(h.lifetime.mayAct)
        h.model.onCloseButtonTap()
        XCTAssertFalse(h.lifetime.close())
        XCTAssertEqual(h.dismissals, 0)
        h.startReader()
        _ = await templateEventually { h.returnedReaders == 1 }
        XCTAssertTrue(h.service.starts.isEmpty)
        await h.stopAndAssert()
    }

    func testDifferentHostLifecycleCallbacksCannotReplaceTheCapturedHost() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        let other = UIViewController()
        h.lifetime.attach(other)
        h.lifetime.hostWillDisappear(other)
        h.lifetime.hostDidDisappear(other)
        h.lifetime.hostDidAppear(other)
        XCTAssertTrue(h.lifetime.mayAct)
        XCTAssertFalse(h.lifetime.isRetired)
        XCTAssertTrue(h.presenter.presentedViewController === h.host)
        await h.stopAndAssert()
    }

    func testOriginalDismissReceiptIsUsedOnlyForItsExactCurrentHost() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        h.model.onCloseButtonTap()
        XCTAssertEqual(h.output.closes, 1)
        XCTAssertEqual(h.dismissals, 1)
        XCTAssertTrue(h.lifetime.isRetired)
        h.model.onCloseButtonTap()
        XCTAssertEqual(h.dismissals, 1)
        await h.stopAndAssert()
    }

    func testForeignPresentedChildBlocksTheCloseCallback() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        let cover = await h.cover()
        h.model.onCloseButtonTap()
        XCTAssertEqual(h.output.closes, 0)
        XCTAssertEqual(h.dismissals, 0)
        XCTAssertTrue(h.host.presentedViewController === cover)
        await h.uncover(cover)
        XCTAssertTrue(h.lifetime.mayAct)
        h.model.onCloseButtonTap()
        XCTAssertEqual(h.dismissals, 1)
        await h.stopAndAssert()
    }

    func testChangedWindowRootRetiresTheOldPresentation() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        h.window.rootViewController = UIViewController()
        h.lifetime.refreshLifetime()
        XCTAssertTrue(h.lifetime.isRetired)
        XCTAssertFalse(h.lifetime.mayRead)
        XCTAssertFalse(h.lifetime.close())
        XCTAssertEqual(h.dismissals, 0)
        await h.stopAndAssert()
    }

    func testRetainedOldHostCallbackCannotDismissALaterPresentation() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        await withCheckedContinuation { (done: CheckedContinuation<Void, Never>) in
            h.presenter.dismiss(animated: false) { done.resume() }
        }
        let later = UIViewController()
        await withCheckedContinuation { (done: CheckedContinuation<Void, Never>) in
            h.presenter.present(later, animated: false) { done.resume() }
        }
        h.lifetime.refreshLifetime()
        h.model.onCloseButtonTap()
        XCTAssertTrue(h.lifetime.isRetired)
        XCTAssertTrue(h.presenter.presentedViewController === later)
        XCTAssertEqual(h.dismissals, 0)
        await h.stopAndAssert()
    }

    func testPresentationInputCannotBeReusedForAnotherSpace() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        let foreignData = TemplatePickerViewModelData(
            mode: .typeTemplate, typeId: "type", spaceId: "foreign", defaultTemplateId: nil
        )
        let foreign = TemplatePickerViewModel(
            data: foreignData, output: h.output, presentation: h.lifetime,
            templatesService: h.service, objectService: h.actions, logSelection: { _ in }
        )
        foreign.presentationDidAppear(expectedModel: foreign.identity)
        XCTAssertFalse(foreign.readerKey.mayRead)
        await foreign.startTemplateSubscription()
        XCTAssertEqual(h.service.starts.count, 1)
        foreign.presentationDidDisappear()
        await h.stopAndAssert()
    }

    func testIncomingViewModelIdentityRetiresTheRetainedStateObject() async {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        h.model.incomingModelDidChange(UUID())
        XCTAssertTrue(h.model.inputRetired)
        XCTAssertFalse(h.model.canApply)
        XCTAssertFalse(h.model.readerKey.mayRead)
        h.model.presentationDidAppear(expectedModel: h.model.identity)
        XCTAssertFalse(h.model.canChooseTemplate)
        await h.stopAndAssert()
    }

    func testChangedOriginalDocumentSpaceRetiresItsCatalogAndSettings() async throws {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        let item = try XCTUnwrap(h.model.selectedItem())
        let settings = try XCTUnwrap(h.model.settingsOutput(for: item))
        h.document?.replace(space: "another-space")
        _ = await templateEventually { h.model.inputRetired }
        settings.didTapUseTemplateAsDefault(templateId: item.templateId)
        XCTAssertTrue(h.output.defaults.isEmpty)
        XCTAssertFalse(h.model.catalogIsCurrent)
        XCTAssertNotNil(h.model.contextNotice)
        await h.stopAndAssert()
    }

    func testRetainedSettingsReceiverCannotActOnANewSelection() async throws {
        let h = TemplateFixtureHarness()
        await h.ready()
        let item = try XCTUnwrap(h.model.selectedItem())
        let oldSettings = try XCTUnwrap(h.model.settingsOutput(for: item))
        h.model.chooseTemplate(TemplatePickerViewModel.TemplateID(templateFixtureObject("b")),
                               from: h.model.selectionSnapshot)
        oldSettings.didTapUseTemplateAsDefault(templateId: "a")
        XCTAssertTrue(h.output.defaults.isEmpty)
        XCTAssertFalse(h.model.parentDefaultRequestPending)
        XCTAssertEqual(h.model.selectedItem()?.templateId, "b")
        await h.stopAndAssert()
    }

    func testCurrentSettingsForwardsTheActualOriginalParentCallbackOnlyOnce() async throws {
        let h = TemplateFixtureHarness()
        await h.ready()
        var received: [String] = []
        let session = TemplatePickerSessionOutput(presentation: h.lifetime) { received.append($0) }
        session.model = h.model
        h.output.onDefault = { session.didTapUseTemplateAsDefault(templateId: $0) }
        let settings = try XCTUnwrap(h.model.settingsOutput(for: try XCTUnwrap(h.model.selectedItem())))
        settings.didTapUseTemplateAsDefault(templateId: "a")
        settings.didTapUseTemplateAsDefault(templateId: "a")
        XCTAssertEqual(received, ["a"])
        XCTAssertTrue(h.model.parentDefaultRequestPending)
        XCTAssertFalse(h.model.applyReturned)
        XCTAssertEqual(h.dismissals, 0, "The protected parent owns its unobservable async completion")
        await h.stopAndAssert()
    }

    func testOriginalUnsetDefaultCallbackPreservesTheEmptyTemplateID() async throws {
        let h = TemplateFixtureHarness()
        await h.ready()
        let settings = try XCTUnwrap(h.model.settingsOutput(for: try XCTUnwrap(h.model.selectedItem())))
        settings.didTapUseTemplateAsDefault(templateId: "")
        XCTAssertEqual(h.output.defaults, [""])
        XCTAssertTrue(h.model.parentDefaultRequestPending)
        XCTAssertFalse(h.model.canShowSettings)
        await h.stopAndAssert()
    }

    func testForeignDefaultIDDoesNotConsumeTheCurrentCallback() async throws {
        let h = TemplateFixtureHarness()
        await h.ready()
        let settings = try XCTUnwrap(h.model.settingsOutput(for: try XCTUnwrap(h.model.selectedItem())))
        settings.didTapUseTemplateAsDefault(templateId: "different-template")
        XCTAssertTrue(h.output.defaults.isEmpty)
        XCTAssertFalse(h.model.parentDefaultRequestPending)
        settings.didTapUseTemplateAsDefault(templateId: "a")
        XCTAssertEqual(h.output.defaults, ["a"])
        await h.stopAndAssert()
    }

    func testRetainedSettingsFromAnEarlierVisibleLifetimeIsRejected() async throws {
        let h = TemplateFixtureHarness()
        await h.ready()
        let oldSettings = try XCTUnwrap(h.model.settingsOutput(for: try XCTUnwrap(h.model.selectedItem())))
        h.model.presentationDidDisappear()
        _ = await templateEventually { h.returnedReaders == 1 }
        h.model.presentationDidAppear(expectedModel: h.model.identity)
        h.startReader()
        _ = await templateEventually { h.service.starts.count == 2 && h.model.catalogIsCurrent }
        oldSettings.didTapUseTemplateAsDefault(templateId: "a")
        XCTAssertTrue(h.output.defaults.isEmpty)
        let currentSettings = try XCTUnwrap(h.model.settingsOutput(for: try XCTUnwrap(h.model.selectedItem())))
        currentSettings.didTapUseTemplateAsDefault(templateId: "a")
        XCTAssertEqual(h.output.defaults, ["a"])
        await h.stopAndAssert()
    }

    func testTwoRealHostsKeepTheirOriginalParentCallbacksSeparate() async throws {
        let first = TemplateFixtureHarness()
        let second = TemplateFixtureHarness()
        await first.ready()
        await second.ready()
        var firstCalls: [String] = []
        var secondCalls: [String] = []
        let firstOutput = TemplatePickerSessionOutput(presentation: first.lifetime) { firstCalls.append($0) }
        let secondOutput = TemplatePickerSessionOutput(presentation: second.lifetime) { secondCalls.append($0) }
        firstOutput.model = first.model
        secondOutput.model = second.model
        first.output.onDefault = { firstOutput.didTapUseTemplateAsDefault(templateId: $0) }
        second.output.onDefault = { secondOutput.didTapUseTemplateAsDefault(templateId: $0) }
        let settings = try XCTUnwrap(first.model.settingsOutput(for: try XCTUnwrap(first.model.selectedItem())))
        settings.didTapUseTemplateAsDefault(templateId: "a")
        XCTAssertEqual(firstCalls, ["a"])
        XCTAssertTrue(secondCalls.isEmpty)
        XCTAssertFalse(second.model.parentDefaultRequestPending)
        await first.stopAndAssert()
        await second.stopAndAssert()
    }

    func testCancelledLatestReplacementCannotLeaveAnOlderWaiterSubscribed() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        h.service.stopGate.manual = true
        let key = h.model.readerKey
        h.startReader(key)
        _ = await templateEventually { h.service.stopGate.active == 1 }
        let latest = h.startReader(key)
        _ = await templateEventually { h.startedReaders == 3 && h.service.stopGate.active == 1 }
        XCTAssertEqual(h.returnedReaders, 0)
        latest.cancel()
        h.service.stopGate.manual = false
        h.service.stopGate.release()
        _ = await templateEventually { h.returnedReaders == 3 && h.service.activeNative == 0 }
        XCTAssertEqual(h.service.starts.count, 1)
        XCTAssertEqual(h.service.counter.active, 0)
        XCTAssertEqual(h.service.maximumNative, 1)
        await h.stopAndAssert()
    }

    func testRendererReentrancyCannotPublishAfterItsInputIsRetired() async {
        let h = TemplateFixtureHarness()
        await h.ready()
        h.output.reenter = { h.model.incomingModelDidChange(UUID()) }
        await h.emit([templateFixtureObject("c")])
        XCTAssertTrue(h.model.inputRetired)
        XCTAssertEqual(h.model.items.map(\.templateId), ["a", "b"])
        XCTAssertFalse(h.model.catalogIsCurrent)
        await h.stopAndAssert()
    }

    func testFullScreenCoverRequiresActualHostVisibilityBeforeApplyCompletionCloses() async {
        let h = TemplateFixtureHarness(object: true)
        await h.ready()
        h.actions.gate.manual = true
        h.model.onApplyButton()
        _ = await templateEventually { h.actions.gate.active == 1 }
        let cover = await h.cover(fullScreen: true)
        XCTAssertFalse(h.lifetime.mayRead)
        h.actions.gate.release()
        _ = await templateEventually { h.model.applyReturned }
        XCTAssertEqual(h.dismissals, 0)
        XCTAssertFalse(h.lifetime.isRetired)
        await h.uncover(cover, fullScreen: true)
        _ = await templateEventually { h.dismissals == 1 }
        XCTAssertEqual(h.output.closes, 1)
        await h.stopAndAssert()
    }

    func testOriginalCoordinatorConstructsDistinctSessionReceiversForEachHost() throws {
        let navigation = TemplateFixtureNavigation()
        let coordinator = TemplatesCoordinator(navigationContext: navigation)
        let data = TemplatePickerViewModelData(
            mode: .typeTemplate, typeId: "type", spaceId: "space", defaultTemplateId: nil
        )
        coordinator.showTemplatesPicker(data: data, onSetAsDefaultTemplate: { _ in })
        coordinator.showTemplatesPicker(data: data, onSetAsDefaultTemplate: { _ in })
        XCTAssertEqual(navigation.hosts.count, 2)
        let first = try XCTUnwrap(navigation.hosts[0] as? TemplatePickerHostingController)
        let second = try XCTUnwrap(navigation.hosts[1] as? TemplatePickerHostingController)
        let firstModel = first.rootView.viewModel
        let secondModel = second.rootView.viewModel
        XCTAssertNotEqual(firstModel.identity, secondModel.identity)
        XCTAssertFalse(firstModel.output === secondModel.output)
        XCTAssertFalse(firstModel.presentation === secondModel.presentation)
        XCTAssertFalse(firstModel.readerKey.mayRead, "Construction is not mounted-UI acceptance")
        XCTAssertEqual(navigation.globalDismissals, 0)
    }

    func testOriginalDataOnlyObjectConstructionRemainsFailClosed() throws {
        let navigation = TemplateFixtureNavigation()
        let coordinator = TemplatesCoordinator(navigationContext: navigation)
        let data = TemplatePickerViewModelData(
            mode: .objectTemplate(objectId: "document"), typeId: "type",
            spaceId: "space", defaultTemplateId: nil
        )
        coordinator.showTemplatesPicker(data: data, onSetAsDefaultTemplate: { _ in })
        let host = try XCTUnwrap(navigation.hosts.first as? TemplatePickerHostingController)
        let model = host.rootView.viewModel
        XCTAssertTrue(model.showApplyButton)
        XCTAssertFalse(model.canApply)
        XCTAssertFalse(model.readerKey.mayRead)
        XCTAssertNotNil(model.contextNotice)
        XCTAssertEqual(host.modalPresentationStyle, .fullScreen)
        XCTAssertEqual(navigation.globalDismissals, 0)
    }
}

/// Original coordinator construction is exercised without mounting an
/// un-injected native provider. Real UIKit lifetime behavior is tested above
/// with the actual production presentation/model and protocol-owned services.
@MainActor
private final class TemplateFixtureNavigation: NavigationContextProtocol {
    private(set) var hosts: [UIViewController] = []
    private(set) var globalDismissals = 0
    func present(_ viewControllerToPresent: UIViewController, animated: Bool,
                 completion: (() -> Void)?) -> AnytypeDismiss {
        hosts.append(viewControllerToPresent)
        return AnytypeDismiss {}
    }
    func dismissTopPresented(animated: Bool, completion: (() -> Void)?) {
        globalDismissals += 1
        XCTFail("The template consumer must not dismiss a newer top host")
    }
    func dismissAllPresented(animated: Bool, completion: (() -> Void)?) {
        globalDismissals += 1
        XCTFail("The template consumer must not dismiss unrelated presentations")
    }
    func push(_ viewControllerToPresent: UIViewController, animated: Bool) {
        XCTFail("Unexpected navigation route")
    }
    func pop(animated: Bool) { XCTFail("Unexpected navigation route") }
}
