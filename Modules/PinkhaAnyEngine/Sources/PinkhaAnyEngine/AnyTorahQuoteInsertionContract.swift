import Foundation

/// A document-local compound carrier. These constants and decoded DATA do not
/// qualify a runtime, grant a writer lease, or activate an editor surface.
public enum AnyTorahQuoteContract {
    public static let contract = "pinkha-torah-quote-insertion-v1"
    public static let sourceCapture = "pinkha-torah-source-capture-v1"
    public static let nativeDataType = "pinkha_torah_quote_group_v1"
    public static let maximumSourceBytes = 64 << 10
    public static let maximumQuoteBytes = 64 << 10
    public static let maximumEffects = 256
}

public enum AnyTorahQuoteError: Error, Sendable, Equatable {
    case invalidSourceCapture
    case sourceLimit
    case invalidNativeResponse
    case incompleteClosure
    case wrongScope
    case unsupportedContract
    case unsupportedSourceProjection
    case compoundMutationUnsupported
    case unavailable
    case staleInput
}

/// ORIGINAL serialized source formats. A locator is never converted merely to
/// fit this carrier: in particular, TextLocator cannot retain ActionTextRef's
/// catalog/data revisions. The provider still owns source-currentness checks.
public enum AnyTorahQuoteSourceEncoding: String, Sendable, Equatable {
    case pinkhaSourceQuotePayload
    case otzariaTextLocator
    case otzariaActionTextRef
}

/// Closed ORIGINAL native writing-direction spellings. This explicit captured
/// DATA is never inferred from an opaque source payload or an annotation UUID.
public enum AnyTorahQuoteDirection: String, Sendable, Equatable {
    case natural, leftToRight, rightToLeft
}

/// Existing annotation identity and original opaque bytes. Construction does
/// not register an alias, allocate a UUID, or prove an external source exists.
public struct AnyTorahQuoteAnnotationCapture: Sendable, Equatable {
    public let identityNamespace: String
    public let annotationUUID: String
    public let originalEnvelope: Data
    public let originalAliases: Data?
    public let originalCloudKitRecord: Data?

    public init(identityNamespace: String, annotationUUID: String,
                originalEnvelope: Data, originalAliases: Data? = nil,
                originalCloudKitRecord: Data? = nil) throws {
        guard AnyTorahQuoteWire.text(identityNamespace, maximum: 1024),
              AnyTorahQuoteWire.uuid(annotationUUID), !originalEnvelope.isEmpty else {
            throw AnyTorahQuoteError.invalidSourceCapture
        }
        guard originalEnvelope.count <= AnyTorahQuoteContract.maximumSourceBytes,
              (originalAliases?.count ?? 0) <= AnyTorahQuoteContract.maximumSourceBytes,
              (originalCloudKitRecord?.count ?? 0) <= AnyTorahQuoteContract.maximumSourceBytes else {
            throw AnyTorahQuoteError.sourceLimit
        }
        self.identityNamespace = identityNamespace; self.annotationUUID = annotationUUID
        self.originalEnvelope = originalEnvelope; self.originalAliases = originalAliases
        self.originalCloudKitRecord = originalCloudKitRecord
    }

    public static func == (lhs: Self, rhs: Self) -> Bool {
        AnyTorahQuoteWire.exact(lhs.identityNamespace, rhs.identityNamespace)
            && AnyTorahQuoteWire.exact(lhs.annotationUUID, rhs.annotationUUID)
            && lhs.originalEnvelope == rhs.originalEnvelope
            && lhs.originalAliases == rhs.originalAliases
            && lhs.originalCloudKitRecord == rhs.originalCloudKitRecord
    }

    var nativeJSON: AnyJSON {
        .object(["IdentityNamespace": .string(identityNamespace),
                 "AnnotationUUID": .string(annotationUUID),
                 "OriginalEnvelope": AnyTorahQuoteWire.bytes(originalEnvelope),
                 "OriginalAliases": AnyTorahQuoteWire.bytes(originalAliases),
                 "OriginalCloudKitRecord": AnyTorahQuoteWire.bytes(originalCloudKitRecord)])
    }

    init(native value: AnyJSON) throws {
        try AnyTorahQuoteWire.fields(value, ["IdentityNamespace", "AnnotationUUID", "OriginalEnvelope",
                                              "OriginalAliases", "OriginalCloudKitRecord"])
        try self.init(identityNamespace: value.requireString("IdentityNamespace"),
                      annotationUUID: value.requireString("AnnotationUUID"),
                      originalEnvelope: AnyTorahQuoteWire.requiredBytes(value["OriginalEnvelope"],
                          maximum: AnyTorahQuoteContract.maximumSourceBytes),
                      originalAliases: AnyTorahQuoteWire.optionalBytes(value["OriginalAliases"],
                          maximum: AnyTorahQuoteContract.maximumSourceBytes),
                      originalCloudKitRecord: AnyTorahQuoteWire.optionalBytes(value["OriginalCloudKitRecord"],
                          maximum: AnyTorahQuoteContract.maximumSourceBytes))
    }
}

/// A bounded capture of ORIGINAL source bytes. Source snapshot hashes, editor
/// revisions and provider catalog/data revisions retain their separate domains.
/// Native signs these captured bytes; it does not attest corpus currentness.
public struct AnyTorahQuoteSourceCapture: Sendable, Equatable {
    public let providerID: String
    /// Unknown future encodings can be retained in a read entry. They cannot
    /// be submitted by the typed insertion initializer or silently projected.
    public let encoding: String
    public var knownEncoding: AnyTorahQuoteSourceEncoding? { .init(rawValue: encoding) }
    public let originalCarrier: Data
    public let originalAnchorCapture: Data?
    public let originalProviderRevision: Data?
    /// Quote-only references leave this nil; an annotation UUID is never minted.
    public let annotation: AnyTorahQuoteAnnotationCapture?

    public init(providerID: String, encoding: AnyTorahQuoteSourceEncoding,
                originalCarrier: Data, originalAnchorCapture: Data? = nil,
                originalProviderRevision: Data? = nil,
                annotation: AnyTorahQuoteAnnotationCapture? = nil) throws {
        try self.init(providerID: providerID, retainedEncoding: encoding.rawValue,
                      originalCarrier: originalCarrier, originalAnchorCapture: originalAnchorCapture,
                      originalProviderRevision: originalProviderRevision, annotation: annotation)
    }

    private init(providerID: String, retainedEncoding: String, originalCarrier: Data,
                 originalAnchorCapture: Data?, originalProviderRevision: Data?,
                 annotation: AnyTorahQuoteAnnotationCapture?) throws {
        guard originalCarrier.count <= AnyTorahQuoteContract.maximumSourceBytes else {
            throw AnyTorahQuoteError.sourceLimit
        }
        guard AnyTorahQuoteWire.text(providerID, maximum: 256),
              AnyTorahQuoteWire.text(retainedEncoding, maximum: 128),
              !originalCarrier.isEmpty, String(data: originalCarrier, encoding: .utf8) != nil else {
            throw AnyTorahQuoteError.invalidSourceCapture
        }
        var remaining = AnyTorahQuoteContract.maximumSourceBytes
        func charge(_ count: Int) throws {
            guard count <= remaining else { throw AnyTorahQuoteError.sourceLimit }
            remaining -= count
        }
        try charge(providerID.utf8.count); try charge(originalCarrier.count)
        try charge(originalAnchorCapture?.count ?? 0); try charge(originalProviderRevision?.count ?? 0)
        if let annotation {
            try charge(annotation.identityNamespace.utf8.count); try charge(annotation.annotationUUID.utf8.count)
            try charge(annotation.originalEnvelope.count); try charge(annotation.originalAliases?.count ?? 0)
            try charge(annotation.originalCloudKitRecord?.count ?? 0)
        }
        self.providerID = providerID; self.encoding = retainedEncoding
        self.originalCarrier = originalCarrier; self.originalAnchorCapture = originalAnchorCapture
        self.originalProviderRevision = originalProviderRevision; self.annotation = annotation
    }

    public static func == (lhs: Self, rhs: Self) -> Bool {
        AnyTorahQuoteWire.exact(lhs.providerID, rhs.providerID)
            && AnyTorahQuoteWire.exact(lhs.encoding, rhs.encoding)
            && lhs.originalCarrier == rhs.originalCarrier
            && lhs.originalAnchorCapture == rhs.originalAnchorCapture
            && lhs.originalProviderRevision == rhs.originalProviderRevision
            && lhs.annotation == rhs.annotation
    }

    /// DATA only, using the original native source-capture field names. Opaque
    /// provider bytes remain base64 bytes; their JSON is never re-encoded here.
    public var nativeJSON: AnyJSON {
        .object(["Contract": .string(AnyTorahQuoteContract.sourceCapture),
                 "ProviderID": .string(providerID), "Encoding": .string(encoding),
                 "OriginalCarrier": AnyTorahQuoteWire.bytes(originalCarrier),
                 "OriginalAnchorCapture": AnyTorahQuoteWire.bytes(originalAnchorCapture),
                 "OriginalProviderRevision": AnyTorahQuoteWire.bytes(originalProviderRevision),
                 "Annotation": annotation?.nativeJSON ?? .null])
    }

    /// Validates DATA shape only. Read authorization and signed native proof are
    /// supplied by the original bound transport/owner, never by this initializer.
    public init(native value: AnyJSON) throws {
        try AnyTorahQuoteWire.fields(value, ["Contract", "ProviderID", "Encoding", "OriginalCarrier",
            "OriginalAnchorCapture", "OriginalProviderRevision", "Annotation"])
        guard value["Contract"]?.string == AnyTorahQuoteContract.sourceCapture else {
            throw AnyTorahQuoteError.unsupportedContract
        }
        let annotation: AnyTorahQuoteAnnotationCapture?
        if value["Annotation"] == .null { annotation = nil }
        else { annotation = try .init(native: value["Annotation"] ?? .null) }
        try self.init(providerID: value.requireString("ProviderID"), retainedEncoding: value.requireString("Encoding"),
                      originalCarrier: AnyTorahQuoteWire.requiredBytes(value["OriginalCarrier"],
                          maximum: AnyTorahQuoteContract.maximumSourceBytes),
                      originalAnchorCapture: AnyTorahQuoteWire.optionalBytes(value["OriginalAnchorCapture"],
                          maximum: AnyTorahQuoteContract.maximumSourceBytes),
                      originalProviderRevision: AnyTorahQuoteWire.optionalBytes(value["OriginalProviderRevision"],
                          maximum: AnyTorahQuoteContract.maximumSourceBytes), annotation: annotation)
    }
}

public enum AnyTorahQuoteTargetState: String, Sendable, Equatable {
    case active, inactive, permanent
    case notApplied = "not-applied"
}

/// The same original whole-group statuses. A historical signed record and a
/// current provisional outcome are separate observations, not remote ACKs.
public enum AnyTorahQuoteOutcomeStatus: String, Sendable, Equatable {
    case appliedProvisionally = "applied-provisionally"
    case conflict, pending
    case permanentTombstone = "permanent-tombstone"
}

public struct AnyTorahQuoteOutcome: Sendable {
    public let changeID: String
    public let status: AnyTorahQuoteOutcomeStatus
    public let code: String
    public let related: [String]
    public let original: AnyJSON

    public init(native value: AnyJSON) throws {
        try AnyTorahQuoteWire.fields(value, ["ChangeID", "Status", "Code", "Related"])
        changeID = try AnyTorahQuoteWire.identity(value.requireString("ChangeID"))
        guard let status = value["Status"]?.string.flatMap(AnyTorahQuoteOutcomeStatus.init(rawValue:)) else {
            throw AnyTorahQuoteError.invalidNativeResponse
        }
        self.status = status
        code = try value.requireString("Code")
        guard AnyTorahQuoteWire.text(code, maximum: 1024, required: false) else {
            throw AnyTorahQuoteError.invalidNativeResponse
        }
        related = try AnyTorahQuoteWire.identities(value["Related"], maximum: 256)
        original = value
    }
}

/// A signed compound effect decoded as DATA. Its original 64-hex operation,
/// native CID and resolved birth identity never become a canonical claim ID.
public struct AnyTorahQuoteEffect: Sendable {
    public let operationID, inputSHA256, changeID, creator, aclHeadID: String
    public let birthOrdinal: Int
    public let finalBlockID: String
    public let quoteUTF8: Data
    public let quoteDirection: AnyTorahQuoteDirection
    public let source: AnyTorahQuoteSourceCapture
    public let sourceCaptureBytes: Data
    public let sourceSHA256: String
    public let currentOutcome: AnyTorahQuoteOutcome
    public let currentTargetState: AnyTorahQuoteTargetState
    public let original: AnyJSON

    public init(native value: AnyJSON) throws {
        try AnyTorahQuoteWire.fields(value, ["OperationID", "InputSHA256", "ChangeID", "Creator", "ACLHeadID",
            "BirthOrdinal", "FinalBlockID", "QuoteUTF8", "QuoteDirection", "Source", "SourceCaptureBytes", "SourceSHA256",
            "CurrentOutcome", "CurrentTargetState"])
        operationID = try AnyTorahQuoteWire.digest(value.requireString("OperationID"))
        inputSHA256 = try AnyTorahQuoteWire.digest(value.requireString("InputSHA256"))
        changeID = try AnyTorahQuoteWire.identity(value.requireString("ChangeID"))
        creator = try AnyTorahQuoteWire.identity(value.requireString("Creator"))
        aclHeadID = try AnyTorahQuoteWire.identity(value.requireString("ACLHeadID"))
        guard value["BirthOrdinal"]?.integer == 0 else { throw AnyTorahQuoteError.invalidNativeResponse }
        birthOrdinal = 0
        finalBlockID = try AnyTorahQuoteWire.identity(value.requireString("FinalBlockID"))
        quoteUTF8 = try AnyTorahQuoteWire.requiredBytes(value["QuoteUTF8"],
            maximum: AnyTorahQuoteContract.maximumQuoteBytes)
        guard !quoteUTF8.isEmpty, !quoteUTF8.contains(0), String(data: quoteUTF8, encoding: .utf8) != nil else {
            throw AnyTorahQuoteError.invalidNativeResponse
        }
        guard let direction = value["QuoteDirection"]?.string.flatMap(AnyTorahQuoteDirection.init(rawValue:)) else {
            throw AnyTorahQuoteError.invalidNativeResponse
        }
        quoteDirection = direction
        source = try .init(native: value["Source"] ?? .null)
        // This is the original native serialized source capture, not a Swift
        // re-encoding. Go JSON escaping and nil byte vectors remain intact.
        sourceCaptureBytes = try AnyTorahQuoteWire.requiredBytes(value["SourceCaptureBytes"], maximum: 128 << 10)
        sourceSHA256 = try AnyTorahQuoteWire.digest(value.requireString("SourceSHA256"))
        guard AnyContentDigest.sha256(sourceCaptureBytes) == sourceSHA256,
              let sourceValue = try? JSONDecoder().decode(AnyJSON.self, from: sourceCaptureBytes),
              try AnyTorahQuoteSourceCapture(native: sourceValue) == source else {
            throw AnyTorahQuoteError.invalidNativeResponse
        }
        currentOutcome = try .init(native: value["CurrentOutcome"] ?? .null)
        guard AnyTorahQuoteWire.exact(currentOutcome.changeID, changeID),
              let state = value["CurrentTargetState"]?.string.flatMap(AnyTorahQuoteTargetState.init(rawValue:)) else {
            throw AnyTorahQuoteError.invalidNativeResponse
        }
        currentTargetState = state
        original = value
    }
}

/// Complete native closure DATA. Host admission additionally reuses the
/// original structural Editor parser and joins each effect's current outcome
/// and resolved target to that very Editor before exposing any live link.
public struct AnyTorahQuoteNativeRead: Sendable {
    public let editor: AnyJSON
    public let effects: [AnyTorahQuoteEffect]
    public let original: AnyJSON

    public init(native value: AnyJSON) throws {
        try AnyTorahQuoteWire.fields(value, ["Contract", "Editor", "Effects", "CompleteOperationClosureVerified"])
        guard value["Contract"]?.string == AnyTorahQuoteContract.contract else {
            throw AnyTorahQuoteError.unsupportedContract
        }
        guard value["CompleteOperationClosureVerified"]?.bool == true,
              let editor = value["Editor"], editor.object != nil else {
            throw AnyTorahQuoteError.incompleteClosure
        }
        self.editor = editor
        let values: [AnyJSON]
        if value["Effects"] == .null { values = [] }
        else if let array = value["Effects"]?.array { values = array }
        else { throw AnyTorahQuoteError.incompleteClosure }
        guard values.count <= AnyTorahQuoteContract.maximumEffects else { throw AnyTorahQuoteError.incompleteClosure }
        effects = try values.map(AnyTorahQuoteEffect.init(native:))
        guard Set(effects.map { Data($0.changeID.utf8) }).count == effects.count else {
            throw AnyTorahQuoteError.incompleteClosure
        }
        original = value
    }
}

private enum AnyTorahQuoteWire {
    static func exact(_ lhs: String, _ rhs: String) -> Bool { lhs.utf8.elementsEqual(rhs.utf8) }
    static func text(_ value: String, maximum: Int, required: Bool = true) -> Bool {
        (!required || !value.isEmpty) && value.utf8.count <= maximum && !value.utf8.contains(0)
    }
    static func identity(_ value: String) throws -> String {
        guard text(value, maximum: 1024) else { throw AnyTorahQuoteError.invalidNativeResponse }
        return value
    }
    static func digest(_ value: String) throws -> String {
        guard value.utf8.count == 64,
              value.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }) else {
            throw AnyTorahQuoteError.invalidNativeResponse
        }
        return value
    }
    static func fields(_ value: AnyJSON, _ names: Set<String>) throws {
        guard let fields = value.object, Set(fields.keys) == names else {
            throw AnyTorahQuoteError.invalidNativeResponse
        }
    }
    static func bytes(_ value: Data?) -> AnyJSON { value.map { .string($0.base64EncodedString()) } ?? .null }
    static func optionalBytes(_ value: AnyJSON?, maximum: Int) throws -> Data? {
        if value == .null { return nil }
        return try requiredBytes(value, maximum: maximum)
    }
    static func requiredBytes(_ value: AnyJSON?, maximum: Int) throws -> Data {
        guard let encoded = value?.string, encoded.utf8.count <= 4 * ((maximum + 2) / 3),
              let bytes = Data(base64Encoded: encoded), bytes.count <= maximum,
              bytes.base64EncodedString() == encoded else { throw AnyTorahQuoteError.invalidNativeResponse }
        return bytes
    }
    static func identities(_ value: AnyJSON?, maximum: Int) throws -> [String] {
        if value == .null { return [] }
        guard let items = value?.array, items.count <= maximum else { throw AnyTorahQuoteError.invalidNativeResponse }
        return try items.map {
            guard let text = $0.string else { throw AnyTorahQuoteError.invalidNativeResponse }
            return try identity(text)
        }
    }
    static func uuid(_ value: String) -> Bool {
        let bytes = Array(value.utf8)
        guard bytes.count == 36 else { return false }
        return bytes.enumerated().allSatisfy { index, byte in
            if [8,13,18,23].contains(index) { return byte == 45 }
            return (48...57).contains(byte) || (65...70).contains(byte) || (97...102).contains(byte)
        }
    }
}
