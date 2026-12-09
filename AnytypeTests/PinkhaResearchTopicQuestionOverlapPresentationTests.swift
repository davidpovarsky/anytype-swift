import XCTest
import PinkhaKit
import TorahInspectorCore
@testable import Anytype

@MainActor
final class PinkhaResearchTopicQuestionOverlapPresentationTests: XCTestCase {
    private typealias Presentation = PinkhaResearchTopicQuestionOverlapPresentation
    private typealias Overlap = PinkhaResearchTopicQuestionOverlap
    private typealias Review = PinkhaResearchTopicQuestions
    private let date = Date(timeIntervalSince1970: 123)

    private func item(_ ref: String, provider: String = "sefaria") -> TorahAssociationItem {
        TorahAssociationItem(kind: .ref, role: .context, providerID: provider,
            externalID: ref, canonicalKey: ref, labelHe: "מקור עברי", labelEn: "English source", createdAt: date)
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

    private func question(_ text: String, kind: PinkhaQuestionKind = .question,
                          state: PinkhaQuestionState = .open, resolution: String = "") throws -> PinkhaOpenQuestion {
        try .init(spaceID: "space", objectID: "document", blockID: UUID().uuidString,
            text: text, kind: kind, state: state, resolution: resolution, createdAt: date, updatedAt: date)
    }

    private func record(_ item: TorahAssociationItem, block: String? = nil) -> TorahStoredAssociationRecord {
        .init(location: .init(spaceId: "space", target: block.map {
            .block(objectId: "document", blockId: $0)
        } ?? .object(objectId: "document")), item: item, unknownFields: ["future": .string("retained")])
    }

    private func input(_ sources: [PinkhaCollectedSource], _ questions: [PinkhaOpenQuestion],
                       preserving original: Review.Input? = nil) throws -> Review.Input {
        try .init(sources: sources, questions: questions, group: "סוגיה", spaceID: "space", objectID: "document",
            sourceSnapshotID: original?.sourceSnapshotID ?? UUID(),
            questionSnapshotID: original?.questionSnapshotID ?? UUID())
    }

    private func common() throws -> Review {
        let sources = try ["Genesis 1:1", "Genesis 1:2", "Genesis 1:3"].map { try source($0) }
        let questions = [try question("first שאלה"), try question("second", kind: .proofToCheck, resolution: "answer")]
        return try Review(input: input(sources, questions),
                          records: sources.map { record(item($0.association.canonicalKey)) })
    }

    private func present(_ review: Review, selecting indices: [Int] = [0, 1]) -> Presentation {
        var value = Presentation()
        value.accept(review)
        _ = value.setMode(.sharedQuestions, reviewID: review.id)
        for index in indices {
            _ = value.setSelected(true, sourceID: value.sources[index].id, reviewID: review.id)
        }
        return value
    }

    func testLivePresentationStartsWithOriginalAllQuestionsModeAndCompleteChoices() throws {
        let review = try common()
        var value = Presentation()
        XCTAssertNil(value.reviewID)
        XCTAssertFalse(value.isCurrent(review.id))
        value.accept(review)
        XCTAssertTrue(value.isCurrent(review.id))
        XCTAssertEqual(value.mode, .allQuestions)
        XCTAssertTrue(value.selectedSourceIDs.isEmpty)
        XCTAssertNil(value.projection)
        XCTAssertNil(value.error)
        XCTAssertEqual(value.sources.flatMap(\.captures).map(\.source), review.input.sources)
        XCTAssertEqual(value.sources.flatMap(\.captures).map(\.ordinal), [0, 1, 2])
        XCTAssertTrue(value.visibleRows(reviewID: review.id).isEmpty)
        XCTAssertThrowsError(try value.prepareStudy(reviewID: review.id))
        XCTAssertEqual(review.filteredRows().map(\.question), review.input.questions)
    }

    func testTwoDistinctChoicesAreRequiredBeforeSharedRowsAndStudyAreAvailable() throws {
        let review = try common()
        var value = present(review, selecting: [])
        XCTAssertEqual(value.mode, .sharedQuestions)
        XCTAssertNil(value.projection)
        XCTAssertTrue(value.setSelected(true, sourceID: value.sources[0].id, reviewID: review.id))
        XCTAssertEqual(value.selectedSourceIDs.count, 1)
        XCTAssertNil(value.projection)
        XCTAssertThrowsError(try value.prepareStudy(reviewID: review.id))
        XCTAssertTrue(value.setSelected(true, sourceID: value.sources[1].id, reviewID: review.id))
        XCTAssertEqual(value.selectedSourceIDs.count, 2)
        XCTAssertEqual(value.visibleRows(reviewID: review.id).map(\.id), review.rows.map(\.id))
        XCTAssertEqual(value.projection?.sharedQuestions.first?.observedSourceCount, 2)
        XCTAssertEqual(try value.prepareStudy(reviewID: review.id).questionIDs, review.rows.map(\.id))
    }

    func testAcceptingSameReviewDoesNotClearTheUsersCurrentSelections() throws {
        let review = try common()
        var value = present(review)
        let selection = value.selectedSourceIDs
        let rows = value.visibleRows(reviewID: review.id).map(\.id)
        value.accept(review)
        XCTAssertEqual(value.selectedSourceIDs, selection)
        XCTAssertEqual(value.mode, .sharedQuestions)
        XCTAssertEqual(value.visibleRows(reviewID: review.id).map(\.id), rows)
        XCTAssertEqual(try value.prepareStudy(reviewID: review.id).input, review.input)
        XCTAssertNil(value.error)
    }

    func testReplacementReviewRetiresOldBindingsWithoutClearingNewSelections() throws {
        let old = try common(), replacement = try common()
        var value = present(old)
        let oldSource = value.sources[0].id
        value.accept(replacement)
        XCTAssertFalse(value.isCurrent(old.id))
        XCTAssertTrue(value.isCurrent(replacement.id))
        XCTAssertEqual(value.mode, .allQuestions)
        XCTAssertTrue(value.selectedSourceIDs.isEmpty)
        XCTAssertNil(value.projection)
        XCTAssertFalse(value.setMode(.sharedQuestions, reviewID: old.id))
        XCTAssertFalse(value.setSelected(true, sourceID: oldSource, reviewID: old.id))
        XCTAssertFalse(value.clear(reviewID: old.id))
        XCTAssertThrowsError(try value.prepareStudy(reviewID: old.id))
        XCTAssertTrue(value.setMode(.sharedQuestions, reviewID: replacement.id))
        for source in value.sources.prefix(2) {
            XCTAssertTrue(value.setSelected(true, sourceID: source.id, reviewID: replacement.id))
        }
        let current = value.selectedSourceIDs
        XCTAssertFalse(value.setSelected(false, sourceID: oldSource, reviewID: old.id))
        XCTAssertEqual(value.selectedSourceIDs, current)
        XCTAssertEqual(value.visibleRows(reviewID: replacement.id).map(\.id), replacement.rows.map(\.id))
    }

    func testUnknownSourceBindingCannotDamageAnAlreadyAcceptedSelection() throws {
        let review = try common()
        var value = present(review)
        let previous = value.selectedSourceIDs
        let unknown = Overlap.SourceID(providerID: "foreign", canonicalRef: "not-captured")
        XCTAssertFalse(value.setSelected(true, sourceID: unknown, reviewID: review.id))
        XCTAssertFalse(value.setSelected(false, sourceID: unknown, reviewID: review.id))
        XCTAssertEqual(value.selectedSourceIDs, previous)
        XCTAssertEqual(value.visibleRows(reviewID: review.id).map(\.id), review.rows.map(\.id))
        XCTAssertNil(value.error)
        XCTAssertEqual(value.projection?.original.id, review.id)
    }

    func testRepeatedEditionLabelsKeepCaptureIdentityWithoutInflatingSelectedSources() throws {
        let first = try source("Genesis 1:1", edition: "one")
        let other = try source("Genesis 1:2", edition: "other")
        let repeated = try source("Genesis 1:1", edition: "two")
        let q = try question("question")
        let review = try Review(input: input([first, other, repeated], [q]),
            records: [record(item("Genesis 1:1")), record(item("Genesis 1:2"))])
        var value = present(review, selecting: [0])
        XCTAssertEqual(value.sources.count, 2)
        XCTAssertEqual(value.sources[0].captures.map(\.source), [first, repeated])
        XCTAssertEqual(value.sources[0].captures.map(\.ordinal), [0, 2])
        XCTAssertEqual(value.sources[0].captures.map(\.source.sourceContext?.editionID), ["one", "two"])
        XCTAssertTrue(value.setSelected(true, sourceID: value.sources[0].id, reviewID: review.id))
        XCTAssertEqual(value.selectedSourceIDs.count, 1)
        XCTAssertNil(value.projection)
        XCTAssertTrue(value.setSelected(true, sourceID: value.sources[1].id, reviewID: review.id))
        let shared = try XCTUnwrap(value.projection)
        XCTAssertEqual(shared.evidence(for: q.id)[0].matches.map(\.sourceID), [first.id, repeated.id])
        XCTAssertEqual(shared.sharedQuestions[0].observedSourceCount, 2)
        XCTAssertEqual(value.visibleRows(reviewID: review.id)[0].matches.count, 3)
    }

    func testModeSwitchAndClearUseTheActualPresentationWithoutMutatingTheRead() throws {
        let review = try common()
        var value = present(review)
        let selection = value.selectedSourceIDs
        XCTAssertTrue(value.setMode(.allQuestions, reviewID: review.id))
        XCTAssertNil(value.projection)
        XCTAssertEqual(value.selectedSourceIDs, selection)
        XCTAssertTrue(value.visibleRows(reviewID: review.id).isEmpty)
        XCTAssertThrowsError(try value.prepareStudy(reviewID: review.id))
        XCTAssertTrue(value.setMode(.sharedQuestions, reviewID: review.id))
        XCTAssertEqual(value.visibleRows(reviewID: review.id).map(\.id), review.rows.map(\.id))
        XCTAssertTrue(value.clear(reviewID: review.id))
        XCTAssertEqual(value.mode, .allQuestions)
        XCTAssertTrue(value.selectedSourceIDs.isEmpty)
        XCTAssertNil(value.projection)
        XCTAssertNil(value.error)
        XCTAssertTrue(value.isCurrent(review.id))
        XCTAssertEqual(value.sources.flatMap(\.captures).map(\.source), review.input.sources)
        XCTAssertEqual(review.rows.map(\.question), review.input.questions)
    }

    func testViewFiltersUseOriginalQueryKindAndResolutionSemanticsWithAllMatches() throws {
        let sources = try ["Genesis 1:1", "Genesis 1:2", "Genesis 1:3"].map { try source($0) }
        let resolved = try question("needle", state: .resolved)
        let proof = try question("proof", kind: .proofToCheck, resolution: "needle")
        let open = try question("שאלה needle", resolution: "answer")
        let review = try Review(input: input(sources, [resolved, proof, open]),
                               records: sources.map { record(item($0.association.canonicalKey)) })
        let value = present(review)
        XCTAssertEqual(value.visibleRows(reviewID: review.id, query: "needle").map(\.question), [resolved, proof, open])
        let visible = value.visibleRows(reviewID: review.id, query: "needle", questionKind: .question,
                                        includesResolved: false)
        XCTAssertEqual(visible.map(\.question), [open])
        XCTAssertEqual(visible[0].matches.map(\.sourceID), sources.map(\.id))
        let request = try value.prepareStudy(reviewID: review.id, query: "needle", questionKind: .question,
                                              includesResolved: false)
        XCTAssertEqual(request.questionIDs, [open.id])
        XCTAssertEqual(request.input.questions, [resolved, proof, open])
        XCTAssertEqual(request.input.sources, sources)
        XCTAssertEqual(try review.study(for: request).current.question, open)
    }

    func testRawUnicodeAndProviderIdentitiesStaySelectableWithOriginalHebrewEnglishLabels() throws {
        let composed = "\u{00e9}", decomposed = "e\u{0301}"
        let sources = [try source(composed, provider: "p"), try source(decomposed, provider: "p"),
                       try source(composed, provider: "P")]
        let q = try question("עברית English")
        let review = try Review(input: input(sources, [q]),
            records: sources.map { record(item($0.association.canonicalKey, provider: $0.association.providerID)) })
        let value = present(review, selecting: [0, 1, 2])
        XCTAssertEqual(Set(value.sources.map(\.id)).count, 3)
        XCTAssertEqual(Set(value.sources.map(\.id.stableID)).count, 3)
        XCTAssertNotEqual(value.sources[0].id, value.sources[1].id)
        XCTAssertNotEqual(value.sources[0].id, value.sources[2].id)
        XCTAssertEqual(value.sources[0].captures[0].source.title(prefersHebrew: true), "מקור עברי")
        XCTAssertEqual(value.sources[0].captures[0].source.title(prefersHebrew: false), "English source")
        XCTAssertEqual(value.visibleRows(reviewID: review.id).map(\.question), [q])
        XCTAssertEqual(value.projection?.sharedQuestions[0].observedSourceCount, 3)
    }

    func testPartialUnavailableEmptyAndFailedReadsRemainDifferentStates() throws {
        let sources = try ["Genesis 1:1", "Genesis 1:2"].map { try source($0) }
        let q = try question("question")
        let accepted = try input(sources, [q])
        var malformed = item("Genesis 1:1")
        malformed.customMetadata = [TorahSemanticAnchorAssociation.metadataKey: "{broken"]
        let partial = try Review(input: accepted, records: [record(malformed), record(item("Genesis 1:2"))])
        var value = present(partial)
        XCTAssertNil(value.error)
        XCTAssertTrue(value.visibleRows(reviewID: partial.id).isEmpty)
        let evidence = try XCTUnwrap(value.projection).evidence(for: q.id)
        XCTAssertEqual(evidence.map(\.isObserved), [false, true])
        XCTAssertTrue(evidence[0].hasUnavailableCoverage)
        XCTAssertEqual(evidence[0].source.captures[0].coverage?.unavailableRecordCount, 1)
        let empty = try Review(input: accepted, records: [])
        value.accept(empty)
        XCTAssertTrue(value.setMode(.sharedQuestions, reviewID: empty.id))
        for source in value.sources { _ = value.setSelected(true, sourceID: source.id, reviewID: empty.id) }
        XCTAssertTrue(value.visibleRows(reviewID: empty.id).isEmpty)
        XCTAssertNil(value.error)
        XCTAssertEqual(value.sources.flatMap(\.captures).map(\.coverage?.unavailableRecordCount), [0, 0])
        var state = PinkhaResearchTopicQuestionsState()
        let read = state.begin(accepted)
        XCTAssertTrue(state.fail(read, error: PinkhaResearchError.invalidScope))
        XCTAssertNil(state.projection)
        XCTAssertNotNil(state.error)
        value.retire()
        XCTAssertNil(value.reviewID)
        XCTAssertTrue(value.sources.isEmpty)
        XCTAssertThrowsError(try value.prepareStudy(reviewID: empty.id))
    }

    func testCapturedSharedStudyRequestPreservesFullReadAndExplicitStartingQuestion() throws {
        let review = try common()
        let value = present(review)
        let last = try XCTUnwrap(review.rows.last)
        let request = try value.prepareStudy(reviewID: review.id, startingAt: last.id)
        XCTAssertEqual(request.questionIDs, review.rows.map(\.id))
        XCTAssertEqual(request.startingQuestionID, last.id)
        XCTAssertEqual(request.input, review.input)
        XCTAssertEqual(request.input.sources.count, 3)
        XCTAssertEqual(value.selectedSourceIDs.count, 2)
        XCTAssertThrowsError(try value.prepareStudy(reviewID: review.id, query: "first", startingAt: last.id))
        XCTAssertThrowsError(try value.prepareStudy(reviewID: review.id, startingAt: UUID()))
        let study = try review.study(for: request)
        XCTAssertEqual(study.entries.map(\.question), review.input.questions)
        XCTAssertEqual(study.current.id, last.id)
        XCTAssertEqual(study.index, 1)
    }

    func testUnselectedCaptureAndHiddenCanonicalPayloadStillBlockFreshStudyAdmission() throws {
        let sources = try ["Genesis 1:1", "Genesis 1:2", "Genesis 1:3"].map { try source($0) }
        let hidden = try question("hidden"), shown = try question("shown")
        let accepted = try input(sources, [hidden, shown])
        let records = sources.map { record(item($0.association.canonicalKey)) }
        let review = try Review(input: accepted, records: records)
        let value = present(review)
        let request = try value.prepareStudy(reviewID: review.id, query: "shown")
        var recordChange = records[2]; recordChange.unknownFields["hidden"] = .string("changed")
        let changedRecords = try Review(input: accepted, records: [records[0], records[1], recordChange])
        XCTAssertEqual(present(changedRecords).visibleRows(reviewID: changedRecords.id, query: "shown").map(\.id), [shown.id])
        XCTAssertThrowsError(try changedRecords.study(for: request))
        var itemChange = sources[2].association; itemChange.unknownFields["id"] = .string("shadow")
        let captureChange = try PinkhaCollectedSource(id: sources[2].id, association: itemChange,
            group: sources[2].group, collectedAt: sources[2].collectedAt)
        let changedInput = try input([sources[0], sources[1], captureChange], [hidden, shown], preserving: accepted)
        XCTAssertThrowsError(try Review(input: changedInput, records: records).study(for: request))
        var questionChange = hidden; questionChange.resolution = "new"
        let changedQuestions = try input(sources, [questionChange, shown], preserving: accepted)
        XCTAssertThrowsError(try Review(input: changedQuestions, records: records).study(for: request))
        XCTAssertEqual(try Review(input: accepted, records: records).study(for: request).current.id, shown.id)
    }

    func testRetireSynchronouslyInvalidatesSelectionAndCannotAffectLaterPresentation() throws {
        let old = try common(), replacement = try common()
        var value = present(old)
        let key = value.sources[0].id
        value.retire()
        XCTAssertNil(value.reviewID)
        XCTAssertEqual(value.mode, .allQuestions)
        XCTAssertTrue(value.sources.isEmpty)
        XCTAssertTrue(value.selectedSourceIDs.isEmpty)
        XCTAssertNil(value.projection)
        XCTAssertNil(value.error)
        XCTAssertFalse(value.setSelected(true, sourceID: key, reviewID: old.id))
        XCTAssertFalse(value.setMode(.sharedQuestions, reviewID: old.id))
        XCTAssertFalse(value.clear(reviewID: old.id))
        XCTAssertThrowsError(try value.prepareStudy(reviewID: old.id))
        value = present(replacement)
        XCTAssertFalse(value.clear(reviewID: old.id))
        XCTAssertEqual(value.selectedSourceIDs.count, 2)
        XCTAssertEqual(value.visibleRows(reviewID: replacement.id).map(\.id), replacement.rows.map(\.id))
    }

    func testHeldOriginalRereadCannotAdmitAfterRetirementOrReplacementAndIsJoined() async throws {
        let old = try common(), replacement = try common()
        for replace in [false, true] {
            let holder = Holder()
            holder.presentation = present(old)
            let read = holder.state.begin(old.input)
            XCTAssertTrue(holder.state.complete(read, projection: old))
            let selection = try holder.presentation.prepareStudy(reviewID: old.id)
            let oldAction = try holder.state.beginAction(old.rows[0])
            let gate = Gate()
            let task = Task { @MainActor in
                let fresh = await gate.read()
                guard holder.state.accepts(oldAction) else { return }
                do {
                    let study = try fresh.study(for: selection)
                    if try holder.state.completeAction(oldAction, fresh: fresh) != nil {
                        holder.admitted.append(study.id)
                    }
                } catch { XCTFail("The retired original action should be ignored: \(error)") }
            }
            await gate.entered()
            // These are the production presentation and original action objects,
            // not a fake overlap implementation or a mounted-View claim.
            holder.presentation.retire()
            holder.state.discard()
            if replace {
                holder.presentation = present(replacement)
                let newRead = holder.state.begin(replacement.input)
                XCTAssertTrue(holder.state.complete(newRead, projection: replacement))
            }
            await gate.release(old)
            await task.value
            XCTAssertTrue(holder.admitted.isEmpty)
            XCTAssertFalse(holder.state.isOpening)
            XCTAssertEqual(holder.presentation.isCurrent(replacement.id), replace)
            XCTAssertTrue(holder.presentation.visibleRows(reviewID: old.id).isEmpty)
            XCTAssertNil(holder.state.error)
        }
    }

    func testDeselectingRebuildsActualIntersectionAndFallsBackToTwoSourceGuidance() throws {
        let sources = try ["Genesis 1:1", "Genesis 1:2", "Genesis 1:3"].map { try source($0) }
        let first = try question("first"), second = try question("second")
        let review = try Review(input: input(sources, [first, second]),
            records: [record(item("Genesis 1:1")), record(item("Genesis 1:2")),
                      record(item("Genesis 1:3"), block: second.blockID)])
        var value = present(review, selecting: [0, 1])
        XCTAssertEqual(value.visibleRows(reviewID: review.id).map(\.id), [first.id, second.id])
        XCTAssertTrue(value.setSelected(true, sourceID: value.sources[2].id, reviewID: review.id))
        XCTAssertEqual(value.visibleRows(reviewID: review.id).map(\.id), [second.id])
        XCTAssertEqual(try value.prepareStudy(reviewID: review.id).questionIDs, [second.id])
        XCTAssertTrue(value.setSelected(false, sourceID: value.sources[2].id, reviewID: review.id))
        XCTAssertEqual(value.visibleRows(reviewID: review.id).map(\.id), [first.id, second.id])
        XCTAssertTrue(value.setSelected(false, sourceID: value.sources[1].id, reviewID: review.id))
        XCTAssertEqual(value.selectedSourceIDs.count, 1)
        XCTAssertNil(value.projection)
        XCTAssertNil(value.error)
        XCTAssertThrowsError(try value.prepareStudy(reviewID: review.id))
        XCTAssertEqual(review.rows.map(\.id), [first.id, second.id])
    }

    func testSharedEntryUsesOriginalOnceOnlyActionAndActualEditorDismissalHandshake() throws {
        let review = try common()
        let value = present(review)
        let request = try value.prepareStudy(reviewID: review.id)
        var entryState = PinkhaResearchTopicQuestionsState()
        let read = entryState.begin(review.input)
        XCTAssertTrue(entryState.complete(read, projection: review))
        let action = try entryState.beginAction(review.rows[0])
        XCTAssertThrowsError(try entryState.beginAction(review.rows[0]))
        var study = try review.study(for: request)
        XCTAssertEqual(try entryState.completeAction(action, fresh: review), review.rows[0].question)
        XCTAssertNil(try entryState.completeAction(action, fresh: review))
        let originalIDs = study.entries.map(\.id)
        let presentationID = study.reviewID
        let edit = try XCTUnwrap(study.begin(.edit))
        try edit.validate(questions: review.input.questions, spaceID: "space", objectID: "document")
        XCTAssertTrue(study.accept(edit))
        study.hideReview(presentationID)
        XCTAssertNil(study.admitEditor(edit), "A binding update is not the actual dismissal callback.")
        let secondRead = try XCTUnwrap(study.reviewDidDismiss(presentationID))
        try secondRead.validate(questions: review.input.questions, spaceID: "space", objectID: "document")
        let editor = try XCTUnwrap(study.admitEditor(secondRead))
        XCTAssertEqual(editor.input.question, review.rows[0].question)
        XCTAssertNil(study.reviewDidDismiss(presentationID))
        let refresh = try XCTUnwrap(study.editorDidDismiss(editor.id))
        var changed = review.rows[0].question; changed.resolution = "accepted update"
        let added = try question("not captured")
        XCTAssertTrue(try study.complete(refresh, questions: [review.rows[1].question, added, changed],
            snapshotID: UUID(), spaceID: "space", objectID: "document"))
        XCTAssertEqual(study.entries.map(\.id), originalIDs)
        XCTAssertEqual(study.current.question, changed)
        XCTAssertNil(study.position(of: added.id))
        XCTAssertNil(study.editorDidDismiss(editor.id))
    }

    private final class Holder {
        var presentation = Presentation()
        var state = PinkhaResearchTopicQuestionsState()
        var admitted: [UUID] = []
    }

    private actor Gate {
        private var continuation: CheckedContinuation<Review, Never>?
        private var entry: CheckedContinuation<Void, Never>?
        private var isHeld = false

        func read() async -> Review {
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

        func release(_ value: Review) {
            let pending = continuation
            continuation = nil
            pending?.resume(returning: value)
        }
    }
}
