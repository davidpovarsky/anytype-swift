import Foundation
import UIKit
import AnytypeCore
import Darwin

public protocol SharedFileStorageProtocol: AnyObject, Sendable {
    func clearStorage() throws
    func saveFileToGroup(url: URL) throws -> URL
    func saveImageToGroup(image: UIImage, name: String) throws -> URL
    func removeFiles(at urls: [URL]) throws
}

final class SharedFileStorage: SharedFileStorageProtocol {
    private let groupContainerURL: URL?

    init(groupContainerURL: URL? = nil) {
        self.groupContainerURL = groupContainerURL
    }

    func clearStorage() throws {
        let folder = try containerPath(create: false)
        guard FileManager.default.fileExists(atPath: folder.path) else { return }
        // This directory belongs exclusively to the original share pipeline.
        // Never enumerate or delete the application's other Library/Caches data.
        try FileManager.default.removeItem(at: folder)
    }

    func saveFileToGroup(url: URL) throws -> URL {
        try Task.checkCancellation()
        guard url.isFileURL else { throw ShareExtensionError.copyFailure }
        let name = url.lastPathComponent
        try validateFileName(name)
        let folder = try reserveDirectory()
        do {
            let accessed = url.startAccessingSecurityScopedResource()
            defer { if accessed { url.stopAccessingSecurityScopedResource() } }
            let target = folder.appendingPathComponent(name, isDirectory: false)
            try FileManager.default.copyItem(at: url, to: target)
            try Task.checkCancellation()
            return target
        } catch {
            try? FileManager.default.removeItem(at: folder)
            throw error
        }
    }

    func saveImageToGroup(image: UIImage, name: String) throws -> URL {
        try Task.checkCancellation()
        try validateFileName(name)
        // Retain the existing UIImage encoding policy. File-backed images above
        // are copied as their exact bytes, without passing through this encoder.
        guard let data = image.jpegData(compressionQuality: 0.5) else {
            throw SharedContentManagerError.common
        }
        let folder = try reserveDirectory()
        do {
            let target = folder.appendingPathComponent("\(name).jpg", isDirectory: false)
            try data.write(to: target, options: .atomic)
            try Task.checkCancellation()
            return target
        } catch {
            try? FileManager.default.removeItem(at: folder)
            throw error
        }
    }

    func removeFiles(at urls: [URL]) throws {
        let root = try containerPath(create: false).standardizedFileURL
        for url in urls {
            let folder = url.standardizedFileURL.deletingLastPathComponent()
            // Legacy URLs remain readable in old payloads. Their siblings may
            // belong to another feature, so only our newly allocated directories
            // are eligible for cleanup.
            guard url.isFileURL,
                  folder.deletingLastPathComponent() == root,
                  UUID(uuidString: folder.lastPathComponent) != nil else { continue }
            guard FileManager.default.fileExists(atPath: folder.path) else { continue }
            let values = try folder.resourceValues(forKeys: [.isSymbolicLinkKey, .isDirectoryKey])
            guard values.isSymbolicLink != true, values.isDirectory == true else {
                throw ShareExtensionError.copyFailure
            }
            try FileManager.default.removeItem(at: folder)
        }
    }

    private func containerPath(create: Bool) throws -> URL {
        guard let group = groupContainerURL ?? FileManager.default.containerURL(
            forSecurityApplicationGroupIdentifier: TargetsConstants.appGroup
        ) else { throw SharedContentManagerError.common }
        let folder = group.appendingPathComponent("Library/Caches/SharedContent", isDirectory: true)
        if create {
            try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        }
        if FileManager.default.fileExists(atPath: folder.path) {
            let values = try folder.resourceValues(forKeys: [.isSymbolicLinkKey, .isDirectoryKey])
            guard values.isSymbolicLink != true, values.isDirectory == true else {
                throw ShareExtensionError.copyFailure
            }
        }
        return folder
    }

    private func reserveDirectory() throws -> URL {
        let root = try containerPath(create: true)
        while true {
            try Task.checkCancellation()
            let folder = root.appendingPathComponent(UUID().uuidString, isDirectory: true)
            // mkdir is the cross-thread/process reservation. An existence check
            // followed by copy is insufficient when providers share a filename.
            if mkdir(folder.path, 0o700) == 0 { return folder }
            let code = errno
            if code != EEXIST { throw POSIXError(POSIXErrorCode(rawValue: code) ?? .EIO) }
        }
    }

    private func validateFileName(_ name: String) throws {
        guard !name.isEmpty, name != ".", name != "..", name != "/",
              !name.contains("/"), !name.contains("\0") else {
            throw ShareExtensionError.copyFailure
        }
    }
}
