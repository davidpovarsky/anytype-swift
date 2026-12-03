import Foundation
import PinkhaKit
import TorahInspectorCore

enum PinkhaSefariaRegistration {
    // Preserve the canonical three-field bytes already emitted by the other
    // app adapters. Sefaria keys versions by index/direction/versionTitle;
    // actualLanguage is classification metadata, not a new edition identity.
    private struct Edition: Codable {
        let language: String
        let title: String
        let family: String?
    }

    static func make(texts: SefariaTextProvider, relationships: SefariaRelationshipProvider,
                     baseURL: URL) -> TorahProviderRegistration {
        .init(descriptor: .init(id: "sefaria", displayName: "Sefaria", connectivity: .online,
            capabilities: [.text, .links, .commentaries, .topics, .search],
            attribution: .init(title: "Sefaria", sourceURL: baseURL)),
            read: { request in
                let document: TorahTextDocument
                if let expected = request.expectedSource ?? request.sourceContext {
                    guard expected.providerID.utf8.elementsEqual("sefaria".utf8),
                          expected.editionID.utf8.count <= 4_096,
                          let edition = try? JSONDecoder().decode(Edition.self,
                            from: Data(expected.editionID.utf8)) else {
                        throw TorahProviderError.staleSource
                    }
                    document = try await texts.fetchText(reference: request.reference,
                        exactEdition: .init(language: edition.language, title: edition.title, family: edition.family))
                } else {
                    document = try await texts.fetchText(reference: request.reference, request: request.textRequest)
                }
                let source = try source(for: document)
                guard request.expectedSource == nil || request.expectedSource == source else {
                    throw TorahProviderError.staleSource
                }
                return .init(source: source, document: document)
            }, links: { source in
                try await relationships.links(for: source.canonicalRef)
            }, topics: { source in
                try await relationships.topics(for: source.canonicalRef)
            }, search: { request in
                let page = try await texts.search(request)
                let hits = try page.results.map { result in
                    try Task.checkCancellation()
                    return TorahSearchHit(searchProviderID: "sefaria",
                        source: try source(book: result.bookTitle, language: result.edition.language,
                            title: result.edition.title, family: result.edition.family,
                            canonicalRef: result.canonicalRef, sectionRef: result.sectionRef),
                        title: result.title, snippet: result.snippet, sourceURL: result.sourceURL,
                        editionDisplayName: result.edition.title)
                }
                return .init(hits: hits, nextCursor: page.nextCursor)
            })
    }

    /// Read identity only from the ORIGINAL provider response and decoded
    /// edition. Missing book metadata refuses identity; no colon/title guessing.
    static func source(for document: TorahTextDocument) throws -> TorahSourceReference {
        guard document.providerID.utf8.elementsEqual("sefaria".utf8),
              let data = document.rawProviderPayload.data(using: .utf8),
              let root = try JSONSerialization.jsonObject(with: data) as? [String: Any],
              let book = (root["indexTitle"] as? String) ?? (root["book"] as? String),
              !book.isEmpty, !document.version.versionTitle.isEmpty else {
            throw TorahProviderError.invalidResponse("The original source did not return a canonical book and edition identity.")
        }
        return try source(book: book, language: document.version.language, title: document.version.versionTitle,
            family: document.version.languageFamilyName,
            canonicalRef: document.canonicalRef, sectionRef: document.sectionRef)
    }

    /// These identity fields are defined by the original Texts v3 response:
    /// https://developers.sefaria.org/reference/get-v3-texts
    /// A transfer without one unambiguous original edition fails closed.
    static func source(for transfer: TorahSourceTransfer) throws -> TorahSourceReference {
        guard transfer.providerID == "sefaria", transfer.rawProviderPayload.utf8.count <= 262_144,
              let data = transfer.rawProviderPayload.data(using: .utf8),
              let root = try JSONSerialization.jsonObject(with: data) as? [String: Any],
              let book = (root["indexTitle"] as? String) ?? (root["book"] as? String),
              let title = transfer.versionTitle, !title.isEmpty,
              let versions = root["versions"] as? [[String: Any]] else {
            throw TorahProviderError.staleSource
        }
        let matching = versions.filter { ($0["versionTitle"] as? String)?.utf8.elementsEqual(title.utf8) == true }
        guard matching.count == 1, let version = matching.first,
              let language = (version["language"] as? String) ?? (version["actualLanguage"] as? String) else {
            throw TorahProviderError.staleSource
        }
        return try source(book: book, language: language, title: title,
            family: version["languageFamilyName"] as? String,
            canonicalRef: transfer.canonicalRef, sectionRef: transfer.sectionRef)
    }

    private static func source(book: String, language: String, title: String, family: String?,
                               canonicalRef: String, sectionRef: String?) throws -> TorahSourceReference {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        let bytes = try encoder.encode(Edition(language: language, title: title, family: family))
        guard let edition = String(data: bytes, encoding: .utf8) else { throw TorahError.malformedResponse }
        let source = TorahSourceReference(providerID: "sefaria", stableBookID: book,
            editionID: edition, canonicalRef: canonicalRef, sectionRef: sectionRef)
        try source.validate()
        return source
    }
}
