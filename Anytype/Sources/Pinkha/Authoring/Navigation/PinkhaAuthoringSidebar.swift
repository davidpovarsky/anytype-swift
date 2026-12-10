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
    @Published private(set) var sourceLocationFailure: String?
    @Published private(set) var outlineKeyboardVisit = UUID()
    @Published private(set) var outlineQuery = ""
    @Published private(set) var outlineFilter = PinkhaDocumentOutlineFilter(outline: nil, query: "")
    @Published private(set) var filteredOutlineScrollAnchorID: String?
    @Published private(set) var outlineFocus = PinkhaDocumentOutlineFocus()
    @Published private(set) var sectionContents = PinkhaDocumentSectionContents()
    private(set) var libraryPresentationID = UUID()
    @Published var state: PinkhaSidebarState {
        willSet {
            if newValue.page != state.page || newValue.documentFacet != state.documentFacet
                || newValue.isPresented != state.isPresented {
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
            _ = try context.validate()
            let traversal = try PinkhaNativeBlockTraversal(rootID: document.objectId,
                container: document.infoContainer)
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
            _ = try context.validate()
            let traversal = try PinkhaNativeBlockTraversal(rootID: document.objectId,
                container: document.infoContainer)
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
        searchFailure = PinkhaAuthoringStrings.text("המסמך השתנה. המתן לרענון התצוגה וחפש שוב.",
                                                    "The document changed. Wait for the view to refresh, then search again.")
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
            error = PinkhaAuthoringStrings.text("לא ניתן להציג את תוכן הפרק מהמסמך הנוכחי.",
                                               "Unable to display this section from the current document.")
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
            error = PinkhaAuthoringStrings.text(
                "הפריט אינו מוצג כרגע בעורך. פתח את הפרק המקופל ונסה שוב.",
                "This item is not currently visible in the editor. Expand its folded chapter and try again.")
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

    func reportNavigationFailure(_ failure: Error) {
        guard observing, isCurrent() else { return }
        error = PinkhaAuthoringMessages.message(for: failure)
    }

    func invalidate() {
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
        error = PinkhaAuthoringStrings.text("המסמך או החלון השתנו", "The document or window changed")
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
            self.error = PinkhaAuthoringStrings.text("לא ניתן להציג את תוכן העניינים", "Unable to display the outline")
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
    let destination: RecentWidgetType
    let libraryPresentationID: UUID
    private let visit: PinkhaAuthoringLibraryRenderedVisit
    private var renderedSidebar: PinkhaAuthoringSidebarModel? { visit.sidebar }

    init(sidebar: PinkhaAuthoringSidebarModel, destination: RecentWidgetType) {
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
                            perform: (RecentWidgetType) -> Void) {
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

/// `library` is the original HomeWidgetsView/Space navigation supplied by the
/// native host. No parallel Home, hierarchy or object collection is created.
struct PinkhaAuthoringSidebarView<Library: View>: View {
    @ObservedObject var model: PinkhaAuthoringSidebarModel
    @Environment(\.locale) private var locale
    @Environment(\.layoutDirection) private var direction
    @FocusState private var keyboardFocusedID: String?
    @State private var outlineKeyboardFocusReceipt: PinkhaOutlineKeyboardFocusReceipt?
    @Namespace private var rotorNamespace
    let library: Library
    var openTools: (() -> Void)?
    var close: (() -> Void)?
    var openAssociation: ((PinkhaNativeDocumentAssociation.Request) -> Void)?
    var openBacklinks: ((PinkhaNativeBacklinks.Request) -> Void)?
    var openLinkedDocument: ((PinkhaNativeLinkedDocument.Request) -> Void)?
    var openAttachmentPreview: ((PinkhaNativeAttachmentPreview.Request) -> Void)?
    var openSourceLocation: ((PinkhaNativeSourceLocations.Request) -> Void)?
    var openLibraryRecent: ((PinkhaAuthoringLibraryRenderedAction) -> Void)?
    var openLibrarySearch: ((PinkhaAuthoringLibrarySearchRenderedAction) -> Void)?
    var libraryNavigationIsAvailable: Bool

    init(model: PinkhaAuthoringSidebarModel, openTools: (() -> Void)? = nil, close: (() -> Void)? = nil,
         openAssociation: ((PinkhaNativeDocumentAssociation.Request) -> Void)? = nil,
         openBacklinks: ((PinkhaNativeBacklinks.Request) -> Void)? = nil,
         openLinkedDocument: ((PinkhaNativeLinkedDocument.Request) -> Void)? = nil,
         openAttachmentPreview: ((PinkhaNativeAttachmentPreview.Request) -> Void)? = nil,
         openSourceLocation: ((PinkhaNativeSourceLocations.Request) -> Void)? = nil,
         openLibraryRecent: ((PinkhaAuthoringLibraryRenderedAction) -> Void)? = nil,
         openLibrarySearch: ((PinkhaAuthoringLibrarySearchRenderedAction) -> Void)? = nil,
         libraryNavigationIsAvailable: Bool = true,
         @ViewBuilder library: () -> Library) {
        self.model = model
        self.openTools = openTools
        self.close = close
        self.openAssociation = openAssociation
        self.openBacklinks = openBacklinks
        self.openLinkedDocument = openLinkedDocument
        self.openAttachmentPreview = openAttachmentPreview
        self.openSourceLocation = openSourceLocation
        self.openLibraryRecent = openLibraryRecent
        self.openLibrarySearch = openLibrarySearch
        self.libraryNavigationIsAvailable = libraryNavigationIsAvailable
        self.library = library()
    }

    private func librarySearchAction(_ open: @escaping (PinkhaAuthoringLibrarySearchRenderedAction) -> Void) -> some View {
        let action = PinkhaAuthoringLibrarySearchRenderedAction(sidebar: model)
        return Button(action: action.callback(open)) {
            Label(text("חיפוש במרחב", "Search this space"), systemImage: "magnifyingglass")
                .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
                .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .disabled(!libraryNavigationIsAvailable || !model.supportsLibraryNavigation)
        .accessibilityIdentifier("pinkha.authoring.library.search")
        .padding(.horizontal, 12)
        .padding(.vertical, 4)
    }

    private func libraryRecentActions(_ open: @escaping (PinkhaAuthoringLibraryRenderedAction) -> Void) -> some View {
        let recentOpen = PinkhaAuthoringLibraryRenderedAction(sidebar: model, destination: .recentOpen)
        let recentEdit = PinkhaAuthoringLibraryRenderedAction(sidebar: model, destination: .recentEdit)
        return VStack(alignment: .leading, spacing: 4) {
            Button(action: recentOpen.callback(open)) {
                Label(RecentWidgetType.recentOpen.title, systemImage: "clock")
                    .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
                    .contentShape(Rectangle())
            }
            .accessibilityIdentifier("pinkha.authoring.library.recent-open")
            Button(action: recentEdit.callback(open)) {
                Label(RecentWidgetType.recentEdit.title, systemImage: "square.and.pencil")
                    .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
                    .contentShape(Rectangle())
            }
            .accessibilityIdentifier("pinkha.authoring.library.recent-edit")
        }
        .buttonStyle(.plain)
        .disabled(!libraryNavigationIsAvailable || !model.supportsLibraryNavigation)
        .padding(.horizontal, 12)
        .padding(.vertical, 4)
    }

    var body: some View {
        VStack(spacing: 0) {
            HStack(spacing: 8) {
                Picker(text("ניווט", "Navigation"), selection: $model.state.page) {
                    Text(text("ספרייה", "Library")).tag(PinkhaSidebarPage.library)
                    Text(text("מסמך", "Document")).tag(PinkhaSidebarPage.document)
                }
                .pickerStyle(.segmented)
                .accessibilityIdentifier("pinkha.authoring.sidebar.page")
                if let close {
                    Button { model.retireDocumentSearchPresentation(resetScope: true); model.retireSectionContents(); model.cancelLinkOccurrencesReview(); model.cancelHeadingDestinationReview(); close() } label: {
                        Image(systemName: "xmark").frame(width: 44, height: 44)
                    }
                        .buttonStyle(.plain)
                        .accessibilityLabel(text("סגירת סרגל הניווט", "Close navigation sidebar"))
                        .accessibilityIdentifier("pinkha.authoring.sidebar.close")
                }
            }
            .padding(12)
            // Only this header owns the gesture; editor and Library gestures stay original.
            .simultaneousGesture(DragGesture(minimumDistance: 24).onEnded { value in
                guard abs(value.translation.width) > max(48, abs(value.translation.height) * 1.5) else { return }
                let next = direction == .rightToLeft ? value.translation.width > 0 : value.translation.width < 0
                model.state.page = next ? .document : .library
            })
            Group {
                if model.state.page == .library {
                    VStack(spacing: 0) {
                        if let openLibrarySearch { librarySearchAction(openLibrarySearch) }
                        if let openLibraryRecent {
                            libraryRecentActions(openLibraryRecent)
                            Divider()
                        }
                        library
                    }
                }
                else { documentContents }
            }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            if let openTools {
                Divider()
                Button(action: openTools) {
                    Label(text("כתיבה ולימוד", "Writing & study"), systemImage: "books.vertical")
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .padding(16)
                }
                .buttonStyle(.plain)
                .accessibilityIdentifier("pinkha.authoring.tools")
            }
        }
        .background(Color.Background.primary)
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

    private var documentContents: some View {
        VStack(spacing: 0) {
            ViewThatFits(in: .horizontal) {
                documentFacetPicker.pickerStyle(.segmented).fixedSize(horizontal: true, vertical: false)
                documentFacetPicker.pickerStyle(.menu)
                    .frame(maxWidth: .infinity, alignment: .leading)
            }
            .padding(.horizontal, 12)
            .padding(.bottom, 8)
            sectionContentsControls

            if model.state.documentFacet == .outline, let review = model.headingMoveReview {
                headingMoveControls(review)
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


    private func headingDestinationControls(_ review: PinkhaAuthoringSidebarModel.HeadingDestinationReview) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text(text("העברה לכותרת נבחרת", "Move to chosen heading")).font(.headline)
                Spacer()
                Button { model.cancelHeadingDestinationReview(reviewID: review.id) } label: {
                    Image(systemName: "xmark").frame(width: 44, height: 44)
                }
                .buttonStyle(.plain)
                .accessibilityLabel(text("ביטול ההעברה", "Cancel move"))
                .accessibilityIdentifier("pinkha.authoring.heading.destination.cancel")
            }
            Text(review.catalog.title.isEmpty ? Loc.untitled : review.catalog.title)
                .lineLimit(2)
                .accessibilityIdentifier("pinkha.authoring.heading.destination.title")
            Text(text("הכותרת ו־\(review.catalog.nestedBlockCount) הבלוקים המקוננים שלה יועברו יחד.",
                "The heading and its \(review.catalog.nestedBlockCount) nested blocks will move together."))
                .font(.caption)
                .foregroundStyle(Color.Text.secondary)
            if let target = review.target {
                Text(text("יעד: \(target.title.isEmpty ? Loc.untitled : target.title)",
                    "Destination: \(target.title.isEmpty ? Loc.untitled : target.title)"))
                    .font(.subheadline)
                    .lineLimit(2)
                    .accessibilityIdentifier("pinkha.authoring.heading.destination.selected")
                ForEach(review.requests, id: \.id) { request in
                    Button {
                        model.moveHeadingToDestination(requestID: request.id, reviewID: review.id)
                    } label: {
                        Text(headingDestinationPlacementTitle(request.snapshot.placement))
                            .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
                    }
                    .buttonStyle(.plain)
                    .accessibilityIdentifier("pinkha.authoring.heading.destination.confirm.\(request.snapshot.placement.rawValue)")
                }
                Button { model.chooseAnotherHeadingDestination(reviewID: review.id) } label: {
                    Label(text("בחירת יעד אחר", "Choose another destination"), systemImage: "list.bullet")
                        .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
                }
                .buttonStyle(.plain)
                .accessibilityIdentifier("pinkha.authoring.heading.destination.chooseAgain")
            } else {
                Text(text("בחר כותרת יעד במסמך", "Choose a destination heading in this document"))
                    .font(.subheadline)
                ScrollView {
                    LazyVStack(alignment: .leading, spacing: 0) {
                        ForEach(review.catalog.choices) { choice in
                            Button {
                                model.chooseHeadingDestination(targetID: choice.id, reviewID: review.id)
                            } label: {
                                VStack(alignment: .leading, spacing: 3) {
                                    Text(choice.title.isEmpty ? Loc.untitled : choice.title)
                                        .lineLimit(2)
                                    Text(text("כותרת \(choice.headingLevel)", "Heading \(choice.headingLevel)"))
                                        .font(.caption)
                                        .foregroundStyle(Color.Text.secondary)
                                }
                                .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
                                .padding(.vertical, 4)
                            }
                            .buttonStyle(.plain)
                            .accessibilityIdentifier("pinkha.authoring.heading.destination.target.\(choice.id)")
                        }
                    }
                }
                .frame(maxHeight: 200)
                .accessibilityIdentifier("pinkha.authoring.heading.destination.choices")
            }
        }
        .padding(12)
        .background(Color.Background.secondary)
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier("pinkha.authoring.heading.destination.review")
    }

    private func headingDestinationPlacementTitle(_ placement: PinkhaHeadingDestinationIntent.Placement) -> String {
        switch placement {
        case .before: text("העברה לפני כותרת היעד", "Move before destination heading")
        case .after: text("העברה אחרי כותרת היעד", "Move after destination heading")
        case .lastChild: text("העברה כילד האחרון של כותרת היעד", "Move as destination heading's last child")
        }
    }

    private func headingHierarchyControls(_ review: PinkhaAuthoringSidebarModel.HeadingHierarchyReview) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text(text("שינוי הורה לכותרת", "Change heading parent")).font(.headline)
                Spacer()
                Button { model.cancelHeadingHierarchyReview(reviewID: review.id) } label: {
                    Image(systemName: "xmark").frame(width: 44, height: 44)
                }
                .buttonStyle(.plain)
                .accessibilityLabel(text("ביטול שינוי ההורה", "Cancel parent change"))
                .accessibilityIdentifier("pinkha.authoring.heading.hierarchy.cancel")
            }
            Text(review.title.isEmpty ? Loc.untitled : review.title)
                .lineLimit(2)
                .accessibilityIdentifier("pinkha.authoring.heading.hierarchy.title")
            if let first = review.requests.first {
                Text(text("הכותרת ו־\(first.snapshot.nestedBlockCount) הבלוקים המקוננים שלה יועברו יחד.",
                    "The heading and its \(first.snapshot.nestedBlockCount) nested blocks will move together."))
                    .font(.caption)
                    .foregroundStyle(Color.Text.secondary)
            }
            ForEach(review.requests, id: \.id) { request in
                Button {
                    model.changeHeadingParent(requestID: request.id, reviewID: review.id)
                } label: {
                    VStack(alignment: .leading, spacing: 4) {
                        Label(request.snapshot.operation == .nestUnderPreviousHeading
                            ? text("קינון תחת הכותרת האחות הקודמת", "Nest under previous sibling heading")
                            : text("הוצאה אחרי כותרת ההורה", "Move out after parent heading"),
                            systemImage: request.snapshot.operation == .nestUnderPreviousHeading ? "arrow.down" : "arrow.up")
                        Text(request.snapshot.targetTitle.isEmpty ? Loc.untitled : request.snapshot.targetTitle)
                            .font(.caption)
                            .foregroundStyle(Color.Text.secondary)
                            .lineLimit(2)
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding(.vertical, 8)
                }
                .buttonStyle(.plain)
                .accessibilityIdentifier("pinkha.authoring.heading.hierarchy.\(request.snapshot.operation.rawValue).\(request.snapshot.blockID)")
            }
        }
        .padding(12)
        .background(Color.Background.secondary)
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier("pinkha.authoring.heading.hierarchy.review")
    }

    private func headingParagraphControls(_ review: PinkhaAuthoringSidebarModel.HeadingParagraphReview) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text(text("הוספת פסקה אחרי כותרת", "Add paragraph after heading")).font(.headline)
                Spacer()
                Button { model.cancelHeadingParagraphReview(reviewID: review.id) } label: {
                    Image(systemName: "xmark").frame(width: 44, height: 44)
                }
                .buttonStyle(.plain)
                .accessibilityLabel(text("ביטול ההוספה", "Cancel insertion"))
                .accessibilityIdentifier("pinkha.authoring.heading.paragraph.cancel")
            }
            Text(review.title.isEmpty ? Loc.untitled : review.title)
                .font(.subheadline)
                .multilineTextAlignment(.leading)
            Text(text("תתווסף פסקה ריקה אחרי הכותרת והבלוקים המקוננים שלה.",
                      "An empty paragraph will be added after the heading and its nested blocks."))
                .font(.caption)
                .foregroundStyle(Color.Text.secondary)
            Button {
                model.insertHeadingParagraph(reviewID: review.id)
            } label: {
                Label(text("הוספת פסקה", "Add paragraph"), systemImage: "text.badge.plus")
            }
            .buttonStyle(.bordered)
            .accessibilityIdentifier("pinkha.authoring.heading.paragraph.confirm")
        }
        .padding(12)
        .frame(maxWidth: .infinity, alignment: .leading)
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier("pinkha.authoring.heading.paragraph.review")
    }

    private func headingMoveControls(_ review: PinkhaAuthoringSidebarModel.HeadingMoveReview) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack {
                Text(text("העברת הכותרת והבלוקים המקוננים", "Move heading and nested blocks"))
                    .font(.headline)
                Spacer()
                Button { model.cancelHeadingMoveReview(reviewID: review.id) } label: {
                    Image(systemName: "xmark").frame(width: 44, height: 44)
                }
                .buttonStyle(.plain)
                .accessibilityLabel(text("ביטול ההעברה", "Cancel move"))
                .accessibilityIdentifier("pinkha.authoring.heading.move.cancel")
            }
            Text(review.title.isEmpty ? Loc.untitled : review.title)
                .lineLimit(2)
                .accessibilityIdentifier("pinkha.authoring.heading.move.title")
            if let first = review.snapshots.first {
                Text(text("כולל \(first.nestedBlockCount) בלוקים מקוננים",
                    "Includes \(first.nestedBlockCount) nested blocks"))
                    .font(.caption)
                    .foregroundStyle(Color.Text.secondary)
            }
            ForEach(review.snapshots, id: \.direction) { snapshot in
                Button {
                    model.moveHeading(snapshot, reviewID: review.id)
                } label: {
                    Label(snapshot.direction == .up
                        ? text("לפני הבלוק האח הקודם", "Before previous sibling block")
                        : text("אחרי הבלוק האח הבא", "After next sibling block"),
                        systemImage: snapshot.direction == .up ? "arrow.up" : "arrow.down")
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .padding(.vertical, 8)
                }
                .buttonStyle(.plain)
                .accessibilityIdentifier("pinkha.authoring.heading.move.\(snapshot.direction.rawValue).\(snapshot.blockID)")
            }
        }
        .padding(12)
        .background(Color.Background.secondary)
        .accessibilityIdentifier("pinkha.authoring.heading.move.review")
    }


    @ViewBuilder
    private var sectionContentsControls: some View {
        let presentationID = model.sectionContents.presentationID
        if let section = model.displayedSectionContents {
            let search = PinkhaDocumentSectionSearchRenderedAction(sidebar: model,
                operation: .section(section.root.id, content: presentationID))
            VStack(alignment: .leading, spacing: 8) {
                Text(text("תוכן הפרק", "Section contents")).font(.headline)
                Text(section.breadcrumbs.map(\.heading.title).joined(separator: " › "))
                    .font(.subheadline)
                    .fixedSize(horizontal: false, vertical: true)
                    .accessibilityIdentifier("pinkha.authoring.section.breadcrumbs")
                Text(text("מהכותרת שנבחרה עד הכותרת הבאה באותה רמה או מעליה, כולל תוכן בפרקים מקופלים.",
                          "From the selected heading to the next heading at the same level or above, including folded content."))
                    .font(.caption).foregroundStyle(Color.Text.secondary)
                HStack(spacing: 12) {
                    Button { model.showSectionContentsFacet(.tasks, presentedBy: presentationID) } label: {
                        Text(text("משימות \(section.taskIDs.count)", "Tasks \(section.taskIDs.count)"))
                    }
                    .accessibilityIdentifier("pinkha.authoring.section.tasks")
                    Button { model.showSectionContentsFacet(.attachments, presentedBy: presentationID) } label: {
                        Text(text("קבצים \(section.attachmentIDs.count)", "Files \(section.attachmentIDs.count)"))
                    }
                    .accessibilityIdentifier("pinkha.authoring.section.files")
                    Button { model.showSectionContentsFacet(.links, presentedBy: presentationID) } label: {
                        Text(text("קישורים \(section.linkIDs.count)", "Links \(section.linkIDs.count)"))
                    }
                    .accessibilityIdentifier("pinkha.authoring.section.links")
                }
                .font(.subheadline)
                .buttonStyle(.plain)
                .frame(minHeight: 44, alignment: .leading)
                Button(action: search.callback()) {
                    Label(text("חיפוש בפרק זה", "Search this chapter"), systemImage: "magnifyingglass")
                }
                .buttonStyle(.plain)
                .frame(minHeight: 44)
                .accessibilityIdentifier("pinkha.authoring.section.search")
                Text(text("הסינון חל על משימות, קבצים וקישורים. אפשר לפתוח חיפוש נפרד בפרק זה. תוכן העניינים שומר על המיקוד והסינון הקיימים; למקורות ולקישורים החוזרים יש תחום משלהם.",
                          "This scope applies to tasks, files and links. You can open a separate search in this chapter. The outline keeps its existing focus and filter; sources and backlinks have their own scope."))
                    .font(.caption).foregroundStyle(Color.Text.secondary)
                HStack(spacing: 16) {
                    Button { model.showSectionContentsFacet(.outline, presentedBy: presentationID) } label: {
                        Label(text("חזרה לכותרות", "Back to outline"), systemImage: "list.bullet")
                    }
                    Button { model.showFullDocumentContents(presentedBy: presentationID) } label: {
                        Label(text("כל המסמך", "Whole document"), systemImage: "arrow.uturn.backward")
                    }
                    .accessibilityIdentifier("pinkha.authoring.section.clear")
                }
                .font(.subheadline)
                .buttonStyle(.plain)
                .frame(minHeight: 44, alignment: .leading)
            }
            .padding(12)
            .background(Color.Background.secondary)
            .accessibilityElement(children: .contain)
            .accessibilityIdentifier("pinkha.authoring.section.contents")
        } else if model.sectionContents.scopeWasRemoved {
            VStack(alignment: .leading, spacing: 6) {
                Text(text("תחום הפרק אינו זמין עוד. משימות, קבצים וקישורים מוצגים כעת מכל המסמך. המיקוד והסינון הקיימים בתוכן העניינים נשמרים.",
                          "The section is no longer available. Tasks, files and links now cover the whole document. The outline keeps its existing focus and filter."))
                    .font(.caption).foregroundStyle(Color.Text.secondary)
                Button(text("סגירת ההודעה", "Dismiss notice")) {
                    model.showFullDocumentContents(presentedBy: presentationID)
                }
                .buttonStyle(.plain)
                .frame(minHeight: 44)
            }
            .padding(12)
            .accessibilityIdentifier("pinkha.authoring.section.removed")
        }
    }

    private var documentFacetPicker: some View {
        Picker(text("תוכן המסמך", "Document contents"), selection: $model.state.documentFacet) {
            Text(text("כותרות", "Outline")).tag(PinkhaSidebarDocumentFacet.outline)
            Text(text("משימות", "Tasks")).tag(PinkhaSidebarDocumentFacet.tasks)
            Text(text("קבצים", "Files")).tag(PinkhaSidebarDocumentFacet.attachments)
            Text(text("קישורים", "Links")).tag(PinkhaSidebarDocumentFacet.links)
            Text(text("חיפוש", "Search")).tag(PinkhaSidebarDocumentFacet.search)
            Text(text("מקורות", "Sources")).tag(PinkhaSidebarDocumentFacet.sources)
        }
        .accessibilityIdentifier("pinkha.authoring.sidebar.documentFacet")
    }

    private var documentAssociations: some View {
        VStack(spacing: 0) {
            if let error = model.error {
                Text(error).foregroundStyle(Color.Text.secondary).padding()
            }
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
                Text(text("שיוכי המקורות אינם זמינים במסמך הפתוח.",
                    "Source associations are unavailable in the open document."))
                    .foregroundStyle(Color.Text.secondary).padding()
                Spacer()
            }
        }
    }

    private var documentSearch: some View {
        let matches = model.displayedDocumentSearchMatches
        let items = matches.map { PinkhaSidebarNavigationItem(id: $0.id, label: $0.excerpt) }
        let ids = items.map(\.id)
        let visit = model.documentSearchVisit
        let submit = PinkhaDocumentSectionSearchRenderedAction(sidebar: model, operation: .submit)
        let clear = PinkhaDocumentSectionSearchRenderedAction(sidebar: model, operation: .clear)
        return VStack(spacing: 0) {
            if model.acceptsDocumentSearchVisit(visit) { documentSearchScopeControls }
            if !model.acceptsDocumentSearchVisit(visit) {
                Text(text("המסמך או התצוגה השתנו. פתח שוב את החיפוש.",
                          "The document or view changed. Open search again."))
                    .foregroundStyle(Color.Text.secondary).padding()
            } else if model.supportsDocumentSearch {
                HStack(spacing: 8) {
                    TextField(model.sectionSearch.isChapter ? text("חיפוש בפרק", "Search this chapter")
                        : text("חיפוש במסמך", "Search this document"), text: Binding(
                        get: { model.searchState.query },
                        set: { model.updateRenderedDocumentSearchQuery($0, visit: visit) }
                    ))
                    .textFieldStyle(.roundedBorder)
                    .textInputAutocapitalization(.never)
                    .autocorrectionDisabled()
                    .submitLabel(.search)
                    .onSubmit(submit.callback())
                    .accessibilityLabel(text("חיפוש במסמך", "Search this document"))
                    .accessibilityIdentifier("pinkha.authoring.search.query")
                    Button(action: submit.callback()) {
                        Image(systemName: model.searchState.phase == .refreshRequired ? "arrow.clockwise" : "magnifyingglass")
                            .frame(width: 44, height: 44)
                    }
                    .disabled(!model.searchState.hasQuery || model.searchState.activeRequest != nil
                              || !model.sectionSearch.isAvailable)
                    .accessibilityLabel(model.searchState.phase == .refreshRequired
                        ? text("רענון החיפוש", "Refresh search") : text("חיפוש", "Search"))
                    .accessibilityIdentifier("pinkha.authoring.search.submit")
                    if !model.searchState.query.isEmpty {
                        Button(action: clear.callback()) {
                            Image(systemName: "xmark.circle").frame(width: 44, height: 44)
                        }
                        .accessibilityLabel(text("ניקוי החיפוש", "Clear search"))
                    }
                }
                .padding(.horizontal, 12)
                Text(text("מוצגים קטעים שהוחזרו מחיפוש במסמך השמור, ולא בהכרח כל המופעים. בחיפוש בפרק, הקטעים מסוננים לפי הבלוקים הנוכחיים שלו. ייתכן שעריכות חדשות טרם נכללו באינדקס.",
                          "These are returned excerpts from the saved document, not necessarily every occurrence. Chapter search filters them by its current blocks. Recent edits may not yet be indexed."))
                    .font(.caption)
                    .foregroundStyle(Color.Text.secondary)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .padding(.horizontal, 12)
                    .padding(.bottom, 8)
                ScrollViewReader { proxy in
                    ScrollView {
                        LazyVStack(spacing: 0) {
                            documentSearchStatus
                            ForEach(matches) { match in
                                if let value = model.sectionSearch.action(for: match.id) {
                                let action = PinkhaDocumentSectionSearchRenderedAction(sidebar: model, operation: .match(value))
                                Button(action: action.callback()) {
                                    Text(searchExcerpt(match))
                                        .multilineTextAlignment(.leading)
                                        .foregroundStyle(Color.Text.primary)
                                        .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
                                        .padding(.horizontal, 16)
                                        .padding(.vertical, 8)
                                        .contentShape(Rectangle())
                                }
                                .buttonStyle(.plain)
                                .accessibilityLabel(match.excerpt)
                                .accessibilityHint(text("מעבר לבלוק בעורך", "Go to block in editor"))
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
                    .pinkhaSidebarRotor(text("תוצאות החיפוש במסמך", "Document search results"),
                                        items: items, namespace: rotorNamespace) {
                        proxy.scrollTo($0, anchor: .center)
                    }
                }
            } else {
                Text(PinkhaNativeDocumentSearch.Failure.unavailable.errorDescription ?? "")
                    .foregroundStyle(Color.Text.secondary)
                    .padding()
            }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .top)
    }

    private var documentSearchScopeControls: some View {
        let whole = PinkhaDocumentSectionSearchRenderedAction(sidebar: model, operation: .wholeDocument)
        return VStack(alignment: .leading, spacing: 8) {
            Text(model.sectionSearch.isChapter ? text("חיפוש בפרק נבחר", "Selected chapter search")
                                              : text("חיפוש בכל המסמך", "Whole document search"))
                .font(.headline)
            if let section = model.displayedDocumentSearchSection {
                Text(section.breadcrumbs.map(\.heading.title).joined(separator: " › "))
                    .font(.subheadline).fixedSize(horizontal: false, vertical: true)
                Text(text("עד הכותרת הבאה באותה רמה או מעליה, כולל תוכן מקופל.",
                          "Up to the next heading at the same level or above, including folded content."))
                    .font(.caption).foregroundStyle(Color.Text.secondary)
            }
            if model.sectionSearch.isChapter {
                Button(action: whole.callback()) {
                    Label(text("חיפוש בכל המסמך", "Search whole document"), systemImage: "arrow.uturn.backward")
                }
                .buttonStyle(.plain)
                .frame(minHeight: 44)
                .accessibilityIdentifier("pinkha.authoring.search.whole-document")
            } else {
                Text(text("לבחירת פרק, פתח את פעולות הכותרת בתוכן העניינים ובחר חיפוש בפרק זה.",
                          "To choose a chapter, open a heading's actions in the outline and choose Search this chapter."))
                    .font(.caption).foregroundStyle(Color.Text.secondary)
            }
            if model.sectionSearch.hasAcceptedResults, !model.displayedDocumentSearchMatches.isEmpty {
                HStack {
                    if let previous = model.sectionSearch.adjacentAction(offset: -1) {
                        let action = PinkhaDocumentSectionSearchRenderedAction(sidebar: model, operation: .match(previous))
                        Button(action: action.callback()) { Text(text("הקודם", "Previous")) }
                            .accessibilityIdentifier("pinkha.authoring.search.previous")
                    }
                    Text("\((model.sectionSearch.selectedIndex ?? 0) + 1) / \(model.displayedDocumentSearchMatches.count)")
                        .accessibilityIdentifier("pinkha.authoring.search.position")
                    if let next = model.sectionSearch.adjacentAction(offset: 1) {
                        let action = PinkhaDocumentSectionSearchRenderedAction(sidebar: model, operation: .match(next))
                        Button(action: action.callback()) { Text(text("הבא", "Next")) }
                            .accessibilityIdentifier("pinkha.authoring.search.next")
                    }
                }
                .buttonStyle(.plain)
                .frame(minHeight: 44)
            }
        }
        .padding(12)
        .frame(maxWidth: .infinity, alignment: .leading)
        .accessibilityElement(children: .contain)
        .accessibilityIdentifier("pinkha.authoring.search.scope")
    }

    @ViewBuilder
    private var documentSearchStatus: some View {
        if !model.sectionSearch.isAvailable {
            Text(text("הפרק שנבחר אינו זמין עוד. בחר פרק מתוכן העניינים או עבור במפורש לכל המסמך.",
                      "The selected chapter is no longer available. Choose a chapter from the outline or switch explicitly to the whole document."))
                .foregroundStyle(Color.Text.secondary).padding()
        } else if let failure = model.searchFailure ?? model.error {
            Text(failure).foregroundStyle(Color.Text.secondary).padding()
        } else {
            switch model.searchState.phase {
            case .idle:
                Text(text("הזן טקסט ולחץ על חיפוש.", "Enter text, then choose Search."))
                    .foregroundStyle(Color.Text.secondary).padding()
            case .loading:
                ProgressView(text("מחפש במסמך…", "Searching document…")).padding()
            case .refreshRequired:
                Text(text("התוכן או התצוגה השתנו. רענן את החיפוש.",
                          "The content or view changed. Refresh the search."))
                    .foregroundStyle(Color.Text.secondary).padding()
            case .results:
                if model.displayedDocumentSearchMatches.isEmpty {
                    Text(model.sectionSearch.isChapter
                        ? text("לא הוחזרו קטעים השייכים לפרק זה. אין בכך הוכחה שהטקסט אינו מופיע בו.",
                               "No returned excerpts belong to this chapter. This does not establish that the text is absent.")
                        : text("לא הוחזרו קטעי טקסט עבור החיפוש הזה.",
                               "No text excerpts were returned for this search."))
                        .foregroundStyle(Color.Text.secondary).padding()
                }
            case .failed:
                Text(text("החיפוש לא הושלם. אפשר לנסות שוב.", "The search did not complete. You can try again."))
                    .foregroundStyle(Color.Text.secondary).padding()
            }
        }
    }

    private func searchExcerpt(_ match: PinkhaDocumentSearchState.Match) -> AttributedString {
        var text = AttributedString(match.excerpt)
        for range in match.highlights {
            if let range = Range<AttributedString.Index>(range, in: text) {
                text[range].backgroundColor = Color.Light.sky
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
                        empty: model.displayedSectionContents == nil ? text("משימות המסמך יופיעו כאן", "Document tasks appear here") : text("אין משימות בתחום הפרק", "No tasks in this section"))
                    ForEach(displayed) { item in
                        HStack(spacing: 10) {
                            Button {
                                model.setDisplayedTaskCompletion(item, checked: !item.isChecked, presentedBy: presentationID)
                            } label: {
                                Image(systemName: item.isChecked ? "checkmark.square" : "square")
                                    .frame(width: 44, height: 44)
                                    .contentShape(Rectangle())
                            }
                            .buttonStyle(.plain)
                            .disabled(!model.canChangeTaskCompletion)
                            .accessibilityLabel((item.isChecked
                                ? text("פתיחה מחדש: ", "Reopen: ")
                                : text("השלמת משימה: ", "Complete task: "))
                                + (item.text.isEmpty ? Loc.untitled : item.text))
                            .accessibilityValue(item.isChecked
                                ? text("הושלמה", "Completed") : text("לא הושלמה", "Not completed"))
                            .accessibilityIdentifier("pinkha.authoring.task.completion.\(item.id)")

                            Button { model.navigateDisplayedContent(item.id, facet: .tasks, presentedBy: presentationID) } label: {
                                AnytypeText(item.text.isEmpty ? Loc.untitled : item.text, style: .previewTitle2Medium)
                                    .multilineTextAlignment(.leading)
                                    .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
                                    .contentShape(Rectangle())
                            }
                            .buttonStyle(.plain)
                            .accessibilityValue(item.isChecked
                                ? text("הושלמה", "Completed") : text("לא הושלמה", "Not completed"))
                            .accessibilityHint(text("מעבר למשימה בעורך", "Go to task in editor"))
                            .accessibilityIdentifier("pinkha.authoring.task.\(item.id)")
                            .pinkhaSidebarKeyboardRow(id: item.id, orderedIDs: ids, focus: $keyboardFocusedID) {
                                proxy.scrollTo($0, anchor: .center)
                            }
                            .accessibilityRotorEntry(id: item.id, in: rotorNamespace)
                        }
                        .foregroundStyle(Color.Text.primary)
                        .padding(.horizontal, 16)
                        .padding(.vertical, 4)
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
            .pinkhaSidebarRotor(model.displayedSectionContents == nil ? text("משימות המסמך", "Document tasks") : text("משימות הפרק", "Section tasks"), items: items, namespace: rotorNamespace) {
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
                        empty: model.displayedSectionContents == nil ? text("קובצי המסמך יופיעו כאן", "Document files appear here") : text("אין קבצים בתחום הפרק", "No files in this section"))
                    ForEach(displayed) { item in
                        HStack(spacing: 0) {
                            Button { model.navigateDisplayedContent(item.id, facet: .attachments, presentedBy: presentationID) } label: {
                                HStack(spacing: 10) {
                                    Image(systemName: attachmentIcon(item.contentType))
                                        .frame(width: 24)
                                        .accessibilityHidden(true)
                                    VStack(alignment: .leading, spacing: 3) {
                                        AnytypeText(attachmentTitle(item), style: .previewTitle2Medium)
                                            .foregroundStyle(Color.Text.primary)
                                        if let status = attachmentStatus(item.state) {
                                            Text(status).font(.caption).foregroundStyle(Color.Text.secondary)
                                        }
                                    }
                                    .multilineTextAlignment(.leading)
                                    .frame(maxWidth: .infinity, alignment: .leading)
                                }
                                .frame(minHeight: 44)
                                .padding(.horizontal, 16)
                                .padding(.vertical, 4)
                                .contentShape(Rectangle())
                            }
                            .buttonStyle(.plain)
                            .accessibilityHint(text("מעבר לקובץ בעורך", "Go to file in editor"))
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
                                    Image(systemName: "eye")
                                        .frame(width: 44, height: 44)
                                        .contentShape(Rectangle())
                                }
                                .buttonStyle(.plain)
                                .disabled(!item.canPreviewTarget)
                                .accessibilityLabel(text("תצוגה מקדימה של הקובץ", "Preview file") + ": " + attachmentTitle(item))
                                .accessibilityIdentifier("pinkha.authoring.attachment.preview.\(item.id)")
                                .padding(.trailing, 8)
                            }
                        }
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
            .pinkhaSidebarRotor(model.displayedSectionContents == nil ? text("קובצי המסמך", "Document files") : text("קובצי הפרק", "Section files"), items: items, namespace: rotorNamespace) {
                proxy.scrollTo($0, anchor: .center)
            }
        }
    }

    private var links: some View {
        let presentationID = model.sectionContents.presentationID
        return VStack(spacing: 0) {
            if model.displayedSectionContents != nil {
                Text(text("קישורים חוזרים — כל המסמך", "Backlinks — whole document"))
                    .font(.caption).foregroundStyle(Color.Text.secondary)
                    .padding(.horizontal, 16)
            }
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
                    Button(action: begin.callback()) {
                        Label(text("הפרק הזה: קישורים לפי יעד", "This chapter: links by destination"), systemImage: "square.stack")
                            .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
                            .padding(.horizontal, 16)
                    }
                    .buttonStyle(.plain)
                    .disabled(!model.supportsLinkOccurrencesReview)
                    .accessibilityIdentifier("pinkha.authoring.section.links.review.begin")
                }
                Button { model.beginFullDocumentLinkOccurrencesReview(presentedBy: presentationID) } label: {
                    Label(text("כל המסמך: קישורים לפי יעד", "Whole document: links by destination"), systemImage: "square.stack")
                        .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
                        .padding(.horizontal, 16)
                }
                .buttonStyle(.plain)
                .disabled(model.links.isEmpty || !model.supportsLinkOccurrencesReview)
                .accessibilityHint(text("עיון בכל מופעי הקישורים שנטענו במסמך הנוכחי, לפי יעד",
                                        "Review all loaded link occurrences in this document, grouped by destination"))
                .accessibilityIdentifier("pinkha.authoring.links.destinations.begin")
                Divider()
                inDocumentLinks
            }
        }
    }

    private func chapterLinkReview(_ review: PinkhaAuthoringSidebarModel.SectionLinkReview) -> some View {
        let value = review.value
        let close = PinkhaDocumentSectionLinkRenderedAction(sidebar: model, operation: .close(value.id))
        return VStack(alignment: .leading, spacing: 8) {
            Button(action: close.callback()) {
                Label(text("חזרה לקישורי הפרק", "Back to chapter links"), systemImage: "list.bullet")
                    .frame(minHeight: 44)
            }
            .buttonStyle(.plain)
            .accessibilityIdentifier("pinkha.authoring.section.links.review.close")
            Text(value.input.section.root.heading.title).font(.headline)
                .accessibilityAddTraits(.isHeader)
            Text(text("קישורים שנטענו בתחום הפרק בלבד. כל מופע שומר על סדרו המקורי במסמך.",
                      "Loaded links in this chapter only. Every occurrence keeps its original document order."))
                .font(.caption).foregroundStyle(Color.Text.secondary)
            if let group = value.selectedGroup {
                chapterLinkDestination(group, review: value)
            } else {
                chapterLinkDestinations(value)
            }
        }
        .padding(.horizontal, 16)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
        .onChange(of: value.selectedGroupIndex) { _, _ in keyboardFocusedID = nil }
        .accessibilityIdentifier("pinkha.authoring.section.links.review")
    }

    private func chapterLinkDestinations(_ review: PinkhaDocumentSectionLinkReview) -> some View {
        let items = review.groups.map { group in
            PinkhaSidebarNavigationItem(id: "chapter-link-destination-\(group.id)",
                label: (group.occurrences.first?.title ?? text("קישור", "Link"))
                    + ", " + text("\(group.occurrences.count) מופעים בפרק", "\(group.occurrences.count) occurrences in chapter"))
        }
        let ids = items.map(\.id)
        return ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 8) {
                    if review.groups.isEmpty {
                        Text(text("אין קישורים בתחום הפרק.", "No links in this chapter."))
                            .foregroundStyle(Color.Text.secondary)
                    }
                    ForEach(review.groups) { group in
                        let rowID = "chapter-link-destination-\(group.id)"
                        chapterLinkButton(items[group.id].label, systemImage: "link",
                            action: review.action(.group(group.id)),
                            identifier: "pinkha.authoring.section.links.destination.\(group.id)")
                        .pinkhaSidebarKeyboardRow(id: rowID, orderedIDs: ids, focus: $keyboardFocusedID) {
                            proxy.scrollTo($0, anchor: .center)
                        }
                        .accessibilityRotorEntry(id: rowID, in: rotorNamespace)
                        .id(rowID)
                    }
                }
            }
            .pinkhaSidebarRotor(text("יעדי הקישורים בפרק", "Chapter link destinations"),
                items: items, namespace: rotorNamespace) { proxy.scrollTo($0, anchor: .center) }
        }
    }

    private func chapterLinkDestination(_ group: PinkhaDocumentSectionLinkReview.Group,
                                        review: PinkhaDocumentSectionLinkReview) -> some View {
        let selected = review.selectedOccurrenceIndex
        let rows = group.occurrences.enumerated().map { index, occurrence in
            PinkhaSidebarNavigationItem(id: occurrence.id,
                label: text("מופע \(index + 1) מתוך \(group.occurrences.count)", "Occurrence \(index + 1) of \(group.occurrences.count)")
                    + ", " + (occurrence.title ?? text("קישור", "Link")) + ", " + chapterLinkState(occurrence.targetState))
        }
        let ids = rows.map(\.id)
        return VStack(alignment: .leading, spacing: 8) {
            chapterLinkButton(text("יעדי הקישורים בפרק", "Chapter link destinations"), systemImage: "list.bullet",
                action: review.action(.destinations), identifier: "pinkha.authoring.section.links.destinations")
            if let occurrence = review.selectedOccurrence, let selected {
                Text(occurrence.title ?? text("קישור", "Link")).font(.headline)
                Text(text("מופע \(selected + 1) מתוך \(group.occurrences.count) בפרק",
                          "Occurrence \(selected + 1) of \(group.occurrences.count) in chapter"))
                    .font(.subheadline)
                Text(chapterLinkState(occurrence.targetState))
                    .font(.caption).foregroundStyle(Color.Text.secondary)
                HStack {
                    chapterLinkButton(text("הקודם", "Previous"), systemImage: "chevron.backward",
                        action: review.action(.previous), identifier: "pinkha.authoring.section.links.previous")
                    Spacer(minLength: 8)
                    chapterLinkButton(text("הבא", "Next"), systemImage: "chevron.forward",
                        action: review.action(.next), identifier: "pinkha.authoring.section.links.next")
                }
                chapterLinkButton(text("הצגת הקישור בעורך", "Reveal link in editor"), systemImage: "scope",
                    action: review.action(.reveal), identifier: "pinkha.authoring.section.links.reveal")
                if openLinkedDocument != nil {
                    chapterLinkButton(text("פתיחת מסמך היעד", "Open destination"), systemImage: "arrow.up.forward.square",
                        action: review.action(.open), identifier: "pinkha.authoring.section.links.open")
                }
            }
            Divider()
            ScrollViewReader { proxy in
                ScrollView {
                    LazyVStack(alignment: .leading, spacing: 8) {
                        ForEach(Array(group.occurrences.enumerated()), id: \.element.id) { index, occurrence in
                            chapterLinkButton(rows[index].label,
                                systemImage: selected == index ? "checkmark.circle.fill" : "circle",
                                action: review.action(.occurrence(index)),
                                identifier: "pinkha.authoring.section.links.occurrence.\(occurrence.id)")
                            .accessibilityValue(selected == index ? text("נבחר", "Selected") : "")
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
                .pinkhaSidebarRotor(text("מופעי הקישורים בפרק", "Chapter link occurrences"),
                    items: rows, namespace: rotorNamespace) { proxy.scrollTo($0, anchor: .center) }
            }
        }
    }

    private func chapterLinkButton(_ label: String, systemImage: String,
                                   action: PinkhaDocumentSectionLinkReview.Action?,
                                   identifier: String) -> some View {
        let callback: () -> Void
        if let action {
            callback = PinkhaDocumentSectionLinkRenderedAction(sidebar: model, operation: .perform(action))
                .callback(openLinkedDocument: openLinkedDocument)
        } else { callback = {} }
        return Button(action: callback) {
            Label(label, systemImage: systemImage)
                .multilineTextAlignment(.leading)
                .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
        }
        .buttonStyle(.plain)
        .disabled(action == nil)
        .accessibilityIdentifier(identifier)
    }

    private func chapterLinkState(_ state: PinkhaDocumentLinkOccurrences.TargetState) -> String {
        switch state {
        case .empty: return text("לא נבחר יעד", "No target selected")
        case .unavailable: return text("פרטי היעד אינם זמינים", "Target details unavailable")
        case .available: return text("פרטי היעד זמינים", "Target details available")
        case .archived: return text("היעד בארכיון", "Target is archived")
        case .deleted: return text("היעד נמחק", "Target is deleted")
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
                        empty: model.displayedSectionContents == nil ? text("קישורי המסמך יופיעו כאן", "Document links appear here") : text("אין קישורים בתחום הפרק", "No links in this section"))
                    ForEach(displayed) { item in
                        HStack(spacing: 0) {
                            Button { model.navigateDisplayedContent(item.id, facet: .links, presentedBy: presentationID) } label: {
                                HStack(spacing: 10) {
                                    Image(systemName: "link")
                                        .frame(width: 24)
                                        .accessibilityHidden(true)
                                    VStack(alignment: .leading, spacing: 3) {
                                        AnytypeText(linkTitle(item), style: .previewTitle2Medium)
                                            .foregroundStyle(item.targetState == .available
                                                ? Color.Text.primary : Color.Text.secondary)
                                        if let status = linkStatus(item.targetState) {
                                            Text(status).font(.caption).foregroundStyle(Color.Text.secondary)
                                        }
                                    }
                                    .multilineTextAlignment(.leading)
                                    .frame(maxWidth: .infinity, alignment: .leading)
                                }
                                .frame(minHeight: 44)
                                .padding(.horizontal, 16)
                                .padding(.vertical, 4)
                                .contentShape(Rectangle())
                            }
                            .buttonStyle(.plain)
                            .accessibilityLabel(linkAccessibilityLabel(item))
                            .accessibilityHint(text("מעבר לבלוק הקישור בעורך", "Go to link block in editor"))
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
                                    Image(systemName: "arrow.up.forward.square")
                                        .frame(width: 44, height: 44)
                                        .contentShape(Rectangle())
                                }
                                .buttonStyle(.plain)
                                .disabled(!item.canOpenTarget)
                                .accessibilityLabel(text("פתח מסמך מקושר", "Open linked document") + ": " + linkTitle(item))
                                .accessibilityIdentifier("pinkha.authoring.link.open.\(item.id)")
                                .padding(.trailing, 8)
                            }
                        }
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
            .pinkhaSidebarRotor(model.displayedSectionContents == nil ? text("קישורי המסמך", "Document links") : text("קישורי הפרק", "Section links"), items: items, namespace: rotorNamespace) {
                proxy.scrollTo($0, anchor: .center)
            }
        }
    }

    @ViewBuilder
    private var backlinksEntry: some View {
        if let openBacklinks, let property = model.backlinksProperty {
            Button {
                do { openBacklinks(try model.prepareBacklinks(propertyID: property.id)) }
                catch { model.reportNavigationFailure(error) }
            } label: {
                HStack(spacing: 10) {
                    Image(systemName: "arrow.uturn.backward").frame(width: 24).accessibilityHidden(true)
                    AnytypeText(Property.Object.Links.backlinks.title(with: property.selectedObjects.count),
                        style: .previewTitle2Medium)
                        .multilineTextAlignment(.leading)
                        .frame(maxWidth: .infinity, alignment: .leading)
                    Image(systemName: "chevron.forward").accessibilityHidden(true)
                }
                .foregroundStyle(Color.Text.primary)
                .frame(minHeight: 44)
                .padding(.horizontal, 16)
                .padding(.vertical, 4)
                .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            .accessibilityHint(text("פתיחת רשימת הקישורים החוזרים במאפייני המסמך", "Open backlinks in document properties"))
            .accessibilityIdentifier("pinkha.authoring.backlinks.open")
        } else {
            Text(text("קישורים חוזרים אינם זמינים במאפייני המסמך הפתוח.",
                      "Backlinks are unavailable in the open document’s properties."))
                .font(.caption)
                .foregroundStyle(Color.Text.secondary)
                .frame(maxWidth: .infinity, alignment: .leading)
                .padding(.horizontal, 16)
                .padding(.vertical, 8)
                .accessibilityIdentifier("pinkha.authoring.backlinks.unavailable")
        }
        Divider()
    }

    private func linkTitle(_ item: PinkhaNativeSidebarItems.LinkItem) -> String {
        item.title ?? text("קישור", "Link")
    }

    private func linkStatus(_ state: PinkhaNativeSidebarItems.LinkItem.TargetState) -> String? {
        switch state {
        case .empty: return text("לא נבחר יעד", "No target selected")
        case .unavailable: return text("פרטי היעד אינם זמינים", "Target details unavailable")
        case .archived: return text("היעד בארכיון", "Target is archived")
        case .deleted: return text("היעד נמחק", "Target is deleted")
        case .available: return nil
        }
    }

    private func linkAccessibilityLabel(_ item: PinkhaNativeSidebarItems.LinkItem) -> String {
        [linkTitle(item), linkStatus(item.targetState)].compactMap { $0 }.joined(separator: ", ")
    }

    @ViewBuilder
    private func facetStatus(isEmpty: Bool, empty: String) -> some View {
        if let error = model.error {
            Text(error).foregroundStyle(Color.Text.secondary).padding()
        } else if isEmpty {
            Text(empty).foregroundStyle(Color.Text.secondary).padding()
        }
    }

    private func attachmentTitle(_ item: PinkhaNativeSidebarItems.AttachmentItem) -> String {
        if let name = item.name, !name.isEmpty { return name }
        switch item.contentType {
        case .image: return text("תמונה", "Image")
        case .video: return text("וידאו", "Video")
        case .audio: return text("שמע", "Audio")
        case .file, .none: return text("קובץ", "File")
        }
    }

    private func attachmentIcon(_ type: FileContentType) -> String {
        switch type {
        case .image: return "photo"
        case .video: return "video"
        case .audio: return "waveform"
        case .file, .none: return "doc"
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
                        if let error = model.error {
                            Text(error).foregroundStyle(Color.Text.secondary).padding()
                        } else if displayedRows.isEmpty {
                            Text(isFiltering ? text("לא נמצאו כותרות מתאימות", "No matching headings")
                                : text("כותרות המסמך יופיעו כאן", "Document headings appear here"))
                                .foregroundStyle(Color.Text.secondary).padding()
                        }
                        ForEach(displayedRows) { row in
                            let keyboard = PinkhaOutlineKeyboardRenderedAction(sidebar: model,
                                snapshot: keyboardSnapshot, rowID: row.id)
                            let search = PinkhaDocumentSectionSearchRenderedAction(sidebar: model,
                                operation: .chapter(row.id, outline: presentationID))
                            HStack(spacing: 8) {
                                if row.hasChildren && !isFiltering {
                                    Button { model.toggleDisplayedOutline(row.id, presentedBy: presentationID) } label: {
                                        Image(systemName: model.isDisplayedOutlineCollapsed(row.id)
                                            ? (direction == .rightToLeft ? "chevron.left" : "chevron.right")
                                            : "chevron.down")
                                            .frame(width: 28, height: 44)
                                    }
                                    .buttonStyle(.plain)
                                    .accessibilityLabel(text("הרחבה או קיפול של תוכן העניינים", "Expand or collapse outline") + " " + row.heading.title)
                                    .accessibilityValue(model.isDisplayedOutlineCollapsed(row.id)
                                        ? text("מקופל", "Collapsed") : text("מורחב", "Expanded"))
                                } else { Color.clear.frame(width: 28, height: 44) }
                                Button(action: keyboard.selectionCallback(in: model)) {
                                    AnytypeText(row.heading.title, style: .previewTitle2Medium)
                                        .foregroundStyle(isFiltering && !model.isDisplayedOutlineMatch(row.id)
                                            ? Color.Text.secondary : Color.Text.primary)
                                        .multilineTextAlignment(.leading)
                                        .frame(maxWidth: .infinity, minHeight: 44, alignment: .leading)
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
                                Button { model.focusOutline(on: row.id, presentedBy: presentationID) } label: {
                                    Image(systemName: "scope").frame(width: 44, height: 44)
                                }
                                .buttonStyle(.plain)
                                .foregroundStyle(Color.Control.secondary)
                                .disabled(model.outlineFocus.headingID?.utf8.elementsEqual(row.id.utf8) == true)
                                .accessibilityLabel(text("מיקוד בפרק", "Focus on chapter") + " " + row.heading.title)
                                .accessibilityIdentifier("pinkha.authoring.outline.focus.\(row.id)")
                                Button { model.reviewSectionContents(on: row.id, presentedBy: presentationID) } label: {
                                    Image(systemName: "list.bullet.rectangle").frame(width: 44, height: 44)
                                }
                                .buttonStyle(.plain)
                                .foregroundStyle(Color.Control.secondary)
                                .accessibilityLabel(text("עיון בתוכן הפרק", "Review section contents") + " " + row.heading.title)
                                .accessibilityHint(text("משימות, קבצים וקישורים תחת כותרת זו", "Tasks, files and links under this heading"))
                                .accessibilityIdentifier("pinkha.authoring.outline.contents.\(row.id)")
                            }
                            .padding(.leading, CGFloat(model.displayedOutlineDepth(row)) * 16 + 8)
                            .padding(.trailing, 12)
                            .background(model.activeHeadingID == row.id ? Color.primary.opacity(0.06) : Color.clear)
                            .contextMenu {
                                Button(action: search.callback()) {
                                    Label(text("חיפוש בפרק זה", "Search this chapter"), systemImage: "magnifyingglass")
                                }
                                .accessibilityIdentifier("pinkha.authoring.heading.search.\(row.id)")
                                if let options = model.headingStyleOptions(for: row) {
                                    Menu {
                                        ForEach(options.levels, id: \.self) { level in
                                            Button {
                                                model.setHeadingStyle(options.snapshot, level: level, in: options.context)
                                            } label: {
                                                Label(text("כותרת \(level)", "Heading \(level)"),
                                                    systemImage: options.snapshot.level == level ? "checkmark" : "textformat.size")
                                            }
                                            .disabled(options.snapshot.level == level)
                                            .accessibilityIdentifier("pinkha.authoring.heading.level.\(level).\(row.id)")
                                        }
                                    } label: {
                                        Label(text("רמת כותרת", "Heading level"), systemImage: "textformat.size")
                                    }
                                    .accessibilityIdentifier("pinkha.authoring.heading.level.\(row.id)")
                                }
                                if model.canPrepareHeadingMove(for: row) {
                                    Button {
                                        model.prepareHeadingMove(for: row)
                                    } label: {
                                        Label(text("העברת הכותרת והבלוקים המקוננים", "Move heading and nested blocks"),
                                            systemImage: "arrow.up.arrow.down")
                                    }
                                    .accessibilityIdentifier("pinkha.authoring.heading.move.\(row.id)")
                                    Button {
                                        model.prepareHeadingParagraph(for: row)
                                    } label: {
                                        Label(text("הוספת פסקה אחרי הכותרת…", "Add paragraph after heading…"),
                                            systemImage: "text.badge.plus")
                                    }
                                    .accessibilityIdentifier("pinkha.authoring.heading.paragraph.\(row.id)")
                                    Button {
                                        model.prepareHeadingHierarchy(for: row)
                                    } label: {
                                        Label(text("שינוי הורה לכותרת…", "Change heading parent…"), systemImage: "arrow.up.arrow.down")
                                    }
                                    .accessibilityIdentifier("pinkha.authoring.heading.hierarchy.\(row.id)")
                                    Button {
                                        model.prepareHeadingDestination(for: row)
                                    } label: {
                                        Label(text("העברה לכותרת נבחרת…", "Move to chosen heading…"),
                                            systemImage: "arrow.up.arrow.down")
                                    }
                                    .accessibilityIdentifier("pinkha.authoring.heading.destination.\(row.id)")
                                }
                                if model.canChangeNativeChapters, let expanded = model.nativeChapters[row.id] {
                                    Button {
                                        model.setNativeChapter(row.id, expanded: !expanded)
                                    } label: {
                                        Label(expanded ? text("קיפול הפרק בעורך", "Collapse chapter in editor")
                                            : text("פתיחת הפרק בעורך", "Expand chapter in editor"),
                                            systemImage: expanded ? "chevron.up" : "chevron.down")
                                    }
                                    .accessibilityIdentifier("pinkha.authoring.chapter.disclosure.\(row.id)")
                                }
                            }
                            .id(row.id)
                        }
                    }
                    .scrollTargetLayout()
                }
                .pinkhaSidebarRotor(text("כותרות המסמך", "Document headings"), items: items, namespace: rotorNamespace) {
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
        return VStack(alignment: .leading, spacing: 4) {
            if let focus = model.outlineFocus.projection {
                ScrollView(.horizontal) {
                    HStack(spacing: 8) {
                        Button { model.showFullOutline(presentedBy: presentationID) } label: {
                            AnytypeText(text("כל תוכן העניינים", "Full outline"), style: .caption1Medium)
                                .frame(minHeight: 44)
                        }
                        .accessibilityIdentifier("pinkha.authoring.outline.full")
                        ForEach(focus.breadcrumbs) { row in
                            Image(systemName: direction == .rightToLeft ? "chevron.left" : "chevron.right")
                                .accessibilityHidden(true)
                            Button { model.focusOutline(on: row.id, presentedBy: presentationID) } label: {
                                AnytypeText(row.heading.title, style: .caption1Medium)
                                    .lineLimit(1).frame(minHeight: 44)
                            }
                            .disabled(row.id.utf8.elementsEqual(focus.root.id.utf8))
                            .accessibilityLabel(text("מיקוד בפרק", "Focus on chapter") + " " + row.heading.title)
                            .accessibilityIdentifier("pinkha.authoring.outline.ancestor.\(row.id)")
                        }
                    }
                }
                HStack {
                    AnytypeText(text("מיקוד בפרק: ", "Chapter focus: ") + focus.root.heading.title,
                                style: .caption1Regular)
                        .foregroundStyle(Color.Text.secondary)
                        .accessibilityIdentifier("pinkha.authoring.outline.scope")
                    Spacer(minLength: 4)
                    Button { model.moveOutlineFocusUp(presentedBy: presentationID) } label: {
                        Image(systemName: "arrow.up").frame(width: 44, height: 44)
                    }
                    .accessibilityLabel(text("רמה למעלה בתוכן העניינים", "Up one outline level"))
                    .accessibilityIdentifier("pinkha.authoring.outline.up")
                }
            } else if model.outlineFocus.focusWasRemoved {
                AnytypeText(text("הכותרת הממוקדת הוסרה או השתנתה. מוצג תוכן העניינים המלא.",
                                 "The focused heading was removed or changed. Showing the full outline."),
                            style: .caption1Regular)
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityIdentifier("pinkha.authoring.outline.focusRemoved")
            }
        }
        .buttonStyle(.plain)
        .padding(.horizontal, 12)
    }

    private var outlineFilterControls: some View {
        let presentationID = model.outlineFocus.presentationID
        let focused = model.outlineFocus.projection != nil
        return VStack(alignment: .leading, spacing: 4) {
            HStack(spacing: 8) {
                TextField(focused ? text("סינון בתוך הפרק", "Filter within chapter") : text("סינון כותרות", "Filter headings"), text: Binding(
                    get: { model.displayedOutlineQuery },
                    set: { model.updateDisplayedOutlineQuery($0, presentedBy: presentationID) }
                ))
                .textFieldStyle(.roundedBorder)
                .textInputAutocapitalization(.never)
                .autocorrectionDisabled()
                .accessibilityLabel(focused ? text("סינון כותרות בפרק הממוקד", "Filter focused chapter headings") : text("סינון כותרות המסמך", "Filter document headings"))
                .accessibilityIdentifier("pinkha.authoring.outline.filter")
                if !model.displayedOutlineQuery.isEmpty {
                    Button { model.updateDisplayedOutlineQuery("", presentedBy: presentationID) } label: {
                        Image(systemName: "xmark.circle").frame(width: 44, height: 44)
                    }
                    .accessibilityLabel(text("ניקוי סינון הכותרות", "Clear heading filter"))
                    .accessibilityIdentifier("pinkha.authoring.outline.clearFilter")
                }
            }
            if model.displayedOutlineIsFiltering {
                Text("\(model.displayedOutlineMatchCount) " + (focused
                    ? text("כותרות תואמות בפרק", "matching headings in this chapter")
                    : text("כותרות תואמות בכל המסמך", "matching headings in the full document")))
                    .font(.caption)
                    .foregroundStyle(Color.Text.secondary)
                    .accessibilityIdentifier("pinkha.authoring.outline.matchCount")
            }
        }
        .padding(.horizontal, 12)
        .padding(.bottom, 8)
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

    private func text(_ he: String, _ en: String) -> String {
        PinkhaAuthoringStrings.text(he, en, locale: locale)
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

struct PinkhaAuthoringEditorLayout<Sidebar: View, Editor: View>: View {
    @Binding var sidebarPresented: Bool
    let inspectorPresented: Bool
    let onOverlayPresented: (() -> Void)?
    let onOverlayDismissed: (() -> Void)?
    let onOverlayPresentedWithIdentity: ((UUID) -> Void)?
    let onOverlayDismissedWithIdentity: ((UUID) -> Void)?
    @State private var overlayPresentation = PinkhaAuthoringOverlayPresentation()
    let sidebar: Sidebar
    let editor: Editor

    init(sidebarPresented: Binding<Bool>, inspectorPresented: Bool,
         onOverlayPresented: (() -> Void)? = nil, onOverlayDismissed: (() -> Void)? = nil,
         onOverlayPresentedWithIdentity: ((UUID) -> Void)? = nil,
         onOverlayDismissedWithIdentity: ((UUID) -> Void)? = nil,
         @ViewBuilder sidebar: () -> Sidebar, @ViewBuilder editor: () -> Editor) {
        self._sidebarPresented = sidebarPresented
        self.inspectorPresented = inspectorPresented
        self.onOverlayPresented = onOverlayPresented
        self.onOverlayDismissed = onOverlayDismissed
        self.onOverlayPresentedWithIdentity = onOverlayPresentedWithIdentity
        self.onOverlayDismissedWithIdentity = onOverlayDismissedWithIdentity
        self.sidebar = sidebar()
        self.editor = editor()
    }

    var body: some View {
        GeometryReader { geometry in
            let wide = PinkhaSidebarLayout.showsAlongsideEditor(
                width: geometry.size.width, inspectorPresented: inspectorPresented)
            let presentation = overlayPresentation
            HStack(spacing: 0) {
                if sidebarPresented, wide {
                    sidebar.frame(width: min(320, geometry.size.width * 0.3))
                    Divider()
                }
                editor.frame(maxWidth: .infinity, maxHeight: .infinity)
            }
            .sheet(isPresented: Binding(
                get: { sidebarPresented && !wide && !inspectorPresented },
                set: { if !$0, !inspectorPresented { sidebarPresented = false } }
            ), onDismiss: {
                let completedID = presentation.dismiss()
                if overlayPresentation === presentation {
                    overlayPresentation = PinkhaAuthoringOverlayPresentation()
                }
                if let completedID { onOverlayDismissedWithIdentity?(completedID) }
                onOverlayDismissed?()
            }) {
                sidebar.presentationDetents([.large])
                    .onAppear {
                        if let presentedID = presentation.appear() { onOverlayPresentedWithIdentity?(presentedID) }
                        onOverlayPresented?()
                    }
            }
        }
    }
}
