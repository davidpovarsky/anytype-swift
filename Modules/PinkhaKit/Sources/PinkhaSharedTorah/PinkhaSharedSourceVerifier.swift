import Foundation
import OtzariaSharedCorpus
import TorahInspectorCore

/// The public drag/quote envelope is provenance only. Reopen its exact original
/// edition/profile/generation through the LIVE provider before native insertion.
enum PinkhaSharedSourceVerifier {
    static func verify(_ requested: TorahSourceTransfer,
                       registry: TorahInspectorCore.TorahProviderRegistry,
                       allowNetwork: Bool) async throws -> TorahSourceTransfer {
        guard !requested.text.isEmpty, requested.text.utf8.count <= 262_144 else {
            throw TorahProviderError.invalidRequest("The quoted source is empty or too large.")
        }
        let source: TorahSourceReference
        switch requested.providerID {
        case "otzaria":
            let original = try OtzariaCorpusProvenance.decode(rawProviderPayload: requested.rawProviderPayload)
            source = try original.source(forCanonicalRef: requested.canonicalRef)
            guard source.providerID.utf8.elementsEqual(requested.providerID.utf8) else {
                throw TorahProviderError.staleSource
            }
        case "sefaria": source = try PinkhaSefariaRegistration.source(for: requested)
        default: throw TorahProviderError.capabilityUnavailable(requested.providerID)
        }
        let resolved = try await registry.read(.init(reference: requested.canonicalRef, expectedSource: source),
            providerID: requested.providerID, allowNetwork: allowNetwork)
        try Task.checkCancellation()
        let matches = resolved.document.segments.filter {
            $0.canonicalRef.utf8.elementsEqual(requested.canonicalRef.utf8)
                && $0.text.utf8.elementsEqual(requested.text.utf8)
        }
        guard matches.count == 1, let segment = matches.first,
              same(requested.versionTitle, resolved.document.version.versionTitle),
              same(requested.license, resolved.document.version.license),
              same(requested.direction, resolved.document.version.direction) else {
            throw TorahProviderError.staleSource
        }
        if requested.providerID == "otzaria" {
            let before = try OtzariaCorpusProvenance.decode(rawProviderPayload: requested.rawProviderPayload)
            let after = try OtzariaCorpusProvenance.decode(rawProviderPayload: resolved.document.rawProviderPayload)
            let encoder = JSONEncoder()
            encoder.outputFormatting = [.sortedKeys]
            guard try encoder.encode(before.attribution) == encoder.encode(after.attribution) else {
                throw TorahProviderError.staleSource
            }
        }
        return TorahSourceTransfer(segment: segment, document: resolved.document)
    }

    private static func same(_ lhs: String?, _ rhs: String?) -> Bool {
        switch (lhs, rhs) {
        case (nil, nil): true
        case let (lhs?, rhs?): lhs.utf8.elementsEqual(rhs.utf8)
        default: false
        }
    }
}
