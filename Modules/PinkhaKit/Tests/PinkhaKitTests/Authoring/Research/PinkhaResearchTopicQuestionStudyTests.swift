import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

final class PinkhaResearchTopicQuestionStudyTests: XCTestCase {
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
                       preserving generations: Review.Input? = nil,
                       sourceSnapshotID: UUID? = nil,
                       questionSnapshotID: UUID? = nil) throws -> Review.Input {
        try .init(sources: sources, questions: questions, group: group,
                  spaceID: "space", objectID: "document",
                  sourceSnapshotID: sourceSnapshotID ?? generations?.sourceSnapshotID ?? UUID(),
                  questionSnapshotID: questionSnapshotID ?? generations?.questionSnapshotID ?? UUID())
    }

    func testGroupStudyKeepsOriginalQuestionOrderAndRepeatedCaptureEditions() throws {
        let first = try source(edition: "first-edition")
        let outside = try source("Genesis 1:3", group: "outside")
        let repeated = try source(edition: "second-edition")
        let other = try source("Genesis 1:2")
        let firstQuestion = try question("same text")
        let secondQuestion = try question("same text", kind: .needsStudy)
        let otherQuestion = try question("other source")
        let hidden = try question("not linked")
        let questions = [otherQuestion, secondQuestion, hidden, firstQuestion]
        let accepted = try input([first, outside, repeated, other], questions)
        let records = [record(item(id: "first"), block: firstQuestion.blockID),
                       record(item(id: "second"), block: secondQuestion.blockID),
                       record(item(id: "other", reference: "Genesis 1:2"), block: otherQuestion.blockID)]
        let review = try Review(input: accepted, records: records)
        let request = try review.prepareStudy(sourceID: repeated.id, startingAt: firstQuestion.id)
        let fresh = try Review(input: accepted, records: records)
        let study = try fresh.study(for: request)

        XCTAssertEqual(request.questionIDs, [secondQuestion.id, firstQuestion.id])
        XCTAssertEqual(request.startingQuestionID, firstQuestion.id)
        XCTAssertEqual(request.input, accepted)
        XCTAssertEqual(request.input.sources.map(\.id), [first.id, repeated.id, other.id])
        XCTAssertEqual(request.input.sources.map { $0.sourceContext?.editionID },
                       ["first-edition", "second-edition", nil])
        XCTAssertEqual(study.entries.map(\.question), [secondQuestion, firstQuestion])
        XCTAssertEqual(study.index, 1)
        XCTAssertEqual(study.current.id, firstQuestion.id)
        XCTAssertEqual(study.scope, .init(spaceID: "space", objectID: "document"))
        XCTAssertEqual(study.snapshotID, accepted.questionSnapshotID)
        XCTAssertEqual(review.rows.map(\.id), [otherQuestion.id, secondQuestion.id, firstQuestion.id])
        XCTAssertEqual(review.coverage.map(\.questionCount), [2, 2, 1])
        let selected = try XCTUnwrap(review.filteredRows(sourceID: repeated.id).first)
        XCTAssertEqual(selected.matches.map(\.sourceID), [first.id, repeated.id])
        XCTAssertEqual(selected.matches.map(\.sourceOrdinal), [0, 1])
        XCTAssertEqual(selected.matches.map(\.scopes), [[.block], [.block]])
    }

    func testEntryUsesAllOriginalLocalFiltersAndUnicodeQuestionIdentity() throws {
        let captured = try source(edition: "edition")
        let other = try source("Genesis 1:2")
        var questions: [PinkhaOpenQuestion] = []
        for kind in PinkhaQuestionKind.allCases {
            questions.append(try question("Café הוכחה", kind: kind, resolution: "second term"))
            questions.append(try question("cafe\u{0301} הוכחה", kind: kind,
                                          state: .resolved, resolution: "SECOND TERM"))
        }
        let outsideFacet = try question("CAFÉ second term", kind: .question)
        questions.insert(outsideFacet, at: 1)
        let accepted = try input([captured, other], questions)
        let records = questions.map { q in
            record(item(reference: q.id == outsideFacet.id ? "Genesis 1:2" : "Genesis 1:1"),
                   block: q.blockID)
        }
        let review = try Review(input: accepted, records: records)
        for kind in PinkhaQuestionKind.allCases {
            for includesResolved in [false, true] {
                let selected = review.filteredRows(query: "\tCAFE\nsecond term ",
                    questionKind: kind, includesResolved: includesResolved, sourceID: captured.id)
                let request = try review.prepareStudy(query: "\tCAFE\nsecond term ",
                    questionKind: kind, includesResolved: includesResolved, sourceID: captured.id)
                let study = try Review(input: accepted, records: records).study(for: request)
                let board = PinkhaResearchBoardProjection(spaceID: "space", sources: [],
                    questions: questions.filter { $0.id != outsideFacet.id }, related: nil,
                    query: "\tCAFE\nsecond term ", includesResolved: includesResolved, questionKind: kind)
                XCTAssertEqual(study.entries.map(\.question), board.questions)
                XCTAssertEqual(study.entries.map(\.id), selected.map(\.id))
                XCTAssertEqual(study.entries.count, includesResolved ? 2 : 1)
                XCTAssertEqual(request.input.questions, questions)
            }
        }
        let whitespace = try review.prepareStudy(query: " \n\t ")
        XCTAssertEqual(whitespace.questionIDs, questions.map(\.id))
        XCTAssertEqual(review.input, accepted)
    }

    func testEmptySelectionAndNonDisplayedStartCannotAdmitStudy() throws {
        let captured = try source()
        let chosen = try question("chosen", kind: .needsStudy)
        let resolved = try question("resolved", state: .resolved)
        let unlinked = try question("not linked")
        let accepted = try input([captured], [resolved, unlinked, chosen])
        let records = [record(item(id: "chosen"), block: chosen.blockID),
                       record(item(id: "resolved"), block: resolved.blockID)]
        let review = try Review(input: accepted, records: records)

        XCTAssertThrowsError(try review.prepareStudy(query: "no match"))
        XCTAssertThrowsError(try review.prepareStudy(sourceID: UUID()))
        XCTAssertThrowsError(try review.prepareStudy(startingAt: unlinked.id))
        XCTAssertThrowsError(try review.prepareStudy(startingAt: UUID()))
        XCTAssertThrowsError(try review.prepareStudy(includesResolved: false, startingAt: resolved.id))
        XCTAssertThrowsError(try review.prepareStudy(questionKind: .needsStudy, startingAt: resolved.id))
        XCTAssertThrowsError(try Review(input: accepted, records: []).prepareStudy())
        let request = try review.prepareStudy(includesResolved: false)
        XCTAssertEqual(request.questionIDs, [chosen.id])
        XCTAssertEqual(try Review(input: accepted, records: records).study(for: request).current.question, chosen)
        XCTAssertEqual(review.rows.map(\.id), [resolved.id, chosen.id])
    }

    func testUnselectedCapturePayloadOrderMembershipAndBothGenerationsRemainAuthority() throws {
        let first = try source(edition: "first")
        let hiddenCapture = try source("Genesis 1:2", edition: "second")
        let visible = try question("visible")
        let accepted = try input([first, hiddenCapture], [visible])
        let records = [record(item(id: "first"), block: visible.blockID)]
        let review = try Review(input: accepted, records: records)
        let request = try review.prepareStudy(sourceID: first.id)
        var unknown = hiddenCapture.association
        unknown.unknownFields["id"] = .string("hidden capture shadow")
        let changedUnknown = try replacing(hiddenCapture, item: unknown)
        let changedDate = try replacing(hiddenCapture, collectedAt: date.addingTimeInterval(1))
        let changedEdition = try PinkhaCollectedSource(id: hiddenCapture.id,
            association: hiddenCapture.association, group: hiddenCapture.group,
            collectedAt: hiddenCapture.collectedAt,
            sourceContext: TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis",
                editionID: "different", profileID: "original-profile", generationID: "original-installation",
                canonicalRef: "Genesis 1:2", sectionRef: "Genesis 1", startLine: 7, endLine: 9))
        let recaptured = try source("Genesis 1:2", edition: "second")
        for captures in [[first, changedUnknown], [first, changedDate], [first, changedEdition],
                         [first, recaptured], [hiddenCapture, first], [first]] {
            let currentInput = try input(captures, [visible], preserving: accepted)
            let current = try Review(input: currentInput, records: records)
            XCTAssertEqual(current.rows.map(\.id), [visible.id])
            XCTAssertThrowsError(try current.study(for: request))
        }
        let changedSources = try input([first, hiddenCapture], [visible], preserving: accepted,
                                       sourceSnapshotID: UUID())
        let changedQuestions = try input([first, hiddenCapture], [visible], preserving: accepted,
                                         questionSnapshotID: UUID())
        for currentInput in [changedSources, changedQuestions] {
            XCTAssertThrowsError(try Review(input: currentInput, records: records).study(for: request))
        }
        XCTAssertEqual(try Review(input: accepted, records: records).study(for: request).current.id, visible.id)
    }

    func testHiddenQuestionPayloadAndOrderCannotBeNarrowedByVisibleSelection() throws {
        let captured = try source()
        let chosen = try question("visible")
        var hidden = try question("hidden", kind: .proofToCheck, state: .resolved)
        hidden.updatedAt = Date(timeIntervalSinceReferenceDate: 0.0)
        let accepted = try input([captured], [hidden, chosen])
        let records = [record(item(id: "all"))]
        let review = try Review(input: accepted, records: records)
        let request = try review.prepareStudy(query: "visible", includesResolved: false)
        var text = hidden; text.text = "changed outside filter"
        var answer = hidden; answer.resolution = "changed"
        var kind = hidden; kind.kind = .needsStudy
        var state = hidden; state.state = .open
        var dateBits = hidden; dateBits.updatedAt = Date(timeIntervalSinceReferenceDate: -0.0)
        XCTAssertNotEqual(hidden.updatedAt.timeIntervalSinceReferenceDate.bitPattern,
                          dateBits.updatedAt.timeIntervalSinceReferenceDate.bitPattern)
        for changed in [text, answer, kind, state, dateBits] {
            let currentInput = try input([captured], [changed, chosen], preserving: accepted)
            let current = try Review(input: currentInput, records: records)
            XCTAssertEqual(current.filteredRows(query: "visible").map(\.id), [chosen.id])
            XCTAssertThrowsError(try current.study(for: request))
        }
        for questions in [[chosen, hidden], [chosen], [hidden, chosen, try question("new")]] {
            let current = try Review(input: input([captured], questions, preserving: accepted), records: records)
            XCTAssertThrowsError(try current.study(for: request))
        }
        XCTAssertEqual(try Review(input: accepted, records: records).study(for: request).entries.map(\.id),
                       [chosen.id])
    }

    func testFullOrderedCanonicalRecordsAndPartialCoverageSurviveCaptureFacet() throws {
        let captured = try source()
        let repeated = try source(edition: "repeated")
        let chosen = try question("chosen")
        let accepted = try input([captured, repeated], [chosen])
        let matching = record(item(id: "healthy"), block: chosen.blockID)
        var malformed = item(id: "malformed")
        malformed.customMetadata = [TorahSemanticAnchorAssociation.metadataKey: "{broken"]
        let bad = record(malformed)
        var hidden = record(item(id: "hidden", reference: "Genesis 1:2"))
        hidden.item.createdAt = Date(timeIntervalSinceReferenceDate: 0.0)
        let collision = item(id: "collision")
        var otherKind = collision; otherKind.kind = .topic
        let records = [matching, bad, hidden, record(collision), record(otherKind)]
        let review = try Review(input: accepted, records: records)
        let request = try review.prepareStudy(sourceID: repeated.id)
        XCTAssertEqual(review.rows.map(\.id), [chosen.id])
        XCTAssertEqual(review.coverage.map(\.unavailableRecordCount), [2, 2])
        XCTAssertEqual(try Review(input: accepted, records: records).study(for: request).entries.map(\.id),
                       [chosen.id])

        var itemShadow = hidden; itemShadow.item.unknownFields["id"] = .string("shadow")
        var recordShadow = hidden; recordShadow.unknownFields["spaceId"] = .string("shadow")
        var metadata = hidden; metadata.item.customMetadata = ["future": "different"]
        var dateBits = hidden; dateBits.item.createdAt = Date(timeIntervalSinceReferenceDate: -0.0)
        for changed in [itemShadow, recordShadow, metadata, dateBits] {
            let current = try Review(input: accepted, records: [matching, bad, changed, record(collision), record(otherKind)])
            XCTAssertEqual(current.rows.map(\.id), [chosen.id])
            XCTAssertEqual(current.coverage.map(\.unavailableRecordCount), [2, 2])
            XCTAssertThrowsError(try current.study(for: request))
        }
        var changedMalformed = bad
        changedMalformed.item.customMetadata = [TorahSemanticAnchorAssociation.metadataKey: "{different"]
        XCTAssertThrowsError(try Review(input: accepted,
            records: [matching, changedMalformed, hidden, record(collision), record(otherKind)]).study(for: request))
        XCTAssertThrowsError(try Review(input: accepted, records: Array(records.reversed())).study(for: request))
        XCTAssertThrowsError(try Review(input: accepted, records: [matching, hidden]).study(for: request))
        XCTAssertEqual(review.input.sources.map(\.id), [captured.id, repeated.id])
    }

    func testOriginalActionLifetimeRejectsLateEntryAndCancelledConstruction() async throws {
        let captured = try source()
        let first = try question("first")
        let second = try question("second")
        let accepted = try input([captured], [first, second])
        let records = [record(item(id: "all"))]
        let review = try Review(input: accepted, records: records)
        let selection = try review.prepareStudy(startingAt: second.id)
        let row = try XCTUnwrap(review.rows.last)
        var state = State()
        let firstRead = state.begin(accepted)
        XCTAssertTrue(state.complete(firstRead, projection: review))
        let action = try state.beginAction(row)
        XCTAssertTrue(state.accepts(action))
        XCTAssertThrowsError(try state.beginAction(row))
        let fresh = try Review(input: accepted, records: records)
        let admitted = try fresh.study(for: selection)
        XCTAssertEqual(try state.completeAction(action, fresh: fresh), second)
        XCTAssertNil(try state.completeAction(action, fresh: fresh))
        XCTAssertEqual(admitted.current.id, second.id)

        let retired = try state.beginAction(row)
        state.discard()
        XCTAssertFalse(state.accepts(retired))
        XCTAssertNil(try state.completeAction(retired, fresh: fresh))
        XCTAssertFalse(state.failAction(retired, error: TorahAssociationRepositoryError.permissionDenied))
        let next = state.begin(accepted)
        XCTAssertTrue(state.complete(next, projection: review))
        let replacement = try state.beginAction(row)
        XCTAssertFalse(state.accepts(retired))
        XCTAssertTrue(state.accepts(replacement))
        XCTAssertNil(try state.completeAction(retired, fresh: fresh))
        XCTAssertTrue(state.accepts(replacement))
        state.discard()

        let gate = EntryGate()
        let task = Task {
            await gate.hold()
            return try fresh.study(for: selection)
        }
        await gate.waitUntilHeld()
        task.cancel()
        await gate.release()
        do {
            _ = try await task.value
            XCTFail("A cancelled original entry must not construct a study.")
        } catch is CancellationError {
            // Joined, deliberately suspended work; no wall-clock or scheduler assumption.
        }
        XCTAssertNil(state.projection)
        XCTAssertFalse(state.isOpening)
    }

    func testGroupEntryUsesOriginalIndexAndActualEditorDismissalProtocol() throws {
        let captured = try source()
        let first = try question("first")
        let second = try question("second", kind: .needsStudy)
        let accepted = try input([captured], [first, second])
        let records = [record(item(id: "all"))]
        let projection = try Review(input: accepted, records: records)
        var study = try Review(input: accepted, records: records).study(
            for: projection.prepareStudy(startingAt: second.id))
        let originalIDs = study.entries.map(\.id)
        let navigation = try XCTUnwrap(study.beginNavigationIndex())
        let select = try XCTUnwrap(study.beginSelection(first.id, from: navigation))
        try select.validate(questions: accepted.questions, spaceID: "space", objectID: "document")
        XCTAssertTrue(study.accept(select))
        XCTAssertFalse(study.accept(select))
        XCTAssertEqual(study.current.id, first.id)
        XCTAssertEqual(study.entries.map(\.id), originalIDs)

        let edit = try XCTUnwrap(study.begin(.edit))
        try edit.validate(questions: accepted.questions, spaceID: "space", objectID: "document")
        XCTAssertTrue(study.accept(edit))
        XCTAssertEqual(study.phase, .dismissingReview)
        let presentationID = study.reviewID
        study.hideReview(presentationID)
        XCTAssertNil(study.admitEditor(edit), "A binding write is not actual dismissal.")
        let secondRead = try XCTUnwrap(study.reviewDidDismiss(presentationID))
        try secondRead.validate(questions: accepted.questions, spaceID: "space", objectID: "document")
        let editor = try XCTUnwrap(study.admitEditor(secondRead))
        XCTAssertEqual(editor.input.question, first)
        let refresh = try XCTUnwrap(study.editorDidDismiss(editor.id))
        var changed = first; changed.resolution = "original editor's accepted value"
        let added = try question("not captured")
        XCTAssertTrue(try study.complete(refresh, questions: [second, added, changed],
            snapshotID: UUID(), spaceID: "space", objectID: "document"))
        XCTAssertEqual(study.entries.map(\.id), originalIDs)
        XCTAssertEqual(study.current.question, changed)
        XCTAssertTrue(study.reviewIsVisible)
        XCTAssertNil(study.editorDidDismiss(editor.id))
    }

    func testGroupWorkingSetKeepsMembershipThroughOriginalStateAndRemovalRefresh() throws {
        let captured = try source()
        let first = try question("first", resolution: "retained answer")
        let second = try question("second")
        let accepted = try input([captured], [first, second])
        let records = [record(item(id: "all"))]
        let projection = try Review(input: accepted, records: records)
        var study = try Review(input: accepted, records: records).study(for: projection.prepareStudy())
        let originalIDs = study.entries.map(\.id)
        var currentQuestions = accepted.questions
        for step in 1...2 {
            let contentID = study.reviewContentID
            let action = try XCTUnwrap(study.beginStateChange(from: contentID))
            try action.validate(questions: currentQuestions, spaceID: "space", objectID: "document")
            let updated = try XCTUnwrap(study.beginStateWrite(action, at: date.addingTimeInterval(Double(step))))
            XCTAssertEqual(updated.state, step == 1 ? .resolved : .open)
            XCTAssertEqual(updated.resolution, first.resolution)
            XCTAssertEqual(study.current.question, currentQuestions[0], "Write admission is not acknowledgement.")
            let refresh = try XCTUnwrap(study.completeStateWrite(action))
            currentQuestions[0] = updated
            XCTAssertTrue(try study.complete(refresh, questions: currentQuestions + [try question("not captured")],
                snapshotID: UUID(), spaceID: "space", objectID: "document"))
            XCTAssertNil(study.completeStateWrite(action))
            XCTAssertEqual(study.entries.map(\.id), originalIDs)
            XCTAssertNotEqual(study.reviewContentID, contentID)
        }
        let entry = study.current
        let contentID = study.reviewContentID
        let removal = try XCTUnwrap(study.beginRefreshAfterRemoval(of: entry, from: contentID))
        XCTAssertEqual(study.current.question, entry.question)
        XCTAssertTrue(try study.complete(removal, questions: [second], snapshotID: UUID(),
            spaceID: "space", objectID: "document"))
        XCTAssertEqual(study.entries.map(\.id), originalIDs)
        XCTAssertTrue(study.current.isMissing)
        XCTAssertEqual(study.current.question, entry.question)
        XCTAssertEqual(study.missingCount, 1)
        XCTAssertNil(study.beginRefreshAfterRemoval(of: entry, from: contentID))
        XCTAssertNil(study.begin(.edit))
        let ticket = try XCTUnwrap(study.beginNavigationIndex())
        let select = try XCTUnwrap(study.beginSelection(second.id, from: ticket))
        try select.validate(questions: [second], spaceID: "space", objectID: "document")
        XCTAssertTrue(study.accept(select))
        XCTAssertEqual(study.current.question, second)
    }

    func testLargeGroupStudyRetainsFilteredOrderAllCaptureWitnessesAndExplicitStart() throws {
        let captures = try (0..<64).map { try source(edition: "edition-\($0)") }
        let questions = try (0..<128).map { index in
            try question(index.isMultiple(of: 5) ? "needle" : "other", block: "block-\(index)",
                kind: index.isMultiple(of: 2) ? .question : .proofToCheck,
                state: index.isMultiple(of: 3) ? .resolved : .open)
        }
        let accepted = try input(captures, questions)
        let records = [record(item(id: "all"))]
        let projection = try Review(input: accepted, records: records)
        let request = try projection.prepareStudy(query: "needle", questionKind: .question,
            includesResolved: false, sourceID: captures[63].id, startingAt: questions[110].id)
        let fresh = try Review(input: accepted, records: records)
        let study = try fresh.study(for: request)
        let expected = [10, 20, 40, 50, 70, 80, 100, 110].map { questions[$0] }

        XCTAssertEqual(study.entries.map(\.question), expected)
        XCTAssertEqual(study.current.id, questions[110].id)
        XCTAssertEqual(study.index, 7)
        XCTAssertEqual(study.position(of: questions[10].id), 0)
        XCTAssertNil(study.position(of: questions[0].id))
        XCTAssertEqual(request.input, accepted)
        XCTAssertEqual(request.input.sources.map(\.id), captures.map(\.id))
        XCTAssertEqual(projection.rows.reduce(0) { $0 + $1.matches.count }, 8192)
        XCTAssertEqual(fresh.coverage.map(\.questionCount), Array(repeating: 128, count: 64))
        XCTAssertEqual(fresh.coverage.map(\.sourceOrdinal), Array(0..<64))
        for row in fresh.filteredRows(sourceID: captures[63].id) {
            XCTAssertEqual(row.matches.map(\.sourceID), captures.map(\.id))
        }
        // Finite genuine-object correctness assertions, not a performance claim.
    }

    private actor EntryGate {
        private var continuation: CheckedContinuation<Void, Never>?
        private var entryWaiters: [CheckedContinuation<Void, Never>] = []
        private var held = false

        func hold() async {
            await withCheckedContinuation { continuation in
                self.continuation = continuation
                held = true
                let waiting = entryWaiters
                entryWaiters.removeAll()
                waiting.forEach { $0.resume() }
            }
        }

        func waitUntilHeld() async {
            if held { return }
            await withCheckedContinuation { entryWaiters.append($0) }
        }

        func release() {
            let pending = continuation
            continuation = nil
            pending?.resume()
        }
    }
}
