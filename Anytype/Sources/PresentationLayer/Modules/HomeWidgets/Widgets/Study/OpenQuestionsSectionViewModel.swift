import Foundation
import SwiftUI
import Services
import PinkhaKit

@MainActor
@Observable
final class OpenQuestionsSectionViewModel {

    private static let collapsedCount = 3

    @ObservationIgnored
    private weak var output: (any CommonWidgetModuleOutput)?

    @ObservationIgnored
    @Injected(\.expandedService)
    private var expandedService: any ExpandedServiceProtocol

    var isExpanded = true
    private(set) var showsAll = false

    init(output: (any CommonWidgetModuleOutput)?) {
        self.output = output
        self.isExpanded = expandedService.isExpanded(section: .openQuestions, defaultValue: true)
    }

    func rows(snapshot: PinkhaSpaceStudySnapshot?) -> [ListWidgetRowModel] {
        guard let questions = snapshot?.questions else { return [] }
        return (showsAll ? questions[...] : questions.prefix(Self.collapsedCount)).map { row($0) }
    }

    func canShowMore(snapshot: PinkhaSpaceStudySnapshot?) -> Bool {
        !showsAll && (snapshot?.questions.count ?? 0) > Self.collapsedCount
    }

    func onTapHeader() {
        withAnimation(.disclosure) {
            isExpanded.toggle()
        }
        expandedService.setState(section: .openQuestions, isExpanded: isExpanded)
    }

    func onTapShowAll() {
        withAnimation(.disclosure) {
            showsAll = true
        }
    }

    private func row(_ item: PinkhaSpaceOpenQuestion) -> ListWidgetRowModel {
        let question = item.question
        // Opens the document at the paragraph that the question is about.
        let screenData = ScreenData.editor(.page(EditorPageObject(
            objectId: question.objectID,
            spaceId: question.spaceID,
            blockId: question.blockID
        )))
        return ListWidgetRowModel(
            objectId: question.id.uuidString,
            icon: .object(.customIcon(CustomIconData(icon: .helpCircle, customColor: .gray))),
            title: question.text.replacedNewlinesWithSpaces,
            description: item.documentTitle.isEmpty ? Loc.untitled : item.documentTitle,
            chatPreview: nil,
            parentBadge: nil,
            screenData: screenData,
            onTap: { [weak self] in self?.output?.onObjectSelected(screenData: screenData) }
        )
    }
}
