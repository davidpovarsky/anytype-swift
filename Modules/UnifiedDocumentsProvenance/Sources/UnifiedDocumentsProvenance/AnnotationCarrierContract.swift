import Foundation
import PinkhaAnyEngine
import UnifiedDocumentsSDK

public enum UnifiedDocumentsProvenanceContract {
    public static let version = "0.1.0"
    public static let carrier = "unified-annotation-envelope-asset/v1"
}

public enum UnifiedAnnotationCarrierFailure: Error, Sendable {
    case invalidIntent, wrongScope, staleDocument, unsupportedRuntime
    case consentRequired, invalidParserWitness, incompleteReadback
    case unresolvedAttachment(UUID)
    /// A verified immutable asset exists, but the original authority no longer
    /// admitted adoption. Keep this handle; do not activate or delete it silently.
    case sourceAuthorityRejected(UnifiedImmutableAnnotationCarrier)
}

public enum UnifiedAnnotationCarrierAuthorityState: String, Codable, Sendable {
    case unselectedImmutableCarrier
}

/// Frozen original input. Decoding this value creates no source witness,
/// consent, native write authority, ledger reservation or current-source choice.
public struct UnifiedAnnotationCarrierIntent: Codable, Sendable, Equatable {
    public let contract: String
    public let document: UnifiedDocumentReference
    public let originalNativeVersion: String
    public let operationID: UUID
    public let namespace: String
    public let annotationUUID: UUID
    public let originalEnvelope: UnifiedOpaquePayload
    public let serverReadableConsent: Bool

    init(document: UnifiedDocumentReference, originalNativeVersion: String, operationID: UUID,
         namespace: String, annotationUUID: UUID, originalEnvelope: UnifiedOpaquePayload,
         serverReadableConsent: Bool) throws {
        self.contract = UnifiedDocumentsProvenanceContract.carrier
        self.document = document; self.originalNativeVersion = originalNativeVersion
        self.operationID = operationID; self.namespace = namespace; self.annotationUUID = annotationUUID
        self.originalEnvelope = originalEnvelope; self.serverReadableConsent = serverReadableConsent
        try validate()
    }

    public var envelopeSHA256: String { AnyContentDigest.sha256(originalEnvelope.bytes) }
    public func canonicalIntentBytes() throws -> Data { try CarrierCodec.encode(self) }
    public func intentSHA256() throws -> String { AnyContentDigest.sha256(try canonicalIntentBytes()) }

    public var assetName: String {
        "annotation-" + annotationUUID.uuidString.lowercased() + "-" + operationID.uuidString.lowercased() + ".json"
    }
    public var assetMIME: String { "application/json" }

    func validate() throws {
        guard serverReadableConsent else { throw UnifiedAnnotationCarrierFailure.consentRequired }
        guard contract == UnifiedDocumentsProvenanceContract.carrier,
              operationID != CarrierCodec.zeroUUID, annotationUUID != CarrierCodec.zeroUUID,
              CarrierCodec.validNamespace(namespace),
              !originalNativeVersion.isEmpty, originalNativeVersion.utf8.count <= 1024,
              !originalNativeVersion.utf8.contains(0), !originalEnvelope.bytes.isEmpty,
              originalEnvelope.bytes.count <= AnyManagedAssetSource.maximumBytes else {
            throw UnifiedAnnotationCarrierFailure.invalidIntent
        }
    }

    private enum CodingKeys: String, CodingKey {
        case contract, document, originalNativeVersion, operationID, namespace, annotationUUID
        case originalEnvelope, serverReadableConsent
    }

    public init(from decoder: any Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        guard try c.decode(String.self, forKey: .contract) == UnifiedDocumentsProvenanceContract.carrier else {
            throw UnifiedAnnotationCarrierFailure.invalidIntent
        }
        try self.init(document: c.decode(UnifiedDocumentReference.self, forKey: .document),
            originalNativeVersion: c.decode(String.self, forKey: .originalNativeVersion),
            operationID: c.decode(UUID.self, forKey: .operationID),
            namespace: c.decode(String.self, forKey: .namespace),
            annotationUUID: c.decode(UUID.self, forKey: .annotationUUID),
            originalEnvelope: c.decode(UnifiedOpaquePayload.self, forKey: .originalEnvelope),
            serverReadableConsent: c.decode(Bool.self, forKey: .serverReadableConsent))
    }
}

/// Trusted ORIGINAL host parser/ledger callback result. It is deliberately not
/// Codable. Construction alone is not provenance or a navigation authorization.
/// Return it only after the original codec and current local source checks.
public struct UnifiedAnnotationParserWitness: Sendable, Equatable {
    public let namespace: String
    public let annotationUUID: UUID
    public let envelopeSchemaVersion: Int
    public let envelopeSHA256: String
    public let intentSHA256: String

    public init(namespace: String, annotationUUID: UUID, envelopeSchemaVersion: Int,
                envelopeSHA256: String, intentSHA256: String) throws {
        guard CarrierCodec.validNamespace(namespace), annotationUUID != CarrierCodec.zeroUUID,
              envelopeSchemaVersion > 0, CarrierCodec.isDigest(envelopeSHA256),
              CarrierCodec.isDigest(intentSHA256) else {
            throw UnifiedAnnotationCarrierFailure.invalidParserWitness
        }
        self.namespace = namespace; self.annotationUUID = annotationUUID
        self.envelopeSchemaVersion = envelopeSchemaVersion
        self.envelopeSHA256 = envelopeSHA256; self.intentSHA256 = intentSHA256
    }
}

/// Implement with the ORIGINAL Annotation Exchange parser/witness/ledger/outbox.
/// No default implementation exists. Retain the complete intent before returning
/// from admission; the borrowed native asset journal stores only fingerprints.
public protocol UnifiedAnnotationCarrierAuthority: Sendable {
    func admitAndRetainOriginalIntent(_ intent: UnifiedAnnotationCarrierIntent)
        async throws -> UnifiedAnnotationParserWitness
    func recheckOriginalSourceAndConsent(_ intent: UnifiedAnnotationCarrierIntent)
        async throws -> UnifiedAnnotationParserWitness
}

/// Exact native immutable storage and readback, never a selected source head,
/// peer-convergence receipt, semantic claim or replacement editor body.
public struct UnifiedImmutableAnnotationCarrier: Codable, Sendable, Equatable {
    public let intent: UnifiedAnnotationCarrierIntent
    public let asset: AnyManagedAssetReference
    public let readbackSHA256: String
    public var authorityState: UnifiedAnnotationCarrierAuthorityState { .unselectedImmutableCarrier }

    init(intent: UnifiedAnnotationCarrierIntent, asset: AnyManagedAssetReference, readbackSHA256: String) {
        self.intent = intent; self.asset = asset; self.readbackSHA256 = readbackSHA256
    }

    func validate() throws {
        try intent.validate()
        guard asset.objectID == intent.document.nativeObjectID,
              asset.name == intent.assetName, asset.mime == intent.assetMIME,
              asset.size == Int64(intent.originalEnvelope.bytes.count),
              asset.sha256 == intent.envelopeSHA256, readbackSHA256 == intent.envelopeSHA256 else {
            throw UnifiedAnnotationCarrierFailure.incompleteReadback
        }
    }
}

public struct UnifiedAnnotationCarrierCapabilities: Sendable, Equatable {
    public let contractVersion: String
    public let maximumEnvelopeBytes: Int
    public let canStoreImmutableCarrier: Bool
    public var canSelectCurrentSource: Bool { false }
    public var canNavigateSource: Bool { false }
    public var canInferCanonicalReference: Bool { false }
}

enum CarrierCodec {
    static let zeroUUID = UUID(uuid: (0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0))
    static func encode<T: Encodable>(_ value: T) throws -> Data {
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
        return try encoder.encode(value)
    }
    static func validNamespace(_ value: String) -> Bool {
        !value.isEmpty && value.utf8.count <= 512 && value.utf8.allSatisfy {
            (48...57).contains($0) || (65...90).contains($0) || (97...122).contains($0) ||
                [45, 46, 58, 95].contains($0)
        }
    }
    static func isDigest(_ value: String) -> Bool {
        value.utf8.count == 64 && value.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) }
    }
}
