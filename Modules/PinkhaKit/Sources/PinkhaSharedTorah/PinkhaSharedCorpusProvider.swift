import Foundation
import OtzariaSharedCorpus
import PinkhaKit
import TorahInspectorCore

/// Legacy workspace facade over the same original reader/Core registrations
/// consumed by common tools. Book-name suggestions are catalog metadata only;
/// full-text search remains the original Zayit provider's separate capability.
struct PinkhaSharedCorpusProvider: ReferenceProvider, TextProvider, RelationshipProvider, TorahHierarchyProvider {
    let providerID = "otzaria"
    let prepared: PinkhaPreparedTorahSources
    let registry: TorahInspectorCore.TorahProviderRegistry

    func suggestReferences(query: String, limit: Int) async throws -> [ReferenceCandidate] {
        guard (1...200).contains(limit), query.utf8.count <= 4_096 else { throw TorahError.invalidReference }
        let reader = try await prepared.reader()
        let catalog = try await reader.catalog()
        let query = query.trimmingCharacters(in: .whitespacesAndNewlines)
        return catalog.books.lazy.filter {
            query.isEmpty || $0.metadata.title.localizedStandardContains(query)
        }.prefix(limit).map { .init(id: $0.stableBookID, label: $0.metadata.title) }
    }

    func resolveReference(_ input: String) async throws -> ResolvedReference {
        let input = input.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !input.isEmpty, input.utf8.count <= 4_096 else { throw TorahError.invalidReference }
        let reader = try await prepared.reader()
        if (try? OtzariaCorpusAddress(reference: input)) != nil {
            let resolved = try await registry.read(.init(reference: input), providerID: providerID)
            return reference(source: resolved.source, label: resolved.document.hebrewRef ?? input,
                payload: resolved.document.rawProviderPayload)
        }
        let catalog = try await reader.catalog()
        let matches = catalog.books.filter {
            $0.stableBookID.utf8.elementsEqual(input.utf8) || $0.metadata.title.utf8.elementsEqual(input.utf8)
        }
        guard matches.count == 1, let book = matches.first else { throw TorahError.invalidReference }
        let contents = try await reader.tableOfContents(book)
        // Use an actual TOC line. The original reader verifies a zero beginning
        // when no TOC exists; it rejects a missing row rather than advancing it.
        let beginning = contents.entries.compactMap(\.lineIndex).min() ?? 0
        let read = try await reader.read(book, startingAtLineIndex: beginning, limit: 100)
        return reference(source: read.source, label: read.lines.first?.heRef ?? book.metadata.title,
            payload: try OtzariaCorpusProvenance(read: read).encodedPayload())
    }

    func fetchText(reference: String, request: TorahTextRequest) async throws -> TorahTextDocument {
        _ = try await prepared.reader()
        return try await registry.read(.init(reference: reference, textRequest: request), providerID: providerID).document
    }

    func links(for reference: String) async throws -> [TorahLinkedSource] {
        _ = try await prepared.reader()
        let resolved = try await registry.read(.init(reference: reference), providerID: providerID)
        return try await registry.links(for: resolved.source)
    }

    func topics(for reference: String) async throws -> [TorahLinkedTopic] {
        throw TorahProviderError.capabilityUnavailable(providerID)
    }

    func fetchHierarchy() async throws -> TorahSourceHierarchy {
        let reader = try await prepared.reader()
        let catalog = try await reader.catalog()
        var books: [Int: String] = [:]
        for book in catalog.books {
            guard books.updateValue(book.stableBookID, forKey: book.id) == nil else {
                throw TorahError.malformedResponse
            }
        }
        func project(_ original: OtzariaLibraryNode) -> TorahSourceNode {
            let children = (original.children ?? []).map(project)
            let key = original.book.flatMap { books[$0.id] }
            return .init(id: original.id, labelHe: original.title, canonicalKey: key, children: children,
                descendantLeafCount: key == nil ? children.reduce(0) { $0 + $1.descendantLeafCount } : 1,
                hasDirectLeaves: key != nil)
        }
        return .init(roots: catalog.nodes.map(project), providerID: providerID)
    }

    private func reference(source: TorahSourceReference, label: String, payload: String) -> ResolvedReference {
        return .init(canonical: source.canonicalRef, labelHe: label, payload: payload,
            nodeType: "JaggedArrayNode", depth: 1, startIndexes: source.startLine.map { [$0] } ?? [],
            endIndexes: source.endLine.map { [$0] } ?? [], firstAvailableSectionRef: source.sectionRef)
    }
}
