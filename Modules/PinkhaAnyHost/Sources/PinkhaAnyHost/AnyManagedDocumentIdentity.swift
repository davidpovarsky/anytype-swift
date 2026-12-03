import Foundation
import PinkhaAnyEngine

/// The two native document classes remain explicitly tagged. Neither a derived
/// source root nor an unsigned metadata field is treated as a creation-v2 proof.
public struct AnyManagedDocumentIdentity: Sendable {
    public enum Kind: Sendable { case creationV2, sourceV1 }
    public let kind: Kind
    public let logicalID: UUID
    public let objectID: String
    public let creationFingerprint: String?
    public let source: AnyManagedSourceOutcome?

    public static func decode(_ value: AnyJSON, expectedObjectID: String,
                              accountID: String, networkID: String, spaceID: String,
                              workspaceID: String) throws -> Self {
        guard AnyManagedDocumentTransport.validComponent(expectedObjectID) else {
            throw AnyEngineError.malformedResponse("managed document object ID")
        }
        if value["contract"]?.string == "pinkha-managed-document-creation-v2" {
            let f = try NativeSourceContract.fields(value, required: ["contract", "objectId", "logicalId", "fingerprint"])
            let id = try NativeSourceContract.uuid(NativeSourceContract.string(f, "logicalId"))
            let object = try NativeSourceContract.string(f, "objectId")
            let fingerprint = try NativeSourceContract.string(f, "fingerprint")
            guard NativeSourceContract.exact(object, expectedObjectID), NativeSourceContract.isDigest(fingerprint) else {
                throw AnyEngineError.malformedResponse("original creation-v2 identity")
            }
            return .init(kind: .creationV2, logicalID: id, objectID: object, creationFingerprint: fingerprint, source: nil)
        }
        let inspected = try AnyManagedSourceOutcome.decode(value, accountID: accountID, networkID: networkID,
            spaceID: spaceID, workspaceID: workspaceID, expectedState: .inspected)
        guard NativeSourceContract.exact(inspected.reference.objectID, expectedObjectID) else {
            throw AnyEngineError.malformedResponse("inspected source root differs")
        }
        return .init(kind: .sourceV1, logicalID: inspected.identity.logicalID, objectID: expectedObjectID,
                     creationFingerprint: nil, source: inspected)
    }
}
