import Foundation
import Services

/// The original object creation returned, but no successful Home result followed.
/// The object must qualify for the requested Space before setting Home is attempted.
/// This is retained response information, not a durable outcome or permission to retry.
struct HomepageCreationFailure: LocalizedError {
    let spaceId: String
    let createdObject: ObjectDetails
    let underlyingError: any Error

    var errorDescription: String? { underlyingError.localizedDescription }
}

protocol HomepagePickerServiceProtocol: Sendable {
    /// Sets homepage to an existing value (widgets or object ID). No object creation.
    func setHomepage(spaceId: String, homepage: SpaceHomepage) async throws

    /// Creates the homepage object (if needed) and sets it as homepage.
    /// Throws HomepageCreationFailure when the returned object does not qualify
    /// for this Space or the original setHomepage call threw. Creation errors are
    /// propagated unchanged.
    func createHomepage(spaceId: String, option: HomepagePickerOption) async throws -> HomepageValue
}
