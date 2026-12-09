import Foundation
import XCTest
import PinkhaKit
import TorahInspectorCore
@testable import Anytype

/// Exercises the actual session/boundary consumed by ExcerptFindView. Controlled
/// reads stand in for the existing native read boundary, not for its persistence
/// or provider behavior. Every held task is released/canceled and joined.
final class PinkhaResearchExcerptFindComparisonPresentationTests: XCTestCase {
    private typealias Find = PinkhaResearchExcerptFind
    private typealias Parent = PinkhaResearchExcerptFindState
    private typealias Session = PinkhaResearchExcerptFindNavigationSession

    private func source(_ index: Int = 0, id: UUID = UUID(), saved: Bool = true,
                        edition: String = "edition-A", text: String = "needle",
                        metadata: String = "original") throws -> PinkhaCollectedSource {
        let date = Date(timeIntervalSince1970: 123)
        let identity = TorahSourceReference(providerID: "sefaria", stableBookID: "Genesis",
            editionID: edition, profileID: "original-profile", generationID: "installation-\(index)",
            canonicalRef: "Genesis 1:1", sectionRef: "Genesis 1", startLine: 7, endLine: 9)
        var association = TorahAssociationItem(id: "original-\(index)", kind: .ref, role: .sourceQuote,
            providerID: "sefaria", externalID: "Genesis 1:1", canonicalKey: "Genesis 1:1",
            labelHe: "בראשית א:א", labelEn: "Genesis 1:1", createdAt: date)
        association.customMetadata = ["future-metadata": metadata]
        association.unknownFields = ["future-item": .object(["kept": .bool(true)])]
        let transfer = saved ? TorahSourceTransfer(providerID: "sefaria", canonicalRef: "Genesis 1:1",
            hebrewRef: "בראשית א:א", sectionRef: "Genesis 1", text: text,
            versionTitle: "Recorded title", license: "CC-BY", direction: "rtl",
            rawProviderPayload: "{\"original\":\(index)}", retrievedAt: date, sourceContext: identity) : nil
        return try .init(id: id, association: association, excerpt: transfer,
            permitsExcerptRetention: saved, group: "סוגיה", collectedAt: date, sourceContext: identity)
    }

    private func context(_ captures: [PinkhaCollectedSource], query: String = "needle",
                         locale: String = "en_US", snapshot: UUID = UUID()) throws -> Find.Context {
        try .init(input: .init(sources: captures, group: "סוגיה", spaceID: "space",
                              objectID: "document", sourceSnapshotID: snapshot),
                  query: query, localeIdentifier: locale)
    }

    @MainActor
    private final class HeldReads {
        private(set) var inputs: [Find.Input] = []
        private var pending: [Int: CheckedContinuation<Void, Error>] = [:]

        func read(_ input: Find.Input) async throws {
            let index = inputs.count
            inputs.append(input)
            try await withCheckedThrowingContinuation { continuation in
                pending[index] = continuation
            }
        }

        func waitForCount(_ count: Int) async -> Bool {
            for _ in 0..<4096 {
                if inputs.count >= count { return true }
                await Task.yield()
            }
            return inputs.count >= count
        }

        @discardableResult
        func finish(_ index: Int, error: Error? = nil) -> Bool {
            guard let continuation = pending.removeValue(forKey: index) else { return false }
            if let error { continuation.resume(throwing: error) }
            else { continuation.resume() }
            return true
        }

        func finishAll() {
            let retained = pending
            pending.removeAll()
            for continuation in retained.values { continuation.resume(throwing: CancellationError()) }
        }
    }

    @MainActor
    private final class Harness {
        var current: Find.Context
        private(set) var result: Find
        var parent = Parent()
        private(set) var origin: Parent.NavigationOrigin
        var ownerIsCurrent = true
        var snapshotError: Error?
        var readError: Error?
        var gate: HeldReads?
        private(set) var reads: [Find.Input] = []
        private(set) var restored: [Find.MatchID] = []
        private(set) var opened: [TorahInspectorSelection] = []
        private(set) var invalidated: [String] = []

        init(_ current: Find.Context, originIndex: Int = 0, gate: HeldReads? = nil) throws {
            self.current = current
            let initialResult = try Find(context: current)
            self.result = initialResult
            self.gate = gate
            var initial = Parent()
            let search = initial.begin(current)
            guard try initial.complete(initialResult, for: search, current: current) else {
                throw Find.Failure.changedPresentation
            }
            if originIndex > 0 {
                for _ in 0..<originIndex {
                    let card = try XCTUnwrap(initial.presentation)
                    let request = try XCTUnwrap(try initial.move(.next, from: card.id, current: current))
                    guard try initial.complete(request, current: current) else { throw Find.Failure.changedPresentation }
                }
            }
            let card = try XCTUnwrap(initial.presentation)
            origin = try XCTUnwrap(try initial.beginNavigation(from: card.id, current: current))
            parent = initial
        }

        func makeSession() throws -> Session {
            let expectedOrigin = origin
            return try Session(result: result, origin: expectedOrigin, boundary: .init(
                isCurrent: { [weak self] in
                    guard let self else { return false }
                    return self.ownerIsCurrent && self.parent.isCurrent(navigationID: expectedOrigin.id)
                },
                validateSnapshot: { [weak self] _ in
                    guard let self else { throw CancellationError() }
                    if let error = self.snapshotError { throw error }
                },
                read: { [weak self] input in
                    guard let self else { throw CancellationError() }
                    self.reads.append(input)
                    if let gate = self.gate { try await gate.read(input) }
                    if let error = self.readError { throw error }
                },
                currentContext: { [weak self] in
                    guard let self else { throw CancellationError() }
                    return self.current
                },
                restore: { [weak self] current, selected in
                    guard let self, self.ownerIsCurrent,
                          try self.parent.resume(expectedOrigin, selecting: selected, current: current) else {
                        throw CancellationError()
                    }
                    self.restored.append(selected)
                },
                open: { [weak self] current, selection in
                    guard let self, self.ownerIsCurrent,
                          try self.parent.consumeNavigation(expectedOrigin, current: current) else {
                        throw CancellationError()
                    }
                    self.ownerIsCurrent = false
                    self.opened.append(selection)
                },
                invalidate: { [weak self] error in
                    guard let self, self.parent.isCurrent(navigationID: expectedOrigin.id) else { return }
                    self.parent.discard(error: error)
                    self.ownerIsCurrent = false
                    self.invalidated.append(String(describing: error))
                }))
        }

        func replace(with current: Find.Context) throws -> Session {
            self.current = current
            result = try Find(context: current)
            let request = parent.begin(current)
            guard try parent.complete(result, for: request, current: current) else {
                throw Find.Failure.changedPresentation
            }
            let card = try XCTUnwrap(parent.presentation)
            origin = try XCTUnwrap(try parent.beginNavigation(from: card.id, current: current))
            ownerIsCurrent = true
            return try makeSession()
        }
    }

    @MainActor
    private func awaitReads(_ gate: HeldReads, count: Int, tasks: [Task<Void, Never>],
                            file: StaticString = #filePath, line: UInt = #line) async -> Bool {
        if await gate.waitForCount(count) { return true }
        for task in tasks { task.cancel() }
        gate.finishAll()
        for task in tasks { await task.value }
        XCTFail("The actual production session did not enter its bounded controlled read", file: file, line: line)
        return false
    }

    @MainActor
    func testDirectSelectionReadsCompleteGroupAndRestoresTheActualParentOccurrence() async throws {
        let captures = try [source(text: "needle needle"), source(1, saved: false), source(2)]
        let current = try context(captures)
        let harness = try Harness(current)
        let session = try harness.makeSession()
        let target = harness.result.matches[2].id
        let task = try XCTUnwrap(session.select(target))
        await task.value
        XCTAssertEqual(harness.reads, [current.input])
        XCTAssertEqual(harness.restored, [target])
        XCTAssertEqual(harness.parent.presentation?.match.id, target)
        XCTAssertEqual(harness.parent.presentation?.match.sourceIndex, 2)
        XCTAssertTrue(session.state.isRetired)
        XCTAssertNil(session.select(target))
        XCTAssertEqual(harness.reads.count, 1)
        XCTAssertTrue(harness.opened.isEmpty)
        XCTAssertTrue(harness.invalidated.isEmpty)
    }

    @MainActor
    func testSuspendedSelectionCannotPublishBeforeActualReadReturn() async throws {
        let gate = HeldReads()
        defer { gate.finishAll() }
        let harness = try Harness(context([source(text: "needle needle")]), gate: gate)
        let session = try harness.makeSession()
        let target = harness.result.matches[1].id
        let task = try XCTUnwrap(session.select(target))
        guard await awaitReads(gate, count: 1, tasks: [task]) else { return }
        XCTAssertTrue(session.state.isLoading)
        XCTAssertNil(harness.parent.presentation)
        XCTAssertTrue(harness.restored.isEmpty)
        XCTAssertTrue(harness.opened.isEmpty)
        XCTAssertEqual(gate.inputs, [harness.current.input])
        XCTAssertTrue(gate.finish(0))
        await task.value
        XCTAssertEqual(harness.restored, [target])
        XCTAssertEqual(harness.parent.presentation?.match.id.occurrence, 1)
        XCTAssertFalse(session.state.isLoading)
    }

    @MainActor
    func testLateSuccessOrErrorCannotReplaceOrInvalidateANewSearchPresentation() async throws {
        let current = try context([source(text: "needle needle"), source(1)])
        for failOld in [false, true] {
            let gate = HeldReads()
            defer { gate.finishAll() }
            let harness = try Harness(current, gate: gate)
            let old = try harness.makeSession()
            let oldTask = try XCTUnwrap(old.select(harness.result.matches[1].id))
            guard await awaitReads(gate, count: 1, tasks: [oldTask]) else { return }
            let replacement = Result { try harness.replace(with: current) }
            XCTAssertTrue(gate.finish(0, error: failOld ? URLError(.timedOut) : nil))
            await oldTask.value
            let new = try replacement.get()
            XCTAssertTrue(new.isLive)
            XCTAssertFalse(new.state.isRetired)
            XCTAssertTrue(harness.restored.isEmpty)
            XCTAssertTrue(harness.invalidated.isEmpty)
            XCTAssertTrue(old.state.isRetired)
            harness.gate = nil
            let target = harness.result.matches[2].id
            let newTask = try XCTUnwrap(new.select(target))
            await newTask.value
            XCTAssertEqual(harness.restored, [target])
            XCTAssertEqual(harness.parent.presentation?.match.id, target)
            XCTAssertTrue(harness.opened.isEmpty)
        }
    }

    @MainActor
    func testExplicitReturnSupersedesSuspendedComparisonWithoutPublishingItsLatePair() async throws {
        let gate = HeldReads()
        defer { gate.finishAll() }
        let harness = try Harness(context([source(), source(1)]), gate: gate)
        let session = try harness.makeSession()
        let compare = try XCTUnwrap(session.compare(harness.result.matches[1].id))
        guard await awaitReads(gate, count: 1, tasks: [compare]) else { return }
        let returnResult = session.returnToOccurrence()
        if returnResult == nil {
            compare.cancel()
            gate.finishAll()
            await compare.value
            XCTFail("Return should supersede a pending read without an installed child")
            return
        }
        let returned = try XCTUnwrap(returnResult)
        guard await awaitReads(gate, count: 2, tasks: [compare, returned]) else { return }
        XCTAssertTrue(gate.finish(0))
        await compare.value
        XCTAssertNil(session.state.pair)
        XCTAssertTrue(session.state.isLoading)
        XCTAssertTrue(harness.restored.isEmpty)
        XCTAssertTrue(gate.finish(1))
        await returned.value
        XCTAssertEqual(harness.restored, [harness.origin.matchID])
        XCTAssertTrue(harness.opened.isEmpty)
        XCTAssertTrue(harness.invalidated.isEmpty)
        XCTAssertNil(session.state.pair)
    }

    @MainActor
    func testActualTaskCancellationWhileReadIsSuspendedCannotRestoreOrOpen() async throws {
        let gate = HeldReads()
        defer { gate.finishAll() }
        let harness = try Harness(context([source(), source(1)]), gate: gate)
        let session = try harness.makeSession()
        let task = try XCTUnwrap(session.compare(harness.result.matches[1].id))
        guard await awaitReads(gate, count: 1, tasks: [task]) else { return }
        task.cancel()
        XCTAssertTrue(gate.finish(0))
        await task.value
        XCTAssertTrue(session.state.isRetired)
        XCTAssertNil(session.state.pair)
        XCTAssertNil(harness.parent.result)
        XCTAssertEqual(harness.invalidated.count, 1)
        XCTAssertTrue(harness.restored.isEmpty)
        XCTAssertTrue(harness.opened.isEmpty)
    }

    @MainActor
    func testCallerCanceledBeforeAdmissionDoesNotRetireTheCurrentNavigation() async throws {
        let harness = try Harness(context([source(), source(1)]))
        let session = try harness.makeSession()
        let target = harness.result.matches[1].id
        let caller = Task { @MainActor in
            XCTAssertTrue(Task.isCancelled)
            XCTAssertNil(session.select(target))
            XCTAssertNil(session.compare(target))
            XCTAssertNil(session.returnToOccurrence())
        }
        caller.cancel()
        await caller.value
        XCTAssertTrue(session.isLive)
        XCTAssertTrue(session.state.canChoose)
        XCTAssertFalse(session.state.isRetired)
        XCTAssertTrue(harness.reads.isEmpty)
        XCTAssertTrue(harness.invalidated.isEmpty)
        XCTAssertTrue(harness.parent.isCurrent(navigationID: harness.origin.id))
    }

    @MainActor
    func testCloseRetiresPresentationBeforeSuspendedReadCompletes() async throws {
        let gate = HeldReads()
        defer { gate.finishAll() }
        let harness = try Harness(context([source(), source(1)]), gate: gate)
        let session = try harness.makeSession()
        let task = try XCTUnwrap(session.select(harness.result.matches[1].id))
        guard await awaitReads(gate, count: 1, tasks: [task]) else { return }
        session.retire()
        harness.parent.discard()
        harness.ownerIsCurrent = false
        XCTAssertTrue(session.state.isRetired)
        XCTAssertTrue(gate.finish(0))
        await task.value
        XCTAssertNil(harness.parent.presentation)
        XCTAssertTrue(harness.restored.isEmpty)
        XCTAssertTrue(harness.opened.isEmpty)
        XCTAssertTrue(harness.invalidated.isEmpty)
    }

    @MainActor
    func testRawQueryOrLocaleChangeDuringReadRejectsTheRetainedOccurrence() async throws {
        let current = try context([source(text: "é e\u{0301}"), source(1, text: "é")], query: "\u{00e9}")
        let variants = [
            try Find.Context(input: current.input, query: "e\u{0301}", localeIdentifier: "en_US"),
            try Find.Context(input: current.input, query: "\u{00e9}", localeIdentifier: "en_us")
        ]
        for changed in variants {
            let gate = HeldReads()
            defer { gate.finishAll() }
            let harness = try Harness(current, gate: gate)
            let session = try harness.makeSession()
            let task = try XCTUnwrap(session.select(harness.result.matches[1].id))
            guard await awaitReads(gate, count: 1, tasks: [task]) else { return }
            harness.current = changed
            XCTAssertTrue(gate.finish(0))
            await task.value
            XCTAssertTrue(session.state.isRetired)
            XCTAssertNil(harness.parent.presentation)
            XCTAssertEqual(harness.invalidated.count, 1)
            XCTAssertTrue(harness.restored.isEmpty)
            XCTAssertTrue(harness.opened.isEmpty)
        }
    }

    @MainActor
    func testHiddenNonmatchingAndLinkOnlyMemberChangeInvalidatesComparisonAfterRead() async throws {
        let first = try source()
        let hidden = try source(1, saved: false)
        let last = try source(2)
        let current = try context([first, hidden, last])
        let altered = try source(1, id: hidden.id, saved: false, metadata: "changed-hidden")
        let changed = try context([first, altered, last], snapshot: current.input.sourceSnapshotID)
        let gate = HeldReads()
        defer { gate.finishAll() }
        let harness = try Harness(current, gate: gate)
        let session = try harness.makeSession()
        let task = try XCTUnwrap(session.compare(harness.result.matches[1].id))
        guard await awaitReads(gate, count: 1, tasks: [task]) else { return }
        XCTAssertEqual(gate.inputs[0].sources.map(\.id), [first.id, hidden.id, last.id])
        harness.current = changed
        XCTAssertTrue(gate.finish(0))
        await task.value
        XCTAssertTrue(session.state.isRetired)
        XCTAssertNil(session.state.pair)
        XCTAssertEqual(harness.invalidated.count, 1)
        XCTAssertTrue(harness.opened.isEmpty)
        XCTAssertTrue(harness.restored.isEmpty)
    }

    @MainActor
    func testOrdinaryReadFailureHasNoAutomaticRetryAndExplicitReturnReadsAgain() async throws {
        let harness = try Harness(context([source(), source(1)]))
        let session = try harness.makeSession()
        harness.readError = URLError(.timedOut)
        let failed = try XCTUnwrap(session.compare(harness.result.matches[1].id))
        await failed.value
        XCTAssertEqual(harness.reads.count, 1)
        XCTAssertEqual((session.state.error as? URLError)?.code, .timedOut)
        XCTAssertFalse(session.state.isRetired)
        XCTAssertNil(session.state.pair)
        XCTAssertNil(harness.parent.presentation)
        XCTAssertTrue(harness.restored.isEmpty)
        XCTAssertTrue(harness.opened.isEmpty)
        harness.readError = nil
        let returned = try XCTUnwrap(session.returnToOccurrence())
        await returned.value
        XCTAssertEqual(harness.reads.count, 2)
        XCTAssertEqual(harness.restored, [harness.origin.matchID])
        XCTAssertTrue(session.state.isRetired)
        XCTAssertTrue(harness.opened.isEmpty)
    }

    @MainActor
    func testOwnerReplacementDuringReadCannotPublishOrInvalidateTheNewOwner() async throws {
        let gate = HeldReads()
        defer { gate.finishAll() }
        let harness = try Harness(context([source(), source(1)]), gate: gate)
        let session = try harness.makeSession()
        let task = try XCTUnwrap(session.compare(harness.result.matches[1].id))
        guard await awaitReads(gate, count: 1, tasks: [task]) else { return }
        harness.ownerIsCurrent = false
        XCTAssertTrue(gate.finish(0))
        await task.value
        XCTAssertTrue(session.state.isRetired)
        XCTAssertNil(session.state.pair)
        XCTAssertTrue(harness.invalidated.isEmpty)
        XCTAssertTrue(harness.restored.isEmpty)
        XCTAssertTrue(harness.opened.isEmpty)
    }

    @MainActor
    func testAccessDenialBeforeAdmissionAndAfterReadClearsAuthority() async throws {
        let current = try context([source(), source(1)])
        let early = try Harness(current)
        let earlySession = try early.makeSession()
        early.snapshotError = TorahRelatedDocumentsAccessError.denied
        XCTAssertNil(earlySession.compare(early.result.matches[1].id))
        XCTAssertTrue(earlySession.state.isRetired)
        XCTAssertTrue(early.reads.isEmpty)
        XCTAssertNil(early.parent.result)
        XCTAssertEqual(early.invalidated.count, 1)

        let gate = HeldReads()
        defer { gate.finishAll() }
        let late = try Harness(current, gate: gate)
        let lateSession = try late.makeSession()
        let task = try XCTUnwrap(lateSession.compare(late.result.matches[1].id))
        guard await awaitReads(gate, count: 1, tasks: [task]) else { return }
        late.snapshotError = TorahRelatedDocumentsAccessError.invalidated
        XCTAssertTrue(gate.finish(0))
        await task.value
        XCTAssertTrue(lateSession.state.isRetired)
        XCTAssertNil(lateSession.state.pair)
        XCTAssertNil(late.parent.result)
        XCTAssertEqual(late.invalidated.count, 1)
        XCTAssertTrue(late.opened.isEmpty)
    }

    @MainActor
    func testRendererSelectionWaitsForActualDismissalAndFreshReadThenOpensOnce() async throws {
        let first = try source()
        let second = try source(1, edition: "edition-B")
        let selection = try second.selection
        let harness = try Harness(context([first, second]))
        let session = try harness.makeSession()
        let compare = try XCTUnwrap(session.compare(harness.result.matches[1].id))
        await compare.value
        let pair = try XCTUnwrap(session.state.pair)
        XCTAssertEqual(pair.sources.map(\.id), [first.id, second.id])
        session.recordReader(selection, childID: UUID())
        session.recordReader(selection, childID: pair.id)
        session.recordReader(try first.selection, childID: pair.id)
        session.hideChild(pair.id)
        XCTAssertNil(session.state.presentedPair)
        XCTAssertNotNil(session.state.pair)
        XCTAssertTrue(harness.opened.isEmpty)
        XCTAssertEqual(harness.reads.count, 1)
        XCTAssertNil(session.returnToOccurrence())

        let gate = HeldReads()
        defer { gate.finishAll() }
        harness.gate = gate
        let reader = try XCTUnwrap(session.childDidDismiss(pair.id))
        guard await awaitReads(gate, count: 1, tasks: [reader]) else { return }
        XCTAssertTrue(harness.opened.isEmpty)
        XCTAssertNil(harness.parent.presentation)
        XCTAssertNil(session.childDidDismiss(pair.id))
        XCTAssertTrue(gate.finish(0))
        await reader.value
        XCTAssertEqual(harness.opened.count, 1)
        let opened = try XCTUnwrap(harness.opened.first)
        XCTAssertEqual(Data(opened.canonicalRef.utf8), Data(selection.canonicalRef.utf8))
        XCTAssertEqual(Data(opened.providerID.utf8), Data(selection.providerID.utf8))
        XCTAssertEqual(opened.expectedSource, selection.expectedSource)
        XCTAssertEqual(opened.sourceContext, selection.sourceContext)
        XCTAssertEqual(opened.preferredSegmentRef, selection.preferredSegmentRef)
        XCTAssertEqual(harness.reads.count, 2)
        XCTAssertTrue(harness.restored.isEmpty)
        XCTAssertNil(harness.parent.result)
        XCTAssertNil(session.childDidDismiss(pair.id))
        XCTAssertEqual(harness.opened.count, 1)
    }

    @MainActor
    func testOrdinaryDismissalReturnsExactNonFirstOccurrenceAndRawQueryAfterFreshRead() async throws {
        let current = try context([source(text: "needle a needle"), source(1)], query: " needle \n")
        let harness = try Harness(current, originIndex: 1)
        let session = try harness.makeSession()
        let compare = try XCTUnwrap(session.compare(harness.result.matches[2].id))
        await compare.value
        let pair = try XCTUnwrap(session.state.pair)
        session.hideChild(pair.id)
        XCTAssertTrue(harness.restored.isEmpty)
        XCTAssertEqual(harness.reads.count, 1)
        let returned = try XCTUnwrap(session.childDidDismiss(pair.id))
        await returned.value
        XCTAssertEqual(harness.reads.count, 2)
        XCTAssertEqual(harness.restored, [harness.origin.matchID])
        let card = try XCTUnwrap(harness.parent.presentation)
        XCTAssertEqual(card.index, 1)
        XCTAssertEqual(card.match.id.occurrence, 1)
        XCTAssertEqual(card.match.range, NSRange(location: 9, length: 6))
        let restoredContext = try XCTUnwrap(harness.parent.context)
        XCTAssertEqual(Data(restoredContext.query.utf8), Data(" needle \n".utf8))
        XCTAssertTrue(harness.opened.isEmpty)
        XCTAssertTrue(harness.invalidated.isEmpty)
    }

    @MainActor
    func testWrongAndDuplicateDismissalsCannotRetireAReplacementNavigator() async throws {
        let current = try context([source(), source(1)])
        let harness = try Harness(current)
        let session = try harness.makeSession()
        let compare = try XCTUnwrap(session.compare(harness.result.matches[1].id))
        await compare.value
        let pair = try XCTUnwrap(session.state.pair)
        XCTAssertNil(session.childDidDismiss(UUID()))
        XCTAssertEqual(session.state.pair?.id, pair.id)
        XCTAssertEqual(harness.reads.count, 1)
        let returned = try XCTUnwrap(session.childDidDismiss(pair.id))
        await returned.value
        let replacement = try harness.replace(with: current)
        XCTAssertTrue(replacement.isLive)
        XCTAssertNil(session.childDidDismiss(pair.id))
        session.hideChild(pair.id)
        XCTAssertTrue(replacement.isLive)
        XCTAssertFalse(replacement.state.isRetired)
        XCTAssertTrue(harness.parent.isCurrent(navigationID: harness.origin.id))
        XCTAssertEqual(harness.reads.count, 2)
        XCTAssertTrue(harness.invalidated.isEmpty)
    }

    @MainActor
    func testFailedPostDismissalReaderCheckDropsIntentAndExplicitReturnCannotOpenIt() async throws {
        let captures = try [source(), source(1, edition: "edition-B")]
        let harness = try Harness(context(captures))
        let session = try harness.makeSession()
        let compare = try XCTUnwrap(session.compare(harness.result.matches[1].id))
        await compare.value
        let pair = try XCTUnwrap(session.state.pair)
        session.recordReader(try captures[1].selection, childID: pair.id)
        harness.readError = URLError(.timedOut)
        let reader = try XCTUnwrap(session.childDidDismiss(pair.id))
        await reader.value
        XCTAssertTrue(harness.opened.isEmpty)
        XCTAssertTrue(harness.restored.isEmpty)
        XCTAssertNil(session.state.pair)
        XCTAssertEqual(harness.reads.count, 2)
        XCTAssertFalse(session.state.isRetired)
        harness.readError = nil
        let returned = try XCTUnwrap(session.returnToOccurrence())
        await returned.value
        XCTAssertEqual(harness.reads.count, 3)
        XCTAssertEqual(harness.restored, [harness.origin.matchID])
        XCTAssertTrue(harness.opened.isEmpty)
        XCTAssertNil(session.childDidDismiss(pair.id))
    }
}
