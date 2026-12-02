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
    private var busy = false
    private var drainWaiters: [CheckedContinuation<Void, Never>] = []
    private var storeID: String?
    private var current: AnyStructuralRead?
    private var active = true

    private init(client: AnyHTTPClient, session: AnyApplicationSession, objectID: String,
                 binding: AnyNativeAccountRunBinding, journal: AnyStructuralIntentJournal,
                 authorize: @escaping @Sendable () async throws -> Void) {
        self.client = client; self.session = session; self.objectID = objectID
        self.workspace = session.workspace; self.binding = binding; self.journal = journal
        self.authorize = authorize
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

    private static func path(workspace: AnyTorahWorkspace, objectID: String, role: String) -> [String] {
        ["v1","pinkha","bound","spaces",workspace.spaceID,"objects",objectID,"structural"]
            + role.split(separator: "/").map(String.init)
    }

    private func begin() throws {
        guard active else { throw AnyStructuralEditorError.sessionClosed }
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

    /// Uses the SAME original protected journal. No prepare, recapture, new
    /// operation ID or native append occurs while inspecting retained DATA.
    public func retainedTorahQuoteInput(operationID: String) throws -> AnyTorahQuoteRetainedInput {
        let entry = try quoteEntry(operationID)
        return .init(operationID: entry.operationID, request: entry.request,
                     input: entry.inputs["torah-quote"], state: entry.state,
                     nativeObservations: entry.observations.map(\.body))
    }

    public func readTorahQuoteInsertions(epochCID: String? = nil) async throws -> AnyTorahQuoteRead {
        try begin(); defer { finishOperation() }
        try await requireQuoteService(mutation: false)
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
        try begin(); defer { finishOperation() }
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
        try begin(); defer { finishOperation() }
        try await requireQuoteService(mutation: true)
        let entry = try quoteEntry(operationID)
        guard entry.inputs["torah-quote"] != nil else { throw AnyStructuralEditorError.unresolvedOperation }
        return try await quoteObservation(entry: entry,
            role: quoteTerminal(entry) ? "status" : "commit", retain: !quoteTerminal(entry))
    }

    /// Native status is read-only. Local ACK retention uses the original
    /// append-only journal; it does not reserve or prepare a native operation.
    public func torahQuoteInsertionStatus(operationID: String) async throws -> AnyTorahQuoteInsertionObservation {
        try begin(); defer { finishOperation() }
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
        let client = client, session = session, binding = binding, authorize = authorize
        let workspace = workspace, objectID = objectID
        try await session.perform { lease in
            let value = try await client.requestStructuralJSON(method: "GET",
                path: Self.path(workspace: workspace, objectID: objectID, role: "capabilities"),
                binding: binding, authorize: { try await lease.validate(); try await authorize() })
            if mutation { try AnyTorahQuoteServiceCapabilities.requireMutation(value) }
            else { try AnyTorahQuoteServiceCapabilities.requireRead(value) }
            try await client.requireNativeAccountRun(binding)
            try await lease.validate(); try await authorize(); try Task.checkCancellation()
        }
        guard active else { throw AnyStructuralEditorError.sessionClosed }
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


    private func send(_ role: String, _ input: AnyJSON, operationID: String? = nil) async throws -> AnyStructuralNativeEnvelope {
        guard active else { throw AnyStructuralEditorError.sessionClosed }
        let client = client, session = session, binding = binding, journal = journal
        let authorize = authorize, objectID = objectID, workspace = workspace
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
        try begin(); defer { finishOperation() }
        let read = try await discovery()
        if let entry = try journal.unresolved(objectID: objectID) {
            return .pending(operationID: entry.operationID, phase: entry.kind, read: read)
        }
        return read.map(AnyStructuralOperationState.current) ?? .absent
    }

    /// Explicit initial activation. A prior ambiguous attempt is never replaced.
    /// Both operation IDs are durable before the first capture/prepare call.
    public func activate() async throws -> AnyStructuralOperationState {
        try begin(); defer { finishOperation() }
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
        guard entry.kind != AnyTorahQuoteContract.contract else { throw AnyTorahQuoteError.compoundMutationUnsupported }
        _ = try await discovery()
        if entry.kind == "activation" { return try await resumeActivation(entry, commit: true) }
        return try await resumeGroup(entry, commit: true)
    }

    public func reconcile() async throws -> AnyStructuralOperationState {
        try begin(); defer { finishOperation() }
        guard let entry = try journal.unresolved(objectID: objectID) else {
            return try await discovery().map(AnyStructuralOperationState.current) ?? .absent
        }
        guard entry.kind != AnyTorahQuoteContract.contract else { throw AnyTorahQuoteError.compoundMutationUnsupported }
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
        guard let read = current, read.projectionSHA256 == input.request["ExpectedProjectionSHA256"]?.string,
              input.request["ObjectID"]?.string == objectID else { throw AnyStructuralEditorError.staleInput }
        try journal.reserve(objectID: objectID, operationID: input.operationID, kind: "keyboard", request: input.request)
        return try await resumeGroup(try journal.entry(input.operationID), commit: true)
    }

    public func inverse(changeID: String, redo: Bool) async throws -> AnyStructuralOperationState {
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

    private func validateGroup(_ input: AnyJSON, entry: AnyStructuralJournalEntry) throws {
        guard input["Contract"]?.string == AnyStructuralContract.service,
              input["EpochCID"]?.string == entry.request["EpochCID"]?.string,
              input["Group"]?["Epoch"]?.string == input["EpochCID"]?.string else {
            throw AnyStructuralEditorError.invalidContract("group proposal")
        }
        if entry.kind == "keyboard" {
            guard input["ExpectedProjectionSHA256"]?.string == entry.request["ExpectedProjectionSHA256"]?.string,
                  let parents = input["ExpectedNativeParents"], let requested = entry.request["ExpectedNativeParents"],
                  try AnyStructuralContract.same(parents, requested) else { throw AnyStructuralEditorError.staleInput }
        }
        let actual = try AnyStructuralBinding(input["Binding"] ?? .null, lowerCase: false)
        try actual.require(workspace: workspace, objectID: objectID, operationID: entry.operationID, storeID: storeID)
    }

    private func groupReceipt(_ envelope: AnyStructuralNativeEnvelope, input: AnyJSON) throws -> AnyJSON? {
        guard let receipt = envelope.result else { return nil }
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
        let response: AnyStructuralNativeEnvelope
        if commit {
            let prepared = try await send("group/prepare", input, operationID: entry.operationID)
            if let refusal = try await unreservedAdmissionConflict(prepared, input: input, entry: entry) { return refusal }
            guard let receipt = try groupReceipt(prepared, input: input), prepared.failure == nil,
                  receipt["State"]?.string != "obsolete" else { return try pending(entry, phase: "group prepare") }
            response = try await send("group/commit", input, operationID: entry.operationID)
        } else {
            response = try await send("group/status", input, operationID: entry.operationID)
        }
        guard let receipt = try groupReceipt(response, input: input),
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
              let proposal = try AnyStructuralNativeEnvelope(observation.body).result,
              let offset = proposal["FocusUTF16"]?.integer, offset >= 0, offset <= 65_536 else { return nil }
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
