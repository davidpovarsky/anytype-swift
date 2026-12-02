import Foundation
import Crypto
import PinkhaAnyEngine
import PinkhaAnyIntegration

public enum AnyStructuralEditorError: Error, Sendable, Equatable {
    case unavailable, unqualifiedRuntime, wrongScope, staleInput, invalidContract(String)
    case unsupportedSelection(String), unresolvedOperation, journalUnavailable, journalFull
    case native(String), sessionClosed
}

public enum AnyStructuralContract {
    public static let transport = "pinkha-structural-editor-http-v1"
    public static let service = "pinkha-structural-editor-service-v2"
    public static let activation = "pinkha-structural-record-service-v1"
    public static let discovery = "pinkha-structural-editor-discovery-v1"
    public static let keyboard = "pinkha-structural-keyboard-capture-v1"
    public static let grammar = "pinkha-structural-editor-v2"

    static func exact(_ a: String, _ b: String) -> Bool { a.utf8.elementsEqual(b.utf8) }
    static func same(_ a: AnyJSON, _ b: AnyJSON) throws -> Bool {
        try AnyHostCanonical.bytes(a, maximumBytes: 16 << 20) == AnyHostCanonical.bytes(b, maximumBytes: 16 << 20)
    }
    static func id(_ value: String) throws -> String {
        guard !value.isEmpty, value.utf8.count <= 1024, !value.utf8.contains(0) else {
            throw AnyStructuralEditorError.invalidContract("native identity")
        }
        return value
    }
    static func digest(_ value: String) throws -> String {
        guard value.utf8.count == 64,
              value.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }) else {
            throw AnyStructuralEditorError.invalidContract("digest")
        }
        return value
    }
    static func strings(_ value: AnyJSON?, maximum: Int, allowEmpty: Bool = true) throws -> [String] {
        // The original Go contract encodes nil slices as null.
        if value == .null { return [] }
        guard let values = value?.array, values.count <= maximum,
              values.allSatisfy({ $0.string != nil }), allowEmpty || !values.isEmpty else {
            throw AnyStructuralEditorError.invalidContract("string vector")
        }
        return try values.map { try id($0.string!) }
    }
    static func items(_ value: AnyJSON?, maximum: Int) throws -> [AnyJSON] {
        if value == .null { return [] }
        guard let items = value?.array, items.count <= maximum else {
            throw AnyStructuralEditorError.invalidContract("bounded vector")
        }
        return items
    }
    static func key(_ value: String) -> String { Data(value.utf8).base64EncodedString() }
    static func newOperation() -> String {
        SHA256.hash(data: Data(UUID().uuidString.utf8)).map { String(format: "%02x", $0) }.joined()
    }
}

public struct AnyStructuralBinding: Sendable {
    public let storeID: String
    public let accountID: String
    public let spaceID: String
    public let objectID: String
    public let operationID: String

    init(_ value: AnyJSON, lowerCase: Bool, allowNoOperation: Bool = false) throws {
        let keys = lowerCase ? ["storeId","accountId","spaceId","objectId","operationId"] :
                               ["StoreID","AccountID","SpaceID","ObjectID","OperationID"]
        guard let fields = value.object, Set(fields.keys) == Set(keys) else {
            throw AnyStructuralEditorError.invalidContract("complete native binding")
        }
        storeID = try AnyStructuralContract.digest(value.requireString(keys[0]))
        accountID = try AnyStructuralContract.id(value.requireString(keys[1]))
        spaceID = try AnyStructuralContract.id(value.requireString(keys[2]))
        objectID = try AnyStructuralContract.id(value.requireString(keys[3]))
        operationID = try value.requireString(keys[4])
        if !allowNoOperation || !operationID.isEmpty { _ = try AnyStructuralContract.digest(operationID) }
    }

    func require(workspace: AnyTorahWorkspace, objectID: String, operationID: String? = nil,
                 storeID: String? = nil) throws {
        guard AnyStructuralContract.exact(accountID, workspace.accountID),
              AnyStructuralContract.exact(spaceID, workspace.spaceID),
              AnyStructuralContract.exact(self.objectID, objectID),
              operationID.map({ AnyStructuralContract.exact(self.operationID, $0) }) ?? true,
              storeID.map({ AnyStructuralContract.exact(self.storeID, $0) }) ?? true else {
            throw AnyStructuralEditorError.wrongScope
        }
    }

    func json(operation: String, lowerCase: Bool) -> AnyJSON {
        let keys = lowerCase ? ["storeId","accountId","spaceId","objectId","operationId"] :
                               ["StoreID","AccountID","SpaceID","ObjectID","OperationID"]
        return .object(Dictionary(uniqueKeysWithValues: zip(keys, [storeID,accountID,spaceID,objectID,operation]).map {
            ($0.0, AnyJSON.string($0.1))
        }))
    }
}

public struct AnyStructuralBlock: Sendable {
    public let id, originID, birthCID, stateWriter: String
    public let type, parentID, position, rawText, displayText, contentSHA256: String
    public let editable, literal: Bool
    public let canonicalContent: Data
    public let marks: [AnyJSON]
    public let original: AnyJSON

    init(_ value: AnyJSON) throws {
        id = try AnyStructuralContract.id(value.requireString("ID"))
        originID = try AnyStructuralContract.id(value.requireString("OriginID"))
        birthCID = try AnyStructuralContract.id(value.requireString("BirthCID"))
        stateWriter = try AnyStructuralContract.id(value.requireString("StateWriter"))
        type = try value.requireString("Type"); parentID = try value.requireString("ParentID")
        position = try AnyStructuralContract.id(value.requireString("Position"))
        rawText = try value.requireString("RawText"); displayText = try value.requireString("DisplayText")
        contentSHA256 = try AnyStructuralContract.digest(value.requireString("ContentSHA256"))
        guard let editable = value["Editable"]?.bool, let literal = value["Literal"]?.bool,
              rawText.utf8.count <= 65_536, displayText.utf8.count <= 65_536,
              let encoded = value["CanonicalContent"]?.string,
              let content = Data(base64Encoded: encoded), content.count <= 1 << 20,
              content.base64EncodedString() == encoded,
              AnyStructuralContract.exact(contentSHA256,
                SHA256.hash(data: content).map { String(format: "%02x", $0) }.joined()) else {
            throw AnyStructuralEditorError.invalidContract("derived block")
        }
        self.editable = editable; self.literal = literal; self.canonicalContent = content
        marks = try AnyStructuralContract.items(value["Marks"], maximum: 1024)
        original = value
    }

    /// Rich/marked content stays readable and retained. The initial native
    /// keyboard proposal refuses an operation it cannot preserve losslessly.
    public var supportsPlainKeyboard: Bool {
        editable && marks.isEmpty && AnyStructuralContract.exact(rawText, displayText)
            && ["paragraph","heading","list_item","check_list_item","quote","code"].contains(type)
    }
}

/// Closed read-only grammar selection. Ordinary structural callers retain the
/// exact original v2 decoder; only the explicit compound service can admit its
/// new grammar, through the SAME canonical/block/style decoder below.
enum AnyStructuralReadGrammar {
    case originalV2, torahQuoteV1
    var wire: String {
        switch self {
        case .originalV2: AnyStructuralContract.grammar
        case .torahQuoteV1: AnyTorahQuoteContract.contract
        }
    }
}

public struct AnyStructuralRead: Sendable {
    public let epochCID, seedCID, seedSHA256, projectionSHA256, historySHA256: String
    public let frontier: [String]
    public let blocks: [AnyStructuralBlock]
    public let outcomes: [AnyJSON]
    public let original: AnyJSON
    public let provisional = true

    init(_ value: AnyJSON, workspace: AnyTorahWorkspace, objectID: String, expectedEpoch: String? = nil) throws {
        try self.init(value, workspace: workspace, objectID: objectID,
                      expectedEpoch: expectedEpoch, admittedGrammar: .originalV2)
    }

    init(_ value: AnyJSON, workspace: AnyTorahWorkspace, objectID: String,
         expectedEpoch: String?, admittedGrammar: AnyStructuralReadGrammar) throws {
        guard value["Contract"]?.string == AnyStructuralContract.service,
              value["Grammar"]?.string == admittedGrammar.wire,
              value["Dataset"]?.string == "editor_blocks",
              value["SpaceID"]?.string.map({ AnyStructuralContract.exact($0, workspace.spaceID) }) == true,
              value["ObjectID"]?.string.map({ AnyStructuralContract.exact($0, objectID) }) == true,
              value["CurrentSignedFrontierVerified"]?.bool == true,
              value["WholeGroupSemanticsVerified"]?.bool == true,
              value["AtomicallyPublished"]?.bool == true, value["Provisional"]?.bool == true,
              value["CurrentWriterLeaseGranted"]?.bool == false,
              let add = value["LocalAddSeq"]?.integer, add >= 0,
              let apply = value["LocalApplySeq"]?.integer, apply >= 0 else {
            throw AnyStructuralEditorError.invalidContract("complete provisional native read")
        }
        epochCID = try AnyStructuralContract.id(value.requireString("EpochCID"))
        seedCID = try AnyStructuralContract.id(value.requireString("SeedActivationCID"))
        seedSHA256 = try AnyStructuralContract.digest(value.requireString("SeedSHA256"))
        projectionSHA256 = try AnyStructuralContract.digest(value.requireString("ProjectionSHA256"))
        historySHA256 = try AnyStructuralContract.digest(value.requireString("HistorySHA256"))
        if let expectedEpoch, !AnyStructuralContract.exact(epochCID, expectedEpoch) {
            throw AnyStructuralEditorError.staleInput
        }
        frontier = try AnyStructuralContract.strings(value["NativeFrontier"], maximum: 32, allowEmpty: false)
        guard !frontier.isEmpty, Set(frontier.map(AnyStructuralContract.key)).count == frontier.count else {
            throw AnyStructuralEditorError.invalidContract("frontier identity")
        }
        blocks = try AnyStructuralContract.items(value["Blocks"], maximum: 2048).map(AnyStructuralBlock.init)
        guard Set(blocks.map { AnyStructuralContract.key($0.id) }).count == blocks.count else {
            throw AnyStructuralEditorError.invalidContract("duplicate native block")
        }
        outcomes = try AnyStructuralContract.items(value["Outcomes"], maximum: 256)
        original = value
    }

    public func block(_ id: String) -> AnyStructuralBlock? {
        blocks.first { AnyStructuralContract.exact($0.id, id) }
    }

    public func outcome(_ changeID: String) throws -> AnyJSON? {
        let matches = outcomes.filter { $0["ChangeID"]?.string.map { AnyStructuralContract.exact($0, changeID) } == true }
        guard matches.count <= 1 else { throw AnyStructuralEditorError.invalidContract("duplicate outcome") }
        return matches.first
    }
}

public struct AnyStructuralNativeEnvelope: Sendable {
    public let result: AnyJSON?
    public let failure: AnyJSON?
    init(_ value: AnyJSON) throws {
        guard let fields = value.object, Set(fields.keys) == ["contract","result","error"],
              value["contract"]?.string == AnyStructuralContract.transport else {
            throw AnyStructuralEditorError.invalidContract("bound response envelope")
        }
        result = value["result"] == .null ? nil : value["result"]
        failure = value["error"] == .null ? nil : value["error"]
        if let failure {
            guard failure["kind"]?.string != nil, failure["message"]?.string != nil else {
                throw AnyStructuralEditorError.invalidContract("native failure")
            }
        }
    }
    func requireResult() throws -> AnyJSON {
        guard failure == nil, let result else {
            throw AnyStructuralEditorError.native(failure?["kind"]?.string ?? "missing result")
        }
        return result
    }
}

public enum AnyStructuralKeyboardAction: String, Sendable, Equatable { case edit, returnKey = "return", backspace }

/// Captured visible input, tied to one native projection and one mounted draft
/// revision. Surrogate/IME validation happens before dispatch; native capture
/// repeats scalar, current projection and whole-row admission independently.
public struct AnyStructuralKeyboardInput: Sendable {
    public let request: AnyJSON
    public let operationID: String
    public let draftRevision: UInt64
    public let blockID: String
    public init(read: AnyStructuralRead, objectID: String, blockID: String,
                action: AnyStructuralKeyboardAction, draft: String, selection: NSRange,
                previousDraft: String? = nil, revision: UInt64, isComposing: Bool) throws {
        guard !isComposing, let block = read.block(blockID), block.supportsPlainKeyboard,
              draft.utf8.count <= 65_536, revision < UInt64(Int64.max) else {
            throw AnyStructuralEditorError.unsupportedSelection("composition or unsupported source")
        }
        _ = try AnyInlineMarkdown(literal: draft).sourceRange(for: selection)
        operationID = AnyStructuralContract.newOperation(); draftRevision = revision; self.blockID = blockID
        var previous: AnyStructuralBlock?
        if action == .backspace {
            guard selection.location == 0, selection.length == 0,
                  let index = read.blocks.firstIndex(where: { AnyStructuralContract.exact($0.id, blockID) }), index > 0 else {
                throw AnyStructuralEditorError.unsupportedSelection("first block boundary")
            }
            previous = read.blocks[index-1]
        }
        let priorText = previousDraft ?? previous?.rawText ?? ""
        guard priorText.utf8.count <= 65_536 else { throw AnyEngineError.readLimit }
        if block.type != "code" {
            func requireLiteral(_ value: String) throws {
                let projected = AnyInlineMarkdown(value)
                guard projected.isEditable, AnyStructuralContract.exact(projected.display, value) else {
                    throw AnyStructuralEditorError.unsupportedSelection("rich inline source requires a preserving adapter")
                }
            }
            try requireLiteral(draft)
            if action == .backspace { try requireLiteral(priorText + draft) }
            if action == .returnKey {
                guard let range = Range(selection, in: draft) else { throw AnyStructuralEditorError.staleInput }
                try requireLiteral(String(draft[..<range.lowerBound]))
                try requireLiteral(String(draft[range.upperBound...]))
            }
        }
        request = .object([
            "Contract": .string(AnyStructuralContract.keyboard), "ObjectID": .string(objectID),
            "EpochCID": .string(read.epochCID), "OperationID": .string(operationID),
            "Action": .string(action.rawValue), "ExpectedProjectionSHA256": .string(read.projectionSHA256),
            "ExpectedNativeParents": .array(read.frontier.map(AnyJSON.string)),
            "BlockID": .string(block.id), "StateWriter": .string(block.stateWriter),
            "ContentSHA256": .string(block.contentSHA256), "RawText": .string(block.rawText),
            "DraftText": .string(draft), "SelectionUTF16": .integer(Int64(selection.location)),
            "SelectionLengthUTF16": .integer(Int64(selection.length)),
            "PreviousID": .string(previous?.id ?? ""), "PreviousStateWriter": .string(previous?.stateWriter ?? ""),
            "PreviousContentSHA256": .string(previous?.contentSHA256 ?? ""),
            "PreviousRawText": .string(previous?.rawText ?? ""), "PreviousDraftText": .string(priorText)
        ])
    }
}

public extension AnyStructuralKeyboardInput {
    /// A signed applied outcome is historical evidence. Clearing a visible
    /// draft additionally requires this exact captured text in the fresh read.
    static func matchesReadback(_ read: AnyStructuralRead, request: AnyJSON,
                                focusID: String?) throws -> Bool {
        let id = try request.requireString("BlockID")
        let text = try request.requireString("DraftText")
        guard request["Contract"]?.string == AnyStructuralContract.keyboard,
              request["EpochCID"]?.string == read.epochCID,
              let action = request["Action"]?.string.flatMap(AnyStructuralKeyboardAction.init(rawValue:)) else {
            throw AnyStructuralEditorError.invalidContract("keyboard readback request")
        }
        switch action {
        case .edit:
            return read.block(id).map {
                AnyStructuralContract.exact($0.rawText, text) && AnyStructuralContract.exact($0.displayText, text)
            } ?? false
        case .returnKey:
            guard let location = request["SelectionUTF16"]?.integer,
                  let length = request["SelectionLengthUTF16"]?.integer,
                  location >= 0, length >= 0, location <= Int64(text.utf16.count),
                  length <= Int64(text.utf16.count)-location else { return false }
            let range = NSRange(location: Int(location), length: Int(length))
            _ = try AnyInlineMarkdown(literal: text).sourceRange(for: range)
            guard let scalarRange = Range(range, in: text), let focusID, focusID != id,
                  let left = read.block(id), let right = read.block(focusID) else { return false }
            let expectedLeft = String(text[..<scalarRange.lowerBound]), expectedRight = String(text[scalarRange.upperBound...])
            return AnyStructuralContract.exact(left.rawText, expectedLeft) && AnyStructuralContract.exact(left.displayText, expectedLeft)
                && AnyStructuralContract.exact(right.rawText, expectedRight) && AnyStructuralContract.exact(right.displayText, expectedRight)
        case .backspace:
            let previousID = try request.requireString("PreviousID")
            let previous = try request.requireString("PreviousDraftText")
            guard focusID == previousID, read.block(id) == nil, let block = read.block(previousID) else { return false }
            return AnyStructuralContract.exact(block.rawText, previous + text)
                && AnyStructuralContract.exact(block.displayText, previous + text)
        }
    }
}
