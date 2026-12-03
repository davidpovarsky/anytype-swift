import UIKit

/// Inert acceptance host. Each test explicitly receives and retains its existing
/// native owner before mounting the original renderer in the UIKit-owned scene.
@main
@MainActor
final class PreparedEditorProbeAppDelegate: UIResponder, UIApplicationDelegate {
    static let sceneConfigurationName = "PRO02 Original Editor Probe"

    func application(
        _ application: UIApplication,
        didFinishLaunchingWithOptions launchOptions: [UIApplication.LaunchOptionsKey: Any]?
    ) -> Bool {
        true
    }

    func application(
        _ application: UIApplication,
        configurationForConnecting connectingSceneSession: UISceneSession,
        options: UIScene.ConnectionOptions
    ) -> UISceneConfiguration {
        let configuration = UISceneConfiguration(
            name: Self.sceneConfigurationName,
            sessionRole: connectingSceneSession.role
        )
        configuration.sceneClass = UIWindowScene.self
        configuration.delegateClass = PreparedEditorProbeSceneDelegate.self
        return configuration
    }
}

/// UIKit creates the scene and session. This delegate retains only an inert
/// window; tests retain responsibility for their explicitly supplied native owner.
@MainActor
final class PreparedEditorProbeSceneDelegate: UIResponder, UIWindowSceneDelegate {
    var window: UIWindow?

    func scene(
        _ scene: UIScene,
        willConnectTo session: UISceneSession,
        options connectionOptions: UIScene.ConnectionOptions
    ) {
        guard let windowScene = scene as? UIWindowScene else { return }
        let window = UIWindow(windowScene: windowScene)
        window.rootViewController = UIViewController()
        window.backgroundColor = .systemBackground
        self.window = window
        window.makeKeyAndVisible()
    }
}
