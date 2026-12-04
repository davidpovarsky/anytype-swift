import Foundation

/// Explicit startup configuration. This is separate from managed read policy,
/// account consent and native writer authority. Existing starts select disabled.
public enum AnyManagedStructuralWriterPolicy: String, Sendable {
    case disabled = ""
    case experimentalV1 = "pinkha-managed-experimental-structural-writer-v1"
}

/// The closed operation families of the selected experiment, in native order.
/// Service availability is still observed independently in the current engine.
public enum AnyManagedStructuralWriterContract: String, CaseIterable, Sendable {
    case keyboard = "pinkha-structural-keyboard-capture-v1"
    case complete = "pinkha-structural-editor-complete-window-v1"
    case rich = "pinkha-structural-editor-complete-rich-v1"
    case assetAppend = "pinkha-structural-managed-asset-append-v1"
    case assetReference = "pinkha-structural-managed-asset-reference-v1"
    case tableSource = "pinkha-complete-table-source-v1"
    case relationValue = "pinkha-structural-relation-value-v1"
}

public enum AnyManagedStructuralWriterSelectionError: Error, Equatable, Sendable {
    case disabledSelection
    case unboundProfile
    case wrongProfile
    case wrongOwner
}

/// This private source binding is deliberately absent. Root must separately
/// freeze the actual native commit, manifest, profile and full linked version
/// after the original qualification gates. No caller-supplied hash or Boolean
/// can fill it. These identities are comparison data, never signatures.
private struct AnyManagedStructuralWriterLinkedProfile: Equatable, Sendable {
    let nativeCommit: String
    let sourceManifestSHA256: String
    let profileSHA256: String
    let fullEngineVersion: String

    static let linked: Self? = nil

    static func require(_ policy: AnyManagedStructuralWriterPolicy) throws -> Self {
        guard policy == .experimentalV1 else {
            throw AnyManagedStructuralWriterSelectionError.disabledSelection
        }
        guard let linked else { throw AnyManagedStructuralWriterSelectionError.unboundProfile }
        return linked
    }
}

extension AnyManagedStructuralWriterPolicy {
    /// Used only by the original Runtime before its directory lease/native
    /// start. There is no bound ninth-input artifact in this source checkpoint.
    @_spi(ManagedStructuralWriterRuntime)
    public func requireLinkedRuntimeVersion() throws -> String {
        try AnyManagedStructuralWriterLinkedProfile.require(self).fullEngineVersion
    }
}

/// Captured through the original Native owner from the actual managed client
/// after the original Runtime has checked its retained selected session.
/// It cannot be decoded, constructed by a public initializer or reconstructed
/// from capability JSON. It is not a lease or a qualification certificate.
public struct AnyManagedExperimentalStructuralStartup: Sendable,
    CustomStringConvertible, CustomDebugStringConvertible {
    public let policy: AnyManagedStructuralWriterPolicy
    private let profile: AnyManagedStructuralWriterLinkedProfile
    private let nativeBinding: AnyNativeAccountRunBinding

    private init(profile: AnyManagedStructuralWriterLinkedProfile,
                 nativeBinding: AnyNativeAccountRunBinding) {
        self.policy = .experimentalV1
        self.profile = profile
        self.nativeBinding = nativeBinding
    }

    /// Retained only for source compatibility with the original refusal fixture.
    /// Caller-supplied version/generation/network data never issues a startup,
    /// even after a future linked profile is present. The original Runtime and
    /// Native owner path below must observe the real session and native run.
    @_spi(ManagedStructuralWriterRuntime)
    public static func captureSelectedStart(policy: AnyManagedStructuralWriterPolicy,
        engineVersion: String, runtimeGeneration: UUID, expectedNetworkID: String
    ) throws -> Self {
        _ = try AnyManagedStructuralWriterLinkedProfile.require(policy)
        throw AnyManagedStructuralWriterSelectionError.wrongProfile
    }

    /// Lower-layer SPI for the original Native application only. Both inputs
    /// come from its retained managed session: the binding has no public
    /// initializer and is read by the existing authenticated native route.
    /// No UUID, profile, account/run string or checker closure is accepted.
    /// The Runtime separately checks its private active generation around this
    /// owner's awaited work; this sealed native run also fences Host rebinding.
    @_spi(ManagedStructuralWriterRuntime)
    public static func captureOriginalNativeRun(
        client: AnyHTTPClient, binding: AnyNativeAccountRunBinding
    ) async throws -> Self {
        let profile = try AnyManagedStructuralWriterLinkedProfile.require(.experimentalV1)
        guard client.hasManagedAuthorization else {
            throw AnyManagedStructuralWriterSelectionError.wrongOwner
        }
        let observed = try await client.nativeAccountRunBinding(expectedNetworkID: binding.networkID)
        guard observed == binding else {
            throw AnyManagedStructuralWriterSelectionError.wrongOwner
        }
        try await client.requireNativeAccountRun(observed)
        try Task.checkCancellation()
        return .init(profile: profile, nativeBinding: observed)
    }

    /// The original Native application binds its already-authenticated owner
    /// to the captured boot. This does not authenticate, open a new session or
    /// replace the original consent and native account/run readback.
    @_spi(ManagedStructuralWriterRuntime)
    public func bindOriginalOwner(binding: AnyNativeAccountRunBinding,
                                  applicationGeneration: UUID) throws -> AnyManagedExperimentalStructuralOwner {
        guard try AnyManagedStructuralWriterLinkedProfile.require(policy) == profile,
              binding == nativeBinding,
              applicationGeneration != UUID(uuid: (0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0)) else {
            throw AnyManagedStructuralWriterSelectionError.wrongOwner
        }
        return .init(startup: self, binding: binding, applicationGeneration: applicationGeneration)
    }

    fileprivate func requireCurrentProfile() throws {
        guard try AnyManagedStructuralWriterLinkedProfile.require(policy) == profile else {
            throw AnyManagedStructuralWriterSelectionError.wrongProfile
        }
    }

    public var description: String { "AnyManagedExperimentalStructuralStartup(configuration, redacted)" }
    public var debugDescription: String { description }
}

/// Original owner-bound selection; not a caller-provided qualification flag.
/// Host borrows this exact owner and still checks live native capability/ACL.
public struct AnyManagedExperimentalStructuralOwner: Sendable,
    CustomStringConvertible, CustomDebugStringConvertible {
    public var policy: AnyManagedStructuralWriterPolicy { startup.policy }
    private let startup: AnyManagedExperimentalStructuralStartup
    private let binding: AnyNativeAccountRunBinding
    private let applicationGeneration: UUID

    fileprivate init(startup: AnyManagedExperimentalStructuralStartup,
                     binding: AnyNativeAccountRunBinding, applicationGeneration: UUID) {
        self.startup = startup
        self.binding = binding
        self.applicationGeneration = applicationGeneration
    }

    /// Identity fence used at intake and every mutation phase. Current native
    /// writer/ACL and original application lease remain separate authorities.
    public func requireCurrentOwner(binding: AnyNativeAccountRunBinding,
                                    applicationGeneration: UUID) throws {
        try startup.requireCurrentProfile()
        guard self.binding == binding, self.applicationGeneration == applicationGeneration else {
            throw AnyManagedStructuralWriterSelectionError.wrongOwner
        }
    }

    public var description: String { "AnyManagedExperimentalStructuralOwner(configuration, redacted)" }
    public var debugDescription: String { description }
}
