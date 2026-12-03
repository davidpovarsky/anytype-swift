import Foundation
import TorahInspectorCore

/// Persistent note identity, distinct from a mounted Inspector/cache identity.
/// Exact identities reuse Core's original generation-independent association.
/// Unversioned identities deliberately retain the original T5 matching policy.
public struct TorahNoteSourceIdentity: Hashable, Sendable {
    public static let metadataKey = "torahNoteSource"
    public static let noteObjectIDKey = "anytypeNoteObjectId"
    public static let legacySelectionIDKey = "torahSelectionId"

    private enum Value: Hashable, Sendable {
        case exact(TorahSourceAssociation)
        case unversioned(T5SourceIdentity)
    }
    private let value: Value

    public init(source: TorahSourceReference) throws {
        try source.validate()
        value = .exact(source.stableAssociation)
    }

    public init(unversionedProviderID: String, canonicalReference: String) throws {
        guard [unversionedProviderID, canonicalReference].allSatisfy({
            !$0.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
                && $0.utf8.count <= 4_096 && !$0.contains("\0")
        }) else { throw TorahAssociationRepositoryError.malformedCanonicalData }
        value = .unversioned(.init(providerID: unversionedProviderID, canonicalReference: canonicalReference))
    }

    /// The original host resolver must read the selected relationship reference
    /// through its same registry. A containing section is never relabelled here.
    public static func capturing(selection: TorahInspectorSelection,
                                 resolvedSource: TorahSourceReference?) throws -> Self {
        guard selection.requiresExactSource else {
            return try .init(unversionedProviderID: selection.providerID,
                             canonicalReference: selection.relationshipRef)
        }
        guard let actual = resolvedSource else {
            throw TorahProviderError.capabilityUnavailable(selection.providerID)
        }
        try actual.validate()
        guard equal(actual.providerID, selection.providerID),
              equal(actual.canonicalRef, selection.relationshipRef) else { throw TorahProviderError.staleSource }
        for witness in [selection.expectedSource, selection.sourceContext].compactMap({ $0 }) {
            try witness.validate()
            let exactAddress = selection.expectedSource == witness
                && equal(witness.canonicalRef, selection.relationshipRef)
            let comparable = TorahSourceReference(providerID: actual.providerID,
                stableBookID: actual.stableBookID, editionID: actual.editionID, profileID: actual.profileID,
                generationID: witness.generationID == nil ? nil : actual.generationID,
                canonicalRef: exactAddress ? actual.canonicalRef : witness.canonicalRef,
                sectionRef: exactAddress ? actual.sectionRef : witness.sectionRef,
                startLine: exactAddress ? actual.startLine : witness.startLine,
                endLine: exactAddress ? actual.endLine : witness.endLine)
            guard comparable == witness else { throw TorahProviderError.staleSource }
        }
        return try .init(source: actual)
    }

    /// The persisted exact address deliberately has no installation generation.
    /// Reopening must resolve this same book/edition/profile through the original
    /// live registry; the stored identity is not current read authority.
    public var persistentSource: TorahSourceReference? {
        guard case .exact(let source) = value else { return nil }
        return TorahSourceReference(providerID: source.providerID, stableBookID: source.stableBookID,
            editionID: source.editionID, profileID: source.profileID,
            canonicalRef: source.canonicalRef, sectionRef: source.sectionRef,
            startLine: source.startLine, endLine: source.endLine)
    }

    public var isUnversioned: Bool {
        if case .unversioned = value { return true }
        return false
    }

    /// This remains a coarse original index/backlink, never exact-edition authority.
    public var originalSource: T5SourceIdentity {
        switch value {
        case .exact(let source): .init(providerID: source.providerID, canonicalReference: source.canonicalRef)
        case .unversioned(let source): source
        }
    }

    public var providerID: String {
        switch value {
        case .exact(let source): source.providerID
        case .unversioned(let source): source.providerID
        }
    }

    public func encodedMetadata() throws -> String {
        let payload: Payload
        switch value {
        case .exact(let source): payload = .init(version: 1, kind: "exact", source: source)
        case .unversioned(let source):
            payload = .init(version: 1, kind: "unversioned", providerID: source.providerID,
                            canonicalReference: source.canonicalReference)
        }
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys, .withoutEscapingSlashes]
        return String(decoding: try encoder.encode(payload), as: UTF8.self)
    }

    /// A present but unsupported/malformed payload can never become a legacy match.
    public static func recorded(in item: TorahAssociationItem) throws -> Self? {
        guard let encoded = item.customMetadata?[metadataKey] else { return nil }
        guard !encoded.isEmpty, encoded.utf8.count <= 65_536,
              let payload = try? JSONDecoder().decode(Payload.self, from: Data(encoded.utf8)),
              payload.version == 1 else { throw TorahAssociationRepositoryError.malformedCanonicalData }
        let identity: Self
        switch payload.kind {
        case "exact":
            guard let source = payload.source, payload.providerID == nil,
                  payload.canonicalReference == nil else { throw TorahAssociationRepositoryError.malformedCanonicalData }
            let reference = TorahSourceReference(providerID: source.providerID,
                stableBookID: source.stableBookID, editionID: source.editionID, profileID: source.profileID,
                canonicalRef: source.canonicalRef, sectionRef: source.sectionRef,
                startLine: source.startLine, endLine: source.endLine)
            do { identity = try .init(source: reference) }
            catch { throw TorahAssociationRepositoryError.malformedCanonicalData }
        case "unversioned":
            guard payload.source == nil, let providerID = payload.providerID,
                  let reference = payload.canonicalReference else { throw TorahAssociationRepositoryError.malformedCanonicalData }
            identity = try .init(unversionedProviderID: providerID, canonicalReference: reference)
        default: throw TorahAssociationRepositoryError.malformedCanonicalData
        }
        guard equal(item.providerID, identity.providerID) else {
            throw TorahAssociationRepositoryError.malformedCanonicalData
        }
        return identity
    }

    /// Limits the native reads to actual note-origin links in this document.
    public func admitsOriginCandidate(_ item: TorahAssociationItem) throws -> Bool {
        guard try Self.noteObjectID(in: item) != nil else { return false }
        if let stored = try Self.recorded(in: item) {
            return stored.isUnversioned
                ? stored.originalSource == originalSource
                : stored == self
        }
        guard item.customMetadata?[Self.legacySelectionIDKey]?.isEmpty == false else { return false }
        return item.providerID.precomposedStringWithCanonicalMapping == originalSource.providerID
    }

    /// Old origin metadata supplies only a note ID/UI ID. Its real note-side T5
    /// link is required; no UI-ID parsing or current-edition upgrade is allowed.
    public func match(origin: TorahAssociationItem,
                      noteAssociations: [TorahAssociationItem]) throws -> TorahNoteSourceMatch? {
        guard try admitsOriginCandidate(origin), let noteID = try Self.noteObjectID(in: origin) else { return nil }
        let recorded = try Self.recorded(in: origin)
        let unversioned = recorded?.isUnversioned ?? true
        var sourceItems: [TorahAssociationItem] = []
        for item in noteAssociations where originalSource.matches(item) {
            let stored = try Self.recorded(in: item)
            if unversioned {
                if stored == nil || (stored?.isUnversioned == true && stored?.originalSource == originalSource) {
                    sourceItems.append(item)
                }
            } else if stored == self { sourceItems.append(item) }
        }
        guard !unversioned || !sourceItems.isEmpty else { return nil }
        return .init(origin: origin, noteObjectID: noteID, sourceAssociations: sourceItems,
                     isUnversioned: unversioned)
    }

    /// Creation retries reuse an already-correct original link without replacing
    /// user metadata. A coarse T5 deduplication collision cannot upgrade an edition.
    public func hasCompatibleSourceLink(in items: [TorahAssociationItem]) throws -> Bool {
        let matching = items.filter(originalSource.matches)
        for item in matching {
            let stored = try Self.recorded(in: item)
            guard stored == self || (isUnversioned && stored == nil) else {
                throw TorahAssociationRepositoryError.writeConflict("The note source identity changed")
            }
        }
        return !matching.isEmpty
    }

    public static func noteObjectID(in item: TorahAssociationItem) throws -> String? {
        guard let noteID = item.customMetadata?[noteObjectIDKey] else { return nil }
        guard !noteID.isEmpty, !noteID.contains("\0"), item.kind == .ref, item.role == .context,
              equal(item.externalID, noteID), equal(item.canonicalKey, "anytype-note:" + noteID) else {
            throw TorahAssociationRepositoryError.malformedCanonicalData
        }
        return noteID
    }

    private static func equal(_ a: String, _ b: String) -> Bool { a.utf8.elementsEqual(b.utf8) }
    private struct Payload: Codable {
        let version: Int
        let kind: String
        var source: TorahSourceAssociation? = nil
        var providerID: String? = nil
        var canonicalReference: String? = nil
    }
}

/// Captured native association IDs for one admitted unlink. Retrying an admitted
/// operation may finish after its own source link was removed; it cannot broaden
/// into another link added later, or replace a changed original record.
public struct TorahNoteSourceMatch: Sendable {
    public let origin: TorahAssociationItem
    public let noteObjectID: String
    public let sourceAssociations: [TorahAssociationItem]
    public let isUnversioned: Bool

    public func validateOrigin(_ current: TorahAssociationItem) throws {
        guard current == origin,
              try TorahNoteSourceIdentity.noteObjectID(in: current) == noteObjectID else {
            throw TorahAssociationRepositoryError.writeConflict("The note origin association changed")
        }
        // In particular, do not let String canonical equivalence erase a change
        // to exact edition metadata while evaluating the native record snapshot.
        guard try TorahNoteSourceIdentity.recorded(in: current) == TorahNoteSourceIdentity.recorded(in: origin) else {
            throw TorahAssociationRepositoryError.writeConflict("The note source identity changed")
        }
    }

    public func remainingSourceAssociations(in current: [TorahAssociationItem]) throws -> [TorahAssociationItem] {
        try sourceAssociations.compactMap { captured in
            let matches = current.filter { $0.id == captured.id }
            guard matches.count <= 1 else { throw TorahAssociationRepositoryError.malformedCanonicalData }
            guard let item = matches.first else { return nil }
            guard item == captured,
                  try TorahNoteSourceIdentity.recorded(in: item) == TorahNoteSourceIdentity.recorded(in: captured) else {
                throw TorahAssociationRepositoryError.writeConflict("The note source association changed")
            }
            return item
        }
    }
}
