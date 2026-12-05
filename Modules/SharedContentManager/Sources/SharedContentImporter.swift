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
        // Preserve the native legacy NSString value before requesting modern
        // typed decoding. canLoadObject alone also returns true for legacy
        // providers whose loadObject coercion fails on Apple's implementation.
        let item = try await itemProvider.loadItem(forTypeIdentifier: typeText.identifier)
        try Task.checkCancellation()
        if let text = item as? NSString { return .text(text as String) }
        guard itemProvider.canLoadObject(ofClass: NSString.self) else {
            throw ShareExtensionError.parseFailure
        }
        let text: String = try await withCheckedThrowingContinuation { continuation in
            _ = itemProvider.loadObject(ofClass: NSString.self) { object, error in
                if let error {
                    continuation.resume(throwing: error)
                } else if let string = object as? NSString {
                    continuation.resume(returning: string as String)
                } else {
                    continuation.resume(throwing: ShareExtensionError.parseFailure)
                }
            }
        }
        try Task.checkCancellation()
        return .text(text)
    }

    private func handleURL(itemProvider: NSItemProvider) async throws -> SharedContentItem {
        let item = try await itemProvider.loadItem(forTypeIdentifier: typeURL.identifier)
        try Task.checkCancellation()
        guard let url = item as? NSURL else { throw ShareExtensionError.parseFailure }
        return .url(url as URL)
    }

    private func handleFileURL(itemProvider: NSItemProvider) async throws -> SharedContentItem {
        let item = try await itemProvider.loadItem(forTypeIdentifier: typeFileUrl.identifier)
        try Task.checkCancellation()
        guard let url = item as? NSURL else { throw ShareExtensionError.copyFailure }
        return .file(try sharedFileStorage.saveFileToGroup(url: url as URL))
    }

    private func handleImage(itemProvider: NSItemProvider, index: Int, importDate: Date) async throws -> SharedContentItem {
        let item = try await itemProvider.loadItem(forTypeIdentifier: typeImage.identifier)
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
        let item = try await itemProvider.loadItem(forTypeIdentifier: typeVisualContent.identifier)
        try Task.checkCancellation()
        guard let url = item as? NSURL else { throw ShareExtensionError.parseFailure }
        return .file(try sharedFileStorage.saveFileToGroup(url: url as URL))
    }
}
