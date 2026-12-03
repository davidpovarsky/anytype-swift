import Foundation
import Crypto
import PinkhaAnyEngine
import PinkhaAnyIntegration
#if canImport(Darwin)
import Darwin
#endif

private enum AnyStructuralJournalStorageError: Error {
    case journalUnavailable, corruptJournal, journalFull
}
private struct AnyStructuralJournalScope: Codable {
    let workspace: AnyTorahWorkspace
    let networkID: String
}
struct AnyStructuralJournalEntry: Codable, Sendable {
    let objectID: String
    let operationID: String
    let kind: String
    let request: AnyJSON
    var inputs: [String: AnyJSON] = [:]
    var observations: [Observation] = []
    var state = "captured"
    struct Observation: Codable, Sendable {
        let role: String
        let body: AnyJSON
    }
}

/// Private, protected caller intentions. The native Store remains authoritative.
/// Every complete original input is durable before prepare/commit; unknown
/// replies retain the same operation for status, including after process death.
/// Run tokens and managed authorization are deliberately never serialized.
///
/// Safety: the lock covers every mutable field and every descriptor operation;
/// synchronous ACK retention can run before AnyApplicationSession's next await.
public final class AnyStructuralIntentJournal: @unchecked Sendable {
    public let workspace: AnyTorahWorkspace
    public let networkID: String
    private let lock = NSLock()
    private let files: AnyStructuralMetadataFiles
    private var entries: [String: AnyStructuralJournalEntry] = [:]
    private var sequence = 0
    private var chain = ""
    private var allocated = 0
    private var poisoned = false
    private static let maximumBytes = 32 << 20
    private struct Record: Codable {
        let version: Int
        let sequence: Int
        let previousSHA256: String
        let entry: AnyStructuralJournalEntry
    }

    private init(workspace: AnyTorahWorkspace, networkID: String, files: AnyStructuralMetadataFiles) {
        self.workspace = workspace; self.networkID = networkID; self.files = files
    }

    public static func open(workspace: AnyTorahWorkspace, networkID: String) async throws -> AnyStructuralIntentJournal {
        #if canImport(Darwin)
        return try await Task.detached {
            let support = try FileManager.default.url(for: .applicationSupportDirectory,
                in: .userDomainMask, appropriateFor: nil, create: true)
            let host = support.appendingPathComponent("Anytype", isDirectory: true)
            try FileManager.default.createDirectory(at: host, withIntermediateDirectories: true)
            return try load(workspace: workspace, networkID: networkID, parent: host)
        }.value
        #else
        throw AnyStructuralEditorError.journalUnavailable
        #endif
    }

    #if DEBUG
    static func openForTesting(workspace: AnyTorahWorkspace, networkID: String, parent: URL) throws -> AnyStructuralIntentJournal {
        try load(workspace: workspace, networkID: networkID, parent: parent)
    }
    #endif

    private static func load(workspace: AnyTorahWorkspace, networkID: String, parent: URL) throws -> AnyStructuralIntentJournal {
        _ = try AnyStructuralContract.id(networkID)
        let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
        let scopeBytes = try encoder.encode(AnyStructuralJournalScope(workspace: workspace, networkID: networkID))
        let files = try AnyStructuralMetadataFiles(parent: parent, scope: AnyContentDigest.sha256(scopeBytes))
        let stored = try files.readAll(maximumFiles: 4097)
        let result = AnyStructuralIntentJournal(workspace: workspace, networkID: networkID, files: files)
        result.allocated = scopeBytes.count
        var hasScope = false
        for (name, data) in stored.sorted(by: { $0.0 < $1.0 }) {
            if name == "workspace.json" {
                guard data == scopeBytes else { throw AnyStructuralEditorError.wrongScope }
                hasScope = true; continue
            }
            let record = try JSONDecoder().decode(Record.self, from: data)
            guard record.version == 1, record.sequence == result.sequence + 1,
                  record.previousSHA256 == result.chain,
                  name == String(format: "%06d.json", record.sequence),
                  try encoder.encode(record) == data else {
                throw AnyStructuralEditorError.journalUnavailable
            }
            try result.validate(record.entry, previous: result.entries[record.entry.operationID])
            result.entries[record.entry.operationID] = record.entry
            result.sequence = record.sequence; result.chain = AnyContentDigest.sha256(data)
            result.allocated += data.count
        }
        guard hasScope || stored.isEmpty, result.allocated <= maximumBytes else {
            throw AnyStructuralEditorError.journalUnavailable
        }
        if !hasScope { try files.append(name: "workspace.json", bytes: scopeBytes) }
        return result
    }

    func unresolved(objectID: String) throws -> AnyStructuralJournalEntry? {
        lock.lock(); defer { lock.unlock() }
        try requireAvailable()
        let active = entries.values.filter {
            AnyStructuralContract.exact($0.objectID, objectID) &&
            !["verified-provisional","conflict","refused-before-prepare"].contains($0.state)
        }
        guard active.count <= 1 else { throw AnyStructuralEditorError.journalUnavailable }
        return active.first
    }

    func entry(_ operationID: String) throws -> AnyStructuralJournalEntry {
        lock.lock(); defer { lock.unlock() }
        try requireAvailable()
        guard let value = entries[operationID] else { throw AnyStructuralEditorError.journalUnavailable }
        return value
    }

    func reserve(objectID: String, operationID: String, kind: String, request: AnyJSON) throws {
        lock.lock(); defer { lock.unlock() }
        try requireAvailable()
        if let old = entries[operationID] {
            guard AnyStructuralContract.exact(old.objectID, objectID), old.kind == kind,
                  try AnyStructuralContract.same(old.request, request) else {
                throw AnyStructuralEditorError.staleInput
            }
            return
        }
        guard !entries.values.contains(where: {
            AnyStructuralContract.exact($0.objectID, objectID) &&
            !["verified-provisional","conflict","refused-before-prepare"].contains($0.state)
        }) else { throw AnyStructuralEditorError.unresolvedOperation }
        try append(.init(objectID: objectID, operationID: operationID, kind: kind, request: request))
    }

    func bindInput(_ input: AnyJSON, role: String, operationID: String) throws {
        lock.lock(); defer { lock.unlock() }
        try requireAvailable()
        guard var value = entries[operationID] else { throw AnyStructuralEditorError.journalUnavailable }
        if let old = value.inputs[role] {
            guard try AnyStructuralContract.same(old, input) else { throw AnyStructuralEditorError.staleInput }
            return
        }
        value.inputs[role] = input; try append(value)
    }

    /// Called synchronously immediately after the bound HTTP response, before
    /// a lease/cancellation await can prevent delivery to the old mounted UI.
    func observe(_ body: AnyJSON, role: String, operationID: String) throws {
        lock.lock(); defer { lock.unlock() }
        try requireAvailable()
        guard var value = entries[operationID], value.observations.count < 64 else {
            throw AnyStructuralEditorError.journalUnavailable
        }
        value.observations.append(.init(role: role, body: body)); try append(value)
    }

    func mark(_ state: String, operationID: String) throws {
        lock.lock(); defer { lock.unlock() }
        try requireAvailable()
        guard var value = entries[operationID] else { throw AnyStructuralEditorError.journalUnavailable }
        value.state = state; try append(value)
    }

    /// Called while `lock` is held, including paths that only read cached data.
    private func requireAvailable() throws {
        guard !poisoned else { throw AnyStructuralEditorError.journalUnavailable }
        do { try files.requireOwnership() }
        catch {
            poisoned = true
            throw AnyStructuralEditorError.journalUnavailable
        }
    }

    private func validate(_ value: AnyStructuralJournalEntry, previous: AnyStructuralJournalEntry?) throws {
        _ = try AnyStructuralContract.id(value.objectID); _ = try AnyStructuralContract.digest(value.operationID)
        guard ["activation","keyboard","inverse"].contains(value.kind),
              value.inputs.count <= 4, value.observations.count <= 64,
              ["captured","pending","verified-provisional","conflict","refused-before-prepare"].contains(value.state) else {
            throw AnyStructuralEditorError.journalUnavailable
        }
        if let old = previous {
            if ["verified-provisional","conflict","refused-before-prepare"].contains(old.state) {
                guard value.state == old.state, value.inputs.count == old.inputs.count,
                      value.observations.count == old.observations.count else {
                    throw AnyStructuralEditorError.staleInput
                }
            }
            guard AnyStructuralContract.exact(old.objectID, value.objectID), old.kind == value.kind,
                  try AnyStructuralContract.same(old.request, value.request),
                  value.observations.count >= old.observations.count else {
                throw AnyStructuralEditorError.staleInput
            }
            for (role, input) in old.inputs {
                guard let current = value.inputs[role], try AnyStructuralContract.same(input, current) else {
                    throw AnyStructuralEditorError.staleInput
                }
            }
            for (before, after) in zip(old.observations, value.observations) {
                guard before.role == after.role, try AnyStructuralContract.same(before.body, after.body) else {
                    throw AnyStructuralEditorError.staleInput
                }
            }
        }
    }

    private func append(_ entry: AnyStructuralJournalEntry) throws {
        do {
            try validate(entry, previous: entries[entry.operationID])
            guard sequence < 4096 else { throw AnyStructuralEditorError.journalFull }
            let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
            let bytes = try encoder.encode(Record(version: 1, sequence: sequence+1, previousSHA256: chain, entry: entry))
            guard bytes.count <= 1 << 20, bytes.count <= Self.maximumBytes-allocated else {
                throw AnyStructuralEditorError.journalFull
            }
            try files.append(name: String(format: "%06d.json", sequence+1), bytes: bytes)
            sequence += 1; chain = AnyContentDigest.sha256(bytes); allocated += bytes.count
            entries[entry.operationID] = entry
        } catch {
            poisoned = true
            throw error
        }
    }

    /// Logout/restart retains unresolved intentions. Account removal is an
    /// explicit owner operation and uses the same private-file custody policy.
    public static func removeAccountData(accountID: String) async throws {
        #if canImport(Darwin)
        try await Task.detached {
            let support = try FileManager.default.url(for: .applicationSupportDirectory,
                in: .userDomainMask, appropriateFor: nil, create: false)
            try AnyStructuralMetadataFiles.removeAccountData(accountID,
                parent: support.appendingPathComponent("Anytype", isDirectory: true))
        }.value
        #else
        throw AnyStructuralEditorError.journalUnavailable
        #endif
    }
}

private final class AnyStructuralMetadataFiles: Sendable {
    private let directory: URL
    private let directoryFD: Int32
    private let lockFD: Int32

    init(parent: URL, scope: String) throws {
        #if canImport(Darwin)
        try Self.requireDirectory(parent, checkMode: false)
        let root = parent.appendingPathComponent("AnyStructuralEditingV1", isDirectory: true)
        let directory = root.appendingPathComponent(scope, isDirectory: true)
        for url in [root, directory] {
            var attributes: [FileAttributeKey: Any] = [.posixPermissions: 0o700]
            #if os(iOS)
            attributes[.protectionKey] = FileProtectionType.completeUntilFirstUserAuthentication
            #endif
            do {
                try FileManager.default.createDirectory(at: url, withIntermediateDirectories: false,
                                                         attributes: attributes)
            } catch let error as NSError {
                // Reopening a receipt scope is expected. Only an existing path
                // is admitted here; the checks below still reject symlinks,
                // ordinary files, wrong ownership or permissive directories.
                guard error.domain == NSCocoaErrorDomain,
                      error.code == NSFileWriteFileExistsError else { throw error }
            }
            try Self.requireDirectory(url, checkMode: true)
            var mutable = url; var values = URLResourceValues(); values.isExcludedFromBackup = true
            try mutable.setResourceValues(values)
            try Self.requireProtection(url)
        }
        let dir = Darwin.open(directory.path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        guard dir >= 0 else { throw AnyStructuralJournalStorageError.journalUnavailable }
        let lock = Darwin.openat(dir, "owner.lock", O_RDWR | O_CREAT | O_NOFOLLOW | O_CLOEXEC, mode_t(0o600))
        guard lock >= 0 else { Darwin.close(dir); throw AnyStructuralJournalStorageError.journalUnavailable }
        do {
            try Self.requireFile(lock, maximumBytes: 1_048_576, allowEmpty: true)
            guard flock(lock, LOCK_EX | LOCK_NB) == 0 else { throw AnyStructuralJournalStorageError.journalUnavailable }
            try Self.protect(directory.appendingPathComponent("owner.lock"))
            for url in [directory, root, parent] {
                let fd = Darwin.open(url.path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
                guard fd >= 0 else { throw AnyStructuralJournalStorageError.journalUnavailable }
                let ok = fsync(fd) == 0; Darwin.close(fd)
                guard ok else { throw AnyStructuralJournalStorageError.journalUnavailable }
            }
            try Self.requireOwnership(directory: directory, directoryFD: dir, lockFD: lock)
        } catch { Darwin.close(lock); Darwin.close(dir); throw error }
        self.directory = directory; self.directoryFD = dir; self.lockFD = lock
        #else
        throw AnyStructuralJournalStorageError.journalUnavailable
        #endif
    }
    deinit {
        #if canImport(Darwin)
        Darwin.close(lockFD); Darwin.close(directoryFD)
        #endif
    }
    func releaseOwnership() {
        #if canImport(Darwin)
        _ = flock(lockFD, LOCK_UN)
        #endif
    }
    func requireOwnership() throws {
        #if canImport(Darwin)
        try Self.requireOwnership(directory: directory, directoryFD: directoryFD, lockFD: lockFD)
        #else
        throw AnyStructuralJournalStorageError.journalUnavailable
        #endif
    }
    func readAll(maximumFiles: Int) throws -> [(String, Data)] {
        #if canImport(Darwin)
        try requireOwnership()
        let urls = try FileManager.default.contentsOfDirectory(at: directory, includingPropertiesForKeys: nil)
        guard urls.count <= maximumFiles + 1 else { throw AnyStructuralJournalStorageError.journalFull }
        var total = 0
        let result = try urls.filter { $0.lastPathComponent != "owner.lock" }.map { url in
            let name = url.lastPathComponent
            guard !name.contains("/"), !name.contains("\\") else { throw AnyStructuralJournalStorageError.corruptJournal }
            let fd = Darwin.openat(directoryFD, name, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)
            guard fd >= 0 else { throw AnyStructuralJournalStorageError.corruptJournal }
            let handle = FileHandle(fileDescriptor: fd, closeOnDealloc: true)
            defer { try? handle.close() }
            try Self.requireFile(fd, maximumBytes: 1_048_576)
            try Self.requireProtection(url)
            guard let bytes = try handle.read(upToCount: 1_048_577), bytes.count <= 1_048_576, !bytes.isEmpty else {
                throw AnyStructuralJournalStorageError.corruptJournal
            }
            total += bytes.count
            guard total <= 32 << 20 else { throw AnyStructuralJournalStorageError.journalFull }
            return (name, bytes)
        }
        try requireOwnership()
        return result
        #else
        throw AnyStructuralJournalStorageError.journalUnavailable
        #endif
    }
    func append(name: String, bytes: Data) throws {
        #if canImport(Darwin)
        try requireOwnership()
        guard !name.isEmpty, !name.contains("/"), !name.contains("\\"), !bytes.isEmpty, bytes.count <= 1_048_576 else {
            throw AnyStructuralJournalStorageError.journalUnavailable
        }
        let fd = Darwin.openat(directoryFD, name,
            O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, mode_t(0o600))
        guard fd >= 0 else { throw AnyStructuralJournalStorageError.journalUnavailable }
        let handle = FileHandle(fileDescriptor: fd, closeOnDealloc: true)
        defer { try? handle.close() }
        try Self.requireFile(fd, maximumBytes: 1_048_576, allowEmpty: true)
        try Self.protect(directory.appendingPathComponent(name))
        try handle.write(contentsOf: bytes)
        try handle.synchronize()
        guard Darwin.fcntl(fd, F_FULLFSYNC) == 0, fsync(directoryFD) == 0,
              Darwin.fcntl(fd, F_FULLFSYNC) == 0 else { throw AnyStructuralJournalStorageError.journalUnavailable }
        try requireOwnership()
        #else
        throw AnyStructuralJournalStorageError.journalUnavailable
        #endif
    }

    #if canImport(Darwin)
    /// flock belongs to an inode, not its pathname. A moved directory or a
    /// replaced lock must invalidate even cached/idempotent acknowledgements.
    private static func requireOwnership(directory: URL, directoryFD: Int32, lockFD: Int32) throws {
        let root = directory.deletingLastPathComponent()
        try requireDirectory(root.deletingLastPathComponent(), checkMode: false)
        try requireDirectory(root, checkMode: true)
        try requireDirectory(directory, checkMode: true)
        var openedDirectory = stat(), namedDirectory = stat()
        guard fstat(directoryFD, &openedDirectory) == 0,
              lstat(directory.path, &namedDirectory) == 0,
              openedDirectory.st_dev == namedDirectory.st_dev,
              openedDirectory.st_ino == namedDirectory.st_ino else {
            throw AnyStructuralJournalStorageError.journalUnavailable
        }
        try requireFile(lockFD, maximumBytes: 1_048_576, allowEmpty: true)
        var openedLock = stat(), namedLock = stat()
        guard fstat(lockFD, &openedLock) == 0,
              fstatat(directoryFD, "owner.lock", &namedLock, AT_SYMLINK_NOFOLLOW) == 0,
              (namedLock.st_mode & S_IFMT) == S_IFREG,
              openedLock.st_dev == namedLock.st_dev,
              openedLock.st_ino == namedLock.st_ino else {
            throw AnyStructuralJournalStorageError.journalUnavailable
        }
        try requireProtection(directory)
        try requireProtection(directory.appendingPathComponent("owner.lock"))
    }

    static func removeAccountData(_ accountID: String, parent: URL) throws {
        let root = parent.appendingPathComponent("AnyStructuralEditingV1", isDirectory: true)
        guard FileManager.default.fileExists(atPath: root.path) else { return }
        try requireDirectory(parent, checkMode: false); try requireDirectory(root, checkMode: true)
        for directory in try FileManager.default.contentsOfDirectory(at: root, includingPropertiesForKeys: nil) {
            try requireDirectory(directory, checkMode: true)
            let scope = directory.lastPathComponent
            guard scope.utf8.count == 64 && scope.utf8.allSatisfy({ (48...57).contains($0) || (97...102).contains($0) }) else { throw AnyStructuralJournalStorageError.corruptJournal }
            let owner = try AnyStructuralMetadataFiles(parent: parent, scope: scope)
            let files = try owner.readAll(maximumFiles: 4097)
            guard let data = files.first(where: { $0.0 == "workspace.json" })?.1 else {
                throw AnyStructuralJournalStorageError.corruptJournal
            }
            let scopeValue = try JSONDecoder().decode(AnyStructuralJournalScope.self, from: data)
            let workspace = scopeValue.workspace
            let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
            guard try encoder.encode(scopeValue) == data, AnyContentDigest.sha256(data) == scope else {
                throw AnyStructuralJournalStorageError.corruptJournal
            }
            guard workspace.accountID.utf8.elementsEqual(accountID.utf8) else { continue }
            try FileManager.default.removeItem(at: directory)
        }
    }
    private static func requireDirectory(_ url: URL, checkMode: Bool) throws {
        let values = try url.resourceValues(forKeys: [.isSymbolicLinkKey, .isDirectoryKey])
        guard values.isSymbolicLink != true, values.isDirectory == true else {
            throw AnyStructuralJournalStorageError.journalUnavailable
        }
        var info = stat()
        guard lstat(url.path, &info) == 0, info.st_uid == geteuid(),
              (info.st_mode & S_IFMT) == S_IFDIR,
              !checkMode || info.st_mode & 0o777 == 0o700 else {
            throw AnyStructuralJournalStorageError.journalUnavailable
        }
    }
    private static func requireFile(_ fd: Int32, maximumBytes: Int, allowEmpty: Bool = false) throws {
        var info = stat()
        guard fstat(fd, &info) == 0, info.st_uid == geteuid(), info.st_nlink == 1,
              (info.st_mode & S_IFMT) == S_IFREG, info.st_mode & 0o777 == 0o600,
              (allowEmpty || info.st_size > 0), info.st_size <= maximumBytes else {
            throw AnyStructuralJournalStorageError.corruptJournal
        }
    }
    private static func protect(_ url: URL) throws {
        #if os(iOS)
        try FileManager.default.setAttributes(
            [.protectionKey: FileProtectionType.completeUntilFirstUserAuthentication], ofItemAtPath: url.path)
        #endif
        try requireProtection(url)
    }
    private static func requireProtection(_ url: URL) throws {
        #if os(iOS)
        let attributes = try FileManager.default.attributesOfItem(atPath: url.path)
        #if targetEnvironment(simulator)
        // Same established Simulator exception as the old host. This does not
        // assert physical-device data protection; that gate remains separate.
        if attributes[.protectionKey] == nil { return }
        #endif
        let raw = (attributes[.protectionKey] as? FileProtectionType)?.rawValue
            ?? attributes[.protectionKey] as? String
        guard raw == FileProtectionType.completeUntilFirstUserAuthentication.rawValue else {
            throw AnyStructuralJournalStorageError.journalUnavailable
        }
        #endif
    }
    #endif
}
