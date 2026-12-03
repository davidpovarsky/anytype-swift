import Foundation
import Testing
import TorahInspectorCore
@testable import PinkhaKit

@Suite("Persisted Torah source identity in native Properties reopening")
struct TorahAssociationInspectorSelectionTests {
    private func exactItem(role: TorahAssociationRole = .context) throws -> TorahAssociationItem {
        let source = TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis",
            editionID: "edition-a", profileID: "reader-a", generationID: "previous-installation",
            canonicalRef: "Genesis 1:1", sectionRef: "Genesis 1", startLine: 7, endLine: 9)
        let identity = try TorahNoteSourceIdentity(source: source)
        var item = identity.originalSource.item
        item.id = "original-source"
        item.role = role
        item.labelHe = "בראשית א׳:א׳"
        item.labelEn = "Genesis 1:1"
        item.customMetadata = [TorahNoteSourceIdentity.metadataKey: try identity.encodedMetadata(),
                               "unknown-owner-field": "preserved"]
        item.unknownFields = ["future": .object(["value": .string("untouched")])]
        return item
    }

    @Test func nativePayloadRoundTripKeepsBookEditionProfileAndExactRange() throws {
        let original = try exactItem()
        let bytes = try JSONEncoder().encode(original)
        let reopened = try JSONDecoder().decode(TorahAssociationItem.self, from: bytes)
        let selection = try TorahAssociationInspectorSelection.resolve(reopened)
        let source = try #require(selection.expectedSource)
        #expect(selection.requiresExactSource)
        #expect(selection.canonicalRef == "Genesis 1:1")
        #expect(selection.relationshipRef == "Genesis 1:1")
        #expect(source.providerID == "sefaria")
        #expect(source.stableBookID == "Genesis")
        #expect(source.editionID == "edition-a")
        #expect(source.profileID == "reader-a")
        #expect(source.startLine == 7 && source.endLine == 9)
        #expect(source.generationID == nil)
        #expect(reopened == original)
        #expect(try TorahNoteSourceIdentity(source: source) == TorahNoteSourceIdentity.recorded(in: reopened))
    }

    @Test func sourceQuoteReopensTheRecordedEditionWithoutChangingItsPayload() throws {
        let quote = try exactItem(role: .sourceQuote)
        let before = try JSONEncoder().encode(quote)
        let selection = try TorahAssociationInspectorSelection.resolve(quote)
        #expect(selection.expectedSource?.editionID == "edition-a")
        #expect(selection.preferredSegmentRef == "Genesis 1:1")
        #expect(try JSONDecoder().decode(TorahAssociationItem.self, from: before) == quote)
    }

    @Test func changedProviderOrCanonicalAddressCannotReusePersistedSourceIdentity() throws {
        for changesProvider in [false, true] {
            var item = try exactItem()
            if changesProvider { item.providerID = "another-provider" }
            else { item.canonicalKey = "Genesis 1:2"; item.externalID = "Genesis 1:2" }
            #expect(throws: TorahAssociationRepositoryError.malformedCanonicalData) {
                try TorahAssociationInspectorSelection.resolve(item)
            }
        }
    }

    @Test func malformedOrFutureMetadataNeverBecomesLegacySelection() throws {
        for value in ["", "not-json", "{\"version\":2,\"kind\":\"exact\"}"] {
            var item = try exactItem()
            item.customMetadata?[TorahNoteSourceIdentity.metadataKey] = value
            #expect(throws: TorahAssociationRepositoryError.malformedCanonicalData) {
                try TorahAssociationInspectorSelection.resolve(item)
            }
        }
    }

    @Test func legacySegmentPreservesOriginalSectionAndBilingualLabels() throws {
        var item = T5SourceIdentity(providerID: "sefaria", canonicalReference: "Genesis 1:1").item
        item.labelHe = "בראשית א׳:א׳"; item.labelEn = "Genesis 1:1"
        item.customMetadata = ["sectionRef": "  Genesis 1  "]
        let selected = try TorahAssociationInspectorSelection.resolve(item)
        let legacy = TorahInspectorSelection(providerID: "sefaria", canonicalRef: "Genesis 1",
            preferredSegmentRef: "Genesis 1:1", scope: .segment,
            displayMetadata: .init(english: item.labelEn, hebrew: item.labelHe))
        #expect(selected == legacy)
        #expect(selected.displayMetadata == legacy.displayMetadata)
        #expect(!selected.requiresExactSource)
    }

    @Test func explicitUnversionedMetadataDoesNotInventEditionOrGeneration() throws {
        let identity = try TorahNoteSourceIdentity(unversionedProviderID: "otzaria",
                                                    canonicalReference: "Original section")
        var item = identity.originalSource.item
        item.customMetadata = [TorahNoteSourceIdentity.metadataKey: try identity.encodedMetadata()]
        let selected = try TorahAssociationInspectorSelection.resolve(item)
        #expect(selected.scope == .section)
        #expect(selected.preferredSegmentRef == nil)
        #expect(selected.expectedSource == nil && selected.sourceContext == nil)
        #expect(selected.canonicalRef == "Original section")
    }

    @Test func nonSourceAssociationsCannotBeOpenedAsCanonicalSources() throws {
        var note = try exactItem(); note.canonicalKey = "anytype-note:another-object"
        var topic = try exactItem(); topic.kind = .topic
        var word = try exactItem(); word.kind = .word
        for item in [note, topic, word] {
            #expect(throws: TorahAssociationRepositoryError.malformedCanonicalData) {
                try TorahAssociationInspectorSelection.resolve(item)
            }
        }
    }
}
