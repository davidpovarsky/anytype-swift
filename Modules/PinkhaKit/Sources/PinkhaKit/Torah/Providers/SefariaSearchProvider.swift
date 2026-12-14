import CryptoKit
import Foundation
import TorahInspectorCore

/// Exact original Sefaria version metadata. The legacy language bucket is not
/// converted into a language family. actualLanguage is an optional observation
/// checked by callers that captured it, not a new persistent edition key.
public struct SefariaTextEdition: Sendable, Decodable {
    public let language: String
    public let title: String
    public let family: String?
    public let actualLanguage: String?

    public init(language: String, title: String, family: String?, actualLanguage: String? = nil) {
        self.language = language
        self.title = title
        self.family = family
        self.actualLanguage = actualLanguage
    }

    /// The stored source identity uses the original three-field edition tuple.
    /// actualLanguage is an observation, never part of that persistent identity.
    public init(from decoder: Decoder) throws {
        let fields = try decoder.container(keyedBy: CodingKeys.self)
        self.init(language: try fields.decode(String.self, forKey: .language),
                  title: try fields.decode(String.self, forKey: .title),
                  family: try fields.decodeIfPresent(String.self, forKey: .family))
    }

    private enum CodingKeys: String, CodingKey { case language, title, family }

    func validate() throws {
        guard Self.isIdentity(language, limit: 64), Self.isIdentity(title, limit: 2_048),
              let family, Self.isIdentity(family, limit: 128),
              !family.contains("|"), !title.contains("|"),
              actualLanguage.map({ Self.isIdentity($0, limit: 64) }) ?? true else {
            throw TorahProviderError.staleSource
        }
    }

    static func isIdentity(_ value: String, limit: Int = 4_096) -> Bool {
        !value.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
            && value.utf8.count <= limit
            && !value.unicodeScalars.contains(where: CharacterSet.controlCharacters.contains)
    }

    func matches(_ metadata: [String: Any]) -> Bool {
        guard let actualTitle = metadata["versionTitle"] as? String,
              let actualBucket = metadata["language"] as? String,
              let actualFamily = metadata["languageFamilyName"] as? String,
              let family,
              actualTitle.utf8.elementsEqual(title.utf8),
              actualBucket.utf8.elementsEqual(language.utf8),
              actualFamily.utf8.elementsEqual(family.utf8) else { return false }
        if let actualLanguage {
            guard let returned = metadata["actualLanguage"] as? String,
                  returned.utf8.elementsEqual(actualLanguage.utf8) else { return false }
        }
        return true
    }
}

/// Metadata-backed search preview. Full text and its raw provenance are read
/// through SefariaTextProvider only when the user opens or cites this source.
public struct SefariaSearchResult: Sendable {
    public let canonicalRef: String
    public let sectionRef: String
    public let bookTitle: String
    public let title: String
    public let snippet: String
    public let edition: SefariaTextEdition
    public let sourceURL: URL?
}

public struct SefariaSearchPage: Sendable {
    public let results: [SefariaSearchResult]
    public let nextCursor: String?
}

/// An adapter to Sefaria's existing search-wrapper service, not a local search
/// engine. Each instance retains only a cursor identity; metadata lives inside
/// one bounded request and is never cached as ref-to-edition authority.
struct SefariaSearchProvider: Sendable {
    private let client: SefariaClient
    private let instanceID = UUID()
    private static let maximumWindow = 10_000
    private static let concurrentReferences = 4

    init(client: SefariaClient) { self.client = client }

    func search(_ request: TorahProviderSearchRequest) async throws -> SefariaSearchPage {
        try Task.checkCancellation()
        guard !request.query.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              request.query.utf8.count <= 4_096, !request.query.contains("\0"),
              (1...100).contains(request.limit) else {
            throw TorahProviderError.invalidRequest("Invalid Sefaria search request.")
        }
        let queryDigest = Data(SHA256.hash(data: Data(request.query.utf8)))
        let offset = try offset(for: request, queryDigest: queryDigest)
        let size = min(request.limit, Self.maximumWindow - offset)
        let body = SearchBody(query: request.query, start: offset, size: size)
        let (data, response) = try await client.postSearch(body: JSONEncoder().encode(body))
        try SefariaJSON.requireSuccess(response, operation: "full-text search")
        let page: SearchResponse
        do { page = try JSONDecoder().decode(SearchResponse.self, from: data) }
        catch { throw Self.invalidResponse }
        try Task.checkCancellation()
        guard !page.timedOut, page.shards.failed == 0,
              page.hits.hits.count <= size,
              page.hits.total.value >= offset + page.hits.hits.count || page.hits.hits.isEmpty else {
            throw Self.invalidResponse
        }

        // Preserve the service order. Data keys deliberately avoid Swift String
        // canonical-equivalence equality for source/edition identity.
        var hits: [SearchHit] = []
        var seenHits = Set<HitIdentity>()
        var references: [String] = []
        var seenReferences = Set<Data>()
        for hit in page.hits.hits {
            try Task.checkCancellation()
            try hit.validate()
            let identity = HitIdentity(ref: Data(hit.source.ref.utf8),
                version: Data(hit.source.version.utf8), language: Data(hit.source.lang.utf8))
            guard seenHits.insert(identity).inserted else { continue }
            hits.append(hit)
            if seenReferences.insert(identity.ref).inserted { references.append(hit.source.ref) }
        }
        let metadata = try await resolveReferences(references, hits: hits)
        var results: [SefariaSearchResult] = []
        for hit in hits {
            try Task.checkCancellation()
            guard let resolved = metadata[Data(hit.source.ref.utf8)] else { throw Self.invalidResponse }
            let matching = resolved.versions.filter {
                $0.versionTitle.utf8.elementsEqual(hit.source.version.utf8)
                    && $0.language.utf8.elementsEqual(hit.source.lang.utf8)
            }
            // A title/direction bucket can never select a default family or
            // arbitrarily choose between multiple real version records.
            guard matching.count == 1, let version = matching.first,
                  version.title.utf8.elementsEqual(resolved.reference.indexTitle.utf8),
                  let family = version.languageFamilyName,
                  let actualLanguage = version.actualLanguage,
                  SefariaTextEdition.isIdentity(actualLanguage, limit: 64),
                  version.direction == (hit.source.lang == "he" ? "rtl" : "ltr") else {
                throw TorahProviderError.invalidResponse("Sefaria did not identify one exact search edition.")
            }
            let edition = SefariaTextEdition(language: version.language, title: version.versionTitle,
                family: family, actualLanguage: actualLanguage)
            try edition.validate()
            let sourceURL: URL?
            if let urlRef = resolved.reference.urlRef,
               SefariaTextEdition.isIdentity(urlRef) {
                // url_ref and direction both come from the original APIs; the
                // client retains its configured origin and encodes each value.
                sourceURL = try client.makeURL(pathSegments: [urlRef], query: [
                    URLQueryItem(name: version.direction == "rtl" ? "vhe" : "ven",
                        value: family + "|" + version.versionTitle)
                ])
            } else { sourceURL = nil }
            results.append(.init(canonicalRef: resolved.reference.normalized,
                sectionRef: resolved.sectionRef, bookTitle: resolved.reference.indexTitle,
                title: resolved.reference.hebrew ?? resolved.reference.normalized,
                snippet: SefariaJSONText.preview(from: hit.highlight?["naive_lemmatizer"]) ?? "",
                edition: edition, sourceURL: sourceURL))
        }
        // Offset follows raw service hits, including duplicates. Deduplicating a
        // preview must not repeat a page or skip the next original offset.
        let nextOffset = offset + page.hits.hits.count
        let nextCursor: String?
        if page.hits.hits.count == size, nextOffset < min(page.hits.total.value, Self.maximumWindow) {
            let cursor = Cursor(version: 1, instanceID: instanceID, queryDigest: queryDigest,
                limit: request.limit, offset: nextOffset)
            nextCursor = try JSONEncoder().encode(cursor).base64EncodedString()
        } else { nextCursor = nil }
        try Task.checkCancellation()
        return .init(results: results, nextCursor: nextCursor)
    }

    private func offset(for request: TorahProviderSearchRequest, queryDigest: Data) throws -> Int {
        guard let value = request.cursor else { return 0 }
        guard !value.isEmpty, value.utf8.count <= 2_048,
              let data = Data(base64Encoded: value),
              let cursor = try? JSONDecoder().decode(Cursor.self, from: data),
              cursor.version == 1, cursor.instanceID == instanceID,
              cursor.queryDigest == queryDigest, cursor.limit == request.limit,
              cursor.offset > 0, cursor.offset < Self.maximumWindow else {
            throw TorahProviderError.invalidRequest("The Sefaria search cursor does not match this request.")
        }
        return cursor.offset
    }

    private func resolveReferences(_ references: [String], hits: [SearchHit]) async throws -> [Data: ResolvedSearchReference] {
        let lookups = references.map { reference in
            ReferenceLookup(reference: reference, editions: hits.filter {
                $0.source.ref.utf8.elementsEqual(reference.utf8)
            }.map(\.source))
        }
        return try await withThrowingTaskGroup(of: ResolvedSearchReference.self) { group in
            var next = 0
            while next < min(lookups.count, Self.concurrentReferences) {
                let lookup = lookups[next]
                next += 1
                group.addTask { try await self.resolveReference(lookup) }
            }
            var result: [Data: ResolvedSearchReference] = [:]
            for try await resolved in group {
                try Task.checkCancellation()
                result[Data(resolved.reference.normalized.utf8)] = resolved
                if next < lookups.count {
                    let lookup = lookups[next]
                    next += 1
                    group.addTask { try await self.resolveReference(lookup) }
                }
            }
            return result
        }
    }

    private func resolveReference(_ lookup: ReferenceLookup) async throws -> ResolvedSearchReference {
        try Task.checkCancellation()
        let reference = lookup.reference
        async let refCall = client.get(pathSegments: ["api", "ref", reference],
            maximumResponseBytes: 262_144)
        async let versionsCall = client.get(pathSegments: ["api", "texts", "versions", reference],
            maximumResponseBytes: 2_097_152)
        let ((refData, refResponse), (versionData, versionResponse)) = try await (refCall, versionsCall)
        try Task.checkCancellation()
        try SefariaJSON.requireSuccess(refResponse, operation: "search reference metadata")
        try SefariaJSON.requireSuccess(versionResponse, operation: "search version metadata")
        let metadata: ReferenceMetadata
        let versions: [VersionMetadata]
        do {
            metadata = try JSONDecoder().decode(ReferenceMetadata.self, from: refData)
            versions = try JSONDecoder().decode([VersionMetadata].self, from: versionData)
        } catch { throw Self.invalidResponse }
        guard metadata.isRef,
              metadata.normalized.utf8.elementsEqual(reference.utf8),
              ["JaggedArrayNode", "DictionaryEntryNode"].contains(metadata.nodeType),
              (1...32).contains(metadata.depth),
              metadata.startIndexes.count == metadata.depth,
              metadata.endIndexes == metadata.startIndexes,
              metadata.startIndexes.allSatisfy({ $0 > 0 }),
              SefariaTextEdition.isIdentity(metadata.indexTitle),
              metadata.hebrew.map({ SefariaTextEdition.isIdentity($0) }) ?? true,
              metadata.navigation.shortestPathToRoot.count <= 64,
              metadata.navigation.shortestPathToRoot.allSatisfy({ SefariaTextEdition.isIdentity($0) }),
              let sectionRef = metadata.navigation.shortestPathToRoot.last,
              !sectionRef.utf8.elementsEqual(reference.utf8),
              versions.count <= 512 else { throw Self.invalidResponse }
        // RefView publishes all_context_refs(False, True) in reverse order.
        // For the verified exact segment above, its last ancestor is the real
        // section_ref. No colon/daf parsing or guessed title is performed here.
        // Retain only editions actually requested by this page. A book's other
        // version records are discarded before returning from the child task.
        let selected = try lookup.editions.map { requested in
            try Task.checkCancellation()
            let matching = versions.filter {
                $0.versionTitle.utf8.elementsEqual(requested.version.utf8)
                    && $0.language.utf8.elementsEqual(requested.lang.utf8)
            }
            guard matching.count == 1, let version = matching.first else {
                throw TorahProviderError.invalidResponse("Sefaria did not identify one exact search edition.")
            }
            return version
        }
        return .init(reference: metadata, sectionRef: sectionRef, versions: selected)
    }

    private static var invalidResponse: TorahProviderError {
        .invalidResponse("Sefaria returned incomplete or inconsistent search metadata.")
    }

    private struct Cursor: Codable {
        let version: Int
        let instanceID: UUID
        let queryDigest: Data
        let limit: Int
        let offset: Int
    }

    private struct HitIdentity: Hashable {
        let ref: Data
        let version: Data
        let language: Data
    }

    private struct SearchBody: Encodable {
        let query: String
        let start: Int
        let size: Int
        let type = "text"
        let field = "naive_lemmatizer"
        let source_proj = ["ref", "version", "lang"]
        let slop = 10
        let filters: [String] = []
        let filter_fields: [String] = []
        let aggs: [String] = []
        let sort_method = "score"
        let sort_fields = ["pagesheetrank"]
        let sort_reverse = false
        let sort_score_missing = 0.04
    }

    private struct SearchResponse: Decodable {
        let timedOut: Bool
        let shards: Shards
        let hits: Hits
        enum CodingKeys: String, CodingKey {
            case timedOut = "timed_out", shards = "_shards", hits
        }
        struct Shards: Decodable { let failed: Int }
        struct Hits: Decodable {
            let total: Total
            let hits: [SearchHit]
        }
        struct Total: Decodable {
            let value: Int
            init(from decoder: any Decoder) throws {
                let container = try decoder.singleValueContainer()
                if let count = try? container.decode(Int.self), count >= 0 {
                    value = count
                    return
                }
                let object = try container.decode(Object.self)
                guard object.value >= 0, ["eq", "gte"].contains(object.relation) else {
                    throw SefariaSearchProvider.invalidResponse
                }
                value = object.value
            }
            private struct Object: Decodable { let value: Int; let relation: String }
        }
    }

    private struct SearchHit: Decodable, Sendable {
        let source: Source
        let highlight: [String: [String]]?
        enum CodingKeys: String, CodingKey { case source = "_source", highlight }
        struct Source: Decodable, Sendable {
            let ref: String
            let version: String
            let lang: String
        }
        func validate() throws {
            guard SefariaTextEdition.isIdentity(source.ref),
                  SefariaTextEdition.isIdentity(source.version, limit: 2_048),
                  ["he", "en"].contains(source.lang),
                  (highlight?.count ?? 0) <= 8,
                  highlight?.values.allSatisfy({ fragments in
                      fragments.count <= 16 && fragments.allSatisfy({ $0.utf8.count <= 16_384 })
                  }) ?? true else { throw SefariaSearchProvider.invalidResponse }
        }
    }

    private struct ResolvedSearchReference: Sendable {
        let reference: ReferenceMetadata
        let sectionRef: String
        let versions: [VersionMetadata]
    }

    private struct ReferenceLookup: Sendable {
        let reference: String
        let editions: [SearchHit.Source]
    }

    private struct ReferenceMetadata: Decodable, Sendable {
        let isRef: Bool
        let normalized: String
        let hebrew: String?
        let urlRef: String?
        let indexTitle: String
        let nodeType: String
        let depth: Int
        let startIndexes: [Int]
        let endIndexes: [Int]
        let navigation: Navigation
        enum CodingKeys: String, CodingKey {
            case isRef = "is_ref", normalized, hebrew, urlRef = "url_ref"
            case indexTitle = "index_title", nodeType = "node_type", depth
            case startIndexes = "start_indexes", endIndexes = "end_indexes"
            case navigation = "navigation_refs"
        }
        struct Navigation: Decodable, Sendable {
            let shortestPathToRoot: [String]
            enum CodingKeys: String, CodingKey { case shortestPathToRoot = "shortest_path_to_root" }
        }
    }

    private struct VersionMetadata: Decodable, Sendable {
        let title: String
        let versionTitle: String
        let language: String
        let actualLanguage: String?
        let languageFamilyName: String?
        let direction: String?
    }
}
