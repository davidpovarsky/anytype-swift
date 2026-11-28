import Foundation
import PinkhaAnyEngine
import PinkhaAnyIntegration

/// Three explicitly tagged native source renditions per already-admitted image
/// original. This plan does not synthesize an Image Type, decode EXIF, choose a
/// largest image, or turn retained head dimensions into native file metadata.
public struct AnyHeartNativeCapturedRenditionPlan: Sendable {
    public static let contract = "pinkha-heart-captured-rendition-items-v1"
    public enum Role: String, Sendable, CaseIterable {
        case large, small, exif
        public var sourcePath: String { "/0/" + rawValue + "/" }
        public var nativeTag: String { "pinkha-heart-v1-" + rawValue }
    }
    public struct Entry: Sendable {
        public let sourceKey: String
        public let originalSourceKey: String
        public let ownerSourceKey: String
        public let sourceOwnerID: String
        public let sourceHeadID: String
        public let sourcePayloadID: String
        public let role: Role
        public let payloadPath: String
        public let payloadSHA256: String
        public let metadataPath: String
        public let metadataSHA256: String
        public let size: Int64
        public let name: String
        public let mime: String
        public let capturedMetadata: AnyJSON
        public var item: AnyDestinationMigrationItem {
            .init(sourceKey: sourceKey, sourceObjectID: sourceOwnerID,
                operation: .rendition(
                    owner: .mapped(sourceKey: ownerSourceKey, slot: .objectID, encoding: .rawID),
                    originalSourceKey: originalSourceKey, variant: role.nativeTag,
                    name: name, mime: mime, size: size, contentSHA256: payloadSHA256))
        }
    }
    public let sourceAccountID: String
    public let sourceSpaceID: String
    public let captureManifestSHA256: String
    public let sourceWitnessSHA256: String
    public let originalFilePlanSHA256: String
    public let entries: [Entry]
    public let contentSHA256: String
    public var providesImageType: Bool { false }
    public var grantsNativeAuthority: Bool { false }

    public init(bundle: AnyHeartNativeSpaceBundle, catalog: AnyHeartNativeDefinitionCatalog,
                selection: AnyHeartNativeContentSelection,
                originalFiles: AnyHeartNativeCapturedFilePlan) throws {
        // Reuse the exact native head/self/detail/variant closure. In particular
        // unknown, shared, legacy or malformed image shapes remain refused.
        let expected = try AnyHeartNativeCapturedFilePlan(bundle: bundle, catalog: catalog, selection: selection)
        guard expected.contentSHA256 == originalFiles.contentSHA256 else {
            throw AnyHeartNativeCapturedFilePlanError.sourceBinding
        }
        var entries: [Entry] = [], keys = Set<Data>()
        for original in expected.entries {
            let rows = bundle.fileVariants.filter {
                $0.fileID.utf8.elementsEqual(original.sourcePayloadID.utf8)
            }
            if rows.count == 1 { continue } // The unchanged generic-file route.
            guard rows.count == 4,
                  let sourceOriginal = rows.first(where: { $0.isNativeOriginal }),
                  sourceOriginal.variantPath.utf8.elementsEqual("/0/original/".utf8),
                  sourceOriginal.payload.path.utf8.elementsEqual(original.payloadPath.utf8),
                  sourceOriginal.payload.sha256 == original.payloadSHA256,
                  Int64(sourceOriginal.payload.byteCount) == original.size else {
                throw AnyHeartNativeCapturedFilePlanError.invalidVariant(original.sourcePayloadID)
            }
            for role in Role.allCases {
                let matching = rows.filter { $0.variantPath.utf8.elementsEqual(role.sourcePath.utf8) }
                guard matching.count == 1, let variant = matching.first, !variant.isNativeOriginal else {
                    throw AnyHeartNativeCapturedFilePlanError.invalidVariant(original.sourcePayloadID)
                }
                let key = "heart-rendition:" + AnyContentDigest.sha256(AnyPreparedMigrationPlanBinding.material([
                    Self.contract, bundle.manifestSHA256, original.sourceKey,
                    original.sourceHeadID, original.sourcePayloadID, role.sourcePath, role.nativeTag
                ]))
                guard keys.insert(Data(key.utf8)).inserted else {
                    throw AnyHeartNativeCapturedFilePlanError.duplicateIdentity
                }
                entries.append(.init(sourceKey: key, originalSourceKey: original.sourceKey,
                    ownerSourceKey: original.ownerSourceKey, sourceOwnerID: original.sourceOwnerID,
                    sourceHeadID: original.sourceHeadID, sourcePayloadID: original.sourcePayloadID,
                    role: role, payloadPath: variant.payload.path, payloadSHA256: variant.payload.sha256,
                    metadataPath: variant.metadata.path, metadataSHA256: variant.metadata.sha256,
                    size: Int64(variant.payload.byteCount), name: variant.name, mime: variant.mimeType,
                    capturedMetadata: variant.raw))
            }
        }
        guard entries.count <= 4096 else { throw AnyHeartNativeCapturedFilePlanError.limit }
        // Equal payload/content/key values across distinct source paths are
        // valid. Identity is the original + path/tag association, not deduped bytes.
        let material: AnyJSON = .object([
            "contract": .string(Self.contract), "manifestSHA256": .string(bundle.manifestSHA256),
            "sourceWitnessSHA256": .string(bundle.sourceWitnessSHA256),
            "originalFilePlanSHA256": .string(expected.contentSHA256),
            "entries": .array(entries.map { e in .object([
                "sourceKey": .string(e.sourceKey), "originalSourceKey": .string(e.originalSourceKey),
                "ownerSourceKey": .string(e.ownerSourceKey), "sourceOwnerID": .string(e.sourceOwnerID),
                "sourceHeadID": .string(e.sourceHeadID), "sourcePayloadID": .string(e.sourcePayloadID),
                "sourcePath": .string(e.role.sourcePath), "nativeTag": .string(e.role.nativeTag),
                "payloadPath": .string(e.payloadPath), "payloadSHA256": .string(e.payloadSHA256),
                "metadataPath": .string(e.metadataPath), "metadataSHA256": .string(e.metadataSHA256),
                "size": .integer(e.size), "name": .string(e.name), "mime": .string(e.mime),
                "capturedMetadata": e.capturedMetadata
            ]) })
        ])
        let bytes = try AnyDestinationMigrationJournal.encoded(material)
        try AnyTorahSourceJSONGuard.validateRoundTrip(original: bytes, encoded: bytes)
        sourceAccountID = bundle.sourceAccountID; sourceSpaceID = bundle.sourceSpaceID
        captureManifestSHA256 = bundle.manifestSHA256; sourceWitnessSHA256 = bundle.sourceWitnessSHA256
        originalFilePlanSHA256 = expected.contentSHA256; self.entries = entries
        contentSHA256 = AnyContentDigest.sha256(bytes)
    }
}
