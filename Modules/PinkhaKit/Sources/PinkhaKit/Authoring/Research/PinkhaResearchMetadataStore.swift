import Foundation

/// An adapter over metadata on the original, opened Anytype document and its blocks.
/// A host must validate the account/Space, ACL, current value and write readback.
/// Implementations must not create a side database or replace unrelated block fields.
@MainActor
public protocol PinkhaResearchMetadataStore: AnyObject, Sendable {
    func read(blockID: String, key: String) async throws -> String?
    func compareAndSet(blockID: String, key: String, expected: String?, replacement: String?) async throws
    func liveBlockIDs() async throws -> Set<String>
}

/// Long documents use one original Object.Show projection, not a read per block.
@MainActor
public protocol PinkhaResearchBatchMetadataStore: PinkhaResearchMetadataStore {
    func readMetadataForLiveBlocks(key: String) async throws -> [String: String]
}

public enum PinkhaResearchError: Error, Sendable, Equatable {
    case unsupportedVersion(Int)
    case invalidSource
    case invalidScope
    case missingBlock
    case missingItem
    case malformedMetadata
    case writeConflict
    case readOnly
    case excerptRetentionNotAllowed
    case sourceEditionUnavailable
}
