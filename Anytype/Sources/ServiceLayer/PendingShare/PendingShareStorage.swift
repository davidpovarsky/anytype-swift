import Foundation
import Factory

/// Progress from the original RPC response or participant subscription.
/// These values are local pending-work updates, not middleware acknowledgements.
enum PendingShareProgress: Sendable {
    case madeShareable
    case inviteAvailable
    case confirmedIdentities([String])
}

protocol PendingShareStorageProtocol: AnyObject, Sendable {
    func pendingState(for spaceId: String) -> PendingShareState?
    func savePendingState(_ state: PendingShareState)
    func removePendingState(for spaceId: String)
    @discardableResult
    func applyProgress(_ progress: PendingShareProgress, for spaceId: String) -> PendingShareState?
}

final class PendingShareStorage: PendingShareStorageProtocol, @unchecked Sendable {

    // The original key can be accessed by more than one instance after a
    // factory reset. Serialize read/modify/write in this process without
    // caching a decoded value or changing the persisted schema.
    private static let lock = NSLock()
    private let key = "PendingShareStates"
    private let defaults: UserDefaults

    init(defaults: UserDefaults = .standard) {
        self.defaults = defaults
    }

    func pendingState(for spaceId: String) -> PendingShareState? {
        Self.lock.lock()
        defer { Self.lock.unlock() }
        return loadAll().first { $0.spaceId == spaceId }
    }

    func savePendingState(_ state: PendingShareState) {
        Self.lock.lock()
        defer { Self.lock.unlock() }
        var all = loadAll()
        if let index = all.firstIndex(where: { $0.spaceId == state.spaceId }) {
            all[index] = state
        } else {
            all.append(state)
        }
        _ = saveAll(all)
    }

    func removePendingState(for spaceId: String) {
        Self.lock.lock()
        defer { Self.lock.unlock() }
        var all = loadAll()
        all.removeAll { $0.spaceId == spaceId }
        _ = saveAll(all)
    }

    @discardableResult
    func applyProgress(_ progress: PendingShareProgress, for spaceId: String) -> PendingShareState? {
        Self.lock.lock()
        defer { Self.lock.unlock() }
        var all = loadAll()
        guard let index = all.firstIndex(where: { $0.spaceId == spaceId }) else {
            // A completed/removed pending record must never be recreated by
            // an RPC which started while that record still existed.
            return nil
        }

        let current = all[index]
        var needsMakeShareable = current.needsMakeShareable
        var needsGenerateInvite = current.needsGenerateInvite
        var identities = current.identities
        switch progress {
        case .madeShareable:
            needsMakeShareable = false
        case .inviteAvailable:
            needsGenerateInvite = false
        case .confirmedIdentities(let confirmed):
            let exactIdentities = Set(confirmed.map { Data($0.utf8) })
            identities.removeAll { exactIdentities.contains(Data($0.identity.utf8)) }
        }

        let updated = PendingShareState(
            spaceId: current.spaceId,
            identities: identities,
            needsMakeShareable: needsMakeShareable,
            needsGenerateInvite: needsGenerateInvite
        )
        let completed = identities.isEmpty && !needsMakeShareable && !needsGenerateInvite
        if completed {
            all.remove(at: index)
        } else {
            all[index] = updated
        }
        guard saveAll(all) else { return nil }
        return completed ? nil : updated
    }

    // MARK: - Private

    private func loadAll() -> [PendingShareState] {
        guard let data = defaults.data(forKey: key) else { return [] }
        return (try? JSONDecoder().decode([PendingShareState].self, from: data)) ?? []
    }

    @discardableResult
    private func saveAll(_ states: [PendingShareState]) -> Bool {
        guard let data = try? JSONEncoder().encode(states) else { return false }
        defaults.set(data, forKey: key)
        return true
    }
}
