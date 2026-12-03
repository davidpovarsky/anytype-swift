import Foundation
import PinkhaKit
import PinkhaSharedTorah
import Testing
import TorahInspectorCore

@Suite("Original shared source composition")
struct SharedSourceCompositionTests {
    @Test
    func unavailableLocalRuntimeAdvertisesNoLocalCapabilitiesAndPerformsNoNetworkIO() async throws {
        let transport = CompositionTransport()
        let service = try PinkhaSharedTorahService(localRuntime: nil, transport: transport)
        let status = try await service.prepare()
        #expect(status.providerIDs == ["sefaria"])
        #expect(status.localFailure != nil)
        let descriptors = await service.registry.descriptors()
        #expect(descriptors.map(\.id) == ["sefaria"])
        do {
            _ = try await service.registry.read(.init(reference: "Genesis 1:1"), providerID: "sefaria")
            Issue.record("An online provider ran without explicit network access")
        } catch TorahProviderError.networkDisabled("sefaria") { }
        let calls = await transport.calls
        #expect(calls == 0)
        await service.retire()
    }

    @Test
    func sourceTransferUsesOriginalProviderWithExactEditionSelector() async throws {
        let transport = CompositionTransport()
        let service = try PinkhaSharedTorahService(localRuntime: nil, transport: transport)
        let document = try await service.workspace.fetchText(reference: "Genesis 1:1", providerID: "sefaria")
        let segment = try #require(document.segments.first)
        let requested = TorahSourceTransfer(segment: segment, document: document)
        let verified = try await service.workspace.verifySourceTransfer(requested)
        #expect(verified.canonicalRef == requested.canonicalRef)
        #expect(verified.versionTitle == requested.versionTitle)
        #expect(verified.license == requested.license)
        let versions = await transport.versions
        #expect(versions.contains("hebrew|Fixture edition"))
        await service.retire()
    }

    @Test
    func unchangedWordsFromAnotherEditionCannotSatisfyOldTransfer() async throws {
        let transport = CompositionTransport()
        let service = try PinkhaSharedTorahService(localRuntime: nil, transport: transport)
        let document = try await service.workspace.fetchText(reference: "Genesis 1:1", providerID: "sefaria")
        let requested = TorahSourceTransfer(segment: try #require(document.segments.first), document: document)
        await transport.replaceEdition()
        do {
            _ = try await service.workspace.verifySourceTransfer(requested)
            Issue.record("Same words from a changed original edition were accepted")
        } catch TorahProviderError.staleSource { }
        await service.retire()
    }
}

/// Test transport behind the ORIGINAL Sefaria provider, not a production client
/// or a real corpus/network/device acceptance receipt.
private actor CompositionTransport: TorahHTTPTransport {
    private(set) var calls = 0
    private(set) var versions: [String] = []
    private var edition = "Fixture edition"
    func replaceEdition() { edition = "Different fixture edition" }

    func data(for request: URLRequest) async throws -> (Data, HTTPURLResponse) {
        calls += 1
        let url = try #require(request.url)
        let object: [String: Any]
        if url.path.contains("/api/ref/") {
            object = ["is_ref": true, "start_indexes": [1, 1], "end_indexes": [1, 1], "depth": 2]
        } else {
            guard url.path.contains("/api/v3/texts/") else { throw TorahError.malformedResponse }
            if let version = URLComponents(url: url, resolvingAgainstBaseURL: false)?.queryItems?.first(where: { $0.name == "version" })?.value {
                versions.append(version)
            }
            object = ["ref": "Genesis 1:1", "sectionRef": "Genesis 1", "indexTitle": "Genesis",
                "heRef": "בראשית א׳:א׳", "versions": [["versionTitle": edition, "language": "he",
                "languageFamilyName": "hebrew", "license": "Fixture license", "direction": "rtl",
                "text": "טקסט בדיקה"]]]
        }
        return (try JSONSerialization.data(withJSONObject: object),
            try #require(HTTPURLResponse(url: url, statusCode: 200, httpVersion: "HTTP/1.1", headerFields: nil)))
    }
}
