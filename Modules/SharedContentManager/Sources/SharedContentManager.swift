import Foundation
import UIKit
import AnytypeCore

public protocol SharedContentManagerProtocol: AnyObject, Sendable {
    func importAndSaveItem(item: SafeSendable<NSExtensionItem>) async throws -> SharedContent
    func importAndSaveItems(items: SafeSendable<[NSExtensionItem]>, suggestedConversationId: String?) async throws -> SharedContent
    func saveSharedContent(content: SharedContent) async throws
    func getSharedContent() async throws -> SharedContent
    @available(*, deprecated, message: "Acknowledge the exact SharedContent saved by the consumer.")
    func clearSharedContent() async throws
    func clearSharedContent(content: SharedContent) async throws
    func setSuggestedConversationId(_ conversationId: String?) async throws
}

actor SharedContentManager: SharedContentManagerProtocol {
    private let encoder = JSONEncoder()
    private let decoder = JSONDecoder()
    private let userDefaults: UserDefaults?
    private let sharedFileStorage: SharedFileStorageProtocol
    private let sharedContentImporter: SharedContentImporterProtocol
    private var isImporting = false

    init(sharedFileStorage: SharedFileStorageProtocol, sharedContentImporter: SharedContentImporterProtocol,
         suiteName: String = TargetsConstants.appGroup) {
        self.sharedFileStorage = sharedFileStorage
        self.sharedContentImporter = sharedContentImporter
        self.userDefaults = UserDefaults(suiteName: suiteName)
        encoder.outputFormatting = [.sortedKeys]
    }

    func importAndSaveItem(item: SafeSendable<NSExtensionItem>) async throws -> SharedContent {
        try await importAndSaveItems(items: SafeSendable(value: [item.value]), suggestedConversationId: nil)
    }

    func importAndSaveItems(items safeItems: SafeSendable<[NSExtensionItem]>,
                            suggestedConversationId: String?) async throws -> SharedContent {
        guard !isImporting else { throw SharedContentManagerError.importInProgress }
        try Task.checkCancellation()
        isImporting = true
        defer { isImporting = false }
        // Capture the original single-slot handoff under the same OS lock used
        // by every process. No lock is held while a provider is awaited.
        let previousPayload = try sharedFileStorage.withHandoffLock { try readPayload() }
        let items = safeItems.value
        var imported: [SharedContentItem] = []
        var debugItems: [SharedContentDebugItem] = []
        var publicationAttempted = false
        do {
            for item in items {
                try Task.checkCancellation()
                let attachments = item.attachments ?? []
                debugItems += attachments.map { SharedContentDebugItem(mimeTypes: $0.registeredTypeIdentifiers) }
                if attachments.isEmpty, let text = item.attributedContentText?.string, !text.isEmpty {
                    imported.append(.text(text))
                } else {
                    imported += try await sharedContentImporter.importData(items: SafeSendable(value: attachments))
                }
            }
            try Task.checkCancellation()
            guard !imported.isEmpty else { throw ShareExtensionError.parseFailure }
            // The original consumer expects text first, with stable provider order
            // within each kind; retain that policy across all extension items.
            let sorted = imported.filter { $0.isText } + imported.filter { !$0.isText }
            let content = SharedContent(
                title: items.lazy.compactMap { $0.attributedTitle?.string }.first,
                items: sorted,
                debugInfo: SharedContentDebugInfo(items: debugItems),
                suggestedConversationId: suggestedConversationId
            )
            try sharedFileStorage.withHandoffLock {
                try Task.checkCancellation()
                let current = try readPayload()
                // The consumer may acknowledge the previous handoff while this
                // import is staging. A different producer's new handoff wins:
                // never silently replace it from a stale provider completion.
                guard current == nil || samePayloadBytes(current, previousPayload) else {
                    throw SharedContentManagerError.handoffChanged
                }
                publicationAttempted = true
                try persistContent(content)
            }
            // A previous consumer can still be uploading its captured content.
            // Its files belong to that consumer until an explicit acknowledgement.
            return content
        } catch {
            // A failed synchronize after set is an uncertain publication. Keep
            // those files: the original payload may already reference them.
            if !publicationAttempted {
                try? sharedFileStorage.removeFiles(at: fileURLs(imported))
            }
            throw error
        }
    }

    func saveSharedContent(content: SharedContent) throws {
        guard !isImporting else { throw SharedContentManagerError.importInProgress }
        try sharedFileStorage.withHandoffLock {
            if let current = try readPayload() {
                // The original public setter cannot identify an old revision.
                // Allow an idempotent save, never overwrite somebody else's slot.
                guard try canonicalData(decode(current)) == canonicalData(content) else {
                    throw SharedContentManagerError.handoffChanged
                }
                return
            }
            try persistContent(content)
        }
    }

    func getSharedContent() throws -> SharedContent {
        try sharedFileStorage.withHandoffLock {
            guard let payload = try readPayload() else { throw SharedContentManagerError.common }
            return try decode(payload)
        }
    }

    @available(*, deprecated, message: "Acknowledge the exact SharedContent saved by the consumer.")
    func clearSharedContent() throws {
        guard !isImporting else { throw SharedContentManagerError.importInProgress }
        // A no-argument clear cannot identify the completed consumer after an
        // actor suspension or a second extension process. Fail without deleting.
        throw SharedContentManagerError.acknowledgementRequired
    }

    func clearSharedContent(content acknowledged: SharedContent) throws {
        guard !isImporting else { throw SharedContentManagerError.importInProgress }
        try sharedFileStorage.withHandoffLock {
            let payload = try readPayload()
            let current = try payload.map(decode)
            let matches = try current.map { try canonicalData($0) == canonicalData(acknowledged) } ?? false
            if matches {
                guard let userDefaults else { throw SharedContentManagerError.common }
                userDefaults.removeObject(forKey: SharedUserDefaultsKey.sharingExtension)
                guard userDefaults.synchronize() else {
                    // The removal is uncertain; keep every possibly referenced file.
                    throw SharedContentManagerError.publicationUncertain
                }
            }
            // An old acknowledgement must not remove a newer payload, any
            // currently referenced file, or another producer's unpublished staging.
            let protected = Set(matches ? [] : fileURLs(current?.items ?? []).map { $0.standardizedFileURL.deletingLastPathComponent() })
            let removable = fileURLs(acknowledged.items).filter {
                !protected.contains($0.standardizedFileURL.deletingLastPathComponent())
            }
            try sharedFileStorage.removeFiles(at: removable)
        }
    }

    func setSuggestedConversationId(_ conversationId: String?) throws {
        guard !isImporting else { throw SharedContentManagerError.importInProgress }
        try sharedFileStorage.withHandoffLock {
            guard let payload = try readPayload() else { throw SharedContentManagerError.common }
            var content = try decode(payload)
            content.suggestedConversationId = conversationId
            try persistContent(content)
        }
    }

    // Only called within the short cross-process handoff lock.
    private func readPayload() throws -> String? {
        guard let userDefaults else { throw SharedContentManagerError.common }
        guard userDefaults.synchronize() else { throw SharedContentManagerError.publicationUncertain }
        return userDefaults.string(forKey: SharedUserDefaultsKey.sharingExtension)
    }

    private func persistContent(_ content: SharedContent) throws {
        guard let userDefaults,
              let jsonString = String(data: try canonicalData(content), encoding: .utf8) else {
            throw SharedContentManagerError.common
        }
        userDefaults.set(jsonString, forKey: SharedUserDefaultsKey.sharingExtension)
        guard userDefaults.synchronize() else { throw SharedContentManagerError.publicationUncertain }
    }

    private func decode(_ payload: String) throws -> SharedContent {
        try decoder.decode(SharedContent.self, from: Data(payload.utf8))
    }

    private func canonicalData(_ content: SharedContent) throws -> Data {
        try encoder.encode(content)
    }

    private func samePayloadBytes(_ lhs: String?, _ rhs: String?) -> Bool {
        lhs.map { Data($0.utf8) } == rhs.map { Data($0.utf8) }
    }

    private func fileURLs(_ items: [SharedContentItem]) -> [URL] {
        items.compactMap { if case .file(let url) = $0 { return url }; return nil }
    }
}
