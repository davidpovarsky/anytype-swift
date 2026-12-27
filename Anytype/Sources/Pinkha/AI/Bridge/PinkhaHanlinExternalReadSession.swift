import Foundation
import HanlinHostContracts
import ObjectiveC
import PinkhaHanlinCore
import PinkhaHanlinUI
import PinkhaSharedTorah
import UIKit

/// Native UI exclusion only. It grants no read or SDK permission. The actual
/// original editor carries the marker so its existing standalone builder can
/// refuse overlap without a global window/editor registry.
@MainActor
enum PinkhaHanlinExternalReadExclusion {
    private static var key: UInt8 = 0

    static func acquire(_ claim: UUID, editor: EditorPageController) throws {
        guard objc_getAssociatedObject(editor, &key) == nil else { throw HanlinHostError.denied }
        objc_setAssociatedObject(editor, &key, claim as NSUUID, .OBJC_ASSOCIATION_RETAIN_NONATOMIC)
    }

    static func validate(_ claim: UUID, editor: EditorPageController) throws {
        guard (objc_getAssociatedObject(editor, &key) as? NSUUID) == claim as NSUUID else {
            throw HanlinHostError.staleContext
        }
    }

    static func release(_ claim: UUID, editor: EditorPageController) {
        if (objc_getAssociatedObject(editor, &key) as? NSUUID) == claim as NSUUID {
            objc_setAssociatedObject(editor, &key, nil, .OBJC_ASSOCIATION_RETAIN_NONATOMIC)
        }
    }

    static func requireLocalPresentationAllowed(_ presenter: UIViewController) throws {
        if let editor = presenter as? EditorPageController,
           objc_getAssociatedObject(editor, &key) != nil { throw HanlinHostError.denied }
    }
}

/// Concrete ORIGINAL Heart host, original shared Torah registry and actual
/// native read decision. Page creation requires the SDK connection’s explicit grant.
@MainActor
final class PinkhaHanlinExternalReadSession: PinkhaHanlinExternalNativeSession {
    let host: PinkhaHanlinReadWriteHost
    let permitsCreation: Bool
    var session: HanlinHostSession { host.session }
    var integration: any HanlinHostIntegration { host }
    private let validateScope: @MainActor () throws -> Void
    private let releaseSource: @MainActor () -> Void
    private let providers: Set<String>
    private let allowNetwork: Bool
    private var prepared = false
    private var drain: Task<Void, any Error>?
    private var released = false

    init(host: PinkhaHanlinReadWriteHost, permitsCreation: Bool = false, providers: Set<String>, allowNetwork: Bool,
         validateScope: @escaping @MainActor () throws -> Void,
         releaseSource: @escaping @MainActor () -> Void) {
        self.host = host
        self.permitsCreation = permitsCreation
        self.providers = providers
        self.allowNetwork = allowNetwork
        self.validateScope = validateScope
        self.releaseSource = releaseSource
    }

    func validate() throws {
        guard drain == nil else { throw HanlinHostError.staleContext }
        try validateScope()
        try host.validateOriginalSource()
        try validateScope()
        guard drain == nil else { throw HanlinHostError.staleContext }
    }

    func prepareRead() async throws {
        guard !prepared else { throw HanlinHostError.staleContext }
        prepared = true
        try validate()
        let sources = try TorahSharedSources.service()
        let status = try await sources.prepare()
        try validate()
        let available = status.providerIDs.intersection(providers)
        if !available.isEmpty {
            let installation = try PinkhaHanlinTorahInstallation(registry: sources.registry,
                providerIDs: available, allowNetwork: allowNetwork,
                validateSource: { [weak self] in
                    guard let self else { throw HanlinHostError.staleContext }
                    try self.validate()
                })
            try host.installReadOnlyTorah(installation)
            try validate()
        }
        // Original native consent is requested for EACH freshly issued host.
        // Reconnect never transfers an old session's permission Boolean.
        try await host.requestContextReadConsent()
        try validate()
    }

    func revoke() { host.revokePresentation() }

    func observeInvalidation(_ callback: @escaping @MainActor @Sendable () -> Void) {
        host.observeInvalidation(callback)
    }

    func drainForHandoff() async throws {
        if let drain { return try await drain.value }
        host.revokePresentation()
        let task = Task<Void, any Error> { @MainActor [self] in
            try await host.invalidateAndDrainForHandoff()
        }
        drain = task
        try await task.value
    }

    func releaseAfterCheckedHandoff() {
        guard !released else { return }
        released = true
        releaseSource()
    }
}
