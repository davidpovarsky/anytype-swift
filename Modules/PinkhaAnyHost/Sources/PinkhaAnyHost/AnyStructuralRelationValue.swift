import Foundation
import PinkhaAnyEngine
import PinkhaAnyIntegration

/// One synced native relation property's complete value. Definitions, target
/// liveness, reverse links, memberships and cross-object transactions remain
/// outside this contract. The original descriptor validator owns eligibility.
public enum AnyStructuralRelationValueContract {
    public static let contract = "pinkha-structural-relation-value-v1"
    static let journalKind = "pinkha-structural-relation-value-journal-v1"
    static let proposalRole = "relation-value"
    static let readbackRole = "relation-value-original-readback"
    static let roles: Set<String> = ["relation-value/prepare", "relation-value/commit", "relation-value/status"]
}

public struct AnyStructuralRelationValueOperation: Sendable {
    public let property: AnyNativePropertyKey
    public let values: [String]
    public let original: AnyJSON

    /// Ordered bare native references. Duplicates and an empty array are
    /// retained exactly; [] sets empty, never unsets the field. The native
    /// locked current definition supplies cardinality and URI validation.
    public init(property: AnyNativePropertyKey, values: [String]) throws {
        try self.init(validating: .object(["Kind": .string("set-relation-values"),
            "OwnerID": .string(property.ownerID), "PropertyID": .string(property.propertyID),
            "Values": .array(values.map(AnyJSON.string))]))
    }
    init(validating value: AnyJSON) throws {
        try AnyStructuralTableRelationContract.keys(value, ["Kind", "OwnerID", "PropertyID", "Values"])
        guard value["Kind"]?.string == "set-relation-values", let rows = value["Values"]?.array else {
            throw AnyStructuralEditorError.invalidContract("closed relation value operation")
        }
        property = try .init(ownerID: value.requireString("OwnerID"), propertyID: value.requireString("PropertyID"))
        guard property.ownerID != "any", [property.ownerID, property.propertyID].allSatisfy({
            !$0.isEmpty && $0.utf8.count <= 256 && !$0.contains(".") && !$0.utf8.contains(0)
        }) else { throw AnyStructuralEditorError.invalidContract("native relation property path") }
        values = try rows.map { row in
            guard let raw = row.string, raw.hasPrefix("any://"), raw.utf8.count > 6,
                  raw.utf8.count <= 65_536, !raw.utf8.contains(0) else {
                throw AnyStructuralEditorError.invalidContract("native relation reference")
            }
            return raw
        }
        _ = try AnyHostCanonical.bytes(.array(values.map(AnyJSON.string)), maximumBytes: 65_536)
        _ = try AnyHostCanonical.bytes(value, maximumBytes: 262_144)
        original = value
    }
}

/// Opaque native comparison DATA from the same locked capture, never a schema
/// or current-write authority supplied by Swift. In particular Items=null in
/// a native dynamic definition stays null; Swift never synthesizes Items.
public struct AnyStructuralRelationValueComparison: Sendable {
    public let objectRowSHA256, ownerKind, definitionSHA256: String
    public let definitionCanonicalJSON: Data
    public let definitionHeads: [String: [String]]
    public let valuePresent: Bool
    public let valueCanonical: Data?
    public let original: AnyJSON

    init(_ value: AnyJSON, objectID: String) throws {
        try AnyStructuralTableRelationContract.keys(value, ["ObjectRowSHA256", "OwnerKind", "DefinitionCanonicalJSON",
            "DefinitionSHA256", "DefinitionHeads", "ValuePresent", "ValueCanonical"])
        objectRowSHA256 = try AnyStructuralContract.digest(value.requireString("ObjectRowSHA256"))
        ownerKind = try value.requireString("OwnerKind")
        definitionSHA256 = try AnyStructuralContract.digest(value.requireString("DefinitionSHA256"))
        definitionCanonicalJSON = try AnyStructuralTableRelationContract.bytes(value["DefinitionCanonicalJSON"], maximum: 65_536)
        guard ["type", "collection"].contains(ownerKind), !definitionCanonicalJSON.isEmpty,
              AnyContentDigest.sha256(definitionCanonicalJSON) == definitionSHA256,
              try JSONDecoder().decode(AnyJSON.self, from: definitionCanonicalJSON).object != nil,
              let present = value["ValuePresent"]?.bool, let heads = value["DefinitionHeads"]?.object,
              heads.count <= 2048 else { throw AnyStructuralEditorError.invalidContract("native relation comparison") }
        valuePresent = present
        if present {
            let bytes = try AnyStructuralTableRelationContract.bytes(value["ValueCanonical"], maximum: 65_536)
            guard !bytes.isEmpty else { throw AnyStructuralEditorError.invalidContract("present relation comparison value") }
            valueCanonical = bytes
        } else {
            guard value["ValueCanonical"] == .null else { throw AnyStructuralEditorError.invalidContract("absent relation comparison value") }
            valueCanonical = nil
        }
        var parsed: [String: [String]] = [:]
        var logical = definitionCanonicalJSON.count + (valueCanonical?.count ?? 0)
        for (id, raw) in heads {
            _ = try AnyStructuralContract.id(id)
            guard !AnyStructuralContract.exact(id, objectID) else { throw AnyStructuralEditorError.wrongScope }
            let parents = try AnyStructuralTableRelationContract.parents(raw)
            logical += id.utf8.count + parents.reduce(0) { $0 + $1.utf8.count }
            guard logical <= 262_144 else { throw AnyStructuralEditorError.invalidContract("bounded definition closure") }
            parsed[id] = parents
        }
        definitionHeads = parsed; original = value
    }
}

/// C has no Group. The exact signed objects payload is derived by the original
/// native worker, using its original dataset DataVersion and locked definitions.
public struct AnyStructuralRelationValueInput: Sendable {
    public let binding: AnyStructuralBinding
    public let operation: AnyStructuralRelationValueOperation
    public let comparison: AnyStructuralRelationValueComparison
    public let original: AnyJSON

    init(_ value: AnyJSON, request: AnyStructuralRelationValueCapture, workspace: AnyTorahWorkspace,
         storeID: String? = nil) throws {
        try AnyStructuralTableRelationContract.keys(value, ["Contract", "Binding", "EpochCID", "SeedActivationCID",
            "ExpectedSeedSHA256", "ExpectedProjectionSHA256", "ExpectedNativeParents", "Operation", "Comparison"])
        guard value["Contract"]?.string == AnyStructuralRelationValueContract.contract,
              value["EpochCID"] == request.request["EpochCID"],
              value["ExpectedProjectionSHA256"] == request.request["ExpectedProjectionSHA256"],
              let parents = value["ExpectedNativeParents"], let expectedParents = request.request["ExpectedNativeParents"],
              try AnyStructuralContract.same(parents, expectedParents),
              let operation = value["Operation"], try AnyStructuralContract.same(operation, request.operation.original) else {
            throw AnyStructuralEditorError.staleInput
        }
        binding = try .init(value["Binding"] ?? .null, lowerCase: false)
        try binding.require(workspace: workspace, objectID: request.request.requireString("ObjectID"),
                            operationID: request.operationID, storeID: storeID)
        let epoch = try AnyStructuralContract.id(value.requireString("EpochCID"))
        let seed = try AnyStructuralContract.id(value.requireString("SeedActivationCID"))
        guard !AnyStructuralContract.exact(epoch, seed), !AnyStructuralContract.exact(epoch, binding.objectID),
              !AnyStructuralContract.exact(seed, binding.objectID) else { throw AnyStructuralEditorError.invalidContract("native epoch identity") }
        _ = try AnyStructuralContract.digest(value.requireString("ExpectedSeedSHA256"))
        comparison = try .init(value["Comparison"] ?? .null, objectID: binding.objectID)
        self.operation = request.operation
        _ = try AnyHostCanonical.bytes(value, maximumBytes: 262_144)
        original = value
    }
}

public struct AnyStructuralRelationValueProposal: Sendable {
    public let input: AnyStructuralRelationValueInput
    public let original: AnyJSON
    init(_ value: AnyJSON, capture: AnyStructuralRelationValueCapture, workspace: AnyTorahWorkspace,
         storeID: String? = nil) throws {
        try AnyStructuralTableRelationContract.keys(value, ["Contract", "Request", "Input",
            "CurrentStoreWriterCheckedAtCapture", "CurrentWriterLeaseGranted"])
        guard value["Contract"]?.string == AnyStructuralRelationValueContract.contract,
              let echoed = value["Request"], try AnyStructuralContract.same(echoed, capture.request),
              value["CurrentStoreWriterCheckedAtCapture"]?.bool == true,
              value["CurrentWriterLeaseGranted"]?.bool == false else { throw AnyStructuralEditorError.staleInput }
        input = try .init(value["Input"] ?? .null, request: capture, workspace: workspace, storeID: storeID)
        original = value
    }
}

public struct AnyStructuralRelationValueRetainedInput: Sendable {
    public let operationID: String
    public let capture: AnyStructuralRelationValueCapture
    public let proposal: AnyStructuralRelationValueProposal?
    public let state: String
    public let nativeObservations: [AnyJSON]
}

public struct AnyStructuralRelationValueObservation: Sendable {
    public let operationID: String
    public let state: String
    public let nativeRecordObserved: Bool
    public let receipt: AnyJSON?
    public let historicalChangeID: String?
    public let nativeFailure: AnyJSON?
    public let statusBeforePrepare: AnyJSON?
    /// Signed record presence alone is not current property-value acceptance.
    public let currentValueVerified = false
    public let targetLivenessVerified = false
    public let crossObjectAtomic = false
}

public struct AnyStructuralRelationValueReadObservation: Sendable {
    public let operationID: String
    public let historicalChangeID: String
    public let nativeRecordObserved: Bool
    public let snapshot: AnyNativePropertySnapshot
    public let window: AnyTorahQuoteRead
    public let currentValueMatches: Bool
    public let journalClosureRetained: Bool
    public let journalState: String
    public let currentReadError: (any Error)?
    public let retentionError: (any Error)?
    public let targetLivenessVerified = false
    public let crossObjectAtomic = false
    public var verifiedProvisional: Bool {
        currentValueMatches && journalClosureRetained && journalState == "verified-provisional" &&
            currentReadError == nil && retentionError == nil
    }
}

extension AnyStructuralTableRelationContract {
    /// Local size-accounted custody of the ORIGINAL returned snapshot sources.
    /// Raw includes unknown/orphan values; catalog and definitions remain exact.
    /// This is no new native read endpoint or replacement property grammar.
    static func relationReadback(snapshot: AnyNativePropertySnapshot, window: AnyTorahQuoteRead,
        record: AnyJSON, operation: AnyStructuralRelationValueOperation, policy: AnyNativePropertyPolicy,
        matches: Bool
    ) -> AnyJSON {
        func propertyKey(_ key: AnyNativePropertyKey) -> AnyJSON {
            .object(["OwnerID": .string(key.ownerID), "PropertyID": .string(key.propertyID)])
        }
        func keys(_ values: Set<AnyNativePropertyKey>) -> AnyJSON {
            .array(values.sorted { $0.visibilityKey.utf8.lexicographicallyPrecedes($1.visibilityKey.utf8) }.map(propertyKey))
        }
        func owner(_ value: AnyNativePropertyOwner) -> AnyJSON {
            .object(["Raw": value.raw, "DocumentEligible": .bool(value.documentEligible)])
        }
        let definitions = snapshot.definitions.values.sorted {
            $0.key.visibilityKey.utf8.lexicographicallyPrecedes($1.key.visibilityKey.utf8)
        }.map { AnyJSON.object(["Key": propertyKey($0.key), "Raw": $0.raw]) }
        let rows = snapshot.rows.map { AnyJSON.object(["Key": propertyKey($0.id), "Definition": $0.definition.raw,
            "ValuePresent": .bool($0.value != nil), "Value": $0.value ?? .null,
            "ReadOnly": .bool($0.isReadOnly), "Visible": .bool($0.isVisible)]) }
        return .object(["AccountID": .string(snapshot.workspace.accountID), "SpaceID": .string(snapshot.workspace.spaceID),
            "ObjectID": .string(snapshot.objectID), "Generation": .string(snapshot.generation.uuidString),
            "EngineStartedAt": .string(snapshot.engineStartedAt), "Record": record, "EditorRead": window.editor.original,
            "PropertySnapshot": snapshot.raw, "CatalogTypes": .array(snapshot.catalog.types.map(owner)),
            "CatalogCollections": .array(snapshot.catalog.collections.map(owner)), "Definitions": .array(definitions),
            "Rows": .array(rows), "Policy": .object(["HiddenPropertyKeys": keys(policy.hiddenPropertyKeys),
                "ManagedPropertyKeys": keys(policy.managedPropertyKeys),
                "HiddenCollectionIDs": .array(policy.hiddenCollectionIDs.sorted {
                    $0.utf8.lexicographicallyPrecedes($1.utf8)
                }.map(AnyJSON.string))]), "Matches": .bool(matches)])
    }

    static func validateRelationReadback(_ proof: AnyJSON, entry: AnyStructuralJournalEntry, workspace: AnyTorahWorkspace) throws {
        try keys(proof, ["AccountID", "SpaceID", "ObjectID", "Generation", "EngineStartedAt", "Record", "EditorRead",
            "PropertySnapshot", "CatalogTypes", "CatalogCollections", "Definitions", "Rows", "Policy", "Matches"])
        guard entry.kind == AnyStructuralRelationValueContract.journalKind,
              ["verified-provisional", "conflict"].contains(entry.state),
              proof["AccountID"]?.string.map({ AnyStructuralContract.exact($0, workspace.accountID) }) == true,
              proof["SpaceID"]?.string.map({ AnyStructuralContract.exact($0, workspace.spaceID) }) == true,
              proof["ObjectID"]?.string.map({ AnyStructuralContract.exact($0, entry.objectID) }) == true,
              let generation = proof["Generation"]?.string, UUID(uuidString: generation) != nil,
              let run = proof["EngineStartedAt"]?.string, !run.isEmpty, run.utf8.count <= 1024,
              let record = proof["Record"], record["NativeRecordObserved"]?.bool == true,
              let raw = proof["PropertySnapshot"], let matches = proof["Matches"]?.bool,
              matches == (entry.state == "verified-provisional"),
              raw["id"]?.string.map({ AnyStructuralContract.exact($0, entry.objectID) }) == true,
              raw["spaceId"]?.string.map({ AnyStructuralContract.exact($0, workspace.spaceID) }) == true else {
            throw AnyStructuralEditorError.invalidContract("original relation readback scope")
        }
        let input = try boundInput(entry, workspace: workspace)
        _ = try relationRecord(.object(["Contract": .string(AnyStructuralRelationValueContract.contract), "Record": record]), input: input)
        let read = try AnyStructuralRead(proof["EditorRead"] ?? .null, workspace: workspace, objectID: entry.objectID,
            expectedEpoch: input.requireString("EpochCID"), admittedGrammar: .torahQuoteV1)
        guard read.seedCID.utf8.elementsEqual(try input.requireString("SeedActivationCID").utf8),
              read.seedSHA256 == input["ExpectedSeedSHA256"]?.string,
              try AnyConditionalPropertyFence(record: raw, engineStartedAt: run).applySequence > 0 else {
            throw AnyStructuralEditorError.staleInput
        }
        let operation = try AnyStructuralRelationValueOperation(validating: input["Operation"] ?? .null)
        let actual = raw[operation.property.ownerID]?[operation.property.propertyID]
        let expected = AnyJSON.array(operation.values.map(AnyJSON.string))
        let equal = try actual.map { try AnyStructuralContract.same($0, expected) } ?? false
        guard equal == matches else { throw AnyStructuralEditorError.invalidContract("relation selected value readback") }
        var retained = false
        for observation in entry.observations {
            let envelope = try AnyStructuralNativeEnvelope(observation.body)
            if let result = envelope.result, let previous = try relationRecord(result, input: input),
               try AnyStructuralContract.same(previous, record) { retained = true }
        }
        guard retained else { throw AnyStructuralEditorError.invalidContract("readback requires actual retained native ACK") }
        // Full actual rows are charged. This does not silently project a large
        // snapshot to a smaller, purportedly equivalent proof.
        _ = try AnyHostCanonical.bytes(proof, maximumBytes: 16 << 20)
    }
}

public struct AnyStructuralRelationValueCapture: Sendable {
    public let operation: AnyStructuralRelationValueOperation
    public let operationID: String
    public let request: AnyJSON

    public init(read: AnyTorahQuoteRead, objectID: String, operation: AnyStructuralRelationValueOperation,
                operationID: String? = nil) throws {
        guard read.editor.original["ObjectID"]?.string.map({ AnyStructuralContract.exact($0, objectID) }) == true else {
            throw AnyStructuralEditorError.wrongScope
        }
        try self.init(validating: AnyStructuralTableRelationContract.capture(contract: AnyStructuralRelationValueContract.contract,
            read: read, objectID: objectID, operationID: operationID, operation: operation.original))
    }
    init(validating value: AnyJSON) throws {
        try AnyStructuralTableRelationContract.validateCapture(value, contract: AnyStructuralRelationValueContract.contract)
        operation = try .init(validating: value["Operation"] ?? .null)
        operationID = try value.requireString("OperationID"); request = value
    }
}

public struct AnyStructuralRelationValueCapabilities: Sendable {
    public let serviceAvailable, runtimeQualified, activated: Bool
    public let definitionEditing = false, targetLivenessVerified = false, crossObjectAtomic = false
    public let original: AnyJSON
    public var mutationQualified: Bool {
        serviceAvailable && runtimeQualified && activated && original["runtimeQualified"]?.bool == true &&
            original["keyboardActivated"]?.bool == true
    }
    init(_ value: AnyJSON) throws {
        try AnyTorahQuoteServiceCapabilities.requireRead(value)
        guard value["structuralRelationValueContract"]?.string == AnyStructuralRelationValueContract.contract,
              value["structuralRelationValueOperations"] == .array([.string("set-relation-values")]),
              value["structuralRelationValueWritableScopes"] == .array([.string("synced")]),
              let service = value["structuralRelationValueServiceAvailable"]?.bool,
              let qualified = value["structuralRelationValueRuntimeQualified"]?.bool,
              let activated = value["structuralRelationValueActivated"]?.bool,
              value["structuralRelationValueDefinitionEditing"]?.bool == false,
              value["structuralRelationValueTargetLivenessVerified"]?.bool == false,
              value["structuralRelationValueCrossObjectAtomic"]?.bool == false else {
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
