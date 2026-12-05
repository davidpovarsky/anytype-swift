import Foundation
import UniformTypeIdentifiers
import UIKit
import AnytypeCore

enum ShareExtensionError: Error {
    case parseFailure
    case copyFailure
}

public protocol SharedContentImporterProtocol: AnyObject, Sendable {
    func importData(items: SafeSendable<[NSItemProvider]>) async throws -> [SharedContentItem]
}

final class SharedContentImporter: SharedContentImporterProtocol {
    private let typeText = UTType.plainText
    private let typeURL = UTType.url
    private let typeFileUrl = UTType.fileURL
    private let typeImage = UTType.image
    private let typeVisualContent = UTType.audiovisualContent
    private let sharedFileStorage: SharedFileStorageProtocol
    private let formatter = DateFormatter.photoDateTimeFormatter

    init(sharedFileStorage: SharedFileStorageProtocol) {
        self.sharedFileStorage = sharedFileStorage
    }

    func importData(items: SafeSendable<[NSItemProvider]>) async throws -> [SharedContentItem] {
        try Task.checkCancellation()
        let importDate = Date()
        // Retain the original ordered concurrent provider mechanism. Collect all
        // outcomes so a failed or cancelled import can remove only its own files.
        let results = await withSortedTaskGroup(of: Result<SharedContentItem, Error>.self) { taskGroup in
            for (index, provider) in items.value.enumerated() {
                let safeProvider = provider.sendable()
                taskGroup.addTask {
                    do {
                        try Task.checkCancellation()
                        let itemProvider = safeProvider.value
                        let item: SharedContentItem
                        // Preserve the original most-specific type precedence.
                        if itemProvider.hasItemConformingToTypeIdentifier(self.typeFileUrl.identifier) {
                            item = try await self.handleFileURL(itemProvider: itemProvider)
                        } else if itemProvider.hasItemConformingToTypeIdentifier(self.typeImage.identifier) {
                            item = try await self.handleImage(itemProvider: itemProvider, index: index, importDate: importDate)
                        } else if itemProvider.hasItemConformingToTypeIdentifier(self.typeVisualContent.identifier) {
                            item = try await self.handleAudioAndVideo(itemProvider: itemProvider)
                        } else if itemProvider.hasItemConformingToTypeIdentifier(self.typeURL.identifier) {
                            item = try await self.handleURL(itemProvider: itemProvider)
                        } else if itemProvider.hasItemConformingToTypeIdentifier(self.typeText.identifier) {
                            item = try await self.handleText(itemProvider: itemProvider)
                        } else {
                            throw ShareExtensionError.parseFailure
                        }
                        return .success(item)
                    } catch {
                        return .failure(error)
                    }
                }
            }
            return await taskGroup.waitResult()
        }
        do {
            try Task.checkCancellation()
            return try results.map { try $0.get() }
        } catch {
            let files = results.compactMap { result -> URL? in
                guard case .success(.file(let url)) = result else { return nil }
                return url
            }
            try? sharedFileStorage.removeFiles(at: files)
            throw error
        }
    }

    private func handleText(itemProvider: NSItemProvider) async throws -> SharedContentItem {
        // Request one exact advertised representation. The original provider
        // must not be invoked again merely to decode its returned bytes.
        let readableTypes = Set(NSString.readableTypeIdentifiersForItemProvider)
        let identifier = itemProvider.registeredTypeIdentifiers.first {
            readableTypes.contains($0) && UTType($0)?.conforms(to: typeText) == true
        } ?? typeText.identifier
        let item = try await SharedItemProviderLoader.loadItem(
            from: itemProvider.sendable(), forTypeIdentifier: identifier
        ).value
        try Task.checkCancellation()
        if let text = item as? NSString { return .text(text as String) }
        guard let data = item as? Data else { throw ShareExtensionError.parseFailure }
        // Foundation's original reader interprets the advertised encoding.
        // No UTF-8 assumption, replacement decoding, or second provider load.
        let text = try NSString.object(withItemProviderData: data, typeIdentifier: identifier)
        try Task.checkCancellation()
        return .text(text as String)
    }

    private func handleURL(itemProvider: NSItemProvider) async throws -> SharedContentItem {
        let item = try await SharedItemProviderLoader.loadItem(
            from: itemProvider.sendable(), forTypeIdentifier: typeURL.identifier
        ).value
        try Task.checkCancellation()
        guard let url = item as? NSURL else { throw ShareExtensionError.parseFailure }
        return .url(url as URL)
    }

    private func handleFileURL(itemProvider: NSItemProvider) async throws -> SharedContentItem {
        let item = try await SharedItemProviderLoader.loadItem(
            from: itemProvider.sendable(), forTypeIdentifier: typeFileUrl.identifier
        ).value
        try Task.checkCancellation()
        guard let url = item as? NSURL else { throw ShareExtensionError.copyFailure }
        return .file(try sharedFileStorage.saveFileToGroup(url: url as URL))
    }

    private func handleImage(itemProvider: NSItemProvider, index: Int, importDate: Date) async throws -> SharedContentItem {
        let item = try await SharedItemProviderLoader.loadItem(
            from: itemProvider.sendable(), forTypeIdentifier: typeImage.identifier
        ).value
        try Task.checkCancellation()
        if let url = item as? NSURL {
            return .file(try sharedFileStorage.saveFileToGroup(url: url as URL))
        }
        if let image = item as? UIImage {
            let name = "PHOTO-\(formatter.string(from: importDate))-\(index)"
            return .file(try sharedFileStorage.saveImageToGroup(image: image, name: name))
        }
        throw ShareExtensionError.parseFailure
    }

    private func handleAudioAndVideo(itemProvider: NSItemProvider) async throws -> SharedContentItem {
        let item = try await SharedItemProviderLoader.loadItem(
            from: itemProvider.sendable(), forTypeIdentifier: typeVisualContent.identifier
        ).value
        try Task.checkCancellation()
        guard let url = item as? NSURL else { throw ShareExtensionError.parseFailure }
        return .file(try sharedFileStorage.saveFileToGroup(url: url as URL))
    }
}
