import XCTest
@testable import PinkhaKit
import TorahInspectorCore

final class PinkhaResearchBoardProjectionTests: XCTestCase {
    private func source(_ ref: String, hebrew: String = "", english: String? = nil,
                        group: String = "", excerpt: String? = nil) throws -> PinkhaCollectedSource {
        let association = TorahAssociationItem(id: ref, kind: .ref, role: .context, providerID: "sefaria",
            externalID: ref, canonicalKey: ref, labelHe: hebrew, labelEn: english)
        let transfer = excerpt.map {
            TorahSourceTransfer(providerID: "sefaria", canonicalRef: ref, hebrewRef: hebrew,
                text: $0, versionTitle: "Collected edition", license: "CC-BY", direction: "rtl")
        }
        return try PinkhaCollectedSource(association: association, excerpt: transfer,
            permitsExcerptRetention: transfer != nil, group: group)
    }

    private func question(_ text: String, resolution: String = "",
                          space: String = "space", state: PinkhaQuestionState = .open) throws -> PinkhaOpenQuestion {
        try .init(spaceID: space, objectID: "document", blockID: "native-block",
                  text: text, state: state, resolution: resolution)
    }

    private func document(_ id: String, title: String, snippet: String? = nil,
                          space: String = "space", reference: String = "Genesis 1:1") -> TorahRelatedDocument {
        .init(id: id, spaceID: space, objectID: "object-\(id)", title: title, snippet: snippet,
              sourceReference: reference, blockID: "block-\(id)", iconEmoji: "📖",
              updatedAt: Date(timeIntervalSince1970: 1_700_000_000), canUnlink: false)
    }

    func testSearchFiltersAllThreeCardTypesUsingEveryTermAcrossDisplayedFields() throws {
        let matchingSource = try source("Genesis 1:1", english: "TORAH study", group: "מחקר")
        let incompleteSource = try source("Exodus 1:1", english: "Torah only")
        let matchingQuestion = try question("Torah", resolution: "מחקר בתשובה")
        let incompleteQuestion = try question("מחקר ללא ההתאמה השנייה")
        let matchingDocument = document("match", title: "tOrAh", snippet: "מחקר במסמך")
        let incompleteDocument = document("partial", title: "Torah")
        let snapshot = TorahRelatedDocumentsSnapshot(documents: [incompleteDocument, matchingDocument],
            coverage: .indexedTargetsOnly, limitations: [.indexFreshnessUnverified])
        let board = PinkhaResearchBoardProjection(spaceID: "space",
            sources: [incompleteSource, matchingSource], questions: [incompleteQuestion, matchingQuestion],
            related: snapshot, query: "  torah \n מחקר  ")

        XCTAssertEqual(board.sources, [matchingSource])
        XCTAssertEqual(board.questions, [matchingQuestion])
        XCTAssertEqual(board.documents, [matchingDocument])
        XCTAssertEqual(board.coverage, .indexedTargetsOnly)
        XCTAssertEqual(board.limitations, [.indexFreshnessUnverified])
        XCTAssertEqual(snapshot.documents, [incompleteDocument, matchingDocument])
    }

    func testHebrewDiacriticSearchIncludesRetainedExcerptWithoutRewritingIt() throws {
        let collected = try source("Genesis 1:1", hebrew: "בְּרֵאשִׁית", excerpt: "דִּבְרֵי תּוֹרָה")
        let openQuestion = try question("בְּרֵאשִׁית", resolution: "דִּבְרֵי תּוֹרָה")
        let linked = document("hebrew", title: "בְּרֵאשִׁית", snippet: "דִּבְרֵי תּוֹרָה")
        let board = PinkhaResearchBoardProjection(spaceID: "space", sources: [collected],
            questions: [openQuestion],
            related: .init(documents: [linked], coverage: .spaceWide), query: "בראשית תורה")

        XCTAssertEqual(board.sources, [collected])
        XCTAssertEqual(board.sources.first?.excerpt?.text, "דִּבְרֵי תּוֹרָה")
        XCTAssertEqual(board.sources.first?.excerpt?.license, "CC-BY")
        XCTAssertEqual(board.questions, [openQuestion])
        XCTAssertEqual(board.documents, [linked])
        XCTAssertEqual(board.documents.first?.snippet, "דִּבְרֵי תּוֹרָה")
    }

    func testSearchPreservesCurrentSpaceQuestionStateAndOriginalDocumentMetadata() throws {
        let localOpen = try question("target", space: "space")
        let localResolved = try question("target", space: "space", state: .resolved)
        let foreignQuestion = try question("target", space: "other")
        let local = document("same-id", title: "target", snippet: "original")
        let foreign = document("same-id", title: "target private", space: "other")
        let laterDuplicate = document("same-id", title: "target replacement")
        let snapshot = TorahRelatedDocumentsSnapshot(documents: [foreign, local, laterDuplicate],
            coverage: .currentDocumentOnly, limitations: [.resultLimitReached, .staleCandidates])
        let board = PinkhaResearchBoardProjection(spaceID: "space", sources: [],
            questions: [foreignQuestion, localResolved, localOpen], related: snapshot,
            query: "target", includesResolved: false)

        XCTAssertEqual(board.questions, [localOpen])
        XCTAssertEqual(board.documents, [local])
        XCTAssertEqual(board.documents.first?.objectID, local.objectID)
        XCTAssertEqual(board.documents.first?.blockID, local.blockID)
        XCTAssertEqual(board.documents.first?.canUnlink, false)
        XCTAssertEqual(board.coverage, .currentDocumentOnly)
        XCTAssertEqual(board.limitations, [.resultLimitReached, .staleCandidates])

        let includingResolved = PinkhaResearchBoardProjection(spaceID: "space", sources: [],
            questions: [localResolved, localOpen], related: snapshot, query: "target", includesResolved: true)
        XCTAssertEqual(includingResolved.questions, [localResolved, localOpen])
    }

    func testTopicChoicesAndBacklinkSelectionSurviveDocumentOnlySearch() throws {
        let outside = try source("Exodus 1:1", english: "Outside", group: "other")
        let firstInTopic = try source("Genesis 1:2", english: "Second verse", group: "topic")
        let secondInTopic = try source("Genesis 1:1", english: "First verse", group: "topic")
        let linked = document("essay", title: "A uniquely named essay")
        let board = PinkhaResearchBoardProjection(spaceID: "space",
            sources: [outside, firstInTopic, secondInTopic], questions: [],
            related: .init(documents: [linked], coverage: .indexedDocumentsOnly),
            query: "uniquely essay", group: "topic")

        XCTAssertTrue(board.sources.isEmpty)
        XCTAssertEqual(board.documents, [linked])
        XCTAssertEqual(board.topicSources, [firstInTopic, secondInTopic])
        func active(_ id: UUID?) -> PinkhaCollectedSource? {
            PinkhaResearchBoardProjection.activeSource(preferredID: id, inTopic: "topic",
                from: [outside, firstInTopic, secondInTopic])
        }
        XCTAssertEqual(active(secondInTopic.id), secondInTopic)
        XCTAssertEqual(active(outside.id), firstInTopic)
        XCTAssertEqual(active(nil), firstInTopic)

        let missingTopic = PinkhaResearchBoardProjection(spaceID: "space",
            sources: [outside, firstInTopic], questions: [], related: nil, group: "missing")
        XCTAssertTrue(missingTopic.topicSources.isEmpty)
        XCTAssertNil(PinkhaResearchBoardProjection.activeSource(preferredID: outside.id,
            inTopic: "missing", from: [outside, firstInTopic]))
    }

    func testLinkedDocumentsHaveStableNaturalOrderWithoutLosingOriginalIDs() {
        let later = document("ten", title: "Note 10")
        let secondZ = document("z", title: "note 2")
        let secondA = document("a", title: "NOTE 2")
        func project(_ documents: [TorahRelatedDocument]) -> PinkhaResearchBoardProjection {
            .init(spaceID: "space", sources: [], questions: [],
                  related: .init(documents: documents, coverage: .spaceWide))
        }
        let first = project([later, secondZ, secondA])
        let reordered = project([secondA, later, secondZ])
        XCTAssertEqual(first.documents, [secondA, secondZ, later])
        XCTAssertEqual(reordered.documents, first.documents)
        XCTAssertEqual(first.documents.map(\.id), ["a", "z", "ten"])
    }

    func testWhitespaceQueryKeepsBasketOrderDistinctCapturesAndDefaultQuestionVisibility() throws {
        let secondCapture = try source("Genesis 1:1", hebrew: "מקור", excerpt: "נוסח ב")
        let firstCapture = try source("Genesis 1:1", hebrew: "מקור", excerpt: "נוסח א")
        let resolved = try question("שאלה שנפתרה", state: .resolved)
        let open = try question("שאלה פתוחה")
        let board = PinkhaResearchBoardProjection(spaceID: "space",
            sources: [secondCapture, firstCapture], questions: [resolved, open],
            related: nil, query: " \t\n ")

        XCTAssertEqual(board.sources, [secondCapture, firstCapture])
        XCTAssertEqual(board.sources.map(\.id), [secondCapture.id, firstCapture.id])
        XCTAssertEqual(board.questions, [resolved, open])
        XCTAssertNil(board.coverage)
        XCTAssertTrue(board.limitations.isEmpty)
        XCTAssertTrue(board.documents.isEmpty)
    }

    func testUnavailableBacklinksDoNotDiscardOtherSearchResultsOrInventCoverage() throws {
        let collected = try source("Genesis 1:1", english: "target")
        let open = try question("target")
        let unavailable = PinkhaResearchBoardProjection(spaceID: "space", sources: [collected],
            questions: [open], related: .unavailable, query: "target", includesResolved: false)
        XCTAssertEqual(unavailable.sources, [collected])
        XCTAssertEqual(unavailable.questions, [open])
        XCTAssertTrue(unavailable.documents.isEmpty)
        XCTAssertEqual(unavailable.coverage, .currentDocumentOnly)
        XCTAssertEqual(unavailable.limitations, [])

        let notLoaded = PinkhaResearchBoardProjection(spaceID: "space", sources: [collected],
            questions: [open], related: nil, query: "target")
        XCTAssertEqual(notLoaded.sources, [collected])
        XCTAssertEqual(notLoaded.questions, [open])
        XCTAssertNil(notLoaded.coverage)
        XCTAssertTrue(notLoaded.documents.isEmpty)
    }
}
