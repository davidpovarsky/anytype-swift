import Foundation
import PinkhaAnyEngine
import PinkhaAnyIntegration

/// One original ANY raw table-source replacement. This contract does not
/// expose Heart cells, row/column topology, or a Swift Markdown serializer.
public enum AnyStructuralTableSourceContract {
    public static let contract = "pinkha-complete-table-source-v1"
    static let journalKind = "pinkha-complete-table-source-journal-v1"
    static let proposalRole = "complete-table"
    static let roles: Set<String> = ["complete-table/prepare", "complete-table/commit", "complete-table/status"]
}

public struct AnyStructuralTableSourceOperation: Sendable {
    public let blockID: String
    public let sourceMarkdown: String
    public let replacementMarkdown: String
    public let original: AnyJSON

    public init(blockID: String, sourceMarkdown: String, replacementMarkdown: String) throws {
        try self.init(validating: .object(["Kind": .string("replace-source"), "BlockID": .string(blockID),
            "SourceMarkdown": .string(sourceMarkdown), "ReplacementMarkdown": .string(replacementMarkdown)]))
    }

    init(validating value: AnyJSON) throws {
        try AnyStructuralTableRelationContract.keys(value, ["Kind", "BlockID", "SourceMarkdown", "ReplacementMarkdown"])
        guard value["Kind"]?.string == "replace-source" else {
            throw AnyStructuralEditorError.invalidContract("table source operation")
        }
        blockID = try AnyStructuralContract.id(value.requireString("BlockID"))
        sourceMarkdown = try value.requireString("SourceMarkdown")
        replacementMarkdown = try value.requireString("ReplacementMarkdown")
        guard sourceMarkdown.utf8.count <= 65_536, replacementMarkdown.utf8.count <= 65_536,
              !sourceMarkdown.utf8.contains(0), !replacementMarkdown.utf8.contains(0) else {
            throw AnyStructuralEditorError.invalidContract("bounded raw table source")
        }
        _ = try AnyHostCanonical.bytes(value, maximumBytes: 262_144)
        // Native ANY, not this DTO, classifies the original table form and
        // checks encoded native-value size, markers, lineage and complete fold.
        original = value
    }
}

public struct AnyStructuralTableSourceCapture: Sendable {
    public let operation: AnyStructuralTableSourceOperation
    public let operationID: String
    public let request: AnyJSON

    public init(read: AnyTorahQuoteRead, objectID: String, operation: AnyStructuralTableSourceOperation,
                operationID: String? = nil) throws {
        guard read.editor.original["ObjectID"]?.string.map({ AnyStructuralContract.exact($0, objectID) }) == true,
              let block = read.editor.block(operation.blockID), block.type == "table",
              AnyStructuralContract.exact(block.rawText, operation.sourceMarkdown),
              !read.editor.blocks.contains(where: { AnyStructuralContract.exact($0.parentID, block.id) }) else {
            throw AnyStructuralEditorError.staleInput
        }
        try self.init(validating: AnyStructuralTableRelationContract.capture(contract: AnyStructuralTableSourceContract.contract,
            read: read, objectID: objectID, operationID: operationID, operation: operation.original))
    }

    init(validating value: AnyJSON) throws {
        try AnyStructuralTableRelationContract.validateCapture(value, contract: AnyStructuralTableSourceContract.contract)
        operation = try .init(validating: value["Operation"] ?? .null)
        operationID = try value.requireString("OperationID"); request = value
    }
}

/// Exact native proposal DATA. The opaque Group remains native-owned and is
/// never recaptured or reconstructed from a newer read during recovery.
public struct AnyStructuralTableSourceInput: Sendable {
    public let original: AnyJSON
    public let nativeGroupInput: AnyJSON
    public let operation: AnyStructuralTableSourceOperation

    init(_ value: AnyJSON, request: AnyStructuralTableSourceCapture, workspace: AnyTorahWorkspace,
         storeID: String? = nil) throws {
        try AnyStructuralTableRelationContract.keys(value, ["Contract", "Operation", "Input"])
        guard value["Contract"]?.string == AnyStructuralTableSourceContract.contract,
              let operation = value["Operation"], try AnyStructuralContract.same(operation, request.operation.original),
              let input = value["Input"] else { throw AnyStructuralEditorError.staleInput }
        try AnyStructuralTableRelationContract.keys(input, ["Contract", "Binding", "EpochCID", "SeedActivationCID",
            "ExpectedSeedSHA256", "ExpectedProjectionSHA256", "ExpectedNativeParents", "Group"])
        guard input["Contract"]?.string == AnyStructuralContract.service,
              input["EpochCID"] == request.request["EpochCID"],
              input["ExpectedProjectionSHA256"] == request.request["ExpectedProjectionSHA256"],
              let parents = input["ExpectedNativeParents"], let capturedParents = request.request["ExpectedNativeParents"],
              try AnyStructuralContract.same(parents, capturedParents), let group = input["Group"] else {
            throw AnyStructuralEditorError.staleInput
        }
        _ = try AnyStructuralContract.id(input.requireString("SeedActivationCID"))
        _ = try AnyStructuralContract.digest(input.requireString("ExpectedSeedSHA256"))
        try AnyStructuralBinding(input["Binding"] ?? .null, lowerCase: false).require(workspace: workspace,
            objectID: request.request.requireString("ObjectID"), operationID: request.operationID, storeID: storeID)
        try AnyStructuralTableRelationContract.keys(group, ["Epoch", "InverseOf", "Kind", "Guards", "Writes", "Births", "Consumes", "Moves"])
        let guards = try AnyStructuralContract.items(group["Guards"], maximum: 1)
        let writes = try AnyStructuralContract.items(group["Writes"], maximum: 1)
        guard group["Epoch"] == input["EpochCID"], group["Kind"]?.string == "edit", group["InverseOf"]?.string == "",
              guards.count == 1, writes.count == 1,
              try AnyStructuralContract.items(group["Births"], maximum: 0).isEmpty,
              try AnyStructuralContract.items(group["Consumes"], maximum: 0).isEmpty,
              try AnyStructuralContract.items(group["Moves"], maximum: 0).isEmpty,
              guards[0]["ID"]?.string.map({ AnyStructuralContract.exact($0, request.operation.blockID) }) == true,
              guards[0]["Whole"]?.bool == true,
              writes[0]["ID"]?.string.map({ AnyStructuralContract.exact($0, request.operation.blockID) }) == true,
              writes[0]["Present"]?.bool == true else {
            throw AnyStructuralEditorError.invalidContract("one native whole-row table edit")
        }
        try AnyStructuralTableRelationContract.keys(guards[0], ["ID", "StateWriter", "Whole", "Fields"])
        try AnyStructuralTableRelationContract.keys(writes[0], ["ID", "Field", "Present", "Value"])
        _ = try AnyStructuralContract.id(guards[0].requireString("StateWriter"))
        _ = try AnyStructuralTableRelationContract.bytes(writes[0]["Value"], maximum: 65_536)
        let fields = try AnyStructuralContract.items(guards[0]["Fields"], maximum: 128)
        var names = Set<String>()
        for field in fields {
            try AnyStructuralTableRelationContract.keys(field, ["Name", "Writer", "Present", "Value"])
            let name = try AnyStructuralContract.id(field.requireString("Name"))
            guard names.insert(AnyStructuralContract.key(name)).inserted, let present = field["Present"]?.bool,
                  let writer = field["Writer"]?.string else { throw AnyStructuralEditorError.invalidContract("native table guard") }
            if !writer.isEmpty { _ = try AnyStructuralContract.id(writer) }
            if field["Value"] != .null { _ = try AnyStructuralTableRelationContract.bytes(field["Value"], maximum: 65_536) }
            else if present { throw AnyStructuralEditorError.invalidContract("present table guard value") }
        }
        let writeField = try writes[0].requireString("Field")
        guard names.contains(AnyStructuralContract.key(writeField)) else {
            throw AnyStructuralEditorError.invalidContract("unguarded table write")
        }
        _ = try AnyHostCanonical.bytes(group, maximumBytes: 262_144)
        _ = try AnyHostCanonical.bytes(value, maximumBytes: 1 << 20)
        self.operation = request.operation; nativeGroupInput = input; original = value
    }
}

public struct AnyStructuralTableSourceProposal: Sendable {
    public let input: AnyStructuralTableSourceInput
    public let focusID: String
    public let original: AnyJSON

    init(_ value: AnyJSON, capture: AnyStructuralTableSourceCapture, workspace: AnyTorahWorkspace,
         storeID: String? = nil) throws {
        try AnyStructuralTableRelationContract.keys(value, ["Contract", "Request", "Input", "FocusID",
            "CurrentStoreWriterCheckedAtCapture", "CurrentWriterLeaseGranted"])
        guard value["Contract"]?.string == AnyStructuralTableSourceContract.contract,
              let echoed = value["Request"], try AnyStructuralContract.same(echoed, capture.request),
              value["CurrentStoreWriterCheckedAtCapture"]?.bool == true,
              value["CurrentWriterLeaseGranted"]?.bool == false,
              value["FocusID"]?.string.map({ AnyStructuralContract.exact($0, capture.operation.blockID) }) == true else {
            throw AnyStructuralEditorError.staleInput
        }
        input = try .init(value["Input"] ?? .null, request: capture, workspace: workspace, storeID: storeID)
        focusID = capture.operation.blockID; original = value
    }
}

public struct AnyStructuralTableSourceCapabilities: Sendable {
    public let serviceAvailable, runtimeQualified, activated: Bool
    public let cellEditing = false, rowColumnEditing = false, heartTopologyEditing = false
    public let original: AnyJSON
    public var mutationQualified: Bool {
        serviceAvailable && runtimeQualified && activated && original["runtimeQualified"]?.bool == true &&
            original["keyboardActivated"]?.bool == true
    }

    init(_ value: AnyJSON) throws {
        try AnyTorahQuoteServiceCapabilities.requireRead(value)
        guard value["completeTableSourceContract"]?.string == AnyStructuralTableSourceContract.contract,
              value["completeTableSourceOperations"] == .array([.string("replace-source")]),
              value["completeTableSourceWritableForms"] == .array([.string("any-markdown-table-v1")]),
              let service = value["completeTableSourceServiceAvailable"]?.bool,
              let qualified = value["completeTableSourceRuntimeQualified"]?.bool,
              let activated = value["completeTableSourceActivated"]?.bool,
              value["completeTableSourceCellEditing"]?.bool == false,
              value["completeTableSourceRowColumnEditing"]?.bool == false,
              value["completeTableSourceHeartTopologyEditing"]?.bool == false else {
            throw AnyStructuralEditorError.unavailable
        }
        serviceAvailable = service; runtimeQualified = qualified; self.activated = activated; original = value
    }
    func requireService() throws {
        guard serviceAvailable else { throw AnyStructuralEditorError.unavailable }
    }
    func requireMutation() throws {
        try requireService()
        guard mutationQualified else { throw AnyStructuralEditorError.unqualifiedRuntime }
    }
}

public struct AnyStructuralTableSourceRetainedInput: Sendable {
    public let operationID: String
    public let capture: AnyStructuralTableSourceCapture
    public let proposal: AnyStructuralTableSourceProposal?
    public let state: String
    public let nativeObservations: [AnyJSON]
}

public struct AnyStructuralTableSourceObservation: Sendable {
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

/// Closed A/C journal helpers, sharing the original protected chain. Forecast
/// DATA is used only to measure capacity; no forecast is retained as evidence.
enum AnyStructuralTableRelationContract {
    static func keys(_ value: AnyJSON, _ expected: Set<String>) throws {
        guard let fields = value.object, Set(fields.keys) == expected else {
            throw AnyStructuralEditorError.invalidContract("closed table/relation fields")
        }
    }
    static func bytes(_ value: AnyJSON?, maximum: Int) throws -> Data {
        guard let raw = value?.string, let data = Data(base64Encoded: raw),
              data.count <= maximum, data.base64EncodedString() == raw else {
            throw AnyStructuralEditorError.invalidContract("exact native comparison bytes")
        }
        return data
    }
    static func capture(contract: String, read: AnyTorahQuoteRead, objectID: String,
                        operationID: String?, operation: AnyJSON) -> AnyJSON {
        .object(["Contract": .string(contract), "ObjectID": .string(objectID), "EpochCID": .string(read.editor.epochCID),
            "OperationID": .string(operationID ?? AnyStructuralContract.newOperation()),
            "ExpectedProjectionSHA256": .string(read.editor.projectionSHA256),
            "ExpectedNativeParents": .array(read.editor.frontier.map(AnyJSON.string)), "Operation": operation])
    }
    static func validateCapture(_ value: AnyJSON, contract: String) throws {
        try keys(value, ["Contract", "ObjectID", "EpochCID", "OperationID", "ExpectedProjectionSHA256", "ExpectedNativeParents", "Operation"])
        guard value["Contract"]?.string == contract else { throw AnyStructuralEditorError.invalidContract("capture contract") }
        _ = try AnyStructuralContract.id(value.requireString("ObjectID"))
        _ = try AnyStructuralContract.id(value.requireString("EpochCID"))
        _ = try AnyStructuralContract.digest(value.requireString("OperationID"))
        _ = try AnyStructuralContract.digest(value.requireString("ExpectedProjectionSHA256"))
        _ = try parents(value["ExpectedNativeParents"])
        _ = try AnyHostCanonical.bytes(value, maximumBytes: 1 << 20)
    }
    static func parents(_ value: AnyJSON?) throws -> [String] {
        guard value?.array != nil else { throw AnyStructuralEditorError.invalidContract("nonnull native frontier") }
        let result = try AnyStructuralContract.strings(value, maximum: 32, allowEmpty: false)
        guard !result.isEmpty, zip(result, result.dropFirst()).allSatisfy({ $0.0.utf8.lexicographicallyPrecedes($0.1.utf8) }) else {
            throw AnyStructuralEditorError.invalidContract("ordered unique native frontier")
        }
        return result
    }

    static func isJournalKind(_ kind: String) -> Bool {
        kind == AnyStructuralTableSourceContract.journalKind || kind == AnyStructuralRelationValueContract.journalKind
    }
    static func proposalRole(_ kind: String) -> String {
        kind == AnyStructuralRelationValueContract.journalKind ? AnyStructuralRelationValueContract.proposalRole : AnyStructuralTableSourceContract.proposalRole
    }
    static func roles(_ kind: String) -> Set<String> {
        kind == AnyStructuralRelationValueContract.journalKind ? AnyStructuralRelationValueContract.roles : AnyStructuralTableSourceContract.roles
    }
    static func prefix(_ kind: String) -> String {
        kind == AnyStructuralRelationValueContract.journalKind ? "relation-value/" : "complete-table/"
    }

    static func boundInput(_ entry: AnyStructuralJournalEntry, workspace: AnyTorahWorkspace, storeID: String? = nil) throws -> AnyJSON {
        guard isJournalKind(entry.kind), let proposal = entry.inputs[proposalRole(entry.kind)] else {
            throw AnyStructuralEditorError.unresolvedOperation
        }
        if entry.kind == AnyStructuralRelationValueContract.journalKind {
            let capture = try AnyStructuralRelationValueCapture(validating: entry.request)
            return try AnyStructuralRelationValueProposal(proposal, capture: capture, workspace: workspace, storeID: storeID).input.original
        }
        let capture = try AnyStructuralTableSourceCapture(validating: entry.request)
        return try AnyStructuralTableSourceProposal(proposal, capture: capture, workspace: workspace, storeID: storeID).input.original
    }
    static func validateJournalEntry(_ entry: AnyStructuralJournalEntry, workspace: AnyTorahWorkspace) throws {
        guard isJournalKind(entry.kind), entry.request["ObjectID"]?.string.map({ AnyStructuralContract.exact($0, entry.objectID) }) == true,
              entry.request["OperationID"]?.string == entry.operationID,
              entry.inputs.keys.allSatisfy({ $0 == proposalRole(entry.kind) ||
                  (entry.kind == AnyStructuralRelationValueContract.journalKind && $0 == AnyStructuralRelationValueContract.readbackRole) }),
              entry.observations.allSatisfy({ roles(entry.kind).contains($0.role) }),
              !["verified-provisional", "conflict"].contains(entry.state) || entry.inputs[proposalRole(entry.kind)] != nil else {
            throw AnyStructuralEditorError.journalUnavailable
        }
        if entry.kind == AnyStructuralRelationValueContract.journalKind {
            _ = try AnyStructuralRelationValueCapture(validating: entry.request)
        } else { _ = try AnyStructuralTableSourceCapture(validating: entry.request) }
        if entry.inputs[proposalRole(entry.kind)] != nil { _ = try boundInput(entry, workspace: workspace) }
        if let proof = entry.inputs[AnyStructuralRelationValueContract.readbackRole] {
            try validateRelationReadback(proof, entry: entry, workspace: workspace)
        }
        if entry.kind == AnyStructuralRelationValueContract.journalKind && entry.state == "verified-provisional" &&
            entry.inputs[AnyStructuralRelationValueContract.readbackRole] == nil { throw AnyStructuralEditorError.journalUnavailable }
    }

    static func tableRecord(_ value: AnyJSON, input: AnyJSON) throws -> AnyJSON? {
        try keys(value, ["Contract", "Record"])
        guard value["Contract"]?.string == AnyStructuralTableSourceContract.contract else {
            throw AnyStructuralEditorError.invalidContract("table result contract")
        }
        if value["Record"] == .null { return nil }
        guard let record = value["Record"], let native = input["Input"] else { throw AnyStructuralEditorError.staleInput }
        try recordFields(record, native: native, grammar: AnyStructuralContract.grammar)
        let ids = try AnyStructuralContract.strings(record["NativeRecordIDs"], maximum: 1, allowEmpty: false)
        guard ids.count == 1, ids[0].utf8.elementsEqual(try record.requireString("ChangeID").utf8) else {
            throw AnyStructuralEditorError.invalidContract("table signed root record")
        }
        return record
    }
    static func relationRecord(_ value: AnyJSON, input: AnyJSON) throws -> AnyJSON? {
        try keys(value, ["Contract", "Record"])
        guard value["Contract"]?.string == AnyStructuralRelationValueContract.contract else {
            throw AnyStructuralEditorError.invalidContract("relation result contract")
        }
        if value["Record"] == .null { return nil }
        guard let record = value["Record"] else { throw AnyStructuralEditorError.invalidContract("relation record") }
        try recordFields(record, native: input, grammar: AnyStructuralRelationValueContract.contract)
        let ids = try AnyStructuralContract.strings(record["NativeRecordIDs"], maximum: 1, allowEmpty: false)
        guard ids.count == 1, let object = input["Binding"]?["ObjectID"]?.string,
              AnyStructuralContract.exact(ids[0], object) else {
            throw AnyStructuralEditorError.invalidContract("original objects record identity")
        }
        return record
    }
    static func recordFields(_ record: AnyJSON, native: AnyJSON, grammar: String) throws {
        try keys(record, ["Contract", "Grammar", "Binding", "EpochCID", "SeedActivationCID", "SeedSHA256",
            "ExpectedProjectionSHA256", "ChangeID", "RawSHA256", "PayloadSHA256", "NativeParents", "NativeRecordIDs",
            "State", "NativeRecordObserved", "CurrentWriterCheckedAtAdmission", "CandidateSemanticsCheckedAtAdmission",
            "CurrentWriterLeaseGranted", "ProjectionQualified", "GlobalConflictAcceptanceFinal"])
        guard record["Contract"]?.string == AnyStructuralContract.service, record["Grammar"]?.string == grammar,
              let binding = record["Binding"], let expectedBinding = native["Binding"],
              try AnyStructuralContract.same(binding, expectedBinding),
              record["EpochCID"] == native["EpochCID"], record["SeedActivationCID"] == native["SeedActivationCID"],
              record["SeedSHA256"] == native["ExpectedSeedSHA256"],
              record["ExpectedProjectionSHA256"] == native["ExpectedProjectionSHA256"],
              let actualParents = record["NativeParents"], let expectedParents = native["ExpectedNativeParents"],
              try AnyStructuralContract.same(actualParents, expectedParents),
              let state = record["State"]?.string, ["prepared", "stored-awaiting-current-read", "obsolete", "outcome-pending"].contains(state),
              record["NativeRecordObserved"]?.bool != nil, record["CurrentWriterCheckedAtAdmission"]?.bool != nil,
              record["CandidateSemanticsCheckedAtAdmission"]?.bool != nil,
              record["CurrentWriterLeaseGranted"]?.bool == false, record["ProjectionQualified"]?.bool == false,
              record["GlobalConflictAcceptanceFinal"]?.bool == false else {
            throw AnyStructuralEditorError.invalidContract("immutable native table/relation receipt")
        }
        _ = try parents(actualParents)
        _ = try AnyStructuralContract.id(record.requireString("ChangeID"))
        _ = try AnyStructuralContract.digest(record.requireString("RawSHA256"))
        _ = try AnyStructuralContract.digest(record.requireString("PayloadSHA256"))
    }

    static func capacityEntry(_ original: AnyStructuralJournalEntry, workspace: AnyTorahWorkspace,
                              additionalAcknowledgements: Int) throws -> AnyStructuralJournalEntry {
        var value = original
        try validateJournalEntry(value, workspace: workspace)
        guard value.inputs[proposalRole(value.kind)] != nil else {
            guard additionalAcknowledgements == 0 else { throw AnyStructuralEditorError.unresolvedOperation }
            return value
        }
        let outer = try boundInput(value, workspace: workspace)
        let relation = value.kind == AnyStructuralRelationValueContract.journalKind
        let native = relation ? outer : (outer["Input"] ?? .null)
        guard let binding = native["Binding"] else { throw AnyStructuralEditorError.staleInput }
        // 1024 is the original native identity byte bound; six-byte JSON
        // escapes bound every admitted UTF-8 spelling. Table creates no birth.
        let identity: AnyJSON = .string(String(repeating: "\u{1}", count: 1024))
        let digest: AnyJSON = .string(String(repeating: "f", count: 64))
        let record: AnyJSON = .object(["Contract": .string(AnyStructuralContract.service),
            "Grammar": .string(relation ? AnyStructuralRelationValueContract.contract : AnyStructuralContract.grammar),
            "Binding": binding, "EpochCID": native["EpochCID"] ?? .null, "SeedActivationCID": native["SeedActivationCID"] ?? .null,
            "SeedSHA256": native["ExpectedSeedSHA256"] ?? .null, "ExpectedProjectionSHA256": native["ExpectedProjectionSHA256"] ?? .null,
            "ChangeID": identity, "RawSHA256": digest, "PayloadSHA256": digest, "NativeParents": native["ExpectedNativeParents"] ?? .null,
            "NativeRecordIDs": .array([relation ? .string(value.objectID) : identity]), "State": .string("stored-awaiting-current-read"),
            "NativeRecordObserved": .bool(false), "CurrentWriterCheckedAtAdmission": .bool(false),
            "CandidateSemanticsCheckedAtAdmission": .bool(false), "CurrentWriterLeaseGranted": .bool(false),
            "ProjectionQualified": .bool(false), "GlobalConflictAcceptanceFinal": .bool(false)])
        let envelope: AnyJSON = .object(["contract": .string(AnyStructuralContract.transport), "error": .null,
            "result": .object(["Contract": .string(relation ? AnyStructuralRelationValueContract.contract : AnyStructuralTableSourceContract.contract), "Record": record])])
        value.observations += Array(repeating: .init(role: prefix(value.kind) + "prepare", body: envelope), count: additionalAcknowledgements)
        return value
    }
}
