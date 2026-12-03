#if canImport(HanlinPersistenceAdapters)
import Foundation
import HanlinHostContracts

/// A choice made by the original authenticated conversation/history owner.
/// Its UUID and admitted-store factory travel together through the native host.
/// The owner must retain the same selection while its document is mounted, and
/// throw from validation when its actual account, membership or choice retires.
@MainActor
public final class PinkhaHanlinSharedConversationSelection {
    public typealias BindingFactory = @MainActor @Sendable (HanlinHostSession) throws -> PinkhaHanlinSharedConversationBinding
    public let conversationID: UUID
    private let validateSelection: @MainActor @Sendable () throws -> Void
    private let factory: BindingFactory
    private var retired = false
    private final class Lease {
        weak var binding: PinkhaHanlinSharedConversationBinding?
        init(_ binding: PinkhaHanlinSharedConversationBinding) { self.binding = binding }
    }
    private var leases: [Lease] = []

    public init(conversationID: UUID,
                validate: @escaping @MainActor @Sendable () throws -> Void,
                binding: @escaping BindingFactory) {
        self.conversationID = conversationID
        self.validateSelection = validate
        self.factory = binding
    }

    public func validate() throws {
        try validateAuthority()
        try Task.checkCancellation()
    }

    /// Store validation must not turn one cancelled request into account/lease
    /// retirement. Original dispatch still checks its actual task cancellation.
    func validateAuthority() throws {
        guard !retired else { throw HanlinHostError.staleContext }
        do { try validateSelection() }
        catch is CancellationError { throw CancellationError() }
        catch {
            retire()
            throw error
        }
        guard !retired else { throw HanlinHostError.staleContext }
    }

    /// Existing presentation lifetimes revoke/drain their actual store leases.
    /// Retiring the selection also prevents any subsequent host from opening it.
    public func retire() {
        guard !retired else { return }
        retired = true
        for lease in leases { lease.binding?.revoke() }
        leases.removeAll()
    }

    public func binding(for session: HanlinHostSession) throws -> PinkhaHanlinSharedConversationBinding {
        try validate()
        guard session.conversationID == conversationID else { throw HanlinHostError.staleContext }
        let binding = try factory(session)
        do {
            try validate()
            try binding.validate(for: session)
            try binding.bindSelection(self)
            try validate()
            leases.removeAll { $0.binding == nil }
            leases.append(Lease(binding))
            return binding
        } catch {
            binding.revoke()
            throw error
        }
    }
}
#endif
