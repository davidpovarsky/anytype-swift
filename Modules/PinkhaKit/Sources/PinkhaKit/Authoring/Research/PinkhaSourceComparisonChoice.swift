import Foundation

/// A read-only choice over an existing capture. Labels never become source
/// identity, and a missing edition title never triggers a replacement read.
public struct PinkhaSourceComparisonChoice: Identifiable, Sendable {
    public let id: UUID
    public let referenceTitle: String
    public let canonicalReference: String
    public let providerID: String
    public let versionTitle: String?
    public let excerpt: String?
    public let license: String?
    public let group: String?

    public init(source: PinkhaCollectedSource, locale: Locale) {
        id = source.id
        referenceTitle = source.title(prefersHebrew: TorahAssociationDisplayFormatter.prefersHebrew(locale))
        canonicalReference = source.association.canonicalKey
        providerID = source.association.providerID
        versionTitle = Self.nonempty(source.excerpt?.versionTitle)
        excerpt = Self.nonempty(source.excerpt?.text)
        license = Self.nonempty(source.excerpt?.license)
        group = Self.nonempty(source.group)
    }

    /// Preserve native basket order and every capture UUID, including two
    /// editions or two excerpts of the same canonical source.
    public static func matching(_ sources: [PinkhaCollectedSource],
                                query: String, locale: Locale) -> [Self] {
        let terms = query.split(whereSeparator: { $0.isWhitespace }).map(String.init)
        let hebrew = TorahAssociationDisplayFormatter.prefersHebrew(locale)
        return sources.compactMap { source in
            let choice = Self(source: source, locale: locale)
            guard !terms.isEmpty else { return choice }
            let fields = [choice.referenceTitle, source.title(prefersHebrew: !hebrew),
                          choice.canonicalReference, source.association.labelHe,
                          source.association.labelEn ?? "", choice.providerID,
                          choice.versionTitle ?? "", choice.excerpt ?? "", choice.group ?? ""]
            return terms.allSatisfy { term in
                fields.contains { $0.range(of: term, options: [.caseInsensitive, .diacriticInsensitive]) != nil }
            } ? choice : nil
        }
    }

    private static func nonempty(_ value: String?) -> String? {
        guard let value, !value.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty else { return nil }
        return value
    }
}
