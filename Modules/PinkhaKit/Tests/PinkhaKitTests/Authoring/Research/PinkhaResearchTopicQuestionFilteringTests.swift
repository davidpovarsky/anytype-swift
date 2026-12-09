import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

final class PinkhaResearchTopicQuestionFilteringTests: XCTestCase {
    private typealias Review = PinkhaResearchTopicQuestions
    private typealias State = PinkhaResearchTopicQuestionsState
    private let date = Date(timeIntervalSince1970: 123)
    private let group = "סוגיה"

    private func item(id: String = UUID().uuidString,
                      reference: String = "Genesis 1:1") -> TorahAssociationItem {
        var value = TorahAssociationItem(kind: .ref, role: .context, providerID: "sefaria",
            externalID: reference, canonicalKey: reference, labelHe: "מקור מקורי",
            labelEn: "Original source", createdAt: date)
        value.id = id
        return value
    }

    private func source(_ reference: String = "Genesis 1:1", id: UUID = UUID(),
                        group: String = "סוגיה", edition: String? = nil) throws -> PinkhaCollectedSource {
        let context = edition.map {
            TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis", editionID: $0,
                profileID: "original-profile", generationID: "original-installation",
                canonicalRef: reference, sectionRef: "Genesis 1", startLine: 7, endLine: 9)
        }
        return try .init(id: id, association: item(reference: reference),
                         group: group, collectedAt: date, sourceContext: context)
    }

    private func replacing(_ source: PinkhaCollectedSource, item: TorahAssociationItem? = nil,
                           collectedAt: Date? = nil) throws -> PinkhaCollectedSource {
        try .init(id: source.id, association: item ?? source.association,
                  group: source.group, collectedAt: collectedAt ?? source.collectedAt,
                  sourceContext: source.sourceContext)
    }

    private func question(_ text: String, block: String = UUID().uuidString,
                          kind: PinkhaQuestionKind = .question, state: PinkhaQuestionState = .open,
                          resolution: String = "") throws -> PinkhaOpenQuestion {
        try .init(spaceID: "space", objectID: "document", blockID: block,
                  text: text, kind: kind, state: state, resolution: resolution,
                  createdAt: date, updatedAt: date)
    }

    private func record(_ item: TorahAssociationItem, block: String? = nil) -> TorahStoredAssociationRecord {
        .init(location: .init(spaceId: "space", target: block.map {
            .block(objectId: "document", blockId: $0)
        } ?? .object(objectId: "document")), item: item,
              unknownFields: ["future-record": .string("retained")])
    }

    private func input(_ sources: [PinkhaCollectedSource], _ questions: [PinkhaOpenQuestion],
                       preserving generations: Review.Input? = nil) throws -> Review.Input {
        try .init(sources: sources, questions: questions, group: group,
                  spaceID: "space", objectID: "document",
                  sourceSnapshotID: generations?.sourceSnapshotID ?? UUID(),
                  questionSnapshotID: generations?.questionSnapshotID ?? UUID())
    }

    func testDefaultFiltersKeepOriginalRowsAndAllCaptureProvenance() throws {
        let first = try source(edition: "first-edition")
        let outside = try source("Genesis 1:3", group: "outside")
        let repeated = try source(edition: "second-edition")
        let other = try source("Genesis 1:2")
        let open = try question("פתוחה")
        let resolved = try question("פתורה", kind: .proofToCheck, state: .resolved, resolution: "תירוץ")
        let accepted = try input([first, outside, repeated, other], [resolved, open])
        let records = [record(item(id: "document")),
                       record(item(id: "block", reference: "Genesis 1:2"), block: open.blockID)]
        let review = try Review(input: accepted, records: records)

        XCTAssertEqual(review.filteredRows().map(\.question), [resolved, open])
        XCTAssertEqual(review.filteredRows(query: " \n\t ").map(\.id), review.rows.map(\.id))
        XCTAssertEqual(review.input, accepted)
        XCTAssertEqual(review.input.sources.map(\.id), [first.id, repeated.id, other.id])
        XCTAssertEqual(review.coverage.map(\.questionCount), [2, 2, 1])
        for (original, filtered) in zip(review.rows, review.filteredRows()) {
            XCTAssertEqual(filtered.matches, original.matches)
            XCTAssertEqual(try review.question(for: filtered), original.question)
        }
        let row = try XCTUnwrap(review.filteredRows().last)
        XCTAssertEqual(row.matches.map(\.sourceID), [first.id, repeated.id, other.id])
        XCTAssertEqual(row.matches.map(\.sourceOrdinal), [0, 1, 2])
        XCTAssertEqual(row.matches.map(\.scopes), [[.document], [.document], [.block]])
    }

    func testTextSearchUsesOriginalANDWhitespaceCaseAndDiacriticRules() throws {
        let captured = try source()
        let a = try question("מַדּוּעַ Café Proof", resolution: "הסבר שני")
        let b = try question("cafe בלבד", resolution: "PROOF")
        let c = try question("proof", resolution: "ללא קפה")
        let d = try question("CAFÉ proof", resolution: "תירוץ\u{200F}")
        let e = try question("cafe\u{0301} proof")
        let accepted = try input([captured], [a, b, c, d, e])
        let review = try Review(input: accepted, records: [record(item(id: "all"))])

        XCTAssertEqual(review.filteredRows(query: "\tCAFE\nproof ").map(\.id), [a.id, b.id, d.id, e.id])
        XCTAssertEqual(review.filteredRows(query: "הסבר שני").map(\.id), [a.id])
        XCTAssertTrue(review.filteredRows(query: "cafe missing-term").isEmpty)
        XCTAssertTrue(review.filteredRows(query: "Genesis").isEmpty,
                      "Source labels and references are not question/resolution text.")
        for query in ["", "  \n", "מַדּוּעַ", "מדוע", "é", "e\u{0301}", "PROOF café", "\u{200F}"] {
            let board = PinkhaResearchBoardProjection(spaceID: "space", sources: [],
                questions: accepted.questions, related: nil, query: query,
                includesResolved: true, questionKind: nil)
            XCTAssertEqual(review.filteredRows(query: query).map(\.question), board.questions)
        }
        XCTAssertEqual(review.rows.map(\.question), accepted.questions)
    }

    func testEveryKindAndOpenOnlyComposeWithoutChangingQuestionPayloads() throws {
        let captured = try source()
        var questions: [PinkhaOpenQuestion] = []
        for kind in PinkhaQuestionKind.allCases {
            questions.append(try question("shared query", kind: kind, state: .resolved, resolution: "answer"))
            questions.append(try question("shared query", kind: kind, state: .open))
        }
        let review = try Review(input: input([captured], questions), records: [record(item(id: "all"))])

        XCTAssertEqual(review.filteredRows().count, 8)
        XCTAssertEqual(review.filteredRows(includesResolved: false).map(\.question),
                       questions.filter { $0.state == .open })
        for kind in PinkhaQuestionKind.allCases {
            let originalKind = questions.filter { $0.kind == kind }
            XCTAssertEqual(review.filteredRows(questionKind: kind).map(\.question), originalKind)
            XCTAssertEqual(review.filteredRows(query: "shared", questionKind: kind,
                                                includesResolved: false).map(\.question),
                           originalKind.filter { $0.state == .open })
            XCTAssertTrue(review.filteredRows(query: "answer", questionKind: kind,
                                               includesResolved: false).isEmpty)
        }
        XCTAssertEqual(review.rows.map(\.question), questions)
        XCTAssertEqual(review.coverage.map(\.questionCount), [8])
    }

    func testCaptureUUIDFacetKeepsRepeatedEditionsAndRejectsUnknownCapture() throws {
        let first = try source(edition: "first-edition")
        let repeated = try source(edition: "second-edition")
        let other = try source("Genesis 1:2")
        let outside = try source(group: "outside", edition: "outside-edition")
        let firstQuestion = try question("first source question")
        let otherQuestion = try question("other source question")
        let accepted = try input([first, repeated, other, outside], [otherQuestion, firstQuestion])
        let records = [record(item(id: "first"), block: firstQuestion.blockID),
                       record(item(id: "other", reference: "Genesis 1:2"), block: otherQuestion.blockID)]
        let review = try Review(input: accepted, records: records)

        for capture in [first, repeated] {
            let rows = review.filteredRows(sourceID: capture.id)
            XCTAssertEqual(rows.map(\.id), [firstQuestion.id])
            let row = try XCTUnwrap(rows.first)
            XCTAssertEqual(row.matches.map(\.sourceID), [first.id, repeated.id])
            XCTAssertEqual(row.matches.map(\.sourceOrdinal), [0, 1])
            XCTAssertEqual(row.matches.map(\.scopes), [[.block], [.block]])
            XCTAssertEqual(try review.question(for: row), firstQuestion)
        }
        XCTAssertEqual(review.filteredRows(sourceID: other.id).map(\.id), [otherQuestion.id])
        XCTAssertTrue(review.filteredRows(sourceID: outside.id).isEmpty)
        XCTAssertTrue(review.filteredRows(sourceID: UUID()).isEmpty)
        XCTAssertEqual(review.input.sources.map { $0.sourceContext?.editionID },
                       ["first-edition", "second-edition", nil])
        XCTAssertEqual(review.coverage.map(\.sourceID), [first.id, repeated.id, other.id])
        XCTAssertEqual(review.filteredRows().map(\.id), [otherQuestion.id, firstQuestion.id])
    }

    func testAllFourFiltersIntersectAndKeepTheOriginalQuestionOrder() throws {
        let first = try source()
        let repeated = try source(edition: "another")
        let other = try source("Genesis 1:2")
        let otherOpen = try question("alpha", kind: .question)
        let firstResolved = try question("alpha", kind: .question, state: .resolved)
        let firstDifferentText = try question("beta", kind: .question)
        let firstDifferentKind = try question("alpha", kind: .needsStudy)
        let sharedOpen = try question("alpha", kind: .question)
        let questions = [otherOpen, firstResolved, firstDifferentText, firstDifferentKind, sharedOpen]
        var records = [record(item(id: "other", reference: "Genesis 1:2"), block: otherOpen.blockID)]
        for q in [firstResolved, firstDifferentText, firstDifferentKind, sharedOpen] {
            records.append(record(item(), block: q.blockID))
        }
        records.append(record(item(id: "shared-other", reference: "Genesis 1:2"), block: sharedOpen.blockID))
        let review = try Review(input: input([first, repeated, other], questions), records: records)

        XCTAssertEqual(review.filteredRows(query: "alpha", questionKind: .question,
            includesResolved: false, sourceID: first.id).map(\.id), [sharedOpen.id])
        XCTAssertEqual(review.filteredRows(query: "alpha", questionKind: .question,
            sourceID: first.id).map(\.id), [firstResolved.id, sharedOpen.id])
        XCTAssertEqual(review.filteredRows(query: "alpha", questionKind: .question,
            includesResolved: false, sourceID: other.id).map(\.id), [otherOpen.id, sharedOpen.id])
        let shared = try XCTUnwrap(review.filteredRows(query: "alpha", questionKind: .question,
            includesResolved: false, sourceID: repeated.id).first)
        XCTAssertEqual(shared.matches.map(\.sourceID), [first.id, repeated.id, other.id])
        XCTAssertEqual(review.filteredRows(query: "alpha").map(\.id),
                       [otherOpen.id, firstResolved.id, firstDifferentKind.id, sharedOpen.id])
        XCTAssertEqual(review.filteredRows().map(\.question), questions)
    }

    func testNoMatchesAndPartialCoverageDoNotHideOriginalUnavailableLinks() throws {
        let first = try source()
        let repeated = try source(edition: "another")
        let other = try source("Genesis 1:2")
        let visible = try question("visible")
        let hidden = try question("hidden", state: .resolved)
        var malformed = item(id: "malformed")
        malformed.customMetadata = [TorahSemanticAnchorAssociation.metadataKey: "{broken"]
        let collision = item(id: "collision", reference: "Genesis 1:2")
        var topicCollision = collision
        topicCollision.kind = .topic
        let invalid = [record(malformed), record(collision), record(topicCollision)]
        let accepted = try input([first, repeated, other], [visible, hidden])
        let review = try Review(input: accepted,
                                records: [record(item(id: "healthy"), block: visible.blockID)] + invalid)

        XCTAssertEqual(review.rows.map(\.id), [visible.id])
        XCTAssertEqual(review.coverage.map(\.questionCount), [1, 1, 0])
        XCTAssertEqual(review.coverage.map(\.unavailableRecordCount), [1, 1, 1])
        XCTAssertTrue(review.filteredRows(query: "no matching text").isEmpty)
        XCTAssertTrue(review.filteredRows(sourceID: other.id).isEmpty)
        XCTAssertEqual(review.coverage.map(\.sourceID), [first.id, repeated.id, other.id])
        XCTAssertEqual(review.coverage.map(\.questionCount), [1, 1, 0])
        XCTAssertEqual(review.coverage.map(\.unavailableRecordCount), [1, 1, 1])
        XCTAssertEqual(review.input.questions, [visible, hidden])
        let unavailable = try Review(input: accepted, records: invalid)
        XCTAssertTrue(unavailable.filteredRows().isEmpty)
        XCTAssertEqual(unavailable.coverage.map(\.unavailableRecordCount), [1, 1, 1])
    }

    func testHiddenQuestionAndUnselectedCaptureChangesRetireFilteredRows() throws {
        let first = try source()
        let unselected = try source("Genesis 1:2", edition: "retained")
        let visible = try question("visible")
        let hidden = try question("hidden", state: .resolved)
        let accepted = try input([first, unselected], [visible, hidden])
        let records = [record(item(id: "visible"), block: visible.blockID)]
        let review = try Review(input: accepted, records: records)
        let token = try XCTUnwrap(review.filteredRows(query: "visible", includesResolved: false,
                                                      sourceID: first.id).first)

        var text = hidden; text.text += " changed"
        var answer = hidden; answer.resolution = "changed"
        var kind = hidden; kind.kind = .needsStudy
        var state = hidden; state.state = .open
        var updated = hidden; updated.updatedAt = date.addingTimeInterval(1)
        for changed in [text, answer, kind, state, updated] {
            let currentInput = try input([first, unselected], [visible, changed], preserving: accepted)
            let current = try Review(input: currentInput, records: records)
            XCTAssertEqual(current.filteredRows(query: "visible").map(\.id), [visible.id])
            XCTAssertThrowsError(try current.question(for: token))
            XCTAssertThrowsError(try accepted.validate(sources: [first, unselected], questions: [visible, changed],
                spaceID: "space", objectID: "document", group: group))
        }
        var shadow = unselected.association
        shadow.unknownFields["id"] = .string("hidden capture shadow")
        let changedCapture = try replacing(unselected, item: shadow)
        for captures in [[first, changedCapture], [unselected, first], [first]] {
            let currentInput = try input(captures, [visible, hidden], preserving: accepted)
            let current = try Review(input: currentInput, records: records)
            XCTAssertEqual(current.filteredRows(query: "visible").map(\.id), [visible.id])
            XCTAssertThrowsError(try current.question(for: token))
        }
        let newGeneration = try input([first, unselected], [visible, hidden])
        XCTAssertThrowsError(try Review(input: newGeneration, records: records).question(for: token))
        XCTAssertEqual(try Review(input: accepted, records: records).question(for: token), visible)
    }

    func testHiddenCanonicalRecordBytesOrderAndDatesStillInvalidateActions() throws {
        let captured = try source()
        let visible = try question("visible")
        let accepted = try input([captured], [visible])
        let matching = record(item(id: "matching"), block: visible.blockID)
        var hidden = record(item(id: "hidden", reference: "Genesis 1:2"))
        hidden.item.createdAt = Date(timeIntervalSinceReferenceDate: 0.0)
        let records = [matching, hidden]
        let review = try Review(input: accepted, records: records)
        let token = try XCTUnwrap(review.filteredRows(query: "visible", sourceID: captured.id).first)

        var itemShadow = hidden; itemShadow.item.unknownFields["id"] = .string("shadow")
        var recordShadow = hidden; recordShadow.unknownFields["spaceId"] = .string("shadow")
        var metadata = hidden; metadata.item.customMetadata = ["future": "changed"]
        var dateBits = hidden; dateBits.item.createdAt = Date(timeIntervalSinceReferenceDate: -0.0)
        XCTAssertNotEqual(hidden.item.createdAt?.timeIntervalSinceReferenceDate.bitPattern,
                          dateBits.item.createdAt?.timeIntervalSinceReferenceDate.bitPattern)
        for changed in [itemShadow, recordShadow, metadata, dateBits] {
            let current = try Review(input: accepted, records: [matching, changed])
            XCTAssertEqual(current.filteredRows(query: "visible").map(\.id), [visible.id])
            XCTAssertThrowsError(try current.question(for: token))
        }
        XCTAssertThrowsError(try Review(input: accepted, records: [hidden, matching]).question(for: token))
        XCTAssertThrowsError(try Review(input: accepted, records: [matching]).question(for: token))
        XCTAssertEqual(try Review(input: accepted, records: records).question(for: token), visible)
    }

    func testFilteredRowActionsKeepFreshReadSingleUseAndRetirement() throws {
        let captured = try source()
        let hidden = try question("hidden", state: .resolved)
        let chosen = try question("chosen", kind: .needsStudy)
        let accepted = try input([captured], [hidden, chosen])
        let records = [record(item(id: "all"))]
        let review = try Review(input: accepted, records: records)
        let token = try XCTUnwrap(review.filteredRows(query: "chosen", questionKind: .needsStudy,
                                                      includesResolved: false, sourceID: captured.id).first)
        var state = State()
        let firstRead = state.begin(accepted)
        XCTAssertTrue(state.complete(firstRead, projection: review))
        let action = try state.beginAction(token)
        XCTAssertEqual(action.input, accepted)
        XCTAssertEqual(action.input.questions, [hidden, chosen])
        XCTAssertTrue(review.filteredRows(query: "no match").isEmpty)
        XCTAssertTrue(state.accepts(action), "Presentation alone cannot change the original action authority.")
        let fresh = try Review(input: accepted, records: records)
        XCTAssertEqual(try state.completeAction(action, fresh: fresh), chosen)
        XCTAssertNil(try state.completeAction(action, fresh: fresh))
        let retired = try state.beginAction(token)
        state.discard()
        XCTAssertNil(try state.completeAction(retired, fresh: fresh))
        XCTAssertFalse(state.failAction(retired, error: TorahAssociationRepositoryError.permissionDenied))

        let nextRead = state.begin(accepted)
        XCTAssertTrue(state.complete(nextRead, projection: review))
        let changedAction = try state.beginAction(token)
        var changed = hidden; changed.resolution = "changed outside the filter"
        let changedInput = try input([captured], [changed, chosen], preserving: accepted)
        XCTAssertThrowsError(try state.completeAction(changedAction,
            fresh: Review(input: changedInput, records: records)))
        XCTAssertNil(state.projection)
        XCTAssertFalse(state.isOpening)
        XCTAssertNotNil(state.error)
    }

    func testLargeGroupFilterRetainsOriginalOrderAndEveryCaptureWitness() throws {
        let sources = try (0..<64).map { try source(edition: "edition-\($0)") }
        let questions = try (0..<128).map { index in
            try question(index.isMultiple(of: 5) ? "needle" : "other", block: "block-\(index)",
                         kind: index.isMultiple(of: 2) ? .question : .proofToCheck,
                         state: index.isMultiple(of: 3) ? .resolved : .open)
        }
        let accepted = try input(sources, questions)
        let review = try Review(input: accepted, records: [record(item(id: "document"))])
        let selected = sources[63]
        let filtered = review.filteredRows(query: "needle", questionKind: .question,
                                            includesResolved: false, sourceID: selected.id)
        let expectedIndices = [10, 20, 40, 50, 70, 80, 100, 110]

        XCTAssertEqual(filtered.map(\.question), expectedIndices.map { questions[$0] })
        XCTAssertEqual(review.rows.reduce(0) { $0 + $1.matches.count }, 8192)
        XCTAssertEqual(review.coverage.map(\.sourceID), sources.map(\.id))
        XCTAssertEqual(review.coverage.map(\.questionCount), Array(repeating: 128, count: 64))
        for row in filtered {
            XCTAssertEqual(row.matches.map(\.sourceID), sources.map(\.id))
            XCTAssertEqual(row.matches.map(\.sourceOrdinal), Array(0..<64))
            XCTAssertEqual(row.matches.map(\.scopes), Array(repeating: [.document], count: 64))
        }
        XCTAssertEqual(review.input, accepted)
        let last = try XCTUnwrap(filtered.last)
        XCTAssertEqual(try review.question(for: last), questions[110])
        XCTAssertEqual(review.filteredRows().map(\.question), questions)
        // These are finite real-object assertions, not a wall-time or speedup claim.
    }
}
