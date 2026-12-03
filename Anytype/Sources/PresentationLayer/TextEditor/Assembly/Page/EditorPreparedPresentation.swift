import SwiftUI
import UIKit

/// Host presentation for an explicitly prepared original renderer. These are
/// UI routes, not account authority. A route must re-enter the same native
/// owner for document work; absent callbacks mean unsupported capabilities.
/// The ordinary Heart renderer has no value here and keeps its existing routes.
@MainActor
struct EditorPreparedPresentation {
    let settingsMenu: AnyView
    let onUnsupportedAction: (String) -> Void
    let onBack: () -> Void
    let onBackToRoot: () -> Void
    let onTitle: () -> Void
    let onSyncStatus: () -> Void
    let onAppear: (EditorPageController) -> Void
    let onDisappear: (EditorPageController) -> Void
    let onHanlin: ((EditorPageController) -> Void)?
    let onMiniApps: ((EditorPageController) -> Void)?
}
