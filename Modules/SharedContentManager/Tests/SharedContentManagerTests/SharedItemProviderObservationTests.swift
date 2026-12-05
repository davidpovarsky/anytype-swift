import XCTest
import UniformTypeIdentifiers
import AnytypeCore
@testable import SharedContentManager

@MainActor
final class SharedItemProviderObservationTests: XCTestCase {
    func testRecordOriginalAppleTextRepresentations() async throws {
        let text = "שָׁלוֹם e\u{0301} 👩🏽‍💻"
        var rows: [[String: Any]] = []
        let legacy = NSItemProvider(item: text as NSString, typeIdentifier: UTType.plainText.identifier)
        rows.append(await observe(legacy, name: "legacy-item", objectAPI: false))
        for delayed in [false, true] {
            let provider = NSItemProvider()
            provider.registerObject(ofClass: NSString.self, visibility: .all) { completion in
                if delayed {
                    DispatchQueue.global().async { completion(NSString(string: text), nil) }
                } else { completion(NSString(string: text), nil) }
                return Progress(totalUnitCount: 1)
            }
            rows.append(await observe(provider, name: delayed ? "registered-delayed-item" : "registered-item", objectAPI: false))
            if !delayed { rows.append(await observe(provider, name: "registered-object", objectAPI: true)) }
        }
        for (kind, bytes, name) in [
            (UTType.utf8PlainText, Data(text.utf8), "utf8-data"),
            (UTType.utf16ExternalPlainText, try XCTUnwrap(text.data(using: .utf16)), "utf16-bom-data")
        ] {
            let provider = NSItemProvider()
            provider.registerDataRepresentation(forTypeIdentifier: kind.identifier, visibility: .all) { completion in
                completion(bytes, nil)
                return Progress(totalUnitCount: 1)
            }
            rows.append(await observe(provider, name: name + "-item", objectAPI: false))
            rows.append(await observe(provider, name: name + "-object", objectAPI: true))
        }
        let report: [String: Any] = [
            "purpose": "Native API observation only, not product acceptance",
            "fixtureUTF8Base64": Data(text.utf8).base64EncodedString(),
            "observations": rows
        ]
        let data = try JSONSerialization.data(withJSONObject: report, options: [.sortedKeys])
        print("PINKHA_PROVIDER_OBSERVATION " + String(decoding: data, as: UTF8.self))
        let attachment = XCTAttachment(data: data, uniformTypeIdentifier: UTType.json.identifier)
        attachment.name = "original-native-provider-representations"
        attachment.lifetime = .keepAlways
        add(attachment)
        XCTAssertEqual(rows.count, 8)
    }

    private func observe(_ provider: NSItemProvider, name: String, objectAPI: Bool) async -> [String: Any] {
        let result: SafeSendable<(Any?, Error?)> = await withCheckedContinuation { continuation in
            if objectAPI {
                _ = provider.loadObject(ofClass: NSString.self) { item, error in
                    continuation.resume(returning: SafeSendable(value: (item, error)))
                }
            } else {
                provider.loadItem(forTypeIdentifier: UTType.plainText.identifier, options: nil) { item, error in
                    continuation.resume(returning: SafeSendable(value: (item, error)))
                }
            }
        }
        var row: [String: Any] = [
            "case": name, "api": objectAPI ? "loadObject(NSString)" : "loadItem(public.plain-text)",
            "registeredTypes": provider.registeredTypeIdentifiers,
            "canLoadNSString": provider.canLoadObject(ofClass: NSString.self)
        ]
        if let item = result.value.0 {
            row["dynamicType"] = String(reflecting: type(of: item))
            if let string = item as? NSString {
                row["NSStringUTF8Base64"] = Data((string as String).utf8).base64EncodedString()
            }
            if let bytes = item as? Data {
                row["dataBase64"] = bytes.base64EncodedString()
                row["dataLength"] = bytes.count
                row["dataEqualsUTF8"] = bytes == Data("שָׁלוֹם e\u{0301} 👩🏽‍💻".utf8)
            }
        } else { row["itemIsNil"] = true }
        if let error = result.value.1 {
            let value = error as NSError
            row["errorDomain"] = value.domain
            row["errorCode"] = value.code
            row["errorDescription"] = value.localizedDescription
        }
        return row
    }
}
