import Foundation
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif
import PinkhaKit
import PinkhaSharedTorah
import Testing
import TorahInspectorCore

@Suite("Original Sefaria shared search registration")
struct SefariaSharedSearchRegistrationTests {
    @Test
    func searchReadAndCitationPreserveTheExistingEditionBytes() async throws {
        let transport = SharedSearchTransport()
        let service = try PinkhaSharedTorahService(localRuntime: nil, transport: transport)
        _ = try await service.prepare()
        let descriptors = await service.registry.descriptors()
        #expect(descriptors.first?.capabilities.contains(.search) == true)
        let page = try await service.registry.search(.init(query: "fixture", providerIDs: ["sefaria"],
            limitPerProvider: 1, allowNetwork: true))
        #expect(page.failures.isEmpty)
        let hit = try #require(page.hits.first)
        #expect(hit.editionDisplayName == "Arabic fixture [jrb]")
        #expect(hit.source.editionID.utf8.elementsEqual(
            #"{"family":"arabic","language":"he","title":"Arabic fixture [jrb]"}"#.utf8))
        #expect(hit.source.canonicalRef == "Fixture Book 1:1")
        #expect(hit.source.sectionRef == "Fixture Book 1")
        let searchTextCalls = await transport.textCalls
        #expect(searchTextCalls == 0)

        // The original Version key is index/direction/versionTitle. Correcting
        // ancillary actualLanguage does not mint another persistent identity.
        await transport.correctLanguageClassification()
        let resolved = try await service.registry.read(.init(source: hit.source),
            providerID: "sefaria", allowNetwork: true)
        #expect(resolved.source == hit.source)
        #expect(resolved.document.version.actualLanguage == "ar")
        #expect(resolved.document.rawProviderPayload.contains("Fixture license"))
        let citation = try await service.registry.citation(for: hit.source, allowNetwork: true)
        #expect(citation.text == "النص الأصلي الكامل")
        #expect(citation.text != hit.snippet)
        #expect(citation.attribution.title == "Arabic fixture [jrb]")
        #expect(citation.attribution.license == "Fixture license")
        #expect(citation.segmentReferences == ["Fixture Book 1:1"])
        let selectors = await transport.selectors
        #expect(selectors == ["arabic|Arabic fixture [jrb]", "arabic|Arabic fixture [jrb]"])
        let fillModes = await transport.fillModes
        #expect(fillModes == ["0", "0"])
        await service.retire()
    }

    @Test
    func sourceContextNavigationUsesTheSameOriginalEditionWithoutFallback() async throws {
        let transport = SharedSearchTransport()
        let service = try PinkhaSharedTorahService(localRuntime: nil, transport: transport)
        _ = try await service.prepare()
        let page = try await service.registry.search(.init(query: "fixture", providerIDs: ["sefaria"],
            limitPerProvider: 1, allowNetwork: true))
        let hit = try #require(page.hits.first)
        let adjacent = try await service.registry.read(
            .init(reference: "Fixture Book 1:2", sourceContext: hit.source),
            providerID: "sefaria", allowNetwork: true)
        #expect(adjacent.source.canonicalRef == "Fixture Book 1:2")
        #expect(adjacent.source.editionID.utf8.elementsEqual(hit.source.editionID.utf8))
        #expect(adjacent.source.stableBookID == hit.source.stableBookID)
        await transport.returnFallbackEdition()
        await #expect(throws: TorahProviderError.staleSource) {
            _ = try await service.registry.read(
                .init(reference: "Fixture Book 1:2", sourceContext: hit.source),
                providerID: "sefaria", allowNetwork: true)
        }
        let selectors = await transport.selectors
        #expect(selectors.allSatisfy { $0 == "arabic|Arabic fixture [jrb]" })
        await service.retire()
    }

    @Test
    func failedSefariaPagePreservesOtherProviderHitsAndTheNetworkGate() async throws {
        let transport = SharedSearchTransport(ambiguous: true)
        let service = try PinkhaSharedTorahService(localRuntime: nil, transport: transport)
        _ = try await service.prepare()
        let local = TorahSourceReference(providerID: "fixture-local", stableBookID: "fixture",
            editionID: "fixture", canonicalRef: "fixture:1")
        try await service.registry.register(.init(descriptor: .init(id: "fixture-local",
            displayName: "Constructed local control", connectivity: .local, capabilities: [.text, .search],
            attribution: .init(title: "Constructed control")),
            read: { _ in throw TorahProviderError.unavailable("fixture-local") },
            search: { _ in .init(hits: [.init(searchProviderID: "fixture-local", source: local,
                title: "Constructed control", snippet: "Local control result")]) }))

        let offline = try await service.registry.search(.init(query: "fixture",
            providerIDs: ["fixture-local", "sefaria"], limitPerProvider: 1))
        #expect(offline.hits.map(\.source) == [local])
        #expect(offline.failures.map(\.error) == [.networkDisabled("sefaria")])
        let offlineCalls = await transport.calls
        #expect(offlineCalls == 0)

        let partial = try await service.registry.search(.init(query: "fixture",
            providerIDs: ["fixture-local", "sefaria"], limitPerProvider: 1, allowNetwork: true))
        #expect(partial.hits.map(\.source) == [local])
        #expect(partial.failures.map(\.providerID) == ["sefaria"])
        #expect(partial.nextCursors["sefaria"] == nil)
        let textCalls = await transport.textCalls
        #expect(textCalls == 0)
        await service.retire()
    }
}

/// Synthetic responses behind the actual shared service, original client and
/// Core registry. This is not live provider or two-app/device evidence.
private actor SharedSearchTransport: TorahHTTPTransport {
    private let ambiguous: Bool
    private var actualLanguage = "jrb"
    private var fallback = false
    private(set) var calls = 0
    private(set) var textCalls = 0
    private(set) var selectors: [String] = []
    private(set) var fillModes: [String] = []

    init(ambiguous: Bool = false) { self.ambiguous = ambiguous }
    func correctLanguageClassification() { actualLanguage = "ar" }
    func returnFallbackEdition() { fallback = true }

    func data(for request: URLRequest) async throws -> (Data, HTTPURLResponse) {
        try Task.checkCancellation()
        calls += 1
        let url = try #require(request.url)
        let ref = url.lastPathComponent
        let object: Any
        if url.path == "/api/search-wrapper" {
            object = ["timed_out": false, "_shards": ["failed": 0],
                "hits": ["total": ["value": 1, "relation": "eq"],
                    "hits": [["_source": ["ref": "Fixture Book 1:1", "version": "Arabic fixture [jrb]", "lang": "he"],
                        "highlight": ["naive_lemmatizer": ["<b>معاينة</b> البحث"]]]]]]
        } else if url.path.hasPrefix("/api/ref/") {
            let ordinal = ref.hasSuffix(":2") ? 2 : 1
            object = ["is_ref": true, "normalized": ref, "index_title": "Fixture Book",
                "node_type": "JaggedArrayNode", "depth": 2,
                "start_indexes": [1, ordinal], "end_indexes": [1, ordinal],
                "navigation_refs": ["shortest_path_to_root": ["Fixture Book", "Fixture Book 1"]]]
        } else if url.path.hasPrefix("/api/texts/versions/") {
            object = ambiguous ? [version(), version()] : [version()]
        } else if url.path.hasPrefix("/api/v3/texts/") {
            textCalls += 1
            let items = URLComponents(url: url, resolvingAgainstBaseURL: false)?.queryItems ?? []
            selectors.append(try #require(items.first(where: { $0.name == "version" })?.value))
            fillModes.append(try #require(items.first(where: { $0.name == "fill_in_missing_segments" })?.value))
            var edition = version()
            edition["text"] = "النص الأصلي الكامل"
            if fallback { edition["versionTitle"] = "Fallback fixture" }
            object = ["ref": ref, "sectionRef": "Fixture Book 1", "indexTitle": "Fixture Book",
                "versions": [edition], "warnings": []]
        } else { throw TorahError.malformedResponse }
        return (try JSONSerialization.data(withJSONObject: object),
            try #require(HTTPURLResponse(url: url, statusCode: 200, httpVersion: "HTTP/1.1", headerFields: nil)))
    }

    private func version() -> [String: Any] {
        ["title": "Fixture Book", "versionTitle": "Arabic fixture [jrb]",
         "language": "he", "languageFamilyName": "arabic", "actualLanguage": actualLanguage,
         "direction": "rtl", "license": "Fixture license"]
    }
}
