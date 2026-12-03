#if canImport(UIKit)
import Foundation
import HanlinHostContracts

/// The original authenticated host injects its canonical execution store and
/// the revoker for the EXACT access lease bound to that store. This composes
/// PRO-01's HanlinSharedExecutionConversationStore; it implements no persistence,
/// identity mapping, migration, transcript projection or permission policy.
@MainActor
public struct PinkhaHanlinConversationPersistence {
    public typealias Factory = @MainActor (HanlinHostSession) throws -> Self
    public let session: HanlinHostSession
    public let store: any HanlinConversationStore
    private let revokeAccess: @MainActor @Sendable () -> Void

    public init(session: HanlinHostSession, store: any HanlinConversationStore,
                revokeAccess: @escaping @MainActor @Sendable () -> Void) {
        self.session = session
        self.store = store
        self.revokeAccess = revokeAccess
    }

    func validate(for original: HanlinHostSession) throws {
        guard session == original else { throw HanlinHostError.staleContext }
    }

    func revoke() { revokeAccess() }
}
#endif
