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
        _ = try await discovery()
        if entry.kind == "activation" { return try await resumeActivation(entry, commit: true) }
        return try await resumeGroup(entry, commit: true)
    }

    public func reconcile() async throws -> AnyStructuralOperationState {
        try begin(); defer { finishOperation() }
        guard let entry = try journal.unresolved(objectID: objectID) else {
            return try await discovery().map(AnyStructuralOperationState.current) ?? .absent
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
