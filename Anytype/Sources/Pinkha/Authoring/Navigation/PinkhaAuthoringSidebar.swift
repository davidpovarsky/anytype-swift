import Foundation
import SwiftUI
import Combine
import PinkhaKit
import Services

@MainActor
final class PinkhaAuthoringSidebarModel: ObservableObject {
    @Published private(set) var rows: [PinkhaDocumentOutline.Row] = []
    @Published private(set) var activeHeadingID: String?
    @Published private(set) var error: String?
    @Published private(set) var nativeChapters: [String: Bool] = [:]
    @Published private(set) var headingMoveReview: HeadingMoveReview?
    @Published private(set) var headingParagraphReview: HeadingParagraphReview?
    @Published private(set) var headingHierarchyReview: HeadingHierarchyReview?
    @Published private(set) var headingDestinationReview: HeadingDestinationReview?

    /// A chapter of an ordinary document: where it can go, with its text.
    @Published private(set) var chapterMoveReview: ChapterMoveReview?

    @MainActor
    struct ChapterMoveReview {
        struct Option: Identifiable {
            let placement: PinkhaNativeHeadingChapter.Placement
            let move: PinkhaNativeHeadingChapter.Move
            var id: PinkhaNativeHeadingChapter.Placement { placement }
        }
        let id = UUID()
        let headingID: String
        let title: String
        let hasText: Bool
        /// Empty for the up/down panel; otherwise the headings to choose from.
        var choices: [PinkhaNativeHeadingChapter.Choice] = []
        var target: PinkhaNativeHeadingChapter.Choice?
        var options: [Option]
        let context: PinkhaNativeBlockNavigation.Context
    }

    @MainActor
    struct HeadingDestinationReview {
        let id = UUID()
        let catalog: PinkhaNativeHeadingDestination.Catalog
        let context: PinkhaNativeBlockNavigation.Context
        let target: PinkhaNativeHeadingDestination.Choice?
        let requests: [PinkhaNativeHeadingDestination.Request]
    }


    @MainActor
    struct HeadingHierarchyReview {
        let id = UUID()
        let title: String
        let requests: [PinkhaNativeHeadingHierarchy.Request]
        let context: PinkhaNativeBlockNavigation.Context
    }

    @MainActor
    struct HeadingParagraphReview {
        let title: String
        let request: PinkhaNativeHeadingParagraphInsertion.Request
        let context: PinkhaNativeBlockNavigation.Context
        var id: UUID { request.id }
    }

    @MainActor
    struct HeadingMoveReview {
        let id = UUID()
        let title: String
        let snapshots: [PinkhaNativeHeadingMove.Snapshot]
        let context: PinkhaNativeBlockNavigation.Context
    }
    @Published private(set) var tasks: [PinkhaNativeSidebarItems.TaskItem] = []
    @Published private(set) var attachments: [PinkhaNativeSidebarItems.AttachmentItem] = []
    @Published private(set) var links: [PinkhaNativeSidebarItems.LinkItem] = []
    @Published private(set) var linkOccurrencesReview: LinkOccurrencesReview?

    @MainActor
    final class LinkOccurrencesReview {
        var value: PinkhaDocumentLinkOccurrences.Review
        let context: PinkhaNativeBlockNavigation.Context

        init(value: PinkhaDocumentLinkOccurrences.Review, context: PinkhaNativeBlockNavigation.Context) {
            self.value = value; self.context = context
        }
    }

    @Published private(set) var sectionLinkReview: SectionLinkReview?
    private(set) var sectionLinkVisit = UUID()

    @MainActor
    final class SectionLinkReview {
        var value: PinkhaDocumentSectionLinkReview
        let context: PinkhaNativeBlockNavigation.Context
        let presentation: UUID
        let visit: UUID

        init(value: PinkhaDocumentSectionLinkReview, context: PinkhaNativeBlockNavigation.Context,
             presentation: UUID, visit: UUID) {
            self.value = value; self.context = context
            self.presentation = presentation; self.visit = visit
        }
    }

    @Published private(set) var searchState = PinkhaDocumentSearchState()
    @Published private(set) var searchFailure: String?
    @Published private(set) var sectionSearch = PinkhaDocumentSectionSearch()
    private(set) var documentSearchVisit = UUID()
    @Published private(set) var sourceLocations = PinkhaDocumentSourceLocations.LoadState()
    @Published private(set) var sourceRefreshFailure: String?
    @Published private var sourceRefreshVisit = UUID()
    private var sourceRefreshAttempt: UUID?
    private var sourceRefreshTask: Task<Void, Never>?
    @Published private(set) var sourceLocationFailure: String?
    @Published private(set) var outlineKeyboardVisit = UUID()
    @Published private(set) var outlineQuery = ""
    @Published private(set) var outlineFilter = PinkhaDocumentOutlineFilter(outline: nil, query: "")
    @Published private(set) var filteredOutlineScrollAnchorID: String?
    @Published private(set) var outlineFocus = PinkhaDocumentOutlineFocus()
    @Published private(set) var sectionContents = PinkhaDocumentSectionContents()
    private(set) var sidebarPresentationID = UUID()
    private(set) var libraryPresentationID = UUID()
    @Published var state: PinkhaSidebarState {
        willSet {
            if newValue.isPresented != state.isPresented { sidebarPresentationID = UUID() }
            if newValue.page != state.page || newValue.documentFacet != state.documentFacet
                || newValue.isPresented != state.isPresented {
                retireSourceRefresh()
                retireDocumentSearchPresentation(resetScope: newValue.page != .document || !newValue.isPresented)
                retireSectionLinkReview()
                retireOutlineKeyboardVisit()
            }
            if newValue.page != state.page || (!state.isPresented && newValue.isPresented) {
                libraryPresentationID = UUID()
            }
            if newValue.page != state.page || newValue.documentFacet != state.documentFacet {
                cancelLinkOccurrencesReview()
                retireOutlinePresentation()
                if newValue.page != .document { retireSectionContents() }
                else { sectionContents.retirePresentation() }
            }
        }
        didSet { if state != oldValue { persist() } }
    }

    private let document: any BaseDocumentProtocol
    private let linkOccurrencesAccountID: String
    private let linkOccurrencesWindowID: String
    private let linkOccurrencesSessionID = UUID()
    private var linkOccurrencesGeneration = UUID()
    private let preferences: UserDefaults
    private let preferenceKey: String?
    private let jump: (String) -> Void
    private let isCurrent: () -> Bool
    private let canNavigate: (String) -> Bool
    private let makeSearchContext: (@MainActor () throws -> PinkhaNativeBlockNavigation.Context)?
    private var searchTask: Task<Void, Never>?
    private var sourceLocationsTask: Task<Void, Never>?
    private var loadedSourceLocations: PinkhaNativeSourceLocations.Loaded?
    private var displayedSearchContext: PinkhaNativeBlockNavigation.Context?
    private let changeChapter: ((String, Bool) -> Void)?
    private var observing = true
    private var outline: PinkhaDocumentOutline?
    private var headingTraversal: PinkhaNativeBlockTraversal?
    private var headingMoveGeneration = UUID()
    private var headingMoveOperationEpoch = UUID()
    private var headingParagraphOperationEpoch = UUID()
    private var headingHierarchyOperationEpoch = UUID()
    private var headingDestinationOperationEpoch = UUID()
    private var orderedBlockIDs: [String] = []
    private var taskBlockIDs: Set<String> = []
    private var attachmentBlockIDs: Set<String> = []
    private var linkBlockIDs: Set<String> = []
    private var headingByBlockID: [String: String] = [:]
    private var sectionContentsInput: PinkhaDocumentSectionContents.Input?
    private var sectionTasks: [PinkhaNativeSidebarItems.TaskItem] = []
    private var sectionAttachments: [PinkhaNativeSidebarItems.AttachmentItem] = []
    private var sectionLinks: [PinkhaNativeSidebarItems.LinkItem] = []
    private var lastVisibleBlockID: String?
    private var subscriptions = Set<AnyCancellable>()

    init(document: some BaseDocumentProtocol, accountID: String, windowID: String,
         preferences: UserDefaults = .standard, isCurrent: @escaping () -> Bool = { true },
         canNavigate: @escaping (String) -> Bool = { _ in true },
         makeSearchContext: (@MainActor () throws -> PinkhaNativeBlockNavigation.Context)? = nil,
         changeChapter: ((String, Bool) -> Void)? = nil, jump: @escaping (String) -> Void) {
        self.document = document
        self.linkOccurrencesAccountID = accountID
        self.linkOccurrencesWindowID = windowID
        self.preferences = preferences
        self.jump = jump
        self.isCurrent = isCurrent
        self.canNavigate = canNavigate
        self.makeSearchContext = makeSearchContext
        self.changeChapter = changeChapter
        let key = accountID.isEmpty || windowID.isEmpty ? nil : PinkhaSidebarState.preferenceKey(accountID: accountID,
            spaceID: document.spaceId, objectID: document.objectId, windowID: windowID)
        self.preferenceKey = key
        self.state = key.flatMap { preferences.data(forKey: $0) }
            .flatMap { try? JSONDecoder().decode(PinkhaSidebarState.self, from: $0) } ?? .init()
        rebuild()
        // One native stream, no per-heading subscriptions or additional search index.
        PinkhaSidebarUpdatePublisher.coalesced(document.syncPublisher)
            .sink { [weak self] _ in
                self?.rebuild()
            }.store(in: &subscriptions)
    }


    deinit { searchTask?.cancel(); sourceLocationsTask?.cancel() }

    var supportsLibraryNavigation: Bool { observing && isCurrent() && document.isOpened }

    var supportsDocumentSearch: Bool {
        makeSearchContext != nil && PinkhaNativeDocumentSearch.supports(document)
    }

    var documentAssociationSession: TorahEditorSession? {
        guard observing, isCurrent(), document.isOpened, let makeSearchContext,
              let context = try? makeSearchContext(), context.document === document else { return nil }
        return try? PinkhaNativeDocumentAssociation.session(in: context)
    }


    /// A live, read-only context for chapter source review. Complete native
    /// order must match the ORIGINAL accepted location load exactly.
    var sectionSourceReviewContext: PinkhaDocumentSectionSourcePresentation.Context? {
        guard observing, isCurrent(), document.isOpened,
              state.page == .document, state.documentFacet == .sources,
              let outline, let session = documentAssociationSession else { return nil }
        let occurrences = PinkhaDocumentSourceOccurrencePresentation.Context(
            owner: ObjectIdentifier(session),
            scope: try? .init(spaceID: session.spaceId, objectID: session.objectId),
            locations: sourceLocations, supported: supportsSourceLocations, failure: sourceLocationFailure)
        guard let projection = occurrences.accepted,
              let input = try? PinkhaDocumentSectionSourceReview.Input(projection: projection,
                  outline: outline, orderedBlockIDs: orderedBlockIDs) else { return nil }
        return .init(owner: ObjectIdentifier(self), visit: libraryPresentationID,
                     contentVisit: sectionContents.presentationID, occurrences: occurrences, input: input)
    }

    func prepareDocumentAssociation(_ item: TorahAssociationItem) throws -> PinkhaNativeDocumentAssociation.Request {
        guard observing, isCurrent(), document.isOpened, let makeSearchContext else {
            throw PinkhaNativeDocumentAssociation.Failure.unavailable
        }
        let context = try makeSearchContext()
        guard context.document === document else { throw PinkhaNativeDocumentAssociation.Failure.unavailable }
        let request = try PinkhaNativeDocumentAssociation.Request(item: item, context: context)
        error = nil
        return request
    }

    var supportsSourceLocations: Bool { makeSearchContext != nil && document is BaseDocument }

    func cancelSourceLocations() {
        sourceLocationsTask?.cancel(); sourceLocationsTask = nil
        loadedSourceLocations = nil; sourceLocations.invalidate()
        sourceLocationFailure = nil
    }

    func loadSourceLocations(locale: Locale) {
        guard observing, isCurrent(), document.isOpened, supportsSourceLocations, let makeSearchContext else { return }
        cancelSourceLocations()
        do {
            let context = try makeSearchContext()
            guard context.document === document else { throw PinkhaNativeSourceLocations.Failure.unavailable }
            let scope = try PinkhaDocumentSourceLocations.Scope(spaceID: document.spaceId, objectID: document.objectId)
            let request = sourceLocations.begin(scope: scope)
            sourceLocationsTask = Task { @MainActor [weak self] in
                do {
                    let loaded = try await PinkhaNativeSourceLocations.load(context: context, locale: locale)
                    guard let self, self.sourceLocations.isCurrent(request) else { return }
                    guard self.observing, self.isCurrent(), self.document.isOpened else {
                        self.cancelSourceLocations(); return
                    }
                    try loaded.validate()
                    if self.sourceLocations.complete(request, projection: loaded.projection) {
                        self.loadedSourceLocations = loaded
                        self.sourceLocationsTask = nil
                    }
                } catch {
                    guard let self, self.sourceLocations.isCurrent(request) else { return }
                    self.sourceLocationsTask = nil; self.loadedSourceLocations = nil
                    if error is CancellationError || !self.observing || !self.isCurrent() {
                        self.sourceLocations.invalidate()
                    } else if self.sourceLocations.fail(request) {
                        self.sourceLocationFailure = PinkhaAuthoringMessages.message(for: error)
                    }
                }
            }
        } catch {
            sourceLocationFailure = PinkhaAuthoringMessages.message(for: error)
        }
    }

    func prepareSourceLocation(rowID: String) throws -> PinkhaNativeSourceLocations.Request {
        guard observing, isCurrent(), document.isOpened, sourceLocations.phase == .ready,
              let loadedSourceLocations, let makeSearchContext else { throw PinkhaNativeSourceLocations.Failure.changed }
        let context = try makeSearchContext()
        guard context.document === document else { throw PinkhaNativeSourceLocations.Failure.changed }
        let request = try loadedSourceLocations.request(rowID: rowID, in: context)
        error = nil
        return request
    }

    var backlinksProperty: Property.Object? {
        guard observing, isCurrent(), document.isOpened, let makeSearchContext,
              let context = try? makeSearchContext(), context.document === document else { return nil }
        return try? PinkhaNativeBacklinks.property(in: context)
    }

    func prepareBacklinks(propertyID: String) throws -> PinkhaNativeBacklinks.Request {
        guard observing, isCurrent(), document.isOpened, let makeSearchContext else {
            throw PinkhaNativeBacklinks.Failure.unavailable
        }
        let context = try makeSearchContext()
        guard context.document === document else { throw PinkhaNativeBacklinks.Failure.unavailable }
        let request = try PinkhaNativeBacklinks.Request(propertyID: propertyID, context: context)
        error = nil
        return request
    }

    func prepareLinkedDocument(_ item: PinkhaNativeSidebarItems.LinkItem) throws -> PinkhaNativeLinkedDocument.Request {
        guard observing, isCurrent(), document.isOpened, let makeSearchContext,
              links.contains(where: { $0 == item }) else { throw PinkhaNativeLinkedDocument.Failure.changed }
        let context = try makeSearchContext()
        guard context.document === document else { throw PinkhaNativeLinkedDocument.Failure.unavailable }
        let request = try PinkhaNativeLinkedDocument.Request(item: item, context: context)
        error = nil
        return request
    }

    var supportsLinkOccurrencesReview: Bool {
        observing && isCurrent() && document.isOpened && makeSearchContext != nil
    }

    func cancelLinkOccurrencesReview() {
        retireSectionLinkReview()
        // Rotate before any replacement/departure can publish new authority.
        linkOccurrencesGeneration = UUID()
        linkOccurrencesReview?.value.retire()
        if linkOccurrencesReview != nil { linkOccurrencesReview = nil }
    }

    func beginLinkOccurrencesReview() {
        cancelLinkOccurrencesReview()
        let generation = linkOccurrencesGeneration
        do {
            guard supportsLinkOccurrencesReview, let makeSearchContext else {
                throw PinkhaNativeLinkedDocument.Failure.unavailable
            }
            let context = try makeSearchContext()
            let current = try currentLinkOccurrences(in: context)
            let projection = try PinkhaDocumentLinkOccurrences.Projection(input: current.input)
            _ = try context.validate()
            guard generation == linkOccurrencesGeneration else { throw PinkhaNativeLinkedDocument.Failure.changed }
            linkOccurrencesReview = .init(value: .init(projection: projection), context: context)
            error = nil
        } catch {
            guard generation == linkOccurrencesGeneration else { return }
            self.error = PinkhaAuthoringMessages.message(for: error)
        }
    }

    func performLinkOccurrenceAction(_ action: PinkhaDocumentLinkOccurrences.Action,
                                     openLinkedDocument: ((PinkhaNativeLinkedDocument.Request) -> Void)?) {
        guard let review = linkOccurrencesReview, review.value.isCurrent(action) else { return }
        let generation = linkOccurrencesGeneration
        var currentItems: [PinkhaNativeSidebarItems.LinkItem] = []
        var currentTraversal: PinkhaNativeBlockTraversal?
        do {
            // The retained value consumes the action BEFORE the original
            // Context and complete current native snapshot are read.
            let effect = try review.value.perform(action, current: {
                guard self.linkOccurrencesReview === review,
                      generation == self.linkOccurrencesGeneration else {
                    throw PinkhaNativeLinkedDocument.Failure.changed
                }
                let current = try self.currentLinkOccurrences(in: review.context)
                currentItems = current.items; currentTraversal = current.traversal
                return current.input
            })
            guard linkOccurrencesReview === review, generation == linkOccurrencesGeneration,
                  observing, isCurrent(), state.page == .document, state.documentFacet == .links else {
                throw PinkhaNativeLinkedDocument.Failure.changed
            }
            _ = try review.context.validate()
            switch effect {
            case .selectionChanged:
                error = nil
            case .reveal(let occurrence):
                let item = try PinkhaNativeDocumentLinkOccurrences.originalItem(occurrence,
                    in: currentItems, context: review.value.projection.input.context)
                guard orderedBlockIDs.contains(where: { $0.utf8.elementsEqual(item.id.utf8) }),
                      let currentTraversal else { throw PinkhaNativeLinkedDocument.Failure.changed }
                try review.context.validate(path: currentTraversal.path(to: item.id).map(\.id))
                // Preserve the original canNavigate decision and jump handoff.
                navigate(item.id)
            case .open(let occurrence):
                guard let openLinkedDocument else { throw PinkhaNativeLinkedDocument.Failure.unavailable }
                let item = try PinkhaNativeDocumentLinkOccurrences.originalItem(occurrence,
                    in: currentItems, context: review.value.projection.input.context)
                let request = try prepareLinkedDocument(item)
                _ = try review.context.validate()
                guard linkOccurrencesReview === review, generation == linkOccurrencesGeneration else {
                    throw PinkhaNativeLinkedDocument.Failure.changed
                }
                // The existing Request owns dismissal-time/native-route checks.
                // There is no await between final validation and this handoff.
                openLinkedDocument(request)
            }
            if linkOccurrencesReview === review, generation == linkOccurrencesGeneration {
                // Publish the new cursor/action revision; never restore a
                // review that the original navigation has already dismissed.
                linkOccurrencesReview = review
            }
        } catch {
            guard linkOccurrencesReview === review, generation == linkOccurrencesGeneration else { return }
            cancelLinkOccurrencesReview()
            self.error = PinkhaAuthoringMessages.message(for: error)
        }
    }

    // Chapter review is a display adapter over the ORIGINAL complete link
    // review. A local presentation token never grants native read authority.
    func acceptsSectionLinkVisit(_ visit: UUID, presentation: UUID) -> Bool {
        guard observing, isCurrent(), document.isOpened, state.isPresented,
              state.page == .document, state.documentFacet == .links,
              visit == sectionLinkVisit, presentation == sectionContents.presentationID,
              sectionContents.projection != nil, let preferenceKey else { return false }
        return preferenceKey.utf8.elementsEqual(PinkhaSidebarState.preferenceKey(
            accountID: linkOccurrencesAccountID, spaceID: document.spaceId,
            objectID: document.objectId, windowID: linkOccurrencesWindowID).utf8)
    }

    var displayedSectionLinkReview: SectionLinkReview? {
        guard let review = sectionLinkReview,
              acceptsSectionLinkVisit(review.visit, presentation: review.presentation),
              !review.value.isRetired else { return nil }
        return review
    }

    func retireSectionLinkReview() {
        sectionLinkVisit = UUID()
        sectionLinkReview?.value.retire()
        if sectionLinkReview != nil { sectionLinkReview = nil }
    }

    func performSectionLinkAction(_ operation: PinkhaDocumentSectionLinkRenderedAction.Operation,
                                  visit: UUID, presentation: UUID,
                                  openLinkedDocument: ((PinkhaNativeLinkedDocument.Request) -> Void)?) {
        guard acceptsSectionLinkVisit(visit, presentation: presentation) else { return }
        switch operation {
        case .begin:
            beginSectionLinkReview(visit: visit, presentation: presentation)
        case .close(let reviewID):
            guard sectionLinkReview?.value.id == reviewID else { return }
            retireSectionLinkReview()
        case .perform(let action):
            performSectionLinkReviewAction(action, visit: visit, presentation: presentation,
                                           openLinkedDocument: openLinkedDocument)
        }
    }

    private func hasCurrentSectionLinkSnapshot() -> Bool {
        guard hasCurrentDocumentSearchSnapshot(), let previous = headingTraversal,
              let current = try? PinkhaNativeBlockTraversal(rootID: document.objectId,
                  container: document.infoContainer),
              current.orderedBlocks.count == previous.orderedBlocks.count else { return false }
        // Original BlockInformation equality covers its full content. Opaque
        // link destinations additionally need raw UTF8 equality before admission.
        return zip(current.orderedBlocks, previous.orderedBlocks).allSatisfy { pair in
            if case .link(let first) = pair.0.content, case .link(let second) = pair.1.content {
                return first.targetBlockID.utf8.elementsEqual(second.targetBlockID.utf8)
            }
            return true
        }
    }

    private func beginSectionLinkReview(visit: UUID, presentation: UUID) {
        guard acceptsSectionLinkVisit(visit, presentation: presentation) else { return }
        // Consume the rendered admission before sampling any original Context.
        cancelLinkOccurrencesReview()
        let admittedVisit = sectionLinkVisit
        do {
            guard hasCurrentSectionLinkSnapshot(),
                  let contents = sectionContentsInput, let headingID = sectionContents.headingID,
                  let makeSearchContext else { throw PinkhaNativeLinkedDocument.Failure.changed }
            let context = try makeSearchContext()
            let current = try currentLinkOccurrences(in: context)
            let input = try PinkhaDocumentSectionLinkReview.Input(
                links: current.input, contents: contents, headingID: headingID)
            let value = try PinkhaDocumentSectionLinkReview(input: input)
            _ = try context.validate()
            guard acceptsSectionLinkVisit(admittedVisit, presentation: presentation),
                  hasCurrentSectionLinkSnapshot() else { throw PinkhaNativeLinkedDocument.Failure.changed }
            sectionLinkReview = .init(value: value, context: context,
                presentation: presentation, visit: admittedVisit)
            error = nil
        } catch {
            guard admittedVisit == sectionLinkVisit else { return }
            retireSectionLinkReview()
            self.error = PinkhaAuthoringMessages.message(for: error)
        }
    }

    private func performSectionLinkReviewAction(_ action: PinkhaDocumentSectionLinkReview.Action,
                                               visit: UUID, presentation: UUID,
                                               openLinkedDocument: ((PinkhaNativeLinkedDocument.Request) -> Void)?) {
        guard let review = sectionLinkReview, review.value.isCurrent(action),
              review.visit == visit, review.presentation == presentation else { return }
        var currentItems: [PinkhaNativeSidebarItems.LinkItem] = []
        var currentTraversal: PinkhaNativeBlockTraversal?
        do {
            let effect = try review.value.perform(action, current: {
                guard self.sectionLinkReview === review,
                      self.acceptsSectionLinkVisit(visit, presentation: presentation),
                      self.hasCurrentSectionLinkSnapshot(),
                      let contents = self.sectionContentsInput,
                      let headingID = self.sectionContents.headingID else {
                    throw PinkhaNativeLinkedDocument.Failure.changed
                }
                let current = try self.currentLinkOccurrences(in: review.context)
                currentItems = current.items; currentTraversal = current.traversal
                return try .init(links: current.input, contents: contents, headingID: headingID)
            })
            guard sectionLinkReview === review,
                  acceptsSectionLinkVisit(visit, presentation: presentation),
                  hasCurrentSectionLinkSnapshot() else { throw PinkhaNativeLinkedDocument.Failure.changed }
            _ = try review.context.validate()
            switch effect {
            case .selectionChanged:
                error = nil
            case .reveal(let occurrence):
                let item = try PinkhaNativeDocumentLinkOccurrences.originalItem(occurrence,
                    in: currentItems, context: review.value.input.links.context)
                guard let currentTraversal,
                      review.value.input.section.contains(item.id, facet: .links) else {
                    throw PinkhaNativeLinkedDocument.Failure.changed
                }
                try review.context.validate(path: currentTraversal.path(to: item.id).map(\.id))
                navigate(item.id)
            case .open(let occurrence):
                guard let openLinkedDocument else { throw PinkhaNativeLinkedDocument.Failure.unavailable }
                let item = try PinkhaNativeDocumentLinkOccurrences.originalItem(occurrence,
                    in: currentItems, context: review.value.input.links.context)
                let request = try prepareLinkedDocument(item)
                _ = try review.context.validate()
                guard sectionLinkReview === review,
                      acceptsSectionLinkVisit(visit, presentation: presentation),
                      hasCurrentSectionLinkSnapshot() else { throw PinkhaNativeLinkedDocument.Failure.changed }
                // ORIGINAL Request revalidates again at the real Host dismissal.
                openLinkedDocument(request)
            }
            if sectionLinkReview === review,
               acceptsSectionLinkVisit(visit, presentation: presentation) {
                sectionLinkReview = review
            }
        } catch {
            guard sectionLinkReview === review, visit == sectionLinkVisit else { return }
            retireSectionLinkReview()
            self.error = PinkhaAuthoringMessages.message(for: error)
        }
    }

    private func currentLinkOccurrences(in context: PinkhaNativeBlockNavigation.Context)
        throws -> (input: PinkhaDocumentLinkOccurrences.Input,
                   items: [PinkhaNativeSidebarItems.LinkItem], traversal: PinkhaNativeBlockTraversal) {
        guard observing, isCurrent(), document.isOpened,
              state.page == .document, state.documentFacet == .links,
              context.document === document else { throw PinkhaNativeLinkedDocument.Failure.changed }
        _ = try context.validate()
        let traversal = try PinkhaNativeBlockTraversal(rootID: document.objectId,
            container: document.infoContainer)
        // One original projection per explicit review/action, never a tree
        // scan per displayed row or an additional document subscription.
        let items = PinkhaNativeSidebarItems(blocks: traversal.orderedBlocks, linkLabel: { link in
            guard let details = document.detailsStorage.get(id: link.targetBlockID) else { return nil }
            let state = BlockLinkState(details: details, blockLink: link)
            return .init(title: state.titleText, archived: state.archived, deleted: state.deleted)
        }, fileName: { _ in nil }).links
        let scope = PinkhaDocumentLinkOccurrences.Context(
            accountID: linkOccurrencesAccountID, spaceID: document.spaceId, objectID: document.objectId,
            windowID: linkOccurrencesWindowID, sessionID: linkOccurrencesSessionID,
            generation: linkOccurrencesGeneration)
        let input = PinkhaNativeDocumentLinkOccurrences.input(context: scope, items: items)
        _ = try context.validate()
        return (input, items, traversal)
    }

    func prepareAttachmentPreview(_ item: PinkhaNativeSidebarItems.AttachmentItem)
        throws -> PinkhaNativeAttachmentPreview.Request {
        guard observing, isCurrent(), document.isOpened, let makeSearchContext,
              attachments.contains(where: { $0 == item }) else {
            throw PinkhaNativeAttachmentPreview.Failure.changed
        }
        let context = try makeSearchContext()
        guard context.document === document else { throw PinkhaNativeAttachmentPreview.Failure.unavailable }
        let request = try PinkhaNativeAttachmentPreview.Request(item: item, context: context)
        error = nil
        return request
    }

    var canChangeTaskCompletion: Bool {
        observing && isCurrent() && makeSearchContext != nil
            && document.isOpened && document.mode.isHandling
            && document.details?.isDeleted != true
            && !document.isLocked && document.permissions.canEditBlocks
    }

    /// Retain one immutable original hierarchy per rebuild. Only the selected
    /// menu row materializes its path/marks; nested outlines must not retain
    /// every heading's complete ancestor array or serialize all heading marks.
    /// This read never captures a command, creates a Task or changes a document.
    func headingStyleOptions(for row: PinkhaDocumentOutline.Row)
        -> (snapshot: PinkhaNativeHeadingStyle.Snapshot, levels: [Int], context: PinkhaNativeBlockNavigation.Context)? {
        guard observing, isCurrent(), document.isOpened, let makeSearchContext,
              let traversal = headingTraversal else { return nil }
        do {
            let context = try makeSearchContext()
            guard context.document === document else { return nil }
            let snapshot = try PinkhaNativeHeadingStyle.snapshot(spaceID: document.spaceId,
                objectID: document.objectId, path: traversal.path(to: row.id))
            guard snapshot.blockID.utf8.elementsEqual(row.id.utf8),
                  snapshot.level == row.heading.level else { return nil }
            let levels = try PinkhaNativeHeadingStyle.availableLevels(for: snapshot, in: context)
            return levels.isEmpty ? nil : (snapshot, levels, context)
        } catch { return nil }
    }

    func setHeadingStyle(_ snapshot: PinkhaNativeHeadingStyle.Snapshot, level: Int,
                         in context: PinkhaNativeBlockNavigation.Context) {
        cancelHeadingParagraphReview()
        cancelHeadingHierarchyReview()
        cancelHeadingDestinationReview()
        let hierarchyEpoch = headingHierarchyOperationEpoch
        do {
            guard observing, isCurrent(), document.isOpened else {
                throw PinkhaNativeHeadingStyle.Failure.unavailable
            }
            // This is the Context retained by the displayed menu. A later
            // replacement owner/window must not silently admit the old action.
            guard context.document === document else { throw PinkhaNativeHeadingStyle.Failure.changed }
            _ = try context.validate()
            try PinkhaNativeHeadingStyle.perform(expected: snapshot, level: level, in: context) { [weak self] failure in
                guard let self, self.observing, self.isCurrent(),
                      self.headingHierarchyOperationEpoch == hierarchyEpoch,
                      context.document === self.document,
                      (try? context.validate()) != nil else { return }
                self.rebuild()
                self.error = PinkhaAuthoringMessages.message(for: failure)
            }
            // Successful admission is not saved state. Only the existing
            // original sync subscription refreshes the displayed heading.
        } catch {
            guard observing, isCurrent() else { return }
            rebuild()
            self.error = PinkhaAuthoringMessages.message(for: error)
        }
    }

    /// Cheap row hint only. No hierarchy traversal, serialization, capture or
    /// pending native work occurs while SwiftUI builds an outline/context menu.
    func canPrepareHeadingMove(for row: PinkhaDocumentOutline.Row) -> Bool {
        guard observing, isCurrent(), document.isOpened, document.mode.isHandling,
              makeSearchContext != nil, !document.isLocked, document.permissions.canEditBlocks,
              document.details?.isDeleted != true,
              let block = document.infoContainer.get(id: row.id),
              block.id.utf8.elementsEqual(row.id.utf8),
              case .text(let text) = block.content else { return false }
        return PinkhaNativeHeadingStyle.headingLevel(text.contentType) == row.heading.level
    }

    /// Called ONLY by an explicit menu Button action. The resulting immutable
    /// selected-heading review is displayed inside the existing Sidebar.
    func prepareHeadingMove(for row: PinkhaDocumentOutline.Row) {
        cancelHeadingHierarchyReview()
        cancelHeadingDestinationReview()
        cancelHeadingParagraphReview()
        cancelHeadingMoveReview()
        do {
            guard canPrepareHeadingMove(for: row), let makeSearchContext else {
                throw PinkhaNativeHeadingMove.Failure.unavailable
            }
            let context = try makeSearchContext()
            guard context.document === document else { throw PinkhaNativeHeadingMove.Failure.changed }
            let editor = try context.validate()
            let traversal = try PinkhaNativeBlockTraversal(rootID: document.objectId,
                container: document.infoContainer)
            if try PinkhaNativeHeadingChapter.ordinaryHandler(editor: editor, document: document) != nil {
                let options = try chapterOptions([.up, .down], headingID: row.id, in: traversal)
                guard let first = options.first else { throw PinkhaNativeHeadingChapter.Failure.nowhere }
                chapterMoveReview = ChapterMoveReview(headingID: row.id, title: row.heading.title,
                    hasText: first.move.chapterCount > 1, options: options, context: context)
                error = nil
                return
            }
            let values = try PinkhaNativeHeadingMove.snapshots(spaceID: document.spaceId,
                objectID: document.objectId, generation: headingMoveGeneration, blockID: row.id, traversal: traversal)
            let matching = values.filter {
                $0.blockID.utf8.elementsEqual(row.id.utf8) && $0.value.headingLevel == row.heading.level
            }
            let available = try PinkhaNativeHeadingMove.available(matching, in: context)
            guard let first = available.first,
                  case .text(let heading) = first.subtree[0].content else {
                throw PinkhaNativeHeadingMove.Failure.unavailable
            }
            headingMoveReview = HeadingMoveReview(title: heading.text,
                snapshots: available, context: context)
            error = nil
        } catch {
            guard observing, isCurrent() else { return }
            self.error = PinkhaAuthoringMessages.message(for: error)
        }
    }

    func cancelHeadingMoveReview(reviewID: UUID? = nil) {
        if let reviewID {
            guard headingMoveReview?.id == reviewID else { return }
        }
        // Retire feedback even after an accepted command closed its review.
        // This never cancels or changes the original captured native Task.
        headingMoveOperationEpoch = UUID()
        if headingMoveReview != nil { headingMoveReview = nil }
        if chapterMoveReview != nil { chapterMoveReview = nil }
    }

    /// Ordinary documents move whole chapters and set the level directly. Indenting the bare
    /// heading line under another one is only offered where a write owner is present.
    var movesWholeChapters: Bool {
        guard observing, isCurrent(), let context = try? makeSearchContext?(), context.document === document,
              let editor = try? context.validate() else { return false }
        return (try? PinkhaNativeHeadingChapter.ordinaryHandler(editor: editor, document: document)) != nil
    }

    private func chapterOptions(_ placements: [PinkhaNativeHeadingChapter.Placement], headingID: String,
                                in traversal: PinkhaNativeBlockTraversal) throws -> [ChapterMoveReview.Option] {
        try placements.compactMap { placement in
            try PinkhaNativeHeadingChapter.move(placement, of: headingID, in: traversal).map {
                .init(placement: placement, move: $0)
            }
        }
    }

    func cancelChapterMoveReview(reviewID: UUID) {
        guard chapterMoveReview?.id == reviewID else { return }
        cancelHeadingMoveReview()
    }

    /// Nil returns to the list of headings.
    func chooseChapterDestination(_ targetID: String?, reviewID: UUID) {
        guard var review = chapterMoveReview, review.id == reviewID else { return }
        do {
            guard observing, isCurrent(), document.isOpened, review.context.document === document else {
                throw PinkhaNativeHeadingChapter.Failure.changed
            }
            _ = try review.context.validate()
            review.target = review.choices.first { $0.id == targetID }
            review.options = []
            if let targetID {
                let traversal = try PinkhaNativeBlockTraversal(rootID: document.objectId,
                    container: document.infoContainer)
                review.options = try chapterOptions([.before(targetID), .after(targetID)],
                    headingID: review.headingID, in: traversal)
                guard !review.options.isEmpty else { throw PinkhaNativeHeadingChapter.Failure.changed }
            }
            chapterMoveReview = review
            error = nil
        } catch {
            chapterMoveReview = nil
            guard observing, isCurrent() else { return }
            self.error = PinkhaAuthoringMessages.message(for: error)
        }
    }

    func moveChapter(_ option: ChapterMoveReview.Option, reviewID: UUID) {
        guard let review = chapterMoveReview, review.id == reviewID else { return }
        let context = review.context
        chapterMoveReview = nil
        let report = { [weak self] (failure: Error) in
            guard let self, self.observing, self.isCurrent(), context.document === self.document else { return }
            self.rebuild()
            self.error = PinkhaAuthoringMessages.message(for: failure)
        }
        do {
            guard observing, isCurrent(), document.isOpened, context.document === document else {
                throw PinkhaNativeHeadingChapter.Failure.changed
            }
            try PinkhaNativeHeadingChapter.perform(option.move, placement: option.placement,
                blockID: review.headingID, in: context, onFailure: report)
        } catch { report(error) }
    }

    func moveHeading(_ snapshot: PinkhaNativeHeadingMove.Snapshot, reviewID: UUID) {
        // A callback from a replaced/closed review cannot dismiss or operate on
        // another review. The original retained Context belongs to this UUID.
        guard let review = headingMoveReview, review.id == reviewID else { return }
        let context = review.context
        let operationEpoch = UUID()
        headingMoveOperationEpoch = operationEpoch
        do {
            guard observing, isCurrent(), document.isOpened else {
                throw PinkhaNativeHeadingMove.Failure.unavailable
            }
            guard context.document === document,
                  review.snapshots.contains(where: { $0.value == snapshot.value }) else {
                throw PinkhaNativeHeadingMove.Failure.changed
            }
            _ = try context.validate()
            headingMoveReview = nil
            try PinkhaNativeHeadingMove.perform(expected: snapshot, generation: headingMoveGeneration, in: context) { [weak self] failure in
                guard let self, self.observing, self.isCurrent(),
                      self.headingMoveOperationEpoch == operationEpoch,
                      context.document === self.document,
                      (try? context.validate()) != nil else { return }
                self.rebuild()
                self.error = PinkhaAuthoringMessages.message(for: failure)
            }
            // Original native publication supplies order; admission is not ACK.
        } catch {
            guard observing, isCurrent(), headingMoveOperationEpoch == operationEpoch else { return }
            rebuild()
            self.error = PinkhaAuthoringMessages.message(for: error)
        }
    }

    /// Explicit menu action only. Row/body evaluation never serializes a path
    /// or creates a captured command. The review keeps its original Context.
    func prepareHeadingParagraph(for row: PinkhaDocumentOutline.Row) {
        cancelHeadingHierarchyReview()
        cancelHeadingDestinationReview()
        cancelHeadingParagraphReview()
        cancelHeadingMoveReview()
        do {
            guard canPrepareHeadingMove(for: row), let makeSearchContext else {
                throw PinkhaNativeHeadingParagraphInsertion.Failure.unavailable
            }
            let context = try makeSearchContext()
            guard context.document === document else { throw PinkhaNativeHeadingParagraphInsertion.Failure.changed }
            _ = try context.validate()
            let traversal = try PinkhaNativeBlockTraversal(rootID: document.objectId,
                container: document.infoContainer)
            let snapshot = try PinkhaNativeHeadingParagraphInsertion.snapshot(spaceID: document.spaceId,
                objectID: document.objectId, generation: headingMoveGeneration, path: traversal.path(to: row.id))
            guard snapshot.blockID.utf8.elementsEqual(row.id.utf8),
                  snapshot.value.headingLevel == row.heading.level,
                  let heading = snapshot.path.last, case .text(let text) = heading.content else {
                throw PinkhaNativeHeadingParagraphInsertion.Failure.changed
            }
            let request = try PinkhaNativeHeadingParagraphInsertion.prepare(snapshot, in: context)
            headingParagraphReview = HeadingParagraphReview(title: text.text, request: request, context: context)
            error = nil
        } catch {
            guard observing, isCurrent() else { return }
            self.error = PinkhaAuthoringMessages.message(for: error)
        }
    }

    func cancelHeadingParagraphReview(reviewID: UUID? = nil) {
        if let reviewID {
            guard headingParagraphReview?.id == reviewID else { return }
        }
        headingParagraphOperationEpoch = UUID()
        headingParagraphReview?.request.retire()
        if headingParagraphReview != nil { headingParagraphReview = nil }
        // Only presentation/feedback authority is retired. An already captured
        // original task keeps its native lifetime, uncertainty and ACK owner.
    }

    func insertHeadingParagraph(reviewID: UUID) {
        guard let review = headingParagraphReview, review.id == reviewID else { return }
        let context = review.context
        let operationEpoch = UUID()
        headingParagraphOperationEpoch = operationEpoch
        do {
            guard observing, isCurrent(), document.isOpened else {
                throw PinkhaNativeHeadingParagraphInsertion.Failure.unavailable
            }
            guard context.document === document else { throw PinkhaNativeHeadingParagraphInsertion.Failure.changed }
            _ = try context.validate()
            headingParagraphReview = nil
            try review.request.perform(generation: headingMoveGeneration) { [weak self] failure in
                guard let self, self.observing, self.isCurrent(),
                      self.headingParagraphOperationEpoch == operationEpoch,
                      context.document === self.document,
                      (try? context.validate()) != nil else { return }
                self.rebuild()
                self.error = PinkhaAuthoringMessages.message(for: failure)
            }
            // The original publication supplies the added row. No success,
            // new native ID, focus position or optimistic content is inferred.
        } catch {
            review.request.retire()
            guard observing, isCurrent(), headingParagraphOperationEpoch == operationEpoch else { return }
            rebuild()
            self.error = PinkhaAuthoringMessages.message(for: error)
        }
    }

    /// One selected-heading projection after an explicit menu action. Existing
    /// native parent/child order supplies the choices; no row evaluation does it.
    func prepareHeadingHierarchy(for row: PinkhaDocumentOutline.Row) {
        cancelHeadingHierarchyReview()
        cancelHeadingDestinationReview()
        cancelHeadingMoveReview()
        cancelHeadingParagraphReview()
        do {
            guard canPrepareHeadingMove(for: row), let makeSearchContext else {
                throw PinkhaNativeHeadingHierarchy.Failure.unavailable
            }
            let context = try makeSearchContext()
            guard context.document === document else { throw PinkhaNativeHeadingHierarchy.Failure.changed }
            _ = try context.validate()
            let traversal = try PinkhaNativeBlockTraversal(rootID: document.objectId,
                container: document.infoContainer)
            let values = try PinkhaNativeHeadingHierarchy.snapshots(spaceID: document.spaceId,
                objectID: document.objectId, generation: headingMoveGeneration, blockID: row.id, traversal: traversal)
            let matching = values.filter {
                $0.blockID.utf8.elementsEqual(row.id.utf8) && $0.value.headingLevel == row.heading.level
            }
            let requests = matching.compactMap { try? PinkhaNativeHeadingHierarchy.prepare($0, in: context) }
            guard let first = requests.first,
                  case .text(let text) = first.snapshot.subtree[0].content else {
                throw PinkhaNativeHeadingHierarchy.Failure.unavailable
            }
            headingHierarchyReview = HeadingHierarchyReview(title: text.text, requests: requests, context: context)
            error = nil
        } catch {
            guard observing, isCurrent() else { return }
            self.error = PinkhaAuthoringMessages.message(for: error)
        }
    }

    func cancelHeadingHierarchyReview(reviewID: UUID? = nil) {
        if let reviewID {
            guard headingHierarchyReview?.id == reviewID else { return }
        }
        headingHierarchyOperationEpoch = UUID()
        headingHierarchyReview?.requests.forEach { $0.retire() }
        if headingHierarchyReview != nil { headingHierarchyReview = nil }
        // Already captured original Tasks keep their native ACK/Undo lifetime.
    }

    func changeHeadingParent(requestID: UUID, reviewID: UUID) {
        guard let review = headingHierarchyReview, review.id == reviewID,
              let request = review.requests.first(where: { $0.id == requestID }) else { return }
        let context = review.context
        let operationEpoch = UUID()
        headingHierarchyOperationEpoch = operationEpoch
        do {
            guard observing, isCurrent(), document.isOpened else {
                throw PinkhaNativeHeadingHierarchy.Failure.unavailable
            }
            guard context.document === document else { throw PinkhaNativeHeadingHierarchy.Failure.changed }
            _ = try context.validate()
            headingHierarchyReview = nil
            for other in review.requests where other.id != requestID { other.retire() }
            try request.perform(generation: headingMoveGeneration) { [weak self] failure in
                guard let self, self.observing, self.isCurrent(),
                      self.headingHierarchyOperationEpoch == operationEpoch,
                      context.document === self.document,
                      (try? context.validate()) != nil else { return }
                self.rebuild()
                self.error = PinkhaAuthoringMessages.message(for: failure)
            }
            // A returned capture is not a saved move. Only native publication
            // changes the tree; there is no optimistic order or focus promise.
        } catch {
            review.requests.forEach { $0.retire() }
            guard observing, isCurrent(), headingHierarchyOperationEpoch == operationEpoch else { return }
            rebuild()
            self.error = PinkhaAuthoringMessages.message(for: error)
        }
    }

    /// Explicit preparation retains one native traversal and selected subtree.
    /// Choosing rows in the review never rescans the whole document.
    func prepareHeadingDestination(for row: PinkhaDocumentOutline.Row) {
        cancelHeadingDestinationReview()
        cancelHeadingHierarchyReview()
        cancelHeadingMoveReview()
        cancelHeadingParagraphReview()
        do {
            guard canPrepareHeadingMove(for: row), let makeSearchContext else {
                throw PinkhaNativeHeadingDestination.Failure.unavailable
            }
            let context = try makeSearchContext()
            guard context.document === document else { throw PinkhaNativeHeadingDestination.Failure.changed }
            let editor = try context.validate()
            let traversal = try PinkhaNativeBlockTraversal(rootID: document.objectId,
                container: document.infoContainer)
            if try PinkhaNativeHeadingChapter.ordinaryHandler(editor: editor, document: document) != nil {
                let choices = try PinkhaNativeHeadingChapter.choices(for: row.id, in: traversal)
                guard let first = choices.first,
                      let sample = try chapterOptions([.before(first.id), .after(first.id)],
                                                      headingID: row.id, in: traversal).first else {
                    throw PinkhaNativeHeadingChapter.Failure.nowhere
                }
                chapterMoveReview = ChapterMoveReview(headingID: row.id, title: row.heading.title,
                    hasText: sample.move.chapterCount > 1, choices: choices, options: [], context: context)
                error = nil
                return
            }
            let catalog = try PinkhaNativeHeadingDestination.catalog(spaceID: document.spaceId,
                objectID: document.objectId, generation: headingMoveGeneration, blockID: row.id, traversal: traversal)
            guard catalog.blockID.utf8.elementsEqual(row.id.utf8),
                  catalog.headingLevel == row.heading.level, !catalog.choices.isEmpty else {
                throw PinkhaNativeHeadingDestination.Failure.unavailable
            }
            headingDestinationReview = HeadingDestinationReview(catalog: catalog,
                context: context, target: nil, requests: [])
            error = nil
        } catch {
            guard observing, isCurrent() else { return }
            self.error = PinkhaAuthoringMessages.message(for: error)
        }
    }

    func cancelHeadingDestinationReview(reviewID: UUID? = nil) {
        if let reviewID {
            guard headingDestinationReview?.id == reviewID else { return }
        }
        headingDestinationOperationEpoch = UUID()
        headingDestinationReview?.requests.forEach { $0.retire() }
        if headingDestinationReview != nil { headingDestinationReview = nil }
        // A captured original Task keeps its save/ACK/Undo lifetime.
    }

    func chooseHeadingDestination(targetID: String, reviewID: UUID) {
        guard let review = headingDestinationReview, review.id == reviewID else { return }
        // Retire the prior selection before publishing any replacement choice.
        cancelHeadingDestinationReview(reviewID: reviewID)
        do {
            guard observing, isCurrent(), document.isOpened,
                  review.context.document === document,
                  review.catalog.generation == headingMoveGeneration else {
                throw PinkhaNativeHeadingDestination.Failure.changed
            }
            _ = try review.context.validate()
            guard let target = review.catalog.choices.first(where: { $0.id.utf8.elementsEqual(targetID.utf8) }) else {
                throw PinkhaNativeHeadingDestination.Failure.changed
            }
            let values = try review.catalog.snapshots(targetID: targetID)
            let requests = values.compactMap { try? PinkhaNativeHeadingDestination.prepare($0, in: review.context) }
            guard !requests.isEmpty else { throw PinkhaNativeHeadingDestination.Failure.unavailable }
            headingDestinationReview = HeadingDestinationReview(catalog: review.catalog,
                context: review.context, target: target, requests: requests)
            error = nil
        } catch {
            guard observing, isCurrent() else { return }
            self.error = PinkhaAuthoringMessages.message(for: error)
        }
    }

    func chooseAnotherHeadingDestination(reviewID: UUID) {
        guard let review = headingDestinationReview, review.id == reviewID else { return }
        cancelHeadingDestinationReview(reviewID: reviewID)
        do {
            guard observing, isCurrent(), document.isOpened,
                  review.context.document === document,
                  review.catalog.generation == headingMoveGeneration else {
                throw PinkhaNativeHeadingDestination.Failure.changed
            }
            _ = try review.context.validate()
            headingDestinationReview = HeadingDestinationReview(catalog: review.catalog,
                context: review.context, target: nil, requests: [])
            error = nil
        } catch {
            guard observing, isCurrent() else { return }
            self.error = PinkhaAuthoringMessages.message(for: error)
        }
    }

    func moveHeadingToDestination(requestID: UUID, reviewID: UUID) {
        guard let review = headingDestinationReview, review.id == reviewID,
              let request = review.requests.first(where: { $0.id == requestID }) else { return }
        let context = review.context
        let operationEpoch = UUID()
        headingDestinationOperationEpoch = operationEpoch
        do {
            guard observing, isCurrent(), document.isOpened else {
                throw PinkhaNativeHeadingDestination.Failure.unavailable
            }
            guard context.document === document else { throw PinkhaNativeHeadingDestination.Failure.changed }
            _ = try context.validate()
            headingDestinationReview = nil
            for other in review.requests where other.id != requestID { other.retire() }
            try request.perform(generation: headingMoveGeneration) { [weak self] failure in
                guard let self, self.observing, self.isCurrent(),
                      self.headingDestinationOperationEpoch == operationEpoch,
                      context.document === self.document,
                      (try? context.validate()) != nil else { return }
                self.rebuild()
                self.error = PinkhaAuthoringMessages.message(for: failure)
            }
            // A returned capture is not a saved move or a focus promise.
        } catch {
            review.requests.forEach { $0.retire() }
            guard observing, isCurrent(), headingDestinationOperationEpoch == operationEpoch else { return }
            rebuild()
            self.error = PinkhaAuthoringMessages.message(for: error)
        }
    }

    func setTaskCompletion(_ item: PinkhaNativeSidebarItems.TaskItem, checked: Bool) {
        do {
            guard observing, isCurrent(), document.isOpened, let makeSearchContext,
                  tasks.contains(where: {
                      $0.id.utf8.elementsEqual(item.id.utf8)
                          && $0.text.utf8.elementsEqual(item.text.utf8)
                  }) else { throw PinkhaNativeTaskCompletion.Failure.changed }
            let context = try makeSearchContext()
            guard context.document === document else {
                throw PinkhaNativeTaskCompletion.Failure.unavailable
            }
            try PinkhaNativeTaskCompletion.perform(item: item, checked: checked, in: context)
            // Read only the actual native projection. The original Void
            // command is not a write acknowledgement or an optimistic check.
            rebuild()
        } catch {
            // Refresh from native content so a rejected stale row can be
            // reviewed and retried; never apply the requested checked value.
            rebuild()
            self.error = PinkhaAuthoringMessages.message(for: error)
        }
    }

    func updateDocumentSearchQuery(_ query: String) {
        guard searchState.updateQuery(query) else { return }
        sectionSearch.retireResults()
        searchTask?.cancel(); searchTask = nil
        displayedSearchContext = nil
        searchFailure = nil
    }

    func cancelDocumentSearch(clearQuery: Bool = false) {
        sectionSearch.retireResults()
        searchTask?.cancel(); searchTask = nil
        displayedSearchContext = nil
        searchFailure = nil
        if clearQuery { searchState.reset() }
        else { searchState.invalidateResults() }
    }

    func submitDocumentSearch() {
        let visit = documentSearchVisit
        guard acceptsDocumentSearchVisit(visit), state.documentFacet == .search,
              sectionSearch.isAvailable else { return }
        guard hasCurrentDocumentSearchSnapshot() else {
            retireChangedDocumentSearchSnapshot()
            return
        }
        guard supportsDocumentSearch, let makeSearchContext else {
            searchFailure = PinkhaNativeDocumentSearch.Failure.unavailable.errorDescription
            return
        }
        guard let request = searchState.begin() else { return }
        guard let ticket = sectionSearch.begin(request) else {
            searchState.invalidateResults()
            return
        }
        searchTask?.cancel()
        displayedSearchContext = nil
        searchFailure = nil
        do {
            let context = try makeSearchContext()
            guard context.document === document else { throw PinkhaNativeBlockNavigationError.staleContext }
            _ = try context.validate()
            let document = self.document
            searchTask = Task { @MainActor [weak self] in
                do {
                    let response = try await PinkhaNativeDocumentSearch.search(
                        query: request.query, document: document, context: context)
                    guard let self, self.searchState.isCurrent(request),
                          self.sectionSearch.isCurrent(ticket) else { return }
                    guard self.acceptsDocumentSearchVisit(visit), self.state.documentFacet == .search else {
                        self.cancelDocumentSearch()
                        return
                    }
                    _ = try context.validate()
                    guard self.hasCurrentDocumentSearchSnapshot() else {
                        self.retireChangedDocumentSearchSnapshot()
                        return
                    }
                    if self.searchState.finish(request, candidates: response.candidates,
                                               liveTextBlockIDs: response.liveTextBlockIDs) {
                        guard self.sectionSearch.complete(ticket, state: self.searchState) else {
                            self.cancelDocumentSearch()
                            return
                        }
                        self.displayedSearchContext = context
                        self.searchTask = nil
                    }
                } catch {
                    guard let self, self.searchState.isCurrent(request),
                          self.sectionSearch.isCurrent(ticket) else { return }
                    self.sectionSearch.retireResults()
                    self.searchTask = nil
                    self.displayedSearchContext = nil
                    if error is CancellationError || !self.acceptsDocumentSearchVisit(visit) {
                        self.searchState.invalidateResults()
                    } else if self.searchState.fail(request) {
                        self.searchFailure = PinkhaAuthoringMessages.message(for: error)
                    }
                }
            }
        } catch {
            if searchState.fail(request) {
                sectionSearch.retireResults()
                searchFailure = PinkhaAuthoringMessages.message(for: error)
            }
        }
    }

    func navigateDocumentSearchMatch(_ id: String) {
        guard observing, isCurrent(), document.isOpened, searchState.phase == .results,
              let match = searchState.matches.first(where: { $0.id.utf8.elementsEqual(id.utf8) }),
              let context = displayedSearchContext else { return }
        do {
            _ = try context.validate()
            guard context.document === document,
                  orderedBlockIDs.contains(where: { $0.utf8.elementsEqual(match.blockID.utf8) }) else {
                throw PinkhaNativeBlockNavigationError.changedStructure
            }
            let path = try PinkhaNativeBlockTraversal(rootID: document.objectId,
                container: document.infoContainer).path(to: match.blockID)
            guard let block = path.last, block.id.utf8.elementsEqual(match.blockID.utf8),
                  case .text = block.content else { throw PinkhaNativeBlockNavigationError.missingBlock }
            _ = try context.validate()
            navigate(match.blockID)
        } catch {
            cancelDocumentSearch()
            searchFailure = PinkhaAuthoringMessages.message(for: error)
        }
    }

    // The rendered visit fences UI callbacks before any native Context is
    // sampled. It is local presentation identity, never native read authority.
    func acceptsDocumentSearchVisit(_ visit: UUID) -> Bool {
        guard observing, isCurrent(), document.isOpened, state.isPresented,
              state.page == .document, visit == documentSearchVisit,
              let preferenceKey else { return false }
        return preferenceKey.utf8.elementsEqual(PinkhaSidebarState.preferenceKey(
            accountID: linkOccurrencesAccountID, spaceID: document.spaceId,
            objectID: document.objectId, windowID: linkOccurrencesWindowID).utf8)
    }

    var displayedDocumentSearchMatches: [PinkhaDocumentSearchState.Match] {
        guard acceptsDocumentSearchVisit(documentSearchVisit), state.documentFacet == .search,
              searchState.phase == .results, sectionSearch.accepts(query: searchState.query) else { return [] }
        return sectionSearch.matches
    }

    var displayedDocumentSearchSection: PinkhaDocumentSectionContents.Projection? {
        acceptsDocumentSearchVisit(documentSearchVisit) ? sectionSearch.section : nil
    }

    /// Compare the complete ORIGINAL traversal at an action/completion boundary.
    /// This closes the interval before the coalesced publisher delivers an edit;
    /// it creates no subscription, provider, index or native permission.
    private func hasCurrentDocumentSearchSnapshot() -> Bool {
        guard let previous = headingTraversal,
              let current = try? PinkhaNativeBlockTraversal(rootID: document.objectId,
                  container: document.infoContainer),
              current.orderedBlocks.count == previous.orderedBlocks.count else { return false }
        return zip(current.orderedBlocks, previous.orderedBlocks).allSatisfy { pair in
            guard pair.0 == pair.1, pair.0.id.utf8.elementsEqual(pair.1.id.utf8),
                  pair.0.childrenIds.count == pair.1.childrenIds.count,
                  zip(pair.0.childrenIds, pair.1.childrenIds).allSatisfy({
                      $0.0.utf8.elementsEqual($0.1.utf8)
                  }) else { return false }
            if case .text(let first) = pair.0.content, case .text(let second) = pair.1.content {
                return first.text.utf8.elementsEqual(second.text.utf8)
            }
            return true
        }
    }

    private func retireChangedDocumentSearchSnapshot() {
        retireDocumentSearchPresentation()
        sectionSearch.refresh(input: nil)
        searchFailure = PinkhaAuthoringStrings.text("The document changed. Wait for the view to refresh, then search again.")
    }

    func updateRenderedDocumentSearchQuery(_ query: String, visit: UUID) {
        guard acceptsDocumentSearchVisit(visit), state.documentFacet == .search else { return }
        updateDocumentSearchQuery(query)
    }

    func retireDocumentSearchPresentation(resetScope: Bool = false) {
        documentSearchVisit = UUID()
        cancelDocumentSearch()
        if resetScope {
            sectionSearch.reset()
            sectionSearch.refresh(input: sectionContentsInput)
        }
    }

    func performSectionSearchAction(_ action: PinkhaDocumentSectionSearchRenderedAction.Operation,
                                    visit: UUID, presentation: UUID) {
        guard acceptsDocumentSearchVisit(visit), presentation == sectionSearch.presentationID else { return }
        switch action {
        case .chapter(let id, let outlineToken):
            guard hasCurrentDocumentSearchSnapshot() else { retireChangedDocumentSearchSnapshot(); return }
            guard state.documentFacet == .outline, acceptsOutlinePresentation(outlineToken),
                  displayedOutlineRows.contains(where: { $0.id.utf8.elementsEqual(id.utf8) }),
                  sectionSearch.chooseChapter(id, presentedBy: presentation) else { return }
            cancelDocumentSearch()
            state.documentFacet = .search
        case .section(let id, let contentToken):
            guard hasCurrentDocumentSearchSnapshot() else { retireChangedDocumentSearchSnapshot(); return }
            guard contentToken == sectionContents.presentationID,
                  sectionContents.projection?.root.id.utf8.elementsEqual(id.utf8) == true,
                  sectionSearch.chooseChapter(id, presentedBy: presentation) else { return }
            cancelDocumentSearch()
            state.documentFacet = .search
        case .wholeDocument:
            guard state.documentFacet == .search,
                  sectionSearch.showWholeDocument(presentedBy: presentation) else { return }
            cancelDocumentSearch()
        case .submit:
            guard state.documentFacet == .search else { return }
            submitDocumentSearch()
        case .clear:
            guard state.documentFacet == .search else { return }
            updateDocumentSearchQuery("")
        case .match(let match):
            guard hasCurrentDocumentSearchSnapshot() else { retireChangedDocumentSearchSnapshot(); return }
            guard state.documentFacet == .search, searchState.phase == .results,
                  sectionSearch.accepts(query: searchState.query),
                  sectionSearch.select(match) else { return }
            // This unchanged method owns Context, traversal and the real reveal.
            navigateDocumentSearchMatch(match.match.id)
        }
    }


    struct OutlineKeyboardSnapshot {
        let visit: UUID
        let presentation: UUID
        let navigation: PinkhaDocumentOutlineKeyboardNavigation
    }

    /// One projection for the entire rendered Outline, never a per-row index.
    /// This is local UI custody; original native navigation retains authority.
    func makeOutlineKeyboardSnapshot() -> OutlineKeyboardSnapshot? {
        guard observing, isCurrent(), document.isOpened, preferenceKey != nil,
              state.isPresented, state.page == .document, state.documentFacet == .outline,
              let outline,
              let navigation = PinkhaDocumentOutlineKeyboardNavigation(outline: outline,
                visibleRows: displayedOutlineRows,
                collapsedHeadingIDs: outlineFocus.projection != nil
                    ? outlineFocus.collapsedHeadingIDs : state.collapsedHeadingIDs,
                isFiltering: displayedOutlineIsFiltering, query: displayedOutlineQuery,
                focusedHeadingID: outlineFocus.headingID) else { return nil }
        return OutlineKeyboardSnapshot(visit: outlineKeyboardVisit,
            presentation: outlineFocus.presentationID, navigation: navigation)
    }

    func acceptsOutlineKeyboardSnapshot(_ snapshot: OutlineKeyboardSnapshot) -> Bool {
        guard observing, isCurrent(), document.isOpened, preferenceKey != nil,
              state.isPresented, state.page == .document, state.documentFacet == .outline,
              snapshot.visit == outlineKeyboardVisit,
              snapshot.presentation == outlineFocus.presentationID, let outline,
              snapshot.navigation.matches(outline: outline, visibleRows: displayedOutlineRows,
                collapsedHeadingIDs: outlineFocus.projection != nil
                    ? outlineFocus.collapsedHeadingIDs : state.collapsedHeadingIDs,
                isFiltering: displayedOutlineIsFiltering, query: displayedOutlineQuery,
                focusedHeadingID: outlineFocus.headingID) else { return false }
        // Re-read the complete ORIGINAL native traversal before admission.
        // A source update can precede the original coalesced UI notification.
        return hasCurrentDocumentSearchSnapshot()
    }

    func performOutlineKeyboardAction(_ snapshot: OutlineKeyboardSnapshot, from id: String,
                                      key: PinkhaDocumentOutlineKeyboardNavigation.Key,
                                      direction: PinkhaDocumentOutlineKeyboardNavigation.Direction)
        -> PinkhaOutlineKeyboardRenderedAction.Result? {
        guard acceptsOutlineKeyboardSnapshot(snapshot),
              let operation = snapshot.navigation.operation(from: id, key: key, direction: direction)
        else { return nil }
        switch operation {
        case .focus(let target):
            return .focus(target)
        case .expand(let target), .collapse(let target):
            let shouldCollapse: Bool
            if case .collapse = operation { shouldCollapse = true } else { shouldCollapse = false }
            // This is the existing local Outline disclosure, not editor folding.
            toggleDisplayedOutline(target, presentedBy: snapshot.presentation)
            guard outlineKeyboardVisit == snapshot.visit,
                  isDisplayedOutlineCollapsed(target) == shouldCollapse,
                  let after = makeOutlineKeyboardSnapshot(),
                  after.presentation != snapshot.presentation,
                  after.navigation.contains(target),
                  acceptsOutlineKeyboardSnapshot(after) else { return nil }
            return .disclosure(PinkhaOutlineKeyboardFocusReceipt(sidebar: self,
                before: snapshot, after: after, originID: id, targetID: target))
        }
    }

    private func retireOutlineKeyboardVisit() { outlineKeyboardVisit = UUID() }

    var displayedOutlineRows: [PinkhaDocumentOutline.Row] {
        if let focus = outlineFocus.projection { return focus.rows }
        return outlineFilter.isFiltering ? outlineFilter.rows : rows
    }

    var displayedOutlineScrollAnchorID: String? {
        if outlineFocus.projection != nil { return outlineFocus.scrollAnchorID }
        return outlineFilter.isFiltering ? filteredOutlineScrollAnchorID : state.outlineScrollAnchorID
    }

    var displayedOutlineQuery: String {
        outlineFocus.projection != nil ? outlineFocus.query : outlineQuery
    }

    var displayedOutlineIsFiltering: Bool {
        outlineFocus.projection?.isFiltering ?? outlineFilter.isFiltering
    }

    var displayedOutlineMatchCount: Int {
        outlineFocus.projection?.matchCount ?? outlineFilter.matchCount
    }

    func isDisplayedOutlineMatch(_ id: String) -> Bool {
        outlineFocus.projection?.isMatch(id) ?? outlineFilter.isMatch(id)
    }

    func isDisplayedOutlineCollapsed(_ id: String) -> Bool {
        (outlineFocus.projection != nil ? outlineFocus.collapsedHeadingIDs : state.collapsedHeadingIDs).contains(id)
    }

    func displayedOutlineDepth(_ row: PinkhaDocumentOutline.Row) -> Int {
        outlineFocus.projection?.relativeDepth(of: row) ?? row.depth
    }

    private func acceptsOutlinePresentation(_ token: UUID) -> Bool {
        observing && isCurrent() && document.isOpened && token == outlineFocus.presentationID
    }

    func focusOutline(on id: String, presentedBy token: UUID) {
        guard acceptsOutlinePresentation(token), let outline,
              displayedOutlineRows.contains(where: { $0.id.utf8.elementsEqual(id.utf8) })
                || outlineFocus.projection?.breadcrumbs.contains(where: { $0.id.utf8.elementsEqual(id.utf8) }) == true else { return }
        let query = displayedOutlineQuery
        outlineFocus.focus(on: id, in: outline, query: query,
            fullOutlineCollapsed: state.collapsedHeadingIDs, presentedBy: token)
    }

    func moveOutlineFocusUp(presentedBy token: UUID) {
        guard acceptsOutlinePresentation(token), let outline else { return }
        outlineFocus.moveUp(in: outline, fullOutlineCollapsed: state.collapsedHeadingIDs, presentedBy: token)
    }

    func showFullOutline(presentedBy token: UUID) {
        guard acceptsOutlinePresentation(token) else { return }
        outlineFocus.returnToFullOutline(presentedBy: token)
    }

    func updateDisplayedOutlineQuery(_ query: String, presentedBy token: UUID) {
        guard acceptsOutlinePresentation(token) else { return }
        if outlineFocus.projection != nil, let outline {
            outlineFocus.updateQuery(query, in: outline, presentedBy: token)
        } else { updateOutlineQuery(query) }
    }

    func toggleDisplayedOutline(_ id: String, presentedBy token: UUID) {
        guard acceptsOutlinePresentation(token), !displayedOutlineIsFiltering,
              displayedOutlineRows.contains(where: { $0.id.utf8.elementsEqual(id.utf8) }) else { return }
        if outlineFocus.projection != nil, let outline {
            outlineFocus.toggle(id, in: outline, presentedBy: token)
        } else { toggle(id) }
    }

    func navigateDisplayedOutline(_ id: String, presentedBy token: UUID) {
        guard acceptsOutlinePresentation(token),
              displayedOutlineRows.contains(where: { $0.id.utf8.elementsEqual(id.utf8) }) else { return }
        // The original navigation method still owns current native visibility,
        // the last-visited preference and the editor jump.
        navigate(id)
    }

    func rememberDisplayedOutlineScrollAnchor(_ id: String?, presentedBy token: UUID) {
        guard acceptsOutlinePresentation(token) else { return }
        if outlineFocus.projection != nil {
            outlineFocus.rememberScrollAnchor(id, presentedBy: token)
        } else {
            rememberOutlineScrollAnchor(id, displayedQuery: outlineQuery)
        }
    }

    func retireOutlinePresentation() {
        retireOutlineKeyboardVisit()
        outlineFocus.retirePresentation()
    }

    // Local display scope only; original native methods retain all authority.
    private var canPresentSectionContents: Bool { observing && isCurrent() && document.isOpened }

    var displayedTasks: [PinkhaNativeSidebarItems.TaskItem] {
        guard canPresentSectionContents else { return [] }
        return sectionContents.projection == nil ? tasks : sectionTasks
    }

    var displayedAttachments: [PinkhaNativeSidebarItems.AttachmentItem] {
        guard canPresentSectionContents else { return [] }
        return sectionContents.projection == nil ? attachments : sectionAttachments
    }

    var displayedLinks: [PinkhaNativeSidebarItems.LinkItem] {
        guard canPresentSectionContents else { return [] }
        return sectionContents.projection == nil ? links : sectionLinks
    }

    var displayedSectionContents: PinkhaDocumentSectionContents.Projection? {
        canPresentSectionContents ? sectionContents.projection : nil
    }

    private func makeSectionContentsInput(outline: PinkhaDocumentOutline) throws -> PinkhaDocumentSectionContents.Input {
        try .init(outline: outline, orderedBlockIDs: orderedBlockIDs,
            taskIDs: tasks.map(\.id), attachmentIDs: attachments.map(\.id), linkIDs: links.map(\.id))
    }

    private func rebuildSectionContents(outline: PinkhaDocumentOutline?) {
        retireSectionLinkReview()
        sectionContentsInput = outline.flatMap { try? makeSectionContentsInput(outline: $0) }
        sectionContents.refresh(input: sectionContentsInput)
        sectionSearch.refresh(input: sectionContentsInput)
        rebuildSectionContentsRows()
    }

    private func rebuildSectionContentsRows() {
        guard let projection = sectionContents.projection else {
            sectionTasks = []; sectionAttachments = []; sectionLinks = []
            return
        }
        // Once per native rebuild/selection, never per displayed row. The full
        // original arrays remain the inputs to every original native action.
        sectionTasks = tasks.filter { projection.contains($0.id, facet: .tasks) }
        sectionAttachments = attachments.filter { projection.contains($0.id, facet: .attachments) }
        sectionLinks = links.filter { projection.contains($0.id, facet: .links) }
    }

    func reviewSectionContents(on id: String, presentedBy outlineToken: UUID) {
        guard acceptsOutlinePresentation(outlineToken), let outline,
              displayedOutlineRows.contains(where: { $0.id.utf8.elementsEqual(id.utf8) }) else { return }
        let input = sectionContentsInput ?? (try? makeSectionContentsInput(outline: outline))
        guard let input, sectionContents.begin(on: id, input: input,
                                               presentedBy: sectionContents.presentationID) else {
            error = PinkhaAuthoringStrings.text("Unable to display this section from the current document.")
            return
        }
        retireSectionLinkReview()
        sectionContentsInput = input
        rebuildSectionContentsRows()
        error = nil
        var updated = state
        updated.page = .document
        updated.documentFacet = .tasks
        state = updated
    }

    func retireSectionContents() {
        retireSectionLinkReview()
        sectionContentsInput = nil
        sectionContents.invalidate()
        rebuildSectionContentsRows()
    }

    private func acceptsContentPresentation(_ token: UUID, facet: PinkhaSidebarDocumentFacet) -> Bool {
        canPresentSectionContents && state.page == .document && state.documentFacet == facet
            && token == sectionContents.presentationID
    }

    private func containsDisplayedContent(_ id: String, facet: PinkhaSidebarDocumentFacet) -> Bool {
        switch facet {
        case .tasks: return displayedTasks.contains { $0.id.utf8.elementsEqual(id.utf8) }
        case .attachments: return displayedAttachments.contains { $0.id.utf8.elementsEqual(id.utf8) }
        case .links: return displayedLinks.contains { $0.id.utf8.elementsEqual(id.utf8) }
        case .outline, .search, .sources: return false
        }
    }

    func showFullDocumentContents(presentedBy token: UUID) {
        guard canPresentSectionContents, state.page == .document,
              sectionContents.returnToFullDocument(presentedBy: token) else { return }
        retireSectionLinkReview()
        rebuildSectionContentsRows()
    }

    func showSectionContentsFacet(_ facet: PinkhaSidebarDocumentFacet, presentedBy token: UUID) {
        guard canPresentSectionContents, state.page == .document,
              token == sectionContents.presentationID, sectionContents.projection != nil,
              [.tasks, .attachments, .links, .outline].contains(facet) else { return }
        state.documentFacet = facet
    }

    func displayedContentScrollAnchor(facet: PinkhaSidebarDocumentFacet, presentedBy token: UUID) -> String? {
        guard acceptsContentPresentation(token, facet: facet) else { return nil }
        if sectionContents.projection != nil { return sectionContents.scrollAnchor(for: facet) }
        switch facet {
        case .tasks: return state.taskScrollAnchorID
        case .attachments: return state.attachmentScrollAnchorID
        case .links: return state.linkScrollAnchorID
        case .outline, .search, .sources: return nil
        }
    }

    func rememberDisplayedContentScrollAnchor(_ id: String?, facet: PinkhaSidebarDocumentFacet,
                                               presentedBy token: UUID) {
        guard acceptsContentPresentation(token, facet: facet), let id,
              containsDisplayedContent(id, facet: facet) else { return }
        if sectionContents.projection != nil {
            sectionContents.rememberScrollAnchor(id, facet: facet, presentedBy: token)
        } else { rememberFacetScrollAnchor(id, facet: facet) }
    }

    func navigateDisplayedContent(_ id: String, facet: PinkhaSidebarDocumentFacet, presentedBy token: UUID) {
        guard acceptsContentPresentation(token, facet: facet),
              containsDisplayedContent(id, facet: facet) else { return }
        navigate(id)
    }

    func setDisplayedTaskCompletion(_ item: PinkhaNativeSidebarItems.TaskItem,
                                    checked: Bool, presentedBy token: UUID) {
        guard acceptsContentPresentation(token, facet: .tasks),
              containsDisplayedContent(item.id, facet: .tasks) else { return }
        setTaskCompletion(item, checked: checked)
    }

    func prepareDisplayedAttachment(_ item: PinkhaNativeSidebarItems.AttachmentItem,
                                     presentedBy token: UUID) throws -> PinkhaNativeAttachmentPreview.Request {
        guard acceptsContentPresentation(token, facet: .attachments),
              containsDisplayedContent(item.id, facet: .attachments) else {
            throw PinkhaNativeAttachmentPreview.Failure.changed
        }
        return try prepareAttachmentPreview(item)
    }

    func prepareDisplayedLink(_ item: PinkhaNativeSidebarItems.LinkItem,
                              presentedBy token: UUID) throws -> PinkhaNativeLinkedDocument.Request {
        guard acceptsContentPresentation(token, facet: .links),
              containsDisplayedContent(item.id, facet: .links) else {
            throw PinkhaNativeLinkedDocument.Failure.changed
        }
        return try prepareLinkedDocument(item)
    }

    func beginFullDocumentLinkOccurrencesReview(presentedBy token: UUID) {
        guard acceptsContentPresentation(token, facet: .links) else { return }
        // The original review requires the entire native witness. A section's
        // subset must never be relabelled as the complete document input.
        retireSectionContents()
        beginLinkOccurrencesReview()
    }


    func updateOutlineQuery(_ query: String) {
        guard observing, isCurrent(), document.isOpened,
              !outlineQuery.utf8.elementsEqual(query.utf8) else { return }
        outlineQuery = query
        filteredOutlineScrollAnchorID = nil
        rebuildOutlineFilter()
    }

    func rememberOutlineScrollAnchor(_ id: String?, displayedQuery: String) {
        guard observing, isCurrent(), document.isOpened,
              outlineQuery.utf8.elementsEqual(displayedQuery.utf8) else { return }
        if outlineFilter.isFiltering {
            guard let id, outlineFilter.rows.contains(where: { $0.id.utf8.elementsEqual(id.utf8) }) else { return }
            filteredOutlineScrollAnchorID = id
        } else {
            // Keep the existing unfiltered preference behavior. A late scroll
            // callback from a different query cannot overwrite this anchor.
            state.outlineScrollAnchorID = id
        }
    }

    private func rebuildOutlineFilter() {
        // The ordinary outline already has visible rows. Do not project it
        // a second time on every native content update when filtering is off.
        let active = !outlineQuery.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
        let updated = PinkhaDocumentOutlineFilter(outline: active ? outline : nil,
            query: outlineQuery, collapsed: state.collapsedHeadingIDs)
        if outlineFilter != updated { outlineFilter = updated }
        if let id = filteredOutlineScrollAnchorID,
           !updated.rows.contains(where: { $0.id.utf8.elementsEqual(id.utf8) }) {
            filteredOutlineScrollAnchorID = nil
        }
        outlineFocus.refresh(outline: outline)
    }

    func toggle(_ blockID: String) {
        guard observing, isCurrent(), outline?.rows.contains(where: { $0.id == blockID }) == true else { return }
        if state.collapsedHeadingIDs.contains(blockID) { state.collapsedHeadingIDs.remove(blockID) }
        else { state.collapsedHeadingIDs.insert(blockID) }
        rows = outline?.visibleRows(collapsed: state.collapsedHeadingIDs) ?? []
        rebuildOutlineFilter()
    }

    func navigate(_ blockID: String) {
        guard observing, isCurrent(), document.isOpened, orderedBlockIDs.contains(blockID) else { return }
        guard canNavigate(blockID) else {
            error = PinkhaAuthoringStrings.text("This item is not currently visible in the editor. Expand its folded chapter and try again.")
            return
        }
        error = nil
        state.lastVisitedBlockID = blockID
        activeHeadingID = outline?.rows.contains(where: { $0.id == blockID }) == true
            ? blockID : headingByBlockID[blockID]
        jump(blockID)
    }

    func rememberFacetScrollAnchor(_ blockID: String?, facet: PinkhaSidebarDocumentFacet) {
        guard observing, isCurrent(), document.isOpened else { return }
        let liveIDs: Set<String>
        switch facet {
        case .outline, .search, .sources: return
        case .tasks: liveIDs = taskBlockIDs
        case .attachments: liveIDs = attachmentBlockIDs
        case .links: liveIDs = linkBlockIDs
        }
        var updated = state
        updated.rememberFacetScrollAnchor(blockID, facet: facet, liveBlockIDs: liveIDs)
        if updated != state { state = updated }
    }

    func editorDidScroll(firstVisibleBlockID: String) {
        guard observing, isCurrent() else { return }
        lastVisibleBlockID = firstVisibleBlockID
        let id = headingByBlockID[firstVisibleBlockID]
        if id != activeHeadingID { activeHeadingID = id }
    }

    var canChangeNativeChapters: Bool { changeChapter != nil }

    func setNativeChapter(_ blockID: String, expanded: Bool) {
        guard observing, isCurrent(), nativeChapters[blockID] != nil else { return }
        error = nil
        changeChapter?(blockID, expanded)
    }

    private var canRefreshSources: Bool {
        observing && isCurrent() && document.isOpened && state.isPresented
            && state.page == .document && state.documentFacet == .sources
    }

    // A rendered button may survive a coalesced close/reopen of the same model.
    func sourceRefreshAction(_ read: @escaping @MainActor () async throws -> Void)
        -> @MainActor () -> Task<Void, Never>? {
        let visit = sourceRefreshVisit
        return { [weak self] in
            guard let self, self.sourceRefreshVisit == visit else { return nil }
            return self.startSourceRefresh(read)
        }
    }

    // Claim the attempt in the button action, before the task can be delayed.
    // Leaving Sources retires it even if the same model immediately reopens.
    private func startSourceRefresh(_ read: @escaping @MainActor () async throws -> Void) -> Task<Void, Never>? {
        guard canRefreshSources else { return nil }
        let attempt = UUID()
        sourceRefreshAttempt = attempt
        sourceRefreshTask?.cancel()
        let task = Task { @MainActor [weak self] in
            guard self?.sourceRefreshAttempt == attempt else { return }
            defer {
                if let self, self.sourceRefreshAttempt == attempt {
                    self.sourceRefreshAttempt = nil
                    self.sourceRefreshTask = nil
                }
            }
            guard !Task.isCancelled, self?.canRefreshSources == true else { return }
            let failure: Error?
            do {
                try await read()
                failure = nil
            } catch is CancellationError {
                return
            } catch {
                failure = error
            }
            guard let self, self.sourceRefreshAttempt == attempt, !Task.isCancelled, self.canRefreshSources else { return }
            self.sourceRefreshFailure = failure.map { PinkhaAuthoringMessages.message(for: $0) }
        }
        sourceRefreshTask = task
        return task
    }

    func retireSourceRefresh() {
        sourceRefreshVisit = UUID()
        sourceRefreshAttempt = nil
        sourceRefreshTask?.cancel()
        sourceRefreshTask = nil
        if sourceRefreshFailure != nil { sourceRefreshFailure = nil }
    }

    func reportNavigationFailure(_ failure: Error) {
        guard observing, isCurrent() else { return }
        error = PinkhaAuthoringMessages.message(for: failure)
    }

    func retireSidebarPresentation() {
        sidebarPresentationID = UUID()
        retireSourceRefresh()
    }

    func invalidate() {
        retireSidebarPresentation()
        retireOutlineKeyboardVisit()
        libraryPresentationID = UUID()
        documentSearchVisit = UUID()
        sectionSearch.reset()
        retireSectionContents()
        cancelLinkOccurrencesReview()
        cancelSourceLocations()
        cancelDocumentSearch(clearQuery: true)
        observing = false
        cancelHeadingHierarchyReview()
        cancelHeadingDestinationReview()
        cancelHeadingMoveReview()
        cancelHeadingParagraphReview()
        headingMoveGeneration = UUID()
        subscriptions.removeAll()
        rows = []; activeHeadingID = nil; outline = nil
        outlineQuery = ""; filteredOutlineScrollAnchorID = nil
        outlineFocus.invalidate()
        rebuildOutlineFilter()
        nativeChapters = [:]; headingTraversal = nil; tasks = []; attachments = []; links = []
        taskBlockIDs = []; attachmentBlockIDs = []; linkBlockIDs = []
        orderedBlockIDs = []; headingByBlockID = [:]; lastVisibleBlockID = nil
        error = PinkhaAuthoringStrings.text("The document or window changed")
    }

    private func rebuild() {
        retireOutlineKeyboardVisit()
        // Retire before native validity and the equal-outline short circuit.
        // Coalesced content-only changes invalidate accepted reads as well.
        retireDocumentSearchPresentation()
        cancelLinkOccurrencesReview()
        // Retire this review even when a close/replacement notification can no
        // longer rebuild an editable document.
        cancelHeadingDestinationReview()
        guard observing, isCurrent(), document.isOpened else {
            retireSourceRefresh()
            outlineFocus.invalidate()
            retireSectionContents()
            sectionSearch.reset()
            return
        }
        headingMoveGeneration = UUID()
        cancelHeadingHierarchyReview()
        cancelHeadingMoveReview()
        cancelHeadingParagraphReview()
        cancelSourceLocations()
        cancelDocumentSearch()
        let blocks: [BlockInformation]
        let traversal: PinkhaNativeBlockTraversal
        do {
            traversal = try PinkhaNativeBlockTraversal(rootID: document.objectId,
                container: document.infoContainer)
            blocks = traversal.orderedBlocks
        } catch {
            rows = []; nativeChapters = [:]; headingTraversal = nil; tasks = []; attachments = []; links = []
            taskBlockIDs = []; attachmentBlockIDs = []; linkBlockIDs = []
            outline = nil; orderedBlockIDs = []; headingByBlockID = [:]; activeHeadingID = nil
            rebuildSectionContents(outline: nil)
            rebuildOutlineFilter()
            self.error = PinkhaAuthoringMessages.message(for: error)
            return
        }
        headingTraversal = traversal
        orderedBlockIDs = blocks.map(\.id)
        let items = PinkhaNativeSidebarItems(blocks: blocks, linkLabel: { link in
            // Use the same cached details and display rules as the original link
            // block. The existing document sync stream refreshes these labels.
            guard let details = document.detailsStorage.get(id: link.targetBlockID) else { return nil }
            let state = BlockLinkState(details: details, blockLink: link)
            return .init(title: state.titleText, archived: state.archived, deleted: state.deleted)
        }) { targetID in
            document.targetFileDetails(targetObjectId: targetID)?.name
        }
        taskBlockIDs = Set(items.tasks.map(\.id))
        attachmentBlockIDs = Set(items.attachments.map(\.id))
        linkBlockIDs = Set(items.links.map(\.id))
        if !tasks.elementsEqual(items.tasks, by: { PinkhaNativeTaskCompletion.sameTask($0, $1) }) { tasks = items.tasks }
        if attachments != items.attachments { attachments = items.attachments }
        if links != items.links { links = items.links }
        let headings = blocks.compactMap { block -> PinkhaDocumentOutline.Heading? in
            guard case .text(let text) = block.content else { return nil }
            let level: Int
            switch text.contentType {
            case .header, .toggleHeader: level = 1
            case .header2, .toggleHeader2: level = 2
            case .header3, .toggleHeader3: level = 3
            case .header4: level = 4
            default: return nil
            }
            return .init(id: block.id, title: text.text.isEmpty ? Loc.untitled : text.text, level: level)
        }
        let headingIDs = Set(headings.map(\.id))
        let chapters = Dictionary(uniqueKeysWithValues: blocks.compactMap { block -> (String, Bool)? in
            guard headingIDs.contains(block.id), block.content.isToggle, !block.childrenIds.isEmpty else { return nil }
            return (block.id, block.isToggled)
        })
        if nativeChapters != chapters { nativeChapters = chapters }
        do {
            let updated = try PinkhaDocumentOutline(headings: headings)
            var active: String?
            var byBlock: [String: String] = [:]
            byBlock.reserveCapacity(orderedBlockIDs.count)
            // Active position follows the original visible native rows, while
            // the outline above also retains headings inside closed chapters.
            for id in document.children.map(\.id) {
                if headingIDs.contains(id) { active = id }
                if let active { byBlock[id] = active }
            }
            headingByBlockID = byBlock
            var reconciled = state
            reconciled.reconcile(liveHeadingIDs: headingIDs, liveBlockIDs: Set(orderedBlockIDs),
                liveTaskIDs: taskBlockIDs, liveAttachmentIDs: attachmentBlockIDs, liveLinkIDs: linkBlockIDs)
            if reconciled != state { state = reconciled }
            if let lastVisibleBlockID {
                let active = byBlock[lastVisibleBlockID]
                if activeHeadingID != active { activeHeadingID = active }
            }
            error = nil
            // Tasks/files/links can change without any outline change. Accept
            // their complete native snapshot before the original early return.
            rebuildSectionContents(outline: updated)
            // String equality folds canonical Unicode spellings. The focus and
            // its callbacks must instead retain the current native ID/title bytes.
            let sameOutlineBytes = zip(updated.rows, outline?.rows ?? []).allSatisfy { pair in
                pair.0.id.utf8.elementsEqual(pair.1.id.utf8)
                    && pair.0.heading.title.utf8.elementsEqual(pair.1.heading.title.utf8)
            }
            guard updated != outline || !sameOutlineBytes else { return }
            outline = updated
            rows = updated.visibleRows(collapsed: state.collapsedHeadingIDs)
            rebuildOutlineFilter()
            if let activeHeadingID, !headings.contains(where: { $0.id == activeHeadingID }) {
                self.activeHeadingID = nil
            }
            error = nil
        } catch {
            outlineFocus.invalidate()
            rebuildSectionContents(outline: nil)
            self.error = PinkhaAuthoringStrings.text("Unable to display the outline")
        }
    }

    private func persist() {
        guard observing, isCurrent(), let preferenceKey,
              let data = try? JSONEncoder().encode(state) else { return }
        preferences.set(data, forKey: preferenceKey)
    }
}


/// The real heading Button and horizontal key handler share this captured
/// action. No retained closure can adopt a later render, model or native input.
@MainActor
final class PinkhaOutlineKeyboardRenderedAction {
    enum Result {
        case focus(String)
        case disclosure(PinkhaOutlineKeyboardFocusReceipt)
    }

    private weak var renderedSidebar: PinkhaAuthoringSidebarModel?
    private let identity: ObjectIdentifier
    private let snapshot: PinkhaAuthoringSidebarModel.OutlineKeyboardSnapshot?
    private let rowID: String

    init(sidebar: PinkhaAuthoringSidebarModel,
         snapshot: PinkhaAuthoringSidebarModel.OutlineKeyboardSnapshot?, rowID: String) {
        renderedSidebar = sidebar
        identity = ObjectIdentifier(sidebar)
        self.snapshot = snapshot
        self.rowID = rowID
    }

    /// Installed on the original Button; Return/Space keep that Button's
    /// activation behavior and its original native reveal route.
    func selectionCallback(in sidebar: PinkhaAuthoringSidebarModel) -> () -> Void {
        { [weak sidebar, self] in
            guard let sidebar, let snapshot = currentSnapshot(in: sidebar) else { return }
            sidebar.navigateDisplayedOutline(rowID, presentedBy: snapshot.presentation)
        }
    }

    func performKey(in sidebar: PinkhaAuthoringSidebarModel,
                    key: PinkhaDocumentOutlineKeyboardNavigation.Key,
                    direction: PinkhaDocumentOutlineKeyboardNavigation.Direction,
                    focusedID: String?) -> Result? {
        guard let focusedID, focusedID.utf8.elementsEqual(rowID.utf8),
              let snapshot = currentSnapshot(in: sidebar) else { return nil }
        return sidebar.performOutlineKeyboardAction(snapshot, from: rowID, key: key, direction: direction)
    }

    private func currentSnapshot(in sidebar: PinkhaAuthoringSidebarModel)
        -> PinkhaAuthoringSidebarModel.OutlineKeyboardSnapshot? {
        guard let renderedSidebar, renderedSidebar === sidebar,
              ObjectIdentifier(sidebar) == identity, let snapshot,
              snapshot.navigation.contains(rowID),
              sidebar.acceptsOutlineKeyboardSnapshot(snapshot) else { return nil }
        return snapshot
    }
}

/// A disclosure can preserve only the focus already owned by its originating
/// row. The actual presentation-change callback consumes this receipt once,
/// including on rejection. It never requests focus after a lost/changed owner.
@MainActor
final class PinkhaOutlineKeyboardFocusReceipt {
    private weak var sidebar: PinkhaAuthoringSidebarModel?
    private let identity: ObjectIdentifier
    private let before: PinkhaAuthoringSidebarModel.OutlineKeyboardSnapshot
    private let after: PinkhaAuthoringSidebarModel.OutlineKeyboardSnapshot
    private let originID: String
    private let targetID: String
    private var consumed = false

    fileprivate init(sidebar: PinkhaAuthoringSidebarModel,
                     before: PinkhaAuthoringSidebarModel.OutlineKeyboardSnapshot,
                     after: PinkhaAuthoringSidebarModel.OutlineKeyboardSnapshot,
                     originID: String, targetID: String) {
        self.sidebar = sidebar
        identity = ObjectIdentifier(sidebar)
        self.before = before
        self.after = after
        self.originID = originID
        self.targetID = targetID
    }

    func retains(focusedID: String?) -> Bool {
        !consumed && focusedID.map { $0.utf8.elementsEqual(originID.utf8) } == true
    }

    func consume(in currentSidebar: PinkhaAuthoringSidebarModel,
                 previousPresentation: UUID, currentPresentation: UUID,
                 focusedID: String?) -> String? {
        guard !consumed else { return nil }
        consumed = true
        guard let sidebar, sidebar === currentSidebar,
              ObjectIdentifier(currentSidebar) == identity,
              previousPresentation == before.presentation,
              currentPresentation == after.presentation,
              before.visit == after.visit,
              focusedID.map({ $0.utf8.elementsEqual(originID.utf8) }) == true,
              after.navigation.contains(targetID),
              currentSidebar.acceptsOutlineKeyboardSnapshot(after) else { return nil }
        return targetID
    }
}

enum PinkhaAuthoringStrings {
    static func text(_ hebrew: String, _ english: String, locale: Locale = .current) -> String {
        locale.language.languageCode?.identifier == "he" ? hebrew : english
    }

    static func text(_ key: String.LocalizationValue, locale: Locale = .current) -> String {
        String(localized: key, table: "PinkhaAuthoringSidebar", bundle: .main, locale: locale)
    }
}

/// The original rendered-visit check shared by Recent and Search actions.
/// This local identity never substitutes for the Host's native Context.
@MainActor
private final class PinkhaAuthoringLibraryRenderedVisit {
    let libraryPresentationID: UUID
    private let sidebarIdentity: ObjectIdentifier
    private(set) weak var sidebar: PinkhaAuthoringSidebarModel?

    init(sidebar: PinkhaAuthoringSidebarModel) {
        libraryPresentationID = sidebar.libraryPresentationID
        sidebarIdentity = ObjectIdentifier(sidebar)
        self.sidebar = sidebar
    }

    func isCurrent(for candidate: PinkhaAuthoringSidebarModel?) -> Bool {
        guard let candidate, let sidebar, sidebar === candidate,
              ObjectIdentifier(candidate) == sidebarIdentity,
              candidate.libraryPresentationID == libraryPresentationID,
              candidate.state.page == .library, candidate.state.isPresented,
              candidate.supportsLibraryNavigation else { return false }
        return true
    }
}

/// A rendered UI action retains its original local visit; it is not native
/// account, document or presentation authority. The Host still validates its
/// original Context before admission and after the real sheet dismissal.
@MainActor
final class PinkhaAuthoringLibraryRenderedAction {
    let destination: PinkhaAuthoringLibraryDestination
    let libraryPresentationID: UUID
    private let visit: PinkhaAuthoringLibraryRenderedVisit
    private var renderedSidebar: PinkhaAuthoringSidebarModel? { visit.sidebar }

    init(sidebar: PinkhaAuthoringSidebarModel, destination: PinkhaAuthoringLibraryDestination) {
        self.destination = destination
        visit = PinkhaAuthoringLibraryRenderedVisit(sidebar: sidebar)
        libraryPresentationID = visit.libraryPresentationID
    }

    /// This exact captured closure is installed as the real Button action.
    func callback(_ open: @escaping (PinkhaAuthoringLibraryRenderedAction) -> Void) -> () -> Void {
        { [self] in
            guard isCurrent(for: renderedSidebar) else { return }
            open(self)
        }
    }

    /// Called by the actual Host before it samples native scope or begins a
    /// request. A live old Sidebar cannot be rebound to another mounted model.
    func withCurrentSidebar(_ sidebar: PinkhaAuthoringSidebarModel?,
                            perform: (PinkhaAuthoringLibraryDestination) -> Void) {
        guard isCurrent(for: sidebar) else { return }
        perform(destination)
    }

    private func isCurrent(for sidebar: PinkhaAuthoringSidebarModel?) -> Bool {
        visit.isCurrent(for: sidebar)
    }
}

/// The actual Search Button and Host both use this captured original visit.
@MainActor
final class PinkhaAuthoringLibrarySearchRenderedAction {
    private let visit: PinkhaAuthoringLibraryRenderedVisit
    var libraryPresentationID: UUID { visit.libraryPresentationID }

    init(sidebar: PinkhaAuthoringSidebarModel) {
        visit = PinkhaAuthoringLibraryRenderedVisit(sidebar: sidebar)
    }

    func callback(_ open: @escaping (PinkhaAuthoringLibrarySearchRenderedAction) -> Void) -> () -> Void {
        { [self] in
            guard visit.isCurrent(for: visit.sidebar) else { return }
            open(self)
        }
    }

    func withCurrentSidebar(_ sidebar: PinkhaAuthoringSidebarModel?, perform: () -> Void) {
        guard visit.isCurrent(for: sidebar) else { return }
        perform()
    }
}

/// Captured by the actual chapter/submit/result Button before admission.
/// A retained closure cannot sample a replacement Sidebar visit or search.
@MainActor
final class PinkhaDocumentSectionSearchRenderedAction {
    enum Operation {
        case chapter(String, outline: UUID)
        case section(String, content: UUID)
        case wholeDocument, submit, clear
        case match(PinkhaDocumentSectionSearch.MatchAction)
    }

    private weak var sidebar: PinkhaAuthoringSidebarModel?
    private let identity: ObjectIdentifier
    private let visit: UUID
    private let presentation: UUID
    private let operation: Operation

    init(sidebar: PinkhaAuthoringSidebarModel, operation: Operation) {
        self.sidebar = sidebar
        identity = ObjectIdentifier(sidebar)
        visit = sidebar.documentSearchVisit
        presentation = sidebar.sectionSearch.presentationID
        self.operation = operation
    }

    func callback() -> () -> Void {
        { [self] in
            guard let sidebar, ObjectIdentifier(sidebar) == identity else { return }
            sidebar.performSectionSearchAction(operation, visit: visit, presentation: presentation)
        }
    }
}

/// This is the SAME captured-action factory used by the chapter Buttons and
/// original-model fixtures. It does not retain or admit a replacement Sidebar.
@MainActor
final class PinkhaDocumentSectionLinkRenderedAction {
    enum Operation {
        case begin
        case close(UUID)
        case perform(PinkhaDocumentSectionLinkReview.Action)
    }

    private weak var sidebar: PinkhaAuthoringSidebarModel?
    private let identity: ObjectIdentifier
    private let visit: UUID
    private let presentation: UUID
    private let operation: Operation

    init(sidebar: PinkhaAuthoringSidebarModel, operation: Operation) {
        self.sidebar = sidebar
        identity = ObjectIdentifier(sidebar)
        visit = sidebar.sectionLinkVisit
        presentation = sidebar.sectionContents.presentationID
        self.operation = operation
    }

    func callback(openLinkedDocument: ((PinkhaNativeLinkedDocument.Request) -> Void)? = nil) -> () -> Void {
        { [self] in
            guard let sidebar, ObjectIdentifier(sidebar) == identity else { return }
            sidebar.performSectionLinkAction(operation, visit: visit, presentation: presentation,
                                             openLinkedDocument: openLinkedDocument)
        }
    }
}

/// The Library opens the original Space widgets at their normal screen size.
struct PinkhaAuthoringSidebarView: View {
    @ObservedObject var model: PinkhaAuthoringSidebarModel
    @Environment(\.locale) private var locale
    @Environment(\.layoutDirection) private var direction
    @FocusState private var keyboardFocusedID: String?
    @State private var outlineKeyboardFocusReceipt: PinkhaOutlineKeyboardFocusReceipt?
    @Namespace private var rotorNamespace
    var openLibrary: ((PinkhaAuthoringLibraryRenderedAction) -> Void)?
    var openAuthoringAction: ((PinkhaAuthoringAction) -> Void)?
    var refreshSources: (@MainActor () async throws -> Void)?
    var close: (() -> Void)?
    var openAssociation: ((PinkhaNativeDocumentAssociation.Request) -> Void)?
    var openBacklinks: ((PinkhaNativeBacklinks.Request) -> Void)?
    var openLinkedDocument: ((PinkhaNativeLinkedDocument.Request) -> Void)?
    var openAttachmentPreview: ((PinkhaNativeAttachmentPreview.Request) -> Void)?
    var openSourceLocation: ((PinkhaNativeSourceLocations.Request) -> Void)?
    var openLibraryRecent: ((PinkhaAuthoringLibraryRenderedAction) -> Void)?
    var openLibrarySearch: ((PinkhaAuthoringLibrarySearchRenderedAction) -> Void)?
    var libraryNavigationIsAvailable: Bool

    init(model: PinkhaAuthoringSidebarModel, openAuthoringAction: ((PinkhaAuthoringAction) -> Void)? = nil,
         refreshSources: (@MainActor () async throws -> Void)? = nil, close: (() -> Void)? = nil,
         openAssociation: ((PinkhaNativeDocumentAssociation.Request) -> Void)? = nil,
         openBacklinks: ((PinkhaNativeBacklinks.Request) -> Void)? = nil,
         openLinkedDocument: ((PinkhaNativeLinkedDocument.Request) -> Void)? = nil,
         openAttachmentPreview: ((PinkhaNativeAttachmentPreview.Request) -> Void)? = nil,
         openSourceLocation: ((PinkhaNativeSourceLocations.Request) -> Void)? = nil,
         openLibraryRecent: ((PinkhaAuthoringLibraryRenderedAction) -> Void)? = nil,
         openLibrarySearch: ((PinkhaAuthoringLibrarySearchRenderedAction) -> Void)? = nil,
         libraryNavigationIsAvailable: Bool = true,
         openLibrary: ((PinkhaAuthoringLibraryRenderedAction) -> Void)? = nil) {
        self.model = model
        self.openAuthoringAction = openAuthoringAction
        self.refreshSources = refreshSources
        self.close = close
        self.openAssociation = openAssociation
        self.openBacklinks = openBacklinks
        self.openLinkedDocument = openLinkedDocument
        self.openAttachmentPreview = openAttachmentPreview
        self.openSourceLocation = openSourceLocation
        self.openLibraryRecent = openLibraryRecent
        self.openLibrarySearch = openLibrarySearch
        self.libraryNavigationIsAvailable = libraryNavigationIsAvailable
        self.openLibrary = openLibrary
    }

    private func librarySearchAction(_ open: @escaping (PinkhaAuthoringLibrarySearchRenderedAction) -> Void) -> some View {
        let action = PinkhaAuthoringLibrarySearchRenderedAction(sidebar: model)
        return libraryRow(text("Search this space"), asset: .X24.search,
            identifier: "pinkha.authoring.library.search", action: action.callback(open))
    }

    @ViewBuilder
    private func libraryRecentActions(_ open: @escaping (PinkhaAuthoringLibraryRenderedAction) -> Void) -> some View {
        let recentOpen = PinkhaAuthoringLibraryRenderedAction(sidebar: model, destination: .recentOpen)
        let recentEdit = PinkhaAuthoringLibraryRenderedAction(sidebar: model, destination: .recentEdit)
        libraryRow(RecentWidgetType.recentOpen.title, asset: .X24.date,
            identifier: "pinkha.authoring.library.recent-open", action: recentOpen.callback(open))
        libraryRow(RecentWidgetType.recentEdit.title, asset: .X24.edit,
            identifier: "pinkha.authoring.library.recent-edit", action: recentEdit.callback(open))
    }

    private func libraryRow(_ title: String, asset: ImageAsset, identifier: String,
                            action: @escaping () -> Void) -> some View {
        actionRow(title, asset: asset, identifier: identifier, action: action)
            .disabled(!libraryNavigationIsAvailable || !model.supportsLibraryNavigation)
    }

    /// The original settings row, inset like every original list in a sheet.
    private func actionRow(_ title: String, asset: ImageAsset,
                           decoration: SettingsSectionItemView.Decoration? = .arrow(),
                           identifier: String, action: @escaping () -> Void) -> some View {
        SettingsSectionItemView(name: title, imageAsset: asset, decoration: decoration, onTap: action)
            .accessibilityIdentifier(identifier)
            .padding(.horizontal, 16)
    }

    var body: some View {
        VStack(spacing: 0) {
            pageHeader
            // Only this header owns the gesture; editor and Library gestures stay original.
            .simultaneousGesture(DragGesture(minimumDistance: 24).onEnded { value in
                guard abs(value.translation.width) > max(48, abs(value.translation.height) * 1.5) else { return }
                let next = direction == .rightToLeft ? value.translation.width > 0 : value.translation.width < 0
                model.state.page = next ? .document : .library
            })
            Group {
                if model.state.page == .library {
                    ScrollView {
                        VStack(spacing: 0) {
                            if let openLibrary {
                                let action = PinkhaAuthoringLibraryRenderedAction(sidebar: model, destination: .library)
                                libraryRow(text("Open library"), asset: .X24.allObjects,
                                    identifier: "pinkha.authoring.openNativeLibrary", action: action.callback(openLibrary))
                            }
                            if let openLibrarySearch { librarySearchAction(openLibrarySearch) }
                            if let openLibraryRecent { libraryRecentActions(openLibraryRecent) }
                        }
                    }
                }
                else { documentContents }
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)

        }
        .accessibilityIdentifier("pinkha.authoring.sidebar")
        .onChange(of: model.state.page) { _, page in
            keyboardFocusedID = nil
            if page != .document {
                model.cancelDocumentSearch(); model.cancelHeadingMoveReview(); model.cancelHeadingParagraphReview()
                model.cancelHeadingHierarchyReview(); model.cancelHeadingDestinationReview()
            }
        }
        .onChange(of: model.state.documentFacet) { _, facet in
            keyboardFocusedID = nil
            if facet != .search { model.cancelDocumentSearch() }
            if facet != .outline {
                model.cancelHeadingMoveReview(); model.cancelHeadingParagraphReview(); model.cancelHeadingHierarchyReview(); model.cancelHeadingDestinationReview()
            }
        }
        .onDisappear {
            keyboardFocusedID = nil
            model.retireDocumentSearchPresentation(resetScope: true)
            model.retireSectionContents()
            model.cancelLinkOccurrencesReview()
            model.cancelDocumentSearch()
            model.cancelHeadingMoveReview()
            model.cancelHeadingParagraphReview()
            model.cancelHeadingHierarchyReview(); model.cancelHeadingDestinationReview()
        }
    }

    /// Tab titles of the original ObjectCoverPicker, with the sheet's close button.
    private var pageHeader: some View {
        HStack(spacing: 0) {
            HStack(spacing: 0) {
                pageTab(.library, title: text("Library"))
                pageTab(.document, title: text("Document"))
            }
            .accessibilityElement(children: .contain)
            .accessibilityLabel(text("Navigation"))
            .accessibilityIdentifier("pinkha.authoring.sidebar.page")
            documentSearchButton
            if let close {
                Button { model.retireDocumentSearchPresentation(resetScope: true); model.retireSectionContents(); model.cancelLinkOccurrencesReview(); model.cancelHeadingDestinationReview(); close() } label: {
                    PinkhaInspectorIcon(asset: .X24.close)
                }
                .buttonStyle(.plain)
                .accessibilityLabel(text("Close navigation sidebar"))
                .accessibilityIdentifier("pinkha.authoring.sidebar.close")
            }
        }
        .frame(height: 48)
        .padding(.horizontal, 8)
        .fixTappableArea()
    }

    /// Search sits here as an icon: with it among the pills, the last one was cut in the narrow sidebar.
    private var documentSearchButton: some View {
        let isDocument = model.state.page == .document
        let selected = model.state.documentFacet == .search
        return Button {
            UISelectionFeedbackGenerator().selectionChanged()
            model.state.documentFacet = .search
        } label: {
            Image(asset: .X24.search)
                .foregroundStyle(selected ? Color.Control.primary : Color.Control.secondary)
                .frame(width: 44, height: 44)
                .fixTappableArea()
        }
        .buttonStyle(.plain)
        // Keeps its place on the library page, so the page tabs do not jump.
        .opacity(isDocument ? 1 : 0)
        .disabled(!isDocument)
        .accessibilityHidden(!isDocument)
        .accessibilityLabel(text("Search this document"))
        .accessibilityAddTraits(selected ? .isSelected : [])
        .accessibilityIdentifier("pinkha.authoring.sidebar.search")
    }

    private func pageTab(_ page: PinkhaSidebarPage, title: String) -> some View {
        let selected = model.state.page == page
        return Button {
            UISelectionFeedbackGenerator().selectionChanged()
            model.state.page = page
        } label: {
            AnytypeText(title, style: .uxBodyRegular)
                .foregroundStyle(selected ? Color.Control.primary : Color.Control.secondary)
                .lineLimit(1)
                .frame(maxWidth: .infinity, minHeight: 44)
                .fixTappableArea()
        }
        .buttonStyle(.plain)
        .accessibilityAddTraits(selected ? .isSelected : [])
    }

    private var documentContents: some View {
        VStack(spacing: 0) {
            documentFacetPicker
            sectionContentsControls

            if model.state.documentFacet == .outline, let review = model.headingMoveReview {
                headingMoveControls(review)
            }
            if model.state.documentFacet == .outline, let review = model.chapterMoveReview {
                chapterMoveControls(review)
            }
            if model.state.documentFacet == .outline, let review = model.headingParagraphReview {
                headingParagraphControls(review)
            }
            if model.state.documentFacet == .outline, let review = model.headingHierarchyReview {
                headingHierarchyControls(review)
            }
            if model.state.documentFacet == .outline, let review = model.headingDestinationReview {
                headingDestinationControls(review)
            }

            switch model.state.documentFacet {
            case .outline: outline
            case .tasks: tasks
            case .attachments: attachments
            case .links: links
            case .search: documentSearch
            case .sources: documentAssociations
            }
        }
    }

    /// One flat block above the list: title, close button, then its rows.
    private func reviewPanel<Content: View>(_ title: String, cancelLabel: String, cancelID: String,
                                            identifier: String, cancel: @escaping () -> Void,
                                            @ViewBuilder content: () -> Content) -> some View {
        VStack(alignment: .leading, spacing: 0) {
            PinkhaInspectorHeader(title: title, closeLabel: cancelLabel, closeID: cancelID, close: cancel)
            content()
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .newDivider()
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier(identifier)
    }

    private func reviewSubject(_ title: String, identifier: String) -> some View {
        AnytypeText(title.isEmpty ? Loc.untitled : title, style: .previewTitle2Medium)
            .foregroundStyle(Color.Text.primary)
            .lineLimit(2)
            .multilineTextAlignment(.leading)
            .padding(.horizontal, 16)
            .accessibilityIdentifier(identifier)
    }

    private func headingDestinationControls(_ review: PinkhaAuthoringSidebarModel.HeadingDestinationReview) -> some View {
        reviewPanel(text("Move to chosen heading"), cancelLabel: text("Cancel move"),
            cancelID: "pinkha.authoring.heading.destination.cancel",
            identifier: "pinkha.authoring.heading.destination.review",
            cancel: { model.cancelHeadingDestinationReview(reviewID: review.id) }) {
            reviewSubject(review.catalog.title, identifier: "pinkha.authoring.heading.destination.title")
            PinkhaInspectorNotice(text("The heading and its \(review.catalog.nestedBlockCount) nested blocks will move together."))
            if let target = review.target {
                PinkhaInspectorNotice(text("Destination: \(target.title.isEmpty ? Loc.untitled : target.title)"))
                    .accessibilityIdentifier("pinkha.authoring.heading.destination.selected")
                ForEach(review.requests, id: \.id) { request in
                    Button {
                        model.moveHeadingToDestination(requestID: request.id, reviewID: review.id)
                    } label: {
                        PinkhaInspectorRow(title: headingDestinationPlacementTitle(request.snapshot.placement))
                    }
                    .buttonStyle(.plain)
                    .accessibilityIdentifier("pinkha.authoring.heading.destination.confirm.\(request.snapshot.placement.rawValue)")
                }
                Button { model.chooseAnotherHeadingDestination(reviewID: review.id) } label: {
                    PinkhaInspectorRow(title: text("Choose another destination"), showsDivider: false)
                }
                .buttonStyle(.plain)
                .accessibilityIdentifier("pinkha.authoring.heading.destination.chooseAgain")
            } else {
                ListSectionHeaderView(title: text("Choose a destination heading in this document"),
                                      increasedTopPadding: false, bottomPadding: 4)
                    .padding(.horizontal, 16)
                ScrollView {
                    LazyVStack(alignment: .leading, spacing: 0) {
                        ForEach(review.catalog.choices) { choice in
                            Button {
                                model.chooseHeadingDestination(targetID: choice.id, reviewID: review.id)
                            } label: {
                                PinkhaInspectorRow(title: choice.title.isEmpty ? Loc.untitled : choice.title,
                                                   subtitles: [text("Heading \(choice.headingLevel)")])
                            }
                            .buttonStyle(.plain)
                            .accessibilityIdentifier("pinkha.authoring.heading.destination.target.\(choice.id)")
                        }
                    }
                }
                .frame(maxHeight: 220)
                .accessibilityIdentifier("pinkha.authoring.heading.destination.choices")
            }
        }
    }

    private func headingDestinationPlacementTitle(_ placement: PinkhaHeadingDestinationIntent.Placement) -> String {
        switch placement {
        case .before: text("Move before destination heading")
        case .after: text("Move after destination heading")
        case .lastChild: text("Move as destination heading's last child")
        }
    }

    private func headingHierarchyControls(_ review: PinkhaAuthoringSidebarModel.HeadingHierarchyReview) -> some View {
        reviewPanel(text("Change heading parent"), cancelLabel: text("Cancel parent change"),
            cancelID: "pinkha.authoring.heading.hierarchy.cancel",
            identifier: "pinkha.authoring.heading.hierarchy.review",
            cancel: { model.cancelHeadingHierarchyReview(reviewID: review.id) }) {
            reviewSubject(review.title, identifier: "pinkha.authoring.heading.hierarchy.title")
            if let first = review.requests.first {
                PinkhaInspectorNotice(text("The heading and its \(first.snapshot.nestedBlockCount) nested blocks will move together."))
            }
            ForEach(review.requests, id: \.id) { request in
                let nests = request.snapshot.operation == .nestUnderPreviousHeading
                Button {
                    model.changeHeadingParent(requestID: request.id, reviewID: review.id)
                } label: {
                    PinkhaInspectorRow(
                        title: nests ? text("Nest under previous sibling heading") : text("Move out after parent heading"),
                        subtitles: [request.snapshot.targetTitle.isEmpty ? Loc.untitled : request.snapshot.targetTitle],
                        icon: nests ? .X24.Arrow.down : .X24.Arrow.up)
                }
                .buttonStyle(.plain)
                .accessibilityIdentifier("pinkha.authoring.heading.hierarchy.\(request.snapshot.operation.rawValue).\(request.snapshot.blockID)")
            }
        }
    }

    private func headingParagraphControls(_ review: PinkhaAuthoringSidebarModel.HeadingParagraphReview) -> some View {
        reviewPanel(text("Add paragraph after heading"), cancelLabel: text("Cancel insertion"),
            cancelID: "pinkha.authoring.heading.paragraph.cancel",
            identifier: "pinkha.authoring.heading.paragraph.review",
            cancel: { model.cancelHeadingParagraphReview(reviewID: review.id) }) {
            reviewSubject(review.title, identifier: "pinkha.authoring.heading.paragraph.title")
            StandardButton(.text(text("Add paragraph")), style: .primaryMedium) {
                model.insertHeadingParagraph(reviewID: review.id)
            }
            .accessibilityIdentifier("pinkha.authoring.heading.paragraph.confirm")
            .padding(.horizontal, 16)
            .padding(.vertical, 12)
        }
    }

    private func chapterMoveControls(_ review: PinkhaAuthoringSidebarModel.ChapterMoveReview) -> some View {
        reviewPanel(text("Move chapter"), cancelLabel: text("Cancel move"),
            cancelID: "pinkha.authoring.chapter.move.cancel",
            identifier: "pinkha.authoring.chapter.move.review",
            cancel: { model.cancelChapterMoveReview(reviewID: review.id) }) {
            reviewSubject(review.title, identifier: "pinkha.authoring.chapter.move.title")
            if review.hasText {
                PinkhaInspectorNotice(text("The chapter moves together with its text."))
            }
            ForEach(review.options) { option in
                Button { model.moveChapter(option, reviewID: review.id) } label: { chapterMoveRow(option) }
                    .buttonStyle(.plain)
            }
            if review.target != nil {
                Button { model.chooseChapterDestination(nil, reviewID: review.id) } label: {
                    PinkhaInspectorRow(title: text("Choose another destination"), showsDivider: false)
                }
                .buttonStyle(.plain)
                .accessibilityIdentifier("pinkha.authoring.chapter.move.chooseAgain")
            } else if !review.choices.isEmpty {
                ListSectionHeaderView(title: text("Where should the chapter move?"),
                                      increasedTopPadding: false, bottomPadding: 4)
                    .padding(.horizontal, 16)
                ScrollView {
                    LazyVStack(alignment: .leading, spacing: 0) {
                        ForEach(review.choices) { choice in
                            Button { model.chooseChapterDestination(choice.id, reviewID: review.id) } label: {
                                PinkhaInspectorRow(title: choice.title.isEmpty ? Loc.untitled : choice.title,
                                                   subtitles: [text("Heading \(choice.level)")])
                            }
                            .buttonStyle(.plain)
                            .accessibilityIdentifier("pinkha.authoring.chapter.move.target.\(choice.id)")
                        }
                    }
                }
                .frame(maxHeight: 220)
                .accessibilityIdentifier("pinkha.authoring.chapter.move.choices")
            }
        }
    }

    private func chapterMoveRow(_ option: PinkhaAuthoringSidebarModel.ChapterMoveReview.Option) -> some View {
        let neighbor = option.move.neighborTitle.isEmpty ? Loc.untitled : option.move.neighborTitle
        let isBefore = switch option.placement {
        case .up, .before: true
        case .down, .after: false
        }
        let title = isBefore ? text("Before “\(neighbor)”")
            : option.move.endsInsideNeighbor ? text("At the end of “\(neighbor)”") : text("After “\(neighbor)”")
        return PinkhaInspectorRow(title: title,
                                  icon: isBefore ? .X24.Arrow.up : .X24.Arrow.down)
            .accessibilityIdentifier("pinkha.authoring.chapter.move.\(isBefore ? "before" : "after")")
    }

    private func headingMoveControls(_ review: PinkhaAuthoringSidebarModel.HeadingMoveReview) -> some View {
        reviewPanel(text("Move heading and nested blocks"), cancelLabel: text("Cancel move"),
            cancelID: "pinkha.authoring.heading.move.cancel",
            identifier: "pinkha.authoring.heading.move.review",
            cancel: { model.cancelHeadingMoveReview(reviewID: review.id) }) {
            reviewSubject(review.title, identifier: "pinkha.authoring.heading.move.title")
            if let first = review.snapshots.first {
                PinkhaInspectorNotice(text("Includes \(first.nestedBlockCount) nested blocks"))
            }
            ForEach(review.snapshots, id: \.direction) { snapshot in
                Button {
                    model.moveHeading(snapshot, reviewID: review.id)
                } label: {
                    PinkhaInspectorRow(
                        title: snapshot.direction == .up
                            ? text("Before previous sibling block") : text("After next sibling block"),
                        icon: snapshot.direction == .up ? .X24.Arrow.up : .X24.Arrow.down)
                }
                .buttonStyle(.plain)
                .accessibilityIdentifier("pinkha.authoring.heading.move.\(snapshot.direction.rawValue).\(snapshot.blockID)")
            }
        }
    }


    @ViewBuilder
    private var sectionContentsControls: some View {
        let presentationID = model.sectionContents.presentationID
        if let section = model.displayedSectionContents {
            let search = PinkhaDocumentSectionSearchRenderedAction(sidebar: model,
                operation: .section(section.root.id, content: presentationID))
            let show = { (facet: PinkhaSidebarDocumentFacet) in
                model.showSectionContentsFacet(facet, presentedBy: presentationID)
            }
            reviewPanel(text("Section contents"), cancelLabel: text("Whole document"),
                cancelID: "pinkha.authoring.section.clear",
                identifier: "pinkha.authoring.section.contents",
                cancel: { model.showFullDocumentContents(presentedBy: presentationID) }) {
                breadcrumbs(section.breadcrumbs.map(\.heading.title))
                    .accessibilityIdentifier("pinkha.authoring.section.breadcrumbs")
                ScrollView(.horizontal, showsIndicators: false) {
                    HStack(spacing: 0) {
                        facetPill(text("Tasks \(section.taskIDs.count)"),
                                  selected: model.state.documentFacet == .tasks) { show(.tasks) }
                            .accessibilityIdentifier("pinkha.authoring.section.tasks")
                        facetPill(text("Files \(section.attachmentIDs.count)"),
                                  selected: model.state.documentFacet == .attachments) { show(.attachments) }
                            .accessibilityIdentifier("pinkha.authoring.section.files")
                        facetPill(text("Links \(section.linkIDs.count)"),
                                  selected: model.state.documentFacet == .links) { show(.links) }
                            .accessibilityIdentifier("pinkha.authoring.section.links")
                        facetPill(text("Back to outline"), selected: false) { show(.outline) }
                    }
                    .padding(.horizontal, 6)
                    .padding(.vertical, 6)
                }
                actionRow(text("Search this chapter"), asset: .X24.search, decoration: nil,
                    identifier: "pinkha.authoring.section.search", action: search.callback())
            }
        } else if model.sectionContents.scopeWasRemoved {
            HStack(alignment: .top, spacing: 0) {
                PinkhaInspectorNotice(text("The section is no longer available. Tasks, files and links now cover the whole document. The outline keeps its existing focus and filter."))
                Button { model.showFullDocumentContents(presentedBy: presentationID) } label: {
                    PinkhaInspectorIcon(asset: .X24.close)
                }
                .buttonStyle(.plain)
                .accessibilityLabel(text("Dismiss notice"))
                .padding(.trailing, 8)
            }
            .newDivider()
            .accessibilityElement(children: .contain)
            .accessibilityIdentifier("pinkha.authoring.section.removed")
        }
    }

    private func breadcrumbs(_ titles: [String]) -> some View {
        AnytypeText(titles.joined(separator: " › "), style: .relation2Regular)
            .foregroundStyle(Color.Text.secondary)
            .multilineTextAlignment(.leading)
            .fixedSize(horizontal: false, vertical: true)
            .padding(.horizontal, 16)
    }

    /// The type pills under the original GlobalSearchView search field.
    private func facetPill(_ title: String, selected: Bool, horizontalPadding: CGFloat = 10,
                           action: @escaping () -> Void) -> some View {
        Button {
            UISelectionFeedbackGenerator().selectionChanged()
            action()
        } label: {
            AnytypeText(title, style: .uxTitle2Medium)
                .foregroundStyle(selected ? Color.Text.inversion : Color.Text.secondary)
                .lineLimit(1)
                .padding(.vertical, 6)
                .padding(.horizontal, horizontalPadding)
                .background(selected ? Color.Control.secondary : .clear)
                .clipShape(.rect(cornerRadius: 16))
                .fixTappableArea()
        }
        .buttonStyle(.plain)
        .animation(.easeInOut, value: selected)
        .accessibilityAddTraits(selected ? .isSelected : [])
    }

    private var documentFacetPicker: some View {
        VStack(spacing: 0) {
            // The sidebar can be only 280 points wide: tighten the pills before letting them scroll.
            ViewThatFits(in: .horizontal) {
                facetPills(horizontalPadding: 10)
                facetPills(horizontalPadding: 6)
                ScrollViewReader { proxy in
                    ScrollView(.horizontal, showsIndicators: false) { facetPills(horizontalPadding: 10) }
                        .onAppear { proxy.scrollTo(model.state.documentFacet) }
                        .onChange(of: model.state.documentFacet) { _, facet in
                            withAnimation { proxy.scrollTo(facet) }
                        }
                }
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            .newDivider()
            .accessibilityElement(children: .contain)
            .accessibilityLabel(text("Document contents"))
            .accessibilityIdentifier("pinkha.authoring.sidebar.documentFacet")
            if let openAuthoringAction {
                switch model.state.documentFacet {
                case .outline: authoringButton(.footnoteNavigator, asset: .X24.text, action: openAuthoringAction)
                case .links: authoringButton(.linkExisting, asset: .X24.url, action: openAuthoringAction)
                default: EmptyView()
                }
            }
        }
    }

    private func facetPills(horizontalPadding: CGFloat) -> some View {
        HStack(spacing: 0) {
            ForEach(PinkhaSidebarDocumentFacet.allCases.filter { $0 != .search }, id: \.self) { facet in
                facetPill(facetTitle(facet), selected: model.state.documentFacet == facet,
                          horizontalPadding: horizontalPadding) {
                    model.state.documentFacet = facet
                }
                .id(facet)
            }
        }
        .padding(.bottom, 10)
        .padding(.horizontal, 6)
    }

    private func facetTitle(_ facet: PinkhaSidebarDocumentFacet) -> String {
        switch facet {
        case .outline: text("Outline")
        case .tasks: text("Tasks")
        case .attachments: text("Files")
        case .links: text("Links")
        case .search: text("Search")
        case .sources: text("Sources")
        }
    }

    private var documentAssociations: some View {
        VStack(spacing: 0) {
            if let openAuthoringAction, model.documentAssociationSession != nil {
                authoringButton(.sourceSearch, asset: .X24.search, action: openAuthoringAction)
                if let refreshSources {
                    let refresh = model.sourceRefreshAction(refreshSources)
                    actionRow(text("Refresh sources"), asset: .X24.replace, decoration: nil,
                        identifier: "pinkha.authoring.sources.refresh") { _ = refresh() }
                }
            }
            if let failure = model.sourceRefreshFailure { PinkhaInspectorNotice(failure, isError: true) }
            if let error = model.error { PinkhaInspectorNotice(error, isError: true) }
            if let openAssociation, let session = model.documentAssociationSession {
                PinkhaDocumentAssociationsView(session: session,
                    locations: model.sourceLocations, locationFailure: model.sourceLocationFailure,
                    supportsLocations: model.supportsSourceLocations && openSourceLocation != nil,
                    sectionSourcesContext: { model.sectionSourceReviewContext },
                    loadLocations: { model.loadSourceLocations(locale: locale) },
                    cancelLocations: { model.cancelSourceLocations() },
                    revealLocation: { rowID in
                        do { openSourceLocation?(try model.prepareSourceLocation(rowID: rowID)) }
                        catch { model.reportNavigationFailure(error) }
                    }) { item in
                        do { openAssociation(try model.prepareDocumentAssociation(item)) }
                        catch { model.reportNavigationFailure(error) }
                    }
            } else {
                EmptyStateView(title: text("Source associations are unavailable in the open document."), style: .plain)
            }
        }
    }

    private func authoringButton(_ tool: PinkhaAuthoringAction, asset: ImageAsset,
                                 action: @escaping (PinkhaAuthoringAction) -> Void) -> some View {
        actionRow(tool.title, asset: asset,
            identifier: "pinkha.authoring.open.\(tool.rawValue)") { action(tool) }
    }

    private var documentSearch: some View {
        let matches = model.displayedDocumentSearchMatches
        let items = matches.map { PinkhaSidebarNavigationItem(id: $0.id, label: $0.excerpt) }
        let ids = items.map(\.id)
        let visit = model.documentSearchVisit
        let submit = PinkhaDocumentSectionSearchRenderedAction(sidebar: model, operation: .submit)
        return VStack(spacing: 0) {
            if !model.acceptsDocumentSearchVisit(visit) {
                EmptyStateView(title: text("The document or view changed. Open search again."), style: .plain)
            } else if model.supportsDocumentSearch {
                SearchBar(text: Binding(
                    get: { model.searchState.query },
                    set: { model.updateRenderedDocumentSearchQuery($0, visit: visit) }
                ), focused: false, placeholder: model.sectionSearch.isChapter ? text("Search this chapter")
                    : text("Search this document"), shouldShowDivider: false,
                    textFieldAccessibilityIdentifier: "pinkha.authoring.search.query")
                    .submitLabel(.search)
                    .onSubmit(submit.callback())
                    .accessibilityElement(children: .contain)
                    .accessibilityLabel(text("Search this document"))
                documentSearchScopeControls
                ScrollViewReader { proxy in
                    ScrollView {
                        LazyVStack(spacing: 0) {
                            documentSearchStatus
                            ForEach(matches) { match in
                                if let value = model.sectionSearch.action(for: match.id) {
                                let action = PinkhaDocumentSectionSearchRenderedAction(sidebar: model, operation: .match(value))
                                Button(action: action.callback()) {
                                    // Highlighted ranges need a real Text, as in SearchWithMetaCell.
                                    Text(searchExcerpt(match))
                                        .anytypeStyle(.previewTitle2Regular)
                                        .foregroundStyle(Color.Text.primary)
                                        .multilineTextAlignment(.leading)
                                        .padding(.vertical, 8)
                                        .frame(maxWidth: .infinity, minHeight: 52, alignment: .leading)
                                        .newDivider()
                                        .padding(.horizontal, 16)
                                        .fixTappableArea()
                                }
                                .buttonStyle(.plain)
                                .accessibilityLabel(match.excerpt)
                                .accessibilityHint(text("Go to block in editor"))
                                .accessibilityIdentifier("pinkha.authoring.search.match.\(match.id)")
                                .pinkhaSidebarKeyboardRow(id: match.id, orderedIDs: ids, focus: $keyboardFocusedID) {
                                    proxy.scrollTo($0, anchor: .center)
                                }
                                .accessibilityRotorEntry(id: match.id, in: rotorNamespace)
                                .id(match.id)
                                }
                            }
                        }
                    }
                    .scrollDismissesKeyboard(.immediately)
                    .pinkhaSidebarRotor(text("Document search results"),
                                        items: items, namespace: rotorNamespace) {
                        proxy.scrollTo($0, anchor: .center)
                    }
                }
            } else {
                EmptyStateView(title: PinkhaNativeDocumentSearch.Failure.unavailable.errorDescription ?? "", style: .plain)
            }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .top)
    }

    @ViewBuilder
    private var documentSearchScopeControls: some View {
        let showsPosition = model.sectionSearch.hasAcceptedResults && !model.displayedDocumentSearchMatches.isEmpty
        if model.sectionSearch.isChapter {
            let whole = PinkhaDocumentSectionSearchRenderedAction(sidebar: model, operation: .wholeDocument)
            reviewPanel(text("Selected chapter search"), cancelLabel: text("Search whole document"),
                cancelID: "pinkha.authoring.search.whole-document",
                identifier: "pinkha.authoring.search.scope", cancel: whole.callback()) {
                if let section = model.displayedDocumentSearchSection {
                    breadcrumbs(section.breadcrumbs.map(\.heading.title))
                        .padding(.bottom, 12)
                }
            }
        }
        if showsPosition {
            PinkhaInspectorPager(
                position: "\((model.sectionSearch.selectedIndex ?? 0) + 1) / \(model.displayedDocumentSearchMatches.count)",
                positionID: "pinkha.authoring.search.position",
                previousLabel: text("Previous"), previousID: "pinkha.authoring.search.previous",
                previous: documentSearchMove(-1),
                nextLabel: text("Next"), nextID: "pinkha.authoring.search.next",
                next: documentSearchMove(1))
        }
    }

    private func documentSearchMove(_ offset: Int) -> (() -> Void)? {
        model.sectionSearch.adjacentAction(offset: offset).map {
            PinkhaDocumentSectionSearchRenderedAction(sidebar: model, operation: .match($0)).callback()
        }
    }

    @ViewBuilder
    private var documentSearchStatus: some View {
        if !model.sectionSearch.isAvailable {
            EmptyStateView(title: text("The selected chapter is no longer available. Choose a chapter from the outline or switch explicitly to the whole document."), style: .plain)
        } else if let failure = model.searchFailure ?? model.error {
            documentSearchRetry(failure)
        } else {
            switch model.searchState.phase {
            case .idle:
                EmptyView()
            case .loading:
                PinkhaInspectorLoading(label: text("Searching document…"))
            case .refreshRequired:
                documentSearchRetry(text("The content or view changed. Refresh the search."))
            case .results:
                if model.displayedDocumentSearchMatches.isEmpty {
                    EmptyStateView(title: Loc.nothingFound,
                        subtitle: model.sectionSearch.isChapter
                            ? text("No returned excerpts belong to this chapter. This does not establish that the text is absent.")
                            : "",
                        style: .plain)
                }
            case .failed:
                documentSearchRetry(text("The search did not complete. You can try again."))
            }
        }
    }

    private func documentSearchRetry(_ message: String) -> some View {
        let submit = PinkhaDocumentSectionSearchRenderedAction(sidebar: model, operation: .submit)
        return EmptyStateView(title: message, style: .plain) {
            StandardButton(.text(text("Refresh search")), style: .secondarySmall, action: submit.callback())
                .disabled(!model.searchState.hasQuery || model.searchState.activeRequest != nil)
                .accessibilityIdentifier("pinkha.authoring.search.submit")
        }
    }

    private func searchExcerpt(_ match: PinkhaDocumentSearchState.Match) -> AttributedString {
        var text = AttributedString(match.excerpt)
        for range in match.highlights {
            if let range = Range<AttributedString.Index>(range, in: text) {
                text[range].foregroundColor = Color.Pure.blue
            }
        }
        return text
    }

    private var tasks: some View {
        let displayed = model.displayedTasks
        let presentationID = model.sectionContents.presentationID
        let items = displayed.map { item in
            PinkhaSidebarNavigationItem(id: item.id, label: item.text.isEmpty ? Loc.untitled : item.text)
        }
        let ids = items.map(\.id)
        return ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(spacing: 0) {
                    facetStatus(isEmpty: displayed.isEmpty,
                        empty: model.displayedSectionContents == nil ? text("No tasks") : text("No tasks in this section"))
                    ForEach(displayed) { item in
                        HStack(spacing: 0) {
                            Button {
                                model.setDisplayedTaskCompletion(item, checked: !item.isChecked, presentedBy: presentationID)
                            } label: {
                                Image(asset: item.isChecked ? .TaskLayout.done : .TaskLayout.empty)
                                    .resizable().scaledToFit()
                                    .buttonDynamicForegroundStyle()
                                    .frame(width: 20, height: 20)
                                    .frame(width: 44, height: 44)
                                    .fixTappableArea()
                            }
                            .buttonStyle(.plain)
                            .disabled(!model.canChangeTaskCompletion)
                            .accessibilityLabel(item.isChecked
                                ? text("Reopen: \(item.text.isEmpty ? Loc.untitled : item.text)")
                                : text("Complete task: \(item.text.isEmpty ? Loc.untitled : item.text)"))
                            .accessibilityValue(item.isChecked
                                ? text("Completed") : text("Not completed"))
                            .accessibilityIdentifier("pinkha.authoring.task.completion.\(item.id)")

                            Button { model.navigateDisplayedContent(item.id, facet: .tasks, presentedBy: presentationID) } label: {
                                AnytypeText(item.text.isEmpty ? Loc.untitled : item.text, style: .previewTitle2Medium)
                                    .foregroundStyle(item.isChecked ? Color.Text.secondary : Color.Text.primary)
                                    .multilineTextAlignment(.leading)
                                    .padding(.vertical, 8)
                                    .frame(maxWidth: .infinity, minHeight: 52, alignment: .leading)
                                    .fixTappableArea()
                            }
                            .buttonStyle(.plain)
                            .accessibilityValue(item.isChecked
                                ? text("Completed") : text("Not completed"))
                            .accessibilityHint(text("Go to task in editor"))
                            .accessibilityIdentifier("pinkha.authoring.task.\(item.id)")
                            .pinkhaSidebarKeyboardRow(id: item.id, orderedIDs: ids, focus: $keyboardFocusedID) {
                                proxy.scrollTo($0, anchor: .center)
                            }
                            .accessibilityRotorEntry(id: item.id, in: rotorNamespace)
                        }
                        // The 20-point box sits on the list's 16-point margin.
                        .padding(.leading, 4)
                        .padding(.trailing, 16)
                        .newDivider(leadingPadding: 16, trailingPadding: 16)
                        .id(item.id)
                    }
                }
                .scrollTargetLayout()
            }
            .scrollPosition(id: Binding(
                get: { model.displayedContentScrollAnchor(facet: .tasks, presentedBy: presentationID) },
                set: { model.rememberDisplayedContentScrollAnchor($0, facet: .tasks, presentedBy: presentationID) }
            ), anchor: .top)
            .onAppear {
                if let id = model.displayedContentScrollAnchor(facet: .tasks, presentedBy: presentationID) { proxy.scrollTo(id, anchor: .top) }
            }
            .pinkhaSidebarRotor(model.displayedSectionContents == nil ? text("Document tasks") : text("Section tasks"), items: items, namespace: rotorNamespace) {
                proxy.scrollTo($0, anchor: .center)
            }
        }
    }

    private var attachments: some View {
        let displayed = model.displayedAttachments
        let presentationID = model.sectionContents.presentationID
        let items = displayed.map { item in
            PinkhaSidebarNavigationItem(id: item.id, label: attachmentTitle(item))
        }
        let ids = items.map(\.id)
        return ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(spacing: 0) {
                    facetStatus(isEmpty: displayed.isEmpty,
                        empty: model.displayedSectionContents == nil ? text("No files") : text("No files in this section"))
                    ForEach(displayed) { item in
                        HStack(spacing: 0) {
                            Button { model.navigateDisplayedContent(item.id, facet: .attachments, presentedBy: presentationID) } label: {
                                PinkhaInspectorRow(title: attachmentTitle(item),
                                    subtitles: [attachmentStatus(item.state)].compactMap { $0 },
                                    icon: attachmentIcon(item), showsDivider: false)
                            }
                            .buttonStyle(.plain)
                            .accessibilityHint(text("Go to file in editor"))
                            .accessibilityIdentifier("pinkha.authoring.attachment.\(item.id)")
                            .pinkhaSidebarKeyboardRow(id: item.id, orderedIDs: ids, focus: $keyboardFocusedID) {
                                proxy.scrollTo($0, anchor: .center)
                            }
                            .accessibilityRotorEntry(id: item.id, in: rotorNamespace)
                            if let openAttachmentPreview {
                                Button {
                                    do { openAttachmentPreview(try model.prepareDisplayedAttachment(item, presentedBy: presentationID)) }
                                    catch { model.reportNavigationFailure(error) }
                                } label: {
                                    PinkhaInspectorIcon(asset: .X24.viewer)
                                }
                                .buttonStyle(.plain)
                                .disabled(!item.canPreviewTarget)
                                .accessibilityLabel(text("Preview file: \(attachmentTitle(item))"))
                                .accessibilityIdentifier("pinkha.authoring.attachment.preview.\(item.id)")
                                .padding(.trailing, 8)
                            }
                        }
                        .newDivider(leadingPadding: 16, trailingPadding: 16)
                        .id(item.id)
                    }
                }
                .scrollTargetLayout()
            }
            .scrollPosition(id: Binding(
                get: { model.displayedContentScrollAnchor(facet: .attachments, presentedBy: presentationID) },
                set: { model.rememberDisplayedContentScrollAnchor($0, facet: .attachments, presentedBy: presentationID) }
            ), anchor: .top)
            .onAppear {
                if let id = model.displayedContentScrollAnchor(facet: .attachments, presentedBy: presentationID) { proxy.scrollTo(id, anchor: .top) }
            }
            .pinkhaSidebarRotor(model.displayedSectionContents == nil ? text("Document files") : text("Section files"), items: items, namespace: rotorNamespace) {
                proxy.scrollTo($0, anchor: .center)
            }
        }
    }

    private var links: some View {
        let presentationID = model.sectionContents.presentationID
        return VStack(spacing: 0) {
            backlinksEntry
            if let review = model.displayedSectionLinkReview {
                chapterLinkReview(review)
            } else if let review = model.linkOccurrencesReview {
                PinkhaDocumentLinkOccurrencesView(review: review.value,
                    canOpenTarget: openLinkedDocument != nil,
                    perform: { model.performLinkOccurrenceAction($0, openLinkedDocument: openLinkedDocument) },
                    close: { model.cancelLinkOccurrencesReview() })
            } else {
                if model.displayedSectionContents != nil {
                    let begin = PinkhaDocumentSectionLinkRenderedAction(sidebar: model, operation: .begin)
                    actionRow(text("This chapter: links by destination"), asset: .X24.View.list,
                        identifier: "pinkha.authoring.section.links.review.begin", action: begin.callback())
                        .disabled(!model.supportsLinkOccurrencesReview)
                }
                actionRow(text("Whole document: links by destination"), asset: .X24.View.list,
                    identifier: "pinkha.authoring.links.destinations.begin") {
                    model.beginFullDocumentLinkOccurrencesReview(presentedBy: presentationID)
                }
                .disabled(model.links.isEmpty || !model.supportsLinkOccurrencesReview)
                .accessibilityHint(text("Review all loaded link occurrences in this document, grouped by destination"))
                inDocumentLinks
            }
        }
    }

    private func chapterLinkReview(_ review: PinkhaAuthoringSidebarModel.SectionLinkReview) -> some View {
        let value = review.value
        let close = PinkhaDocumentSectionLinkRenderedAction(sidebar: model, operation: .close(value.id))
        return VStack(alignment: .leading, spacing: 0) {
            PinkhaInspectorHeader(title: value.input.section.root.heading.title,
                closeLabel: text("Back to chapter links"),
                closeID: "pinkha.authoring.section.links.review.close", close: close.callback())
            if let group = value.selectedGroup {
                chapterLinkDestination(group, review: value)
            } else {
                chapterLinkDestinations(value)
            }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .onChange(of: value.selectedGroupIndex) { _, _ in keyboardFocusedID = nil }
        .accessibilityIdentifier("pinkha.authoring.section.links.review")
    }

    private func chapterLinkDestinations(_ review: PinkhaDocumentSectionLinkReview) -> some View {
        let items = review.groups.map { group in
            PinkhaSidebarNavigationItem(id: "chapter-link-destination-\(group.id)",
                label: (group.occurrences.first?.title ?? text("Link"))
                    + ", " + text("\(group.occurrences.count) occurrences in chapter"))
        }
        let ids = items.map(\.id)
        return ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 0) {
                    if review.groups.isEmpty {
                        EmptyStateView(title: text("No links in this chapter."), style: .plain)
                    }
                    ForEach(review.groups) { group in
                        let rowID = "chapter-link-destination-\(group.id)"
                        chapterLinkButton(
                            PinkhaInspectorRow(title: group.occurrences.first?.title ?? text("Link"),
                                subtitles: [text("\(group.occurrences.count) occurrences in chapter")],
                                icon: .X24.object, accessory: .disclosure),
                            action: review.action(.group(group.id)),
                            identifier: "pinkha.authoring.section.links.destination.\(group.id)")
                        .accessibilityLabel(items[group.id].label)
                        .pinkhaSidebarKeyboardRow(id: rowID, orderedIDs: ids, focus: $keyboardFocusedID) {
                            proxy.scrollTo($0, anchor: .center)
                        }
                        .accessibilityRotorEntry(id: rowID, in: rotorNamespace)
                        .id(rowID)
                    }
                }
            }
            .pinkhaSidebarRotor(text("Chapter link destinations"),
                items: items, namespace: rotorNamespace) { proxy.scrollTo($0, anchor: .center) }
        }
    }

    private func chapterLinkDestination(_ group: PinkhaDocumentSectionLinkReview.Group,
                                        review: PinkhaDocumentSectionLinkReview) -> some View {
        let selected = review.selectedOccurrenceIndex
        let rows = group.occurrences.enumerated().map { index, occurrence in
            PinkhaSidebarNavigationItem(id: occurrence.id,
                label: text("Occurrence \(index + 1) of \(group.occurrences.count)")
                    + ", " + (occurrence.title ?? text("Link")) + ", " + chapterLinkState(occurrence.targetState))
        }
        let ids = rows.map(\.id)
        return VStack(alignment: .leading, spacing: 0) {
            chapterLinkButton(PinkhaInspectorRow(title: text("Chapter link destinations"), icon: .X24.View.list),
                action: review.action(.destinations), identifier: "pinkha.authoring.section.links.destinations")
            if let occurrence = review.selectedOccurrence, let selected {
                ListSectionHeaderView(title: occurrence.title ?? text("Link"), bottomPadding: 0)
                    .padding(.horizontal, 16)
                    .accessibilityAddTraits(.isHeader)
                if occurrence.targetState != .available {
                    PinkhaInspectorNotice(chapterLinkState(occurrence.targetState))
                }
                PinkhaInspectorPager(
                    position: text("Occurrence \(selected + 1) of \(group.occurrences.count) in chapter"),
                    previousLabel: text("Previous"), previousID: "pinkha.authoring.section.links.previous",
                    previous: review.action(.previous).map { chapterLinkCallback($0) },
                    nextLabel: text("Next"), nextID: "pinkha.authoring.section.links.next",
                    next: review.action(.next).map { chapterLinkCallback($0) })
                chapterLinkButton(PinkhaInspectorRow(title: text("Reveal link in editor"), icon: .X24.search),
                    action: review.action(.reveal), identifier: "pinkha.authoring.section.links.reveal")
                if openLinkedDocument != nil {
                    chapterLinkButton(PinkhaInspectorRow(title: text("Open destination"), icon: .X24.open),
                        action: review.action(.open), identifier: "pinkha.authoring.section.links.open")
                }
            }
            ScrollViewReader { proxy in
                ScrollView {
                    LazyVStack(alignment: .leading, spacing: 0) {
                        ForEach(Array(group.occurrences.enumerated()), id: \.element.id) { index, occurrence in
                            chapterLinkButton(
                                PinkhaInspectorRow(
                                    title: text("Occurrence \(index + 1) of \(group.occurrences.count)"),
                                    subtitles: occurrence.targetState == .available
                                        ? [] : [chapterLinkState(occurrence.targetState)],
                                    accessory: selected == index ? .selected : .none),
                                action: review.action(.occurrence(index)),
                                identifier: "pinkha.authoring.section.links.occurrence.\(occurrence.id)")
                            .accessibilityLabel(rows[index].label)
                            .accessibilityValue(selected == index ? text("Selected") : "")
                            .pinkhaSidebarKeyboardRow(id: occurrence.id, orderedIDs: ids, focus: $keyboardFocusedID) {
                                proxy.scrollTo($0, anchor: .center)
                            }
                            .accessibilityRotorEntry(id: occurrence.id, in: rotorNamespace)
                            .id(occurrence.id)
                        }
                    }
                }
                .onChange(of: selected) { _, index in
                    if let index { proxy.scrollTo(group.occurrences[index].id, anchor: .center) }
                }
                .pinkhaSidebarRotor(text("Chapter link occurrences"),
                    items: rows, namespace: rotorNamespace) { proxy.scrollTo($0, anchor: .center) }
            }
        }
    }

    private func chapterLinkCallback(_ action: PinkhaDocumentSectionLinkReview.Action) -> () -> Void {
        PinkhaDocumentSectionLinkRenderedAction(sidebar: model, operation: .perform(action))
            .callback(openLinkedDocument: openLinkedDocument)
    }

    private func chapterLinkButton(_ row: PinkhaInspectorRow,
                                   action: PinkhaDocumentSectionLinkReview.Action?,
                                   identifier: String) -> some View {
        Button(action: action.map { chapterLinkCallback($0) } ?? {}) { row }
            .buttonStyle(.plain)
            .disabled(action == nil)
            .accessibilityIdentifier(identifier)
    }

    private func chapterLinkState(_ state: PinkhaDocumentLinkOccurrences.TargetState) -> String {
        switch state {
        case .empty: return text("No target selected")
        case .unavailable: return text("Target details unavailable")
        case .available: return text("Target details available")
        case .archived: return text("Target is archived")
        case .deleted: return text("Target is deleted")
        }
    }

    private var inDocumentLinks: some View {
        let displayed = model.displayedLinks
        let presentationID = model.sectionContents.presentationID
        let items = displayed.map { item in
            PinkhaSidebarNavigationItem(id: item.id, label: linkAccessibilityLabel(item))
        }
        let ids = items.map(\.id)
        return ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(spacing: 0) {
                    facetStatus(isEmpty: displayed.isEmpty,
                        empty: model.displayedSectionContents == nil ? text("No links") : text("No links in this section"))
                    ForEach(displayed) { item in
                        HStack(spacing: 0) {
                            Button { model.navigateDisplayedContent(item.id, facet: .links, presentedBy: presentationID) } label: {
                                PinkhaInspectorRow(title: linkTitle(item),
                                    subtitles: [linkStatus(item.targetState)].compactMap { $0 },
                                    titleColor: item.targetState == .available ? .Text.primary : .Text.secondary,
                                    icon: .X24.object, showsDivider: false)
                            }
                            .buttonStyle(.plain)
                            .accessibilityLabel(linkAccessibilityLabel(item))
                            .accessibilityHint(text("Go to link block in editor"))
                            .accessibilityIdentifier("pinkha.authoring.link.\(item.id)")
                            .pinkhaSidebarKeyboardRow(id: item.id, orderedIDs: ids, focus: $keyboardFocusedID) {
                                proxy.scrollTo($0, anchor: .center)
                            }
                            .accessibilityRotorEntry(id: item.id, in: rotorNamespace)
                            if let openLinkedDocument {
                                Button {
                                    do { openLinkedDocument(try model.prepareDisplayedLink(item, presentedBy: presentationID)) }
                                    catch { model.reportNavigationFailure(error) }
                                } label: {
                                    PinkhaInspectorIcon(asset: .X24.open)
                                }
                                .buttonStyle(.plain)
                                .disabled(!item.canOpenTarget)
                                .accessibilityLabel(text("Open linked document: \(linkTitle(item))"))
                                .accessibilityIdentifier("pinkha.authoring.link.open.\(item.id)")
                                .padding(.trailing, 8)
                            }
                        }
                        .newDivider(leadingPadding: 16, trailingPadding: 16)
                        .id(item.id)
                    }
                }
                .scrollTargetLayout()
            }
            .scrollPosition(id: Binding(
                get: { model.displayedContentScrollAnchor(facet: .links, presentedBy: presentationID) },
                set: { model.rememberDisplayedContentScrollAnchor($0, facet: .links, presentedBy: presentationID) }
            ), anchor: .top)
            .onAppear {
                if let id = model.displayedContentScrollAnchor(facet: .links, presentedBy: presentationID) { proxy.scrollTo(id, anchor: .top) }
            }
            .pinkhaSidebarRotor(model.displayedSectionContents == nil ? text("Document links") : text("Section links"), items: items, namespace: rotorNamespace) {
                proxy.scrollTo($0, anchor: .center)
            }
        }
    }

    @ViewBuilder
    private var backlinksEntry: some View {
        if let openBacklinks, let property = model.backlinksProperty {
            actionRow(Property.Object.Links.backlinks.title(with: property.selectedObjects.count),
                asset: .X24.object, identifier: "pinkha.authoring.backlinks.open") {
                do { openBacklinks(try model.prepareBacklinks(propertyID: property.id)) }
                catch { model.reportNavigationFailure(error) }
            }
            .accessibilityHint(text("Open backlinks in document properties"))
        }
    }

    private func linkTitle(_ item: PinkhaNativeSidebarItems.LinkItem) -> String {
        item.title ?? text("Link")
    }

    private func linkStatus(_ state: PinkhaNativeSidebarItems.LinkItem.TargetState) -> String? {
        switch state {
        case .empty: return text("No target selected")
        case .unavailable: return text("Target details unavailable")
        case .archived: return text("Target is archived")
        case .deleted: return text("Target is deleted")
        case .available: return nil
        }
    }

    private func linkAccessibilityLabel(_ item: PinkhaNativeSidebarItems.LinkItem) -> String {
        [linkTitle(item), linkStatus(item.targetState)].compactMap { $0 }.joined(separator: ", ")
    }

    @ViewBuilder
    private func facetStatus(isEmpty: Bool, empty: String) -> some View {
        if let error = model.error {
            PinkhaInspectorNotice(error, isError: true)
        } else if isEmpty {
            EmptyStateView(title: empty, style: .plain)
        }
    }

    private func attachmentTitle(_ item: PinkhaNativeSidebarItems.AttachmentItem) -> String {
        if let name = item.name, !name.isEmpty { return name }
        switch item.contentType {
        case .image: return text("Image")
        case .video: return text("Video")
        case .audio: return text("Audio")
        case .file, .none: return text("File")
        }
    }

    private func attachmentIcon(_ item: PinkhaNativeSidebarItems.AttachmentItem) -> ImageAsset {
        switch item.contentType {
        case .image: return .FileTypes.image
        case .video: return .FileTypes.video
        case .audio: return .FileTypes.audio
        case .file, .none: return FileIconBuilder.convert(mime: "", fileName: item.name ?? "")
        }
    }

    private func attachmentStatus(_ state: BlockFileState) -> String? {
        switch state {
        case .empty: return Loc.Content.File.upload
        case .uploading: return Loc.Content.Common.uploading
        case .error: return Loc.Content.Common.error
        case .done: return nil
        }
    }

    private var outline: some View {
        let keyboardSnapshot = model.makeOutlineKeyboardSnapshot()
        let displayedRows = model.displayedOutlineRows
        let presentationID = model.outlineFocus.presentationID
        let isFiltering = model.displayedOutlineIsFiltering
        let items = displayedRows.map { PinkhaSidebarNavigationItem(id: $0.id, label: $0.heading.title) }
        let ids = items.map(\.id)
        return ScrollViewReader { proxy in
            VStack(spacing: 0) {
                outlineFocusControls
                outlineFilterControls
                ScrollView {
                    LazyVStack(spacing: 0) {
                        facetStatus(isEmpty: displayedRows.isEmpty,
                            empty: isFiltering ? text("No matching headings") : text("No headings"))
                        ForEach(displayedRows) { row in
                            let keyboard = PinkhaOutlineKeyboardRenderedAction(sidebar: model,
                                snapshot: keyboardSnapshot, rowID: row.id)
                            let menu = outlineRowMenu(row, presentationID: presentationID)
                            HStack(spacing: 4) {
                                if row.hasChildren && !isFiltering {
                                    Button { model.toggleDisplayedOutline(row.id, presentedBy: presentationID) } label: {
                                        // The asset mirrors itself in right-to-left layouts.
                                        Image(asset: model.isDisplayedOutlineCollapsed(row.id)
                                            ? .X18.Disclosure.right : .X18.Disclosure.down)
                                            .foregroundStyle(Color.Text.primary)
                                            .frame(width: 28, height: 44)
                                            .fixTappableArea()
                                    }
                                    .buttonStyle(.plain)
                                    .accessibilityLabel(text("Expand or collapse outline: \(row.heading.title)"))
                                    .accessibilityValue(model.isDisplayedOutlineCollapsed(row.id)
                                        ? text("Collapsed") : text("Expanded"))
                                } else { Color.clear.frame(width: 28, height: 44) }
                                Button(action: keyboard.selectionCallback(in: model)) {
                                    AnytypeText(row.heading.title, style: .previewTitle2Medium)
                                        .foregroundStyle(isFiltering && !model.isDisplayedOutlineMatch(row.id)
                                            ? Color.Text.secondary : Color.Text.primary)
                                        .multilineTextAlignment(.leading)
                                        .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
                                        .fixTappableArea()
                                }
                                .buttonStyle(.plain)
                                .accessibilityAddTraits(model.activeHeadingID == row.id ? .isSelected : [])
                                .accessibilityIdentifier("pinkha.authoring.heading.\(row.id)")
                                .accessibilityAddTraits(.isHeader)
                                .pinkhaSidebarKeyboardRow(id: row.id, orderedIDs: ids, focus: $keyboardFocusedID) {
                                    proxy.scrollTo($0, anchor: .center)
                                }
                                .onKeyPress(keys: [.leftArrow, .rightArrow], phases: [.down, .repeat]) { press in
                                    guard press.modifiers.isEmpty,
                                          let result = keyboard.performKey(in: model,
                                            key: press.key == .leftArrow ? .left : .right,
                                            direction: direction == .rightToLeft ? .rightToLeft : .leftToRight,
                                            focusedID: keyboardFocusedID) else { return .ignored }
                                    switch result {
                                    case .focus(let target):
                                        outlineKeyboardFocusReceipt = nil
                                        keyboardFocusedID = target
                                        proxy.scrollTo(target, anchor: .center)
                                    case .disclosure(let receipt):
                                        outlineKeyboardFocusReceipt = receipt
                                    }
                                    return .handled
                                }
                                .accessibilityRotorEntry(id: row.id, in: rotorNamespace)
                                Menu { menu } label: { PinkhaInspectorIcon(asset: .X24.more) }
                                    .accessibilityLabel(Loc.more + ", " + row.heading.title)
                                    .accessibilityIdentifier("pinkha.authoring.outline.more.\(row.id)")
                            }
                            .padding(.leading, CGFloat(model.displayedOutlineDepth(row)) * 16 + 8)
                            .padding(.trailing, 8)
                            .background(model.activeHeadingID == row.id ? Color.Background.highlightedMedium : Color.clear)
                            .contextMenu { menu }
                            .id(row.id)
                        }
                    }
                    .scrollTargetLayout()
                }
                .pinkhaSidebarRotor(text("Document headings"), items: items, namespace: rotorNamespace) {
                    proxy.scrollTo($0, anchor: .center)
                }
                .scrollPosition(id: Binding(
                    get: { model.displayedOutlineScrollAnchorID },
                    set: { model.rememberDisplayedOutlineScrollAnchor($0, presentedBy: presentationID) }
                ), anchor: .top)
                .onAppear {
                    outlineKeyboardFocusReceipt = nil
                    model.retireOutlinePresentation(); restoreOutlineScroll(in: proxy)
                }
                .onDisappear {
                    outlineKeyboardFocusReceipt = nil
                    model.retireOutlinePresentation()
                }
                .onChange(of: model.outlineFocus.presentationID) { previous, current in
                    model.cancelHeadingMoveReview()
                    model.cancelHeadingParagraphReview()
                    model.cancelHeadingHierarchyReview(); model.cancelHeadingDestinationReview()
                    let retained = outlineKeyboardFocusReceipt?.consume(in: model,
                        previousPresentation: previous, currentPresentation: current,
                        focusedID: keyboardFocusedID)
                    outlineKeyboardFocusReceipt = nil
                    keyboardFocusedID = retained
                    restoreOutlineScroll(in: proxy)
                }
                .onChange(of: model.outlineKeyboardVisit) { _, _ in
                    outlineKeyboardFocusReceipt = nil
                    keyboardFocusedID = nil
                }
                .onChange(of: keyboardFocusedID) { _, current in
                    if outlineKeyboardFocusReceipt?.retains(focusedID: current) != true {
                        outlineKeyboardFocusReceipt = nil
                    }
                }
                .onChange(of: model.activeHeadingID) { _, id in
                    if let id, displayedRows.contains(where: { $0.id.utf8.elementsEqual(id.utf8) }) {
                        proxy.scrollTo(id, anchor: .center)
                    }
                }
            }
        }
    }

    private var outlineFocusControls: some View {
        let presentationID = model.outlineFocus.presentationID
        return VStack(alignment: .leading, spacing: 0) {
            if let focus = model.outlineFocus.projection {
                HStack(spacing: 0) {
                    ScrollView(.horizontal, showsIndicators: false) {
                        HStack(spacing: 4) {
                            Button { model.showFullOutline(presentedBy: presentationID) } label: {
                                breadcrumb(text("Full outline"), current: false)
                            }
                            .accessibilityIdentifier("pinkha.authoring.outline.full")
                            ForEach(focus.breadcrumbs) { row in
                                let current = row.id.utf8.elementsEqual(focus.root.id.utf8)
                                Image(asset: .X18.Disclosure.right)
                                    .foregroundStyle(Color.Control.secondary)
                                    .accessibilityHidden(true)
                                Button { model.focusOutline(on: row.id, presentedBy: presentationID) } label: {
                                    breadcrumb(row.heading.title, current: current)
                                }
                                .disabled(current)
                                .accessibilityLabel(text(current
                                    ? "Chapter focus: \(row.heading.title)" : "Focus on chapter: \(row.heading.title)"))
                                .accessibilityIdentifier("pinkha.authoring.outline.ancestor.\(row.id)")
                            }
                        }
                        .padding(.leading, 16)
                    }
                    Button { model.moveOutlineFocusUp(presentedBy: presentationID) } label: {
                        PinkhaInspectorIcon(asset: .X24.Arrow.up)
                    }
                    .accessibilityLabel(text("Up one outline level"))
                    .accessibilityIdentifier("pinkha.authoring.outline.up")
                    .padding(.trailing, 8)
                }
                .buttonStyle(.plain)
                .newDivider()
            } else if model.outlineFocus.focusWasRemoved {
                PinkhaInspectorNotice(text("The focused heading was removed or changed. Showing the full outline."))
                    .accessibilityIdentifier("pinkha.authoring.outline.focusRemoved")
            }
        }
    }

    private func breadcrumb(_ title: String, current: Bool) -> some View {
        AnytypeText(title, style: .caption1Medium)
            .foregroundStyle(current ? Color.Text.primary : Color.Text.secondary)
            .lineLimit(1)
            .frame(minHeight: 44)
            .fixTappableArea()
    }

    private var outlineFilterControls: some View {
        let presentationID = model.outlineFocus.presentationID
        let focused = model.outlineFocus.projection != nil
        return VStack(alignment: .leading, spacing: 0) {
            SearchBar(text: Binding(
                get: { model.displayedOutlineQuery },
                set: { model.updateDisplayedOutlineQuery($0, presentedBy: presentationID) }
            ), focused: false, placeholder: focused ? text("Filter within chapter") : text("Filter headings"),
                shouldShowDivider: false, textFieldAccessibilityIdentifier: "pinkha.authoring.outline.filter")
                .accessibilityElement(children: .contain)
                .accessibilityLabel(focused ? text("Filter focused chapter headings") : text("Filter document headings"))
            if model.displayedOutlineIsFiltering {
                let count = model.displayedOutlineMatchCount
                AnytypeText(focused ? text("\(count) matching headings in this chapter")
                                    : text("\(count) matching headings in the full document"), style: .relation2Regular)
                    .foregroundStyle(Color.Text.secondary)
                    .padding(.horizontal, 16)
                    .padding(.bottom, 8)
                    .accessibilityIdentifier("pinkha.authoring.outline.matchCount")
            }
        }
    }

    /// Shared by the row's long press and its More button, like original widget menus.
    @ViewBuilder
    private func outlineRowMenu(_ row: PinkhaDocumentOutline.Row, presentationID: UUID) -> some View {
        let search = PinkhaDocumentSectionSearchRenderedAction(sidebar: model,
            operation: .chapter(row.id, outline: presentationID))
        Button { model.focusOutline(on: row.id, presentedBy: presentationID) } label: {
            Label(text("Focus on chapter: \(row.heading.title)"), systemImage: "scope")
        }
        .disabled(model.outlineFocus.headingID?.utf8.elementsEqual(row.id.utf8) == true)
        .accessibilityIdentifier("pinkha.authoring.outline.focus.\(row.id)")
        Button { model.reviewSectionContents(on: row.id, presentedBy: presentationID) } label: {
            Label(text("Section contents"), systemImage: "list.bullet.rectangle")
        }
        .accessibilityHint(text("Tasks, files and links under this heading"))
        .accessibilityIdentifier("pinkha.authoring.outline.contents.\(row.id)")
        Button(action: search.callback()) {
            Label(text("Search this chapter"), systemImage: "magnifyingglass")
        }
        .accessibilityIdentifier("pinkha.authoring.heading.search.\(row.id)")
        if let options = model.headingStyleOptions(for: row) {
            Menu {
                ForEach(options.levels, id: \.self) { level in
                    Button {
                        model.setHeadingStyle(options.snapshot, level: level, in: options.context)
                    } label: {
                        Label(text("Heading \(level)"),
                            systemImage: options.snapshot.level == level ? "checkmark" : "textformat.size")
                    }
                    .disabled(options.snapshot.level == level)
                    .accessibilityIdentifier("pinkha.authoring.heading.level.\(level).\(row.id)")
                }
            } label: {
                Label(text("Heading level"), systemImage: "textformat.size")
            }
            .accessibilityIdentifier("pinkha.authoring.heading.level.\(row.id)")
        }
        if model.canPrepareHeadingMove(for: row) {
            let wholeChapter = model.movesWholeChapters
            Button {
                model.prepareHeadingMove(for: row)
            } label: {
                Label(wholeChapter ? text("Move chapter…") : text("Move heading and nested blocks"),
                    systemImage: "arrow.up.arrow.down")
            }
            .accessibilityIdentifier("pinkha.authoring.heading.move.\(row.id)")
            Button {
                model.prepareHeadingParagraph(for: row)
            } label: {
                Label(text("Add paragraph after heading…"),
                    systemImage: "text.badge.plus")
            }
            .accessibilityIdentifier("pinkha.authoring.heading.paragraph.\(row.id)")
            if !wholeChapter {
                Button {
                    model.prepareHeadingHierarchy(for: row)
                } label: {
                    Label(text("Change heading parent…"), systemImage: "arrow.up.arrow.down")
                }
                .accessibilityIdentifier("pinkha.authoring.heading.hierarchy.\(row.id)")
            }
            Button {
                model.prepareHeadingDestination(for: row)
            } label: {
                Label(wholeChapter ? text("Move chapter elsewhere…") : text("Move to chosen heading…"),
                    systemImage: "arrow.up.arrow.down")
            }
            .accessibilityIdentifier("pinkha.authoring.heading.destination.\(row.id)")
        }
        if model.canChangeNativeChapters, let expanded = model.nativeChapters[row.id] {
            Button {
                model.setNativeChapter(row.id, expanded: !expanded)
            } label: {
                Label(expanded ? text("Collapse chapter in editor")
                    : text("Expand chapter in editor"),
                    systemImage: expanded ? "chevron.up" : "chevron.down")
            }
            .accessibilityIdentifier("pinkha.authoring.chapter.disclosure.\(row.id)")
        }
    }

    private func restoreOutlineScroll(in proxy: ScrollViewProxy) {
        let anchor: String?
        if let focus = model.outlineFocus.projection {
            anchor = model.outlineFocus.scrollAnchorID ?? focus.rows.first?.id
        } else {
            anchor = model.outlineFilter.isFiltering
                ? model.filteredOutlineScrollAnchorID ?? model.outlineFilter.rows.first?.id
                : model.state.outlineScrollAnchorID ?? model.state.lastVisitedBlockID
        }
        if let anchor { proxy.scrollTo(anchor, anchor: .top) }
    }

    private func text(_ key: String.LocalizationValue) -> String {
        PinkhaAuthoringStrings.text(key, locale: locale)
    }
}

// MARK: - Inspector rows shared by the outline, links and sources lists

/// 24-point asset in a full tap target, coloured like original header buttons.
struct PinkhaInspectorIcon: View {
    let asset: ImageAsset

    var body: some View {
        Image(asset: asset)
            .buttonDynamicForegroundStyle()
            .frame(width: 44, height: 44)
            .fixTappableArea()
    }
}

/// Text metrics of the original SearchCell and ObjectSettingRow. Titles may wrap:
/// unlike a full-width screen, the inspector can be only 280 points wide.
struct PinkhaInspectorRow: View {
    enum Accessory { case none, disclosure, selected }

    let title: String
    var subtitles: [String] = []
    var titleColor: Color = .Text.primary
    var icon: ImageAsset? = nil
    var accessory: Accessory = .none
    var showsDivider = true
    @Environment(\.isEnabled) private var isEnabled

    var body: some View {
        HStack(spacing: 12) {
            if let icon {
                Image(asset: icon)
                    .resizable().scaledToFit()
                    .buttonDynamicForegroundStyle()
                    .frame(width: 24, height: 24)
                    .accessibilityHidden(true)
            }
            VStack(alignment: .leading, spacing: 1) {
                AnytypeText(title, style: .previewTitle2Medium)
                    .foregroundStyle(isEnabled ? titleColor : Color.Text.tertiary)
                ForEach(Array(subtitles.enumerated()), id: \.offset) { _, subtitle in
                    AnytypeText(subtitle, style: .relation2Regular)
                        .foregroundStyle(isEnabled ? Color.Text.secondary : Color.Text.tertiary)
                        .lineLimit(3)
                }
            }
            .multilineTextAlignment(.leading)
            .fixedSize(horizontal: false, vertical: true)
            .frame(maxWidth: .infinity, alignment: .leading)
            switch accessory {
            case .none: EmptyView()
            case .disclosure:
                Image(asset: .RightAttribute.disclosure)
                    .renderingMode(.template)
                    .buttonDynamicForegroundStyle()
                    .accessibilityHidden(true)
            case .selected:
                Image(asset: .X24.tick)
                    .foregroundStyle(Color.Text.primary)
                    .accessibilityHidden(true)
            }
        }
        .padding(.vertical, 8)
        .frame(maxWidth: .infinity, minHeight: 52, alignment: .leading)
        .if(showsDivider, transform: { $0.newDivider() })
        .padding(.horizontal, 16)
        .fixTappableArea()
    }
}

/// Title of a review opened inside the inspector, with its close button.
struct PinkhaInspectorHeader: View {
    let title: String
    let closeLabel: String
    let closeID: String
    let close: () -> Void

    var body: some View {
        HStack(spacing: 8) {
            AnytypeText(title, style: .uxTitle2Semibold)
                .foregroundStyle(Color.Text.primary)
                .multilineTextAlignment(.leading)
                .frame(maxWidth: .infinity, alignment: .leading)
                .accessibilityAddTraits(.isHeader)
            Button(action: close) { PinkhaInspectorIcon(asset: .X24.close) }
                .buttonStyle(.plain)
                .accessibilityLabel(closeLabel)
                .accessibilityIdentifier(closeID)
        }
        .frame(minHeight: 48)
        .padding(.leading, 16)
        .padding(.trailing, 8)
    }
}

struct PinkhaInspectorNotice: View {
    let message: String
    let isError: Bool

    init(_ message: String, isError: Bool = false) {
        self.message = message
        self.isError = isError
    }

    var body: some View {
        AnytypeText(message, style: .relation2Regular)
            .foregroundStyle(isError ? Color.Pure.red : Color.Text.secondary)
            .multilineTextAlignment(.leading)
            .fixedSize(horizontal: false, vertical: true)
            .frame(maxWidth: .infinity, alignment: .leading)
            .padding(.horizontal, 16)
            .padding(.vertical, 8)
    }
}

struct PinkhaInspectorLoading: View {
    let label: String

    var body: some View {
        DotsView()
            .frame(width: 50, height: 6)
            .frame(maxWidth: .infinity)
            .padding(.vertical, 24)
            .accessibilityElement(children: .ignore)
            .accessibilityLabel(label)
    }
}

/// Up/down match navigation of the original ChatSearchNavigationPanel, kept inline.
struct PinkhaInspectorPager: View {
    let position: String
    var positionID = ""
    let previousLabel: String
    let previousID: String
    let previous: (() -> Void)?
    let nextLabel: String
    let nextID: String
    let next: (() -> Void)?

    var body: some View {
        HStack(spacing: 0) {
            AnytypeText(position, style: .relation2Regular)
                .foregroundStyle(Color.Text.secondary)
                .frame(maxWidth: .infinity, alignment: .leading)
                .accessibilityIdentifier(positionID)
            button(.X24.Arrow.up, label: previousLabel, identifier: previousID, action: previous)
            button(.X24.Arrow.down, label: nextLabel, identifier: nextID, action: next)
        }
        .padding(.leading, 16)
        .padding(.trailing, 8)
    }

    private func button(_ asset: ImageAsset, label: String, identifier: String,
                        action: (() -> Void)?) -> some View {
        Button { action?() } label: { PinkhaInspectorIcon(asset: asset) }
            .buttonStyle(.plain)
            .disabled(action == nil)
            .accessibilityLabel(label)
            .accessibilityIdentifier(identifier)
    }
}

/// This composition uses the scene's actual width, not device orientation.
/// The native inspector owns presentation in compact scenes.
/// One actual sheet presentation. The View captures this object in both of
/// that sheet's callbacks; retirement happens before any external callback.
@MainActor
final class PinkhaAuthoringOverlayPresentation {
    let id = UUID()
    private(set) var hasAppeared = false
    private(set) var hasDismissed = false

    @discardableResult
    func appear() -> UUID? {
        guard !hasAppeared, !hasDismissed else { return nil }
        hasAppeared = true
        return id
    }

    @discardableResult
    func dismiss() -> UUID? {
        guard !hasDismissed else { return nil }
        hasDismissed = true
        return hasAppeared ? id : nil
    }
}
