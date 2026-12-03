#if canImport(UIKit)
import Foundation
import HanlinHostContracts
import PinkhaHanlinCore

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

    /// The exact original SQLite lease is retained by this consumer binding.
    /// The caller must supply the authenticated identity and admitted database;
    /// this initializer never reconstructs either from a saved conversation.
    public init(sharedBinding: PinkhaHanlinSharedConversationBinding) {
        self.init(session: sharedBinding.session, store: sharedBinding,
                  revokeAccess: { sharedBinding.revoke() })
    }

    /// Shared selection has no in-memory fallback: admission failure propagates.
    public static func shared(_ selection: PinkhaHanlinSharedConversationSelection) -> Factory {
        { session in Self(sharedBinding: try selection.binding(for: session)) }
    }

    func validate(for original: HanlinHostSession) throws {
        guard session == original else { throw HanlinHostError.staleContext }
        if let binding = store as? PinkhaHanlinSharedConversationBinding {
            try binding.validate(for: original)
        }
    }

    func revoke() { revokeAccess() }
}
#endif
