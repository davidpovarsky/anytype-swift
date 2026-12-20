#if canImport(SwiftUI)
import Foundation
import PinkhaKit
import Testing
import TorahInspectorCore
@testable import PinkhaTorahPresentation

@Suite("Original provider routing and picker lifetime")
@MainActor
struct SharedProviderSelectionTests {
    @Test
    func explicitLocalProviderPreservesItsOpaqueAddressAndPayload() async throws {
        let local = SelectionReferenceProvider(providerID: "otzaria")
        let fixture = try makeSession(local: local)
        defer { fixture.cleanup() }
        let session = fixture.session
        let results = try await session.search(query: "book", scope: .references, providerID: "otzaria")
        let result = try #require(results.first)
        #expect(result.providerID == "otzaria")
        let selection = try await session.resolveReference(result)
        #expect(selection.providerID == "otzaria")
        #expect(selection.canonicalRef == "otzaria:v1:7:12")
        let association = try await session.resolveAssociationSelection(result, rawQuery: "book")
        #expect(association.providerID == "otzaria")
        #expect(association.canonicalKey == "otzaria:v1:7:12")
        #expect(association.providerPayload == "{\"original\":\"provider-payload\"}")
        #expect(association.customMetadata == nil)
    }

    @Test
    func providerSwitchRetiresAnAlreadySuspendedSearch() async throws {
        let gate = SelectionSearchGate()
        let fixture = try makeSession(online: .init(providerID: "sefaria", gate: gate))
        defer { fixture.cleanup() }
        let session = fixture.session
        let presenter = TorahSourcesSearchPresenter(session: session, context: session.associationContext,
            searchQuery: "book", onOpenSelection: { _ in })
        try #require(presenter.providerID == "sefaria")
        let pending = Task { await presenter.performSearch() }
        await gate.waitUntilStarted()
        fixture.preference.select(.otzaria)
        await gate.release()
        await pending.value
        #expect(presenter.providerID == "otzaria")
        #expect(presenter.searchState == .idle)
        #expect(presenter.availableSearchScopes == [.references])
    }

    @Test
    func oldProviderResultCannotResolveOrApplyAfterProviderSwitch() async throws {
        let online = SelectionReferenceProvider(providerID: "sefaria")
        let fixture = try makeSession(online: online)
        defer { fixture.cleanup() }
        let session = fixture.session
        let results = try await session.search(query: "book", scope: .references)
        let result = try #require(results.first)
        var applied = false
        let presenter = TorahSourcesSearchPresenter(session: session, context: session.associationContext,
            onSelectValue: { _ in applied = true }, onOpenSelection: { _ in })
        fixture.preference.select(.otzaria)
        try #require(result.providerID == "sefaria")
        try #require(presenter.providerID == "otzaria")
        await presenter.link(result)
        await presenter.openReference(result)
        #expect(!applied)
        let resolutions = await online.resolutions
        #expect(resolutions == 0)
    }

    @Test(arguments: [false, true])
    func retiredLinkClearsSavingWithoutClobberingTheNextWrite(switchProviderWhileResolving: Bool) async throws {
        let gate = SelectionSearchGate()
        let successorGate = switchProviderWhileResolving ? SelectionSearchGate() : nil
        let associations = SelectionAssociations(allowsWrites: true)
        let fixture = try makeSession(
            online: .init(providerID: "sefaria", resolutionGate: gate),
            local: .init(providerID: "otzaria", resolutionGate: successorGate),
            associations: associations
        )
        defer { fixture.cleanup() }
        let session = fixture.session
        let presenter = TorahSourcesSearchPresenter(session: session, context: session.associationContext,
            searchQuery: "book", onOpenSelection: { _ in })
        try #require(presenter.providerID == "sefaria")
        let onlineResults = try await session.search(query: "book", scope: .references, providerID: "sefaria")
        let online = try #require(onlineResults.first)
        let localResults = try await session.search(query: "book", scope: .references, providerID: "otzaria")
        let local = try #require(localResults.first)
        let pending = Task { await presenter.link(online) }
        await gate.waitUntilStarted()
        #expect(presenter.persistenceState == .saving)
        #expect(await associations.records.isEmpty)

        if let successorGate {
            fixture.preference.select(.otzaria)
            #expect(presenter.persistenceState == nil)
            guard presenter.providerID == local.providerID, presenter.persistenceState == nil else {
                await gate.release()
                await pending.value
                Issue.record("The new provider did not become active")
                return
            }
            let successor = Task { await presenter.link(local) }
            await successorGate.waitUntilStarted()
            #expect(presenter.persistenceState == .saving)
            await gate.release()
            await pending.value
            #expect(presenter.persistenceState == .saving)
            #expect(await associations.records.isEmpty)
            await successorGate.release()
            await successor.value
        } else {
            pending.cancel()
            await gate.release()
            await pending.value
            #expect(presenter.persistenceState == nil)
            #expect(await associations.records.isEmpty)
            fixture.preference.select(.otzaria)
            await presenter.link(local)
        }
        #expect(presenter.persistenceState == .saved)
        #expect(presenter.associations.map(\.providerID) == ["otzaria"])
        #expect(await associations.records.map(\.item.providerID) == ["otzaria"])
    }

    private func makeSession(
        online: SelectionReferenceProvider = .init(providerID: "sefaria"),
        local: SelectionReferenceProvider = .init(providerID: "otzaria"),
        associations: SelectionAssociations = .init()
    ) throws -> (session: TorahEditorSession, preference: TorahSourceEnginePreference, cleanup: () -> Void) {
        let registry = try PinkhaKit.TorahProviderRegistry(referenceProviders: [online, local],
            topicProviders: [], lexicalProviders: [], defaultProviderID: "sefaria")
        let suite = "SharedProviderSelectionTests." + UUID().uuidString
        let defaults = try #require(UserDefaults(suiteName: suite))
        // The production key is private. Seed this domain before init reads through the defaults search list.
        let key = "pinkha.sources.engine.v1"
        let initial = TorahSourceEnginePreference.Provider.sefaria.rawValue
        let cleanup = { defaults.removePersistentDomain(forName: suite) }
        defaults.setPersistentDomain([key: initial], forName: suite)
        let preference: TorahSourceEnginePreference
        do {
            let stored = defaults.persistentDomain(forName: suite)?[key] as? String
            try #require(stored == initial)
            preference = TorahSourceEnginePreference(defaults: defaults)
            try #require(preference.selected == .sefaria)
        } catch {
            cleanup()
            throw error
        }
        let session = TorahEditorSession(spaceId: "space", objectId: "document",
            workspace: AnytypeTorahWorkspace(registry: registry), associations: associations,
            notesService: SelectionUnusedNotes(), sourceEnginePreference: preference)
        return (session, preference, cleanup)
    }
}

private actor SelectionReferenceProvider: ReferenceProvider {
    nonisolated let providerID: String
    let gate: SelectionSearchGate?
    let resolutionGate: SelectionSearchGate?
    private(set) var resolutions = 0

    init(providerID: String, gate: SelectionSearchGate? = nil, resolutionGate: SelectionSearchGate? = nil) {
        self.providerID = providerID
        self.gate = gate
        self.resolutionGate = resolutionGate
    }

    func suggestReferences(query: String, limit: Int) async throws -> [ReferenceCandidate] {
        if let gate { await gate.suspend() }
        return [.init(id: "original-book-id", label: "Original book")]
    }

    func resolveReference(_ input: String) async throws -> ResolvedReference {
        resolutions += 1
        if let resolutionGate { await resolutionGate.suspend() }
        return .init(canonical: "otzaria:v1:7:12", labelHe: "מקור",
            payload: "{\"original\":\"provider-payload\"}", nodeType: "JaggedArrayNode",
            depth: 1, startIndexes: [12], endIndexes: [12])
    }
}

private actor SelectionSearchGate {
    private var started = false
    private var observation: CheckedContinuation<Void, Never>?
    private var continuation: CheckedContinuation<Void, Never>?
    func waitUntilStarted() async {
        if started { return }
        await withCheckedContinuation { observation = $0 }
    }
    func suspend() async {
        started = true
        observation?.resume(); observation = nil
        await withCheckedContinuation { continuation = $0 }
    }
    func release() { continuation?.resume(); continuation = nil }
}

/// These tests exercise routing and request lifetime only. No fixture is a
/// native mutation, transaction receipt, corpus license or permission grant.
private actor SelectionAssociations: TorahAssociationSnapshotRepository {
    private let allowsWrites: Bool
    private(set) var records: [TorahStoredAssociationRecord] = []

    init(allowsWrites: Bool = false) {
        self.allowsWrites = allowsWrites
    }

    func listAssociationRecords(objectId: String, spaceId: String) async throws -> [TorahStoredAssociationRecord] {
        records.filter { $0.objectId == objectId && $0.spaceId == spaceId }
    }
    func listDocumentAssociations(objectId: String, spaceId: String) async throws -> [TorahAssociationItem] { [] }
    func listBlockAssociations(objectId: String, blockId: String, spaceId: String) async throws -> [TorahAssociationItem] { [] }
    func addAssociation(_ item: TorahAssociationItem, target: TorahAssociationTarget, spaceId: String,
                        authorize: @escaping TorahAssociationWriteAuthorization) async throws -> TorahAssociationItem {
        guard allowsWrites else { throw CancellationError() }
        try await authorize()
        records.append(.init(location: .init(spaceId: spaceId, target: target), item: item))
        return item
    }
    func addAssociation(_ item: TorahAssociationItem, target: TorahAssociationTarget, spaceId: String) async throws -> TorahAssociationItem { throw CancellationError() }
    func upsertAssociation(_ item: TorahAssociationItem, target: TorahAssociationTarget, spaceId: String) async throws -> TorahAssociationItem { throw CancellationError() }
    func updateAssociation(_ item: TorahAssociationItem, target: TorahAssociationTarget, spaceId: String) async throws -> TorahAssociationItem { throw CancellationError() }
    func removeAssociation(associationId: String, target: TorahAssociationTarget, spaceId: String,
                           authorize: @escaping TorahAssociationWriteAuthorization) async throws { throw CancellationError() }
    func removeAssociation(associationId: String, target: TorahAssociationTarget, spaceId: String) async throws { throw CancellationError() }
}
/// Required original editor dependency; source-routing tests must never invoke
/// note persistence or pretend that a fixture grants a native note capability.
@MainActor
private final class SelectionUnusedNotes: TorahEditorNotesService {
    private func unexpected() throws -> Never {
        Issue.record("Provider routing unexpectedly invoked the note service")
        throw CancellationError()
    }
    func notes(for selection: TorahInspectorSelection) async throws -> [TorahInspectorNote] {
        try unexpected()
    }
    func relatedDocuments(for selection: TorahInspectorSelection) async throws -> TorahRelatedDocumentsSnapshot {
        try unexpected()
    }
    func createNote(for selection: TorahInspectorSelection,
                    authorize: @escaping TorahAssociationWriteAuthorization) async throws -> T5NoteCreationOutcome {
        try unexpected()
    }
    func noteObjectId(noteId: String, for selection: TorahInspectorSelection) async throws -> String? {
        try unexpected()
    }
    func unlink(noteId: String, for selection: TorahInspectorSelection,
                authorize: @escaping TorahAssociationWriteAuthorization) async throws {
        try unexpected()
    }
    func unlink(document: TorahRelatedDocument, for selection: TorahInspectorSelection,
                authorize: @escaping TorahAssociationWriteAuthorization) async throws {
        try unexpected()
    }
}

#endif
