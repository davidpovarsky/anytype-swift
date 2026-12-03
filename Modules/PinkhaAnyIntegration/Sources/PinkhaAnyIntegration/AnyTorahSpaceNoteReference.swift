import Foundation
import PinkhaKit
import PinkhaAnyEngine

/// One admitted original T5 target plus its complete native carrier observation.
/// Structural effects are never converted to canonical association records or
/// canonical mutation IDs. This is transient read data, not a second index.
public struct AnyTorahSpaceNoteReference: Sendable {
    public let document: TorahSpaceNoteCandidate
    public let sourceIdentity: TorahNoteSourceIdentity
    public let nativeListing: AnyTorahAssociationListing?
    public let structuralQuotes: [AnyTorahStructuralQuoteAssociation]
    let canonicalReference: TorahSpaceNoteReference?

    init(canonical: TorahSpaceNoteReference) {
        document = canonical.document; sourceIdentity = canonical.sourceIdentity
        nativeListing = nil; structuralQuotes = []; canonicalReference = canonical
    }

    init(document: TorahSpaceNoteCandidate, sourceIdentity: TorahNoteSourceIdentity,
         listing: AnyTorahAssociationListing, canonical: TorahSpaceNoteReference?,
         structuralQuotes: [AnyTorahStructuralQuoteAssociation]) {
        self.document = document; self.sourceIdentity = sourceIdentity
        nativeListing = listing; canonicalReference = canonical
        self.structuralQuotes = structuralQuotes
    }

    public var id: String {
        if let canonicalReference { return canonicalReference.id }
        return TorahSpaceNoteReference.idPrefix
            + [document.spaceID, document.objectID, document.blockID ?? ""]
                .map { "\($0.utf8.count):\($0)" }.joined(separator: "|")
    }

    /// Canonical records only; structural source bytes/proof stay in the
    /// original tagged listing and structuralQuotes, never in this array.
    public var sourceAssociations: [TorahAssociationItem] {
        canonicalReference?.sourceAssociations ?? []
    }

    public var isUnversioned: Bool {
        // The original Pinkha quote payload carries no stable edition/profile
        // identity. Do not upgrade it to the Inspector's current edition.
        !structuralQuotes.isEmpty || (canonicalReference?.isUnversioned ?? true)
    }

    public var canUnlink: Bool {
        guard let canonicalReference, canonicalReference.canUnlink else { return false }
        return nativeListing?.entries.contains {
            if case .documentStructuralQuoteV1 = $0 { return true }
            return false
        } != true
    }
}
