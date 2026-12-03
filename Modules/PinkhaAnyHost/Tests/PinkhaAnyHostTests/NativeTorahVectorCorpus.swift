import Foundation
import PinkhaAnyEngine

/// Test-only custody for the public DTOs exported by the actual native gate.
/// The three package test targets keep this small loader byte-identical because
/// no product or cross-package test-support dependency is added. It parses no
/// anyenc, native envelope, Group, provider locator or Annotation Exchange data.
struct NativeTorahVectorCorpus: Sendable {
    let networkID: String
    let sourceCommit: String
    let gateInputSHA256: String
    private let values: [String: AnyJSON]

    init(environment: [String: String] = ProcessInfo.processInfo.environment) throws {
        let path = try Self.required(environment, "PINKHA_TORAH_NATIVE_VECTORS")
        let expectedManifest = try Self.required(environment, "PINKHA_TORAH_NATIVE_VECTORS_SHA256")
        let expectedSource = try Self.required(environment, "PINKHA_TORAH_NATIVE_SOURCE_COMMIT")
        let expectedInput = try Self.required(environment, "PINKHA_TORAH_NATIVE_GATE_INPUT_SHA256")
        guard path.hasPrefix("/"), Self.hex(expectedManifest, count: 64),
              Self.hex(expectedSource, count: 40), Self.hex(expectedInput, count: 64) else {
            throw NativeTorahVectorFailure.preparation("absolute manifest path and exact native receipt pins are required")
        }
        let url = URL(fileURLWithPath: path)
        guard url.standardizedFileURL.path == path,
              url.resolvingSymlinksInPath().path == path else {
            throw NativeTorahVectorFailure.preparation("manifest path must be canonical and contain no symlink")
        }
        let manifestBytes = try Self.read(url, maximum: 65_536)
        guard AnyContentDigest.sha256(manifestBytes) == expectedManifest else {
            throw NativeTorahVectorFailure.preparation("native vector manifest SHA256 mismatch")
        }
        let manifest = try JSONDecoder().decode(AnyJSON.self, from: manifestBytes)
        guard let fields = manifest.object,
              Set(fields.keys) == Set(["contract", "sourceCommit", "gateInputSHA256", "selection", "networkID", "files"]),
              manifest["contract"]?.string == "pinkha-torah-swift-native-vectors-v1",
              manifest["sourceCommit"]?.string == expectedSource,
              manifest["gateInputSHA256"]?.string == expectedInput,
              manifest["selection"] == .array([.string("TestTorahQuoteNativeSourceReaderDowngradeAndRevocation")]),
              let network = manifest["networkID"]?.string, !network.isEmpty,
              network.utf8.count <= 1024, !network.utf8.contains(0),
              let files = manifest["files"]?.array, files.count == 7 else {
            throw NativeTorahVectorFailure.preparation("manifest schema, native selection or scope mismatch")
        }
        let roles: Set<String> = ["beforeRead", "captureRequest", "capture", "prepared", "stored", "read", "collisionRead"]
        var loaded: [String: AnyJSON] = [:]
        var seenPaths = Set<String>()
        var totalBytes = 0
        for file in files {
            guard let entry = file.object, Set(entry.keys) == Set(["role", "path", "bytes", "sha256"]),
                  let role = file["role"]?.string, roles.contains(role), loaded[role] == nil,
                  let name = file["path"]?.string, name.hasSuffix(".json"), name.utf8.count <= 128,
                  name.utf8.allSatisfy({ (48...57).contains($0) || (65...90).contains($0)
                      || (97...122).contains($0) || [45, 46, 95].contains($0) }),
                  name != ".", name != "..", seenPaths.insert(name).inserted,
                  let length = file["bytes"]?.integer, length > 0, length <= 12 << 20,
                  let digest = file["sha256"]?.string, Self.hex(digest, count: 64) else {
                throw NativeTorahVectorFailure.preparation("invalid or duplicate native vector entry")
            }
            totalBytes += Int(length)
            guard totalBytes <= 64 << 20 else {
                throw NativeTorahVectorFailure.preparation("native vector aggregate exceeds the test custody bound")
            }
            let member = url.deletingLastPathComponent().appendingPathComponent(name)
            let data = try Self.read(member, maximum: Int(length))
            guard data.count == Int(length), AnyContentDigest.sha256(data) == digest else {
                throw NativeTorahVectorFailure.preparation("native vector body or SHA256 mismatch: " + role)
            }
            loaded[role] = try JSONDecoder().decode(AnyJSON.self, from: data)
        }
        guard Set(loaded.keys) == roles else {
            throw NativeTorahVectorFailure.preparation("the genuine seven-role native corpus is incomplete")
        }
        networkID = network; sourceCommit = expectedSource; gateInputSHA256 = expectedInput
        values = loaded
    }

    func value(_ role: String) throws -> AnyJSON {
        guard let value = values[role] else { throw NativeTorahVectorFailure.invalidTestData }
        return value
    }

    /// Mechanical projection used by the ORIGINAL Store after native capture.
    /// It retains those original values; it neither prepares nor signs a Group.
    func retainedInput() throws -> AnyJSON {
        let capture = try value("capture")
        guard let contract = capture["Contract"], let binding = capture["Binding"],
              let compound = capture["Compound"] else { throw NativeTorahVectorFailure.invalidTestData }
        return .object(["Contract": contract, "Binding": binding, "Compound": compound])
    }

    private static func required(_ environment: [String: String], _ key: String) throws -> String {
        guard let value = environment[key], !value.isEmpty else {
            throw NativeTorahVectorFailure.preparation("missing " + key + "; no synthetic native corpus or skip is permitted")
        }
        return value
    }
    private static func hex(_ value: String, count: Int) -> Bool {
        value.utf8.count == count && value.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) }
    }
    private static func read(_ url: URL, maximum: Int) throws -> Data {
        let metadata = try url.resourceValues(forKeys: [.isRegularFileKey, .isSymbolicLinkKey, .fileSizeKey])
        guard metadata.isRegularFile == true, metadata.isSymbolicLink != true,
              let count = metadata.fileSize, count > 0, count <= maximum else {
            throw NativeTorahVectorFailure.preparation("missing, nonregular or oversized native vector file")
        }
        let data = try Data(contentsOf: url)
        guard data.count == count else { throw NativeTorahVectorFailure.preparation("native vector changed during read") }
        return data
    }
}

enum NativeTorahVectorFailure: Error, Sendable {
    case preparation(String)
    case invalidTestData
    case genuineDarwinJournalRequired
}

/// Explicit test DATA edits only. Never use this helper to mint a native proof.
func torahVectorReplacing(_ value: AnyJSON, _ key: String, with replacement: AnyJSON) throws -> AnyJSON {
    guard var fields = value.object else { throw NativeTorahVectorFailure.invalidTestData }
    fields[key] = replacement
    return .object(fields)
}

func torahVectorBytes(_ value: AnyJSON?) throws -> Data {
    guard let encoded = value?.string, let data = Data(base64Encoded: encoded),
          data.base64EncodedString() == encoded else { throw NativeTorahVectorFailure.invalidTestData }
    return data
}

/// A test comparison, never a native source/intent hash or a replacement wire encoder.
func torahVectorJSONBytes(_ value: AnyJSON) throws -> Data {
    let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
    return try encoder.encode(value)
}
