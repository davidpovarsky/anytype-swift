import Foundation
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif
import Testing
import TorahInspectorCore
@testable import PinkhaKit

@Suite("Original Sefaria full-text search")
struct SefariaSearchProviderTests {
    @Test
    func searchPostReusesOriginalRetryPath() async throws {
        let transport = SefariaSearchFixtureTransport(mode: .retry)
        let metrics = SearchMetricRecorder()
        let client = SefariaClient(transport: transport,
            retryPolicy: .init(maximumRetryCount: 1, baseDelay: .zero, maximumDelay: .zero),
            sleep: { delay in metrics.recordDelay(delay) },
            metrics: { metric in metrics.record(metric) })
        let page = try await SefariaTextProvider(client: client)
            .search(.init(query: "בְּרֵאשִׁית & אמת", limit: 5))
        #expect(page.results.isEmpty)
        #expect(page.nextCursor == nil)
        let calls = await transport.recordedRequests()
        try #require(calls.count == 2)
        #expect(calls.allSatisfy { $0.method == "POST" && $0.path == "/api/search-wrapper" })
        #expect(calls.allSatisfy { $0.contentType == "application/json" })
        #expect(calls[0].body == calls[1].body)
        let body = try #require(calls[0].body)
        let object = try #require(JSONSerialization.jsonObject(with: body) as? [String: Any])
        #expect(object["query"] as? String == "בְּרֵאשִׁית & אמת")
        #expect(object["type"] as? String == "text")
        #expect(object["size"] as? Int == 5)
        #expect(object["start"] as? Int == 0)
        let recorded = metrics.snapshot()
        #expect(recorded.metrics.map(\.endpoint) == ["api/search-wrapper", "api/search-wrapper"])
        #expect(recorded.metrics.map(\.attempt) == [1, 2])
        #expect(recorded.metrics.map(\.willRetry) == [true, false])
        #expect(recorded.delays == [.zero])
    }

    @Test
    func metadataOnlySearchDeduplicatesAndPagesOriginalOffsets() async throws {
        let transport = SefariaSearchFixtureTransport(mode: .duplicates)
        let provider = SefariaTextProvider(client: SefariaClient(transport: transport))
        let first = try await provider.search(.init(query: "fixture", limit: 3))
        try #require(first.results.count == 2)
        #expect(first.results.map(\.canonicalRef) == ["Fixture Book 1:1", "Fixture Book 1:1"])
        #expect(first.results.map(\.sectionRef) == ["Fixture Book 1", "Fixture Book 1"])
        #expect(first.results.map(\.edition.family) == ["arabic", "arabic"])
        #expect(first.results.map(\.edition.actualLanguage) == ["jrb", "jrb"])
        #expect(first.results.map(\.edition.title) == ["Arabic fixture [jrb]", "Second fixture [jrb]"])
        #expect(first.results[0].snippet == "نص & مطابق")
        let firstCalls = await transport.recordedRequests()
        #expect(firstCalls.filter { $0.path.hasPrefix("/api/ref/") }.count == 1)
        #expect(firstCalls.filter { $0.path.hasPrefix("/api/texts/versions/") }.count == 1)
        #expect(!firstCalls.contains { $0.path.hasPrefix("/api/v3/texts/") })
        let next = try #require(first.nextCursor)
        let second = try await provider.search(.init(query: "fixture", limit: 3, cursor: next))
        #expect(second.results.map(\.canonicalRef) == ["Fixture Book 1:2"])
        #expect(second.nextCursor == nil)
        let allCalls = await transport.recordedRequests()
        let offsets = try allCalls.filter { $0.method == "POST" }.map { request in
            let body = try #require(request.body)
            let object = try #require(JSONSerialization.jsonObject(with: body) as? [String: Any])
            return try #require(object["start"] as? Int)
        }
        #expect(offsets == [0, 3])
        let sourceURL = try #require(first.results[0].sourceURL)
        let items = URLComponents(url: sourceURL, resolvingAgainstBaseURL: false)?.queryItems
        #expect(items?.first(where: { $0.name == "vhe" })?.value == "arabic|Arabic fixture [jrb]")
    }

    @Test
    func cursorsBindExactQueryLimitAndProvider() async throws {
        let transport = SefariaSearchFixtureTransport(mode: .pagination)
        let provider = SefariaTextProvider(client: SefariaClient(transport: transport))
        let query = String(repeating: "é", count: 1_000)
        let first = try await provider.search(.init(query: query, limit: 1))
        let cursor = try #require(first.nextCursor)
        #expect(cursor.utf8.count < 2_048)
        let before = await transport.recordedRequests().count
        await #expect(throws: TorahProviderError.self) {
            _ = try await provider.search(.init(query: String(repeating: "e\u{0301}", count: 1_000),
                limit: 1, cursor: cursor))
        }
        await #expect(throws: TorahProviderError.self) {
            _ = try await provider.search(.init(query: query, limit: 2, cursor: cursor))
        }
        let other = SefariaTextProvider(client: SefariaClient(transport: transport))
        await #expect(throws: TorahProviderError.self) {
            _ = try await other.search(.init(query: query, limit: 1, cursor: cursor))
        }
        await #expect(throws: TorahProviderError.self) {
            _ = try await provider.search(.init(query: query, limit: 0))
        }
        let after = await transport.recordedRequests().count
        #expect(after == before)
    }

    @Test(arguments: [SearchFixtureMode.ambiguousEdition, .missingFamily])
    func missingOrAmbiguousLanguageNeverSelectsFallback(mode: SearchFixtureMode) async throws {
        let transport = SefariaSearchFixtureTransport(mode: mode)
        let provider = SefariaTextProvider(client: SefariaClient(transport: transport))
        await #expect(throws: TorahProviderError.self) {
            _ = try await provider.search(.init(query: "fixture", limit: 1))
        }
        let calls = await transport.recordedRequests()
        #expect(!calls.contains { $0.path.hasPrefix("/api/v3/texts/") })
    }

    @Test(arguments: [SearchFixtureMode.changedReference, .sectionInsteadOfSegment, .timedOut])
    func inconsistentServiceIdentityIsRefused(mode: SearchFixtureMode) async throws {
        let transport = SefariaSearchFixtureTransport(mode: mode)
        let provider = SefariaTextProvider(client: SefariaClient(transport: transport))
        await #expect(throws: TorahProviderError.self) {
            _ = try await provider.search(.init(query: "fixture", limit: 1))
        }
    }

    @Test(arguments: [SearchFixtureMode.emptyEdition, .wrongEdition, .wrongActualLanguage, .versionWarning])
    func exactEditionReadRejectsFallbackWarningsAndLanguageChange(mode: SearchFixtureMode) async throws {
        let transport = SefariaSearchFixtureTransport(mode: mode)
        let provider = SefariaTextProvider(client: SefariaClient(transport: transport))
        await #expect(throws: TorahProviderError.staleSource) {
            _ = try await provider.fetchText(reference: "Fixture Book 1:1",
                exactEdition: .init(language: "he", title: "Arabic fixture [jrb]",
                    family: "arabic", actualLanguage: "jrb"))
        }
        let calls = await transport.recordedRequests()
        #expect(calls.filter { $0.path.hasPrefix("/api/v3/texts/") }.count == 1)
        #expect(calls.allSatisfy { $0.query["version"] != "source" })
        #expect(calls.first { $0.path.hasPrefix("/api/v3/texts/") }?.query["fill_in_missing_segments"] == "0")
    }

    @Test(arguments: [SearchFixtureMode.metadataAdjacentReference, .textAdjacentReference,
                      .metadataIndexMismatch, .textIndexMismatch])
    func exactEditionReadRejectsInconsistentReferenceMetadata(mode: SearchFixtureMode) async throws {
        let transport = SefariaSearchFixtureTransport(mode: mode)
        let provider = SefariaTextProvider(client: SefariaClient(transport: transport))
        await #expect(throws: TorahProviderError.staleSource) {
            _ = try await provider.fetchText(reference: "Fixture Book 1:1",
                exactEdition: .init(language: "he", title: "Arabic fixture [jrb]", family: "arabic"))
        }
        let calls = await transport.recordedRequests()
        #expect(calls.filter { $0.path.hasPrefix("/api/ref/") }.count == 1)
        #expect(calls.filter { $0.path.hasPrefix("/api/v3/texts/") }.count == 1)
        #expect(calls.allSatisfy { $0.query["version"] != "source" })
    }

    @Test
    func exactEditionReadUsesOriginalFormatterAndMetadata() async throws {
        let transport = SefariaSearchFixtureTransport(mode: .standard)
        let provider = SefariaTextProvider(client: SefariaClient(transport: transport))
        let document = try await provider.fetchText(reference: "Fixture Book 1:1",
            exactEdition: .init(language: "he", title: "Arabic fixture [jrb]",
                family: "arabic", actualLanguage: "jrb"))
        #expect(document.version.language == "he")
        #expect(document.version.languageFamilyName == "arabic")
        #expect(document.version.actualLanguage == "jrb")
        #expect(document.version.license == "Fixture license")
        #expect(document.segments.first?.text == "نص\u{00A0}& كامل")
        #expect(document.rawProviderPayload.contains("Arabic fixture [jrb]"))
        #expect(document.rawProviderPayload.contains("<b>"))
    }

    @Test
    func cancelledMetadataStopsTheOriginalSearchRequest() async throws {
        let transport = SefariaSearchFixtureTransport(mode: .suspendedMetadata)
        let provider = SefariaTextProvider(client: SefariaClient(transport: transport))
        let task = Task { try await provider.search(.init(query: "fixture", limit: 1)) }
        await transport.waitForMetadata()
        task.cancel()
        await #expect(throws: CancellationError.self) { _ = try await task.value }
        let calls = await transport.recordedRequests()
        #expect(!calls.contains { $0.path.hasPrefix("/api/v3/texts/") })
    }
}

enum SearchFixtureMode: Equatable, Sendable {
    case standard, retry, duplicates, pagination, ambiguousEdition, missingFamily
    case changedReference, sectionInsteadOfSegment, timedOut
    case emptyEdition, wrongEdition, wrongActualLanguage, versionWarning, suspendedMetadata
    case metadataAdjacentReference, textAdjacentReference, metadataIndexMismatch, textIndexMismatch
}

/// Constructed wire fixtures exercise the ORIGINAL client/provider. They are
/// not a live Sefaria, real corpus, app/device or performance acceptance claim.
private actor SefariaSearchFixtureTransport: TorahHTTPTransport {
    struct Request: Sendable {
        let method: String
        let path: String
        let body: Data?
        let contentType: String?
        let query: [String: String]
    }
    private let mode: SearchFixtureMode
    private var requests: [Request] = []
    private var didEnterMetadata = false
    private var metadataWaiters: [CheckedContinuation<Void, Never>] = []

    init(mode: SearchFixtureMode) { self.mode = mode }
    func recordedRequests() -> [Request] { requests }
    func waitForMetadata() async {
        if didEnterMetadata { return }
        await withCheckedContinuation { metadataWaiters.append($0) }
    }

    func data(for request: URLRequest) async throws -> (Data, HTTPURLResponse) {
        try Task.checkCancellation()
        let url = try #require(request.url)
        let query = Dictionary((URLComponents(url: url, resolvingAgainstBaseURL: false)?.queryItems ?? [])
            .compactMap { item in item.value.map { (item.name, $0) } }, uniquingKeysWith: { first, _ in first })
        let recorded = Request(method: request.httpMethod ?? "", path: url.path, body: request.httpBody,
            contentType: request.value(forHTTPHeaderField: "Content-Type"), query: query)
        requests.append(recorded)
        if url.path == "/api/search-wrapper" {
            if mode == .retry, requests.count == 1 { return try response(url, object: [:], status: 429) }
            let body = try #require(request.httpBody)
            let object = try #require(JSONSerialization.jsonObject(with: body) as? [String: Any])
            let start = try #require(object["start"] as? Int)
            let hits: [[String: Any]]
            let total: Int
            if mode == .retry {
                hits = []; total = 0
            } else if mode == .duplicates {
                hits = start == 0
                    ? [hit(ref: "Fixture Book 1:1"), hit(ref: "Fixture Book 1:1"),
                       hit(ref: "Fixture Book 1:1", version: "Second fixture [jrb]")]
                    : [hit(ref: "Fixture Book 1:2")]
                total = 4
            } else {
                hits = [hit(ref: start == 0 ? "Fixture Book 1:1" : "Fixture Book 1:2")]
                total = mode == .pagination ? 2 : 1
            }
            return try response(url, object: ["timed_out": mode == .timedOut, "_shards": ["failed": 0],
                "hits": ["total": ["value": total, "relation": "eq"], "hits": hits]])
        }
        if mode == .suspendedMetadata {
            didEnterMetadata = true
            let waiters = metadataWaiters
            metadataWaiters.removeAll()
            for waiter in waiters { waiter.resume() }
            try await Task.sleep(for: .seconds(30))
            throw TorahError.malformedResponse
        }
        let ref = url.lastPathComponent
        if url.path.hasPrefix("/api/ref/") {
            let ordinal = ref.hasSuffix(":2") ? 2 : 1
            let normalized = mode == .metadataAdjacentReference ? "Fixture Book 2:1"
                : (mode == .changedReference ? "Another Book 1:1" : ref)
            return try response(url, object: [
                "is_ref": true, "normalized": normalized,
                "hebrew": "הפניית בדיקה",
                "index_title": mode == .metadataIndexMismatch ? "Another Book" : "Fixture Book",
                "url_ref": "Fixture_Book.1.\(ordinal)",
                "node_type": "JaggedArrayNode", "depth": 2,
                "start_indexes": mode == .sectionInsteadOfSegment ? [1] : [1, ordinal],
                "end_indexes": mode == .sectionInsteadOfSegment ? [1] : [1, ordinal],
                "navigation_refs": ["shortest_path_to_root": ["Fixture Book", "Fixture Book 1"]]
            ])
        }
        if url.path.hasPrefix("/api/texts/versions/") {
            var versions = [version()]
            if mode == .duplicates { versions.append(version(title: "Second fixture [jrb]")) }
            if mode == .ambiguousEdition {
                var alternative = version()
                alternative["actualLanguage"] = "ar"
                versions.append(alternative)
            }
            if mode == .missingFamily { versions[0].removeValue(forKey: "languageFamilyName") }
            return try response(url, object: versions)
        }
        if url.path.hasPrefix("/api/v3/texts/") {
            var selected = version()
            selected["text"] = "<b>نص</b>&nbsp;&amp; كامل"
            if mode == .wrongEdition { selected["versionTitle"] = "Fallback fixture" }
            if mode == .wrongActualLanguage { selected["actualLanguage"] = "ar" }
            var object: [String: Any] = [
                "ref": mode == .textAdjacentReference ? "Fixture Book 2:1" : ref,
                "sectionRef": "Fixture Book 1",
                "indexTitle": mode == .textIndexMismatch ? "Another Book" : "Fixture Book",
                "heRef": "הפניית בדיקה",
                "versions": mode == .emptyEdition ? [] : [selected]]
            if mode == .versionWarning { object["warnings"] = [["requested": "Unavailable fixture"]] }
            return try response(url, object: object)
        }
        throw TorahError.malformedResponse
    }

    private func hit(ref: String, version: String = "Arabic fixture [jrb]") -> [String: Any] {
        ["_source": ["ref": ref, "version": version, "lang": "he"],
         "highlight": ["naive_lemmatizer": ["<b>نص</b> &amp; مطابق"]]]
    }
    private func version(title: String = "Arabic fixture [jrb]") -> [String: Any] {
        ["title": "Fixture Book", "versionTitle": title, "language": "he", "actualLanguage": "jrb",
         "languageFamilyName": "arabic", "direction": "rtl", "license": "Fixture license"]
    }
    private func response(_ url: URL, object: Any, status: Int = 200) throws -> (Data, HTTPURLResponse) {
        (try JSONSerialization.data(withJSONObject: object),
         try #require(HTTPURLResponse(url: url, statusCode: status, httpVersion: "HTTP/1.1",
            headerFields: ["Retry-After": "0"])))
    }
}

private final class SearchMetricRecorder: @unchecked Sendable {
    private let lock = NSLock()
    private var metrics: [SefariaRequestMetric] = []
    private var delays: [Duration] = []
    func record(_ value: SefariaRequestMetric) {
        lock.lock(); defer { lock.unlock() }
        metrics.append(value)
    }
    func recordDelay(_ value: Duration) {
        lock.lock(); defer { lock.unlock() }
        delays.append(value)
    }
    func snapshot() -> (metrics: [SefariaRequestMetric], delays: [Duration]) {
        lock.lock(); defer { lock.unlock() }
        return (metrics, delays)
    }
}
