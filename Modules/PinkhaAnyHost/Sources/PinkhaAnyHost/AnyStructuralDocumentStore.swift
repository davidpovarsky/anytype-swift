import Foundation
import PinkhaAnyEngine
import PinkhaAnyIntegration

public enum AnyStructuralOperationState: Sendable {
    case absent
    case current(AnyStructuralRead)
    case pending(operationID: String, phase: String, read: AnyStructuralRead?)
    case conflict(operationID: String, outcome: AnyJSON, read: AnyStructuralRead)
    case verifiedProvisional(operationID: String, changeID: String, read: AnyStructuralRead,
                             focusID: String?, focusUTF16: Int?)
}

private enum AnyStructuralGroupAdmission: Equatable {
    case originalV2, completeWindow, completeRich, assetReference, tableSource
    var prefix: String {
        switch self {
        case .originalV2: "group/"
        case .completeWindow: "complete/"
        case .completeRich: "complete-rich/"
        case .assetReference: "complete-rich/assets/reference/"
        case .tableSource: "complete-table/"
        }
    }
    var completeContract: String {
        if self == .assetReference { return AnyStructuralManagedAssetContract.reference }
        if self == .tableSource { return AnyStructuralTableSourceContract.contract }
        return self == .completeRich ? AnyStructuralRichContract.contract : AnyStructuralCompleteWindowContract.contract
    }
    var observationRoles: Set<String> {
        if self == .assetReference { return AnyStructuralManagedAssetContract.referenceRoles }
        if self == .tableSource { return AnyStructuralTableSourceContract.roles }
        return self == .completeRich ? AnyStructuralRichContract.observationRoles : AnyStructuralCompleteWindowContract.observationRoles
    }
}

private enum AnyStructuralGroupDispatchPhase: String {
    case prepareAndCommit, prepare, commit, status
}

private struct AnyStructuralGroupDispatch {
    let response: AnyStructuralNativeEnvelope
    let receipt: AnyJSON?
    let stoppedAtPrepare: Bool
    let originalRefusal: AnyStructuralOperationState?
}

/// Owns one document's service calls; the original application session tracks
/// and drains every actual HTTP child. A busy owner refuses overlapping intents.
/// Original inputs and ACKs belong to the protected journal, not UI task lifetime.
public actor AnyStructuralDocumentStore {
    public nonisolated let objectID: String
    public nonisolated let workspace: AnyTorahWorkspace
    private let client: AnyHTTPClient
    private let session: AnyApplicationSession
    private let binding: AnyNativeAccountRunBinding
    private let journal: AnyStructuralIntentJournal
    private let authorize: @Sendable () async throws -> Void
    private let experimentalAdmission: AnyManagedExperimentalStructuralAdmission?
    private var busy = false
    private var drainWaiters: [CheckedContinuation<Void, Never>] = []
    private var storeID: String?
    private var current: AnyStructuralRead?
    private var active = true
    #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
    private var completeNativeAcceptancePhase: AnyManagedCompleteNativeAcceptancePhase?
    // Only the separately compiled rich constructor can set this admission.
    // It never shares a keyboard/bootstrap phase or escapes the original owner.
    private var completeRichNativeAcceptance = false
    private var completeNativeEntering = false
    #endif
    #if DEBUG && PINKHA_STRUCTURAL_COMPLETE_HTTP_ACCEPTANCE
    private var completeStatusAcceptanceOnly = false
    #endif

    private init(client: AnyHTTPClient, session: AnyApplicationSession, objectID: String,
                 binding: AnyNativeAccountRunBinding, journal: AnyStructuralIntentJournal,
                 authorize: @escaping @Sendable () async throws -> Void,
                 experimentalAdmission: AnyManagedExperimentalStructuralAdmission? = nil) {
        self.client = client; self.session = session; self.objectID = objectID
        self.workspace = session.workspace; self.binding = binding; self.journal = journal
        self.authorize = authorize
        self.experimentalAdmission = experimentalAdmission
    }

    public static func connect(client: AnyHTTPClient, session: AnyApplicationSession, objectID: String,
                               networkID: String, journal: AnyStructuralIntentJournal,
                               authorize: @escaping @Sendable () async throws -> Void) async throws -> AnyStructuralDocumentStore {
        _ = try AnyStructuralContract.id(objectID)
        guard AnyStructuralContract.exact(journal.workspace.accountID, session.workspace.accountID),
              AnyStructuralContract.exact(journal.workspace.spaceID, session.workspace.spaceID),
              AnyStructuralContract.exact(journal.networkID, networkID) else {
            throw AnyStructuralEditorError.wrongScope
        }
        let binding = try await session.perform { lease in
            let binding = try await client.nativeAccountRunBinding(expectedNetworkID: networkID)
            let response = try await client.requestStructuralJSON(method: "GET",
                path: path(workspace: lease.workspace, objectID: objectID, role: "capabilities"),
                binding: binding, authorize: { try await lease.validate(); try await authorize() })
            guard response["contract"]?.string == AnyStructuralContract.transport,
                  response["serviceContract"]?.string == AnyStructuralContract.service,
                  response["activationContract"]?.string == AnyStructuralContract.activation,
                  response["discoveryContract"]?.string == AnyStructuralContract.discovery,
                  response["keyboardContract"]?.string == AnyStructuralContract.keyboard,
                  response["groupGrammar"]?.string == AnyStructuralContract.grammar,
                  response["requiresExplicitEpoch"]?.bool == true,
                  response["inverse"]?.bool == true else { throw AnyStructuralEditorError.unavailable }
            // The new native bridge deliberately advertises false until its
            // actual service/HTTP/UIKit acceptance is joined by Root.
            guard response["runtimeQualified"]?.bool == true, response["keyboardActivated"]?.bool == true else {
                throw AnyStructuralEditorError.unqualifiedRuntime
            }
            return binding
        }
        return .init(client: client, session: session, objectID: objectID, binding: binding,
                     journal: journal, authorize: authorize)
    }

    /// Explicit selected-profile entry. Old connect and old capability flags
    /// stay unchanged. The opaque selection must belong to this exact original
    /// application session and native account/run; opening never makes an epoch.
    public static func connectExperimental(client: AnyHTTPClient, session: AnyApplicationSession,
        objectID: String, networkID: String, journal: AnyStructuralIntentJournal,
        experimentalOwner: AnyManagedExperimentalStructuralOwner,
        requiredContract: AnyManagedStructuralWriterContract = .keyboard,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyStructuralDocumentStore {
        _ = try AnyStructuralContract.id(objectID)
        guard AnyStructuralContract.exact(journal.workspace.accountID, session.workspace.accountID),
              AnyStructuralContract.exact(journal.workspace.spaceID, session.workspace.spaceID),
              AnyStructuralContract.exact(journal.networkID, networkID) else {
            throw AnyStructuralEditorError.wrongScope
        }
        let captured = try await session.perform { lease in
            let binding = try await client.nativeAccountRunBinding(expectedNetworkID: networkID)
            try experimentalOwner.requireCurrentOwner(binding: binding, applicationGeneration: session.generation)
            let value = try await client.requestStructuralJSON(method: "GET",
                path: path(workspace: lease.workspace, objectID: objectID, role: "capabilities"),
                binding: binding, authorize: { try await lease.validate(); try await authorize() })
            let capabilities = try AnyManagedExperimentalStructuralCapabilities(value)
            let admission = AnyManagedExperimentalStructuralAdmission(owner: experimentalOwner,
                                                                      contracts: capabilities.contracts)
            try admission.require(value, family: .keyboard, binding: binding, session: session)
            try admission.require(value, family: requiredContract, binding: binding, session: session)
            try await client.requireNativeAccountRun(binding)
            try await lease.validate(); try await authorize(); try Task.checkCancellation()
            return (binding, admission)
        }
        return .init(client: client, session: session, objectID: objectID, binding: captured.0,
                     journal: journal, authorize: authorize, experimentalAdmission: captured.1)
    }

    private static func path(workspace: AnyTorahWorkspace, objectID: String, role: String) -> [String] {
        ["v1","pinkha","bound","spaces",workspace.spaceID,"objects",objectID,"structural"]
            + role.split(separator: "/").map(String.init)
    }

    private func begin(acceptsCompleteStatus: Bool = false) throws {
        guard active else { throw AnyStructuralEditorError.sessionClosed }
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        guard (completeNativeAcceptancePhase == nil && !completeRichNativeAcceptance) || completeNativeEntering else {
            throw AnyStructuralEditorError.unqualifiedRuntime
        }
        #endif
        #if DEBUG && PINKHA_STRUCTURAL_COMPLETE_HTTP_ACCEPTANCE
        guard !completeStatusAcceptanceOnly || acceptsCompleteStatus else {
            throw AnyStructuralEditorError.unqualifiedRuntime
        }
        #endif
        guard !busy else { throw AnyStructuralEditorError.unresolvedOperation }
        busy = true
    }

    public func revoke() { active = false }

    /// Refuses new operations before suspending, then awaits the operation
    /// already admitted by this document owner. Its original journal stays open;
    /// an in-flight native response can still retain its ACK before returning.
    /// This does not revoke the borrowed application session.
    public func revokeAndDrain() async {
        active = false
        if busy {
            await withCheckedContinuation { continuation in
                drainWaiters.append(continuation)
            }
        }
    }

    private func finishOperation() {
        busy = false
        let waiting = drainWaiters
        drainWaiters.removeAll()
        for continuation in waiting { continuation.resume() }
    }

    public func retainedPendingOperation() throws -> String? {
        try journal.unresolved(objectID: objectID)?.operationID
    }

    public func retainedPendingKeyboardRequest() throws -> AnyJSON? {
        guard let entry = try journal.unresolved(objectID: objectID), entry.kind == "keyboard" else { return nil }
        return entry.request
    }

    public func retainedKeyboardRequest(operationID: String) throws -> AnyJSON? {
        let entry = try journal.entry(operationID)
        guard AnyStructuralContract.exact(entry.objectID, objectID) else { throw AnyStructuralEditorError.wrongScope }
        return entry.kind == "keyboard" ? entry.request : nil
    }

    /// Original journal inspection only; no native capture or new operation.
    public func retainedCompleteKeyboardInput(operationID: String) throws -> AnyStructuralCompleteRetainedInput {
        let entry = try completeEntry(operationID)
        return .init(operationID: entry.operationID, request: entry.request,
                     proposal: entry.inputs[AnyStructuralCompleteWindowContract.proposalRole],
                     state: entry.state, nativeObservations: entry.observations.map(\.body))
    }

    /// Capability refusal precedes the first journal reservation. Capture binds
    /// the exact complete proposal once, including native focus DATA, before
    /// the shared original group worker sends prepare.
    public func prepareCompleteKeyboard(_ input: AnyStructuralCompleteKeyboardInput) async throws
        -> AnyStructuralCompleteOperationObservation {
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        try beginManagedCompleteNative(.body, request: input.request)
        #else
        try begin()
        #endif
        defer { finishOperation() }
        try await requireCompleteService(mutation: true)
        guard input.request["Request"]?["ObjectID"]?.string.map({ AnyStructuralContract.exact($0, objectID) }) == true else {
            throw AnyStructuralEditorError.wrongScope
        }
        try journal.reserve(objectID: objectID, operationID: input.operationID,
                            kind: AnyStructuralCompleteWindowContract.contract, request: input.request)
        return try await prepareCompleteEntry(completeEntry(input.operationID))
    }

    /// Explicit cold continuation of the SAME retained visible request. Native
    /// capture still receives its original projection/parents; a changed prefix
    /// refuses instead of refreshing the CAS or allocating another operation.
    public func prepareCompleteKeyboard(operationID: String) async throws -> AnyStructuralCompleteOperationObservation {
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        try beginManagedCompleteNative(.body, request: try completeEntry(operationID).request)
        #else
        try begin()
        #endif
        defer { finishOperation() }
        try await requireCompleteService(mutation: true)
        return try await prepareCompleteEntry(completeEntry(operationID))
    }

    private func prepareCompleteEntry(_ original: AnyStructuralJournalEntry) async throws -> AnyStructuralCompleteOperationObservation {
        var entry = original
        if completeTerminal(entry) {
            return try await completeGroupObservation(entry, phase: .status, retain: false)
        }
        if entry.inputs[AnyStructuralCompleteWindowContract.proposalRole] == nil {
            // Capture cannot append. Store its full original proposal once;
            // duplicating the response would consume the protected 1 MiB bound.
            let captured = try await send("complete/keyboard", entry.request)
            if captured.failure != nil {
                try journal.mark("refused-before-prepare", operationID: entry.operationID)
                throw AnyStructuralEditorError.native(captured.failure?["kind"]?.string ?? "complete capture")
            }
            let proposal = try captured.requireResult()
            _ = try validateCompleteProposal(proposal, entry: entry)
            try journal.bindInput(proposal, role: AnyStructuralCompleteWindowContract.proposalRole,
                                  operationID: entry.operationID)
            entry = try completeEntry(entry.operationID)
        }
        return try await completeGroupObservation(entry, phase: .prepare, retain: true)
    }

    /// Uses the already-bound native input. It never re-captures a projection,
    /// prepares a missing operation or changes the admission mode.
    public func commitCompleteKeyboard(operationID: String) async throws -> AnyStructuralCompleteOperationObservation {
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        try beginManagedCompleteNative(.body, request: try completeEntry(operationID).request)
        #else
        try begin()
        #endif
        defer { finishOperation() }
        try await requireCompleteService(mutation: true)
        let entry = try completeEntry(operationID)
        guard entry.inputs[AnyStructuralCompleteWindowContract.proposalRole] != nil else {
            throw AnyStructuralEditorError.unresolvedOperation
        }
        let terminal = completeTerminal(entry)
        return try await completeGroupObservation(entry, phase: terminal ? .status : .commit, retain: !terminal)
    }

    /// Native status is non-appending but remains current-writer gated. A
    /// current-reader window is obtained separately by the existing quote read.
    /// Terminal journal history is never extended or rewritten by a retry.
    public func completeKeyboardStatus(operationID: String) async throws -> AnyStructuralCompleteOperationObservation {
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        try beginManagedCompleteNative(.body, request: try completeEntry(operationID).request, acceptsCompleteStatus: true)
        #else
        try begin(acceptsCompleteStatus: true)
        #endif
        defer { finishOperation() }
        try await requireCompleteService(mutation: false)
        let entry = try completeEntry(operationID)
        return try await completeGroupObservation(entry, phase: .status, retain: !completeTerminal(entry))
    }

    /// Uses the SAME original protected journal. No prepare, recapture, new
    /// operation ID or native append occurs while inspecting retained DATA.
    public func retainedTorahQuoteInput(operationID: String) throws -> AnyTorahQuoteRetainedInput {
        let entry = try quoteEntry(operationID)
        return .init(operationID: entry.operationID, request: entry.request,
                     input: entry.inputs["torah-quote"], state: entry.state,
                     nativeObservations: entry.observations.map(\.body))
    }

    public func readTorahQuoteInsertions(epochCID: String? = nil) async throws -> AnyTorahQuoteRead {
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        try beginManagedCompleteNative(.read, acceptsCompleteStatus: true)
        #else
        try begin(acceptsCompleteStatus: true)
        #endif
        defer { finishOperation() }
        try await requireQuoteService(mutation: false)
        return try await readCompleteWindow(epochCID)
    }

    /// A fresh typed observation from the original native complete read owner.
    /// It neither captures an operation nor changes the protected journal.
    public func readRich(epochCID: String? = nil) async throws -> AnyStructuralRichReadObservation {
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        try beginManagedCompleteNative(.read, acceptsCompleteStatus: true)
        #else
        try begin(acceptsCompleteStatus: true)
        #endif
        defer { finishOperation() }
        if let epochCID { _ = try AnyStructuralContract.id(epochCID) }
        try await requireRichReadService()
        let value = try await send("complete-rich/read", .object([
            "Contract": .string(AnyStructuralRichReadContract.contract),
            "ObjectID": .string(objectID), "EpochCID": .string(epochCID ?? "")
        ])).requireResult()
        return try .init(value, workspace: workspace, objectID: objectID, expectedEpoch: epochCID)
    }

    private func requireRichReadService() async throws {
        guard active else { throw AnyStructuralEditorError.sessionClosed }
        let client = client, session = session, binding = binding, authorize = authorize
        let workspace = workspace, objectID = objectID
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        let fixtureRich = completeRichNativeAcceptance
        #endif
        try await session.perform { lease in
            let value = try await client.requestStructuralJSON(method: "GET",
                path: Self.path(workspace: workspace, objectID: objectID, role: "capabilities"),
                binding: binding, authorize: { try await lease.validate(); try await authorize() })
            try AnyStructuralRichReadCapabilities(value).requireService()
            #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
            if fixtureRich { try AnyManagedCompleteRichNativeCapabilityCheck.requireFalse(value) }
            #endif
            try await client.requireNativeAccountRun(binding)
            try await lease.validate(); try await authorize(); try Task.checkCancellation()
        }
        guard active else { throw AnyStructuralEditorError.sessionClosed }
    }

    private func readCompleteWindow(_ epochCID: String?) async throws -> AnyTorahQuoteRead {
        if let epochCID { _ = try AnyStructuralContract.id(epochCID) }
        let value = try await send("torah-quote/read", .object([
            "Contract": .string(AnyTorahQuoteContract.contract), "ObjectID": .string(objectID),
            "EpochCID": .string(epochCID ?? "")
        ])).requireResult()
        return try .init(value, workspace: workspace, objectID: objectID, expectedEpoch: epochCID)
    }

    /// Explicit capture/prepare. Unsupported/unqualified native capability is
    /// refused BEFORE reserving a caller intent. The full capture request is
    /// then durable, and its exact Binding+Compound is bound before prepare.
    public func prepareTorahQuoteInsertion(_ capture: AnyTorahQuoteInsertionCapture) async throws
        -> AnyTorahQuoteInsertionObservation {
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        try beginManagedCompleteNative(.quote)
        #else
        try begin()
        #endif
        defer { finishOperation() }
        try await requireQuoteService(mutation: true)
        guard capture.request["ObjectID"]?.string?.utf8.elementsEqual(objectID.utf8) == true else {
            throw AnyTorahQuoteError.wrongScope
        }
        try journal.reserve(objectID: objectID, operationID: capture.operationID,
                            kind: AnyTorahQuoteContract.contract, request: capture.request)
        var entry = try quoteEntry(capture.operationID)
        if quoteTerminal(entry) { return try await quoteObservation(entry: entry, role: "status", retain: false) }
        if entry.inputs["torah-quote"] == nil {
            // Capture is read-only and cannot produce an ACK. Retaining a
            // second copy of the full capture response would consume the
            // original 1 MiB journal record budget. Bind its complete immutable
            // input once; never omit any fields or raise the original bound.
            let captured = try await send("torah-quote/capture", entry.request)
            if captured.failure != nil {
                try journal.mark("refused-before-prepare", operationID: entry.operationID)
                throw AnyStructuralEditorError.native(captured.failure?["kind"]?.string ?? "capture")
            }
            let source = try captured.requireResult()
            guard let fields = source.object,
                  Set(fields.keys) == Set(["Contract", "Binding", "Compound",
                    "CurrentStoreWriterCheckedAtCapture", "CurrentWriterLeaseGranted"]),
                  source["Contract"]?.string == AnyTorahQuoteContract.contract,
                  source["CurrentStoreWriterCheckedAtCapture"]?.bool == true,
                  source["CurrentWriterLeaseGranted"]?.bool == false,
                  let binding = source["Binding"], let compound = source["Compound"] else {
                throw AnyTorahQuoteError.invalidNativeResponse
            }
            let input: AnyJSON = .object(["Contract": .string(AnyTorahQuoteContract.contract),
                "Binding": binding, "Compound": compound])
            try validateQuoteInput(input, entry: entry)
            try journal.bindInput(input, role: "torah-quote", operationID: entry.operationID)
            entry = try quoteEntry(entry.operationID)
        }
        return try await quoteObservation(entry: entry, role: "prepare", retain: true)
    }

    /// Commits only the already-bound original intent. Cold callers first
    /// inspect/reconcile that journal entry; this never recaptures a baseline.
    public func commitTorahQuoteInsertion(operationID: String) async throws -> AnyTorahQuoteInsertionObservation {
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        try beginManagedCompleteNative(.quote)
        #else
        try begin()
        #endif
        defer { finishOperation() }
        try await requireQuoteService(mutation: true)
        let entry = try quoteEntry(operationID)
        guard entry.inputs["torah-quote"] != nil else { throw AnyStructuralEditorError.unresolvedOperation }
        return try await quoteObservation(entry: entry,
            role: quoteTerminal(entry) ? "status" : "commit", retain: !quoteTerminal(entry))
    }

    /// Native status is read-only. Local ACK retention uses the original
    /// append-only journal; it does not reserve or prepare a native operation.
    public func torahQuoteInsertionStatus(operationID: String) async throws -> AnyTorahQuoteInsertionObservation {
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        try beginManagedCompleteNative(.quote)
        #else
        try begin()
        #endif
        defer { finishOperation() }
        try await requireQuoteService(mutation: false)
        let entry = try quoteEntry(operationID)
        guard entry.inputs["torah-quote"] != nil else { throw AnyStructuralEditorError.unresolvedOperation }
        return try await quoteObservation(entry: entry, role: "status", retain: !quoteTerminal(entry))
    }

    private func quoteEntry(_ operationID: String) throws -> AnyStructuralJournalEntry {
        _ = try AnyStructuralContract.digest(operationID)
        let entry = try journal.entry(operationID)
        guard entry.kind == AnyTorahQuoteContract.contract,
              entry.objectID.utf8.elementsEqual(objectID.utf8) else { throw AnyTorahQuoteError.wrongScope }
        return entry
    }

    private func quoteTerminal(_ entry: AnyStructuralJournalEntry) -> Bool {
        ["verified-provisional", "conflict", "refused-before-prepare"].contains(entry.state)
    }

    private func requireQuoteService(mutation: Bool) async throws {
        guard active else { throw AnyStructuralEditorError.sessionClosed }
        guard !mutation || experimentalAdmission == nil else { throw AnyStructuralEditorError.unqualifiedRuntime }
        let client = client, session = session, binding = binding, authorize = authorize
        let workspace = workspace, objectID = objectID
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        let fixturePhase = completeNativeAcceptancePhase
        let fixtureRich = completeRichNativeAcceptance
        #endif
        try await session.perform { lease in
            let value = try await client.requestStructuralJSON(method: "GET",
                path: Self.path(workspace: workspace, objectID: objectID, role: "capabilities"),
                binding: binding, authorize: { try await lease.validate(); try await authorize() })
            #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
            if fixtureRich {
                guard !mutation else { throw AnyStructuralEditorError.unqualifiedRuntime }
                try AnyManagedCompleteRichNativeCapabilityCheck.requireFalse(value)
            } else if let fixturePhase {
                guard !mutation || fixturePhase == .bootstrap else {
                    throw AnyStructuralEditorError.unqualifiedRuntime
                }
                try AnyManagedCompleteNativeCapabilityCheck.requireFalse(value)
            } else {
            if mutation { try AnyTorahQuoteServiceCapabilities.requireMutation(value) }
            else { try AnyTorahQuoteServiceCapabilities.requireRead(value) }
            }
            #else
            if mutation { try AnyTorahQuoteServiceCapabilities.requireMutation(value) }
            else { try AnyTorahQuoteServiceCapabilities.requireRead(value) }
            #endif
            try await client.requireNativeAccountRun(binding)
            try await lease.validate(); try await authorize(); try Task.checkCancellation()
        }
        guard active else { throw AnyStructuralEditorError.sessionClosed }
    }

    private func completeEntry(_ operationID: String) throws -> AnyStructuralJournalEntry {
        _ = try AnyStructuralContract.digest(operationID)
        let entry = try journal.entry(operationID)
        guard entry.kind == AnyStructuralCompleteWindowContract.contract,
              AnyStructuralContract.exact(entry.objectID, objectID),
              entry.request["Contract"]?.string == AnyStructuralCompleteWindowContract.contract,
              entry.request["Request"]?["OperationID"]?.string == operationID else {
            throw AnyStructuralEditorError.invalidContract("complete-window journal admission")
        }
        return entry
    }

    private func completeTerminal(_ entry: AnyStructuralJournalEntry) -> Bool {
        ["verified-provisional", "conflict", "refused-before-prepare"].contains(entry.state)
    }

    private func requireCompleteService(mutation: Bool) async throws {
        guard active else { throw AnyStructuralEditorError.sessionClosed }
        let client = client, session = session, binding = binding, authorize = authorize
        let workspace = workspace, objectID = objectID
        let experimental = experimentalAdmission
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        let fixturePhase = completeNativeAcceptancePhase
        #endif
        try await session.perform { lease in
            let value = try await client.requestStructuralJSON(method: "GET",
                path: Self.path(workspace: workspace, objectID: objectID, role: "capabilities"),
                binding: binding, authorize: { try await lease.validate(); try await authorize() })
            let capability = try AnyStructuralCompleteWindowCapabilities(value)
            if mutation, let experimental {
                try capability.requireService()
                try experimental.require(value, family: .complete, binding: binding, session: session)
            } else {
            #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
            if let fixturePhase {
                guard !mutation || fixturePhase == .body else {
                    throw AnyStructuralEditorError.unqualifiedRuntime
                }
                try AnyManagedCompleteNativeCapabilityCheck.requireFalse(value)
            } else {
            if mutation { try capability.requireMutation() }
            else { try capability.requireService() }
            }
            #else
            if mutation { try capability.requireMutation() }
            else { try capability.requireService() }
            #endif
            }
            try await client.requireNativeAccountRun(binding)
            try await lease.validate(); try await authorize(); try Task.checkCancellation()
        }
        guard active else { throw AnyStructuralEditorError.sessionClosed }
    }

    private func validateCompleteProposal(_ proposal: AnyJSON, entry: AnyStructuralJournalEntry) throws -> AnyJSON {
        guard entry.kind == AnyStructuralCompleteWindowContract.contract,
              let fields = proposal.object,
              Set(fields.keys) == Set(["Contract", "Request", "Input", "FocusID", "FocusBirth", "FocusUTF16",
                                      "CurrentStoreWriterCheckedAtCapture", "CurrentWriterLeaseGranted"]),
              proposal["Contract"]?.string == AnyStructuralCompleteWindowContract.contract,
              let echoed = proposal["Request"], try AnyStructuralContract.same(echoed, entry.request),
              proposal["CurrentStoreWriterCheckedAtCapture"]?.bool == true,
              proposal["CurrentWriterLeaseGranted"]?.bool == false,
              let outer = proposal["Input"], let outerFields = outer.object,
              Set(outerFields.keys) == Set(["Contract", "Input"]),
              outer["Contract"]?.string == AnyStructuralCompleteWindowContract.contract,
              let input = outer["Input"], let request = entry.request["Request"],
              let focus = proposal["FocusID"]?.string,
              let offset = proposal["FocusUTF16"]?.integer, offset >= 0, offset <= 65_536 else {
            throw AnyStructuralEditorError.invalidContract("complete-window native proposal")
        }
        try validateGroup(input, entry: entry, keyboardRequest: request)
        _ = try AnyStructuralContract.id(input.requireString("EpochCID"))
        _ = try AnyStructuralContract.id(input.requireString("SeedActivationCID"))
        _ = try AnyStructuralContract.digest(input.requireString("ExpectedSeedSHA256"))
        _ = try AnyStructuralContract.digest(input.requireString("ExpectedProjectionSHA256"))
        switch request["Action"]?.string {
        case "edit":
            guard proposal["FocusBirth"] == .null,
                  request["SelectionUTF16"]?.integer == offset,
                  request["BlockID"]?.string.map({ AnyStructuralContract.exact($0, focus) }) == true else {
                throw AnyStructuralEditorError.invalidContract("complete body focus")
            }
        case "return":
            guard proposal["FocusBirth"]?.integer == 0, focus.isEmpty, offset == 0 else {
                throw AnyStructuralEditorError.invalidContract("complete birth focus")
            }
        case "backspace":
            guard proposal["FocusBirth"] == .null,
                  let previous = request["PreviousDraftText"]?.string,
                  Int64(previous.utf16.count) == offset,
                  request["PreviousID"]?.string.map({ AnyStructuralContract.exact($0, focus) }) == true else {
                throw AnyStructuralEditorError.invalidContract("complete boundary focus")
            }
        default: throw AnyStructuralEditorError.invalidContract("complete keyboard action")
        }
        let actual = try AnyStructuralBinding(input["Binding"] ?? .null, lowerCase: false)
        storeID = actual.storeID
        return outer
    }

    private func completeReceipt(_ envelope: AnyStructuralNativeEnvelope, input: AnyJSON,
                                 admission: AnyStructuralGroupAdmission = .completeWindow) throws -> AnyJSON? {
        guard let value = envelope.result else { return nil }
        if admission == .assetReference {
            guard try AnyStructuralManagedAssetContract.referenceRecord(value, input: input) != nil else { return nil }
        }
        if admission == .tableSource {
            guard try AnyStructuralTableRelationContract.tableRecord(value, input: input) != nil else { return nil }
        }
        guard let fields = value.object, Set(fields.keys) == Set(["Contract", "Record"]),
              value["Contract"]?.string == admission.completeContract,
              let record = value["Record"], record.object != nil,
              let originalInput = input["Input"] else {
            throw AnyStructuralEditorError.invalidContract("complete-window public receipt")
        }
        // The ORIGINAL public mapper emits service-v2, not the private Object
        // prepared-record-v2 contract. Its binding/seed/grammar checks are shared.
        _ = try checkedGroupReceipt(record, input: originalInput)
        _ = try AnyStructuralContract.id(record.requireString("ChangeID"))
        _ = try AnyStructuralContract.digest(record.requireString("RawSHA256"))
        _ = try AnyStructuralContract.digest(record.requireString("PayloadSHA256"))
        let ids = try AnyStructuralContract.strings(record["NativeRecordIDs"], maximum: 2049, allowEmpty: false)
        let parents = try AnyStructuralContract.strings(record["NativeParents"], maximum: 32, allowEmpty: false)
        guard record["NativeRecordObserved"]?.bool != nil, !ids.isEmpty, !parents.isEmpty,
              Set(ids.map(AnyStructuralContract.key)).count == ids.count,
              Set(parents.map(AnyStructuralContract.key)).count == parents.count,
              let actualParents = record["NativeParents"], let expectedParents = originalInput["ExpectedNativeParents"],
              try AnyStructuralContract.same(actualParents, expectedParents) else {
            throw AnyStructuralEditorError.invalidContract("complete-window signed record identity")
        }
        return record
    }

    /// Check every retained native observation against the same immutable
    /// record, while retaining an earlier observed ACK if a later response is
    /// unavailable. State/admission observations may change; signed bytes may not.
    private func retainedCompleteRecord(_ entry: AnyStructuralJournalEntry, input: AnyJSON,
                                        latest: AnyStructuralNativeEnvelope, record: AnyJSON?,
                                        admission: AnyStructuralGroupAdmission = .completeWindow) throws
        -> (receipt: AnyJSON?, record: AnyJSON?) {
        var anchor = record
        var observedReceipt: AnyJSON?, observedRecord: AnyJSON?
        let immutable = ["Contract", "Grammar", "Binding", "EpochCID", "SeedActivationCID", "SeedSHA256",
                         "ExpectedProjectionSHA256", "ChangeID", "RawSHA256", "PayloadSHA256",
                         "NativeParents", "NativeRecordIDs"]
        for observation in entry.observations {
            guard admission.observationRoles.contains(observation.role) else {
                throw AnyStructuralEditorError.invalidContract("complete-window observation route")
            }
            let envelope = try AnyStructuralNativeEnvelope(observation.body)
            guard let candidate = try completeReceipt(envelope, input: input, admission: admission) else { continue }
            if let first = anchor {
                for key in immutable {
                    guard let left = first[key], let right = candidate[key],
                          try AnyStructuralContract.same(left, right) else { throw AnyStructuralEditorError.staleInput }
                }
            } else { anchor = candidate }
            if candidate["NativeRecordObserved"]?.bool == true {
                observedReceipt = envelope.result; observedRecord = candidate
            }
        }
        if record?["NativeRecordObserved"]?.bool == true {
            observedReceipt = latest.result; observedRecord = record
        }
        return (observedReceipt, observedRecord)
    }

    private func retainCompletePhase(_ phase: AnyStructuralCompleteOperationPhase,
                                     entry: AnyStructuralJournalEntry, retain: Bool) throws {
        guard retain else { return }
        guard !completeTerminal(entry) else { throw AnyStructuralEditorError.staleInput }
        let state: String
        switch phase {
        case .captured: state = "captured"
        case .prepared, .pending: state = "pending"
        case .verifiedProvisional: state = "verified-provisional"
        case .conflict: state = "conflict"
        case .refusedBeforePrepare: state = "refused-before-prepare"
        }
        if entry.state != state { try journal.mark(state, operationID: entry.operationID) }
    }

    private func completeGroupObservation(_ entry: AnyStructuralJournalEntry,
                                          phase: AnyStructuralGroupDispatchPhase, retain: Bool) async throws
        -> AnyStructuralCompleteOperationObservation {
        guard let proposal = entry.inputs[AnyStructuralCompleteWindowContract.proposalRole] else {
            guard phase == .status else { throw AnyStructuralEditorError.unresolvedOperation }
            // A retained capture/refusal without a bound input cannot call
            // native status. In particular status never captures or prepares.
            return .init(operationID: entry.operationID, receipt: nil, historicalChangeID: nil,
                         phase: entry.state == "refused-before-prepare" ? .refusedBeforePrepare : .captured,
                         current: nil, outcome: nil, focusID: nil, focusUTF16: nil,
                         nativeFailure: nil, currentReadError: nil)
        }
        let input = try validateCompleteProposal(proposal, entry: entry)
        let dispatch = try await dispatchGroup(input, entry: entry, admission: .completeWindow, phase: phase, retain: retain)
        let retained = try retainedCompleteRecord(completeEntry(entry.operationID), input: input,
                                                 latest: dispatch.response, record: dispatch.receipt)
        let receipt = retained.receipt ?? dispatch.response.result
        let changeID = retained.record?["ChangeID"]?.string
        var outcome: AnyJSON?, window: AnyTorahQuoteRead?, currentError: (any Error)?
        var observedPhase: AnyStructuralCompleteOperationPhase = dispatch.response.failure == nil &&
            dispatch.receipt?["State"]?.string == "prepared" ? .prepared : .pending
        var focus: (String, Int)?
        if let changeID {
            observedPhase = .pending
            do {
                guard let originalInput = input["Input"] else {
                    throw AnyStructuralEditorError.invalidContract("retained complete input")
                }
                let epoch = try originalInput.requireString("EpochCID")
                let read = try await readCompleteWindow(epoch)
                guard let record = retained.record,
                      record["SeedActivationCID"]?.string.map({ AnyStructuralContract.exact($0, read.editor.seedCID) }) == true,
                      record["SeedSHA256"]?.string == read.editor.seedSHA256 else {
                    throw AnyStructuralEditorError.invalidContract("complete receipt/current seed join")
                }
                window = read
                outcome = try read.editor.outcome(changeID)
                if let status = outcome?["Status"]?.string {
                    if status == "conflict" || status == "permanent-tombstone" {
                        observedPhase = .conflict
                    } else if status == "applied-provisionally", dispatch.response.failure == nil,
                              dispatch.receipt?["NativeRecordObserved"]?.bool == true {
                        observedPhase = .verifiedProvisional
                        focus = try focusInProposal(proposal, receipt: record, read: read.editor)
                    }
                }
            } catch {
                try Task.checkCancellation()
                // A current read may fail while the earlier ACK remains valid.
                // Revalidate actual owner/run before returning retained DATA;
                // retirement or a changed owner still throws through the borrow.
                try await requireCompleteService(mutation: false)
                currentError = error; observedPhase = .pending
                window = nil; outcome = nil; focus = nil
            }
        }
        try retainCompletePhase(observedPhase, entry: entry, retain: retain)
        return .init(operationID: entry.operationID, receipt: receipt, historicalChangeID: changeID,
                     phase: observedPhase, current: window, outcome: outcome,
                     focusID: focus?.0, focusUTF16: focus?.1, nativeFailure: dispatch.response.failure,
                     currentReadError: currentError)
    }

    private func validateQuoteInput(_ input: AnyJSON, entry: AnyStructuralJournalEntry) throws {
        guard let fields = input.object, Set(fields.keys) == Set(["Contract", "Binding", "Compound"]),
              input["Contract"]?.string == AnyTorahQuoteContract.contract,
              let compound = input["Compound"], let body = compound.object,
              Set(body.keys) == Set(["Contract", "OperationID", "Baseline", "Group", "QuoteBirth", "QuoteUTF8", "QuoteDirection", "Source"]),
              compound["Contract"]?.string == AnyTorahQuoteContract.contract,
              compound["OperationID"]?.string == entry.operationID,
              compound["QuoteBirth"]?.integer == 0,
              compound["QuoteUTF8"] == entry.request["QuoteUTF8"],
              compound["QuoteDirection"] == entry.request["QuoteDirection"],
              compound["QuoteDirection"]?.string.flatMap(AnyTorahQuoteDirection.init(rawValue:)) != nil,
              compound["Group"]?["Epoch"] == entry.request["EpochCID"],
              let baseline = compound["Baseline"], let baselineFields = baseline.object,
              Set(baselineFields.keys) == Set(["SeedActivationCID", "SeedSHA256", "ProjectionSHA256",
                                              "NativeParents", "Placement", "AnchorID", "Selection"]),
              baseline["SeedActivationCID"] == entry.request["ExpectedSeedActivationCID"],
              baseline["SeedSHA256"] == entry.request["ExpectedSeedSHA256"],
              baseline["ProjectionSHA256"] == entry.request["ExpectedProjectionSHA256"],
              baseline["Placement"] == entry.request["Placement"],
              let parents = baseline["NativeParents"], let requested = entry.request["ExpectedNativeParents"],
              let selection = baseline["Selection"], let expectedSelection = entry.request["Selection"],
              try AnyStructuralContract.same(parents, requested),
              try AnyStructuralContract.same(selection, expectedSelection),
              try AnyTorahQuoteSourceCapture(native: compound["Source"] ?? .null)
                    == AnyTorahQuoteSourceCapture(native: entry.request["Source"] ?? .null) else {
            throw AnyTorahQuoteError.staleInput
        }
        let anchor = try AnyStructuralContract.id(baseline.requireString("AnchorID"))
        if entry.request["Placement"]?.string == "before-target" {
            guard entry.request["TargetBlockID"]?.string?.utf8.elementsEqual(anchor.utf8) == true else {
                throw AnyTorahQuoteError.staleInput
            }
        }
        let actual = try AnyStructuralBinding(input["Binding"] ?? .null, lowerCase: false)
        try actual.require(workspace: workspace, objectID: objectID,
                           operationID: entry.operationID, storeID: storeID)
        // Group/canonical validation remains ORIGINAL native authority. This
        // host compares capture and frozen input; it never manufactures Group.
        storeID = actual.storeID
    }

    private func quoteObservation(entry: AnyStructuralJournalEntry, role: String, retain: Bool) async throws
        -> AnyTorahQuoteInsertionObservation {
        guard let input = entry.inputs["torah-quote"] else { throw AnyStructuralEditorError.unresolvedOperation }
        try validateQuoteInput(input, entry: entry)
        let envelope = try await send("torah-quote/" + role, input,
                                      operationID: retain ? entry.operationID : nil)
        let output = try decodeQuoteObservation(envelope, input: input, entry: entry)
        if retain {
            var state = "pending"
            if output.nativeFailure == nil, output.currentState == "ready",
               let status = output.current?["Outcome"]?["Status"]?.string {
                if status == "applied-provisionally" { state = "verified-provisional" }
                else if status == "conflict" || status == "permanent-tombstone" { state = "conflict" }
            }
            if entry.state != state { try journal.mark(state, operationID: entry.operationID) }
        }
        return output
    }

    private func decodeQuoteObservation(_ envelope: AnyStructuralNativeEnvelope, input: AnyJSON,
                                         entry: AnyStructuralJournalEntry) throws -> AnyTorahQuoteInsertionObservation {
        guard let value = envelope.result else {
            guard let failure = envelope.failure else { throw AnyTorahQuoteError.invalidNativeResponse }
            return .init(operationID: entry.operationID, receipt: nil, historicalChangeID: nil,
                         currentState: "unknown", current: nil, nativeFailure: failure, original: failure)
        }
        guard let fields = value.object,
              Set(fields.keys) == Set(["Contract", "Receipt", "CurrentState", "Current"]),
              value["Contract"]?.string == AnyTorahQuoteContract.contract,
              let state = value["CurrentState"]?.string, ["ready", "unknown", "unavailable"].contains(state) else {
            throw AnyTorahQuoteError.invalidNativeResponse
        }
        let receipt = value["Receipt"] == .null ? nil : value["Receipt"]
        var observedChange: String?
        if let receipt {
            guard let receiptFields = receipt.object,
                  Set(receiptFields.keys) == Set(["Contract", "Record", "InputSHA256", "SourceSHA256", "BirthOrdinal", "FinalBlockID"]),
                  receipt["Contract"]?.string == AnyTorahQuoteContract.contract,
                  receipt["BirthOrdinal"]?.integer == 0, let record = receipt["Record"], record.object != nil else {
                throw AnyTorahQuoteError.invalidNativeResponse
            }
            _ = try AnyStructuralContract.digest(receipt.requireString("InputSHA256"))
            _ = try AnyStructuralContract.digest(receipt.requireString("SourceSHA256"))
            let finalID = try AnyStructuralContract.id(receipt.requireString("FinalBlockID"))
            let actual = try AnyStructuralBinding(record["Binding"] ?? .null, lowerCase: false)
            let expected = try AnyStructuralBinding(input["Binding"] ?? .null, lowerCase: false)
            try actual.require(workspace: workspace, objectID: objectID,
                               operationID: expected.operationID, storeID: expected.storeID)
            let baseline = input["Compound"]?["Baseline"] ?? .null
            guard record["Contract"]?.string == AnyTorahQuoteContract.contract,
                  record["Grammar"]?.string == AnyTorahQuoteContract.contract,
                  record["EpochCID"] == input["Compound"]?["Group"]?["Epoch"],
                  record["SeedActivationCID"] == baseline["SeedActivationCID"],
                  record["SeedSHA256"] == baseline["SeedSHA256"],
                  record["ExpectedProjectionSHA256"] == baseline["ProjectionSHA256"],
                  record["CurrentWriterLeaseGranted"]?.bool == false,
                  record["ProjectionQualified"]?.bool == false,
                  record["GlobalConflictAcceptanceFinal"]?.bool == false,
                  record["CurrentWriterCheckedAtAdmission"]?.bool != nil,
                  record["CandidateSemanticsCheckedAtAdmission"]?.bool != nil,
                  let observed = record["NativeRecordObserved"]?.bool,
                  let nativeState = record["State"]?.string,
                  ["prepared", "obsolete", "outcome-pending", "stored-awaiting-current-read"].contains(nativeState),
                  let actualParents = record["NativeParents"], let expectedParents = baseline["NativeParents"],
                  try AnyStructuralContract.same(actualParents, expectedParents) else {
                throw AnyTorahQuoteError.invalidNativeResponse
            }
            let change = try AnyStructuralContract.id(record.requireString("ChangeID"))
            _ = try AnyStructuralContract.digest(record.requireString("RawSHA256"))
            _ = try AnyStructuralContract.digest(record.requireString("PayloadSHA256"))
            let ids = try AnyStructuralContract.strings(record["NativeRecordIDs"], maximum: 2049, allowEmpty: false)
            guard ids.count == 2, ids[0] != ids[1], ids[1].utf8.elementsEqual(finalID.utf8) else {
                throw AnyTorahQuoteError.invalidNativeResponse
            }
            if observed { observedChange = change }
            // These are ORIGINAL native-produced digests. Swift does not hash
            // a reordered/escaped JSON re-encoding to manufacture a native CID.
            for observation in entry.observations {
                if let old = try AnyStructuralNativeEnvelope(observation.body).result?["Receipt"], old != .null {
                    for key in ["InputSHA256", "SourceSHA256", "BirthOrdinal", "FinalBlockID"] {
                        guard old[key] == receipt[key] else { throw AnyTorahQuoteError.staleInput }
                    }
                    guard old["Record"]?["ChangeID"] == record["ChangeID"],
                          old["Record"]?["RawSHA256"] == record["RawSHA256"],
                          old["Record"]?["PayloadSHA256"] == record["PayloadSHA256"] else {
                        throw AnyTorahQuoteError.staleInput
                    }
                }
            }
        }
        let current = value["Current"] == .null ? nil : value["Current"]
        if state == "ready" {
            guard let current, let currentFields = current.object, let receipt, let observedChange,
                  Set(currentFields.keys) == Set(["EpochCID", "SeedActivationCID", "SeedSHA256", "HistorySHA256",
                    "ProjectionSHA256", "NativeFrontier", "Outcome", "FinalTargetState", "FinalTargetReachable",
                    "CurrentSignedFrontierVerified", "WholeGroupSemanticsVerified", "AtomicallyPublished", "Provisional",
                    "CurrentWriterLeaseGranted", "GlobalConflictAcceptanceFinal"]),
                  current["CurrentSignedFrontierVerified"]?.bool == true,
                  current["WholeGroupSemanticsVerified"]?.bool == true,
                  current["AtomicallyPublished"]?.bool == true, current["Provisional"]?.bool == true,
                  current["CurrentWriterLeaseGranted"]?.bool == false,
                  current["GlobalConflictAcceptanceFinal"]?.bool == false,
                  current["EpochCID"] == receipt["Record"]?["EpochCID"],
                  current["SeedActivationCID"] == receipt["Record"]?["SeedActivationCID"],
                  current["SeedSHA256"] == receipt["Record"]?["SeedSHA256"],
                  let target = current["FinalTargetState"]?.string.flatMap(AnyTorahQuoteTargetState.init(rawValue:)),
                  current["FinalTargetReachable"]?.bool == (target == .active) else {
                throw AnyTorahQuoteError.incompleteClosure
            }
            _ = try AnyStructuralContract.digest(current.requireString("HistorySHA256"))
            _ = try AnyStructuralContract.digest(current.requireString("ProjectionSHA256"))
            let frontier = try AnyStructuralContract.strings(current["NativeFrontier"], maximum: 32, allowEmpty: false)
            guard !frontier.isEmpty, Set(frontier.map(AnyStructuralContract.key)).count == frontier.count else {
                throw AnyTorahQuoteError.incompleteClosure
            }
            let outcome = try AnyTorahQuoteOutcome(native: current["Outcome"] ?? .null)
            guard outcome.changeID.utf8.elementsEqual(observedChange.utf8),
                  (target != .active && target != .inactive) || outcome.status == .appliedProvisionally,
                  target != .notApplied || outcome.status != .appliedProvisionally else {
                throw AnyTorahQuoteError.incompleteClosure
            }
        } else if current != nil { throw AnyTorahQuoteError.incompleteClosure }
        return .init(operationID: entry.operationID, receipt: receipt, historicalChangeID: observedChange,
                     currentState: state, current: current, nativeFailure: envelope.failure, original: value)
    }


    /// Every actual experimental capture/prepare/commit rechecks the original
    /// family parser and current bound capability. This is admission only; all
    /// sends, ACK retention, shared dispatch and native inputs stay original.
    private func requireExperimentalService(_ family: AnyManagedStructuralWriterContract) async throws {
        guard let experimental = experimentalAdmission else { return }
        guard active else { throw AnyStructuralEditorError.sessionClosed }
        let client = client, session = session, binding = binding, authorize = authorize
        let workspace = workspace, objectID = objectID
        try await session.perform { lease in
            let value = try await client.requestStructuralJSON(method: "GET",
                path: Self.path(workspace: workspace, objectID: objectID, role: "capabilities"),
                binding: binding, authorize: { try await lease.validate(); try await authorize() })
            try experimental.require(value, family: family, binding: binding, session: session)
            try await client.requireNativeAccountRun(binding)
            try await lease.validate(); try await authorize(); try Task.checkCancellation()
        }
        guard active else { throw AnyStructuralEditorError.sessionClosed }
    }

    private func requireExperimentalSend(_ role: String, operationID: String?) async throws {
        guard experimentalAdmission != nil else { return }
        let family = try AnyManagedExperimentalStructuralRoute.mutationFamily(role)
        if ["keyboard/capture", "group/prepare", "group/commit", "group/status"].contains(role) {
            guard let operationID, try journal.entry(operationID).kind == "keyboard" else {
                throw AnyStructuralEditorError.invalidContract("experimental original-v2 route")
            }
        }
        if let family { try await requireExperimentalService(family) }
    }

    private func send(_ role: String, _ input: AnyJSON, operationID: String? = nil) async throws -> AnyStructuralNativeEnvelope {
        guard active else { throw AnyStructuralEditorError.sessionClosed }
        try await requireExperimentalSend(role, operationID: operationID)
        let client = client, session = session, binding = binding, journal = journal
        let authorize = authorize, objectID = objectID, workspace = workspace
        if let operationID, AnyStructuralManagedAssetContract.isJournalKind(try journal.entry(operationID).kind) {
            try journal.beginAssetDispatch(operationID: operationID, role: role, input: input)
        } else if let operationID, AnyStructuralTableRelationContract.isJournalKind(try journal.entry(operationID).kind) {
            try journal.beginTableRelationDispatch(operationID: operationID, role: role, input: input)
        }
        let body = try await session.perform { lease in
            guard lease.generation == session.generation,
                  AnyStructuralContract.exact(lease.workspace.accountID, workspace.accountID),
                  AnyStructuralContract.exact(lease.workspace.spaceID, workspace.spaceID) else {
                throw AnyStructuralEditorError.wrongScope
            }
            let response = try await client.requestStructuralJSON(method: "POST",
                path: Self.path(workspace: workspace, objectID: objectID, role: role),
                body: input, binding: binding,
                authorize: { try await lease.validate(); try await authorize() })
            if let operationID {
                // No awaited lifetime check intervenes between the received
                // bound response and durable retention in its original scope.
                try journal.observe(response, role: role, operationID: operationID)
            }
            return response
        }
        guard active else { throw AnyStructuralEditorError.sessionClosed }
        return try .init(body)
    }

    private func discovery() async throws -> AnyStructuralRead? {
        let body = try await send("discover", .object([
            "Contract": .string(AnyStructuralContract.discovery), "ObjectID": .string(objectID)
        ])).requireResult()
        guard body["Contract"]?.string == AnyStructuralContract.discovery,
              body["CurrentSignedFrontierVerified"]?.bool == true,
              body["CurrentStoreWriterCheckedAtCapture"]?.bool == true,
              body["CurrentWriterLeaseGranted"]?.bool == false,
              let absent = body["EpochAbsent"]?.bool, let provenance = body["Binding"] else {
            throw AnyStructuralEditorError.invalidContract("native discovery")
        }
        let actual = try AnyStructuralBinding(provenance, lowerCase: true, allowNoOperation: true)
        try actual.require(workspace: workspace, objectID: objectID, operationID: "", storeID: storeID)
        _ = try AnyStructuralContract.digest(body.requireString("HistorySHA256"))
        let frontier = try AnyStructuralContract.strings(body["NativeFrontier"], maximum: 32, allowEmpty: false)
        guard !frontier.isEmpty else { throw AnyStructuralEditorError.invalidContract("discovery frontier") }
        storeID = actual.storeID
        if absent {
            guard body["Read"] == .null else { throw AnyStructuralEditorError.invalidContract("absence is not a Read") }
            current = nil; return nil
        }
        guard let value = body["Read"], value != .null else { throw AnyStructuralEditorError.invalidContract("missing discovered projection") }
        let read = try AnyStructuralRead(value, workspace: workspace, objectID: objectID)
        guard Set(frontier.map(AnyStructuralContract.key)) == Set(read.frontier.map(AnyStructuralContract.key)),
              body["HistorySHA256"]?.string == read.historySHA256 else {
            throw AnyStructuralEditorError.invalidContract("discovery/read join")
        }
        current = read; return read
    }

    public func open() async throws -> AnyStructuralOperationState {
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        try beginManagedCompleteNative(.read)
        #else
        try begin()
        #endif
        defer { finishOperation() }
        let read = try await discovery()
        if let entry = try journal.unresolved(objectID: objectID) {
            return .pending(operationID: entry.operationID, phase: entry.kind, read: read)
        }
        return read.map(AnyStructuralOperationState.current) ?? .absent
    }

    /// Explicit initial activation. A prior ambiguous attempt is never replaced.
    /// Both operation IDs are durable before the first capture/prepare call.
    public func activate() async throws -> AnyStructuralOperationState {
        guard experimentalAdmission == nil else { throw AnyStructuralEditorError.unqualifiedRuntime }
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        try beginManagedCompleteNative(.activation)
        #else
        try begin()
        #endif
        defer { finishOperation() }
        if let old = try journal.unresolved(objectID: objectID) {
            return .pending(operationID: old.operationID, phase: old.kind, read: current)
        }
        if let read = try await discovery() { return .current(read) }
        let seed = AnyStructuralContract.newOperation(), epoch = AnyStructuralContract.newOperation()
        let request: AnyJSON = .object([
            "seedOperationID": .string(seed), "epochOperationID": .string(epoch),
            "StoreID": .string(storeID ?? "")
        ])
        try journal.reserve(objectID: objectID, operationID: seed, kind: "activation", request: request)
        return try await resumeActivation(try journal.entry(seed), commit: true)
    }

    /// User-requested continuation always uses the already retained inputs.
    /// Cold open itself performs no prepare/commit or automatic retry.
    public func resumePending() async throws -> AnyStructuralOperationState {
        try begin(); defer { finishOperation() }
        guard let entry = try journal.unresolved(objectID: objectID) else {
            return try await discovery().map(AnyStructuralOperationState.current) ?? .absent
        }
        if experimentalAdmission != nil, entry.kind != "keyboard" {
            throw AnyStructuralEditorError.invalidContract("experimental intent requires its exact named route")
        }
        guard entry.kind != AnyTorahQuoteContract.contract else { throw AnyTorahQuoteError.compoundMutationUnsupported }
        guard entry.kind != AnyStructuralCompleteWindowContract.contract else {
            throw AnyStructuralEditorError.invalidContract("complete-window intent requires its explicit route")
        }
        _ = try await discovery()
        if entry.kind == "activation" { return try await resumeActivation(entry, commit: true) }
        return try await resumeGroup(entry, commit: true)
    }

    public func reconcile() async throws -> AnyStructuralOperationState {
        try begin(); defer { finishOperation() }
        guard let entry = try journal.unresolved(objectID: objectID) else {
            return try await discovery().map(AnyStructuralOperationState.current) ?? .absent
        }
        if experimentalAdmission != nil, entry.kind != "keyboard" {
            throw AnyStructuralEditorError.invalidContract("experimental intent requires its exact named route")
        }
        guard entry.kind != AnyTorahQuoteContract.contract else { throw AnyTorahQuoteError.compoundMutationUnsupported }
        guard entry.kind != AnyStructuralCompleteWindowContract.contract else {
            throw AnyStructuralEditorError.invalidContract("complete-window intent requires its explicit route")
        }
        _ = try await discovery()
        if entry.kind == "activation" { return try await resumeActivation(entry, commit: false) }
        return try await resumeGroup(entry, commit: false)
    }

    private func pending(_ entry: AnyStructuralJournalEntry, phase: String) throws -> AnyStructuralOperationState {
        try journal.mark("pending", operationID: entry.operationID)
        return .pending(operationID: entry.operationID, phase: phase, read: current)
    }

    private func activationReceipt(_ envelope: AnyStructuralNativeEnvelope, input: AnyJSON, epoch: Bool) throws -> AnyJSON? {
        guard let value = envelope.result else { return nil }
        let bindingKey = epoch ? "Binding" : "binding", contractKey = epoch ? "Contract" : "contract"
        let actual = try AnyStructuralBinding(value[bindingKey] ?? .null, lowerCase: true)
        let expected = try AnyStructuralBinding(input[bindingKey] ?? .null, lowerCase: true)
        try actual.require(workspace: workspace, objectID: objectID, operationID: expected.operationID, storeID: expected.storeID)
        let seedKey = epoch ? "SeedSHA256" : "seedSHA256"
        let expectedSeed = try input.requireString(epoch ? "ExpectedSeedSHA256" : "expectedSeedSHA256")
        guard value[contractKey]?.string == (epoch ? AnyStructuralContract.service : AnyStructuralContract.activation),
              value[seedKey]?.string == expectedSeed,
              value[epoch ? "ProjectionQualified" : "projectionQualified"]?.bool == false,
              let state = value[epoch ? "State" : "state"]?.string,
              ["prepared","obsolete","outcome-pending","stored-awaiting-projection"].contains(state) else {
            throw AnyStructuralEditorError.invalidContract("record receipt")
        }
        if epoch {
            guard value["Grammar"]?.string == AnyStructuralContract.grammar,
                  value["SeedActivationCID"]?.string == input["SeedActivationCID"]?.string else {
                throw AnyStructuralEditorError.invalidContract("epoch seed receipt")
            }
        }
        return value
    }

    private func resumeActivation(_ original: AnyStructuralJournalEntry, commit: Bool) async throws -> AnyStructuralOperationState {
        var entry = original
        guard entry.kind == "activation", let expectedStore = entry.request["StoreID"]?.string,
              expectedStore == storeID else { throw AnyStructuralEditorError.wrongScope }
        let seedID = try entry.request.requireString("seedOperationID")
        let epochID = try entry.request.requireString("epochOperationID")
        guard seedID == entry.operationID, seedID != epochID else { throw AnyStructuralEditorError.invalidContract("distinct operations") }
        if entry.inputs["seed"] == nil {
            guard commit else { return try pending(entry, phase: "seed capture") }
            let capture = try await send("activation/capture", .object([
                "contract": .string(AnyStructuralContract.activation), "objectId": .string(objectID),
                "operationId": .string(seedID)
            ]), operationID: entry.operationID).requireResult()
            guard capture["contract"]?.string == AnyStructuralContract.activation,
                  capture["currentWriterCheckedAtCapture"]?.bool == true,
                  capture["projectionQualified"]?.bool == false else {
                throw AnyStructuralEditorError.invalidContract("seed capture")
            }
            let identity = try AnyStructuralBinding(capture["binding"] ?? .null, lowerCase: true)
            try identity.require(workspace: workspace, objectID: objectID, operationID: seedID, storeID: storeID)
            let seedSHA = try AnyStructuralContract.digest(capture.requireString("seedSHA256"))
            let input: AnyJSON = .object(["contract": .string(AnyStructuralContract.activation),
                "binding": identity.json(operation: seedID, lowerCase: true), "expectedSeedSHA256": .string(seedSHA)])
            try journal.bindInput(input, role: "seed", operationID: entry.operationID)
            entry = try journal.entry(entry.operationID)
        }
        let seedInput = entry.inputs["seed"]!
        let seedResponse: AnyStructuralNativeEnvelope
        if commit {
            let prepared = try await send("activation/prepare", seedInput, operationID: entry.operationID)
            guard let receipt = try activationReceipt(prepared, input: seedInput, epoch: false),
                  prepared.failure == nil, receipt["state"]?.string != "obsolete" else { return try pending(entry, phase: "seed prepare") }
            seedResponse = try await send("activation/commit", seedInput, operationID: entry.operationID)
        } else {
            seedResponse = try await send("activation/status", .object([
                "contract": .string(AnyStructuralContract.activation), "binding": seedInput["binding"]!
            ]), operationID: entry.operationID)
        }
        guard let seed = try activationReceipt(seedResponse, input: seedInput, epoch: false),
              seedResponse.failure == nil, seed["nativeRecordObserved"]?.bool == true,
              seed["state"]?.string == "stored-awaiting-projection" else { return try pending(entry, phase: "seed status") }
        let seedCID = try AnyStructuralContract.id(seed.requireString("changeId"))
        let seedSHA = try AnyStructuralContract.digest(seed.requireString("seedSHA256"))
        if entry.inputs["epoch"] == nil {
            let identity = try AnyStructuralBinding(seed["binding"]!, lowerCase: true)
            let input: AnyJSON = .object(["Contract": .string(AnyStructuralContract.service),
                "Binding": identity.json(operation: epochID, lowerCase: true),
                "SeedActivationCID": .string(seedCID), "ExpectedSeedSHA256": .string(seedSHA)])
            try journal.bindInput(input, role: "epoch", operationID: entry.operationID)
            entry = try journal.entry(entry.operationID)
        }
        let epochInput = entry.inputs["epoch"]!
        guard epochInput["SeedActivationCID"]?.string == seedCID,
              epochInput["ExpectedSeedSHA256"]?.string == seedSHA else { throw AnyStructuralEditorError.staleInput }
        let epochResponse: AnyStructuralNativeEnvelope
        if commit {
            let prepared = try await send("epoch/prepare", epochInput, operationID: entry.operationID)
            guard let receipt = try activationReceipt(prepared, input: epochInput, epoch: true),
                  prepared.failure == nil, receipt["State"]?.string != "obsolete" else { return try pending(entry, phase: "epoch prepare") }
            epochResponse = try await send("epoch/commit", epochInput, operationID: entry.operationID)
        } else {
            epochResponse = try await send("epoch/status", epochInput, operationID: entry.operationID)
        }
        guard let epoch = try activationReceipt(epochResponse, input: epochInput, epoch: true),
              epochResponse.failure == nil, epoch["NativeRecordObserved"]?.bool == true,
              epoch["State"]?.string == "stored-awaiting-projection" else { return try pending(entry, phase: "epoch status") }
        let epochCID = try AnyStructuralContract.id(epoch.requireString("ChangeID"))
        let read = try await readCurrent(epochCID)
        guard read.seedCID == seedCID, read.seedSHA256 == seedSHA else { throw AnyStructuralEditorError.invalidContract("independent activation read") }
        try journal.mark("verified-provisional", operationID: entry.operationID)
        return .verifiedProvisional(operationID: entry.operationID, changeID: epochCID, read: read, focusID: nil, focusUTF16: nil)
    }

    private func readCurrent(_ epoch: String) async throws -> AnyStructuralRead {
        let value = try await send("read", .object([
            "Contract": .string(AnyStructuralContract.service), "ObjectID": .string(objectID), "EpochCID": .string(epoch)
        ])).requireResult()
        let read = try AnyStructuralRead(value, workspace: workspace, objectID: objectID, expectedEpoch: epoch)
        current = read; return read
    }

    public func apply(_ input: AnyStructuralKeyboardInput) async throws -> AnyStructuralOperationState {
        try begin(); defer { finishOperation() }
        try await requireExperimentalService(.keyboard)
        guard let read = current, read.projectionSHA256 == input.request["ExpectedProjectionSHA256"]?.string,
              input.request["ObjectID"]?.string == objectID else { throw AnyStructuralEditorError.staleInput }
        try journal.reserve(objectID: objectID, operationID: input.operationID, kind: "keyboard", request: input.request)
        return try await resumeGroup(try journal.entry(input.operationID), commit: true)
    }

    public func inverse(changeID: String, redo: Bool) async throws -> AnyStructuralOperationState {
        guard experimentalAdmission == nil else { throw AnyStructuralEditorError.unqualifiedRuntime }
        try begin(); defer { finishOperation() }
        guard let read = current else { throw AnyStructuralEditorError.unavailable }
        let operation = AnyStructuralContract.newOperation()
        let request: AnyJSON = .object(["Contract": .string(AnyStructuralContract.service),
            "ObjectID": .string(objectID), "EpochCID": .string(read.epochCID),
            "TargetChangeID": .string(try AnyStructuralContract.id(changeID)),
            "OperationID": .string(operation), "Kind": .string(redo ? "redo" : "undo")])
        try journal.reserve(objectID: objectID, operationID: operation, kind: "inverse", request: request)
        return try await resumeGroup(try journal.entry(operation), commit: true)
    }

    private func validateGroup(_ input: AnyJSON, entry: AnyStructuralJournalEntry,
                               keyboardRequest: AnyJSON? = nil) throws {
        let request = keyboardRequest ?? entry.request
        guard input["Contract"]?.string == AnyStructuralContract.service,
              input["EpochCID"]?.string == request["EpochCID"]?.string,
              input["Group"]?["Epoch"]?.string == input["EpochCID"]?.string else {
            throw AnyStructuralEditorError.invalidContract("group proposal")
        }
        if entry.kind == "keyboard" || keyboardRequest != nil {
            guard input["ExpectedProjectionSHA256"]?.string == request["ExpectedProjectionSHA256"]?.string,
                  let parents = input["ExpectedNativeParents"], let requested = request["ExpectedNativeParents"],
                  try AnyStructuralContract.same(parents, requested) else { throw AnyStructuralEditorError.staleInput }
        }
        let actual = try AnyStructuralBinding(input["Binding"] ?? .null, lowerCase: false)
        try actual.require(workspace: workspace, objectID: objectID, operationID: entry.operationID, storeID: storeID)
    }

    private func groupReceipt(_ envelope: AnyStructuralNativeEnvelope, input: AnyJSON) throws -> AnyJSON? {
        guard let receipt = envelope.result else { return nil }
        return try checkedGroupReceipt(receipt, input: input)
    }

    private func checkedGroupReceipt(_ receipt: AnyJSON, input: AnyJSON) throws -> AnyJSON {
        let actual = try AnyStructuralBinding(receipt["Binding"] ?? .null, lowerCase: false)
        let expected = try AnyStructuralBinding(input["Binding"] ?? .null, lowerCase: false)
        try actual.require(workspace: workspace, objectID: objectID, operationID: expected.operationID, storeID: expected.storeID)
        guard receipt["Contract"]?.string == AnyStructuralContract.service,
              receipt["Grammar"]?.string == AnyStructuralContract.grammar,
              receipt["EpochCID"]?.string == input["EpochCID"]?.string,
              receipt["SeedActivationCID"]?.string == input["SeedActivationCID"]?.string,
              receipt["SeedSHA256"]?.string == input["ExpectedSeedSHA256"]?.string,
              receipt["ExpectedProjectionSHA256"]?.string == input["ExpectedProjectionSHA256"]?.string,
              receipt["CurrentWriterLeaseGranted"]?.bool == false,
              receipt["ProjectionQualified"]?.bool == false,
              receipt["GlobalConflictAcceptanceFinal"]?.bool == false,
              receipt["CurrentWriterCheckedAtAdmission"]?.bool != nil,
              receipt["CandidateSemanticsCheckedAtAdmission"]?.bool != nil,
              let state = receipt["State"]?.string,
              ["prepared","obsolete","outcome-pending","stored-awaiting-current-read"].contains(state) else {
            throw AnyStructuralEditorError.invalidContract("group receipt")
        }
        return receipt
    }

    /// One original dispatch worker for the explicitly selected admissions.
    /// Only the route/outer receipt differs. The sender retains ACKs before any
    /// awaited delivery check; no complete-window path can enter original v2.
    private func dispatchGroup(_ input: AnyJSON, entry: AnyStructuralJournalEntry,
                               admission: AnyStructuralGroupAdmission, phase: AnyStructuralGroupDispatchPhase,
                               retain: Bool) async throws -> AnyStructuralGroupDispatch {
        if admission == .originalV2 {
            guard (entry.kind == "keyboard" || entry.kind == "inverse"),
                  phase == .prepareAndCommit || phase == .status, retain else {
                throw AnyStructuralEditorError.invalidContract("original group dispatch")
            }
            try validateGroup(input, entry: entry)
        } else if admission == .completeWindow {
            guard entry.kind == AnyStructuralCompleteWindowContract.contract,
                  phase != .prepareAndCommit,
                  let proposal = entry.inputs[AnyStructuralCompleteWindowContract.proposalRole],
                  try AnyStructuralContract.same(validateCompleteProposal(proposal, entry: entry), input),
                  !retain || !completeTerminal(entry) else {
                throw AnyStructuralEditorError.invalidContract("complete-window group dispatch")
            }
        } else if admission == .tableSource {
            guard entry.kind == AnyStructuralTableSourceContract.journalKind, phase != .prepareAndCommit,
                  try AnyStructuralContract.same(tableRelationInput(entry), input),
                  !retain || !completeTerminal(entry) else {
                throw AnyStructuralEditorError.invalidContract("table source group dispatch")
            }
        } else if admission == .assetReference {
            guard entry.kind == AnyStructuralManagedAssetContract.referenceJournal,
                  phase != .prepareAndCommit,
                  try AnyStructuralContract.same(assetInput(entry), input),
                  !retain || !completeTerminal(entry) else {
                throw AnyStructuralEditorError.invalidContract("asset reference group dispatch")
            }
        } else {
            guard entry.kind == AnyStructuralRichContract.contract,
                  phase != .prepareAndCommit,
                  let proposal = entry.inputs[AnyStructuralRichContract.proposalRole],
                  try AnyStructuralContract.same(validateRichProposal(proposal, entry: entry), input),
                  !retain || !completeTerminal(entry) else {
                throw AnyStructuralEditorError.invalidContract("rich group dispatch")
            }
        }
        let response: AnyStructuralNativeEnvelope
        if phase == .prepareAndCommit {
            let prepared = try await send("group/prepare", input, operationID: entry.operationID)
            if let refusal = try await unreservedAdmissionConflict(prepared, input: input, entry: entry) {
                return .init(response: prepared, receipt: nil, stoppedAtPrepare: true, originalRefusal: refusal)
            }
            guard let receipt = try groupReceipt(prepared, input: input), prepared.failure == nil,
                  receipt["State"]?.string != "obsolete" else {
                return .init(response: prepared, receipt: nil, stoppedAtPrepare: true, originalRefusal: nil)
            }
            response = try await send("group/commit", input, operationID: entry.operationID)
        } else {
            response = try await send(admission.prefix + phase.rawValue, input,
                                      operationID: retain ? entry.operationID : nil)
        }
        let receipt: AnyJSON?
        switch admission {
        case .originalV2: receipt = try groupReceipt(response, input: input)
        case .completeWindow: receipt = try completeReceipt(response, input: input)
        case .completeRich: receipt = try completeReceipt(response, input: input, admission: .completeRich)
        case .assetReference: receipt = try completeReceipt(response, input: input, admission: .assetReference)
        case .tableSource: receipt = try completeReceipt(response, input: input, admission: .tableSource)
        }
        return .init(response: response, receipt: receipt, stoppedAtPrepare: false, originalRefusal: nil)
    }

    private func unreservedAdmissionConflict(_ prepared: AnyStructuralNativeEnvelope,
        input: AnyJSON, entry: AnyStructuralJournalEntry) async throws -> AnyStructuralOperationState? {
        guard prepared.result == nil, let failure = prepared.failure,
              failure["kind"]?.string == "rejected", let conflict = failure["conflict"],
              let code = conflict["Code"]?.string, !code.isEmpty,
              let change = conflict["ChangeID"]?.string, !change.isEmpty else { return nil }
        let status = try await send("group/status", input, operationID: entry.operationID)
        // Exact original public status failure, also required by the original
        // real-Store inverse cohort. Every other status stays unresolved.
        guard status.result == nil, status.failure?["kind"]?.string == "native",
              status.failure?["message"]?.string == "migration intent: preparation not found" else { return nil }
        let read = try await readCurrent(try input.requireString("EpochCID"))
        guard try read.outcome(change) == nil else { return nil }
        try journal.mark("conflict", operationID: entry.operationID)
        // This is a retained admission refusal plus an independently observed
        // current read, never a fabricated signed group outcome.
        return .conflict(operationID: entry.operationID, outcome: .object([
            "nativeAdmissionFailure": failure, "originalReservationStatus": status.failure!
        ]), read: read)
    }

    private func resumeGroup(_ original: AnyStructuralJournalEntry, commit: Bool) async throws -> AnyStructuralOperationState {
        if experimentalAdmission != nil, original.kind != "keyboard" {
            throw AnyStructuralEditorError.invalidContract("experimental original-v2 kind")
        }
        var entry = original
        guard entry.kind == "keyboard" || entry.kind == "inverse" else { throw AnyStructuralEditorError.invalidContract("intent kind") }
        if entry.inputs["group"] == nil {
            guard commit else { return try pending(entry, phase: "read-only proposal capture") }
            let role = entry.kind == "keyboard" ? "keyboard/capture" : "inverse/capture"
            let captured = try await send(role, entry.request, operationID: entry.operationID)
            if captured.failure != nil {
                // Both routes are capture-only; no prepare/commit was sent.
                try journal.mark("refused-before-prepare", operationID: entry.operationID)
                throw AnyStructuralEditorError.native(captured.failure?["kind"]?.string ?? "capture")
            }
            let proposal = try captured.requireResult()
            guard proposal["CurrentStoreWriterCheckedAtCapture"]?.bool == true,
                  proposal["CurrentWriterLeaseGranted"]?.bool == false,
                  let input = proposal["Input"] else { throw AnyStructuralEditorError.invalidContract("native proposal") }
            if entry.kind == "keyboard" {
                guard proposal["Contract"]?.string == AnyStructuralContract.keyboard,
                      let echoed = proposal["Request"], try AnyStructuralContract.same(echoed, entry.request) else {
                    throw AnyStructuralEditorError.staleInput
                }
            } else {
                guard proposal["Contract"]?.string == AnyStructuralContract.service,
                      proposal["RetainedAppliedReceiptVerified"]?.bool == true,
                      // The original inverse is historical receipt derivation;
                      // only original Prepare checks current candidate semantics.
                      proposal["CandidateSemanticsCheckedAtCapture"]?.bool == false,
                      proposal["TargetChangeID"]?.string == entry.request["TargetChangeID"]?.string,
                      proposal["Kind"]?.string == entry.request["Kind"]?.string else {
                    throw AnyStructuralEditorError.invalidContract("native inverse capture")
                }
            }
            try validateGroup(input, entry: entry)
            try journal.bindInput(input, role: "group", operationID: entry.operationID)
            entry = try journal.entry(entry.operationID)
        }
        let input = entry.inputs["group"]!
        try validateGroup(input, entry: entry)
        let dispatch = try await dispatchGroup(input, entry: entry, admission: .originalV2,
                                              phase: commit ? .prepareAndCommit : .status, retain: true)
        if let refusal = dispatch.originalRefusal { return refusal }
        if dispatch.stoppedAtPrepare { return try pending(entry, phase: "group prepare") }
        let response = dispatch.response
        guard let receipt = dispatch.receipt,
              receipt["NativeRecordObserved"]?.bool == true,
              let changeID = receipt["ChangeID"]?.string, !changeID.isEmpty else {
            return try pending(entry, phase: "group status")
        }
        // Even an original effect+error must be retained. Only a fresh native
        // read with this exact signed outcome can qualify current provisional
        // behavior; neither HTTP 200 nor record presence does that.
        let read = try await readCurrent(try input.requireString("EpochCID"))
        guard let outcome = try read.outcome(changeID) else { return try pending(entry, phase: "native outcome pending") }
        if outcome["Status"]?.string == "conflict" || outcome["Status"]?.string == "permanent-tombstone" {
            try journal.mark("conflict", operationID: entry.operationID)
            return .conflict(operationID: entry.operationID, outcome: outcome, read: read)
        }
        guard outcome["Status"]?.string == "applied-provisionally", response.failure == nil else {
            return try pending(entry, phase: "native outcome or effect error")
        }
        let focus = try focusFor(entry: try journal.entry(entry.operationID), receipt: receipt, read: read)
        try journal.mark("verified-provisional", operationID: entry.operationID)
        return .verifiedProvisional(operationID: entry.operationID, changeID: changeID, read: read,
                                    focusID: focus?.0, focusUTF16: focus?.1)
    }

    private func focusFor(entry: AnyStructuralJournalEntry, receipt: AnyJSON, read: AnyStructuralRead) throws -> (String, Int)? {
        guard entry.kind == "keyboard",
              let observation = entry.observations.first(where: { $0.role == "keyboard/capture" }),
              let proposal = try AnyStructuralNativeEnvelope(observation.body).result else { return nil }
        return try focusInProposal(proposal, receipt: receipt, read: read)
    }

    private func focusInProposal(_ proposal: AnyJSON, receipt: AnyJSON, read: AnyStructuralRead) throws -> (String, Int)? {
        guard let offset = proposal["FocusUTF16"]?.integer, offset >= 0, offset <= 65_536 else { return nil }
        var id = proposal["FocusID"]?.string ?? ""
        if let index = proposal["FocusBirth"]?.integer {
            let ids = try AnyStructuralContract.strings(receipt["NativeRecordIDs"], maximum: 2049)
            guard index >= 0, index < 2048, ids.count > Int(index)+1 else {
                throw AnyStructuralEditorError.invalidContract("actual native birth record")
            }
            id = ids[Int(index)+1]
        }
        guard let block = read.block(id), Int(offset) <= block.displayText.utf16.count else { return nil }
        return (id, Int(offset))
    }
}

extension AnyStructuralDocumentStore {
    /// Inspect the original journal without capture, prepare or native append.
    public func retainedRichInput(operationID: String) throws -> AnyStructuralRichRetainedInput {
        let entry = try richEntry(operationID)
        return .init(operationID: entry.operationID, request: entry.request,
                     proposal: entry.inputs[AnyStructuralRichContract.proposalRole],
                     state: entry.state, nativeObservations: entry.observations.map(\.body))
    }

    /// Refuse absent/unqualified capabilities before reserving the original
    /// journal. The first exact native proposal is retained before preparation.
    public func prepareRich(_ input: AnyStructuralRichCaptureRequest) async throws -> AnyStructuralRichOperationObservation {
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        try beginManagedCompleteNative(.rich, request: input.request)
        #else
        try begin()
        #endif
        defer { finishOperation() }
        try await requireRichService(mutation: true)
        guard input.request["ObjectID"]?.string.map({ AnyStructuralContract.exact($0, objectID) }) == true else {
            throw AnyStructuralEditorError.wrongScope
        }
        try journal.reserve(objectID: objectID, operationID: input.operationID,
                            kind: AnyStructuralRichContract.contract, request: input.request)
        return try await prepareRichEntry(richEntry(input.operationID))
    }

    /// Cold continuation keeps the first capture request and every comparison
    /// unchanged. It cannot replace the request with a freshly read projection.
    public func prepareRich(operationID: String) async throws -> AnyStructuralRichOperationObservation {
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        try beginManagedCompleteNative(.rich, request: try richEntry(operationID).request)
        #else
        try begin()
        #endif
        defer { finishOperation() }
        try await requireRichService(mutation: true)
        return try await prepareRichEntry(richEntry(operationID))
    }

    public func commitRich(operationID: String) async throws -> AnyStructuralRichOperationObservation {
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        try beginManagedCompleteNative(.rich, request: try richEntry(operationID).request)
        #else
        try begin()
        #endif
        defer { finishOperation() }
        try await requireRichService(mutation: true)
        let entry = try richEntry(operationID)
        guard entry.inputs[AnyStructuralRichContract.proposalRole] != nil else {
            throw AnyStructuralEditorError.unresolvedOperation
        }
        let terminal = completeTerminal(entry)
        return try await richGroupObservation(entry, phase: terminal ? .status : .commit, retain: !terminal)
    }

    /// Status never captures, prepares, adopts an old contract or appends.
    /// The native endpoint independently rechecks current writer authority.
    public func richStatus(operationID: String) async throws -> AnyStructuralRichOperationObservation {
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        try beginManagedCompleteNative(.rich, request: try richEntry(operationID).request)
        #else
        try begin()
        #endif
        defer { finishOperation() }
        try await requireRichService(mutation: false)
        let entry = try richEntry(operationID)
        return try await richGroupObservation(entry, phase: .status, retain: !completeTerminal(entry))
    }

    private func richEntry(_ operationID: String) throws -> AnyStructuralJournalEntry {
        _ = try AnyStructuralContract.digest(operationID)
        let entry = try journal.entry(operationID)
        let request = try AnyStructuralRichCaptureRequest(validating: entry.request)
        guard entry.kind == AnyStructuralRichContract.contract,
              AnyStructuralContract.exact(entry.objectID, objectID), request.operationID == operationID,
              entry.request["ObjectID"]?.string.map({ AnyStructuralContract.exact($0, objectID) }) == true else {
            throw AnyStructuralEditorError.invalidContract("rich journal admission")
        }
        return entry
    }

    private func prepareRichEntry(_ original: AnyStructuralJournalEntry) async throws -> AnyStructuralRichOperationObservation {
        var entry = original
        if completeTerminal(entry) { return try await richGroupObservation(entry, phase: .status, retain: false) }
        if entry.inputs[AnyStructuralRichContract.proposalRole] == nil {
            let capture = try await send("complete-rich/capture", entry.request)
            if capture.failure != nil {
                try journal.mark("refused-before-prepare", operationID: entry.operationID)
                throw AnyStructuralEditorError.native(capture.failure?["kind"]?.string ?? "rich capture")
            }
            let proposal = try capture.requireResult()
            _ = try validateRichProposal(proposal, entry: entry)
            try journal.bindInput(proposal, role: AnyStructuralRichContract.proposalRole, operationID: entry.operationID)
            entry = try richEntry(entry.operationID)
        }
        return try await richGroupObservation(entry, phase: .prepare, retain: true)
    }

    private func requireRichService(mutation: Bool) async throws {
        guard active else { throw AnyStructuralEditorError.sessionClosed }
        let client = client, session = session, binding = binding, authorize = authorize
        let workspace = workspace, objectID = objectID
        let experimental = experimentalAdmission
        #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
        let fixtureRich = completeRichNativeAcceptance
        #endif
        try await session.perform { lease in
            let value = try await client.requestStructuralJSON(method: "GET",
                path: Self.path(workspace: workspace, objectID: objectID, role: "capabilities"),
                binding: binding, authorize: { try await lease.validate(); try await authorize() })
            let capabilities = try AnyStructuralRichCapabilities(value)
            if mutation, let experimental {
                try capabilities.requireService()
                try experimental.require(value, family: .rich, binding: binding, session: session)
            } else {
            #if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
            if fixtureRich {
                try AnyManagedCompleteRichNativeCapabilityCheck.requireFalse(value)
            } else {
                if mutation { try capabilities.requireMutation() }
                else { try capabilities.requireService() }
            }
            #else
            if mutation { try capabilities.requireMutation() }
            else { try capabilities.requireService() }
            #endif
            }
            try await client.requireNativeAccountRun(binding)
            try await lease.validate(); try await authorize(); try Task.checkCancellation()
        }
        guard active else { throw AnyStructuralEditorError.sessionClosed }
    }

    private func validateRichProposal(_ proposal: AnyJSON, entry: AnyStructuralJournalEntry) throws -> AnyJSON {
        let request = try AnyStructuralRichCaptureRequest(validating: entry.request)
        guard entry.kind == AnyStructuralRichContract.contract,
              let fields = proposal.object,
              Set(fields.keys) == Set(["Contract", "Request", "Input", "FocusID", "FocusBirth",
                                      "CurrentStoreWriterCheckedAtCapture", "CurrentWriterLeaseGranted"]),
              proposal["Contract"]?.string == AnyStructuralRichContract.contract,
              let echoed = proposal["Request"], try AnyStructuralContract.same(echoed, entry.request),
              proposal["CurrentStoreWriterCheckedAtCapture"]?.bool == true,
              proposal["CurrentWriterLeaseGranted"]?.bool == false,
              let outer = proposal["Input"], let outerFields = outer.object,
              Set(outerFields.keys) == Set(["Contract", "Operation", "Input"]),
              outer["Contract"]?.string == AnyStructuralRichContract.contract,
              let operation = outer["Operation"], try AnyStructuralContract.same(operation, request.operation.original),
              let input = outer["Input"], let focus = proposal["FocusID"]?.string else {
            throw AnyStructuralEditorError.invalidContract("rich native proposal")
        }
        try validateGroup(input, entry: entry, keyboardRequest: entry.request)
        _ = try AnyStructuralContract.id(input.requireString("EpochCID"))
        _ = try AnyStructuralContract.id(input.requireString("SeedActivationCID"))
        _ = try AnyStructuralContract.digest(input.requireString("ExpectedSeedSHA256"))
        _ = try AnyStructuralContract.digest(input.requireString("ExpectedProjectionSHA256"))
        switch request.operation.kind {
        case .insert:
            guard focus.isEmpty, proposal["FocusBirth"]?.integer == 0 else {
                throw AnyStructuralEditorError.invalidContract("rich birth focus")
            }
        case .remove:
            guard focus.isEmpty, proposal["FocusBirth"] == .null else {
                throw AnyStructuralEditorError.invalidContract("rich removal focus")
            }
        case .setInline, .setStyle, .move:
            guard proposal["FocusBirth"] == .null,
                  request.operation.payload["BlockID"]?.string.map({ AnyStructuralContract.exact($0, focus) }) == true else {
                throw AnyStructuralEditorError.invalidContract("rich existing block focus")
            }
        }
        storeID = try AnyStructuralBinding(input["Binding"] ?? .null, lowerCase: false).storeID
        return outer
    }

    private func richGroupObservation(_ entry: AnyStructuralJournalEntry,
                                      phase: AnyStructuralGroupDispatchPhase, retain: Bool) async throws
        -> AnyStructuralRichOperationObservation {
        guard let proposal = entry.inputs[AnyStructuralRichContract.proposalRole] else {
            guard phase == .status else { throw AnyStructuralEditorError.unresolvedOperation }
            return .init(operationID: entry.operationID, receipt: nil, historicalChangeID: nil,
                         phase: entry.state == "refused-before-prepare" ? .refusedBeforePrepare : .captured,
                         current: nil, outcome: nil, focusID: nil, nativeFailure: nil, currentReadError: nil)
        }
        let input = try validateRichProposal(proposal, entry: entry)
        let dispatch = try await dispatchGroup(input, entry: entry, admission: .completeRich, phase: phase, retain: retain)
        let retained = try retainedCompleteRecord(richEntry(entry.operationID), input: input,
            latest: dispatch.response, record: dispatch.receipt, admission: .completeRich)
        let receipt = retained.receipt ?? dispatch.response.result
        let changeID = retained.record?["ChangeID"]?.string
        var outcome: AnyJSON?, window: AnyTorahQuoteRead?, currentError: (any Error)?, focus: String?
        var observedPhase: AnyStructuralCompleteOperationPhase = dispatch.response.failure == nil &&
            dispatch.receipt?["State"]?.string == "prepared" ? .prepared : .pending
        if let changeID {
            observedPhase = .pending
            do {
                guard let originalInput = input["Input"] else {
                    throw AnyStructuralEditorError.invalidContract("retained rich input")
                }
                let read = try await readCompleteWindow(originalInput.requireString("EpochCID"))
                guard let record = retained.record,
                      record["SeedActivationCID"]?.string.map({ AnyStructuralContract.exact($0, read.editor.seedCID) }) == true,
                      record["SeedSHA256"]?.string == read.editor.seedSHA256 else {
                    throw AnyStructuralEditorError.invalidContract("rich receipt/current seed join")
                }
                window = read; outcome = try read.editor.outcome(changeID)
                if let status = outcome?["Status"]?.string {
                    if status == "conflict" || status == "permanent-tombstone" { observedPhase = .conflict }
                    else if status == "applied-provisionally", dispatch.response.failure == nil,
                            dispatch.receipt?["NativeRecordObserved"]?.bool == true {
                        observedPhase = .verifiedProvisional
                        var id = proposal["FocusID"]?.string ?? ""
                        if let birth = proposal["FocusBirth"]?.integer {
                            let ids = try AnyStructuralContract.strings(record["NativeRecordIDs"], maximum: 2049, allowEmpty: false)
                            guard birth == 0, ids.count > 1 else {
                                throw AnyStructuralEditorError.invalidContract("rich signed birth record")
                            }
                            id = ids[1]
                        }
                        if !id.isEmpty, read.editor.block(id) != nil { focus = id }
                    }
                }
            } catch {
                try Task.checkCancellation()
                try await requireRichService(mutation: false)
                currentError = error; observedPhase = .pending; window = nil; outcome = nil; focus = nil
            }
        }
        try retainCompletePhase(observedPhase, entry: entry, retain: retain)
        return .init(operationID: entry.operationID, receipt: receipt, historicalChangeID: changeID,
                     phase: observedPhase, current: window, outcome: outcome, focusID: focus,
                     nativeFailure: dispatch.response.failure, currentReadError: currentError)
    }
}

#if DEBUG && PINKHA_STRUCTURAL_HTTP_ACCEPTANCE
extension AnyStructuralDocumentStore {
    /// Only the separately selected real-native acceptance binary can construct
    /// this unqualified fixture owner. Managed mobile runtimes and Release have
    /// no such path. The public production connect guard above stays unchanged.
    static func connectForOwnedNativeAcceptance(client: AnyHTTPClient, session: AnyApplicationSession,
        objectID: String, networkID: String, journal: AnyStructuralIntentJournal,
        nonce: String, authorize: @escaping @Sendable () async throws -> Void) async throws -> AnyStructuralDocumentStore {
        guard !client.hasManagedAuthorization, client.baseURL.scheme == "http",
              client.baseURL.host == "127.0.0.1", client.baseURL.port != nil,
              nonce.utf8.count == 32, nonce.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }),
              AnyStructuralContract.exact(journal.workspace.accountID, session.workspace.accountID),
              AnyStructuralContract.exact(journal.workspace.spaceID, session.workspace.spaceID),
              AnyStructuralContract.exact(journal.networkID, networkID) else {
            throw AnyStructuralEditorError.wrongScope
        }
        _ = try AnyStructuralContract.id(objectID)
        let binding = try await session.perform { lease in
            let binding = try await client.nativeAccountRunBinding(expectedNetworkID: networkID)
            let response = try await client.requestStructuralJSON(method: "GET",
                path: path(workspace: lease.workspace, objectID: objectID, role: "capabilities"),
                binding: binding, authorize: { try await lease.validate(); try await authorize() })
            guard response["contract"]?.string == AnyStructuralContract.transport,
                  response["serviceContract"]?.string == AnyStructuralContract.service,
                  response["activationContract"]?.string == AnyStructuralContract.activation,
                  response["discoveryContract"]?.string == AnyStructuralContract.discovery,
                  response["keyboardContract"]?.string == AnyStructuralContract.keyboard,
                  response["groupGrammar"]?.string == AnyStructuralContract.grammar,
                  response["requiresExplicitEpoch"]?.bool == true, response["inverse"]?.bool == true,
                  response["runtimeQualified"]?.bool == false, response["keyboardActivated"]?.bool == false else {
                throw AnyStructuralEditorError.invalidContract("unqualified owned native acceptance fixture")
            }
            return binding
        }
        return .init(client: client, session: session, objectID: objectID, binding: binding,
                     journal: journal, authorize: authorize)
    }
}
#endif

#if DEBUG && PINKHA_MANAGED_STRUCTURAL_NATIVE_ACCEPTANCE
extension AnyStructuralDocumentStore {
    /// Separately compiled acceptance entry for the actual embedded managed
    /// runtime. The caller's authorize closure must validate its retained
    /// AnyEmbeddedSession and exact structural profile for every operation.
    /// This preserves the managed control capability, original account/run
    /// binding, signed document authority and protected journal. Production
    /// connect and the standalone HTTP fixture remain unchanged.
    static func connectForManagedNativeAcceptance(
        client: AnyHTTPClient, session: AnyApplicationSession,
        objectID: String, networkID: String, journal: AnyStructuralIntentJournal,
        nonce: String, authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyStructuralDocumentStore {
        guard client.hasManagedAuthorization,
              client.baseURL.scheme == "http", client.baseURL.host == "127.0.0.1",
              client.baseURL.port != nil,
              nonce.utf8.count == 32,
              nonce.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }),
              AnyStructuralContract.exact(client.expectedAccountID, session.workspace.accountID),
              AnyStructuralContract.exact(journal.workspace.accountID, session.workspace.accountID),
              AnyStructuralContract.exact(journal.workspace.spaceID, session.workspace.spaceID),
              AnyStructuralContract.exact(journal.networkID, networkID) else {
            throw AnyStructuralEditorError.wrongScope
        }
        _ = try AnyStructuralContract.id(objectID)
        let binding = try await session.perform { lease in
            try await lease.validate()
            try await authorize()
            let binding = try await client.nativeAccountRunBinding(expectedNetworkID: networkID)
            let response = try await client.requestStructuralJSON(method: "GET",
                path: path(workspace: lease.workspace, objectID: objectID, role: "capabilities"),
                binding: binding, authorize: { try await lease.validate(); try await authorize() })
            guard response["contract"]?.string == AnyStructuralContract.transport,
                  response["serviceContract"]?.string == AnyStructuralContract.service,
                  response["activationContract"]?.string == AnyStructuralContract.activation,
                  response["discoveryContract"]?.string == AnyStructuralContract.discovery,
                  response["keyboardContract"]?.string == AnyStructuralContract.keyboard,
                  response["groupGrammar"]?.string == AnyStructuralContract.grammar,
                  response["requiresExplicitEpoch"]?.bool == true,
                  response["inverse"]?.bool == true,
                  response["runtimeQualified"]?.bool == false,
                  response["keyboardActivated"]?.bool == false else {
                throw AnyStructuralEditorError.invalidContract("unqualified managed native acceptance")
            }
            try await client.requireNativeAccountRun(binding)
            try await lease.validate()
            try await authorize()
            return binding
        }
        return .init(client: client, session: session, objectID: objectID,
                     binding: binding, journal: journal, authorize: authorize)
    }
}
#endif

#if DEBUG && PINKHA_STRUCTURAL_COMPLETE_HTTP_ACCEPTANCE
extension AnyStructuralDocumentStore {
    /// Separately compiled acceptance of one original managed Go HTTP owner.
    /// This constructs only status/read admission; all mutation entry points
    /// still refuse. It grants no production capability or native writer lease.
    static func connectForOwnedCompleteStatusAcceptance(
        client: AnyHTTPClient, session: AnyApplicationSession,
        objectID: String, networkID: String, journal: AnyStructuralIntentJournal,
        nonce: String, authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyStructuralDocumentStore {
        guard client.hasManagedAuthorization,
              client.baseURL.scheme == "http", client.baseURL.host == "127.0.0.1",
              client.baseURL.port != nil,
              nonce.utf8.count == 32,
              nonce.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }),
              AnyStructuralContract.exact(client.expectedAccountID, session.workspace.accountID),
              AnyStructuralContract.exact(journal.workspace.accountID, session.workspace.accountID),
              AnyStructuralContract.exact(journal.workspace.spaceID, session.workspace.spaceID),
              AnyStructuralContract.exact(journal.networkID, networkID) else {
            throw AnyStructuralEditorError.wrongScope
        }
        _ = try AnyStructuralContract.id(objectID)
        let binding = try await session.perform { lease in
            try await lease.validate()
            try await authorize()
            let binding = try await client.nativeAccountRunBinding(expectedNetworkID: networkID)
            let permission: @Sendable () async throws -> Void = {
                try await lease.validate()
                try await authorize()
            }
            let classification = try await client.requestManagedDocumentJSON(method: "GET",
                path: ["v1", "pinkha", "bound", "spaces", lease.workspace.spaceID,
                       "managed-documents", objectID],
                binding: binding, authorize: permission)
            guard let fields = classification.object,
                  Set(fields.keys) == Set(["objectId", "spaceId", "managedPlaintext"]),
                  classification["objectId"]?.string.map({ AnyStructuralContract.exact($0, objectID) }) == true,
                  classification["spaceId"]?.string.map({ AnyStructuralContract.exact($0, lease.workspace.spaceID) }) == true,
                  classification["managedPlaintext"]?.bool == true else {
                throw AnyStructuralEditorError.wrongScope
            }
            let value = try await client.requestStructuralJSON(method: "GET",
                path: path(workspace: lease.workspace, objectID: objectID, role: "capabilities"),
                binding: binding, authorize: permission)
            let capability = try AnyStructuralCompleteWindowCapabilities(value)
            try capability.requireService()
            guard value["activationContract"]?.string == AnyStructuralContract.activation,
                  value["discoveryContract"]?.string == AnyStructuralContract.discovery,
                  value["requiresExplicitEpoch"]?.bool == true, value["inverse"]?.bool == true,
                  !capability.originalRuntimeQualified, !capability.keyboardActivated,
                  !capability.runtimeQualified, !capability.activated,
                  value["torahQuoteRuntimeQualified"]?.bool == false,
                  value["torahQuoteActivated"]?.bool == false else {
                throw AnyStructuralEditorError.invalidContract("unqualified managed complete-status fixture")
            }
            try await client.requireNativeAccountRun(binding)
            try await permission()
            return binding
        }
        let store = AnyStructuralDocumentStore(client: client, session: session,
            objectID: objectID, binding: binding, journal: journal, authorize: authorize)
        await store.limitToCompleteStatusAcceptance()
        return store
    }

    private func limitToCompleteStatusAcceptance() {
        completeStatusAcceptanceOnly = true
    }
}
#endif

#if DEBUG && PINKHA_MANAGED_COMPLETE_EDITOR_NATIVE_ACCEPTANCE
extension AnyStructuralDocumentStore {
    /// Only the separately compiled, fresh synthetic original-renderer fixture.
    /// Public production connect and the status-only acceptance remain separate.
    static func connectForManagedCompleteNativeAcceptance(
        client: AnyHTTPClient, session: AnyApplicationSession,
        objectID: String, networkID: String, journal: AnyStructuralIntentJournal,
        nonce: String, phase: AnyManagedCompleteNativeAcceptancePhase,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyStructuralDocumentStore {
        guard client.hasManagedAuthorization,
              client.baseURL.scheme == "http", client.baseURL.host == "127.0.0.1",
              client.baseURL.port != nil, nonce.utf8.count == 32,
              nonce.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }),
              AnyStructuralContract.exact(client.expectedAccountID, session.workspace.accountID),
              AnyStructuralContract.exact(journal.workspace.accountID, session.workspace.accountID),
              AnyStructuralContract.exact(journal.workspace.spaceID, session.workspace.spaceID),
              AnyStructuralContract.exact(journal.networkID, networkID) else {
            throw AnyStructuralEditorError.wrongScope
        }
        _ = try AnyStructuralContract.id(objectID)
        let binding = try await session.perform { lease in
            try await lease.validate(); try await authorize()
            let binding = try await client.nativeAccountRunBinding(expectedNetworkID: networkID)
            let permission: @Sendable () async throws -> Void = {
                try await lease.validate(); try await authorize()
            }
            let classification = try await client.requestManagedDocumentJSON(method: "GET",
                path: ["v1", "pinkha", "bound", "spaces", lease.workspace.spaceID,
                       "managed-documents", objectID], binding: binding, authorize: permission)
            guard let fields = classification.object,
                  Set(fields.keys) == Set(["objectId", "spaceId", "managedPlaintext"]),
                  classification["objectId"]?.string.map({ AnyStructuralContract.exact($0, objectID) }) == true,
                  classification["spaceId"]?.string.map({ AnyStructuralContract.exact($0, lease.workspace.spaceID) }) == true,
                  classification["managedPlaintext"]?.bool == true else {
                throw AnyStructuralEditorError.wrongScope
            }
            let capabilities = try await client.requestStructuralJSON(method: "GET",
                path: path(workspace: lease.workspace, objectID: objectID, role: "capabilities"),
                binding: binding, authorize: permission)
            try AnyManagedCompleteNativeCapabilityCheck.requireFalse(capabilities)
            try await client.requireNativeAccountRun(binding)
            try await permission()
            return binding
        }
        let store = AnyStructuralDocumentStore(client: client, session: session,
            objectID: objectID, binding: binding, journal: journal, authorize: authorize)
        try await store.installManagedCompleteNativePhase(phase)
        return store
    }

    private func installManagedCompleteNativePhase(_ phase: AnyManagedCompleteNativeAcceptancePhase) throws {
        guard active, !busy, completeNativeAcceptancePhase == nil, !completeRichNativeAcceptance else {
            throw AnyStructuralEditorError.sessionClosed
        }
        completeNativeAcceptancePhase = phase
    }

    private enum ManagedCompleteNativeOperation: Equatable { case read, activation, quote, body, rich }

    /// Called synchronously before begin/reserve/bind/mark. The temporary entry
    /// mark exists only on this actor's stack; no suspension can adopt it.
    private func beginManagedCompleteNative(
        _ operation: ManagedCompleteNativeOperation, request: AnyJSON? = nil,
        acceptsCompleteStatus: Bool = false
    ) throws {
        if completeRichNativeAcceptance {
            guard completeNativeAcceptancePhase == nil else {
                throw AnyStructuralEditorError.unqualifiedRuntime
            }
            switch operation {
            case .read: break
            case .rich:
                guard let request else { throw AnyStructuralEditorError.invalidContract("synthetic rich scope") }
                let input = try AnyStructuralRichCaptureRequest(validating: request)
                guard input.request["ObjectID"]?.string.map({
                    AnyStructuralContract.exact($0, objectID)
                }) == true else { throw AnyStructuralEditorError.wrongScope }
            default:
                throw AnyStructuralEditorError.unqualifiedRuntime
            }
            completeNativeEntering = true
            defer { completeNativeEntering = false }
            try begin(acceptsCompleteStatus: acceptsCompleteStatus)
        } else if let phase = completeNativeAcceptancePhase {
            switch (phase, operation) {
            case (.bootstrap, .read), (.bootstrap, .activation), (.bootstrap, .quote),
                 (.body, .read), (.body, .body):
                break
            default:
                throw AnyStructuralEditorError.unqualifiedRuntime
            }
            if operation == .body {
                guard let request,
                      request["Contract"]?.string == AnyStructuralCompleteWindowContract.contract,
                      request["Request"]?["Contract"]?.string == AnyStructuralContract.keyboard,
                      let action = request["Request"]?["Action"]?.string,
                      [AnyStructuralKeyboardAction.edit.rawValue, AnyStructuralKeyboardAction.returnKey.rawValue,
                       AnyStructuralKeyboardAction.backspace.rawValue].contains(action),
                      request["Request"]?["ObjectID"]?.string.map({
                          AnyStructuralContract.exact($0, objectID)
                      }) == true else {
                    throw AnyStructuralEditorError.invalidContract("synthetic complete body scope")
                }
            }
            completeNativeEntering = true
            defer { completeNativeEntering = false }
            try begin(acceptsCompleteStatus: acceptsCompleteStatus)
        } else {
            try begin(acceptsCompleteStatus: acceptsCompleteStatus)
        }
    }
}
#endif

#if DEBUG && PINKHA_MANAGED_COMPLETE_RICH_EDITOR_NATIVE_ACCEPTANCE
extension AnyStructuralDocumentStore {
    /// A distinct synthetic rich fixture, never ordinary connect or keyboard.
    static func connectForManagedCompleteRichNativeAcceptance(
        client: AnyHTTPClient, session: AnyApplicationSession,
        objectID: String, networkID: String, journal: AnyStructuralIntentJournal,
        nonce: String,
        authorize: @escaping @Sendable () async throws -> Void
    ) async throws -> AnyStructuralDocumentStore {
        guard client.hasManagedAuthorization,
              client.baseURL.scheme == "http", client.baseURL.host == "127.0.0.1",
              client.baseURL.port != nil, nonce.utf8.count == 32,
              nonce.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }),
              AnyStructuralContract.exact(client.expectedAccountID, session.workspace.accountID),
              AnyStructuralContract.exact(journal.workspace.accountID, session.workspace.accountID),
              AnyStructuralContract.exact(journal.workspace.spaceID, session.workspace.spaceID),
              AnyStructuralContract.exact(journal.networkID, networkID) else {
            throw AnyStructuralEditorError.wrongScope
        }
        _ = try AnyStructuralContract.id(objectID)
        let binding = try await session.perform { lease in
            try await lease.validate(); try await authorize()
            let binding = try await client.nativeAccountRunBinding(expectedNetworkID: networkID)
            let permission: @Sendable () async throws -> Void = {
                try await lease.validate(); try await authorize()
            }
            let classification = try await client.requestManagedDocumentJSON(method: "GET",
                path: ["v1", "pinkha", "bound", "spaces", lease.workspace.spaceID,
                       "managed-documents", objectID], binding: binding, authorize: permission)
            guard let fields = classification.object,
                  Set(fields.keys) == Set(["objectId", "spaceId", "managedPlaintext"]),
                  classification["objectId"]?.string.map({ AnyStructuralContract.exact($0, objectID) }) == true,
                  classification["spaceId"]?.string.map({ AnyStructuralContract.exact($0, lease.workspace.spaceID) }) == true,
                  classification["managedPlaintext"]?.bool == true else {
                throw AnyStructuralEditorError.wrongScope
            }
            let capabilities = try await client.requestStructuralJSON(method: "GET",
                path: path(workspace: lease.workspace, objectID: objectID, role: "capabilities"),
                binding: binding, authorize: permission)
            try AnyManagedCompleteRichNativeCapabilityCheck.requireFalse(capabilities)
            try await client.requireNativeAccountRun(binding)
            try await permission()
            return binding
        }
        let store = AnyStructuralDocumentStore(client: client, session: session,
            objectID: objectID, binding: binding, journal: journal, authorize: authorize)
        try await store.installManagedCompleteRichNativeAdmission()
        return store
    }

    private func installManagedCompleteRichNativeAdmission() throws {
        guard active, !busy, completeNativeAcceptancePhase == nil, !completeRichNativeAcceptance else {
            throw AnyStructuralEditorError.sessionClosed
        }
        completeRichNativeAcceptance = true
    }
}
#endif


// This extension borrows the SAME actor/session/HTTP child ownership and journal.
// It never enters either DEBUG native-acceptance admission or the old file API.
extension AnyStructuralDocumentStore {
    /// Local-only durable retention. No capability is activated, no native
    /// method is called, and no signed candidate/ACK is implied by this return.
    @discardableResult
    public func retainAssetAppend(capture: AnyStructuralManagedAssetAppendCapture,
                                  source: AnyManagedAssetSource) throws -> AnyStructuralManagedAssetRetainedInput {
        try begin(); defer { finishOperation() }
        try retainAssetSource(capture, source: source)
        return try retainedAssetInput(operationID: capture.operationID)
    }

    public func retainedAssetInput(operationID: String) throws -> AnyStructuralManagedAssetRetainedInput {
        let entry = try assetEntry(operationID, kind: AnyStructuralManagedAssetContract.appendJournal)
        let capture = try AnyStructuralManagedAssetContract.captured(entry)
        return .init(operationID: operationID, capture: capture,
            proposal: entry.inputs[AnyStructuralManagedAssetContract.appendProposalRole], state: entry.state,
            nativeObservations: entry.observations.map(\.body), contentSize: capture["Upload"]?["Size"]?.integer,
            contentSHA256: capture["Upload"]?["SHA256"]?.string)
    }

    public func retainedAssetReferenceInput(operationID: String) throws -> AnyStructuralManagedAssetRetainedInput {
        let entry = try assetEntry(operationID, kind: AnyStructuralManagedAssetContract.referenceJournal)
        return .init(operationID: operationID, capture: entry.request,
            proposal: entry.inputs[AnyStructuralManagedAssetContract.referenceProposalRole], state: entry.state,
            nativeObservations: entry.observations.map(\.body), contentSize: nil, contentSHA256: nil)
    }

    public func readAssetReferences(epochCID: String) async throws -> AnyStructuralManagedAssetReferenceRead {
        try begin(); defer { finishOperation() }
        _ = try AnyStructuralContract.id(epochCID)
        try await requireAssetService(kind: AnyStructuralManagedAssetContract.referenceJournal, mutation: false, read: true)
        let response = try await send(AnyStructuralManagedAssetContract.prefix + "reference/read", .object([
            "Contract": .string(AnyStructuralManagedAssetContract.read), "ObjectID": .string(objectID), "EpochCID": .string(epochCID)]))
        let read = try AnyStructuralManagedAssetReferenceRead(response.requireResult(), workspace: workspace,
            objectID: objectID, expectedEpoch: epochCID)
        current = read.window.editor
        return read
    }

    /// Uses the original bounded content reader and current native ACL. A typed
    /// reference/witness never substitutes for that reader's access/hash checks.
    public func readAssetContent(_ record: AnyStructuralManagedAssetRecord) async throws -> Data {
        try begin(); defer { finishOperation() }
        try AnyStructuralManagedAssetContract.requireScope(record.original, workspace: workspace, objectID: objectID)
        try await requireAssetService(kind: AnyStructuralManagedAssetContract.referenceJournal, mutation: false, read: true)
        let client = client, session = session, binding = binding, authorize = authorize, workspace = workspace
        let result = try await session.perform { lease in
            try await client.readManagedAsset(spaceID: workspace.spaceID, asset: record.asset,
                binding: binding, authorize: { try await lease.validate(); try await authorize() })
        }
        guard active else { throw AnyStructuralEditorError.sessionClosed }
        return result
    }

    /// Initial preparation is explicit. A retained operation goes through the
    /// same status-first replay rule; its source URL is never opened again.
    public func prepareAssetAppend(capture: AnyStructuralManagedAssetAppendCapture,
                                   source: AnyManagedAssetSource) async throws -> AnyStructuralManagedAssetAppendObservation {
        try begin(); defer { finishOperation() }
        try await requireAssetService(kind: AnyStructuralManagedAssetContract.appendJournal, mutation: true)
        try retainAssetSource(capture, source: source)
        return try await prepareAssetEntry(assetEntry(capture.operationID, kind: AnyStructuralManagedAssetContract.appendJournal))
    }

    /// Caller-requested replay, NEVER an inference that an error means absence.
    /// The original native Prepare loads/validates the shared key before signing.
    /// A transport/authorization failure during status stops this call pending;
    /// a native error envelope is retained and does not become an absent state.
    public func resumeAssetPrepare(operationID: String) async throws -> AnyStructuralManagedAssetAppendObservation {
        try begin(); defer { finishOperation() }
        try await requireAssetService(kind: AnyStructuralManagedAssetContract.appendJournal, mutation: true)
        return try await prepareAssetEntry(assetEntry(operationID, kind: AnyStructuralManagedAssetContract.appendJournal))
    }

    public func assetAppendStatus(operationID: String) async throws -> AnyStructuralManagedAssetAppendObservation {
        try begin(); defer { finishOperation() }
        return try await appendPhase(assetEntry(operationID, kind: AnyStructuralManagedAssetContract.appendJournal), phase: .status)
    }

    public func commitAssetAppend(operationID: String) async throws -> AnyStructuralManagedAssetAppendObservation {
        try begin(); defer { finishOperation() }
        let entry = try assetEntry(operationID, kind: AnyStructuralManagedAssetContract.appendJournal)
        try await requireAssetService(kind: entry.kind, mutation: true)
        guard entry.inputs[AnyStructuralManagedAssetContract.appendProposalRole] != nil else {
            throw AnyStructuralEditorError.unresolvedOperation
        }
        let status = try await appendPhase(entry, phase: .status)
        let after = try assetEntry(operationID, kind: entry.kind)
        if completeTerminal(after) || status.nativeRecordObserved { return status }
        guard status.nativeFailure == nil, status.record != nil, status.state != "obsolete" else { return status }
        return try await appendPhase(after, phase: .commit)
    }

    public func prepareAssetReference(_ capture: AnyStructuralManagedAssetReferenceCapture) async throws
        -> AnyStructuralManagedAssetReferenceObservation {
        try begin(); defer { finishOperation() }
        try await requireAssetService(kind: AnyStructuralManagedAssetContract.referenceJournal, mutation: true)
        guard capture.request["ObjectID"]?.string.map({ AnyStructuralContract.exact($0, objectID) }) == true else {
            throw AnyStructuralEditorError.wrongScope
        }
        try journal.reserveAsset(objectID: objectID, operationID: capture.operationID,
            kind: AnyStructuralManagedAssetContract.referenceJournal, request: capture.request)
        return try await prepareAssetReferenceEntry(assetEntry(capture.operationID, kind: AnyStructuralManagedAssetContract.referenceJournal))
    }

    /// Same immutable reference Operation/Group, original operation and first
    /// native record. No current-read recapture or replacement CAS is permitted.
    public func resumeAssetReferencePrepare(operationID: String) async throws -> AnyStructuralManagedAssetReferenceObservation {
        try begin(); defer { finishOperation() }
        try await requireAssetService(kind: AnyStructuralManagedAssetContract.referenceJournal, mutation: true)
        return try await prepareAssetReferenceEntry(assetEntry(operationID, kind: AnyStructuralManagedAssetContract.referenceJournal))
    }

    public func assetReferenceStatus(operationID: String) async throws -> AnyStructuralManagedAssetReferenceObservation {
        try begin(); defer { finishOperation() }
        return try await referencePhase(assetEntry(operationID, kind: AnyStructuralManagedAssetContract.referenceJournal), phase: .status)
    }

    public func commitAssetReference(operationID: String) async throws -> AnyStructuralManagedAssetReferenceObservation {
        try begin(); defer { finishOperation() }
        let entry = try assetEntry(operationID, kind: AnyStructuralManagedAssetContract.referenceJournal)
        try await requireAssetService(kind: entry.kind, mutation: true)
        guard entry.inputs[AnyStructuralManagedAssetContract.referenceProposalRole] != nil else {
            throw AnyStructuralEditorError.unresolvedOperation
        }
        let status = try await referencePhase(entry, phase: .status)
        let after = try assetEntry(operationID, kind: entry.kind)
        if completeTerminal(after) || status.historicalChangeID != nil { return status }
        guard status.nativeFailure == nil, status.receipt?["Record"]?.object != nil,
              status.receipt?["Record"]?["State"]?.string != "obsolete" else { return status }
        return try await referencePhase(after, phase: .commit)
    }

    private func retainAssetSource(_ capture: AnyStructuralManagedAssetAppendCapture, source: AnyManagedAssetSource) throws {
        guard capture.request["ObjectID"]?.string.map({ AnyStructuralContract.exact($0, objectID) }) == true,
              let upload = capture.request["Upload"] else { throw AnyStructuralEditorError.wrongScope }
        let bytes = source.copyContents()
        try AnyStructuralManagedAssetContract.content(bytes, upload: upload)
        try journal.reserveAsset(objectID: objectID, operationID: capture.operationID,
            kind: AnyStructuralManagedAssetContract.appendJournal, request: .object([
                "Contract": .string(AnyStructuralManagedAssetContract.appendJournal),
                "Capture": capture.request, "ContentBase64": .string(bytes.base64EncodedString())]))
    }

    private func assetEntry(_ operationID: String, kind: String) throws -> AnyStructuralJournalEntry {
        _ = try AnyStructuralContract.digest(operationID)
        let entry = try journal.entry(operationID)
        guard entry.kind == kind, AnyStructuralManagedAssetContract.isJournalKind(kind),
              AnyStructuralContract.exact(entry.objectID, objectID) else { throw AnyStructuralEditorError.wrongScope }
        try AnyStructuralManagedAssetContract.validateJournalEntry(entry, workspace: workspace)
        return entry
    }

    private func assetInput(_ entry: AnyStructuralJournalEntry) throws -> AnyJSON {
        guard let proposal = entry.inputs[AnyStructuralManagedAssetContract.proposalRole(entry.kind)] else {
            throw AnyStructuralEditorError.unresolvedOperation
        }
        let input = try AnyStructuralManagedAssetContract.proposal(proposal, entry: entry, workspace: workspace, storeID: storeID)
        let nested = entry.kind == AnyStructuralManagedAssetContract.appendJournal ? input : input["Input"] ?? .null
        storeID = try AnyStructuralBinding(nested["Binding"] ?? .null, lowerCase: false).storeID
        return input
    }

    private func captureAssetIfNeeded(_ original: AnyStructuralJournalEntry) async throws -> AnyStructuralJournalEntry {
        if original.inputs[AnyStructuralManagedAssetContract.proposalRole(original.kind)] != nil { return original }
        guard !completeTerminal(original) else { throw AnyStructuralEditorError.unresolvedOperation }
        try await requireAssetService(kind: original.kind, mutation: true)
        let suffix = original.kind == AnyStructuralManagedAssetContract.appendJournal ? "capture" : "reference/capture"
        let response = try await send(AnyStructuralManagedAssetContract.prefix + suffix,
                                      AnyStructuralManagedAssetContract.captured(original))
        let proposal = try response.requireResult()
        _ = try AnyStructuralManagedAssetContract.proposal(proposal, entry: original, workspace: workspace, storeID: storeID)
        // Capacity is recalculated against this genuine proposal before binding
        // or any Prepare. A refusal keeps the original retained input unchanged.
        try journal.bindInput(proposal, role: AnyStructuralManagedAssetContract.proposalRole(original.kind),
                              operationID: original.operationID)
        return try assetEntry(original.operationID, kind: original.kind)
    }

    private func prepareAssetEntry(_ original: AnyStructuralJournalEntry) async throws -> AnyStructuralManagedAssetAppendObservation {
        let entry = try await captureAssetIfNeeded(original)
        let status = try await appendPhase(entry, phase: .status)
        let after = try assetEntry(entry.operationID, kind: entry.kind)
        if completeTerminal(after) || status.nativeRecordObserved || status.state == "obsolete" { return status }
        // Native failure DATA is retained; it is NOT interpreted as absence.
        // Only this explicit caller action authorizes the exact Prepare replay.
        return try await appendPhase(after, phase: .prepare, statusBeforePrepare: status.receipt)
    }

    private func prepareAssetReferenceEntry(_ original: AnyStructuralJournalEntry) async throws -> AnyStructuralManagedAssetReferenceObservation {
        let entry = try await captureAssetIfNeeded(original)
        let status = try await referencePhase(entry, phase: .status)
        let after = try assetEntry(entry.operationID, kind: entry.kind)
        if completeTerminal(after) || status.historicalChangeID != nil || status.receipt?["Record"]?["State"]?.string == "obsolete" {
            return status
        }
        return try await referencePhase(after, phase: .prepare, statusBeforePrepare: status.receipt)
    }

    private func requireAssetService(kind: String, mutation: Bool, read: Bool = false) async throws {
        guard active else { throw AnyStructuralEditorError.sessionClosed }
        let client = client, session = session, binding = binding, authorize = authorize, workspace = workspace, objectID = objectID
        let experimental = experimentalAdmission
        try await session.perform { lease in
            let value = try await client.requestStructuralJSON(method: "GET",
                path: Self.path(workspace: workspace, objectID: objectID, role: "capabilities"),
                binding: binding, authorize: { try await lease.validate(); try await authorize() })
            if read { try AnyStructuralManagedAssetReadCapabilities(value).requireService() }
            else if kind == AnyStructuralManagedAssetContract.appendJournal {
                let capabilities = try AnyStructuralManagedAssetAppendCapabilities(value)
                if mutation, let experimental {
                    try capabilities.requireService()
                    try experimental.require(value, family: .assetAppend, binding: binding, session: session)
                } else if mutation { try capabilities.requireMutation() } else { try capabilities.requireService() }
            } else {
                let capabilities = try AnyStructuralManagedAssetReferenceCapabilities(value)
                if mutation, let experimental {
                    try capabilities.requireService()
                    try experimental.require(value, family: .assetReference, binding: binding, session: session)
                } else if mutation { try capabilities.requireMutation() } else { try capabilities.requireService() }
            }
            try await client.requireNativeAccountRun(binding)
            try await lease.validate(); try await authorize(); try Task.checkCancellation()
        }
        guard active else { throw AnyStructuralEditorError.sessionClosed }
    }

    private func sendAssetBytes(_ entry: AnyStructuralJournalEntry, input: AnyJSON) async throws -> AnyStructuralNativeEnvelope {
        guard active else { throw AnyStructuralEditorError.sessionClosed }
        try await requireExperimentalService(.assetAppend)
        let role = AnyStructuralManagedAssetContract.prefix + "prepare"
        let bytes = try AnyStructuralManagedAssetContract.retainedContent(entry)
        try journal.beginAssetDispatch(operationID: entry.operationID, role: role, input: input)
        let client = client, session = session, binding = binding, journal = journal, authorize = authorize
        let objectID = objectID, workspace = workspace, operationID = entry.operationID
        let body = try await session.perform { lease in
            guard lease.generation == session.generation,
                  AnyStructuralContract.exact(lease.workspace.accountID, workspace.accountID),
                  AnyStructuralContract.exact(lease.workspace.spaceID, workspace.spaceID) else { throw AnyStructuralEditorError.wrongScope }
            let response = try await client.prepareStructuralManagedAssetJSON(
                path: Self.path(workspace: workspace, objectID: objectID, role: role), input: input, bytes: bytes,
                binding: binding, authorize: { try await lease.validate(); try await authorize() })
            // Same first-ACK lifetime boundary as send(): no awaited owner check
            // before synchronous fsync of the complete original response.
            try journal.observe(response, role: role, operationID: operationID)
            return response
        }
        guard active else { throw AnyStructuralEditorError.sessionClosed }
        return try .init(body)
    }

    private func appendPhase(_ original: AnyStructuralJournalEntry, phase: AnyStructuralGroupDispatchPhase,
                             statusBeforePrepare: AnyJSON? = nil) async throws -> AnyStructuralManagedAssetAppendObservation {
        guard phase != .prepareAndCommit else { throw AnyStructuralEditorError.invalidContract("asset phase") }
        try await requireAssetService(kind: original.kind, mutation: phase != .status)
        guard original.inputs[AnyStructuralManagedAssetContract.appendProposalRole] != nil else {
            guard phase == .status else { throw AnyStructuralEditorError.unresolvedOperation }
            return .init(operationID: original.operationID, state: original.state, record: nil,
                nativeRecordObserved: false, assetContentReadbackVerified: false, receipt: nil,
                nativeFailure: nil, statusBeforePrepare: statusBeforePrepare)
        }
        let input = try assetInput(original)
        let retain = !completeTerminal(original)
        guard retain || phase == .status else { throw AnyStructuralEditorError.staleInput }
        let envelope: AnyStructuralNativeEnvelope
        if phase == .prepare { envelope = try await sendAssetBytes(original, input: input) }
        else { envelope = try await send(AnyStructuralManagedAssetContract.prefix + phase.rawValue,
                                         input, operationID: retain ? original.operationID : nil) }
        let entry = try assetEntry(original.operationID, kind: original.kind)
        let captured = try AnyStructuralManagedAssetContract.captured(entry)
        var anchor: AnyJSON?, best: AnyJSON?
        var candidates = try entry.observations.map { try AnyStructuralNativeEnvelope($0.body) }
        candidates.append(envelope)
        for candidate in candidates {
            guard let result = candidate.result else { continue }
            let record = try AnyStructuralManagedAssetContract.appendResult(result, input: input, capture: captured,
                workspace: workspace, objectID: objectID)
            if let record {
                if let first = anchor { guard try AnyStructuralContract.same(first, record) else { throw AnyStructuralEditorError.staleInput } }
                else { anchor = record }
            }
            if result["NativeRecordObserved"]?.bool == true {
                // A later unavailable read cannot downgrade an earlier actual
                // record/content ACK. It remains historical, not a fresh lease.
                if best?["AssetContentReadbackVerified"]?.bool != true || result["AssetContentReadbackVerified"]?.bool == true { best = result }
            }
        }
        let result = best ?? envelope.result
        let observed = result?["NativeRecordObserved"]?.bool == true
        let verified = result?["AssetContentReadbackVerified"]?.bool == true
        let state = result?["State"]?.string ?? "outcome-pending"
        let witness: AnyStructuralManagedAssetRecord?
        if let asset = anchor?["AssetRecord"] { witness = try AnyStructuralManagedAssetRecord(asset) }
        else { witness = nil }
        if retain {
            let next = observed && verified ? "verified-provisional" : (!observed && state == "obsolete" ? "conflict" : "pending")
            if entry.state != next { try journal.mark(next, operationID: entry.operationID) }
        }
        return .init(operationID: entry.operationID, state: state, record: witness,
            nativeRecordObserved: observed, assetContentReadbackVerified: verified, receipt: result,
            nativeFailure: envelope.failure, statusBeforePrepare: statusBeforePrepare)
    }

    private func referencePhase(_ original: AnyStructuralJournalEntry, phase: AnyStructuralGroupDispatchPhase,
                                statusBeforePrepare: AnyJSON? = nil) async throws -> AnyStructuralManagedAssetReferenceObservation {
        try await requireAssetService(kind: original.kind, mutation: phase != .status)
        guard let proposal = original.inputs[AnyStructuralManagedAssetContract.referenceProposalRole] else {
            guard phase == .status else { throw AnyStructuralEditorError.unresolvedOperation }
            return .init(operationID: original.operationID, phase: .captured, receipt: nil,
                historicalChangeID: nil, current: nil, outcome: nil, focusID: nil,
                nativeFailure: nil, currentReadError: nil, statusBeforePrepare: statusBeforePrepare)
        }
        let input = try assetInput(original)
        let retain = !completeTerminal(original)
        let dispatch = try await dispatchGroup(input, entry: original, admission: .assetReference, phase: phase, retain: retain)
        let entry = try assetEntry(original.operationID, kind: original.kind)
        let retained = try retainedCompleteRecord(entry, input: input, latest: dispatch.response,
            record: dispatch.receipt, admission: .assetReference)
        let receipt = retained.receipt ?? dispatch.response.result
        let changeID = retained.record?["ChangeID"]?.string
        var outcome: AnyJSON?, window: AnyTorahQuoteRead?, currentError: (any Error)?, focus: String?
        var observedPhase: AnyStructuralCompleteOperationPhase = dispatch.response.failure == nil &&
            dispatch.receipt?["State"]?.string == "prepared" ? .prepared : .pending
        if changeID == nil, dispatch.response.failure == nil, dispatch.receipt?["State"]?.string == "obsolete" {
            observedPhase = .conflict
        }
        if let changeID {
            observedPhase = .pending
            do {
                guard let originalInput = input["Input"] else { throw AnyStructuralEditorError.staleInput }
                let read = try await readCompleteWindow(originalInput.requireString("EpochCID"))
                guard let record = retained.record,
                      record["SeedActivationCID"]?.string.map({ AnyStructuralContract.exact($0, read.editor.seedCID) }) == true,
                      record["SeedSHA256"]?.string == read.editor.seedSHA256 else { throw AnyStructuralEditorError.staleInput }
                window = read; outcome = try read.editor.outcome(changeID)
                if let status = outcome?["Status"]?.string {
                    if status == "conflict" || status == "permanent-tombstone" { observedPhase = .conflict }
                    else if status == "applied-provisionally", dispatch.response.failure == nil,
                            dispatch.receipt?["NativeRecordObserved"]?.bool == true {
                        observedPhase = .verifiedProvisional
                        var id = proposal["FocusID"]?.string ?? ""
                        if let birth = proposal["FocusBirth"]?.integer {
                            let ids = try AnyStructuralContract.strings(record["NativeRecordIDs"], maximum: 2, allowEmpty: false)
                            guard birth == 0, ids.count == 2 else { throw AnyStructuralEditorError.invalidContract("asset signed birth") }
                            id = ids[1]
                        }
                        if !id.isEmpty, read.editor.block(id) != nil { focus = id }
                    }
                }
            } catch {
                try Task.checkCancellation()
                try await requireAssetService(kind: original.kind, mutation: false)
                currentError = error; observedPhase = .pending; window = nil; outcome = nil; focus = nil
            }
        }
        try retainCompletePhase(observedPhase, entry: entry, retain: retain)
        return .init(operationID: entry.operationID, phase: observedPhase, receipt: receipt,
            historicalChangeID: changeID, current: window, outcome: outcome, focusID: focus,
            nativeFailure: dispatch.response.failure, currentReadError: currentError, statusBeforePrepare: statusBeforePrepare)
    }

    // MARK: - Original ANY table source, same owner/journal/dispatch

    public func retainedTableSourceInput(operationID: String) throws -> AnyStructuralTableSourceRetainedInput {
        let entry = try tableRelationEntry(operationID, kind: AnyStructuralTableSourceContract.journalKind)
        let capture = try AnyStructuralTableSourceCapture(validating: entry.request)
        let proposal = try entry.inputs[AnyStructuralTableSourceContract.proposalRole].map {
            try AnyStructuralTableSourceProposal($0, capture: capture, workspace: workspace, storeID: storeID)
        }
        return .init(operationID: operationID, capture: capture, proposal: proposal,
                     state: entry.state, nativeObservations: entry.observations.map(\.body))
    }

    public func prepareTableSource(_ capture: AnyStructuralTableSourceCapture) async throws -> AnyStructuralTableSourceObservation {
        try begin(); defer { finishOperation() }
        try await requireTableRelationService(kind: AnyStructuralTableSourceContract.journalKind, mutation: true)
        guard capture.request["ObjectID"]?.string.map({ AnyStructuralContract.exact($0, objectID) }) == true else {
            throw AnyStructuralEditorError.wrongScope
        }
        try journal.reserveTableRelation(objectID: objectID, operationID: capture.operationID,
            kind: AnyStructuralTableSourceContract.journalKind, request: capture.request)
        return try await prepareTableSourceEntry(tableRelationEntry(capture.operationID, kind: AnyStructuralTableSourceContract.journalKind))
    }

    /// Explicit caller intent to replay the exact retained native Input after
    /// status. An unknown/error response is never interpreted as absence.
    public func resumeTableSourcePrepare(operationID: String) async throws -> AnyStructuralTableSourceObservation {
        try begin(); defer { finishOperation() }
        try await requireTableRelationService(kind: AnyStructuralTableSourceContract.journalKind, mutation: true)
        return try await prepareTableSourceEntry(tableRelationEntry(operationID, kind: AnyStructuralTableSourceContract.journalKind))
    }

    public func tableSourceStatus(operationID: String) async throws -> AnyStructuralTableSourceObservation {
        try begin(); defer { finishOperation() }
        return try await tableSourcePhase(tableRelationEntry(operationID, kind: AnyStructuralTableSourceContract.journalKind), phase: .status)
    }

    public func commitTableSource(operationID: String) async throws -> AnyStructuralTableSourceObservation {
        try begin(); defer { finishOperation() }
        let entry = try tableRelationEntry(operationID, kind: AnyStructuralTableSourceContract.journalKind)
        try await requireTableRelationService(kind: entry.kind, mutation: true)
        guard entry.inputs[AnyStructuralTableSourceContract.proposalRole] != nil else { throw AnyStructuralEditorError.unresolvedOperation }
        let status = try await tableSourcePhase(entry, phase: .status)
        let after = try tableRelationEntry(operationID, kind: entry.kind)
        if completeTerminal(after) || status.historicalChangeID != nil { return status }
        guard status.nativeFailure == nil, status.receipt?["Record"]?.object != nil,
              status.receipt?["Record"]?["State"]?.string != "obsolete" else { return status }
        return try await tableSourcePhase(after, phase: .commit)
    }

    private func tableRelationEntry(_ operationID: String, kind: String) throws -> AnyStructuralJournalEntry {
        _ = try AnyStructuralContract.digest(operationID)
        let entry = try journal.entry(operationID)
        guard entry.kind == kind, AnyStructuralTableRelationContract.isJournalKind(kind),
              AnyStructuralContract.exact(entry.objectID, objectID) else { throw AnyStructuralEditorError.wrongScope }
        try AnyStructuralTableRelationContract.validateJournalEntry(entry, workspace: workspace)
        return entry
    }

    private func tableRelationInput(_ entry: AnyStructuralJournalEntry) throws -> AnyJSON {
        let input = try AnyStructuralTableRelationContract.boundInput(entry, workspace: workspace, storeID: storeID)
        let native = entry.kind == AnyStructuralRelationValueContract.journalKind ? input : (input["Input"] ?? .null)
        storeID = try AnyStructuralBinding(native["Binding"] ?? .null, lowerCase: false).storeID
        return input
    }

    private func captureTableSourceIfNeeded(_ entry: AnyStructuralJournalEntry) async throws -> AnyStructuralJournalEntry {
        if entry.inputs[AnyStructuralTableSourceContract.proposalRole] != nil { return entry }
        guard !completeTerminal(entry) else { throw AnyStructuralEditorError.unresolvedOperation }
        try await requireTableRelationService(kind: entry.kind, mutation: true)
        let response = try await send("complete-table/capture", entry.request)
        let proposal = try response.requireResult()
        let capture = try AnyStructuralTableSourceCapture(validating: entry.request)
        _ = try AnyStructuralTableSourceProposal(proposal, capture: capture, workspace: workspace, storeID: storeID)
        // This genuine read-only capture can be too large for promised journal
        // retention. Refuse before Prepare; keep the original capture intact.
        try journal.bindInput(proposal, role: AnyStructuralTableSourceContract.proposalRole, operationID: entry.operationID)
        return try tableRelationEntry(entry.operationID, kind: entry.kind)
    }

    private func prepareTableSourceEntry(_ original: AnyStructuralJournalEntry) async throws -> AnyStructuralTableSourceObservation {
        let entry = try await captureTableSourceIfNeeded(original)
        let status = try await tableSourcePhase(entry, phase: .status)
        let after = try tableRelationEntry(entry.operationID, kind: entry.kind)
        if completeTerminal(after) || status.historicalChangeID != nil || status.receipt?["Record"]?["State"]?.string == "obsolete" {
            return status
        }
        return try await tableSourcePhase(after, phase: .prepare, statusBeforePrepare: status.receipt)
    }

    private func requireTableRelationService(kind: String, mutation: Bool) async throws {
        guard active, AnyStructuralTableRelationContract.isJournalKind(kind) else { throw AnyStructuralEditorError.sessionClosed }
        let client = client, session = session, binding = binding, authorize = authorize, workspace = workspace, objectID = objectID
        let experimental = experimentalAdmission
        try await session.perform { lease in
            let value = try await client.requestStructuralJSON(method: "GET",
                path: Self.path(workspace: workspace, objectID: objectID, role: "capabilities"), binding: binding,
                authorize: { try await lease.validate(); try await authorize() })
            if kind == AnyStructuralRelationValueContract.journalKind {
                let capabilities = try AnyStructuralRelationValueCapabilities(value)
                if mutation, let experimental {
                    try capabilities.requireService()
                    try experimental.require(value, family: .relationValue, binding: binding, session: session)
                } else if mutation { try capabilities.requireMutation() } else { try capabilities.requireService() }
            } else {
                let capabilities = try AnyStructuralTableSourceCapabilities(value)
                if mutation, let experimental {
                    try capabilities.requireService()
                    try experimental.require(value, family: .tableSource, binding: binding, session: session)
                } else if mutation { try capabilities.requireMutation() } else { try capabilities.requireService() }
            }
            try await client.requireNativeAccountRun(binding)
            try await lease.validate(); try await authorize(); try Task.checkCancellation()
        }
        guard active else { throw AnyStructuralEditorError.sessionClosed }
    }

    private func tableSourcePhase(_ original: AnyStructuralJournalEntry, phase: AnyStructuralGroupDispatchPhase,
                                  statusBeforePrepare: AnyJSON? = nil) async throws -> AnyStructuralTableSourceObservation {
        try await requireTableRelationService(kind: original.kind, mutation: phase != .status)
        guard original.inputs[AnyStructuralTableSourceContract.proposalRole] != nil else {
            guard phase == .status else { throw AnyStructuralEditorError.unresolvedOperation }
            return .init(operationID: original.operationID, phase: .captured, receipt: nil, historicalChangeID: nil,
                current: nil, outcome: nil, focusID: nil, nativeFailure: nil, currentReadError: nil, statusBeforePrepare: statusBeforePrepare)
        }
        let input = try tableRelationInput(original)
        let retain = !completeTerminal(original)
        let dispatch = try await dispatchGroup(input, entry: original, admission: .tableSource, phase: phase, retain: retain)
        let entry = try tableRelationEntry(original.operationID, kind: original.kind)
        let retained = try retainedCompleteRecord(entry, input: input, latest: dispatch.response,
            record: dispatch.receipt, admission: .tableSource)
        let receipt = retained.receipt ?? dispatch.response.result
        let changeID = retained.record?["ChangeID"]?.string
        var outcome: AnyJSON?, window: AnyTorahQuoteRead?, currentError: (any Error)?, focus: String?
        var observedPhase: AnyStructuralCompleteOperationPhase = dispatch.response.failure == nil &&
            dispatch.receipt?["State"]?.string == "prepared" ? .prepared : .pending
        if changeID == nil, dispatch.response.failure == nil, dispatch.receipt?["State"]?.string == "obsolete" {
            observedPhase = .conflict
        }
        if let changeID {
            observedPhase = .pending
            do {
                let operation = try AnyStructuralTableSourceOperation(validating: input["Operation"] ?? .null)
                guard let native = input["Input"] else { throw AnyStructuralEditorError.staleInput }
                let read = try await readCompleteWindow(native.requireString("EpochCID"))
                guard let record = retained.record,
                      record["SeedActivationCID"]?.string.map({ AnyStructuralContract.exact($0, read.editor.seedCID) }) == true,
                      record["SeedSHA256"]?.string == read.editor.seedSHA256 else { throw AnyStructuralEditorError.staleInput }
                window = read; outcome = try read.editor.outcome(changeID)
                if let status = outcome?["Status"]?.string {
                    if status == "conflict" || status == "permanent-tombstone" { observedPhase = .conflict }
                    else if status == "applied-provisionally", dispatch.response.failure == nil,
                            dispatch.receipt?["NativeRecordObserved"]?.bool == true,
                            let block = read.editor.block(operation.blockID), block.type == "table",
                            AnyStructuralContract.exact(block.rawText, operation.replacementMarkdown) {
                        observedPhase = .verifiedProvisional; focus = block.id
                    }
                }
            } catch {
                try Task.checkCancellation()
                try await requireTableRelationService(kind: original.kind, mutation: false)
                currentError = error; observedPhase = .pending; window = nil; outcome = nil; focus = nil
            }
        }
        try retainCompletePhase(observedPhase, entry: entry, retain: retain)
        return .init(operationID: entry.operationID, phase: observedPhase, receipt: receipt, historicalChangeID: changeID,
            current: window, outcome: outcome, focusID: focus, nativeFailure: dispatch.response.failure,
            currentReadError: currentError, statusBeforePrepare: statusBeforePrepare)
    }

    // MARK: - One original synced relation value, no fabricated Group

    public func retainedRelationValueInput(operationID: String) throws -> AnyStructuralRelationValueRetainedInput {
        let entry = try tableRelationEntry(operationID, kind: AnyStructuralRelationValueContract.journalKind)
        let capture = try AnyStructuralRelationValueCapture(validating: entry.request)
        let proposal = try entry.inputs[AnyStructuralRelationValueContract.proposalRole].map {
            try AnyStructuralRelationValueProposal($0, capture: capture, workspace: workspace, storeID: storeID)
        }
        return .init(operationID: operationID, capture: capture, proposal: proposal,
                     state: entry.state, nativeObservations: entry.observations.map(\.body))
    }

    public func prepareRelationValue(_ capture: AnyStructuralRelationValueCapture) async throws -> AnyStructuralRelationValueObservation {
        try begin(); defer { finishOperation() }
        try await requireTableRelationService(kind: AnyStructuralRelationValueContract.journalKind, mutation: true)
        guard capture.request["ObjectID"]?.string.map({ AnyStructuralContract.exact($0, objectID) }) == true else {
            throw AnyStructuralEditorError.wrongScope
        }
        try journal.reserveTableRelation(objectID: objectID, operationID: capture.operationID,
            kind: AnyStructuralRelationValueContract.journalKind, request: capture.request)
        return try await prepareRelationValueEntry(tableRelationEntry(capture.operationID, kind: AnyStructuralRelationValueContract.journalKind))
    }
    public func resumeRelationValuePrepare(operationID: String) async throws -> AnyStructuralRelationValueObservation {
        try begin(); defer { finishOperation() }
        try await requireTableRelationService(kind: AnyStructuralRelationValueContract.journalKind, mutation: true)
        return try await prepareRelationValueEntry(tableRelationEntry(operationID, kind: AnyStructuralRelationValueContract.journalKind))
    }
    public func relationValueStatus(operationID: String) async throws -> AnyStructuralRelationValueObservation {
        try begin(); defer { finishOperation() }
        return try await relationValuePhase(tableRelationEntry(operationID, kind: AnyStructuralRelationValueContract.journalKind), phase: .status)
    }
    public func commitRelationValue(operationID: String) async throws -> AnyStructuralRelationValueObservation {
        try begin(); defer { finishOperation() }
        let entry = try tableRelationEntry(operationID, kind: AnyStructuralRelationValueContract.journalKind)
        try await requireTableRelationService(kind: entry.kind, mutation: true)
        guard entry.inputs[AnyStructuralRelationValueContract.proposalRole] != nil else { throw AnyStructuralEditorError.unresolvedOperation }
        let status = try await relationValuePhase(entry, phase: .status)
        let after = try tableRelationEntry(operationID, kind: entry.kind)
        if completeTerminal(after) || status.nativeRecordObserved { return status }
        guard status.nativeFailure == nil, status.receipt?["Record"]?.object != nil, status.state != "obsolete" else { return status }
        return try await relationValuePhase(after, phase: .commit)
    }

    private func captureRelationValueIfNeeded(_ entry: AnyStructuralJournalEntry) async throws -> AnyStructuralJournalEntry {
        if entry.inputs[AnyStructuralRelationValueContract.proposalRole] != nil { return entry }
        guard !completeTerminal(entry) else { throw AnyStructuralEditorError.unresolvedOperation }
        try await requireTableRelationService(kind: entry.kind, mutation: true)
        let response = try await send("relation-value/capture", entry.request)
        let proposal = try response.requireResult()
        let capture = try AnyStructuralRelationValueCapture(validating: entry.request)
        _ = try AnyStructuralRelationValueProposal(proposal, capture: capture, workspace: workspace, storeID: storeID)
        try journal.bindInput(proposal, role: AnyStructuralRelationValueContract.proposalRole, operationID: entry.operationID)
        return try tableRelationEntry(entry.operationID, kind: entry.kind)
    }
    private func prepareRelationValueEntry(_ original: AnyStructuralJournalEntry) async throws -> AnyStructuralRelationValueObservation {
        let entry = try await captureRelationValueIfNeeded(original)
        let status = try await relationValuePhase(entry, phase: .status)
        let after = try tableRelationEntry(entry.operationID, kind: entry.kind)
        if completeTerminal(after) || status.nativeRecordObserved || status.state == "obsolete" { return status }
        // An explicit immutable replay, never an inference from an error.
        return try await relationValuePhase(after, phase: .prepare, statusBeforePrepare: status.receipt)
    }

    private func retainedRelationRecord(_ entry: AnyStructuralJournalEntry, input: AnyJSON,
                                        latest: AnyStructuralNativeEnvelope? = nil) throws -> (receipt: AnyJSON?, record: AnyJSON?) {
        var anchor: AnyJSON?, bestReceipt: AnyJSON?, bestRecord: AnyJSON?
        let immutable = ["Contract", "Grammar", "Binding", "EpochCID", "SeedActivationCID", "SeedSHA256",
            "ExpectedProjectionSHA256", "ChangeID", "RawSHA256", "PayloadSHA256", "NativeParents", "NativeRecordIDs"]
        var envelopes = try entry.observations.map { observation -> AnyStructuralNativeEnvelope in
            guard AnyStructuralRelationValueContract.roles.contains(observation.role) else { throw AnyStructuralEditorError.staleInput }
            return try .init(observation.body)
        }
        if let latest { envelopes.append(latest) }
        for envelope in envelopes {
            guard let result = envelope.result,
                  let record = try AnyStructuralTableRelationContract.relationRecord(result, input: input) else { continue }
            if let first = anchor {
                for key in immutable {
                    guard let before = first[key], let after = record[key], try AnyStructuralContract.same(before, after) else {
                        throw AnyStructuralEditorError.staleInput
                    }
                }
            } else { anchor = record }
            if record["NativeRecordObserved"]?.bool == true { bestReceipt = result; bestRecord = record }
        }
        return (bestReceipt, bestRecord)
    }

    private func relationValuePhase(_ original: AnyStructuralJournalEntry, phase: AnyStructuralGroupDispatchPhase,
                                    statusBeforePrepare: AnyJSON? = nil) async throws -> AnyStructuralRelationValueObservation {
        guard phase != .prepareAndCommit else { throw AnyStructuralEditorError.invalidContract("relation phase") }
        try await requireTableRelationService(kind: original.kind, mutation: phase != .status)
        guard original.inputs[AnyStructuralRelationValueContract.proposalRole] != nil else {
            guard phase == .status else { throw AnyStructuralEditorError.unresolvedOperation }
            return .init(operationID: original.operationID, state: original.state, nativeRecordObserved: false,
                receipt: nil, historicalChangeID: nil, nativeFailure: nil, statusBeforePrepare: statusBeforePrepare)
        }
        let input = try tableRelationInput(original), retain = !completeTerminal(original)
        guard retain || phase == .status else { throw AnyStructuralEditorError.staleInput }
        let response = try await send("relation-value/" + phase.rawValue, input, operationID: retain ? original.operationID : nil)
        let entry = try tableRelationEntry(original.operationID, kind: original.kind)
        let retained = try retainedRelationRecord(entry, input: input, latest: response)
        let latest = try response.result.flatMap { try AnyStructuralTableRelationContract.relationRecord($0, input: input) }
        let receipt = retained.receipt ?? response.result
        let record = retained.record ?? latest
        let observed = retained.record != nil
        let state = record?["State"]?.string ?? "outcome-pending"
        if retain {
            let next = !observed && response.failure == nil && state == "obsolete" ? "conflict" : "pending"
            if next != entry.state { try journal.mark(next, operationID: entry.operationID) }
        }
        return .init(operationID: entry.operationID, state: state, nativeRecordObserved: observed, receipt: receipt,
            historicalChangeID: retained.record?["ChangeID"]?.string, nativeFailure: response.failure,
            statusBeforePrepare: statusBeforePrepare)
    }

    /// Explicit original property readback after a retained signed ACK. The
    /// caller supplies its real application policy; no default policy or
    /// fabricated editor outcome is used. A failed read leaves that ACK intact.
    public func readRelationValue(operationID: String, policy: AnyNativePropertyPolicy) async throws -> AnyStructuralRelationValueReadObservation {
        try begin(); defer { finishOperation() }
        let entry = try tableRelationEntry(operationID, kind: AnyStructuralRelationValueContract.journalKind)
        let input = try tableRelationInput(entry)
        guard let record = try retainedRelationRecord(entry, input: input).record else { throw AnyStructuralEditorError.unresolvedOperation }
        let changeID = try record.requireString("ChangeID")
        let operation = try AnyStructuralRelationValueOperation(validating: input["Operation"] ?? .null)
        let epoch = try input.requireString("EpochCID")
        try await requireQuoteService(mutation: false)
        let before = try await readCompleteWindow(epoch)
        guard before.editor.seedCID.utf8.elementsEqual(try input.requireString("SeedActivationCID").utf8),
              before.editor.seedSHA256 == input["ExpectedSeedSHA256"]?.string else { throw AnyStructuralEditorError.staleInput }
        let client = client, session = session, binding = binding, authorize = authorize, workspace = workspace, objectID = objectID
        let snapshot = try await session.perform { lease in
            guard lease.generation == session.generation, lease.workspace == workspace else { throw AnyStructuralEditorError.wrongScope }
            try await client.requireNativeAccountRun(binding); try await lease.validate(); try await authorize()
            let reader = try AnyNativePropertyStore(client: client, workspace: workspace, policy: policy)
            let snapshot = try await reader.read(objectID: objectID, lease: lease)
            try await client.requireNativeAccountRun(binding); try await lease.validate(); try await authorize(); try Task.checkCancellation()
            return snapshot
        }
        guard active, snapshot.workspace == workspace, snapshot.objectID.utf8.elementsEqual(objectID.utf8),
              snapshot.generation == session.generation else { throw AnyStructuralEditorError.wrongScope }
        let window = try await readCompleteWindow(epoch)
        guard window.editor.seedCID.utf8.elementsEqual(before.editor.seedCID.utf8),
              window.editor.seedSHA256 == before.editor.seedSHA256 else { throw AnyStructuralEditorError.staleInput }
        let expected = AnyJSON.array(operation.values.map(AnyJSON.string))
        let actual = snapshot.raw[operation.property.ownerID]?[operation.property.propertyID]
        let matches = try actual.map { try AnyStructuralContract.same($0, expected) } ?? false
        let row = snapshot.rows.first { $0.id == operation.property }
        let readable = row?.isVisible == true && row?.definition.kind == .array &&
            row?.definition.scope == "synced" && row?.definition.xFormat?["type"]?.string == "relation"
        var readError: (any Error)?, retentionError: (any Error)?
        if !readable { readError = AnyNativePropertyError.readOnly }
        else if !completeTerminal(entry) {
            let proof = AnyStructuralTableRelationContract.relationReadback(snapshot: snapshot, window: window,
                record: record, operation: operation, policy: policy, matches: matches)
            do { try journal.retainRelationReadback(proof, operationID: operationID, matches: matches) }
            catch { retentionError = error }
        }
        // If actual storage failed the original journal is poisoned. Return the
        // complete actual snapshot plus that uncertainty; do not invent closure.
        var after: AnyStructuralJournalEntry?
        do { after = try tableRelationEntry(operationID, kind: entry.kind) }
        catch { if retentionError == nil { retentionError = error } }
        let state = after?.state ?? entry.state
        let closed = after?.inputs[AnyStructuralRelationValueContract.readbackRole] != nil
        return .init(operationID: operationID, historicalChangeID: changeID, nativeRecordObserved: true,
            snapshot: snapshot, window: window, currentValueMatches: readable && matches, journalClosureRetained: closed,
            journalState: state, currentReadError: readError, retentionError: retentionError)
    }
}
