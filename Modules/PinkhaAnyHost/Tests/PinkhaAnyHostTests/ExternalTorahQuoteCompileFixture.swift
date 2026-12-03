import Foundation
import PinkhaAnyEngine
import PinkhaAnyIntegration
import PinkhaAnyHost

// Ordinary-import compilation only. No lease, network request, journal or
// native writer is created by compiling these unused consumer functions.
private func externalTorahQuoteCapture(
    read: AnyStructuralRead, objectID: String, blockID: String, selection: NSRange,
    placement: AnyTorahQuotePlacement, quote: Data, direction: AnyWritingDirection,
    source: AnyTorahQuoteSourceCapture, operationID: String
) throws -> AnyTorahQuoteInsertionCapture {
    try .init(read: read, objectID: objectID, selectedBlockID: blockID,
        selection: selection, placement: placement, quoteUTF8: quote,
        direction: direction, source: source, operationID: operationID)
}

private func externalTorahQuoteReader(
    client: AnyHTTPClient, session: AnyApplicationSession, binding: AnyNativeAccountRunBinding,
    authorize: @escaping @Sendable () async throws -> Void
) throws -> AnyHostTorahQuoteAssociationReader {
    try .init(client: client, session: session, binding: binding, authorize: authorize)
}

private func externalTorahTaggedListing(
    repository: AnyTorahAssociationRepository, objectID: String, spaceID: String
) async throws -> AnyTorahAssociationListing {
    try await repository.associationListing(objectID: objectID, spaceID: spaceID)
}
