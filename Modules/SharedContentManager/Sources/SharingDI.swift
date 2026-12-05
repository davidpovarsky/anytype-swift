import Foundation

public final class SharingDI: Sendable {
    public static let shared = SharingDI()

    private let manager: any SharedContentManagerProtocol

    private init() {
        let storage = SharedFileStorage()
        manager = SharedContentManager(sharedFileStorage: storage,
            sharedContentImporter: SharedContentImporter(sharedFileStorage: storage))
    }

    public func sharedContentManager() -> SharedContentManagerProtocol {
        manager
    }
}
