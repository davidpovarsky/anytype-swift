#if PINKHA_MANAGED_ORIGINAL_EDITOR
import CryptoKit
import Foundation
import PinkhaAnyEngine
@testable import PinkhaAnyHost
import PinkhaAnyIntegration
import PinkhaKit
import ProtobufMessages
import Services
import XCTest
@testable import PinkhaAnyOriginalEditor
import UnifiedDocumentsSDK

/// Synthetic read DATA exercises only the original renderer projection. The
/// opaque fixture bytes are deliberately not a native envelope or anyenc parser
/// fixture. These cases grant no native authority, runtime or UI qualification.
@MainActor
final class ManagedAnyStructuralProjectionTests: XCTestCase {
    func testOriginalOrderIdentityAndOpaqueReadSurviveProjection() throws {
        let fixture = try StructuralProjectionFixture()
        let read = try fixture.read([
            fixture.block("p", position: "a", text: "שָׁלוֹם 😀 e\u{0301}"),
            fixture.block("future", position: "b", type: "future-widget", style: .null),
            fixture.block("inside", parent: "future", position: "a", text: "retained child"),
            fixture.block("last", position: "c", text: "סוף")
        ])
        let projection = try fixture.project(read)
        XCTAssertEqual(projection.information.map(\.id), ["object", "p", "future", "inside", "last"])
        XCTAssertEqual(projection.children.map(\.id), read.blocks.map(\.id))
        XCTAssertEqual(projection.information[0].childrenIds, ["p", "future", "last"])
        XCTAssertEqual(projection.children[1].childrenIds, ["inside"])
        XCTAssertEqual(projection.editableIDs, Set(["p", "last"]))
        XCTAssertEqual(projection.children[1].content, .unsupported)
        XCTAssertEqual(projection.children[2].content, .unsupported)
        XCTAssertEqual(projection.retainedRead.original, read.original)
        XCTAssertEqual(projection.retainedRead.frontier, read.frontier)
        XCTAssertEqual(projection.retainedRead.epochCID, read.epochCID)
        XCTAssertEqual(projection.retainedRead.outcomes, read.outcomes)
        XCTAssertEqual(projection.retainedRead.blocks.map(\.canonicalContent), read.blocks.map(\.canonicalContent))
        guard case let .text(text) = projection.children[0].content else { return XCTFail("Original text cell absent") }
        XCTAssertEqual(Data(text.text.utf8), Data(read.blocks[0].rawText.utf8))
        XCTAssertEqual(projection.details.id, fixture.reference.nativeObjectID)
    }

    func testUnsupportedStylesAndIntrinsicFontsNeverBecomeWritableParagraphs() throws {
        let fixture = try StructuralProjectionFixture()
        let center: AnyJSON = .object([
            "pinkhaWritingDirection": .string("natural"),
            "pinkhaTextAlignment": .string("center"),
            "pinkhaAlignmentWasExplicit": .bool(true)
        ])
        var rows = [
            fixture.block("plain", position: "a", text: "עברית"),
            fixture.block("center", position: "b", style: center),
            fixture.block("missing", position: "c", style: nil),
            fixture.block("unavailable", position: "d", style: .null),
            fixture.block("future-style", position: "e", style: .object(["future": .integer(9_007_199_254_740_993)])),
            fixture.block("forced-rtl", position: "f", style: .object(["pinkhaWritingDirection": .string("rightToLeft")])),
            fixture.block("explicit-natural", position: "g", style: .object([
                "pinkhaTextAlignment": .string("natural"), "pinkhaAlignmentWasExplicit": .bool(true)
            ])),
            fixture.block("heading", position: "h", type: "heading"),
            fixture.block("code", position: "i", type: "code"),
            fixture.block("rich", position: "j", text: "**bold**")
        ]
        var unknownContract = try XCTUnwrap(fixture.block("unknown-contract", position: "k").object)
        unknownContract["StyleProjectionContract"] = .string("unknown-style-contract")
        rows.append(.object(unknownContract))
        var nativeMarked = try XCTUnwrap(fixture.block("native-marked", position: "l").object)
        nativeMarked["Marks"] = .array([.object([
            "Marker": .string("retained-native-marker"),
            "StartUTF16": .integer(0), "LengthUTF16": .integer(1)
        ])])
        rows.append(.object(nativeMarked))
        var displayMismatch = try XCTUnwrap(fixture.block("display-mismatch", position: "m", text: "source text").object)
        displayMismatch["DisplayText"] = .string("different display")
        rows.append(.object(displayMismatch))
        let read = try fixture.read(rows)
        let projection = try fixture.project(read)
        XCTAssertEqual(projection.editableIDs, Set(["plain", "center"]))
        XCTAssertEqual(projection.children[1].horizontalAlignment, .center)
        XCTAssertEqual(projection.children[1].fields[PinkhaSchemaRoles.blockTextDirectionField]?.stringValue, "explicit:center")
        for item in projection.children.dropFirst(2) { XCTAssertEqual(item.content, .unsupported, item.id) }
        XCTAssertEqual(projection.retainedRead.original, read.original)
    }

    func testForeignScopeCannotBeReinterpretedByChangingReference() throws {
        let fixture = try StructuralProjectionFixture()
        let read = try fixture.read([fixture.block("p", position: "a")])
        for (space, object) in [("foreign-space", "object"), ("space", "foreign-object")] {
            let scope = try UnifiedDocumentScope(accountID: "account", workspaceID: "workspace", spaceID: space)
            let reference = try UnifiedDocumentReference(scope: scope, logicalID: fixture.reference.logicalID,
                                                         nativeObjectID: object)
            XCTAssertThrowsError(try ManagedAnyStructuralProjection(read: read, reference: reference, title: "עברית")) {
                XCTAssertEqual($0 as? ManagedAnyEditorError, .wrongDocument)
            }
        }
    }

    func testIncompleteAmbiguousOrReorderedNativeTopologyIsRefused() throws {
        let f = try StructuralProjectionFixture()
        let invalid: [[AnyJSON]] = [
            [f.block("child", parent: "p", position: "a"), f.block("p", position: "a")],
            [f.block("p", parent: "missing", position: "a")],
            [f.block("p", parent: "p", position: "a")],
            [f.block("p", position: "a"), f.block("q", position: "a")],
            [f.block("p", position: "a"), f.block("q", position: "b"), f.block("child", parent: "p", position: "a")],
            [f.block("object", position: "a")],
            [f.block("q", position: "b"), f.block("p", position: "a")],
            // Native byte identities remain distinct, but original renderer
            // String dictionaries cannot represent both canonical equivalents.
            [f.block("\u{00e9}", position: "a"), f.block("e\u{0301}", position: "b")],
            // A canonically equal parent spelling is not the exact native ID.
            [f.block("e\u{0301}", position: "a"),
             f.block("child", parent: "\u{00e9}", position: "a")]
        ]
        for rows in invalid {
            let read = try f.read(rows)
            XCTAssertThrowsError(try f.project(read)) {
                XCTAssertEqual($0 as? ManagedAnyEditorError, .invalidHierarchy)
            }
        }
        var tooDeep: [AnyJSON] = []
        for index in 0...256 {
            let blockID: String = "p" + String(index)
            let parentID: String
            if index == 0 {
                parentID = ""
            } else {
                parentID = "p" + String(index - 1)
            }
            tooDeep.append(f.block(blockID, parent: parentID, position: "a"))
        }
        XCTAssertThrowsError(try f.project(f.read(tooDeep))) {
            XCTAssertEqual($0 as? ManagedAnyEditorError, .invalidHierarchy)
        }
    }
}

struct StructuralProjectionFixture {
    let reference: UnifiedDocumentReference
    let workspace: AnyTorahWorkspace
    let opaque = Data([0, 255, 17, 0, 65, 3, 128])

    init() throws {
        let scope = try UnifiedDocumentScope(accountID: "account", workspaceID: "workspace", spaceID: "space")
        reference = try UnifiedDocumentReference(scope: scope,
            logicalID: UUID(uuidString: "d19d89fa-885d-4b41-80ee-6fa86fe22581")!, nativeObjectID: "object")
        workspace = try AnyTorahWorkspace(accountID: scope.accountID, spaceID: scope.spaceID)
    }

    func block(_ id: String, parent: String = "", position: String,
               type: String = "paragraph", text: String = "plain",
               style: AnyJSON? = .object([:])) -> AnyJSON {
        var row: [String: AnyJSON] = [
            "ID": .string(id), "OriginID": .string(id), "BirthCID": .string("birth"),
            "StateWriter": .string("writer"), "Type": .string(type),
            "ParentID": .string(parent), "Position": .string(position),
            "RawText": .string(text), "DisplayText": .string(text),
            "Editable": .bool(true), "Literal": .bool(type == "code"), "Marks": .array([]),
            "CanonicalContent": .string(opaque.base64EncodedString()),
            "ContentSHA256": .string(SHA256.hash(data: opaque).map { String(format: "%02x", $0) }.joined()),
            "ParentCapturedID": .string(parent), "ParentOriginID": .string(parent),
            "StyleProjectionContract": .string("pinkha-structural-paragraph-style-v1"),
            "FutureBlockField": .object(["n": .integer(9_007_199_254_740_993), "text": .string("e\u{0301}")])
        ]
        if let style { row["Style"] = style }
        return .object(row)
    }

    func read(_ blocks: [AnyJSON]) throws -> AnyStructuralRead {
        let value: AnyJSON = .object([
            "Contract": .string(AnyStructuralContract.service), "Grammar": .string(AnyStructuralContract.grammar),
            "SpaceID": .string(workspace.spaceID), "ObjectID": .string(reference.nativeObjectID),
            "Dataset": .string("editor_blocks"), "EpochCID": .string("epoch"), "SeedActivationCID": .string("seed"),
            "SeedSHA256": .string(String(repeating: "1", count: 64)),
            "ProjectionSHA256": .string(String(repeating: "2", count: 64)),
            "HistorySHA256": .string(String(repeating: "3", count: 64)),
            "NativeFrontier": .array([.string("head-a"), .string("head-b")]),
            "LocalAddSeq": .integer(12), "LocalApplySeq": .integer(11),
            "CurrentSignedFrontierVerified": .bool(true), "WholeGroupSemanticsVerified": .bool(true),
            "AtomicallyPublished": .bool(true), "Provisional": .bool(true), "CurrentWriterLeaseGranted": .bool(false),
            "Blocks": .array(blocks),
            "Outcomes": .array([.object(["ChangeID": .string("conflicted-group"), "Status": .string("conflict")])]),
            "FutureDocumentField": .object(["n": .integer(9_007_199_254_740_993), "text": .string("מקור")])
        ])
        return try AnyStructuralRead(value, workspace: workspace, objectID: reference.nativeObjectID)
    }

    func project(_ read: AnyStructuralRead) throws -> ManagedAnyStructuralProjection {
        try ManagedAnyStructuralProjection(read: read, reference: reference, title: "מסמך עברי")
    }
}
#endif
