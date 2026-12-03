import Foundation
import Testing
import TorahInspectorCore
@testable import PinkhaKit

@Suite("Space Notes reuse admitted T5 rows and fresh canonical links")
@MainActor
struct TorahSpaceNotesProjectionTests {
    private func identity(edition: String = "edition-a") throws -> TorahNoteSourceIdentity {
        try .init(source: .init(providerID: "sefaria", stableBookID: "Genesis", editionID: edition,
            generationID: "generation-a", canonicalRef: "Genesis 1:1", sectionRef: "Genesis 1",
            startLine: 1, endLine: 1))
    }
    private func row(_ object: String = "remote-note", space: String = "space", block: String? = nil,
                     kind: TorahRelatedDocumentKind = .note) -> TorahRelatedDocument {
        .init(id: object + (block ?? ""), spaceID: space, objectID: object, title: "A note elsewhere",
              sourceReference: "Genesis 1:1", kind: kind, blockID: block, canUnlink: true)
    }
    private func source(_ identity: TorahNoteSourceIdentity, id: String = "source") throws -> TorahAssociationItem {
        var item = identity.originalSource.item
        item.id = id
        item.customMetadata = [TorahNoteSourceIdentity.metadataKey: try identity.encodedMetadata()]
        return item
    }

    @Test func noteInAnotherDocumentNeedsNoOriginOrUISelectionID() async throws {
        let identity = try identity()
        let item = try source(identity)
        var reads: [TorahAssociationTarget] = []
        let rows = try await TorahSpaceNotesProjection.resolve(
            spaceID: "space", identity: identity, documents: [row(), row("article", kind: .document)]
        ) { target in reads.append(target); return [item] }
        #expect(reads == [.object(objectId: "remote-note")])
        #expect(rows.count == 1)
        #expect(rows.first?.document.objectID == "remote-note")
        #expect(rows.first?.sourceAssociations == [item])
        #expect(rows.first?.isUnversioned == false)
    }

    @Test func refusesCrossSpaceCandidatesBeforeReadingThem() async throws {
        let identity = try identity()
        var reads = 0
        await #expect(throws: TorahAssociationRepositoryError.targetOutsideSpace) {
            _ = try await TorahSpaceNotesProjection.resolve(
                spaceID: "space", identity: identity, documents: [row(space: "another-space")]
            ) { _ in reads += 1; return [] }
        }
        #expect(reads == 0)
    }

    @Test func sourceRemovalRetargetingAndDeletedNoteInvalidateRows() async throws {
        let identity = try identity()
        let original = try source(identity)
        var current = [original]
        let read: TorahSpaceNotesProjection.ReadAssociations = { _ in current }
        #expect(try await TorahSpaceNotesProjection.resolve(
            spaceID: "space", identity: identity, documents: [row()], readAssociations: read).count == 1)
        current = []
        #expect(try await TorahSpaceNotesProjection.resolve(
            spaceID: "space", identity: identity, documents: [row()], readAssociations: read).isEmpty)
        current = [try source(self.identity(edition: "different-edition"))]
        #expect(try await TorahSpaceNotesProjection.resolve(
            spaceID: "space", identity: identity, documents: [row()], readAssociations: read).isEmpty)
        #expect(try await TorahSpaceNotesProjection.resolve(
            spaceID: "space", identity: identity, documents: [row()]
        ) { _ in throw TorahAssociationRepositoryError.targetNotFound }.isEmpty)
    }

    @Test func legacySourceIsExplicitlyUnversionedAndCannotHideMalformedMetadata() async throws {
        let identity = try identity()
        let legacy = identity.originalSource.item
        let rows = try await TorahSpaceNotesProjection.resolve(
            spaceID: "space", identity: identity, documents: [row()]
        ) { _ in [legacy] }
        #expect(rows.first?.isUnversioned == true)
        var malformed = legacy
        malformed.customMetadata = [TorahNoteSourceIdentity.metadataKey: "{\"version\":99}"]
        await #expect(throws: TorahAssociationRepositoryError.malformedCanonicalData) {
            _ = try await TorahSpaceNotesProjection.resolve(
                spaceID: "space", identity: identity, documents: [row()]
            ) { _ in [malformed] }
        }
    }

    @Test func preservesExactBlockTargetAndRejectsDuplicateSourceIDs() async throws {
        let identity = try identity()
        let item = try source(identity)
        let document = row(block: "native-block")
        var reads: [TorahAssociationTarget] = []
        let rows = try await TorahSpaceNotesProjection.resolve(
            spaceID: "space", identity: identity, documents: [document, document]
        ) { target in reads.append(target); return [item] }
        #expect(rows.count == 1)
        #expect(rows.first?.target == .block(objectId: "remote-note", blockId: "native-block"))
        #expect(rows.first?.document.blockID == "native-block")
        #expect(reads.allSatisfy { $0 == .block(objectId: "remote-note", blockId: "native-block") })
        await #expect(throws: TorahAssociationRepositoryError.malformedCanonicalData) {
            _ = try await TorahSpaceNotesProjection.resolve(
                spaceID: "space", identity: identity, documents: [document]
            ) { _ in [item, item] }
        }
    }

    @Test func sourceQuoteNoteKeepsBlockNavigationAndIsNotUnlinkable() async throws {
        let identity = try identity()
        var quote = try source(identity)
        quote.role = .sourceQuote
        let rows = try await TorahSpaceNotesProjection.resolve(
            spaceID: "space", identity: identity, documents: [row(block: "quote-block")]
        ) { _ in [quote] }
        let note = try #require(rows.first)
        #expect(note.target == .block(objectId: "remote-note", blockId: "quote-block"))
        #expect(note.sourceAssociations == [quote])
        #expect(note.canUnlink == false)
    }

    @Test func permissionFailureAndCancellationAreNotEmptySuccess() async throws {
        let identity = try identity()
        await #expect(throws: TorahAssociationRepositoryError.permissionDenied) {
            _ = try await TorahSpaceNotesProjection.resolve(
                spaceID: "space", identity: identity, documents: [row()]
            ) { _ in throw TorahAssociationRepositoryError.permissionDenied }
        }
        let item = try source(identity)
        let cancelled = Task { @MainActor in
            try await TorahSpaceNotesProjection.resolve(
                spaceID: "space", identity: identity, documents: [row()]
            ) { _ in
                withUnsafeCurrentTask { $0?.cancel() }
                return [item]
            }
        }
        await #expect(throws: CancellationError.self) { _ = try await cancelled.value }
    }

    @Test func admittedUnlinkPreservesLaterLinksAndRefusesRetargetedIDs() async throws {
        let identity = try identity()
        let item = try source(identity)
        let rows = try await TorahSpaceNotesProjection.resolve(
            spaceID: "space", identity: identity, documents: [row()]
        ) { _ in [item] }
        let admitted = try #require(rows.first)
        let later = try source(identity, id: "later-link")
        #expect(try admitted.remainingSourceAssociations(in: [item, later]) == [item])
        #expect(try admitted.remainingSourceAssociations(in: [later]).isEmpty)
        let changed = try source(self.identity(edition: "different-edition"))
        #expect(throws: TorahAssociationRepositoryError.writeConflict("The note source association changed")) {
            try admitted.remainingSourceAssociations(in: [changed, later])
        }
    }
}
