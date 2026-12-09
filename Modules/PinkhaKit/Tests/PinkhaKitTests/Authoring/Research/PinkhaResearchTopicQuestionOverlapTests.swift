import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

final class PinkhaResearchTopicQuestionOverlapTests: XCTestCase {
    private typealias Review = PinkhaResearchTopicQuestions
    private typealias Overlap = PinkhaResearchTopicQuestionOverlap
    private let date = Date(timeIntervalSince1970: 123)

    private func item(_ ref: String, id: String = UUID().uuidString,
                      provider: String = "sefaria") -> TorahAssociationItem {
        var value = TorahAssociationItem(kind: .ref, role: .context, providerID: provider,
            externalID: ref, canonicalKey: ref, labelHe: "מקור", labelEn: "Source", createdAt: date)
        value.id = id
        return value
    }

    private func source(_ ref: String, provider: String = "sefaria",
                        edition: String? = nil) throws -> PinkhaCollectedSource {
        let context = edition.map {
            TorahSourceReference(providerID: provider, stableBookID: "Genesis", editionID: $0,
                profileID: "profile", generationID: "generation", canonicalRef: ref, sectionRef: "Genesis 1")
        }
        return try .init(association: item(ref, provider: provider), group: "סוגיה",
                         collectedAt: date, sourceContext: context)
    }

    private func replacing(_ source: PinkhaCollectedSource, item: TorahAssociationItem? = nil,
                           collectedAt: Date? = nil) throws -> PinkhaCollectedSource {
        try .init(id: source.id, association: item ?? source.association, excerpt: source.excerpt,
            permitsExcerptRetention: source.excerpt != nil, group: source.group,
            collectedAt: collectedAt ?? source.collectedAt, sourceContext: source.sourceContext)
    }

    private func question(_ text: String, block: String = UUID().uuidString,
                          kind: PinkhaQuestionKind = .question, state: PinkhaQuestionState = .open,
                          resolution: String = "", anchor: PinkhaSemanticTextAnchor? = nil) throws -> PinkhaOpenQuestion {
        try .init(spaceID: "space", objectID: "document", blockID: block, anchor: anchor,
                  text: text, kind: kind, state: state, resolution: resolution,
                  createdAt: date, updatedAt: date)
    }

    private func record(_ item: TorahAssociationItem, block: String? = nil) -> TorahStoredAssociationRecord {
        .init(location: .init(spaceId: "space", target: block.map {
            .block(objectId: "document", blockId: $0)
        } ?? .object(objectId: "document")), item: item, unknownFields: ["future-record": .string("retained")])
    }

    private func input(_ sources: [PinkhaCollectedSource], _ questions: [PinkhaOpenQuestion],
                       preserving original: Review.Input? = nil,
                       sourceGeneration: UUID? = nil, questionGeneration: UUID? = nil) throws -> Review.Input {
        try .init(sources: sources, questions: questions, group: "סוגיה",
            spaceID: "space", objectID: "document",
            sourceSnapshotID: sourceGeneration ?? original?.sourceSnapshotID ?? UUID(),
            questionSnapshotID: questionGeneration ?? original?.questionSnapshotID ?? UUID())
    }

    private func overlap(_ review: Review, indices: [Int] = [0, 1]) throws -> Overlap {
        let choices = Overlap.sources(in: review)
        return try .init(original: review, selectedSourceIDs: Set(indices.map { choices[$0].id }))
    }

    func testTwoAndThreeSourceIntersectionKeepsOriginalOrderAndFullMatches() throws {
        let sources = try ["Genesis 1:1", "Genesis 1:2", "Genesis 1:3"].map { try source($0) }
        let a = try question("A"), b = try question("B"), c = try question("C")
        let records = [record(item("Genesis 1:1")),
            record(item("Genesis 1:2"), block: a.blockID), record(item("Genesis 1:2"), block: b.blockID),
            record(item("Genesis 1:3"), block: b.blockID)]
        let accepted = try input(sources, [c, b, a])
        let review = try Review(input: accepted, records: records)
        let two = try overlap(review)
        XCTAssertEqual(two.questions.map(\.id), [c.id, b.id, a.id])
        XCTAssertEqual(two.sharedQuestions.map(\.id), [b.id, a.id])
        XCTAssertEqual(two.filteredRows().map(\.question), [b, a])
        XCTAssertEqual(two.evidence(for: c.id).map(\.isObserved), [true, false])
        XCTAssertEqual(two.filteredRows()[0].matches.map(\.sourceID), sources.map(\.id))
        let three = try overlap(review, indices: [2, 0, 1])
        XCTAssertEqual(three.selectedSources.map(\.id), Overlap.sources(in: review).map(\.id))
        XCTAssertEqual(three.filteredRows().map(\.question), [b])
        let request = try two.prepareStudy(startingAt: a.id)
        XCTAssertEqual(request.questionIDs, [b.id, a.id])
        XCTAssertEqual(request.input, accepted)
        let study = try Review(input: accepted, records: records).study(for: request)
        XCTAssertEqual(study.entries.map(\.question), [b, a])
        XCTAssertEqual(study.current.id, a.id)
        XCTAssertEqual(study.index, 1)
    }

    func testRepeatedCaptureEditionsCountOnceAndRetainEveryPayloadAndOrdinal() throws {
        let first = try source("Genesis 1:1", edition: "one")
        let other = try source("Genesis 1:2", edition: "other")
        let repeated = try source("Genesis 1:1", edition: "two")
        let q = try question("shared")
        let review = try Review(input: input([first, other, repeated], [q]),
            records: [record(item("Genesis 1:1")), record(item("Genesis 1:2"))])
        let choices = Overlap.sources(in: review)
        XCTAssertEqual(choices.count, 2)
        XCTAssertEqual(choices[0].captures.map(\.source), [first, repeated])
        XCTAssertEqual(choices[0].captures.map(\.ordinal), [0, 2])
        XCTAssertEqual(choices[0].captures.map(\.coverage?.sourceID), [first.id, repeated.id])
        XCTAssertEqual(choices[0].captures.map(\.source.sourceContext?.editionID), ["one", "two"])
        XCTAssertThrowsError(try Overlap(original: review, selectedSourceIDs: [choices[0].id]))
        let shared = try overlap(review)
        XCTAssertEqual(shared.sharedQuestions[0].observedSourceCount, 2)
        XCTAssertEqual(shared.evidence(for: q.id)[0].matches.map(\.sourceID), [first.id, repeated.id])
        XCTAssertEqual(shared.evidence(for: q.id)[0].matches.map(\.sourceOrdinal), [0, 2])
        XCTAssertEqual(shared.filteredRows()[0].matches.count, 3)
    }

    func testRawUnicodeCaseAndSeparatedComponentsDoNotCollapseCanonicalChoices() throws {
        let composed = "\u{00e9}", decomposed = "e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        let sources = [
            try source(composed, provider: "p"), try source(decomposed, provider: "p"),
            try source(composed, provider: "P"), try source("c", provider: "a:b"),
            try source("b:c", provider: "a")]
        let q = try question("שאלה Hebrew English")
        let records = sources.map { record(item($0.association.canonicalKey, provider: $0.association.providerID)) }
        let review = try Review(input: input(sources, [q]), records: records)
        let choices = Overlap.sources(in: review)
        XCTAssertEqual(Set(choices.map(\.id)).count, 5)
        XCTAssertEqual(Set(choices.map(\.id.stableID)).count, 5)
        XCTAssertEqual(choices[0].id.referenceBytes, Data(composed.utf8))
        XCTAssertEqual(choices[1].id.referenceBytes, Data(decomposed.utf8))
        XCTAssertNotEqual(choices[0].id, choices[1].id)
        XCTAssertNotEqual(choices[0].id, choices[2].id)
        XCTAssertNotEqual(choices[3].id, choices[4].id)
        XCTAssertEqual(try overlap(review, indices: [0, 1, 2, 3, 4]).filteredRows().map(\.id), [q.id])
    }

    func testSameReferenceDifferentProvidersRequiresBothActualObservations() throws {
        let sources = [try source("same", provider: "one"), try source("same", provider: "two")]
        let q = try question("question")
        let accepted = try input(sources, [q])
        let first = record(item("same", provider: "one"))
        let partial = try overlap(Review(input: accepted, records: [first]))
        XCTAssertEqual(partial.questions.map(\.id), [q.id])
        XCTAssertEqual(partial.evidence(for: q.id).map(\.isObserved), [true, false])
        XCTAssertTrue(partial.sharedQuestions.isEmpty)
        XCTAssertThrowsError(try partial.prepareStudy())
        let both = try overlap(Review(input: accepted, records: [first, record(item("same", provider: "two"))]))
        XCTAssertEqual(both.filteredRows().map(\.id), [q.id])
        XCTAssertEqual(both.sharedQuestions[0].observedSourceCount, 2)
    }

    func testOriginalDocumentBlockAndSemanticScopesAreNotPromotedToDirectLinks() throws {
        let sources = try ["Genesis 1:1", "Genesis 1:2"].map { try source($0) }
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let marked = try question("marked", anchor: anchor), ordinary = try question("ordinary")
        let location = TorahAssociationLocation(spaceId: "space", target: .object(objectId: "document"))
        let semantic = try TorahSemanticAnchorAssociation(anchor: anchor)
            .attaching(to: item("Genesis 1:2"), location: location)
        let review = try Review(input: input(sources, [ordinary, marked]),
            records: [record(item("Genesis 1:1")), record(item("Genesis 1:1"), block: marked.blockID), record(semantic)])
        let shared = try overlap(review)
        XCTAssertEqual(shared.filteredRows().map(\.id), [marked.id])
        XCTAssertEqual(shared.evidence(for: marked.id)[0].matches.map(\.scopes), [[.document, .block]])
        XCTAssertEqual(shared.evidence(for: marked.id)[1].matches.map(\.scopes), [[.excerpt]])
        XCTAssertEqual(shared.evidence(for: ordinary.id)[0].matches.map(\.scopes), [[.document]])
        XCTAssertFalse(shared.evidence(for: ordinary.id)[1].isObserved)
        XCTAssertEqual(try review.question(for: shared.filteredRows()[0]), marked)
    }

    func testAllAssociationKindsStillContributeToCanonicalCollisionRefusal() throws {
        let sources = try ["Genesis 1:1", "Genesis 1:2"].map { try source($0) }
        let q = try question("question")
        let collided = item("Genesis 1:1", id: "same-storage")
        var topic = collided; topic.kind = .topic
        let records = [record(collided), record(topic), record(item("Genesis 1:2"))]
        let review = try Review(input: input(sources, [q]), records: records)
        let shared = try overlap(review)
        XCTAssertEqual(review.coverage.map(\.unavailableRecordCount), [1, 0])
        XCTAssertEqual(shared.evidence(for: q.id).map(\.isObserved), [false, true])
        XCTAssertTrue(shared.evidence(for: q.id)[0].hasUnavailableCoverage)
        XCTAssertTrue(shared.filteredRows().isEmpty)
        let healthy = try overlap(Review(input: review.input, records: records + [record(item("Genesis 1:1"))]))
        XCTAssertEqual(healthy.filteredRows().map(\.id), [q.id])
        XCTAssertEqual(healthy.evidence(for: q.id)[0].source.captures[0].coverage?.unavailableRecordCount, 1)
    }

    func testMalformedAndFutureLinksRetainPerCaptureCoverageWithoutSummedClaims() throws {
        let first = try source("Genesis 1:1"), again = try source("Genesis 1:1", edition: "again")
        let other = try source("Genesis 1:2"), q = try question("question")
        var malformed = item("Genesis 1:1")
        malformed.customMetadata = [TorahSemanticAnchorAssociation.metadataKey: "{broken"]
        var future = item("Genesis 1:1")
        future.customMetadata = [TorahSemanticAnchorAssociation.metadataKey: "{\"version\":99,\"marker\":\"future\"}"]
        let accepted = try input([first, other, again], [q])
        let records = [record(malformed), record(future), record(item("Genesis 1:1")), record(item("Genesis 1:2"))]
        let partial = try overlap(Review(input: accepted, records: records))
        XCTAssertEqual(partial.filteredRows().map(\.id), [q.id])
        XCTAssertEqual(partial.evidence(for: q.id)[0].source.captures.map(\.coverage?.unavailableRecordCount), [2, 2])
        XCTAssertEqual(partial.sharedQuestions[0].observedSourceCount, 2)
        XCTAssertTrue(partial.evidence(for: q.id)[0].hasUnavailableCoverage)
        let unavailable = try overlap(Review(input: accepted, records: Array(records.prefix(2)) + [records[3]]))
        XCTAssertTrue(unavailable.sharedQuestions.isEmpty)
        XCTAssertTrue(unavailable.evidence(for: q.id)[0].hasUnavailableCoverage)
        let returnedEmpty = try overlap(Review(input: accepted, records: []))
        XCTAssertTrue(returnedEmpty.questions.isEmpty)
        XCTAssertEqual(returnedEmpty.selectedSources.flatMap(\.captures).map(\.coverage?.unavailableRecordCount), [0, 0, 0])
        XCTAssertThrowsError(try returnedEmpty.prepareStudy())
    }

    func testUnknownSelectionsAndEmptyOrSingleSelectionCannotConstructStudy() throws {
        let sources = try ["Genesis 1:1", "Genesis 1:2"].map { try source($0) }
        let review = try Review(input: input(sources, [question("question")]),
            records: [record(item("Genesis 1:1")), record(item("Genesis 1:2"))])
        let choices = Overlap.sources(in: review)
        let unknown = Overlap.SourceID(providerID: "other", canonicalRef: "missing")
        let invalid: [Set<Overlap.SourceID>] = [[], [choices[0].id], [choices[0].id, unknown],
                                               [choices[0].id, choices[1].id, unknown]]
        for selected in invalid {
            XCTAssertThrowsError(try Overlap(original: review, selectedSourceIDs: selected))
        }
        XCTAssertEqual(try overlap(review).selectedSources.count, 2)
        let empty = try Review(input: input(sources, []), records: [])
        XCTAssertTrue(try overlap(empty).filteredRows().isEmpty)
        XCTAssertThrowsError(try overlap(empty).prepareStudy())
    }

    func testOriginalQueryKindAndOpenFiltersComposeWithoutTrimmingHiddenMatches() throws {
        let sources = try ["Genesis 1:1", "Genesis 1:2", "Genesis 1:3"].map { try source($0) }
        let open = try question("שאלה needle", kind: .question)
        let resolved = try question("needle", kind: .question, state: .resolved, resolution: "answer")
        let proof = try question("other", kind: .proofToCheck, resolution: "needle")
        let accepted = try input(sources, [proof, resolved, open])
        let review = try Review(input: accepted, records: sources.map { record(item($0.association.canonicalKey)) })
        let shared = try overlap(review)
        XCTAssertEqual(shared.filteredRows(query: "needle").map(\.question), [proof, resolved, open])
        XCTAssertEqual(shared.filteredRows(query: "needle", questionKind: .question).map(\.question), [resolved, open])
        let visible = shared.filteredRows(query: "needle", questionKind: .question, includesResolved: false)
        XCTAssertEqual(visible.map(\.question), [open])
        XCTAssertEqual(visible[0].matches.map(\.sourceID), sources.map(\.id))
        XCTAssertEqual(shared.evidence(for: open.id).count, 2)
        let request = try shared.prepareStudy(query: "needle", questionKind: .question, includesResolved: false)
        XCTAssertEqual(request.questionIDs, [open.id])
        XCTAssertEqual(request.input.questions, [proof, resolved, open])
        XCTAssertEqual(request.input.sources, sources)
        XCTAssertEqual(try review.study(for: request).entries.map(\.question), [open])
    }

    func testHiddenQuestionPayloadOrderMembershipAndBothGenerationsRemainAuthority() throws {
        let sources = try ["Genesis 1:1", "Genesis 1:2"].map { try source($0) }
        let hidden = try question("hidden", kind: .proofToCheck, state: .resolved)
        let shown = try question("visible")
        let accepted = try input(sources, [hidden, shown])
        let records = sources.map { record(item($0.association.canonicalKey)) }
        let original = try Review(input: accepted, records: records)
        let request = try overlap(original).prepareStudy(query: "visible")
        var changed = hidden; changed.resolution = "changed hidden payload"
        let altered: [Review.Input] = [
            try input(sources, [changed, shown], preserving: accepted),
            try input(sources, [shown, hidden], preserving: accepted),
            try input(sources, [shown], preserving: accepted),
            try input(sources, [hidden, shown, question("new")], preserving: accepted),
            try input(sources, [hidden, shown], preserving: accepted, sourceGeneration: UUID()),
            try input(sources, [hidden, shown], preserving: accepted, questionGeneration: UUID())]
        for currentInput in altered {
            let current = try Review(input: currentInput, records: records)
            XCTAssertEqual(try overlap(current).filteredRows(query: "visible").map(\.id), [shown.id])
            XCTAssertThrowsError(try current.study(for: request))
        }
        XCTAssertEqual(try Review(input: accepted, records: records).study(for: request).current.question, shown)
    }

    func testUnselectedCaptureUnknownFieldsOrderAndExactDateBitsRetireSharedRequest() throws {
        let a = try source("Genesis 1:1"), b = try source("Genesis 1:2"), hidden = try source("Genesis 1:3")
        let q = try question("shared")
        let zero = try replacing(hidden, collectedAt: Date(timeIntervalSinceReferenceDate: 0.0))
        let sources = [a, b, zero]
        let accepted = try input(sources, [q])
        let records = sources.map { record(item($0.association.canonicalKey)) }
        let review = try Review(input: accepted, records: records)
        let request = try overlap(review).prepareStudy()
        var shadowItem = hidden.association; shadowItem.unknownFields["id"] = .string("retained-shadow")
        let shadow = try replacing(zero, item: shadowItem)
        let negative = try replacing(zero, collectedAt: Date(timeIntervalSinceReferenceDate: -0.0))
        XCTAssertNotEqual(zero.collectedAt.timeIntervalSinceReferenceDate.bitPattern,
                          negative.collectedAt.timeIntervalSinceReferenceDate.bitPattern)
        for captures in [[a, b, shadow], [a, b, negative], [a, b], [b, a, zero]] {
            let current = try Review(input: input(captures, [q], preserving: accepted), records: records)
            XCTAssertEqual(try overlap(current).filteredRows().map(\.id), [q.id])
            XCTAssertThrowsError(try current.study(for: request))
        }
        XCTAssertEqual(request.input.sources.map(\.id), sources.map(\.id))
        XCTAssertEqual(try review.study(for: request).current.id, q.id)
    }

    func testCompleteHiddenOrderedCanonicalWitnessAndCoverageCannotBeReducedToSharedRows() throws {
        let sources = try ["Genesis 1:1", "Genesis 1:2", "Genesis 1:3"].map { try source($0) }
        let q = try question("shared")
        let accepted = try input(sources, [q])
        let records = sources.map { record(item($0.association.canonicalKey)) }
        let review = try Review(input: accepted, records: records)
        let request = try overlap(review).prepareStudy()
        var hidden = records[2]; hidden.unknownFields["future-hidden"] = .string("new")
        var malformed = item("Genesis 1:3")
        malformed.customMetadata = [TorahSemanticAnchorAssociation.metadataKey: "{broken"]
        let variants = [
            [records[0], records[1], hidden],
            [records[1], records[0], records[2]],
            Array(records.prefix(2)),
            records + [record(malformed)]]
        for currentRecords in variants {
            let current = try Review(input: accepted, records: currentRecords)
            XCTAssertEqual(try overlap(current).filteredRows().map(\.id), [q.id])
            XCTAssertThrowsError(try current.study(for: request))
        }
        XCTAssertEqual(try review.study(for: request).entries.map(\.id), [q.id])
    }

    func testStartMustBelongToTheExactDisplayedSharedSelection() throws {
        let sources = try ["Genesis 1:1", "Genesis 1:2"].map { try source($0) }
        let one = try question("one"), two = try question("two"), unshared = try question("outside")
        let accepted = try input(sources, [two, unshared, one])
        let records = [record(item("Genesis 1:1")), record(item("Genesis 1:2"), block: one.blockID),
                       record(item("Genesis 1:2"), block: two.blockID)]
        let review = try Review(input: accepted, records: records)
        let shared = try overlap(review)
        XCTAssertThrowsError(try shared.prepareStudy(startingAt: unshared.id))
        XCTAssertThrowsError(try shared.prepareStudy(query: "one", startingAt: two.id))
        XCTAssertThrowsError(try shared.prepareStudy(query: "missing"))
        XCTAssertThrowsError(try shared.prepareStudy(startingAt: UUID()))
        let request = try shared.prepareStudy(startingAt: one.id)
        XCTAssertEqual(request.questionIDs, [two.id, one.id])
        XCTAssertEqual(try review.study(for: request).index, 1)
        XCTAssertEqual(try shared.prepareStudy().startingQuestionID, two.id)
    }

    func testOriginalActionIsOneUseAndCancelledSharedConstructionCannotAdmitStudy() async throws {
        let sources = try ["Genesis 1:1", "Genesis 1:2"].map { try source($0) }
        let q = try question("shared")
        let accepted = try input(sources, [q])
        let records = sources.map { record(item($0.association.canonicalKey)) }
        let review = try Review(input: accepted, records: records)
        let shared = try overlap(review), request = try shared.prepareStudy()
        var state = PinkhaResearchTopicQuestionsState()
        let read = state.begin(accepted)
        XCTAssertTrue(state.complete(read, projection: review))
        let row = try XCTUnwrap(shared.filteredRows().first)
        let action = try state.beginAction(row)
        XCTAssertThrowsError(try state.beginAction(row))
        let fresh = try Review(input: accepted, records: records)
        XCTAssertEqual(try fresh.study(for: request).current.id, q.id)
        XCTAssertEqual(try state.completeAction(action, fresh: fresh), q)
        XCTAssertNil(try state.completeAction(action, fresh: fresh))
        let late = try state.beginAction(row)
        state.discard()
        XCTAssertNil(try state.completeAction(late, fresh: fresh))
        let gate = Gate()
        let selection = Set(Overlap.sources(in: review).map(\.id))
        let task = Task.detached {
            await gate.hold()
            do {
                _ = try Overlap(original: review, selectedSourceIDs: selection).prepareStudy()
                return false
            } catch is CancellationError { return true }
            catch { return false }
        }
        await gate.entered()
        task.cancel()
        await gate.release()
        let cancelled = await task.value
        XCTAssertTrue(cancelled)
        XCTAssertNil(state.projection)
        XCTAssertFalse(state.isOpening)
    }

    func testCapturedSharedStudyUsesOriginalAcknowledgedStateAndMissingEntryRefresh() throws {
        let sources = try ["Genesis 1:1", "Genesis 1:2"].map { try source($0) }
        let first = try question("first", resolution: "retained answer"), second = try question("second")
        let accepted = try input(sources, [first, second])
        let records = sources.map { record(item($0.association.canonicalKey)) }
        let review = try Review(input: accepted, records: records)
        var study = try review.study(for: overlap(review).prepareStudy())
        let originalIDs = study.entries.map(\.id)
        let contentID = study.reviewContentID
        let change = try XCTUnwrap(study.beginStateChange(from: contentID))
        try change.validate(questions: [first, second], spaceID: "space", objectID: "document")
        let updated = try XCTUnwrap(study.beginStateWrite(change, at: date.addingTimeInterval(1)))
        XCTAssertEqual(updated.state, .resolved)
        XCTAssertEqual(updated.resolution, first.resolution)
        XCTAssertEqual(study.current.question, first)
        let refresh = try XCTUnwrap(study.completeStateWrite(change))
        let added = try question("not captured")
        XCTAssertTrue(try study.complete(refresh, questions: [second, added, updated], snapshotID: UUID(),
                                        spaceID: "space", objectID: "document"))
        XCTAssertEqual(study.entries.map(\.id), originalIDs)
        XCTAssertEqual(study.current.question, updated)
        XCTAssertNil(study.completeStateWrite(change))
        let removed = study.current, removalID = study.reviewContentID
        let removal = try XCTUnwrap(study.beginRefreshAfterRemoval(of: removed, from: removalID))
        XCTAssertTrue(try study.complete(removal, questions: [second], snapshotID: UUID(),
                                        spaceID: "space", objectID: "document"))
        XCTAssertEqual(study.entries.map(\.id), originalIDs)
        XCTAssertTrue(study.current.isMissing)
        XCTAssertEqual(study.current.question, updated)
        XCTAssertEqual(study.missingCount, 1)
        XCTAssertNil(study.beginRefreshAfterRemoval(of: removed, from: removalID))
        XCTAssertNil(study.begin(.edit))
        let index = try XCTUnwrap(study.beginNavigationIndex())
        let move = try XCTUnwrap(study.beginSelection(second.id, from: index))
        try move.validate(questions: [second], spaceID: "space", objectID: "document")
        XCTAssertTrue(study.accept(move))
        XCTAssertEqual(study.current.question, second)
        XCTAssertNil(study.position(of: added.id))
    }

    func testFiniteLargeOriginalGroupKeepsExactSharedResultsAndEveryCaptureWitness() throws {
        let sources = try (0..<12).flatMap { index -> [PinkhaCollectedSource] in
            try (0..<4).map { try source("Genesis 1:\(index + 1)", edition: "edition-\($0)") }
        }
        let questions = try (0..<96).map { try question("question-\($0)", block: "block-\($0)",
            state: $0.isMultiple(of: 3) ? .resolved : .open) }
        var records: [TorahStoredAssociationRecord] = []
        for sourceIndex in 0..<12 {
            for questionIndex in 0..<96 where sourceIndex < 2 || questionIndex.isMultiple(of: sourceIndex) {
                records.append(record(item("Genesis 1:\(sourceIndex + 1)"), block: questions[questionIndex].blockID))
            }
        }
        let review = try Review(input: input(sources, questions), records: records)
        let shared = try overlap(review, indices: [0, 1, 2, 3])
        let expected = (0..<96).filter { $0.isMultiple(of: 2) && $0.isMultiple(of: 3) }.map { questions[$0] }
        XCTAssertEqual(shared.filteredRows().map(\.question), expected)
        XCTAssertEqual(shared.selectedSources.count, 4)
        XCTAssertEqual(shared.selectedSources.flatMap(\.captures).count, 16)
        XCTAssertEqual(shared.original.input.sources.count, 48)
        let start = try XCTUnwrap(expected.last)
        let request = try shared.prepareStudy(startingAt: start.id)
        let study = try Review(input: review.input, records: records).study(for: request)
        XCTAssertEqual(study.entries.map(\.question), expected)
        XCTAssertEqual(study.current.id, start.id)
        XCTAssertEqual(request.input.sources.map(\.id), sources.map(\.id))
        for row in shared.filteredRows() {
            XCTAssertEqual(shared.evidence(for: row.id).map(\.matches.count), [4, 4, 4, 4])
            XCTAssertGreaterThanOrEqual(row.matches.count, 16)
        }
        // Finite correctness over the genuine resolver; no timing or memory claim.
    }

    private actor Gate {
        private var continuation: CheckedContinuation<Void, Never>?
        private var entry: CheckedContinuation<Void, Never>?
        private var isHeld = false

        func hold() async {
            await withCheckedContinuation {
                continuation = $0
                isHeld = true
                entry?.resume()
                entry = nil
            }
        }

        func entered() async {
            if isHeld { return }
            await withCheckedContinuation { entry = $0 }
        }

        func release() {
            let pending = continuation
            continuation = nil
            pending?.resume()
        }
    }
}
