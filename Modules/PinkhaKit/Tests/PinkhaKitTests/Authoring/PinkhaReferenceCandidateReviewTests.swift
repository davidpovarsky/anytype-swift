import XCTest
@testable import PinkhaKit

final class PinkhaReferenceCandidateReviewTests: XCTestCase {
    func testCapturedPublicResponsesKeepEveryOriginalCandidateAndOccurrence() throws {
        let url = try XCTUnwrap(Bundle.module.url(forResource: "PinkhaAuthoringFindRefsPublic20261203", withExtension: "json"))
        let receipts = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [[String: Any]])
        var total = 0
        for receipt in receipts {
            let text = try XCTUnwrap(receipt["text"] as? String)
            let responses = try XCTUnwrap(receipt["responses"] as? [[String: Any]])
            let last = try XCTUnwrap(responses.last?["body"] as? [String: Any])
            let result = try XCTUnwrap(last["result"] as? [String: Any])
            let candidates = try PinkhaReferenceRecognitionService.decode(result, selectedText: text)
            var review = PinkhaReferenceCandidateReview(selectedText: text, candidates: candidates)
            XCTAssertEqual(review.rejectedCandidateCount, 0)
            XCTAssertEqual(Set(review.occurrences.flatMap(\.candidates).map(\.id)), Set(candidates.map(\.id)))
            XCTAssertEqual(review.occurrences.map(\.ordinal), (0..<review.occurrences.count).map { $0 + 1 })
            var previous = -1
            for occurrence in review.occurrences {
                XCTAssertGreaterThanOrEqual(occurrence.utf16Range.location, previous)
                previous = occurrence.utf16Range.location
                XCTAssertTrue(review.focus(occurrence.id))
                try assertExactPreview(review, text: text)
                for candidate in occurrence.candidates {
                    XCTAssertEqual(candidate.utf16Range, occurrence.utf16Range)
                    XCTAssertEqual(Data(candidate.citation.utf8), Data(occurrence.citation.utf8))
                }
            }
            total += review.occurrences.flatMap(\.candidates).count
        }
        // These are the original captured public responses, not a new HTTP/UI observation.
        XCTAssertEqual(total, 24)
    }

    func testRepeatedMentionsAndByteDistinctAlternativesRemainSeparate() throws {
        let text = "שם; שם"
        let first = NSRange(location: 0, length: 2), second = NSRange(location: 4, length: 2)
        let a = candidate("שם", range: first, reference: "Commentary \u{00e9} 1:1", ambiguous: true)
        let b = candidate("שם", range: first, reference: "Commentary e\u{0301} 1:1", ambiguous: true)
        let later = candidate("שם", range: second, reference: a.canonicalReference)
        let review = PinkhaReferenceCandidateReview(selectedText: text, candidates: [later, b, a, b])
        XCTAssertEqual(review.occurrences.count, 2)
        XCTAssertEqual(review.occurrences.map(\.utf16Range), [first, second])
        XCTAssertEqual(review.occurrences[0].candidates.map(\.id), [b.id, a.id])
        XCTAssertEqual(review.occurrences[1].candidates.map(\.id), [later.id])
        XCTAssertNotEqual(a.id, b.id)
        XCTAssertEqual(Data(review.occurrences[0].candidates[0].canonicalReference.utf8), Data(b.canonicalReference.utf8))
        XCTAssertEqual(review.rejectedCandidateCount, 0)
    }

    func testDismissRestoreAndFocusDoNotMutateOriginalCandidates() throws {
        let text = "a b c"
        let candidates = [0, 2, 4].map {
            candidate(String(text[text.index(text.startIndex, offsetBy: $0)]),
                      range: NSRange(location: $0, length: 1), reference: "Genesis 1:\($0 + 1)")
        }
        var review = PinkhaReferenceCandidateReview(selectedText: text, candidates: candidates)
        let ids = review.occurrences.map(\.id)
        XCTAssertEqual(review.focusedOccurrenceID, ids[0])
        XCTAssertTrue(review.focusNext())
        XCTAssertEqual(review.focusedOccurrenceID, ids[1])
        XCTAssertTrue(review.dismiss(ids[1]))
        XCTAssertEqual(review.focusedOccurrenceID, ids[2])
        XCTAssertFalse(review.dismiss(ids[1]))
        XCTAssertFalse(review.focus(ids[1]))
        XCTAssertFalse(review.focus("missing"))
        XCTAssertTrue(review.focusNext())
        XCTAssertEqual(review.focusedOccurrenceID, ids[0])
        XCTAssertTrue(review.dismiss(ids[0]))
        XCTAssertTrue(review.dismiss(ids[2]))
        XCTAssertTrue(review.visibleOccurrences.isEmpty)
        XCTAssertNil(review.preview)
        XCTAssertFalse(review.focusNext())
        XCTAssertEqual(review.dismissedOccurrenceCount, 3)
        review.restoreDismissed()
        XCTAssertEqual(review.visibleOccurrences.map(\.id), ids)
        XCTAssertEqual(review.focusedOccurrenceID, ids[0])
        XCTAssertEqual(review.occurrences.flatMap(\.candidates), candidates)
        XCTAssertEqual(review.dismissedOccurrenceCount, 0)
        XCTAssertTrue(review.focus(nil))
        XCTAssertNil(review.preview)
        try assertExactPreviewAfterNext(&review, text: text)
    }

    func testScalarSpanPreviewPreservesWholeGraphemesAndOriginalOffsets() throws {
        let pairs = [("e\u{0301}", "e"), ("ש\u{05c1}\u{05b8}", "ש"),
                     ("👩‍👩‍👧‍👦", "👩"), ("🇮🇱", "🇮")]
        let prefix = "אב \u{2067}"
        for (cluster, citation) in pairs {
            let text = prefix + cluster + "\u{2069} סוף"
            let range = NSRange(location: prefix.utf16.count, length: citation.utf16.count)
            let original = candidate(citation, range: range)
            let review = PinkhaReferenceCandidateReview(selectedText: text, candidates: [original])
            XCTAssertEqual(review.rejectedCandidateCount, 0)
            XCTAssertEqual(review.occurrences.first?.utf16Range, range)
            XCTAssertEqual(review.occurrences.first?.candidates.first?.utf16Range, range)
            let preview = try XCTUnwrap(review.preview)
            XCTAssertEqual(Data(preview.highlighted.utf8), Data(cluster.utf8))
            XCTAssertEqual(preview.utf16Range, NSRange(location: prefix.utf16.count, length: cluster.utf16.count))
            try assertExactPreview(review, text: text)
        }
    }

    func testMalformedRangesAndNormalizedCitationCannotBecomeReviewActions() throws {
        let text = "📖 e\u{0301}"
        let validRange = NSRange(location: 3, length: 2)
        let valid = candidate("e\u{0301}", range: validRange)
        let invalid = [
            candidate("x", range: NSRange(location: -1, length: 1)),
            candidate("x", range: NSRange(location: 0, length: -1)),
            candidate("x", range: NSRange(location: NSNotFound, length: 1)),
            candidate("x", range: NSRange(location: 1, length: Int.max)),
            candidate("", range: NSRange(location: 0, length: 0)),
            candidate("x", range: NSRange(location: 6, length: 1)),
            candidate("\u{fffd}", range: NSRange(location: 1, length: 1)),
            candidate("\u{00e9}", range: validRange),
            candidate("wrong", range: validRange)
        ]
        let review = PinkhaReferenceCandidateReview(selectedText: text, candidates: invalid + [valid])
        XCTAssertEqual(review.rejectedCandidateCount, invalid.count)
        XCTAssertEqual(review.occurrences.flatMap(\.candidates), [valid])
        try assertExactPreview(review, text: text)
    }

    func testOverlappingOccurrencesKeepIndependentOriginalRanges() throws {
        let text = "Genesis 1:1 and more"
        let outer = candidate("Genesis 1:1", range: NSRange(location: 0, length: 11))
        let inner = candidate("1:1", range: NSRange(location: 8, length: 3), reference: "Exodus 1:1", ambiguous: true)
        var review = PinkhaReferenceCandidateReview(selectedText: text, candidates: [inner, outer])
        XCTAssertEqual(review.occurrences.count, 2)
        let ids = review.occurrences.map(\.id)
        XCTAssertEqual(review.preview?.highlighted, outer.citation)
        XCTAssertTrue(review.focus(ids[1]))
        XCTAssertEqual(review.preview?.highlighted, inner.citation)
        XCTAssertTrue(review.dismiss(ids[0]))
        XCTAssertEqual(review.focusedOccurrenceID, ids[1])
        XCTAssertEqual(review.occurrences.map(\.utf16Range), [outer.utf16Range, inner.utf16Range])
        try assertExactPreview(review, text: text)
    }

    func testNewReviewAndEmptyResultDoNotReuseDismissalOrHighlight() throws {
        let original = candidate("שם", range: NSRange(location: 0, length: 2))
        var old = PinkhaReferenceCandidateReview(selectedText: "שם", candidates: [original])
        XCTAssertTrue(old.dismiss(try XCTUnwrap(old.occurrences.first?.id)))
        let next = PinkhaReferenceCandidateReview(selectedText: "שם נוסף", candidates: [original])
        XCTAssertEqual(next.dismissedOccurrenceCount, 0)
        XCTAssertEqual(next.preview?.after, " נוסף")
        try assertExactPreview(next, text: "שם נוסף")
        var empty = PinkhaReferenceCandidateReview(selectedText: "ללא מקור", candidates: [])
        XCTAssertTrue(empty.visibleOccurrences.isEmpty)
        XCTAssertNil(empty.focusedOccurrenceID)
        XCTAssertNil(empty.preview)
        XCTAssertFalse(empty.focusNext())
        XCTAssertFalse(empty.dismiss(original.id))
        XCTAssertFalse(empty.focus(original.id))
        empty.restoreDismissed()
        XCTAssertNil(empty.preview)
    }

    private func candidate(_ citation: String, range: NSRange, reference: String = "Genesis 1:1",
                           ambiguous: Bool = false) -> PinkhaReferenceCandidate {
        .init(citation: citation, canonicalReference: reference, hebrewReference: nil,
              utf16Range: range, isAmbiguous: ambiguous)
    }

    private func assertExactPreview(_ review: PinkhaReferenceCandidateReview, text: String,
                                    file: StaticString = #filePath, line: UInt = #line) throws {
        let preview = try XCTUnwrap(review.preview, file: file, line: line)
        XCTAssertEqual(Data((preview.before + preview.highlighted + preview.after).utf8),
                       Data(text.utf8), file: file, line: line)
        let range = try XCTUnwrap(Range(preview.utf16Range, in: text), file: file, line: line)
        let boundaries = Set(Array(text.indices) + [text.endIndex])
        XCTAssertTrue(boundaries.contains(range.lowerBound), file: file, line: line)
        XCTAssertTrue(boundaries.contains(range.upperBound), file: file, line: line)
    }

    private func assertExactPreviewAfterNext(_ review: inout PinkhaReferenceCandidateReview, text: String) throws {
        XCTAssertTrue(review.focusNext())
        try assertExactPreview(review, text: text)
    }
}
