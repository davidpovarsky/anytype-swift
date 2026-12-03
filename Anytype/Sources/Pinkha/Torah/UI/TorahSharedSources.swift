import PinkhaSharedTorah
import TorahInspectorCore

/// Public corpus services live with the application. Native document authority
/// still belongs to each original editor/consent owner and is never cached here.
@MainActor
enum TorahSharedSources {
    private static let original = Result {
        try PinkhaSharedTorahService.appGroup(attribution: [.init(title: "אוצריא")])
    }

    static func service() throws -> PinkhaSharedTorahService { try original.get() }
}
