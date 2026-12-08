import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

final class PinkhaDocumentReferenceComparisonSelectionTests: XCTestCase {
    private typealias Comparison = PinkhaDocumentReferenceComparison
    private let epoch = UUID(uuidString: "787293DC-CDE0-47B0-ACF4-936FE2345F0D")!
    private let time = Date(timeIntervalSinceReferenceDate: 123)
    private let english = Locale(identifier: "en_US")
    private let hebrew = Locale(identifier: "he_IL")

    private func scope(epoch: UUID? = nil) throws -> Comparison.Scope {
        try .init(spaceID: "space", objectID: "object", snapshotID: epoch ?? self.epoch)
    }

    private func record(_ id: String = "same", block: String? = nil,
                        kind: TorahAssociationKind = .ref,
                        labelHe: String = "בְּרֵאשִׁית א׳:א׳",
                        labelEn: String = "Genesis 1:1",
                        canonical: String = "Genesis 1:1") -> TorahStoredAssociationRecord {
        let target: TorahAssociationTarget = if let block {
            .block(objectId: "object", blockId: block)
        } else { .object(objectId: "object") }
        return .init(location: .init(spaceId: "space", target: target),
            item: .init(id: id, kind: kind, role: .context, providerID: "sefaria",
                externalID: canonical, canonicalKey: canonical,
                labelHe: labelHe, labelEn: labelEn, rawInput: "original input",
                providerPayload: #"{"versionTitle":"unbound display title"}"#,
                createdAt: Date(timeIntervalSinceReferenceDate: 0),
                updatedAt: Date(timeIntervalSinceReferenceDate: 41),
                customMetadata: [:], unknownFields: ["opaque": .string("é")]),
            unknownFields: ["location-proof": .string("א")])
    }

    private func input(_ records: [TorahStoredAssociationRecord],
                       scope: Comparison.Scope? = nil) throws -> Comparison.Input {
        try .init(scope: scope ?? self.scope(), records: records)
    }

    private func loaded(_ records: [TorahStoredAssociationRecord]) throws -> Comparison.Presentation {
        var state = Comparison.Presentation()
        let request = try state.beginRead(scope: scope())
        XCTAssertTrue(try state.completeRead(input(records), for: request,
                                             currentScope: scope(), reviewedAt: time))
        return state
    }

    private func selected(_ records: [TorahStoredAssociationRecord],
                          first: Int = 0, second: Int = 1) throws -> Comparison.Presentation {
        var state = try loaded(records)
        let review = try XCTUnwrap(state.review)
        try state.choose(.first, rowID: first, reviewID: review.id, currentScope: scope())
        try state.choose(.second, rowID: second, reviewID: review.id, currentScope: scope())
        return state
    }

    private func withEdition(_ value: TorahStoredAssociationRecord,
                             edition: String) throws -> TorahStoredAssociationRecord {
        let source = TorahSourceReference(providerID: "otzaria", stableBookID: "original-book",
            editionID: edition, profileID: "profile", generationID: "installation",
            canonicalRef: "original-book:20-22", sectionRef: "section", startLine: 20, endLine: 22)
        let identity = try TorahNoteSourceIdentity(source: source)
        var value = value
        value.item.providerID = source.providerID
        value.item.externalID = source.canonicalRef
        value.item.canonicalKey = source.canonicalRef
        value.item.customMetadata?[TorahNoteSourceIdentity.metadataKey] = try identity.encodedMetadata()
        return value
    }

    func testEmptyAndWhitespaceFiltersPreserveOriginalOrdinalsFullInputAndCarriers() throws {
        let records = [record(), record("topic", kind: .topic), record(block: "block"), record()]
        let state = try loaded(records)
        let review = try XCTUnwrap(state.review)
        for query in ["", "  \t\n "] {
            let rows = review.filteredRows(query: query, locale: english)
            XCTAssertEqual(rows.map(\.id), [0, 2, 3])
            XCTAssertEqual(rows.map(\.record), [records[0], records[2], records[3]])
            XCTAssertEqual(rows.map { $0.source?.id }, review.rows.map { $0.source?.id })
            XCTAssertTrue(review.input.matches(try input(records)))
        }
        XCTAssertEqual(review.otherKindCount, 1)
        XCTAssertEqual(review.input.records.count, 4)
        XCTAssertEqual(Set(review.rows.compactMap { $0.source?.id }).count, 3)
        XCTAssertTrue(review.rows.allSatisfy { $0.source?.excerpt == nil })
    }

    func testAllQueryTermsMatchAcrossDisplayedFieldsWithoutChangingOrder() throws {
        let records = [
            record("same", block: "Alpha", labelEn: "Displayed title"),
            record("same", block: "Beta", labelEn: "Displayed title"),
            record("same", block: "Alpha", labelEn: "Different title")
        ]
        let review = try Comparison.Review(input: input(records), reviewedAt: time)
        XCTAssertEqual(review.filteredRows(query: "DISPLAYED \n seFaria\talpha", locale: english).map(\.id), [0])
        XCTAssertEqual(review.filteredRows(query: "displayed Genesis", locale: english).map(\.id), [0, 1])
        XCTAssertEqual(review.filteredRows(query: "alpha", location: .block, locale: english).map(\.id), [0, 2])
        XCTAssertTrue(review.filteredRows(query: "displayed missing", locale: english).isEmpty)
        XCTAssertTrue(review.filteredRows(query: "unbound", locale: english).isEmpty,
                      "Unshown provider payload is not a search field")
        XCTAssertEqual(review.rows.map(\.record), records)
    }

    func testLocaleUsesOriginalFormatterAndUnicodeFoldingOnlyForMatching() throws {
        let first = record(labelHe: "בְּרֵאשִׁית", labelEn: "Café", canonical: "Canonical 1")
        var custom = record("custom", labelHe: "תווית מקורית", labelEn: "Original label",
                            canonical: "Canonical 2")
        custom.item.customMetadata?[TorahAssociationDisplayFormatter.customLabelKey] = "סיכום אישי"
        let review = try Comparison.Review(input: input([first, custom]), reviewedAt: time)
        XCTAssertEqual(review.filteredRows(query: "CAFE", locale: english).map(\.id), [0])
        XCTAssertTrue(review.filteredRows(query: "CAFE", locale: hebrew).isEmpty)
        XCTAssertEqual(review.filteredRows(query: "בראשית", locale: hebrew).map(\.id), [0])
        XCTAssertTrue(review.filteredRows(query: "בראשית", locale: english).isEmpty)
        XCTAssertEqual(review.filteredRows(query: "סיכום", locale: english).map(\.id), [1])
        XCTAssertEqual(review.filteredRows(query: "סיכום", locale: hebrew).map(\.id), [1])
        XCTAssertEqual(Data(review.rows[0].record.item.labelHe.utf8), Data(first.item.labelHe.utf8))
        XCTAssertEqual(Data(try XCTUnwrap(review.rows[0].record.item.labelEn).utf8), Data("Café".utf8))
        XCTAssertTrue(review.input.matches(try input([first, custom])))
    }

    func testEveryLocationFacetRetainsMalformedOccurrencesAndOriginalOrdinalGaps() throws {
        var semantic = record("semantic")
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "object", id: epoch)
        semantic.item = try TorahSemanticAnchorAssociation(anchor: anchor).attaching(
            to: semantic.item, location: semantic.location)
        var malformed = record("malformed")
        malformed.item.customMetadata?[TorahSemanticAnchorAssociation.metadataKey] = #"{"version":999}"#
        let records = [record(), record("topic", kind: .topic), record(block: "b"), semantic, malformed]
        let review = try Comparison.Review(input: input(records), reviewedAt: time)
        XCTAssertEqual(review.filteredRows(locale: english).map(\.id), [0, 2, 3, 4])
        XCTAssertEqual(review.filteredRows(location: .document, locale: english).map(\.id), [0])
        XCTAssertEqual(review.filteredRows(location: .block, locale: english).map(\.id), [2])
        XCTAssertEqual(review.filteredRows(location: .semantic, locale: english).map(\.id), [3])
        XCTAssertEqual(review.filteredRows(location: .invalidSemantic, locale: english).map(\.id), [4])
        XCTAssertNil(review.filteredRows(location: .invalidSemantic, locale: english).first?.source)
        XCTAssertEqual(review.input.records, records)
    }

    func testDuplicateReferencesAndUnicodeEditionAliasesKeepSeparateOccurrenceIdentity() throws {
        let a = try withEdition(record(), edition: "edition é")
        let b = try withEdition(record(), edition: "edition e\u{301}")
        let records = [a, b, a]
        var state = try selected(records, first: 2, second: 1)
        let review = try XCTUnwrap(state.review)
        let filtered = review.filteredRows(query: "EDITION e", locale: english)
        XCTAssertEqual(filtered.map(\.id), [0, 1, 2])
        XCTAssertEqual(filtered.map(\.record), records)
        XCTAssertEqual(filtered.map { $0.source?.id }, review.rows.map { $0.source?.id })
        let contexts = try filtered.map { try XCTUnwrap($0.source?.sourceContext) }
        XCTAssertNotEqual(Data(contexts[0].editionID.utf8), Data(contexts[1].editionID.utf8))
        XCTAssertEqual(Data(contexts[0].editionID.utf8), Data(contexts[2].editionID.utf8))
        let request = try state.beginCompare(reviewID: review.id, currentScope: scope())
        XCTAssertTrue(try state.completeCompare(request, current: input(records), currentScope: scope()))
        let pair = try XCTUnwrap(state.pair)
        XCTAssertEqual(pair.first.id, 2); XCTAssertEqual(pair.second.id, 1)
        XCTAssertEqual(pair.sources.map(\.association), [a.item, b.item])
    }

    func testHiddenFirstAndSecondChoicesRemainBoundToTheCompleteOriginalReview() throws {
        let records = [record("first", block: "first", labelEn: "First"),
                       record("second", block: "second", labelEn: "Second"),
                       record("third", labelEn: "Third")]
        var state = try selected(records)
        let review = try XCTUnwrap(state.review)
        let visible = review.filteredRows(query: "third", location: .document, locale: english)
        XCTAssertEqual(visible.map(\.id), [2])
        XCTAssertEqual(state.firstID, 0); XCTAssertEqual(state.secondID, 1)
        XCTAssertEqual(state.review?.id, review.id)
        XCTAssertEqual(review.rows.first { $0.id == state.firstID }?.record, records[0])
        XCTAssertEqual(review.rows.first { $0.id == state.secondID }?.record, records[1])
        let request = try state.beginCompare(reviewID: review.id, currentScope: scope())
        XCTAssertTrue(try state.completeCompare(request, current: input(records), currentScope: scope()))
        let pair = try XCTUnwrap(state.pair)
        XCTAssertEqual(pair.first.record, records[0]); XCTAssertEqual(pair.second.record, records[1])
        XCTAssertEqual(pair.input.records, records)
        XCTAssertTrue(pair.input.matches(try input(records)))
    }

    func testSearchDoesNotHideMalformedRowsOrMakeThemSelectable() throws {
        let good = record("good", labelEn: "Broken group")
        var source = record("source", labelEn: "Broken source")
        source.item.customMetadata?[TorahNoteSourceIdentity.metadataKey] = #"{"version":999}"#
        var anchor = record("anchor", labelEn: "Broken anchor")
        anchor.item.customMetadata?[TorahSemanticAnchorAssociation.metadataKey] = #"{"version":999}"#
        var reference = record("reference", labelEn: "Broken reference")
        reference.item.externalID = ""
        var state = try loaded([good, source, anchor, reference])
        let review = try XCTUnwrap(state.review)
        XCTAssertEqual(review.filteredRows(query: "broken", locale: english).map(\.id), [0, 1, 2, 3])
        for id in 1...3 {
            XCTAssertNil(review.rows[id].source)
            XCTAssertThrowsError(try state.choose(.first, rowID: id, reviewID: review.id, currentScope: scope()))
        }
        try state.choose(.first, rowID: 0, reviewID: review.id, currentScope: scope())
        XCTAssertEqual(state.firstID, 0)
        XCTAssertEqual(review.input.records.count, 4)
    }

    func testHiddenUnrelatedPayloadAndUnknownWitnessChangesStillRejectCompare() throws {
        let records = [record("first", labelEn: "First"), record("second", labelEn: "Second"),
                       record("hidden", kind: .topic, labelEn: "Hidden")]
        var variants: [[TorahStoredAssociationRecord]] = []
        func changing(_ edit: (inout TorahStoredAssociationRecord) -> Void) {
            var values = records; edit(&values[2]); variants.append(values)
        }
        changing { $0.item.providerPayload = #"{"changed":true}"# }
        changing { $0.unknownFields["item"] = .string("shadow") }
        changing { $0.item.unknownFields["id"] = .string("shadow") }
        changing { $0.item.createdAt = Date(timeIntervalSinceReferenceDate: -0.0) }
        changing { $0.item.unknownFields["opaque"] = .string("e\u{301}") }
        variants.append(Array(records.prefix(2)))
        variants.append([records[2], records[0], records[1]])
        for current in variants {
            var state = try selected(records)
            let review = try XCTUnwrap(state.review)
            XCTAssertEqual(review.filteredRows(query: "first", locale: english).map(\.id), [0])
            XCTAssertFalse(review.input.matches(try input(current)))
            let request = try state.beginCompare(reviewID: review.id, currentScope: scope())
            XCTAssertThrowsError(try state.completeCompare(request, current: input(current), currentScope: scope()))
            XCTAssertNil(state.pair)
        }
    }

    func testRetainedFilteredRowsCannotBypassReplacementScopeOrCancellation() throws {
        let records = [record(), record("second")]
        for retirement in 0..<3 {
            var state = try selected(records)
            let review = try XCTUnwrap(state.review)
            let retained = try XCTUnwrap(review.filteredRows(query: "Genesis", locale: english).first)
            switch retirement {
            case 0: state.invalidate(currentScope: try scope(epoch: UUID()))
            case 1:
                let next = try state.beginRead(scope: scope())
                XCTAssertTrue(try state.completeRead(input(records), for: next, currentScope: scope()))
                XCTAssertNotEqual(state.review?.id, review.id)
            default: state.cancel()
            }
            XCTAssertThrowsError(try state.choose(.first, rowID: retained.id, reviewID: review.id,
                                                 currentScope: scope()))
            XCTAssertThrowsError(try state.beginCompare(reviewID: review.id, currentScope: scope()))
            XCTAssertNil(state.pair)
        }
    }

    func test4096OccurrencesKeepOriginalOrderAndFullValidationAfterNarrowFiltering() throws {
        let records = (0..<4096).map { index -> TorahStoredAssociationRecord in
            var value = record("same", block: index.isMultiple(of: 2) ? "even" : nil,
                labelEn: index.isMultiple(of: 17) ? "needle \(index)" : "other \(index)")
            value.unknownFields["ordinal"] = .number(Double(index))
            return value
        }
        var state = try selected(records, first: 4095, second: 2048)
        let review = try XCTUnwrap(state.review)
        let rows = review.filteredRows(query: "needle", location: .block, locale: english)
        let expected = (0..<4096).filter { $0.isMultiple(of: 2) && $0.isMultiple(of: 17) }
        XCTAssertEqual(rows.map(\.id), expected)
        XCTAssertEqual(rows.map(\.record), expected.map { records[$0] })
        XCTAssertEqual(review.rows.count, 4096)
        XCTAssertEqual(review.rows.map(\.id), Array(0..<4096))
        XCTAssertEqual(state.firstID, 4095); XCTAssertEqual(state.secondID, 2048)
        let request = try state.beginCompare(reviewID: review.id, currentScope: scope())
        XCTAssertTrue(try state.completeCompare(request, current: input(records), currentScope: scope()))
        let pair = try XCTUnwrap(state.pair)
        XCTAssertEqual(pair.first.record, records[4095]); XCTAssertEqual(pair.second.record, records[2048])
        XCTAssertEqual(pair.input.records.count, 4096)
        XCTAssertTrue(pair.input.matches(try input(records)))
    }
}
