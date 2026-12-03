// PINKHA-FINAL-01: exact current generated-message compatibility controls.
// No replacement message model, generated-code edit, store migration or producer.
import Foundation
import Darwin
import ProtobufMessages
import SwiftProtobuf

private struct Check: Codable {
    let name: String
    let category: String
    let passed: Bool
}
private struct MessageReport: Codable {
    let message: String
    let futureFieldNumber: Int
    let fixtureHex: String
    let reencodedHex: String
    let unknownFieldHex: String
    let jsonProjection: String
    let strictJSONError: String
    let checks: [Check]
}
private struct Report: Codable {
    let status: String
    let generatedSourceCommit: String
    let upstreamFutureFieldCommit: String
    let binaryControls: Int
    let jsonBoundaryControls: Int
    let failed: Int
    let scope: String
    let jsonLimitation: String
    let messages: [MessageReport]
}
private func varint(_ value: UInt64) -> Data {
    var rest = value
    var bytes = Data()
    repeat {
        let next = UInt8(rest & 0x7f)
        rest >>= 7
        bytes.append(next | (rest == 0 ? 0 : 0x80))
    } while rest != 0
    return bytes
}
private func stringField(_ number: Int, _ value: String) -> Data {
    let payload = Data(value.utf8)
    return varint(UInt64(number << 3 | 2)) + varint(UInt64(payload.count)) + payload
}
private func hex(_ bytes: Data) -> String {
    bytes.map { String(format: "%02x", $0) }.joined()
}
private func exercise<M: SwiftProtobuf.Message>(
    _ type: M.Type,
    name: String,
    id: WritableKeyPath<M, String>,
    futureField: Int
) throws -> MessageReport {
    let originalID = "fixture:מקור"
    let changedID = "fixture:שינוי"
    let futureValue = "אוצריא / integration ✅"
    let futureBytes = stringField(futureField, futureValue)
    let fixture = stringField(1, originalID) + futureBytes
    let original = try M(serializedBytes: fixture)
    let reencoded = try original.serializedData()
    var checks = [Check]()
    func check(_ name: String, _ condition: Bool, category: String = "binary-retention") {
        checks.append(Check(name: name, category: category, passed: condition))
    }
    check("UnknownStorageRetainsExactFutureField",
          original.unknownFields.data == futureBytes)
    check("BinaryDecodeReencodePreservesExactBytesAndKnownIdentity",
          original[keyPath: id] == originalID && reencoded == fixture)

    var changed = original
    changed[keyPath: id] = changedID
    let changedBytes = try changed.serializedData()
    let originalAfterMutationBytes = try original.serializedData()
    check("KnownFieldMutationPreservesFutureFieldAndOriginalValue",
          changedBytes == stringField(1, changedID) + futureBytes
          && original[keyPath: id] == originalID
          && originalAfterMutationBytes == fixture)
    let reopened = try M(serializedBytes: changedBytes)
    let reopenedBytes = try reopened.serializedData()
    check("FreshGeneratedMessageReopenPreservesFutureField",
          reopened[keyPath: id] == changedID
          && reopened.unknownFields.data == futureBytes
          && reopenedBytes == changedBytes)

    let repeatedFuture = futureBytes + stringField(futureField, "second / עברית")
    let repeatedFixture = stringField(1, originalID) + repeatedFuture
    let repeated = try M(serializedBytes: repeatedFixture)
    let repeatedBytes = try repeated.serializedData()
    check("RepeatedFutureFieldOccurrencesRemainByteExact",
          repeated.unknownFields.data == repeatedFuture
          && repeatedBytes == repeatedFixture)
    let emptyFuture = stringField(futureField, "")
    let emptyFixture = stringField(1, originalID) + emptyFuture
    let empty = try M(serializedBytes: emptyFixture)
    let emptyBytes = try empty.serializedData()
    check("ExplicitEmptyFutureFieldRemainsByteExact",
          empty.unknownFields.data == emptyFuture
          && emptyBytes == emptyFixture)

    let projected = try original.jsonString()
    let projectedMessage = try M(jsonString: projected)
    let projectedBytes = try projectedMessage.serializedData()
    check("JSONProjectionDropsUnknownBinaryField",
          !projected.contains("integrationName")
          && projectedMessage[keyPath: id] == originalID
          && projectedMessage.unknownFields.data.isEmpty
          && projectedBytes == stringField(1, originalID),
          category: "observed-json-limit")
    let futureJSONData = try JSONSerialization.data(withJSONObject:
        ["id": originalID, "integrationName": futureValue], options: [.sortedKeys])
    let futureJSON = String(decoding: futureJSONData, as: UTF8.self)
    var rejectsUnknownName = false
    var strictError = "NO_ERROR"
    do {
        _ = try M(jsonString: futureJSON)
    } catch SwiftProtobuf.JSONDecodingError.unknownField(let field) {
        rejectsUnknownName = field == "integrationName"
        strictError = "unknownField(" + field + ")"
    } catch {
        strictError = String(describing: error)
    }
    check("DefaultJSONDecoderRejectsFutureNamedField", rejectsUnknownName,
          category: "observed-json-limit")
    var permissive = SwiftProtobuf.JSONDecodingOptions()
    permissive.ignoreUnknownFields = true
    let ignored = try M(jsonString: futureJSON, options: permissive)
    let ignoredBytes = try ignored.serializedData()
    check("PermissiveJSONDecoderDropsFutureNamedField",
          ignored[keyPath: id] == originalID && ignored.unknownFields.data.isEmpty
          && ignoredBytes == stringField(1, originalID),
          category: "observed-json-limit")
    return MessageReport(message: name, futureFieldNumber: futureField,
        fixtureHex: hex(fixture), reencodedHex: hex(reencoded),
        unknownFieldHex: hex(original.unknownFields.data),
        jsonProjection: projected, strictJSONError: strictError, checks: checks)
}
@main
private enum UpstreamIntegrationNameWireControls {
    static func main() {
        do {
            let messages = [
                try exercise(Anytype_Rpc.History.Version.self,
                    name: "anytype.Rpc.History.Version", id: \.id, futureField: 7),
                try exercise(Anytype_Model_ChatMessage.self,
                    name: "anytype.ChatMessage", id: \.id, futureField: 19)
            ]
            let checks = messages.flatMap(\.checks)
            let failed = checks.filter { !$0.passed }.count
            let report = Report(status: failed == 0 ? "BINARY_PASS_WITH_JSON_LIMITATIONS" : "FAIL",
                generatedSourceCommit: "dfed8b31e11e0358d8199032fb2fc2fc14a541ac",
                upstreamFutureFieldCommit: "7f4faf14b1d14274564a182c223d408527ce028f",
                binaryControls: checks.filter { $0.category == "binary-retention" }.count,
                jsonBoundaryControls: checks.filter { $0.category == "observed-json-limit" }.count,
                failed: failed,
                scope: "Actual full current generated ProtobufMessages with real SwiftProtobuf. Wire fixtures only; not native migration, database downgrade, transport or product acceptance.",
                jsonLimitation: "Binary unknown fields survive only the verified binary paths. Current JSON projection and ignoreUnknownFields decoding discard the new field; default JSON decoding rejects its unknown name. JSON is not an unknown-field preserving migration format.",
                messages: messages)
            let encoder = JSONEncoder()
            encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
            FileHandle.standardOutput.write(try encoder.encode(report))
            FileHandle.standardOutput.write(Data([10]))
            exit(failed == 0 ? 0 : 1)
        } catch {
            let error = ["status": "ERROR", "error": String(describing: error)]
            if let data = try? JSONSerialization.data(withJSONObject: error, options: [.sortedKeys]) {
                FileHandle.standardOutput.write(data)
                FileHandle.standardOutput.write(Data([10]))
            }
            exit(2)
        }
    }
}
