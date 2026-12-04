import Foundation
import Factory
import Services
import PinkhaKit

/// A bounded consumer of the original stock document's native indexed search.
/// It does not search managed Any documents through Heart or create a local index.
@MainActor
enum PinkhaNativeDocumentSearch {
    enum Failure: LocalizedError {
        case unavailable, unavailableReadAuthority, invalidQuery, unexpectedResult

        var errorDescription: String? {
            switch self {
            case .unavailable:
                PinkhaAuthoringStrings.text(
                    "חיפוש במסמך אינו זמין במנוע של המסמך הנוכחי.",
                    "Document search is unavailable for the current document's engine.")
            case .unavailableReadAuthority:
                PinkhaAuthoringStrings.text(
                    "הרשאת הקריאה של העורך אינה זמינה. פתח מחדש את המסמך.",
                    "The editor's read authority is unavailable. Reopen the document.")
            case .invalidQuery:
                PinkhaAuthoringStrings.text("הזן טקסט לחיפוש.", "Enter text to search.")
            case .unexpectedResult:
                PinkhaAuthoringStrings.text(
                    "לא ניתן לאמת את תוצאות החיפוש עבור המסמך הזה. נסה לרענן.",
                    "The search results could not be verified for this document. Try refreshing.")
            }
        }
    }

    struct Response: Sendable {
        let candidates: [PinkhaDocumentSearchState.Candidate]
        let liveTextBlockIDs: Set<String>
    }

    static func supports(_ document: any BaseDocumentProtocol) -> Bool {
        document is BaseDocument
    }

    static func request(spaceID: String, objectID: String, query: String) throws -> SearchRequest {
        guard !spaceID.isEmpty, !objectID.isEmpty else {
            throw PinkhaNativeBlockNavigationError.staleContext
        }
        guard query.contains(where: { !$0.isWhitespace }) else { throw Failure.invalidQuery }
        return SearchRequest(spaceId: spaceID,
            filters: [SearchHelper.includeIdsFilter([objectID]), SearchHelper.spaceIdFilter(spaceID),
                      SearchHelper.isDeletedFilter(isDeleted: false)],
            sorts: [], fullText: query, keys: [], offset: 0, limit: 1)
    }

    static func search(query: String, document: any BaseDocumentProtocol,
                       context: PinkhaNativeBlockNavigation.Context) async throws -> Response {
        guard supports(document) else { throw Failure.unavailable }
        let editor = try context.validate()
        guard context.document === document else { throw PinkhaNativeBlockNavigationError.staleContext }
        guard let nativeOwner = editor.viewModel?.pinkhaOriginalWriteOwner else {
            throw Failure.unavailableReadAuthority
        }
        try nativeOwner.validateDocument(document)
        let nativeRequest = try request(spaceID: document.spaceId, objectID: document.objectId, query: query)
        let objectID = document.objectId
        let operation: @MainActor @Sendable () async throws -> Response = {
            _ = try context.validate()
            try nativeOwner.validateDocument(document)
            let results = try await Container.shared.searchWithMetaMiddleService().search(data: nativeRequest)
            _ = try context.validate()
            guard context.document === document,
                  document.spaceId.utf8.elementsEqual(nativeRequest.spaceId.utf8),
                  document.objectId.utf8.elementsEqual(objectID.utf8),
                  results.count <= 1 else { throw Failure.unexpectedResult }
            for result in results {
                guard result.objectDetails.id.utf8.elementsEqual(objectID.utf8),
                      result.objectDetails.spaceId.utf8.elementsEqual(nativeRequest.spaceId.utf8),
                      result.objectDetails.isDeleted != true else { throw Failure.unexpectedResult }
            }
            let blocks = try PinkhaNativeBlockTraversal(rootID: document.objectId,
                container: document.infoContainer).orderedBlocks
            let liveIDs = Set(blocks.compactMap { block -> String? in
                guard case .text = block.content else { return nil }
                return block.id
            })
            _ = try context.validate()
            return Response(candidates: candidates(from: results.flatMap(\.meta)), liveTextBlockIDs: liveIDs)
        }
        let response = try await nativeOwner.performRead(
            contextId: objectID, spaceId: nativeRequest.spaceId,
            rpcNames: ["ObjectSearchWithMeta"], operation: operation)
        _ = try context.validate()
        return response
    }

    /// Original Meta.highlightRanges uses UTF-16, not Swift Character offsets.
    /// The presentation state validates bounds and surrogate boundaries separately.
    static func candidates(from metadata: [SearchMeta]) -> [PinkhaDocumentSearchState.Candidate] {
        metadata.compactMap { item in
            guard !item.blockID.isEmpty, !item.highlight.isEmpty else { return nil }
            let ranges = item.highlightRanges.compactMap { range -> NSRange? in
                let start = Int(range.from), end = Int(range.to)
                guard start >= 0, end > start else { return nil }
                return NSRange(location: start, length: end - start)
            }
            return .init(blockID: item.blockID, excerpt: item.highlight, highlights: ranges)
        }
    }
}
