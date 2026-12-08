import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

final class PinkhaResearchSourceQuestionStudyTests: XCTestCase {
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

    func testStudyEntryCapturesFilteredUUIDOrderAndOriginalEditionWithoutChangingRecords() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let a = try question(block: "a", text: "needle first", kind: .question)
        let b = try question(block: "b", anchor: anchor, text: "needle second", kind: .question)
        let hidden = try question(block: "hidden", text: "another", state: .resolved)
        let collected = try source()
        let location = TorahAssociationLocation(spaceId: "space", target: .object(objectId: "document"))
        let excerpt = try TorahSemanticAnchorAssociation(anchor: anchor)
            .attaching(to: originalItem(id: "excerpt"), location: location)
        let records = [record(try originalItem(id: "document")),
                       record(try originalItem(id: "b-block"), block: b.blockID), record(excerpt)]
        let codec = TorahAssociationPayloadCodec()
        let bytes = try codec.encodeCanonicalDocument(.init(records: records,
            unknownFields: ["future-envelope": .string("retained")]))
        let reopened = try codec.decodeCanonicalDocument(bytes, legacyLocation: location)
        let accepted = try input(collected, [b, hidden, a])
        let visible = PinkhaResearchSourceQuestions(input: accepted, records: reopened.records)
        let request = try visible.prepareStudy(query: "needle", includesResolved: false,
                                               kind: .question, startingAt: a.id)
        let fresh = PinkhaResearchSourceQuestions(input: accepted, records: Array(reopened.records.reversed()))
        let study = try fresh.study(for: request)

        XCTAssertEqual(request.questionIDs, [b.id, a.id])
        XCTAssertEqual(request.startingQuestionID, a.id)
        XCTAssertEqual(request.input, accepted)
        XCTAssertEqual(request.input.source.id, collected.id)
        XCTAssertEqual(request.input.source.sourceContext?.editionID, "original-edition")
        XCTAssertEqual(request.input.source.sourceContext?.startLine, 7)
        XCTAssertEqual(request.input.source.sourceContext?.endLine, 9)
        XCTAssertEqual(study.entries.map(\.question), [b, a])
        XCTAssertEqual(study.current.id, a.id)
        XCTAssertEqual(study.index, 1)
        XCTAssertEqual(study.snapshotID, accepted.questionSnapshotID)
        XCTAssertEqual(study.scope, .init(spaceID: "space", objectID: "document"))
        XCTAssertEqual(visible.rows.map(\.scopes), [[.document, .block, .excerpt], [.document], [.document]])
        XCTAssertEqual(visible.input.questions, [b, hidden, a])
        XCTAssertEqual(try codec.encodeCanonicalDocument(reopened), bytes)
    }

    func testEntryUsesOriginalLocalTextKindAndResolvedFilters() throws {
        let kinds = PinkhaQuestionKind.allCases
        var questions: [PinkhaOpenQuestion] = []
        for (index, kind) in kinds.enumerated() {
            questions.append(try question(block: "open-\(index)", text: "Café alpha קושיה",
                kind: kind, resolution: "BETA תירוץ שמור"))
            questions.append(try question(block: "resolved-\(index)", text: "Cafe\u{0301} ALPHA",
                kind: kind, state: .resolved, resolution: "beta תירוץ"))
        }
        let accepted = try input(source(), Array(questions.reversed()))
        let projection = PinkhaResearchSourceQuestions(input: accepted,
            records: [record(try originalItem(id: "document"))])
        for kind in kinds {
            for includeResolved in [true, false] {
                for query in ["", " \n\t ", "CAFE alpha", "cafe\u{0301}", "קושיה שמור", "BETA"] {
                    let expected = PinkhaResearchBoardProjection(spaceID: accepted.spaceID, sources: [],
                        questions: accepted.questions, related: nil, query: query,
                        includesResolved: includeResolved, questionKind: kind).questions
                    if expected.isEmpty {
                        XCTAssertThrowsError(try projection.prepareStudy(query: query,
                            includesResolved: includeResolved, kind: kind))
                    } else {
                        let request = try projection.prepareStudy(query: query,
                            includesResolved: includeResolved, kind: kind)
                        let study = try projection.study(for: request)
                        XCTAssertEqual(study.entries.map(\.question), expected)
                        XCTAssertEqual(study.entries.map(\.id), expected.map(\.id))
                        XCTAssertEqual(study.current.id, expected[0].id)
                    }
                }
            }
        }
        XCTAssertEqual(projection.rows.count, questions.count)
        XCTAssertEqual(projection.input, accepted)
    }

    func testEmptyOrNonDisplayedStartingQuestionCannotOpenAWorkingSet() throws {
        let shown = try question(block: "shown", text: "needle", kind: .question)
        let hidden = try question(block: "hidden", text: "other", kind: .proofToCheck, state: .resolved)
        let unlinked = try question(block: "unlinked", text: "needle", kind: .question)
        let accepted = try input(source(), [unlinked, hidden, shown])
        let projection = PinkhaResearchSourceQuestions(input: accepted,
            records: [record(item(id: "shown-link"), block: shown.blockID),
                      record(item(id: "hidden-link"), block: hidden.blockID)])
        XCTAssertThrowsError(try projection.prepareStudy(query: "absent"))
        XCTAssertThrowsError(try projection.prepareStudy(query: "needle", startingAt: hidden.id))
        XCTAssertThrowsError(try projection.prepareStudy(startingAt: unlinked.id))
        XCTAssertThrowsError(try projection.prepareStudy(startingAt: UUID()))
        let empty = PinkhaResearchSourceQuestions(input: accepted, records: [])
        XCTAssertThrowsError(try empty.prepareStudy())
        let request = try projection.prepareStudy(query: "needle", includesResolved: false, kind: .question)
        XCTAssertEqual(request.questionIDs, [shown.id])
        XCTAssertEqual(try projection.study(for: request).entries.map(\.id), [shown.id])
        XCTAssertEqual(projection.rows.map(\.id), [hidden.id, shown.id])
    }

    func testHiddenQuestionAndAcceptedGenerationChangesRejectEntry() throws {
        let shown = try question(block: "shown", text: "needle")
        let hidden = try question(block: "hidden", text: "hidden", state: .resolved, resolution: "old")
        let collected = try source()
        let accepted = try input(collected, [shown, hidden])
        let records = [record(item(id: "document"))]
        let projection = PinkhaResearchSourceQuestions(input: accepted, records: records)
        let request = try projection.prepareStudy(query: "needle", includesResolved: false)
        var changedText = hidden
        changedText.text = "changed hidden text"
        var changedResolution = hidden
        changedResolution.resolution = "new hidden resolution"
        var changedTime = hidden
        changedTime.updatedAt = date.addingTimeInterval(1)
        let added = try question(block: "added", text: "also hidden")
        for questions in [[shown, changedText], [shown, changedResolution], [shown, changedTime],
                          [hidden, shown], [shown], [shown, hidden, added]] {
            let currentInput = try input(collected, questions, snapshot: accepted.questionSnapshotID)
            let current = PinkhaResearchSourceQuestions(input: currentInput, records: records)
            XCTAssertEqual(current.filteredRows(query: "needle", includesResolved: false).map(\.id), [shown.id])
            XCTAssertThrowsError(try current.study(for: request))
        }
        let newGeneration = PinkhaResearchSourceQuestions(input: try input(collected, [shown, hidden]),
                                                          records: records)
        XCTAssertThrowsError(try newGeneration.study(for: request))
        XCTAssertEqual(try projection.study(for: request).entries.map(\.id), [shown.id])
    }

    func testRecaptureEditionAndSourcePayloadChangesRejectEntry() throws {
        let q = try question(text: "needle")
        let collected = try source()
        let accepted = try input(collected, [q])
        let records = [record(try originalItem(id: "document"))]
        let original = PinkhaResearchSourceQuestions(input: accepted, records: records)
        let request = try original.prepareStudy()
        let recaptured = try source()
        let changedEdition = try source(id: collected.id, edition: "other-edition")
        let changedGroup = try source(id: collected.id, group: "changed topic")
        var changedAssociation = collected.association
        changedAssociation.unknownFields["future-item"] = .string("changed")
        let changedUnknown = try PinkhaCollectedSource(id: collected.id, association: changedAssociation,
            group: collected.group, collectedAt: collected.collectedAt)
        for value in [recaptured, changedEdition, changedGroup, changedUnknown] {
            let current = PinkhaResearchSourceQuestions(
                input: try input(value, [q], snapshot: accepted.questionSnapshotID), records: records)
            XCTAssertEqual(current.rows.map(\.id), [q.id])
            XCTAssertThrowsError(try current.study(for: request))
        }
        XCTAssertEqual(request.input.source, collected)
        XCTAssertEqual(try original.study(for: request).current.question, q)
    }

    func testCompleteHiddenCanonicalWitnessAndUnavailableCountRemainEntryAuthority() throws {
        let shown = try question(block: "shown", text: "needle")
        let hidden = try question(block: "hidden", text: "other", state: .resolved)
        let accepted = try input(source(), [shown, hidden])
        let document = record(try originalItem(id: "document"))
        let hiddenLink = record(try originalItem(id: "hidden"), block: hidden.blockID)
        let original = PinkhaResearchSourceQuestions(input: accepted, records: [document, hiddenLink])
        let request = try original.prepareStudy(query: "needle", includesResolved: false)
        var changedMetadata = hiddenLink
        changedMetadata.item.customMetadata?["future-metadata"] = "changed"
        var changedUnknown = hiddenLink
        changedUnknown.unknownFields["future-record"] = .bool(false)
        var changedRole = hiddenLink
        changedRole.item.role = .sourceQuote
        var malformed = item(id: "malformed")
        malformed.customMetadata = [TorahSemanticAnchorAssociation.metadataKey: "{broken"]
        let duplicate = record(item(id: "collision"))
        let variants = [[document, changedMetadata], [document, changedUnknown], [document, changedRole],
                        [document], [document, record(hiddenLink.item, block: "other-block")],
                        [document, hiddenLink, record(malformed)],
                        [document, hiddenLink, duplicate, duplicate]]
        for records in variants {
            let current = PinkhaResearchSourceQuestions(input: accepted, records: records)
            XCTAssertEqual(current.filteredRows(query: "needle", includesResolved: false).map(\.id), [shown.id])
            XCTAssertThrowsError(try current.study(for: request))
        }
        let partial = PinkhaResearchSourceQuestions(input: accepted,
            records: [document, hiddenLink, record(malformed), duplicate, duplicate])
        XCTAssertEqual(partial.unavailableRecordCount, 3)
        let partialRequest = try partial.prepareStudy(query: "needle")
        let samePartial = PinkhaResearchSourceQuestions(input: accepted,
            records: [duplicate, record(malformed), hiddenLink, duplicate, document])
        XCTAssertEqual(try samePartial.study(for: partialRequest).entries.map(\.id), [shown.id])
        XCTAssertEqual(partial.unavailableRecordCount, 3, "Entry must not hide existing coverage limits.")
    }

    func testSupplierOrderingAndIdenticalQuestionTextKeepOriginalCaptureIdentity() throws {
        let a = try question(block: "a", text: "same needle", kind: .question)
        let b = try question(block: "b", text: "same needle", kind: .question)
        let c = try question(block: "c", text: "same needle", kind: .question)
        let accepted = try input(source(), [c, a, b])
        let document = record(item(id: "document"))
        let block = record(item(id: "a"), block: a.blockID)
        let original = PinkhaResearchSourceQuestions(input: accepted, records: [document, block])
        let request = try original.prepareStudy(query: "needle", startingAt: a.id)
        let current = PinkhaResearchSourceQuestions(input: accepted, records: [block, document])
        let study = try current.study(for: request)

        XCTAssertEqual(study.entries.map(\.id), [c.id, a.id, b.id])
        XCTAssertEqual(Set(study.entries.map(\.id)).count, 3)
        XCTAssertEqual(study.current.id, a.id)
        XCTAssertEqual(study.index, 1)
        XCTAssertEqual(study.position(of: c.id), 0)
        XCTAssertEqual(study.position(of: b.id), 2)
        XCTAssertEqual(study.entries.map(\.question.text), ["same needle", "same needle", "same needle"])
    }

    func testSourceWorkingSetUsesOriginalDirectSelectionAndEditorDismissalRoute() throws {
        let a = try question(block: "a", text: "needle first")
        let b = try question(block: "b", text: "needle second", resolution: "retained resolution")
        let hidden = try question(block: "hidden", text: "other")
        let accepted = try input(source(), [a, hidden, b])
        let projection = PinkhaResearchSourceQuestions(input: accepted, records: [record(item(id: "document"))])
        var study = try projection.study(for: projection.prepareStudy(query: "needle"))
        let index = try XCTUnwrap(study.beginNavigationIndex())
        let selection = try XCTUnwrap(study.beginSelection(b.id, from: index))
        try selection.validate(questions: [b, hidden, a], spaceID: "space", objectID: "document")
        XCTAssertTrue(study.accept(selection))
        XCTAssertEqual(study.current.id, b.id)
        let originalReview = study.reviewID
        let edit = try XCTUnwrap(study.begin(.edit))
        try edit.validate(questions: [a, b, hidden], spaceID: "space", objectID: "document")
        XCTAssertTrue(study.accept(edit))
        XCTAssertNil(study.admitEditor(edit))
        let dismissed = try XCTUnwrap(study.reviewDidDismiss(originalReview))
        try dismissed.validate(questions: [b, a, hidden], spaceID: "space", objectID: "document")
        let editor = try XCTUnwrap(study.admitEditor(dismissed))
        XCTAssertEqual(editor.input.question, b)
        let reread = try XCTUnwrap(study.editorDidDismiss(editor.id))
        var updated = b
        updated.resolution = "actual reread resolution"
        updated.updatedAt = date.addingTimeInterval(1)
        XCTAssertTrue(try study.complete(reread, questions: [hidden, updated, a, question(text: "needle added")],
                                         snapshotID: UUID(), spaceID: "space", objectID: "document"))
        XCTAssertEqual(study.entries.map(\.id), [a.id, b.id])
        XCTAssertEqual(study.current.question, updated)
        XCTAssertNotEqual(study.reviewID, originalReview)
        XCTAssertNil(study.editorDidDismiss(editor.id))
    }

    func testSourceWorkingSetKeepsCapturedMembershipThroughStateChangeAndRemovalRefresh() throws {
        let a = try question(block: "a", text: "needle first")
        let b = try question(block: "b", text: "needle second", resolution: "retained resolution")
        let hidden = try question(block: "hidden", text: "other", state: .resolved)
        let accepted = try input(source(), [b, hidden, a])
        let projection = PinkhaResearchSourceQuestions(input: accepted, records: [record(item(id: "document"))])
        var study = try projection.study(for: projection.prepareStudy(query: "needle", includesResolved: false))
        let stateRequest = try XCTUnwrap(study.beginStateChange(from: study.reviewContentID))
        try stateRequest.validate(questions: [a, hidden, b], spaceID: "space", objectID: "document")
        let submitted = try XCTUnwrap(study.beginStateWrite(stateRequest, at: date.addingTimeInterval(10)))
        XCTAssertEqual(submitted.id, b.id)
        XCTAssertEqual(submitted.state, .resolved)
        XCTAssertEqual(submitted.resolution, b.resolution)
        XCTAssertEqual(study.current.question, b)
        let readAfterAcknowledgement = try XCTUnwrap(study.completeStateWrite(stateRequest))
        let added = try question(block: "added", text: "needle new")
        XCTAssertTrue(try study.complete(readAfterAcknowledgement, questions: [a, added, submitted, hidden],
                                         snapshotID: UUID(), spaceID: "space", objectID: "document"))
        XCTAssertEqual(study.entries.map(\.id), [b.id, a.id])
        XCTAssertEqual(study.current.question, submitted, "A captured open-only entry is not silently removed when resolved.")
        let removalRead = try XCTUnwrap(study.beginRefreshAfterRemoval(of: study.current,
                                                                       from: study.reviewContentID))
        XCTAssertTrue(try study.complete(removalRead, questions: [added, hidden, a],
                                         snapshotID: UUID(), spaceID: "space", objectID: "document"))
        XCTAssertEqual(study.entries.map(\.id), [b.id, a.id])
        XCTAssertTrue(study.current.isMissing)
        XCTAssertEqual(study.current.question, submitted)
        XCTAssertEqual(study.missingCount, 1)
        XCTAssertNil(study.begin(.edit))
        XCTAssertNil(study.position(of: added.id))
    }

    func testLargeSourceWorkingSetKeepsFilteredIDsOrderAndExplicitStart() throws {
        let questions = try (0..<2048).map { index in
            try question(block: "block-\(index)",
                text: index.isMultiple(of: 5) ? "needle \(index)" : "other \(index)",
                kind: index.isMultiple(of: 2) ? .question : .needsStudy,
                state: index.isMultiple(of: 3) ? .resolved : .open)
        }
        let accepted = try input(source(), questions)
        let records = [record(try originalItem(id: "document"))]
        let visible = PinkhaResearchSourceQuestions(input: accepted, records: records)
        let expected = questions.enumerated().filter { index, _ in
            index.isMultiple(of: 5) && index.isMultiple(of: 2) && !index.isMultiple(of: 3)
        }.map(\.element)
        XCTAssertGreaterThan(expected.count, 100)
        let chosen = expected[expected.count / 2]
        let request = try visible.prepareStudy(query: "needle", includesResolved: false,
                                               kind: .question, startingAt: chosen.id)
        let current = PinkhaResearchSourceQuestions(input: accepted, records: records)
        var study = try current.study(for: request)
        XCTAssertEqual(study.entries.map(\.question), expected)
        XCTAssertEqual(study.entries.map(\.id), expected.map(\.id))
        XCTAssertEqual(study.current.id, chosen.id)
        XCTAssertEqual(study.index, expected.count / 2)
        let ticket = try XCTUnwrap(study.beginNavigationIndex())
        let last = try XCTUnwrap(expected.last)
        let action = try XCTUnwrap(study.beginSelection(last.id, from: ticket))
        try action.validate(questions: questions, spaceID: "space", objectID: "document")
        XCTAssertTrue(study.accept(action))
        XCTAssertEqual(study.current.id, last.id)
        XCTAssertEqual(study.entries.map(\.id), expected.map(\.id))
        XCTAssertEqual(visible.rows.count, 2048)
        XCTAssertEqual(visible.input.questions, questions)
        // Exact values and membership only; no elapsed-time or mounted-UI claim.
    }
}
