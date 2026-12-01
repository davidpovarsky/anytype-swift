import Foundation
import XCTest
import PinkhaAnyEngine
@testable import PinkhaAnyHost

/// Fixed vectors emitted by the ORIGINAL native managedsource package at
/// a8f7cc32ab7ab163c973e28c2e4fce0fcf857214. This tests wire conformance,
/// not native signatures/current ACL; actual source HTTP/peer gates cover those.
final class ManagedSourceContractTests: XCTestCase {
    private let account = "synthetic-account"
    private let network = "synthetic-network"
    private let space = "synthetic-space"
    private let workspace = "shared-workspace"
    private let started = "2026-12-01T12:34:56.123456789Z"

    private func vectors() throws -> [AnyJSON] { try JSONDecoder().decode([AnyJSON].self, from: nativeVectors) }
    private func operation(_ index: Int = 0) throws -> AnyManagedSourceOperation {
        let vector = try vectors()[index]
        return try .init(input: .decode(vector["input"]!), accountID: account, networkID: network,
                         spaceID: space, engineStartedAt: started)
    }
    private func reference() throws -> AnyJSON { try vectors()[1]["input"]!["previous"]! }
    private func outcome(_ state: String) throws -> [String: AnyJSON] {
        let vector = try vectors()[0]
        var result: [String: AnyJSON] = ["contract": .string(AnyManagedSourceIdentity.contract),
            "identity": vector["identity"]!, "reference": try reference(), "state": .string(state),
            "currentReference": try reference(), "currentState": .string("ready"), "replayed": .bool(false),
            "operationId": .string(""), "payloadHash": .string(""), "sourceHash": .string(""), "fingerprint": .string("")]
        if state == "committed" || state == "unchanged" {
            let op = try operation()
            result["operationId"] = .string(op.input.operationID)
            result["payloadHash"] = .string(op.input.payloadHash); result["sourceHash"] = .string(op.input.sourceHash)
            result["fingerprint"] = .string(op.fingerprint)
            result["acknowledgement"] = .string(state == "committed" ? "signedLocalCommit" : "durableLocalReadback")
            result[state == "committed" ? "changeId" : "evidenceChangeId"] = .string("synthetic-native-change")
        } else if state == "inspected" {
            result["evidenceChangeId"] = .string("synthetic-bootstrap-proof")
        }
        return result
    }
    private func decode(_ fields: [String: AnyJSON], operation: AnyManagedSourceOperation? = nil) throws -> AnyManagedSourceOutcome {
        try .decode(.object(fields), accountID: account, networkID: network, spaceID: space,
                    workspaceID: workspace, operation: operation)
    }

    func testOriginalGoWireVectorsAndExactIdentity() throws {
        for vector in try vectors() {
            let input = try AnyManagedSourceInput.decode(vector["input"]!)
            let actual = try AnyManagedSourceOperation(input: input, accountID: account, networkID: network,
                                                       spaceID: space, engineStartedAt: started)
            XCTAssertEqual(actual.fingerprint, vector["fingerprint"]?.string)
            XCTAssertEqual(actual.identity.digest, vector["identity"]?["digest"]?.string)
            XCTAssertEqual(actual.identity.logicalID.uuidString.lowercased(), vector["identity"]?["logicalId"]?.string)
            XCTAssertEqual(actual.identity.projectionID, vector["identity"]?["projectionId"]?.string)
            XCTAssertTrue(input.orderedJSON.utf8.elementsEqual(try XCTUnwrap(vector["inputWire"]?.string).utf8))
        }
        let decomposed = try operation(0), composed = try operation(2)
        XCTAssertEqual(decomposed.input.source.sourceID, composed.input.source.sourceID, "Swift String canonical equality is intentionally insufficient")
        XCTAssertNotEqual(decomposed.input.source, composed.input.source)
        XCTAssertNotEqual(decomposed.identity.logicalID, composed.identity.logicalID)
        XCTAssertEqual(NativeSourceContract.quoted("\u{2029}"), "\"\\u2029\"")
    }

    func testOriginalOperationRestoreAndInputTamperRefusal() throws {
        let original = try operation(1)
        let encoded = try original.serialized()
        let restored = try AnyManagedSourceOperation(restoring: encoded)
        XCTAssertEqual(restored.fingerprint, original.fingerprint)
        XCTAssertEqual(restored.input.previous, original.input.previous)
        XCTAssertEqual(restored.engineStartedAt, started)
        XCTAssertTrue(restored.input.orderedJSON.utf8.elementsEqual(original.input.orderedJSON.utf8))
        var archive = try XCTUnwrap(JSONDecoder().decode(AnyJSON.self, from: encoded).object)
        var input = try XCTUnwrap(archive["input"]?.object)
        input["paragraph"] = .string("changed exact original bytes")
        archive["input"] = .object(input)
        XCTAssertThrowsError(try AnyManagedSourceOperation(restoring: JSONEncoder().encode(AnyJSON.object(archive))))
        var differentScope = try XCTUnwrap(JSONDecoder().decode(AnyJSON.self, from: encoded).object)
        differentScope["networkId"] = .string("other-native-network")
        XCTAssertThrowsError(try AnyManagedSourceOperation(restoring: JSONEncoder().encode(AnyJSON.object(differentScope))))
        XCTAssertThrowsError(try AnyManagedSourceInput(source: original.input.source, operationID: "original",
            payloadHash: original.input.payloadHash, sourceHash: original.input.sourceHash, title: "title",
            paragraph: String(repeating: "א", count: 32_769)))
    }

    func testSourceIdentityExcludesOperationAndContent() throws {
        let first = try operation()
        let changed = try AnyManagedSourceInput(source: first.input.source, operationID: "later-original-operation",
            payloadHash: String(repeating: "a", count: 64), sourceHash: String(repeating: "b", count: 64),
            title: "כותרת מאוחרת", paragraph: "עריכה אחרת")
        let next = try AnyManagedSourceOperation(input: changed, accountID: account, networkID: network,
                                                 spaceID: space, engineStartedAt: "2026-12-02T00:00:00Z")
        XCTAssertEqual(next.identity.logicalID, first.identity.logicalID)
        XCTAssertEqual(next.identity.projectionID, first.identity.projectionID)
        XCTAssertNotEqual(next.fingerprint, first.fingerprint)
    }

    func testSignedCommitAndLocalAdoptionCannotBeInterchanged() throws {
        let op = try operation()
        let committed = try decode(outcome("committed"), operation: op)
        XCTAssertEqual(committed.acknowledgement, .signedLocalCommit)
        XCTAssertNotNil(committed.changeID); XCTAssertNil(committed.evidenceChangeID)
        let adopted = try decode(outcome("unchanged"), operation: op)
        XCTAssertEqual(adopted.acknowledgement, .durableLocalReadback)
        XCTAssertNil(adopted.changeID); XCTAssertNotNil(adopted.evidenceChangeID)
        var bad = try outcome("unchanged")
        bad["changeId"] = .string("invented-change")
        XCTAssertThrowsError(try decode(bad, operation: op))
        bad = try outcome("committed"); bad["acknowledgement"] = .string("remoteReplicated")
        XCTAssertThrowsError(try decode(bad, operation: op))
        bad = try outcome("committed"); bad["fingerprint"] = .string(String(repeating:"f",count:64))
        XCTAssertThrowsError(try decode(bad, operation: op))
        bad = try outcome("committed"); bad["state"] = .string("unknown")
        XCTAssertThrowsError(try decode(bad, operation: op))
    }

    func testTaggedInspectionSurvivesMissingProjectionAndRejectsForeignScope() throws {
        var inspected = try outcome("inspected")
        inspected["currentReference"] = nil; inspected["currentState"] = .string("unavailable")
        let objectID = try XCTUnwrap(reference()["objectId"]?.string)
        let result = try AnyManagedDocumentIdentity.decode(.object(inspected), expectedObjectID: objectID,
            accountID: account, networkID: network, spaceID: space, workspaceID: workspace)
        XCTAssertEqual(result.logicalID, try operation().identity.logicalID)
        XCTAssertNil(result.creationFingerprint)
        XCTAssertEqual(result.source?.currentState, "unavailable")
        XCTAssertNil(result.source?.acknowledgement)
        for (accountID, networkID, workspaceID) in [("foreign", network, workspace), (account, "foreign", workspace), (account, network, "foreign")] {
            XCTAssertThrowsError(try AnyManagedDocumentIdentity.decode(.object(inspected), expectedObjectID: objectID,
                accountID: accountID, networkID: networkID, spaceID: space, workspaceID: workspaceID))
        }
        inspected["acknowledgement"] = .string("signedLocalCommit")
        XCTAssertThrowsError(try decode(inspected))
        let old: AnyJSON = .object(["contract": .string("pinkha-managed-document-creation-v2"), "objectId": .string("original-v2-root"),
            "logicalId": .string("0149bda5-8f38-4f2c-a58d-0d2a1a419e26"), "fingerprint": .string(String(repeating:"a",count:64))])
        let legacy = try AnyManagedDocumentIdentity.decode(old, expectedObjectID: "original-v2-root", accountID: account,
            networkID: network, spaceID: space, workspaceID: workspace)
        XCTAssertNotNil(legacy.creationFingerprint); XCTAssertNil(legacy.source)
    }
}

private let nativeVectors = Data(
#"""
[
  {
    "contentFingerprint": "c2c18b7573e498213f7ac6568ec54aa6dda53c6922053913ecb20f1e6e574957",
    "fingerprint": "2b1c27e0a2176ff07e5195875644f174a33d16db63516ecc2df51c9baaf64767",
    "identity": {
      "contract": "pinkha-managed-source-document-v1",
      "scope": {
        "accountId": "synthetic-account",
        "networkId": "synthetic-network",
        "spaceId": "synthetic-space",
        "source": {
          "providerId": "apple-notes",
          "workspaceId": "shared-workspace",
          "sourceNamespace": "original-account",
          "sourceId": "note/נִקּוּד é"
        }
      },
      "digest": "561f15af04432240e505b4e286333fedd8b2651dc96843cc17fe1d7e2edb51ff",
      "logicalId": "561f15af-0443-8240-a505-b4e286333fed",
      "projectionId": "source_561f15af04432240e505b4e286333fedd8b2651dc96843cc17fe1d7e2edb51ff"
    },
    "input": {
      "source": {
        "providerId": "apple-notes",
        "workspaceId": "shared-workspace",
        "sourceNamespace": "original-account",
        "sourceId": "note/נִקּוּד é"
      },
      "operationId": "original-batch/opaque-id",
      "payloadHash": "842418056def471e162390f5220bd78d15928be536f9349a93ac8373f521d9e7",
      "sourceHash": "a49a045eaf9c79ba9bfbdfab3554aa99479dd5dc567ac180e54248e0e4e31221",
      "title": "כותרת \u003c\u003e\u0026\u2028",
      "paragraph": "\u0001\nנִקּוּד é 😀"
    },
    "inputWire": "{\"source\":{\"providerId\":\"apple-notes\",\"workspaceId\":\"shared-workspace\",\"sourceNamespace\":\"original-account\",\"sourceId\":\"note/נִקּוּד é\"},\"operationId\":\"original-batch/opaque-id\",\"payloadHash\":\"842418056def471e162390f5220bd78d15928be536f9349a93ac8373f521d9e7\",\"sourceHash\":\"a49a045eaf9c79ba9bfbdfab3554aa99479dd5dc567ac180e54248e0e4e31221\",\"title\":\"כותרת \\u003c\\u003e\\u0026\\u2028\",\"paragraph\":\"\\u0001\\nנִקּוּד é 😀\"}",
    "name": "initial"
  },
  {
    "contentFingerprint": "c2c18b7573e498213f7ac6568ec54aa6dda53c6922053913ecb20f1e6e574957",
    "fingerprint": "f0be22fe733efba136838cb3cd39f0792e277e45fa4b51b372a5430f2f3aa373",
    "identity": {
      "contract": "pinkha-managed-source-document-v1",
      "scope": {
        "accountId": "synthetic-account",
        "networkId": "synthetic-network",
        "spaceId": "synthetic-space",
        "source": {
          "providerId": "apple-notes",
          "workspaceId": "shared-workspace",
          "sourceNamespace": "original-account",
          "sourceId": "note/נִקּוּד é"
        }
      },
      "digest": "561f15af04432240e505b4e286333fedd8b2651dc96843cc17fe1d7e2edb51ff",
      "logicalId": "561f15af-0443-8240-a505-b4e286333fed",
      "projectionId": "source_561f15af04432240e505b4e286333fedd8b2651dc96843cc17fe1d7e2edb51ff"
    },
    "input": {
      "source": {
        "providerId": "apple-notes",
        "workspaceId": "shared-workspace",
        "sourceNamespace": "original-account",
        "sourceId": "note/נִקּוּד é"
      },
      "operationId": "original-batch/opaque-id",
      "payloadHash": "842418056def471e162390f5220bd78d15928be536f9349a93ac8373f521d9e7",
      "sourceHash": "a49a045eaf9c79ba9bfbdfab3554aa99479dd5dc567ac180e54248e0e4e31221",
      "title": "כותרת \u003c\u003e\u0026\u2028",
      "paragraph": "\u0001\nנִקּוּד é 😀",
      "previous": {
        "logicalId": "561f15af-0443-8240-a505-b4e286333fed",
        "objectId": "bafyreih3mvesq4jcy5ikw6m77sig6mszc77omxe2zqazymuszhpkpizcsq",
        "projectionId": "source_561f15af04432240e505b4e286333fedd8b2651dc96843cc17fe1d7e2edb51ff",
        "revision": "8671de94524767a5fa5b391c58349b7be11ae53dd8a21f934e87514b77d01241"
      }
    },
    "inputWire": "{\"source\":{\"providerId\":\"apple-notes\",\"workspaceId\":\"shared-workspace\",\"sourceNamespace\":\"original-account\",\"sourceId\":\"note/נִקּוּד é\"},\"operationId\":\"original-batch/opaque-id\",\"payloadHash\":\"842418056def471e162390f5220bd78d15928be536f9349a93ac8373f521d9e7\",\"sourceHash\":\"a49a045eaf9c79ba9bfbdfab3554aa99479dd5dc567ac180e54248e0e4e31221\",\"title\":\"כותרת \\u003c\\u003e\\u0026\\u2028\",\"paragraph\":\"\\u0001\\nנִקּוּד é 😀\",\"previous\":{\"logicalId\":\"561f15af-0443-8240-a505-b4e286333fed\",\"objectId\":\"bafyreih3mvesq4jcy5ikw6m77sig6mszc77omxe2zqazymuszhpkpizcsq\",\"projectionId\":\"source_561f15af04432240e505b4e286333fedd8b2651dc96843cc17fe1d7e2edb51ff\",\"revision\":\"8671de94524767a5fa5b391c58349b7be11ae53dd8a21f934e87514b77d01241\"}}",
    "name": "previous"
  },
  {
    "contentFingerprint": "fa938988377082bfae4098f410918e4fde7c5c86d79e8192bb8ebc5bb557607c",
    "fingerprint": "b94bdecf101a0df0a2220295afd7da402ed5db54f5bd31946d7d1f5d7a0a802c",
    "identity": {
      "contract": "pinkha-managed-source-document-v1",
      "scope": {
        "accountId": "synthetic-account",
        "networkId": "synthetic-network",
        "spaceId": "synthetic-space",
        "source": {
          "providerId": "apple-notes",
          "workspaceId": "shared-workspace",
          "sourceNamespace": "original-account",
          "sourceId": "note/נִקּוּד é"
        }
      },
      "digest": "226b2d3051922366c96fb27a356946aa38d7ca6a4aecdb90f8975e97cb85ca33",
      "logicalId": "226b2d30-5192-8366-896f-b27a356946aa",
      "projectionId": "source_226b2d3051922366c96fb27a356946aa38d7ca6a4aecdb90f8975e97cb85ca33"
    },
    "input": {
      "source": {
        "providerId": "apple-notes",
        "workspaceId": "shared-workspace",
        "sourceNamespace": "original-account",
        "sourceId": "note/נִקּוּד é"
      },
      "operationId": "original-batch/opaque-id",
      "payloadHash": "842418056def471e162390f5220bd78d15928be536f9349a93ac8373f521d9e7",
      "sourceHash": "a49a045eaf9c79ba9bfbdfab3554aa99479dd5dc567ac180e54248e0e4e31221",
      "title": "כותרת \u003c\u003e\u0026\u2028",
      "paragraph": "\u0001\nנִקּוּד é 😀"
    },
    "inputWire": "{\"source\":{\"providerId\":\"apple-notes\",\"workspaceId\":\"shared-workspace\",\"sourceNamespace\":\"original-account\",\"sourceId\":\"note/נִקּוּד é\"},\"operationId\":\"original-batch/opaque-id\",\"payloadHash\":\"842418056def471e162390f5220bd78d15928be536f9349a93ac8373f521d9e7\",\"sourceHash\":\"a49a045eaf9c79ba9bfbdfab3554aa99479dd5dc567ac180e54248e0e4e31221\",\"title\":\"כותרת \\u003c\\u003e\\u0026\\u2028\",\"paragraph\":\"\\u0001\\nנִקּוּד é 😀\"}",
    "name": "different-normalization"
  }
]
"""#.utf8)
