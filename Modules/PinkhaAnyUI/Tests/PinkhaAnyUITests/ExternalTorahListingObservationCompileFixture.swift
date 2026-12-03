import PinkhaAnyEngine
import PinkhaAnyIntegration
import PinkhaAnyUI

// Ordinary-import compile fixture only; no runtime, fabricated session,
// private authority or conditional capability override is constructed.
func externalSessionTorahListingObservationCompileFixture(
    associations: AnySessionTorahAssociationRepository,
    objectID: String, spaceID: String, stream: AnyStreamSession,
    receive: @escaping @Sendable (AnyTorahAssociationListingObservation) async throws -> Void
) async throws {
    try await associations.observeTaggedAssociations(objectId: objectID, spaceId: spaceID,
        streamSession: stream, onChange: receive)
}
