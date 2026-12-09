import XCTest
@testable import PinkhaKit

/// Source fixtures for the transient consumer and the UNCHANGED bookmark store.
/// The metadata fixture is only its existing protocol; it grants no native editor,
/// account, RPC or document ownership. Native/UI acceptance is separate.
@MainActor
final class PinkhaRevisionNameRemovalPresentationTests: XCTestCase {
    func testReviewCapturesTheCompleteOpaqueBookmarkAndSource() throws {
        let bookmark = row(id: "legacy:מהדורה/א", revision: "native:מקור/42",
                           name: "שָׁלוֹם — מקור 📖", date: 42.25)
        let scope = source(objectID: "object:א", spaceID: "space:ב")
        var state = PinkhaRevisionNameRemovalPresentation()
        let review = try XCTUnwrap(state.present(bookmark, scope: scope,
                                                 displayedBookmarks: [bookmark]))
        XCTAssertEqual(review.scope, scope)
        XCTAssertTrue(PinkhaRevisionNameRemovalPresentation.sameBookmark(review.bookmark, bookmark))
        XCTAssertTrue(review.bookmark.id.utf8.elementsEqual(bookmark.id.utf8))
        XCTAssertTrue(state.isConfirmationPresented)
        XCTAssertFalse(state.isRemoving)
        XCTAssertNil(state.outcome)
    }

    func testReviewRejectsEmptyIdentityRevisionNameAndSource() {
        let valid = row()
        let invalidRows = [row(id: ""), row(revision: ""), row(name: "")]
        for bookmark in invalidRows {
            var state = PinkhaRevisionNameRemovalPresentation()
            XCTAssertNil(state.present(bookmark, scope: source(), displayedBookmarks: [bookmark]))
            XCTAssertNil(state.review)
        }
        for scope in [source(objectID: ""), source(spaceID: "")] {
            var state = PinkhaRevisionNameRemovalPresentation()
            XCTAssertNil(state.present(valid, scope: scope, displayedBookmarks: [valid]))
            XCTAssertNil(state.review)
        }
    }

    func testMissingRowOrChangedRevisionNameDateCannotBecomeConsent() {
        let expected = row()
        let changedRows = [row(revision: "other-native"), row(name: "שם אחר"), row(date: 43)]
        XCTAssertFalse(PinkhaRevisionNameRemovalPresentation.containsExactBookmark(expected, in: []))
        for changed in changedRows {
            var state = PinkhaRevisionNameRemovalPresentation()
            XCTAssertNil(state.present(expected, scope: source(), displayedBookmarks: [changed]))
            XCTAssertFalse(PinkhaRevisionNameRemovalPresentation.sameBookmark(expected, changed))
        }
    }

    func testCanonicallyEqualButByteDistinctIDsAreNotTheReviewedRow() {
        let expected = row(id: "\u{00E9}")
        let changed = row(id: "e\u{0301}")
        XCTAssertEqual(expected.id, changed.id, "Swift String equality is the unchanged store's ID contract")
        XCTAssertFalse(expected.id.utf8.elementsEqual(changed.id.utf8))
        XCTAssertFalse(PinkhaRevisionNameRemovalPresentation.containsExactBookmark(expected, in: [changed]))
        var state = PinkhaRevisionNameRemovalPresentation()
        XCTAssertNil(state.present(expected, scope: source(), displayedBookmarks: [changed]))
    }

    func testCanonicallyEqualButByteDistinctRevisionAndNameAreRejected() {
        let expectedRevision = row(revision: "\u{00E9}")
        let changedRevision = row(revision: "e\u{0301}")
        let expectedName = row(name: "\u{FB2A}")
        let changedName = row(name: "\u{05E9}\u{05C1}")
        XCTAssertEqual(expectedRevision.nativeRevisionID, changedRevision.nativeRevisionID)
        XCTAssertEqual(expectedName.name, changedName.name)
        XCTAssertFalse(PinkhaRevisionNameRemovalPresentation.sameBookmark(expectedRevision, changedRevision))
        XCTAssertFalse(PinkhaRevisionNameRemovalPresentation.sameBookmark(expectedName, changedName))
        XCTAssertFalse(PinkhaRevisionNameRemovalPresentation.containsExactBookmark(
            expectedRevision, in: [changedRevision]))
        XCTAssertFalse(PinkhaRevisionNameRemovalPresentation.containsExactBookmark(expectedName, in: [changedName]))
    }

    func testDuplicateExactAndCanonicalIDsAreAmbiguousEvenWhenSelectedRowExists() {
        let selected = row(id: "\u{00E9}")
        let canonicalOther = row(id: "e\u{0301}", name: "אחר")
        for rows in [[selected, selected], [selected, canonicalOther], [canonicalOther, selected]] {
            XCTAssertFalse(PinkhaRevisionNameRemovalPresentation.containsExactBookmark(selected, in: rows))
            var state = PinkhaRevisionNameRemovalPresentation()
            XCTAssertNil(state.present(selected, scope: source(), displayedBookmarks: rows))
        }
    }

    func testScopeRequiresActualControllerPresentationHistoryAndSourceBytes() {
        let controller = UUID(), presentation = UUID(), history = UUID()
        let original = source(controller: controller, presentation: presentation, history: history,
                              objectID: "\u{00E9}", spaceID: "\u{00E9}")
        let altered = [
            source(controller: UUID(), presentation: presentation, history: history,
                   objectID: "\u{00E9}", spaceID: "\u{00E9}"),
            source(controller: controller, presentation: UUID(), history: history,
                   objectID: "\u{00E9}", spaceID: "\u{00E9}"),
            source(controller: controller, presentation: presentation, history: UUID(),
                   objectID: "\u{00E9}", spaceID: "\u{00E9}"),
            source(controller: controller, presentation: presentation, history: history,
                   objectID: "e\u{0301}", spaceID: "\u{00E9}"),
            source(controller: controller, presentation: presentation, history: history,
                   objectID: "\u{00E9}", spaceID: "e\u{0301}")
        ]
        for scope in altered { XCTAssertNotEqual(original, scope) }
        XCTAssertEqual(original, source(controller: controller, presentation: presentation, history: history,
                                        objectID: "\u{00E9}", spaceID: "\u{00E9}"))
    }

    func testCancelBeforeConfirmCannotEnterTheOriginalOperation() throws {
        let bookmark = row()
        var state = PinkhaRevisionNameRemovalPresentation()
        let review = try XCTUnwrap(state.present(bookmark, scope: source(), displayedBookmarks: [bookmark]))
        XCTAssertTrue(state.cancelConfirmation(review))
        XCTAssertNil(state.begin(review))
        XCTAssertFalse(state.isRemoving)
        XCTAssertNil(state.review)
        XCTAssertNil(state.outcome)
        XCTAssertFalse(state.requiresRefresh)
    }

    func testLateOldDialogDismissalCannotCancelNewReview() throws {
        let bookmark = row()
        let scope = source()
        var state = PinkhaRevisionNameRemovalPresentation()
        let first = try XCTUnwrap(state.present(bookmark, scope: scope, displayedBookmarks: [bookmark]))
        let second = try XCTUnwrap(state.present(bookmark, scope: scope, displayedBookmarks: [bookmark]))
        XCTAssertNotEqual(first.id, second.id)
        XCTAssertFalse(state.cancelConfirmation(first))
        XCTAssertNil(state.begin(first))
        XCTAssertEqual(state.review, second)
        XCTAssertTrue(state.isConfirmationPresented)
        XCTAssertNotNil(state.begin(second))
    }

    func testConfirmSynchronouslyAdmitsOnceAndIgnoresItsLateDialogSetter() throws {
        let bookmark = row()
        var state = PinkhaRevisionNameRemovalPresentation()
        let review = try XCTUnwrap(state.present(bookmark, scope: source(), displayedBookmarks: [bookmark]))
        let request = try XCTUnwrap(state.begin(review))
        XCTAssertNil(state.begin(review))
        XCTAssertFalse(state.cancelConfirmation(review))
        XCTAssertTrue(state.isCurrent(request))
        XCTAssertTrue(state.isRemoving)
        XCTAssertFalse(state.isConfirmationPresented)
        XCTAssertNil(state.present(bookmark, scope: source(), displayedBookmarks: [bookmark]))
        XCTAssertNil(state.beginRefresh(review, scope: review.scope))
    }

    func testEntryMarkerIsOnceOnlyAndAcknowledgementRequiresActualEntry() throws {
        let bookmark = row()
        var state = PinkhaRevisionNameRemovalPresentation()
        let review = try XCTUnwrap(state.present(bookmark, scope: source(), displayedBookmarks: [bookmark]))
        let request = try XCTUnwrap(state.begin(review))
        XCTAssertFalse(state.acknowledge(request))
        XCTAssertTrue(state.isRemoving)
        XCTAssertTrue(state.markOriginalOperationStarted(request))
        XCTAssertFalse(state.markOriginalOperationStarted(request))
        XCTAssertTrue(state.acknowledge(request))
        XCTAssertFalse(state.acknowledge(request))
        XCTAssertFalse(state.fail(request))
        XCTAssertEqual(state.outcome, .acknowledged)
        XCTAssertTrue(state.requiresRefresh)
        XCTAssertFalse(state.isRemoving)
    }

    func testFailureBeforeOriginalEntryRequiresFreshListAndDoesNotClaimMutation() throws {
        let bookmark = row()
        var state = PinkhaRevisionNameRemovalPresentation()
        let review = try XCTUnwrap(state.present(bookmark, scope: source(), displayedBookmarks: [bookmark]))
        let request = try XCTUnwrap(state.begin(review))
        XCTAssertTrue(state.fail(request))
        XCTAssertEqual(state.outcome, .notStarted)
        XCTAssertTrue(state.requiresRefresh)
        XCTAssertNil(state.begin(review))
        XCTAssertNil(state.present(bookmark, scope: review.scope, displayedBookmarks: [bookmark]))
        XCTAssertTrue(state.canRefresh)
    }

    func testFailureAfterOriginalEntryRemainsUnconfirmedWithoutAutomaticRetry() throws {
        let bookmark = row()
        var state = PinkhaRevisionNameRemovalPresentation()
        let review = try XCTUnwrap(state.present(bookmark, scope: source(), displayedBookmarks: [bookmark]))
        let request = try XCTUnwrap(state.begin(review))
        XCTAssertTrue(state.markOriginalOperationStarted(request))
        XCTAssertTrue(state.fail(request))
        XCTAssertEqual(state.outcome, .unconfirmed)
        XCTAssertTrue(state.requiresRefresh)
        XCTAssertNil(state.begin(review))
        XCTAssertFalse(state.markOriginalOperationStarted(request))
        XCTAssertFalse(state.acknowledge(request))
        XCTAssertEqual(state.outcome, .unconfirmed)
    }

    func testActualOwnedTaskCancellationDoesNotEraseAnObservedNormalAcknowledgement() async throws {
        let bookmark = row()
        let scope = source()
        let task = Task { @MainActor () throws -> (Bool, PinkhaRevisionNameRemovalPresentation.Outcome?, Bool) in
            var state = PinkhaRevisionNameRemovalPresentation()
            let review = try XCTUnwrap(state.present(bookmark, scope: scope, displayedBookmarks: [bookmark]))
            let request = try XCTUnwrap(state.begin(review))
            XCTAssertTrue(state.markOriginalOperationStarted(request))
            // Only this task is cancelled. No native writer or test-global state is manufactured.
            withUnsafeCurrentTask { $0?.cancel() }
            let wasCancelled = Task.isCancelled
            let acknowledged = state.acknowledge(request)
            return (wasCancelled, state.outcome, acknowledged)
        }
        let result = try await task.value
        XCTAssertTrue(result.0)
        XCTAssertEqual(result.1, .acknowledged)
        XCTAssertTrue(result.2)
    }

    func testAcknowledgementSurvivesFailedRefreshAndOnlyReadRetryIsAvailable() throws {
        let bookmark = row()
        var state = PinkhaRevisionNameRemovalPresentation()
        let review = try XCTUnwrap(state.present(bookmark, scope: source(), displayedBookmarks: [bookmark]))
        let request = try XCTUnwrap(state.begin(review))
        XCTAssertTrue(state.markOriginalOperationStarted(request))
        XCTAssertTrue(state.acknowledge(request))
        let firstRead = try XCTUnwrap(state.beginRefresh(review, scope: review.scope))
        XCTAssertTrue(state.isRefreshing)
        XCTAssertNil(state.beginRefresh(review, scope: review.scope))
        XCTAssertTrue(state.failRefresh(firstRead))
        XCTAssertEqual(state.outcome, .acknowledged)
        XCTAssertTrue(state.requiresRefresh)
        XCTAssertTrue(state.canRefresh)
        XCTAssertNil(state.begin(review))
        let retry = try XCTUnwrap(state.beginRefresh(review, scope: review.scope))
        XCTAssertNotEqual(firstRead.id, retry.id)
        XCTAssertTrue(state.completeRefresh(retry, bookmarks: []))
        XCTAssertEqual(state.outcome, .acknowledged)
        XCTAssertFalse(state.requiresRefresh)
        XCTAssertEqual(state.selectedNameIsPresentAfterRefresh, false)
        XCTAssertFalse(state.canRefresh)
    }

    func testRefreshRejectsForeignSourceWithoutReplacingTheReadRequest() throws {
        let bookmark = row()
        let scope = source()
        var state = PinkhaRevisionNameRemovalPresentation()
        let review = try XCTUnwrap(state.present(bookmark, scope: scope, displayedBookmarks: [bookmark]))
        let request = try XCTUnwrap(state.begin(review))
        XCTAssertTrue(state.fail(request))
        XCTAssertNil(state.beginRefresh(review, scope: source()))
        XCTAssertFalse(state.isRefreshing)
        let read = try XCTUnwrap(state.beginRefresh(review, scope: scope))
        XCTAssertTrue(state.isCurrent(read))
        XCTAssertEqual(state.outcome, .notStarted)
    }

    func testFreshPresenceDoesNotReverseEarlierAcknowledgementOrResubmitRemoval() throws {
        let bookmark = row()
        var state = PinkhaRevisionNameRemovalPresentation()
        let review = try XCTUnwrap(state.present(bookmark, scope: source(), displayedBookmarks: [bookmark]))
        let request = try XCTUnwrap(state.begin(review))
        XCTAssertTrue(state.markOriginalOperationStarted(request))
        XCTAssertTrue(state.acknowledge(request))
        let read = try XCTUnwrap(state.beginRefresh(review, scope: review.scope))
        XCTAssertTrue(state.completeRefresh(read, bookmarks: [bookmark]))
        XCTAssertEqual(state.selectedNameIsPresentAfterRefresh, true)
        XCTAssertEqual(state.outcome, .acknowledged)
        XCTAssertNil(state.begin(review))
        let freshChoice = try XCTUnwrap(state.present(bookmark, scope: review.scope,
                                                     displayedBookmarks: [bookmark]))
        XCTAssertNotEqual(freshChoice.id, review.id)
        XCTAssertTrue(state.isConfirmationPresented, "Another mutation requires new explicit consent")
        XCTAssertNil(state.outcome)
    }

    func testUnconfirmedOutcomeRemainsUnconfirmedAfterFreshAbsence() throws {
        let bookmark = row()
        var state = PinkhaRevisionNameRemovalPresentation()
        let review = try XCTUnwrap(state.present(bookmark, scope: source(), displayedBookmarks: [bookmark]))
        let request = try XCTUnwrap(state.begin(review))
        XCTAssertTrue(state.markOriginalOperationStarted(request))
        XCTAssertTrue(state.fail(request))
        let read = try XCTUnwrap(state.beginRefresh(review, scope: review.scope))
        XCTAssertTrue(state.completeRefresh(read, bookmarks: []))
        XCTAssertEqual(state.selectedNameIsPresentAfterRefresh, false)
        XCTAssertEqual(state.outcome, .unconfirmed, "A later read is not a missing per-call acknowledgement")
        XCTAssertFalse(state.requiresRefresh)
        XCTAssertNil(state.begin(review))
    }

    func testRetirementKeepsUnfinishedRemovalUntilActualCompletionWithoutPublishing() throws {
        let bookmark = row()
        var state = PinkhaRevisionNameRemovalPresentation()
        let review = try XCTUnwrap(state.present(bookmark, scope: source(), displayedBookmarks: [bookmark]))
        let request = try XCTUnwrap(state.begin(review))
        XCTAssertTrue(state.markOriginalOperationStarted(request))
        state.retire()
        XCTAssertNil(state.review)
        XCTAssertTrue(state.isRemoving, "Retirement is not actual operation completion")
        XCTAssertNil(state.present(bookmark, scope: source(), displayedBookmarks: [bookmark]))
        XCTAssertFalse(state.acknowledge(request), "An old completion cannot publish into a retired presentation")
        XCTAssertFalse(state.isRemoving)
        XCTAssertNil(state.outcome)
        XCTAssertNotNil(state.present(bookmark, scope: source(), displayedBookmarks: [bookmark]))
    }

    func testRetiredFailureReleasesOnlyItsOwnRequestAndCannotCompleteReplacement() throws {
        let bookmark = row()
        var state = PinkhaRevisionNameRemovalPresentation()
        let oldReview = try XCTUnwrap(state.present(bookmark, scope: source(), displayedBookmarks: [bookmark]))
        let oldRequest = try XCTUnwrap(state.begin(oldReview))
        state.retire()
        XCTAssertFalse(state.fail(oldRequest))
        XCTAssertFalse(state.isRemoving)
        let newReview = try XCTUnwrap(state.present(bookmark, scope: source(), displayedBookmarks: [bookmark]))
        let newRequest = try XCTUnwrap(state.begin(newReview))
        XCTAssertFalse(state.fail(oldRequest))
        XCTAssertFalse(state.acknowledge(oldRequest))
        XCTAssertTrue(state.isCurrent(newRequest))
        XCTAssertNil(state.outcome)
        XCTAssertTrue(state.markOriginalOperationStarted(newRequest))
        XCTAssertTrue(state.acknowledge(newRequest))
    }

    func testLateReadCannotPublishToReplacementPresentation() throws {
        let bookmark = row()
        var state = PinkhaRevisionNameRemovalPresentation()
        let oldReview = try XCTUnwrap(state.present(bookmark, scope: source(), displayedBookmarks: [bookmark]))
        let oldRequest = try XCTUnwrap(state.begin(oldReview))
        XCTAssertTrue(state.fail(oldRequest))
        let oldRead = try XCTUnwrap(state.beginRefresh(oldReview, scope: oldReview.scope))
        state.retire()
        // The App separately retains its actual read task and own busy lease.
        // This value only proves that retired UI publication is rejected.
        let newReview = try XCTUnwrap(state.present(bookmark, scope: source(), displayedBookmarks: [bookmark]))
        XCTAssertFalse(state.completeRefresh(oldRead, bookmarks: []))
        XCTAssertFalse(state.failRefresh(oldRead))
        XCTAssertEqual(state.review, newReview)
        XCTAssertNil(state.outcome)
        XCTAssertNil(state.selectedNameIsPresentAfterRefresh)
    }

    func testOldRefreshCompletionCannotClearANewerRefreshFailure() throws {
        let bookmark = row()
        var state = PinkhaRevisionNameRemovalPresentation()
        let review = try XCTUnwrap(state.present(bookmark, scope: source(), displayedBookmarks: [bookmark]))
        let request = try XCTUnwrap(state.begin(review))
        XCTAssertTrue(state.fail(request))
        let first = try XCTUnwrap(state.beginRefresh(review, scope: review.scope))
        XCTAssertTrue(state.failRefresh(first))
        let second = try XCTUnwrap(state.beginRefresh(review, scope: review.scope))
        XCTAssertFalse(state.completeRefresh(first, bookmarks: []))
        XCTAssertTrue(state.isCurrent(second))
        XCTAssertTrue(state.failRefresh(second))
        XCTAssertFalse(state.completeRefresh(first, bookmarks: []))
        XCTAssertTrue(state.requiresRefresh)
        XCTAssertEqual(state.outcome, .notStarted)
    }

    func testOriginalStoreAt256RequiresExplicitRemovalAndKeepsEveryOtherCompleteEntry() async throws {
        let metadata = RemovalMetadataFixture()
        let store = PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o")
        let all = (0..<256).map { index in
            row(id: "edition:\(index)", revision: "native:\(index)",
                name: "מקור \(index) 📖", date: Double(index) + 0.25)
        }
        try await store.merge(all)
        let originalWire = try XCTUnwrap(metadata.value)
        do {
            _ = try await store.save(nativeRevisionID: "native:new", name: "חדש")
            XCTFail("The unchanged 256 bookmark limit must refuse a 257th name")
        } catch { XCTAssertEqual(error as? PinkhaRevisionError, .tooManyBookmarks) }
        XCTAssertTrue(metadata.value?.utf8.elementsEqual(originalWire.utf8) == true)
        XCTAssertEqual(metadata.writes, 1)

        let selected = all[128]
        var state = PinkhaRevisionNameRemovalPresentation()
        let displayed = try await store.list()
        let review = try XCTUnwrap(state.present(selected, scope: source(), displayedBookmarks: displayed))
        let request = try XCTUnwrap(state.begin(review))
        let fresh = try await store.list()
        XCTAssertTrue(PinkhaRevisionNameRemovalPresentation.containsExactBookmark(review.bookmark, in: fresh))
        XCTAssertTrue(state.markOriginalOperationStarted(request))
        try await store.remove(id: review.bookmark.id)
        XCTAssertTrue(state.acknowledge(request))
        let remaining = try await PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o").list()
        let expected = all.enumerated().filter { $0.offset != 128 }.map(\.element)
        XCTAssertEqual(remaining.count, 255)
        for (actual, original) in zip(remaining, expected) {
            XCTAssertTrue(PinkhaRevisionNameRemovalPresentation.sameBookmark(actual, original))
        }
        let refresh = try XCTUnwrap(state.beginRefresh(review, scope: review.scope))
        XCTAssertTrue(state.completeRefresh(refresh, bookmarks: remaining))
        XCTAssertEqual(state.outcome, .acknowledged)
        XCTAssertEqual(state.selectedNameIsPresentAfterRefresh, false)
        XCTAssertEqual(metadata.writes, 2)

        let added = try await store.save(nativeRevisionID: "native:new", name: "חדש")
        let refilled = try await store.list()
        XCTAssertEqual(refilled.count, 256)
        XCTAssertEqual(refilled.last, added)
        for (actual, original) in zip(refilled.dropLast(), expected) {
            XCTAssertTrue(PinkhaRevisionNameRemovalPresentation.sameBookmark(actual, original))
        }
        do {
            _ = try await store.save(nativeRevisionID: "native:overflow", name: "עוד")
            XCTFail("Explicit removal does not increase the original capacity")
        } catch { XCTAssertEqual(error as? PinkhaRevisionError, .tooManyBookmarks) }
        XCTAssertEqual(metadata.writes, 3)
    }

    func testRemovingOneOfTwoNamesForTheSameNativeRevisionKeepsTheOtherAcrossReopen() async throws {
        let selected = row(id: "selected", revision: "native:shared", name: "מהדורה ראשונה")
        let retained = row(id: "retained", revision: "native:shared", name: "נקודת חזרה", date: 43)
        let unrelated = row(id: "other", revision: "native:other", name: "מקור אחר", date: 44)
        let metadata = RemovalMetadataFixture()
        let original = PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o")
        try await original.merge([selected, retained, unrelated])
        try await original.remove(id: selected.id)
        let reopened = try await PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o").list()
        XCTAssertEqual(reopened.count, 2)
        XCTAssertTrue(PinkhaRevisionNameRemovalPresentation.sameBookmark(reopened[0], retained))
        XCTAssertTrue(PinkhaRevisionNameRemovalPresentation.sameBookmark(reopened[1], unrelated))
        XCTAssertEqual(reopened[0].nativeRevisionID, selected.nativeRevisionID)
        XCTAssertEqual(metadata.writes, 2)
        // These are bookmark references only; this fixture makes no native history deletion claim.
    }

    func testUnknownMetadataIsPreservedAndMissingMetadataIsNotCreatedByRemoval() async throws {
        let unknownValues = [
            #"{"schema":2,"bookmarks":[]}"#,
            #"{"schema":1,"bookmarks":[],"unknown":"retain"}"#,
            #"{"schema":1,"bookmarks":[{"id":"x","nativeRevisionID":"v","name":"n","createdAt":0,"extra":1}]}"#
        ]
        for unknown in unknownValues {
            let metadata = RemovalMetadataFixture(value: unknown)
            let store = PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o")
            do {
                try await store.remove(id: "x")
                XCTFail("Unknown metadata must not be rewritten for removal")
            } catch { XCTAssertEqual(error as? PinkhaRevisionError, .unsupportedMetadata) }
            XCTAssertTrue(metadata.value?.utf8.elementsEqual(unknown.utf8) == true)
            XCTAssertEqual(metadata.casCalls, 0)
            XCTAssertEqual(metadata.writes, 0)
        }
        let missing = RemovalMetadataFixture()
        try await PinkhaRevisionBookmarkStore(metadata: missing, objectID: "o").remove(id: "absent")
        XCTAssertNil(missing.value)
        XCTAssertEqual(missing.casCalls, 0)
        XCTAssertEqual(missing.writes, 0)
    }

    func testOriginalCASConflictPreservesInterveningNamesAndRequiresReadOnlyRefresh() async throws {
        let selected = row()
        let concurrent = row(id: "concurrent", revision: "native:other", name: "מהדורה אחרת")
        let metadata = RemovalMetadataFixture()
        let store = PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o")
        try await store.merge([selected])
        let intervening = try wire([selected, concurrent])
        metadata.interveningValueAtNextCAS = intervening

        var state = PinkhaRevisionNameRemovalPresentation()
        let review = try XCTUnwrap(state.present(selected, scope: source(), displayedBookmarks: [selected]))
        let request = try XCTUnwrap(state.begin(review))
        XCTAssertTrue(state.markOriginalOperationStarted(request))
        do {
            try await store.remove(id: review.bookmark.id)
            XCTFail("The original expected-value comparison must refuse an intervening metadata change")
        } catch {
            XCTAssertEqual(error as? RemovalMetadataFixture.Failure, .conflict)
            XCTAssertTrue(state.fail(request))
        }
        XCTAssertTrue(metadata.value?.utf8.elementsEqual(intervening.utf8) == true)
        XCTAssertEqual(metadata.writes, 1)
        XCTAssertEqual(state.outcome, .unconfirmed)
        XCTAssertNil(state.begin(review))
        let read = try XCTUnwrap(state.beginRefresh(review, scope: review.scope))
        let fresh = try await store.list()
        XCTAssertTrue(state.completeRefresh(read, bookmarks: fresh))
        XCTAssertEqual(fresh, [selected, concurrent])
        XCTAssertEqual(state.selectedNameIsPresentAfterRefresh, true)
        XCTAssertEqual(state.outcome, .unconfirmed)
        XCTAssertEqual(metadata.casCalls, 2, "The read-only refresh must not retry removal")
    }

    func testMetadataWriteThenThrowIsUnconfirmedEvenWhenFreshReadFindsTheNameAbsent() async throws {
        let selected = row()
        let retained = row(id: "keep", revision: "native:keep", name: "להשאיר")
        let metadata = RemovalMetadataFixture()
        let store = PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o")
        try await store.merge([selected, retained])
        metadata.throwAfterNextWrite = true
        var state = PinkhaRevisionNameRemovalPresentation()
        let review = try XCTUnwrap(state.present(selected, scope: source(),
                                                 displayedBookmarks: [selected, retained]))
        let request = try XCTUnwrap(state.begin(review))
        XCTAssertTrue(state.markOriginalOperationStarted(request))
        do {
            try await store.remove(id: review.bookmark.id)
            XCTFail("An error after protocol metadata write is not a normal acknowledgement")
        } catch {
            XCTAssertEqual(error as? RemovalMetadataFixture.Failure, .afterWrite)
            XCTAssertTrue(state.fail(request))
        }
        XCTAssertEqual(state.outcome, .unconfirmed)
        XCTAssertEqual(metadata.writes, 2)
        let fresh = try await store.list()
        XCTAssertEqual(fresh, [retained])
        let read = try XCTUnwrap(state.beginRefresh(review, scope: review.scope))
        XCTAssertTrue(state.completeRefresh(read, bookmarks: fresh))
        XCTAssertEqual(state.outcome, .unconfirmed)
        XCTAssertEqual(state.selectedNameIsPresentAfterRefresh, false)
        XCTAssertEqual(metadata.casCalls, 2)
    }

    func testMissingSelectedIDDoesNotRemoveAnotherBookmarkInTheOriginalStore() async throws {
        let retained = row(id: "retained")
        let metadata = RemovalMetadataFixture()
        let store = PinkhaRevisionBookmarkStore(metadata: metadata, objectID: "o")
        try await store.merge([retained])
        let raw = try XCTUnwrap(metadata.value)
        try await store.remove(id: "missing")
        XCTAssertTrue(metadata.value?.utf8.elementsEqual(raw.utf8) == true)
        XCTAssertEqual(metadata.casCalls, 1)
        XCTAssertEqual(metadata.writes, 1)
        let remaining = try await store.list()
        XCTAssertEqual(remaining, [retained])
    }

    private func row(id: String = "legacy:bookmark", revision: String = "native:revision",
                     name: String = "מָקוֹר 📖", date: TimeInterval = 42) -> PinkhaRevisionBookmark {
        .init(id: id, nativeRevisionID: revision, name: name,
              createdAt: Date(timeIntervalSinceReferenceDate: date))
    }

    private func source(controller: UUID = UUID(), presentation: UUID = UUID(),
                        history: UUID = UUID(), objectID: String = "o", spaceID: String = "s")
        -> PinkhaRevisionNameRemovalPresentation.Scope {
        .init(controllerID: controller, presentationID: presentation, historyGeneration: history,
              objectID: objectID, spaceID: spaceID)
    }

    private func wire(_ rows: [PinkhaRevisionBookmark]) throws -> String {
        let values: [[String: Any]] = rows.map {
            ["id": $0.id, "nativeRevisionID": $0.nativeRevisionID, "name": $0.name,
             "createdAt": $0.createdAt.timeIntervalSinceReferenceDate]
        }
        let data = try JSONSerialization.data(withJSONObject: ["schema": 1, "bookmarks": values],
                                               options: [.sortedKeys])
        return String(decoding: data, as: UTF8.self)
    }
}

@MainActor
private final class RemovalMetadataFixture: PinkhaResearchMetadataStore {
    enum Failure: Error, Equatable { case conflict, afterWrite }
    var value: String?
    var reads = 0
    var casCalls = 0
    var writes = 0
    var interveningValueAtNextCAS: String?
    var throwAfterNextWrite = false

    init(value: String? = nil) { self.value = value }

    func read(blockID: String, key: String) async throws -> String? {
        reads += 1
        return value
    }

    func compareAndSet(blockID: String, key: String, expected: String?, replacement: String?) async throws {
        casCalls += 1
        if let interveningValueAtNextCAS {
            value = interveningValueAtNextCAS
            self.interveningValueAtNextCAS = nil
        }
        guard sameBytes(value, expected) else { throw Failure.conflict }
        value = replacement
        writes += 1
        if throwAfterNextWrite {
            throwAfterNextWrite = false
            throw Failure.afterWrite
        }
    }

    func liveBlockIDs() async throws -> Set<String> { ["o"] }

    private func sameBytes(_ lhs: String?, _ rhs: String?) -> Bool {
        switch (lhs, rhs) {
        case (nil, nil): true
        case let (.some(lhs), .some(rhs)): lhs.utf8.elementsEqual(rhs.utf8)
        default: false
        }
    }
}
