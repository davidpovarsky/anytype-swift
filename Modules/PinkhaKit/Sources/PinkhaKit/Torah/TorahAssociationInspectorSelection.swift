import Foundation
import TorahInspectorCore

/// Restore the original source selection from native association data. Stored
/// provenance selects the requested address; the original registry still owns
/// live source validation, permissions and the actual read.
public enum TorahAssociationInspectorSelection {
    public static func resolve(_ item: TorahAssociationItem) throws -> TorahInspectorSelection {
        guard item.kind == .ref, !item.canonicalKey.isEmpty,
              !item.canonicalKey.hasPrefix("anytype-note:") else {
            throw TorahAssociationRepositoryError.malformedCanonicalData
        }
        let display = TorahReferenceDisplayMetadata(english: item.labelEn, hebrew: item.labelHe)
        if let identity = try TorahNoteSourceIdentity.recorded(in: item) {
            guard identity.originalSource.indexValue == TorahDerivedQueryProjection.identity(item) else {
                throw TorahAssociationRepositoryError.malformedCanonicalData
            }
            if let source = identity.persistentSource {
                // Core's initializer preserves the actual address and edition;
                // never synthesize a section/first-line address for exact data.
                return TorahInspectorSelection(source: source, displayMetadata: display)
            }
        }
        let canonical = item.canonicalKey
        let explicitSection = item.customMetadata?["sectionRef"]?
            .trimmingCharacters(in: .whitespacesAndNewlines)
        if item.providerID == "sefaria", TorahReferenceUtil.isSegmentRef(canonical) {
            let section = if let explicitSection, !explicitSection.isEmpty {
                explicitSection
            } else {
                TorahReferenceUtil.sectionRef(from: canonical)
            }
            return TorahInspectorSelection(providerID: item.providerID, canonicalRef: section,
                preferredSegmentRef: canonical, scope: .segment, displayMetadata: display)
        }
        return TorahInspectorSelection(providerID: item.providerID, canonicalRef: canonical,
                                       scope: .section, displayMetadata: display)
    }
}
