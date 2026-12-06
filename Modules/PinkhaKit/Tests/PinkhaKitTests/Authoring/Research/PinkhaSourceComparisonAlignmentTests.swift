import Foundation
import Dispatch
import XCTest
import CryptoKit
@testable import PinkhaKit
import TorahInspectorCore

/// The unchanged edition receipts exercise original text/metadata. Synthetic
/// documents below are ordering/lifetime controls, not provider or App acceptance.
final class PinkhaSourceComparisonAlignmentTests: XCTestCase {
    private typealias Alignment = PinkhaSourceComparisonAlignment

    private struct Fixture: Decodable {
        let document: TorahTextDocument
        let transfer: TorahSourceTransfer
        let requestedSource: TorahSourceReference
    }

    private func fixture(_ name: String, sha256: String) throws -> Fixture {
        let url = try XCTUnwrap(Bundle.module.url(forResource: name, withExtension: "json")
            ?? Bundle.module.url(forResource: name, withExtension: "json", subdirectory: "Fixtures"))
        let bytes = try Data(contentsOf: url)
        XCTAssertEqual(SHA256.hash(data: bytes).map { String(format: "%02x", $0) }.joined(), sha256)
        return try JSONDecoder().decode(Fixture.self, from: bytes)
    }

    private func editions() throws -> (Fixture, Fixture) {
        (try fixture("PinkhaSefariaGenesis126Miqra20261204",
                     sha256: "d07583ab8517328501ec6c1fd25b62983634139f21bc7fc80cbcece875e39114"),
         try fixture("PinkhaSefariaGenesis126Taamei20261204",
                     sha256: "f2e55bcd5c8e67a71d3c8cecf2fb532ff420ab6ef3ccb99aad805522b78d8a1f"))
    }

    private func capture(_ fixture: Fixture, id: UUID = UUID(), text: String? = nil) throws -> PinkhaCollectedSource {
        var transfer = fixture.transfer
        if let text {
            var object = try XCTUnwrap(JSONSerialization.jsonObject(
                with: JSONEncoder().encode(transfer)) as? [String: Any])
            object["text"] = text
            transfer = try JSONDecoder().decode(TorahSourceTransfer.self,
                from: JSONSerialization.data(withJSONObject: object, options: [.sortedKeys]))
        }
        let source = fixture.requestedSource
        let item = TorahAssociationItem(id: source.canonicalRef, kind: .ref, role: .context,
            providerID: source.providerID, externalID: source.canonicalRef, canonicalKey: source.canonicalRef,
            labelHe: fixture.document.hebrewRef ?? source.canonicalRef, labelEn: source.canonicalRef)
        return try .init(id: id, association: item, excerpt: transfer, permitsExcerptRetention: true,
                         sourceContext: source)
    }

    private func context(_ left: PinkhaCollectedSource?, _ right: PinkhaCollectedSource?,
                         generation: UUID = UUID(), leftRetry: Int = 0, rightRetry: Int = 0) -> Alignment.Context {
        .init(left: left.map(PinkhaSourceComparisonInput.init),
              right: right.map(PinkhaSourceComparisonInput.init),
              leftRetry: leftRetry, rightRetry: rightRetry,
              generation: generation)
    }

    private func copy(_ value: TorahTextDocument, segments: [TorahTextSegment]? = nil,
                      version: TorahTextVersionMetadata? = nil,
                      rawPayload: String? = nil) -> TorahTextDocument {
        .init(providerID: value.providerID, requestedRef: value.requestedRef,
              canonicalRef: value.canonicalRef, hebrewRef: value.hebrewRef,
              sectionRef: value.sectionRef, hebrewSectionRef: value.hebrewSectionRef,
              segments: segments ?? value.segments, previousSectionRef: value.previousSectionRef,
              nextSectionRef: value.nextSectionRef, version: version ?? value.version,
              rawProviderPayload: rawPayload ?? value.rawProviderPayload,
              resolvedSource: value.resolvedSource)
    }

    private func bytes(_ document: TorahTextDocument) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(document)
    }

    private func changed(_ value: TorahTextDocument,
                         _ edit: (inout [String: Any]) throws -> Void) throws -> TorahTextDocument {
        var object = try XCTUnwrap(JSONSerialization.jsonObject(with: bytes(value)) as? [String: Any])
        try edit(&object)
        return try JSONDecoder().decode(TorahTextDocument.self,
            from: JSONSerialization.data(withJSONObject: object, options: [.sortedKeys]))
    }

    private func changedSource(_ value: TorahTextDocument, key: String, value newValue: Any) throws -> TorahTextDocument {
        try changed(value) {
            var source = try XCTUnwrap($0["resolvedSource"] as? [String: Any])
            source[key] = newValue
            $0["resolvedSource"] = source
        }
    }

    func testOriginalTwoEditionsRetainTheirCompleteHebrewTextAndMetadata() throws {
        let (a, b) = try editions()
        let beforeA = try bytes(a.document), beforeB = try bytes(b.document)
        let current = try context(capture(a), capture(b))
        let result = try Alignment(context: current, left: a.document, right: b.document)
        XCTAssertTrue(result.isAvailable)
        XCTAssertEqual(result.matches.count, 1)
        XCTAssertEqual(result.unmatchedCount(for: .first), 0)
        XCTAssertEqual(result.unmatchedCount(for: .second), 0)
        let match = try XCTUnwrap(result.matches.first)
        XCTAssertEqual(Data(match.first.text.utf8), Data(a.document.segments[0].text.utf8))
        XCTAssertEqual(Data(match.second.text.utf8), Data(b.document.segments[0].text.utf8))
        XCTAssertEqual(Data(match.first.canonicalRef.utf8), Data(match.second.canonicalRef.utf8))
        XCTAssertEqual(result.document(for: .first)?.version.versionTitle, "Miqra according to the Masorah")
        XCTAssertEqual(result.document(for: .second)?.version.versionTitle, "Tanach with Ta'amei Hamikra")
        XCTAssertEqual(result.document(for: .first)?.version.license, "CC-BY-SA")
        XCTAssertEqual(result.document(for: .second)?.version.license, "Public Domain")
        XCTAssertEqual(try result.validatedMatch(match.id, context: current,
            left: a.document, right: b.document).id, match.id)
        XCTAssertEqual(try bytes(try XCTUnwrap(result.document(for: .first))), beforeA)
        XCTAssertEqual(try bytes(try XCTUnwrap(result.document(for: .second))), beforeB)
        XCTAssertEqual(try bytes(a.document), beforeA)
        XCTAssertEqual(try bytes(b.document), beforeB)
    }

    func testPartialOverlapUsesFirstPaneOrderWithoutChangingEitherSourceOrDifferenceAdmission() throws {
        let (a, b) = try editions()
        let first = [4, 2, 8, 3].map { TorahTextSegment(canonicalRef: "Genesis 1:\($0)", text: "א \($0)", ordinal: $0) }
        let second = [3, 4, 9].map { TorahTextSegment(canonicalRef: "Genesis 1:\($0)", text: "ב \($0)", ordinal: $0) }
        let left = copy(a.document, segments: first)
        let right = try changed(copy(b.document, segments: second)) {
            $0["canonicalRef"] = "Genesis 1:3-9"
            var source = try XCTUnwrap($0["resolvedSource"] as? [String: Any])
            source["canonicalRef"] = "Genesis 1:3-9"
            $0["resolvedSource"] = source
        }
        let current = try context(capture(a), capture(b))
        let result = try Alignment(context: current, left: left, right: right)
        XCTAssertTrue(result.isAvailable)
        XCTAssertEqual(result.matches.map(\.first.canonicalRef), ["Genesis 1:4", "Genesis 1:3"])
        XCTAssertEqual(result.matches.map(\.second.ordinal), [4, 3])
        XCTAssertEqual(result.document(for: .first)?.segments, first)
        XCTAssertEqual(result.document(for: .second)?.segments, second)
        XCTAssertEqual(result.loadedCount(for: .first), 4)
        XCTAssertEqual(result.loadedCount(for: .second), 3)
        XCTAssertEqual(result.unmatchedCount(for: .first), 2)
        XCTAssertEqual(result.unmatchedCount(for: .second), 1)
        XCTAssertNil(result.match(for: "Genesis 1:2", on: .first, context: current))
        XCTAssertEqual(result.match(for: "Genesis 1:3", on: .second, context: current)?.first.ordinal, 3)
        XCTAssertFalse(PinkhaSourceComparisonDifferences(left: left, right: right).isAvailable,
                       "Canonical navigation does not relax the original difference contract")
        let none = try Alignment(context: current, left: left,
            right: copy(b.document, segments: [.init(canonicalRef: "Genesis 2:1", text: "", ordinal: 1)]))
        XCTAssertTrue(none.isAvailable)
        XCTAssertTrue(none.matches.isEmpty)
        XCTAssertEqual(none.unmatchedCount(for: .first), 4)
        XCTAssertEqual(none.unmatchedCount(for: .second), 1)
        XCTAssertNil(none.moving(.next, after: nil))
        let emptyText = try Alignment(context: current, left: copy(a.document,
            segments: [.init(canonicalRef: "Genesis 1:3", text: "", ordinal: 3)]), right: right)
        XCTAssertEqual(emptyText.matches.count, 1, "A real destination need not assert text equivalence")
    }

    func testUnavailableCoverageAndExactProviderBookProfileGenerationAdmission() throws {
        let (a, b) = try editions()
        let current = try context(capture(a), capture(b))
        let unloaded = try Alignment(context: current, left: a.document, right: nil)
        XCTAssertEqual(unloaded.unavailableReason, .notLoaded)
        XCTAssertEqual(unloaded.loadedCount(for: .first), 1)
        XCTAssertNil(unloaded.unmatchedCount(for: .first))
        XCTAssertEqual(try Alignment(context: current, left: a.document, right: copy(b.document, segments: []))
            .unavailableReason, .noSegments)
        let absent = try changed(b.document) { $0.removeValue(forKey: "resolvedSource") }
        let invalid = try changedSource(b.document, key: "editionID", value: "")
        for right in [absent, invalid] {
            let result = try Alignment(context: current, left: a.document, right: right)
            XCTAssertEqual(result.unavailableReason, .missingProvenance)
            XCTAssertNil(result.unmatchedCount(for: .second))
        }
        for (key, value) in [("stableBookID", "foreign-book"), ("profileID", "other-profile"),
                             ("generationID", "other-installation"), ("canonicalRef", "Genesis 2:1")] {
            let right = try changedSource(b.document, key: key, value: value)
            XCTAssertEqual(try Alignment(context: current, left: a.document, right: right)
                .unavailableReason, .incompatibleSources, key)
        }
        let provider = try changed(b.document) {
            $0["providerID"] = "other-provider"
            var source = try XCTUnwrap($0["resolvedSource"] as? [String: Any])
            source["providerID"] = "other-provider"; $0["resolvedSource"] = source
        }
        XCTAssertEqual(try Alignment(context: current, left: a.document, right: provider)
            .unavailableReason, .incompatibleSources)
        XCTAssertThrowsError(try Alignment(context: context(nil, try capture(b)),
                                           left: a.document, right: b.document)) {
            XCTAssertEqual($0 as? Alignment.Failure, .changedInput)
        }
    }

    func testDuplicateAliasesBlankAndContradictoryNativeTargetsAreRefusedOnEitherSide() throws {
        let (a, b) = try editions()
        let current = try context(capture(a), capture(b))
        let same = a.document.segments[0]
        let composed = TorahTextSegment(canonicalRef: "Gen-\u{00E9}", text: "א", ordinal: 1)
        let decomposed = TorahTextSegment(canonicalRef: "Gen-e\u{301}", text: "ב", ordinal: 2)
        XCTAssertEqual(composed.id, decomposed.id)
        XCTAssertNotEqual(Data(composed.id.utf8), Data(decomposed.id.utf8))
        let contradiction = try changed(a.document) {
            var segments = try XCTUnwrap($0["segments"] as? [[String: Any]])
            segments[0]["id"] = "different-target"
            $0["segments"] = segments
        }
        let controls = [
            copy(a.document, segments: [same, same]),
            copy(a.document, segments: [composed, decomposed]),
            copy(a.document, segments: [.init(canonicalRef: " \n ", text: "א", ordinal: 1)]),
            contradiction
        ]
        for bad in controls {
            for (left, right) in [(bad, b.document), (a.document, bad)] {
                let result = try Alignment(context: current, left: left, right: right)
                XCTAssertEqual(result.unavailableReason, .ambiguousTargets)
                XCTAssertTrue(result.matches.isEmpty)
                XCTAssertNil(result.unmatchedCount(for: .first))
            }
        }
    }

    func testCanonicalEquivalentBytesNeverCreateSharedTargetsOrAuthority() throws {
        let (a, b) = try editions()
        let current = try context(capture(a), capture(b))
        let composed = TorahTextSegment(canonicalRef: "Gen-\u{00E9}", text: "א", ordinal: 1)
        let decomposed = TorahTextSegment(canonicalRef: "Gen-e\u{301}", text: "ב", ordinal: 2)
        let left = copy(a.document, segments: [composed]), right = copy(b.document, segments: [decomposed])
        let result = try Alignment(context: current, left: left, right: right)
        XCTAssertTrue(result.isAvailable)
        XCTAssertTrue(result.matches.isEmpty)
        let same = try Alignment(context: current, left: left, right: copy(b.document, segments: [composed]))
        XCTAssertEqual(same.matches.count, 1)
        XCTAssertNil(same.match(for: decomposed.id, on: .first, context: current))
        XCTAssertNotNil(same.match(for: composed.id, on: .second, context: current))
        for field in ["stableBookID", "profileID", "generationID"] {
            let first = try changedSource(a.document, key: field, value: "\u{00E9}")
            let second = try changedSource(b.document, key: field, value: "e\u{301}")
            XCTAssertEqual(try Alignment(context: current, left: first, right: second)
                .unavailableReason, .incompatibleSources, field)
        }
        let firstProvider = try changed(a.document) {
            $0["providerID"] = "\u{00E9}"
            var source = try XCTUnwrap($0["resolvedSource"] as? [String: Any])
            source["providerID"] = "\u{00E9}"; $0["resolvedSource"] = source
        }
        let secondProvider = try changed(b.document) {
            $0["providerID"] = "e\u{301}"
            var source = try XCTUnwrap($0["resolvedSource"] as? [String: Any])
            source["providerID"] = "e\u{301}"; $0["resolvedSource"] = source
        }
        XCTAssertEqual(try Alignment(context: current, left: firstProvider, right: secondProvider)
            .unavailableReason, .incompatibleSources)
    }

    func testGenerationRetryCaptureEditionAndPaneChangesRetireNavigation() throws {
        let (a, b) = try editions()
        let left = try capture(a), right = try capture(b)
        let generation = UUID()
        let current = context(left, right, generation: generation)
        let result = try Alignment(context: current, left: a.document, right: b.document)
        let match = try XCTUnwrap(result.matches.first)
        let edited = try capture(a, id: left.id, text: a.transfer.text + " שינוי")
        let edition = try capture(b, id: left.id)
        let contexts = [
            context(left, right), context(left, right, generation: generation, leftRetry: 1),
            context(left, right, generation: generation, rightRetry: 1),
            context(edited, right, generation: generation), context(edition, right, generation: generation),
            context(right, left, generation: generation), context(left, nil, generation: generation)
        ]
        for changed in contexts {
            XCTAssertNotEqual(current, changed)
            XCTAssertNil(result.match(for: match.first.id, on: .first, context: changed))
            XCTAssertThrowsError(try result.validatedMatch(match.id, context: changed,
                left: a.document, right: b.document)) {
                XCTAssertEqual($0 as? Alignment.Failure, .changedInput)
            }
        }
    }

    func testExplicitActionRechecksBothCompleteOriginalDocumentsAndEditionPayloads() throws {
        let (a, b) = try editions()
        let current = try context(capture(a), capture(b))
        let result = try Alignment(context: current, left: a.document, right: b.document)
        let match = try XCTUnwrap(result.matches.first)
        let changedVersion = TorahTextVersionMetadata(language: a.document.version.language,
            versionTitle: "Updated edition label", license: "changed", direction: "ltr")
        let controls = [
            copy(a.document, rawPayload: a.document.rawProviderPayload + " "),
            copy(a.document, version: changedVersion),
            copy(a.document, segments: [.init(canonicalRef: match.first.canonicalRef,
                hebrewRef: "כותרת חדשה", text: match.first.text + " שינוי", ordinal: 99)]),
            try changedSource(a.document, key: "editionID", value: "other-edition"),
            try changed(a.document) { $0["requestedRef"] = "other-request" }
        ]
        for changed in controls {
            XCTAssertThrowsError(try result.validatedMatch(match.id, context: current,
                left: changed, right: b.document)) {
                XCTAssertEqual($0 as? Alignment.Failure, .changedDocument)
            }
        }
        XCTAssertThrowsError(try result.validatedMatch(match.id, context: current,
            left: a.document, right: copy(b.document, rawPayload: b.document.rawProviderPayload + " "))) {
            XCTAssertEqual($0 as? Alignment.Failure, .changedDocument)
        }
        XCTAssertThrowsError(try result.validatedMatch(match.id, context: current, left: a.document, right: nil)) {
            XCTAssertEqual($0 as? Alignment.Failure, .changedDocument)
        }
        XCTAssertThrowsError(try result.validatedMatch("missing", context: current,
            left: a.document, right: b.document)) {
            XCTAssertEqual($0 as? Alignment.Failure, .missingMatch)
        }
    }

    func testPresentationRejectsLateDuplicateForeignErrorAndCancelledLocalResults() throws {
        let (a, b) = try editions()
        let current = try context(capture(a), capture(b))
        let result = try Alignment(context: current, left: a.document, right: b.document)
        var state = Alignment.Presentation()
        let first = state.begin(context: current)
        XCTAssertTrue(state.isPreparing(context: current))
        let second = state.begin(context: current)
        XCTAssertNotEqual(first.id, second.id)
        XCTAssertFalse(state.complete(result, for: first))
        XCTAssertFalse(state.fail(Alignment.Failure.changedDocument, for: first))
        XCTAssertTrue(state.complete(result, for: second))
        XCTAssertFalse(state.complete(result, for: second))
        XCTAssertEqual(state.result(context: current)?.id, result.id)
        XCTAssertFalse(state.isPreparing(context: current))
        let failed = state.begin(context: current)
        XCTAssertNil(state.result(context: current))
        XCTAssertTrue(state.fail(Alignment.Failure.changedDocument, for: failed))
        XCTAssertEqual(state.failure(context: current) as? Alignment.Failure, .changedDocument)
        XCTAssertFalse(state.complete(result, for: failed))
        let cancelled = state.begin(context: current)
        XCTAssertTrue(state.fail(CancellationError(), for: cancelled))
        XCTAssertNil(state.failure(context: current))
        XCTAssertFalse(state.isPreparing(context: current))
        XCTAssertFalse(state.complete(result, for: cancelled))
        let newContext = try context(capture(a), capture(b))
        let replaced = state.begin(context: newContext)
        XCTAssertFalse(state.complete(result, for: replaced))
        XCTAssertNil(state.result(context: current))
        state.invalidate()
        XCTAssertFalse(state.complete(try Alignment(context: newContext,
            left: a.document, right: b.document), for: replaced))
    }

    func testLongPartialMapKeepsAll4096TargetsAndExactNavigationOrder() throws {
        let (a, b) = try editions()
        let first = (0..<4_096).map {
            TorahTextSegment(canonicalRef: "Genesis-loaded:\($0)", text: "שָׁלוֹם \($0)", ordinal: $0)
        }
        let second = (0..<8_192).reversed().map {
            TorahTextSegment(canonicalRef: "Genesis-loaded:\($0)", text: "מקור שני \($0)", ordinal: $0)
        }
        let left = copy(a.document, segments: first), right = copy(b.document, segments: second)
        let current = try context(capture(a), capture(b))
        let result = try Alignment(context: current, left: left, right: right)
        XCTAssertEqual(result.matches.count, 4_096)
        XCTAssertEqual(result.unmatchedCount(for: .first), 0)
        XCTAssertEqual(result.unmatchedCount(for: .second), 4_096)
        XCTAssertEqual(Set(result.matches.map(\.id)).count, 4_096)
        XCTAssertEqual(result.matches.map { Data($0.first.id.utf8) }, first.map { Data($0.id.utf8) })
        XCTAssertEqual(result.document(for: .second)?.segments, second)
        var selected: String?
        var visited: [String] = []
        for expected in first {
            let next = try XCTUnwrap(result.moving(.next, after: selected))
            XCTAssertEqual(next.first.ordinal, expected.ordinal)
            XCTAssertEqual(next.second.ordinal, expected.ordinal)
            XCTAssertEqual(result.match(for: expected.id, on: .first, context: current)?.id, next.id)
            XCTAssertEqual(result.match(for: expected.id, on: .second, context: current)?.id, next.id)
            XCTAssertEqual(result.position(of: next.id), expected.ordinal + 1)
            visited.append(next.id); selected = next.id
        }
        XCTAssertEqual(visited, result.matches.map(\.id))
        XCTAssertEqual(result.moving(.next, after: selected)?.id, result.matches.first?.id)
        XCTAssertEqual(result.moving(.previous, after: result.matches.first?.id)?.id, result.matches.last?.id)
        XCTAssertEqual(result.moving(.previous, after: nil)?.id, result.matches.last?.id)
        XCTAssertEqual(result.moving(.next, after: "unknown")?.id, result.matches.first?.id)
        XCTAssertNil(result.position(of: "unknown"))
        XCTAssertNil(result.match(for: "Genesis-loaded:4096", on: .second, context: current))
    }

    func testCancelledLocalWorkerDoesNotReturnProjection() async throws {
        let (a, b) = try editions()
        let current = try context(capture(a), capture(b))
        let gate = AsyncStream<Void>.makeStream()
        let worker = Task.detached {
            for await _ in gate.stream { break }
            return try Alignment(context: current, left: a.document, right: b.document)
        }
        worker.cancel()
        gate.continuation.yield(())
        gate.continuation.finish()
        do {
            _ = try await worker.value
            XCTFail("A cancelled alignment cannot publish destinations")
        } catch {
            XCTAssertTrue(error is CancellationError)
        }
    }

    /// Attribution only: the production map and the ten acceptance methods above
    /// remain unchanged. This measures the existing APIs, not a mounted SwiftUI
    /// frame, provider request, release build or performance acceptance threshold.
    func testProfileOriginal4096AlignmentConstructionContextAndPaneLookups() throws {
        let (a, b) = try editions()
        let first = (0..<4_096).map {
            TorahTextSegment(canonicalRef: "Genesis-loaded:\($0)", text: "שָׁלוֹם \($0)", ordinal: $0)
        }
        let second = (0..<8_192).reversed().map {
            TorahTextSegment(canonicalRef: "Genesis-loaded:\($0)", text: "מקור שני \($0)", ordinal: $0)
        }
        let left = copy(a.document, segments: first), right = copy(b.document, segments: second)
        let leftID = try XCTUnwrap(UUID(uuidString: "11111111-1111-4111-8111-111111111111"))
        let rightID = try XCTUnwrap(UUID(uuidString: "22222222-2222-4222-8222-222222222222"))
        let generation = try XCTUnwrap(UUID(uuidString: "33333333-3333-4333-8333-333333333333"))
        let firstCapture = try capture(a, id: leftID), secondCapture = try capture(b, id: rightID)
        let current = context(firstCapture, secondCapture, generation: generation)
        let equivalent = context(firstCapture, secondCapture, generation: generation)
        XCTAssertEqual(current, equivalent)

        var measurements: [[String: Any]] = []
        func measure(_ name: String, iterations: Int, _ operation: (Int) throws -> Int) throws -> Int {
            var checksum = 0
            let start = DispatchTime.now().uptimeNanoseconds
            for index in 0..<iterations { checksum &+= try operation(index) }
            let elapsed = DispatchTime.now().uptimeNanoseconds - start
            measurements.append([
                "name": name, "iterations": iterations, "checksum": checksum,
                "elapsedNanoseconds": elapsed, "nanosecondsPerIteration": Double(elapsed) / Double(iterations)
            ])
            return checksum
        }

        let construction = try measure("originalMapConstruction", iterations: 3) { _ in
            try Alignment(context: current, left: left, right: right).matches.count
        }
        XCTAssertEqual(construction, 3 * 4_096)

        let result = try Alignment(context: current, left: left, right: right)
        var presentation = Alignment.Presentation()
        let request = presentation.begin(context: current)
        XCTAssertTrue(presentation.complete(result, for: request))
        let equality = try measure("fullOriginalContextEquality", iterations: 256) { _ in
            current == equivalent ? 1 : 0
        }
        XCTAssertEqual(equality, 256)

        let guarded = try measure("originalGuardedSegmentLookup", iterations: 256) { index in
            let segment = first[(index * 17) % first.count]
            let side: Alignment.Side = index.isMultiple(of: 2) ? .first : .second
            guard let match = result.match(for: segment.id, on: side, context: equivalent) else {
                throw Alignment.Failure.missingMatch
            }
            return match.first.ordinal + 1
        }
        XCTAssertEqual(guarded, (0..<256).reduce(0) { $0 + (($1 * 17) % 4_096) + 1 })

        let indexed = try measure("originalIndexedMatchPosition", iterations: 4_096) { index in
            guard let position = result.position(of: result.matches[index].id) else {
                throw Alignment.Failure.missingMatch
            }
            return position
        }
        XCTAssertEqual(indexed, 4_096 * 4_097 / 2)

        let navigation = try measure("originalIndexedNextNavigation", iterations: 8_192) { index in
            let currentID = result.matches[index % result.matches.count].id
            guard let match = result.moving(.next, after: currentID) else {
                throw Alignment.Failure.missingMatch
            }
            return match.first.ordinal + 1
        }
        XCTAssertEqual(navigation, 2 * 4_096 * 4_097 / 2)

        // The existing row path asks Presentation.result and then match(context:)
        // for each menu destination. This is the same pair of full guards over
        // a concrete 64-row window in each pane, with no View/render simulation.
        let window = (0..<64).map { first[$0 * 61].id }
        let rowGuards = try measure("originalTwoGuards64RowsPerPane", iterations: 4) { _ in
            var hits = 0
            for segmentID in window {
                for side in Alignment.Side.allCases {
                    guard let accepted = presentation.result(context: equivalent),
                          accepted.match(for: segmentID, on: side, context: equivalent) != nil else {
                        throw Alignment.Failure.missingMatch
                    }
                    hits += 1
                }
            }
            return hits
        }
        XCTAssertEqual(rowGuards, 4 * 64 * 2)

        let actions = try measure("originalFullDTOExplicitAction", iterations: 4) { index in
            let selected = result.matches[index * 61]
            let accepted = try result.validatedMatch(selected.id, context: equivalent, left: left, right: right)
            return accepted.first.ordinal + 1
        }
        XCTAssertEqual(actions, (0..<4).reduce(0) { $0 + $1 * 61 + 1 })

        // Establish exact retained input bytes outside every timed interval.
        let leftBytes = try bytes(left), rightBytes = try bytes(right)
        func digest(_ value: Data) -> String {
            SHA256.hash(data: value).map { String(format: "%02x", $0) }.joined()
        }
        let report: [String: Any] = [
            "schema": "pinkha-alignment-profile-v1",
            "productBaseline": "32c498245f6742dc4a2b170bdd92dc03d3240ce4",
            "leftSegments": first.count, "rightSegments": second.count, "sharedSegments": result.matches.count,
            "leftDocumentSHA256": digest(leftBytes), "rightDocumentSHA256": digest(rightBytes),
            "leftDocumentBytes": leftBytes.count, "rightDocumentBytes": rightBytes.count,
            "leftCaptureID": leftID.uuidString, "rightCaptureID": rightID.uuidString,
            "generation": generation.uuidString,
            "inputRelation": "Same deterministic original-fixture-derived 4096/8192 segment payloads as the unchanged long acceptance method; fixed capture/generation UUIDs are stated explicitly.",
            "measurementBoundary": "Debug original PinkhaKit API timings. Indexed position/next are existing dictionary APIs, not an unguarded segment-map substitute. No mounted body/frame/device or speed improvement claim.",
            "measurements": measurements
        ]
        let encoded = try JSONSerialization.data(withJSONObject: report, options: [.sortedKeys])
        if let destination = ProcessInfo.processInfo.environment["PINKHA_ALIGNMENT_PROFILE_OUTPUT"] {
            let folder = URL(fileURLWithPath: destination, isDirectory: true)
            let outputAlreadyExists = FileManager.default.fileExists(atPath: folder.path)
            XCTAssertFalse(outputAlreadyExists)
            guard !outputAlreadyExists else { throw CocoaError(.fileWriteFileExists) }
            try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)
            try leftBytes.write(to: folder.appendingPathComponent("left-4096.json"), options: [.atomic])
            try rightBytes.write(to: folder.appendingPathComponent("right-8192.json"), options: [.atomic])
            try encoded.write(to: folder.appendingPathComponent("profile.json"), options: [.atomic])
        }
        print("PINKHA_ALIGNMENT_PROFILE " + (try XCTUnwrap(String(data: encoded, encoding: .utf8))))
    }


    func testNavigationSnapshotRequiresCurrentAcceptedInputAndExactNativeTargets() throws {
        let (a, b) = try editions()
        let firstCapture = try capture(a), secondCapture = try capture(b)
        let generation = UUID()
        let current = context(firstCapture, secondCapture, generation: generation)
        let target = "Genesis-caf\u{00E9}:1"
        let left = copy(a.document, segments: [.init(canonicalRef: target, text: "שָׁלוֹם", ordinal: 0)])
        let right = copy(b.document, segments: [.init(canonicalRef: target, text: "נוסח שני", ordinal: 0)])
        let result = try Alignment(context: current, left: left, right: right)
        var state = Alignment.Presentation()
        XCTAssertNil(state.navigationSnapshot(context: current))
        let request = state.begin(context: current)
        XCTAssertNil(state.navigationSnapshot(context: current))
        XCTAssertTrue(state.complete(result, for: request))
        let snapshot = try XCTUnwrap(state.navigationSnapshot(context: current))
        XCTAssertEqual(snapshot.id, result.id)
        XCTAssertFalse(snapshot.isEmpty)
        XCTAssertEqual(Data(try XCTUnwrap(snapshot.match(for: target, on: .first)).first.text.utf8),
                       Data("שָׁלוֹם".utf8))
        XCTAssertEqual(Data(try XCTUnwrap(snapshot.match(for: target, on: .second)).second.text.utf8),
                       Data("נוסח שני".utf8))
        XCTAssertNil(snapshot.match(for: "Genesis-cafe\u{0301}:1", on: .first))
        XCTAssertNil(snapshot.match(for: "Genesis-cafe\u{0301}:1", on: .second))
        XCTAssertNil(snapshot.match(for: "not-loaded", on: .first))

        let edited = try capture(a, id: firstCapture.id, text: "changed retained original capture")
        let edition = try capture(b, id: firstCapture.id)
        let invalidContexts = [
            context(firstCapture, secondCapture),
            context(firstCapture, secondCapture, generation: generation, leftRetry: 1),
            context(firstCapture, secondCapture, generation: generation, rightRetry: 1),
            context(edited, secondCapture, generation: generation),
            context(edition, secondCapture, generation: generation),
            context(secondCapture, firstCapture, generation: generation),
            context(firstCapture, nil, generation: generation)
        ]
        for changed in invalidContexts {
            XCTAssertNotEqual(current, changed)
            XCTAssertNil(state.navigationSnapshot(context: changed))
        }
    }

    func testNavigationSnapshotAcquisitionRetiresForLoadsErrorsCancellationAndReplacement() throws {
        let (a, b) = try editions()
        let firstCapture = try capture(a), secondCapture = try capture(b)
        let generation = UUID()
        let current = context(firstCapture, secondCapture, generation: generation)
        let result = try Alignment(context: current, left: a.document, right: b.document)
        var state = Alignment.Presentation()
        let initial = state.begin(context: current)
        XCTAssertTrue(state.complete(result, for: initial))
        let retained = try XCTUnwrap(state.navigationSnapshot(context: current))

        let retryContext = context(firstCapture, secondCapture, generation: generation, leftRetry: 1)
        let retry = state.begin(context: retryContext)
        XCTAssertNil(state.navigationSnapshot(context: current))
        XCTAssertNil(state.navigationSnapshot(context: retryContext))
        XCTAssertFalse(state.complete(result, for: initial))
        XCTAssertTrue(state.fail(Alignment.Failure.changedDocument, for: retry))
        XCTAssertNil(state.navigationSnapshot(context: retryContext))
        XCTAssertFalse(state.complete(result, for: retry))

        let cancelled = state.begin(context: current)
        XCTAssertTrue(state.fail(CancellationError(), for: cancelled))
        XCTAssertNil(state.navigationSnapshot(context: current))
        XCTAssertFalse(state.complete(result, for: cancelled))

        let departure = state.begin(context: current)
        state.invalidate()
        XCTAssertNil(state.navigationSnapshot(context: current))
        XCTAssertFalse(state.complete(result, for: departure))

        // A retained read-only value is not a current result/permission witness.
        // Even a replacement with the same Context has a fresh accepted result ID.
        let replacement = try Alignment(context: current, left: a.document, right: b.document)
        let next = state.begin(context: current)
        XCTAssertTrue(state.complete(replacement, for: next))
        let fresh = try XCTUnwrap(state.navigationSnapshot(context: current))
        XCTAssertEqual(fresh.id, replacement.id)
        XCTAssertNotEqual(fresh.id, retained.id)
        XCTAssertFalse(state.complete(result, for: initial))
        XCTAssertEqual(state.navigationSnapshot(context: current)?.id, replacement.id)
    }

    func testNavigationSnapshotPreservesUnavailableAndEmptyCoverageDistinction() throws {
        let (a, b) = try editions()
        let current = try context(capture(a), capture(b))
        let unavailable = try Alignment(context: current, left: nil, right: b.document)
        var state = Alignment.Presentation()
        let missing = state.begin(context: current)
        XCTAssertTrue(state.complete(unavailable, for: missing))
        XCTAssertNil(state.navigationSnapshot(context: current))
        XCTAssertEqual(state.result(context: current)?.unavailableReason, .notLoaded)

        let different = copy(b.document, segments: [
            .init(canonicalRef: "Different-loaded:1", text: "אחר", ordinal: 0)
        ])
        let empty = try Alignment(context: current, left: a.document, right: different)
        let noOverlap = state.begin(context: current)
        XCTAssertTrue(state.complete(empty, for: noOverlap))
        let snapshot = try XCTUnwrap(state.navigationSnapshot(context: current))
        XCTAssertTrue(snapshot.isEmpty)
        XCTAssertNil(snapshot.match(for: "Different-loaded:1", on: .second))
        XCTAssertNil(state.result(context: current)?.unavailableReason)

        let duplicate = copy(a.document, segments: a.document.segments + a.document.segments)
        let ambiguous = try Alignment(context: current, left: duplicate, right: b.document)
        let ambiguousRequest = state.begin(context: current)
        XCTAssertTrue(state.complete(ambiguous, for: ambiguousRequest))
        XCTAssertNil(state.navigationSnapshot(context: current))
        XCTAssertEqual(state.result(context: current)?.unavailableReason, .ambiguousTargets)
    }

    func testNavigationSnapshotDoesNotAuthorizeStaleFullDocumentActions() throws {
        let (a, b) = try editions()
        let firstCapture = try capture(a), secondCapture = try capture(b)
        let generation = UUID()
        let current = context(firstCapture, secondCapture, generation: generation)
        let result = try Alignment(context: current, left: a.document, right: b.document)
        var state = Alignment.Presentation()
        let request = state.begin(context: current)
        XCTAssertTrue(state.complete(result, for: request))
        let snapshot = try XCTUnwrap(state.navigationSnapshot(context: current))
        let selected = try XCTUnwrap(snapshot.match(for: a.document.segments[0].id, on: .first))
        XCTAssertEqual(try result.validatedMatch(selected.id, context: current,
            left: a.document, right: b.document).id, selected.id)

        for side in Alignment.Side.allCases {
            let changedLeft = side == .first
                ? copy(a.document, rawPayload: a.document.rawProviderPayload + " changed") : a.document
            let changedRight = side == .second
                ? copy(b.document, rawPayload: b.document.rawProviderPayload + " changed") : b.document
            XCTAssertThrowsError(try result.validatedMatch(selected.id, context: current,
                left: changedLeft, right: changedRight)) {
                XCTAssertEqual($0 as? Alignment.Failure, .changedDocument)
            }
        }
        let changedEdition = try changedSource(b.document, key: "editionID", value: "changed-edition")
        XCTAssertThrowsError(try result.validatedMatch(selected.id, context: current,
            left: a.document, right: changedEdition)) {
            XCTAssertEqual($0 as? Alignment.Failure, .changedDocument)
        }
        let changedInput = context(firstCapture, secondCapture, generation: generation, rightRetry: 1)
        XCTAssertNil(state.navigationSnapshot(context: changedInput))
        XCTAssertThrowsError(try result.validatedMatch(selected.id, context: changedInput,
            left: a.document, right: b.document)) {
            XCTAssertEqual($0 as? Alignment.Failure, .changedInput)
        }
        state.invalidate()
        XCTAssertNil(state.navigationSnapshot(context: current))
        // The View must not act on this retained value; its current result lookup
        // is now absent. The original full action validator was not replaced.
        XCTAssertNil(state.result(context: current))
    }

    /// Same retained DTO hashes/window/checksums as the original profile. Measures
    /// only the new validated snapshot route; original profile/acceptance bodies
    /// above remain unchanged and are not silently replaced with this fast path.
    func testProfileValidatedNavigationSnapshotFor4096TargetsAndPaneEvaluations() throws {
        let (a, b) = try editions()
        let first = (0..<4_096).map {
            TorahTextSegment(canonicalRef: "Genesis-loaded:\($0)", text: "שָׁלוֹם \($0)", ordinal: $0)
        }
        let second = (0..<8_192).reversed().map {
            TorahTextSegment(canonicalRef: "Genesis-loaded:\($0)", text: "מקור שני \($0)", ordinal: $0)
        }
        let left = copy(a.document, segments: first), right = copy(b.document, segments: second)
        let leftID = try XCTUnwrap(UUID(uuidString: "11111111-1111-4111-8111-111111111111"))
        let rightID = try XCTUnwrap(UUID(uuidString: "22222222-2222-4222-8222-222222222222"))
        let generation = try XCTUnwrap(UUID(uuidString: "33333333-3333-4333-8333-333333333333"))
        let current = try context(capture(a, id: leftID), capture(b, id: rightID), generation: generation)
        let leftBytes = try bytes(left), rightBytes = try bytes(right)
        func digest(_ data: Data) -> String {
            SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
        }
        XCTAssertEqual(digest(leftBytes), "20dcbcd1558e770e71cf39044492aebca23fdfec9072796a4dc24b5f7c984b68")
        XCTAssertEqual(digest(rightBytes), "9bf4230a18f4b36705e99e9645e00d14824fca646fb2d173e1797691e1936570")

        let result = try Alignment(context: current, left: left, right: right)
        var state = Alignment.Presentation()
        let request = state.begin(context: current)
        XCTAssertTrue(state.complete(result, for: request))
        let snapshot = try XCTUnwrap(state.navigationSnapshot(context: current))
        var measurements: [[String: Any]] = []
        func measure(_ name: String, iterations: Int, _ operation: (Int) throws -> Int) throws -> Int {
            var checksum = 0
            let start = DispatchTime.now().uptimeNanoseconds
            for index in 0..<iterations { checksum &+= try operation(index) }
            let elapsed = DispatchTime.now().uptimeNanoseconds - start
            measurements.append([
                "name": name, "iterations": iterations, "checksum": checksum,
                "elapsedNanoseconds": elapsed, "nanosecondsPerIteration": Double(elapsed) / Double(iterations)
            ])
            return checksum
        }
        let acquisitions = try measure("validatedSnapshotAcquisition", iterations: 256) { _ in
            state.navigationSnapshot(context: current) != nil ? 1 : 0
        }
        XCTAssertEqual(acquisitions, 256)
        let lookups = try measure("validatedSnapshotExactTargetLookup", iterations: 8_192) { index in
            let side: Alignment.Side = index < 4_096 ? .first : .second
            guard let match = snapshot.match(for: first[index % 4_096].id, on: side) else {
                throw Alignment.Failure.missingMatch
            }
            return match.segment(for: side).ordinal + 1
        }
        XCTAssertEqual(lookups, 2 * 4_096 * 4_097 / 2)

        let window = (0..<64).map { first[$0 * 61].id }
        let rowGuards = try measure("validatedSnapshot64RowsPerPane", iterations: 4) { _ in
            guard let accepted = state.navigationSnapshot(context: current) else {
                throw Alignment.Failure.changedInput
            }
            var hits = 0
            for segmentID in window {
                for side in Alignment.Side.allCases {
                    guard accepted.match(for: segmentID, on: side) != nil else {
                        throw Alignment.Failure.missingMatch
                    }
                    hits += 1
                }
            }
            return hits
        }
        XCTAssertEqual(rowGuards, 4 * 64 * 2)

        let actions = try measure("unchangedFullDTOExplicitAction", iterations: 4) { index in
            let selected = result.matches[index * 61]
            let accepted = try result.validatedMatch(selected.id, context: current, left: left, right: right)
            return accepted.first.ordinal + 1
        }
        XCTAssertEqual(actions, (0..<4).reduce(0) { $0 + $1 * 61 + 1 })

        let report: [String: Any] = [
            "schema": "pinkha-alignment-snapshot-profile-v1",
            "baselineNativeSource": "9dbab2ed658cdd55c89b0b224010993ced48942b",
            "leftSegments": first.count, "rightSegments": second.count, "sharedSegments": result.matches.count,
            "leftDocumentSHA256": digest(leftBytes), "rightDocumentSHA256": digest(rightBytes),
            "leftDocumentBytes": leftBytes.count, "rightDocumentBytes": rightBytes.count,
            "leftCaptureID": leftID.uuidString, "rightCaptureID": rightID.uuidString,
            "generation": generation.uuidString, "measurements": measurements,
            "measurementBoundary": "Debug original PinkhaKit APIs on byte-identical retained DTOs. Four64-row-per-pane evaluations each acquire a fresh full-context validated snapshot. Full DTO action validation unchanged. No mounted UI/frame/device or release-build claim."
        ]
        let encoded = try JSONSerialization.data(withJSONObject: report, options: [.sortedKeys])
        if let destination = ProcessInfo.processInfo.environment["PINKHA_ALIGNMENT_SNAPSHOT_PROFILE_OUTPUT"] {
            let folder = URL(fileURLWithPath: destination, isDirectory: true)
            let outputAlreadyExists = FileManager.default.fileExists(atPath: folder.path)
            XCTAssertFalse(outputAlreadyExists)
            guard !outputAlreadyExists else { throw CocoaError(.fileWriteFileExists) }
            try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: false)
            try leftBytes.write(to: folder.appendingPathComponent("left-4096.json"), options: [.atomic])
            try rightBytes.write(to: folder.appendingPathComponent("right-8192.json"), options: [.atomic])
            try encoded.write(to: folder.appendingPathComponent("profile.json"), options: [.atomic])
        }
        print("PINKHA_ALIGNMENT_SNAPSHOT_PROFILE " + (try XCTUnwrap(String(data: encoded, encoding: .utf8))))
    }

}
