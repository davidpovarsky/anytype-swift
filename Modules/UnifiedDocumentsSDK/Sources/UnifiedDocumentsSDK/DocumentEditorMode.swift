import Foundation
import PinkhaAnyHost

/// An optional additive observation contract. The existing document-store
/// protocol does not acquire a required method or a new default provider.
public protocol UnifiedDocumentEditorModeProviding: Sendable {
    func editorMode(_ document: UnifiedDocumentReference) async throws -> UnifiedDocumentEditorModeObservation
}

public enum UnifiedDocumentEditorMode: String, Equatable, Sendable {
    case legacy
    case structuralRequired = "structural-required"
}

/// The observed frontier and owner are DATA. They cannot authorize an append,
/// become a legacy _ver/CAS, or stand in for an original structural projection.
public struct UnifiedDocumentEditorModeObservation: Equatable, Sendable {
    public static let contract = "unified-managed-document-editor-mode-v1"
    public let document: UnifiedDocumentReference
    public let mode: UnifiedDocumentEditorMode
    public let nativeFrontier: [String]
    public let engineStartedAt: String
    public let ownerGeneration: UUID

    /// Creates observation DATA for optional provider implementations.
    /// Construction does not validate a native owner, authorize a write,
    /// establish an editor projection, or acknowledge a saved operation.
    public init(
        document: UnifiedDocumentReference,
        mode: UnifiedDocumentEditorMode,
        nativeFrontier: [String],
        engineStartedAt: String,
        ownerGeneration: UUID
    ) {
        self.document = document
        self.mode = mode
        self.nativeFrontier = nativeFrontier
        self.engineStartedAt = engineStartedAt
        self.ownerGeneration = ownerGeneration
    }
}

extension ManagedDocumentsAdapter: UnifiedDocumentEditorModeProviding {
    public func editorMode(_ document: UnifiedDocumentReference) async throws -> UnifiedDocumentEditorModeObservation {
        try requireScope(document)
        let identity = try await resolve(nativeObjectID: document.nativeObjectID)
        guard identity == document else { throw UnifiedDocumentFailure.invalidReference }
        let observed = try await backend.editorMode(objectID: document.nativeObjectID)
        guard observed.spaceID.utf8.elementsEqual(scope.spaceID.utf8),
              observed.objectID.utf8.elementsEqual(document.nativeObjectID.utf8) else {
            throw UnifiedDocumentFailure.wrongOwner
        }
        try await backend.validate()
        try Task.checkCancellation()
        let mode: UnifiedDocumentEditorMode
        switch observed.mode {
        case .legacy: mode = .legacy
        case .structuralRequired: mode = .structuralRequired
        }
        return .init(document: document, mode: mode, nativeFrontier: observed.nativeFrontier,
                     engineStartedAt: backend.engineStartedAt, ownerGeneration: backend.generation)
    }
}
