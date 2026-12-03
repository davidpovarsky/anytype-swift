#if PINKHA_DUAL_ENGINE_RUNTIME
import Foundation
import PinkhaAnyEngine
import PinkhaAnyNative

extension PinkhaEmbeddedManagedWorkspace {
    public typealias Asset = AnyManagedAssetReference

    public struct AssetPage: Sendable {
        public let assets: [Asset]
        public let nextCursor: String?
    }

    public func listManagedAssets(objectID: String, after: String? = nil) async throws -> AssetPage {
        let page = try await workspace.listManagedAssets(objectID: objectID, after: after)
        return .init(assets: page.assets, nextCursor: page.nextAfterID)
    }

    public func attachManagedAsset(objectID: String, ifVersion: String, mutationID: UUID,
        fileURL: URL, name: String, mime: String, consent: Bool
    ) async throws -> Asset {
        try await workspace.attachManagedAsset(objectID: objectID, ifVersion: ifVersion, mutationID: mutationID,
            fileURL: fileURL, name: name, mime: mime, consent: consent)
    }

    public func readManagedAsset(_ asset: Asset) async throws -> Data {
        try await workspace.readManagedAsset(asset)
    }
}
#endif
