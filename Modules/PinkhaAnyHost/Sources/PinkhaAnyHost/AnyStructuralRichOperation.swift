import Foundation
import PinkhaAnyEngine
import PinkhaAnyIntegration

/// Additive admission over the original complete quote-aware window. The
/// native Group, Store, journal and first-envelope worker remain original v2.
public enum AnyStructuralRichContract {
    public static let contract = "pinkha-structural-editor-complete-rich-v1"
    static let proposalRole = "complete-rich"
    static let observationRoles: Set<String> = ["complete-rich/prepare", "complete-rich/commit", "complete-rich/status"]
}

public enum AnyStructuralRichOperationKind: String, CaseIterable, Sendable, Equatable {
    case setInline = "set-inline", setStyle = "set-style", insert, move, remove
}

public enum AnyStructuralRichBlockType: String, CaseIterable, Sendable, Equatable {
    case paragraph, heading, listItem = "list_item", checkListItem = "check_list_item", quote, code, divider
}

public enum AnyStructuralRichPlacement: String, Sendable {
    case before, after, firstChild = "first-child", lastChild = "last-child"
}

/// Closed operation DATA, never a native Group or a writer lease. In particular
/// a source range is not a displayed editor/selection range. Native capture
/// repeats validation against the authoritative raw row and complete window.
public struct AnyStructuralRichOperation: Sendable {
    public let kind: AnyStructuralRichOperationKind
    public let original: AnyJSON

    public static func setInline(blockID: String, sourceInlineMarkdown: String,
                                 sourceRangeUTF16: NSRange,
                                 replacementInlineMarkdown: String) throws -> Self {
        guard sourceRangeUTF16.location != NSNotFound else {
            throw AnyStructuralEditorError.unsupportedSelection("raw-source UTF16 range")
        }
        return try make(.setInline, payload: .object([
            "BlockID": .string(blockID), "SourceInlineMarkdown": .string(sourceInlineMarkdown),
            "SourceStartUTF16": .integer(Int64(sourceRangeUTF16.location)),
            "SourceLengthUTF16": .integer(Int64(sourceRangeUTF16.length)),
            "ReplacementInlineMarkdown": .string(replacementInlineMarkdown)
        ]))
    }

    /// Null removes only an explicitly named known key. Existing unknown style
    /// fields are retained by native field-specific capture. Native admission
    /// also checks the final type and requires explicit incompatible-key removal.
    public static func setStyle(blockID: String, type: AnyStructuralRichBlockType? = nil,
                                patch: [String: AnyJSON]) throws -> Self {
        try make(.setStyle, payload: .object([
            "BlockID": .string(blockID), "Type": type.map { .string($0.rawValue) } ?? .null,
            "Patch": .object(patch)
        ]))
    }

    public static func insert(relativeTo targetID: String, placement: AnyStructuralRichPlacement,
                              type: AnyStructuralRichBlockType, inlineMarkdown: String = "",
                              style: [String: AnyJSON] = [:]) throws -> Self {
        try make(.insert, payload: .object([
            "TargetID": .string(targetID), "Placement": .string(placement.rawValue),
            "Type": .string(type.rawValue), "InlineMarkdown": .string(inlineMarkdown),
            "Style": .object(style)
        ]))
    }

    public static func move(blockID: String, relativeTo targetID: String,
                            placement: AnyStructuralRichPlacement) throws -> Self {
        try make(.move, payload: .object([
            "BlockID": .string(blockID), "TargetID": .string(targetID),
            "Placement": .string(placement.rawValue)
        ]))
    }

    public static func remove(blockID: String) throws -> Self {
        try make(.remove, payload: .object(["BlockID": .string(blockID)]))
    }

    private static func make(_ kind: AnyStructuralRichOperationKind, payload: AnyJSON) throws -> Self {
        var fields: [String: AnyJSON] = ["Kind": .string(kind.rawValue)]
        for key in ["Inline", "Style", "Insert", "Move", "Remove"] { fields[key] = .null }
        fields[variant(kind)] = payload
        return try .init(validating: .object(fields))
    }

    static func variant(_ kind: AnyStructuralRichOperationKind) -> String {
        switch kind {
        case .setInline: "Inline"
        case .setStyle: "Style"
        case .insert: "Insert"
        case .move: "Move"
        case .remove: "Remove"
        }
    }

    var payload: AnyJSON { original[Self.variant(kind)]! }

    init(validating value: AnyJSON) throws {
        guard let fields = value.object,
              Set(fields.keys) == Set(["Kind", "Inline", "Style", "Insert", "Move", "Remove"]),
              let raw = value["Kind"]?.string, let kind = AnyStructuralRichOperationKind(rawValue: raw),
              let payload = value[Self.variant(kind)], payload.object != nil,
              ["Inline", "Style", "Insert", "Move", "Remove"].allSatisfy({
                  $0 == Self.variant(kind) || value[$0] == .null
              }) else { throw AnyStructuralEditorError.invalidContract("closed rich operation") }
        let keys: Set<String>
        switch kind {
        case .setInline:
            keys = ["BlockID", "SourceInlineMarkdown", "SourceStartUTF16", "SourceLengthUTF16", "ReplacementInlineMarkdown"]
        case .setStyle: keys = ["BlockID", "Type", "Patch"]
        case .insert: keys = ["TargetID", "Placement", "Type", "InlineMarkdown", "Style"]
        case .move: keys = ["BlockID", "TargetID", "Placement"]
        case .remove: keys = ["BlockID"]
        }
        guard Set(payload.object!.keys) == keys else {
            throw AnyStructuralEditorError.invalidContract("rich operation payload")
        }
        for key in ["BlockID", "TargetID"] where keys.contains(key) {
            _ = try AnyStructuralContract.id(payload.requireString(key))
        }
        if keys.contains("Placement") {
            guard let raw = payload["Placement"]?.string,
                  AnyStructuralRichPlacement(rawValue: raw) != nil else {
                throw AnyStructuralEditorError.invalidContract("rich native placement")
            }
        }
        switch kind {
        case .setInline:
            let source = try payload.requireString("SourceInlineMarkdown")
            let replacement = try payload.requireString("ReplacementInlineMarkdown")
            try Self.requireInlineSource(source); try Self.requireInlineSource(replacement)
            guard let start = payload["SourceStartUTF16"]?.integer,
                  let length = payload["SourceLengthUTF16"]?.integer,
                  start >= 0, length >= 0, start <= 65_536, length <= 65_536 else {
                throw AnyStructuralEditorError.unsupportedSelection("raw-source UTF16 range")
            }
            let units = Array(source.utf16), offset = Int(start), count = Int(length)
            guard offset <= units.count, count <= units.count - offset,
                  Self.scalarBoundary(offset, units: units), Self.scalarBoundary(offset + count, units: units) else {
                throw AnyStructuralEditorError.unsupportedSelection("raw-source Unicode scalar boundary")
            }
            let result = String(decoding: Array(units[..<offset]) + Array(replacement.utf16)
                + Array(units[(offset + count)...]), as: UTF16.self)
            try Self.requireInlineSource(result)
        case .setStyle:
            if payload["Type"] != .null {
                guard let type = payload["Type"]?.string, AnyStructuralRichBlockType(rawValue: type) != nil else {
                    throw AnyStructuralEditorError.invalidContract("rich native block type")
                }
            }
            guard let patch = payload["Patch"]?.object,
                  !patch.isEmpty || payload["Type"] != .null else {
                throw AnyStructuralEditorError.invalidContract("empty rich style operation")
            }
            try Self.validateStyle(patch, allowNull: true)
        case .insert:
            guard let raw = payload["Type"]?.string, let type = AnyStructuralRichBlockType(rawValue: raw),
                  let style = payload["Style"]?.object else {
                throw AnyStructuralEditorError.invalidContract("rich birth data")
            }
            let source = try payload.requireString("InlineMarkdown")
            try Self.requireInlineSource(source)
            guard type != .divider || source.isEmpty else {
                throw AnyStructuralEditorError.unsupportedSelection("divider cannot discard text")
            }
            try Self.validateStyle(style, allowNull: false)
        case .move:
            guard !AnyStructuralContract.exact(try payload.requireString("BlockID"),
                                               try payload.requireString("TargetID")) else {
                throw AnyStructuralEditorError.unsupportedSelection("self move")
            }
        case .remove: break
        }
        self.kind = kind; original = value
    }

    private static func requireInlineSource(_ value: String) throws {
        guard value.utf8.count <= 65_536, !value.utf8.contains(0),
              !value.lowercased().contains("pinkha-anchor:") else {
            throw AnyStructuralEditorError.unsupportedSelection("unsupported or reserved rich source")
        }
    }

    private static func scalarBoundary(_ offset: Int, units: [UInt16]) -> Bool {
        offset == 0 || offset == units.count || !(0xDC00...0xDFFF).contains(units[offset])
    }

    private static func validateStyle(_ fields: [String: AnyJSON], allowNull: Bool) throws {
        for (key, value) in fields {
            guard ["level", "ordered", "number", "checked", "lang", "pinkhaWritingDirection",
                   "pinkhaTextAlignment", "pinkhaAlignmentWasExplicit"].contains(key) else {
                throw AnyStructuralEditorError.invalidContract("unknown rich style patch key")
            }
            if value == .null {
                guard allowNull else { throw AnyStructuralEditorError.invalidContract("null birth style") }
                continue
            }
            let valid: Bool
            switch key {
            case "level": valid = value.integer.map { (1...6).contains($0) } ?? false
            case "number": valid = value.integer.map { (1...2_147_483_647).contains($0) } ?? false
            case "ordered", "checked", "pinkhaAlignmentWasExplicit": valid = value.bool != nil
            case "lang": valid = value.string.map { $0.utf8.count <= 64 && !$0.utf8.contains(0) } ?? false
            case "pinkhaWritingDirection": valid = value.string.flatMap(AnyWritingDirection.init(rawValue:)) != nil
            case "pinkhaTextAlignment": valid = value.string.flatMap(AnyTextAlignment.init(rawValue:)) != nil
            default: valid = false
            }
            guard valid else { throw AnyStructuralEditorError.invalidContract("rich style scalar") }
        }
    }
}

/// A complete immutable capture request. The read is a comparison input, not
/// authorization. Capture uses the current native complete window independently.
public struct AnyStructuralRichCaptureRequest: Sendable {
    public let request: AnyJSON
    public let operation: AnyStructuralRichOperation
    public let operationID: String

    public init(read: AnyTorahQuoteRead, objectID: String, operation: AnyStructuralRichOperation,
                operationID: String? = nil) throws {
        guard read.editor.original["ObjectID"]?.string.map({ AnyStructuralContract.exact($0, objectID) }) == true else {
            throw AnyStructuralEditorError.wrongScope
        }
        let payload = operation.payload
        for key in ["BlockID", "TargetID"] {
            if let id = payload[key]?.string, read.editor.block(id) == nil {
                throw AnyStructuralEditorError.wrongScope
            }
        }
        if operation.kind == .setInline {
            guard let id = payload["BlockID"]?.string, let block = read.editor.block(id),
                  let source = payload["SourceInlineMarkdown"]?.string,
                  AnyStructuralContract.exact(block.rawText, source) else {
                throw AnyStructuralEditorError.staleInput
            }
        }
        if operation.kind == .remove {
            let id = try payload.requireString("BlockID")
            guard read.editor.blocks.count > 1,
                  !read.editor.blocks.contains(where: { AnyStructuralContract.exact($0.parentID, id) }) else {
                throw AnyStructuralEditorError.unsupportedSelection("remove requires a nonfinal leaf")
            }
        }
        try self.init(validating: .object([
            "Contract": .string(AnyStructuralRichContract.contract), "ObjectID": .string(objectID),
            "EpochCID": .string(read.editor.epochCID),
            "OperationID": .string(operationID ?? AnyStructuralContract.newOperation()),
            "ExpectedProjectionSHA256": .string(read.editor.projectionSHA256),
            "ExpectedNativeParents": .array(read.editor.frontier.map(AnyJSON.string)),
            "Operation": operation.original
        ]))
    }

    init(validating value: AnyJSON) throws {
        guard let fields = value.object,
              Set(fields.keys) == Set(["Contract", "ObjectID", "EpochCID", "OperationID",
                                       "ExpectedProjectionSHA256", "ExpectedNativeParents", "Operation"]),
              value["Contract"]?.string == AnyStructuralRichContract.contract,
              let operation = value["Operation"] else {
            throw AnyStructuralEditorError.invalidContract("rich capture request")
        }
        _ = try AnyStructuralContract.id(value.requireString("ObjectID"))
        _ = try AnyStructuralContract.id(value.requireString("EpochCID"))
        _ = try AnyStructuralContract.digest(value.requireString("ExpectedProjectionSHA256"))
        operationID = try AnyStructuralContract.digest(value.requireString("OperationID"))
        let parents = try AnyStructuralContract.strings(value["ExpectedNativeParents"], maximum: 32, allowEmpty: false)
        guard !parents.isEmpty, Set(parents.map(AnyStructuralContract.key)).count == parents.count else {
            throw AnyStructuralEditorError.invalidContract("rich native frontier")
        }
        self.operation = try .init(validating: operation); request = value
    }
}

/// The six new native declarations are separate from the old complete-window
/// declarations and from actual Apple/UI qualification evidence.
public struct AnyStructuralRichCapabilities: Sendable {
    public let serviceAvailable: Bool
    public let runtimeQualified: Bool
    public let activated: Bool
    public let operations: [AnyStructuralRichOperationKind]
    public let semanticMarkerEditing: Bool
    public let original: AnyJSON
    let complete: AnyStructuralCompleteWindowCapabilities

    /// A declaration from the attached native runtime. This value itself is
    /// never a writer lease or evidence of an executed application test.
    public var mutationQualified: Bool {
        serviceAvailable && runtimeQualified && activated && complete.serviceAvailable &&
        complete.quoteReadServiceAvailable && complete.originalRuntimeQualified &&
        complete.keyboardActivated && complete.runtimeQualified && complete.activated
    }

    init(_ value: AnyJSON) throws {
        complete = try .init(value)
        guard value["completeRichContract"]?.string == AnyStructuralRichContract.contract,
              let available = value["completeRichServiceAvailable"]?.bool,
              let qualified = value["completeRichRuntimeQualified"]?.bool,
              let activated = value["completeRichActivated"]?.bool,
              value["completeRichSemanticMarkerEditing"]?.bool == false,
              let values = value["completeRichOperations"]?.array,
              values.count == AnyStructuralRichOperationKind.allCases.count else {
            throw AnyStructuralEditorError.unavailable
        }
        let operations = try values.map { value -> AnyStructuralRichOperationKind in
            guard let raw = value.string, let operation = AnyStructuralRichOperationKind(rawValue: raw) else {
                throw AnyStructuralEditorError.unavailable
            }
            return operation
        }
        guard Set(operations.map(\.rawValue)) == Set(AnyStructuralRichOperationKind.allCases.map(\.rawValue)) else {
            throw AnyStructuralEditorError.unavailable
        }
        serviceAvailable = available; runtimeQualified = qualified; self.activated = activated
        self.operations = operations; semanticMarkerEditing = false; original = value
    }

    func requireService() throws {
        try complete.requireService()
        guard serviceAvailable else { throw AnyStructuralEditorError.unavailable }
    }

    func requireMutation() throws {
        try requireService(); try complete.requireMutation()
        guard runtimeQualified, activated else { throw AnyStructuralEditorError.unqualifiedRuntime }
    }
}

public struct AnyStructuralRichRetainedInput: Sendable {
    public let operationID: String
    public let request: AnyJSON
    public let proposal: AnyJSON?
    public let state: String
    public let nativeObservations: [AnyJSON]
}

public struct AnyStructuralRichOperationObservation: Sendable {
    public let operationID: String
    public let receipt: AnyJSON?
    public let historicalChangeID: String?
    public let phase: AnyStructuralCompleteOperationPhase
    public let current: AnyTorahQuoteRead?
    public let outcome: AnyJSON?
    /// A native identifier only. No caret/display offset is inferred from the
    /// raw source operation or invented for a captured native birth/removal.
    public let focusID: String?
    public let nativeFailure: AnyJSON?
    public let currentReadError: (any Error)?
}

extension AnyStructuralRichContract {
    /// Existing journal schema and immutable entry validation stay shared. This
    /// branch admits only the new kind; it cannot adopt an old-mode intention.
    static func validateJournalEntry(_ entry: AnyStructuralJournalEntry, workspace: AnyTorahWorkspace) throws {
        let request = try AnyStructuralRichCaptureRequest(validating: entry.request)
        guard entry.kind == contract, request.operationID == entry.operationID,
              entry.request["ObjectID"]?.string.map({ AnyStructuralContract.exact($0, entry.objectID) }) == true,
              entry.inputs.keys.allSatisfy({ $0 == proposalRole }),
              entry.observations.allSatisfy({ observationRoles.contains($0.role) }),
              !["verified-provisional", "conflict"].contains(entry.state) || entry.inputs[proposalRole] != nil else {
            throw AnyStructuralEditorError.journalUnavailable
        }
        if let proposal = entry.inputs[proposalRole] {
            guard let fields = proposal.object,
                  Set(fields.keys) == Set(["Contract", "Request", "Input", "FocusID", "FocusBirth",
                                          "CurrentStoreWriterCheckedAtCapture", "CurrentWriterLeaseGranted"]),
                  proposal["Contract"]?.string == contract,
                  let echoed = proposal["Request"], try AnyStructuralContract.same(echoed, entry.request),
                  proposal["CurrentStoreWriterCheckedAtCapture"]?.bool == true,
                  proposal["CurrentWriterLeaseGranted"]?.bool == false,
                  proposal["FocusID"]?.string != nil,
                  proposal["FocusBirth"] == .null || proposal["FocusBirth"]?.integer == 0,
                  let outer = proposal["Input"], let outerFields = outer.object,
                  Set(outerFields.keys) == Set(["Contract", "Operation", "Input"]),
                  outer["Contract"]?.string == contract,
                  let operation = outer["Operation"], try AnyStructuralContract.same(operation, request.operation.original),
                  let input = outer["Input"], input["Contract"]?.string == AnyStructuralContract.service,
                  input["EpochCID"] == entry.request["EpochCID"], input["Group"]?["Epoch"] == input["EpochCID"],
                  input["ExpectedProjectionSHA256"] == entry.request["ExpectedProjectionSHA256"],
                  let parents = input["ExpectedNativeParents"], let requested = entry.request["ExpectedNativeParents"],
                  try AnyStructuralContract.same(parents, requested) else {
                throw AnyStructuralEditorError.journalUnavailable
            }
            let binding = try AnyStructuralBinding(input["Binding"] ?? .null, lowerCase: false)
            try binding.require(workspace: workspace, objectID: entry.objectID, operationID: entry.operationID)
        }
    }
}
