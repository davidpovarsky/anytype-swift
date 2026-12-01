import Services
import DeepLinks

/// Complete explicit service set for the CURRENT original EditorPage renderer.
/// The regular Heart assembly keeps its existing Container providers. An
/// injected renderer does not resolve those providers during initialization.
/// Supplying this set does not grant Any or Heart account authority; every
/// adapter must retain its own original owner/permission checks.
@MainActor
struct EditorPageServiceDependencies {
    let networkID: @MainActor () -> String
    let audioSessionService: any AudioSessionServiceProtocol
    let blockService: any BlockServiceProtocol
    let blockTableService: any BlockTableServiceProtocol
    let bookmarkService: any BookmarkServiceProtocol
    let defaultObjectCreationService: any DefaultObjectCreationServiceProtocol
    let detailsService: any DetailsServiceProtocol
    let destinationDocument: @MainActor (String, String) throws -> any BaseDocumentProtocol
    let fileActionsService: any FileActionsServiceProtocol
    let keyboardInsertedBlocksStorage: any KeyboardInsertedBlocksStorageProtocol
    let legacyNavigationContext: any NavigationContextProtocol
    let legacySetObjectCreationSettingsCoordinator: any SetObjectCreationSettingsCoordinatorProtocol
    let legacyTemplatesCoordinator: any TemplatesCoordinatorProtocol
    let legacyToastPresenter: any ToastPresenterProtocol
    let objectActionsService: any ObjectActionsServiceProtocol
    let objectDateByTimestampService: any ObjectDateByTimestampServiceProtocol
    let objectHeaderUploadingService: (any ObjectHeaderUploadingServiceProtocol)?
    let objectTypeProvider: (any ObjectTypeProviderProtocol)?
    let participantsStorage: (any ParticipantsStorageProtocol)?
    let pasteboardBlockDocumentService: (any PasteboardBlockDocumentServiceProtocol)?
    let pasteboardBlockService: (any PasteboardBlockServiceProtocol)?
    let publishedUrlBuilder: (any PublishedUrlBuilderProtocol)?
    let publishingService: any PublishingServiceProtocol
    let searchService: any SearchServiceProtocol
    let templatesService: any TemplatesServiceProtocol
    let templatesSubscription: (any TemplatesSubscriptionServiceProtocol)?
    let textServiceHandler: any TextServiceProtocol
    let typesService: any TypesServiceProtocol
    let quickCaptureTypeSuggestionService: (any QuickCaptureTypeSuggestionServiceProtocol)?
    let mentionObjectsService: any MentionObjectsServiceProtocol
    let spaceViewsStorage: (any SpaceViewsStorageProtocol)?
    let presentation: EditorPreparedPresentation
    let localEvents: any EditorLocalEventPublishing
    let localTextDrafts: (any EditorLocalTextDraftReceiving)?
    let blockPublicationLifetime: EditorDocumentWriteLifetime
    let permitsEmptyBlockIdentityFork: Bool
    let permitsBlockCreation: Bool
    let textRowObjectLinks: EditorTextRowObjectLinkServices?
    var literalCodeTextInput: (any EditorLiteralCodeTextInput)? = nil
}

/// An explicit prepared code-input route. The ordinary original editor leaves
/// it absent and keeps its existing attributed-text behavior.
@MainActor
protocol EditorLiteralCodeTextInput: AnyObject {
    func configuration(blockID: String, handler: any BlockActionHandlerProtocol)
        -> CodeBlockContentConfiguration.PreparedLiteralText
}

/// Qualified original object-link routing is separate from ordinary web links.
/// A managed projection supplies nil until those native identities and routes
/// have their own accepted adapter.
@MainActor
struct EditorTextRowObjectLinkServices {
    let helper: any LinkToSearchHelperProtocol
    let deepLinkParser: any DeepLinkParserProtocol
    let universalLinkParser: any UniversalLinkParserProtocol
}
