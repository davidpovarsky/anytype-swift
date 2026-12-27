import Foundation
import SwiftUI
import Services

struct AllWritingsQuery: Equatable {
    var typeId: String?
    var limit: Int
}

@MainActor
@Observable
final class AllWritingsSectionViewModel {

    private static let singleColumnPage = 5
    private static let twoColumnsPage = 7
    private static let nextPage = 20
    private static let allTabId = "all"

    @ObservationIgnored
    private let spaceId: String
    @ObservationIgnored
    private weak var output: (any CommonWidgetModuleOutput)?
    @ObservationIgnored
    private let captionBuilder = WritingCaptionBuilder()

    @ObservationIgnored
    @Injected(\.expandedService)
    private var expandedService: any ExpandedServiceProtocol
    @ObservationIgnored
    @Injected(\.writingTypesProvider)
    private var writingTypesProvider: any WritingTypesProviderProtocol
    @ObservationIgnored
    @Injected(\.writingsSubscriptionService)
    private var writingsSubscriptionService: any WritingsSubscriptionServiceProtocol

    @ObservationIgnored
    private var firstPage = AllWritingsSectionViewModel.singleColumnPage
    private var types: [ObjectType] = []
    private(set) var query = AllWritingsQuery(typeId: nil, limit: AllWritingsSectionViewModel.singleColumnPage)
    private(set) var rows: [ListWidgetRowModel]?
    private(set) var canShowMore = false
    var isExpanded = true

    init(spaceId: String, output: (any CommonWidgetModuleOutput)?) {
        self.spaceId = spaceId
        self.output = output
        self.isExpanded = expandedService.isExpanded(section: .allWritings, defaultValue: true)
    }

    var tabs: [ViewWidgetTabsItemModel] {
        guard types.isNotEmpty else { return [] }
        return [tab(id: Self.allTabId, title: Loc.all, typeId: nil)]
            + types.map { tab(id: $0.id, title: $0.pluralDisplayName, typeId: $0.id) }
    }

    func startTypesTask() async {
        for await types in writingTypesProvider.typesPublisher(spaceId: spaceId).values {
            self.types = types.all
            // A type that was removed can no longer be the filter.
            if let typeId = query.typeId, !types.all.contains(where: { $0.id == typeId }) {
                select(typeId: nil)
            }
        }
    }

    func startWritingsTask() async {
        let query = query
        await writingsSubscriptionService.startSubscription(
            spaceId: spaceId,
            scope: WritingsSubscriptionScope(typeId: query.typeId),
            limit: query.limit
        ) { [weak self] details in
            // An update of the previous filter can still arrive after the filter changed.
            guard let self, self.query == query else { return }
            self.rows = details.map { self.row($0) }
            self.canShowMore = details.count >= query.limit
        }
    }

    func updateFirstPage(twoColumns: Bool) {
        let page = twoColumns ? Self.twoColumnsPage : Self.singleColumnPage
        // A list that the user already extended stays as long as it is.
        if query.limit == firstPage { query.limit = page }
        firstPage = page
    }

    func onTapHeader() {
        withAnimation(.disclosure) {
            isExpanded.toggle()
        }
        expandedService.setState(section: .allWritings, isExpanded: isExpanded)
    }

    func onTapShowMore() {
        if let typeId = query.typeId {
            output?.onObjectSelected(
                screenData: .editor(.type(EditorTypeObject(objectId: typeId, spaceId: spaceId)))
            )
        } else {
            query.limit += Self.nextPage
        }
    }

    private func select(typeId: String?) {
        guard query.typeId != typeId else { return }
        query = AllWritingsQuery(typeId: typeId, limit: firstPage)
    }

    private func tab(id: String, title: String, typeId: String?) -> ViewWidgetTabsItemModel {
        ViewWidgetTabsItemModel(
            dataviewId: id,
            title: title,
            isSelected: query.typeId == typeId,
            onTap: { [weak self] in self?.select(typeId: typeId) }
        )
    }

    private func row(_ details: ObjectDetails) -> ListWidgetRowModel {
        let screenData = details.screenData()
        return ListWidgetRowModel(
            objectId: details.id,
            icon: details.objectIconImage,
            title: details.pluralDisplayTitle,
            description: captionBuilder.caption(for: details),
            chatPreview: nil,
            parentBadge: nil,
            screenData: screenData,
            onTap: { [weak self] in self?.output?.onObjectSelected(screenData: screenData) }
        )
    }
}
