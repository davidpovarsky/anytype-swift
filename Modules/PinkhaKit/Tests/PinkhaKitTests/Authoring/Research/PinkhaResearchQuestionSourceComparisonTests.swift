import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

final class PinkhaResearchQuestionSourceComparisonTests: XCTestCase {
    private typealias Sources = PinkhaResearchQuestionSources
    private typealias Citation = PinkhaResearchCitationReview
    private typealias Comparison = PinkhaDocumentReferenceComparison
    private let questionEpoch = UUID(uuidString: "A1000000-0000-0000-0000-000000000001")!
    private let sourceEpoch = UUID(uuidString: "B2000000-0000-0000-0000-000000000002")!
    private let he = Locale(identifier: "he")
    private let en = Locale(identifier: "en")

    private func question(space: String = "space", object: String = "document",
                          block: String = "block", anchor: PinkhaSemanticTextAnchor? = nil) throws -> PinkhaOpenQuestion {
        try .init(spaceID: space, objectID: object, blockID: block, anchor: anchor,
                  text: "מהו המקור? e\u{301}", resolution: "תירוץ מלא — בלי שינוי",
                  createdAt: Date(timeIntervalSince1970: 100), updatedAt: Date(timeIntervalSince1970: 101))
    }

    private func input(_ question: PinkhaOpenQuestion, epoch: UUID? = nil) throws -> Sources.Input {
        try .init(question: question, questionSnapshotID: epoch ?? questionEpoch)
    }

    private func scope(space: String = "space", object: String = "document",
                       epoch: UUID? = nil) throws -> Citation.Scope {
        try .init(spaceID: space, objectID: object, snapshotID: epoch ?? sourceEpoch)
    }

    private func record(_ id: String, block: String? = nil, kind: TorahAssociationKind = .ref,
                        space: String = "space", object: String = "document",
                        edition: String = "original-edition",
                        role: TorahAssociationRole = .context) throws -> TorahStoredAssociationRecord {
        let source = TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis",
            editionID: edition, profileID: "original-profile", generationID: "installed-generation",
            canonicalRef: "Genesis 1:1", sectionRef: "Genesis 1", startLine: 7, endLine: 9)
        let identity = try TorahNoteSourceIdentity(source: source)
        var item = identity.originalSource.item
        item.id = id
        item.kind = kind
        item.role = role
        item.labelHe = "בראשית א׳:א׳"
        item.labelEn = "Genesis 1:1"
        item.createdAt = Date(timeIntervalSinceReferenceDate: 0)
        item.updatedAt = Date(timeIntervalSinceReferenceDate: 41)
        item.customMetadata = [TorahNoteSourceIdentity.metadataKey: try identity.encodedMetadata(),
                               "future": "original"]
        item.unknownFields = ["future-item": .array([.number(42), .bool(true)])]
        return .init(location: .init(spaceId: space, target: block.map {
            .block(objectId: object, blockId: $0)
        } ?? .object(objectId: object)), item: item, unknownFields: ["future-record": .string("original")])
    }

    func testPairUsesOriginalQuestionOccurrenceOrderAndFullRecords() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let q = try question(anchor: anchor)
        let document = try record("document")
        let block = try record("block-link", block: q.blockID)
        var excerpt = try record("excerpt")
        excerpt.item = try TorahSemanticAnchorAssociation(anchor: anchor)
            .attaching(to: excerpt.item, location: excerpt.location)
        let records = [document, try record("topic", kind: .topic),
                       try record("elsewhere", block: "other-block"), block, excerpt]
        let projection = Sources(input: try input(q), records: records)
        XCTAssertEqual(projection.rows.map(\.record), [document, block, excerpt])
        let selection = try projection.comparisonSelection(
            for: [projection.rows[2].id, projection.rows[0].id], scope: scope())
        XCTAssertEqual(selection.firstOrdinal, 0)
        XCTAssertEqual(selection.secondOrdinal, 4)
        XCTAssertEqual(selection.citationSelection.target, .rows([0, 4]))
        XCTAssertEqual(selection.questionInput, projection.input)
        let fresh = Sources(input: projection.input, records: records)
        let state = try fresh.comparisonPresentation(for: selection, scope: scope())
        let pair = try XCTUnwrap(state.pair)
        XCTAssertEqual(pair.first.record, document)
        XCTAssertEqual(pair.second.record, excerpt)
        XCTAssertEqual(pair.first.location, .document)
        XCTAssertEqual(pair.second.location, .semantic)
        XCTAssertEqual(pair.input.records, records)
        XCTAssertEqual(pair.sources.map(\.association), [document.item, excerpt.item])
        XCTAssertEqual(state.firstID, 0)
        XCTAssertEqual(state.secondID, 4)
        XCTAssertTrue(state.isVisible)
        XCTAssertFalse(state.isChecking)
        XCTAssertFalse(state.awaitsReaderDismissal)
    }

    func testPairRequiresExactlyTwoEligibleQuestionOccurrences() throws {
        let q = try question()
        let records = [try record("first"), try record("second", block: q.blockID),
                       try record("third")]
        let projection = Sources(input: try input(q), records: records)
        XCTAssertThrowsError(try projection.comparisonSelection(for: [], scope: scope()))
        XCTAssertThrowsError(try projection.comparisonSelection(for: [projection.rows[0].id], scope: scope()))
        XCTAssertThrowsError(try projection.comparisonSelection(for: Set(projection.rows.map(\.id)), scope: scope()))
        XCTAssertNoThrow(try projection.comparisonSelection(
            for: [projection.rows[0].id, projection.rows[1].id], scope: scope()))

        let collision = try record("collision")
        let collisionTopic = try record("collision", kind: .topic)
        let elsewhere = try record("unrelated", block: "other-block")
        var malformed = try record("malformed")
        malformed.item.customMetadata?[TorahSemanticAnchorAssociation.metadataKey] = #"{"version":99}"#
        let current = Sources(input: projection.input,
            records: [records[0], records[1], collision, collisionTopic, elsewhere, malformed])
        XCTAssertEqual(current.rows.map(\.record), Array(records.prefix(2)))
        XCTAssertEqual(current.unavailableRecordCount, 2)
        let oldCollision = try XCTUnwrap(Sources(input: projection.input, records: [collision]).rows.first)
        let otherQuestion = try question(block: "other-block")
        let other = try XCTUnwrap(Sources(input: input(otherQuestion), records: [elsewhere]).rows.first)
        var formerlyValid = malformed
        formerlyValid.item.customMetadata?.removeValue(forKey: TorahSemanticAnchorAssociation.metadataKey)
        let oldMalformed = try XCTUnwrap(Sources(input: projection.input, records: [formerlyValid]).rows.first)
        for oldID in [oldCollision.id, other.id, oldMalformed.id] {
            XCTAssertThrowsError(try current.comparisonSelection(for: [current.rows[0].id, oldID], scope: scope()))
        }
        let foreign = try record("foreign", space: "another-space")
        let withForeign = Sources(input: projection.input, records: records + [foreign])
        XCTAssertEqual(withForeign.rows.count, 3)
        XCTAssertThrowsError(try withForeign.comparisonSelection(
            for: [withForeign.rows[0].id, withForeign.rows[1].id], scope: scope()))
    }

    func testSameReferenceTargetsRetainEditionQuotationAndOriginalProvenance() throws {
        let q = try question()
        let document = try record("same", edition: "edition \u{00e9}", role: .sourceQuote)
        let block = try record("same", block: q.blockID, edition: "edition e\u{301}", role: .context)
        let projection = Sources(input: try input(q), records: [document, block])
        XCTAssertEqual(projection.rows.count, 2)
        XCTAssertEqual(Set(projection.rows.map(\.id)).count, 2)
        let selection = try projection.comparisonSelection(for: Set(projection.rows.map(\.id)), scope: scope())
        let pair = try XCTUnwrap(projection.comparisonPresentation(for: selection, scope: scope()).pair)
        XCTAssertEqual(pair.first.id, 0)
        XCTAssertEqual(pair.second.id, 1)
        XCTAssertEqual(pair.sources.count, 2)
        XCTAssertNotEqual(pair.sources[0].id, pair.sources[1].id)
        XCTAssertEqual(pair.sources.map(\.association), [document.item, block.item])
        XCTAssertEqual(pair.first.record, document)
        XCTAssertEqual(pair.second.record, block)
        XCTAssertEqual(pair.first.record.item.role, .sourceQuote)
        XCTAssertEqual(pair.second.record.item.role, .context)
        XCTAssertNil(pair.sources[0].excerpt)
        XCTAssertNil(pair.sources[1].excerpt)
        let firstEdition = try XCTUnwrap(pair.sources[0].sourceContext?.editionID)
        let secondEdition = try XCTUnwrap(pair.sources[1].sourceContext?.editionID)
        XCTAssertEqual(Data(firstEdition.utf8), Data("edition \u{00e9}".utf8))
        XCTAssertEqual(Data(secondEdition.utf8), Data("edition e\u{301}".utf8))
        XCTAssertNotEqual(Data(firstEdition.utf8), Data(secondEdition.utf8))
        let reader = try projection.selection(for: projection.rows[0])
        XCTAssertTrue(reader.requiresExactSource)
        XCTAssertEqual(reader.expectedSource?.profileID, "original-profile")
        // The original persistent note identity deliberately drops installation
        // generation; reopening resolves the recorded edition through the live registry.
        XCTAssertNil(reader.expectedSource?.generationID)
        XCTAssertEqual(reader.expectedSource?.startLine, 7)
        XCTAssertEqual(reader.expectedSource?.endLine, 9)
        XCTAssertEqual(selection.citationSelection.citationInput.records, [document, block])
    }

    func testHiddenRecordsAndOriginalOrdinalChangesInvalidateComparison() throws {
        let q = try question()
        let first = try record("first")
        let second = try record("second", block: q.blockID)
        let hidden = try record("hidden", block: "elsewhere")
        let topic = try record("topic", kind: .topic)
        var malformed = try record("malformed")
        malformed.item.customMetadata?[TorahSemanticAnchorAssociation.metadataKey] = #"{"version":99}"#
        let records = [first, hidden, topic, second, malformed]
        let projection = Sources(input: try input(q), records: records)
        let selection = try projection.comparisonSelection(for: Set(projection.rows.map(\.id)), scope: scope())
        XCTAssertEqual(selection.firstOrdinal, 0)
        XCTAssertEqual(selection.secondOrdinal, 3)
        var variants: [[TorahStoredAssociationRecord]] = []
        func changed(_ mutation: (inout [TorahStoredAssociationRecord]) -> Void) {
            var values = records
            mutation(&values)
            variants.append(values)
        }
        changed { $0[1].item.labelHe = "השתנה מקור חבוי" }
        changed { $0[1].item.providerPayload = #"{"versionTitle":"changed"}"# }
        changed { $0[2].item.kind = .word }
        changed { $0[2].unknownFields["spaceId"] = .string("shadow") }
        changed { $0[2].item.unknownFields["labelHe"] = .string("shadow") }
        changed { $0[4].item.customMetadata?["future"] = "changed" }
        changed { $0[1].item.createdAt = Date(timeIntervalSinceReferenceDate: -0.0) }
        changed { $0[1].item.updatedAt = Date(timeIntervalSinceReferenceDate: 42) }
        variants.append([first, topic, hidden, second, malformed])
        variants.append([first, topic, second, malformed])
        variants.append(records + [try record("added", block: "elsewhere")])
        for records in variants {
            let fresh = Sources(input: projection.input, records: records)
            XCTAssertThrowsError(try fresh.validateComparisonSelection(selection, scope: scope()))
            XCTAssertThrowsError(try fresh.comparisonPresentation(for: selection, scope: scope()))
        }
        let pair = try XCTUnwrap(projection.comparisonPresentation(for: selection, scope: scope()).pair)
        XCTAssertEqual(pair.input.records, records)
        XCTAssertEqual(selection.citationSelection.citationInput.records, records)
    }

    func testFullQuestionAndBothGenerationsRemainRequired() throws {
        let q = try question()
        let records = [try record("first"), try record("second")]
        let projection = Sources(input: try input(q), records: records)
        let selection = try projection.comparisonSelection(for: Set(projection.rows.map(\.id)), scope: scope())
        XCTAssertThrowsError(try projection.validateComparisonSelection(selection, scope: scope(epoch: UUID())))
        XCTAssertThrowsError(try Sources(input: input(q, epoch: UUID()), records: records)
            .comparisonPresentation(for: selection, scope: scope()))
        var changed: [PinkhaOpenQuestion] = []
        var text = q; text.text += " אחר"; changed.append(text)
        var resolution = q; resolution.resolution += " changed"; changed.append(resolution)
        var resolved = q; resolved.state = .resolved; changed.append(resolved)
        var moved = q; moved.blockID = "other-block"; changed.append(moved)
        var updated = q; updated.updatedAt = Date(timeIntervalSince1970: 102); changed.append(updated)
        changed.append(try question())
        for current in changed {
            let fresh = Sources(input: try input(current), records: records)
            XCTAssertThrowsError(try fresh.validateComparisonSelection(selection, scope: scope()))
            XCTAssertThrowsError(try fresh.comparisonPresentation(for: selection, scope: scope()))
            XCTAssertThrowsError(try selection.questionInput.validate(
                questions: [current], spaceID: q.spaceID, objectID: q.objectID))
        }
        XCTAssertThrowsError(try selection.questionInput.validate(
            questions: [], spaceID: q.spaceID, objectID: q.objectID))
        XCTAssertThrowsError(try selection.questionInput.validate(
            questions: [q, q], spaceID: q.spaceID, objectID: q.objectID))
        XCTAssertNoThrow(try Sources(input: projection.input, records: records)
            .comparisonPresentation(for: selection, scope: scope()))
    }

    func testRawUnicodeScopeAndOccurrenceIDsCannotAliasThePair() throws {
        let composed = "\u{00e9}", decomposed = "e\u{301}"
        XCTAssertEqual(composed, decomposed)
        let q = try question(space: composed, object: composed, block: composed)
        let records = [try record(composed, space: composed, object: composed),
                       try record(decomposed, space: composed, object: composed)]
        let projection = Sources(input: try input(q), records: records)
        XCTAssertEqual(Set(projection.rows.map(\.id)).count, 2)
        let exactScope = try scope(space: composed, object: composed)
        let selection = try projection.comparisonSelection(for: Set(projection.rows.map(\.id)), scope: exactScope)
        let pair = try XCTUnwrap(projection.comparisonPresentation(for: selection, scope: exactScope).pair)
        XCTAssertEqual(pair.first.id, 0)
        XCTAssertEqual(pair.second.id, 1)
        XCTAssertEqual(Data(pair.first.record.item.id.utf8), Data(composed.utf8))
        XCTAssertEqual(Data(pair.second.record.item.id.utf8), Data(decomposed.utf8))
        XCTAssertThrowsError(try projection.validateComparisonSelection(
            selection, scope: scope(space: decomposed, object: composed)))
        XCTAssertThrowsError(try projection.comparisonPresentation(
            for: selection, scope: scope(space: composed, object: decomposed)))
        var alias = records[1]
        alias.item.id = composed
        let collision = Sources(input: projection.input, records: [records[0], alias])
        XCTAssertTrue(collision.rows.isEmpty)
        XCTAssertThrowsError(try collision.comparisonSelection(for: Set(projection.rows.map(\.id)), scope: exactScope))
        XCTAssertThrowsError(try collision.validateComparisonSelection(selection, scope: exactScope))
    }

    func testOriginalReaderRequiresRealDismissalFreshQuestionWitnessAndOneUse() throws {
        let q = try question()
        let records = [try record("first", role: .sourceQuote),
                       try record("second", block: q.blockID),
                       try record("hidden", block: "elsewhere")]
        let projection = Sources(input: try input(q), records: records)
        let selected = try projection.comparisonSelection(for: Set(projection.rows.map(\.id)), scope: scope())
        var state = try projection.comparisonPresentation(for: selected, scope: scope())
        let pair = try XCTUnwrap(state.pair)
        let exact = try projection.selection(for: projection.rows[0])
        let request = try state.beginReaderOpen(exact, pairID: pair.id, currentScope: scope())
        XCTAssertNil(try state.didDismiss(state.id, currentScope: scope()))
        XCTAssertThrowsError(try state.readerSelection(for: request,
            current: projection.validateComparisonSelection(selected, scope: scope()), currentScope: scope()))
        state.hide(UUID())
        XCTAssertTrue(state.isVisible)
        state.hide(state.id)
        XCTAssertTrue(state.awaitsReaderDismissal)
        XCTAssertNil(try state.didDismiss(UUID(), currentScope: scope()))
        let accepted = try XCTUnwrap(state.didDismiss(state.id, currentScope: scope()))
        XCTAssertNil(try state.didDismiss(state.id, currentScope: scope()))
        var changed = records
        changed[2].unknownFields["later"] = .bool(true)
        XCTAssertThrowsError(try Sources(input: projection.input, records: changed)
            .validateComparisonSelection(selected, scope: scope()))
        let fresh = Sources(input: projection.input, records: records)
        let current = try fresh.validateComparisonSelection(selected, scope: scope())
        let actual = try state.readerSelection(for: accepted, current: current, currentScope: scope())
        XCTAssertEqual(Data(actual.providerID.utf8), Data(exact.providerID.utf8))
        XCTAssertEqual(Data(actual.canonicalRef.utf8), Data(exact.canonicalRef.utf8))
        XCTAssertEqual(actual.expectedSource, exact.expectedSource)
        XCTAssertEqual(actual.sourceContext, exact.sourceContext)
        XCTAssertEqual(actual.displayMetadata, exact.displayMetadata)
        XCTAssertTrue(state.isClosed)
        XCTAssertThrowsError(try state.readerSelection(for: accepted, current: current, currentScope: scope()))
    }

    @MainActor
    func testHeldReaderCannotOpenAfterOriginalPresentationRetirementOrReplacement() async throws {
        let q = try question()
        let records = [try record("first"), try record("second", block: q.blockID)]
        let projection = Sources(input: try input(q), records: records)
        let selected = try projection.comparisonSelection(for: Set(projection.rows.map(\.id)), scope: scope())
        let currentScope = try scope()
        for replacement in [false, true] {
            var state = try projection.comparisonPresentation(for: selected, scope: currentScope)
            let pair = try XCTUnwrap(state.pair)
            _ = try state.beginReaderOpen(projection.selection(for: projection.rows[0]),
                                          pairID: pair.id, currentScope: currentScope)
            state.hide(state.id)
            let request = try XCTUnwrap(state.didDismiss(state.id, currentScope: currentScope))
            let next = try projection.comparisonPresentation(for: selected, scope: currentScope)
            let owner = HeldPresentation(state)
            let gate = HeldRecords()
            let pending = Task { @MainActor in
                let arrived = await gate.read()
                do {
                    let fresh = Sources(input: projection.input, records: arrived)
                    let current = try fresh.validateComparisonSelection(selected, scope: currentScope)
                    _ = try owner.state.readerSelection(for: request, current: current, currentScope: currentScope)
                    return true
                } catch { return false }
            }
            await gate.waitUntilReading()
            owner.state.retire()
            if replacement { owner.state = next }
            await gate.finish(records)
            let opened = await pending.value
            XCTAssertFalse(opened)
            XCTAssertEqual(owner.state.id, replacement ? next.id : state.id)
            XCTAssertNil(try owner.state.didDismiss(state.id, currentScope: currentScope))
        }
    }

    func testCancellationCannotPrepareOrReauthorizeQuestionComparison() async throws {
        let projection = Sources(input: try input(question()),
                                 records: [try record("first"), try record("second")])
        let ids = Set(projection.rows.map(\.id))
        let currentScope = try scope()
        let selected = try projection.comparisonSelection(for: ids, scope: currentScope)
        let cancelledSelection = Task {
            withUnsafeCurrentTask { $0?.cancel() }
            _ = try projection.comparisonSelection(for: ids, scope: currentScope)
            return true
        }
        do {
            _ = try await cancelledSelection.value
            XCTFail("A cancelled selection cannot create a pair ticket.")
        } catch { XCTAssertTrue(error is CancellationError) }
        let cancelledPresentation = Task {
            withUnsafeCurrentTask { $0?.cancel() }
            _ = try projection.comparisonPresentation(for: selected, scope: currentScope)
            return true
        }
        do {
            _ = try await cancelledPresentation.value
            XCTFail("A cancelled authorized read cannot install a comparison presentation.")
        } catch { XCTAssertTrue(error is CancellationError) }
        let gate = HeldRecords()
        let pending = Task {
            let records = await gate.read()
            let fresh = Sources(input: projection.input, records: records)
            _ = try fresh.validateComparisonSelection(selected, scope: currentScope)
            return true
        }
        await gate.waitUntilReading()
        pending.cancel()
        await gate.finish(selected.citationSelection.citationInput.records)
        do {
            _ = try await pending.value
            XCTFail("A cancelled suspended read cannot authorize the original reader handoff.")
        } catch { XCTAssertTrue(error is CancellationError) }
    }

    func testLargeMixedQuestionPairRetainsEveryUnselectedOriginalWitness() throws {
        let q = try question()
        let records = try (0..<512).map { index in
            try record("source-\(index)",
                block: index.isMultiple(of: 11) ? "elsewhere" : (index.isMultiple(of: 2) ? q.blockID : nil),
                kind: index.isMultiple(of: 7) ? .topic : .ref,
                edition: "edition-\(index % 3)")
        }
        let projection = Sources(input: try input(q), records: records)
        XCTAssertEqual(projection.rows.count, 398)
        let first = try XCTUnwrap(projection.rows.first { $0.record.item.id == "source-17" })
        let second = try XCTUnwrap(projection.rows.first { $0.record.item.id == "source-510" })
        let selected = try projection.comparisonSelection(for: [second.id, first.id], scope: scope())
        XCTAssertEqual(selected.firstOrdinal, 17)
        XCTAssertEqual(selected.secondOrdinal, 510)
        let pair = try XCTUnwrap(projection.comparisonPresentation(for: selected, scope: scope()).pair)
        XCTAssertEqual(pair.first.record, records[17])
        XCTAssertEqual(pair.second.record, records[510])
        XCTAssertEqual(pair.input.records, records)
        XCTAssertEqual(pair.sources.map(\.association), [records[17].item, records[510].item])
        var hidden = records
        hidden[11].unknownFields["changed-unrelated-payload"] = .bool(true)
        XCTAssertThrowsError(try Sources(input: projection.input, records: hidden)
            .validateComparisonSelection(selected, scope: scope()))
        XCTAssertEqual(selected.citationSelection.citationInput.records.count, 512)
    }

    @MainActor
    private final class HeldPresentation {
        var state: Comparison.Presentation
        init(_ state: Comparison.Presentation) { self.state = state }
    }

    private actor HeldRecords {
        private var continuation: CheckedContinuation<[TorahStoredAssociationRecord], Never>?
        private var waiting: [CheckedContinuation<Void, Never>] = []
        private var isReading = false

        func read() async -> [TorahStoredAssociationRecord] {
            await withCheckedContinuation { continuation in
                precondition(self.continuation == nil)
                self.continuation = continuation
                isReading = true
                waiting.forEach { $0.resume() }
                waiting = []
            }
        }

        func waitUntilReading() async {
            if isReading { return }
            await withCheckedContinuation { waiting.append($0) }
        }

        func finish(_ records: [TorahStoredAssociationRecord]) {
            guard let continuation else { preconditionFailure("Expected one pending original record read.") }
            self.continuation = nil
            continuation.resume(returning: records)
        }
    }
}
