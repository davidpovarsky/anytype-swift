import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

final class PinkhaResearchSourceQuestionFilteringTests: XCTestCase {
    private let date = Date(timeIntervalSince1970: 100)

    private func item(id: String, reference: String = "Genesis 1:1") -> TorahAssociationItem {
        var value = TorahAssociationItem(kind: .ref, role: .context, providerID: "sefaria",
            externalID: reference, canonicalKey: reference, labelHe: "מקור זהה",
            labelEn: "Same source label", createdAt: date)
        value.id = id
        return value
    }

    private func originalItem(id: String, edition: String = "original-edition") throws -> TorahAssociationItem {
        let reference = TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis",
            editionID: edition, profileID: "original-profile", generationID: "original-generation",
            canonicalRef: "Genesis 1:1", sectionRef: "Genesis 1", startLine: 7, endLine: 9)
        let identity = try TorahNoteSourceIdentity(source: reference)
        var value = identity.originalSource.item
        value.id = id
        value.customMetadata = [TorahNoteSourceIdentity.metadataKey: try identity.encodedMetadata(),
                                "future-metadata": "retained"]
        value.unknownFields = ["future-item": .array([.number(42), .bool(true)])]
        return value
    }

    private func source(id: UUID = UUID(), edition: String = "original-edition",
                        group: String = "סוגיה") throws -> PinkhaCollectedSource {
        try .init(id: id, association: originalItem(id: "capture", edition: edition),
                  group: group, collectedAt: date)
    }

    private func question(id: UUID = UUID(), block: String = "block",
                          anchor: PinkhaSemanticTextAnchor? = nil, text: String = "קושיה",
                          kind: PinkhaQuestionKind = .needsStudy, state: PinkhaQuestionState = .open,
                          resolution: String = "") throws -> PinkhaOpenQuestion {
        try .init(id: id, spaceID: "space", objectID: "document", blockID: block, anchor: anchor,
                  text: text, kind: kind, state: state, resolution: resolution,
                  createdAt: date, updatedAt: date)
    }

    private func record(_ item: TorahAssociationItem, block: String? = nil,
                        space: String = "space", object: String = "document") -> TorahStoredAssociationRecord {
        .init(location: .init(spaceId: space, target: block.map {
            .block(objectId: object, blockId: $0)
        } ?? .object(objectId: object)), item: item,
              unknownFields: ["future-record": .object(["retained": .bool(true)])])
    }

    private func input(_ source: PinkhaCollectedSource, _ questions: [PinkhaOpenQuestion],
                       snapshot: UUID = UUID()) throws -> PinkhaResearchSourceQuestions.Input {
        try .init(source: source, questions: questions, spaceID: "space", objectID: "document",
                  questionSnapshotID: snapshot)
    }

    func testDefaultAndWhitespaceFiltersPreserveOriginalOrderScopesAndEdition() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let first = try question(block: "first", text: "ראשונה", kind: .proofToCheck, state: .resolved)
        let second = try question(block: "second", anchor: anchor, text: "שנייה", kind: .question)
        let third = try question(block: "third", text: "שלישית", kind: .unfinishedAnswer)
        let collected = try source()
        let location = TorahAssociationLocation(spaceId: "space", target: .object(objectId: "document"))
        let excerpt = try TorahSemanticAnchorAssociation(anchor: anchor)
            .attaching(to: originalItem(id: "excerpt"), location: location)
        let records = [record(try originalItem(id: "document")),
                       record(try originalItem(id: "first-block"), block: first.blockID),
                       record(excerpt)]
        let codec = TorahAssociationPayloadCodec()
        let bytes = try codec.encodeCanonicalDocument(.init(records: records,
            unknownFields: ["future-envelope": .string("retained")]))
        let reopened = try codec.decodeCanonicalDocument(bytes, legacyLocation: location)
        let accepted = try input(collected, [third, second, first])
        let projection = PinkhaResearchSourceQuestions(input: accepted, records: reopened.records)

        for rows in [projection.filteredRows(), projection.filteredRows(query: " \n\t ")] {
            XCTAssertEqual(rows.map(\.question), [third, second, first])
            XCTAssertEqual(rows.map(\.scopes), [[.document], [.document, .excerpt], [.document, .block]])
            XCTAssertEqual(rows.map(\.id), projection.rows.map(\.id))
            for row in rows { XCTAssertEqual(try projection.question(for: row), row.question) }
        }
        XCTAssertEqual(projection.input, accepted)
        XCTAssertEqual(projection.input.source.id, collected.id)
        XCTAssertEqual(projection.input.source.sourceContext?.editionID, "original-edition")
        XCTAssertEqual(projection.input.source.sourceContext?.startLine, 7)
        XCTAssertEqual(projection.input.source.sourceContext?.endLine, 9)
        XCTAssertEqual(try codec.encodeCanonicalDocument(reopened), bytes)
    }

    func testSearchUsesOriginalAndTermsAcrossTextResolutionCaseAndDiacritics() throws {
        let first = try question(block: "first", text: "Café alpha", resolution: "Answer BETA")
        let second = try question(block: "second", text: "alpha", resolution: "Other")
        let third = try question(block: "third", text: "beta", resolution: "ALPHA")
        let hebrew = try question(block: "hebrew", text: "בראשית קושיה", resolution: "תירוץ שמור")
        let questions = [third, second, first, hebrew]
        let accepted = try input(source(), questions)
        let projection = PinkhaResearchSourceQuestions(input: accepted, records: [record(item(id: "doc"))])

        XCTAssertEqual(projection.filteredRows(query: " alpha \n BETA ").map(\.question), [third, first])
        XCTAssertEqual(projection.filteredRows(query: "CAFE").map(\.question), [first])
        XCTAssertEqual(projection.filteredRows(query: "cafe\u{0301}").map(\.question), [first])
        XCTAssertEqual(projection.filteredRows(query: "בראשית שמור").map(\.question), [hebrew])
        XCTAssertTrue(projection.filteredRows(query: "alpha impossible").isEmpty)
        for query in ["", "\t\n", "ALPHA beta", "cafe", "בראשית שמור", "not present"] {
            let board = PinkhaResearchBoardProjection(spaceID: "space", sources: [], questions: questions,
                                                      related: nil, query: query)
            XCTAssertEqual(projection.filteredRows(query: query).map(\.question), board.questions)
        }
    }

    func testEveryKindCombinesWithOpenStateAndResolutionSearchWithoutChangingRows() throws {
        var questions: [PinkhaOpenQuestion] = []
        for (index, kind) in PinkhaQuestionKind.allCases.enumerated() {
            questions.append(try question(block: "open-\(index)", text: "open \(index)",
                kind: kind, state: .open, resolution: "needle retained even while open"))
            questions.append(try question(block: "resolved-\(index)", text: "resolved \(index)",
                kind: kind, state: .resolved, resolution: "needle"))
        }
        let accepted = try input(source(), questions)
        let projection = PinkhaResearchSourceQuestions(input: accepted, records: [record(item(id: "doc"))])

        for (index, kind) in PinkhaQuestionKind.allCases.enumerated() {
            let all = projection.filteredRows(query: "needle", kind: kind)
            let open = projection.filteredRows(query: "needle", includesResolved: false, kind: kind)
            XCTAssertEqual(all.map(\.question), [questions[index * 2], questions[index * 2 + 1]])
            XCTAssertEqual(open.map(\.question), [questions[index * 2]])
            XCTAssertEqual(try projection.question(for: XCTUnwrap(open.first)), questions[index * 2])
        }
        XCTAssertEqual(projection.filteredRows(includesResolved: false).map(\.question),
                       stride(from: 0, to: questions.count, by: 2).map { questions[$0] })
        XCTAssertEqual(projection.rows.map(\.question), questions)
        XCTAssertEqual(projection.input, accepted)
    }

    func testIdenticalLookingQuestionsKeepTheirUUIDsAndOriginalOrder() throws {
        let a = try XCTUnwrap(UUID(uuidString: "00000000-0000-0000-0000-000000000003"))
        let b = try XCTUnwrap(UUID(uuidString: "00000000-0000-0000-0000-000000000001"))
        let c = try XCTUnwrap(UUID(uuidString: "00000000-0000-0000-0000-000000000002"))
        let questions = try [question(id: a, text: "same needle", kind: .question),
                             question(id: b, text: "same needle", kind: .question),
                             question(id: c, text: "same needle", kind: .question)]
        let accepted = try input(source(), questions)
        let projection = PinkhaResearchSourceQuestions(input: accepted,
            records: [record(item(id: "doc")), record(item(id: "block"), block: "block")])
        let rows = projection.filteredRows(query: "needle", includesResolved: false, kind: .question)

        XCTAssertEqual(rows.map(\.id), [a, b, c])
        XCTAssertEqual(rows.map(\.question), questions)
        XCTAssertTrue(rows.allSatisfy { $0.scopes == [.document, .block] })
        XCTAssertEqual(Set(rows.map(\.id)).count, 3)
        for row in rows { XCTAssertEqual(try projection.question(for: row), row.question) }
    }

    func testSearchCannotCreateMembershipFromAnUnlinkedQuestionOrSourceLabel() throws {
        let linked = try question(block: "linked", text: "linked needle", kind: .question)
        let unlinked = try question(block: "unlinked", text: "unlinked needle", resolution: "exclusive answer")
        let collected = try PinkhaCollectedSource(association: item(id: "capture"), collectedAt: date)
        let accepted = try input(collected, [unlinked, linked])
        let records = [record(item(id: "linked"), block: linked.blockID),
                       record(item(id: "other-ref", reference: "Genesis 1:2")),
                       record(item(id: "foreign-space"), space: "other-space"),
                       record(item(id: "foreign-object"), object: "other-document")]
        let projection = PinkhaResearchSourceQuestions(input: accepted, records: records)

        XCTAssertEqual(projection.rows.map(\.question), [linked])
        XCTAssertEqual(projection.filteredRows(query: "needle").map(\.question), [linked])
        XCTAssertTrue(projection.filteredRows(query: "exclusive").isEmpty)
        XCTAssertTrue(projection.filteredRows(query: "Same source label").isEmpty)
        XCTAssertTrue(projection.filteredRows(query: "Genesis 1:1").isEmpty)
        XCTAssertEqual(projection.input.questions, [unlinked, linked])
        XCTAssertEqual(projection.input.source, collected)
    }

    func testFilteringDoesNotHideFullUnavailableCountsOrTurnFilterEmptyIntoSourceEmpty() throws {
        let q = try question(text: "visible")
        let accepted = try input(source(), [q])
        var malformed = item(id: "malformed")
        malformed.customMetadata = [TorahSemanticAnchorAssociation.metadataKey: "{broken"]
        let duplicate = record(item(id: "collision"))
        let projection = PinkhaResearchSourceQuestions(input: accepted,
            records: [record(item(id: "healthy")), record(malformed), duplicate, duplicate])

        XCTAssertEqual(projection.rows.map(\.question), [q])
        XCTAssertEqual(projection.unavailableRecordCount, 3)
        XCTAssertTrue(projection.filteredRows(query: "missing").isEmpty)
        XCTAssertTrue(projection.filteredRows(kind: .proofToCheck).isEmpty)
        XCTAssertEqual(projection.rows.map(\.question), [q])
        XCTAssertEqual(projection.unavailableRecordCount, 3)
        let actualEmpty = PinkhaResearchSourceQuestions(input: accepted, records: [])
        XCTAssertTrue(actualEmpty.rows.isEmpty)
        XCTAssertTrue(actualEmpty.filteredRows().isEmpty)
        XCTAssertEqual(actualEmpty.unavailableRecordCount, 0)
        let rowsAgain = projection.filteredRows()
        XCTAssertEqual(rowsAgain.map(\.question), [q])
        XCTAssertEqual(try projection.question(for: XCTUnwrap(rowsAgain.first)), q)
    }

    func testHiddenQuestionChangesStillInvalidateTheFullInputAndFilteredAction() throws {
        let shown = try question(block: "shown", text: "show needle", kind: .question)
        let hidden = try question(block: "hidden", text: "other", state: .resolved, resolution: "old")
        let collected = try source()
        let accepted = try input(collected, [shown, hidden])
        let records = [record(item(id: "doc"))]
        let original = PinkhaResearchSourceQuestions(input: accepted, records: records)
        let selected = try XCTUnwrap(original.filteredRows(query: "show", includesResolved: false).first)
        var textChanged = hidden
        textChanged.text = "hidden changed"
        var resolutionChanged = hidden
        resolutionChanged.resolution = "new"
        var timeChanged = hidden
        timeChanged.updatedAt = date.addingTimeInterval(1)
        let extra = try question(block: "new", text: "another hidden")
        let mutations = [[shown, textChanged], [shown, resolutionChanged], [shown, timeChanged],
                         [hidden, shown], [shown], [shown, hidden, extra]]

        for questions in mutations {
            let freshInput = try input(collected, questions, snapshot: accepted.questionSnapshotID)
            let fresh = PinkhaResearchSourceQuestions(input: freshInput, records: records)
            XCTAssertEqual(fresh.filteredRows(query: "show", includesResolved: false).map(\.id), [shown.id])
            XCTAssertThrowsError(try accepted.validate(sources: [collected], questions: questions,
                                                       spaceID: "space", objectID: "document"))
            XCTAssertThrowsError(try fresh.question(for: selected))
        }
        XCTAssertEqual(try original.question(for: selected), shown)
        XCTAssertEqual(original.input.questions, [shown, hidden])
    }

    func testHiddenCanonicalLinkChangesStillInvalidateTheFilteredRowWitness() throws {
        let shown = try question(block: "shown", text: "show needle")
        let hidden = try question(block: "hidden", text: "other", state: .resolved)
        let accepted = try input(source(), [shown, hidden])
        let document = record(try originalItem(id: "document"))
        let hiddenLink = record(try originalItem(id: "hidden-link"), block: hidden.blockID)
        let original = PinkhaResearchSourceQuestions(input: accepted, records: [document, hiddenLink])
        let selected = try XCTUnwrap(original.filteredRows(query: "show", includesResolved: false).first)
        XCTAssertEqual(selected.scopes, [.document])

        var metadataChanged = hiddenLink
        metadataChanged.item.customMetadata?["future-metadata"] = "changed"
        var unknownChanged = hiddenLink
        unknownChanged.unknownFields["future-record"] = .object(["retained": .bool(false)])
        var roleChanged = hiddenLink
        roleChanged.item.role = .sourceQuote
        let variants = [[document, metadataChanged], [document, unknownChanged], [document, roleChanged],
                        [document], [document, record(hiddenLink.item, block: "elsewhere")]]
        for records in variants {
            let fresh = PinkhaResearchSourceQuestions(input: accepted, records: records)
            XCTAssertEqual(fresh.filteredRows(query: "show", includesResolved: false).map(\.id), [shown.id])
            XCTAssertThrowsError(try fresh.question(for: selected))
        }
        let reordered = PinkhaResearchSourceQuestions(input: accepted, records: [hiddenLink, document])
        XCTAssertEqual(try reordered.question(for: selected), shown, "Supplier order is not link identity.")
    }

    func testFilteredRowsCannotSurviveRecaptureEditionOrGenerationReplacement() throws {
        let q = try question(text: "needle", kind: .question)
        let collected = try source()
        let accepted = try input(collected, [q])
        let records = [record(item(id: "doc"))]
        let original = PinkhaResearchSourceQuestions(input: accepted, records: records)
        let selected = try XCTUnwrap(original.filteredRows(query: "needle").first)
        let recaptured = try source()
        let anotherEdition = try source(id: collected.id, edition: "different-edition")
        let regrouped = try source(id: collected.id, group: "another group")
        for changedSource in [recaptured, anotherEdition, regrouped] {
            let changed = try input(changedSource, [q], snapshot: accepted.questionSnapshotID)
            let fresh = PinkhaResearchSourceQuestions(input: changed, records: records)
            XCTAssertEqual(fresh.filteredRows(query: "needle").map(\.id), [q.id])
            XCTAssertThrowsError(try fresh.question(for: selected))
        }
        let nextInput = try input(collected, [q])
        let next = PinkhaResearchSourceQuestions(input: nextInput, records: records)
        XCTAssertThrowsError(try next.question(for: selected))
        XCTAssertThrowsError(try accepted.validatePresentationSnapshot(spaceID: "space", objectID: "document",
                                                                        questionSnapshotID: nextInput.questionSnapshotID))
        var load = PinkhaResearchSourceQuestionsLoadState()
        let old = load.begin(accepted)
        XCTAssertTrue(load.complete(old, projection: original))
        XCTAssertEqual(load.projection?.filteredRows(query: "needle").map(\.id), [q.id])
        load.discard()
        XCTAssertNil(load.projection)
        XCTAssertFalse(load.complete(old, projection: original))
    }

    func testLargeOriginalSnapshotFiltersWithoutMissingDuplicateOrReorderedUUIDs() throws {
        let kinds = PinkhaQuestionKind.allCases
        let questions = try (0..<2048).map { index in
            try question(block: "block-\(index)",
                text: index.isMultiple(of: 5) ? "needle \(index)" : "other \(index)",
                kind: kinds[index % kinds.count],
                state: index.isMultiple(of: 3) ? .resolved : .open,
                resolution: index.isMultiple(of: 7) ? "target" : "")
        }
        let accepted = try input(source(), questions)
        let projection = PinkhaResearchSourceQuestions(input: accepted, records: [record(item(id: "doc"))])
        let rows = projection.filteredRows(query: "needle", includesResolved: false, kind: .proofToCheck)
        let expected = questions.enumerated().filter { index, _ in
            index.isMultiple(of: 5) && !index.isMultiple(of: 3) && index % kinds.count == 1
        }.map(\.element)

        XCTAssertFalse(expected.isEmpty)
        XCTAssertEqual(rows.map(\.question), expected)
        XCTAssertEqual(rows.map(\.id), expected.map(\.id))
        XCTAssertEqual(Set(rows.map(\.id)).count, rows.count)
        XCTAssertEqual(projection.rows.count, 2048)
        XCTAssertEqual(projection.input, accepted)
        XCTAssertEqual(projection.input.questions, questions)
        XCTAssertEqual(projection.filteredRows().map(\.id), questions.map(\.id))
        for row in [try XCTUnwrap(rows.first), try XCTUnwrap(rows.last)] {
            XCTAssertEqual(try projection.question(for: row), row.question)
        }
        // This verifies whole original values and order, not elapsed time or App rendering.
    }
}
