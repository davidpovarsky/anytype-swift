import Foundation
import Security
import Darwin
#if PINKHA_DUAL_ENGINE_RUNTIME
import ProtobufMessages
#else
import AnyLib
#endif
@_spi(ManagedStructuralWriterRuntime) import PinkhaAnyEngine


/// Selects the native code contract, independently of which network is used.
/// A native application explicitly requests its linked, qualified application build.
public enum AnyEmbeddedBuild: String, Sendable, Codable {
    case upstreamV050
    case pinkhaNativeV1
    #if PINKHA_DUAL_ENGINE_RUNTIME
    case pinkhaUnifiedV1
    #if PINKHA_MANAGED_COMPLETE_RICH_RUNTIME
    case pinkhaUnifiedManagedCompleteRichV1
    #endif
    #if PINKHA_MANAGED_COMPLETE_RUNTIME
    case pinkhaUnifiedManagedCompleteV1
    #endif
    #if PINKHA_MANAGED_NETWORK_RUNTIME
    case pinkhaUnifiedManagedNetworkV1
    #endif
    #if PINKHA_MANAGED_STRUCTURAL_RUNTIME
    case pinkhaUnifiedManagedStructuralV1
    #endif
    #if PINKHA_MANAGED_SOURCE_RUNTIME
    case pinkhaUnifiedManagedSourceV1
    #endif
    #endif
    case pinkhaPreparedMigrationCandidateV1
    case pinkhaPreparedInlineMigrationCandidateV1
    case pinkhaPreparedFileMigrationCandidateV1
    case pinkhaPreparedComponentsCandidateV1
    case pinkhaPreparedComponentsCandidateV2
    case pinkhaManagedDocumentCandidateV1

    public static var linked: Self {
        #if PINKHA_MANAGED_COMPLETE_RICH_RUNTIME
        return .pinkhaUnifiedManagedCompleteRichV1
        #elseif PINKHA_MANAGED_COMPLETE_RUNTIME
        return .pinkhaUnifiedManagedCompleteV1
        #elseif PINKHA_MANAGED_NETWORK_RUNTIME
        return .pinkhaUnifiedManagedNetworkV1
        #elseif PINKHA_MANAGED_STRUCTURAL_RUNTIME
        return .pinkhaUnifiedManagedStructuralV1
        #elseif PINKHA_MANAGED_SOURCE_RUNTIME
        return .pinkhaUnifiedManagedSourceV1
        #elseif PINKHA_DUAL_ENGINE_RUNTIME
        return .pinkhaUnifiedV1
        #elseif PINKHA_MANAGED_DOCUMENT_RUNTIME
        return .pinkhaManagedDocumentCandidateV1
        #elseif PINKHA_PREPARED_COMPONENTS_V2_RUNTIME
        return .pinkhaPreparedComponentsCandidateV2
        #elseif PINKHA_PREPARED_COMPONENTS_RUNTIME
        return .pinkhaPreparedComponentsCandidateV1
        #elseif PINKHA_PREPARED_FILE_MIGRATION_RUNTIME
        return .pinkhaPreparedFileMigrationCandidateV1
        #elseif PINKHA_PREPARED_INLINE_MIGRATION_RUNTIME
        return .pinkhaPreparedInlineMigrationCandidateV1
        #elseif PINKHA_PREPARED_MIGRATION_RUNTIME
        return .pinkhaPreparedMigrationCandidateV1
        #elseif PINKHA_NATIVE_RUNTIME
        return .pinkhaNativeV1
        #else
        return .upstreamV050
        #endif
    }

    public var supportsNativeApplication: Bool {
        switch self {
        case .pinkhaNativeV1: return true
        #if PINKHA_DUAL_ENGINE_RUNTIME
        case .pinkhaUnifiedV1: return true
        #if PINKHA_MANAGED_COMPLETE_RICH_RUNTIME
        case .pinkhaUnifiedManagedCompleteRichV1: return true
        #endif
        #if PINKHA_MANAGED_COMPLETE_RUNTIME
        case .pinkhaUnifiedManagedCompleteV1: return true
        #endif
        #if PINKHA_MANAGED_NETWORK_RUNTIME
        case .pinkhaUnifiedManagedNetworkV1: return true
        #endif
        #if PINKHA_MANAGED_STRUCTURAL_RUNTIME
        case .pinkhaUnifiedManagedStructuralV1: return true
        #endif
        #if PINKHA_MANAGED_SOURCE_RUNTIME
        case .pinkhaUnifiedManagedSourceV1: return true
        #endif
        #endif
        default: return false
        }
    }

    public var versionPrefix: String {
        switch self {
        case .upstreamV050: return "any v0.5.0 "
        case .pinkhaNativeV1: return "any v0.5.0-pinkha.1 "
        #if PINKHA_DUAL_ENGINE_RUNTIME
        case .pinkhaUnifiedV1: return "any " + PinkhaUnifiedRuntimeProfile.anyVersion + " "
        #if PINKHA_MANAGED_COMPLETE_RICH_RUNTIME
        case .pinkhaUnifiedManagedCompleteRichV1:
            return "any " + PinkhaUnifiedManagedCompleteRichRuntimeProfile.anyVersion + " "
        #endif
        #if PINKHA_MANAGED_COMPLETE_RUNTIME
        case .pinkhaUnifiedManagedCompleteV1:
            return "any " + PinkhaUnifiedManagedCompleteRuntimeProfile.anyVersion + " "
        #endif
        #if PINKHA_MANAGED_NETWORK_RUNTIME
        case .pinkhaUnifiedManagedNetworkV1:
            return "any " + PinkhaUnifiedManagedNetworkRuntimeProfile.anyVersion + " "
        #endif
        #if PINKHA_MANAGED_STRUCTURAL_RUNTIME
        case .pinkhaUnifiedManagedStructuralV1:
            return "any " + PinkhaUnifiedManagedStructuralRuntimeProfile.anyVersion + " "
        #endif
        #if PINKHA_MANAGED_SOURCE_RUNTIME
        case .pinkhaUnifiedManagedSourceV1:
            return "any " + PinkhaUnifiedManagedSourceRuntimeProfile.anyVersion + " "
        #endif
        #endif
        case .pinkhaPreparedMigrationCandidateV1: return "any v0.5.0-pinkha.prepared.1 "
        case .pinkhaPreparedInlineMigrationCandidateV1: return "any v0.5.0-pinkha.prepared.inline.1 "
        case .pinkhaPreparedFileMigrationCandidateV1: return "any v0.5.0-pinkha.prepared.file.1 "
        case .pinkhaPreparedComponentsCandidateV1: return "any v0.5.0-pinkha.prepared.components.1 "
        case .pinkhaPreparedComponentsCandidateV2: return "any v0.5.0-pinkha.prepared.components.2 "
        case .pinkhaManagedDocumentCandidateV1: return "any v0.5.0-pinkha.managed.1 "
        }
    }
}

/// Selecting the official network must be an explicit host decision.
public enum AnyEmbeddedNetwork: Sendable {
    case official
    case custom(nodeconfYAML: String, pushPeerID: String = "", pushAddresses: String = "")

    fileprivate var arguments: (String, String, String) {
        get throws {
            switch self {
            case .official:
                return ("", "", "")
            case .custom(let nodeconf, let peer, let addresses):
                guard !nodeconf.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
                      peer.isEmpty == addresses.isEmpty else {
                    throw AnyEmbeddedRuntimeError.invalidConfiguration
                }
                return (nodeconf, peer, addresses)
            }
        }
    }
}

/// A synchronous, generation-bound last-resort hook for iOS background-task
/// expiry. Normal shutdown must still drain the host and reconcile actor state.
public struct AnyEmbeddedEmergencyStop: Sendable {
    fileprivate let generation: UUID
    public func requestStop() { AnyRuntimeEmergencyRegistry.shared.signal(generation) }
}

private final class AnyRuntimeEmergencyRegistry: @unchecked Sendable {
    static let shared = AnyRuntimeEmergencyRegistry()
    private let lock = NSLock()
    private var generation: UUID?
    func install(_ value: UUID) {
        lock.lock(); defer { lock.unlock() }
        generation = value
    }
    func clear(_ value: UUID) {
        lock.lock(); defer { lock.unlock() }
        if generation == value { generation = nil }
    }
    func signal(_ value: UUID) {
        lock.lock(); defer { lock.unlock() }
        guard generation == value else { return }
        // Native StopNow is the upstream synchronous, non-draining signal.
        // Holding this lock prevents an old signal crossing a later boot.
        anyNativeStopNow()
    }
}

/// Holds a loopback address and the control capability for this one engine boot.
/// The patched mobile runtime requires the token on every route. It remains
/// independent of document membership and of Hanlin read/write consent.
public struct AnyEmbeddedSession: Sendable, CustomStringConvertible, CustomDebugStringConvertible {
    public let baseURL: URL
    public let generation: UUID
    public let engineVersion: String
    /// Resolved by the native parser and captured with this exact successful boot.
    /// Use this independent expectation when admitting an HTTP account/run binding.
    public let expectedNetworkID: String
    /// The configured policy captured by this successful start. This is neither
    /// a peer negotiation receipt nor a remote replication acknowledgement.
    public let managedReadPolicy: AnyEmbeddedManagedReadPolicy
    /// Read-only configuration of this successful original start. Construction
    /// remains private to Runtime; this value is not a qualification or token.
    /// Every existing seven/eight-input overload still captures disabled.
    public let managedStructuralWriterPolicy: AnyManagedStructuralWriterPolicy
    private let controlToken: String

    public enum ControlOperation: Sendable {
        case authenticate
        case signOut
        case shutdown
    }

    fileprivate init(baseURL: URL, engineVersion: String, expectedNetworkID: String,
                     managedReadPolicy: AnyEmbeddedManagedReadPolicy, controlToken: String,
                     managedStructuralWriterPolicy: AnyManagedStructuralWriterPolicy = .disabled) {
        self.baseURL = baseURL
        self.engineVersion = engineVersion
        self.expectedNetworkID = expectedNetworkID
        self.managedReadPolicy = managedReadPolicy
        self.managedStructuralWriterPolicy = managedStructuralWriterPolicy
        self.controlToken = controlToken
        self.generation = UUID()
    }

    public var emergencyStop: AnyEmbeddedEmergencyStop { .init(generation: generation) }
    /// Creates the scoped transport without revealing the managed token.
    public func dataClient(expectedAccountID: String) throws -> AnyHTTPClient {
        try .init(baseURL: baseURL, expectedAccountID: expectedAccountID,
                  authorization: AnyHTTPAuthorization(token: controlToken))
    }

    func authenticatedRead(path: String) -> URLRequest {
        var request = URLRequest(url: baseURL.appendingPathComponent("v1").appendingPathComponent(path))
        request.setValue(controlToken, forHTTPHeaderField: "X-Any-Control-Token")
        return request
    }


    public var description: String { "AnyEmbeddedSession(\(generation), control capability redacted)" }
    public var debugDescription: String { description }

    /// Wallet creation/restoration and Keychain ownership belong to the host.
    /// Callers must fence and drain document operations before changing account.
    func controlRequest(_ operation: ControlOperation, jsonBody: Data? = nil) -> URLRequest {
        let path: String
        let method: String
        switch operation {
        case .authenticate: path = "auth"; method = "POST"
        case .signOut: path = "auth"; method = "DELETE"
        case .shutdown: path = "shutdown"; method = "POST"
        }
        var request = URLRequest(url: baseURL.appendingPathComponent("v1").appendingPathComponent(path))
        request.httpMethod = method
        request.httpBody = jsonBody
        request.timeoutInterval = 30
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")
        request.setValue(controlToken, forHTTPHeaderField: "X-Any-Control-Token")
        return request
    }
}

/// An observation of the original Runtime's private active selected session.
/// It has no public initializer, decoder, UUID input or caller verifier. Retaining
/// it does not keep that session alive; Runtime rechecks it before delivery.
@_spi(ManagedStructuralWriterRuntime)
public struct AnyEmbeddedManagedStructuralSelection: Sendable {
    fileprivate let session: AnyEmbeddedSession
    fileprivate init(session: AnyEmbeddedSession) { self.session = session }
}

/// Owns the process-global AnyLib instance. No lifecycle call runs on MainActor.
/// This is a real iOS embedded runtime binding, not the application's backend switch.
public actor AnyEmbeddedRuntime {
    public static let shared = AnyEmbeddedRuntime()
    private var storeLease: AnyManagedInteropLease?
    private var active: AnyEmbeddedSession?
    private var controlGeneration: UUID?
    private init() {}

    public func currentSession() -> AnyEmbeddedSession? { active }

    /// The original Native application passes its genuine retained session,
    /// whose initializer is confined to this Runtime file. Current generation
    /// comes from private active, never a caller-supplied UUID or closure.
    @_spi(ManagedStructuralWriterRuntime)
    public func captureManagedStructuralSelection(
        for expected: AnyEmbeddedSession
    ) throws -> AnyEmbeddedManagedStructuralSelection {
        let observed = try requireManagedStructuralSession(expected)
        return .init(session: observed)
    }

    /// Used after the final awaited native account/run, consent and lease check.
    /// Both the observation and Native application's retained session must
    /// still identify the same actual active Runtime generation.
    @_spi(ManagedStructuralWriterRuntime)
    public func requireCurrentManagedStructuralSelection(
        _ selection: AnyEmbeddedManagedStructuralSelection,
        for expected: AnyEmbeddedSession
    ) throws {
        let observed = try requireManagedStructuralSession(expected)
        guard selection.session.generation == observed.generation,
              selection.session.engineVersion.utf8.elementsEqual(observed.engineVersion.utf8),
              selection.session.expectedNetworkID.utf8.elementsEqual(observed.expectedNetworkID.utf8),
              selection.session.managedStructuralWriterPolicy == observed.managedStructuralWriterPolicy else {
            throw AnyEmbeddedRuntimeError.sessionChanged
        }
    }

    private func requireManagedStructuralSession(_ expected: AnyEmbeddedSession) throws -> AnyEmbeddedSession {
        try Task.checkCancellation()
        guard let active else { throw AnyEmbeddedRuntimeError.notRunning }
        guard active.generation == expected.generation,
              active.engineVersion.utf8.elementsEqual(expected.engineVersion.utf8),
              active.expectedNetworkID.utf8.elementsEqual(expected.expectedNetworkID.utf8),
              active.managedStructuralWriterPolicy == expected.managedStructuralWriterPolicy else {
            throw AnyEmbeddedRuntimeError.sessionChanged
        }
        guard active.managedStructuralWriterPolicy == .experimentalV1 else {
            throw AnyManagedStructuralWriterSelectionError.disabledSelection
        }
        let requiredVersion = try active.managedStructuralWriterPolicy.requireLinkedRuntimeVersion()
        guard active.engineVersion.utf8.elementsEqual(requiredVersion.utf8) else {
            throw AnyManagedStructuralWriterSelectionError.wrongProfile
        }
        return active
    }

    /// Read-only selected-start preflight, also used by Native before creating
    /// its data directory. Disabled leaves the original startup checks alone.
    /// The real linked profile is deliberately nil; selection cannot fill it.
    /// Repeat this at Runtime entry rather than treating preflight as a lease.
    public static func requireManagedStructuralWriterSelection(
        _ policy: AnyManagedStructuralWriterPolicy, build: AnyEmbeddedBuild
    ) throws {
        guard policy != .disabled else { return }
        let requiredVersion = try policy.requireLinkedRuntimeVersion()
        #if PINKHA_DUAL_ENGINE_RUNTIME && PINKHA_MANAGED_STRUCTURAL_WRITER_START_ABI
        guard build == .linked,
              PinkhaAnyEmbeddedBridge.version().utf8.elementsEqual(requiredVersion.utf8) else {
            throw AnyManagedStructuralWriterSelectionError.wrongProfile
        }
        #else
        _ = requiredVersion
        throw AnyEmbeddedRuntimeError.unexpectedVersion
        #endif
    }

    public func start(dataDirectory: URL, network: AnyEmbeddedNetwork, build: AnyEmbeddedBuild = .upstreamV050) throws -> AnyEmbeddedSession {
        try start(dataDirectory: dataDirectory, network: network, build: build, managedReadPolicy: .disabled)
    }

    /// Additive explicit policy intake. Unsupported linked artifacts refuse
    /// before the shared-store lease, native reservation or listener is opened.
    /// There is no fallback to the original seven-input entry for an opt-in.
    public func start(dataDirectory: URL, network: AnyEmbeddedNetwork,
                      build: AnyEmbeddedBuild = .upstreamV050,
                      managedReadPolicy: AnyEmbeddedManagedReadPolicy) throws -> AnyEmbeddedSession {
        try start(dataDirectory: dataDirectory, network: network, build: build,
                  managedReadPolicy: managedReadPolicy, managedStructuralWriterPolicy: .disabled)
    }

    /// Explicit selected configuration uses the original Runtime and lease.
    /// It never derives writer admission from read policy or an artifact name.
    public func start(dataDirectory: URL, network: AnyEmbeddedNetwork,
                      build: AnyEmbeddedBuild = .upstreamV050,
                      managedReadPolicy: AnyEmbeddedManagedReadPolicy,
                      managedStructuralWriterPolicy: AnyManagedStructuralWriterPolicy) throws -> AnyEmbeddedSession {
        guard active == nil, storeLease == nil else { throw AnyEmbeddedRuntimeError.alreadyRunning }
        try Self.requireManagedStructuralWriterSelection(managedStructuralWriterPolicy, build: build)
        guard dataDirectory.isFileURL, dataDirectory.path.hasPrefix("/"),
              dataDirectory.path != "/" else {
            throw AnyEmbeddedRuntimeError.invalidConfiguration
        }
        try build.requireManagedReadPolicy(managedReadPolicy)
        let (nodeconf, pushPeer, pushAddresses) = try network.arguments
        #if PINKHA_DUAL_ENGINE_RUNTIME
        let version = PinkhaAnyEmbeddedBridge.version()
        #else
        guard let versionPointer = AnyLibVersion() else { throw AnyEmbeddedRuntimeError.unexpectedVersion }
        let version = String(cString: versionPointer)
        #endif
        #if PINKHA_DUAL_ENGINE_RUNTIME
        guard build == .linked, version == PinkhaUnifiedRuntimeProfile.anyRuntimeVersion else {
            throw AnyEmbeddedRuntimeError.unexpectedVersion
        }
        #else
        guard build == .linked, version.hasPrefix(build.versionPrefix) else { throw AnyEmbeddedRuntimeError.unexpectedVersion }
        #endif
        var random = [UInt8](repeating: 0, count: 32)
        let status = SecRandomCopyBytes(kSecRandomDefault, random.count, &random)
        guard status == errSecSuccess else {
            throw AnyEmbeddedRuntimeError.randomGenerationFailed(status)
        }
        let token = random.map { String(format: "%02x", $0) }.joined()
        let strings = [dataDirectory.path, "127.0.0.1:0", nodeconf, pushPeer, pushAddresses, "managed", token]
        guard strings.allSatisfy({ !$0.utf8.contains(0) }) else {
            throw AnyEmbeddedRuntimeError.invalidConfiguration
        }
        let lease = try AnyManagedInteropDirectory.leaseIfShared(dataDirectory)
        #if PINKHA_DUAL_ENGINE_RUNTIME
        let started: PinkhaAnyEmbeddedBridge.BoundStartResult?
        if managedStructuralWriterPolicy == .experimentalV1 {
            #if PINKHA_MANAGED_STRUCTURAL_WRITER_START_ABI
            started = PinkhaAnyEmbeddedBridge.startBoundWithManagedPolicies(dataDirectory: strings[0],
                listenAddress: strings[1], nodeConfiguration: strings[2], pushPeerID: strings[3],
                pushAddresses: strings[4], mode: strings[5], controlToken: strings[6],
                managedReadPolicy: managedReadPolicy.rawValue,
                managedStructuralWriterPolicy: managedStructuralWriterPolicy.rawValue)
            #else
            // Preflight refuses before the original directory lease. Never
            // downgrade a selected start if its nine-input symbol is absent.
            throw AnyEmbeddedRuntimeError.unexpectedVersion
            #endif
        } else {
            switch managedReadPolicy {
            case .disabled:
                started = PinkhaAnyEmbeddedBridge.startBound(dataDirectory: strings[0],
                    listenAddress: strings[1], nodeConfiguration: strings[2], pushPeerID: strings[3],
                    pushAddresses: strings[4], mode: strings[5], controlToken: strings[6])
            case .accountACLv1:
                #if PINKHA_MANAGED_NETWORK_RUNTIME
                started = PinkhaAnyEmbeddedBridge.startBoundWithManagedReadPolicy(dataDirectory: strings[0],
                    listenAddress: strings[1], nodeConfiguration: strings[2], pushPeerID: strings[3],
                    pushAddresses: strings[4], mode: strings[5], controlToken: strings[6],
                    managedReadPolicy: managedReadPolicy.rawValue)
                #else
                // The earlier preflight refuses this selection before a lease.
                throw AnyEmbeddedRuntimeError.unsupportedManagedReadPolicy
                #endif
            }
        }
        guard let result = started else {
            throw AnyEmbeddedRuntimeError.allocationFailed
        }
        guard result.code == 0 else {
            throw AnyEmbeddedRuntimeError.startFailed(code: result.code, message: result.message)
        }
        let address = result.address
        let expectedNetworkID = result.networkID
        #else
        let pointers = strings.map { strdup($0) }
        defer { pointers.forEach { free($0) } }
        guard pointers.allSatisfy({ $0 != nil }) else {
            throw AnyEmbeddedRuntimeError.allocationFailed
        }
        var result = AnyLibStartBoundWithMode(
            pointers[0], pointers[1], pointers[2], pointers[3],
            pointers[4], pointers[5], pointers[6]
        )
        guard result.code == 0 else {
            throw AnyEmbeddedRuntimeError.startFailed(code: result.code, message: Self.read(&result.message))
        }
        let address = Self.read(&result.address)
        let expectedNetworkID = Self.read(&result.network_id)
        #endif
        guard let url = URL(string: "http://" + address),
              url.host == "127.0.0.1", let port = url.port, port > 0,
              url.path.isEmpty else {
            anyNativeStop()
            throw AnyEmbeddedRuntimeError.invalidBoundAddress
        }
        guard !expectedNetworkID.isEmpty, expectedNetworkID.utf8.count <= 4096,
              expectedNetworkID.utf8.allSatisfy({ $0 > 32 && $0 != 127 }) else {
            anyNativeStop()
            throw AnyEmbeddedRuntimeError.invalidBoundNetwork
        }
        let session = AnyEmbeddedSession(baseURL: url, engineVersion: version,
            expectedNetworkID: expectedNetworkID, managedReadPolicy: managedReadPolicy, controlToken: token,
            managedStructuralWriterPolicy: managedStructuralWriterPolicy)
        storeLease = lease
        active = session
        AnyRuntimeEmergencyRegistry.shared.install(session.generation)
        return session
    }

    /// Sends owner controls over a fresh redirect-denying loopback session.
    /// Auth responses may contain a recovery phrase; hand them directly to the
    /// host's secure onboarding flow, never to diagnostics or analytics.
    public func executeControl(
        _ operation: AnyEmbeddedSession.ControlOperation, jsonBody: Data? = nil,
        expectedGeneration: UUID? = nil
    ) async throws -> Data {
        guard let active else { throw AnyEmbeddedRuntimeError.notRunning }
        if let expectedGeneration, expectedGeneration != active.generation { throw AnyEmbeddedRuntimeError.sessionChanged }
        guard controlGeneration == nil else { throw AnyEmbeddedRuntimeError.controlBusy }
        let requestGeneration = UUID()
        controlGeneration = requestGeneration
        defer {
            if controlGeneration == requestGeneration { controlGeneration = nil }
        }
        let configuration = URLSessionConfiguration.ephemeral
        configuration.urlCache = nil
        configuration.httpCookieStorage = nil
        configuration.httpShouldSetCookies = false
        let session = URLSession(configuration: configuration, delegate: AnyControlRedirectRefusal(), delegateQueue: nil)
        defer { session.invalidateAndCancel() }
        let (data, response) = try await session.data(for: active.controlRequest(operation, jsonBody: jsonBody))
        guard self.active?.generation == active.generation else {
            throw AnyEmbeddedRuntimeError.sessionChanged
        }
        guard let response = response as? HTTPURLResponse, (200..<300).contains(response.statusCode) else {
            throw AnyEmbeddedRuntimeError.controlHTTPStatus((response as? HTTPURLResponse)?.statusCode ?? 0)
        }
        return data
    }

    /// The owner must first cancel/drain its HTTP subscriptions and operations.
    /// This does not erase data and never deletes a corrupt store automatically.
    public func stop(expectedGeneration: UUID? = nil) {
        guard let active else { return }
        if let expectedGeneration, active.generation != expectedGeneration { return }
        AnyRuntimeEmergencyRegistry.shared.clear(active.generation)
        anyNativeStop()
        self.active = nil
        storeLease = nil
    }

    /// Await this while time remains in a background task. The main app's
    /// synchronous expiration callback still needs its own native lifecycle hook.
    public func stopNow(expectedGeneration: UUID? = nil) {
        guard let active else { return }
        if let expectedGeneration, active.generation != expectedGeneration { return }
        AnyRuntimeEmergencyRegistry.shared.clear(active.generation)
        anyNativeStopNow()
        self.active = nil
        if storeLease != nil {
            // StopNow only signals native cancellation. A different process may
            // acquire this database only after its native teardown really ends.
            Task.detached {
                anyNativeStop()
                await self.didDrainSharedStore()
            }
        }
    }

    private func didDrainSharedStore() { storeLease = nil }

    private static func read<T>(_ value: inout T) -> String {
        withUnsafePointer(to: &value) { pointer in
            pointer.withMemoryRebound(to: CChar.self, capacity: MemoryLayout<T>.size) {
                String(cString: $0)
            }
        }
    }
}


private final class AnyControlRedirectRefusal: NSObject, URLSessionTaskDelegate, Sendable {
    func urlSession(
        _ session: URLSession, task: URLSessionTask,
        willPerformHTTPRedirection response: HTTPURLResponse,
        newRequest request: URLRequest,
        completionHandler: @escaping @Sendable (URLRequest?) -> Void
    ) {
        completionHandler(nil)
    }
}

/// Calls only the library selected by this package; the unified target has no AnyLib binary dependency.
private func anyNativeStop() {
    #if PINKHA_DUAL_ENGINE_RUNTIME
    PinkhaAnyEmbeddedBridge.stop()
    #else
    AnyLibStop()
    #endif
}

private func anyNativeStopNow() {
    #if PINKHA_DUAL_ENGINE_RUNTIME
    PinkhaAnyEmbeddedBridge.stopNow()
    #else
    AnyLibStopNow()
    #endif
}
