import Foundation
import UIKit
import AnytypeCore
import Darwin

public protocol SharedFileStorageProtocol: AnyObject, Sendable {
    func withHandoffLock<Value>(_ body: () throws -> Value) throws -> Value
    func saveFileToGroup(url: URL) throws -> URL
    func saveImageToGroup(image: UIImage, name: String) throws -> URL
    func removeFiles(at urls: [URL]) throws
}

final class SharedFileStorage: SharedFileStorageProtocol {
    private let groupContainerURL: URL?

    init(groupContainerURL: URL? = nil) {
        self.groupContainerURL = groupContainerURL
    }

    func withHandoffLock<Value>(_ body: () throws -> Value) throws -> Value {
        guard let group = groupContainerURL ?? FileManager.default.containerURL(
            forSecurityApplicationGroupIdentifier: TargetsConstants.appGroup
        ) else { throw SharedContentManagerError.common }
        // Keep the permanent lock inode outside the disposable attachment cache.
        // Replacing or unlinking a lock file would split competing processes.
        let folder = group.appendingPathComponent("Library/Application Support/SharedContent", isDirectory: true)
        try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
        let values = try folder.resourceValues(forKeys: [.isSymbolicLinkKey, .isDirectoryKey])
        guard values.isSymbolicLink != true, values.isDirectory == true else {
            throw ShareExtensionError.copyFailure
        }
        let lockURL = folder.appendingPathComponent("handoff.lock", isDirectory: false)
        let descriptor = open(lockURL.path, O_CREAT | O_RDWR | O_CLOEXEC | O_NOFOLLOW, mode_t(0o600))
        guard descriptor >= 0 else { throw currentPOSIXError() }
        defer { close(descriptor) }
        var info = stat()
        guard fstat(descriptor, &info) == 0 else { throw currentPOSIXError() }
        guard info.st_mode & mode_t(S_IFMT) == mode_t(S_IFREG) else {
            throw ShareExtensionError.copyFailure
        }
        while flock(descriptor, LOCK_EX) != 0 {
            if errno != EINTR { throw currentPOSIXError() }
            try Task.checkCancellation()
        }
        defer { _ = flock(descriptor, LOCK_UN) }
        return try body()
    }

    private func currentPOSIXError() -> POSIXError {
        POSIXError(POSIXErrorCode(rawValue: errno) ?? .EIO)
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
        // UIImage has no original encoded byte stream to copy. PNG preserves
        // alpha without introducing JPEG compression. File-backed images above
        // continue through the separate exact-byte copy path.
        guard let data = image.pngData() else {
            throw SharedContentManagerError.common
        }
        let folder = try reserveDirectory()
        do {
            let target = folder.appendingPathComponent("\(name).png", isDirectory: false)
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
