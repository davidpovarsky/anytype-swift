import Foundation
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaAnyIntegration
import UnifiedDocumentsSDK

public enum UnifiedManagedMigrationFailure: Error, Equatable, Sendable {
    case invalidPlan, consentRequired, wrongScope, unsupportedSource(String)
    case sourceChanged, targetChanged, incompleteReadback, unresolvedPreparation
    case alreadyPreparing
}

/// The logical UUID comes from the source owner's existing mapping/Annotation
/// Exchange identity. It is not a claim that an encrypted native root already
/// embeds the managed logical-identity marker.
public struct UnifiedMigrationSourceReference: Codable, Hashable, Sendable {
    public let scope: UnifiedDocumentScope
    public let logicalID: UUID
    public let nativeObjectID: String

    public init(scope: UnifiedDocumentScope, logicalID: UUID, nativeObjectID: String) throws {
        _ = try UnifiedDocumentReference(scope: scope, logicalID: logicalID, nativeObjectID: nativeObjectID)
        self.scope = scope; self.logicalID = logicalID; self.nativeObjectID = nativeObjectID
    }
    public init(from decoder: any Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        try self.init(scope: c.decode(UnifiedDocumentScope.self, forKey: .scope),
            logicalID: c.decode(UUID.self, forKey: .logicalID),
            nativeObjectID: c.decode(String.self, forKey: .nativeObjectID))
    }
}

/// Hosts must collect this choice for the exact source before preparation.
/// The server-readable backup contains source metadata as well as content.
public struct UnifiedManagedMigrationConsent: Codable, Equatable, Sendable {
    public let source: UnifiedMigrationSourceReference
    public let consentID: UUID
    public let serverReadableContentAcknowledged: Bool
    public let serverReadableBackupAcknowledged: Bool
    public let sourceRetentionAcknowledged: Bool

    public init(source: UnifiedMigrationSourceReference, consentID: UUID,
                serverReadableContentAcknowledged: Bool,
                serverReadableBackupAcknowledged: Bool,
                sourceRetentionAcknowledged: Bool) throws {
        guard consentID != MigrationCodec.zeroUUID,
              serverReadableContentAcknowledged, serverReadableBackupAcknowledged,
              sourceRetentionAcknowledged else { throw UnifiedManagedMigrationFailure.consentRequired }
        self.source = source; self.consentID = consentID
        self.serverReadableContentAcknowledged = true
        self.serverReadableBackupAcknowledged = true
        self.sourceRetentionAcknowledged = true
    }
    public init(from decoder: any Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        try self.init(source: c.decode(UnifiedMigrationSourceReference.self, forKey: .source),
            consentID: c.decode(UUID.self, forKey: .consentID),
            serverReadableContentAcknowledged: c.decode(Bool.self, forKey: .serverReadableContentAcknowledged),
            serverReadableBackupAcknowledged: c.decode(Bool.self, forKey: .serverReadableBackupAcknowledged),
            sourceRetentionAcknowledged: c.decode(Bool.self, forKey: .sourceRetentionAcknowledged))
    }
}

/// Immutable, durable in the original journal before the first managed write.
/// A decoded plan is revalidated against fresh original-owner reads.
public struct UnifiedManagedMigrationPlan: Codable, Sendable {
    public static let contract = "unified-managed-paragraph-migration/v1"
    public let contract: String
    public let migrationID: UUID
    public let source: UnifiedMigrationSourceReference
    public let networkID: String
    public let consent: UnifiedManagedMigrationConsent
    public let archive: Data
    public let archiveSHA256: String

    init(migrationID: UUID, consent: UnifiedManagedMigrationConsent, captured: MigrationSourceArchive) throws {
        contract = Self.contract; self.migrationID = migrationID
        source = captured.source; networkID = captured.networkID; self.consent = consent
        archive = try MigrationCodec.encode(captured)
        archiveSHA256 = AnyContentDigest.sha256(archive)
        _ = try validatedArchive()
    }

    func validatedArchive() throws -> MigrationSourceArchive {
        guard contract == Self.contract, migrationID != MigrationCodec.zeroUUID,
              consent.source == source, consent.consentID != MigrationCodec.zeroUUID,
              consent.serverReadableContentAcknowledged, consent.serverReadableBackupAcknowledged,
              consent.sourceRetentionAcknowledged, archive.count <= MigrationSourceArchive.maximumBytes,
              AnyContentDigest.sha256(archive) == archiveSHA256 else {
            throw UnifiedManagedMigrationFailure.invalidPlan
        }
        let value = try JSONDecoder().decode(MigrationSourceArchive.self, from: archive)
        guard value.source == source, MigrationCodec.exact(value.networkID, networkID),
              try MigrationCodec.encode(value) == archive else { throw UnifiedManagedMigrationFailure.invalidPlan }
        try value.validate()
        return value
    }

    public var permitsAuthoritySwitch: Bool { false }
    public var sourceIsRetained: Bool { true }
}

/// Local original-owner readback only. PRO03 must revalidate immediately before
/// its own ledger CAS. This value never selects an active document authority.
public struct UnifiedManagedMigrationPreparation: Codable, Sendable {
    public let contract: String
    public let migrationID: UUID
    public let source: UnifiedMigrationSourceReference
    public let target: UnifiedDocumentReference
    public let consentID: UUID
    public let sourceArchiveSHA256: String
    public let sourceNativeVersion: String
    public let sourceBlockID: String
    public let targetBlockID: String
    public let targetNativeVersion: String
    public let targetReadbackSHA256: String
    public let backup: AnyManagedAssetReference

    public var permitsAuthoritySwitch: Bool { false }
    public var provesPeerReplication: Bool { false }
    public var sourceWasDeleted: Bool { false }
}

public struct UnifiedManagedMigrationRollbackCandidate: Sendable {
    public let preparation: UnifiedManagedMigrationPreparation
    /// Both original source and staging target were read unchanged in this call.
    /// The caller still owns atomic ledger authority, current revision and CAS.
    public var requiresOriginalAuthorityLedgerCAS: Bool { true }
    public var sourceWasDeleted: Bool { false }
}

struct MigrationSourceArchive: Codable, Sendable {
    static let maximumBytes = 160 * 1024
    let contract: String
    let source: UnifiedMigrationSourceReference
    let networkID: String
    let nativeVersion: String
    let object: AnyJSON
    let blockQuery: AnyJSON
    let markdown: String
    let typeInfo: AnyJSON
    let typeDatasets: AnyJSON
    let history: AnyJSON
    let files: AnyJSON

    var title: String { object["any"]?["name"]?.string ?? "" }
    var firstBlock: AnyJSON { blockQuery["records"]?.array?.first ?? .null }
    var paragraph: String { firstBlock["text"]?.string ?? "" }
    var blockID: String { firstBlock["id"]?.string ?? "" }

    func validate() throws {
        guard contract == "original-native-page-source/v1",
              MigrationCodec.validComponent(networkID),
              !nativeVersion.isEmpty, nativeVersion.utf8.count <= 1024,
              object["id"]?.string == source.nativeObjectID,
              object["spaceId"]?.string == source.scope.spaceID,
              object["any"]?["type"]?.string == "page",
              let properties = object["any"]?.object,
              Set(properties.keys).isSubset(of: ["type", "name", "collections"]),
              properties["name"]?.string != nil,
              properties["collections"] == nil || properties["collections"] == .array([]),
              title.utf8.count <= 512, !title.utf8.contains(0),
              !title.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              let root = object.object,
              Set(root.keys).isSubset(of: MigrationCodec.objectFields),
              typeInfo["id"]?.string == "page", typeInfo["builtIn"]?.bool == true,
              let datasets = typeDatasets["datasets"]?.array, datasets.count == 1,
              datasets[0]["collection"]?.string == "editor_blocks",
              datasets[0]["module"]?.string == "editor",
              datasets[0]["shared"] == nil || datasets[0]["shared"]?.bool == false,
              // The original editor declares Dynamic:true for forward-compatible
              // block keys. Admission is closed over the actual object and block
              // records below; the schema flag is not evidence of custom content.
              datasets[0]["dynamic"] == nil || datasets[0]["dynamic"]?.bool != nil,
              datasets[0]["invalid"] == nil || datasets[0]["invalid"]?.bool == false else {
            throw UnifiedManagedMigrationFailure.unsupportedSource("Only the original builtin page with its canonical dataset and no custom object metadata is supported.")
        }
        let snapshot = try AnyEditorSnapshot(spaceID: source.scope.spaceID,
            objectID: source.nativeObjectID, title: title, response: blockQuery)
        guard snapshot.blocks.count == 1, let block = snapshot.blocks.first,
              snapshot.unreachableIDs.isEmpty, block.type == "paragraph", block.parentID.isEmpty,
              let fields = block.native.object,
              Set(fields.keys).isSubset(of: MigrationCodec.blockFields),
              block.native["text"]?.string != nil, !block.text.utf8.contains(0),
              block.text.utf8.count <= 65_536,
              block.native["style"] == nil || block.native["style"] == .object([:]),
              let nav = block.native["nav"]?.object, Set(nav.keys) == ["parentId", "pos"],
              !block.text.contains("any://"), !block.text.contains("<!-- any:"),
              !block.text.contains("![") else {
            throw UnifiedManagedMigrationFailure.unsupportedSource("Only one unstyled root paragraph without native links or embedded images is supported.")
        }
        // The current type alone cannot reveal a dormant dataset left by an
        // older type. Require the ORIGINAL complete, uncoalesced tree history
        // and reject every change outside the two supported datasets.
        guard let changes = history["changes"]?.array, !changes.isEmpty, changes.count <= 200,
              history["cursor"] == nil || history["cursor"]?.string == "",
              changes.allSatisfy({ change in
                  ["objects", "editor_blocks"].contains(change["dataset"]?.string ?? "") &&
                  change["groupSize"]?.integer == 1 &&
                  (change["truncated"] == nil || change["truncated"]?.bool == false) &&
                  !(change["version"]?.string ?? "").isEmpty
              }),
              files["files"] == .array([]) else {
            throw UnifiedManagedMigrationFailure.unsupportedSource("Complete bounded native history and no attached source files are required.")
        }
        guard try MigrationCodec.encode(self).count <= Self.maximumBytes else {
            throw UnifiedManagedMigrationFailure.unsupportedSource("The preservation capsule exceeds the bounded migration contract.")
        }
    }
}

struct MigrationAssetRequest: Codable, Sendable {
    let target: UnifiedDocumentReference
    let originalNativeVersion: String
    let operationID: UUID
    let name: String
    let mime: String
    let size: Int64
    let sha256: String
}

enum MigrationCodec {
    static let zeroUUID = UUID(uuid: (0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0))
    static let objectFields: Set<String> = [
        "id", "spaceId", "author", "createdAt", "modifiedAt", "modifiedBy", "any",
        "_ver", "_applySeq", "_addSeq", "_traces", "_objectId"
    ]
    static let blockFields: Set<String> = [
        "id", "type", "text", "nav", "style", "author", "createdAt", "modifiedAt",
        "modifiedBy", "_ver", "_applySeq", "_addSeq", "_traces", "_objectId"
    ]
    static func encode<T: Encodable>(_ value: T) throws -> Data {
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
        return try encoder.encode(value)
    }
    static func validComponent(_ value: String) -> Bool {
        !value.isEmpty && value != "." && value != ".." && value.utf8.count <= 1024 &&
        value.utf8.allSatisfy { (0x21...0x7e).contains($0) } &&
        !value.contains(where: { "/\\\\?#%".contains($0) })
    }
    static func exact(_ lhs: String, _ rhs: String) -> Bool { lhs.utf8.elementsEqual(rhs.utf8) }
}
