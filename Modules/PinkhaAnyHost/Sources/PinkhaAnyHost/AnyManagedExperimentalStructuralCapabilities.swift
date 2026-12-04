import PinkhaAnyEngine

/// Native experiment configuration and actual-service subset. This does not
/// change any existing runtimeQualified/Activated or mutationQualified value.
public struct AnyManagedExperimentalStructuralCapabilities: Sendable {
    public let declared: Bool
    public let policy: AnyManagedStructuralWriterPolicy
    public let admitted: Bool
    public let contracts: [AnyManagedStructuralWriterContract]
    public let original: AnyJSON

    public init(_ value: AnyJSON) throws {
        guard let fields = value.object else {
            throw AnyStructuralEditorError.invalidContract("experimental capability object")
        }
        let names = ["managedExperimentalStructuralWriterPolicy",
                     "managedExperimentalStructuralWriterAdmitted",
                     "managedExperimentalStructuralWriterContracts"]
        let count = names.filter { fields[$0] != nil }.count
        original = value
        if count == 0 {
            declared = false; policy = .disabled; admitted = false; contracts = []
            return
        }
        guard count == names.count,
              let spelling = fields[names[0]]?.string,
              let policy = AnyManagedStructuralWriterPolicy(rawValue: spelling),
              let admitted = fields[names[1]]?.bool,
              let rows = fields[names[2]]?.array,
              rows.count <= AnyManagedStructuralWriterContract.allCases.count else {
            throw AnyStructuralEditorError.invalidContract("closed experimental capability declaration")
        }
        var parsed: [AnyManagedStructuralWriterContract] = []
        var previous = -1
        for row in rows {
            guard let raw = row.string,
                  let contract = AnyManagedStructuralWriterContract(rawValue: raw),
                  let index = AnyManagedStructuralWriterContract.allCases.firstIndex(of: contract),
                  index > previous else {
                throw AnyStructuralEditorError.invalidContract("ordered experimental contracts")
            }
            parsed.append(contract); previous = index
        }
        guard (policy == .disabled && !admitted && parsed.isEmpty)
            || (policy == .experimentalV1 && ((!admitted && parsed.isEmpty)
                || (admitted && parsed.first == .keyboard))) else {
            throw AnyStructuralEditorError.invalidContract("experimental admission shape")
        }
        declared = true; self.policy = policy; self.admitted = admitted; contracts = parsed
    }

    /// The caller supplies the immutable subset captured at Store intake, not
    /// a new allowlist. A later native response can remove authority, not add a
    /// previously absent family to this Store. This remains a configuration
    /// check; the ordinary owner/ACL and family service checks are independent.
    func requireFamily(_ family: AnyManagedStructuralWriterContract,
                       captured: [AnyManagedStructuralWriterContract]) throws {
        guard declared, policy == .experimentalV1, admitted,
              captured.contains(family), contracts.contains(family),
              original["runtimeQualified"]?.bool == false,
              original["keyboardActivated"]?.bool == false else {
            throw AnyStructuralEditorError.unqualifiedRuntime
        }
    }

    /// Reuses the original typed service parsers. An experimental declaration
    /// cannot stand in for any family's original contract, grammar or bounds.
    func requireService(_ family: AnyManagedStructuralWriterContract) throws {
        guard original["contract"]?.string == AnyStructuralContract.transport,
              original["serviceContract"]?.string == AnyStructuralContract.service,
              original["activationContract"]?.string == AnyStructuralContract.activation,
              original["discoveryContract"]?.string == AnyStructuralContract.discovery,
              original["keyboardContract"]?.string == AnyStructuralContract.keyboard,
              original["groupGrammar"]?.string == AnyStructuralContract.grammar,
              original["requiresExplicitEpoch"]?.bool == true,
              original["inverse"]?.bool == true else { throw AnyStructuralEditorError.unavailable }
        switch family {
        case .keyboard: break
        case .complete: try AnyStructuralCompleteWindowCapabilities(original).requireService()
        case .rich:
            try AnyStructuralRichCapabilities(original).requireService()
            try AnyStructuralRichReadCapabilities(original).requireService()
        case .assetAppend: try AnyStructuralManagedAssetAppendCapabilities(original).requireService()
        case .assetReference: try AnyStructuralManagedAssetReferenceCapabilities(original).requireService()
        case .tableSource: try AnyStructuralTableSourceCapabilities(original).requireService()
        case .relationValue: try AnyStructuralRelationValueCapabilities(original).requireService()
        }
    }
}

/// Private admission captured once by the original document Store. The opaque
/// owner comes from the separately bound native startup; no public initializer
/// or capability decoder can produce that startup/owner observation.
struct AnyManagedExperimentalStructuralAdmission: Sendable {
    let owner: AnyManagedExperimentalStructuralOwner
    let contracts: [AnyManagedStructuralWriterContract]

    func require(_ value: AnyJSON, family: AnyManagedStructuralWriterContract,
                 binding: AnyNativeAccountRunBinding, session: AnyApplicationSession) throws {
        try owner.requireCurrentOwner(binding: binding, applicationGeneration: session.generation)
        let capabilities = try AnyManagedExperimentalStructuralCapabilities(value)
        try capabilities.requireFamily(family, captured: contracts)
        try capabilities.requireService(family)
    }
}

/// Closed admission map for the existing sender, not a transport or dispatch
/// engine. Read/status never grant mutation authority; every unlisted route,
/// including activation, inverse and quote mutation, refuses this experiment.
enum AnyManagedExperimentalStructuralRoute {
    static func mutationFamily(_ role: String) throws -> AnyManagedStructuralWriterContract? {
        switch role {
        case "keyboard/capture", "group/prepare", "group/commit": return .keyboard
        case "complete/keyboard", "complete/capture", "complete/prepare", "complete/commit": return .complete
        case "complete-rich/capture", "complete-rich/prepare", "complete-rich/commit": return .rich
        case "complete-rich/assets/capture", "complete-rich/assets/prepare", "complete-rich/assets/commit": return .assetAppend
        case "complete-rich/assets/reference/capture", "complete-rich/assets/reference/prepare", "complete-rich/assets/reference/commit": return .assetReference
        case "complete-table/capture", "complete-table/prepare", "complete-table/commit": return .tableSource
        case "relation-value/capture", "relation-value/prepare", "relation-value/commit": return .relationValue
        case "discover", "read", "group/status", "complete/status", "complete-rich/status", "complete-rich/read",
             "torah-quote/read", "torah-quote/status", "complete-rich/assets/status",
             "complete-rich/assets/reference/status", "complete-rich/assets/reference/read",
             "complete-table/status", "relation-value/status": return nil
        default: throw AnyStructuralEditorError.unqualifiedRuntime
        }
    }
}
