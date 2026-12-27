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
    private let captionBuilder = WritingCaptionBuilder()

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

    func card(snapshot: PinkhaSpaceStudySnapshot?) -> ContinueWritingCardModel? {
        guard let details else { return nil }
        return ContinueWritingCardModel(
            icon: details.objectIconImage,
            caption: captionBuilder.caption(for: details),
            title: details.pluralDisplayTitle,
            snippet: details.subtitle,
            tags: snapshot?.summaries[details.id].map(HomeStudyText.summary) ?? [],
            onTap: { [weak self] in self?.output?.onObjectSelected(screenData: details.screenData()) }
        )
    }

    func onTapHeader() {
        withAnimation(.disclosure) {
            isExpanded.toggle()
        }
        expandedService.setState(section: .continueWriting, isExpanded: isExpanded)
    }
}
