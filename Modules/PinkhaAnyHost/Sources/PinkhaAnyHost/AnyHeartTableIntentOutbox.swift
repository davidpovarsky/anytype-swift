import Foundation
import PinkhaAnyEngine

public enum HeartTableOutboxError: Error, Equatable, Sendable {
    case wrongScope, unavailable, full, collision, invalidTransition
    case unresolvedOperation, missingRetainedInput, incompleteResponse
}

/// A storage namespace only. Heart account IDs never enter AnyTorahWorkspace.
public struct HeartTableStorageScope: Sendable, Equatable, Codable {
    public let networkID: String
    public let accountID: String
    public let spaceID: String

    public init(networkID: String, accountID: String, spaceID: String) throws {
        for value in [networkID, accountID, spaceID] { try HeartTableWire.identifier(value) }
        self.networkID = networkID; self.accountID = accountID; self.spaceID = spaceID
    }
    public static func == (a: Self, b: Self) -> Bool {
        HeartTableWire.exact(a.networkID, b.networkID) && HeartTableWire.exact(a.accountID, b.accountID) &&
        HeartTableWire.exact(a.spaceID, b.spaceID)
    }
    func contains(_ scope: HeartTableScope) -> Bool {
        HeartTableWire.exact(networkID, scope.networkID) && HeartTableWire.exact(accountID, scope.accountID) &&
        HeartTableWire.exact(spaceID, scope.spaceID)
    }
    private enum CodingKeys: String, CodingKey { case networkID, accountID, spaceID }
    public init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        try self.init(networkID: c.decode(String.self, forKey: .networkID),
                      accountID: c.decode(String.self, forKey: .accountID),
                      spaceID: c.decode(String.self, forKey: .spaceID))
    }
}

struct HeartTableStorageEnvelope: Codable {
    let version: Int
    let engine: String
    let scope: HeartTableStorageScope

    init(scope: HeartTableStorageScope) { version = 2; engine = "original-heart"; self.scope = scope }
    func bytes() throws -> Data {
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
        let data = try encoder.encode(self)
        guard data.count <= 16 << 10 else { throw HeartTableOutboxError.wrongScope }
        return data
    }
    static func decodeExact(_ data: Data) throws -> Self {
        let value = try JSONDecoder().decode(Self.self, from: data)
        guard value.version == 2, value.engine == "original-heart", try value.bytes() == data else {
            throw HeartTableOutboxError.wrongScope
        }
        return value
    }
}

public enum HeartTableNoResponseReason: String, Codable, Sendable {
    case notDispatched = "not-dispatched"
    case nativeReturnedWithoutPacket = "native-returned-without-packet"
}

public enum HeartTableOriginWithheldReason: String, Codable, Sendable {
    case noEligibleEvent, invalidEnvelope, invalidEvent, retired, missingCommittedBinding, missingEventHandler
}

/// One-use, process-local retention bookkeeping. This is never native authority.
public final class HeartTableRetentionTicket: Sendable {
    public let operationID: HeartTableOperationID
    public let action: HeartTableAction
    fileprivate let outboxID: UUID
    fileprivate let attemptID: String
    fileprivate init(operationID: HeartTableOperationID, action: HeartTableAction, outboxID: UUID, attemptID: String) {
        self.operationID = operationID; self.action = action; self.outboxID = outboxID; self.attemptID = attemptID
    }
}

/// Separate process-local bookkeeping for the retrieval-only native entry.
/// It cannot be supplied to Apply or original event publication methods.
public final class HeartTableCaptureRecoveryTicket: Sendable {
    public let operationID: HeartTableOperationID
    fileprivate let outboxID: UUID
    fileprivate let attemptID: String
    fileprivate init(operationID: HeartTableOperationID, outboxID: UUID, attemptID: String) {
        self.operationID = operationID; self.outboxID = outboxID; self.attemptID = attemptID
    }
}

public struct HeartTableRetainedState: Sendable {
    public let operationID: HeartTableOperationID
    public let scope: HeartTableScope
    public let lastAction: HeartTableAction?
    public let state: String
    public let nativeRequestAvailable: Bool
    public let completeResponseSHA256: String?
    public let originOfferState: String
    public let nativeOutcomeMustBeRead: Bool
    public let captureRecoveryState: HeartTableCaptureRecoveryState?
    public let recoveredDiscardOnlyInputAvailable: Bool
}

/// Heart v2 metadata/chunks use the SAME protected file implementation, owner
/// lock, physical chain, sequence and capacity core as the legacy journal.
/// Only one typed family is opened for a scope. There is no second store,
/// native replay, clock expiry, synthetic receipt or rollback implementation.
public final class AnyHeartTableIntentOutbox: @unchecked Sendable {
    public let scope: HeartTableStorageScope
    private let core: ProtectedIntentJournalCore
    private let processID = UUID()
    private var entries: [String: Entry] = [:]
    private var liveTickets = Set<String>()
    private static let chunkBytes = 512 << 10
    private static let chunkMetadata = 8 << 10
    private static let controlBytes = 64 << 10
    private static let controlsPerDispatch = 6

    private init(scope: HeartTableStorageScope, core: ProtectedIntentJournalCore) {
        self.scope = scope; self.core = core
    }

    public static func open(scope: HeartTableStorageScope) async throws -> AnyHeartTableIntentOutbox {
        #if canImport(Darwin)
        return try await Task.detached {
            let support = try FileManager.default.url(for: .applicationSupportDirectory,
                in: .userDomainMask, appropriateFor: nil, create: true)
            let host = support.appendingPathComponent("Anytype", isDirectory: true)
            try FileManager.default.createDirectory(at: host, withIntermediateDirectories: true)
            return try load(scope: scope, parent: host)
        }.value
        #else
        throw HeartTableOutboxError.unavailable
        #endif
    }

    #if DEBUG
    static func openForTesting(scope: HeartTableStorageScope, parent: URL) throws -> AnyHeartTableIntentOutbox {
        try load(scope: scope, parent: parent)
    }
    #endif

    private static func load(scope: HeartTableStorageScope, parent: URL) throws -> AnyHeartTableIntentOutbox {
        let scopeBytes = try HeartTableStorageEnvelope(scope: scope).bytes()
        let core = try ProtectedIntentJournalCore.openHeart(scopeBytes: scopeBytes, parent: parent)
        let result = AnyHeartTableIntentOutbox(scope: scope, core: core)
        return try core.withLock {
            let stored = try core.readHeartRows()
            var hasScope = false
            for (name, bytes) in stored.sorted(by: { $0.0 < $1.0 }) {
                if name == "workspace.json" {
                    guard bytes == scopeBytes else { throw HeartTableOutboxError.wrongScope }
                    hasScope = true; continue
                }
                let record = try JSONDecoder().decode(Record.self, from: bytes)
                guard record.version == 2, record.sequence == core.sequence + 1,
                      record.previousSHA256 == core.chain, core.sequence < ProtectedIntentJournalCore.maximumRows,
                      name == String(format: "%06d.json", record.sequence), try encode(record) == bytes else {
                    throw HeartTableOutboxError.unavailable
                }
                guard bytes.count <= result.rowBound(record.body) else { throw HeartTableOutboxError.full }
                var next = result.entries
                try result.transition(record.body, entries: &next)
                try result.requireCapacity(next, extraBytes: bytes.count, extraRows: 1)
                result.entries = next
                core.sequence += 1; core.chain = AnyContentDigest.sha256(bytes); core.allocated += bytes.count
            }
            guard hasScope || stored.isEmpty else { throw HeartTableOutboxError.unavailable }
            if !hasScope { try core.createHeartScope(scopeBytes) }
            return result
        }
    }

    /// Exact selected request DATA is durable before capture is dispatched.
    public func capture(_ input: HeartTableCaptureInput) throws {
        try core.withLock {
            try core.requireAvailable()
            guard scope.contains(input.scope) else { throw HeartTableOutboxError.wrongScope }
            if let old = entries[input.operationID.rawValue] {
                guard old.capture.originalBytes == input.originalBytes else { throw HeartTableOutboxError.collision }
                return
            }
            guard !entries.values.contains(where: {
                HeartTableWire.exact($0.capture.scope.objectID, input.scope.objectID) && !terminal($0)
            }) else { throw HeartTableOutboxError.unresolvedOperation }
            try append(Body(kind: .capture, operationID: input.operationID.rawValue, captureInput: input.originalBytes))
        }
    }

    /// New captures can retain one uncertain capture, one explicitly requested
    /// lookup and one explicitly requested discard. The whole continuation is
    /// forecast under the SAME core lock before the first physical row. A disk
    /// failure still poisons/preserves the original store and never dispatches.
    public func reserveRecoverableCapture(_ input: HeartTableCaptureInput) throws -> HeartTableRetentionTicket {
        try core.withLock {
            try core.requireAvailable()
            guard scope.contains(input.scope) else { throw HeartTableOutboxError.wrongScope }
            guard entries[input.operationID.rawValue] == nil, liveTickets.count < 64 else {
                throw HeartTableOutboxError.invalidTransition
            }
            let id = UUID().uuidString.lowercased()
            let rows = [Body(kind: .capture, operationID: input.operationID.rawValue, captureInput: input.originalBytes),
                Body(kind: .recoverableCapture, operationID: input.operationID.rawValue, attemptID: id,
                    action: .capture, inputSHA256: AnyContentDigest.sha256(input.originalBytes), inputReference: "capture-input",
                    maximumReply: HeartTableWriterLimits.captureOrStatusReply,
                    encoderSHA256: HeartTableWriterLimits.originalEncoderSHA256,
                    continuationProfile: HeartTableCaptureRecoveryLimits.profile)]
            try forecastAndAppend(rows)
            liveTickets.insert(id)
            return HeartTableRetentionTicket(operationID: input.operationID, action: .capture, outboxID: processID, attemptID: id)
        }
    }

    /// Exact original local selection DATA for explicit caller-driven recovery.
    /// This neither returns native capture authority nor changes any attempt.
    public func captureInput(_ operationID: HeartTableOperationID) throws -> HeartTableCaptureInput {
        try core.withLock {
            try core.requireAvailable()
            guard let entry = entries[operationID.rawValue] else { throw HeartTableOutboxError.missingRetainedInput }
            return entry.capture
        }
    }

    public func retainedInput(_ operationID: HeartTableOperationID) throws -> HeartTableRetainedInput {
        try core.withLock {
            try core.requireAvailable()
            guard let entry = entries[operationID.rawValue] else { throw HeartTableOutboxError.missingRetainedInput }
            return try retained(entry).input
        }
    }

    /// Explicit read/discard DATA includes an eligible retrieval response. This
    /// deliberately does not widen retainedInput(), which remains capture-only.
    public func inputForStatusOrDiscard(_ operationID: HeartTableOperationID) throws -> HeartTableDiscardOnlyInput {
        try core.withLock {
            try core.requireAvailable()
            guard let entry = entries[operationID.rawValue] else { throw HeartTableOutboxError.missingRetainedInput }
            return try readableRetained(entry).input
        }
    }

    public func unresolved() throws -> [HeartTableRetainedState] {
        try core.withLock {
            try core.requireAvailable()
            return entries.values.filter { !terminal($0) }.sorted { $0.capture.operationID.rawValue < $1.capture.operationID.rawValue }.map { entry in
                let last = entry.attempts.last
                let offered = entry.attempts.last(where: { $0.originOfferStarted })
                let offerState: String
                if let offered {
                    offerState = offered.handlerReturned == true ? "handler-returned" :
                        offered.handlerReturned == false ? "handler-not-returned" : "indeterminate-after-start"
                } else { offerState = last?.state == .originWithheld ? "withheld" : "not-offered" }
                return HeartTableRetainedState(operationID: entry.capture.operationID, scope: entry.capture.scope,
                    lastAction: last?.action, state: last?.state.rawValue ?? "captured-locally",
                    nativeRequestAvailable: (try? readableRetained(entry)) != nil,
                    completeResponseSHA256: last?.responseComplete == true ? last?.responseSHA256 : nil,
                    originOfferState: offerState,
                    nativeOutcomeMustBeRead: entry.attempts.contains(where: { $0.action == .apply }) ||
                        last?.isRecovery == true || last?.state == .begun || last?.state == .partial ||
                        last?.state == .interrupted || last?.state == .noResponse,
                    captureRecoveryState: (try? latestRecovery(entry))?.state,
                    recoveredDiscardOnlyInputAvailable: (try? latestRecovery(entry))?.inputForDiscardOrStatus != nil)
            }
        }
    }

    /// Forecasts the complete exact-source reply plus six bounded metadata rows
    /// before Apply. Predictable capacity refusal happens before a physical row.
    /// Capture input/retained native request are never replaced by a new ID.
    public func reserveDispatch(operationID: HeartTableOperationID, action: HeartTableAction,
                                exactInput: Data) throws -> HeartTableRetentionTicket {
        try reserve(operationID: operationID, action: action, exactInput: exactInput, captureRetry: false)
    }

    /// Explicit retry of the SAME original capture only when every earlier
    /// capture attempt durably proves that native dispatch never began. The
    /// prior audit rows and spent physical capacity remain unchanged. Unknown,
    /// begun, partial or returned captures never enter this path.
    public func reserveNotDispatchedCaptureRetry(operationID: HeartTableOperationID,
                                                exactInput: Data) throws -> HeartTableRetentionTicket {
        try reserve(operationID: operationID, action: .capture, exactInput: exactInput, captureRetry: true)
    }

    private func reserve(operationID: HeartTableOperationID, action: HeartTableAction,
                         exactInput: Data, captureRetry: Bool) throws -> HeartTableRetentionTicket {
        try core.withLock {
            try core.requireAvailable()
            guard let entry = entries[operationID.rawValue], liveTickets.count < 64,
                  entry.attempts.count < 64 else { throw HeartTableOutboxError.invalidTransition }
            guard !entry.attempts.contains(where: { liveTickets.contains($0.id) }) else {
                throw HeartTableOutboxError.unresolvedOperation
            }
            let inputReference: String
            if action == .capture {
                guard exactInput == entry.capture.originalBytes,
                      captureRetry ? Self.canRetryNotDispatchedCapture(entry) : entry.attempts.isEmpty else {
                    throw HeartTableOutboxError.invalidTransition
                }
                inputReference = "capture-input"
            } else {
                if action == .apply {
                    let original = try retained(entry)
                    guard exactInput == original.input.requestBytes else { throw HeartTableOutboxError.collision }
                    inputReference = original.attemptID
                    guard !entry.attempts.contains(where: { $0.action == .apply }), !terminal(entry) else {
                        throw HeartTableOutboxError.invalidTransition
                    }
                } else {
                    let original = try readableRetained(entry)
                    guard exactInput == original.input.requestBytes else { throw HeartTableOutboxError.collision }
                    inputReference = original.attemptID
                }
            }
            let id = UUID().uuidString.lowercased()
            let boundedDiscard = action == .discardCapture && entry.usesRecoveryProfile
            let reservation = Body(kind: captureRetry ? .captureRetry : boundedDiscard ? .boundedDiscard : .reserve,
                operationID: operationID.rawValue, attemptID: id,
                action: action, inputSHA256: AnyContentDigest.sha256(exactInput), inputReference: inputReference,
                maximumReply: boundedDiscard ? HeartTableCaptureRecoveryLimits.fixedDiscardReply : HeartTableWriterLimits.maximumReply(for: action),
                encoderSHA256: HeartTableWriterLimits.originalEncoderSHA256,
                continuationProfile: boundedDiscard ? HeartTableCaptureRecoveryLimits.profile : nil)
            var rows: [Body] = []
            // A restored unfinished attempt has no live ticket in this process.
            // Only explicit status/discard may release its unused promise. Both
            // exact input and the complete new capacity plan are checked BEFORE
            // any recovery row; original pending/chunk bytes always remain.
            if let last = entry.attempts.last, !last.isSettled {
                guard action == .status || action == .discardCapture else { throw HeartTableOutboxError.unresolvedOperation }
                rows.append(Body(kind: .interrupted, operationID: operationID.rawValue, attemptID: last.id))
            }
            rows.append(reservation)
            try forecastAndAppend(rows)
            liveTickets.insert(id)
            return HeartTableRetentionTicket(operationID: operationID, action: action, outboxID: processID, attemptID: id)
        }
    }

    /// This is a read-only native lookup of the original pending capture. It is
    /// never a capture retry. Legacy partial rows must fit lookup PLUS discard
    /// before any interruption/reservation is written; their spent bytes stay.
    public func reserveCaptureRecovery(operationID: HeartTableOperationID,
                                       exactCaptureInput: Data) throws -> HeartTableCaptureRecoveryTicket {
        try core.withLock {
            try core.requireAvailable()
            guard let entry = entries[operationID.rawValue], liveTickets.count < 64,
                  entry.attempts.count < 64, exactCaptureInput == entry.capture.originalBytes,
                  !entry.attempts.contains(where: { liveTickets.contains($0.id) }) else {
                throw HeartTableOutboxError.invalidTransition
            }
            try requireRecoveryCandidate(entry)
            let id = UUID().uuidString.lowercased()
            var rows: [Body] = []
            if let last = entry.attempts.last, !last.isSettled {
                rows.append(Body(kind: .interrupted, operationID: operationID.rawValue, attemptID: last.id))
            }
            rows.append(Body(kind: .recoveryReserve, operationID: operationID.rawValue, attemptID: id,
                inputSHA256: AnyContentDigest.sha256(exactCaptureInput), inputReference: "capture-input",
                maximumReply: HeartTableCaptureRecoveryLimits.maximumReply,
                encoderSHA256: HeartTableCaptureRecoveryLimits.recoveryEncoderSHA256,
                continuationProfile: HeartTableCaptureRecoveryLimits.profile))
            try forecastAndAppend(rows)
            liveTickets.insert(id)
            return HeartTableCaptureRecoveryTicket(operationID: operationID, outboxID: processID, attemptID: id)
        }
    }

    private func forecastAndAppend(_ rows: [Body]) throws {
        var forecastEntries = entries, forecastChain = core.chain, forecastBytes = 0
        for (offset, body) in rows.enumerated() {
            try transition(body, entries: &forecastEntries)
            let bytes = try Self.encode(Record(version: 2, sequence: core.sequence + offset + 1,
                previousSHA256: forecastChain, body: body))
            guard bytes.count <= Self.controlBytes else { throw HeartTableOutboxError.full }
            forecastBytes += bytes.count
            try requireCapacity(forecastEntries, extraBytes: forecastBytes, extraRows: offset + 1)
            forecastChain = AnyContentDigest.sha256(bytes)
        }
        for body in rows { try append(body) }
    }

    /// Must run synchronously inside the ORIGINAL queued permit.begin interval.
    public func beginDispatch(_ ticket: HeartTableRetentionTicket) throws {
        try core.withLock {
            try requireLive(ticket)
            try append(Body(kind: .begin, operationID: ticket.operationID.rawValue, attemptID: ticket.attemptID))
        }
    }

    public func beginCaptureRecovery(_ ticket: HeartTableCaptureRecoveryTicket) throws {
        try core.withLock {
            try requireLive(ticket)
            try append(Body(kind: .begin, operationID: ticket.operationID.rawValue, attemptID: ticket.attemptID))
        }
    }

    /// Stores raw transport bytes before interpreting a result or delivering an
    /// event. All chunks and their commit are fsynced on the original backend.
    public func retainResponse(_ ticket: HeartTableRetentionTicket, originalBytes: Data) throws {
        try core.withLock {
            try requireLive(ticket)
            try retainResponse(operationID: ticket.operationID, attemptID: ticket.attemptID, originalBytes: originalBytes)
        }
    }

    public func retainResponse(_ ticket: HeartTableCaptureRecoveryTicket, originalBytes: Data) throws {
        try core.withLock {
            try requireLive(ticket)
            try retainResponse(operationID: ticket.operationID, attemptID: ticket.attemptID, originalBytes: originalBytes)
        }
    }

    private func retainResponse(operationID: HeartTableOperationID, attemptID: String, originalBytes: Data) throws {
        guard let attempt = entries[operationID.rawValue]?.attempts.first(where: { $0.id == attemptID }), attempt.state == .begun,
              !originalBytes.isEmpty, originalBytes.count <= attempt.maximumReply else {
            throw HeartTableOutboxError.invalidTransition
        }
        let hash = AnyContentDigest.sha256(originalBytes)
        try append(Body(kind: .responseOpen, operationID: operationID.rawValue, attemptID: attemptID,
            responseSHA256: hash, responseBytes: originalBytes.count))
        var offset = 0, index = 0
        while offset < originalBytes.count {
            let end = min(originalBytes.count, offset + Self.chunkBytes)
            try append(Body(kind: .responseChunk, operationID: operationID.rawValue, attemptID: attemptID,
                chunkIndex: index, chunk: originalBytes.subdata(in: offset..<end)))
            offset = end; index += 1
        }
        try append(Body(kind: .responseCommit, operationID: operationID.rawValue, attemptID: attemptID,
            responseSHA256: hash))
        // Keep the live ticket until its event offer/withholding is durable.
    }

    public func retainNoResponse(_ ticket: HeartTableRetentionTicket, reason: HeartTableNoResponseReason) throws {
        try core.withLock {
            try requireLive(ticket)
            try append(Body(kind: .noResponse, operationID: ticket.operationID.rawValue, attemptID: ticket.attemptID,
                noResponseReason: reason))
            liveTickets.remove(ticket.attemptID)
        }
    }

    public func retainNoResponse(_ ticket: HeartTableCaptureRecoveryTicket, reason: HeartTableNoResponseReason) throws {
        try core.withLock {
            try requireLive(ticket)
            try append(Body(kind: .noResponse, operationID: ticket.operationID.rawValue, attemptID: ticket.attemptID,
                noResponseReason: reason))
            liveTickets.remove(ticket.attemptID)
        }
    }

    public func captureRecoveryObservation(_ ticket: HeartTableCaptureRecoveryTicket) throws -> HeartTableCaptureRecoveryObservation {
        try core.withLock {
            try core.requireAvailable()
            guard ticket.outboxID == processID, let entry = entries[ticket.operationID.rawValue],
                  let attempt = entry.attempts.first(where: { $0.id == ticket.attemptID && $0.isRecovery }) else {
                throw HeartTableOutboxError.invalidTransition
            }
            return try recoveryObservation(attempt, entry: entry)
        }
    }

    /// Settles bookkeeping after raw retention, including a refused carrier.
    /// It has no origin event or ACK and never marks the operation terminal.
    public func finishCaptureRecovery(_ ticket: HeartTableCaptureRecoveryTicket) throws {
        try core.withLock {
            try requireLive(ticket)
            try append(Body(kind: .recoveryFinish, operationID: ticket.operationID.rawValue, attemptID: ticket.attemptID))
            liveTickets.remove(ticket.attemptID)
        }
    }

    /// A durable one-use offer marker, not a delivery ACK. A process crash after
    /// this row leaves the offer indeterminate; restoration never calls it again.
    public func beginOriginOffer(_ ticket: HeartTableRetentionTicket, responseSHA256: String) throws {
        try core.withLock {
            try requireLive(ticket)
            try append(Body(kind: .originStart, operationID: ticket.operationID.rawValue, attemptID: ticket.attemptID,
                responseSHA256: responseSHA256))
        }
    }

    public func finishOriginOffer(_ ticket: HeartTableRetentionTicket, handlerReturned: Bool) throws {
        try core.withLock {
            try requireLive(ticket)
            try append(Body(kind: .originFinish, operationID: ticket.operationID.rawValue, attemptID: ticket.attemptID,
                handlerReturned: handlerReturned))
            liveTickets.remove(ticket.attemptID)
        }
    }

    public func withholdOriginOffer(_ ticket: HeartTableRetentionTicket, reason: HeartTableOriginWithheldReason) throws {
        try core.withLock {
            try requireLive(ticket)
            try append(Body(kind: .originWithhold, operationID: ticket.operationID.rawValue, attemptID: ticket.attemptID,
                withheldReason: reason))
            liveTickets.remove(ticket.attemptID)
        }
    }

    public func observation(_ ticket: HeartTableRetentionTicket) throws -> HeartTableTransportObservation {
        try core.withLock {
            try core.requireAvailable()
            guard ticket.outboxID == processID, let entry = entries[ticket.operationID.rawValue],
                  let original = entry.attempts.first(where: { $0.id == ticket.attemptID && $0.action == ticket.action }) else {
                throw HeartTableOutboxError.invalidTransition
            }
            return try observation(original, entry: entry)
        }
    }

    /// Explicit engine/scope removal only; legacy ANY account removal skips the
    /// known Heart namespace. No logout, expiry or recovery path calls this.
    public static func removeAccountData(in scope: HeartTableStorageScope) async throws {
        #if canImport(Darwin)
        try await Task.detached {
            let support = try FileManager.default.url(for: .applicationSupportDirectory,
                in: .userDomainMask, appropriateFor: nil, create: false)
            try ProtectedIntentJournalCore.removeHeartScope(scope, parent: support.appendingPathComponent("Anytype", isDirectory: true))
        }.value
        #else
        throw HeartTableOutboxError.unavailable
        #endif
    }

    private func requireLive(_ ticket: HeartTableRetentionTicket) throws {
        try core.requireAvailable()
        guard ticket.outboxID == processID, liveTickets.contains(ticket.attemptID),
              let value = attempt(ticket), value.action == ticket.action else { throw HeartTableOutboxError.invalidTransition }
    }
    private func attempt(_ ticket: HeartTableRetentionTicket) -> Attempt? {
        entries[ticket.operationID.rawValue]?.attempts.first(where: { $0.id == ticket.attemptID })
    }
    private func requireLive(_ ticket: HeartTableCaptureRecoveryTicket) throws {
        try core.requireAvailable()
        guard ticket.outboxID == processID, liveTickets.contains(ticket.attemptID),
              entries[ticket.operationID.rawValue]?.attempts.contains(where: { $0.id == ticket.attemptID && $0.isRecovery }) == true else {
            throw HeartTableOutboxError.invalidTransition
        }
    }
    private func retained(_ entry: Entry) throws -> (input: HeartTableRetainedInput, attemptID: String) {
        for attempt in entry.attempts where attempt.action == .capture && attempt.responseComplete {
            let response = try observation(attempt, entry: entry)
            if case .decoded(let result) = response.result, let input = result.retainedInput {
                guard input.scope == entry.capture.scope, input.operationID == entry.capture.operationID,
                      HeartTableWire.exact(input.rowID, entry.capture.rowID), input.isHeader == entry.capture.isHeader else {
                    throw HeartTableOutboxError.collision
                }
                return (input, attempt.id)
            }
        }
        throw HeartTableOutboxError.missingRetainedInput
    }
    private func readableRetained(_ entry: Entry) throws -> (input: HeartTableDiscardOnlyInput, attemptID: String) {
        if let original = try? retained(entry) {
            return (HeartTableDiscardOnlyInput(original.input), original.attemptID)
        }
        for attempt in entry.attempts where attempt.isRecovery && attempt.responseComplete {
            if let recovered = try? recoveryObservation(attempt, entry: entry), let input = recovered.inputForDiscardOrStatus {
                return (input, attempt.id)
            }
        }
        throw HeartTableOutboxError.missingRetainedInput
    }
    private func recoveryObservation(_ attempt: Attempt, entry: Entry) throws -> HeartTableCaptureRecoveryObservation {
        guard attempt.isRecovery, attempt.responseComplete else { throw HeartTableOutboxError.incompleteResponse }
        return try HeartTableCaptureRecoveryObservation(originalBytes: attempt.response(), captureInput: entry.capture)
    }
    private func latestRecovery(_ entry: Entry) throws -> HeartTableCaptureRecoveryObservation {
        guard let last = entry.attempts.last(where: { $0.isRecovery && $0.responseComplete }) else {
            throw HeartTableOutboxError.incompleteResponse
        }
        return try recoveryObservation(last, entry: entry)
    }
    private func requireRecoveryCandidate(_ entry: Entry) throws {
        // At least one actual begun/unknown capture is required. The separately
        // proven not-dispatched route retains its existing explicit retry API.
        guard entry.attempts.contains(where: {
            $0.action == .capture && $0.beganNativeInterval
        }), !entry.attempts.contains(where: { $0.action == .apply }), !terminal(entry),
            (try? readableRetained(entry)) == nil else { throw HeartTableOutboxError.invalidTransition }
    }
    private func observation(_ attempt: Attempt, entry: Entry) throws -> HeartTableTransportObservation {
        guard let action = attempt.action, attempt.responseComplete else { throw HeartTableOutboxError.incompleteResponse }
        let input: Data
        if action == .capture { input = entry.capture.originalBytes }
        else if action == .apply { input = try retained(entry).input.requestBytes }
        else { input = try readableRetained(entry).input.requestBytes }
        let response = try HeartTableTransportObservation(originalBytes: attempt.response(), action: action,
            operationID: entry.capture.operationID, exactInput: input, expectedScope: entry.capture.scope)
        if action == .discardCapture, attempt.maximumReply == HeartTableCaptureRecoveryLimits.fixedDiscardReply {
            // This smaller promise is tied to the exact native discard branch,
            // not merely to the generic WriterResult decoder's wider variants.
            switch response.result {
            case .decoded(let result):
                guard result.state == "capture-discarded", !result.verifiedACK,
                      response.errors.isEmpty else { throw HeartTableDataError.invalidResult }
            case .none:
                guard !response.errors.isEmpty else { throw HeartTableDataError.invalidResult }
            case .refused: break // Raw result remains visibly uncertain and nonterminal.
            }
        }
        return response
    }
    private func terminal(_ entry: Entry) -> Bool {
        guard let last = entry.attempts.last, last.isSettled,
              let response = try? observation(last, entry: entry), case .decoded(let result) = response.result else { return false }
        return result.state == "capture-discarded" || result.verifiedACK
    }

    private static func canRetryNotDispatchedCapture(_ entry: Entry) -> Bool {
        !entry.attempts.isEmpty && entry.attempts.allSatisfy {
            $0.action == .capture && $0.state == .noResponse && $0.noResponseReason == .notDispatched
        }
    }

    private static func encode<Value: Encodable>(_ value: Value) throws -> Data {
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
        return try encoder.encode(value)
    }
    private static func chunkCredits(maximum: Int) -> [Int] {
        stride(from: 0, to: maximum, by: chunkBytes).map { offset in
            ((min(chunkBytes, maximum - offset) + 2) / 3) * 4 + chunkMetadata
        }
    }
    private func requireCapacity(_ next: [String: Entry], extraBytes: Int, extraRows: Int) throws {
        let attempts = next.values.flatMap(\.attempts).reduce((bytes: 0, rows: 0)) { total, attempt in
            (total.bytes + attempt.remainingControls * Self.controlBytes + attempt.chunkCredits.reduce(0, +),
             total.rows + attempt.remainingControls + attempt.chunkCredits.count)
        }
        let future = next.values.reduce((bytes: 0, rows: 0)) { total, entry in
            let lookup = entry.recoveryCredit ? Self.futureCredit(maximum: HeartTableCaptureRecoveryLimits.maximumReply) : (bytes: 0, rows: 0)
            let discard = entry.discardCredit ? Self.futureCredit(maximum: HeartTableCaptureRecoveryLimits.fixedDiscardReply) : (bytes: 0, rows: 0)
            return (total.bytes + lookup.bytes + discard.bytes, total.rows + lookup.rows + discard.rows)
        }
        let credit = (bytes: attempts.bytes + future.bytes, rows: attempts.rows + future.rows)
        guard core.allocated <= ProtectedIntentJournalCore.maximumBytes,
              extraBytes <= ProtectedIntentJournalCore.maximumBytes - core.allocated,
              credit.bytes <= ProtectedIntentJournalCore.maximumBytes - core.allocated - extraBytes,
              extraRows <= ProtectedIntentJournalCore.maximumRows - core.sequence,
              credit.rows <= ProtectedIntentJournalCore.maximumRows - core.sequence - extraRows else {
            throw HeartTableOutboxError.full
        }
    }
    private static func futureCredit(maximum: Int) -> (bytes: Int, rows: Int) {
        let chunks = chunkCredits(maximum: maximum)
        // Includes the future reservation row, separate from its six controls.
        return (controlBytes + controlsPerDispatch * controlBytes + chunks.reduce(0, +),
                1 + controlsPerDispatch + chunks.count)
    }
    private func rowBound(_ body: Body) -> Int {
        if body.kind == .responseChunk, let id = body.attemptID,
           let before = entries[body.operationID]?.attempts.first(where: { $0.id == id }),
           let credit = before.chunkCredits.first { return credit }
        return Self.controlBytes
    }
    private func append(_ body: Body) throws {
        try core.requireAvailable()
        var next = entries
        try transition(body, entries: &next)
        let record = Record(version: 2, sequence: core.sequence + 1, previousSHA256: core.chain, body: body)
        let bytes = try Self.encode(record)
        guard bytes.count <= rowBound(body), bytes.count <= ProtectedIntentJournalCore.maximumRowBytes else {
            throw HeartTableOutboxError.full
        }
        try requireCapacity(next, extraBytes: bytes.count, extraRows: 1)
        // Predictable schema/capacity refusals above do not poison or mutate.
        try core.appendHeartRow(bytes)
        entries = next
    }

    private func transition(_ body: Body, entries: inout [String: Entry]) throws {
        _ = try HeartTableOperationID(body.operationID)
        let encoded = try Self.encode(body)
        _ = try HeartJSONShape.scan(encoded, maximum: ProtectedIntentJournalCore.maximumRowBytes).object(keys: body.kind.keys)
        if body.kind == .capture {
            guard entries[body.operationID] == nil, let bytes = body.captureInput else { throw HeartTableOutboxError.invalidTransition }
            let input = try HeartTableCaptureInput(originalBytes: bytes, networkID: scope.networkID)
            guard input.operationID.rawValue == body.operationID, scope.contains(input.scope),
                  !entries.values.contains(where: { HeartTableWire.exact($0.capture.scope.objectID, input.scope.objectID) && !terminal($0) }) else {
                throw HeartTableOutboxError.wrongScope
            }
            entries[body.operationID] = Entry(capture: input)
            return
        }
        guard var entry = entries[body.operationID], let id = body.attemptID,
              UUID(uuidString: id)?.uuidString.lowercased() == id else { throw HeartTableOutboxError.invalidTransition }
        if body.kind == .recoveryReserve {
            guard body.action == nil, body.inputReference == "capture-input",
                  body.inputSHA256 == AnyContentDigest.sha256(entry.capture.originalBytes),
                  body.maximumReply == HeartTableCaptureRecoveryLimits.maximumReply,
                  body.encoderSHA256 == HeartTableCaptureRecoveryLimits.recoveryEncoderSHA256,
                  body.continuationProfile == HeartTableCaptureRecoveryLimits.profile,
                  entry.attempts.count < 64, !entry.attempts.contains(where: { $0.id == id }),
                  entry.attempts.last?.isSettled ?? true else { throw HeartTableOutboxError.invalidTransition }
            try requireRecoveryCandidate(entry)
            // Transfer a promised lookup, or admit a legacy lookup with a new
            // complete forecast. The discard promise survives every status.
            entry.usesRecoveryProfile = true; entry.recoveryCredit = false; entry.discardCredit = true
            entry.attempts.append(Attempt(id: id, action: nil, inputSHA256: AnyContentDigest.sha256(entry.capture.originalBytes),
                maximumReply: HeartTableCaptureRecoveryLimits.maximumReply,
                remainingControls: Self.controlsPerDispatch,
                chunkCredits: Self.chunkCredits(maximum: HeartTableCaptureRecoveryLimits.maximumReply)))
            entries[body.operationID] = entry
            return
        }
        if body.kind == .reserve || body.kind == .captureRetry || body.kind == .recoverableCapture || body.kind == .boundedDiscard {
            let boundedDiscard = body.kind == .boundedDiscard
            let recoverableCapture = body.kind == .recoverableCapture
            guard let action = body.action, let hash = body.inputSHA256, let reference = body.inputReference,
                  let maximum = body.maximumReply, HeartTableWire.isDigest(hash),
                  body.encoderSHA256 == HeartTableWriterLimits.originalEncoderSHA256,
                  maximum == (boundedDiscard ? HeartTableCaptureRecoveryLimits.fixedDiscardReply : HeartTableWriterLimits.maximumReply(for: action)),
                  body.continuationProfile == (boundedDiscard || recoverableCapture ? HeartTableCaptureRecoveryLimits.profile : nil),
                  entry.attempts.count < 64,
                  !entry.attempts.contains(where: { $0.id == id }), entry.attempts.last?.isSettled ?? true else {
                throw HeartTableOutboxError.invalidTransition
            }
            if action == .capture {
                guard !boundedDiscard else { throw HeartTableOutboxError.invalidTransition }
                guard reference == "capture-input", hash == AnyContentDigest.sha256(entry.capture.originalBytes),
                      body.kind == .captureRetry ? Self.canRetryNotDispatchedCapture(entry) : entry.attempts.isEmpty else {
                    throw HeartTableOutboxError.collision
                }
            } else {
                guard body.kind == .reserve || boundedDiscard else { throw HeartTableOutboxError.invalidTransition }
                if action == .apply {
                    guard !boundedDiscard else { throw HeartTableOutboxError.invalidTransition }
                    let original = try retained(entry)
                    guard reference == original.attemptID, hash == original.input.requestSHA256,
                          !entry.attempts.contains(where: { $0.action == .apply }), !terminal(entry) else {
                        throw HeartTableOutboxError.collision
                    }
                    // Only after the entire original Apply forecast succeeds
                    // does this durable reservation release unused promises.
                    entry.recoveryCredit = false; entry.discardCredit = false
                } else {
                    let original = try readableRetained(entry)
                    guard reference == original.attemptID, hash == original.input.requestSHA256 else {
                        throw HeartTableOutboxError.collision
                    }
                    if boundedDiscard {
                        guard action == .discardCapture, entry.usesRecoveryProfile else { throw HeartTableOutboxError.invalidTransition }
                        entry.discardCredit = false; entry.recoveryCredit = false
                    }
                }
            }
            if recoverableCapture {
                guard action == .capture, !entry.usesRecoveryProfile else { throw HeartTableOutboxError.invalidTransition }
                entry.usesRecoveryProfile = true; entry.recoveryCredit = true; entry.discardCredit = true
            }
            entry.attempts.append(Attempt(id: id, action: action, inputSHA256: hash, maximumReply: maximum,
                remainingControls: Self.controlsPerDispatch, chunkCredits: Self.chunkCredits(maximum: maximum)))
            entries[body.operationID] = entry
            return
        }
        guard let index = entry.attempts.firstIndex(where: { $0.id == id }), index == entry.attempts.count - 1 else {
            throw HeartTableOutboxError.invalidTransition
        }
        var attempt = entry.attempts[index]
        if body.kind == .responseChunk {
            guard !attempt.chunkCredits.isEmpty else { throw HeartTableOutboxError.full }
            attempt.chunkCredits.removeFirst()
        } else {
            guard attempt.remainingControls > 0 else { throw HeartTableOutboxError.full }
            attempt.remainingControls -= 1
        }
        switch body.kind {
        case .begin:
            guard attempt.state == .reserved else { throw HeartTableOutboxError.invalidTransition }
            attempt.state = .begun; attempt.beganNativeInterval = true
        case .responseOpen:
            guard attempt.state == .begun, let hash = body.responseSHA256, HeartTableWire.isDigest(hash),
                  let count = body.responseBytes, count > 0, count <= attempt.maximumReply else {
                throw HeartTableOutboxError.invalidTransition
            }
            attempt.responseSHA256 = hash; attempt.responseBytes = count; attempt.state = .partial
        case .responseChunk:
            guard attempt.state == .partial, let index = body.chunkIndex, index == attempt.chunks.count,
                  let chunk = body.chunk, !chunk.isEmpty,
                  chunk.count == min(Self.chunkBytes, attempt.responseBytes - attempt.receivedBytes) else {
                throw HeartTableOutboxError.invalidTransition
            }
            attempt.chunks.append(chunk); attempt.receivedBytes += chunk.count
        case .responseCommit:
            guard attempt.state == .partial, attempt.receivedBytes == attempt.responseBytes,
                  body.responseSHA256 == attempt.responseSHA256,
                  AnyContentDigest.sha256(attempt.response()) == attempt.responseSHA256 else {
                throw HeartTableOutboxError.incompleteResponse
            }
            attempt.responseComplete = true; attempt.state = .responded; attempt.chunkCredits.removeAll()
        case .noResponse:
            guard let reason = body.noResponseReason,
                  (reason == .notDispatched && attempt.state == .reserved) ||
                    (reason == .nativeReturnedWithoutPacket && attempt.state == .begun) else {
                throw HeartTableOutboxError.invalidTransition
            }
            attempt.state = .noResponse; attempt.noResponseReason = reason; attempt.releaseUnusedCredit()
        case .originStart:
            guard attempt.state == .responded, attempt.action == .apply,
                  body.responseSHA256 == attempt.responseSHA256,
                  try observation(attempt, entry: entry).hasFreshSuccessfulCommandEvent else {
                throw HeartTableOutboxError.invalidTransition
            }
            attempt.state = .originStarted; attempt.originOfferStarted = true
        case .originFinish:
            guard attempt.state == .originStarted, body.handlerReturned != nil else { throw HeartTableOutboxError.invalidTransition }
            attempt.state = .originFinished; attempt.handlerReturned = body.handlerReturned; attempt.releaseUnusedCredit()
        case .originWithhold:
            guard !attempt.isRecovery, attempt.state == .responded, body.withheldReason != nil else { throw HeartTableOutboxError.invalidTransition }
            attempt.state = .originWithheld; attempt.releaseUnusedCredit()
        case .recoveryFinish:
            guard attempt.isRecovery, attempt.state == .responded else { throw HeartTableOutboxError.invalidTransition }
            attempt.state = .recoveryFinished; attempt.releaseUnusedCredit()
            // Unavailable/pending is not terminal and cannot clear history. It
            // only releases an unused discard promise when no bytes were given.
            if let response = try? recoveryObservation(attempt, entry: entry), response.inputForDiscardOrStatus == nil {
                entry.discardCredit = false
            }
        case .interrupted:
            guard !attempt.isSettled else { throw HeartTableOutboxError.invalidTransition }
            attempt.state = .interrupted; attempt.releaseUnusedCredit()
        case .capture, .reserve, .captureRetry, .recoverableCapture, .recoveryReserve, .boundedDiscard:
            throw HeartTableOutboxError.invalidTransition
        }
        entry.attempts[index] = attempt
        if entry.usesRecoveryProfile, attempt.action == .capture, attempt.state == .originWithheld,
           (try? retained(entry)) != nil { entry.recoveryCredit = false }
        entries[body.operationID] = entry
    }

    private struct Entry {
        let capture: HeartTableCaptureInput
        var attempts: [Attempt] = []
        var usesRecoveryProfile = false
        var recoveryCredit = false
        var discardCredit = false
    }
    private struct Attempt {
        let id: String
        let action: HeartTableAction?
        let inputSHA256: String
        let maximumReply: Int
        var remainingControls: Int
        var chunkCredits: [Int]
        var state = State.reserved
        var beganNativeInterval = false
        var responseSHA256: String?
        var responseBytes = 0
        var receivedBytes = 0
        var chunks: [Data] = []
        var responseComplete = false
        var noResponseReason: HeartTableNoResponseReason?
        var handlerReturned: Bool?
        var originOfferStarted = false
        var isRecovery: Bool { action == nil }
        var isSettled: Bool { [.noResponse, .originFinished, .originWithheld, .recoveryFinished, .interrupted].contains(state) }
        mutating func releaseUnusedCredit() { remainingControls = 0; chunkCredits.removeAll() }
        func response() -> Data { chunks.reduce(into: Data()) { $0.append($1) } }
        enum State: String { case reserved, begun, partial, responded, noResponse, originStarted, originFinished, originWithheld, recoveryFinished, interrupted }
    }
    private struct Record: Codable {
        let version: Int
        let sequence: Int
        let previousSHA256: String
        let body: Body
    }
    private struct Body: Codable {
        let kind: Kind
        let operationID: String
        var attemptID: String? = nil
        var action: HeartTableAction? = nil
        var captureInput: Data? = nil
        var inputSHA256: String? = nil
        var inputReference: String? = nil
        var maximumReply: Int? = nil
        var encoderSHA256: String? = nil
        var continuationProfile: String? = nil
        var responseSHA256: String? = nil
        var responseBytes: Int? = nil
        var chunkIndex: Int? = nil
        var chunk: Data? = nil
        var noResponseReason: HeartTableNoResponseReason? = nil
        var withheldReason: HeartTableOriginWithheldReason? = nil
        var handlerReturned: Bool? = nil
        enum Kind: String, Codable {
            case capture, reserve, captureRetry, begin, responseOpen, responseChunk, responseCommit
            case noResponse, originStart, originFinish, originWithhold, interrupted
            case recoverableCapture, recoveryReserve, boundedDiscard, recoveryFinish
            var keys: Set<String> {
                let common: Set<String> = ["kind", "operationID"]
                switch self {
                case .capture: return common.union(["captureInput"])
                case .reserve, .captureRetry: return common.union(["attemptID", "action", "inputSHA256", "inputReference", "maximumReply", "encoderSHA256"])
                case .recoverableCapture, .boundedDiscard: return common.union(["attemptID", "action", "inputSHA256", "inputReference", "maximumReply", "encoderSHA256", "continuationProfile"])
                case .recoveryReserve: return common.union(["attemptID", "inputSHA256", "inputReference", "maximumReply", "encoderSHA256", "continuationProfile"])
                case .recoveryFinish: return common.union(["attemptID"])
                case .begin, .interrupted: return common.union(["attemptID"])
                case .responseOpen: return common.union(["attemptID", "responseSHA256", "responseBytes"])
                case .responseChunk: return common.union(["attemptID", "chunkIndex", "chunk"])
                case .responseCommit, .originStart: return common.union(["attemptID", "responseSHA256"])
                case .noResponse: return common.union(["attemptID", "noResponseReason"])
                case .originFinish: return common.union(["attemptID", "handlerReturned"])
                case .originWithhold: return common.union(["attemptID", "withheldReason"])
                }
            }
        }
    }
}
