import Foundation
import AnytypeCore

protocol QuickCaptureDraftStorageProtocol: AnyObject, Sendable {
    func draftObjectId(spaceId: String) -> String?
    func draftObjectIds() -> [String]
    func setDraftObjectId(_ objectId: String?, spaceId: String)
    func clearDraftObjectId(_ objectId: String, spaceId: String)
    func lastCaptureSpaceId() -> String?
    func setLastCaptureSpaceId(_ spaceId: String)
}

// Pointers to per-space quick capture draft objects on this device.
// Draft content and isDraft sync. These ids only hint which draft this device resumes.
final class QuickCaptureDraftStorage: QuickCaptureDraftStorageProtocol, Sendable {

    // Only synchronization is shared. Original UserDefaultStorage caches must not
    // outlive a defaults reset or hide a different instance's completed write.
    private static let mutationLock = NSLock()
    private let draftsKey: String
    private let lastSpaceKey: String

    init(
        draftsKey: String = "UserData.QuickCaptureDrafts",
        lastSpaceKey: String = "UserData.QuickCaptureLastSpace"
    ) {
        self.draftsKey = draftsKey
        self.lastSpaceKey = lastSpaceKey
    }

    func draftObjectId(spaceId: String) -> String? {
        withLock {
            UserDefaultStorage<[String: String]>(key: draftsKey, defaultValue: [:]).value[spaceId]
        }
    }

    func draftObjectIds() -> [String] {
        withLock {
            Array(UserDefaultStorage<[String: String]>(key: draftsKey, defaultValue: [:]).value.values)
        }
    }

    func setDraftObjectId(_ objectId: String?, spaceId: String) {
        withLock {
            let storage = UserDefaultStorage<[String: String]>(key: draftsKey, defaultValue: [:])
            var drafts = storage.value
            drafts[spaceId] = objectId
            storage.value = drafts
        }
    }

    func clearDraftObjectId(_ objectId: String, spaceId: String) {
        withLock {
            let storage = UserDefaultStorage<[String: String]>(key: draftsKey, defaultValue: [:])
            var drafts = storage.value
            guard let currentId = drafts[spaceId],
                  currentId.utf8.elementsEqual(objectId.utf8) else { return }
            drafts[spaceId] = nil
            storage.value = drafts
        }
    }

    // Where capture reopens. Separate from general space recency: opening a channel to
    // read it says nothing about where the next note belongs.
    func lastCaptureSpaceId() -> String? {
        withLock {
            let value = UserDefaultStorage<String>(key: lastSpaceKey, defaultValue: "").value
            return value.isEmpty ? nil : value
        }
    }

    func setLastCaptureSpaceId(_ spaceId: String) {
        withLock {
            UserDefaultStorage<String>(key: lastSpaceKey, defaultValue: "").value = spaceId
        }
    }

    private func withLock<Result>(_ operation: () -> Result) -> Result {
        Self.mutationLock.lock()
        defer { Self.mutationLock.unlock() }
        return operation()
    }
}
