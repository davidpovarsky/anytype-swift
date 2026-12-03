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
        let session = try makeSession(local: local)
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
        let session = try makeSession(online: .init(providerID: "sefaria", gate: gate))
        let presenter = TorahSourcesSearchPresenter(session: session, context: session.associationContext,
            searchQuery: "book", onOpenSelection: { _ in })
        let pending = Task { await presenter.performSearch() }
        await gate.waitUntilStarted()
        presenter.selectProvider("otzaria")
        await gate.release()
        await pending.value
        #expect(presenter.providerID == "otzaria")
        #expect(presenter.searchState == .idle)
        #expect(presenter.availableSearchScopes == [.references])
    }

    @Test
    func oldProviderResultCannotResolveOrApplyAfterProviderSwitch() async throws {
        let online = SelectionReferenceProvider(providerID: "sefaria")
        let session = try makeSession(online: online)
        let results = try await session.search(query: "book", scope: .references)
        let result = try #require(results.first)
        var applied = false
        let presenter = TorahSourcesSearchPresenter(session: session, context: session.associationContext,
            onSelectValue: { _ in applied = true }, onOpenSelection: { _ in })
        presenter.selectProvider("otzaria")
        await presenter.link(result)
        await presenter.openReference(result)
        #expect(!applied)
        let resolutions = await online.resolutions
        #expect(resolutions == 0)
    }

    private func makeSession(
        online: SelectionReferenceProvider = .init(providerID: "sefaria"),
        local: SelectionReferenceProvider = .init(providerID: "otzaria")
    ) throws -> TorahEditorSession {
        let registry = try PinkhaKit.TorahProviderRegistry(referenceProviders: [online, local],
            topicProviders: [], lexicalProviders: [], defaultProviderID: "sefaria")
        return TorahEditorSession(spaceId: "space", objectId: "document",
            workspace: AnytypeTorahWorkspace(registry: registry), associations: SelectionUnusedAssociations(),
            notesService: SelectionUnusedNotes())
    }
}

private actor SelectionReferenceProvider: ReferenceProvider {
    nonisolated let providerID: String
    let gate: SelectionSearchGate?
    private(set) var resolutions = 0

    init(providerID: String, gate: SelectionSearchGate? = nil) {
        self.providerID = providerID; self.gate = gate
    }

    func suggestReferences(query: String, limit: Int) async throws -> [ReferenceCandidate] {
        if let gate { await gate.suspend() }
        return [.init(id: "original-book-id", label: "Original book")]
    }

    func resolveReference(_ input: String) async throws -> ResolvedReference {
        resolutions += 1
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
private actor SelectionUnusedAssociations: TorahAssociationSnapshotRepository {
    func listAssociationRecords(objectId: String, spaceId: String) async throws -> [TorahStoredAssociationRecord] { [] }
    func listDocumentAssociations(objectId: String, spaceId: String) async throws -> [TorahAssociationItem] { [] }
    func listBlockAssociations(objectId: String, blockId: String, spaceId: String) async throws -> [TorahAssociationItem] { [] }
    func addAssociation(_ item: TorahAssociationItem, target: TorahAssociationTarget, spaceId: String,
                        authorize: @escaping TorahAssociationWriteAuthorization) async throws -> TorahAssociationItem { throw CancellationError() }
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
