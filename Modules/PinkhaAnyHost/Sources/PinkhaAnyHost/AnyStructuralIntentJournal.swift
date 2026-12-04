import Foundation
import Crypto
import PinkhaAnyEngine
import PinkhaAnyIntegration
#if canImport(Darwin)
import Darwin
#endif

private enum AnyStructuralJournalStorageError: Error {
    case journalUnavailable, corruptJournal, journalFull
}
private struct AnyStructuralJournalScope: Codable {
    let workspace: AnyTorahWorkspace
    let networkID: String
}
struct AnyStructuralJournalEntry: Codable, Sendable {
    let objectID: String
    let operationID: String
    let kind: String
    let request: AnyJSON
    var inputs: [String: AnyJSON] = [:]
    var observations: [Observation] = []
    var state = "captured"
    // Synthesized Codable omits nil. All original entry encodings stay exact.
    var assetRetention: AnyStructuralAssetRetentionPlan? = nil
    // Closed table/relation kinds use the same physical chain and plan shape.
    // Nil is omitted; every pre-0.1.6 ordinary and asset encoding stays exact.
    var tableRelationRetention: AnyStructuralAssetRetentionPlan? = nil
    var reservedBytes: Int { (assetRetention?.reservedBytes ?? 0) + (tableRelationRetention?.reservedBytes ?? 0) }
    var reservedRecords: Int { (assetRetention?.rows.count ?? 0) + (tableRelationRetention?.rows.count ?? 0) }
    struct Observation: Codable, Sendable {
        let role: String
        let body: AnyJSON
    }
}

/// One physical protected chain. The legacy ANY façade and the explicit Heart
/// façade select distinct scope bytes but never open two cores for one scope.
/// All mutable chain state and every backend access use this one original lock.
final class ProtectedIntentJournalCore: @unchecked Sendable {
    let lock = NSLock()
    fileprivate let files: AnyStructuralMetadataFiles
    var sequence = 0
    var chain = ""
    var allocated = 0
    var poisoned = false
    private let heartFamily: Bool
    static let maximumBytes = 32 << 20
    static let maximumRows = 4_096
    static let maximumRowBytes = 1 << 20

    fileprivate init(files: AnyStructuralMetadataFiles, heartFamily: Bool = false) {
        self.files = files; self.heartFamily = heartFamily
    }

    static func openHeart(scopeBytes: Data, parent: URL) throws -> ProtectedIntentJournalCore {
        let files = try AnyStructuralMetadataFiles(parent: parent, scope: AnyContentDigest.sha256(scopeBytes))
        let result = ProtectedIntentJournalCore(files: files, heartFamily: true)
        result.allocated = scopeBytes.count
        return result
    }

    func withLock<Value>(_ body: () throws -> Value) rethrows -> Value {
        lock.lock(); defer { lock.unlock() }
        return try body()
    }

    /// Called under the single core lock, including cache-only/idempotent reads.
    func requireAvailable() throws {
        guard !poisoned else { throw AnyStructuralEditorError.journalUnavailable }
        do { try files.requireOwnership() }
        catch {
            poisoned = true
            throw AnyStructuralEditorError.journalUnavailable
        }
    }

    func readHeartRows() throws -> [(String, Data)] {
        guard heartFamily else { throw AnyStructuralEditorError.wrongScope }
        try requireAvailable()
        return try files.readAll(maximumFiles: Self.maximumRows + 1)
    }

    func createHeartScope(_ bytes: Data) throws {
        guard heartFamily, sequence == 0, allocated == bytes.count else {
            throw AnyStructuralEditorError.wrongScope
        }
        try requireAvailable()
        do { try files.append(name: "workspace.json", bytes: bytes) }
        catch { poisoned = true; throw error }
    }

    /// Typed family logic forecasts/consumes its own credit before this write.
    /// A failure retains the created prefix and poisons this same core; there is
    /// no truncation, rollback, replacement row, or second storage lane.
    func appendHeartRow(_ bytes: Data) throws {
        guard heartFamily else { throw AnyStructuralEditorError.wrongScope }
        try requireAvailable()
        guard sequence < Self.maximumRows, !bytes.isEmpty, bytes.count <= Self.maximumRowBytes,
              bytes.count <= Self.maximumBytes - allocated else { throw AnyStructuralEditorError.journalFull }
        do {
            try files.append(name: String(format: "%06d.json", sequence + 1), bytes: bytes)
            sequence += 1; chain = AnyContentDigest.sha256(bytes); allocated += bytes.count
        } catch { poisoned = true; throw error }
    }

    static func removeHeartScope(_ scope: HeartTableStorageScope, parent: URL) throws {
        #if canImport(Darwin)
        try AnyStructuralMetadataFiles.removeAccountData(scope.accountID, parent: parent, heartScope: scope)
        #else
        throw AnyStructuralEditorError.journalUnavailable
        #endif
    }
}

/// Private, protected caller intentions. The native Store remains authoritative.
/// Every complete original input is durable before prepare/commit; unknown
/// replies retain the same operation for status, including after process death.
/// Credentials, run authorization tokens and managed authorization are never serialized.
/// A managed intention may retain its non-secret original CAS run timestamp.
///
/// Safety: the lock covers every mutable field and every descriptor operation;
/// synchronous ACK retention can run before AnyApplicationSession's next await.
public final class AnyStructuralIntentJournal: @unchecked Sendable {
    public let workspace: AnyTorahWorkspace
    public let networkID: String
    private let core: ProtectedIntentJournalCore
    private var lock: NSLock { core.lock }
    private var files: AnyStructuralMetadataFiles { core.files }
    private var entries: [String: AnyStructuralJournalEntry] = [:]
    private var sequence: Int { get { core.sequence } set { core.sequence = newValue } }
    private var chain: String { get { core.chain } set { core.chain = newValue } }
    private var allocated: Int { get { core.allocated } set { core.allocated = newValue } }
    private var poisoned: Bool { get { core.poisoned } set { core.poisoned = newValue } }
    private static let maximumBytes = 32 << 20
    private struct Record: Codable {
        let version: Int
        let sequence: Int
        let previousSHA256: String
        let entry: AnyStructuralJournalEntry
    }

    private init(workspace: AnyTorahWorkspace, networkID: String, files: AnyStructuralMetadataFiles) {
        self.workspace = workspace; self.networkID = networkID; self.core = ProtectedIntentJournalCore(files: files)
    }

    public static func open(workspace: AnyTorahWorkspace, networkID: String) async throws -> AnyStructuralIntentJournal {
        #if canImport(Darwin)
        return try await Task.detached {
            let support = try FileManager.default.url(for: .applicationSupportDirectory,
                in: .userDomainMask, appropriateFor: nil, create: true)
            let host = support.appendingPathComponent("Anytype", isDirectory: true)
            try FileManager.default.createDirectory(at: host, withIntermediateDirectories: true)
            return try load(workspace: workspace, networkID: networkID, parent: host)
        }.value
        #else
        throw AnyStructuralEditorError.journalUnavailable
        #endif
    }

    #if DEBUG
    static func openForTesting(workspace: AnyTorahWorkspace, networkID: String, parent: URL) throws -> AnyStructuralIntentJournal {
        try load(workspace: workspace, networkID: networkID, parent: parent)
    }
    #endif

    private static func load(workspace: AnyTorahWorkspace, networkID: String, parent: URL) throws -> AnyStructuralIntentJournal {
        _ = try AnyStructuralContract.id(networkID)
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        let scopeBytes = try encoder.encode(AnyStructuralJournalScope(workspace: workspace, networkID: networkID))
        let files = try AnyStructuralMetadataFiles(parent: parent, scope: AnyContentDigest.sha256(scopeBytes))
        let stored = try files.readAll(maximumFiles: 4097)
        let result = AnyStructuralIntentJournal(workspace: workspace, networkID: networkID, files: files)
        result.allocated = scopeBytes.count
        var hasScope = false
        for (name, data) in stored.sorted(by: { $0.0 < $1.0 }) {
            if name == "workspace.json" {
                guard data == scopeBytes else { throw AnyStructuralEditorError.wrongScope }
                hasScope = true; continue
            }
            let record = try JSONDecoder().decode(Record.self, from: data)
            guard record.version == 1, record.sequence == result.sequence + 1,
                  record.previousSHA256 == result.chain,
                  name == String(format: "%06d.json", record.sequence),
                  try encoder.encode(record) == data else {
                throw AnyStructuralEditorError.journalUnavailable
            }
            try result.validate(record.entry, previous: result.entries[record.entry.operationID])
            result.entries[record.entry.operationID] = record.entry
            result.sequence = record.sequence; result.chain = AnyContentDigest.sha256(data)
            result.allocated += data.count
            let reserved = result.entries.values.reduce(0) { $0 + $1.reservedBytes }
            let slots = result.entries.values.reduce(0) { $0 + $1.reservedRecords }
            guard result.allocated <= maximumBytes, reserved <= maximumBytes - result.allocated,
                  slots <= 4096 - result.sequence else { throw AnyStructuralEditorError.journalUnavailable }
        }
        guard hasScope || stored.isEmpty, result.allocated <= maximumBytes else {
            throw AnyStructuralEditorError.journalUnavailable
        }
        if !hasScope { try files.append(name: "workspace.json", bytes: scopeBytes) }
        return result
    }

    func unresolved(objectID: String) throws -> AnyStructuralJournalEntry? {
        lock.lock(); defer { lock.unlock() }
        try requireAvailable()
        let active = entries.values.filter {
            AnyStructuralContract.exact($0.objectID, objectID) &&
            !["verified-provisional","conflict","refused-before-prepare"].contains($0.state)
        }
        guard active.count <= 1 else { throw AnyStructuralEditorError.journalUnavailable }
        return active.first
    }

    /// Additive managed-document view over the same protected journal.
    func managedEntries() throws -> [AnyStructuralJournalEntry] {
        lock.lock(); defer { lock.unlock() }
        try requireAvailable()
        return entries.values.filter { $0.kind == "managed-document-text-v1" }
    }

    /// State and first native request/receipt are fsynced together. This avoids
    /// a crash gap between retaining the dispatch input and claiming ownership.
    func transitionManaged(operationID: String, expectedState: String, state: String,
                           input: AnyJSON? = nil, observation: AnyJSON? = nil) throws {
        lock.lock(); defer { lock.unlock() }
        try requireAvailable()
        guard var value = entries[operationID] else {
            throw AnyStructuralEditorError.journalUnavailable
        }
        guard value.kind == "managed-document-text-v1", value.state == expectedState else {
            throw AnyManagedDocumentOutboxError.invalidTransition
        }
        if let input {
            guard value.inputs["managed-native-request"] == nil else {
                throw AnyManagedDocumentOutboxError.invalidTransition
            }
            value.inputs["managed-native-request"] = input
        }
        if let observation {
            value.observations.append(.init(role: state == "conflict" ? "managed-conflict" : "managed-ack",
                                            body: observation))
        }
        value.state = state
        try append(value)
    }

    func entry(_ operationID: String) throws -> AnyStructuralJournalEntry {
        lock.lock(); defer { lock.unlock() }
        try requireAvailable()
        guard let value = entries[operationID] else { throw AnyStructuralEditorError.journalUnavailable }
        return value
    }

    func reserve(objectID: String, operationID: String, kind: String, request: AnyJSON) throws {
        lock.lock(); defer { lock.unlock() }
        try requireAvailable()
        if let old = entries[operationID] {
            guard AnyStructuralContract.exact(old.objectID, objectID), old.kind == kind,
                  try AnyStructuralContract.same(old.request, request) else {
                throw AnyStructuralEditorError.staleInput
            }
            return
        }
        guard !entries.values.contains(where: {
            AnyStructuralContract.exact($0.objectID, objectID) &&
            !["verified-provisional","conflict","refused-before-prepare"].contains($0.state)
        }) else { throw AnyStructuralEditorError.unresolvedOperation }
        try append(.init(objectID: objectID, operationID: operationID, kind: kind, request: request))
    }

    /// Local retention only: no HTTP, native capture, authority or lease. The
    /// original chain atomically owns the bytes and their complete immutable
    /// capture, together with finite future record/ACK headroom.
    func reserveAsset(objectID: String, operationID: String, kind: String, request: AnyJSON) throws {
        lock.lock(); defer { lock.unlock() }
        try requireAvailable()
        guard AnyStructuralManagedAssetContract.isJournalKind(kind) else {
            throw AnyStructuralEditorError.journalUnavailable
        }
        if let old = entries[operationID] {
            guard AnyStructuralContract.exact(old.objectID, objectID), old.kind == kind,
                  try AnyStructuralContract.same(old.request, request) else { throw AnyStructuralEditorError.staleInput }
            return
        }
        guard !entries.values.contains(where: {
            AnyStructuralContract.exact($0.objectID, objectID) && !Self.terminal($0)
        }) else { throw AnyStructuralEditorError.unresolvedOperation }
        var value = AnyStructuralJournalEntry(objectID: objectID, operationID: operationID, kind: kind, request: request)
        value = try planAsset(value, additionalAcknowledgements: 0, records: 3, phase: "", inputSHA256: "")
        // Expected capacity refusal must precede append's poison-on-failure path.
        _ = try preparedWrite(value)
        try append(value)
    }

    /// Retain a phase/input fingerprint BEFORE the network await. Renewing a
    /// finite plan preserves all unconsumed credit; time never releases it.
    func beginAssetDispatch(operationID: String, role: String, input: AnyJSON) throws {
        lock.lock(); defer { lock.unlock() }
        try requireAvailable()
        guard var value = entries[operationID], !Self.terminal(value),
              AnyStructuralManagedAssetContract.isJournalKind(value.kind),
              AnyStructuralManagedAssetContract.roles(value.kind).contains(role) else {
            throw AnyStructuralEditorError.journalUnavailable
        }
        let expected = try AnyStructuralManagedAssetContract.boundInput(value, workspace: workspace)
        guard try AnyStructuralContract.same(expected, input) else { throw AnyStructuralEditorError.staleInput }
        let fingerprint = AnyContentDigest.sha256(try AnyHostCanonical.bytes(input, maximumBytes: 16 << 20))
        value.state = "pending"
        // Spend already promised rows first. Replanning is needed only if the
        // exact next ACK/terminal row no longer fits the unconsumed credit.
        // No other operation may consume that credit between these writes.
        let remaining = 64 - value.observations.count
        guard remaining > 0 else { throw AnyStructuralEditorError.journalFull }
        if let old = value.assetRetention, old.rows.count >= 3,
           let available = old.rows.prefix(3).min(),
           try assetRowBound(value, additionalAcknowledgements: 1, records: old.rows.count) <= available {
            value.assetRetention = .init(version: 1, rows: old.rows, pendingPhase: role, inputSHA256: fingerprint)
        } else {
            value = try planAsset(value, additionalAcknowledgements: min(4, remaining), records: 10,
                                  phase: role, inputSHA256: fingerprint)
        }
        _ = try preparedWrite(value)
        try append(value)
    }

    /// Local retention only: no HTTP, native capture, authority or lease. The
    /// original chain atomically owns the bytes and their complete immutable
    /// capture, together with finite future record/ACK headroom.
    func reserveTableRelation(objectID: String, operationID: String, kind: String, request: AnyJSON) throws {
        lock.lock(); defer { lock.unlock() }
        try requireAvailable()
        guard AnyStructuralTableRelationContract.isJournalKind(kind) else {
            throw AnyStructuralEditorError.journalUnavailable
        }
        if let old = entries[operationID] {
            guard AnyStructuralContract.exact(old.objectID, objectID), old.kind == kind,
                  try AnyStructuralContract.same(old.request, request) else { throw AnyStructuralEditorError.staleInput }
            return
        }
        guard !entries.values.contains(where: {
            AnyStructuralContract.exact($0.objectID, objectID) && !Self.terminal($0)
        }) else { throw AnyStructuralEditorError.unresolvedOperation }
        var value = AnyStructuralJournalEntry(objectID: objectID, operationID: operationID, kind: kind, request: request)
        value = try planTableRelation(value, additionalAcknowledgements: 0, records: 3, phase: "", inputSHA256: "")
        // Expected capacity refusal must precede append's poison-on-failure path.
        _ = try preparedWrite(value)
        try append(value)
    }

    /// Retain a phase/input fingerprint BEFORE the network await. Renewing a
    /// finite plan preserves all unconsumed credit; time never releases it.
    func beginTableRelationDispatch(operationID: String, role: String, input: AnyJSON) throws {
        lock.lock(); defer { lock.unlock() }
        try requireAvailable()
        guard var value = entries[operationID], !Self.terminal(value),
              AnyStructuralTableRelationContract.isJournalKind(value.kind),
              AnyStructuralTableRelationContract.roles(value.kind).contains(role) else {
            throw AnyStructuralEditorError.journalUnavailable
        }
        let expected = try AnyStructuralTableRelationContract.boundInput(value, workspace: workspace)
        guard try AnyStructuralContract.same(expected, input) else { throw AnyStructuralEditorError.staleInput }
        let fingerprint = AnyContentDigest.sha256(try AnyHostCanonical.bytes(input, maximumBytes: 16 << 20))
        value.state = "pending"
        // Spend already promised rows first. Replanning is needed only if the
        // exact next ACK/terminal row no longer fits the unconsumed credit.
        // No other operation may consume that credit between these writes.
        let remaining = 64 - value.observations.count
        guard remaining > 0 else { throw AnyStructuralEditorError.journalFull }
        if let old = value.tableRelationRetention, old.rows.count >= 3,
           let available = old.rows.prefix(3).min(),
           try tableRelationRowBound(value, additionalAcknowledgements: 1, records: old.rows.count) <= available {
            value.tableRelationRetention = .init(version: 1, rows: old.rows, pendingPhase: role, inputSHA256: fingerprint)
        } else {
            value = try planTableRelation(value, additionalAcknowledgements: min(4, remaining), records: 10,
                                  phase: role, inputSHA256: fingerprint)
        }
        _ = try preparedWrite(value)
        try append(value)
    }

    private static func terminal(_ value: AnyStructuralJournalEntry) -> Bool {
        ["verified-provisional", "conflict", "refused-before-prepare"].contains(value.state)
    }

    private func planAsset(_ original: AnyStructuralJournalEntry, additionalAcknowledgements: Int,
                           records: Int, phase: String, inputSHA256: String) throws -> AnyStructuralJournalEntry {
        var value = original
        let retainedCount = original.assetRetention?.rows.count ?? 0
        let count = max(records, retainedCount)
        guard count > 0, count <= 4096 - sequence,
              additionalAcknowledgements >= 0,
              additionalAcknowledgements <= 64 - value.observations.count else {
            throw AnyStructuralEditorError.journalFull
        }
        let maximum = try assetRowBound(value, additionalAcknowledgements: additionalAcknowledgements, records: count)
        let oldRows = original.assetRetention?.rows ?? []
        let rows = (0..<count).map { max(maximum, $0 < oldRows.count ? oldRows[$0] : 0) }
        value.assetRetention = .init(version: 1, rows: rows, pendingPhase: phase, inputSHA256: inputSHA256)
        return value
    }

    private func assetRowBound(_ value: AnyStructuralJournalEntry, additionalAcknowledgements: Int, records: Int) throws -> Int {
        // Forecast objects are local measurements only; the actual chain never
        // contains a fabricated native Group, receipt or response.
        var forecast = try AnyStructuralManagedAssetContract.capacityEntry(value, workspace: workspace,
            additionalAcknowledgements: additionalAcknowledgements)
        forecast.state = "refused-before-prepare" // longest original state spelling
        forecast.assetRetention = .init(version: 1, rows: Array(repeating: 1 << 20, count: records),
            pendingPhase: AnyStructuralManagedAssetContract.prefix + "reference/prepare",
            inputSHA256: String(repeating: "f", count: 64))
        let maximum = try encodedRecord(forecast, sequence: 4096, chain: String(repeating: "f", count: 64)).count
        guard maximum <= 1 << 20 else { throw AnyStructuralEditorError.journalFull }
        return maximum
    }

    private func planTableRelation(_ original: AnyStructuralJournalEntry, additionalAcknowledgements: Int,
                           records: Int, phase: String, inputSHA256: String) throws -> AnyStructuralJournalEntry {
        var value = original
        let retainedCount = original.tableRelationRetention?.rows.count ?? 0
        let count = max(records, retainedCount)
        guard count > 0, count <= 4096 - sequence,
              additionalAcknowledgements >= 0,
              additionalAcknowledgements <= 64 - value.observations.count else {
            throw AnyStructuralEditorError.journalFull
        }
        let maximum = try tableRelationRowBound(value, additionalAcknowledgements: additionalAcknowledgements, records: count)
        let oldRows = original.tableRelationRetention?.rows ?? []
        let rows = (0..<count).map { max(maximum, $0 < oldRows.count ? oldRows[$0] : 0) }
        value.tableRelationRetention = .init(version: 1, rows: rows, pendingPhase: phase, inputSHA256: inputSHA256)
        return value
    }

    private func tableRelationRowBound(_ value: AnyStructuralJournalEntry, additionalAcknowledgements: Int, records: Int) throws -> Int {
        // Forecast objects are local measurements only; the actual chain never
        // contains a fabricated native Group, receipt or response.
        var forecast = try AnyStructuralTableRelationContract.capacityEntry(value, workspace: workspace,
            additionalAcknowledgements: additionalAcknowledgements)
        forecast.state = "refused-before-prepare" // longest original state spelling
        forecast.tableRelationRetention = .init(version: 1, rows: Array(repeating: 1 << 20, count: records),
            pendingPhase: AnyStructuralTableRelationContract.prefix(value.kind) + "prepare",
            inputSHA256: String(repeating: "f", count: 64))
        let maximum = try encodedRecord(forecast, sequence: 4096, chain: String(repeating: "f", count: 64)).count
        guard maximum <= 1 << 20 else { throw AnyStructuralEditorError.journalFull }
        return maximum
    }

    func bindInput(_ input: AnyJSON, role: String, operationID: String) throws {
        lock.lock(); defer { lock.unlock() }
        try requireAvailable()
        guard var value = entries[operationID] else { throw AnyStructuralEditorError.journalUnavailable }
        if let old = value.inputs[role] {
            guard try AnyStructuralContract.same(old, input) else { throw AnyStructuralEditorError.staleInput }
            return
        }
        value.inputs[role] = input
        if AnyStructuralManagedAssetContract.isJournalKind(value.kind) {
            // Capture has not signed/appended anything. Bind its genuine Group
            // only after accounting for the complete input and future ACK rows.
            value = try planAsset(value, additionalAcknowledgements: min(4, 64 - value.observations.count),
                                  records: 10, phase: "", inputSHA256: "")
            _ = try preparedWrite(value)
        } else if AnyStructuralTableRelationContract.isJournalKind(value.kind) {
            // Retain the genuine native proposal only after measuring its full
            // row plus the closed successful ACK and terminal record bounds.
            value = try planTableRelation(value, additionalAcknowledgements: min(4, 64 - value.observations.count),
                                           records: 10, phase: "", inputSHA256: "")
            _ = try preparedWrite(value)
        }
        try append(value)
    }

    /// One atomic local readback/terminal row, after the ORIGINAL current
    /// reader has returned. Its complete raw snapshot/catalog/definitions and
    /// original selected policy are measured, never truncated or fabricated.
    /// A predictable capacity refusal leaves the previous pending row intact.
    func retainRelationReadback(_ proof: AnyJSON, operationID: String, matches: Bool) throws {
        lock.lock(); defer { lock.unlock() }
        try requireAvailable()
        guard var value = entries[operationID],
              value.kind == AnyStructuralRelationValueContract.journalKind, !Self.terminal(value),
              value.inputs[AnyStructuralRelationValueContract.readbackRole] == nil else {
            throw AnyStructuralEditorError.journalUnavailable
        }
        value.inputs[AnyStructuralRelationValueContract.readbackRole] = proof
        value.state = matches ? "verified-provisional" : "conflict"
        try AnyStructuralTableRelationContract.validateRelationReadback(proof, entry: value, workspace: workspace)
        value = try planTableRelation(value, additionalAcknowledgements: 0, records: 1, phase: "", inputSHA256: "")
        _ = try preparedWrite(value)
        try append(value)
    }

    /// Called synchronously immediately after the bound HTTP response, before
    /// a lease/cancellation await can prevent delivery to the old mounted UI.
    func observe(_ body: AnyJSON, role: String, operationID: String) throws {
        lock.lock(); defer { lock.unlock() }
        try requireAvailable()
        guard var value = entries[operationID], value.observations.count < 64 else {
            throw AnyStructuralEditorError.journalUnavailable
        }
        value.observations.append(.init(role: role, body: body)); try append(value)
    }

    func mark(_ state: String, operationID: String) throws {
        lock.lock(); defer { lock.unlock() }
        try requireAvailable()
        guard var value = entries[operationID] else { throw AnyStructuralEditorError.journalUnavailable }
        value.state = state; try append(value)
    }

    /// Called while `lock` is held, including paths that only read cached data.
    private func requireAvailable() throws {
        guard !poisoned else { throw AnyStructuralEditorError.journalUnavailable }
        do { try files.requireOwnership() }
        catch {
            poisoned = true
            throw AnyStructuralEditorError.journalUnavailable
        }
    }

    private func validate(_ value: AnyStructuralJournalEntry, previous: AnyStructuralJournalEntry?) throws {
        _ = try AnyStructuralContract.id(value.objectID); _ = try AnyStructuralContract.digest(value.operationID)
        guard ["activation","keyboard","inverse","managed-document-text-v1","managed-content-migration-v1",
               AnyTorahQuoteContract.contract, AnyStructuralCompleteWindowContract.contract,
               AnyStructuralRichContract.contract, AnyStructuralManagedAssetContract.appendJournal,
               AnyStructuralManagedAssetContract.referenceJournal, AnyStructuralTableSourceContract.journalKind,
               AnyStructuralRelationValueContract.journalKind].contains(value.kind),
              value.inputs.count <= 4, value.observations.count <= 64,
              ["captured","pending","verified-provisional","conflict","refused-before-prepare"].contains(value.state) else {
            throw AnyStructuralEditorError.journalUnavailable
        }
        if AnyStructuralManagedAssetContract.isJournalKind(value.kind) {
            try AnyStructuralManagedAssetContract.validateJournalEntry(value, workspace: workspace)
            if let plan = value.assetRetention {
                guard plan.version == 1, plan.rows.count <= 4096,
                      plan.rows.allSatisfy({ $0 > 0 && $0 <= 1 << 20 }),
                      plan.reservedBytes <= Self.maximumBytes,
                      try ((plan.pendingPhase.isEmpty && plan.inputSHA256.isEmpty) ||
                        (AnyStructuralManagedAssetContract.roles(value.kind).contains(plan.pendingPhase) &&
                         plan.inputSHA256 == AnyContentDigest.sha256(AnyHostCanonical.bytes(
                            AnyStructuralManagedAssetContract.boundInput(value, workspace: workspace), maximumBytes: 16 << 20)))),
                      !Self.terminal(value) else { throw AnyStructuralEditorError.journalUnavailable }
            } else if !Self.terminal(value) { throw AnyStructuralEditorError.journalUnavailable }
        } else if value.assetRetention != nil { throw AnyStructuralEditorError.journalUnavailable }
        if AnyStructuralTableRelationContract.isJournalKind(value.kind) {
            try AnyStructuralTableRelationContract.validateJournalEntry(value, workspace: workspace)
            if let plan = value.tableRelationRetention {
                guard plan.version == 1, plan.rows.count <= 4096,
                      plan.rows.allSatisfy({ $0 > 0 && $0 <= 1 << 20 }),
                      plan.reservedBytes <= Self.maximumBytes,
                      try ((plan.pendingPhase.isEmpty && plan.inputSHA256.isEmpty) ||
                        (AnyStructuralTableRelationContract.roles(value.kind).contains(plan.pendingPhase) &&
                         plan.inputSHA256 == AnyContentDigest.sha256(AnyHostCanonical.bytes(
                            AnyStructuralTableRelationContract.boundInput(value, workspace: workspace), maximumBytes: 16 << 20)))),
                      !Self.terminal(value) else { throw AnyStructuralEditorError.journalUnavailable }
            } else if !Self.terminal(value) { throw AnyStructuralEditorError.journalUnavailable }
        } else if value.tableRelationRetention != nil { throw AnyStructuralEditorError.journalUnavailable }
        if value.kind == AnyStructuralRichContract.contract {
            try AnyStructuralRichContract.validateJournalEntry(value, workspace: workspace)
        }
        if value.kind == AnyStructuralCompleteWindowContract.contract {
            guard let requestFields = value.request.object,
                  Set(requestFields.keys) == Set(["Contract", "Request"]),
                  value.request["Contract"]?.string == AnyStructuralCompleteWindowContract.contract,
                  let request = value.request["Request"],
                  request["Contract"]?.string == AnyStructuralContract.keyboard,
                  request["ObjectID"]?.string.map({ AnyStructuralContract.exact($0, value.objectID) }) == true,
                  request["OperationID"]?.string == value.operationID,
                  value.inputs.keys.allSatisfy({ $0 == AnyStructuralCompleteWindowContract.proposalRole }),
                  value.observations.allSatisfy({ AnyStructuralCompleteWindowContract.observationRoles.contains($0.role) }),
                  !["verified-provisional", "conflict"].contains(value.state) ||
                    value.inputs[AnyStructuralCompleteWindowContract.proposalRole] != nil else {
                throw AnyStructuralEditorError.journalUnavailable
            }
            if let proposal = value.inputs[AnyStructuralCompleteWindowContract.proposalRole] {
                guard proposal["Contract"]?.string == AnyStructuralCompleteWindowContract.contract,
                      let echoed = proposal["Request"], try AnyStructuralContract.same(echoed, value.request),
                      proposal["CurrentStoreWriterCheckedAtCapture"]?.bool == true,
                      proposal["CurrentWriterLeaseGranted"]?.bool == false,
                      let outer = proposal["Input"],
                      outer["Contract"]?.string == AnyStructuralCompleteWindowContract.contract,
                      let input = outer["Input"], input["Contract"]?.string == AnyStructuralContract.service,
                      input["Binding"]?["ObjectID"]?.string.map({ AnyStructuralContract.exact($0, value.objectID) }) == true,
                      input["Binding"]?["OperationID"]?.string == value.operationID,
                      input["EpochCID"] == request["EpochCID"],
                      input["Group"]?["Epoch"] == input["EpochCID"] else {
                    throw AnyStructuralEditorError.journalUnavailable
                }
            }
        }
        if value.kind == AnyTorahQuoteContract.contract {
            guard value.request["Contract"]?.string == AnyTorahQuoteContract.contract,
                  value.request["ObjectID"]?.string?.utf8.elementsEqual(value.objectID.utf8) == true,
                  value.request["OperationID"]?.string == value.operationID,
                  value.inputs.keys.allSatisfy({ $0 == "torah-quote" }),
                  value.observations.allSatisfy({
                      ["torah-quote/prepare", "torah-quote/commit", "torah-quote/status"].contains($0.role)
                  }),
                  !["verified-provisional", "conflict"].contains(value.state) || value.inputs["torah-quote"] != nil else {
                throw AnyStructuralEditorError.journalUnavailable
            }
            if let input = value.inputs["torah-quote"] {
                guard input["Contract"]?.string == AnyTorahQuoteContract.contract,
                      input["Binding"]?["ObjectID"]?.string?.utf8.elementsEqual(value.objectID.utf8) == true,
                      input["Binding"]?["OperationID"]?.string == value.operationID,
                      input["Compound"]?["OperationID"]?.string == value.operationID else {
                    throw AnyStructuralEditorError.journalUnavailable
                }
            }
        }
        if value.kind == "managed-document-text-v1" {
            let allowed: Set<String>
            switch previous?.state {
            case nil: allowed = ["captured"]
            case "captured": allowed = ["captured", "pending", "conflict", "refused-before-prepare"]
            case "pending": allowed = ["pending", "verified-provisional", "conflict"]
            case "verified-provisional": allowed = ["verified-provisional"]
            case "conflict": allowed = ["conflict"]
            case "refused-before-prepare": allowed = ["refused-before-prepare"]
            default: allowed = []
            }
            guard allowed.contains(value.state),
                  value.inputs.keys.allSatisfy({ $0 == "managed-native-request" }),
                  !["pending", "verified-provisional"].contains(value.state) ||
                    value.inputs["managed-native-request"] != nil else {
                throw AnyManagedDocumentOutboxError.invalidTransition
            }
        }
        if let old = previous {
            if let before = old.assetRetention, !Self.terminal(value) {
                guard let after = value.assetRetention,
                      after.rows.count >= max(0, before.rows.count - 1),
                      zip(before.rows.dropFirst(), after.rows).allSatisfy({ $0.1 >= $0.0 }) else {
                    throw AnyStructuralEditorError.journalUnavailable
                }
            }
            if let before = old.tableRelationRetention, !Self.terminal(value) {
                guard let after = value.tableRelationRetention,
                      after.rows.count >= max(0, before.rows.count - 1),
                      zip(before.rows.dropFirst(), after.rows).allSatisfy({ $0.1 >= $0.0 }) else {
                    throw AnyStructuralEditorError.journalUnavailable
                }
            }
            if ["verified-provisional","conflict","refused-before-prepare"].contains(old.state) {
                guard value.state == old.state, value.inputs.count == old.inputs.count,
                      value.observations.count == old.observations.count else {
                    throw AnyStructuralEditorError.staleInput
                }
            }
            guard AnyStructuralContract.exact(old.objectID, value.objectID), old.kind == value.kind,
                  try AnyStructuralContract.same(old.request, value.request),
                  value.observations.count >= old.observations.count else {
                throw AnyStructuralEditorError.staleInput
            }
            for (role, input) in old.inputs {
                guard let current = value.inputs[role], try AnyStructuralContract.same(input, current) else {
                    throw AnyStructuralEditorError.staleInput
                }
            }
            for (before, after) in zip(old.observations, value.observations) {
                guard before.role == after.role, try AnyStructuralContract.same(before.body, after.body) else {
                    throw AnyStructuralEditorError.staleInput
                }
            }
        }
    }

    private func encodedRecord(_ entry: AnyStructuralJournalEntry, sequence: Int, chain: String) throws -> Data {
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(Record(version: 1, sequence: sequence, previousSHA256: chain, entry: entry))
    }

    /// Consumption replaces this entry's old credit with its remaining credit.
    /// Thus an operation spends its own reservation once, while every other
    /// entry sees that reservation as unavailable. The plan's serialized bytes
    /// and record slot are included in the SAME original journal row.
    private func preparedWrite(_ original: AnyStructuralJournalEntry) throws -> (AnyStructuralJournalEntry, Data) {
        var entry = original
        var ownRowBound: Int?
        if AnyStructuralManagedAssetContract.isJournalKind(entry.kind) {
            guard var plan = entry.assetRetention, !plan.rows.isEmpty else {
                throw AnyStructuralEditorError.journalFull
            }
            ownRowBound = plan.rows.removeFirst()
            entry.assetRetention = Self.terminal(entry) ? nil : plan
        } else if AnyStructuralTableRelationContract.isJournalKind(entry.kind) {
            guard var plan = entry.tableRelationRetention, !plan.rows.isEmpty else {
                throw AnyStructuralEditorError.journalFull
            }
            ownRowBound = plan.rows.removeFirst()
            entry.tableRelationRetention = Self.terminal(entry) ? nil : plan
        }
        try validate(entry, previous: entries[entry.operationID])
        guard sequence < 4096 else { throw AnyStructuralEditorError.journalFull }
        let bytes = try encodedRecord(entry, sequence: sequence + 1, chain: chain)
        var reservedBytes = entry.reservedBytes
        var reservedRecords = entry.reservedRecords
        for other in entries.values where other.operationID != entry.operationID {
            reservedBytes += other.reservedBytes
            reservedRecords += other.reservedRecords
        }
        guard bytes.count <= 1 << 20, ownRowBound.map({ bytes.count <= $0 }) ?? true,
              reservedBytes <= Self.maximumBytes - allocated,
              bytes.count <= Self.maximumBytes - allocated - reservedBytes,
              reservedRecords <= 4096 - sequence - 1 else { throw AnyStructuralEditorError.journalFull }
        return (entry, bytes)
    }

    private func append(_ original: AnyStructuralJournalEntry) throws {
        do {
            let (entry, bytes) = try preparedWrite(original)
            try files.append(name: String(format: "%06d.json", sequence+1), bytes: bytes)
            sequence += 1; chain = AnyContentDigest.sha256(bytes); allocated += bytes.count
            entries[entry.operationID] = entry
        } catch {
            poisoned = true
            throw error
        }
    }

    /// Logout/restart retains unresolved intentions. Account removal is an
    /// explicit owner operation and uses the same private-file custody policy.
    public static func removeAccountData(accountID: String) async throws {
        #if canImport(Darwin)
        try await Task.detached {
            let support = try FileManager.default.url(for: .applicationSupportDirectory,
                in: .userDomainMask, appropriateFor: nil, create: false)
            try AnyStructuralMetadataFiles.removeAccountData(accountID,
                parent: support.appendingPathComponent("Anytype", isDirectory: true))
        }.value
        #else
        throw AnyStructuralEditorError.journalUnavailable
        #endif
    }
}

private final class AnyStructuralMetadataFiles: Sendable {
    private let directory: URL
    private let directoryFD: Int32
    private let lockFD: Int32

    init(parent: URL, scope: String) throws {
        #if canImport(Darwin)
        try Self.requireDirectory(parent, checkMode: false)
        let root = parent.appendingPathComponent("AnyStructuralEditingV1", isDirectory: true)
        let directory = root.appendingPathComponent(scope, isDirectory: true)
        for url in [root, directory] {
            var attributes: [FileAttributeKey: Any] = [.posixPermissions: 0o700]
            #if os(iOS)
            attributes[.protectionKey] = FileProtectionType.completeUntilFirstUserAuthentication
            #endif
            do {
                try FileManager.default.createDirectory(at: url, withIntermediateDirectories: false,
                                                         attributes: attributes)
            } catch let error as NSError {
                // Reopening a receipt scope is expected. Only an existing path
                // is admitted here; the checks below still reject symlinks,
                // ordinary files, wrong ownership or permissive directories.
                guard error.domain == NSCocoaErrorDomain,
                      error.code == NSFileWriteFileExistsError else { throw error }
            }
            try Self.requireDirectory(url, checkMode: true)
            var mutable = url; var values = URLResourceValues(); values.isExcludedFromBackup = true
            try mutable.setResourceValues(values)
            try Self.requireProtection(url)
        }
        let dir = Darwin.open(directory.path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        guard dir >= 0 else { throw AnyStructuralJournalStorageError.journalUnavailable }
        let lock = Darwin.openat(dir, "owner.lock", O_RDWR | O_CREAT | O_NOFOLLOW | O_CLOEXEC, mode_t(0o600))
        guard lock >= 0 else { Darwin.close(dir); throw AnyStructuralJournalStorageError.journalUnavailable }
        do {
            try Self.requireFile(lock, maximumBytes: 1_048_576, allowEmpty: true)
            guard flock(lock, LOCK_EX | LOCK_NB) == 0 else { throw AnyStructuralJournalStorageError.journalUnavailable }
            try Self.protect(directory.appendingPathComponent("owner.lock"))
            for url in [directory, root, parent] {
                let fd = Darwin.open(url.path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
                guard fd >= 0 else { throw AnyStructuralJournalStorageError.journalUnavailable }
                let ok = fsync(fd) == 0; Darwin.close(fd)
                guard ok else { throw AnyStructuralJournalStorageError.journalUnavailable }
            }
            try Self.requireOwnership(directory: directory, directoryFD: dir, lockFD: lock)
        } catch { Darwin.close(lock); Darwin.close(dir); throw error }
        self.directory = directory; self.directoryFD = dir; self.lockFD = lock
        #else
        throw AnyStructuralJournalStorageError.journalUnavailable
        #endif
    }
    deinit {
        #if canImport(Darwin)
        Darwin.close(lockFD); Darwin.close(directoryFD)
        #endif
    }
    func releaseOwnership() {
        #if canImport(Darwin)
        _ = flock(lockFD, LOCK_UN)
        #endif
    }
    func requireOwnership() throws {
        #if canImport(Darwin)
        try Self.requireOwnership(directory: directory, directoryFD: directoryFD, lockFD: lockFD)
        #else
        throw AnyStructuralJournalStorageError.journalUnavailable
        #endif
    }
    func readAll(maximumFiles: Int) throws -> [(String, Data)] {
        #if canImport(Darwin)
        try requireOwnership()
        let urls = try FileManager.default.contentsOfDirectory(at: directory, includingPropertiesForKeys: nil)
        guard urls.count <= maximumFiles + 1 else { throw AnyStructuralJournalStorageError.journalFull }
        var total = 0
        let result = try urls.filter { $0.lastPathComponent != "owner.lock" }.map { url in
            let name = url.lastPathComponent
            guard !name.contains("/"), !name.contains("\\") else { throw AnyStructuralJournalStorageError.corruptJournal }
            let fd = Darwin.openat(directoryFD, name, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)
            guard fd >= 0 else { throw AnyStructuralJournalStorageError.corruptJournal }
            let handle = FileHandle(fileDescriptor: fd, closeOnDealloc: true)
            defer { try? handle.close() }
            try Self.requireFile(fd, maximumBytes: 1_048_576)
            try Self.requireProtection(url)
            guard let bytes = try handle.read(upToCount: 1_048_577), bytes.count <= 1_048_576, !bytes.isEmpty else {
                throw AnyStructuralJournalStorageError.corruptJournal
            }
            total += bytes.count
            guard total <= 32 << 20 else { throw AnyStructuralJournalStorageError.journalFull }
            return (name, bytes)
        }
        try requireOwnership()
        return result
        #else
        throw AnyStructuralJournalStorageError.journalUnavailable
        #endif
    }
    func append(name: String, bytes: Data) throws {
        #if canImport(Darwin)
        try requireOwnership()
        guard !name.isEmpty, !name.contains("/"), !name.contains("\\"), !bytes.isEmpty, bytes.count <= 1_048_576 else {
            throw AnyStructuralJournalStorageError.journalUnavailable
        }
        let fd = Darwin.openat(directoryFD, name,
            O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, mode_t(0o600))
        guard fd >= 0 else { throw AnyStructuralJournalStorageError.journalUnavailable }
        let handle = FileHandle(fileDescriptor: fd, closeOnDealloc: true)
        defer { try? handle.close() }
        try Self.requireFile(fd, maximumBytes: 1_048_576, allowEmpty: true)
        try Self.protect(directory.appendingPathComponent(name))
        try handle.write(contentsOf: bytes)
        try handle.synchronize()
        guard Darwin.fcntl(fd, F_FULLFSYNC) == 0, fsync(directoryFD) == 0,
              Darwin.fcntl(fd, F_FULLFSYNC) == 0 else { throw AnyStructuralJournalStorageError.journalUnavailable }
        try requireOwnership()
        #else
        throw AnyStructuralJournalStorageError.journalUnavailable
        #endif
    }

    #if canImport(Darwin)
    /// flock belongs to an inode, not its pathname. A moved directory or a
    /// replaced lock must invalidate even cached/idempotent acknowledgements.
    private static func requireOwnership(directory: URL, directoryFD: Int32, lockFD: Int32) throws {
        let root = directory.deletingLastPathComponent()
        try requireDirectory(root.deletingLastPathComponent(), checkMode: false)
        try requireDirectory(root, checkMode: true)
        try requireDirectory(directory, checkMode: true)
        var openedDirectory = stat(), namedDirectory = stat()
        guard fstat(directoryFD, &openedDirectory) == 0,
              lstat(directory.path, &namedDirectory) == 0,
              openedDirectory.st_dev == namedDirectory.st_dev,
              openedDirectory.st_ino == namedDirectory.st_ino else {
            throw AnyStructuralJournalStorageError.journalUnavailable
        }
        try requireFile(lockFD, maximumBytes: 1_048_576, allowEmpty: true)
        var openedLock = stat(), namedLock = stat()
        guard fstat(lockFD, &openedLock) == 0,
              fstatat(directoryFD, "owner.lock", &namedLock, AT_SYMLINK_NOFOLLOW) == 0,
              (namedLock.st_mode & S_IFMT) == S_IFREG,
              openedLock.st_dev == namedLock.st_dev,
              openedLock.st_ino == namedLock.st_ino else {
            throw AnyStructuralJournalStorageError.journalUnavailable
        }
        try requireProtection(directory)
        try requireProtection(directory.appendingPathComponent("owner.lock"))
    }

    static func removeAccountData(_ accountID: String, parent: URL, heartScope: HeartTableStorageScope? = nil) throws {
        let root = parent.appendingPathComponent("AnyStructuralEditingV1", isDirectory: true)
        guard FileManager.default.fileExists(atPath: root.path) else { return }
        try requireDirectory(parent, checkMode: false); try requireDirectory(root, checkMode: true)
        for directory in try FileManager.default.contentsOfDirectory(at: root, includingPropertiesForKeys: nil) {
            try requireDirectory(directory, checkMode: true)
            let scope = directory.lastPathComponent
            guard scope.utf8.count == 64 && scope.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }) else { throw AnyStructuralJournalStorageError.corruptJournal }
            let owner = try AnyStructuralMetadataFiles(parent: parent, scope: scope)
            let files = try owner.readAll(maximumFiles: 4097)
            guard let data = files.first(where: { $0.0 == "workspace.json" })?.1 else {
                throw AnyStructuralJournalStorageError.corruptJournal
            }
            // A known Heart scope is an explicit separate family. A legacy
            // ANY account removal never interprets or deletes it by an equal
            // account string. Unknown/malformed scopes still fail closed.
            if let heart = try? HeartTableStorageEnvelope.decodeExact(data) {
                guard AnyContentDigest.sha256(data) == scope else {
                    throw AnyStructuralJournalStorageError.corruptJournal
                }
                guard let heartScope, heart.scope == heartScope else { continue }
                try FileManager.default.removeItem(at: directory)
                continue
            }
            let scopeValue = try JSONDecoder().decode(AnyStructuralJournalScope.self, from: data)
            let workspace = scopeValue.workspace
            let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
            guard try encoder.encode(scopeValue) == data, AnyContentDigest.sha256(data) == scope else {
                throw AnyStructuralJournalStorageError.corruptJournal
            }
            guard heartScope == nil, workspace.accountID.utf8.elementsEqual(accountID.utf8) else { continue }
            try FileManager.default.removeItem(at: directory)
        }
    }
    private static func requireDirectory(_ url: URL, checkMode: Bool) throws {
        let values = try url.resourceValues(forKeys: [.isSymbolicLinkKey, .isDirectoryKey])
        guard values.isSymbolicLink != true, values.isDirectory == true else {
            throw AnyStructuralJournalStorageError.journalUnavailable
        }
        var info = stat()
        guard lstat(url.path, &info) == 0, info.st_uid == geteuid(),
              (info.st_mode & S_IFMT) == S_IFDIR,
              !checkMode || info.st_mode & 0o777 == 0o700 else {
            throw AnyStructuralJournalStorageError.journalUnavailable
        }
    }
    private static func requireFile(_ fd: Int32, maximumBytes: Int, allowEmpty: Bool = false) throws {
        var info = stat()
        guard fstat(fd, &info) == 0, info.st_uid == geteuid(), info.st_nlink == 1,
              (info.st_mode & S_IFMT) == S_IFREG, info.st_mode & 0o777 == 0o600,
              (allowEmpty || info.st_size > 0), info.st_size <= maximumBytes else {
            throw AnyStructuralJournalStorageError.corruptJournal
        }
    }
    private static func protect(_ url: URL) throws {
        #if os(iOS)
        try FileManager.default.setAttributes(
            [.protectionKey: FileProtectionType.completeUntilFirstUserAuthentication], ofItemAtPath: url.path)
        #endif
        try requireProtection(url)
    }
    private static func requireProtection(_ url: URL) throws {
        #if os(iOS)
        let attributes = try FileManager.default.attributesOfItem(atPath: url.path)
        #if targetEnvironment(simulator)
        // Same established Simulator exception as the old host. This does not
        // assert physical-device data protection; that gate remains separate.
        if attributes[.protectionKey] == nil { return }
        #endif
        let raw = (attributes[.protectionKey] as? FileProtectionType)?.rawValue
            ?? attributes[.protectionKey] as? String
        guard raw == FileProtectionType.completeUntilFirstUserAuthentication.rawValue else {
            throw AnyStructuralJournalStorageError.journalUnavailable
        }
        #endif
    }
    #endif
}
