import Testing
import UIKit
import Services
@testable import Anytype

@MainActor
struct SyncStatusAccessibilityTests {
    @Test("VoiceOver reads the sync state instead of the drawn icon's identifier")
    func syncButtonNamesItsState() throws {
        let item = EditorSyncStatusItem(statusData: .init(status: .synced, networkId: "network", isHidden: false),
                                        onTap: {})
        let button = try #require(item.subviews.compactMap { $0 as? UIButton }.first)
        #expect(button.accessibilityLabel == Loc.synced)

        item.changeStatusData(.init(status: .offline, networkId: "network", isHidden: false))
        #expect(button.accessibilityLabel == Loc.noConnection)

        item.changeStatusData(.init(status: .synced, networkId: "", isHidden: false))
        #expect(button.accessibilityLabel == Loc.localOnly)
    }
}
