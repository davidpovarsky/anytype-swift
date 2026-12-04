import Foundation
import XCTest
@testable import PinkhaKit

final class PinkhaSidebarAssociationSelectionTests: XCTestCase {
    func testCurrentCanonicalSourceTopicAndWordRemainOriginalValues() throws {
        let values = TorahAssociationKind.allCases.enumerated().map { index, kind in
            item(id: "association-\(index)", kind: kind)
        }
        for value in values {
            let selection = try PinkhaSidebarAssociationSelection(spaceID: "space", objectID: "document", item: value)
            let result = try selection.resolve(spaceID: "space", objectID: "document", items: values)
            XCTAssertEqual(result, value)
            XCTAssertEqual(result.providerPayload?.utf8.map { $0 }, value.providerPayload?.utf8.map { $0 })
            XCTAssertEqual(result.unknownFields, value.unknownFields)
        }
    }

    func testSameIDCannotRetargetChangedOriginalPayloadDuringDismissal() throws {
        let original = item()
        let selection = try PinkhaSidebarAssociationSelection(spaceID: "space", objectID: "document", item: original)
        let changes: [(inout TorahAssociationItem) -> Void] = [
            { $0.kind = .topic }, { $0.role = .sourceQuote },
            { $0.providerID = "other-provider" }, { $0.externalID = "other-record" },
            { $0.canonicalKey = "other-source" }, { $0.labelHe = "כותרת חדשה" },
            { $0.labelEn = "New title" }, { $0.rawInput = "changed query" },
            { $0.providerPayload = "{\"edition\":\"second\"}" },
            { $0.createdAt = $0.createdAt?.addingTimeInterval(0.000_001) },
            { $0.updatedAt = $0.updatedAt?.addingTimeInterval(0.000_001) },
            { $0.customMetadata?["edition"] = "second" },
            { $0.unknownFields["future"] = .object(["locator": .string("other")]) }
        ]
        for (index, change) in changes.enumerated() {
            var current = original
            change(&current)
            XCTAssertThrowsError(try selection.resolve(spaceID: "space", objectID: "document", items: [current]),
                                 "Changed original field \(index) must retire this UI selection")
        }
    }

    func testByteDistinctScopeIDsAndCanonicallyEquivalentPayloadsAreNotInterchangeable() throws {
        let composed = "\u{00E9}"
        let decomposed = "e\u{301}"
        XCTAssertEqual(composed, decomposed)
        XCTAssertNotEqual(Array(composed.utf8), Array(decomposed.utf8))
        let original = item(id: "id-" + composed)
        let selection = try PinkhaSidebarAssociationSelection(spaceID: "space-" + composed,
            objectID: "document-" + composed, item: original)
        XCTAssertThrowsError(try selection.resolve(spaceID: "space-" + decomposed,
            objectID: "document-" + composed, items: [original]))
        XCTAssertThrowsError(try selection.resolve(spaceID: "space-" + composed,
            objectID: "document-" + decomposed, items: [original]))
        var alias = original
        alias.id = "id-" + decomposed
        XCTAssertThrowsError(try selection.resolve(spaceID: "space-" + composed,
            objectID: "document-" + composed, items: [alias]))

        var labeled = item()
        labeled.labelEn = composed
        let capturedLabel = try PinkhaSidebarAssociationSelection(spaceID: "space", objectID: "document", item: labeled)
        var changedLabel = labeled
        changedLabel.labelEn = decomposed
        XCTAssertEqual(labeled, changedLabel)
        XCTAssertThrowsError(try capturedLabel.resolve(spaceID: "space", objectID: "document", items: [changedLabel]))
    }

    func testReorderingSurvivesButRemovalAmbiguityAndDifferentDocumentRetireSelection() throws {
        let selected = item()
        let other = item(id: "other", kind: .topic)
        let selection = try PinkhaSidebarAssociationSelection(spaceID: "space", objectID: "document", item: selected)
        XCTAssertEqual(try selection.resolve(spaceID: "space", objectID: "document", items: [other, selected]), selected)
        XCTAssertEqual(try selection.resolve(spaceID: "space", objectID: "document", items: [selected, other]), selected)
        XCTAssertThrowsError(try selection.resolve(spaceID: "space", objectID: "document", items: [other]))
        XCTAssertThrowsError(try selection.resolve(spaceID: "space", objectID: "document", items: [selected, selected])) {
            XCTAssertEqual($0 as? PinkhaSidebarAssociationSelection.Failure, .ambiguousSelection)
        }
        XCTAssertThrowsError(try selection.resolve(spaceID: "other-space", objectID: "document", items: [selected]))
        XCTAssertThrowsError(try selection.resolve(spaceID: "space", objectID: "other-document", items: [selected]))
    }

    func testOnlyExistingDocumentContextItemsCanBeCaptured() throws {
        XCTAssertThrowsError(try PinkhaSidebarAssociationSelection(spaceID: "", objectID: "document", item: item()))
        XCTAssertThrowsError(try PinkhaSidebarAssociationSelection(spaceID: "space", objectID: "", item: item()))
        XCTAssertThrowsError(try PinkhaSidebarAssociationSelection(spaceID: "space", objectID: "document", item: item(id: "")))
        var quote = item()
        quote.role = .sourceQuote
        XCTAssertThrowsError(try PinkhaSidebarAssociationSelection(spaceID: "space", objectID: "document", item: quote))
        var note = item()
        note.canonicalKey = "anytype-note:private-note"
        XCTAssertThrowsError(try PinkhaSidebarAssociationSelection(spaceID: "space", objectID: "document", item: note))
        var invalid = item()
        invalid.unknownFields["future"] = .number(.nan)
        XCTAssertThrowsError(try PinkhaSidebarAssociationSelection(spaceID: "space", objectID: "document", item: invalid))
    }

    func testSourcesFacetPreservesLegacyPreferencesWithoutPersistingAssociationContent() throws {
        let legacy = try JSONDecoder().decode(PinkhaSidebarState.self,
            from: Data(#"{"page":"document","collapsedHeadingIDs":["heading"],"lastVisitedBlockID":"block"}"#.utf8))
        XCTAssertEqual(legacy.documentFacet, .outline)
        XCTAssertEqual(legacy.collapsedHeadingIDs, ["heading"])
        var selected = legacy
        selected.documentFacet = .sources
        selected.taskScrollAnchorID = "task"
        selected.attachmentScrollAnchorID = "file"
        selected.linkScrollAnchorID = "link"
        selected.rememberFacetScrollAnchor("unrelated", facet: .sources, liveBlockIDs: ["unrelated"])
        XCTAssertEqual(selected.taskScrollAnchorID, "task")
        XCTAssertEqual(selected.attachmentScrollAnchorID, "file")
        XCTAssertEqual(selected.linkScrollAnchorID, "link")
        let data = try JSONEncoder().encode(selected)
        XCTAssertEqual(try JSONDecoder().decode(PinkhaSidebarState.self, from: data), selected)
        let fields = try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? [String: Any])
        XCTAssertEqual(fields["documentFacet"] as? String, "sources")
        XCTAssertTrue(Set(fields.keys).isSubset(of: ["page", "documentFacet", "collapsedHeadingIDs",
            "lastVisitedBlockID", "isPresented", "outlineScrollAnchorID", "taskScrollAnchorID",
            "attachmentScrollAnchorID", "linkScrollAnchorID"]))
        XCTAssertFalse(String(decoding: data, as: UTF8.self).contains("canonicalKey"))
    }

    private func item(id: String = "association", kind: TorahAssociationKind = .ref) -> TorahAssociationItem {
        .init(id: id, kind: kind, role: .context, providerID: "retained-provider", externalID: "record-1",
            canonicalKey: "source 2:3", labelHe: "מָקוֹר 😀", labelEn: "Retained source",
            rawInput: "מקור 2:3", providerPayload: "{\"edition\":\"first\",\"locator\":\"2:3\"}",
            createdAt: Date(timeIntervalSinceReferenceDate: 1_000.125),
            updatedAt: Date(timeIntervalSinceReferenceDate: 2_000.875),
            customMetadata: ["edition": "first", "selection": "מָקוֹר"],
            unknownFields: ["future": .object(["locator": .string("2:3"), "coordinates": .array([.number(2), .number(3)])])])
    }
}
