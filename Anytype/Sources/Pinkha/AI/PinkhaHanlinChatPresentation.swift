import Foundation
import UIKit
import SwiftUI
import HanlinHostContracts
import PinkhaHanlinCore
import PinkhaHanlinUI

typealias PinkhaHanlinChatPresentation = PinkhaHanlinUI.PinkhaHanlinChatPresentation
#if DEBUG && targetEnvironment(simulator)
typealias PinkhaHanlinModelConfiguration = PinkhaHanlinUI.PinkhaHanlinModelConfiguration
#endif

extension PinkhaHanlinAppearance {
    /// Host text styles for the few states that our wrapper, not the Hanlin SDK, draws.
    @MainActor static var anytype: Self {
        .init(secondary: Color.Text.secondary) { text, style in
            switch style {
            case .body: AnyView(AnytypeText(text, style: .bodyRegular))
            case .caption: AnyView(AnytypeText(text, style: .caption1Regular))
            }
        }
    }
}

/// Retained Heart composition only. Canonical UI, model execution, credentials,
/// message bounds, lifetime cleanup and receipts have one shared implementation.
extension PinkhaHanlinChatPresentation {
    convenience init(presenter: UIViewController, routeOwner: SpaceHubCoordinatorViewModel,
                     conversationID: UUID, locale: Locale) throws {
        try self.init(presenter: presenter, routeOwner: routeOwner, conversationID: conversationID,
                      locale: locale, persistenceFactory: nil)
    }

    convenience init(presenter: UIViewController, routeOwner: SpaceHubCoordinatorViewModel,
                     conversationID: UUID, locale: Locale,
                     persistenceFactory: PinkhaHanlinConversationPersistence.Factory?) throws {
        #if DEBUG && targetEnvironment(simulator)
        let preparation = try PinkhaHanlinSaveMessageAcceptancePreparation.loadIfRequested(engine: .heart)
        let saveFixture = preparation == nil
            ? try PinkhaHanlinSaveMessageAcceptanceFixture.loadIfRequested(engine: .heart) : nil
        let saveAcceptance = preparation != nil || saveFixture != nil
            ? try PinkhaHanlinHeartSaveAcceptance(request: preparation, fixture: saveFixture, presenter: presenter) : nil
        let host: PinkhaHanlinReadWriteHost
        if saveFixture != nil {
            host = try PinkhaHanlinReadWriteHost.makeForSaveMessageAcceptance(presenter: presenter, routeOwner: routeOwner,
                conversationID: conversationID, locale: locale)
        } else if preparation != nil {
            host = try PinkhaHanlinReadWriteHost.make(presenter: presenter, routeOwner: routeOwner,
                conversationID: conversationID, locale: locale)
        } else {
            host = try PinkhaHanlinReadWriteHost.makeForSavingMessages(presenter: presenter, routeOwner: routeOwner,
                conversationID: conversationID, locale: locale)
        }
        #else
        let host = try PinkhaHanlinReadWriteHost.makeForSavingMessages(presenter: presenter, routeOwner: routeOwner,
            conversationID: conversationID, locale: locale)
        #endif
        let hooks = PinkhaHanlinPresentationHooks(
            didMount: { [weak presenter, weak routeOwner] presentation, controller in
                #if DEBUG && targetEnvironment(simulator)
                saveAcceptance?.didMount(host: host, presentation: presentation, controller: controller)
                PinkhaHanlinNativeAcceptanceDriver.startIfRequested(host: host, presentation: presentation,
                    controller: controller, source: presenter, routeOwner: routeOwner)
                PinkhaHanlinSelectionAcceptanceDriver.startIfRequested(host: host, presentation: presentation,
                    controller: controller, source: presenter)
                #endif
            },
            invalidated: { sessionID, cause in
                #if DEBUG && targetEnvironment(simulator)
                saveAcceptance?.invalidate()
                PinkhaHanlinNativeAcceptanceDriver.observedInvalidation(sessionID: sessionID, cause: cause)
                #endif
            })
        do {
            try host.validateOriginalSource()
            let persistence = try persistenceFactory?(host.session)
            try self.init(host: HeartHanlinPresentationHost(host), presenter: presenter,
                          appearance: .anytype, hooks: hooks, conversationPersistence: persistence)
        } catch {
            host.revokePresentation()
            Task { await host.invalidate() }
            throw error
        }
    }
}

@MainActor
private final class HeartHanlinPresentationHost: PinkhaHanlinPresentationHost {
    private let host: PinkhaHanlinReadWriteHost
    init(_ host: PinkhaHanlinReadWriteHost) { self.host = host }
    var session: HanlinHostSession { host.session }
    var integration: any HanlinHostIntegration { host }
    func validateOriginalSource() throws { try host.validateOriginalSource() }
    func installReadOnlyTorah(_ installation: PinkhaHanlinTorahInstallation) throws {
        try host.installReadOnlyTorah(installation)
    }
    func install(_ presentation: PinkhaHanlinChatPresentation,
                 controller: PinkhaHanlinChatController) throws {
        try host.install(presentation, controller: controller)
    }
    func observeInvalidation(_ callback: @escaping @MainActor () -> Void) { host.observeInvalidation(callback) }
    func requestContextReadConsent() async throws { try await host.requestContextReadConsent() }
    func makeReturnHandoff(_ destination: HanlinHostDestination,
                          controller: PinkhaHanlinChatController) throws -> PinkhaHanlinNavigationHandoff {
        try host.makeReturnHandoff(destination, controller: controller)
    }
    func revokePresentation() { host.revokePresentation() }
    func invalidate() async { await host.invalidate() }
    func invalidateAndDrainForHandoff() async throws { try await host.invalidateAndDrainForHandoff() }
}
