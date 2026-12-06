import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

final class PinkhaDocumentReferenceComparisonTests: XCTestCase {
    private typealias Comparison = PinkhaDocumentReferenceComparison
    private let epoch = UUID(uuidString: "4C05129A-1765-4A1C-8FF5-A6F5A782C50F")!
    private let time = Date(timeIntervalSinceReferenceDate: 123)

    private func scope(_ space: String = "space", object: String = "object",
                       epoch: UUID? = nil) throws -> Comparison.Scope {
        try .init(spaceID: space, objectID: object, snapshotID: epoch ?? self.epoch)
    }
    private func record(_ id: String = "association", block: String? = nil,
                        kind: TorahAssociationKind = .ref) -> TorahStoredAssociationRecord {
        let target: TorahAssociationTarget = if let block {
            .block(objectId: "object", blockId: block)
        } else { .object(objectId: "object") }
        return .init(location: .init(spaceId: "space", target: target),
            item: .init(id: id, kind: kind, role: .context, providerID: "sefaria",
                externalID: "Genesis 1:1", canonicalKey: "Genesis 1:1",
                labelHe: "בְּרֵאשִׁית א׳:א׳ e\u{301}", labelEn: "Genesis 1:1",
                rawInput: "בראשית א א", providerPayload: #"{"versionTitle":"original title"}"#,
                createdAt: Date(timeIntervalSinceReferenceDate: 0),
                updatedAt: Date(timeIntervalSinceReferenceDate: 41),
                customMetadata: ["customLabel": "מקור מקורי"], unknownFields: ["opaque": .string("é")]),
            unknownFields: ["location-proof": .string("א")])
    }
    private func input(_ records: [TorahStoredAssociationRecord],
                       scope: Comparison.Scope? = nil) throws -> Comparison.Input {
        try .init(scope: scope ?? self.scope(), records: records)
    }
    private func loaded(_ records: [TorahStoredAssociationRecord]) throws -> Comparison.Presentation {
        var state = Comparison.Presentation()
        let request = try state.beginRead(scope: scope())
        XCTAssertTrue(try state.completeRead(input(records), for: request, currentScope: scope(), reviewedAt: time))
        return state
    }
    private func selected(_ records: [TorahStoredAssociationRecord], first: Int = 0,
                          second: Int = 1) throws -> Comparison.Presentation {
        var state = try loaded(records)
        let review = try XCTUnwrap(state.review)
        try state.choose(.first, rowID: first, reviewID: review.id, currentScope: scope())
        try state.choose(.second, rowID: second, reviewID: review.id, currentScope: scope())
        return state
    }
    private func compared(_ records: [TorahStoredAssociationRecord]) throws -> Comparison.Presentation {
        var state = try selected(records)
        let request = try state.beginCompare(reviewID: XCTUnwrap(state.review).id, currentScope: scope())
        XCTAssertTrue(try state.completeCompare(request, current: input(records), currentScope: scope()))
        return state
    }
    private func selection() -> TorahInspectorSelection {
        .init(providerID: "sefaria", canonicalRef: "Genesis 1",
              preferredSegmentRef: "Genesis 1:1",
              displayMetadata: .init(english: "Genesis 1:1", hebrew: "בְּרֵאשִׁית א׳:א׳"))
    }

    func testOrderedDuplicateOccurrencesKeepEveryOriginalRecordAndTransientCarrier() throws {
        let first = record("same")
        let block = record("same", block: "original-block")
        var semantic = record("same")
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "space", objectID: "object", id: epoch)
        semantic.item = try TorahSemanticAnchorAssociation(anchor: anchor).attaching(
            to: semantic.item, location: semantic.location)
        let records = [first, record("topic", kind: .topic), block, semantic, first]
        let review = try Comparison.Review(input: input(records), reviewedAt: time)
        XCTAssertEqual(review.rows.map(\.id), [0, 2, 3, 4])
        XCTAssertEqual(review.rows.map(\.record), [first, block, semantic, first])
        XCTAssertEqual(review.rows.map(\.location), [.document, .block, .semantic, .document])
        XCTAssertEqual(review.otherKindCount, 1)
        let sources = try review.rows.map { try XCTUnwrap($0.source) }
        XCTAssertEqual(Set(sources.map(\.id)).count, 4)
        XCTAssertEqual(sources.map(\.association), review.rows.map(\.record.item))
        XCTAssertTrue(sources.allSatisfy { $0.excerpt == nil && $0.capturedDocument == nil && $0.group.isEmpty })
        XCTAssertTrue(sources.allSatisfy { $0.collectedAt == time })
        XCTAssertEqual(Data(sources[0].association.labelHe.utf8), Data(first.item.labelHe.utf8))
        XCTAssertEqual(sources[2].association.customMetadata, semantic.item.customMetadata)
        XCTAssertTrue(review.input.matches(try input(records)))
    }

    func testOriginalExactEditionResolverIsUsedAndDisplayTitleNeverBecomesIdentity() throws {
        var values: [TorahStoredAssociationRecord] = []
        var contexts: [TorahSourceReference] = []
        for edition in ["מהדורה e\u{301}", "מהדורה é"] {
            let source = TorahSourceReference(providerID: "otzaria", stableBookID: "original-book",
                editionID: edition, profileID: "profile", generationID: "installation",
                canonicalRef: "original-book:20-22", sectionRef: "section", startLine: 20, endLine: 22)
            let identity = try TorahNoteSourceIdentity(source: source)
            var value = record("same")
            value.item.providerID = source.providerID
            value.item.canonicalKey = source.canonicalRef; value.item.externalID = source.canonicalRef
            value.item.customMetadata?[TorahNoteSourceIdentity.metadataKey] = try identity.encodedMetadata()
            values.append(value); contexts.append(try XCTUnwrap(identity.persistentSource))
        }
        values.append(record("unversioned"))
        let review = try Comparison.Review(input: input(values), reviewedAt: time)
        for index in 0..<2 {
            let carrier = try XCTUnwrap(review.rows[index].source)
            let original = try TorahAssociationInspectorSelection.resolve(values[index].item)
            XCTAssertEqual(carrier.sourceContext, contexts[index])
            XCTAssertEqual(try carrier.selection.expectedSource, original.expectedSource)
            XCTAssertEqual(try carrier.selection.sourceContext, contexts[index])
            XCTAssertNil(carrier.sourceContext?.generationID, "Original persistent identity is generation-independent")
        }
        XCTAssertNotEqual(contexts[0], contexts[1], "Canonical String equivalence is not edition identity")
        XCTAssertNil(try XCTUnwrap(review.rows[2].source).sourceContext)
        XCTAssertNil(try XCTUnwrap(review.rows[2].source).excerpt)
        XCTAssertEqual(review.rows[2].record.item.providerPayload, values[2].item.providerPayload)
    }

    func testMalformedSourceAndSemanticMetadataStayVisibleAndCannotBeSelected() throws {
        var badSource = record("bad-source")
        badSource.item.customMetadata?[TorahNoteSourceIdentity.metadataKey] = #"{"version":999}"#
        var badSemantic = record("bad-anchor")
        badSemantic.item.customMetadata?[TorahSemanticAnchorAssociation.metadataKey] = #"{"version":999}"#
        var badReference = record("bad-ref"); badReference.item.externalID = ""
        var state = try loaded([record(), badSource, badSemantic, badReference])
        let review = try XCTUnwrap(state.review)
        XCTAssertEqual(review.rows.count, 4)
        XCTAssertEqual(review.rows.map(\.record), [record(), badSource, badSemantic, badReference])
        XCTAssertNotNil(review.rows[0].source)
        XCTAssertNil(review.rows[1].source); XCTAssertNil(review.rows[2].source); XCTAssertNil(review.rows[3].source)
        XCTAssertEqual(review.rows[2].location, .invalidSemantic)
        for index in 1...3 {
            XCTAssertThrowsError(try state.choose(.first, rowID: index, reviewID: review.id, currentScope: scope()))
        }
        XCTAssertNil(state.firstID)
        XCTAssertThrowsError(try state.choose(.first, rowID: 10, reviewID: review.id, currentScope: scope()))
    }

    func testExplicitTwoOccurrenceChoiceKeepsDirectionAndRefusesSameOrOldReview() throws {
        let records = [record("same"), record("same")]
        var state = try loaded(records)
        let review = try XCTUnwrap(state.review)
        XCTAssertThrowsError(try state.beginCompare(reviewID: review.id, currentScope: scope()))
        try state.choose(.first, rowID: 0, reviewID: review.id, currentScope: scope())
        try state.choose(.second, rowID: 0, reviewID: review.id, currentScope: scope())
        XCTAssertThrowsError(try state.beginCompare(reviewID: review.id, currentScope: scope()))
        try state.choose(.first, rowID: 1, reviewID: review.id, currentScope: scope())
        XCTAssertThrowsError(try state.beginCompare(reviewID: UUID(), currentScope: scope()))
        let request = try state.beginCompare(reviewID: review.id, currentScope: scope())
        XCTAssertThrowsError(try state.choose(.second, rowID: 1, reviewID: review.id, currentScope: scope()))
        XCTAssertTrue(try state.completeCompare(request, current: input(records), currentScope: scope()))
        let pair = try XCTUnwrap(state.pair)
        XCTAssertEqual(pair.first.id, 1); XCTAssertEqual(pair.second.id, 0)
        XCTAssertNotEqual(pair.sources[0].id, pair.sources[1].id)
        XCTAssertEqual(pair.sources.map(\.association), [records[1].item, records[0].item])
        XCTAssertFalse(try state.completeCompare(request, current: input(records), currentScope: scope()))
    }

    func testEveryOriginalPayloadFieldOrderAndUnselectedRecordAreRereadBeforeCompare() throws {
        let original = record()
        var variants: [TorahStoredAssociationRecord] = []
        func changed(_ mutate: (inout TorahStoredAssociationRecord) -> Void) {
            var value = original; mutate(&value); variants.append(value)
        }
        changed { $0.blockId = "block" }; changed { $0.item.id = "replacement" }
        changed { $0.item.kind = .topic }; changed { $0.item.role = .sourceQuote }
        changed { $0.item.providerID = "other" }; changed { $0.item.externalID = "other" }
        changed { $0.item.canonicalKey = "Genesis 1:2" }; changed { $0.item.labelHe += "!" }
        changed { $0.item.labelEn = nil }; changed { $0.item.rawInput = "changed" }
        changed { $0.item.providerPayload = "{}" }; changed { $0.item.createdAt = Date(timeIntervalSinceReferenceDate: -0.0) }
        changed { $0.item.updatedAt = nil }; changed { $0.item.customMetadata?["customLabel"] = "changed" }
        changed { $0.item.unknownFields["id"] = .string("shadow") }
        changed { $0.unknownFields["item"] = .string("shadow") }
        let records = [original, record("second"), original]
        for variant in variants {
            var state = try selected(records)
            let request = try state.beginCompare(reviewID: XCTUnwrap(state.review).id, currentScope: scope())
            var current = records; current[2] = variant
            XCTAssertFalse(try input(records).matches(input(current)))
            XCTAssertThrowsError(try state.completeCompare(request, current: input(current), currentScope: scope()))
            XCTAssertNil(state.pair)
        }
        for current in [[records[1], records[0], records[2]], Array(records.prefix(2)), records + [record("extra")]] {
            var state = try selected(records)
            let request = try state.beginCompare(reviewID: XCTUnwrap(state.review).id, currentScope: scope())
            XCTAssertThrowsError(try state.completeCompare(request, current: input(current), currentScope: scope()))
        }
        var foreign = original; foreign.spaceId = "other"
        XCTAssertThrowsError(try input([foreign]))
        foreign = original; foreign.objectId = "other"
        XCTAssertThrowsError(try input([foreign]))
    }

    func testExactUTF8ScopeAndRecordAliasesCannotAuthorizeComparisonOrReader() throws {
        XCTAssertNotEqual(try scope("spacé"), try scope("space\u{301}"))
        XCTAssertNotEqual(try scope(object: "objé"), try scope(object: "obje\u{301}"))
        var first = record(); first.item.labelHe = "é"
        let records = [first, record("other")]
        var state = try selected(records)
        let request = try state.beginCompare(reviewID: XCTUnwrap(state.review).id, currentScope: scope())
        var alias = records; alias[0].item.labelHe = "e\u{301}"
        XCTAssertEqual(alias[0].item.labelHe, first.item.labelHe)
        XCTAssertThrowsError(try state.completeCompare(request, current: input(alias), currentScope: scope()))
        XCTAssertThrowsError(try state.completeCompare(request, current: input(records), currentScope: scope(epoch: UUID())))
        state = try compared(records)
        let pair = try XCTUnwrap(state.pair)
        let open = try state.beginReaderOpen(selection(), pairID: pair.id, currentScope: scope())
        state.hide(state.id)
        _ = try XCTUnwrap(state.didDismiss(state.id, currentScope: scope()))
        XCTAssertThrowsError(try state.readerSelection(for: open, current: input(alias), currentScope: scope()))
    }

    func testReadReplacementFailureCancelAndGenerationRetireLatePublication() throws {
        var state = Comparison.Presentation()
        let a = try state.beginRead(scope: scope())
        let b = try state.beginRead(scope: scope())
        XCTAssertFalse(try state.completeRead(input([record()]), for: a, currentScope: scope()))
        XCTAssertFalse(state.failRead(URLError(.timedOut), for: a))
        XCTAssertTrue(try state.completeRead(input([record()]), for: b, currentScope: scope()))
        let accepted = try XCTUnwrap(state.review)
        let c = try state.beginRead(scope: scope())
        XCTAssertNil(state.review)
        XCTAssertThrowsError(try state.completeRead(input([record()]), for: c, currentScope: scope(epoch: UUID())))
        XCTAssertTrue(state.failRead(Comparison.Failure.changed, for: c))
        XCTAssertNotNil(state.error)
        XCTAssertFalse(try state.completeRead(input([record()]), for: c, currentScope: scope()))
        let d = try state.beginRead(scope: scope())
        state.cancel()
        XCTAssertFalse(try state.completeRead(input([record()]), for: d, currentScope: scope()))
        XCTAssertThrowsError(try state.choose(.first, rowID: 0, reviewID: accepted.id, currentScope: scope()))
        state.retire()
        XCTAssertThrowsError(try state.beginRead(scope: scope()))
    }

    func testCompareCancellationScopeInvalidationAndFailureRejectRetainedPairRequests() throws {
        let records = [record(), record("second")]
        for useNil in [true, false] {
            var state = try selected(records)
            let request = try state.beginCompare(reviewID: XCTUnwrap(state.review).id, currentScope: scope())
            state.invalidate(currentScope: useNil ? nil : try scope(epoch: UUID()))
            XCTAssertFalse(try state.completeCompare(request, current: input(records), currentScope: scope()))
            XCTAssertNil(state.pair); XCTAssertNil(state.review)
        }
        var state = try selected(records)
        let request = try state.beginCompare(reviewID: XCTUnwrap(state.review).id, currentScope: scope())
        XCTAssertTrue(state.failCompare(URLError(.notConnectedToInternet), for: request))
        XCTAssertFalse(try state.completeCompare(request, current: input(records), currentScope: scope()))
        state = try selected(records)
        let pending = try state.beginCompare(reviewID: XCTUnwrap(state.review).id, currentScope: scope())
        state.cancel()
        XCTAssertFalse(try state.completeCompare(pending, current: input(records), currentScope: scope()))
    }

    func testReaderNeedsActualMatchingDismissalFreshAllRecordsAndConsumesOnlyOnce() throws {
        let records = [record(), record("second")]
        var state = try compared(records)
        let pair = try XCTUnwrap(state.pair)
        let exact = selection()
        let request = try state.beginReaderOpen(exact, pairID: pair.id, currentScope: scope())
        XCTAssertNil(try state.didDismiss(state.id, currentScope: scope()))
        XCTAssertThrowsError(try state.readerSelection(for: request, current: input(records), currentScope: scope()))
        state.hide(UUID()); XCTAssertTrue(state.isVisible)
        state.hide(state.id)
        XCTAssertTrue(state.awaitsReaderDismissal)
        XCTAssertNil(try state.didDismiss(UUID(), currentScope: scope()))
        let accepted = try XCTUnwrap(state.didDismiss(state.id, currentScope: scope()))
        XCTAssertTrue(state.isOpeningReader)
        XCTAssertNil(try state.didDismiss(state.id, currentScope: scope()))
        let actual = try state.readerSelection(for: accepted, current: input(records), currentScope: scope())
        XCTAssertEqual(Data(actual.providerID.utf8), Data(exact.providerID.utf8))
        XCTAssertEqual(Data(actual.canonicalRef.utf8), Data(exact.canonicalRef.utf8))
        XCTAssertEqual(actual.preferredSegmentRef, exact.preferredSegmentRef)
        XCTAssertEqual(actual.displayMetadata, exact.displayMetadata)
        XCTAssertEqual(actual.expectedSource, exact.expectedSource)
        XCTAssertEqual(actual.sourceContext, exact.sourceContext)
        XCTAssertTrue(state.isClosed)
        XCTAssertThrowsError(try state.readerSelection(for: request, current: input(records), currentScope: scope()))
    }

    func testRetiredReaderAnd4096OrderedOccurrencesCannotReopenOrSilentlyDeduplicate() throws {
        let records = (0..<4096).map { index -> TorahStoredAssociationRecord in
            var value = record("same", block: index.isMultiple(of: 2) ? "same-block" : nil)
            value.item.providerPayload = #"{"edition":"# + "\(index % 8)" + #"}"#
            value.unknownFields["ordinal"] = .number(Double(index))
            return value
        }
        var state = try selected(records, first: 4095, second: 2048)
        let review = try XCTUnwrap(state.review)
        XCTAssertEqual(review.rows.count, 4096)
        XCTAssertEqual(review.rows.map(\.id), Array(0..<4096))
        XCTAssertEqual(review.rows.map(\.record), records)
        let compare = try state.beginCompare(reviewID: review.id, currentScope: scope())
        XCTAssertTrue(try state.completeCompare(compare, current: input(records), currentScope: scope()))
        let pair = try XCTUnwrap(state.pair)
        XCTAssertEqual(pair.first.record, records[4095]); XCTAssertEqual(pair.second.record, records[2048])
        let open = try state.beginReaderOpen(selection(), pairID: pair.id, currentScope: scope())
        state.hide(state.id)
        state.invalidate(currentScope: nil)
        XCTAssertNil(try state.didDismiss(state.id, currentScope: scope()))
        XCTAssertThrowsError(try state.readerSelection(for: open, current: input(records), currentScope: scope()))
        var replacement = try compared([record(), record("new")])
        replacement.hide(replacement.id)
        XCTAssertNil(try replacement.didDismiss(replacement.id, currentScope: scope()))
        XCTAssertThrowsError(try replacement.readerSelection(for: open,
            current: input([record(), record("new")]), currentScope: scope()))
        XCTAssertTrue(replacement.isClosed)
    }
    @MainActor
    func testHeldReaderReadCannotOpenAfterAnotherWorkspacePresentationReplacesIt() async throws {
        let records = [record(), record("second")]
        let fresh = try input(records)
        for replacement in [false, true] {
            var original = try compared(records)
            let pair = try XCTUnwrap(original.pair)
            _ = try original.beginReaderOpen(selection(), pairID: pair.id, currentScope: scope())
            original.hide(original.id)
            let request = try XCTUnwrap(original.didDismiss(original.id, currentScope: scope()))
            let next = try compared(records)
            let owner = HeldPresentation(original)
            let gate = HeldInput()
            let operation = Task { @MainActor in
                let current = await gate.read()
                do {
                    _ = try owner.state.readerSelection(for: request, current: current,
                                                        currentScope: fresh.scope)
                    return true
                } catch { return false }
            }
            // The real Task is suspended after actual dismissal admission.
            // Retirement/replacement occurs before its original Input arrives.
            await gate.waitUntilReadEntered()
            owner.state.retire()
            if replacement { owner.state = next }
            await gate.finish(fresh)
            let opened = await operation.value
            XCTAssertFalse(opened, "A returned read cannot authorize the old reader after replacement")
            XCTAssertEqual(owner.state.id, replacement ? next.id : original.id)
            XCTAssertNil(try owner.state.didDismiss(original.id, currentScope: fresh.scope))
        }
    }

    @MainActor
    private final class HeldPresentation {
        var state: Comparison.Presentation
        init(_ state: Comparison.Presentation) { self.state = state }
    }

    private actor HeldInput {
        private var reader: CheckedContinuation<Comparison.Input, Never>?
        private var observer: CheckedContinuation<Void, Never>?
        private var entered = false
        func read() async -> Comparison.Input {
            await withCheckedContinuation { continuation in
                precondition(reader == nil)
                reader = continuation
                entered = true
                observer?.resume()
                observer = nil
            }
        }
        func waitUntilReadEntered() async {
            if entered { return }
            await withCheckedContinuation { observer = $0 }
        }
        func finish(_ input: Comparison.Input) {
            guard let reader else { preconditionFailure("No actual read is waiting") }
            self.reader = nil
            reader.resume(returning: input)
        }
    }

}
