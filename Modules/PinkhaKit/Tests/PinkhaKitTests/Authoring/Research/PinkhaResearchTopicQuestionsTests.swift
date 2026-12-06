import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

final class PinkhaResearchTopicQuestionsTests: XCTestCase {
    private typealias Review = PinkhaResearchTopicQuestions
    private typealias State = PinkhaResearchTopicQuestionsState
    private let date = Date(timeIntervalSince1970: 123)
    private let group = "סוגיה"

    private func item(id: String = UUID().uuidString, provider: String = "sefaria",
                      reference: String = "Genesis 1:1") -> TorahAssociationItem {
        var value = TorahAssociationItem(kind: .ref, role: .context, providerID: provider,
            externalID: reference, canonicalKey: reference, labelHe: "מקור מקורי",
            labelEn: "Original source", createdAt: date)
        value.id = id
        return value
    }

    private func source(_ reference: String = "Genesis 1:1", id: UUID = UUID(),
                        group: String = "סוגיה", provider: String = "sefaria",
                        edition: String? = nil) throws -> PinkhaCollectedSource {
        let context = edition.map {
            TorahSourceReference(providerID: provider, stableBookID: "Genesis", editionID: $0,
                profileID: "original-profile", generationID: "original-installation",
                canonicalRef: reference, sectionRef: "Genesis 1", startLine: 7, endLine: 9)
        }
        return try .init(id: id, association: item(provider: provider, reference: reference),
                         group: group, collectedAt: date, sourceContext: context)
    }

    private func replacing(_ source: PinkhaCollectedSource, item: TorahAssociationItem? = nil,
                           collectedAt: Date? = nil, context: TorahSourceReference? = nil) throws -> PinkhaCollectedSource {
        try .init(id: source.id, association: item ?? source.association, excerpt: source.excerpt,
            permitsExcerptRetention: source.excerpt != nil, group: source.group,
            collectedAt: collectedAt ?? source.collectedAt, sourceContext: context ?? source.sourceContext)
    }

    private func question(id: UUID = UUID(), space: String = "space", object: String = "document",
                          block: String = "block", anchor: PinkhaSemanticTextAnchor? = nil,
                          state: PinkhaQuestionState = .open) throws -> PinkhaOpenQuestion {
        try .init(id: id, spaceID: space, objectID: object, blockID: block, anchor: anchor,
            text: "מַדּוּעַ כך? \u{00e9} e\u{0301}", kind: .question, state: state,
            resolution: "תירוץ מקורי", createdAt: date, updatedAt: date)
    }

    private func record(_ item: TorahAssociationItem, block: String? = nil,
                        space: String = "space", object: String = "document") -> TorahStoredAssociationRecord {
        .init(location: .init(spaceId: space, target: block.map {
            .block(objectId: object, blockId: $0)
        } ?? .object(objectId: object)), item: item,
              unknownFields: ["future-record": .string("retained")])
    }

    private func input(_ sources: [PinkhaCollectedSource], _ questions: [PinkhaOpenQuestion],
                       group: String = "סוגיה", space: String = "space", object: String = "document",
                       sourceID: UUID = UUID(), questionID: UUID = UUID()) throws -> Review.Input {
        try .init(sources: sources, questions: questions, group: group, spaceID: space, objectID: object,
                  sourceSnapshotID: sourceID, questionSnapshotID: questionID)
    }

    func testOriginalGroupRuleAndOrderedRepeatedEditionsRetainEveryCaptureProvenance() throws {
        let first = try source(edition: "first-edition")
        let outside = try source("Genesis 1:2", group: "אחרת")
        let repeated = try source(edition: "second-edition")
        let q = try question(state: .resolved)
        let accepted = try input([first, outside, repeated], [q])
        let records = [record(item(id: "original-link"))]
        let location = TorahAssociationLocation(spaceId: "space", target: .object(objectId: "document"))
        let original = TorahCanonicalAssociationsPayload(records: records,
            unknownFields: ["future-envelope": .bool(true)])
        let codec = TorahAssociationPayloadCodec()
        let bytes = try codec.encodeCanonicalDocument(original)
        let reopened = try codec.decodeCanonicalDocument(bytes, legacyLocation: location)
        let review = try Review(input: accepted, records: reopened.records)
        XCTAssertEqual(accepted.sources.map(\.id),
            PinkhaResearchBoardProjection.sources(inTopic: group, from: [first, outside, repeated]).map(\.id))
        XCTAssertEqual(accepted.sources.map(\.id), [first.id, repeated.id])
        XCTAssertEqual(review.rows.map(\.question), [q])
        let row = try XCTUnwrap(review.rows.first)
        XCTAssertEqual(row.matches.map(\.sourceID), [first.id, repeated.id])
        XCTAssertEqual(row.matches.map(\.sourceOrdinal), [0, 1])
        XCTAssertEqual(row.matches.map(\.scopes), [[.document], [.document]])
        XCTAssertEqual(review.coverage.map(\.questionCount), [1, 1])
        XCTAssertEqual(accepted.sources.map { $0.sourceContext?.editionID }, ["first-edition", "second-edition"])
        XCTAssertEqual(accepted.sources.map { $0.sourceContext?.startLine }, [7, 7])
        XCTAssertEqual(try codec.encodeCanonicalDocument(reopened), bytes)
        XCTAssertEqual(try review.question(for: row), q)
        XCTAssertEqual(try input([first, outside, repeated], [q], group: "").sources.map(\.id),
                       [first.id, outside.id, repeated.id])
        XCTAssertThrowsError(try input([first], [q], group: "missing"))
        XCTAssertThrowsError(try input([first, first], [q]))
    }

    func testOriginalDocumentBlockAndSemanticResolversPreserveQuestionOrderAndScope() throws {
        let first = try source()
        let second = try source("Genesis 1:2")
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let marked = try question(block: "marked", anchor: anchor)
        let resolved = try question(block: "resolved", state: .resolved)
        let other = try question(block: "other")
        let location = TorahAssociationLocation(spaceId: "space", target: .object(objectId: "document"))
        let semantic = try TorahSemanticAnchorAssociation(anchor: anchor)
            .attaching(to: item(id: "excerpt", reference: "Genesis 1:2"), location: location)
        let records = [record(item(id: "document")), record(item(id: "block"), block: resolved.blockID),
                       record(semantic)]
        let accepted = try input([first, second], [resolved, other, marked])
        let review = try Review(input: accepted, records: records)
        XCTAssertEqual(review.rows.map(\.question), [resolved, other, marked])
        XCTAssertEqual(review.rows[0].matches.map(\.scopes), [[.document, .block]])
        XCTAssertEqual(review.rows[1].matches.map(\.scopes), [[.document]])
        XCTAssertEqual(review.rows[2].matches.map(\.scopes), [[.document], [.excerpt]])
        XCTAssertEqual(review.coverage.map(\.questionCount), [3, 1])
        for source in accepted.sources {
            let original = PinkhaResearchSourceQuestions(input: try accepted.sourceInput(for: source.id), records: records)
            for row in original.rows {
                let union = try XCTUnwrap(review.rows.first { $0.id == row.id })
                XCTAssertEqual(union.matches.first { $0.sourceID == source.id }?.scopes, row.scopes)
            }
        }
        let onlySemantic = try Review(input: accepted, records: [record(semantic)])
        XCTAssertEqual(onlySemantic.rows.map(\.question), [marked])
        XCTAssertEqual(onlySemantic.rows.first?.matches.first?.scopes, [.excerpt])
    }

    func testUnicodeScopeAndCanonicalIdentityRemainByteExactWhileGroupUsesOriginalRule() throws {
        let composed = "\u{00e9}", decomposed = "e\u{0301}"
        XCTAssertEqual(composed, decomposed)
        let first = try source(composed, group: composed, provider: composed)
        let second = try source(composed, group: decomposed, provider: composed)
        let q = try question(space: composed, object: composed, block: composed)
        let accepted = try input([first, second], [q], group: composed, space: composed, object: composed)
        XCTAssertEqual(accepted.sources.map(\.id), [first.id, second.id], "Original group membership is preserved.")
        let records = [record(item(id: "exact", provider: composed, reference: composed),
                              block: composed, space: composed, object: composed),
                       record(item(id: "provider", provider: decomposed, reference: composed),
                              space: composed, object: composed),
                       record(item(id: "reference", provider: composed, reference: decomposed),
                              space: composed, object: composed),
                       record(item(id: "block", provider: composed, reference: composed),
                              block: decomposed, space: composed, object: composed)]
        let review = try Review(input: accepted, records: records)
        XCTAssertEqual(review.rows.map(\.question), [q])
        XCTAssertEqual(review.rows.first?.matches.map(\.scopes), [[.block], [.block]])
        XCTAssertThrowsError(try accepted.validatePresentationSnapshot(spaceID: decomposed, objectID: composed,
            group: composed, sourceSnapshotID: accepted.sourceSnapshotID, questionSnapshotID: accepted.questionSnapshotID))
        XCTAssertThrowsError(try accepted.validatePresentationSnapshot(spaceID: composed, objectID: decomposed,
            group: composed, sourceSnapshotID: accepted.sourceSnapshotID, questionSnapshotID: accepted.questionSnapshotID))
        XCTAssertThrowsError(try accepted.validatePresentationSnapshot(spaceID: composed, objectID: composed,
            group: decomposed, sourceSnapshotID: accepted.sourceSnapshotID, questionSnapshotID: accepted.questionSnapshotID))
        XCTAssertThrowsError(try Review(input: accepted, records: [
            record(item(provider: composed, reference: composed), space: decomposed, object: composed)]))
        XCTAssertNotEqual(accepted, try input([first, second], [q], group: decomposed, space: composed, object: composed,
            sourceID: accepted.sourceSnapshotID, questionID: accepted.questionSnapshotID))
    }

    func testCompleteCaptureQuestionMembershipAndBothGenerationsRetireRetainedInput() throws {
        let first = try source(edition: "original-edition")
        let second = try source("Genesis 1:2")
        let q = try question()
        let another = try question(block: "second")
        let accepted = try input([first, second], [q, another])
        XCTAssertNoThrow(try accepted.validate(sources: [first, second], questions: [q, another],
                                              spaceID: "space", objectID: "document", group: group))
        var label = first.association; label.customMetadata = [TorahAssociationDisplayFormatter.customLabelKey: "changed"]
        var unknown = first.association; unknown.unknownFields["id"] = .string("shadow public field")
        let newContext = TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis",
            editionID: "different", profileID: "original-profile", canonicalRef: "Genesis 1:1")
        var moved = first; moved.group = "other"
        let variants = [[second, first], [first], [first, second, try source("Genesis 1:3")],
            [try replacing(first, item: label), second], [try replacing(first, item: unknown), second],
            [try replacing(first, collectedAt: date.addingTimeInterval(1)), second],
            [try replacing(first, context: newContext), second], [moved, second]]
        for sources in variants {
            XCTAssertThrowsError(try accepted.validate(sources: sources, questions: [q, another],
                spaceID: "space", objectID: "document", group: group))
        }
        var changedBlock = q; changedBlock.blockID += "-new"
        var changedText = q; changedText.text += " נוסף"
        var changedKind = q; changedKind.kind = .proofToCheck
        var changedState = q; changedState.state = .resolved
        var changedAnswer = q; changedAnswer.resolution += " נוסף"
        var changedDate = q; changedDate.updatedAt = date.addingTimeInterval(1)
        for changed in [changedBlock, changedText, changedKind, changedState, changedAnswer, changedDate] {
            XCTAssertThrowsError(try accepted.validate(sources: [first, second], questions: [changed, another],
                spaceID: "space", objectID: "document", group: group))
        }
        for questions in [[], [another, q], [q, q], [q]] {
            XCTAssertThrowsError(try accepted.validate(sources: [first, second], questions: questions,
                spaceID: "space", objectID: "document", group: group))
        }
        XCTAssertThrowsError(try accepted.validatePresentationSnapshot(spaceID: "space", objectID: "document",
            group: group, sourceSnapshotID: UUID(), questionSnapshotID: accepted.questionSnapshotID))
        XCTAssertThrowsError(try accepted.validatePresentationSnapshot(spaceID: "space", objectID: "document",
            group: group, sourceSnapshotID: accepted.sourceSnapshotID, questionSnapshotID: UUID()))
        XCTAssertThrowsError(try input([first], [q, q]))
        XCTAssertThrowsError(try input([first], [q], space: "foreign"))
        let legacy = try PinkhaCollectedSource(association: first.association,
            excerpt: TorahSourceTransfer(providerID: "sefaria", canonicalRef: "Genesis 1:1", hebrewRef: nil,
                text: "טקסט שמור", versionTitle: "Legacy title", retrievedAt: date),
            permitsExcerptRetention: true, group: group, collectedAt: date)
        XCTAssertThrowsError(try legacy.selection)
        let legacyReview = try Review(input: input([legacy], [q]), records: [record(item())])
        XCTAssertEqual(legacyReview.rows.map(\.question), [q], "Membership never fetches a legacy edition.")
    }

    func testFullCanonicalRecordOrderUnknownShadowAndDateBitsCannotRetargetAnAction() throws {
        let captured = try source()
        let q = try question()
        let accepted = try input([captured], [q])
        var original = record(item(id: "original"))
        original.item.createdAt = Date(timeIntervalSinceReferenceDate: 0.0)
        let unrelated = record(item(id: "unrelated", reference: "Genesis 1:2"))
        let visible = try Review(input: accepted, records: [original, unrelated])
        let row = try XCTUnwrap(visible.rows.first)
        var custom = original; custom.item.customMetadata = [TorahAssociationDisplayFormatter.customLabelKey: "changed"]
        var role = original; role.item.role = .sourceQuote
        var metadata = original; metadata.item.customMetadata = ["future": "value"]
        var itemShadow = original; itemShadow.item.unknownFields["id"] = .string("shadow")
        var recordShadow = original; recordShadow.unknownFields["spaceId"] = .string("shadow")
        var dateBits = original; dateBits.item.createdAt = Date(timeIntervalSinceReferenceDate: -0.0)
        XCTAssertNotEqual(original.item.createdAt?.timeIntervalSinceReferenceDate.bitPattern,
                          dateBits.item.createdAt?.timeIntervalSinceReferenceDate.bitPattern)
        var updated = original; updated.item.updatedAt = date
        for changed in [custom, role, metadata, itemShadow, recordShadow, dateBits, updated] {
            XCTAssertThrowsError(try Review(input: accepted, records: [changed, unrelated]).question(for: row))
        }
        XCTAssertThrowsError(try Review(input: accepted, records: [unrelated, original]).question(for: row))
        XCTAssertThrowsError(try Review(input: accepted, records: [original]).question(for: row),
                             "The full captured supplier result, not only matching records, is bound.")
        XCTAssertThrowsError(try Review(input: accepted, records: [record(original.item, block: "new"), unrelated])
            .question(for: row))
        XCTAssertEqual(try Review(input: accepted, records: [original, unrelated]).question(for: row), q)
        let zero = try replacing(captured, collectedAt: Date(timeIntervalSinceReferenceDate: 0.0))
        let negativeZero = try replacing(captured, collectedAt: Date(timeIntervalSinceReferenceDate: -0.0))
        let zeroInput = try input([zero], [q])
        XCTAssertThrowsError(try zeroInput.validate(sources: [negativeZero], questions: [q],
            spaceID: "space", objectID: "document", group: group))
        let zeroQuestion = try PinkhaOpenQuestion(id: q.id, spaceID: "space", objectID: "document",
            blockID: q.blockID, text: q.text, createdAt: Date(timeIntervalSinceReferenceDate: 0.0))
        var negativeQuestion = zeroQuestion
        negativeQuestion.updatedAt = Date(timeIntervalSinceReferenceDate: -0.0)
        XCTAssertThrowsError(try input([captured], [zeroQuestion]).validate(sources: [captured],
            questions: [negativeQuestion], spaceID: "space", objectID: "document", group: group))
    }

    func testMalformedAndAmbiguousLinksRemainPerCapturePartialCoverageWithoutFalseFallback() throws {
        let first = try source()
        let repeated = try source(edition: "another-edition")
        let q = try question()
        let accepted = try input([first, repeated], [q])
        var malformed = item(id: "malformed")
        malformed.customMetadata = [TorahSemanticAnchorAssociation.metadataKey: "{broken"]
        let collided = item(id: "collision")
        var topic = collided; topic.kind = .topic
        let records = [record(item(id: "healthy")), record(malformed), record(collided), record(topic)]
        let partial = try Review(input: accepted, records: records)
        XCTAssertEqual(partial.rows.map(\.question), [q])
        XCTAssertEqual(partial.rows.first?.matches.count, 2)
        XCTAssertEqual(partial.coverage.map(\.unavailableRecordCount), [2, 2],
                       "These are per-capture counts, not four distinct invalid original records.")
        let unavailable = try Review(input: accepted, records: [record(malformed), record(collided), record(topic)])
        XCTAssertTrue(unavailable.rows.isEmpty)
        XCTAssertEqual(unavailable.coverage.map(\.unavailableRecordCount), [2, 2])
        let otherAnchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let location = TorahAssociationLocation(spaceId: "space", target: .object(objectId: "document"))
        let semantic = try TorahSemanticAnchorAssociation(anchor: otherAnchor)
            .attaching(to: item(id: "unmatched-anchor"), location: location)
        let noFallback = try Review(input: accepted, records: [record(semantic)])
        XCTAssertTrue(noFallback.rows.isEmpty)
        XCTAssertEqual(noFallback.coverage.map(\.unavailableRecordCount), [0, 0])
        XCTAssertThrowsError(try Review(input: accepted, records: [record(item(), object: "foreign")]))
    }

    func testReadLifetimeSeparatesEmptyFailureCancellationAndReplacementResults() throws {
        let accepted = try input([source()], [question()])
        let full = try Review(input: accepted, records: [record(item())])
        let empty = try Review(input: accepted, records: [])
        var state = State()
        let old = state.begin(accepted)
        let current = state.begin(accepted)
        XCTAssertFalse(state.complete(old, projection: full))
        XCTAssertFalse(state.fail(old, error: PinkhaResearchError.invalidScope))
        let wrong = try Review(input: input(accepted.sources, accepted.questions), records: [])
        XCTAssertFalse(state.complete(current, projection: wrong))
        XCTAssertTrue(state.isLoading)
        XCTAssertTrue(state.complete(current, projection: empty))
        XCTAssertNotNil(state.projection)
        XCTAssertTrue(state.projection?.rows.isEmpty == true)
        XCTAssertFalse(state.complete(current, projection: full))
        let failed = state.begin(accepted)
        XCTAssertTrue(state.fail(failed, error: TorahAssociationRepositoryError.permissionDenied))
        XCTAssertNil(state.projection)
        XCTAssertEqual(state.error as? TorahAssociationRepositoryError, .permissionDenied)
        let cancelled = state.begin(accepted)
        state.discard()
        XCTAssertFalse(state.complete(cancelled, projection: full))
        XCTAssertFalse(state.fail(cancelled, error: PinkhaResearchError.invalidScope))
        XCTAssertNil(state.input)
        XCTAssertNil(state.error)
        XCTAssertFalse(state.isLoading)
        let ordinaryCancel = state.begin(accepted)
        XCTAssertTrue(state.fail(ordinaryCancel, error: nil))
        XCTAssertNil(state.projection)
        XCTAssertNil(state.error)
    }

    func testActionRequiresFreshCompleteProofConsumesOnceAndRejectsLateFailure() throws {
        let accepted = try input([source()], [question()])
        let records = [record(item(id: "link"))]
        let visible = try Review(input: accepted, records: records)
        let row = try XCTUnwrap(visible.rows.first)
        var state = State()
        let firstRead = state.begin(accepted)
        XCTAssertTrue(state.complete(firstRead, projection: visible))
        let action = try state.beginAction(row)
        XCTAssertThrowsError(try state.beginAction(row))
        XCTAssertEqual(try state.completeAction(action, fresh: Review(input: accepted, records: records)), row.question)
        XCTAssertNil(try state.completeAction(action, fresh: visible))
        XCTAssertFalse(state.failAction(action, error: PinkhaResearchError.invalidScope))
        let stale = try state.beginAction(row)
        let replacement = state.begin(accepted)
        XCTAssertTrue(state.complete(replacement, projection: visible))
        let newAction = try state.beginAction(row)
        XCTAssertNil(try state.completeAction(stale, fresh: visible))
        XCTAssertFalse(state.failAction(stale, error: PinkhaResearchError.invalidScope))
        XCTAssertTrue(state.accepts(newAction))
        XCTAssertTrue(state.failAction(newAction, error: TorahAssociationRepositoryError.permissionDenied))
        XCTAssertNil(state.projection)
        XCTAssertEqual(state.error as? TorahAssociationRepositoryError, .permissionDenied)
        let finalRead = state.begin(accepted)
        XCTAssertTrue(state.complete(finalRead, projection: visible))
        let changed = try state.beginAction(row)
        XCTAssertThrowsError(try state.completeAction(changed, fresh: Review(input: accepted, records: [])))
        XCTAssertFalse(state.isOpening)
        XCTAssertNil(state.projection)
        XCTAssertNotNil(state.error)
    }

    @MainActor
    func testHeldOriginalReadCannotOpenAfterRetirementOrReplacement() async throws {
        let accepted = try input([source()], [question()])
        let review = try Review(input: accepted, records: [record(item())])
        let row = try XCTUnwrap(review.rows.first)
        for replace in [false, true] {
            let holder = HeldReview()
            let visibleRead = holder.state.begin(accepted)
            XCTAssertTrue(holder.state.complete(visibleRead, projection: review))
            let old = try holder.state.beginAction(row)
            var replacement = State()
            let replacementRead = replacement.begin(accepted)
            XCTAssertTrue(replacement.complete(replacementRead, projection: review))
            let replacementAction = try replacement.beginAction(row)
            let gate = HeldRead()
            let task = Task { @MainActor in
                let fresh = await gate.read()
                do {
                    if let question = try holder.state.completeAction(old, fresh: fresh) {
                        holder.opened.append(question.id)
                    }
                } catch { XCTFail("Retired completion must be ignored: \(error)") }
            }
            await gate.entered()
            if replace { holder.state = replacement } else { holder.state.discard() }
            await gate.release(review)
            await task.value
            XCTAssertTrue(holder.opened.isEmpty)
            XCTAssertEqual(holder.state.accepts(replacementAction), replace)
            XCTAssertNil(holder.state.error)
        }
    }

    func testSixtyFourCapturesAnd8192MatchesPreserveOrderAndRealCancellation() async throws {
        let sources = try (0..<64).map { try source(edition: "edition-\($0)") }
        let questions = try (0..<128).map { try question(block: "block-\($0)", state: $0.isMultiple(of: 3) ? .resolved : .open) }
        let accepted = try input(sources, questions)
        let records = [record(item(id: "document-link"))]
        let review = try Review(input: accepted, records: records)
        XCTAssertEqual(review.rows.map(\.question), questions)
        XCTAssertEqual(review.coverage.map(\.sourceID), sources.map(\.id))
        XCTAssertEqual(review.coverage.map(\.questionCount), Array(repeating: 128, count: 64))
        XCTAssertEqual(review.rows.reduce(0) { $0 + $1.matches.count }, 8192)
        for row in review.rows {
            XCTAssertEqual(row.matches.map(\.sourceID), sources.map(\.id))
            XCTAssertEqual(row.matches.map(\.sourceOrdinal), Array(0..<64))
            XCTAssertTrue(row.matches.allSatisfy { $0.scopes == [.document] })
        }
        let last = try XCTUnwrap(review.rows.last)
        XCTAssertEqual(try review.question(for: last), questions[127])
        let gate = HeldRead()
        let task = Task.detached { () -> Bool in
            _ = await gate.read()
            do {
                _ = try Review(input: accepted, records: records)
                return false
            } catch is CancellationError { return true }
            catch { return false }
        }
        await gate.entered()
        task.cancel()
        await gate.release(review)
        let cancelled = await task.value
        XCTAssertTrue(cancelled, "The actual projection checks real Task cancellation before resolving records.")
    }

    @MainActor
    private final class HeldReview {
        var state = State()
        var opened: [UUID] = []
    }

    private actor HeldRead {
        private var waiting: CheckedContinuation<Review, Never>?
        private var entry: CheckedContinuation<Void, Never>?
        private var didEnter = false

        func read() async -> Review {
            await withCheckedContinuation { continuation in
                waiting = continuation
                didEnter = true
                entry?.resume()
                entry = nil
            }
        }

        func entered() async {
            if didEnter { return }
            await withCheckedContinuation { entry = $0 }
        }

        func release(_ value: Review) {
            waiting?.resume(returning: value)
            waiting = nil
        }
    }
}
