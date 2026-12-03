import Foundation
import UIKit
import Factory
import PinkhaHanlinUI

/// Stateless builder; no default/global account, scene, object, permission or writable catalog.
@MainActor
final class PinkhaHanlinPresentationBuilder {
    nonisolated init() {}

    /// The authenticated composition supplies the original canonical store and
    /// exact lease revoker; no shared directory/principal is guessed here.
    func make(presenter: UIViewController, routeOwner: SpaceHubCoordinatorViewModel,
              conversationID: UUID, locale: Locale = .autoupdatingCurrent,
              persistenceFactory: PinkhaHanlinConversationPersistence.Factory?) throws -> PinkhaHanlinChatPresentation {
        try PinkhaHanlinExternalReadExclusion.requireLocalPresentationAllowed(presenter)
        return try PinkhaHanlinChatPresentation(presenter: presenter, routeOwner: routeOwner,
            conversationID: conversationID, locale: locale, persistenceFactory: persistenceFactory)
    }

    func make(presenter: UIViewController, routeOwner: SpaceHubCoordinatorViewModel,
              conversationID: UUID, locale: Locale = .autoupdatingCurrent) throws -> PinkhaHanlinChatPresentation {
        try PinkhaHanlinExternalReadExclusion.requireLocalPresentationAllowed(presenter)
        return try PinkhaHanlinChatPresentation(presenter: presenter, routeOwner: routeOwner,
            conversationID: conversationID, locale: locale)
    }
}

extension Container {
    var pinkhaHanlinPresentationBuilder: Factory<PinkhaHanlinPresentationBuilder> {
        self { PinkhaHanlinPresentationBuilder() }
    }
}
