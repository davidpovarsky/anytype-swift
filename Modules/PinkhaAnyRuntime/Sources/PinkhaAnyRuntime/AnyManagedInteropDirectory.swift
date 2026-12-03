import Foundation
import Darwin

/// The operating system grants both signed experiment apps access to this group.
/// Each explicitly selected QA run has one database and at most one live engine.
public enum AnyManagedInteropDirectory {
    public static let groupID = "group.io.pinkha.notebook.managed-experiment"
    public static let credentialPrefix = "io.pinkha.managed.interop."
    private static let scopes = "ManagedInteropScopes"

    public static func scopeID(for service: String) throws -> UUID? {
        guard service.hasPrefix(credentialPrefix) else { return nil }
        let id = String(service.dropFirst(credentialPrefix.count))
        guard let scope = UUID(uuidString: id), id == scope.uuidString.lowercased() else {
            throw AnyEmbeddedRuntimeError.invalidConfiguration
        }
        return scope
    }

    public static func directory(for scope: UUID) throws -> URL {
        guard let group = FileManager.default.containerURL(forSecurityApplicationGroupIdentifier: groupID) else {
            throw AnyEmbeddedRuntimeError.invalidConfiguration
        }
        return try prepare(scope, inGroup: group)
    }

    static func prepare(_ scope: UUID, inGroup group: URL) throws -> URL {
        let group = group.resolvingSymlinksInPath().standardizedFileURL
        let root = open(group.path, O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW)
        guard root >= 0 else { throw AnyEmbeddedRuntimeError.invalidConfiguration }
        defer { close(root) }
        let scopesFD = try privateDirectory(scopes, parent: root)
        defer { close(scopesFD) }
        let name = scope.uuidString.lowercased()
        let fd = try privateDirectory(name, parent: scopesFD)
        defer { close(fd) }
        return group.appendingPathComponent(scopes, isDirectory: true)
            .appendingPathComponent(name, isDirectory: true)
    }

    private static func privateDirectory(_ name: String, parent: Int32) throws -> Int32 {
        guard mkdirat(parent, name, 0o700) == 0 || errno == EEXIST else {
            throw AnyEmbeddedRuntimeError.invalidConfiguration
        }
        let fd = openat(parent, name, O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW)
        guard fd >= 0 else { throw AnyEmbeddedRuntimeError.invalidConfiguration }
        var info = stat()
        guard fstat(fd, &info) == 0, info.st_uid == geteuid(), info.st_mode & 0o077 == 0 else {
            close(fd)
            throw AnyEmbeddedRuntimeError.invalidConfiguration
        }
        return fd
    }

    static func leaseIfShared(_ url: URL) throws -> AnyManagedInteropLease? {
        guard url.deletingLastPathComponent().lastPathComponent == scopes else { return nil }
        let name = url.lastPathComponent
        guard let scope = UUID(uuidString: name), name == scope.uuidString.lowercased(),
              try directory(for: scope).path == url.resolvingSymlinksInPath().standardizedFileURL.path else {
            throw AnyEmbeddedRuntimeError.invalidConfiguration
        }
        return try AnyManagedInteropLease(directory: url)
    }
}

/// The kernel releases this descriptor on process death. Never unlink the lock:
/// two different inodes must never become writers for the same database.
final class AnyManagedInteropLease {
    private let descriptor: Int32

    init(directory: URL) throws {
        let folder = open(directory.path, O_RDONLY | O_DIRECTORY | O_CLOEXEC | O_NOFOLLOW)
        guard folder >= 0 else { throw AnyEmbeddedRuntimeError.invalidConfiguration }
        defer { close(folder) }
        let fd = openat(folder, "engine.lock", O_RDWR | O_CREAT | O_CLOEXEC | O_NOFOLLOW | O_NONBLOCK, 0o600)
        guard fd >= 0 else { throw AnyEmbeddedRuntimeError.invalidConfiguration }
        var status = stat()
        guard fstat(fd, &status) == 0, status.st_mode & S_IFMT == S_IFREG,
              status.st_uid == geteuid(), status.st_nlink == 1, status.st_mode & 0o077 == 0 else {
            close(fd)
            throw AnyEmbeddedRuntimeError.invalidConfiguration
        }
        guard flock(fd, LOCK_EX | LOCK_NB) == 0 else {
            let reason = errno
            close(fd)
            if reason == EWOULDBLOCK { throw AnyEmbeddedRuntimeError.alreadyRunning }
            throw AnyEmbeddedRuntimeError.invalidConfiguration
        }
        var named = stat()
        guard fstatat(folder, "engine.lock", &named, AT_SYMLINK_NOFOLLOW) == 0,
              named.st_ino == status.st_ino, named.st_dev == status.st_dev else {
            close(fd)
            throw AnyEmbeddedRuntimeError.invalidConfiguration
        }
        descriptor = fd
    }

    deinit { close(descriptor) }
}
