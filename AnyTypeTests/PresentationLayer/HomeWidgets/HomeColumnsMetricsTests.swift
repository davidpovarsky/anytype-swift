import Testing
import Foundation
@testable import Anytype

struct HomeColumnsMetricsTests {

    private let sections = HomeSectionsConfiguration.default.visibleSections
    private let landscape = CGSize(width: 1180, height: 820)

    @Test func landscapePadUsesTwoColumns() {
        #expect(HomeColumnsMetrics.usesTwoColumns(size: landscape, isPad: true, sections: sections))
    }

    @Test func portraitPadUsesOneColumn() {
        let size = CGSize(width: 1032, height: 1376)
        #expect(!HomeColumnsMetrics.usesTwoColumns(size: size, isPad: true, sections: sections))
    }

    @Test func narrowWindowUsesOneColumn() {
        let size = CGSize(width: 580, height: 500)
        #expect(!HomeColumnsMetrics.usesTwoColumns(size: size, isPad: true, sections: sections))
    }

    @Test func phoneInLandscapeUsesOneColumn() {
        let size = CGSize(width: 932, height: 430)
        #expect(!HomeColumnsMetrics.usesTwoColumns(size: size, isPad: false, sections: sections))
    }

    @Test func hiddenListKeepsOneColumn() {
        let study: [HomeSection] = [.pinned, .unread, .continueWriting, .openQuestions, .bin]
        #expect(!HomeColumnsMetrics.usesTwoColumns(size: landscape, isPad: true, sections: study))
    }
}
