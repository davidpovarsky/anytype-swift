import XCTest
import Foundation
import CryptoKit
@testable import PinkhaKit
import TorahInspectorCore

// Bounded evidence capture only. This is not installed in the repository's test target.
@MainActor
final class LiveSefariaComparisonCaptureTests: XCTestCase {
    func testCaptureTwoOriginalExactEditionReads() async throws {
        let output = URL(fileURLWithPath: try XCTUnwrap(ProcessInfo.processInfo.environment["PINKHA_COMPARISON_CAPTURE"]))
        try FileManager.default.createDirectory(at: output, withIntermediateDirectories: true)
        let transport = ComparisonHTTPRecorder(output: output)
        let client = SefariaClient(transport: transport, retryPolicy: .init(maximumRetryCount: 0))
        let registry = TorahProviderRegistry()
        try await registry.register(PinkhaSefariaRegistration.make(
            texts: SefariaTextProvider(client: client),
            relationships: SefariaRelationshipProvider(client: client),
            baseURL: try XCTUnwrap(URL(string: "https://www.sefaria.org"))))
        let editions = [
            ("Miqra according to the Masorah", "PinkhaSefariaGenesis126Miqra20261204"),
            ("Tanach with Ta'amei Hamikra", "PinkhaSefariaGenesis126Taamei20261204")
        ]
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys, .withoutEscapingSlashes]
        var summary: [String] = []
        for (title, name) in editions {
            // The existing search receipt supplies request parameters. Only the
            // original registration and response supply the returned source.
            let identityEncoder = JSONEncoder()
            identityEncoder.outputFormatting = [.sortedKeys]
            let editionBytes = try identityEncoder.encode(RequestEdition(language: "he", title: title, family: "hebrew"))
            let requested = TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis",
                editionID: String(decoding: editionBytes, as: UTF8.self),
                canonicalRef: "Genesis 1:26", sectionRef: "Genesis 1")
            let resolved = try await registry.read(.init(source: requested), providerID: "sefaria", allowNetwork: true)
            let document = resolved.document
            XCTAssertEqual(resolved.source, requested)
            XCTAssertEqual(document.resolvedSource, resolved.source)
            XCTAssertEqual(document.canonicalRef, "Genesis 1:26")
            XCTAssertEqual(document.version.versionTitle, title)
            XCTAssertEqual(document.segments.count, 1)
            let segment = try XCTUnwrap(document.segments.first)
            XCTAssertEqual(segment.canonicalRef, "Genesis 1:26")
            XCTAssertFalse(segment.text.isEmpty)
            let transfer = TorahSourceTransfer(segment: segment, document: document)
            XCTAssertEqual(transfer.sourceContext, resolved.source)
            XCTAssertEqual(Data(transfer.text.utf8), Data(segment.text.utf8))
            let records = await transport.records(for: title)
            XCTAssertEqual(records.count, 2)
            XCTAssertTrue(records.allSatisfy { $0.statusCode == 200 })
            let fixture = ComparisonProviderFixture(
                fixtureFormat: 1,
                capturedAtUTC: ISO8601DateFormatter().string(from: Date()),
                anytypeCommit: "8389cbebd5813efce28ede7d2d779d43f9f0b31c",
                coreCommit: "fc4b0aca347e6ad9f9172231b3f06d0fba184fea",
                requestedSource: requested, returnedSource: resolved.source,
                document: document, transfer: transfer,
                textUTF8SHA256: ComparisonHTTPRecorder.digest(Data(transfer.text.utf8)),
                rawHTTP: records,
                unavailableSourceFields: ["profileID", "generationID", "startLine", "endLine"])
            try encoder.encode(fixture).write(to: output.appendingPathComponent(name + ".json"), options: .atomic)
            summary.append(name)
        }
        let all = await transport.allRecords()
        XCTAssertEqual(all.count, 4)
        try encoder.encode(all).write(to: output.appendingPathComponent("http-receipt.json"), options: .atomic)
        print("PINKHA_TWO_EDITION_CAPTURE_COMPLETE " + summary.joined(separator: ","))
    }
}

private struct RequestEdition: Codable {
    let language: String
    let title: String
    let family: String
}

private struct ComparisonProviderFixture: Codable {
    let fixtureFormat: Int
    let capturedAtUTC: String
    let anytypeCommit: String
    let coreCommit: String
    let requestedSource: TorahSourceReference
    let returnedSource: TorahSourceReference
    let document: TorahTextDocument
    let transfer: TorahSourceTransfer
    let textUTF8SHA256: String
    let rawHTTP: [ComparisonHTTPRecord]
    let unavailableSourceFields: [String]
}

private struct ComparisonHTTPRecord: Codable, Sendable {
    let sequence: Int
    let requestURL: String
    let method: String
    let statusCode: Int
    let receivedAtUTC: String
    let bodyFile: String
    let bodyBytes: Int
    let bodySHA256: String
    let editionRequest: String?
}

private actor ComparisonHTTPRecorder: TorahHTTPTransport {
    private let original = URLSessionTorahTransport(timeout: 12)
    private let output: URL
    private var next = 0
    private var records: [ComparisonHTTPRecord] = []
    init(output: URL) { self.output = output }

    nonisolated static func digest(_ data: Data) -> String {
        SHA256.hash(data: data).map { String(format: "%02x", $0) }.joined()
    }

    func data(for request: URLRequest) async throws -> (Data, HTTPURLResponse) {
        guard let url = request.url, url.scheme == "https", url.host == "www.sefaria.org",
              request.httpMethod == "GET", next < 4,
              ["/api/ref/Genesis 1:26", "/api/v3/texts/Genesis 1:26"].contains(url.path.removingPercentEncoding ?? url.path)
        else { throw CaptureError.unexpectedRequest }
        let sequence = next
        next += 1
        let query = URLComponents(url: url, resolvingAgainstBaseURL: false)?.queryItems ?? []
        let version = query.first(where: { $0.name == "version" })?.value
        if url.path.contains("/v3/") {
            guard let version, ["hebrew|Miqra according to the Masorah", "hebrew|Tanach with Ta'amei Hamikra"].contains(version),
                  query.first(where: { $0.name == "fill_in_missing_segments" })?.value == "0",
                  query.first(where: { $0.name == "return_format" })?.value == "text_only"
            else { throw CaptureError.unexpectedRequest }
        }
        let (data, response) = try await original.data(for: request)
        let bodyFile = String(format: "http-%02d.json", sequence)
        try data.write(to: output.appendingPathComponent(bodyFile), options: .atomic)
        let record = ComparisonHTTPRecord(sequence: sequence, requestURL: url.absoluteString,
            method: request.httpMethod ?? "", statusCode: response.statusCode,
            receivedAtUTC: ISO8601DateFormatter().string(from: Date()),
            bodyFile: bodyFile, bodyBytes: data.count, bodySHA256: Self.digest(data),
            editionRequest: version)
        records.append(record)
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.prettyPrinted, .sortedKeys, .withoutEscapingSlashes]
        try encoder.encode(records.sorted { $0.sequence < $1.sequence }).write(
            to: output.appendingPathComponent("http-receipt-progress.json"), options: .atomic)
        return (data, response)
    }

    func records(for edition: String) -> [ComparisonHTTPRecord] {
        // Each exact read performs one metadata and one text request in parallel.
        let text = records.first { $0.editionRequest == "hebrew|" + edition }
        guard let text else { return [] }
        let pair = text.sequence / 2
        return records.filter { $0.sequence / 2 == pair }.sorted { $0.sequence < $1.sequence }
    }
    func allRecords() -> [ComparisonHTTPRecord] { records.sorted { $0.sequence < $1.sequence } }
    private enum CaptureError: Error { case unexpectedRequest }
}
