import Foundation
import TorahInspectorCore

public struct SefariaTextProvider: TextProvider {
    public let providerID = "sefaria"
    private let client: SefariaClient
    private let searchProvider: SefariaSearchProvider

    public init(client: SefariaClient = SefariaClient()) {
        self.client = client
        self.searchProvider = SefariaSearchProvider(client: client)
    }

    public func fetchText(
        reference: String,
        request: TorahTextRequest = TorahTextRequest()
    ) async throws -> TorahTextDocument {
        try await fetchDocument(reference: reference, request: request, exactEdition: nil)
    }

    /// Reopens a metadata-backed search hit or an existing exact source. Unlike
    /// the legacy reader, this path never asks for a fallback source version.
    public func fetchText(reference: String, exactEdition: SefariaTextEdition) async throws -> TorahTextDocument {
        try exactEdition.validate()
        guard let family = exactEdition.family else { throw TorahProviderError.staleSource }
        return try await fetchDocument(reference: reference,
            request: .init(language: family + "|" + exactEdition.title, fillInMissingSegments: false),
            exactEdition: exactEdition)
    }

    /// Uses the same retained client and cursor scope as this text provider.
    public func search(_ request: TorahProviderSearchRequest) async throws -> SefariaSearchPage {
        try await searchProvider.search(request)
    }

    private func fetchDocument(reference: String, request: TorahTextRequest,
                               exactEdition: SefariaTextEdition?) async throws -> TorahTextDocument {
        try Task.checkCancellation()
        async let metadataCall = client.get(pathSegments: ["api", "ref", reference],
            maximumResponseBytes: exactEdition == nil ? Int.max : 262_144)
        async let requestedTextCall = fetchPayload(
            reference: reference,
            version: request.language,
            fillInMissingSegments: request.fillInMissingSegments,
            maximumResponseBytes: exactEdition == nil ? Int.max : 4_194_304
        )

        let ((metadataData, metadataResponse), requestedText) = try await (metadataCall, requestedTextCall)
        if metadataResponse.statusCode == 404 { throw TorahError.invalidReference }
        try SefariaJSON.requireSuccess(metadataResponse, operation: "reference metadata")
        guard let metadata = try SefariaJSON.object(from: metadataData) as? [String: Any] else {
            throw TorahError.malformedResponse
        }
        guard metadata["is_ref"] as? Bool == true else { throw TorahError.invalidReference }

        var selectedText = requestedText
        if exactEdition == nil, !Self.hasUsableVersion(requestedText.root), request.language.lowercased() != "source" {
            selectedText = try await fetchPayload(
                reference: reference,
                version: "source",
                fillInMissingSegments: request.fillInMissingSegments
            )
        }
        try Task.checkCancellation()
        if let exactEdition {
            // Strict reads already carry a canonical provider reference. Ref
            // metadata supplies the decoder's segment indexes/navigation, so it
            // must describe the same request and index as the returned v3 text.
            // The legacy alias-normalizing path deliberately does not use this
            // gate. No reference or index name is parsed or reconstructed here.
            guard let normalized = metadata["normalized"] as? String,
                  normalized.utf8.elementsEqual(reference.utf8),
                  let returnedReference = selectedText.root["ref"] as? String,
                  returnedReference.utf8.elementsEqual(normalized.utf8),
                  let metadataIndex = metadata["index_title"] as? String,
                  SefariaTextEdition.isIdentity(metadataIndex),
                  let returnedIndex = (selectedText.root["indexTitle"] as? String)
                    ?? (selectedText.root["book"] as? String),
                  returnedIndex.utf8.elementsEqual(metadataIndex.utf8),
                  let versions = selectedText.root["versions"] as? [[String: Any]],
                  versions.count == 1, let version = versions.first,
                  exactEdition.matches(version),
                  selectedText.root["warnings"] == nil
                    || (selectedText.root["warnings"] as? [Any])?.isEmpty == true else {
                throw TorahProviderError.staleSource
            }
        }
        return try Self.decode(
            requestedReference: reference,
            root: selectedText.root,
            metadata: metadata
        )
    }

    private func fetchPayload(
        reference: String,
        version: String,
        fillInMissingSegments: Bool,
        maximumResponseBytes: Int = Int.max
    ) async throws -> (root: [String: Any], payload: String) {
        let (data, response) = try await client.get(
            pathSegments: ["api", "v3", "texts", reference],
            query: [
                URLQueryItem(name: "version", value: version),
                URLQueryItem(name: "fill_in_missing_segments", value: fillInMissingSegments ? "1" : "0"),
                URLQueryItem(name: "return_format", value: "text_only")
            ],
            maximumResponseBytes: maximumResponseBytes
        )
        try SefariaJSON.requireSuccess(response, operation: "text request")
        guard let root = try SefariaJSON.object(from: data) as? [String: Any] else {
            throw TorahError.malformedResponse
        }
        return (root, SefariaJSON.payload(root))
    }

    static func hasUsableVersion(_ root: [String: Any]) -> Bool {
        guard let versions = root["versions"] as? [[String: Any]] else { return false }
        return versions.contains { version in
            segmentTexts(version["text"]).contains {
                !$0.text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
            }
        }
    }

    static func decode(
        requestedReference: String,
        root: [String: Any],
        metadata: [String: Any]
    ) throws -> TorahTextDocument {
        guard let canonical = SefariaJSON.string(root, keys: ["ref", "sectionRef"]),
              let sectionRef = SefariaJSON.string(root, keys: ["sectionRef", "ref"])
        else { throw TorahError.malformedResponse }

        guard let versions = root["versions"] as? [[String: Any]] else {
            if root["versions"] == nil { throw TorahError.noText }
            throw TorahError.malformedResponse
        }
        guard let versionObject = versions.first(where: { version in
            segmentTexts(version["text"]).contains {
                !$0.text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
            }
        }) else { throw TorahError.noText }

        guard let versionTitle = SefariaJSON.string(versionObject, keys: ["versionTitle"]),
              let language = SefariaJSON.string(versionObject, keys: ["language", "actualLanguage"])
        else { throw TorahError.malformedResponse }

        let texts = segmentTexts(versionObject["text"]).filter {
            !$0.text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
        }
        guard !texts.isEmpty else { throw TorahError.noText }

        let startIndexes = metadata["start_indexes"] as? [Int] ?? []
        let endIndexes = metadata["end_indexes"] as? [Int] ?? []
        let depth = metadata["depth"] as? Int
        let hasSegmentIndex = depth.map { startIndexes.count >= $0 } == true
        let isExactSegment = texts.count == 1
            && hasSegmentIndex
            && (endIndexes.isEmpty || startIndexes == endIndexes)
        let startOrdinal = hasSegmentIndex ? (startIndexes.last ?? 0) : 1
        guard startOrdinal > 0 else { throw TorahError.malformedResponse }
        let hebrewSectionRef = SefariaJSON.string(root, keys: ["heSectionRef"])

        if let depth,
           startIndexes.count >= depth,
           endIndexes.count >= depth,
           startIndexes.dropLast() != endIndexes.dropLast() {
            // Texts V3 does not provide an exact ref for each flattened item in
            // a cross-section range. Refuse to invent identities across a
            // boundary; callers can request each returned section explicitly.
            throw TorahError.malformedResponse
        }

        let segments = texts.map { entry -> TorahTextSegment in
            let ordinal = startOrdinal + entry.offset
            // `start_indexes` is documented as already 1-based. Exact segment
            // requests retain the provider's canonical ref verbatim. For a
            // section or same-section range, the provider-returned section ref
            // plus the documented numeric ordinal is the conservative identity.
            let segmentRef = isExactSegment ? canonical : "\(sectionRef):\(ordinal)"
            return TorahTextSegment(
                canonicalRef: segmentRef,
                hebrewRef: isExactSegment
                    ? SefariaJSON.string(root, keys: ["heRef"])
                    : localizedSegmentReference(
                        sectionRef: sectionRef,
                        hebrewSectionRef: hebrewSectionRef,
                        ordinal: ordinal,
                        depth: depth
                    ),
                text: entry.text,
                ordinal: ordinal
            )
        }

        let navigation = metadata["navigation_refs"] as? [String: Any] ?? [:]
        return TorahTextDocument(
            providerID: "sefaria",
            requestedRef: requestedReference,
            canonicalRef: canonical,
            hebrewRef: SefariaJSON.string(root, keys: ["heRef"]),
            sectionRef: sectionRef,
            hebrewSectionRef: hebrewSectionRef,
            segments: segments,
            previousSectionRef: SefariaJSON.string(navigation, keys: ["prev_section_ref"]),
            nextSectionRef: SefariaJSON.string(navigation, keys: ["next_section_ref"]),
            version: TorahTextVersionMetadata(
                language: language,
                actualLanguage: SefariaJSON.string(versionObject, keys: ["actualLanguage"]),
                languageFamilyName: SefariaJSON.string(versionObject, keys: ["languageFamilyName"]),
                versionTitle: versionTitle,
                versionTitleInHebrew: SefariaJSON.string(versionObject, keys: ["versionTitleInHebrew"]),
                license: SefariaJSON.string(versionObject, keys: ["license"]),
                direction: SefariaJSON.string(versionObject, keys: ["direction"])
            ),
            rawProviderPayload: SefariaJSON.payload(root)
        )
    }

    private static func segmentTexts(_ value: Any?) -> [(offset: Int, text: String)] {
        if let text = value as? String {
            return [(0, SefariaDisplayText.fullSegment(text))]
        }
        guard let values = value as? [Any] else { return [] }

        var flattened: [(offset: Int, text: String)] = []
        for value in values {
            if let text = value as? String {
                flattened.append((flattened.count, SefariaDisplayText.fullSegment(text)))
            } else {
                for nested in segmentTexts(value) {
                    flattened.append((flattened.count, nested.text))
                }
            }
        }
        return flattened
    }

    /// Constructs a provider-backed Hebrew segment label only for a simple
    /// two-level numeric section. Daf notation, ranges and deeper schemas are
    /// deliberately left unresolved instead of fabricating a Hebrew identity.
    static func localizedSegmentReference(
        sectionRef: String,
        hebrewSectionRef: String?,
        ordinal: Int,
        depth: Int?
    ) -> String? {
        guard depth == 2,
              let hebrewSectionRef,
              !hebrewSectionRef.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty,
              !sectionRef.contains(":"),
              !sectionRef.contains("-"),
              let lastToken = sectionRef.split(separator: " ").last,
              Int(lastToken) != nil,
              let numeral = hebrewNumeral(ordinal) else { return nil }
        return "\(hebrewSectionRef):\(numeral)"
    }

    static func hebrewNumeral(_ value: Int) -> String? {
        guard (1...999).contains(value) else { return nil }
        var remainder = value
        var letters = ""
        for (amount, letter) in [
            (400, "ת"), (300, "ש"), (200, "ר"), (100, "ק"),
            (90, "צ"), (80, "פ"), (70, "ע"), (60, "ס"),
            (50, "נ"), (40, "מ"), (30, "ל"), (20, "כ")
        ] {
            while remainder >= amount {
                letters += letter
                remainder -= amount
            }
        }
        if remainder == 15 {
            letters += "טו"
            remainder = 0
        } else if remainder == 16 {
            letters += "טז"
            remainder = 0
        }
        for (amount, letter) in [
            (10, "י"), (9, "ט"), (8, "ח"), (7, "ז"), (6, "ו"),
            (5, "ה"), (4, "ד"), (3, "ג"), (2, "ב"), (1, "א")
        ] where remainder >= amount {
            letters += letter
            remainder -= amount
        }

        guard letters.count > 1 else { return letters + "׳" }
        let finalIndex = letters.index(before: letters.endIndex)
        return String(letters[..<finalIndex]) + "״" + String(letters[finalIndex...])
    }
}
