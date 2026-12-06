import Foundation
import AnytypeCore
import Darwin

// A real-process validation consumer of the complete original dynamic package.
// It uses only unique synthetic keys and never clears a preferences domain.
@main
enum OriginalDefaultsPreservationProbe {
    struct Value: Codable, Equatable, Sendable {
        var number: Double
        var writerPID: Int32
        var marker: String

        static let absent = Self(number: -1, writerPID: -1, marker: "absent")
    }

    struct Record: Codable {
        var key: String
        var writerPID: Int32
        var standard: Value
        var group: Value
        var standardBytes: Data
        var groupBytes: Data
        var groupMirrorBytes: Data
    }

    enum Failure: Error { case arguments, preexistingKey, unavailableGroup, missingBytes, wrongRecord }

    static func main() {
        do { exit(try run()) }
        catch {
            let data = (String(describing: error) + "\n").data(using: .utf8)!
            FileHandle.standardError.write(data)
            exit(2)
        }
    }

    static func run() throws -> Int32 {
        let arguments = CommandLine.arguments
        guard arguments.count == 4, ["write", "read"].contains(arguments[1]),
              arguments[2].hasPrefix("Pinkha.Next.DefaultEncoding.Cold."),
              UUID(uuidString: String(arguments[2].dropFirst("Pinkha.Next.DefaultEncoding.Cold.".count))) != nil else {
            throw Failure.arguments
        }
        let phase = arguments[1]
        let key = arguments[2]
        let recordURL = URL(fileURLWithPath: arguments[3])
        let standardKey = key + ".standard"
        let groupKey = key + ".group"
        let standard = UserDefaults.standard
        guard let group = UserDefaults(suiteName: TargetsConstants.appGroup) else {
            throw Failure.unavailableGroup
        }
        let pid = ProcessInfo.processInfo.processIdentifier
        let cachedStorage = UserDefaultStorage<Value>(key: standardKey, defaultValue: .absent)
        let groupStorage = UserDefaultByAppGroupStorage<Value>(key: groupKey, defaultValue: .absent)
        var checks: [String: Bool] = [:]

        if phase == "write" {
            guard !FileManager.default.fileExists(atPath: recordURL.path),
                  standard.object(forKey: standardKey) == nil,
                  standard.object(forKey: groupKey) == nil,
                  group.object(forKey: groupKey) == nil else { throw Failure.preexistingKey }
            let accepted = Value(number: 42.25, writerPID: pid, marker: key)
            let acceptedGroup = Value(number: 71.5, writerPID: pid, marker: key)
            cachedStorage.value = accepted
            groupStorage.value = acceptedGroup
            guard let bytes = standard.data(forKey: standardKey),
                  let groupBytes = group.data(forKey: groupKey),
                  let mirrorBytes = standard.data(forKey: groupKey) else { throw Failure.missingBytes }
            let record = Record(key: key, writerPID: pid, standard: accepted, group: acceptedGroup,
                                standardBytes: bytes, groupBytes: groupBytes, groupMirrorBytes: mirrorBytes)
            try JSONEncoder().encode(record).write(to: recordURL, options: .atomic)

            var rejected = accepted
            rejected.number = .infinity
            do {
                _ = try JSONEncoder().encode(rejected)
                checks["real_encoder_rejected_nonfinite_value"] = false
            } catch {
                checks["real_encoder_rejected_nonfinite_value"] = true
            }
            cachedStorage.value = rejected
            groupStorage.value = rejected

            checks["original_cache_preserved"] = cachedStorage.value == accepted
            checks["standard_bytes_preserved"] = standard.data(forKey: standardKey) == bytes
            checks["group_bytes_preserved"] = group.data(forKey: groupKey) == groupBytes
            checks["group_mirror_preserved"] = standard.data(forKey: groupKey) == mirrorBytes
            checks["standard_flush"] = standard.synchronize()
            checks["group_flush"] = group.synchronize()
            // The independently launched reader owns cleanup of these exact keys.
        } else {
            let record = try JSONDecoder().decode(Record.self, from: Data(contentsOf: recordURL))
            guard record.key.utf8.elementsEqual(key.utf8),
                  record.standard.marker.utf8.elementsEqual(key.utf8),
                  record.group.marker.utf8.elementsEqual(key.utf8) else { throw Failure.wrongRecord }
            defer {
                standard.removeObject(forKey: standardKey)
                standard.removeObject(forKey: groupKey)
                group.removeObject(forKey: groupKey)
                _ = standard.synchronize()
                _ = group.synchronize()
            }
            checks["different_real_process"] = pid != record.writerPID
            checks["standard_bytes_preserved"] = standard.data(forKey: standardKey) == record.standardBytes
            checks["group_bytes_preserved"] = group.data(forKey: groupKey) == record.groupBytes
            checks["group_mirror_preserved"] = standard.data(forKey: groupKey) == record.groupMirrorBytes
            checks["fresh_original_cache_decodes_original"] = cachedStorage.value == record.standard
            checks["fresh_original_group_decodes_original"] = groupStorage.value == record.group
        }
        let passed = checks.values.allSatisfy { $0 }
        let result: [String: Any] = [
            "phase": phase, "pid": pid, "key": key, "processName": ProcessInfo.processInfo.processName,
            "appGroup": TargetsConstants.appGroup, "checks": checks, "passed": passed,
            "scope": "Genuine dynamic AnytypeCore; synthetic defaults only; no App, SDK or power-loss durability claim."
        ]
        let data = try JSONSerialization.data(withJSONObject: result, options: [.sortedKeys])
        FileHandle.standardOutput.write(data + Data([10]))
        return passed ? 0 : 1
    }
}
