#if PINKHA_NATIVE_T2_AUTHORIZED_READ_V1
import Foundation
@preconcurrency import Combine
@_spi(HeartTableOriginalEditor) import ProtobufMessages

/// Passive custody of one already-retained original ResponseEvent. It cannot
/// grant native permission, reconstruct an event, replay status, or create an
/// owner. Actual lifetime admissions let an already-started conversion finish;
/// retirement prevents every later conversion/delivery admission.
final class EditorHeartTableEventPublication: @unchecked Sendable {
    @TaskLocal static var current: EditorHeartTableEventPublication?
    let spaceID: String
    let objectID: String
    let originalBytes: Data
    private let originalEvent: Anytype_ResponseEvent
    private let captures: [EditorDocumentWriteCapture]
    private let mountedOwnerIsCurrent: @MainActor @Sendable () -> Bool
    private let lock = NSLock()
    private var active = true
    private var observations: [EditorDocumentWriteLifetime.Observation] = []

    @MainActor
    init(originalBytes: Data, originalEvent: Anytype_ResponseEvent,
         spaceID: String, objectID: String,
         captures: [EditorDocumentWriteCapture],
         mountedOwnerIsCurrent: @escaping @MainActor @Sendable () -> Bool) throws {
        guard !originalBytes.isEmpty, originalBytes.count <= 8 << 20, !captures.isEmpty,
              originalEvent.contextID.utf8.elementsEqual(objectID.utf8),
              originalEvent.messages.allSatisfy({ $0.spaceID.utf8.elementsEqual(spaceID.utf8) }),
              mountedOwnerIsCurrent() else { throw EditorHeartTableError.eventUnavailable }
        guard try PinkhaHeartTableNative.decodeOriginalResponseEvent(originalBytes) == originalEvent else {
            throw EditorHeartTableError.eventUnavailable
        }
        self.originalBytes = originalBytes; self.originalEvent = originalEvent
        self.spaceID = spaceID; self.objectID = objectID; self.captures = captures
        self.mountedOwnerIsCurrent = mountedOwnerIsCurrent
        for capture in captures { try capture.validate() }
        for capture in captures {
            observations.append(capture.source.observe(capture.token) { [weak self] in self?.retire() })
        }
        guard isCurrent else { throw EditorHeartTableError.eventUnavailable }
    }

    /// A handler that replaces/misroutes the event does not fall through to the
    /// ordinary unfenced path. EventsBunch keeps this now-retired context.
    func retainContext(for event: Anytype_ResponseEvent) {
        if event != originalEvent { retire() }
    }

    func retire() { lock.lock(); active = false; lock.unlock() }

    private var isCurrent: Bool {
        lock.lock(); let value = active; lock.unlock()
        return value && captures.allSatisfy { $0.source.isCurrent($0.token) }
    }

    private func admissions(spaceID: String, objectID: String) -> [EditorDocumentWriteLifetime.Observation]? {
        guard self.spaceID.utf8.elementsEqual(spaceID.utf8),
              self.objectID.utf8.elementsEqual(objectID.utf8), isCurrent else { return nil }
        guard let acquired = try? EditorDocumentWriteCapture.acquireAll(captures) else { return nil }
        guard isCurrent else { for value in acquired { value.cancel() }; return nil }
        return acquired
    }

    /// Original converter work remains O(document size). No external subscriber
    /// runs under a new lock. The original lifetime operation leases, acquired
    /// before conversion, are released after that synchronous work completes.
    func withCurrentDocumentState<Value>(spaceID: String, objectID: String,
                                        _ body: () -> Value) -> Value? {
        guard let acquired = admissions(spaceID: spaceID, objectID: objectID) else { return nil }
        defer { for value in acquired { value.cancel() } }
        return body()
    }

    @MainActor
    @discardableResult
    func withCurrentMainDelivery(spaceID: String, objectID: String, _ body: () -> Void) -> Bool {
        guard mountedOwnerIsCurrent(), let acquired = admissions(spaceID: spaceID, objectID: objectID) else { return false }
        defer { for value in acquired { value.cancel() } }
        guard mountedOwnerIsCurrent(), isCurrent else { return false }
        Self.$current.withValue(self) { body() }
        return true
    }

    @MainActor
    func validateForOffer() throws {
        guard mountedOwnerIsCurrent(), isCurrent else { throw EditorHeartTableError.eventUnavailable }
    }

    deinit { for observation in observations { observation.cancel() } }
}

extension Publisher where Failure == Never {
    /// Capture before receive(on:) loses TaskLocal values. The final original
    /// sink runs inside the passive context, so its own queued completions can
    /// retain/revalidate it. Ordinary emissions keep their original sink body.
    func pinkhaSinkHeartTableUpdates(
        spaceID: String, objectID: String,
        mountedOwnerIsCurrent: @escaping @MainActor () -> Bool,
        receiveValue: @escaping @MainActor (Output) -> Void
    ) -> AnyCancellable {
        map { ($0, EditorHeartTableEventPublication.current) }
            .receive(on: DispatchQueue.main)
            .sink { value, publication in
                MainActor.assumeIsolated {
                    guard let publication else { receiveValue(value); return }
                    guard mountedOwnerIsCurrent() else { return }
                    publication.withCurrentMainDelivery(spaceID: spaceID, objectID: objectID) { receiveValue(value) }
                }
            }
    }
}
#endif
