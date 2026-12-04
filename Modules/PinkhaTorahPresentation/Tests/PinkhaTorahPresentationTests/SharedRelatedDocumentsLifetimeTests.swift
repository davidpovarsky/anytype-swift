#if canImport(SwiftUI)
import Foundation
import PinkhaKit
import Testing
import TorahInspectorCore
@testable import PinkhaTorahPresentation

@Suite("Shared related-document owner lifetime", .timeLimit(.minutes(1)))
@MainActor
struct SharedRelatedDocumentsLifetimeTests {
    @Test
    func retiredBadgeCannotReplaceTheOriginalContext() async throws {
        let item = TorahAssociationItem(kind: .ref, role: .context, providerID: "sefaria",
            externalID: "Genesis 1:1", canonicalKey: "Genesis 1:1", labelHe: "בראשית")
        let record = TorahStoredAssociationRecord(
            location: .init(spaceId: "space", target: .block(objectId: "document", blockId: "old-block")),
            item: item)
        let session = TorahEditorSession(spaceId: "space", objectId: "document",
            workspace: try AnytypeTorahWorkspace.sefaria(),
            associations: LifetimeUnusedAssociations(records: [record]), notesService: LifetimeRelatedNotes())
        await session.refreshAssociationSnapshot()
        #expect(session.linkedAssociationCount(blockId: "old-block") == 1)
        let originalContext = session.associationContext
        let originalAssociations = session.currentAssociations
        session.deactivateDocument()
        session.openLinkedAssociations(blockId: "old-block")
        #expect(session.associationContext == originalContext)
        #expect(session.currentAssociations == originalAssociations)
        #expect(!session.canOpenAssociation(item))
        #expect(session.selection == nil)
        #expect(!session.isInspectorPending)
    }

    @Test
    func retiredMalformedAssociationDoesNotPublishAnError() throws {
        let session = TorahEditorSession(spaceId: "space", objectId: "document",
            workspace: try AnytypeTorahWorkspace.sefaria(),
            associations: LifetimeUnusedAssociations(), notesService: LifetimeRelatedNotes())
        let item = TorahAssociationItem(kind: .ref, role: .context, providerID: "sefaria",
            externalID: "Genesis 1:1", canonicalKey: "Genesis 1:1", labelHe: "בראשית",
            customMetadata: [TorahNoteSourceIdentity.metadataKey: "malformed-original-metadata"])
        session.message = "current document message"
        session.deactivateDocument()
        session.openAssociation(item)
        #expect(session.message == "current document message")
        #expect(session.persistenceState == nil)
        #expect(session.selection == nil)
    }

    @Test
    func retiredReferenceDoesNotDispatchToItsProvider() async throws {
        let provider = LifetimeReferenceProvider(suspended: false)
        let session = try makeReferenceSession(provider)
        let result = try #require(try await session.search(query: "Genesis", scope: .references).first)
        session.deactivateDocument()
        await session.openReference(result)
        #expect(await provider.resolutions == 0)
        #expect(session.selection == nil)
        #expect(session.message == nil)
    }

    @Test(arguments: [0, 1, 2, 3], [false, true])
    func lateResolvedReferenceRespectsItsOriginalIntention(retirement: Int, failure: Bool) async throws {
        let provider = LifetimeReferenceProvider(suspended: true)
        let session = try makeReferenceSession(provider)
        let result = try #require(try await session.search(query: "Genesis", scope: .references).first)
        let pending = Task { await session.openReference(result) }
        await provider.waitUntilStarted()
        switch retirement {
        case 0:
            session.deactivateDocument()
            session.activateDocument()
        case 1:
            session.presentSearch(scope: .block("replacement-block"))
        case 2:
            session.activatePresentationHost(.properties)
        default: break // The original, still-current request must remain usable.
        }
        await provider.finish(failure: failure)
        await pending.value
        if retirement == 3 {
            if failure {
                #expect(session.selection == nil)
                #expect(session.message != nil)
            } else {
                #expect(session.selection?.relationshipRef == "Genesis 1:1")
                #expect(session.message == nil)
            }
        } else {
            #expect(session.selection == nil)
            #expect(session.message == nil)
        }
    }

    private func makeReferenceSession(_ provider: LifetimeReferenceProvider) throws -> TorahEditorSession {
        let registry = try PinkhaKit.TorahProviderRegistry(referenceProviders: [provider],
            topicProviders: [], lexicalProviders: [], defaultProviderID: "sefaria")
        return TorahEditorSession(spaceId: "space", objectId: "document",
            workspace: .init(registry: registry),
            associations: LifetimeUnusedAssociations(), notesService: LifetimeRelatedNotes())
    }

    @Test
    func coldExactSourceWaitsForOriginalPreparation() async throws {
        let gate = SourcePreparationGate()
        let session = try makePreparationSession(gate)
        let selection = exactSelection()
        session.openResolvedReferenceFromStandaloneSearch(selection)
        let pending = try #require(session.pendingSourcePreparation)
        #expect(session.selection == nil)
        #expect(session.isInspectorPending)
        await gate.waitUntilStarted()
        #expect(session.selection == nil)
        gate.finish()
        await pending.value
        #expect(session.selection == selection)
        #expect(!session.isInspectorPending)
    }

    @Test
    func failedPreparationPublishesNoInspector() async throws {
        let gate = SourcePreparationGate()
        let session = try makePreparationSession(gate)
        session.openResolvedReferenceFromStandaloneSearch(exactSelection())
        let pending = try #require(session.pendingSourcePreparation)
        await gate.waitUntilStarted()
        gate.finish(throwing: SourcePreparationFailure.unavailable)
        await pending.value
        #expect(session.selection == nil)
        #expect(!session.isInspectorPending)
        #expect(session.message != nil)
    }

    @Test(arguments: [0, 1, 2])
    func retiredIntentionRejectsLatePreparation(retirement: Int) async throws {
        let gate = SourcePreparationGate()
        let session = try makePreparationSession(gate)
        session.openResolvedReferenceFromStandaloneSearch(exactSelection())
        let pending = try #require(session.pendingSourcePreparation)
        await gate.waitUntilStarted()
        switch retirement {
        case 0:
            session.deactivateDocument()
            session.activateDocument()
        case 1:
            session.activatePresentationHost(.properties)
        default:
            session.presentSearch(scope: .document)
        }
        // The original provider may finish with a non-cancellation error after
        // its consumer was cancelled. It must not publish stale UI or an alert.
        gate.finish(throwing: SourcePreparationFailure.unavailable)
        await pending.value
        #expect(session.selection == nil)
        #expect(!session.isInspectorPending)
        #expect(session.message == nil)
    }

    @Test
    func exactSourceSearchHandoffWaitsForActualDismissal() async throws {
        let gate = SourcePreparationGate()
        let session = try makePreparationSession(gate)
        let selection = exactSelection()
        session.presentSearch(scope: .document)
        session.openResolvedReferenceFromStandaloneSearch(selection)
        let pending = try #require(session.pendingSourcePreparation)
        await gate.waitUntilStarted()
        #expect(session.isSearchPresented)
        gate.finish()
        await pending.value
        #expect(!session.isSearchPresented)
        #expect(session.selection == nil)
        #expect(session.isInspectorPending)
        session.searchDidDismiss()
        #expect(session.selection == selection)
        #expect(!session.isInspectorPending)
    }

    @Test
    func dismissedSearchRejectsItsLatePreparedSelection() async throws {
        let gate = SourcePreparationGate()
        let session = try makePreparationSession(gate)
        session.presentSearch(scope: .document)
        session.openResolvedReferenceFromStandaloneSearch(exactSelection())
        let pending = try #require(session.pendingSourcePreparation)
        await gate.waitUntilStarted()
        session.isSearchPresented = false
        session.searchDidDismiss()
        gate.finish()
        await pending.value
        #expect(session.selection == nil)
        #expect(!session.isInspectorPending)
    }

    private func makePreparationSession(_ gate: SourcePreparationGate) throws -> TorahEditorSession {
        TorahEditorSession(spaceId: "space", objectId: "document",
            workspace: try AnytypeTorahWorkspace.sefaria(),
            associations: LifetimeUnusedAssociations(), notesService: LifetimeRelatedNotes(),
            sourcePrepare: { try await gate.prepare() })
    }

    private func exactSelection() -> TorahInspectorSelection {
        .init(source: .init(providerID: "sefaria", stableBookID: "Genesis",
            editionID: "original-edition", profileID: "original-profile",
            generationID: "original-generation", canonicalRef: "Genesis 1:1", sectionRef: "Genesis 1"))
    }

    @Test
    func openingANotePreservesItsOriginalBlockTarget() async throws {
        let notes = LifetimeRelatedNotes()
        notes.navigationTarget = (objectID: "other-document", blockID: "original-block")
        let session = TorahEditorSession(
            spaceId: "space", objectId: "document",
            workspace: try AnytypeTorahWorkspace.sefaria(),
            associations: LifetimeUnusedAssociations(), notesService: notes
        )
        let selection = TorahInspectorSelection(providerID: "sefaria", canonicalRef: "Genesis 1")
        session.selection = selection
        let open = try #require(session.hostActions.onOpenNote)
        let destination: (objectID: String, blockID: String?) = await withCheckedContinuation { completion in
            session.installOpenObjectHandler { objectID, blockID in
                completion.resume(returning: (objectID, blockID))
            }
            open(.init(id: "global-block-note", selectedText: "", note: "Original note"), selection, {})
        }
        #expect(destination.objectID == "other-document")
        #expect(destination.blockID == "original-block")
    }

    @Test
    func documentRetirementFencesRelatedCacheUntilExplicitReactivation() async throws {
        let notes = LifetimeRelatedNotes()
        let session = TorahEditorSession(
            spaceId: "space", objectId: "document",
            workspace: try AnytypeTorahWorkspace.sefaria(),
            associations: LifetimeUnusedAssociations(), notesService: notes
        )
        let selection = TorahInspectorSelection(providerID: "sefaria", canonicalRef: "Genesis 1")
        let first = try await session.repository.relatedDocuments(for: selection)
        #expect(first.documents.first?.title == "Version 1")
        #expect(try await session.repository.relatedDocuments(for: selection) == first)
        #expect(notes.calls == 1)

        session.deactivateDocument()
        do {
            _ = try await session.repository.relatedDocuments(for: selection)
            Issue.record("The shared session retained related-read authority after leaving its document")
        } catch TorahRelatedDocumentsAccessError.invalidated { }
        #expect(notes.calls == 1)

        session.activateDocument()
        let fresh = try await session.repository.relatedDocuments(for: selection)
        #expect(fresh.documents.first?.title == "Version 2")
        #expect(notes.calls == 2)
    }
}

private actor LifetimeReferenceProvider: ReferenceProvider {
    nonisolated let providerID = "sefaria"
    private let suspended: Bool
    private(set) var resolutions = 0
    private var started: CheckedContinuation<Void, Never>?
    private var completion: CheckedContinuation<ResolvedReference, any Error>?

    init(suspended: Bool) { self.suspended = suspended }

    func suggestReferences(query: String, limit: Int) async throws -> [ReferenceCandidate] {
        [.init(id: "Genesis 1:1", label: "Genesis 1:1")]
    }

    func resolveReference(_ input: String) async throws -> ResolvedReference {
        resolutions += 1
        if !suspended { return resolved() }
        return try await withCheckedThrowingContinuation { continuation in
            completion = continuation
            let waiter = started
            started = nil
            waiter?.resume()
        }
    }

    func waitUntilStarted() async {
        if resolutions > 0 { return }
        await withCheckedContinuation { started = $0 }
    }

    func finish(failure: Bool) {
        let continuation = completion
        completion = nil
        if failure { continuation?.resume(throwing: SourcePreparationFailure.unavailable) }
        else { continuation?.resume(returning: resolved()) }
    }

    private func resolved() -> ResolvedReference {
        .init(canonical: "Genesis 1:1", labelHe: "בראשית",
              nodeType: "JaggedArrayNode", depth: 1, startIndexes: [1], endIndexes: [1])
    }
}

private enum SourcePreparationFailure: Error { case unavailable }

@MainActor
private final class SourcePreparationGate {
    private var didStart = false
    private var started: CheckedContinuation<Void, Never>?
    private var completion: CheckedContinuation<Void, any Error>?

    func prepare() async throws {
        try await withCheckedThrowingContinuation { continuation in
            completion = continuation
            didStart = true
            let waiter = started
            started = nil
            waiter?.resume()
        }
    }

    func waitUntilStarted() async {
        if didStart { return }
        await withCheckedContinuation { started = $0 }
    }

    func finish(throwing error: (any Error)? = nil) {
        let continuation = completion
        completion = nil
        if let error { continuation?.resume(throwing: error) }
        else { continuation?.resume() }
    }
}

/// Controller wiring evidence only; no native persistence or ACL proof.
@MainActor
private final class LifetimeRelatedNotes: TorahEditorNotesService {
    var calls = 0
    var navigationTarget: (objectID: String, blockID: String?)?
    func relatedDocuments(for selection: TorahInspectorSelection) async throws -> TorahRelatedDocumentsSnapshot {
        calls += 1
        return .init(documents: [
            .init(id: "related", spaceID: "space", objectID: "related", title: "Version " + String(calls),
                  sourceReference: selection.relationshipRef)
        ], coverage: .indexedDocumentsOnly)
    }
    func notes(for selection: TorahInspectorSelection) async throws -> [TorahInspectorNote] { [] }
    func createNote(for selection: TorahInspectorSelection,
                    authorize: @escaping TorahAssociationWriteAuthorization) async throws -> T5NoteCreationOutcome {
        throw CancellationError()
    }
    func noteObjectId(noteId: String, for selection: TorahInspectorSelection) async throws -> String? { nil }
    func noteTarget(noteId: String, for selection: TorahInspectorSelection) async throws -> (objectID: String, blockID: String?)? {
        navigationTarget
    }
    func unlink(noteId: String, for selection: TorahInspectorSelection,
                authorize: @escaping TorahAssociationWriteAuthorization) async throws { throw CancellationError() }
    func unlink(document: TorahRelatedDocument, for selection: TorahInspectorSelection,
                authorize: @escaping TorahAssociationWriteAuthorization) async throws { throw CancellationError() }
}

private actor LifetimeUnusedAssociations: TorahAssociationSnapshotRepository {
    private let records: [TorahStoredAssociationRecord]
    init(records: [TorahStoredAssociationRecord] = []) { self.records = records }
    func listAssociationRecords(objectId: String, spaceId: String) async throws -> [TorahStoredAssociationRecord] { records }
    func listDocumentAssociations(objectId: String, spaceId: String) async throws -> [TorahAssociationItem] { [] }
    func listBlockAssociations(objectId: String, blockId: String, spaceId: String) async throws -> [TorahAssociationItem] { [] }
    func addAssociation(_ item: TorahAssociationItem, target: TorahAssociationTarget, spaceId: String,
                        authorize: @escaping TorahAssociationWriteAuthorization) async throws -> TorahAssociationItem {
        throw CancellationError()
    }
    func addAssociation(_ item: TorahAssociationItem, target: TorahAssociationTarget, spaceId: String) async throws -> TorahAssociationItem {
        throw CancellationError()
    }
    func upsertAssociation(_ item: TorahAssociationItem, target: TorahAssociationTarget, spaceId: String) async throws -> TorahAssociationItem {
        throw CancellationError()
    }
    func updateAssociation(_ item: TorahAssociationItem, target: TorahAssociationTarget, spaceId: String) async throws -> TorahAssociationItem {
        throw CancellationError()
    }
    func removeAssociation(associationId: String, target: TorahAssociationTarget, spaceId: String,
                           authorize: @escaping TorahAssociationWriteAuthorization) async throws {
        try await authorize()
        try await removeAssociation(associationId: associationId, target: target, spaceId: spaceId)
    }
    func removeAssociation(associationId: String, target: TorahAssociationTarget, spaceId: String) async throws {
        throw CancellationError()
    }
}
#endif
