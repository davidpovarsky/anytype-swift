#if canImport(SwiftUI)
import Foundation
import SwiftUI
import PinkhaAnyEngine
import PinkhaAnyHost
import PinkhaAnyIntegration

/// App-owned saved locators are resolved by the existing persistence owner.
/// This callback receives the current original editor's client and session.
/// It must use original imported-context admission and drain that read context
/// before returning; nil means no completed context owns this destination.
public struct AnyNativeImportedPropertiesResolver: Sendable {
    public let id: UUID
    let read: @MainActor @Sendable (
        String, AnyTorahWorkspace, AnyHTTPClient, AnyApplicationSession
    ) async throws -> AnyNativeImportedSourceFactsSnapshot?

    public init(id: UUID = UUID(), read: @escaping @MainActor @Sendable (
        String, AnyTorahWorkspace, AnyHTTPClient, AnyApplicationSession
    ) async throws -> AnyNativeImportedSourceFactsSnapshot?) {
        self.id = id
        self.read = read
    }

    @MainActor
    func source(for presentation: AnyDocumentPresentation) -> AnyNativeImportedPropertiesSource {
        let owner = presentation.mountedOwnerID
        return .init(id: id, requireCurrent: { [weak presentation] in
            guard let presentation else { throw AnyHostError.sessionClosed }
            try presentation.requireMounted(owner)
        }, read: { [weak presentation] in
            guard let presentation else { throw AnyHostError.sessionClosed }
            try presentation.requireMounted(owner)
            let facts = try await self.read(presentation.objectID, presentation.workspace,
                                       presentation.client, presentation.nativeSession)
            try Task.checkCancellation()
            try presentation.requireMounted(owner)
            guard let facts else { return nil }
            guard Data(facts.workspace.accountID.utf8) == Data(presentation.workspace.accountID.utf8),
                  Data(facts.workspace.spaceID.utf8) == Data(presentation.workspace.spaceID.utf8),
                  facts.generation == presentation.nativeSession.generation else {
                throw AnyHostError.wrongWorkspace
            }
            return try AnyNativeImportedPropertiesSnapshot(facts: facts, sourceObjectID: facts.entry.sourceObjectID)
        })
    }
}

private struct AnyNativeImportedPropertiesResolverKey: EnvironmentKey {
    static let defaultValue: AnyNativeImportedPropertiesResolver? = nil
}

extension EnvironmentValues {
    public var anyNativeImportedPropertiesResolver: AnyNativeImportedPropertiesResolver? {
        get { self[AnyNativeImportedPropertiesResolverKey.self] }
        set { self[AnyNativeImportedPropertiesResolverKey.self] = newValue }
    }
}
#endif
