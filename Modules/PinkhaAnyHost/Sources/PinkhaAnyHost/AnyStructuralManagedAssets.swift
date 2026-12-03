import Foundation
import PinkhaAnyEngine
import PinkhaAnyIntegration

/// Separate closed admissions over the original Store and protected journal.
public enum AnyStructuralManagedAssetContract {
    public static let append = "pinkha-structural-managed-asset-append-v1"
    public static let reference = "pinkha-structural-managed-asset-reference-v1"
    public static let read = "pinkha-structural-managed-asset-reference-read-v1"
    public static let assetRecord = "pinkha-structural-managed-asset-record-v1"
    public static let appendRecord = "pinkha-structural-managed-asset-append-record-v1"
    public static let preflight = "pinkha-structural-managed-asset-preflight-v1"
    static let appendJournal = "pinkha-structural-managed-asset-append-journal-v1"
    static let referenceJournal = "pinkha-structural-managed-asset-reference-journal-v1"
    static let appendProposalRole = "structural-asset-append"
    static let referenceProposalRole = "structural-asset-reference"
    static let prefix = "complete-rich/assets/"
    static let appendRoles: Set<String> = [prefix + "prepare", prefix + "commit", prefix + "status"]
    static let referenceRoles: Set<String> = [prefix + "reference/prepare", prefix + "reference/commit", prefix + "reference/status"]

    static func keys(_ value: AnyJSON, _ names: [String]) throws {
        guard let fields = value.object, Set(fields.keys) == Set(names) else {
            throw AnyStructuralEditorError.invalidContract("closed structural asset fields")
        }
    }
    static func jsonBytes(_ value: AnyJSON, maximum: Int) throws -> Data {
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
        let bytes = try encoder.encode(value)
        guard bytes.count <= maximum else { throw AnyStructuralEditorError.journalFull }
        return bytes
    }
    static func sameField(_ key: String, _ left: AnyJSON, _ right: AnyJSON) throws -> Bool {
        guard let a = left[key], let b = right[key] else { return false }
        return try AnyStructuralContract.same(a, b)
    }
    static func boolean(_ value: AnyJSON, _ key: String) throws -> Bool {
        guard let result = value[key]?.bool else { throw AnyStructuralEditorError.invalidContract("structural asset Boolean") }
        return result
    }
    static func integer(_ value: AnyJSON, _ key: String, maximum: Int64) throws -> Int64 {
        guard let result = value[key]?.integer, result >= 0, result <= maximum else {
            throw AnyStructuralEditorError.invalidContract("structural asset integer")
        }
        return result
    }
    static func parents(_ value: AnyJSON?) throws -> [String] {
        let values = try AnyStructuralContract.strings(value, maximum: 32, allowEmpty: false)
        guard !values.isEmpty, Set(values.map(AnyStructuralContract.key)).count == values.count,
              zip(values, values.dropFirst()).allSatisfy({ $0.0.utf8.lexicographicallyPrecedes($0.1.utf8) }) else {
            throw AnyStructuralEditorError.invalidContract("structural asset native frontier")
        }
        return values
    }
    static func requireScope(_ value: AnyJSON, workspace: AnyTorahWorkspace, objectID: String) throws {
        guard value["AccountID"]?.string.map({ AnyStructuralContract.exact($0, workspace.accountID) }) == true,
              value["SpaceID"]?.string.map({ AnyStructuralContract.exact($0, workspace.spaceID) }) == true,
              value["ObjectID"]?.string.map({ AnyStructuralContract.exact($0, objectID) }) == true else {
            throw AnyStructuralEditorError.wrongScope
        }
    }
    static func capture(_ value: AnyJSON, contract: String, payload: String) throws -> String {
        try keys(value, ["Contract", "ObjectID", "EpochCID", "OperationID", "ExpectedProjectionSHA256", "ExpectedNativeParents", payload])
        guard value["Contract"]?.string == contract else { throw AnyStructuralEditorError.invalidContract("structural asset capture") }
        _ = try AnyStructuralContract.id(value.requireString("ObjectID"))
        _ = try AnyStructuralContract.id(value.requireString("EpochCID"))
        _ = try AnyStructuralContract.digest(value.requireString("ExpectedProjectionSHA256"))
        _ = try parents(value["ExpectedNativeParents"])
        return try AnyStructuralContract.digest(value.requireString("OperationID"))
    }
    static func readCapture(_ read: AnyTorahQuoteRead, objectID: String, operationID: String?,
                            contract: String, key: String, payload: AnyJSON) throws -> AnyJSON {
        guard read.editor.original["ObjectID"]?.string.map({ AnyStructuralContract.exact($0, objectID) }) == true else {
            throw AnyStructuralEditorError.wrongScope
        }
        return .object(["Contract": .string(contract), "ObjectID": .string(objectID),
            "EpochCID": .string(read.editor.epochCID),
            "OperationID": .string(operationID ?? AnyStructuralContract.newOperation()),
            "ExpectedProjectionSHA256": .string(read.editor.projectionSHA256),
            "ExpectedNativeParents": .array(read.editor.frontier.map(AnyJSON.string)), key: payload])
    }
    static func upload(_ value: AnyJSON) throws {
        try keys(value, ["MutationID", "Name", "Mime", "Size", "SHA256", "IfVersion", "Consent"])
        let mutation = try value.requireString("MutationID")
        guard let uuid = UUID(uuidString: mutation), uuid.uuidString.lowercased() == mutation,
              mutation != "00000000-0000-0000-0000-000000000000",
              value["Consent"]?.bool == true else { throw AnyStructuralEditorError.invalidContract("structural asset consent or UUID") }
        let digest = try AnyStructuralContract.digest(value.requireString("SHA256"))
        let version = try AnyStructuralContract.digest(value.requireString("IfVersion"))
        let size = try integer(value, "Size", maximum: Int64(AnyManagedAssetSource.maximumBytes))
        _ = try AnyManagedAssetReference(fileID: digest, objectID: "structural-upload-validation",
            name: value.requireString("Name"), mime: value.requireString("Mime"), size: size, sha256: digest)
        guard AnyHTTPClient.validManagedAssetUpload(name: try value.requireString("Name"),
            mime: try value.requireString("Mime"), ifVersion: version) else {
            throw AnyStructuralEditorError.invalidContract("structural asset metadata")
        }
    }
    static func content(_ bytes: Data, upload: AnyJSON) throws {
        try self.upload(upload)
        guard Int64(bytes.count) == upload["Size"]?.integer,
              AnyContentDigest.sha256(bytes) == upload["SHA256"]?.string else {
            throw AnyStructuralEditorError.staleInput
        }
    }
    static func assetID(binding: AnyStructuralBinding, mutationID: String) -> String {
        AnyContentDigest.sha256(Data(["pinkha-managed-asset-v1", binding.accountID, binding.spaceID,
                                    binding.objectID, mutationID].joined(separator: "\u{0}").utf8))
    }
    static func metadata(_ value: AnyJSON) throws -> AnyManagedAssetReference {
        try keys(value, ["fileId", "objectId", "name", "mime", "size", "sha256"])
        return try .init(fileID: value.requireString("fileId"), objectID: value.requireString("objectId"),
            name: value.requireString("name"), mime: value.requireString("mime"),
            size: integer(value, "size", maximum: Int64(AnyManagedAssetSource.maximumBytes)),
            sha256: value.requireString("sha256"))
    }
}

/// Availability uses the exact read contract and native reference-service
/// presence. It has no dependency on append availability or write activation.
public struct AnyStructuralManagedAssetReadCapabilities: Sendable {
    public let serviceAvailable: Bool
    public let original: AnyJSON
    init(_ value: AnyJSON) throws {
        guard value["contract"]?.string == AnyStructuralContract.transport,
              value["serviceContract"]?.string == AnyStructuralContract.service,
              value["structuralManagedAssetReferenceReadContract"]?.string == AnyStructuralManagedAssetContract.read,
              let available = value["structuralManagedAssetReferenceServiceAvailable"]?.bool else {
            throw AnyStructuralEditorError.unavailable
        }
        serviceAvailable = available; original = value
    }
    func requireService() throws {
        try AnyTorahQuoteServiceCapabilities.requireRead(original)
        guard serviceAvailable else { throw AnyStructuralEditorError.unavailable }
    }
}

public struct AnyStructuralManagedAssetAppendCapabilities: Sendable {
    public let serviceAvailable, runtimeQualified, activated: Bool
    public let maximumUploadBytes, maximumEnvelopeBytes, maximumDecodedPayloadBytes, maximumHistoryBytes: Int
    public let allMaximumSizeUploadsSupported = false
    public let crossDatasetAtomic = false
    public let original: AnyJSON
    public var mutationQualified: Bool {
        serviceAvailable && runtimeQualified && activated && original["runtimeQualified"]?.bool == true &&
            original["keyboardActivated"]?.bool == true
    }
    init(_ value: AnyJSON) throws {
        try Self.requireLimits(value)
        guard value["structuralManagedAssetAppendContract"]?.string == AnyStructuralManagedAssetContract.append,
              let available = value["structuralManagedAssetAppendServiceAvailable"]?.bool,
              let qualified = value["structuralManagedAssetRuntimeQualified"]?.bool,
              let activated = value["structuralManagedAssetActivated"]?.bool else { throw AnyStructuralEditorError.unavailable }
        serviceAvailable = available; runtimeQualified = qualified; self.activated = activated; original = value
        maximumUploadBytes = 4 << 20; maximumEnvelopeBytes = 1 << 20
        maximumDecodedPayloadBytes = 1 << 20; maximumHistoryBytes = 8 << 20
    }
    static func requireLimits(_ value: AnyJSON) throws {
        guard value["contract"]?.string == AnyStructuralContract.transport,
              value["serviceContract"]?.string == AnyStructuralContract.service,
              value["structuralManagedAssetMaximumUploadBytes"]?.integer == 4 << 20,
              value["structuralManagedAssetMaximumEnvelopeBytes"]?.integer == 1 << 20,
              value["structuralManagedAssetMaximumDecodedPayloadBytes"]?.integer == 1 << 20,
              value["structuralManagedAssetMaximumHistoryBytes"]?.integer == 8 << 20,
              value["structuralManagedAssetAllMaximumSizeUploadsSupported"]?.bool == false,
              value["structuralManagedAssetCrossDatasetAtomic"]?.bool == false else {
            throw AnyStructuralEditorError.unavailable
        }
    }
    func requireService() throws {
        try AnyTorahQuoteServiceCapabilities.requireRead(original)
        guard serviceAvailable else { throw AnyStructuralEditorError.unavailable }
    }
    func requireMutation() throws {
        try requireService()
        guard mutationQualified else { throw AnyStructuralEditorError.unqualifiedRuntime }
    }
}

public struct AnyStructuralManagedAssetReferenceCapabilities: Sendable {
    public let serviceAvailable, runtimeQualified, activated: Bool
    public let original: AnyJSON
    public var mutationQualified: Bool {
        serviceAvailable && runtimeQualified && activated && original["runtimeQualified"]?.bool == true &&
            original["keyboardActivated"]?.bool == true
    }
    init(_ value: AnyJSON) throws {
        try AnyStructuralManagedAssetAppendCapabilities.requireLimits(value)
        guard value["structuralManagedAssetReferenceContract"]?.string == AnyStructuralManagedAssetContract.reference,
              let available = value["structuralManagedAssetReferenceServiceAvailable"]?.bool,
              let qualified = value["structuralManagedAssetRuntimeQualified"]?.bool,
              let activated = value["structuralManagedAssetActivated"]?.bool else { throw AnyStructuralEditorError.unavailable }
        serviceAvailable = available; runtimeQualified = qualified; self.activated = activated; original = value
    }
    func requireService() throws {
        try AnyTorahQuoteServiceCapabilities.requireRead(original)
        guard serviceAvailable else { throw AnyStructuralEditorError.unavailable }
    }
    func requireMutation() throws {
        try requireService()
        guard mutationQualified else { throw AnyStructuralEditorError.unqualifiedRuntime }
    }
}

public struct AnyStructuralManagedAssetAppendCapture: Sendable {
    public let request: AnyJSON
    public let operationID: String
    public init(read: AnyTorahQuoteRead, objectID: String, source: AnyManagedAssetSource,
                name: String, mime: String, consent: Bool, mutationID: UUID = UUID(), operationID: String? = nil) throws {
        let upload: AnyJSON = .object(["MutationID": .string(mutationID.uuidString.lowercased()),
            "Name": .string(name), "Mime": .string(mime), "Size": .integer(source.size),
            "SHA256": .string(source.sha256), "IfVersion": .string(read.editor.projectionSHA256), "Consent": .bool(consent)])
        try self.init(validating: AnyStructuralManagedAssetContract.readCapture(read, objectID: objectID,
            operationID: operationID, contract: AnyStructuralManagedAssetContract.append, key: "Upload", payload: upload))
    }
    init(validating value: AnyJSON) throws {
        operationID = try AnyStructuralManagedAssetContract.capture(value, contract: AnyStructuralManagedAssetContract.append, payload: "Upload")
        guard let upload = value["Upload"], upload["IfVersion"] == value["ExpectedProjectionSHA256"] else {
            throw AnyStructuralEditorError.invalidContract("structural asset projection")
        }
        try AnyStructuralManagedAssetContract.upload(upload); request = value
    }
}

/// A native signed-asset witness. It is comparison DATA; only current native
/// capture/read/content services can verify it or grant access to the content.
public struct AnyStructuralManagedAssetRecord: Sendable {
    public let accountID, spaceID, objectID, changeID, rawSHA256, payloadSHA256: String
    public let asset: AnyManagedAssetReference
    public let original: AnyJSON
    init(_ value: AnyJSON) throws {
        try AnyStructuralManagedAssetContract.keys(value, ["Contract", "AccountID", "SpaceID", "ObjectID", "ChangeID", "RawSHA256", "PayloadSHA256", "NativeDataType", "NativeDataVersion", "Asset"])
        guard value["Contract"]?.string == AnyStructuralManagedAssetContract.assetRecord,
              value["NativeDataType"]?.string == "managed_document_assets",
              value["NativeDataVersion"]?.string == "managed-asset-v2", let metadata = value["Asset"] else {
            throw AnyStructuralEditorError.invalidContract("native structural asset record")
        }
        accountID = try AnyStructuralContract.id(value.requireString("AccountID"))
        spaceID = try AnyStructuralContract.id(value.requireString("SpaceID"))
        objectID = try AnyStructuralContract.id(value.requireString("ObjectID"))
        changeID = try AnyStructuralContract.id(value.requireString("ChangeID"))
        rawSHA256 = try AnyStructuralContract.digest(value.requireString("RawSHA256"))
        payloadSHA256 = try AnyStructuralContract.digest(value.requireString("PayloadSHA256"))
        asset = try AnyStructuralManagedAssetContract.metadata(metadata)
        guard AnyStructuralContract.exact(asset.objectID, objectID) else { throw AnyStructuralEditorError.wrongScope }
        original = value
    }
}

public enum AnyStructuralManagedAssetPresentation: String, Sendable, Equatable { case file, image, pdf }
public enum AnyStructuralManagedAssetReferenceKind: String, Sendable, Equatable { case insert = "insert-reference", move = "move-reference", remove = "remove-reference" }

public struct AnyStructuralManagedAssetReferenceOperation: Sendable {
    public let kind: AnyStructuralManagedAssetReferenceKind
    public let original: AnyJSON
    public static func insert(_ record: AnyStructuralManagedAssetRecord, presentation: AnyStructuralManagedAssetPresentation,
                              relativeTo targetID: String, placement: AnyStructuralRichPlacement) throws -> Self {
        try make(.insert, .object(["TargetID": .string(targetID), "Placement": .string(placement.rawValue),
            "AssetRecord": record.original, "Presentation": .string(presentation.rawValue)]))
    }
    public static func move(blockID: String, relativeTo targetID: String, placement: AnyStructuralRichPlacement) throws -> Self {
        try make(.move, .object(["BlockID": .string(blockID), "TargetID": .string(targetID), "Placement": .string(placement.rawValue)]))
    }
    public static func remove(blockID: String) throws -> Self { try make(.remove, .object(["BlockID": .string(blockID)])) }
    static func variant(_ kind: AnyStructuralManagedAssetReferenceKind) -> String {
        switch kind { case .insert: "Insert"; case .move: "Move"; case .remove: "Remove" }
    }
    var payload: AnyJSON { original[Self.variant(kind)]! }
    private static func make(_ kind: AnyStructuralManagedAssetReferenceKind, _ payload: AnyJSON) throws -> Self {
        var fields: [String: AnyJSON] = ["Kind": .string(kind.rawValue), "Insert": .null, "Move": .null, "Remove": .null]
        fields[variant(kind)] = payload
        return try .init(validating: .object(fields))
    }
    init(validating value: AnyJSON) throws {
        try AnyStructuralManagedAssetContract.keys(value, ["Kind", "Insert", "Move", "Remove"])
        guard let raw = value["Kind"]?.string, let kind = AnyStructuralManagedAssetReferenceKind(rawValue: raw),
              let payload = value[Self.variant(kind)],
              ["Insert", "Move", "Remove"].allSatisfy({ $0 == Self.variant(kind) || value[$0] == .null }) else {
            throw AnyStructuralEditorError.invalidContract("closed structural asset reference operation")
        }
        switch kind {
        case .insert:
            try AnyStructuralManagedAssetContract.keys(payload, ["TargetID", "Placement", "AssetRecord", "Presentation"])
            guard let record = payload["AssetRecord"], let raw = payload["Presentation"]?.string,
                  let presentation = AnyStructuralManagedAssetPresentation(rawValue: raw) else { throw AnyStructuralEditorError.invalidContract("asset reference insert") }
            let checked = try AnyStructuralManagedAssetRecord(record)
            try Self.requirePresentation(presentation, mime: checked.asset.mime)
        case .move: try AnyStructuralManagedAssetContract.keys(payload, ["BlockID", "TargetID", "Placement"])
        case .remove: try AnyStructuralManagedAssetContract.keys(payload, ["BlockID"])
        }
        for key in ["BlockID", "TargetID"] where payload[key] != nil { _ = try AnyStructuralContract.id(payload.requireString(key)) }
        if kind != .remove {
            guard let placement = payload["Placement"]?.string, AnyStructuralRichPlacement(rawValue: placement) != nil else {
                throw AnyStructuralEditorError.invalidContract("asset reference placement")
            }
        }
        self.kind = kind; original = value
    }
    static func requirePresentation(_ presentation: AnyStructuralManagedAssetPresentation, mime: String) throws {
        guard presentation == .file || (presentation == .image && mime.hasPrefix("image/")) ||
                (presentation == .pdf && mime == "application/pdf") else {
            throw AnyStructuralEditorError.invalidContract("asset presentation/MIME")
        }
    }
}

public struct AnyStructuralManagedAssetReferenceCapture: Sendable {
    public let request: AnyJSON
    public let operation: AnyStructuralManagedAssetReferenceOperation
    public let operationID: String
    public init(read: AnyTorahQuoteRead, objectID: String, operation: AnyStructuralManagedAssetReferenceOperation,
                operationID: String? = nil) throws {
        for key in ["BlockID", "TargetID"] {
            if let id = operation.payload[key]?.string, read.editor.block(id) == nil { throw AnyStructuralEditorError.wrongScope }
        }
        if operation.kind != .insert {
            let id = try operation.payload.requireString("BlockID")
            guard let block = read.editor.block(id), block.type == "managed_asset",
                  !read.editor.blocks.contains(where: { AnyStructuralContract.exact($0.parentID, id) }),
                  operation.kind != .remove || read.editor.blocks.count > 1 else {
                throw AnyStructuralEditorError.unsupportedSelection("asset reference requires an unprotected nonfinal leaf")
            }
        }
        try self.init(validating: AnyStructuralManagedAssetContract.readCapture(read, objectID: objectID,
            operationID: operationID, contract: AnyStructuralManagedAssetContract.reference, key: "Operation", payload: operation.original))
    }
    init(validating value: AnyJSON) throws {
        operationID = try AnyStructuralManagedAssetContract.capture(value, contract: AnyStructuralManagedAssetContract.reference, payload: "Operation")
        guard let operation = value["Operation"] else { throw AnyStructuralEditorError.invalidContract("asset reference operation") }
        self.operation = try .init(validating: operation); request = value
    }
}

public struct AnyStructuralManagedAssetReferenceValue: Sendable {
    public let assetRecord: AnyStructuralManagedAssetRecord
    public let presentation: AnyStructuralManagedAssetPresentation
    public let original: AnyJSON
    init(_ value: AnyJSON) throws {
        try AnyStructuralManagedAssetContract.keys(value, ["Contract", "AssetRecord", "Presentation"])
        guard value["Contract"]?.string == AnyStructuralManagedAssetContract.reference,
              let record = value["AssetRecord"], let raw = value["Presentation"]?.string,
              let presentation = AnyStructuralManagedAssetPresentation(rawValue: raw) else {
            throw AnyStructuralEditorError.invalidContract("asset reference value")
        }
        assetRecord = try .init(record); self.presentation = presentation; original = value
        try AnyStructuralManagedAssetReferenceOperation.requirePresentation(presentation, mime: assetRecord.asset.mime)
        _ = try AnyStructuralManagedAssetContract.jsonBytes(value, maximum: 65_536)
    }
}

public struct AnyStructuralManagedAssetReferenceReadRow: Sendable {
    public let blockID, type, contentSHA256: String
    public let supported: Bool
    public let reference: AnyStructuralManagedAssetReferenceValue?
    public let original: AnyJSON
    init(_ value: AnyJSON, block: AnyStructuralBlock, workspace: AnyTorahWorkspace, objectID: String) throws {
        try AnyStructuralManagedAssetContract.keys(value, ["BlockID", "Type", "ContentSHA256", "Supported", "Reference"])
        guard let id = value["BlockID"]?.string, AnyStructuralContract.exact(id, block.id),
              let type = value["Type"]?.string, AnyStructuralContract.exact(type, block.type),
              let hash = value["ContentSHA256"]?.string, AnyStructuralContract.exact(hash, block.contentSHA256),
              let supported = value["Supported"]?.bool, let raw = value["Reference"] else {
            throw AnyStructuralEditorError.invalidContract("asset reference/native block join")
        }
        if supported {
            guard type == "managed_asset" else { throw AnyStructuralEditorError.invalidContract("supported asset block type") }
            let reference = try AnyStructuralManagedAssetReferenceValue(raw)
            try AnyStructuralManagedAssetContract.requireScope(reference.assetRecord.original, workspace: workspace, objectID: objectID)
            self.reference = reference
        } else {
            guard raw == .null else { throw AnyStructuralEditorError.invalidContract("unsupported asset reference must be null") }
            reference = nil
        }
        blockID = id; self.type = type; contentSHA256 = hash; self.supported = supported; original = value
    }
}

public struct AnyStructuralManagedAssetReferenceRead: Sendable {
    public let window: AnyTorahQuoteRead
    public let references: [AnyStructuralManagedAssetReferenceReadRow]
    public let original: AnyJSON
    init(_ value: AnyJSON, workspace: AnyTorahWorkspace, objectID: String, expectedEpoch: String? = nil) throws {
        try AnyStructuralManagedAssetContract.keys(value, ["Contract", "Window", "References"])
        guard value["Contract"]?.string == AnyStructuralManagedAssetContract.read,
              let native = value["Window"], let rows = value["References"]?.array else {
            throw AnyStructuralEditorError.invalidContract("structural asset reference read")
        }
        window = try .init(native, workspace: workspace, objectID: objectID, expectedEpoch: expectedEpoch)
        guard rows.count == window.editor.blocks.count else { throw AnyStructuralEditorError.invalidContract("asset reference cardinality") }
        references = try zip(rows, window.editor.blocks).map {
            try .init($0.0, block: $0.1, workspace: workspace, objectID: objectID)
        }
        original = value
    }
    public func reference(for blockID: String) -> AnyStructuralManagedAssetReferenceReadRow? {
        references.first { AnyStructuralContract.exact($0.blockID, blockID) }
    }
    public func requireSameWindow(_ current: AnyTorahQuoteRead) throws {
        guard try AnyStructuralContract.same(window.editor.original, current.editor.original) else { throw AnyStructuralEditorError.staleInput }
    }
}

public struct AnyStructuralManagedAssetRetainedInput: Sendable {
    public let operationID: String
    public let capture: AnyJSON
    public let proposal: AnyJSON?
    public let state: String
    public let nativeObservations: [AnyJSON]
    public let contentSize: Int64?
    public let contentSHA256: String?
    // Content stays in the original protected journal and is not a log field.
}

public struct AnyStructuralManagedAssetAppendObservation: Sendable {
    public let operationID: String
    public let state: String
    public let record: AnyStructuralManagedAssetRecord?
    public let nativeRecordObserved, assetContentReadbackVerified: Bool
    public let receipt: AnyJSON?
    public let nativeFailure: AnyJSON?
    public let statusBeforePrepare: AnyJSON?
    public let editorReferenceCreated = false
    public let projectionQualified = false
    public let globalConflictAcceptanceFinal = false
    public let currentWriterLeaseGranted = false
}

public struct AnyStructuralManagedAssetReferenceObservation: Sendable {
    public let operationID: String
    public let phase: AnyStructuralCompleteOperationPhase
    public let receipt: AnyJSON?
    public let historicalChangeID: String?
    public let current: AnyTorahQuoteRead?
    public let outcome: AnyJSON?
    public let focusID: String?
    public let nativeFailure: AnyJSON?
    public let currentReadError: (any Error)?
    public let statusBeforePrepare: AnyJSON?
}

/// Private capacity DATA in the ORIGINAL entry/chain. Each number bounds one
/// complete reserialized future row, not just a response fragment. No clocks,
/// external storage, native permission or expiration are represented here.
struct AnyStructuralAssetRetentionPlan: Codable, Sendable, Equatable {
    let version: Int
    var rows: [Int]
    let pendingPhase: String
    let inputSHA256: String
    var reservedBytes: Int { rows.reduce(0, +) }
}

extension AnyStructuralManagedAssetContract {
    static func isJournalKind(_ kind: String) -> Bool { kind == appendJournal || kind == referenceJournal }
    static func roles(_ kind: String) -> Set<String> { kind == appendJournal ? appendRoles : referenceRoles }
    static func proposalRole(_ kind: String) -> String { kind == appendJournal ? appendProposalRole : referenceProposalRole }
    static func captured(_ entry: AnyStructuralJournalEntry) throws -> AnyJSON {
        if entry.kind == appendJournal {
            try keys(entry.request, ["Contract", "Capture", "ContentBase64"])
            guard entry.request["Contract"]?.string == appendJournal,
                  let capture = entry.request["Capture"], let encoded = entry.request["ContentBase64"]?.string,
                  let bytes = Data(base64Encoded: encoded), bytes.base64EncodedString() == encoded else {
                throw AnyStructuralEditorError.invalidContract("durable structural asset content")
            }
            let checked = try AnyStructuralManagedAssetAppendCapture(validating: capture)
            guard checked.operationID == entry.operationID, let upload = capture["Upload"] else { throw AnyStructuralEditorError.staleInput }
            try content(bytes, upload: upload)
            return capture
        }
        guard entry.kind == referenceJournal else { throw AnyStructuralEditorError.invalidContract("asset journal kind") }
        let checked = try AnyStructuralManagedAssetReferenceCapture(validating: entry.request)
        guard checked.operationID == entry.operationID else { throw AnyStructuralEditorError.staleInput }
        return entry.request
    }
    static func retainedContent(_ entry: AnyStructuralJournalEntry) throws -> Data {
        _ = try captured(entry)
        guard entry.kind == appendJournal, let value = entry.request["ContentBase64"]?.string,
              let data = Data(base64Encoded: value) else { throw AnyStructuralEditorError.invalidContract("retained structural asset bytes") }
        return data
    }
    static func appendInput(_ input: AnyJSON, capture: AnyJSON, workspace: AnyTorahWorkspace,
                            objectID: String, storeID: String? = nil) throws -> AnyStructuralBinding {
        try keys(input, ["Contract", "Binding", "EpochCID", "SeedActivationCID", "ExpectedSeedSHA256",
                         "ExpectedProjectionSHA256", "ExpectedNativeParents", "Upload", "AssetID"])
        guard input["Contract"]?.string == append, let binding = input["Binding"],
              try sameField("EpochCID", input, capture),
              input["ExpectedProjectionSHA256"] == capture["ExpectedProjectionSHA256"],
              let actualParents = input["ExpectedNativeParents"], let expectedParents = capture["ExpectedNativeParents"],
              try AnyStructuralContract.same(actualParents, expectedParents),
              let actualUpload = input["Upload"], let expectedUpload = capture["Upload"],
              try AnyStructuralContract.same(actualUpload, expectedUpload) else { throw AnyStructuralEditorError.staleInput }
        let epoch = try AnyStructuralContract.id(input.requireString("EpochCID"))
        let seed = try AnyStructuralContract.id(input.requireString("SeedActivationCID"))
        guard !AnyStructuralContract.exact(epoch, seed), !AnyStructuralContract.exact(epoch, objectID),
              !AnyStructuralContract.exact(seed, objectID) else { throw AnyStructuralEditorError.invalidContract("asset epoch/seed identity") }
        let headerEncoder = JSONEncoder(); headerEncoder.outputFormatting = [.sortedKeys]
        guard try headerEncoder.encode(input).base64EncodedString().utf8.count <= 65_536 else {
            throw AnyStructuralEditorError.journalFull
        }
        _ = try AnyStructuralContract.digest(input.requireString("ExpectedSeedSHA256"))
        let checked = try AnyStructuralBinding(binding, lowerCase: false)
        try checked.require(workspace: workspace, objectID: objectID,
            operationID: capture.requireString("OperationID"), storeID: storeID)
        guard input["AssetID"]?.string == assetID(binding: checked, mutationID: try actualUpload.requireString("MutationID")) else {
            throw AnyStructuralEditorError.invalidContract("native original asset identity")
        }
        return checked
    }
    static func proposal(_ value: AnyJSON, entry: AnyStructuralJournalEntry, workspace: AnyTorahWorkspace,
                         storeID: String? = nil) throws -> AnyJSON {
        let request = try captured(entry)
        if entry.kind == appendJournal {
            try keys(value, ["Contract", "Request", "Input", "CurrentStoreWriterCheckedAtCapture",
                             "CurrentWriterLeaseGranted", "SignedEnvelopeAdmissionEstablished"])
            guard value["Contract"]?.string == append,
                  value["SignedEnvelopeAdmissionEstablished"]?.bool == false else {
                throw AnyStructuralEditorError.invalidContract("asset capture is not signed admission")
            }
        } else {
            try keys(value, ["Contract", "Request", "Input", "FocusID", "FocusBirth",
                             "CurrentStoreWriterCheckedAtCapture", "CurrentWriterLeaseGranted"])
            guard value["Contract"]?.string == reference else { throw AnyStructuralEditorError.invalidContract("asset reference proposal") }
        }
        guard let echoed = value["Request"], try AnyStructuralContract.same(echoed, request),
              value["CurrentStoreWriterCheckedAtCapture"]?.bool == true,
              value["CurrentWriterLeaseGranted"]?.bool == false,
              let input = value["Input"] else { throw AnyStructuralEditorError.staleInput }
        if entry.kind == appendJournal {
            _ = try appendInput(input, capture: request, workspace: workspace, objectID: entry.objectID, storeID: storeID)
        } else {
            try keys(input, ["Contract", "Operation", "Input"])
            guard input["Contract"]?.string == reference, let operation = input["Operation"],
                  let originalOperation = request["Operation"], try AnyStructuralContract.same(operation, originalOperation),
                  let group = input["Input"], group["Contract"]?.string == AnyStructuralContract.service,
                  try sameField("EpochCID", group, request),
                  let groupEpoch = group["Group"]?["Epoch"], let expectedEpoch = group["EpochCID"],
                  try AnyStructuralContract.same(groupEpoch, expectedEpoch),
                  group["ExpectedProjectionSHA256"] == request["ExpectedProjectionSHA256"],
                  let groupParents = group["ExpectedNativeParents"], let requestedParents = request["ExpectedNativeParents"],
                  try AnyStructuralContract.same(groupParents, requestedParents), let nativeGroup = group["Group"],
                  let binding = group["Binding"], let focus = value["FocusID"]?.string else {
                throw AnyStructuralEditorError.staleInput
            }
            try keys(group, ["Contract", "Binding", "EpochCID", "SeedActivationCID", "ExpectedSeedSHA256",
                             "ExpectedProjectionSHA256", "ExpectedNativeParents", "Group"])
            _ = try jsonBytes(nativeGroup, maximum: 262_144)
            _ = try AnyStructuralContract.id(group.requireString("SeedActivationCID"))
            _ = try AnyStructuralContract.digest(group.requireString("ExpectedSeedSHA256"))
            try AnyStructuralBinding(binding, lowerCase: false).require(workspace: workspace,
                objectID: entry.objectID, operationID: entry.operationID, storeID: storeID)
            let checked = try AnyStructuralManagedAssetReferenceOperation(validating: operation)
            switch checked.kind {
            case .insert:
                guard focus.isEmpty, value["FocusBirth"]?.integer == 0 else { throw AnyStructuralEditorError.invalidContract("native asset birth focus") }
                if let record = checked.payload["AssetRecord"] { try requireScope(record, workspace: workspace, objectID: entry.objectID) }
            case .move:
                guard value["FocusBirth"] == .null,
                      checked.payload["BlockID"]?.string.map({ AnyStructuralContract.exact($0, focus) }) == true else {
                    throw AnyStructuralEditorError.invalidContract("native asset move focus")
                }
            case .remove:
                guard focus.isEmpty, value["FocusBirth"] == .null else { throw AnyStructuralEditorError.invalidContract("native asset removal focus") }
            }
        }
        return input
    }
    static func boundInput(_ entry: AnyStructuralJournalEntry, workspace: AnyTorahWorkspace) throws -> AnyJSON {
        guard let value = entry.inputs[proposalRole(entry.kind)] else { throw AnyStructuralEditorError.unresolvedOperation }
        return try proposal(value, entry: entry, workspace: workspace)
    }
    static func validateJournalEntry(_ entry: AnyStructuralJournalEntry, workspace: AnyTorahWorkspace) throws {
        let request = try captured(entry)
        guard request["ObjectID"]?.string.map({ AnyStructuralContract.exact($0, entry.objectID) }) == true,
              entry.inputs.keys.allSatisfy({ $0 == proposalRole(entry.kind) }),
              entry.observations.allSatisfy({ roles(entry.kind).contains($0.role) }),
              !["verified-provisional", "conflict"].contains(entry.state) || entry.inputs[proposalRole(entry.kind)] != nil else {
            throw AnyStructuralEditorError.invalidContract("structural asset journal admission")
        }
        if entry.state == "refused-before-prepare" {
            guard entry.inputs.isEmpty, entry.observations.isEmpty, entry.assetRetention?.pendingPhase.isEmpty ?? true else {
                throw AnyStructuralEditorError.invalidContract("asset uncertainty cannot expire")
            }
        }
        if let value = entry.inputs[proposalRole(entry.kind)] { _ = try proposal(value, entry: entry, workspace: workspace) }
        var firstRecord: AnyJSON?
        for observation in entry.observations {
            let envelope = try AnyStructuralNativeEnvelope(observation.body)
            guard let result = envelope.result else { continue }
            let input = try boundInput(entry, workspace: workspace)
            let record: AnyJSON?
            if entry.kind == appendJournal {
                record = try appendResult(result, input: input, capture: request, workspace: workspace, objectID: entry.objectID)
            } else { record = try referenceRecord(result, input: input) }
            if let record {
                if let first = firstRecord {
                    let immutable = entry.kind == appendJournal ? Array(record.object!.keys) :
                        ["Contract", "Grammar", "Binding", "EpochCID", "SeedActivationCID", "SeedSHA256",
                         "ExpectedProjectionSHA256", "ChangeID", "RawSHA256", "PayloadSHA256", "NativeParents", "NativeRecordIDs"]
                    for key in immutable {
                        guard let left = first[key], let right = record[key], try AnyStructuralContract.same(left, right) else {
                            throw AnyStructuralEditorError.staleInput
                        }
                    }
                } else { firstRecord = record }
            }
        }
        if ["verified-provisional", "conflict"].contains(entry.state) {
            let records = try entry.observations.compactMap { observation -> AnyJSON? in
                let result = try AnyStructuralNativeEnvelope(observation.body).result
                return entry.kind == appendJournal ? result : result?["Record"]
            }
            let positive = records.contains { $0["NativeRecordObserved"]?.bool == true }
            if entry.state == "verified-provisional" {
                guard positive else { throw AnyStructuralEditorError.invalidContract("asset terminal requires native record") }
                if entry.kind == appendJournal {
                    guard records.contains(where: { $0["NativeRecordObserved"]?.bool == true && $0["AssetContentReadbackVerified"]?.bool == true }) else {
                        throw AnyStructuralEditorError.invalidContract("asset terminal requires native content verification")
                    }
                }
            } else if entry.kind == appendJournal {
                guard !positive, records.contains(where: { $0["State"]?.string == "obsolete" }) else {
                    throw AnyStructuralEditorError.invalidContract("asset obsolete cannot replace positive observation")
                }
            } else {
                guard positive || records.contains(where: { $0["State"]?.string == "obsolete" }) else {
                    throw AnyStructuralEditorError.invalidContract("reference terminal requires native outcome")
                }
            }
        }
    }
}


extension AnyStructuralManagedAssetContract {
    /// Checks the public signed-candidate metadata against the FIRST immutable
    /// native input. The witness is not authority to read or append content.
    static func appendResult(_ value: AnyJSON, input: AnyJSON, capture: AnyJSON,
                             workspace: AnyTorahWorkspace, objectID: String) throws -> AnyJSON? {
        try keys(value, ["Contract", "Record", "State", "NativeRecordObserved", "AssetContentReadbackVerified",
            "CurrentWriterCheckedAtAdmission", "CandidateSemanticsCheckedAtAdmission", "CurrentWriterLeaseGranted",
            "EditorReferenceCreated", "ProjectionQualified", "GlobalConflictAcceptanceFinal"])
        guard value["Contract"]?.string == append,
              let state = value["State"]?.string,
              ["prepared", "stored-awaiting-current-read", "obsolete", "outcome-pending"].contains(state),
              value["CurrentWriterLeaseGranted"]?.bool == false,
              value["EditorReferenceCreated"]?.bool == false,
              value["ProjectionQualified"]?.bool == false,
              value["GlobalConflictAcceptanceFinal"]?.bool == false else {
            throw AnyStructuralEditorError.invalidContract("structural asset result")
        }
        let observed = try boolean(value, "NativeRecordObserved")
        let verified = try boolean(value, "AssetContentReadbackVerified")
        _ = try boolean(value, "CurrentWriterCheckedAtAdmission")
        _ = try boolean(value, "CandidateSemanticsCheckedAtAdmission")
        guard !verified || observed else { throw AnyStructuralEditorError.invalidContract("asset content without record") }
        if value["Record"] == .null {
            guard !observed, !verified else { throw AnyStructuralEditorError.invalidContract("missing native asset record") }
            return nil
        }
        guard let record = value["Record"] else { throw AnyStructuralEditorError.invalidContract("missing asset record field") }
        try keys(record, ["Contract", "Binding", "EpochCID", "SeedActivationCID", "SeedSHA256",
                          "ExpectedProjectionSHA256", "NativeParents", "IntentSHA256", "AssetRecord", "Preflight"])
        let expected = try appendInput(input, capture: capture, workspace: workspace, objectID: objectID)
        let actual = try AnyStructuralBinding(record["Binding"] ?? .null, lowerCase: false)
        try actual.require(workspace: workspace, objectID: objectID, operationID: expected.operationID, storeID: expected.storeID)
        guard record["Contract"]?.string == appendRecord,
              try sameField("EpochCID", record, input), try sameField("SeedActivationCID", record, input),
              record["SeedSHA256"] == input["ExpectedSeedSHA256"],
              record["ExpectedProjectionSHA256"] == input["ExpectedProjectionSHA256"],
              let nativeParents = record["NativeParents"], let expectedParents = input["ExpectedNativeParents"],
              try AnyStructuralContract.same(nativeParents, expectedParents),
              let asset = record["AssetRecord"], let checks = record["Preflight"], let upload = input["Upload"] else {
            throw AnyStructuralEditorError.staleInput
        }
        _ = try parents(nativeParents)
        _ = try AnyStructuralContract.digest(record.requireString("IntentSHA256"))
        let witness = try AnyStructuralManagedAssetRecord(asset)
        try requireScope(asset, workspace: workspace, objectID: objectID)
        guard witness.asset.fileID == input["AssetID"]?.string,
              upload["Name"]?.string.map({ AnyStructuralContract.exact(witness.asset.name, $0) }) == true,
              upload["Mime"]?.string.map({ AnyStructuralContract.exact(witness.asset.mime, $0) }) == true,
              witness.asset.size == upload["Size"]?.integer, witness.asset.sha256 == upload["SHA256"]?.string else {
            throw AnyStructuralEditorError.staleInput
        }
        try keys(checks, ["Contract", "SignedEnvelopeBytes", "EncodedPayloadBytes", "DecodedPayloadWithinBound",
            "FutureHistoryWithinBound", "JournalEntryWithinBound", "MaximumUploadBytes", "MaximumEnvelopeBytes",
            "MaximumDecodedPayloadBytes", "MaximumHistoryLogicalBytes", "MaximumJournalEntryBytes",
            "AllUploadsAtMaximumSupported", "CurrentWriterLeaseGranted"])
        guard checks["Contract"]?.string == preflight,
              checks["MaximumUploadBytes"]?.integer == 4 << 20,
              checks["MaximumEnvelopeBytes"]?.integer == 1 << 20,
              checks["MaximumDecodedPayloadBytes"]?.integer == 1 << 20,
              checks["MaximumHistoryLogicalBytes"]?.integer == 8 << 20,
              checks["MaximumJournalEntryBytes"]?.integer == 4 << 20,
              checks["DecodedPayloadWithinBound"]?.bool == true,
              checks["FutureHistoryWithinBound"]?.bool == true,
              checks["JournalEntryWithinBound"]?.bool == true,
              checks["AllUploadsAtMaximumSupported"]?.bool == false,
              checks["CurrentWriterLeaseGranted"]?.bool == false,
              try integer(checks, "SignedEnvelopeBytes", maximum: 1 << 20) > 0,
              try integer(checks, "EncodedPayloadBytes", maximum: 1 << 20) > 0 else {
            throw AnyStructuralEditorError.invalidContract("native asset preflight bounds")
        }
        return record
    }

    /// A closed reference result uses the ORIGINAL service-v2 receipt. Native
    /// insert creates one birth; move/remove create none. No broad group shape
    /// or unknown signed-record vector can consume an asset reservation.
    static func referenceRecord(_ value: AnyJSON, input: AnyJSON) throws -> AnyJSON? {
        try keys(value, ["Contract", "Record"])
        guard value["Contract"]?.string == reference else { throw AnyStructuralEditorError.invalidContract("asset reference result") }
        if value["Record"] == .null { return nil }
        guard let record = value["Record"] else { throw AnyStructuralEditorError.invalidContract("reference record field") }
        try keys(record, ["Contract", "Grammar", "Binding", "EpochCID", "SeedActivationCID", "SeedSHA256",
            "ExpectedProjectionSHA256", "ChangeID", "RawSHA256", "PayloadSHA256", "NativeParents", "NativeRecordIDs",
            "State", "NativeRecordObserved", "CurrentWriterCheckedAtAdmission", "CandidateSemanticsCheckedAtAdmission",
            "CurrentWriterLeaseGranted", "ProjectionQualified", "GlobalConflictAcceptanceFinal"])
        let kind = try AnyStructuralManagedAssetReferenceOperation(validating: input["Operation"] ?? .null).kind
        let ids = try AnyStructuralContract.strings(record["NativeRecordIDs"], maximum: 2, allowEmpty: false)
        guard ids.count == (kind == .insert ? 2 : 1), Set(ids.map(AnyStructuralContract.key)).count == ids.count,
              let native = input["Input"], let binding = native["Binding"], let actualBinding = record["Binding"],
              try AnyStructuralContract.same(binding, actualBinding),
              record["Contract"]?.string == AnyStructuralContract.service,
              record["Grammar"]?.string == AnyStructuralContract.grammar,
              try sameField("EpochCID", record, native), try sameField("SeedActivationCID", record, native),
              record["SeedSHA256"] == native["ExpectedSeedSHA256"],
              record["ExpectedProjectionSHA256"] == native["ExpectedProjectionSHA256"],
              let nativeParents = record["NativeParents"], let expectedParents = native["ExpectedNativeParents"],
              try AnyStructuralContract.same(nativeParents, expectedParents),
              let state = record["State"]?.string,
              ["prepared", "stored-awaiting-current-read", "obsolete", "outcome-pending"].contains(state),
              record["CurrentWriterLeaseGranted"]?.bool == false, record["ProjectionQualified"]?.bool == false,
              record["GlobalConflictAcceptanceFinal"]?.bool == false else {
            throw AnyStructuralEditorError.invalidContract("reference signed receipt")
        }
        _ = try parents(nativeParents)
        let changeID = try AnyStructuralContract.id(record.requireString("ChangeID"))
        guard ids.first.map({ AnyStructuralContract.exact($0, changeID) }) == true else {
            throw AnyStructuralEditorError.invalidContract("reference root record identity")
        }
        _ = try AnyStructuralContract.digest(record.requireString("RawSHA256"))
        _ = try AnyStructuralContract.digest(record.requireString("PayloadSHA256"))
        _ = try boolean(record, "NativeRecordObserved")
        _ = try boolean(record, "CurrentWriterCheckedAtAdmission")
        _ = try boolean(record, "CandidateSemanticsCheckedAtAdmission")
        return record
    }

    /// Size-only upper projection of the closed successful wire result. These
    /// objects NEVER enter the journal or masquerade as native observations.
    /// Unknown identities use 1024 one-byte control scalars: each JSON-escapes
    /// to six bytes, covering every admitted UTF-8 identity of that byte bound.
    /// Actual input/Group, upload metadata, parents, and retained responses are
    /// measured exactly. The original row cap remains the final hard stop for
    /// an unexpected oversized/malformed/error ACK; such I/O poisons retention.
    static func capacityEntry(_ original: AnyStructuralJournalEntry, workspace: AnyTorahWorkspace,
                              additionalAcknowledgements: Int) throws -> AnyStructuralJournalEntry {
        var value = original
        _ = try captured(value)
        guard value.inputs[proposalRole(value.kind)] != nil else {
            guard additionalAcknowledgements == 0 else { throw AnyStructuralEditorError.unresolvedOperation }
            return value
        }
        let outer = try boundInput(value, workspace: workspace)
        let unknownID: AnyJSON = .string(String(repeating: "\u{1}", count: 1024))
        let digest: AnyJSON = .string(String(repeating: "f", count: 64))
        let result: AnyJSON
        if value.kind == appendJournal {
            guard let upload = outer["Upload"], let binding = outer["Binding"] else { throw AnyStructuralEditorError.staleInput }
            let asset: AnyJSON = .object(["fileId": outer["AssetID"] ?? digest,
                "objectId": .string(value.objectID), "name": upload["Name"] ?? .null,
                "mime": upload["Mime"] ?? .null, "size": upload["Size"] ?? .null, "sha256": upload["SHA256"] ?? digest])
            let witness: AnyJSON = .object(["Contract": .string(assetRecord), "AccountID": .string(workspace.accountID),
                "SpaceID": .string(workspace.spaceID), "ObjectID": .string(value.objectID), "ChangeID": unknownID,
                "RawSHA256": digest, "PayloadSHA256": digest, "NativeDataType": .string("managed_document_assets"),
                "NativeDataVersion": .string("managed-asset-v2"), "Asset": asset])
            let checks: AnyJSON = .object(["Contract": .string(preflight), "SignedEnvelopeBytes": .integer(1 << 20),
                "EncodedPayloadBytes": .integer(1 << 20), "DecodedPayloadWithinBound": .bool(false),
                "FutureHistoryWithinBound": .bool(false), "JournalEntryWithinBound": .bool(false),
                "MaximumUploadBytes": .integer(4 << 20), "MaximumEnvelopeBytes": .integer(1 << 20),
                "MaximumDecodedPayloadBytes": .integer(1 << 20), "MaximumHistoryLogicalBytes": .integer(8 << 20),
                "MaximumJournalEntryBytes": .integer(4 << 20), "AllUploadsAtMaximumSupported": .bool(false),
                "CurrentWriterLeaseGranted": .bool(false)])
            let record: AnyJSON = .object(["Contract": .string(appendRecord), "Binding": binding,
                "EpochCID": outer["EpochCID"] ?? .null, "SeedActivationCID": outer["SeedActivationCID"] ?? .null,
                "SeedSHA256": outer["ExpectedSeedSHA256"] ?? .null,
                "ExpectedProjectionSHA256": outer["ExpectedProjectionSHA256"] ?? .null,
                "NativeParents": outer["ExpectedNativeParents"] ?? .null, "IntentSHA256": digest,
                "AssetRecord": witness, "Preflight": checks])
            result = .object(["Contract": .string(append), "Record": record,
                "State": .string("stored-awaiting-current-read"), "NativeRecordObserved": .bool(false),
                "AssetContentReadbackVerified": .bool(false), "CurrentWriterCheckedAtAdmission": .bool(false),
                "CandidateSemanticsCheckedAtAdmission": .bool(false), "CurrentWriterLeaseGranted": .bool(false),
                "EditorReferenceCreated": .bool(false), "ProjectionQualified": .bool(false),
                "GlobalConflictAcceptanceFinal": .bool(false)])
        } else {
            guard let input = outer["Input"], let binding = input["Binding"] else { throw AnyStructuralEditorError.staleInput }
            let kind = try AnyStructuralManagedAssetReferenceOperation(validating: outer["Operation"] ?? .null).kind
            let record: AnyJSON = .object(["Contract": .string(AnyStructuralContract.service),
                "Grammar": .string(AnyStructuralContract.grammar), "Binding": binding,
                "EpochCID": input["EpochCID"] ?? .null, "SeedActivationCID": input["SeedActivationCID"] ?? .null,
                "SeedSHA256": input["ExpectedSeedSHA256"] ?? .null,
                "ExpectedProjectionSHA256": input["ExpectedProjectionSHA256"] ?? .null,
                "ChangeID": unknownID, "RawSHA256": digest, "PayloadSHA256": digest,
                "NativeParents": input["ExpectedNativeParents"] ?? .null,
                "NativeRecordIDs": .array(Array(repeating: unknownID, count: kind == .insert ? 2 : 1)),
                "State": .string("stored-awaiting-current-read"), "NativeRecordObserved": .bool(false),
                "CurrentWriterCheckedAtAdmission": .bool(false), "CandidateSemanticsCheckedAtAdmission": .bool(false),
                "CurrentWriterLeaseGranted": .bool(false), "ProjectionQualified": .bool(false),
                "GlobalConflictAcceptanceFinal": .bool(false)])
            result = .object(["Contract": .string(reference), "Record": record])
        }
        let envelope: AnyJSON = .object(["contract": .string(AnyStructuralContract.transport), "result": result, "error": .null])
        let longestRole = prefix + (value.kind == referenceJournal ? "reference/prepare" : "prepare")
        value.observations += Array(repeating: .init(role: longestRole, body: envelope), count: additionalAcknowledgements)
        return value
    }
}
