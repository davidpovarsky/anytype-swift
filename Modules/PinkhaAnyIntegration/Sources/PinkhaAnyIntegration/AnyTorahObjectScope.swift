import Foundation
import PinkhaKit
import PinkhaAnyEngine

/// This is explicitly an object closure, including all global collision
/// witnesses for that object's logical keys. It does not replace snapshot(),
/// whose complete-workspace contract remains necessary for migration/admin work.
public protocol AnyTorahObjectOperationReading: AnyTorahOperationStore {
    func objectSnapshot(objectID: String, limit: Int) async throws -> AnyGuardedTorahObjectSnapshot
}

public protocol AnyTorahObjectOperationObserving: AnyTorahObjectOperationReading {
    func watchObject(objectID: String, session: AnyStreamSession, limit: Int) async throws
        -> AsyncThrowingStream<AnyGuardedTorahObjectLiveSnapshot, Error>
}

/// Optional awaited form of the original native object watch. Implementations
/// deliver the original complete initial snapshot, then serial invalidations;
/// they must await each callback and all account checks before returning. The
/// caller cancels/invalidates and AWAITS the call before releasing its owner.
/// This adds no requirement to existing stream-based stores.
public protocol AnyTorahObjectSnapshotObserving: AnyTorahObjectOperationReading {
    func observeObject(objectID: String, session: AnyStreamSession, limit: Int,
        onSnapshot: @escaping @Sendable (AnyGuardedTorahObjectLiveSnapshot) async throws -> Void) async throws
}

public struct AnyTorahObjectAssociationSnapshot: Sendable {
    public let workspace: AnyTorahWorkspace
    public let objectID: String
    public let records: [TorahStoredAssociationRecord]
    public let conflicts: [AnyTorahAssociationConflict]
    public let reachableClaimBlockIDs: Set<String>
    public let nativeGeneration: String
}

public struct AnyTorahObjectAssociationLiveSnapshot: Sendable {
    public let generation: UUID
    public let initial: Bool
    public let snapshot: AnyTorahObjectAssociationSnapshot
}
