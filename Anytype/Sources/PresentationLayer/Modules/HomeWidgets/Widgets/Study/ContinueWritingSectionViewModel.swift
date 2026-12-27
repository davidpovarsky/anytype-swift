import Foundation
import SwiftUI
import Services
import PinkhaKit

@MainActor
@Observable
final class ContinueWritingSectionViewModel {

    @ObservationIgnored
    private let spaceId: String
    @ObservationIgnored
    private weak var output: (any CommonWidgetModuleOutput)?

    @ObservationIgnored
    @Injected(\.expandedService)
    private var expandedService: any ExpandedServiceProtocol
    @ObservationIgnored
    @Injected(\.writingsSubscriptionService)
    private var writingsSubscriptionService: any WritingsSubscriptionServiceProtocol

    private var details: ObjectDetails?
    var isExpanded = true

    init(spaceId: String, output: (any CommonWidgetModuleOutput)?) {
        self.spaceId = spaceId
        self.output = output
        self.isExpanded = expandedService.isExpanded(section: .continueWriting, defaultValue: true)
    }

    func startSubscriptions() async {
        await writingsSubscriptionService.startSubscription(
            spaceId: spaceId,
            scope: WritingsSubscriptionScope(onlyEditedByMe: true),
            limit: 1
        ) { [weak self] details in
            self?.details = details.first
        }
    }

    func row(snapshot: PinkhaSpaceStudySnapshot?) -> ListWidgetRowModel? {
        guard let details else { return nil }
        let screenData = details.screenData()
        return ListWidgetRowModel(
            objectId: details.id,
            icon: details.objectIconImage,
            title: details.pluralDisplayTitle,
            description: snapshot?.summaries[details.id].flatMap(HomeStudyText.summary) ?? details.subtitle,
            chatPreview: nil,
            parentBadge: nil,
            screenData: screenData,
            onTap: { [weak self] in self?.output?.onObjectSelected(screenData: screenData) }
        )
    }

    func onTapHeader() {
        withAnimation(.disclosure) {
            isExpanded.toggle()
        }
        expandedService.setState(section: .continueWriting, isExpanded: isExpanded)
    }
}
