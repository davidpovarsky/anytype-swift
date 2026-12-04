import Foundation
import SwiftProtobuf

/// These values select four distinct original native entries. They are not an
/// owner, a session grant, a writer switch, or a substitute C declaration.
@_spi(HeartTableOriginalEditor)
public enum PinkhaHeartTableNativeAction: String, Sendable {
    case capture, apply, status
    case discardCapture = "discard-capture"

    var rpcName: String {
        switch self {
        case .capture: return "PinkhaCaptureLoadedTableRowHeader"
        case .apply: return "PinkhaApplyLoadedTableRowHeader"
        case .status: return "PinkhaLoadedTableRowHeaderStatus"
        case .discardCapture: return "PinkhaDiscardLoadedTableRowHeaderCapture"
        }
    }
    var maximumInput: Int { self == .capture ? 16 << 10 : 8 << 20 }
    var maximumReply: Int { self == .apply ? 19_577_516 : (8 << 20) + 4_096 }
}

@_spi(HeartTableOriginalEditor)
public enum PinkhaHeartTableNativeAvailability: Sendable, Equatable {
    case missingQualifiedGeneratedBinding
}

@_spi(HeartTableOriginalEditor)
public enum PinkhaHeartNoResponseReason: Sendable, Equatable {
    case notDispatched, nativeReturnedWithoutPacket
}

@_spi(HeartTableOriginalEditor)
public enum PinkhaHeartTableDispatchError: Error, Sendable, Equatable {
    case unavailableGeneratedABI, invalidInput, unqualifiedDispatch
    case missingPacket, replyBounds, invalidEvent
}

/// An actual returned packet is kept here as memory DATA if its durable write
/// failed. The owning editor must retain this failure and refuse delivery/replay.
/// It is never serialized as a successful receipt or logged with its payload.
@_spi(HeartTableOriginalEditor)
public struct PinkhaHeartTableRetentionFailure: Error, Sendable {
    public let originalBytes: Data?
    public let originalError: any Error
    public let retentionError: any Error
    public init(originalBytes: Data?, originalError: any Error, retentionError: any Error) {
        self.originalBytes = originalBytes; self.originalError = originalError; self.retentionError = retentionError
    }
}

@_spi(HeartTableOriginalEditor)
public struct PinkhaHeartQueuedReply: Sendable {
    public let originalBytes: Data
    public let committedEventBinding: InvocationDispatchBinding?
}

/// Original queue/permit plumbing only. The qualified generated Lib binding is
/// deliberately absent in this source tranche. No existing artifact, feature
/// flag, linked symbol guess or ANY selected-owner path activates it.
@_spi(HeartTableOriginalEditor)
public enum PinkhaHeartTableNative {
    public static var availability: PinkhaHeartTableNativeAvailability { .missingQualifiedGeneratedBinding }

    public static func requireAvailable() throws {
        guard qualifiedGeneratedCall != nil else { throw PinkhaHeartTableDispatchError.unavailableGeneratedABI }
    }

    public static func requireCaptureRecoveryAvailable() throws {
        guard qualifiedCaptureRecoveryCall != nil else { throw PinkhaHeartTableDispatchError.unavailableGeneratedABI }
    }

    /// Separate native read entry; no writer-action case, token refresh, event
    /// binding or guessed Lib declaration. Its generated call remains nil.
    public static func invokeCaptureRecovery(
        fullSessionToken: String,
        exactCaptureInput: Data,
        beforeNative: @escaping @Sendable () throws -> Void,
        retainResponse: @escaping @Sendable (Data) throws -> Void,
        retainNoResponse: @escaping @Sendable (PinkhaHeartNoResponseReason) throws -> Void
    ) async throws -> PinkhaHeartQueuedReply {
        let permit: InvocationDispatchPermit
        let native: CaptureRecoveryCall
        do {
            guard let actual = qualifiedCaptureRecoveryCall else { throw PinkhaHeartTableDispatchError.unavailableGeneratedABI }
            native = actual
            guard !fullSessionToken.isEmpty, fullSessionToken.utf8.count <= 4_096, !fullSessionToken.utf8.contains(0),
                  !exactCaptureInput.isEmpty, exactCaptureInput.count <= 16 << 10,
                  String(data: exactCaptureInput, encoding: .utf8) != nil else { throw PinkhaHeartTableDispatchError.invalidInput }
            guard let binding = InvocationDispatchContext.binding else { throw PinkhaHeartTableDispatchError.unqualifiedDispatch }
            try Task.checkCancellation()
            permit = try await binding.prepare(messageName: "PinkhaRetrieveLoadedTableRowHeaderCapture")
        } catch {
            do { try retainNoResponse(.notDispatched) }
            catch let retention { throw PinkhaHeartTableRetentionFailure(originalBytes: nil, originalError: error, retentionError: retention) }
            throw error
        }
        return try await dispatchCaptureRecovery(permit: permit, beforeNative: beforeNative,
            nativeCall: { try native(fullSessionToken, exactCaptureInput) },
            retainResponse: retainResponse, retainNoResponse: retainNoResponse)
    }

    public static func invoke(
        action: PinkhaHeartTableNativeAction,
        fullSessionToken: String,
        exactInput: Data,
        beforeNative: @escaping @Sendable () throws -> Void,
        retainResponse: @escaping @Sendable (Data) throws -> Void,
        retainNoResponse: @escaping @Sendable (PinkhaHeartNoResponseReason) throws -> Void
    ) async throws -> PinkhaHeartQueuedReply {
        let binding = InvocationDispatchContext.binding
        let permit: InvocationDispatchPermit
        let committed: InvocationDispatchBinding?
        let native: NativeCall
        do {
            // Refuse before the seed/session/dispatch route is used by the host.
            // This check is repeated here for direct SPI callers with a ticket.
            guard let actual = qualifiedGeneratedCall else { throw PinkhaHeartTableDispatchError.unavailableGeneratedABI }
            native = actual
            guard !fullSessionToken.isEmpty, fullSessionToken.utf8.count <= 4_096,
                  !fullSessionToken.utf8.contains(0), !exactInput.isEmpty,
                  exactInput.count <= action.maximumInput,
                  String(data: exactInput, encoding: .utf8) != nil else { throw PinkhaHeartTableDispatchError.invalidInput }
            guard let binding else { throw PinkhaHeartTableDispatchError.unqualifiedDispatch }
            let candidate = binding.bindingForCommittedEvents()
            // An ordinary fallback to the expiring mutation binding is not a
            // committed account binding. Keep unavailable delivery as DATA.
            committed = candidate?.contextIdentity != binding.contextIdentity ? candidate : nil
            try Task.checkCancellation()
            permit = try await binding.prepare(messageName: action.rpcName)
        } catch {
            do { try retainNoResponse(.notDispatched) }
            catch let retention { throw PinkhaHeartTableRetentionFailure(originalBytes: nil, originalError: error, retentionError: retention) }
            throw error
        }
        return try await dispatchOriginal(permit: permit, committedEventBinding: committed,
            maximumReply: action.maximumReply, beforeNative: beforeNative,
            nativeCall: { try native(action, fullSessionToken, exactInput) },
            retainResponse: retainResponse, retainNoResponse: retainNoResponse)
    }

    /// Existing generated Swift protobuf decoder, retaining unknown fields.
    /// Exact original event bytes remain in the protected transport blob.
    public static func decodeOriginalResponseEvent(_ bytes: Data) throws -> Anytype_ResponseEvent {
        guard !bytes.isEmpty, bytes.count <= 8 << 20 else { throw PinkhaHeartTableDispatchError.invalidEvent }
        return try Anytype_ResponseEvent(serializedBytes: bytes)
    }

    private typealias NativeCall = @Sendable (PinkhaHeartTableNativeAction, String, Data) throws -> Data
    private static var qualifiedGeneratedCall: NativeCall? {
        // A later separately reviewed artifact integration must use the ACTUAL
        // generated Lib API and qualified profile here. No handwritten symbol.
        nil
    }

    private typealias CaptureRecoveryCall = @Sendable (String, Data) throws -> Data
    private static var qualifiedCaptureRecoveryCall: CaptureRecoveryCall? {
        // Requires the real separately generated retrieval symbol and qualified
        // native artifact. Source DATA or an ANY owner cannot bind this entry.
        nil
    }

    static func dispatchCaptureRecovery(
        permit: InvocationDispatchPermit,
        beforeNative: @escaping @Sendable () throws -> Void,
        nativeCall: @escaping @Sendable () throws -> Data,
        retainResponse: @escaping @Sendable (Data) throws -> Void,
        retainNoResponse: @escaping @Sendable (PinkhaHeartNoResponseReason) throws -> Void
    ) async throws -> PinkhaHeartQueuedReply {
        try await dispatchOriginal(permit: permit, committedEventBinding: nil,
            maximumReply: (8 << 20) + 4_096, beforeNative: beforeNative, nativeCall: nativeCall,
            retainResponse: retainResponse, retainNoResponse: retainNoResponse)
    }

    /// This is the production queue implementation used above. Internal tests
    /// may exercise its value/ordering boundaries; a supplied DATA closure is
    /// not an actual native fixture or a public authority injection mechanism.
    static func dispatchOriginal(
        permit: InvocationDispatchPermit,
        committedEventBinding: InvocationDispatchBinding?,
        maximumReply: Int,
        beforeNative: @escaping @Sendable () throws -> Void,
        nativeCall: @escaping @Sendable () throws -> Data,
        retainResponse: @escaping @Sendable (Data) throws -> Void,
        retainNoResponse: @escaping @Sendable (PinkhaHeartNoResponseReason) throws -> Void
    ) async throws -> PinkhaHeartQueuedReply {
        let cancellation = HeartTableQueuedCancellation()
        if Task.isCancelled { cancellation.cancel() }
        return try await withTaskCancellationHandler {
            try await withCheckedThrowingContinuation { continuation in
                DispatchQueue.global(qos: .userInitiated).async {
                    var completion: InvocationDispatchCompletion?
                    var began = false
                    var returnedBytes: Data?
                    let result: Result<PinkhaHeartQueuedReply, any Error>
                    do {
                        try cancellation.requireBeforeBegin()
                        completion = try permit.begin()
                        try beforeNative()
                        began = true
                        let bytes = try nativeCall()
                        guard !bytes.isEmpty else { throw PinkhaHeartTableDispatchError.missingPacket }
                        returnedBytes = bytes
                        guard bytes.count <= maximumReply else { throw PinkhaHeartTableDispatchError.replyBounds }
                        // Neither cancellation nor event/result interpretation
                        // may interrupt retention of this already returned value.
                        try retainResponse(bytes)
                        result = .success(.init(originalBytes: bytes, committedEventBinding: committedEventBinding))
                    } catch {
                        if let returnedBytes {
                            result = .failure(PinkhaHeartTableRetentionFailure(originalBytes: returnedBytes,
                                originalError: error, retentionError: error))
                        } else {
                            do {
                                try retainNoResponse(began ? .nativeReturnedWithoutPacket : .notDispatched)
                                result = .failure(error)
                            } catch let retention {
                                result = .failure(PinkhaHeartTableRetentionFailure(originalBytes: nil,
                                    originalError: error, retentionError: retention))
                            }
                        }
                    }
                    if case .failure = result { completion?.markFailed() }
                    // Actual native return and its retention have both settled.
                    // Finish/reap the original lease before resuming the caller.
                    completion?.finish()
                    continuation.resume(with: result)
                }
            }
        } onCancel: { cancellation.cancel() }
    }
}

private final class HeartTableQueuedCancellation: @unchecked Sendable {
    private let lock = NSLock()
    private var cancelled = false
    func cancel() { lock.lock(); cancelled = true; lock.unlock() }
    func requireBeforeBegin() throws {
        lock.lock(); defer { lock.unlock() }
        if cancelled { throw CancellationError() }
    }
}
