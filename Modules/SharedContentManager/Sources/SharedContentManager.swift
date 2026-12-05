import Foundation
import UIKit
import AnytypeCore

public protocol SharedContentManagerProtocol: AnyObject, Sendable {
    func importAndSaveItem(item: SafeSendable<NSExtensionItem>) async throws -> SharedContent
    func importAndSaveItems(items: SafeSendable<[NSExtensionItem]>, suggestedConversationId: String?) async throws -> SharedContent
    func saveSharedContent(content: SharedContent) async throws
    func getSharedContent() async throws -> SharedContent
    func clearSharedContent() async throws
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
        let previous = try? getSharedContent()
        let items = safeItems.value
        var imported: [SharedContentItem] = []
        var debugItems: [SharedContentDebugItem] = []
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
            // Publish the complete existing Codable payload once. A failed import
            // must leave the previous handoff and all its files readable.
            try persistContent(content)
            if let previous { try? sharedFileStorage.removeFiles(at: fileURLs(previous.items)) }
            return content
        } catch {
            try? sharedFileStorage.removeFiles(at: fileURLs(imported))
            throw error
        }
    }

    func saveSharedContent(content: SharedContent) throws {
        guard !isImporting else { throw SharedContentManagerError.importInProgress }
        try persistContent(content)
    }

    private func persistContent(_ content: SharedContent) throws {
        guard let userDefaults else { throw SharedContentManagerError.common }
        let sharedData = try encoder.encode(content)
        guard let jsonString = String(data: sharedData, encoding: .utf8) else {
            throw SharedContentManagerError.common
        }
        userDefaults.set(jsonString, forKey: SharedUserDefaultsKey.sharingExtension)
        userDefaults.synchronize()
    }

    func getSharedContent() throws -> SharedContent {
        guard let jsonString = userDefaults?.string(forKey: SharedUserDefaultsKey.sharingExtension),
              let data = jsonString.data(using: .utf8) else { throw SharedContentManagerError.common }
        return try decoder.decode(SharedContent.self, from: data)
    }

    func clearSharedContent() throws {
        guard !isImporting else { throw SharedContentManagerError.importInProgress }
        try sharedFileStorage.clearStorage()
        userDefaults?.removeObject(forKey: SharedUserDefaultsKey.sharingExtension)
    }

    func setSuggestedConversationId(_ conversationId: String?) throws {
        guard !isImporting else { throw SharedContentManagerError.importInProgress }
        var content = try getSharedContent()
        content.suggestedConversationId = conversationId
        try persistContent(content)
    }

    private func fileURLs(_ items: [SharedContentItem]) -> [URL] {
        items.compactMap { if case .file(let url) = $0 { return url }; return nil }
    }
}
