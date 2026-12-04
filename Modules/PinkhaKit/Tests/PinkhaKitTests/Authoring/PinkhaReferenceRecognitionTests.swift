import XCTest
@testable import PinkhaKit
#if canImport(FoundationNetworking)
import FoundationNetworking
#endif

final class PinkhaReferenceRecognitionTests: XCTestCase {
    func testCapturedLiveSefariaResponsesUseExactNativeRanges() throws {
        // Raw public-only HTTP receipts from 2026-12-03. This verifies the production decoder,
        // not a native app run or a claim that a mocked service recognized these references.
        let url = try XCTUnwrap(Bundle.module.url(forResource: "PinkhaAuthoringFindRefsPublic20261203", withExtension: "json"))
        let receipts = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [[String: Any]])
        XCTAssertEqual(receipts.count, 2)
        var recognized = 0
        for receipt in receipts {
            XCTAssertEqual(receipt["status"] as? String, "SERVICE_SUCCEEDED")
            let text = try XCTUnwrap(receipt["text"] as? String)
            let responses = try XCTUnwrap(receipt["responses"] as? [[String: Any]])
            let last = try XCTUnwrap(responses.last?["body"] as? [String: Any])
            let result = try XCTUnwrap(last["result"] as? [String: Any])
            let candidates = try PinkhaReferenceRecognitionService.decode(result, selectedText: text)
            recognized += candidates.count
            for candidate in candidates {
                let range = try XCTUnwrap(Range(candidate.utf16Range, in: text))
                XCTAssertEqual(String(text[range]), candidate.citation)
                XCTAssertFalse(candidate.canonicalReference.isEmpty)
            }
        }
        XCTAssertEqual(recognized, 24)
    }

    func testNoConsentCannotContactService() async throws {
        let transport = RecordingRecognitionTransport(replies: [])
        let service = PinkhaReferenceRecognitionService(transport: transport)
        do { _ = try await service.recognize(selection("ברכות כז ע״ב")); XCTFail("An explicit selection consent is mandatory") }
        catch { XCTAssertEqual(error as? PinkhaRecognitionError, .consentRequired) }
        let count = await transport.count
        XCTAssertEqual(count, 0)
    }

    func testConsentIsBoundToSelectionRevisionAndText() async throws {
        let original = selection("Berakhot 27b")
        let changed = PinkhaReferenceSelection(spaceID: "s", objectID: "o", blockID: "b", revision: "new", text: original.text)
        let transport = RecordingRecognitionTransport(replies: [])
        let service = PinkhaReferenceRecognitionService(transport: transport)
        do { _ = try await service.recognize(changed, consent: .userApproved(original)); XCTFail("Stale consent must fail") }
        catch { XCTAssertEqual(error as? PinkhaRecognitionError, .consentRequired) }
        let count = await transport.count
        XCTAssertEqual(count, 0)
    }

    func testCanonicalUnicodeEquivalenceCannotReuseConsentOrCachedOffsets() async throws {
        let nfc = "\u{00e9}"
        let nfd = "e\u{0301}"
        let original = PinkhaReferenceSelection(spaceID: nfc, objectID: nfc, blockID: nfc,
                                               revision: nfc, text: nfc + " Genesis 1:1")
        let changed = PinkhaReferenceSelection(spaceID: nfc, objectID: nfc, blockID: nfc,
                                              revision: nfc, text: nfd + " Genesis 1:1")
        XCTAssertEqual(original.text, changed.text, "Swift considers NFC and NFD canonically equivalent")
        XCTAssertNotEqual(original.text.utf16.count, changed.text.utf16.count)
        let variants = [
            PinkhaReferenceSelection(spaceID: nfd, objectID: nfc, blockID: nfc, revision: nfc, text: original.text),
            PinkhaReferenceSelection(spaceID: nfc, objectID: nfd, blockID: nfc, revision: nfc, text: original.text),
            PinkhaReferenceSelection(spaceID: nfc, objectID: nfc, blockID: nfd, revision: nfc, text: original.text),
            PinkhaReferenceSelection(spaceID: nfc, objectID: nfc, blockID: nfc, revision: nfd, text: original.text),
            changed
        ]
        XCTAssertEqual(Set([original] + variants).count, 6, "Each identity and text field is byte-exact")
        let transport = RecordingRecognitionTransport(replies: [
            (200, response(citation: "Genesis 1:1", start: 2, end: 13, refs: ["Genesis 1:1"])),
            (200, response(citation: "Genesis 1:1", start: 3, end: 14, refs: ["Genesis 1:1"]))
        ])
        let service = PinkhaReferenceRecognitionService(transport: transport)
        let consent = PinkhaReferenceConsent.userApproved(original)
        let first = try await service.recognize(original, consent: consent)
        XCTAssertEqual(first.first?.utf16Range.location, 2)
        for variant in variants {
            do {
                _ = try await service.recognize(variant, consent: consent)
                XCTFail("A changed byte sequence must never reuse consent, even if Swift considers its text equal")
            } catch { XCTAssertEqual(error as? PinkhaRecognitionError, .consentRequired) }
        }
        let countBeforeNewConsent = await transport.count
        XCTAssertEqual(countBeforeNewConsent, 1)
        let second = try await service.recognize(changed, consent: .userApproved(changed))
        XCTAssertEqual(second.first?.utf16Range.location, 3, "New consent must not reuse the NFC cache's UTF-16 offset")
        let countAfterNewConsent = await transport.count
        XCTAssertEqual(countAfterNewConsent, 2)
    }

    func testOversizedSelectionNeverUploads() async throws {
        let value = selection(String(repeating: "x", count: 2_049))
        let transport = RecordingRecognitionTransport(replies: [])
        do { _ = try await PinkhaReferenceRecognitionService(transport: transport).recognize(value, consent: .userApproved(value)); XCTFail() }
        catch { XCTAssertEqual(error as? PinkhaRecognitionError, .excerptTooLong) }
        let count = await transport.count
        XCTAssertEqual(count, 0)
    }

    func testAsyncPollingUsesMinimalExcerptAndCache() async throws {
        let value = selection("See Berakhot 27b.")
        let transport = RecordingRecognitionTransport(replies: [
            (202, ["task_id": "t-1"]),
            (200, ["task_id": "t-1", "state": "PENDING", "ready": false]),
            (200, ["task_id": "t-1", "state": "SUCCESS", "ready": true, "result": response(citation: "Berakhot 27b", start: 4, end: 16, refs: ["Berakhot 27b"])])
        ])
        let service = PinkhaReferenceRecognitionService(transport: transport, pollDelay: .milliseconds(50))
        let consent = PinkhaReferenceConsent.userApproved(value)
        let first = try await service.recognize(value, consent: consent)
        let second = try await service.recognize(value, consent: consent)
        XCTAssertEqual(first, second)
        XCTAssertEqual(first.first?.canonicalReference, "Berakhot 27b")
        let requests = await transport.requests
        XCTAssertEqual(requests.count, 3)
        let body = try XCTUnwrap(requests[0].httpBody)
        let json = try XCTUnwrap(JSONSerialization.jsonObject(with: body) as? [String: Any])
        let text = try XCTUnwrap(json["text"] as? [String: String])
        XCTAssertEqual(text, ["title": "", "body": value.text])
        XCTAssertEqual(Set(json.keys), ["text", "lang"])
        XCTAssertEqual(requests[0].httpMethod, "POST")
        XCTAssertTrue(requests.dropFirst().allSatisfy { $0.httpMethod == "GET" })
        await service.clearEphemeralCache()
    }

    func testTwentyOnePublicReferenceStringsPreserveUnicodeOffsets() throws {
        let samples = [
            "ברכות כז ע״ב", "ברכות כז:", "בְּרָכוֹת כז ע״א", "משנה אבות א:א", "אבות פרק ב משנה א",
            "ירושלמי ברכות א:א", "בראשית א:א", "שמות כ:ב", "ויקרא יט:יח", "דברים ו:ד", "תהלים כג:א",
            "ישעיהו א:א", "רמב״ם הל׳ תפילה פ״א ה״ו", "משנה תורה, הלכות שבת א:א", "שולחן ערוך אורח חיים א:א",
            "Berakhot 27b", "Genesis 1:1", "Mishnah Avot 1:1", "Jerusalem Talmud Berakhot 1:1",
            "Mishneh Torah, Prayer and the Priestly Blessing 1:6", "Shulchan Arukh, Orach Chayim 1:1"
        ]
        for citation in samples {
            let prefix = "📖 עיון: "
            let text = prefix + citation + " – סוף"
            let start = prefix.unicodeScalars.count
            let found = PinkhaReferenceRecognitionService.exactRange(text: text, citation: citation, start: start, end: start + citation.unicodeScalars.count)
            XCTAssertEqual(found, NSRange(location: prefix.utf16.count, length: citation.utf16.count), citation)
        }
    }

    func testAmbiguousReferencesRequireSeparateCandidatesAndRejectBadOffsets() throws {
        let parsed = try PinkhaReferenceRecognitionService.decode(response(citation: "שם", start: 0, end: 2, refs: ["Berakhot 2a", "Shabbat 2a"]), selectedText: "שם")
        XCTAssertEqual(parsed.count, 2)
        XCTAssertTrue(parsed.allSatisfy(\.isAmbiguous))
        XCTAssertThrowsError(try PinkhaReferenceRecognitionService.decode(response(citation: "wrong", start: 0, end: 2, refs: ["Berakhot 2a"]), selectedText: "שם"))
        XCTAssertNil(PinkhaReferenceRecognitionService.exactRange(text: "😀abc", citation: "abc", start: -1, end: 3))
    }

    func testReturnedCitationMustMatchExactUnicodeBytesForBothOffsetEncodings() throws {
        // Canonical equality must not accept a service-normalized citation as
        // the exact original run. Hebrew presentation forms also differ in length.
        let pairs = [("\u{00e9}", "e\u{0301}"), ("\u{fb2a}", "\u{05e9}\u{05c1}")]
        for (composed, decomposed) in pairs {
            XCTAssertEqual(composed, decomposed)
            XCTAssertNotEqual(composed.utf16.count, decomposed.utf16.count)
            for (original, normalized) in [(composed, decomposed), (decomposed, composed)] {
                let prefix = "📖 "
                let text = prefix + original
                let expected = NSRange(location: prefix.utf16.count, length: original.utf16.count)
                let offsets = [
                    (prefix.unicodeScalars.count, text.unicodeScalars.count),
                    (prefix.utf16.count, text.utf16.count)
                ]
                for (start, end) in offsets {
                    XCTAssertEqual(PinkhaReferenceRecognitionService.exactRange(text: text,
                        citation: original, start: start, end: end), expected)
                    XCTAssertNil(PinkhaReferenceRecognitionService.exactRange(text: text,
                        citation: normalized, start: start, end: end))
                    XCTAssertThrowsError(try PinkhaReferenceRecognitionService.decode(
                        response(citation: normalized, start: start, end: end, refs: ["Genesis 1:1"]),
                        selectedText: text))
                }
            }
        }
    }

    func testLateCancellationCannotReturnOrCacheResult() async throws {
        let transport = RecordingRecognitionTransport(replies: [(202, ["task_id": "t-2"])] )
        let value = selection("Genesis 1:1")
        let service = PinkhaReferenceRecognitionService(transport: transport, pollDelay: .seconds(1))
        let task = Task { try await service.recognize(value, consent: .userApproved(value)) }
        while await transport.count == 0 { await Task.yield() }
        task.cancel()
        do { _ = try await task.value; XCTFail("Cancelled recognition cannot return links") }
        catch { XCTAssertTrue(error is CancellationError) }
        let count = await transport.count
        XCTAssertEqual(count, 1)
    }

    func testRemoteFailureIsNotAnEmptySuccessfulRecognition() async throws {
        let value = selection("Genesis 1:1")
        let transport = RecordingRecognitionTransport(replies: [(202, ["task_id": "t-3"]), (200, ["state": "FAILURE", "ready": true, "error": "backend failure"])])
        do { _ = try await PinkhaReferenceRecognitionService(transport: transport, pollDelay: .milliseconds(50)).recognize(value, consent: .userApproved(value)); XCTFail() }
        catch { XCTAssertEqual(error as? PinkhaRecognitionError, .serviceFailure) }
    }

    private func selection(_ text: String) -> PinkhaReferenceSelection {
        .init(spaceID: "s", objectID: "o", blockID: "b", revision: "r1", text: text)
    }

    private func response(citation: String, start: Int, end: Int, refs: [String]) -> [String: Any] {
        ["body": ["results": [["startChar": start, "endChar": end, "text": citation, "refs": refs, "linkFailed": false]], "refData": [:]]]
    }
}

private actor RecordingRecognitionTransport: TorahHTTPTransport {
    private var replies: [(Int, Data)]
    private(set) var requests: [URLRequest] = []
    var count: Int { requests.count }
    init(replies: [(Int, [String: Any])]) {
        self.replies = replies.map { ($0.0, try! JSONSerialization.data(withJSONObject: $0.1)) }
    }
    func data(for request: URLRequest) async throws -> (Data, HTTPURLResponse) {
        requests.append(request)
        guard !replies.isEmpty else { throw URLError(.badServerResponse) }
        let response = replies.removeFirst()
        return (response.1, HTTPURLResponse(url: request.url!, statusCode: response.0, httpVersion: nil, headerFields: nil)!)
    }
}
