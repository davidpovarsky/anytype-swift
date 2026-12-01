#if PINKHA_MANAGED_ORIGINAL_EDITOR
import Foundation
import ImageIO
import UIKit
import PinkhaAnyEngine
import PinkhaAnyNative
import UnifiedDocumentsSDK

enum ManagedAnyAttachmentPresentationError: Error {
    case retired
    case wrongSelection
    case unsupportedImage
    case invalidImageDimension
}

/// Selection from an authenticated listing in this exact provider lifetime.
/// The ticket is local presentation state, never a native asset/document ID or
/// a bearer capability. The subsequent read still uses native authorization.
struct ManagedAnyAttachmentSelection: Sendable {
    let document: UnifiedDocumentReference
    let asset: AnyManagedAssetReference
    fileprivate let providerGeneration: UUID

    fileprivate init(document: UnifiedDocumentReference, asset: AnyManagedAssetReference,
                     providerGeneration: UUID) {
        self.document = document
        self.asset = asset
        self.providerGeneration = providerGeneration
    }
}

struct ManagedAnyAttachmentPresentationPage: Sendable {
    let items: [ManagedAnyAttachmentSelection]
    let nextCursor: String?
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
    private let selectionGeneration = UUID()

    init(reference: UnifiedDocumentReference, workspace: AnyNativeManagedWorkspace) throws {
        guard workspace.isCurrent else { throw ManagedAnyAttachmentPresentationError.retired }
        self.reference = reference
        self.workspace = workspace
    }

    func retire() { retired = true }

    func assets(after cursor: String? = nil) async throws -> ManagedAnyAttachmentPresentationPage {
        let reference = reference
        let page = try await withAdapter { adapter in
            try await adapter.assets(in: reference, after: cursor)
        }
        try requireCurrent()
        return .init(items: page.assets.map {
            .init(document: reference, asset: $0, providerGeneration: selectionGeneration)
        }, nextCursor: page.nextCursor)
    }

    func read(_ selection: ManagedAnyAttachmentSelection) async throws -> ManagedAnyVerifiedAttachment {
        try requireCurrent()
        guard selection.providerGeneration == selectionGeneration,
              selection.document == reference else {
            throw ManagedAnyAttachmentPresentationError.wrongSelection
        }
        let reference = reference
        let asset = selection.asset
        let bytes = try await withAdapter { adapter in
            // Filename metadata came from the authenticated immutable native
            // asset listing, not a caller-constructed DTO. This content read
            // independently checks current account/run/document authorization,
            // MIME, size and SHA256; it does not itself return the filename.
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
