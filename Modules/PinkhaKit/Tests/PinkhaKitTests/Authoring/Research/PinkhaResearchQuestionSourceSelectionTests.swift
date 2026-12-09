import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

final class PinkhaResearchQuestionSourceSelectionTests: XCTestCase {
    private typealias Sources = PinkhaResearchQuestionSources
    private typealias Citation = PinkhaResearchCitationReview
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

    private func loaded(_ projection: Sources, scope: Citation.Scope? = nil,
                        locale: Locale? = nil,
                        style: TorahReferenceFormatStyle = .localized) throws -> Citation.Presentation {
        let currentScope = try scope ?? self.scope()
        let original = try projection.citationInput(scope: currentScope)
        var state = Citation.Presentation()
        let read = state.beginRead(scope: currentScope, locale: locale ?? he, style: style)
        XCTAssertTrue(try state.completeRead(original.records, for: read, currentScope: currentScope))
        return state
    }

    func testSelectedQuestionOccurrencesReuseOriginalCitationOrdinalsAndOrder() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")
        let q = try question(anchor: anchor)
        let document = try record("same")
        let block = try record("same", block: q.blockID, role: .sourceQuote)
        var excerpt = try record("excerpt")
        excerpt.item = try TorahSemanticAnchorAssociation(anchor: anchor)
            .attaching(to: excerpt.item, location: excerpt.location)
        let records = [document, try record("topic", kind: .topic),
                       try record("unrelated", block: "other-block"), block, excerpt]
        let projection = Sources(input: try input(q), records: records)
        XCTAssertEqual(projection.rows.map(\.record), [document, block, excerpt])
        XCTAssertEqual(Set(projection.rows.map(\.id)).count, 3)
        let selection = try projection.citationSelection(
            for: Set([projection.rows[2].id, projection.rows[0].id, projection.rows[1].id]),
            scope: scope())
        XCTAssertEqual(selection.target, .rows([0, 3, 4]))
        XCTAssertEqual(selection.citationInput.records, records)
        XCTAssertEqual(selection.questionInput, projection.input)
        var state = try loaded(projection, style: .canonical)
        let review = try XCTUnwrap(state.review)
        let request = try state.beginCopy(selection.target, reviewID: review.id,
            currentScope: scope(), locale: he, style: .canonical)
        let current = try projection.validateCitationSelection(selection, scope: scope())
        XCTAssertEqual(try state.copyText(for: request, current: current, locale: he, style: .canonical),
                       "Genesis 1:1\nGenesis 1:1\nGenesis 1:1")
        XCTAssertNil(state.copiedCount, "Full validation is not the synchronous clipboard completion.")
        XCTAssertTrue(state.completeCopy(request))
        XCTAssertEqual(state.copiedCount, 3, "Same reference at distinct original targets is not deduplicated.")
        XCTAssertEqual(projection.rows.map(\.scope), [.document, .block, .excerpt])
    }

    func testOnlyEligibleExactQuestionRowsCanBecomeCopyTargets() throws {
        let q = try question()
        let readInput = try input(q)
        let valid = try record("valid")
        let duplicate = try record("collision")
        var malformed = try record("malformed")
        malformed.item.customMetadata?[TorahSemanticAnchorAssociation.metadataKey] = #"{"version":99}"#
        let topic = try record("collision", kind: .topic)
        let unrelated = try record("unrelated", block: "other-block")
        let records = [valid, duplicate, topic, malformed, unrelated]
        let projection = Sources(input: readInput, records: records)
        XCTAssertEqual(projection.rows.map(\.record), [valid])
        XCTAssertEqual(projection.unavailableRecordCount, 2)
        XCTAssertThrowsError(try projection.citationSelection(for: [], scope: scope()))
        let formerlyEligible = Sources(input: readInput, records: [duplicate])
        let oldID = try XCTUnwrap(formerlyEligible.rows.first).id
        XCTAssertThrowsError(try projection.citationSelection(for: [oldID], scope: scope()))
        XCTAssertThrowsError(try projection.citationSelection(for: [projection.rows[0].id, oldID], scope: scope()))
        let changedQuestion = try question(block: "other-block")
        let elsewhere = Sources(input: try input(changedQuestion), records: [unrelated])
        let unrelatedID = try XCTUnwrap(elsewhere.rows.first).id
        XCTAssertThrowsError(try projection.citationSelection(for: [unrelatedID], scope: scope()))
        let selected = try projection.citationSelection(for: [projection.rows[0].id], scope: scope())
        XCTAssertEqual(selected.target, .rows([0]))
        XCTAssertEqual(selected.citationInput.records, records, "Unavailable and unrelated records remain in the witness.")
    }

    func testRawUnicodeScopeAndIdentityCannotAliasASelection() throws {
        let composed = "\u{00e9}", decomposed = "e\u{301}"
        XCTAssertEqual(composed, decomposed)
        let q = try question(space: composed, object: composed, block: composed)
        let records = [try record(composed, space: composed, object: composed),
                       try record(decomposed, space: composed, object: composed)]
        let projection = Sources(input: try input(q), records: records)
        XCTAssertEqual(Set(projection.rows.map(\.id)).count, 2)
        let exactScope = try scope(space: composed, object: composed)
        let selection = try projection.citationSelection(for: Set(projection.rows.map(\.id)), scope: exactScope)
        XCTAssertEqual(selection.target, .rows([0, 1]))
        XCTAssertThrowsError(try projection.citationInput(scope: scope(space: decomposed, object: composed)))
        XCTAssertThrowsError(try projection.citationSelection(for: Set(projection.rows.map(\.id)),
            scope: scope(space: composed, object: decomposed)))
        var foreign = records[0]
        foreign.spaceId = decomposed
        let withForeign = Sources(input: projection.input, records: records + [foreign])
        XCTAssertEqual(withForeign.rows.count, 2, "The existing projection does not match a Unicode-normalized foreign scope.")
        XCTAssertThrowsError(try withForeign.citationInput(scope: exactScope))
        XCTAssertThrowsError(try withForeign.citationSelection(for: [projection.rows[0].id], scope: exactScope))
        XCTAssertThrowsError(try withForeign.validateCitationSelection(selection, scope: exactScope))
    }

    func testEveryHiddenRecordAndOriginalOrderRemainsInCopyWitness() throws {
        let q = try question()
        let chosen = try record("chosen")
        let hidden = try record("hidden", block: "other-block")
        let topic = try record("topic", kind: .topic)
        var unavailable = try record("future")
        unavailable.item.customMetadata?[TorahSemanticAnchorAssociation.metadataKey] = #"{"version":99}"#
        let records = [chosen, hidden, topic, unavailable]
        let projection = Sources(input: try input(q), records: records)
        let selection = try projection.citationSelection(for: [projection.rows[0].id], scope: scope())
        var variants: [[TorahStoredAssociationRecord]] = []
        func changed(_ mutation: (inout [TorahStoredAssociationRecord]) -> Void) {
            var current = records
            mutation(&current)
            variants.append(current)
        }
        changed { $0[1].item.labelHe = "תווית חבויה השתנתה" }
        changed { $0[1].item.providerPayload = #"{"versionTitle":"new edition"}"# }
        changed { $0[2].item.kind = .word }
        changed { $0[2].unknownFields["spaceId"] = .string("shadow key") }
        changed { $0[2].item.unknownFields["labelHe"] = .string("shadow label") }
        changed { $0[3].item.customMetadata?["future"] = "changed" }
        changed { $0[1].item.createdAt = Date(timeIntervalSinceReferenceDate: -0.0) }
        changed { $0[1].item.updatedAt = Date(timeIntervalSinceReferenceDate: 42) }
        variants.append([chosen, topic, hidden, unavailable])
        variants.append([chosen, topic, unavailable])
        variants.append(records + [try record("added", block: "other-block")])
        for current in variants {
            let reread = Sources(input: projection.input, records: current)
            XCTAssertThrowsError(try reread.validateCitationSelection(selection, scope: scope()))
        }
        XCTAssertNoThrow(try Sources(input: projection.input, records: records)
            .validateCitationSelection(selection, scope: scope()))
        XCTAssertEqual(selection.citationInput.records, records)
    }

    func testSelectedEditionRoleAndUnknownPayloadCannotChangeDuringCopy() throws {
        let q = try question()
        let original = try record("chosen", role: .sourceQuote)
        let projection = Sources(input: try input(q), records: [original])
        let row = try XCTUnwrap(projection.rows.first)
        let selection = try projection.citationSelection(for: [row.id], scope: scope())
        let navigation = try projection.selection(for: row)
        XCTAssertEqual(navigation.expectedSource?.editionID, "original-edition")
        XCTAssertEqual(navigation.expectedSource?.profileID, "original-profile")
        XCTAssertEqual(navigation.expectedSource?.startLine, 7)
        XCTAssertEqual(navigation.expectedSource?.endLine, 9)
        XCTAssertTrue(navigation.requiresExactSource)
        var otherRole = original; otherRole.item.role = .context
        var otherMetadata = original; otherMetadata.item.customMetadata?["future"] = "later"
        var shadow = original; shadow.item.unknownFields["id"] = .string("same encoded field, changed shadow")
        var rawLabel = original; rawLabel.item.labelEn = "e\u{301}"
        let edition = try record("chosen", edition: "new-edition", role: .sourceQuote)
        for current in [[], [otherRole], [otherMetadata], [shadow], [rawLabel], [edition],
                        [original, original], [try record("chosen", block: "block", role: .sourceQuote)]] {
            XCTAssertThrowsError(try Sources(input: projection.input, records: current)
                .validateCitationSelection(selection, scope: scope()))
        }
        XCTAssertEqual(selection.citationInput.records[0].item.role, .sourceQuote)
        XCTAssertEqual(selection.citationInput.records[0], original)
    }

    func testBothGenerationsAndFullQuestionRetireTheSelection() throws {
        let q = try question()
        let records = [try record("chosen")]
        let projection = Sources(input: try input(q), records: records)
        let selection = try projection.citationSelection(for: [projection.rows[0].id], scope: scope())
        XCTAssertThrowsError(try projection.validateCitationSelection(selection, scope: scope(epoch: UUID())))
        XCTAssertThrowsError(try Sources(input: input(q, epoch: UUID()), records: records)
            .validateCitationSelection(selection, scope: scope()))
        var variants: [PinkhaOpenQuestion] = []
        var text = q; text.text += " changed"; variants.append(text)
        var resolution = q; resolution.resolution += " נוסף"; variants.append(resolution)
        var resolved = q; resolved.state = .resolved; variants.append(resolved)
        var moved = q; moved.blockID = "other-block"; variants.append(moved)
        var updated = q; updated.updatedAt = Date(timeIntervalSince1970: 102); variants.append(updated)
        for current in variants {
            XCTAssertThrowsError(try Sources(input: input(current), records: records)
                .validateCitationSelection(selection, scope: scope()))
            XCTAssertThrowsError(try selection.questionInput.validate(questions: [current],
                spaceID: q.spaceID, objectID: q.objectID))
        }
        XCTAssertThrowsError(try selection.questionInput.validate(questions: [], spaceID: q.spaceID, objectID: q.objectID))
        XCTAssertThrowsError(try selection.questionInput.validate(questions: [q, q], spaceID: q.spaceID, objectID: q.objectID))
        XCTAssertNoThrow(try projection.validateCitationSelection(selection, scope: scope()))
    }

    func testAllOriginalFormatsLocalesAndExactUnicodeLabelsArePreserved() throws {
        let q = try question()
        var first = try record("first")
        first.item.customMetadata?[TorahAssociationDisplayFormatter.customLabelKey] = "  \u{200F}בְּרֵאשִׁית e\u{301}  "
        var last = try record("last", block: q.blockID, role: .sourceQuote)
        last.item.customMetadata?["qualifiedLabelHe"] = "ספר בראשית — א׳:א׳ \u{200F}"
        last.item.customMetadata?["qualifiedLabelEn"] = "Genesis, chapter 1, verse 1"
        let records = [first, try record("unrelated", block: "another-block"), last]
        let projection = Sources(input: try input(q), records: records)
        let selected = try projection.citationSelection(for: Set(projection.rows.map(\.id)), scope: scope())
        for locale in [he, en] {
            for style in TorahReferenceFormatStyle.allCases {
                var state = try loaded(projection, locale: locale, style: style)
                let review = try XCTUnwrap(state.review)
                let request = try state.beginCopy(selected.target, reviewID: review.id,
                    currentScope: scope(), locale: locale, style: style)
                let current = try projection.validateCitationSelection(selected, scope: scope())
                let text = try state.copyText(for: request, current: current, locale: locale, style: style)
                let expected = [first, last].map {
                    TorahAssociationDisplayFormatter.label(for: $0.item, locale: locale, style: style)
                }.joined(separator: "\n")
                XCTAssertEqual(Data(text.utf8), Data(expected.utf8))
                XCTAssertTrue(state.completeCopy(request))
                XCTAssertEqual(state.copiedCount, 2)
                XCTAssertEqual(review.input.records, records)
            }
        }
    }

    @MainActor
    func testPendingOriginalReadCannotCompleteCopyAfterPresentationRetirement() async throws {
        let q = try question()
        let records = [try record("chosen"), try record("hidden", block: "elsewhere")]
        let projection = Sources(input: try input(q), records: records)
        let selection = try projection.citationSelection(for: [projection.rows[0].id], scope: scope())
        var state = try loaded(projection)
        let review = try XCTUnwrap(state.review)
        let request = try state.beginCopy(selection.target, reviewID: review.id,
            currentScope: scope(), locale: he, style: .localized)
        let gate = HeldRecords()
        let pending = Task { await gate.read() }
        await gate.waitUntilReading()
        state.discard()
        await gate.finish(records)
        let arrived = await pending.value
        let fresh = Sources(input: projection.input, records: arrived)
        let validated = try fresh.validateCitationSelection(selection, scope: scope())
        XCTAssertThrowsError(try state.copyText(for: request, current: validated, locale: he, style: .localized))
        XCTAssertFalse(state.completeCopy(request))
        XCTAssertNil(state.copiedCount)
        XCTAssertNil(state.review)
        state = try loaded(fresh)
        let newReview = try XCTUnwrap(state.review)
        XCTAssertNotEqual(newReview.id, review.id)
        XCTAssertThrowsError(try state.beginCopy(selection.target, reviewID: review.id,
            currentScope: scope(), locale: he, style: .localized))
        XCTAssertNoThrow(try state.beginCopy(selection.target, reviewID: newReview.id,
            currentScope: scope(), locale: he, style: .localized))
    }

    func testCancellationAndSingleUseClipboardFeedbackStayOriginal() async throws {
        let projection = Sources(input: try input(question()), records: [try record("chosen")])
        let selectedIDs = Set(projection.rows.map(\.id))
        let currentScope = try scope()
        let selection = try projection.citationSelection(for: selectedIDs, scope: currentScope)
        let cancelledSelection = Task {
            withUnsafeCurrentTask { $0?.cancel() }
            return try projection.citationSelection(for: selectedIDs, scope: currentScope)
        }
        do {
            _ = try await cancelledSelection.value
            XCTFail("A cancelled selection must not produce a request.")
        } catch { XCTAssertTrue(error is CancellationError) }
        let cancelledValidation = Task {
            withUnsafeCurrentTask { $0?.cancel() }
            return try projection.validateCitationSelection(selection, scope: currentScope)
        }
        do {
            _ = try await cancelledValidation.value
            XCTFail("A cancelled original reread must not authorize Copy.")
        } catch { XCTAssertTrue(error is CancellationError) }
        var state = try loaded(projection)
        let review = try XCTUnwrap(state.review)
        let request = try state.beginCopy(selection.target, reviewID: review.id,
            currentScope: scope(), locale: he, style: .localized)
        XCTAssertThrowsError(try state.beginCopy(selection.target, reviewID: review.id,
            currentScope: scope(), locale: he, style: .localized))
        _ = try state.copyText(for: request, current: projection.validateCitationSelection(selection, scope: scope()),
                               locale: he, style: .localized)
        XCTAssertNil(state.copiedCount)
        XCTAssertTrue(state.completeCopy(request))
        XCTAssertEqual(state.copiedCount, 1)
        XCTAssertFalse(state.completeCopy(request))
        let failed = try state.beginCopy(selection.target, reviewID: review.id,
            currentScope: scope(), locale: he, style: .localized)
        XCTAssertTrue(state.failCopy(TorahAssociationRepositoryError.permissionDenied, for: failed))
        XCTAssertFalse(state.completeCopy(failed))
        XCTAssertFalse(state.isCopying)
        XCTAssertNil(state.copiedCount)
        XCTAssertNil(state.review)
    }

    func testLargeQuestionSourceSelectionPreservesAllRecordsWithoutDeduplication() throws {
        let q = try question()
        let records = try (0..<512).map { index in
            try record("source-\(index)",
                block: index.isMultiple(of: 11) ? "elsewhere" : (index.isMultiple(of: 2) ? q.blockID : nil),
                kind: index.isMultiple(of: 7) ? .topic : .ref,
                edition: "edition-\(index % 3)")
        }
        let projection = Sources(input: try input(q), records: records)
        XCTAssertEqual(projection.rows.count, 398)
        let ordinals = (0..<512).filter {
            $0.isMultiple(of: 17) && !$0.isMultiple(of: 7) && !$0.isMultiple(of: 11)
        }
        XCTAssertEqual(ordinals.count, 24)
        XCTAssertEqual(ordinals.first, 17)
        XCTAssertEqual(ordinals.last, 510)
        let chosenItems = Set(ordinals.map { "source-\($0)" })
        let ids = Set(projection.rows.reversed().filter { chosenItems.contains($0.record.item.id) }.map(\.id))
        let selection = try projection.citationSelection(for: ids, scope: scope())
        XCTAssertEqual(selection.target, .rows(ordinals))
        XCTAssertEqual(selection.citationInput.records, records)
        var state = try loaded(projection, style: .canonical)
        let review = try XCTUnwrap(state.review)
        let request = try state.beginCopy(selection.target, reviewID: review.id,
            currentScope: scope(), locale: he, style: .canonical)
        let text = try state.copyText(for: request,
            current: projection.validateCitationSelection(selection, scope: scope()), locale: he, style: .canonical)
        XCTAssertEqual(text, Array(repeating: "Genesis 1:1", count: 24).joined(separator: "\n"))
        XCTAssertTrue(state.completeCopy(request))
        XCTAssertEqual(state.copiedCount, 24)
        var hidden = records
        hidden[11].unknownFields["later"] = .bool(true)
        XCTAssertThrowsError(try Sources(input: projection.input, records: hidden)
            .validateCitationSelection(selection, scope: scope()))
        XCTAssertEqual(selection.citationInput.records, records)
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
