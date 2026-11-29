import Foundation
import XCTest
import PinkhaAnyEngine
import PinkhaAnyIntegration
@testable import PinkhaAnyHost

/// Wire/consumer unit tests only. These explicit DTO fixtures do not qualify
/// native storage; the separate genuine Go Store/HTTP cohort owns that claim.
final class AnyStructuralKeyboardContractTests: XCTestCase {
    private func workspace(_ account: String = "account") throws -> AnyTorahWorkspace {
        try .init(accountID: account, spaceID: "space")
    }
    private func block(_ id: String, _ text: String, content: String = "opaque-native-content-fixture") -> AnyJSON {
        let bytes = Data(content.utf8)
        return .object([
            "ID": .string(id), "OriginID": .string(id), "BirthCID": .string("native-birth-" + id),
            "StateWriter": .string("native-writer-" + id), "Type": .string("paragraph"),
            "ParentID": .string(""), "Position": .string(id), "RawText": .string(text), "DisplayText": .string(text),
            "ContentSHA256": .string(AnyContentDigest.sha256(bytes)), "CanonicalContent": .string(bytes.base64EncodedString()),
            "Editable": .bool(true), "Literal": .bool(false), "Marks": .null
        ])
    }
    private func read(_ blocks: [AnyJSON], change: [String: AnyJSON] = [:]) throws -> AnyStructuralRead {
        var value: [String: AnyJSON] = [
            "Contract": .string(AnyStructuralContract.service), "Grammar": .string(AnyStructuralContract.grammar),
            "Dataset": .string("editor_blocks"), "SpaceID": .string("space"), "ObjectID": .string("object"),
            "CurrentSignedFrontierVerified": .bool(true), "WholeGroupSemanticsVerified": .bool(true),
            "AtomicallyPublished": .bool(true), "Provisional": .bool(true), "CurrentWriterLeaseGranted": .bool(false),
            "LocalAddSeq": .integer(1), "LocalApplySeq": .integer(1), "EpochCID": .string("native-epoch"),
            "SeedActivationCID": .string("native-seed"), "SeedSHA256": .string(String(repeating: "a", count: 64)),
            "ProjectionSHA256": .string(String(repeating: "b", count: 64)),
            "HistorySHA256": .string(String(repeating: "c", count: 64)),
            "NativeFrontier": .array([.string("native-head")]), "Blocks": .array(blocks), "Outcomes": .null
        ]
        value.merge(change) { _, replacement in replacement }
        return try .init(.object(value), workspace: workspace(), objectID: "object")
    }

    func testUTF16AndIMEAreCheckedBeforeAnOperationCanBeSent() throws {
        let current = try read([block("a", "A🌱שָ")])
        XCTAssertThrowsError(try AnyStructuralKeyboardInput(read: current, objectID: "object", blockID: "a",
            action: .returnKey, draft: "A🌱שָ", selection: .init(location: 2, length: 0),
            revision: 1, isComposing: false))
        XCTAssertThrowsError(try AnyStructuralKeyboardInput(read: current, objectID: "object", blockID: "a",
            action: .returnKey, draft: "A🌱שָ", selection: .init(location: 3, length: 0),
            revision: 1, isComposing: true))
        let exact = try AnyStructuralKeyboardInput(read: current, objectID: "object", blockID: "a",
            action: .returnKey, draft: "A🌱שָ", selection: .init(location: 3, length: 0),
            revision: 7, isComposing: false)
        XCTAssertEqual(exact.request["SelectionUTF16"], .integer(3))
        XCTAssertEqual(exact.draftRevision, 7)
        XCTAssertEqual(exact.request["RawText"]?.string?.utf8.map { $0 }, Array("A🌱שָ".utf8))
        XCTAssertEqual(exact.request["ExpectedProjectionSHA256"], current.original["ProjectionSHA256"])
    }

    func testTypedMarkupIsRetainedAsUnsupportedInsteadOfSilentlyChangingItsDisplay() throws {
        let current = try read([block("a", "plain")])
        XCTAssertThrowsError(try AnyStructuralKeyboardInput(read: current, objectID: "object", blockID: "a",
            action: .edit, draft: "**new style**", selection: .init(location: 13, length: 0),
            revision: 1, isComposing: false))
        let original = try read([block("a", "e\u{0301}")])
        let input = try AnyStructuralKeyboardInput(read: original, objectID: "object", blockID: "a",
            action: .edit, draft: "é", selection: .init(location: 1, length: 0), revision: 1, isComposing: false)
        XCTAssertFalse(try AnyStructuralKeyboardInput.matchesReadback(original, request: input.request, focusID: "a"),
            "Swift canonical equivalence must not clear differently spelled visible input")
    }

    func testAppliedOutcomeDoesNotClearLaterDifferentTextOrInventABirth() throws {
        let initial = try read([block("a", "one two")])
        let input = try AnyStructuralKeyboardInput(read: initial, objectID: "object", blockID: "a",
            action: .returnKey, draft: "one two", selection: .init(location: 3, length: 0),
            revision: 8, isComposing: false)
        let expected = try read([block("a", "one"), block("actual-native-birth", " two")])
        XCTAssertFalse(try AnyStructuralKeyboardInput.matchesReadback(expected, request: input.request, focusID: nil))
        XCTAssertFalse(try AnyStructuralKeyboardInput.matchesReadback(expected, request: input.request, focusID: "guessed-birth"))
        XCTAssertTrue(try AnyStructuralKeyboardInput.matchesReadback(expected, request: input.request, focusID: "actual-native-birth"))
        let later = try read([block("a", "later edit"), block("actual-native-birth", " two")])
        XCTAssertFalse(try AnyStructuralKeyboardInput.matchesReadback(later, request: input.request, focusID: "actual-native-birth"))
    }

    func testBoundaryJoinRequiresTheActualConsumedRowAndBothFrozenDrafts() throws {
        let initial = try read([block("a", "left"), block("b", "right")])
        let input = try AnyStructuralKeyboardInput(read: initial, objectID: "object", blockID: "b",
            action: .backspace, draft: "right!", selection: .init(location: 0, length: 0),
            previousDraft: "left ", revision: 3, isComposing: false)
        XCTAssertEqual(input.request["PreviousID"], .string("a"))
        XCTAssertTrue(try AnyStructuralKeyboardInput.matchesReadback(
            read([block("a", "left right!")]), request: input.request, focusID: "a"))
        XCTAssertFalse(try AnyStructuralKeyboardInput.matchesReadback(
            read([block("a", "left right!"), block("b", "right")]), request: input.request, focusID: "a"))
        XCTAssertFalse(try AnyStructuralKeyboardInput.matchesReadback(
            read([block("a", "left right")]), request: input.request, focusID: "a"))
    }

    func testNativeErrorAndObservedReceiptRemainDistinctFromProjectionSuccess() throws {
        let response: AnyJSON = .object([
            "contract": .string(AnyStructuralContract.transport),
            "result": .object(["NativeRecordObserved": .bool(true), "ProjectionQualified": .bool(false)]),
            "error": .object(["kind": .string("cancelled"), "message": .string("context cancelled"), "conflict": .null])
        ])
        let parsed = try AnyStructuralNativeEnvelope(response)
        XCTAssertEqual(parsed.result?["NativeRecordObserved"], .bool(true))
        XCTAssertEqual(parsed.failure?["kind"], .string("cancelled"))
        XCTAssertThrowsError(try parsed.requireResult())
        XCTAssertThrowsError(try read([], change: ["CurrentSignedFrontierVerified": .bool(false)]))
        XCTAssertThrowsError(try read([], change: ["CurrentWriterLeaseGranted": .bool(true)]))
    }
}

#if DEBUG && canImport(Darwin)
final class AnyStructuralIntentJournalTests: XCTestCase {
    func testWholeInputAndEffectErrorSurviveColdJournalOpenWithoutASecondOperation() throws {
        let parent = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false, attributes: [.posixPermissions: 0o700])
        defer { try? FileManager.default.removeItem(at: parent) }
        let workspace = try AnyTorahWorkspace(accountID: "account", spaceID: "space")
        let operation = String(repeating: "a", count: 64)
        let request: AnyJSON = .object(["ObjectID": .string("object"), "DraftText": .string("שָ 🌱 e\u{0301}")])
        let group: AnyJSON = .object(["whole": .array([.string("unknown field bytes"), .integer(9_007_199_254_740_993)])])
        let effect: AnyJSON = .object(["result": .object(["NativeRecordObserved": .bool(true)]),
                                      "error": .object(["kind": .string("cancelled")])])
        var journal: AnyStructuralIntentJournal? = try .openForTesting(workspace: workspace, networkID: "network", parent: parent)
        try journal!.reserve(objectID: "object", operationID: operation, kind: "keyboard", request: request)
        try journal!.bindInput(group, role: "group", operationID: operation)
        try journal!.observe(effect, role: "group/commit", operationID: operation)
        try journal!.mark("pending", operationID: operation)
        journal = nil
        journal = try .openForTesting(workspace: workspace, networkID: "network", parent: parent)
        let recovered = try XCTUnwrap(journal!.unresolved(objectID: "object"))
        XCTAssertEqual(recovered.operationID, operation)
        XCTAssertTrue(try AnyStructuralContract.same(recovered.request, request))
        XCTAssertTrue(try AnyStructuralContract.same(try XCTUnwrap(recovered.inputs["group"]), group))
        XCTAssertTrue(try AnyStructuralContract.same(try XCTUnwrap(recovered.observations.first).body, effect))
        XCTAssertThrowsError(try journal!.reserve(objectID: "object", operationID: String(repeating: "b", count: 64),
            kind: "keyboard", request: request))
        let different = try AnyTorahWorkspace(accountID: "other-account", spaceID: "space")
        let other = try AnyStructuralIntentJournal.openForTesting(workspace: different, networkID: "network", parent: parent)
        XCTAssertNil(try other.unresolved(objectID: "object"))
        journal = nil
    }

    func testFirstInputAndTerminalDecisionCannotBeRewritten() throws {
        let parent = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString, isDirectory: true)
        try FileManager.default.createDirectory(at: parent, withIntermediateDirectories: false, attributes: [.posixPermissions: 0o700])
        defer { try? FileManager.default.removeItem(at: parent) }
        let workspace = try AnyTorahWorkspace(accountID: "account", spaceID: "space")
        let journal = try AnyStructuralIntentJournal.openForTesting(workspace: workspace, networkID: "network", parent: parent)
        let operation = String(repeating: "c", count: 64)
        try journal.reserve(objectID: "object", operationID: operation, kind: "keyboard", request: .string("exact first input"))
        XCTAssertThrowsError(try journal.reserve(objectID: "object", operationID: operation,
            kind: "keyboard", request: .string("different input")))
        try journal.bindInput(.string("whole first group"), role: "group", operationID: operation)
        XCTAssertThrowsError(try journal.bindInput(.string("replacement group"), role: "group", operationID: operation))
        try journal.mark("verified-provisional", operationID: operation)
        XCTAssertNil(try journal.unresolved(objectID: "object"))
        XCTAssertThrowsError(try journal.mark("pending", operationID: operation))
    }
}
#endif
