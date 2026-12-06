import Foundation
import XCTest
import CryptoKit
@testable import PinkhaKit
import TorahInspectorCore

/// Original recorded edition DTOs exercise this ephemeral consumer. These tests
/// do not authorize a provider read, native write, retention, or mounted App UI.
final class PinkhaSourceComparisonPassageTests: XCTestCase {
    private typealias Passage = PinkhaSourceComparisonPassage

    private struct Fixture: Decodable {
        let document: TorahTextDocument
        let transfer: TorahSourceTransfer
        let requestedSource: TorahSourceReference
    }

    private func fixture(_ name: String, sha256: String) throws -> Fixture {
        let url = try XCTUnwrap(Bundle.module.url(forResource: name, withExtension: "json")
            ?? Bundle.module.url(forResource: name, withExtension: "json", subdirectory: "Fixtures"))
        let data = try Data(contentsOf: url)
        XCTAssertEqual(SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined(), sha256)
        return try JSONDecoder().decode(Fixture.self, from: data)
    }

    private func editions() throws -> (Fixture, Fixture) {
        (try fixture("PinkhaSefariaGenesis126Miqra20261204",
                     sha256: "d07583ab8517328501ec6c1fd25b62983634139f21bc7fc80cbcece875e39114"),
         try fixture("PinkhaSefariaGenesis126Taamei20261204",
                     sha256: "f2e55bcd5c8e67a71d3c8cecf2fb532ff420ab6ef3ccb99aad805522b78d8a1f"))
    }

    private func source(_ fixture: Fixture, id: UUID = UUID(), group: String = "",
                        retained: Bool = false) throws -> PinkhaCollectedSource {
        let reference = fixture.requestedSource
        let association = TorahAssociationItem(id: reference.canonicalRef, kind: .ref, role: .context,
            providerID: reference.providerID, externalID: reference.canonicalRef, canonicalKey: reference.canonicalRef,
            labelHe: fixture.document.hebrewRef ?? reference.canonicalRef, labelEn: reference.canonicalRef)
        return try .init(id: id, association: association, excerpt: retained ? fixture.transfer : nil,
                         permitsExcerptRetention: retained, group: group,
                         collectedAt: Date(timeIntervalSince1970: 1_000), sourceContext: reference)
    }

    private func scope(_ space: String = "space", object: String = "document", snapshot: UUID = UUID()) -> Passage.Scope {
        .init(spaceID: space, objectID: object, snapshotID: snapshot)
    }

    private func context(_ source: PinkhaCollectedSource, side: Passage.Side = .first,
                         retry: Int = 0, generation: UUID = UUID()) -> Passage.Context {
        .init(side: side, input: .init(source), retry: retry, generation: generation)
    }

    private func bytes<Value: Encodable>(_ value: Value) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
        return try encoder.encode(value)
    }

    private func changing<Value: Codable>(_ value: Value, _ change: (inout [String: Any]) -> Void) throws -> Value {
        var object = try XCTUnwrap(JSONSerialization.jsonObject(with: bytes(value)) as? [String: Any])
        change(&object)
        return try JSONDecoder().decode(Value.self, from: JSONSerialization.data(withJSONObject: object, options: [.sortedKeys]))
    }

    private func request(_ fixture: Fixture, side: Passage.Side = .first) throws -> Passage.Request {
        let source = try source(fixture)
        return try .init(scope: scope(), context: context(source, side: side), source: source,
                         document: fixture.document, segment: XCTUnwrap(fixture.document.segments.first))
    }

    func testOriginalTwoHebrewEditionsKeepExactTextAndOriginalTransferProvenance() throws {
        let (first, second) = try editions()
        let requests = try [request(first), request(second, side: .second)]
        XCTAssertEqual(requests.map(\.context.side), [.first, .second])
        XCTAssertNotEqual(requests[0].transfer.sourceContext, requests[1].transfer.sourceContext)
        XCTAssertEqual(requests.map(\.transfer.versionTitle), ["Miqra according to the Masorah", "Tanach with Ta'amei Hamikra"])
        XCTAssertEqual(requests.map(\.transfer.license), ["CC-BY-SA", "Public Domain"])
        for (value, fixture) in zip(requests, [first, second]) {
            let expected = TorahSourceTransfer(segment: fixture.document.segments[0], document: fixture.document)
            XCTAssertEqual(Data(value.segment.text.utf8), Data(fixture.document.segments[0].text.utf8))
            XCTAssertEqual(Data(value.transfer.text.utf8), Data(expected.text.utf8))
            XCTAssertEqual(Data(value.transfer.canonicalRef.utf8), Data(expected.canonicalRef.utf8))
            XCTAssertEqual(value.transfer.sourceContext, expected.sourceContext)
            XCTAssertEqual(value.transfer.direction, expected.direction)
            XCTAssertEqual(value.transfer.sectionRef, expected.sectionRef)
            XCTAssertEqual(Data(value.transfer.rawProviderPayload.utf8), Data(expected.rawProviderPayload.utf8))
            XCTAssertEqual(try bytes(value.document), try bytes(fixture.document))
        }
    }

    func testFreshRepositoryMembershipRejectsRemovedDuplicateOrChangedFullSource() throws {
        let (fixture, otherEdition) = try editions()
        let source = try source(fixture)
        let request = try Passage.Request(scope: scope(), context: context(source), source: source,
                                          document: fixture.document, segment: fixture.document.segments[0])
        try request.validateSources([try self.source(otherEdition), source], spaceID: "space", objectID: "document")
        let changedGroup = try self.source(fixture, id: source.id, group: "new group")
        let changedDate: PinkhaCollectedSource = try changing(source) { $0["collectedAt"] = 3_000 }
        let changedLabel: PinkhaCollectedSource = try changing(source) {
            var association = $0["association"] as! [String: Any]
            association["labelHe"] = "changed label"
            $0["association"] = association
        }
        for values in [[], [source, source], [changedGroup], [changedDate], [changedLabel],
                       [try self.source(otherEdition, id: source.id)]] {
            XCTAssertThrowsError(try request.validateSources(values, spaceID: "space", objectID: "document")) {
                XCTAssertEqual($0 as? Passage.Failure, .changedSource)
            }
        }
    }

    func testScopeAndPaneGenerationUseExactIdentityRatherThanCanonicalStringEquality() throws {
        let (fixture, _) = try editions()
        let source = try source(fixture), snapshot = UUID(), generation = UUID()
        let originalScope = scope("spac\u{00E9}", object: "obj\u{00E9}", snapshot: snapshot)
        let originalContext = context(source, generation: generation)
        let request = try Passage.Request(scope: originalScope, context: originalContext, source: source,
                                          document: fixture.document, segment: fixture.document.segments[0])
        for changed in [scope("space\u{301}", object: "obj\u{00E9}", snapshot: snapshot),
                        scope("spac\u{00E9}", object: "obje\u{301}", snapshot: snapshot),
                        scope("spac\u{00E9}", object: "obj\u{00E9}")] {
            XCTAssertNotEqual(changed, originalScope)
            XCTAssertThrowsError(try request.validate(scope: changed, context: originalContext,
                                                       source: source, document: fixture.document)) {
                XCTAssertEqual($0 as? Passage.Failure, .changedScope)
            }
        }
        for changed in [context(source, side: .second, generation: generation),
                        context(source, retry: 1, generation: generation), context(source)] {
            XCTAssertThrowsError(try request.validate(scope: originalScope, context: changed,
                                                       source: source, document: fixture.document)) {
                XCTAssertEqual($0 as? Passage.Failure, .changedDocument)
            }
        }
        XCTAssertThrowsError(try request.validateSources([source], spaceID: "space\u{301}", objectID: "obj\u{00E9}"))
    }

    func testActionChecksEveryLoadedDocumentFieldIncludingRawPayloadAndVersion() throws {
        let (fixture, _) = try editions()
        let source = try source(fixture)
        let currentScope = scope(), currentContext = context(source)
        let request = try Passage.Request(scope: currentScope, context: currentContext, source: source,
                                          document: fixture.document, segment: fixture.document.segments[0])
        let changedText: TorahTextDocument = try changing(fixture.document) {
            var segments = $0["segments"] as! [[String: Any]]
            segments[0]["text"] = fixture.document.segments[0].text + " שונה"
            $0["segments"] = segments
        }
        let changedVersion: TorahTextDocument = try changing(fixture.document) {
            var version = $0["version"] as! [String: Any]
            version["license"] = "different license"
            $0["version"] = version
        }
        let changedRaw: TorahTextDocument = try changing(fixture.document) {
            $0["rawProviderPayload"] = fixture.document.rawProviderPayload + " "
        }
        let changedNext: TorahTextDocument = try changing(fixture.document) { $0["nextSectionRef"] = "Genesis 99" }
        for changed in [changedText, changedVersion, changedRaw, changedNext] {
            XCTAssertThrowsError(try request.validate(scope: currentScope, context: currentContext,
                                                       source: source, document: changed)) {
                XCTAssertEqual($0 as? Passage.Failure, .changedDocument)
            }
        }
        try request.validate(scope: currentScope, context: currentContext, source: source, document: fixture.document)
    }

    func testActualEditionContractRejectsDifferentEditionGenerationAndMissingProvenance() throws {
        let (fixture, other) = try editions()
        let source = try source(fixture), input = context(source)
        let changedGeneration: TorahTextDocument = try changing(fixture.document) {
            var identity = $0["resolvedSource"] as! [String: Any]
            identity["generationID"] = "different-generation"
            $0["resolvedSource"] = identity
        }
        let missing: TorahTextDocument = try changing(fixture.document) { $0.removeValue(forKey: "resolvedSource") }
        for document in [other.document, changedGeneration, missing] {
            XCTAssertThrowsError(try Passage.Request(scope: scope(), context: input, source: source,
                                                     document: document, segment: document.segments[0]))
        }
        // Exact primitive-byte identity remains the original Kit's contract.
        let composed: TorahSourceReference = try changing(fixture.requestedSource) { $0["editionID"] = "\u{00E9}" }
        let decomposed: TorahSourceReference = try changing(composed) { $0["editionID"] = "e\u{301}" }
        XCTAssertFalse(composed.hasSameEdition(as: decomposed))
        let foreignProvider: TorahTextDocument = try changing(fixture.document) { $0["providerID"] = "other" }
        XCTAssertThrowsError(try Passage.Request(scope: scope(), context: input, source: source,
            document: foreignProvider, segment: foreignProvider.segments[0]))
    }

    func testRetainedRouteEmptyTextAndAmbiguousNativeSegmentIDsAreNotRepurposed() throws {
        let (fixture, _) = try editions()
        let retained = try source(fixture, retained: true)
        XCTAssertThrowsError(try Passage.Request(scope: scope(), context: context(retained), source: retained,
            document: fixture.document, segment: fixture.document.segments[0]))
        let source = try source(fixture)
        let repeated: TorahTextDocument = try changing(fixture.document) {
            let values = $0["segments"] as! [[String: Any]]
            $0["segments"] = [values[0], values[0]]
        }
        let aliases: TorahTextDocument = try changing(fixture.document) {
            var a = ($0["segments"] as! [[String: Any]])[0], b = a
            a["id"] = "\u{00E9}"; a["canonicalRef"] = "\u{00E9}"
            b["id"] = "e\u{301}"; b["canonicalRef"] = "e\u{301}"
            $0["segments"] = [a, b]
        }
        let badID: TorahTextDocument = try changing(fixture.document) {
            var a = ($0["segments"] as! [[String: Any]])[0]
            a["id"] = "not-the-canonical-reference"
            $0["segments"] = [a]
        }
        let empty: TorahTextDocument = try changing(fixture.document) {
            var a = ($0["segments"] as! [[String: Any]])[0]
            a["text"] = " \n\t"; $0["segments"] = [a]
        }
        for document in [repeated, aliases, badID, empty] {
            XCTAssertThrowsError(try Passage.Request(scope: scope(), context: context(source), source: source,
                document: document, segment: document.segments[0]))
        }
        let forged = TorahTextSegment(canonicalRef: fixture.document.segments[0].canonicalRef,
                                      text: "different text", ordinal: fixture.document.segments[0].ordinal)
        XCTAssertThrowsError(try Passage.Request(scope: scope(), context: context(source), source: source,
            document: fixture.document, segment: forged))
    }

    @MainActor
    func testSelectionClearsOnlyForItsPaneOrAcceptedScopeAndCanBeCancelledBeforeWrite() async throws {
        let (fixture, _) = try editions()
        let first = try request(fixture), second = try request(fixture, side: .second)
        let state = Passage.Presentation()
        XCTAssertTrue(state.select(first))
        state.invalidate(side: .second)
        XCTAssertEqual(state.request?.id, first.id)
        state.invalidate(scope: first.scope)
        XCTAssertEqual(state.request?.id, first.id)
        state.clearReview()
        XCTAssertNil(state.request)
        XCTAssertEqual(state.phase, .idle)
        XCTAssertTrue(state.select(second))
        state.invalidate(side: .second)
        XCTAssertNil(state.request)
        XCTAssertTrue(state.select(first))
        state.invalidate(scope: nil)
        XCTAssertNil(state.request)
        XCTAssertTrue(state.canSelect)
        for changedScope in [nil, scope()] as [Passage.Scope?] {
            let queued = Passage.Presentation()
            XCTAssertTrue(queued.select(first))
            XCTAssertTrue(queued.begin(first))
            queued.invalidate(scope: changedScope)
            XCTAssertEqual(queued.phase, .retired)
            XCTAssertFalse(queued.canSelect)
            XCTAssertFalse(queued.begin(first))
            let dispatched = await queued.perform(first) { _ in XCTFail("Changed queued scope must not dispatch") }
            XCTAssertFalse(dispatched)
        }
    }

    @MainActor
    func testWriteIsAdmittedOnceAndOnlyTheSuppliedAcknowledgementFinishesIt() async throws {
        let (fixture, _) = try editions()
        let request = try request(fixture)
        let state = Passage.Presentation()
        XCTAssertTrue(state.select(request))
        XCTAssertTrue(state.begin(request))
        XCTAssertFalse(state.begin(request))
        XCTAssertFalse(state.select(request))
        XCTAssertTrue(state.isInFlight)
        let completed = await state.perform(request) { value in
            XCTAssertEqual(value.id, request.id)
            XCTAssertTrue(state.isInFlight)
            let duplicate = await state.perform(request) { _ in XCTFail("Duplicate operation must not run") }
            XCTAssertFalse(duplicate)
            // Original save intentionally retires and reloads its own snapshot.
            // This state control does not impersonate a native write or ACK.
            state.invalidate(scope: nil)
            state.invalidate(scope: .init(spaceID: request.scope.spaceID,
                objectID: request.scope.objectID, snapshotID: UUID()))
            await Task.yield()
            XCTAssertEqual(state.phase, .inserting(request.id))
        }
        XCTAssertTrue(completed)
        XCTAssertEqual(state.phase, .acknowledged(request.id))
        XCTAssertFalse(state.isInFlight)
        XCTAssertFalse(state.canSelect)
        let duplicate = await state.perform(request) { _ in XCTFail("Completed operation must not run again") }
        XCTAssertFalse(duplicate)
    }

    @MainActor
    func testFailureCancellationAndRetirementNeverRetryOrAcceptLateAcknowledgement() async throws {
        let (fixture, _) = try editions()
        let request = try request(fixture)
        for error in [Passage.Failure.changedDocument as Error, CancellationError() as Error] {
            let state = Passage.Presentation()
            XCTAssertTrue(state.select(request)); XCTAssertTrue(state.begin(request))
            let accepted = await state.perform(request) { _ in throw error }
            XCTAssertFalse(accepted)
            XCTAssertEqual(state.phase, .failed(request.id))
            XCTAssertNotNil(state.error)
            state.clearReview()
            XCTAssertFalse(state.canSelect)
            XCTAssertFalse(state.begin(request))
            let duplicate = await state.perform(request) { _ in XCTFail("Uncertain write is never retried") }
            XCTAssertFalse(duplicate)
        }
        let retired = Passage.Presentation()
        XCTAssertTrue(retired.select(request)); XCTAssertTrue(retired.begin(request))
        let late = await retired.perform(request) { _ in
            retired.retire()
            await Task.yield()
        }
        XCTAssertFalse(late)
        XCTAssertEqual(retired.phase, .retired)
        XCTAssertFalse(retired.select(request))
        let queued = Passage.Presentation()
        XCTAssertTrue(queued.select(request)); XCTAssertTrue(queued.begin(request))
        queued.invalidate(side: request.context.side)
        let neverDispatched = await queued.perform(request) { _ in XCTFail("Retired queued write must not run") }
        XCTAssertFalse(neverDispatched)
    }

    func testLongLoadedSourceSelectsActualFirstMiddleAndLastRepeatedTextWithoutLosingIdentity() throws {
        let (fixture, _) = try editions()
        let source = try source(fixture), scope = scope(), context = context(source)
        let segments = (0..<4096).map {
            TorahTextSegment(canonicalRef: "Genesis 1:\($0 + 1)", hebrewRef: "בראשית א:\($0 + 1)",
                             text: "טקסט חוזר — נַֽעֲשֶׂ֥ה\nשורה שנייה", ordinal: $0)
        }
        let document = TorahTextDocument(providerID: fixture.document.providerID,
            requestedRef: fixture.document.requestedRef, canonicalRef: fixture.document.canonicalRef,
            hebrewRef: fixture.document.hebrewRef, sectionRef: fixture.document.sectionRef,
            segments: segments, version: fixture.document.version,
            rawProviderPayload: fixture.document.rawProviderPayload, resolvedSource: fixture.document.resolvedSource)
        let before = try bytes(document)
        var selected = [String]()
        for index in [0, 2048, 4095] {
            let request = try Passage.Request(scope: scope, context: context, source: source,
                                              document: document, segment: segments[index])
            selected.append(request.transfer.canonicalRef)
            XCTAssertEqual(Data(request.transfer.text.utf8), Data(segments[index].text.utf8))
            XCTAssertEqual(request.segment.ordinal, index)
            try request.validate(scope: scope, context: context, source: source, document: document)
            try request.validateSources([source], spaceID: scope.spaceID, objectID: scope.objectID)
        }
        XCTAssertEqual(selected, ["Genesis 1:1", "Genesis 1:2049", "Genesis 1:4096"])
        XCTAssertEqual(try bytes(document), before)
    }
}
