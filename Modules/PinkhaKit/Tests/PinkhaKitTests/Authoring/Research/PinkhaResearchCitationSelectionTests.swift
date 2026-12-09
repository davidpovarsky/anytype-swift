import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaResearchCitationSelectionTests: XCTestCase {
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
                        locale: Locale? = nil,
                        style: TorahReferenceFormatStyle = .localized) throws -> Citation.Presentation {
        var state = Citation.Presentation()
        let request = state.beginRead(scope: try scope(), locale: locale ?? he, style: style)
        XCTAssertTrue(try state.completeRead(records, for: request, currentScope: scope()))
        return state
    }

    func testSelectedOrdinalsFollowOriginalReviewOrderInsteadOfTapOrder() throws {
        var first = record("first"); first.item.canonicalKey = "first reference"
        var middle = record("middle"); middle.item.canonicalKey = "middle reference"
        var last = record("last"); last.item.canonicalKey = "last reference"
        let records = [first, record("topic", kind: .topic), middle,
                       record("word", kind: .word), last]
        var state = try loaded(records, style: .canonical)
        let review = try XCTUnwrap(state.review)
        XCTAssertEqual(review.rows.map(\.id), [0, 2, 4])
        let request = try state.beginCopy(.rows([4, 0]), reviewID: review.id,
            currentScope: scope(), locale: he, style: .canonical)
        XCTAssertEqual(request.target, .rows([4, 0]), "The immutable request records the explicit selection")
        let text = try state.copyText(for: request, current: input(records), locale: he, style: .canonical)
        XCTAssertEqual(text, "first reference\nlast reference")
        XCTAssertEqual(review.input.records, records)
        XCTAssertEqual(review.otherKindCount, 2)
        XCTAssertTrue(state.completeCopy(request))
        XCTAssertEqual(state.copiedCount, 2)
    }

    func testRepeatedIdentitiesLocationsAndEditionsRemainSeparateSelectedOccurrences() throws {
        let document = record("same")
        let block = record("same", block: "same-block")
        var edition = document
        edition.item.providerPayload = #"{"versionTitle":"different edition"}"#
        edition.item.customMetadata?["edition"] = "מהדורה ב׳"
        var semantic = record("same")
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "object", id: epoch)
        semantic.item = try TorahSemanticAnchorAssociation(anchor: anchor)
            .attaching(to: semantic.item, location: semantic.location)
        var malformed = record("same")
        malformed.item.customMetadata?[TorahSemanticAnchorAssociation.metadataKey] = #"{"version":999}"#
        let records = [document, record("topic", kind: .topic), block, edition, semantic, malformed, document]
        var state = try loaded(records, style: .canonical)
        let review = try XCTUnwrap(state.review)
        XCTAssertEqual(review.rows.map(\.id), [0, 2, 3, 4, 5, 6])
        XCTAssertEqual(review.rows.map(\.location), [.document, .block, .document, .semantic, .invalidSemantic, .document])
        let request = try state.beginCopy(.rows([6, 5, 4, 3, 2, 0]), reviewID: review.id,
            currentScope: scope(), locale: he, style: .canonical)
        let text = try state.copyText(for: request, current: input(records), locale: he, style: .canonical)
        XCTAssertEqual(Data(text.utf8), Data(Array(repeating: "Genesis 1:1", count: 6).joined(separator: "\n").utf8))
        XCTAssertEqual(review.rows.map(\.record), [document, block, edition, semantic, malformed, document])
        XCTAssertTrue(state.completeCopy(request))
        XCTAssertEqual(state.copiedCount, 6, "Count occurrences even when all canonical references are equal")
    }

    func testEmptyDuplicateUnknownAndNonReferenceSelectionsCannotBeginCopy() throws {
        let records = [record("first"), record("topic", kind: .topic), record("second")]
        var state = try loaded(records)
        let review = try XCTUnwrap(state.review)
        let invalid = [[], [0, 0], [2, 0, 2], [-1], [99], [1], [0, 1], [Int.max]]
        for ids in invalid {
            XCTAssertThrowsError(try state.beginCopy(.rows(ids), reviewID: review.id,
                currentScope: scope(), locale: he, style: .localized))
            XCTAssertFalse(state.isCopying)
            XCTAssertNil(state.copiedCount)
            XCTAssertEqual(state.review?.id, review.id, "A rejected target does not consume the review")
        }
        let request = try state.beginCopy(.rows([2, 0]), reviewID: review.id,
            currentScope: scope(), locale: he, style: .localized)
        XCTAssertNoThrow(try state.copyText(for: request, current: input(records), locale: he, style: .localized))
        XCTAssertTrue(state.completeCopy(request))
        XCTAssertEqual(state.copiedCount, 2)
    }

    func testSelectedCopyReusesEveryOriginalStyleLocaleAndExactUnicodeLabel() throws {
        var first = record("same")
        first.item.canonicalKey = "\u{200F}בְּרֵאשִׁית א׳ e\u{301}\n(א)"
        first.item.customMetadata?[TorahAssociationDisplayFormatter.customLabelKey] = "  תווית \u{200F}א׳ e\u{301}  "
        var second = record("unselected")
        second.item.canonicalKey = "unselected"
        var third = record("same")
        third.item.canonicalKey = "\u{200E}Genesis 1:1 é"
        third.item.customMetadata?["qualifiedLabelHe"] = "ספר בראשית, פרק א׳ פסוק א׳"
        third.item.customMetadata?["qualifiedLabelEn"] = "Genesis, chapter 1, verse 1"
        let records = [first, second, third]
        for locale in [he, en] {
            for style in TorahReferenceFormatStyle.allCases {
                var state = try loaded(records, locale: locale, style: style)
                let review = try XCTUnwrap(state.review)
                let request = try state.beginCopy(.rows([2, 0]), reviewID: review.id,
                    currentScope: scope(), locale: locale, style: style)
                let text = try state.copyText(for: request, current: input(records), locale: locale, style: style)
                let expected = [first, third].map {
                    TorahAssociationDisplayFormatter.label(for: $0.item, locale: locale, style: style)
                }.joined(separator: "\n")
                XCTAssertEqual(Data(text.utf8), Data(expected.utf8))
                XCTAssertTrue(state.completeCopy(request))
                XCTAssertEqual(state.copiedCount, 2)
                XCTAssertEqual(review.input.records, records)
            }
        }
    }

    func testUnselectedAndOtherKindRecordsStillInvalidateTheFullCopyWitness() throws {
        let records = [record("chosen"), record("hidden"), record("topic", kind: .topic)]
        var state = try loaded(records)
        let review = try XCTUnwrap(state.review)
        let request = try state.beginCopy(.rows([0]), reviewID: review.id,
            currentScope: scope(), locale: he, style: .localized)
        var hiddenChanged = records
        hiddenChanged[1].item.labelHe = "תווית אחרת שלא נבחרה"
        var topicChanged = records
        topicChanged[2].item.providerPayload = #"{"versionTitle":"later"}"#
        let variants = [hiddenChanged, topicChanged, [records[0], records[2]],
                        [records[0], records[2], records[1]], records + [record("added")]]
        for current in variants {
            XCTAssertThrowsError(try state.copyText(for: request, current: input(current),
                locale: he, style: .localized))
        }
        XCTAssertNil(state.copiedCount)
        XCTAssertEqual(try state.copyText(for: request, current: input(records), locale: he, style: .localized),
                       TorahAssociationDisplayFormatter.label(for: records[0].item, locale: he, style: .localized))
        XCTAssertTrue(state.completeCopy(request))
        XCTAssertEqual(state.copiedCount, 1)
    }

    func testEveryHiddenPublicFieldUnknownShadowAndExactDateBitRemainsAuthoritative() throws {
        let chosen = record("chosen")
        var hidden = record("é", block: "é")
        hidden.item.labelEn = "é"
        hidden.item.customMetadata?["edition"] = "é"
        var variants: [TorahStoredAssociationRecord] = []
        func changed(_ mutate: (inout TorahStoredAssociationRecord) -> Void) {
            var value = hidden; mutate(&value); variants.append(value)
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
        changed { $0.item.createdAt = Date(timeIntervalSinceReferenceDate: -0.0) }
        changed { $0.item.updatedAt = Date(timeIntervalSinceReferenceDate: 42) }
        changed { $0.unknownFields = ["spaceId": .string("shadow"), "future": .array([.bool(true)])] }
        changed { $0.item.unknownFields = ["labelHe": .string("shadow"), "future": .number(17)] }
        changed { $0.item.id = "e\u{301}" }
        changed { $0.blockId = "e\u{301}" }
        changed { $0.item.labelEn = "e\u{301}" }
        changed { $0.item.customMetadata?["edition"] = "e\u{301}" }
        var state = try loaded([chosen, hidden])
        let review = try XCTUnwrap(state.review)
        let request = try state.beginCopy(.rows([0]), reviewID: review.id,
            currentScope: scope(), locale: he, style: .localized)
        for value in variants {
            XCTAssertThrowsError(try state.copyText(for: request, current: input([chosen, value]),
                locale: he, style: .localized))
        }
        let rawAlias = variants[variants.count - 1]
        XCTAssertEqual(rawAlias, hidden, "Swift normalized equality cannot replace the original complete witness")
        XCTAssertFalse(try input([chosen, rawAlias]).matches(input([chosen, hidden])))
        XCTAssertNoThrow(try state.copyText(for: request, current: input([chosen, hidden]), locale: he, style: .localized))
        XCTAssertTrue(state.completeCopy(request))
        XCTAssertEqual(state.copiedCount, 1)
    }

    func testSelectionRequestsStayBoundToReviewScopeLocaleStyleAndGeneration() throws {
        let records = [record("first"), record("second")]
        var state = try loaded(records)
        let original = try XCTUnwrap(state.review)
        let request = try state.beginCopy(.rows([1]), reviewID: original.id,
            currentScope: scope(), locale: he, style: .localized)
        XCTAssertThrowsError(try state.copyText(for: request,
            current: input(records, scope: scope(epoch: UUID())), locale: he, style: .localized))
        XCTAssertThrowsError(try state.copyText(for: request, current: input(records), locale: en, style: .localized))
        XCTAssertThrowsError(try state.copyText(for: request, current: input(records), locale: he, style: .canonical))
        _ = try state.copyText(for: request, current: input(records), locale: he, style: .localized)
        XCTAssertTrue(state.completeCopy(request))
        try state.reformat(style: .canonical, locale: he, currentScope: scope())
        let reformatted = try XCTUnwrap(state.review)
        XCTAssertNotEqual(original.id, reformatted.id)
        XCTAssertThrowsError(try state.beginCopy(.rows([1]), reviewID: original.id,
            currentScope: scope(), locale: he, style: .canonical))
        XCTAssertThrowsError(try state.beginCopy(.rows([1]), reviewID: reformatted.id,
            currentScope: scope(epoch: UUID()), locale: he, style: .canonical))
        let read = state.beginRead(scope: try scope(), locale: he, style: .canonical)
        XCTAssertTrue(try state.completeRead(records, for: read, currentScope: scope()))
        let reloaded = try XCTUnwrap(state.review)
        XCTAssertNotEqual(reformatted.id, reloaded.id)
        XCTAssertThrowsError(try state.beginCopy(.rows([1]), reviewID: reformatted.id,
            currentScope: scope(), locale: he, style: .canonical))
        XCTAssertNoThrow(try state.beginCopy(.rows([1]), reviewID: reloaded.id,
            currentScope: scope(), locale: he, style: .canonical))
    }

    func testSelectedCopyFailureCancellationAndFeedbackRemainSingleUse() throws {
        let records = [record("first"), record("second"), record("third")]
        var state = try loaded(records)
        let review = try XCTUnwrap(state.review)
        let request = try state.beginCopy(.rows([2, 0]), reviewID: review.id,
            currentScope: scope(), locale: he, style: .localized)
        XCTAssertThrowsError(try state.beginCopy(.rows([1]), reviewID: review.id,
            currentScope: scope(), locale: he, style: .localized))
        _ = try state.copyText(for: request, current: input(records), locale: he, style: .localized)
        XCTAssertNil(state.copiedCount, "Text validation alone is not clipboard completion")
        XCTAssertTrue(state.completeCopy(request))
        XCTAssertEqual(state.copiedCount, 2)
        XCTAssertFalse(state.completeCopy(request))
        let cancelled = try state.beginCopy(.rows([1]), reviewID: review.id,
            currentScope: scope(), locale: he, style: .localized)
        state.discard()
        XCTAssertThrowsError(try state.copyText(for: cancelled, current: input(records), locale: he, style: .localized))
        XCTAssertFalse(state.completeCopy(cancelled))
        XCTAssertNil(state.copiedCount)
        XCTAssertNil(state.review)
        state = try loaded(records)
        let current = try XCTUnwrap(state.review)
        let failed = try state.beginCopy(.rows([0, 2]), reviewID: current.id,
            currentScope: scope(), locale: he, style: .localized)
        XCTAssertTrue(state.failCopy(URLError(.networkConnectionLost), for: failed))
        XCTAssertFalse(state.completeCopy(failed))
        XCTAssertFalse(state.failCopy(URLError(.cancelled), for: failed))
        XCTAssertFalse(state.isCopying)
        XCTAssertNil(state.review)
        XCTAssertNil(state.copiedCount)
        XCTAssertNotNil(state.error)
    }

    func testSelectedCopiesPreserveAllAndOneBehaviorWithoutRequiringUnselectedLabels() throws {
        var first = record("first"); first.item.canonicalKey = "first"
        var second = record("second"); second.item.canonicalKey = "second"
        let records = [first, second]
        var state = try loaded(records, style: .canonical)
        let review = try XCTUnwrap(state.review)
        for (target, expected, count) in [
            (Citation.Target.all, "first\nsecond", 2),
            (.rows([1, 0]), "first\nsecond", 2),
            (.row(1), "second", 1),
            (.rows([1]), "second", 1)
        ] {
            let request = try state.beginCopy(target, reviewID: review.id,
                currentScope: scope(), locale: he, style: .canonical)
            XCTAssertEqual(try state.copyText(for: request, current: input(records), locale: he, style: .canonical), expected)
            XCTAssertTrue(state.completeCopy(request))
            XCTAssertEqual(state.copiedCount, count)
        }
        var blank = record("blank")
        blank.item.canonicalKey = ""; blank.item.externalID = ""
        state = try loaded([first, blank], style: .canonical)
        let mixed = try XCTUnwrap(state.review)
        XCTAssertThrowsError(try state.beginCopy(.all, reviewID: mixed.id,
            currentScope: scope(), locale: he, style: .canonical))
        XCTAssertThrowsError(try state.beginCopy(.rows([1]), reviewID: mixed.id,
            currentScope: scope(), locale: he, style: .canonical))
        let chosen = try state.beginCopy(.rows([0]), reviewID: mixed.id,
            currentScope: scope(), locale: he, style: .canonical)
        XCTAssertEqual(try state.copyText(for: chosen, current: input([first, blank]),
            locale: he, style: .canonical), "first")
        XCTAssertTrue(state.completeCopy(chosen))
        XCTAssertEqual(state.copiedCount, 1)
    }

    func testLargeOriginalGroupSelectionPreservesEveryOccurrenceAndHiddenWitness() throws {
        let records = (0..<4096).map { ordinal -> TorahStoredAssociationRecord in
            var value = record("repeated", block: ordinal.isMultiple(of: 2) ? "same-block" : nil,
                               kind: ordinal.isMultiple(of: 7) ? .topic : .ref)
            value.item.canonicalKey = "מקור \(ordinal % 64) — e\u{301} — שורה \(ordinal)"
            value.item.providerPayload = #"{"versionTitle":"edition-"# + "\(ordinal % 8)" + #""}"#
            value.unknownFields = ["originalOrdinal": .number(Double(ordinal))]
            return value
        }
        let chosenOrdinals = (0..<4096).filter { $0.isMultiple(of: 17) && !$0.isMultiple(of: 7) }
        XCTAssertEqual(chosenOrdinals.count, 206)
        XCTAssertEqual(chosenOrdinals.first, 17)
        XCTAssertEqual(chosenOrdinals.last, 4080)
        var state = try loaded(records, style: .canonical)
        let review = try XCTUnwrap(state.review)
        XCTAssertEqual(review.rows.count, 3510)
        XCTAssertEqual(review.input.records, records)
        let request = try state.beginCopy(.rows(Array(chosenOrdinals.reversed())), reviewID: review.id,
            currentScope: scope(), locale: he, style: .canonical)
        let text = try state.copyText(for: request, current: input(records), locale: he, style: .canonical)
        let expected = chosenOrdinals.map { records[$0].item.canonicalKey }.joined(separator: "\n")
        XCTAssertEqual(Data(text.utf8), Data(expected.utf8))
        XCTAssertEqual(text.split(separator: "\n").count, 206)
        XCTAssertTrue(state.completeCopy(request))
        XCTAssertEqual(state.copiedCount, 206)
        let next = try state.beginCopy(.rows([17]), reviewID: review.id,
            currentScope: scope(), locale: he, style: .canonical)
        var hidden = records
        hidden[1].item.customMetadata?["edition"] = "new hidden edition"
        XCTAssertThrowsError(try state.copyText(for: next, current: input(hidden), locale: he, style: .canonical))
    }
}
