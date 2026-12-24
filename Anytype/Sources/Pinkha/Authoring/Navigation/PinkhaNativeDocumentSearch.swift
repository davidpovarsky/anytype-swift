import Foundation
import Services
import PinkhaKit

/// Searches the text of the open stock document as it is on screen. Heart's indexed
/// search is meant for finding documents: it returns one best excerpt for each object,
/// so a word that appears several times in a document showed only once.
@MainActor
enum PinkhaNativeDocumentSearch {
    enum Failure: LocalizedError {
        case unavailable, invalidQuery

        var errorDescription: String? {
            switch self {
            case .unavailable:
                PinkhaHeartAuthoringStrings.text("Document search is unavailable for the current document's engine.")
            case .invalidQuery:
                PinkhaHeartAuthoringStrings.text("Enter text to search.")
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

    static func search(query: String, document: any BaseDocumentProtocol,
                       context: PinkhaNativeBlockNavigation.Context) async throws -> Response {
        guard supports(document) else { throw Failure.unavailable }
        guard query.contains(where: { !$0.isWhitespace }) else { throw Failure.invalidQuery }
        _ = try context.validate()
        guard context.document === document else { throw PinkhaNativeBlockNavigationError.staleContext }
        let blocks = try textBlocks(rootID: document.objectId, container: document.infoContainer,
            showsDescription: document.details?.featuredRelations
                .contains(BundledPropertyKey.description.rawValue) == true)
        let candidates = try await PinkhaDocumentTextSearch.candidates(for: query, in: blocks)
        _ = try context.validate()
        return Response(candidates: candidates, liveTextBlockIDs: Set(blocks.map(\.id)))
    }

    /// Every document has a description block; the editor shows it only when it is featured.
    static func textBlocks(rootID: String, container: any InfoContainerProtocol,
                           showsDescription: Bool) throws -> [PinkhaDocumentTextSearch.Block] {
        try PinkhaNativeBlockTraversal(rootID: rootID, container: container).orderedBlocks.compactMap { block in
            guard case .text(let content) = block.content,
                  showsDescription || content.contentType != .description else { return nil }
            return .init(id: block.id, text: content.text)
        }
    }
}
