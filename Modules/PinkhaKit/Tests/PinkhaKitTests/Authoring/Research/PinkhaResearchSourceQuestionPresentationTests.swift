import Dispatch
import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

final class PinkhaResearchSourceQuestionPresentationTests: XCTestCase {
    private let date = Date(timeIntervalSince1970: 100)

    private func source() throws -> PinkhaCollectedSource {
        var item = TorahAssociationItem(kind: .ref, role: .context, providerID: "sefaria",
            externalID: "Genesis 1:1", canonicalKey: "Genesis 1:1",
            labelHe: "בראשית א:א", labelEn: "Genesis 1:1", createdAt: date)
        item.id = "original-source"
        return try .init(association: item, group: "סוגיה", collectedAt: date)
    }

    private func question(_ index: Int = 0, space: String = "space",
                          object: String = "document") throws -> PinkhaOpenQuestion {
        try .init(spaceID: space, objectID: object, blockID: "block-\(index)",
            text: "קושיה \(index): \u{00e9}", kind: .needsStudy,
            resolution: "תירוץ שמור", createdAt: date, updatedAt: date)
    }

    private func input(_ source: PinkhaCollectedSource, questions: [PinkhaOpenQuestion],
                       space: String = "space", object: String = "document",
                       snapshot: UUID = UUID()) throws -> PinkhaResearchSourceQuestions.Input {
        try .init(source: source, questions: questions, spaceID: space, objectID: object,
                  questionSnapshotID: snapshot)
    }

    private func projection(_ input: PinkhaResearchSourceQuestions.Input) -> PinkhaResearchSourceQuestions {
        .init(input: input, records: [.init(
            location: .init(spaceId: input.spaceID, target: .object(objectId: input.objectID)),
            item: input.source.association)])
    }

    func testPresentationRequiresAcceptedGenerationAndByteExactSpaceAndObject() throws {
        let composed = "\u{00e9}", decomposed = "e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        let read = try input(source(), questions: [question(space: composed, object: composed)],
                             space: composed, object: composed)
        XCTAssertNoThrow(try read.validatePresentationSnapshot(
            spaceID: composed, objectID: composed, questionSnapshotID: read.questionSnapshotID))
        for (space, object) in [(decomposed, composed), (composed, decomposed), ("", composed), (composed, "")] {
            XCTAssertThrowsError(try read.validatePresentationSnapshot(
                spaceID: space, objectID: object, questionSnapshotID: read.questionSnapshotID)) {
                XCTAssertEqual($0 as? PinkhaResearchError, .invalidScope)
            }
        }
        let snapshots: [UUID?] = [nil, UUID()]
        for snapshot in snapshots {
            XCTAssertThrowsError(try read.validatePresentationSnapshot(
                spaceID: composed, objectID: composed, questionSnapshotID: snapshot)) {
                XCTAssertEqual($0 as? PinkhaResearchError, .missingItem)
            }
        }
    }

    func testRetiredAndReplacedSnapshotsCannotPresentPreviouslyAcceptedRows() throws {
        let first = try input(source(), questions: [question()])
        let accepted = projection(first)
        var load = PinkhaResearchSourceQuestionsLoadState()
        let request = load.begin(first)
        XCTAssertTrue(load.complete(request, projection: accepted))
        XCTAssertEqual(load.projection?.rows.map(\.question), first.questions)
        XCTAssertNoThrow(try first.validatePresentationSnapshot(
            spaceID: "space", objectID: "document", questionSnapshotID: first.questionSnapshotID))

        // A retained load still contains rows after the model retires its key.
        // Neither a pending reload nor a failed/uncertain write may present them.
        XCTAssertThrowsError(try first.validatePresentationSnapshot(
            spaceID: "space", objectID: "document", questionSnapshotID: nil))
        let reloaded = try input(first.source, questions: first.questions)
        XCTAssertThrowsError(try first.validatePresentationSnapshot(
            spaceID: "space", objectID: "document", questionSnapshotID: reloaded.questionSnapshotID))
        let fresh = load.begin(reloaded)
        XCTAssertNil(load.projection)
        XCTAssertFalse(load.complete(request, projection: accepted))
        XCTAssertTrue(load.complete(fresh, projection: projection(reloaded)))
        XCTAssertNoThrow(try reloaded.validatePresentationSnapshot(
            spaceID: "space", objectID: "document", questionSnapshotID: reloaded.questionSnapshotID))
        XCTAssertEqual(load.projection?.rows.map(\.question), first.questions)
        let pending = load.begin(reloaded)
        load.discard()
        XCTAssertFalse(load.complete(pending, projection: projection(reloaded)))
        XCTAssertNil(load.projection)
    }

    func testFullActionWitnessStillRejectsQuestionEditsAndChangedOrdering() throws {
        let original = try question()
        let second = try question(1)
        let collected = try source()
        let read = try input(collected, questions: [original, second])
        var mutations: [[PinkhaOpenQuestion]] = [[], [original], [original, original],
                                                [second, original], [original, second, try question(2)]]
        var changed = original
        changed.text += " שונה"
        mutations.append([changed, second])
        changed = original
        changed.text = "קושיה 0: e\u{0301}"
        XCTAssertEqual(changed.text, original.text, "Canonical equivalence must not erase exact payload bytes.")
        mutations.append([changed, second])
        changed = original
        changed.kind = .proofToCheck
        mutations.append([changed, second])
        changed = original
        changed.state = .resolved
        mutations.append([changed, second])
        changed = original
        changed.resolution += " נוסף"
        mutations.append([changed, second])
        changed = original
        changed.blockID = "moved-block"
        mutations.append([changed, second])
        changed = original
        changed.updatedAt = date.addingTimeInterval(1)
        mutations.append([changed, second])
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        mutations.append([try .init(id: original.id, spaceID: "space", objectID: "document",
            blockID: original.blockID, anchor: anchor, text: original.text, kind: original.kind,
            state: original.state, resolution: original.resolution, createdAt: original.createdAt,
            updatedAt: original.updatedAt), second])
        mutations.append([try .init(id: original.id, spaceID: "other", objectID: "document",
            blockID: original.blockID, text: original.text, createdAt: date), second])

        // The presentation key deliberately does not claim to inspect arbitrary
        // new metadata. Original fresh-read/action validation remains mandatory.
        XCTAssertNoThrow(try read.validatePresentationSnapshot(
            spaceID: "space", objectID: "document", questionSnapshotID: read.questionSnapshotID))
        for current in mutations {
            XCTAssertThrowsError(try read.validate(sources: [collected], questions: current,
                                                   spaceID: "space", objectID: "document"))
        }
        XCTAssertNoThrow(try read.validate(sources: [collected], questions: [original, second],
                                           spaceID: "space", objectID: "document"))
    }

    func testFullActionWitnessStillRejectsRemovedRecapturedRegroupedOrRetargetedSources() throws {
        let collected = try source()
        let questions = try [question()]
        let read = try input(collected, questions: questions)
        var regrouped = collected
        regrouped.group = "סוגיה אחרת"
        var changedAssociation = collected.association
        changedAssociation.canonicalKey = "Genesis 1:2"
        changedAssociation.externalID = "Genesis 1:2"
        let retargeted = try PinkhaCollectedSource(id: collected.id, association: changedAssociation,
            group: collected.group, collectedAt: collected.collectedAt)
        var changedMetadata = collected.association
        changedMetadata.customMetadata = ["future-provenance": "changed"]
        let provenance = try PinkhaCollectedSource(id: collected.id, association: changedMetadata,
            group: collected.group, collectedAt: collected.collectedAt)
        let recaptured = try PinkhaCollectedSource(association: collected.association,
            group: collected.group, collectedAt: collected.collectedAt)
        let changedTime = try PinkhaCollectedSource(id: collected.id, association: collected.association,
            group: collected.group, collectedAt: date.addingTimeInterval(1))
        for sources in [[], [collected, collected], [recaptured], [regrouped], [retargeted], [provenance], [changedTime]] {
            XCTAssertThrowsError(try read.validate(sources: sources, questions: questions,
                                                   spaceID: "space", objectID: "document"))
        }
        XCTAssertNoThrow(try read.validate(sources: [collected], questions: questions,
                                           spaceID: "space", objectID: "document"))
    }

    func testTwoThousandQuestionPresentationCostKeepsOriginalFullActionValidation() throws {
        let collected = try source()
        let questions = try (0..<2048).map { index in
            var value = try question(index)
            value.resolution = String(repeating: "תירוץ מלא עם ניקוד: בְּרֵאשִׁית, \(index).\n", count: 8)
            return value
        }
        let read = try input(collected, questions: questions)
        let accepted = projection(read)
        XCTAssertEqual(accepted.rows.map(\.question), questions)
        XCTAssertEqual(accepted.rows.count, 2048)
        let sources = [collected]
        try read.validate(sources: sources, questions: questions, spaceID: "space", objectID: "document")
        try read.validatePresentationSnapshot(spaceID: "space", objectID: "document",
                                               questionSnapshotID: read.questionSnapshotID)
        let baselineIterations = 8
        let presentationIterations = 4096
        var baselineNanoseconds: [Double] = []
        var presentationNanoseconds: [Double] = []
        var baselineAccepted = 0
        var presentationAccepted = 0
        for _ in 0..<5 {
            var started = DispatchTime.now().uptimeNanoseconds
            for _ in 0..<baselineIterations {
                try read.validate(sources: sources, questions: questions, spaceID: "space", objectID: "document")
                baselineAccepted += 1
            }
            baselineNanoseconds.append(Double(DispatchTime.now().uptimeNanoseconds - started)
                / Double(baselineIterations))
            started = DispatchTime.now().uptimeNanoseconds
            for _ in 0..<presentationIterations {
                try read.validatePresentationSnapshot(spaceID: "space", objectID: "document",
                                                       questionSnapshotID: read.questionSnapshotID)
                presentationAccepted += 1
            }
            presentationNanoseconds.append(Double(DispatchTime.now().uptimeNanoseconds - started)
                / Double(presentationIterations))
        }
        XCTAssertEqual(baselineAccepted, 40)
        XCTAssertEqual(presentationAccepted, 20480)
        XCTAssertNoThrow(try read.validate(sources: sources, questions: questions, spaceID: "space", objectID: "document"))
        let baselineMedian = baselineNanoseconds.sorted()[2]
        let presentationMedian = presentationNanoseconds.sorted()[2]
        XCTAssertGreaterThan(baselineMedian, 0)
        XCTAssertGreaterThan(presentationMedian, 0)
        let measurement: [String: Any] = [
            "questions": questions.count, "rounds": 5,
            "fullWitnessCallsPerRound": baselineIterations,
            "presentationCallsPerRound": presentationIterations,
            "fullWitnessNanosecondsPerCall": baselineNanoseconds,
            "presentationNanosecondsPerCall": presentationNanoseconds,
            "fullWitnessMedianNanoseconds": baselineMedian,
            "presentationMedianNanoseconds": presentationMedian,
            "sameProcessComponentRatio": baselineMedian / presentationMedian,
            "scope": "Original full witness versus accepted-generation presentation guard; not mounted UI."
        ]
        let data = try JSONSerialization.data(withJSONObject: measurement, options: [.sortedKeys])
        print("PINKHA_SOURCE_QUESTION_PRESENTATION_COST " + String(decoding: data, as: UTF8.self))
    }
}
