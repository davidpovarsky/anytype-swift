import Foundation
import XCTest
import UnifiedDocumentsSDK

/// Public consumer semantics only. These values carry provenance; equality
/// must not deduplicate distinct producer identities after a Codable roundtrip.
final class OpaqueProvenanceEqualityTests: XCTestCase {
    private let composed = "producer.\u{00e9}"
    private let decomposed = "producer.e\u{0301}"
    private let annotation = UUID(uuidString: "13f11a3b-c3b1-44cc-8811-000000000031")!

    private func payload(_ contract: String = "source-v1", schema: Int = 1,
                         bytes: Data = Data([0, 255, 128])) throws -> UnifiedOpaquePayload {
        try .init(contractIdentifier: contract, schemaVersion: schema, bytes: bytes)
    }

    private func anchor(namespace: String = "otzaria",
                        envelope: UnifiedOpaquePayload? = nil,
                        locator: UnifiedOpaquePayload? = nil,
                        reference: String? = nil) throws -> UnifiedTorahSourceAnchor {
        try .init(namespace: namespace, annotationUUID: annotation,
            annotationEnvelope: envelope ?? payload("annotation-v1"),
            sourceLocator: locator ?? payload("locator-v1"),
            provenCanonicalReference: reference)
    }

    func testConsumerDoesNotDeduplicateDifferentOpaqueProtocolIdentifiers() throws {
        XCTAssertEqual(composed, decomposed, "The fixture must exercise Swift canonical equivalence")
        let known = try payload(composed)
        let incoming = try payload(decomposed)
        XCTAssertFalse([known].contains(incoming),
            "A distinct original protocol identifier must remain a distinct payload")
        XCTAssertEqual(try payload(composed), known)
    }

    func testCodableRoundTripKeepsProtocolIdentityAndOriginalBytes() throws {
        let known = try payload(composed)
        let incoming = try payload(decomposed)
        let decoded = try JSONDecoder().decode(UnifiedOpaquePayload.self,
            from: JSONEncoder().encode(incoming))
        XCTAssertEqual(decoded, incoming)
        XCTAssertNotEqual(decoded, known)
        XCTAssertEqual(Data(decoded.contractIdentifier.utf8), Data(decomposed.utf8))
        XCTAssertEqual(decoded.bytes, Data([0, 255, 128]))
    }

    func testSchemaAndOpaqueBytesRemainPartOfPayloadEquality() throws {
        let original = try payload()
        XCTAssertNotEqual(original, try payload(schema: 2))
        XCTAssertNotEqual(original, try payload(bytes: Data([0, 255, 129])))
        XCTAssertNotEqual(try payload(bytes: Data("é".utf8)),
                          try payload(bytes: Data("e\u{0301}".utf8)))
    }

    func testConsumerDoesNotDeduplicateDifferentProducerNamespaces() throws {
        let known = try anchor(namespace: composed)
        let incoming = try anchor(namespace: decomposed)
        let decoded = try JSONDecoder().decode(UnifiedTorahSourceAnchor.self,
            from: JSONEncoder().encode(incoming))
        XCTAssertEqual(decoded, incoming)
        XCTAssertFalse([known].contains(decoded),
            "The same annotation UUID from distinct original namespaces is not one source anchor")
        XCTAssertEqual(Data(decoded.namespace.utf8), Data(decomposed.utf8))
    }

    func testAnchorKeepsEnvelopeAndLocatorContractIdentity() throws {
        let original = try anchor(envelope: payload(composed), locator: payload(composed))
        XCTAssertNotEqual(original, try anchor(envelope: payload(decomposed), locator: payload(composed)))
        XCTAssertNotEqual(original, try anchor(envelope: payload(composed), locator: payload(decomposed)))
    }

    func testReferenceTextRetainsExistingValueEquality() throws {
        let composedReference = try anchor(reference: "Référence")
        let decomposedReference = try anchor(reference: "Re\u{0301}fe\u{0301}rence")
        XCTAssertEqual(composedReference, decomposedReference)
        XCTAssertNotEqual(try anchor(), try anchor(reference: ""))
        XCTAssertNotEqual(composedReference, try anchor(reference: "Another reference"))
    }
}
