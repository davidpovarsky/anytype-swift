#if PINKHA_DUAL_ENGINE_RUNTIME
import Foundation
import Lib
import os

/// One owned native DNS-SD session. Closing drains only this session's resources.
public protocol AnyLocalDiscoverySession: AnyObject, Sendable {
    func close()
}

/// Reuses the host's LocalDiscoveryObserver contract without sharing Heart's
/// single observer slot. Each SDK session receives its own native close handle.
public protocol AnyLocalDiscoverySessionFactory: AnyObject, Sendable {
    func openSession(_ observer: any LocalDiscoveryObserver) -> (any AnyLocalDiscoverySession)?
}

/// Requires the matching native artifact exporting MobileSetDiscoveryProxy and
/// the MobileDiscovery* interfaces. An older artifact must fail compilation.
public final class AnyDiscoveryProxyAdapter: Sendable {
    public static let shared = AnyDiscoveryProxyAdapter()
    private let bridge = OSAllocatedUnfairLock<AnyDiscoveryProxyBridge?>(initialState: nil)
    private init() {}

    public func install(_ factory: any AnyLocalDiscoverySessionFactory) throws {
        try bridge.withLock { current in
            guard current == nil else { return }
            let candidate = AnyDiscoveryProxyBridge(factory: factory)
            var error: NSError?
            guard Lib.MobileSetDiscoveryProxy(candidate, &error) else {
                throw error ?? NSError(domain: "AnyLocalDiscovery", code: 1,
                    userInfo: [NSLocalizedDescriptionKey: "Native Any discovery host installation failed"])
            }
            current = candidate
        }
    }
}

private final class AnyDiscoveryProxyBridge: NSObject, Sendable, MobileDiscoveryProxyProtocol {
    private let factory: any AnyLocalDiscoverySessionFactory
    init(factory: any AnyLocalDiscoverySessionFactory) { self.factory = factory }

    func openSession(_ observer: (any MobileDiscoveryObserverProtocol)?) -> (any MobileDiscoverySessionProtocol)? {
        guard let observer,
              let session = factory.openSession(AnyDiscoveryObserver(observer: observer)) else { return nil }
        return AnyDiscoverySessionBridge(session: session)
    }
}

private final class AnyDiscoverySessionBridge: NSObject, Sendable, MobileDiscoverySessionProtocol {
    private let owned: OSAllocatedUnfairLock<(any AnyLocalDiscoverySession)?>
    init(session: any AnyLocalDiscoverySession) {
        owned = OSAllocatedUnfairLock(initialState: session)
    }
    func close() {
        let session = owned.withLock { value in
            let result = value
            value = nil
            return result
        }
        session?.close()
    }
}

// The original Go observer serializes its callbacks and retires them before
// closing the native handle. It is safe to call from the DNS-SD queue.
private final class AnyDiscoveryObserver: LocalDiscoveryObserver, @unchecked Sendable {
    let peerId: String
    let port: Int
    let serviceType: String
    private let observer: any MobileDiscoveryObserverProtocol

    init(observer: any MobileDiscoveryObserverProtocol) {
        self.observer = observer
        peerId = observer.peerId()
        port = observer.port()
        serviceType = observer.serviceType()
    }
    func observeChange(peerId: String, addresses: [String], port: Int) {
        observer.observeChange(AnyDiscoveryObservationResult(peerId: peerId,
            addresses: addresses.joined(separator: ","), port: port))
    }
    func observeLost(peerId: String) { observer.observeLost(peerId) }
    func observeError(code: Int, message: String) { observer.observeError(code, message: message) }
}

private final class AnyDiscoveryObservationResult: NSObject, Sendable, MobileObservationResultProtocol {
    private let identity: String
    private let addresses: String
    private let servicePort: Int
    init(peerId: String, addresses: String, port: Int) {
        identity = peerId
        self.addresses = addresses
        servicePort = port
    }
    func peerId() -> String { identity }
    func ip() -> String { addresses }
    func port() -> Int { servicePort }
}
#endif
