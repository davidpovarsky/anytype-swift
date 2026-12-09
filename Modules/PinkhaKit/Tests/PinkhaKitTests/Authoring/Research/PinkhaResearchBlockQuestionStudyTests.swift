import Foundation
import XCTest
import TorahInspectorCore
@testable import PinkhaKit

/// New block-consumer admission tests. These use the original DTO, full witness,
/// board filters and Study, and do not replace native/App acceptance.
final class PinkhaResearchBlockQuestionStudyTests: XCTestCase {
    private let oldSnapshot = UUID(uuidString: "03938D19-CE10-4ACB-9D21-AD3AF19C798C")!
    private let newSnapshot = UUID(uuidString: "E947FCD2-895C-4202-9C1F-2157BA445ADA")!
    private let date = Date(timeIntervalSince1970: 1_700_000_000)

    func testLocalFiltersKeepNativeOrderAcrossOpenAndResolvedQuestions() throws {
        let first = try question(text: "א", state: .resolved)
        let second = try question(text: "ב", state: .open)
        let third = try question(text: "ג", state: .resolved)
        let other = try question(block: "other")
        let value = try projection([first, other, second, third])
        XCTAssertEqual(value.filteredRows().map(\.id), [first.id, second.id, third.id])
        XCTAssertEqual(value.filteredRows(includesResolved: false).map(\.id), [second.id])
        XCTAssertEqual(value.rows.map(\.id), [first.id, second.id, third.id])
    }

    func testOriginalSearchMatchesTermsAcrossHebrewQuestionAndResolution() throws {
        let yes = try question(text: "מהו דין המלך", resolution: "צריך לעיין בתורה")
        let no = try question(text: "מהו דין המלך", resolution: "לא הוכרע")
        let value = try projection([no, yes])
        XCTAssertEqual(value.filteredRows(query: "  מלך\nתורה ").map(\.id), [yes.id])
        XCTAssertTrue(value.filteredRows(query: "מילה שאינה קיימת").isEmpty)
        XCTAssertEqual(value.filteredRows(query: " \n ").map(\.id), [no.id, yes.id])
    }

    func testKindAndStateIntersectWithoutMutatingOriginalQuestions() throws {
        let open = try question(kind: .proofToCheck)
        let resolved = try question(kind: .proofToCheck, state: .resolved)
        let other = try question(kind: .unfinishedAnswer)
        let value = try projection([resolved, other, open])
        XCTAssertEqual(value.filteredRows(includesResolved: false, kind: .proofToCheck).map(\.id), [open.id])
        XCTAssertEqual(value.filteredRows(kind: .proofToCheck).map(\.id), [resolved.id, open.id])
        XCTAssertEqual(value.rows.map(\.question), [resolved, other, open])
    }

    func testEqualTextRetainsDistinctQuestionIdentitiesAndRequestedStart() throws {
        let first = try question()
        let second = try question()
        let value = try projection([first, second])
        let request = try value.prepareStudy(startingAt: second.id)
        let state = try projection([first, second], snapshot: newSnapshot).study(for: request)
        XCTAssertEqual(state.entries.map(\.id), [first.id, second.id])
        XCTAssertEqual(state.current.id, second.id)
        XCTAssertEqual(state.snapshotID, newSnapshot)
        XCTAssertTrue(state.hasPrevious)
        XCTAssertFalse(state.hasNext)
    }

    func testEmptyResultAndHiddenOrUnknownStartingIdentityCannotLaunch() throws {
        let open = try question()
        let resolved = try question(state: .resolved)
        let value = try projection([open, resolved])
        XCTAssertThrowsError(try value.prepareStudy(query: "לא נמצא"))
        XCTAssertThrowsError(try value.prepareStudy(includesResolved: false, startingAt: resolved.id))
        XCTAssertThrowsError(try value.prepareStudy(startingAt: UUID()))
        XCTAssertThrowsError(try projection([]).prepareStudy())
    }

    func testSameObservationCannotMasqueradeAsFreshOriginalRead() throws {
        let q = try question()
        let value = try projection([q])
        let request = try value.prepareStudy()
        XCTAssertThrowsError(try value.study(for: request))
        XCTAssertNoThrow(try projection([q], snapshot: newSnapshot).study(for: request))
        XCTAssertEqual(value.snapshotID, oldSnapshot)
    }

    func testFullHiddenQuestionPayloadIsPartOfLaunchAuthority() throws {
        let visible = try question(kind: .needsStudy)
        let hidden = try question(kind: .proofToCheck, state: .resolved)
        let request = try projection([visible, hidden]).prepareStudy(includesResolved: false, kind: .needsStudy)
        var changes: [PinkhaOpenQuestion] = []
        var changed = hidden; changed.text = "נוסח אחר"; changes.append(changed)
        changed = hidden; changed.kind = .unfinishedAnswer; changes.append(changed)
        changed = hidden; changed.state = .open; changes.append(changed)
        changed = hidden; changed.resolution = "תירוץ חדש"; changes.append(changed)
        changed = hidden; changed.updatedAt = date.addingTimeInterval(1); changes.append(changed)
        changes.append(try question(id: hidden.id, kind: .proofToCheck, state: .resolved,
                                    createdAt: date.addingTimeInterval(-1)))
        changes.append(try question(id: hidden.id, kind: .proofToCheck, state: .resolved,
            anchor: PinkhaSemanticTextAnchor(spaceID: "space", objectID: "document")))
        for current in changes {
            XCTAssertThrowsError(try projection([visible, current], snapshot: newSnapshot).study(for: request))
        }
    }

    func testCanonicallyEquivalentPayloadCannotPassFullOriginalWitness() throws {
        let visible = try question()
        let hidden = try question(text: "\u{00e9}", state: .resolved, resolution: "\u{00e9}")
        let request = try projection([visible, hidden]).prepareStudy(includesResolved: false)
        var textChanged = hidden; textChanged.text = "e\u{0301}"
        var resolutionChanged = hidden; resolutionChanged.resolution = "e\u{0301}"
        XCTAssertEqual(hidden, textChanged, "Swift DTO equality is not the complete raw payload witness.")
        XCTAssertEqual(hidden, resolutionChanged)
        for changed in [textChanged, resolutionChanged] {
            XCTAssertThrowsError(try projection([visible, changed], snapshot: newSnapshot).study(for: request))
        }
    }

    func testInsertionRemovalReplacementAndReorderingCannotBorrowOldCohort() throws {
        let a = try question()
        let b = try question(state: .resolved)
        let c = try question()
        let request = try projection([a, b]).prepareStudy(includesResolved: false)
        for values in [[a, b, c], [a], [a, c], [b, a], []] {
            XCTAssertThrowsError(try projection(values, snapshot: newSnapshot).study(for: request))
        }
    }

    func testStructuralRebindingBeforeLaunchCannotOpenTheOldBlockCohort() throws {
        let q = try question()
        let request = try projection([q]).prepareStudy()
        var moved = q; moved.blockID = "native-split-destination"
        XCTAssertThrowsError(try projection([moved], snapshot: newSnapshot).study(for: request))
        let movedScope = try PinkhaResearchBlockQuestions.Scope(
            spaceID: "space", objectID: "document", blockID: moved.blockID)
        XCTAssertThrowsError(try projection([moved], snapshot: newSnapshot, scope: movedScope).study(for: request))
    }

    func testByteExactScopeCannotBeReplacedByEquivalentUnicodeOrAnotherDocument() throws {
        let composed = "\u{00e9}", decomposed = "e\u{0301}"
        let q = try question(block: composed)
        let firstScope = try PinkhaResearchBlockQuestions.Scope(spaceID: "space", objectID: "document", blockID: composed)
        let changedScope = try PinkhaResearchBlockQuestions.Scope(spaceID: "space", objectID: "document", blockID: decomposed)
        let request = try projection([q], scope: firstScope).prepareStudy()
        let changed = try question(id: q.id, block: decomposed)
        XCTAssertEqual(composed, decomposed)
        XCTAssertThrowsError(try projection([changed], snapshot: newSnapshot, scope: changedScope).study(for: request))
        let foreignScope = try PinkhaResearchBlockQuestions.Scope(spaceID: "foreign", objectID: "document", blockID: composed)
        let foreign = try question(id: q.id, space: "foreign", block: composed)
        XCTAssertThrowsError(try projection([foreign], snapshot: newSnapshot, scope: foreignScope).study(for: request))
    }

    func testCompleteFreshDocumentReadStillRejectsForeignDuplicateAndMalformedRows() throws {
        let q = try question()
        let other = try question(block: "other")
        let request = try projection([q, other]).prepareStudy()
        XCTAssertThrowsError(try projection([q, other, other], snapshot: newSnapshot).study(for: request))
        let foreign = try question(object: "foreign", block: "other")
        XCTAssertThrowsError(try projection([q, foreign], snapshot: newSnapshot).study(for: request))
        var malformed = other; malformed.blockID = ""
        XCTAssertThrowsError(try projection([q, malformed], snapshot: newSnapshot).study(for: request))
    }

    func testUnrelatedBlockChangesDoNotChangeTheCapturedBlockWorkingSet() throws {
        let q = try question()
        let other = try question(block: "other")
        let request = try projection([q, other]).prepareStudy()
        var changed = other; changed.text = "עדכון בבלוק אחר"
        let state = try projection([changed, q], snapshot: newSnapshot).study(for: request)
        XCTAssertEqual(state.entries.map(\.id), [q.id])
        XCTAssertEqual(state.current.question, q)
    }

    func testOriginalStudyKeepsCapturedMembershipOnRefreshAndMarksMissingRows() throws {
        let first = try question()
        let second = try question(state: .resolved)
        let hidden = try question(kind: .proofToCheck)
        let request = try projection([first, hidden, second]).prepareStudy(kind: .needsStudy)
        var state = try projection([first, hidden, second], snapshot: newSnapshot).study(for: request)
        var changed = first; changed.resolution = "תירוץ שנשמר"
        let added = try question()
        let refresh = try XCTUnwrap(state.beginRefresh())
        XCTAssertTrue(try state.complete(refresh, questions: [added, changed, hidden], snapshotID: UUID(),
                                         spaceID: "space", objectID: "document"))
        XCTAssertEqual(state.entries.map(\.id), [first.id, second.id])
        XCTAssertEqual(state.entries[0].question.resolution, changed.resolution)
        XCTAssertTrue(state.entries[1].isMissing)
        XCTAssertEqual(state.missingCount, 1)
    }

    func testOriginalNavigationUsesAdmittedFullQuestionsAndNoNewReaderState() throws {
        let first = try question()
        let second = try question(state: .resolved, resolution: "תירוץ מלא")
        let request = try projection([first, second]).prepareStudy()
        var state = try projection([first, second], snapshot: newSnapshot).study(for: request)
        let next = try XCTUnwrap(state.begin(.next))
        try next.validate(questions: [first, second], spaceID: "space", objectID: "document")
        XCTAssertTrue(state.accept(next))
        XCTAssertEqual(state.current.question, second)
        let index = try XCTUnwrap(state.beginNavigationIndex())
        let selection = try XCTUnwrap(state.beginSelection(first.id, from: index))
        try selection.validate(questions: [first, second], spaceID: "space", objectID: "document")
        XCTAssertTrue(state.accept(selection))
        XCTAssertEqual(state.current.question, first)
    }

    func testLargeBlockCohortPreservesCompleteOrderWithoutATimingClaim() throws {
        var questions: [PinkhaOpenQuestion] = []
        for index in 0..<2048 {
            questions.append(try question(text: "קושיה \(index)",
                kind: index.isMultiple(of: 3) ? .proofToCheck : .needsStudy,
                state: index.isMultiple(of: 2) ? .resolved : .open))
        }
        let visible = questions.filter { $0.kind == .needsStudy && $0.state == .open }
        let start = try XCTUnwrap(visible.last).id
        let request = try projection(questions).prepareStudy(includesResolved: false, kind: .needsStudy, startingAt: start)
        let state = try projection(questions, snapshot: newSnapshot).study(for: request)
        XCTAssertEqual(state.entries.map(\.id), visible.map(\.id))
        XCTAssertEqual(state.current.id, start)
        XCTAssertEqual(state.index, visible.count - 1)
        var hiddenChanged = questions
        hiddenChanged[0].resolution = "A changed hidden value still invalidates entry."
        XCTAssertThrowsError(try projection(hiddenChanged, snapshot: newSnapshot).study(for: request))
    }

    private func question(id: UUID = UUID(), space: String = "space", object: String = "document",
                          block: String = "selected", text: String = "צריך עיון במקור",
                          kind: PinkhaQuestionKind = .needsStudy, state: PinkhaQuestionState = .open,
                          resolution: String = "", createdAt: Date? = nil,
                          anchor: PinkhaSemanticTextAnchor? = nil) throws -> PinkhaOpenQuestion {
        try .init(id: id, spaceID: space, objectID: object, blockID: block, anchor: anchor,
            text: text, kind: kind, state: state, resolution: resolution,
            createdAt: createdAt ?? date, updatedAt: date)
    }

    private func projection(_ questions: [PinkhaOpenQuestion], snapshot: UUID? = nil,
                            scope: PinkhaResearchBlockQuestions.Scope? = nil) throws -> PinkhaResearchBlockQuestions {
        try .init(scope: scope ?? .init(spaceID: "space", objectID: "document", blockID: "selected"),
                  questions: questions, snapshotID: snapshot ?? oldSnapshot)
    }
}
