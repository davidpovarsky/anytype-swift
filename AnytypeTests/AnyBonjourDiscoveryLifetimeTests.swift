#if PINKHA_DUAL_ENGINE_RUNTIME
import Foundation
import Testing
import ProtobufMessages
import os
@testable import Anytype

@MainActor
@Suite
struct AnyBonjourDiscoveryLifetimeTests {
    @Test
    func closeBeforeMainActorStartupPreventsLateRegistration() async throws {
        let service = RecordingAnyBonjourService()
        let host = AnyBonjourDiscoveryHost(makeService: { service })
        let observer = AnyBonjourTestObserver(peerId: "account-a", port: 41831)
        let session = try #require(host.openSession(observer) as? AnyBonjourDiscoverySession)

        session.close()
        await session.startup.value

        #expect(service.snapshot.starts == 0)
        #expect(service.snapshot.stops == 1)
        #expect(service.snapshot.observer == nil)
    }

    @Test
    func closeAfterStartupStopsExactlyOnceAndRetiresObserver() async throws {
        let service = RecordingAnyBonjourService()
        let host = AnyBonjourDiscoveryHost(makeService: { service })
        let observer = AnyBonjourTestObserver(peerId: "account-a", port: 41831)
        let session = try #require(host.openSession(observer) as? AnyBonjourDiscoverySession)
        await session.startup.value
        #expect(service.snapshot.starts == 1)
        #expect(service.snapshot.observer?.peerId == "account-a")
        #expect(service.snapshot.observer?.port == 41831)
        #expect(service.snapshot.observer?.serviceType == "_any._tcp")

        session.close()
        session.close()

        #expect(service.snapshot.stops == 1)
        #expect(service.snapshot.observer == nil)
    }

    @Test
    func separateSessionsDoNotReplaceOrCloseEachOthersObserver() async throws {
        let firstService = RecordingAnyBonjourService()
        let nextService = RecordingAnyBonjourService()
        let pool = AnyBonjourTestServicePool([firstService, nextService])
        let host = AnyBonjourDiscoveryHost(makeService: { pool.next() })
        let first = try #require(host.openSession(AnyBonjourTestObserver(peerId: "first", port: 41831)) as? AnyBonjourDiscoverySession)
        let next = try #require(host.openSession(AnyBonjourTestObserver(peerId: "next", port: 41832)) as? AnyBonjourDiscoverySession)
        await first.startup.value
        await next.startup.value

        first.close()

        #expect(firstService.snapshot.stops == 1)
        #expect(firstService.snapshot.observer == nil)
        #expect(nextService.snapshot.stops == 0)
        #expect(nextService.snapshot.observer?.peerId == "next")
        #expect(nextService.snapshot.observer?.port == 41832)
        next.close()
        #expect(nextService.snapshot.stops == 1)
    }

    @Test
    func rejectsArbitraryBrowsingAndInvalidAnnouncementsBeforeOpeningService() {
        let service = RecordingAnyBonjourService()
        let pool = AnyBonjourTestServicePool([service])
        let host = AnyBonjourDiscoveryHost(makeService: { pool.next() })
        for serviceType in ["", "_services._dns-sd._udp", "_anytype._tcp", "_any._tcp.local."] {
            #expect(host.openSession(AnyBonjourTestObserver(peerId: "peer", port: 41831, serviceType: serviceType)) == nil)
        }
        for port in [-1, 0, 65536] {
            #expect(host.openSession(AnyBonjourTestObserver(peerId: "peer", port: port)) == nil)
        }
        #expect(host.openSession(AnyBonjourTestObserver(peerId: "", port: 41831)) == nil)
        #expect(pool.created == 0)
        #expect(service.snapshot.starts == 0)
    }
}

private final class RecordingAnyBonjourService: BonjourDiscoveryServiceProtocol {
    struct State: Sendable {
        var starts = 0
        var stops = 0
        var observer: (any LocalDiscoveryObserver)?
    }
    private let state = OSAllocatedUnfairLock(initialState: State())
    var snapshot: State { state.withLock { $0 } }
    @MainActor func start() { state.withLock { $0.starts += 1 } }
    func stop() { state.withLock { $0.stops += 1; $0.observer = nil } }
    func setObserver(_ observer: any LocalDiscoveryObserver) { state.withLock { $0.observer = observer } }
    func removeObserver() { state.withLock { $0.observer = nil } }
}

private final class AnyBonjourTestServicePool: Sendable {
    private let services: [RecordingAnyBonjourService]
    private let count = OSAllocatedUnfairLock(initialState: 0)
    init(_ services: [RecordingAnyBonjourService]) { self.services = services }
    var created: Int { count.withLock { $0 } }
    func next() -> any BonjourDiscoveryServiceProtocol {
        count.withLock { value in
            let service = services[value]
            value += 1
            return service
        }
    }
}

private final class AnyBonjourTestObserver: LocalDiscoveryObserver {
    let peerId: String
    let port: Int
    let serviceType: String
    init(peerId: String, port: Int, serviceType: String = "_any._tcp") {
        self.peerId = peerId
        self.port = port
        self.serviceType = serviceType
    }
    func observeChange(peerId: String, addresses: [String], port: Int) {}
    func observeLost(peerId: String) {}
    func observeError(code: Int, message: String) {}
}
#endif
