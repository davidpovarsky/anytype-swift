#if PINKHA_DUAL_ENGINE_RUNTIME
import Foundation
import ProtobufMessages
import os

/// Any uses the existing system DNS-SD service with independent ownership.
/// Heart's singleton and its account observer are not replaced by this factory.
final class AnyBonjourDiscoveryHost: AnyLocalDiscoverySessionFactory {
    private let makeService: @Sendable () -> any BonjourDiscoveryServiceProtocol

    init(makeService: @escaping @Sendable () -> any BonjourDiscoveryServiceProtocol = { BonjourDiscoveryService() }) {
        self.makeService = makeService
    }

    func openSession(_ observer: any LocalDiscoveryObserver) -> (any AnyLocalDiscoverySession)? {
        guard observer.serviceType == "_any._tcp", !observer.peerId.isEmpty,
              (1...65535).contains(observer.port) else { return nil }
        return AnyBonjourDiscoverySession(service: makeService(), observer: observer)
    }
}

final class AnyBonjourDiscoverySession: AnyLocalDiscoverySession {
    private let lifetime: AnyBonjourDiscoveryLifetime
    let startup: Task<Void, Never>

    init(service: any BonjourDiscoveryServiceProtocol, observer: any LocalDiscoveryObserver) {
        let lifetime = AnyBonjourDiscoveryLifetime(service: service, observer: observer)
        self.lifetime = lifetime
        startup = Task { @MainActor in
            lifetime.startIfOpen()
        }
    }

    func close() {
        // The lifetime guard is set synchronously. A queued MainActor startup
        // can never register observers or open DNS operations after this call.
        lifetime.close()
        startup.cancel()
    }
}

private final class AnyBonjourDiscoveryLifetime: Sendable {
    private let service: any BonjourDiscoveryServiceProtocol
    private let closed = OSAllocatedUnfairLock(initialState: false)

    init(service: any BonjourDiscoveryServiceProtocol, observer: any LocalDiscoveryObserver) {
        self.service = service
        service.setObserver(observer)
    }

    @MainActor
    func startIfOpen() {
        closed.withLock { isClosed in
            guard !isClosed else { return }
            service.start()
        }
    }

    func close() {
        closed.withLock { isClosed in
            guard !isClosed else { return }
            isClosed = true
            service.stop()
        }
    }
}
#endif
