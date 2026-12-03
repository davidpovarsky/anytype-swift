import Foundation
import OtzariaSharedCorpus
import OtzariaSharedZayit
import PinkhaKit
import TorahInspectorCore

/// A retained view of the original runtime. The original reader/engine own all
/// I/O, validation, cancellation and leases; this value only joins their APIs.
public struct PinkhaSharedCorpusRuntime: Sendable {
    public let reader: OtzariaCorpusReader
    public let registrations: [TorahProviderRegistration]
    public let availability: @Sendable () async throws -> TorahCorpusAvailability
    public let retire: @Sendable () async -> Void

    public init(reader: OtzariaCorpusReader, registrations: [TorahProviderRegistration],
                availability: @escaping @Sendable () async throws -> TorahCorpusAvailability = {
                    throw TorahProviderError.capabilityUnavailable("otzaria")
                },
                retire: @escaping @Sendable () async -> Void) {
        self.reader = reader
        self.registrations = registrations
        self.availability = availability
        self.retire = retire
    }
}

public struct PinkhaSharedTorahStatus: Sendable {
    public let providerIDs: Set<String>
    public let localFailure: String?
}

public enum PinkhaSharedTorahError: Error, LocalizedError, Sendable {
    case localUnavailable(String)

    public var errorDescription: String? {
        switch self { case .localUnavailable(let reason): reason }
    }
}

/// Shared consumer composition over the original PinkhaKit Sefaria providers
/// and original Otzaria runtime. No SQL/index/HTTP engine or relation store is
/// copied. Construction performs no I/O; local preparation uses the host's
/// actual App Group/profile and original Zayit validator supplied by its factory.
public final class PinkhaSharedTorahService: Sendable {
    public typealias LocalRuntimeFactory = @Sendable () async throws -> PinkhaSharedCorpusRuntime
    public let registry: TorahInspectorCore.TorahProviderRegistry
    public let workspace: AnytypeTorahWorkspace
    private let prepared: PinkhaPreparedTorahSources

    /// Uses the existing installer/App Group contract and the original Zayit
    /// opener. Missing artifacts, entitlements or installations stay unavailable;
    /// this never installs a corpus or substitutes an existence-only validator.
    public static func appGroup(
        profileID: String = "production", profileVersion: Int = 1,
        attribution: [TorahSourceAttribution],
        transport: any TorahHTTPTransport = URLSessionTorahTransport()
    ) throws -> PinkhaSharedTorahService {
        try PinkhaSharedTorahService(localRuntime: {
            guard OtzariaSharedZayitRuntime.isNativeArtifactAvailable else {
                throw PinkhaSharedTorahError.localUnavailable("Otzaria is unavailable in this build.")
            }
            let paths = try TorahCorpusPaths.resolveAppGroup(profileID: profileID, profileVersion: profileVersion)
            let original = try await OtzariaSharedZayitRuntime(paths: paths, attribution: attribution)
            return try PinkhaSharedCorpusRuntime(reader: original.reader,
                registrations: original.providerRegistrations(),
                availability: { try await original.availability() },
                retire: { await original.retire() })
        }, transport: transport)
    }

    public init(localRuntime: LocalRuntimeFactory?,
                transport: any TorahHTTPTransport = URLSessionTorahTransport(),
                baseURL: URL = URL(string: "https://www.sefaria.org")!) throws {
        let registry = TorahInspectorCore.TorahProviderRegistry()
        let client = SefariaClient(transport: transport, baseURL: baseURL)
        let references = SefariaReferenceProvider(client: client)
        let texts = SefariaTextProvider(client: client)
        let relationships = SefariaRelationshipProvider(client: client)
        let prepared = PinkhaPreparedTorahSources(registry: registry, localFactory: localRuntime,
            sefaria: PinkhaSefariaRegistration.make(texts: texts, relationships: relationships, baseURL: baseURL))
        let local = PinkhaSharedCorpusProvider(prepared: prepared, registry: registry)
        let routing = try PinkhaKit.TorahProviderRegistry(
            referenceProviders: [references, local],
            topicProviders: [SefariaTopicProvider(client: client)],
            lexicalProviders: [SefariaLexicalProvider(client: client)],
            textProviders: [texts, local],
            relationshipProviders: [relationships, local],
            hierarchyProviders: [SefariaHierarchyProvider(client: client), local],
            defaultProviderID: references.providerID)
        self.registry = registry
        self.prepared = prepared
        workspace = AnytypeTorahWorkspace(registry: routing, verifySourceTransfer: { transfer in
            if transfer.providerID == "otzaria" { _ = try await prepared.reader() }
            else { _ = try await prepared.prepare() }
            return try await PinkhaSharedSourceVerifier.verify(transfer, registry: registry,
                allowNetwork: transfer.providerID == "sefaria")
        })
    }

    /// The caller awaits registration before installing the common Hanlin tool
    /// contributor. A missing/incompatible local runtime is recorded truthfully;
    /// it never registers local text/search capabilities or falls back online.
    public func prepare() async throws -> PinkhaSharedTorahStatus {
        let result = try await prepared.prepare()
        return .init(providerIDs: result.providerIDs, localFailure: result.localFailure)
    }

    /// The SAME original runtime validates manifests, generation, original
    /// engine and leases. A registration or missing error is not a ready claim.
    /// Preparation also makes the retained registry available to the Inspector.
    public func corpusAvailability() async throws -> TorahCorpusAvailability {
        try await prepared.corpusAvailability()
    }

    public func retire() async { await prepared.retire() }
}

actor PinkhaPreparedTorahSources {
    struct Prepared: Sendable {
        let runtime: PinkhaSharedCorpusRuntime?
        let providerIDs: Set<String>
        let localFailure: String?
    }
    private let registry: TorahInspectorCore.TorahProviderRegistry
    private let localFactory: PinkhaSharedTorahService.LocalRuntimeFactory?
    private let sefaria: TorahProviderRegistration
    private var preparing: Task<Prepared, Error>?
    private var preparationID: UUID?
    private var completed: Prepared?
    private var hasRegisteredSefaria = false
    private var isRetired = false

    init(registry: TorahInspectorCore.TorahProviderRegistry,
         localFactory: PinkhaSharedTorahService.LocalRuntimeFactory?, sefaria: TorahProviderRegistration) {
        self.registry = registry; self.localFactory = localFactory; self.sefaria = sefaria
    }

    func prepare(retryUnavailable: Bool = false) async throws -> Prepared {
        guard !isRetired else { throw TorahProviderError.unavailable("shared-torah") }
        try Task.checkCancellation()
        if retryUnavailable, let completed, completed.runtime == nil {
            preparing = nil
            self.completed = nil
        }
        if preparing == nil {
            let registry = registry
            let localFactory = localFactory
            let sefaria = sefaria
            let registerSefaria = !hasRegisteredSefaria
            preparationID = UUID()
            preparing = Task {
                if registerSefaria { try await registry.register(sefaria) }
                guard let localFactory else {
                    return Prepared(runtime: nil, providerIDs: ["sefaria"],
                        localFailure: TorahProviderError.unavailable("otzaria").localizedDescription)
                }
                var runtime: PinkhaSharedCorpusRuntime?
                var registered: [String] = []
                do {
                    let loaded = try await localFactory()
                    runtime = loaded
                    try Task.checkCancellation()
                    guard loaded.registrations.contains(where: { $0.descriptor.id == "otzaria" }) else {
                        throw TorahProviderError.invalidRegistration("The original local text provider is missing.")
                    }
                    for registration in loaded.registrations {
                        try await registry.register(registration)
                        registered.append(registration.descriptor.id)
                    }
                    return Prepared(runtime: loaded, providerIDs: Set(registered).union(["sefaria"]), localFailure: nil)
                } catch {
                    for id in registered { await registry.unregister(providerID: id) }
                    await runtime?.retire()
                    if error is CancellationError { throw error }
                    return Prepared(runtime: nil, providerIDs: ["sefaria"], localFailure: error.localizedDescription)
                }
            }
        }
        guard let preparing, let preparationID else { throw TorahProviderError.unavailable("shared-torah") }
        let result = try await preparing.value
        try Task.checkCancellation()
        guard !isRetired else { throw TorahProviderError.unavailable("shared-torah") }
        // A slow waiter from an already-completed attempt must not overwrite
        // a newer retry's state or permit a second original runtime to start.
        if self.preparationID == preparationID {
            completed = result
            hasRegisteredSefaria = true
        }
        return result
    }

    func reader() async throws -> OtzariaCorpusReader {
        let state = try await prepare(retryUnavailable: true)
        guard let runtime = state.runtime else {
            throw PinkhaSharedTorahError.localUnavailable(state.localFailure ?? "Otzaria is unavailable.")
        }
        return runtime.reader
    }

    func corpusAvailability() async throws -> TorahCorpusAvailability {
        let state = try await prepare(retryUnavailable: true)
        guard let runtime = state.runtime else {
            throw PinkhaSharedTorahError.localUnavailable(state.localFailure ?? "Otzaria is unavailable.")
        }
        let availability = try await runtime.availability()
        try Task.checkCancellation()
        guard !isRetired else { throw TorahProviderError.unavailable("shared-torah") }
        return availability
    }

    func retire() async {
        guard !isRetired else { return }
        isRetired = true
        preparing?.cancel()
        let result = await preparing?.result
        let descriptors = await registry.descriptors()
        for descriptor in descriptors { await registry.unregister(providerID: descriptor.id) }
        if let result, case .success(let prepared) = result { await prepared.runtime?.retire() }
    }
}
