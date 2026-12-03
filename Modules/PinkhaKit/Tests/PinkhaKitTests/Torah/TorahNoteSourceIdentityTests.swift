import Foundation
import Testing
@testable import PinkhaKit
import TorahInspectorCore

@Suite("Durable original note source admission")
struct TorahNoteSourceIdentityTests {
    @Test func generationChangesDoNotHideAnEditionButOtherSourcesRemainDistinct() throws {
        let first = try TorahNoteSourceIdentity(source: source(generation: "generation-a"))
        let reopened = try TorahNoteSourceIdentity(source: source(generation: "generation-b"))
        #expect(first == reopened)
        #expect(try first.encodedMetadata() == reopened.encodedMetadata())
        #expect(!first.isUnversioned)

        let otherEdition = try TorahNoteSourceIdentity(source: source(edition: "edition-b"))
        let otherProfile = try TorahNoteSourceIdentity(source: source(profile: "other-profile"))
        let otherBook = try TorahNoteSourceIdentity(source: source(book: "another-stable-book"))
        let otherRef = try TorahNoteSourceIdentity(source: source(reference: "Genesis 3:4", line: 4))
        let legacy = try TorahNoteSourceIdentity(unversionedProviderID: "sefaria", canonicalReference: "Genesis 3:3")
        // The unchanged original T5 flow indexes A and B by the same coarse
        // source. The service's durable identity must keep their pending flows apart.
        #expect(first.originalSource == otherEdition.originalSource)
        #expect(first.originalSource == legacy.originalSource)
        #expect(Set([first, reopened, otherEdition, otherProfile, otherBook, otherRef, legacy]).count == 6)

        let composed = try TorahNoteSourceIdentity(source: source(edition: "\u{00E9}"))
        let decomposed = try TorahNoteSourceIdentity(source: source(edition: "e\u{0301}"))
        #expect(composed != decomposed)
        #expect(Set([composed, decomposed]).count == 2)
    }

    @Test func selectedRelationshipRequiresARealResolvedAddressAndMatchingContext() throws {
        let section = source(reference: "Genesis 3", line: nil)
        let selection = TorahInspectorSelection(providerID: "sefaria", canonicalRef: "Genesis 3",
            preferredSegmentRef: "Genesis 3:3", scope: .segment, sourceContext: section)
        let actual = source()
        let identity = try TorahNoteSourceIdentity.capturing(selection: selection, resolvedSource: actual)
        #expect(identity == (try TorahNoteSourceIdentity(source: actual)))
        #expect(identity.originalSource.canonicalReference == "Genesis 3:3")
        #expect(throws: TorahProviderError.capabilityUnavailable("sefaria")) {
            try TorahNoteSourceIdentity.capturing(selection: selection, resolvedSource: nil)
        }
        for wrong in [section, source(reference: "Genesis 3:4", line: 4),
                      source(edition: "edition-b"), source(generation: "generation-b"),
                      source(profile: "other-profile"), source(book: "another-stable-book")] {
            #expect(throws: TorahProviderError.staleSource) {
                try TorahNoteSourceIdentity.capturing(selection: selection, resolvedSource: wrong)
            }
        }
        let exact = TorahInspectorSelection(source: actual)
        #expect(throws: TorahProviderError.staleSource) {
            try TorahNoteSourceIdentity.capturing(selection: exact,
                resolvedSource: source(section: "wrong-section"))
        }
        let legacy = TorahInspectorSelection(providerID: "sefaria", canonicalRef: "Genesis 3",
            preferredSegmentRef: "Genesis 3:3", scope: .segment)
        let unversioned = try TorahNoteSourceIdentity.capturing(selection: legacy, resolvedSource: actual)
        #expect(unversioned.isUnversioned)
        #expect(unversioned.originalSource.canonicalReference == "Genesis 3:3")
        let unspecifiedGeneration = TorahInspectorSelection(source: source(generation: nil))
        #expect(try TorahNoteSourceIdentity.capturing(selection: unspecifiedGeneration,
            resolvedSource: source(generation: "current-generation")) == identity)
    }

    @Test func exactAndLegacyNotesUseTheirOriginalBacklinksWithoutUpgradingLegacy() throws {
        let identity = try TorahNoteSourceIdentity(source: source())
        let other = try TorahNoteSourceIdentity(source: source(edition: "edition-b"))
        let exactOrigin = try origin(identity: identity)
        let exactSource = try sourceLink(identity: identity)
        let exactMatch = try #require(try identity.match(origin: exactOrigin, noteAssociations: [exactSource]))
        #expect(!exactMatch.isUnversioned)
        #expect(exactMatch.sourceAssociations == [exactSource])
        #expect(try other.match(origin: exactOrigin, noteAssociations: [exactSource]) == nil)
        #expect(try TorahNoteSourceIdentity.recorded(in: exactOrigin) == identity)

        let legacyOrigin = try origin(identity: nil)
        let legacyLink = try sourceLink(identity: nil)
        #expect(try identity.match(origin: legacyOrigin, noteAssociations: []) == nil)
        #expect(try identity.match(origin: legacyOrigin, noteAssociations: [exactSource]) == nil)
        let legacyMatch = try #require(try identity.match(origin: legacyOrigin, noteAssociations: [legacyLink, exactSource]))
        #expect(legacyMatch.isUnversioned)
        #expect(legacyMatch.sourceAssociations == [legacyLink])
        #expect(legacyMatch.origin == legacyOrigin)
        #expect(legacyMatch.origin.customMetadata?["userTag"] == "keep-my-tag")
        #expect(legacyMatch.origin.unknownFields["userExtension"] == .string("preserve"))
        #expect(try TorahNoteSourceIdentity.recorded(in: legacyMatch.origin) == nil)
        // An unversioned note may be displayed with an explicit unversioned
        // label from another edition; its persisted source is never rewritten.
        #expect(try other.match(origin: legacyOrigin, noteAssociations: [legacyLink])?.isUnversioned == true)
        var missingLink = legacyOrigin
        missingLink.customMetadata?.removeValue(forKey: TorahNoteSourceIdentity.legacySelectionIDKey)
        #expect(try identity.match(origin: missingLink, noteAssociations: [legacyLink]) == nil)
    }

    @Test(arguments: ["", "not-json", "{\"version\":2,\"kind\":\"exact\"}",
                      "{\"version\":1,\"kind\":\"exact\"}"])
    func malformedOrFutureExactMetadataCannotFallBackToLegacy(payload: String) throws {
        let identity = try TorahNoteSourceIdentity(source: source())
        var origin = try origin(identity: nil)
        let legacySource = try sourceLink(identity: nil)
        origin.customMetadata?[TorahNoteSourceIdentity.metadataKey] = payload
        #expect(throws: TorahAssociationRepositoryError.malformedCanonicalData) {
            try identity.match(origin: origin, noteAssociations: [legacySource])
        }
        let legacyOrigin = try self.origin(identity: nil)
        var malformedSource = legacySource
        malformedSource.customMetadata?[TorahNoteSourceIdentity.metadataKey] = payload
        #expect(throws: TorahAssociationRepositoryError.malformedCanonicalData) {
            try identity.match(origin: legacyOrigin, noteAssociations: [malformedSource])
        }
    }

    @Test func originalCreationRetryRefusesCoarseEditionCollisionsAndPreservesMetadata() throws {
        let exact = try TorahNoteSourceIdentity(source: source())
        let other = try TorahNoteSourceIdentity(source: source(edition: "edition-b"))
        let legacy = try TorahNoteSourceIdentity(unversionedProviderID: "sefaria", canonicalReference: "Genesis 3:3")
        let existing = try sourceLink(identity: exact)
        let old = try sourceLink(identity: nil)
        #expect(try exact.hasCompatibleSourceLink(in: [existing]))
        #expect(try legacy.hasCompatibleSourceLink(in: [old]))
        #expect(try !exact.hasCompatibleSourceLink(in: []))
        for incoming in [other, legacy] {
            #expect(throws: TorahAssociationRepositoryError.writeConflict("The note source identity changed")) {
                try incoming.hasCompatibleSourceLink(in: [existing])
            }
        }
        #expect(throws: TorahAssociationRepositoryError.writeConflict("The note source identity changed")) {
            try exact.hasCompatibleSourceLink(in: [old])
        }
        #expect(existing.labelHe == "user source label")
        #expect(existing.customMetadata?["userTag"] == "keep-my-tag")
        #expect(existing.unknownFields["userExtension"] == .string("preserve"))
    }

    @Test func admittedUnlinkCannotBroadenOrEraseChangedRecordsOnRetry() throws {
        let identity = try TorahNoteSourceIdentity(source: source())
        let origin = try origin(identity: nil)
        let captured = try sourceLink(identity: nil, id: "captured-original-link")
        let match = try #require(try identity.match(origin: origin, noteAssociations: [captured]))
        let later = try sourceLink(identity: nil, id: "later-link")
        #expect(try match.remainingSourceAssociations(in: [captured, later]) == [captured])
        #expect(try match.remainingSourceAssociations(in: [later]).isEmpty)
        try match.validateOrigin(origin)

        var changedSource = captured
        changedSource.customMetadata?["userTag"] = "changed"
        #expect(throws: TorahAssociationRepositoryError.writeConflict("The note source association changed")) {
            try match.remainingSourceAssociations(in: [changedSource, later])
        }
        var changedOrigin = origin
        changedOrigin.customMetadata?[TorahNoteSourceIdentity.metadataKey] = try identity.encodedMetadata()
        #expect(throws: TorahAssociationRepositoryError.writeConflict("The note origin association changed")) {
            try match.validateOrigin(changedOrigin)
        }
        #expect(throws: TorahAssociationRepositoryError.malformedCanonicalData) {
            try match.remainingSourceAssociations(in: [captured, captured])
        }
    }

    private func source(edition: String = "edition-a", generation: String? = "generation-a",
                        profile: String? = "profile", book: String = "Genesis",
                        reference: String = "Genesis 3:3", section: String? = "Genesis 3",
                        line: Int? = 3) -> TorahSourceReference {
        .init(providerID: "sefaria", stableBookID: book, editionID: edition, profileID: profile,
              generationID: generation, canonicalRef: reference, sectionRef: section,
              startLine: line, endLine: line)
    }

    private func origin(identity: TorahNoteSourceIdentity?) throws -> TorahAssociationItem {
        var metadata = [TorahNoteSourceIdentity.noteObjectIDKey: "actual-note-object",
                        "userTag": "keep-my-tag"]
        if let identity { metadata[TorahNoteSourceIdentity.metadataKey] = try identity.encodedMetadata() }
        else { metadata[TorahNoteSourceIdentity.legacySelectionIDKey] = "sefaria:segment:Genesis 3:Genesis 3:3" }
        return .init(id: "actual-origin-association", kind: .ref, role: .context, providerID: "sefaria",
            externalID: "actual-note-object", canonicalKey: "anytype-note:actual-note-object",
            labelHe: "user note label", customMetadata: metadata,
            unknownFields: ["userExtension": .string("preserve")])
    }

    private func sourceLink(identity: TorahNoteSourceIdentity?, id: String = "actual-source-association") throws -> TorahAssociationItem {
        var item = T5SourceIdentity(providerID: "sefaria", canonicalReference: "Genesis 3:3").item
        item.id = id
        item.labelHe = "user source label"
        item.customMetadata = ["userTag": "keep-my-tag"]
        item.unknownFields = ["userExtension": .string("preserve")]
        if let identity { item.customMetadata?[TorahNoteSourceIdentity.metadataKey] = try identity.encodedMetadata() }
        return item
    }
}
