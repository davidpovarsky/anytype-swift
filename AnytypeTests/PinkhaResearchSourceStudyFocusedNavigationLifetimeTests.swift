import Foundation
import XCTest
import PinkhaKit
import TorahInspectorCore
@testable import Anytype

/// Tests the actual index action factory consumed by the View and the original
/// child controllers. Controlled boundaries do not claim a native owner, mounted
/// SwiftUI lifecycle or execution of the concrete Workspace model.
@MainActor
final class PinkhaResearchSourceStudyFocusedNavigationLifetimeTests: XCTestCase {
    private typealias Study = PinkhaResearchSourceStudy
    private typealias Parent = PinkhaResearchSourceStudyState
    private typealias Navigation = PinkhaResearchSourceStudyIndexNavigation
    private typealias Command = Navigation.Command
    private enum ReadFailure: Error { case offline }
    private let date = Date(timeIntervalSince1970: 118)

    private func source(_ ordinal: Int, saved: Bool = true, text: String = "needle",
                        label: String = "source", edition: String = "edition-A") throws -> PinkhaCollectedSource {
        let context = TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis",
            editionID: edition, profileID: "original-profile", generationID: "install-\(ordinal)",
            canonicalRef: "Genesis 1:1", sectionRef: "Genesis 1", startLine: 2, endLine: 4)
        var association = TorahAssociationItem(id: "association-\(ordinal)", kind: .ref, role: .sourceQuote,
            providerID: "sefaria", externalID: "Genesis 1:1", canonicalKey: "Genesis 1:1",
            labelHe: label, labelEn: label, createdAt: date)
        association.customMetadata = ["opaque": "unchanged-\(ordinal)"]
        association.unknownFields = ["future": .object(["kept": .bool(true)])]
        let excerpt = saved ? TorahSourceTransfer(providerID: "sefaria", canonicalRef: "Genesis 1:1",
            hebrewRef: "בראשית א:א", sectionRef: "Genesis 1", text: text, versionTitle: edition,
            license: "CC-BY", direction: "rtl", rawProviderPayload: "{\"opaque\":\(ordinal)}",
            retrievedAt: date, sourceContext: context) : nil
        return try .init(association: association, excerpt: excerpt, permitsExcerptRetention: saved,
                         group: "topic", collectedAt: date, sourceContext: context)
    }

    private func input(_ sources: [PinkhaCollectedSource], generation: UUID = UUID()) throws -> Study.Input {
        try .init(sources: sources, group: "topic", spaceID: "space", objectID: "document",
                  sourceSnapshotID: generation)
    }

    private func mixed() throws -> Study.Input {
        try input([source(0), source(1, text: "other"), source(2, saved: false, label: "needle link"),
                   source(3, text: "NEEDLE", edition: "edition-B"), source(4, text: "elsewhere")])
    }

    @MainActor
    private final class World {
        let accepted: Study.Input
        let navigation = Navigation()
        var parent = Parent()
        var live = true
        var snapshotAllowed = true
        var checkedInputs: [Study.Input] = []
        var commands: [(Command, String)] = []

        init(_ input: Study.Input, focused: Bool = false) throws {
            accepted = input
            let request = parent.begin(try Study(input: input))
            _ = try parent.complete(request, current: input)
            if focused {
                let card = try XCTUnwrap(parent.presentation)
                let index = try XCTUnwrap(parent.beginIndex(from: card.id))
                let focus = try XCTUnwrap(parent.focus(matching: "needle", from: index.id))
                _ = try parent.complete(focus, current: input)
            }
        }

        func showIndex(query: String = "") throws -> Parent.IndexPresentation {
            let card = try XCTUnwrap(parent.presentation)
            let index = try XCTUnwrap(parent.beginIndex(from: card.id))
            navigation.present(study: try XCTUnwrap(parent.study), index: index)
            if !query.isEmpty { navigation.setQuery(query, from: index.id) }
            return index
        }

        func action(_ command: Command, index: Parent.IndexPresentation,
                    perform: (@MainActor (Command, String) -> Void)? = nil) -> PinkhaResearchSourceStudyIndexAction? {
            navigation.action(command, from: index, isCurrent: { [weak self] captured in
                guard let self else { return false }
                checkedInputs.append(captured)
                return live && snapshotAllowed && parent.isCurrent(indexID: index.id)
                    && parent.study?.input == captured
            }, perform: { [weak self] command, query in
                self?.commands.append((command, query))
                perform?(command, query)
            })
        }

        func returnToCard(_ index: Parent.IndexPresentation) throws {
            let request = try XCTUnwrap(parent.returnFromIndex(index.id))
            navigation.retire()
            XCTAssertTrue(try parent.complete(request, current: accepted))
        }
    }

    @MainActor
    private final class Gate {
        private var readContinuation: CheckedContinuation<Void, Error>?
        private var entryContinuation: CheckedContinuation<Void, Never>?
        private var result: Result<Void, Error>?
        private(set) var entered = false

        func read() async throws {
            entered = true
            entryContinuation?.resume()
            entryContinuation = nil
            if let result { return try result.get() }
            try await withCheckedThrowingContinuation { readContinuation = $0 }
        }

        func waitUntilEntered() async {
            if entered { return }
            await withCheckedContinuation { entryContinuation = $0 }
        }

        func finish(_ result: Result<Void, Error> = .success(())) {
            guard self.result == nil else { return }
            self.result = result
            let continuation = readContinuation
            readContinuation = nil
            continuation?.resume(with: result)
        }
    }

    /// Original Questions/Documents controllers drive the actual asynchronous
    /// admission, hide/onDismiss/visibility and restore sequence. Only reads and
    /// the owning parent's original Core state are supplied at their real seam.
    @MainActor
    private final class ReturnWorld {
        var parent = Parent()
        var current: Study.Input
        var live = true
        var gate: Gate?
        var reads: [Study.Input] = []
        var restorations = 0
        var nativeDepartures = 0
        var consumedBeforeRestore = false
        var failures: [Error] = []
        var questions: PinkhaResearchSourceStudyQuestionsController?
        var documents: PinkhaResearchSourceStudyDocumentsController?

        init(_ input: Study.Input) throws {
            current = input
            let first = parent.begin(try Study(input: input))
            _ = try parent.complete(first, current: input)
            let card = try XCTUnwrap(parent.presentation)
            let index = try XCTUnwrap(parent.beginIndex(from: card.id))
            let focus = try XCTUnwrap(parent.focus(matching: "needle", from: index.id))
            _ = try parent.complete(focus, current: input)
            let next = try XCTUnwrap(parent.move(.next, from: try XCTUnwrap(parent.presentation).id))
            _ = try parent.complete(next, current: input)
        }

        func validateCard(_ study: Study, _ card: Parent.Presentation) throws {
            guard live, parent.study?.input == study.input,
                  parent.isCurrent(presentationID: card.id, sourceID: card.source.id) else {
                throw CancellationError()
            }
        }

        func retireCard(_ id: UUID, _ sourceID: UUID) -> Bool {
            guard live, parent.isCurrent(presentationID: id, sourceID: sourceID) else { return false }
            parent.discard()
            return true
        }

        func validateSnapshot(_ input: Study.Input) throws {
            guard live, current == input else { throw CancellationError() }
        }

        func read(_ input: Study.Input) async throws {
            reads.append(input)
            if let gate { self.gate = nil; try await gate.read() }
        }

        func makeQuestions() -> PinkhaResearchSourceStudyQuestionsController {
            let controller = PinkhaResearchSourceStudyQuestionsController(boundary: .init(
                validateCard: { [unowned self] in try validateCard($0, $1) },
                retireCard: { [unowned self] in retireCard($0, $1) },
                validateSnapshot: { [unowned self] in try validateSnapshot($0) },
                read: { [unowned self] in try await read($0) },
                currentInput: { [unowned self] in current },
                validateQuestionsSource: { [unowned self] source in
                    guard live, current.source(for: source.id) != nil else { throw CancellationError() }
                },
                restore: { [unowned self] origin, input in
                    consumedBeforeRestore = questions?.handoff?.isConsumed == true
                    let request = try parent.beginQuestionReturn(origin, current: input)
                    guard try parent.complete(request, current: input) else { throw CancellationError() }
                    restorations += 1
                },
                restorationFailed: { [unowned self] in failures.append($0); parent.discard(error: $0) }))
            questions = controller
            _ = controller.parentDidAppear()
            return controller
        }

        func makeDocuments() -> PinkhaResearchSourceStudyDocumentsController {
            let controller = PinkhaResearchSourceStudyDocumentsController(boundary: .init(
                validateCard: { [unowned self] in try validateCard($0, $1) },
                retireCard: { [unowned self] in retireCard($0, $1) },
                validateSnapshot: { [unowned self] in try validateSnapshot($0) },
                read: { [unowned self] in try await read($0) },
                currentInput: { [unowned self] in current },
                restore: { [unowned self] origin, input in
                    consumedBeforeRestore = documents?.handoff?.isConsumed == true
                    let request = try parent.beginDocumentReturn(origin, current: input)
                    guard try parent.complete(request, current: input) else { throw CancellationError() }
                    restorations += 1
                },
                restorationFailed: { [unowned self] in failures.append($0); parent.discard(error: $0) },
                retireParentForNativeOpen: { [unowned self] in nativeDepartures += 1; parent.discard() }))
            documents = controller
            _ = controller.parentDidAppear()
            return controller
        }
    }

    func testActualProjectionIncludesMatchingLinkButOnlySavedUUIDsAreSelectable() throws {
        let world = try World(mixed())
        let index = try world.showIndex(query: "needle")
        XCTAssertEqual(world.navigation.sources.map(\.id),
                       [world.accepted.sources[0].id, world.accepted.sources[2].id, world.accepted.sources[3].id])
        XCTAssertEqual(world.navigation.matchingSavedIDs,
                       [world.accepted.sources[0].id, world.accepted.sources[3].id])
        XCTAssertNil(world.action(.select(world.accepted.sources[2].id), index: index))
        XCTAssertNotNil(world.action(.select(world.accepted.sources[3].id), index: index))
        XCTAssertEqual(world.parent.study?.input.sources.count, 5)
    }

    func testForeignAndFilteredOutRowsCannotAcquireActualActions() throws {
        let world = try World(mixed())
        let index = try world.showIndex(query: "needle")
        XCTAssertNil(world.action(.select(UUID()), index: index))
        XCTAssertNil(world.action(.select(world.accepted.sources[1].id), index: index))
        XCTAssertTrue(world.commands.isEmpty)
    }

    func testEmptyAndOnlyLinkMatchesDisableFocusFactory() throws {
        let world = try World(mixed())
        let index = try world.showIndex(query: "unmatched")
        XCTAssertTrue(world.navigation.sources.isEmpty)
        XCTAssertNil(world.action(.focusMatches, index: index))
        world.navigation.setQuery("link", from: index.id)
        XCTAssertEqual(world.navigation.sources.count, 1)
        XCTAssertTrue(world.navigation.matchingSavedIDs.isEmpty)
        XCTAssertNil(world.action(.focusMatches, index: index))
        XCTAssertTrue(world.parent.isCurrent(indexID: index.id))
    }

    func testWhitespaceSearchRemainsOrdinaryFullIndexWithoutFocusAction() throws {
        let world = try World(mixed())
        let index = try world.showIndex(query: " \n\t")
        XCTAssertEqual(world.navigation.sources.count, 5)
        XCTAssertEqual(world.navigation.matchingSavedIDs.count, 4)
        XCTAssertNil(world.action(.focusMatches, index: index))
        XCTAssertNotNil(world.action(.clearQuery, index: index))
    }

    func testActualFocusCallbackReceivesRawQueryAndFullInputOnce() throws {
        let world = try World(mixed())
        let raw = " NEEDLE  "
        let index = try world.showIndex(query: raw)
        let action = try XCTUnwrap(world.action(.focusMatches, index: index))
        XCTAssertTrue(action.invoke())
        XCTAssertFalse(action.invoke())
        XCTAssertEqual(world.commands.count, 1)
        XCTAssertEqual(world.commands.first?.0, .focusMatches)
        XCTAssertEqual(world.commands.first.map { Data($0.1.utf8) }, Data(raw.utf8))
        XCTAssertEqual(world.checkedInputs, [world.accepted])
        XCTAssertEqual(world.checkedInputs.first?.sources.count, 5)
    }

    func testActionIsConsumedBeforeReentrantProductionCallback() throws {
        let world = try World(mixed())
        let index = try world.showIndex(query: "needle")
        var action: PinkhaResearchSourceStudyIndexAction?
        var reentrant: Bool?
        action = world.action(.focusMatches, index: index) { _, _ in reentrant = action?.invoke() }
        XCTAssertTrue(try XCTUnwrap(action).invoke())
        XCTAssertEqual(reentrant, false)
        XCTAssertEqual(world.commands.count, 1)
        action = nil
    }

    func testRetainedFocusRejectsChangedQueryBeforeAdmission() throws {
        let world = try World(mixed())
        let index = try world.showIndex(query: "needle")
        let old = try XCTUnwrap(world.action(.focusMatches, index: index))
        world.navigation.setQuery("elsewhere", from: index.id)
        XCTAssertFalse(old.invoke())
        XCTAssertTrue(world.commands.isEmpty)
        XCTAssertTrue(world.checkedInputs.isEmpty)
        XCTAssertTrue(world.parent.isCurrent(indexID: index.id))
    }

    func testQueryABAStillRejectsPreviouslyRenderedAction() throws {
        let world = try World(mixed())
        let index = try world.showIndex(query: "needle")
        let old = try XCTUnwrap(world.action(.focusMatches, index: index))
        world.navigation.setQuery("other", from: index.id)
        world.navigation.setQuery("needle", from: index.id)
        XCTAssertFalse(old.invoke())
        XCTAssertTrue(try XCTUnwrap(world.action(.focusMatches, index: index)).invoke())
        XCTAssertEqual(world.commands.count, 1)
    }

    func testCanonicallyEquivalentQueryBytesAreDistinctRenderedRevisions() throws {
        let accepted = try input([source(0, text: "café"), source(1, text: "other")])
        let world = try World(accepted)
        let index = try world.showIndex(query: "café")
        let old = try XCTUnwrap(world.action(.focusMatches, index: index))
        world.navigation.setQuery("cafe\u{0301}", from: index.id)
        XCTAssertEqual(world.navigation.matchingSavedIDs, [accepted.sources[0].id])
        XCTAssertFalse(old.invoke())
        let fresh = try XCTUnwrap(world.action(.focusMatches, index: index))
        XCTAssertTrue(fresh.invoke())
        XCTAssertEqual(world.commands.first.map { Data($0.1.utf8) }, Data("cafe\u{0301}".utf8))
    }

    func testIdenticalRawQueryAssignmentDoesNotInvalidateDisplayedAction() throws {
        let world = try World(mixed())
        let index = try world.showIndex(query: "needle")
        let action = try XCTUnwrap(world.action(.focusMatches, index: index))
        world.navigation.setQuery("needle", from: index.id)
        XCTAssertTrue(action.invoke())
        XCTAssertEqual(world.commands.count, 1)
    }

    func testRetainedRowCannotAdoptSameUUIDAfterQueryRevision() throws {
        let world = try World(mixed())
        let index = try world.showIndex(query: "needle")
        let id = world.accepted.sources[0].id
        let old = try XCTUnwrap(world.action(.select(id), index: index))
        world.navigation.setQuery("NEEDLE", from: index.id)
        XCTAssertTrue(world.navigation.matchingSavedIDs.contains(id))
        XCTAssertFalse(old.invoke())
        XCTAssertTrue(try XCTUnwrap(world.action(.select(id), index: index)).invoke())
        XCTAssertEqual(world.commands.first?.0, .select(id))
    }

    func testStaleClearCannotEraseNewQueryAndFreshClearUsesOriginalProjection() throws {
        let world = try World(mixed())
        let index = try world.showIndex(query: "needle")
        let old = try XCTUnwrap(world.action(.clearQuery, index: index))
        world.navigation.setQuery("elsewhere", from: index.id)
        XCTAssertFalse(old.invoke())
        XCTAssertEqual(world.navigation.query, "elsewhere")
        let fresh = try XCTUnwrap(world.action(.clearQuery, index: index))
        XCTAssertTrue(fresh.invoke())
        XCTAssertEqual(world.navigation.query, "")
        XCTAssertEqual(world.navigation.sources.map(\.id), world.accepted.sources.map(\.id))
        XCTAssertTrue(world.commands.isEmpty)
    }

    func testRetainedReturnCannotActOnReplacementIndex() throws {
        let world = try World(mixed())
        let first = try world.showIndex()
        let old = try XCTUnwrap(world.action(.returnToOrigin, index: first))
        try world.returnToCard(first)
        let second = try world.showIndex()
        XCTAssertNotEqual(first.id, second.id)
        XCTAssertFalse(old.invoke())
        XCTAssertTrue(world.parent.isCurrent(indexID: second.id))
        XCTAssertTrue(world.commands.isEmpty)
    }

    func testSavedCloseACannotCloseIndexBAfterReturningToSameCapture() throws {
        let world = try World(mixed())
        let first = try world.showIndex()
        var closes = 0
        let old = try XCTUnwrap(world.action(.close, index: first) { _, _ in closes += 1 })
        try world.returnToCard(first)
        let second = try world.showIndex()
        XCTAssertFalse(old.invoke())
        XCTAssertEqual(closes, 0)
        XCTAssertTrue(world.parent.isCurrent(indexID: second.id))
        let fresh = try XCTUnwrap(world.action(.close, index: second) { _, _ in
            world.parent.discard()
            world.navigation.retire()
            closes += 1
        })
        XCTAssertTrue(fresh.invoke())
        XCTAssertFalse(fresh.invoke())
        XCTAssertEqual(closes, 1)
        XCTAssertNil(world.parent.study)
    }

    func testClosedParentCannotAdmitFreshlyRenderedAction() throws {
        let world = try World(mixed())
        let index = try world.showIndex(query: "needle")
        let action = try XCTUnwrap(world.action(.focusMatches, index: index))
        world.live = false
        XCTAssertFalse(action.invoke())
        world.live = true
        XCTAssertFalse(action.invoke())
        XCTAssertTrue(world.commands.isEmpty)
    }

    func testOriginalSnapshotRefusalCannotDispatchAnIndexCommand() throws {
        let world = try World(mixed())
        let index = try world.showIndex(query: "needle")
        let action = try XCTUnwrap(world.action(.select(world.accepted.sources[0].id), index: index))
        world.snapshotAllowed = false
        XCTAssertFalse(action.invoke())
        XCTAssertEqual(world.checkedInputs, [world.accepted])
        XCTAssertTrue(world.commands.isEmpty)
        XCTAssertTrue(world.parent.isCurrent(indexID: index.id))
    }

    func testRetirementClearsCapturedRowsAndRejectsSavedActions() throws {
        let world = try World(mixed())
        let index = try world.showIndex(query: "needle")
        let action = try XCTUnwrap(world.action(.focusMatches, index: index))
        world.navigation.retire()
        XCTAssertEqual(world.navigation.query, "")
        XCTAssertTrue(world.navigation.sources.isEmpty)
        XCTAssertTrue(world.navigation.matchingSavedIDs.isEmpty)
        XCTAssertNil(world.navigation.indexID)
        XCTAssertFalse(action.invoke())
    }

    func testRetainedSearchBindingCannotEditAnotherIndexVisit() throws {
        let world = try World(mixed())
        let first = try world.showIndex(query: "needle")
        try world.returnToCard(first)
        let second = try world.showIndex(query: "other")
        world.navigation.setQuery("elsewhere", from: first.id)
        XCTAssertEqual(world.navigation.query, "other")
        XCTAssertEqual(world.navigation.indexID, second.id)
    }

    func testRepeatedAppearanceOfSameIndexDoesNotResetQueryOrActions() throws {
        let world = try World(mixed())
        let index = try world.showIndex(query: "needle")
        let action = try XCTUnwrap(world.action(.focusMatches, index: index))
        world.navigation.present(study: try XCTUnwrap(world.parent.study), index: index)
        XCTAssertEqual(world.navigation.query, "needle")
        XCTAssertTrue(action.invoke())
    }

    func testReopenedFocusedIndexStartsWithExactActiveQuery() throws {
        let world = try World(mixed(), focused: true)
        let index = try world.showIndex()
        XCTAssertEqual(world.navigation.query, "needle")
        XCTAssertEqual(world.navigation.matchingSavedIDs.count, 2)
        XCTAssertNotNil(world.action(.includeAll, index: index))
        XCTAssertEqual(world.navigation.sources.count, 3)
    }

    func testIncludeAllActionExistsOnlyForActualFocusedStudy() throws {
        let ordinary = try World(mixed())
        let index = try ordinary.showIndex(query: "needle")
        XCTAssertNil(ordinary.action(.includeAll, index: index))
        let focused = try World(mixed(), focused: true)
        let focusedIndex = try focused.showIndex()
        let action = try XCTUnwrap(focused.action(.includeAll, index: focusedIndex))
        var request: Parent.Request?
        let actual = try XCTUnwrap(focused.action(.includeAll, index: focusedIndex) { _, _ in
            request = focused.parent.includeAllSavedSources(fromIndex: focusedIndex.id)
            focused.navigation.retire()
        })
        XCTAssertTrue(actual.invoke())
        XCTAssertFalse(action.invoke())
        XCTAssertTrue(try focused.parent.complete(try XCTUnwrap(request), current: focused.accepted))
        XCTAssertEqual(focused.parent.presentation?.source.id, focusedIndex.originSourceID)
        XCTAssertNil(focused.parent.presentation?.focusedQuery)
    }

    func testFocusActionRetiresIndexBeforeControlledReadCompletion() async throws {
        let world = try World(mixed())
        let index = try world.showIndex(query: "needle")
        let gate = Gate()
        var request: Parent.Request?
        let oldClose = try XCTUnwrap(world.action(.close, index: index))
        let action = try XCTUnwrap(world.action(.focusMatches, index: index) { _, query in
            request = world.parent.focus(matching: query, from: index.id)
            world.navigation.retire()
        })
        XCTAssertTrue(action.invoke())
        let admitted = try XCTUnwrap(request)
        XCTAssertNil(world.parent.presentation)
        XCTAssertTrue(world.parent.isLoading)
        XCTAssertFalse(oldClose.invoke())
        let task = Task { @MainActor in
            try await gate.read()
            return try world.parent.complete(admitted, current: world.accepted)
        }
        await gate.waitUntilEntered()
        XCTAssertNil(world.parent.presentation)
        gate.finish()
        let completed = try await task.value
        XCTAssertTrue(completed)
        XCTAssertEqual(world.parent.presentation?.focusedQuery, "needle")
        XCTAssertEqual(world.parent.presentation?.navigationCount, 2)
        XCTAssertEqual(world.parent.study?.input.sources.count, 5)
    }

    func testLateControlledFocusCompletionCannotReplaceNewStudy() async throws {
        let world = try World(mixed())
        let index = try world.showIndex(query: "needle")
        var request: Parent.Request?
        let action = try XCTUnwrap(world.action(.focusMatches, index: index) { _, query in
            request = world.parent.focus(matching: query, from: index.id)
            world.navigation.retire()
        })
        XCTAssertTrue(action.invoke())
        let admitted = try XCTUnwrap(request)
        let gate = Gate()
        let task = Task { @MainActor in
            try await gate.read()
            return try world.parent.complete(admitted, current: world.accepted)
        }
        await gate.waitUntilEntered()
        let replacement = world.parent.begin(try Study(input: world.accepted))
        XCTAssertTrue(try world.parent.complete(replacement, current: world.accepted))
        let newCard = try XCTUnwrap(world.parent.presentation)
        gate.finish()
        let accepted = try await task.value
        XCTAssertFalse(accepted)
        XCTAssertEqual(world.parent.presentation?.id, newCard.id)
        XCTAssertNil(world.parent.presentation?.focusedQuery)
    }

    func testFullReadRefusesHiddenMemberLossAfterAcceptedFocusAction() throws {
        let world = try World(mixed())
        let index = try world.showIndex(query: "needle")
        var request: Parent.Request?
        let action = try XCTUnwrap(world.action(.focusMatches, index: index) { _, query in
            request = world.parent.focus(matching: query, from: index.id)
            world.navigation.retire()
        })
        XCTAssertTrue(action.invoke())
        let current = try input([world.accepted.sources[0], world.accepted.sources[3]],
                                generation: world.accepted.sourceSnapshotID)
        XCTAssertThrowsError(try world.parent.complete(try XCTUnwrap(request), current: current))
        XCTAssertNil(world.parent.study)
        XCTAssertNil(world.parent.presentation)
    }

    func testClearSearchDoesNotSilentlyChangeActiveFocusedSet() throws {
        let world = try World(mixed(), focused: true)
        let index = try world.showIndex()
        let clear = try XCTUnwrap(world.action(.clearQuery, index: index))
        XCTAssertTrue(clear.invoke())
        XCTAssertEqual(world.navigation.sources.count, 5)
        XCTAssertEqual(world.parent.study?.focusedQuery, "needle")
        XCTAssertEqual(world.parent.study?.navigationCount, 2)
        XCTAssertTrue(world.parent.isCurrent(indexID: index.id))
    }

    func testDirectSelectionOutsideFocusKeepsExplicitOutsideState() throws {
        let world = try World(mixed(), focused: true)
        let index = try world.showIndex()
        XCTAssertTrue(try XCTUnwrap(world.action(.clearQuery, index: index)).invoke())
        let outsideID = world.accepted.sources[1].id
        var request: Parent.Request?
        let action = try XCTUnwrap(world.action(.select(outsideID), index: index) { _, _ in
            request = world.parent.select(sourceID: outsideID, from: index.id)
            world.navigation.retire()
        })
        XCTAssertTrue(action.invoke())
        XCTAssertTrue(try world.parent.complete(try XCTUnwrap(request), current: world.accepted))
        let card = try XCTUnwrap(world.parent.presentation)
        XCTAssertEqual(card.source.id, outsideID)
        XCTAssertNil(card.navigationIndex)
        XCTAssertFalse(card.canMoveNext)
        XCTAssertFalse(card.canMovePrevious)
        XCTAssertEqual(card.focusedQuery, "needle")
    }

    func testQuestionsControllerRestoresFocusOnlyAfterActualDismissAndParentVisibility() async throws {
        let world = try ReturnWorld(mixed())
        let originalID = try XCTUnwrap(world.parent.presentation?.source.id)
        let controller = world.makeQuestions()
        let action = controller.action(study: try XCTUnwrap(world.parent.study),
            presentation: try XCTUnwrap(world.parent.presentation), parentIsCurrent: { world.live })
        let entry = try XCTUnwrap(action.invoke())
        XCTAssertNil(world.parent.study)
        await entry.value
        let childID = try XCTUnwrap(controller.presentedChild?.id)
        XCTAssertTrue(controller.parentDidDisappear())
        controller.hideChild(childID)
        XCTAssertNil(controller.parentDidAppear())
        XCTAssertEqual(world.restorations, 0)
        _ = controller.parentDidDisappear()
        XCTAssertNil(controller.childDidDismiss(childID))
        world.current = try input(world.current.sources)
        let returned = try XCTUnwrap(controller.parentDidAppear())
        await returned.value
        XCTAssertEqual(world.restorations, 1)
        XCTAssertTrue(world.consumedBeforeRestore)
        XCTAssertEqual(world.parent.presentation?.source.id, originalID)
        XCTAssertEqual(world.parent.presentation?.focusedQuery, "needle")
        XCTAssertEqual(world.parent.presentation?.navigationIndex, 1)
        XCTAssertEqual(world.reads.map { $0.sources.count }, [5, 5])
        XCTAssertNil(action.invoke())
    }

    func testDocumentsControllerRestoresFocusThroughOriginalEntryAndExactDismiss() async throws {
        let world = try ReturnWorld(mixed())
        let originalID = try XCTUnwrap(world.parent.presentation?.source.id)
        let controller = world.makeDocuments()
        let action = controller.action(study: try XCTUnwrap(world.parent.study),
            presentation: try XCTUnwrap(world.parent.presentation), parentIsCurrent: { world.live })
        let entry = try XCTUnwrap(action.invoke())
        await entry.value
        let childID = try XCTUnwrap(controller.presentedChild?.id)
        XCTAssertEqual(controller.embeddedEntry?.input.sources.count, 5)
        controller.hideChild(childID)
        XCTAssertNil(controller.childDidDismiss(UUID()))
        XCTAssertNil(world.parent.presentation)
        world.current = try input(world.current.sources)
        let returned = try XCTUnwrap(controller.childDidDismiss(childID))
        await returned.value
        XCTAssertEqual(world.restorations, 1)
        XCTAssertTrue(world.consumedBeforeRestore)
        XCTAssertEqual(world.parent.presentation?.source.id, originalID)
        XCTAssertEqual(world.parent.presentation?.focusedQuery, "needle")
        XCTAssertEqual(world.parent.presentation?.navigationCount, 2)
        XCTAssertNil(controller.embeddedEntry)
        XCTAssertNil(controller.childDidDismiss(childID))
    }

    func testSuspendedQuestionReturnCannotPublishAfterControllerRetirement() async throws {
        let world = try ReturnWorld(mixed())
        let controller = world.makeQuestions()
        let action = controller.action(study: try XCTUnwrap(world.parent.study),
            presentation: try XCTUnwrap(world.parent.presentation), parentIsCurrent: { world.live })
        let entry = try XCTUnwrap(action.invoke())
        await entry.value
        let childID = try XCTUnwrap(controller.presentedChild?.id)
        let gate = Gate()
        world.gate = gate
        let returned = try XCTUnwrap(controller.childDidDismiss(childID))
        await gate.waitUntilEntered()
        controller.retire()
        gate.finish()
        await returned.value
        XCTAssertEqual(world.restorations, 0)
        XCTAssertNil(world.parent.presentation)
        XCTAssertTrue(controller.isRetired)
    }

    func testSuspendedDocumentReturnCannotPublishAfterOwnerLoss() async throws {
        let world = try ReturnWorld(mixed())
        let controller = world.makeDocuments()
        let action = controller.action(study: try XCTUnwrap(world.parent.study),
            presentation: try XCTUnwrap(world.parent.presentation), parentIsCurrent: { world.live })
        let entry = try XCTUnwrap(action.invoke())
        await entry.value
        let childID = try XCTUnwrap(controller.presentedChild?.id)
        let gate = Gate()
        world.gate = gate
        let returned = try XCTUnwrap(controller.childDidDismiss(childID))
        await gate.waitUntilEntered()
        world.live = false
        gate.finish()
        await returned.value
        XCTAssertEqual(world.restorations, 0)
        XCTAssertNil(world.parent.presentation)
        XCTAssertTrue(controller.isRetired)
    }

    func testFailedDocumentReturnRequiresExplicitRetryAndPreservesFocusedOrigin() async throws {
        let world = try ReturnWorld(mixed())
        let originalID = try XCTUnwrap(world.parent.presentation?.source.id)
        let controller = world.makeDocuments()
        let action = controller.action(study: try XCTUnwrap(world.parent.study),
            presentation: try XCTUnwrap(world.parent.presentation), parentIsCurrent: { world.live })
        let entry = try XCTUnwrap(action.invoke())
        await entry.value
        let childID = try XCTUnwrap(controller.presentedChild?.id)
        let gate = Gate()
        world.gate = gate
        let returned = try XCTUnwrap(controller.childDidDismiss(childID))
        await gate.waitUntilEntered()
        gate.finish(.failure(ReadFailure.offline))
        await returned.value
        XCTAssertEqual(world.restorations, 0)
        XCTAssertTrue(controller.canRetryReturn)
        XCTAssertNil(controller.parentDidAppear())
        let retry = try XCTUnwrap(controller.retryReturn())
        await retry.value
        XCTAssertEqual(world.restorations, 1)
        XCTAssertEqual(world.parent.presentation?.source.id, originalID)
        XCTAssertEqual(world.parent.presentation?.focusedQuery, "needle")
        XCTAssertFalse(controller.canRetryReturn)
    }

    func testChangedHiddenGroupPreventsQuestionRestoreDespiteMatchingVisibleCaptures() async throws {
        let world = try ReturnWorld(mixed())
        let controller = world.makeQuestions()
        let action = controller.action(study: try XCTUnwrap(world.parent.study),
            presentation: try XCTUnwrap(world.parent.presentation), parentIsCurrent: { world.live })
        let entry = try XCTUnwrap(action.invoke())
        await entry.value
        let childID = try XCTUnwrap(controller.presentedChild?.id)
        world.current = try input([world.current.sources[0], world.current.sources[3]])
        let returned = try XCTUnwrap(controller.childDidDismiss(childID))
        await returned.value
        XCTAssertEqual(world.restorations, 0)
        XCTAssertNil(world.parent.presentation)
        XCTAssertNotNil(controller.handoff?.error)
        XCTAssertEqual(world.reads.count, 1)
        XCTAssertTrue(controller.canRetryReturn)
    }
}
