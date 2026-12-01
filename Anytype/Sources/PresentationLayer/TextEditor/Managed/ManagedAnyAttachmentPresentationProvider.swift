#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import ImageIO
import UIKit
import PinkhaAnyEngine
import PinkhaAnyNative
import UnifiedDocumentsSDK

enum ManagedAnyAttachmentPresentationError: Error {
    case retired
    case unsupportedImage
    case invalidImageDimension
}

/// The immutable bytes and metadata returned by the original authenticated
/// asset client. This is a presentation readback, not a write/peer ACK or a new
/// document/asset identity. The owner must clear visible media when it retires.
struct ManagedAnyVerifiedAttachment: Sendable {
    let document: UnifiedDocumentReference
    let asset: AnyManagedAssetReference
    let bytes: Data

    fileprivate init(document: UnifiedDocumentReference,
                     asset: AnyManagedAssetReference, bytes: Data) {
        self.document = document
        self.asset = asset
        self.bytes = bytes
    }

    var filePresentation: EditorPreparedFilePresentation {
        .init(name: asset.name, mime: asset.mime, sizeInBytes: asset.size)
    }

    /// A bounded display thumbnail. The original native bytes remain intact;
    /// no encoding, upload or body-record conversion occurs.
    @MainActor
    func imagePresentation(maximumPixelDimension: Int) throws -> EditorPreparedImagePresentation {
        guard (1...4096).contains(maximumPixelDimension) else {
            throw ManagedAnyAttachmentPresentationError.invalidImageDimension
        }
        guard asset.mime.hasPrefix("image/"),
              let source = CGImageSourceCreateWithData(
                bytes as CFData, [kCGImageSourceShouldCache: false] as CFDictionary),
              CGImageSourceGetCount(source) > 0 else {
            throw ManagedAnyAttachmentPresentationError.unsupportedImage
        }
        let options: CFDictionary = [
            kCGImageSourceCreateThumbnailFromImageAlways: true,
            kCGImageSourceCreateThumbnailWithTransform: true,
            kCGImageSourceThumbnailMaxPixelSize: maximumPixelDimension,
            kCGImageSourceShouldCacheImmediately: true
        ] as CFDictionary
        guard let image = CGImageSourceCreateThumbnailAtIndex(source, 0, options),
              image.width > 0, image.height > 0,
              image.width <= maximumPixelDimension,
              image.height <= maximumPixelDimension else {
            throw ManagedAnyAttachmentPresentationError.unsupportedImage
        }
        return .image(UIImage(cgImage: image))
    }
}

/// Read-only adapter for the original renderer's explicit media presentation.
/// Every operation borrows the SAME existing workspace and protected journal;
/// the adapter never opens a runtime, keeps a cache, or persists another copy.
/// The mount owns this helper and must call retire during its existing revoke
/// path. Await every read; no Task or detached callback is created here.
@MainActor
final class ManagedAnyAttachmentPresentationProvider {
    let reference: UnifiedDocumentReference
    private let workspace: AnyNativeManagedWorkspace
    private var retired = false

    init(reference: UnifiedDocumentReference, workspace: AnyNativeManagedWorkspace) throws {
        guard workspace.isCurrent else { throw ManagedAnyAttachmentPresentationError.retired }
        self.reference = reference
        self.workspace = workspace
    }

    func retire() { retired = true }

    func assets(after cursor: String? = nil) async throws -> UnifiedAssetPage {
        let reference = reference
        return try await withAdapter { adapter in
            try await adapter.assets(in: reference, after: cursor)
        }
    }

    func read(_ asset: AnyManagedAssetReference) async throws -> ManagedAnyVerifiedAttachment {
        let reference = reference
        let bytes = try await withAdapter { adapter in
            // The original client verifies the current account/run, exact
            // document identity, native asset metadata, size and SHA256.
            try await adapter.readAsset(asset, in: reference)
        }
        try requireCurrent()
        return .init(document: reference, asset: asset, bytes: bytes)
    }

    private func withAdapter<Value: Sendable>(
        _ operation: @escaping @Sendable (ManagedDocumentsAdapter) async throws -> Value
    ) async throws -> Value {
        try requireCurrent()
        let reference = reference
        let result = try await workspace.performEditorOperation { service, _ in
            let adapter = try ManagedDocumentsAdapter(
                service: service, workspaceID: reference.scope.workspaceID)
            guard adapter.scope == reference.scope else {
                throw UnifiedDocumentFailure.wrongOwner
            }
            return try await operation(adapter)
        }
        try requireCurrent()
        return result
    }

    private func requireCurrent() throws {
        try Task.checkCancellation()
        guard !retired, workspace.isCurrent else {
            throw ManagedAnyAttachmentPresentationError.retired
        }
    }
}
#endif
