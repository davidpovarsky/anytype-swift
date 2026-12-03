#if canImport(SwiftUI)
import Foundation
import PinkhaAnyHost
import PinkhaSharedTorah
import TorahInspectorCore
import TorahInspectorUI

/// Consumer bindings for the original shared source service. A provider or
/// corpus generation never grants document authority; the native session and
/// the mounted UI lifetime must both remain current around every async read.
@MainActor
struct AnyNativeTorahSourceContext {
    let registry: TorahInspectorCore.TorahProviderRegistry
    let ownerID: String
    let allowNetwork: Bool
    let validation: @MainActor @Sendable () throws -> Void
    let prepare: @MainActor @Sendable () async throws -> Void
    let availability: @MainActor @Sendable () async throws -> TorahCorpusAvailability
    let resolver: @MainActor @Sendable (TorahInspectorSelection) async throws -> TorahSourceReference

    var corpus: TorahInspectorCorpusCapability {
        .init(availability: availability)
    }

    init(sources: PinkhaSharedTorahService, session: AnyApplicationSession,
         lifetime: AnyUIPresentationLifetime, allowNetwork: Bool = true) throws {
        try lifetime.requireActive()
        registry = sources.registry
        self.allowNetwork = allowNetwork
        // Lossless identity prevents same-account/Space reopen from reviving
        // a previous Inspector request. It is not an ACL or a document ID.
        ownerID = String(decoding: try JSONEncoder().encode([
            session.workspace.accountID, session.workspace.spaceID,
            session.generation.uuidString, session.engineStartedAt,
            lifetime.id.uuidString
        ]), as: UTF8.self)
        let validate: @MainActor @Sendable () throws -> Void = {
            try Task.checkCancellation()
            try lifetime.requireActive()
        }
        validation = validate
        prepare = {
            try validate()
            try await session.perform { lease in
                try await validate()
                _ = try await sources.prepare()
                try await lease.validate()
            }
            try validate()
        }
        availability = {
            try validate()
            let result = try await session.perform { lease in
                try await validate()
                let value = try await sources.corpusAvailability()
                try await lease.validate()
                return value
            }
            try validate()
            return result
        }
        resolver = { selection in
            try validate()
            let result = try await session.perform { lease in
                try await validate()
                _ = try await sources.prepare()
                try await lease.validate()
                try await validate()
                let reference = selection.relationshipRef
                let expected = selection.expectedSource.flatMap {
                    $0.canonicalRef.utf8.elementsEqual(reference.utf8) ? $0 : nil
                }
                let context = expected == nil
                    ? (selection.expectedSource ?? selection.sourceContext)
                    : selection.sourceContext
                let resolved = try await sources.registry.read(.init(reference: reference,
                    expectedSource: expected, textRequest: .init(fillInMissingSegments: false),
                    sourceContext: context), providerID: selection.providerID,
                    allowNetwork: allowNetwork)
                try await lease.validate()
                return resolved.source
            }
            try validate()
            return result
        }
    }
}
#endif
