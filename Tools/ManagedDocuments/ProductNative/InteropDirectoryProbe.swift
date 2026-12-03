import Foundation
import Darwin

@main
struct InteropDirectoryProbe {
    struct Failure: Error { let reason: String }
    static func expect(_ value: Bool, _ reason: String) throws {
        guard value else { throw Failure(reason: reason) }
    }

    static func refused(_ action: () throws -> Void, _ expected: AnyEmbeddedRuntimeError) throws {
        do { try action() }
        catch let actual as AnyEmbeddedRuntimeError {
            try expect(actual == expected, "wrong refusal")
            return
        }
        throw Failure(reason: "unexpected admission")
    }

    static func main() throws {
        if CommandLine.arguments.count == 3, CommandLine.arguments[1] == "--hold" {
            let lease = try AnyManagedInteropLease(directory: URL(fileURLWithPath: CommandLine.arguments[2]))
            withExtendedLifetime(lease) {
                FileHandle.standardOutput.write(Data([1]))
                _ = pause()
            }
            return
        }
        let fm = FileManager.default
        let root = fm.temporaryDirectory.appendingPathComponent("managed-interop-probe-" + UUID().uuidString)
        try fm.createDirectory(at: root, withIntermediateDirectories: false, attributes: [.posixPermissions: 0o700])
        defer { try? fm.removeItem(at: root) }
        let uuid = UUID(), prefix = AnyManagedInteropDirectory.credentialPrefix
        try expect(try AnyManagedInteropDirectory.scopeID(for: prefix + uuid.uuidString.lowercased()) == uuid, "scope")
        try expect(try AnyManagedInteropDirectory.scopeID(for: "ordinary.v1") == nil, "private service")
        try refused({ _ = try AnyManagedInteropDirectory.scopeID(for: prefix + "invalid") }, .invalidConfiguration)
        let folder = try AnyManagedInteropDirectory.prepare(uuid, inGroup: root)
        let other = try AnyManagedInteropDirectory.prepare(UUID(), inGroup: root)
        let repeated = try AnyManagedInteropDirectory.prepare(uuid, inGroup: root)
        try expect(folder != other && folder == repeated, "run separation")

        let child = Process(), pipe = Pipe()
        child.executableURL = URL(fileURLWithPath: CommandLine.arguments[0])
        child.arguments = ["--hold", folder.path]
        child.standardOutput = pipe
        try child.run()
        defer { if child.isRunning { child.terminate(); child.waitUntilExit() } }
        try expect(try pipe.fileHandleForReading.read(upToCount: 1) == Data([1]), "child lock")
        try refused({ _ = try AnyManagedInteropLease(directory: folder) }, .alreadyRunning)
        _ = try AnyManagedInteropLease(directory: other)
        child.terminate(); child.waitUntilExit()
        _ = try AnyManagedInteropLease(directory: folder)
        let badUUID = UUID()
        let bad = folder.deletingLastPathComponent().appendingPathComponent(badUUID.uuidString.lowercased())
        try fm.createSymbolicLink(at: bad, withDestinationURL: other)
        try refused({ _ = try AnyManagedInteropDirectory.prepare(badUUID, inGroup: root) }, .invalidConfiguration)
        let lock = other.appendingPathComponent("engine.lock")
        try fm.removeItem(at: lock)
        try fm.createSymbolicLink(at: lock, withDestinationURL: folder.appendingPathComponent("engine.lock"))
        try refused({ _ = try AnyManagedInteropLease(directory: other) }, .invalidConfiguration)
        print("PASS shared scope, private service, invalid service, separate roots, second process wins exclusively, unrelated root stays available, process death releases lease, directory and lock symlinks rejected")
    }
}
