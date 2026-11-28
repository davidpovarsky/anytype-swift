import Foundation
import PinkhaAnyEngine
import PinkhaAnyIntegration

/// Immutable original-file provenance, reconstructed from the earlier exact
/// typed receipt in the SAME plan. This value is not a lease or an authority
/// token and cannot be created from a loose native file ID.
public struct AnyPreparedRenditionOriginal: Equatable, Sendable {
    public let binding: AnyPreparedMigrationPlanBinding
    public let kind: String
    public let intentID: String
    public let fingerprint: String
    public let fileID: String
    public let sourceKey: String
    public let specSHA256: String
    public let ownerObjectID: String
    public let objectID: String

    public init(_ receipt: AnyPreparedInlineFileReceipt) throws {
        guard receipt.isCompleteAndCurrent else { throw AnyPreparedMigrationError.incompleteCommit }
        binding = receipt.intent.binding; kind = "inlineFile"
        intentID = receipt.intent.intentID; fingerprint = receipt.fingerprint
        fileID = receipt.fileID; sourceKey = receipt.intent.sourceKey
        specSHA256 = receipt.intent.specSHA256; ownerObjectID = receipt.intent.ownerObjectID
        objectID = receipt.objectID
    }

    public init(_ receipt: AnyPreparedFileReceipt) throws {
        guard receipt.isCompleteAndCurrent, receipt.localFileComplete else {
            throw AnyPreparedMigrationError.incompleteCommit
        }
        binding = receipt.intent.binding; kind = "file"
        intentID = receipt.intent.intentID; fingerprint = receipt.fingerprint
        fileID = receipt.fileID; sourceKey = receipt.intent.sourceKey
        specSHA256 = receipt.intent.specSHA256; ownerObjectID = receipt.intent.ownerObjectID
        objectID = receipt.objectID
    }

    var wire: AnyJSON { .object([
        "kind": .string(kind), "intentId": .string(intentID),
        "fingerprint": .string(fingerprint), "fileId": .string(fileID),
        "sourceKey": .string(sourceKey), "specSHA256": .string(specSHA256)
    ]) }

    static func sameBinding(_ lhs: AnyPreparedMigrationPlanBinding,
                            _ rhs: AnyPreparedMigrationPlanBinding) -> Bool {
        zip([lhs.workspace.accountID, lhs.workspace.spaceID, lhs.storeID, lhs.planID, lhs.planSHA256],
            [rhs.workspace.accountID, rhs.workspace.spaceID, rhs.storeID, rhs.planID, rhs.planSHA256])
            .allSatisfy { $0.0.utf8.elementsEqual($0.1.utf8) }
    }

    public static func == (lhs: Self, rhs: Self) -> Bool {
        AnyPreparedRenditionOriginal.sameBinding(lhs.binding, rhs.binding) &&
        zip([lhs.kind, lhs.intentID, lhs.fingerprint, lhs.fileID, lhs.sourceKey,
             lhs.specSHA256, lhs.ownerObjectID, lhs.objectID],
            [rhs.kind, rhs.intentID, rhs.fingerprint, rhs.fileID, rhs.sourceKey,
             rhs.specSHA256, rhs.ownerObjectID, rhs.objectID])
            .allSatisfy { $0.0.utf8.elementsEqual($0.1.utf8) }
    }
}

/// A separately tagged captured rendition. EXIF is opaque bytes: neither MIME
/// nor this intent infers an image Type, dimensions, or rendering behavior.
public struct AnyPreparedRenditionIntent: Equatable, Sendable {
    public static let kind = "fileRenditionV1"
    public static let maximumBytes: Int64 = 512 << 20
    public let binding: AnyPreparedMigrationPlanBinding
    public let sourceKey: String
    public let intentID: String
    public let original: AnyPreparedRenditionOriginal
    public let ownerObjectID: String
    public let variant: String
    public let name: String
    public let mime: String
    public let size: Int64
    public let contentSHA256: String
    public let specBytes: Data
    public let specSHA256: String

    public init(binding: AnyPreparedMigrationPlanBinding, sourceKey: String,
                original: AnyPreparedRenditionOriginal, ownerObjectID: String,
                variant: String, name: String, mime: String, size: Int64,
                contentSHA256: String) throws {
        guard AnyPreparedRenditionOriginal.sameBinding(binding, original.binding),
              sourceKey.utf8.elementsEqual(original.sourceKey.utf8) == false,
              ownerObjectID.utf8.elementsEqual(original.ownerObjectID.utf8),
              AnyPreparedMigrationPlanBinding.validOpaque(sourceKey, maximum: 4096),
              AnyPreparedMigrationPlanBinding.validOpaque(ownerObjectID, maximum: 256),
              Self.validVariant(variant), name.utf8.count <= 1024,
              mime.utf8.count <= 255, !name.contains("\0"), !mime.contains("\0"),
              (0...Self.maximumBytes).contains(size),
              AnyNativeCreationIdentity.isHex(contentSHA256, count: 64) else {
            throw AnyPreparedMigrationError.invalidBinding
        }
        let value: AnyJSON = .object([
            "ownerObjectId": .string(ownerObjectID), "original": original.wire,
            "variant": .string(variant), "name": .string(name), "mime": .string(mime),
            "size": .integer(size), "contentSHA256": .string(contentSHA256)
        ])
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        let bytes = try encoder.encode(value)
        guard bytes.count <= 8 << 10 else { throw AnyEngineError.readLimit }
        self.binding = binding; self.sourceKey = sourceKey; self.original = original
        self.ownerObjectID = ownerObjectID; self.variant = variant
        self.name = name; self.mime = mime; self.size = size
        self.contentSHA256 = contentSHA256; specBytes = bytes
        specSHA256 = AnyContentDigest.sha256(bytes)
        intentID = AnyContentDigest.sha256(AnyPreparedMigrationPlanBinding.material([
            "pinkha-native-prepared-migration-intent/v1", binding.workspace.accountID,
            binding.workspace.spaceID, binding.storeID, binding.planID, sourceKey, Self.kind
        ]))
        guard try encoder.encode(prepareBody).base64EncodedString().utf8.count <= 16 << 10 else {
            throw AnyEngineError.readLimit
        }
    }

    static func validVariant(_ value: String) -> Bool {
        !value.isEmpty && value.utf8.count <= 128 &&
        !value.utf8.elementsEqual("original".utf8) &&
        value.utf8.allSatisfy { $0 >= 32 && $0 != 127 }
    }

    var prepareBody: AnyJSON { .object([
        "contract": .string(AnyNativePreparedRenditionMigration.contract),
        "storeId": .string(binding.storeID), "planId": .string(binding.planID),
        "planSHA256": .string(binding.planSHA256), "sourceKey": .string(sourceKey),
        "specSHA256": .string(specSHA256), "specBase64": .string(specBytes.base64EncodedString())
    ]) }

    public static func == (lhs: Self, rhs: Self) -> Bool {
        AnyPreparedRenditionOriginal.sameBinding(lhs.binding, rhs.binding) &&
        lhs.sourceKey.utf8.elementsEqual(rhs.sourceKey.utf8) &&
        lhs.intentID == rhs.intentID && lhs.original == rhs.original &&
        lhs.specBytes == rhs.specBytes && lhs.specSHA256 == rhs.specSHA256
    }
}

public struct AnyPreparedRenditionCapabilities: Equatable, Sendable {
    public let workspace: AnyTorahWorkspace
    public let storeID: String
    public var networkVerified: Bool { false }
    public var providesImageType: Bool { false }

    init(_ value: AnyJSON, workspace: AnyTorahWorkspace) throws {
        guard value["contract"]?.string == AnyNativePreparedRenditionMigration.contract,
              value["renditionContract"]?.string == AnyNativePreparedRenditionMigration.renditionContract,
              value["accountId"]?.string?.utf8.elementsEqual(workspace.accountID.utf8) == true,
              value["spaceId"]?.string?.utf8.elementsEqual(workspace.spaceID.utf8) == true,
              let storeID = value["storeId"]?.string,
              AnyPreparedMigrationPlanBinding.validOpaque(storeID, maximum: 256),
              value["preparedRendition"]?.integer == 1,
              value["maximumBytes"]?.integer == AnyPreparedRenditionIntent.maximumBytes,
              value["maximumInlineBytes"]?.integer == 4095,
              value["samePlanOriginalOnly"]?.bool == true,
              value["observedUniqueTag"]?.bool == true,
              value["networkVerified"]?.bool == false,
              value["imageType"]?.integer == 0 else {
            throw AnyPreparedMigrationError.unsupportedContract
        }
        self.workspace = workspace; self.storeID = storeID
    }
}

public struct AnyPreparedRenditionReceipt: Equatable, Sendable {
    public enum Stage: String, Sendable {
        case prepared = "rendition-prepared"
        case rowCommitted = "rendition-row-committed"
        case complete
        var order: Int { switch self { case .prepared: 0; case .rowCommitted: 1; case .complete: 2 } }
    }
    public enum Outcome: String, Sendable {
        case prepared, committed, obsolete
        case committedDeleted = "committed_deleted"
        case committedModified = "committed_modified"
    }
    public let intent: AnyPreparedRenditionIntent
    public let fingerprint: String
    public let stage: Stage
    public let outcome: Outcome
    public let objectID: String
    public let changeID: String
    public let fileID: String
    public let recordIDs: [String]
    public let rootCID: String?
    public let localFileComplete: Bool
    public var inline: Bool { intent.size < 4096 }
    public var networkVerified: Bool { false }
    public var isCompleteAndCurrent: Bool { stage == .complete && outcome == .committed && localFileComplete }

    init(_ value: AnyJSON, intent: AnyPreparedRenditionIntent) throws {
        func exact(_ key: String, _ expected: String) -> Bool {
            value[key]?.string?.utf8.elementsEqual(expected.utf8) == true
        }
        let b = intent.binding
        guard exact("contract", AnyNativePreparedRenditionMigration.contract),
              exact("renditionContract", AnyNativePreparedRenditionMigration.renditionContract),
              exact("intentId", intent.intentID), exact("storeId", b.storeID),
              exact("accountId", b.workspace.accountID), exact("spaceId", b.workspace.spaceID),
              exact("planId", b.planID), exact("planSHA256", b.planSHA256),
              exact("sourceKey", intent.sourceKey), exact("kind", AnyPreparedRenditionIntent.kind),
              exact("specSHA256", intent.specSHA256), exact("ownerObjectId", intent.ownerObjectID),
              exact("originalIntentId", intent.original.intentID), exact("originalFileId", intent.original.fileID),
              exact("variant", intent.variant), exact("contentSHA256", intent.contentSHA256),
              value["size"]?.integer == intent.size, value["inline"]?.bool == (intent.size < 4096),
              value["networkVerified"]?.bool == false,
              let fingerprint = value["fingerprint"]?.string,
              AnyNativeCreationIdentity.isHex(fingerprint, count: 64),
              let s = value["stage"]?.string, let stage = Stage(rawValue: s),
              let o = value["outcome"]?.string, let outcome = Outcome(rawValue: o),
              let objectID = value["objectId"]?.string, AnyEditorBlock.validID(objectID),
              objectID.utf8.elementsEqual(intent.original.objectID.utf8),
              let changeID = value["changeId"]?.string, AnyEditorBlock.validID(changeID),
              let fileID = value["fileId"]?.string, AnyEditorBlock.validID(fileID),
              !fileID.utf8.elementsEqual(intent.original.fileID.utf8),
              value["recordIds"]?.array == [.string(fileID)],
              let localFileComplete = value["localFileComplete"]?.bool,
              localFileComplete == (stage == .complete && outcome == .committed) else {
            throw AnyPreparedMigrationError.mismatchedReceipt
        }
        let rootCID: String?
        if intent.size < 4096 {
            guard value["rootCid"] == nil, stage != .rowCommitted else {
                throw AnyPreparedMigrationError.mismatchedReceipt
            }
            rootCID = nil
        } else {
            guard let root = value["rootCid"]?.string, AnyEditorBlock.validID(root) else {
                throw AnyPreparedMigrationError.mismatchedReceipt
            }
            rootCID = root
        }
        switch outcome {
        case .prepared:
            guard stage == .prepared else { throw AnyPreparedMigrationError.mismatchedReceipt }
        case .committed, .committedDeleted, .committedModified:
            guard stage == .rowCommitted || stage == .complete else {
                throw AnyPreparedMigrationError.mismatchedReceipt
            }
        case .obsolete: break
        }
        self.intent = intent; self.fingerprint = fingerprint
        self.stage = stage; self.outcome = outcome; self.objectID = objectID
        self.changeID = changeID; self.fileID = fileID; recordIDs = [fileID]
        self.rootCID = rootCID; self.localFileComplete = localFileComplete
    }

    func hasSameIdentity(as other: Self) -> Bool {
        intent == other.intent && fingerprint == other.fingerprint &&
        objectID.utf8.elementsEqual(other.objectID.utf8) &&
        changeID.utf8.elementsEqual(other.changeID.utf8) &&
        fileID.utf8.elementsEqual(other.fileID.utf8) && rootCID == other.rootCID
    }
}

/// The four routes require one captured native account/run. An old server,
/// missing capability, changed store or ambiguous tag refuses without falling
/// back to ordinary Attach or an unbound prepared-file route.
public actor AnyNativePreparedRenditionMigration {
    public static let contract = AnyNativePreparedMigration.contract
    public static let renditionContract = "pinkha-native-prepared-rendition-v1"
    public nonisolated let capabilities: AnyPreparedRenditionCapabilities
    public nonisolated var workspace: AnyTorahWorkspace { capabilities.workspace }
    private typealias Request = @Sendable (
        String, [String], AnyJSON?, @escaping @Sendable () async throws -> Void
    ) async throws -> AnyJSON
    private typealias FileRequest = @Sendable (
        [String], AnyJSON, URL, Int64, String, @escaping @Sendable () async throws -> Void
    ) async throws -> AnyJSON
    private let request: Request
    private let fileRequest: FileRequest

    public static func open(client: AnyHTTPClient, workspace: AnyTorahWorkspace,
                            nativeBinding: AnyNativeAccountRunBinding,
                            authorize: @escaping @Sendable () async throws -> Void) async throws -> Self {
        guard client.expectedAccountID.utf8.elementsEqual(workspace.accountID.utf8),
              nativeBinding.accountID.utf8.elementsEqual(workspace.accountID.utf8) else {
            throw AnyHostError.wrongWorkspace
        }
        let request: Request = { method, path, body, authorize in
            try await client.requestMigrationRenditionJSON(method: method, path: path, body: body,
                binding: nativeBinding, authorize: authorize)
        }
        let value = try await request("GET", prefix(workspace) + ["rendition", "capabilities"], nil, authorize)
        return Self(capabilities: try .init(value, workspace: workspace), request: request,
            fileRequest: { path, metadata, file, size, digest, authorize in
                try await client.prepareMigrationRenditionJSON(path: path, metadata: metadata,
                    fileURL: file, size: size, contentSHA256: digest,
                    binding: nativeBinding, authorize: authorize)
            })
    }

    /// Transport-only injection; it confers no native capability or receipt.
    init(capabilities: AnyPreparedRenditionCapabilities,
         request: @escaping @Sendable (String, [String], AnyJSON?,
             @escaping @Sendable () async throws -> Void) async throws -> AnyJSON,
         fileRequest: @escaping @Sendable ([String], AnyJSON, URL, Int64, String,
             @escaping @Sendable () async throws -> Void) async throws -> AnyJSON) {
        self.capabilities = capabilities; self.request = request; self.fileRequest = fileRequest
    }

    private static func prefix(_ workspace: AnyTorahWorkspace) -> [String] {
        ["v1", "spaces", workspace.spaceID, "pinkha", "migration"]
    }
    private func path(_ intent: AnyPreparedRenditionIntent) -> [String] {
        Self.prefix(workspace) + ["intents", intent.intentID, "rendition"]
    }
    private func check(_ intent: AnyPreparedRenditionIntent,
                       authorize: @escaping @Sendable () async throws -> Void) async throws {
        guard workspace.accountID.utf8.elementsEqual(intent.binding.workspace.accountID.utf8),
              workspace.spaceID.utf8.elementsEqual(intent.binding.workspace.spaceID.utf8) else {
            throw AnyHostError.wrongWorkspace
        }
        guard capabilities.storeID.utf8.elementsEqual(intent.binding.storeID.utf8) else {
            throw AnyPreparedMigrationError.changedStore
        }
        try Task.checkCancellation(); try await authorize()
        let current = try AnyPreparedRenditionCapabilities(
            await request("GET", Self.prefix(workspace) + ["rendition", "capabilities"], nil, authorize),
            workspace: workspace)
        guard current.storeID.utf8.elementsEqual(capabilities.storeID.utf8) else {
            throw AnyPreparedMigrationError.changedStore
        }
    }

    public func status(_ intent: AnyPreparedRenditionIntent,
                       authorize: @escaping @Sendable () async throws -> Void) async throws -> AnyPreparedRenditionReceipt {
        try await check(intent, authorize: authorize)
        return try .init(await request("GET", path(intent), nil, authorize), intent: intent)
    }

    public func prepare(_ intent: AnyPreparedRenditionIntent, fileURL: URL,
                        authorize: @escaping @Sendable () async throws -> Void) async throws -> AnyPreparedRenditionReceipt {
        try await check(intent, authorize: authorize)
        do { return try .init(await request("GET", path(intent), nil, authorize), intent: intent) }
        catch AnyEngineError.http(status: 404, code: "pinkha.migration_not_found") {
            // Only exact native absence permits one new body dispatch.
        }
        let value = try await fileRequest(path(intent) + ["prepare"], intent.prepareBody,
            fileURL, intent.size, intent.contentSHA256, authorize)
        // No awaited check separates a known ACK from the caller's journal.
        return try .init(value, intent: intent)
    }

    public func commit(_ prepared: AnyPreparedRenditionReceipt,
                       authorize: @escaping @Sendable () async throws -> Void) async throws -> AnyPreparedRenditionReceipt {
        let intent = prepared.intent
        var current = try await status(intent, authorize: authorize)
        guard current.hasSameIdentity(as: prepared), current.stage.order >= prepared.stage.order else {
            throw AnyPreparedMigrationError.changedIntent
        }
        let body: AnyJSON = .object([
            "contract": .string(Self.contract), "storeId": .string(intent.binding.storeID),
            "planId": .string(intent.binding.planID), "planSHA256": .string(intent.binding.planSHA256),
            "fingerprint": .string(prepared.fingerprint)
        ])
        for _ in 0..<2 {
            if current.isCompleteAndCurrent { return current }
            guard current.outcome == .prepared || current.outcome == .committed else {
                throw AnyPreparedMigrationError.terminalOutcome(current.outcome.rawValue)
            }
            try await check(intent, authorize: authorize)
            let next = try AnyPreparedRenditionReceipt(
                await request("POST", path(intent) + ["commit"], body, authorize), intent: intent)
            guard next.hasSameIdentity(as: current) else { throw AnyPreparedMigrationError.changedIntent }
            guard next.outcome == .prepared || next.outcome == .committed else {
                throw AnyPreparedMigrationError.terminalOutcome(next.outcome.rawValue)
            }
            guard next.stage.order > current.stage.order else { throw AnyPreparedMigrationError.incompleteCommit }
            current = next
        }
        guard current.isCompleteAndCurrent else { throw AnyPreparedMigrationError.incompleteCommit }
        return current
    }
}
