import Foundation
import PinkhaAnyEngine

/// Public native DATA custody only. The admitted controller must independently
/// verify the successful native result and root qualification before supplying
/// these pins. Neither this loader nor a manifest grants native authority.
struct NativeStructuralCompleteVectorCorpus: Sendable {
    struct RootCase: Sendable {
        let rootKind: String
        let binding: AnyJSON
        let epochCID: String
        private let values: [String: AnyJSON]

        init(rootKind: String, binding: AnyJSON, epochCID: String, values: [String: AnyJSON]) {
            self.rootKind = rootKind; self.binding = binding
            self.epochCID = epochCID; self.values = values
        }

        func value(_ role: String) throws -> AnyJSON {
            guard let value = values[role] else { throw NativeStructuralCompleteVectorFailure.invalidData }
            return value
        }
    }

    let sourceCommit: String
    let sourceManifestSHA256: String
    let gateInputSHA256: String
    let nativeResultSHA256: String
    let rootQualificationSHA256: String
    let cases: [RootCase]

    private static let selector = "TestStructuralEditorCompleteActualANYStoreEditingAfterQuote"
    private static let roles: Set<String> = [
        "beforeRead", "request", "proposal", "prepared", "stored", "read",
        "statusAfterReopen", "replayed", "readAfterReopen"
    ]

    init(environment: [String: String] = ProcessInfo.processInfo.environment) throws {
        let path = try Self.required(environment, "PINKHA_STRUCTURAL_COMPLETE_NATIVE_VECTORS")
        let manifestSHA = try Self.required(environment, "PINKHA_STRUCTURAL_COMPLETE_NATIVE_VECTORS_SHA256")
        let source = try Self.required(environment, "PINKHA_STRUCTURAL_COMPLETE_NATIVE_SOURCE_COMMIT")
        let sourceManifest = try Self.required(environment, "PINKHA_STRUCTURAL_COMPLETE_NATIVE_SOURCE_MANIFEST_SHA256")
        let gateInput = try Self.required(environment, "PINKHA_STRUCTURAL_COMPLETE_NATIVE_GATE_INPUT_SHA256")
        let nativeResult = try Self.required(environment, "PINKHA_STRUCTURAL_COMPLETE_NATIVE_RESULT_SHA256")
        let rootQualification = try Self.required(environment, "PINKHA_STRUCTURAL_COMPLETE_ROOT_QUALIFICATION_SHA256")
        guard path.hasPrefix("/"), Self.hex(source, count: 40),
              [manifestSHA, sourceManifest, gateInput, nativeResult, rootQualification]
                .allSatisfy({ Self.hex($0, count: 64) }) else {
            throw NativeStructuralCompleteVectorFailure.preparation("exact admitted native and root-review pins are required")
        }
        let url = URL(fileURLWithPath: path)
        guard url.standardizedFileURL.path == path, url.resolvingSymlinksInPath().path == path else {
            throw NativeStructuralCompleteVectorFailure.preparation("manifest path must be canonical without symlinks")
        }
        let manifestBytes = try Self.read(url, maximum: 65_536)
        guard AnyContentDigest.sha256(manifestBytes) == manifestSHA else {
            throw NativeStructuralCompleteVectorFailure.preparation("complete native manifest SHA256 mismatch")
        }
        let manifest = try JSONDecoder().decode(AnyJSON.self, from: manifestBytes)
        guard let fields = manifest.object,
              Set(fields.keys) == Set(["contract", "sourceCommit", "sourceManifestSHA256", "gateInputSHA256", "selection", "cases"]),
              manifest["contract"]?.string == "pinkha-structural-complete-window-native-vectors-v1",
              manifest["sourceCommit"]?.string == source,
              manifest["sourceManifestSHA256"]?.string == sourceManifest,
              manifest["gateInputSHA256"]?.string == gateInput,
              manifest["selection"] == .array([.string(Self.selector)]),
              let entries = manifest["cases"]?.array, entries.count == 2 else {
            throw NativeStructuralCompleteVectorFailure.preparation("complete native manifest schema or provenance mismatch")
        }
        var loadedCases: [RootCase] = []
        var seenPaths = Set<String>()
        var totalBytes = 0
        for (index, entry) in entries.enumerated() {
            let kind = ["creation-v2", "source-v1"][index]
            guard let caseFields = entry.object,
                  Set(caseFields.keys) == Set(["rootKind", "testName", "binding", "epochCID", "files"]),
                  entry["rootKind"]?.string == kind,
                  entry["testName"]?.string == Self.selector + "/" + kind,
                  let binding = entry["binding"], let bindingFields = binding.object,
                  Set(bindingFields.keys) == Set(["StoreID", "AccountID", "SpaceID", "ObjectID", "OperationID"]),
                  bindingFields.values.allSatisfy({ Self.boundedID($0.string) }),
                  Self.hex(binding["OperationID"]?.string ?? "", count: 64),
                  let epoch = entry["epochCID"]?.string, Self.boundedID(epoch),
                  let files = entry["files"]?.array, files.count == Self.roles.count else {
                throw NativeStructuralCompleteVectorFailure.preparation("complete native root case or binding mismatch")
            }
            var values: [String: AnyJSON] = [:]
            for file in files {
                guard let fileFields = file.object,
                      Set(fileFields.keys) == Set(["role", "path", "bytes", "sha256"]),
                      let role = file["role"]?.string, Self.roles.contains(role), values[role] == nil,
                      let name = file["path"]?.string, name == kind + "-" + role + ".json",
                      seenPaths.insert(name).inserted,
                      let length = file["bytes"]?.integer, length > 0, length <= 12 << 20,
                      let digest = file["sha256"]?.string, Self.hex(digest, count: 64) else {
                    throw NativeStructuralCompleteVectorFailure.preparation("invalid or duplicate complete native vector entry")
                }
                totalBytes += Int(length)
                guard totalBytes <= 64 << 20 else {
                    throw NativeStructuralCompleteVectorFailure.preparation("complete native vector aggregate exceeds custody bound")
                }
                let member = url.deletingLastPathComponent().appendingPathComponent(name)
                let data = try Self.read(member, maximum: Int(length))
                guard data.count == Int(length), AnyContentDigest.sha256(data) == digest else {
                    throw NativeStructuralCompleteVectorFailure.preparation("complete native vector body or SHA256 mismatch")
                }
                values[role] = try JSONDecoder().decode(AnyJSON.self, from: data)
            }
            guard Set(values.keys) == Self.roles else {
                throw NativeStructuralCompleteVectorFailure.preparation("complete native root case is missing an actual role")
            }
            loadedCases.append(.init(rootKind: kind, binding: binding, epochCID: epoch, values: values))
        }
        sourceCommit = source; sourceManifestSHA256 = sourceManifest; gateInputSHA256 = gateInput
        nativeResultSHA256 = nativeResult; rootQualificationSHA256 = rootQualification
        cases = loadedCases
    }

    private static func required(_ environment: [String: String], _ key: String) throws -> String {
        guard let value = environment[key], !value.isEmpty else {
            throw NativeStructuralCompleteVectorFailure.preparation("missing " + key + "; no fallback corpus or skip")
        }
        return value
    }

    private static func boundedID(_ value: String?) -> Bool {
        guard let value else { return false }
        return !value.isEmpty && value.utf8.count <= 1024 && !value.utf8.contains(0)
    }

    private static func hex(_ value: String, count: Int) -> Bool {
        value.utf8.count == count && value.utf8.allSatisfy { (48...57).contains($0) || (97...102).contains($0) }
    }

    private static func read(_ url: URL, maximum: Int) throws -> Data {
        guard url.path.hasPrefix("/"), url.standardizedFileURL.path == url.path,
              url.resolvingSymlinksInPath().path == url.path else {
            throw NativeStructuralCompleteVectorFailure.preparation("native vector path must be canonical without symlinks")
        }
        let metadata = try url.resourceValues(forKeys: [.isRegularFileKey, .isSymbolicLinkKey, .fileSizeKey])
        guard metadata.isRegularFile == true, metadata.isSymbolicLink != true,
              let count = metadata.fileSize, count > 0, count <= maximum else {
            throw NativeStructuralCompleteVectorFailure.preparation("missing, nonregular or oversized complete native vector")
        }
        let data = try Data(contentsOf: url)
        guard data.count == count else {
            throw NativeStructuralCompleteVectorFailure.preparation("complete native vector changed during read")
        }
        return data
    }
}

enum NativeStructuralCompleteVectorFailure: Error, Sendable {
    case preparation(String)
    case invalidData
    case genuineDarwinJournalRequired
}

/// Exact DATA comparison only, never a native fingerprint or wire producer.
func completeVectorJSONBytes(_ value: AnyJSON) throws -> Data {
    let encoder = JSONEncoder(); encoder.outputFormatting = [.sortedKeys]
    return try encoder.encode(value)
}

/// Deliberately invalid DATA copies or comparison-only projections. This helper
/// must never produce a native proposal, HTTP envelope, capability or ACK.
func completeVectorReplacing(_ value: AnyJSON, _ key: String, with replacement: AnyJSON) throws -> AnyJSON {
    guard var fields = value.object else { throw NativeStructuralCompleteVectorFailure.invalidData }
    fields[key] = replacement
    return .object(fields)
}

func completeVectorBytes(_ value: AnyJSON?) throws -> Data {
    guard let encoded = value?.string, let data = Data(base64Encoded: encoded),
          data.base64EncodedString() == encoded else { throw NativeStructuralCompleteVectorFailure.invalidData }
    return data
}
