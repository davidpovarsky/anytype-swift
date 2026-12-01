import Foundation
import XCTest
@testable import PinkhaAnyHost
@testable import PinkhaAnyEngine

final class AnyManagedDocumentTransportTests: XCTestCase {
    private let space = "space"
    private let document = "document"
    private var query: AnyJSON {
        .object(["objectId": .string(document), "dataset": .string("editor_blocks"),
                 "limit": .integer(10001), "includeTotal": .bool(true),
                 "sort": .array([.string("nav.pos"), .string("id")])])
    }

    func testExactNotebookVocabularyMapsToCapturedRunRoutes() throws {
        let prefix = ["v1", "spaces", space]
        let bound = ["v1", "pinkha", "bound", "spaces", space, "managed-documents", document]
        let examples: [(String, [String], AnyJSON?, [String])] = [
            ("GET", prefix + ["pinkha", "managed-documents", document], nil, bound),
            ("GET", prefix + ["pinkha", "managed-documents", document, "identity"], nil, bound + ["identity"]),
            ("GET", prefix + ["objects", document], nil, bound + ["object"]),
            ("POST", prefix + ["query"], query, bound + ["query"]),
            ("GET", prefix + ["objects", document, "editor", "editor_blocks", "markdown"], nil,
             bound + ["editor", "editor_blocks", "markdown"]),
            ("PATCH", prefix + ["objects", document, "editor", "editor_blocks", "blocks", "block"],
             .object(["set": .object(["text": .string("שלום")])]),
             bound + ["editor", "editor_blocks", "blocks", "block"])
        ]
        for (method, path, body, expected) in examples {
            XCTAssertEqual(try AnyManagedDocumentTransport.boundPath(
                method: method, path: path, body: body, spaceID: space), expected)
            try AnyNativeAccountRunBinding.requireRoute(method: method, path: expected)
        }
        XCTAssertNil(try AnyManagedDocumentTransport.boundPath(method: "GET",
            path: ["v1", "pinkha", "capabilities"], body: nil, spaceID: space))
    }

    func testOpaqueComponentsRejectTraversalAndURLSyntaxBeforeDispatch() throws {
        for invalid in ["", ".", "..", "../other", "x/y", "x\\y", "x?query",
                        "x#fragment", "%2F", "%252F", "bad\u{0}", "has space",
                        "tab\t", "é", String(repeating: "x", count: 1025)] {
            let prefix = ["v1", "spaces", space]
            for path in [
                prefix + ["objects", invalid],
                prefix + ["pinkha", "managed-documents", invalid],
                prefix + ["objects", document, "editor", "editor_blocks", "blocks", invalid]
            ] {
                let method = path.last == invalid && path.count == 9 ? "PATCH" : "GET"
                XCTAssertThrowsError(try AnyManagedDocumentTransport.boundPath(
                    method: method, path: path, body: nil, spaceID: space))
            }
            let invalidQuery = AnyJSON.object(["objectId": .string(invalid),
                                               "dataset": .string("editor_blocks")])
            XCTAssertThrowsError(try AnyManagedDocumentTransport.boundPath(method: "POST",
                path: prefix + ["query"], body: invalidQuery, spaceID: space))
            XCTAssertFalse(AnyNativeAccountRunBinding.isManagedDocumentRoute(method: "GET",
                path: ["v1", "pinkha", "bound", "spaces", space, "managed-documents", invalid]))
        }
    }

    func testParagraphEditRequiresExactTextCASAndCapturedRun() throws {
        let valid: [String: AnyJSON] = ["set": .object(["text": .string("שלום")]),
            "unset": .array([]), "ifVersion": .string("version"), "ifStartedAt": .string("run")]
        try AnyManagedDocumentTransport.requireParagraphEdit(.object(valid), engineStartedAt: "run")
        var invalid: [[String: AnyJSON]] = []
        for key in ["set", "unset", "ifVersion", "ifStartedAt"] {
            var fields = valid; fields.removeValue(forKey: key); invalid.append(fields)
        }
        for (key, value) in [
            ("ifVersion", AnyJSON.string("")), ("ifStartedAt", .string("another-run")),
            ("set", .object(["text": .integer(1)])),
            ("set", .object(["text": .string("ok"), "type": .string("code")])),
            ("set", .object(["nav.parentId": .string("foreign")])),
            ("set", .object(["text": .string(String(repeating: "x", count: 65_537))])),
            ("unset", .array([.string("text")])), ("unknown", .bool(true))
        ] {
            var fields = valid; fields[key] = value; invalid.append(fields)
        }
        for fields in invalid {
            XCTAssertThrowsError(try AnyManagedDocumentTransport.requireParagraphEdit(
                .object(fields), engineStartedAt: "run"))
        }
    }

    func testForeignSpaceControlsAndUnsupportedMutationsCannotBeForwarded() throws {
        for (method, path, body) in [
            ("GET", ["v1", "spaces", "other", "objects", document], nil),
            ("POST", ["v1", "auth"], AnyJSON.object([:])),
            ("DELETE", ["v1", "spaces", space, "objects", document], nil),
            ("POST", ["v1", "spaces", space, "objects"], AnyJSON.object([:])),
            ("PUT", ["v1", "spaces", space, "objects", document, "editor", "editor_blocks", "markdown"],
             AnyJSON.object([:])),
            ("GET", ["v1", "pinkha", "capabilities"], AnyJSON.object([:])),
            ("POST", ["v1", "spaces", space, "query"],
             AnyJSON.object(["objectId": .string(document), "dataset": .string("objects")]))
        ] as [(String, [String], AnyJSON?)] {
            XCTAssertThrowsError(try AnyManagedDocumentTransport.boundPath(
                method: method, path: path, body: body, spaceID: space))
        }
    }
}
