import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaResearchCitationReviewTests: XCTestCase {
    private typealias Citation = PinkhaResearchCitationReview
    private let epoch = UUID(uuidString: "65684EBE-9837-4F69-A60C-EFB70EE1C077")!
    private let he = Locale(identifier: "he_IL")
    private let en = Locale(identifier: "en_US")

    private func scope(_ space: String = "space", object: String = "object",
                       epoch: UUID? = nil) throws -> Citation.Scope {
        try .init(spaceID: space, objectID: object, snapshotID: epoch ?? self.epoch)
    }

    private func record(_ id: String = "association", block: String? = nil,
                        kind: TorahAssociationKind = .ref) -> TorahStoredAssociationRecord {
        let target: TorahAssociationTarget = if let block {
            .block(objectId: "object", blockId: block)
        } else { .object(objectId: "object") }
        return .init(location: .init(spaceId: "space", target: target),
            item: .init(id: id, kind: kind, role: .context, providerID: "sefaria",
                externalID: "Genesis 1:1", canonicalKey: "Genesis 1:1",
                labelHe: "בראשית א׳:א׳", labelEn: "Genesis 1:1",
                rawInput: "בראשית א א", providerPayload: #"{"versionTitle":"original edition"}"#,
                createdAt: Date(timeIntervalSinceReferenceDate: 0),
                updatedAt: Date(timeIntervalSinceReferenceDate: 41),
                customMetadata: ["edition": "מהדורה א׳"]))
    }

    private func input(_ records: [TorahStoredAssociationRecord],
                       scope: Citation.Scope? = nil) throws -> Citation.Input {
        try .init(scope: scope ?? self.scope(), records: records)
    }

    private func loaded(_ records: [TorahStoredAssociationRecord],
                        style: TorahReferenceFormatStyle = .localized) throws -> Citation.Presentation {
        var state = Citation.Presentation()
        let request = state.beginRead(scope: try scope(), locale: he, style: style)
        XCTAssertTrue(try state.completeRead(records, for: request, currentScope: scope()))
        return state
    }

    func testExactScopeAndForeignRecordsAreRefusedBeforePublication() throws {
        XCTAssertThrowsError(try scope(""))
        XCTAssertThrowsError(try scope("space\0"))
        XCTAssertThrowsError(try scope(object: ""))
        let composed = try scope("spacé")
        let decomposed = try scope("space\u{301}")
        XCTAssertEqual(composed.spaceID, decomposed.spaceID, "Swift equality is not our identity contract")
        XCTAssertNotEqual(composed, decomposed)
        XCTAssertEqual(Set([composed, decomposed]).count, 2)
        var foreign = record()
        foreign.spaceId = "spacé"
        XCTAssertNoThrow(try input([foreign], scope: composed))
        XCTAssertThrowsError(try input([foreign], scope: decomposed))
        foreign = record(); foreign.objectId = "other"
        XCTAssertThrowsError(try input([foreign]))
        foreign = record(); foreign.spaceId = "other"
        XCTAssertThrowsError(try input([record(), foreign]))
    }

    func testOriginalFormatterAllStylesLocaleAndCustomLabelAreReused() throws {
        var first = record()
        first.item.customMetadata?[TorahAssociationDisplayFormatter.customLabelKey] = "  כותרת אישית  "
        var second = record("qualified")
        second.item.customMetadata?["qualifiedLabelHe"] = "ספר בראשית, פרק א׳ פסוק א׳"
        second.item.customMetadata?["qualifiedLabelEn"] = "Genesis, chapter 1, verse 1"
        var fallback = record("fallback")
        fallback.item.labelHe = ""; fallback.item.labelEn = nil
        fallback.item.canonicalKey = ""; fallback.item.externalID = "original-external"
        let value = try input([first, second, fallback])
        for locale in [he, en] {
            for style in TorahReferenceFormatStyle.allCases {
                let review = try Citation.Review(input: value, locale: locale, style: style)
                XCTAssertEqual(review.rows.map(\.label), value.records.map {
                    TorahAssociationDisplayFormatter.label(for: $0.item, locale: locale, style: style)
                })
                XCTAssertEqual(review.input.records, value.records)
            }
        }
        XCTAssertEqual(try Citation.Review(input: value, locale: he, style: .localized).rows[0].label, "כותרת אישית")
        XCTAssertEqual(try Citation.Review(input: value, locale: he, style: .canonical).rows[0].label, "Genesis 1:1")
        XCTAssertEqual(try Citation.Review(input: value, locale: he, style: .qualified).rows[1].label,
                       "ספר בראשית, פרק א׳ פסוק א׳")
        XCTAssertEqual(try Citation.Review(input: value, locale: en, style: .qualified).rows[1].label,
                       "Genesis, chapter 1, verse 1")
    }

    func testRepeatedReferencesKeepOriginalOrderLocationEditionAndInvalidAnchorProvenance() throws {
        let document = record("same")
        let block = record("same", block: "block")
        var semantic = record("same")
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "object", id: epoch)
        semantic.item = try TorahSemanticAnchorAssociation(anchor: anchor).attaching(to: semantic.item,
                                                                                     location: semantic.location)
        var malformed = record("same")
        malformed.item.customMetadata?[TorahSemanticAnchorAssociation.metadataKey] = #"{"version":999}"#
        var edition = document
        edition.item.providerPayload = #"{"versionTitle":"second edition"}"#
        let records = [document, record("topic", kind: .topic), block, semantic, malformed, edition, document]
        let review = try Citation.Review(input: input(records), locale: he, style: .localized)
        XCTAssertEqual(review.rows.map(\.id), [0, 2, 3, 4, 5, 6])
        XCTAssertEqual(review.rows.map(\.location), [.document, .block, .semantic, .invalidSemantic, .document, .document])
        XCTAssertEqual(review.rows.map(\.record), [document, block, semantic, malformed, edition, document])
        XCTAssertEqual(review.otherKindCount, 1)
        XCTAssertEqual(review.rows[4].record.item.providerPayload, edition.item.providerPayload)
        XCTAssertEqual(review.rows[2].record.item.customMetadata, semantic.item.customMetadata)
    }

    func testCopyOneAndDisplayedListPreserveExactHebrewRTLAndUnicodeBytes() throws {
        var first = record("one")
        first.item.canonicalKey = "\u{200F}בְּרֵאשִׁית א׳ e\u{301}\n(א)"
        var second = record("two")
        second.item.canonicalKey = "\u{200E}Genesis 1:1 é"
        var state = try loaded([first, second, first], style: .canonical)
        let review = try XCTUnwrap(state.review)
        let all = try state.beginCopy(.all, reviewID: review.id, currentScope: scope(), locale: he, style: .canonical)
        XCTAssertNil(state.copiedCount)
        let text = try state.copyText(for: all, current: input([first, second, first]), locale: he, style: .canonical)
        XCTAssertEqual(Data(text.utf8), Data([first.item.canonicalKey, second.item.canonicalKey,
                                           first.item.canonicalKey].joined(separator: "\n").utf8))
        XCTAssertTrue(state.completeCopy(all))
        XCTAssertEqual(state.copiedCount, 3)
        XCTAssertFalse(state.completeCopy(all))
        let one = try state.beginCopy(.row(1), reviewID: review.id, currentScope: scope(), locale: he, style: .canonical)
        XCTAssertEqual(Data(try state.copyText(for: one, current: input([first, second, first]),
            locale: he, style: .canonical).utf8), Data(second.item.canonicalKey.utf8))
        XCTAssertTrue(state.completeCopy(one))
        XCTAssertEqual(state.copiedCount, 1)
    }

    func testEveryPublicRecordFieldAndOrderAreRecheckedBeforeCopy() throws {
        let original = record()
        var variants: [TorahStoredAssociationRecord] = []
        func changed(_ mutate: (inout TorahStoredAssociationRecord) -> Void) {
            var value = original; mutate(&value); variants.append(value)
        }
        changed { $0.blockId = "later-block" }
        changed { $0.item.id = "later-id" }
        changed { $0.item.kind = .word }
        changed { $0.item.role = .sourceQuote }
        changed { $0.item.providerID = "other-provider" }
        changed { $0.item.externalID = "Genesis 1:2" }
        changed { $0.item.canonicalKey = "Genesis 1:2" }
        changed { $0.item.labelHe = "נוסח שונה" }
        changed { $0.item.labelEn = nil }
        changed { $0.item.rawInput = nil }
        changed { $0.item.providerPayload = #"{"versionTitle":"new"}"# }
        changed { $0.item.customMetadata?["edition"] = "מהדורה ב׳" }
        changed { $0.item.customMetadata?[TorahAssociationDisplayFormatter.customLabelKey] = "new label" }
        changed { $0.item.createdAt = Date(timeIntervalSinceReferenceDate: -0.0) }
        changed { $0.item.updatedAt = Date(timeIntervalSinceReferenceDate: 42) }
        changed { $0.unknownFields = ["spaceId": .string("shadow"), "future": .array([.bool(true)])] }
        changed { $0.item.unknownFields = ["labelHe": .string("shadow"), "future": .number(17)] }
        var state = try loaded([original, record("second")])
        let review = try XCTUnwrap(state.review)
        let request = try state.beginCopy(.row(0), reviewID: review.id,
            currentScope: scope(), locale: he, style: .localized)
        for value in variants {
            XCTAssertThrowsError(try state.copyText(for: request, current: input([value, record("second")]),
                locale: he, style: .localized))
        }
        for values in [[original], [record("second"), original], [original, record("second"), original]] {
            XCTAssertThrowsError(try state.copyText(for: request, current: input(values), locale: he, style: .localized))
        }
        XCTAssertNoThrow(try state.copyText(for: request, current: input([original, record("second")]),
                                            locale: he, style: .localized))
    }

    func testCanonicalEquivalentPayloadAndChangedScopeLocaleOrStyleCannotAuthorizeCopy() throws {
        var original = record("é", block: "é")
        original.item.labelEn = "é"
        original.item.customMetadata?["edition"] = "é"
        var state = try loaded([original])
        let review = try XCTUnwrap(state.review)
        let request = try state.beginCopy(.all, reviewID: review.id, currentScope: scope(), locale: he, style: .localized)
        var aliases: [TorahStoredAssociationRecord] = []
        var value = original; value.item.id = "e\u{301}"; aliases.append(value)
        value = original; value.blockId = "e\u{301}"; aliases.append(value)
        value = original; value.item.labelEn = "e\u{301}"; aliases.append(value)
        value = original; value.item.customMetadata?["edition"] = "e\u{301}"; aliases.append(value)
        for alias in aliases {
            XCTAssertEqual(alias, original, "Original synthesized equality alone is insufficient")
            XCTAssertFalse(try input([alias]).matches(input([original])))
            XCTAssertThrowsError(try state.copyText(for: request, current: input([alias]), locale: he, style: .localized))
        }
        XCTAssertThrowsError(try state.copyText(for: request,
            current: input([original], scope: scope(epoch: UUID())), locale: he, style: .localized))
        XCTAssertThrowsError(try state.copyText(for: request, current: input([original]), locale: en, style: .localized))
        XCTAssertThrowsError(try state.copyText(for: request, current: input([original]), locale: he, style: .canonical))
    }

    func testLoadReplacementCancellationFailureAndLateCompletionCannotReviveAReview() throws {
        var state = Citation.Presentation()
        let first = state.beginRead(scope: try scope(), locale: he, style: .localized)
        let second = state.beginRead(scope: try scope(), locale: he, style: .qualified)
        XCTAssertFalse(try state.completeRead([record()], for: first, currentScope: scope()))
        XCTAssertFalse(state.failRead(URLError(.timedOut), for: first))
        XCTAssertTrue(try state.completeRead([record()], for: second, currentScope: scope()))
        let accepted = try XCTUnwrap(state.review)
        XCTAssertEqual(accepted.style, .qualified)
        state.discard()
        XCTAssertNil(state.review)
        XCTAssertFalse(try state.completeRead([record()], for: second, currentScope: scope()))
        let third = state.beginRead(scope: try scope(), locale: he, style: .localized)
        XCTAssertThrowsError(try state.completeRead([record()], for: third, currentScope: scope(epoch: UUID())))
        XCTAssertTrue(state.failRead(Citation.Failure.changed, for: third))
        XCTAssertNil(state.review)
        XCTAssertFalse(state.isLoading)
        XCTAssertFalse(try state.completeRead([record()], for: third, currentScope: scope()))
        let failed = state.beginRead(scope: try scope(), locale: he, style: .localized)
        XCTAssertTrue(state.failRead(URLError(.notConnectedToInternet), for: failed))
        XCTAssertNotNil(state.error)
        XCTAssertNil(state.review)
    }

    func testCopyFailureRetirementAndReformatInvalidateCapturedActionsAndFeedback() throws {
        var state = try loaded([record()])
        let original = try XCTUnwrap(state.review)
        let request = try state.beginCopy(.all, reviewID: original.id, currentScope: scope(), locale: he, style: .localized)
        XCTAssertThrowsError(try state.beginCopy(.all, reviewID: original.id,
            currentScope: scope(), locale: he, style: .localized))
        XCTAssertThrowsError(try state.reformat(style: .canonical, locale: he, currentScope: scope()))
        XCTAssertTrue(state.failCopy(URLError(.networkConnectionLost), for: request))
        XCTAssertNil(state.review); XCTAssertNil(state.copiedCount)
        XCTAssertFalse(state.completeCopy(request))
        XCTAssertThrowsError(try state.copyText(for: request, current: input([record()]), locale: he, style: .localized))
        state = try loaded([record()])
        let before = try XCTUnwrap(state.review)
        try state.reformat(style: .canonical, locale: he, currentScope: scope())
        let reformatted = try XCTUnwrap(state.review)
        XCTAssertNotEqual(before.id, reformatted.id)
        XCTAssertThrowsError(try state.beginCopy(.all, reviewID: before.id,
            currentScope: scope(), locale: he, style: .canonical))
        let current = try state.beginCopy(.all, reviewID: reformatted.id, currentScope: scope(), locale: he, style: .canonical)
        state.discard()
        XCTAssertThrowsError(try state.copyText(for: current, current: input([record()]), locale: he, style: .canonical))
        XCTAssertFalse(state.completeCopy(current))
        XCTAssertNil(state.copiedCount)
    }

    func testEmptyReadBlankLabelsAndUnknownRowsDoNotPretendCopySuccess() throws {
        var empty = try loaded([record("topic", kind: .topic)])
        let emptyReview = try XCTUnwrap(empty.review)
        XCTAssertEqual(emptyReview.rows.count, 0)
        XCTAssertEqual(emptyReview.otherKindCount, 1)
        XCTAssertThrowsError(try empty.beginCopy(.all, reviewID: emptyReview.id,
            currentScope: scope(), locale: he, style: .localized))
        var blank = record()
        blank.item.canonicalKey = ""; blank.item.externalID = ""
        var state = try loaded([record("valid"), blank], style: .canonical)
        let review = try XCTUnwrap(state.review)
        XCTAssertThrowsError(try state.beginCopy(.all, reviewID: review.id,
            currentScope: scope(), locale: he, style: .canonical))
        XCTAssertThrowsError(try state.beginCopy(.row(9), reviewID: review.id,
            currentScope: scope(), locale: he, style: .canonical))
        XCTAssertNil(state.copiedCount); XCTAssertFalse(state.isCopying)
        let valid = try state.beginCopy(.row(0), reviewID: review.id, currentScope: scope(), locale: he, style: .canonical)
        XCTAssertEqual(try state.copyText(for: valid, current: input([record("valid"), blank]),
                                         locale: he, style: .canonical), "Genesis 1:1")
    }

    func testLargeOrderedReviewKeepsEveryOriginalOccurrenceWithoutDeduplication() throws {
        let records = (0..<4096).map { index -> TorahStoredAssociationRecord in
            var value = record("repeated", block: index.isMultiple(of: 2) ? "same-block" : nil)
            value.item.canonicalKey = "מקור \(index % 64) — e\u{301} — שורה \(index)"
            value.item.providerPayload = #"{"versionTitle":"edition-"# + "\(index % 8)" + #""}"#
            value.unknownFields = ["originalIndex": .number(Double(index))]
            return value
        }
        var state = try loaded(records, style: .canonical)
        let review = try XCTUnwrap(state.review)
        XCTAssertEqual(review.rows.count, 4096)
        XCTAssertEqual(review.rows.map(\.id), Array(0..<4096))
        XCTAssertEqual(review.rows.map(\.record), records)
        XCTAssertEqual(Set(review.rows.map(\.id)).count, 4096)
        let request = try state.beginCopy(.all, reviewID: review.id, currentScope: scope(), locale: he, style: .canonical)
        let output = try state.copyText(for: request, current: input(records), locale: he, style: .canonical)
        XCTAssertEqual(Data(output.utf8), Data(records.map(\.item.canonicalKey).joined(separator: "\n").utf8))
        XCTAssertEqual(output.split(separator: "\n").count, 4096)
        XCTAssertTrue(state.completeCopy(request))
        XCTAssertEqual(state.copiedCount, 4096)
        var removed = records; removed.remove(at: 2048)
        let retained = try state.beginCopy(.row(2048), reviewID: review.id, currentScope: scope(), locale: he, style: .canonical)
        XCTAssertThrowsError(try state.copyText(for: retained, current: input(removed), locale: he, style: .canonical))
    }
}
