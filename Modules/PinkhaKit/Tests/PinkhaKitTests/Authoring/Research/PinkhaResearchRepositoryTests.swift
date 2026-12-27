import XCTest
import CryptoKit
@testable import PinkhaKit
import TorahInspectorCore

/// Component tests for metadata behavior. Native Object.Show/Undo/ACL acceptance is separate.
@MainActor
final class PinkhaResearchRepositoryTests: XCTestCase {
    private func source(_ ref: String = "Genesis 1:1", title: String = "בראשית א׳ א׳") -> TorahAssociationItem {
        .init(id: ref, kind: .ref, role: .context, providerID: "sefaria",
              externalID: ref, canonicalKey: ref, labelHe: title, labelEn: ref)
    }

    private func environment() throws -> (ResearchTestStore, ResearchTestAssociations, PinkhaResearchRepository) {
        let store = ResearchTestStore()
        let associations = ResearchTestAssociations()
        return (store, associations,
                try PinkhaResearchRepository(spaceID: "space", objectID: "doc", store: store, associations: associations))
    }

    func testBasketPersistsOnlyCanonicalRelationIdentityAndRemovalKeepsRelation() async throws {
        let (store, associations, repository) = try environment()
        let entry = try PinkhaCollectedSource(association: source())
        _ = try await repository.collect(entry)
        let raw = try XCTUnwrap(store.values["doc"]?[PinkhaResearchRepository.basketKey])
        XCTAssertFalse(raw.contains("canonicalKey"))
        XCTAssertFalse(raw.contains("labelHe"))
        let count = await associations.count
        XCTAssertEqual(count, 1)
        var changed = source(title: "כותרת מעודכנת")
        changed.unknownFields["future"] = .string("retained")
        _ = try await associations.updateAssociation(changed, target: .object(objectId: "doc"), spaceId: "space")
        let loaded = try await repository.sources()
        XCTAssertEqual(loaded.first?.association.labelHe, "כותרת מעודכנת")
        XCTAssertEqual(loaded.first?.association.unknownFields["future"], .string("retained"))
        try await repository.removeSource(id: entry.id)
        let remaining = try await repository.sources()
        let relationCount = await associations.count
        XCTAssertTrue(remaining.isEmpty)
        XCTAssertEqual(relationCount, 1)
    }

    func testBasketDeduplicatesAndReopensWithNativeOrderAndGroups() async throws {
        let (store, associations, repository) = try environment()
        let first = try PinkhaCollectedSource(association: source())
        let second = try PinkhaCollectedSource(association: source("Genesis 1:2"))
        _ = try await repository.collect(first)
        _ = try await repository.collect(try PinkhaCollectedSource(association: source()))
        _ = try await repository.collect(second)
        try await repository.moveSource(id: second.id, to: 0)
        try await repository.groupSource(id: second.id, group: "בריאת העולם")
        let reopened = try PinkhaResearchRepository(spaceID: "space", objectID: "doc", store: store, associations: associations)
        let loaded = try await reopened.sources()
        XCTAssertEqual(loaded.map(\.id), [second.id, first.id])
        XCTAssertEqual(loaded.first?.group, "בריאת העולם")
    }

    func testBasketFromBlockQuoteKeepsOriginalLocationAndDoesNotRetainDeniedText() async throws {
        let (store, associations, repository) = try environment()
        var quote = source()
        quote.id = "native-block-quote"
        quote.role = .sourceQuote
        quote.providerPayload = "provider excerpt requiring retention permission"
        quote.customMetadata = ["snapshotText": "private excerpt requiring retention permission", "license": "restricted"]
        quote.unknownFields["futureText"] = .string("future provider text")
        _ = try await associations.addAssociation(quote, target: .block(objectId: "doc", blockId: "p1"), spaceId: "space")
        let collected = try await repository.collect(PinkhaCollectedSource(association: quote))
        XCTAssertEqual(collected.association.role, .context)
        XCTAssertNotEqual(collected.association.id, quote.id)
        XCTAssertEqual(collected.association.providerID, quote.providerID)
        XCTAssertEqual(collected.association.canonicalKey, quote.canonicalKey)
        XCTAssertNil(collected.excerpt)
        XCTAssertNil(collected.association.providerPayload)
        XCTAssertNil(collected.association.customMetadata)
        XCTAssertTrue(collected.association.unknownFields.isEmpty)
        let original = try await associations.listBlockAssociations(objectId: "doc", blockId: "p1", spaceId: "space")
        XCTAssertEqual(original, [quote])
        let raw = try XCTUnwrap(store.values["doc"]?[PinkhaResearchRepository.basketKey])
        XCTAssertFalse(raw.contains("retention permission"))
        XCTAssertFalse(raw.contains("future provider text"))

        var existingContext = collected.association
        existingContext.labelHe = "original label"
        existingContext.unknownFields["future"] = .string("preserved")
        _ = try await associations.updateAssociation(existingContext, target: .object(objectId: "doc"), spaceId: "space")
        let permitted = TorahSourceTransfer(providerID: quote.providerID, canonicalRef: quote.canonicalKey,
            hebrewRef: nil, text: "permitted captured edition", versionTitle: "Edition", license: "CC-BY")
        _ = try await repository.collect(PinkhaCollectedSource(association: quote, excerpt: permitted,
            permitsExcerptRetention: true))
        let unchanged = try await associations.listDocumentAssociations(objectId: "doc", spaceId: "space")
        XCTAssertEqual(unchanged, [existingContext])
        let stillOriginal = try await associations.listBlockAssociations(objectId: "doc", blockId: "p1", spaceId: "space")
        XCTAssertEqual(stillOriginal, [quote])
    }

    func testExcerptRequiresExplicitRetentionAndExactCanonicalSource() throws {
        let transfer = TorahSourceTransfer(providerID: "sefaria", canonicalRef: "Genesis 1:1",
                                           hebrewRef: "בראשית א׳ א׳", text: "בְּרֵאשִׁית", license: "CC-BY")
        XCTAssertThrowsError(try PinkhaCollectedSource(association: source(), excerpt: transfer)) {
            XCTAssertEqual($0 as? PinkhaResearchError, .excerptRetentionNotAllowed)
        }
        let captured = try PinkhaCollectedSource(association: source(), excerpt: transfer, permitsExcerptRetention: true)
        XCTAssertEqual(captured.excerpt, transfer)
        XCTAssertThrowsError(try PinkhaCollectedSource(association: source("Genesis 1:2"), excerpt: transfer,
                                                       permitsExcerptRetention: true)) {
            XCTAssertEqual($0 as? PinkhaResearchError, .invalidSource)
        }
    }

    func testQuestionRejectsForeignSpaceAnchor() throws {
        let anchor = try PinkhaSemanticTextAnchor(spaceID: "other", objectID: "doc")
        XCTAssertThrowsError(try PinkhaOpenQuestion(spaceID: "space", objectID: "doc", blockID: "p1",
                                                   anchor: anchor, text: "קושיה")) {
            XCTAssertEqual($0 as? PinkhaResearchError, .invalidScope)
        }
    }

    func testCapturedVersionsKeepTheirActualTextAndDoNotDeduplicate() async throws {
        let (_, _, repository) = try environment()
        let firstTransfer = TorahSourceTransfer(providerID: "sefaria", canonicalRef: "Genesis 1:1",
            hebrewRef: "בראשית א׳ א׳", text: "נוסח ראשון", versionTitle: "Edition A", license: "CC-BY", direction: "rtl")
        let secondTransfer = TorahSourceTransfer(providerID: "sefaria", canonicalRef: "Genesis 1:1",
            hebrewRef: "בראשית א׳ א׳", text: "נוסח שני", versionTitle: "Edition B", license: "CC-BY", direction: "rtl")
        let first = try PinkhaCollectedSource(association: source(), excerpt: firstTransfer, permitsExcerptRetention: true)
        let second = try PinkhaCollectedSource(association: source(), excerpt: secondTransfer, permitsExcerptRetention: true)
        _ = try await repository.collect(first)
        _ = try await repository.collect(second)
        let loaded = try await repository.sources()
        XCTAssertEqual(loaded.count, 2)
        XCTAssertEqual(loaded[0].capturedDocument?.segments.first?.text, "נוסח ראשון")
        XCTAssertEqual(loaded[1].capturedDocument?.segments.first?.text, "נוסח שני")
        XCTAssertEqual(loaded[1].capturedDocument?.version.versionTitle, "Edition B")
        XCTAssertEqual(loaded[1].capturedDocument?.version.license, "CC-BY")
    }

    func testCapturedSourceIdentitySurvivesReopenAndComparisonNavigation() async throws {
        let (_, _, repository) = try environment()
        func context(edition: String, generation: String = "installation-1",
                     ref: String = "Genesis 1") -> TorahSourceReference {
            .init(providerID: "sefaria", stableBookID: "Genesis", editionID: edition,
                  profileID: "original-profile", generationID: generation,
                  canonicalRef: ref, sectionRef: "Genesis 1")
        }
        func captured(_ provenance: TorahSourceReference?) throws -> PinkhaCollectedSource {
            let transfer = TorahSourceTransfer(providerID: "sefaria", canonicalRef: "Genesis 1:1",
                hebrewRef: "בראשית א:א", sectionRef: "Genesis 1", text: "בְּרֵאשִׁית",
                versionTitle: "Same displayed title", license: "CC-BY", direction: "rtl",
                sourceContext: provenance)
            return try PinkhaCollectedSource(association: source(), excerpt: transfer,
                                             permitsExcerptRetention: true)
        }
        let firstContext = context(edition: "edition-A")
        let secondContext = context(edition: "edition-B")
        let first = try captured(firstContext)
        let second = try captured(secondContext)
        _ = try await repository.collect(first)
        _ = try await repository.collect(second)
        _ = try await repository.collect(captured(firstContext))
        let reopened = try await repository.sources()
        // Identical displayed titles/text do not merge distinct original editions.
        XCTAssertEqual(reopened.map(\.id), [first.id, second.id])
        XCTAssertEqual(reopened.map { $0.excerpt?.sourceContext }, [firstContext, secondContext])

        for item in reopened {
            let document = try XCTUnwrap(item.capturedDocument)
            let provenance = try XCTUnwrap(item.excerpt?.sourceContext)
            XCTAssertEqual(document.resolvedSource, provenance)
            XCTAssertEqual(try item.transferForInsertion().sourceContext, provenance)
            XCTAssertEqual(document.segments.first?.text, "בְּרֵאשִׁית")
            let basket = try item.selection
            let header = try item.readingSelection(document: document)
            let segment = try item.readingSelection(document: document,
                                                     preferredSegmentRef: document.segments.first?.id)
            for selection in [basket, header, segment] {
                XCTAssertTrue(selection.requiresExactSource)
                XCTAssertEqual(selection.canonicalRef, "Genesis 1:1")
                XCTAssertEqual(selection.preferredSegmentRef, "Genesis 1:1")
                XCTAssertEqual(selection.sourceContext, provenance)
                // The actual read was a section. No segment range or identity is invented.
                XCTAssertNil(selection.expectedSource)
            }
        }

        let exactContext = context(edition: "edition-A", ref: "Genesis 1:1")
        let exact = try captured(exactContext).selection
        XCTAssertEqual(exact.expectedSource, exactContext)
        XCTAssertEqual(exact.sourceContext, exactContext)
        XCTAssertFalse(first.representsSameCapture(as: try captured(context(
            edition: "edition-A", generation: "installation-2"))))
        let nfc = try captured(context(edition: "caf\u{00E9}"))
        let nfd = try captured(context(edition: "cafe\u{0301}"))
        XCTAssertFalse(nfc.representsSameCapture(as: nfd))
        XCTAssertThrowsError(try first.readingSelection(document: second.capturedDocument)) {
            XCTAssertEqual($0 as? PinkhaResearchError, .invalidSource)
        }
        let legacy = try captured(nil)
        XCTAssertEqual(legacy.capturedDocument?.segments.first?.text, "בְּרֵאשִׁית")
        XCTAssertThrowsError(try legacy.selection) {
            XCTAssertEqual($0 as? PinkhaResearchError, .sourceEditionUnavailable)
        }
    }

    func testLinkOnlyKeepsExactEditionWithoutRetainingProtectedText() async throws {
        let (store, associations, repository) = try environment()
        func context(_ edition: String) -> TorahSourceReference {
            .init(providerID: "sefaria", stableBookID: "Genesis", editionID: edition,
                  profileID: "original-profile", generationID: "installation-1",
                  canonicalRef: "Genesis 1:1", sectionRef: "Genesis 1", startLine: 0, endLine: 0)
        }
        let privateText = "protected original provider excerpt"
        let privatePayload = "protected raw provider payload"
        func link(_ context: TorahSourceReference) throws -> PinkhaCollectedSource {
            let transfer = TorahSourceTransfer(providerID: "sefaria", canonicalRef: "Genesis 1:1",
                hebrewRef: "בראשית א:א", sectionRef: "Genesis 1", text: privateText,
                versionTitle: "Protected edition title", license: "No excerpt retention",
                rawProviderPayload: privatePayload, sourceContext: context)
            // This is the real product's no-retention input: identity only.
            return try PinkhaCollectedSource(association: source(), sourceContext: transfer.sourceContext)
        }
        let first = try link(context("edition-A"))
        let second = try link(context("edition-B"))
        _ = try await repository.collect(first)
        _ = try await repository.collect(second)
        _ = try await repository.collect(link(context("edition-A")))
        let reopened = try await repository.sources()
        XCTAssertEqual(reopened.map(\.id), [first.id, second.id])
        for (item, expected) in zip(reopened, [context("edition-A"), context("edition-B")]) {
            XCTAssertNil(item.excerpt)
            XCTAssertNil(item.capturedDocument)
            XCTAssertEqual(item.sourceContext, expected)
            let selection = try item.selection
            XCTAssertEqual(selection.expectedSource, expected)
            XCTAssertEqual(selection.sourceContext, expected)
            XCTAssertEqual(selection.canonicalRef, "Genesis 1:1")
            XCTAssertThrowsError(try item.transferForInsertion()) {
                XCTAssertEqual($0 as? PinkhaResearchError, .missingItem)
            }
        }
        let raw = try XCTUnwrap(store.values["doc"]?[PinkhaResearchRepository.basketKey])
        XCTAssertTrue(raw.contains("sourceContext"))
        for forbidden in [privateText, privatePayload, "Protected edition title", "snapshotText", "providerPayload"] {
            XCTAssertFalse(raw.contains(forbidden))
        }
        let canonical = try await associations.listDocumentAssociations(objectId: "doc", spaceId: "space")
        XCTAssertEqual(canonical.count, 1)
        XCTAssertNil(canonical.first?.providerPayload)
        XCTAssertNil(canonical.first?.customMetadata)

        // A real original quote can supply its existing recorded edition without
        // copying its protected text/payload into the new basket record.
        var quote = source()
        quote.role = .sourceQuote
        quote.providerPayload = privatePayload
        let identity = try TorahNoteSourceIdentity(source: context("edition-A"))
        quote.customMetadata = [TorahNoteSourceIdentity.metadataKey: try identity.encodedMetadata(),
                                "snapshotText": privateText]
        let quoteLink = try PinkhaCollectedSource(association: quote)
        XCTAssertNil(quoteLink.excerpt)
        XCTAssertEqual(quoteLink.sourceContext, identity.persistentSource)

        // Missing optional identity remains readable under the existing v1
        // metadata format; it is never upgraded to a fabricated edition.
        var envelope = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(raw.utf8)) as? [String: Any])
        var values = try XCTUnwrap(envelope["value"] as? [[String: Any]])
        values[0].removeValue(forKey: "sourceContext")
        envelope["value"] = values
        store.values["doc"]?[PinkhaResearchRepository.basketKey] = String(decoding:
            try JSONSerialization.data(withJSONObject: envelope, options: [.sortedKeys]), as: UTF8.self)
        let oldAndNew = try await repository.sources()
        XCTAssertEqual(oldAndNew.map(\.id), [first.id, second.id])
        XCTAssertNil(oldAndNew[0].sourceContext)
        XCTAssertFalse(try oldAndNew[0].selection.requiresExactSource)
        XCTAssertEqual(oldAndNew[1].sourceContext, context("edition-B"))
    }

    func testCaptureKeepsExactNiqqudBytesAndLicenseProvenance() async throws {
        let (_, _, repository) = try environment()
        let firstText = "א\u{05B7}\u{05BC}"
        let secondText = "א\u{05BC}\u{05B7}"
        // Swift equality normalizes combining marks; source preservation must not.
        XCTAssertEqual(firstText, secondText)
        XCTAssertNotEqual(Data(firstText.utf8), Data(secondText.utf8))
        for (text, license) in [(firstText, "CC-BY"), (secondText, "CC-BY"), (firstText, "CC0")] {
            let transfer = TorahSourceTransfer(providerID: "sefaria", canonicalRef: "Genesis 1:1",
                hebrewRef: nil, text: text, versionTitle: "Original", license: license)
            _ = try await repository.collect(PinkhaCollectedSource(association: source(),
                excerpt: transfer, permitsExcerptRetention: true))
        }
        let loaded = try await repository.sources()
        XCTAssertEqual(loaded.count, 3)
        XCTAssertEqual(loaded.compactMap { $0.excerpt.map { Data($0.text.utf8) } },
                       [Data(firstText.utf8), Data(secondText.utf8), Data(firstText.utf8)])
        XCTAssertEqual(loaded.compactMap { $0.excerpt?.license }, ["CC-BY", "CC-BY", "CC0"])
    }

    func testConfirmedQuestionRemovalPreservesOtherQuestionsBlockAndCanonicalLinks() async throws {
        let (store, associations, repository) = try environment()
        let captured = try PinkhaCollectedSource(association: source())
        _ = try await repository.collect(captured)
        let basketBefore = store.values["doc"]
        let question = try PinkhaOpenQuestion(spaceID: "space", objectID: "doc", blockID: "p1",
            text: "קושיה להסרה", resolution: "תירוץ ארוך שנקרא במלואו",
            createdAt: Date(timeIntervalSince1970: 5100))
        let sibling = try PinkhaOpenQuestion(spaceID: "space", objectID: "doc", blockID: "p1",
            text: "קושיה אחרת באותו בלוק", createdAt: Date(timeIntervalSince1970: 5101))
        store.live.insert("p2")
        let otherBlock = try PinkhaOpenQuestion(spaceID: "space", objectID: "doc", blockID: "p2",
            text: "קושיה בבלוק אחר", createdAt: Date(timeIntervalSince1970: 5102))
        for item in [question, sibling, otherBlock] { try await repository.addQuestion(item) }
        store.values["p1", default: [:]]["unrelated"] = "original native metadata"
        let otherBlockBefore = store.values["p2"]
        let request = try PinkhaResearchQuestionRemoval.Request(question: question)
        let current = try await repository.questions()
        let expected = try request.validatedQuestion(in: current, spaceID: "space", objectID: "doc")
        try await repository.removeQuestion(expected)
        let remaining = try await repository.questions()
        XCTAssertEqual(Set(remaining.map(\.id)), Set([sibling.id, otherBlock.id]))
        XCTAssertEqual(remaining.first { $0.id == sibling.id }, sibling)
        XCTAssertEqual(store.values["doc"], basketBefore)
        XCTAssertEqual(store.values["p2"], otherBlockBefore)
        XCTAssertEqual(store.values["p1"]?["unrelated"], "original native metadata")
        XCTAssertTrue(store.live.contains("p1"))
        let relationCount = await associations.count
        XCTAssertEqual(relationCount, 1)
    }

    func testConfirmedQuestionRemovalRefusesNewerSnapshotAndUncertainRetry() async throws {
        let (store, _, repository) = try environment()
        let question = try PinkhaOpenQuestion(spaceID: "space", objectID: "doc", blockID: "p1",
            text: "קושיה", createdAt: Date(timeIntervalSince1970: 5200))
        let sibling = try PinkhaOpenQuestion(spaceID: "space", objectID: "doc", blockID: "p1",
            text: "הקושיה הנשמרת", createdAt: Date(timeIntervalSince1970: 5201))
        try await repository.addQuestion(question)
        try await repository.addQuestion(sibling)
        let oldRequest = try PinkhaResearchQuestionRemoval.Request(question: question)
        var updated = question
        updated.resolution = "יישוב מחלון אחר"
        updated.updatedAt.addTimeInterval(1)
        try await repository.updateQuestion(updated, expected: question)
        let updatedValues = store.values
        let writesBefore = store.writeAttempts
        let current = try await repository.questions()
        XCTAssertThrowsError(try oldRequest.validatedQuestion(in: current, spaceID: "space", objectID: "doc")) {
            XCTAssertEqual($0 as? PinkhaResearchError, .writeConflict)
        }
        do {
            try await repository.removeQuestion(question)
            XCTFail("The original repository must also reject a stale expected payload.")
        } catch {
            XCTAssertEqual(error as? PinkhaResearchError, .writeConflict)
        }
        XCTAssertEqual(store.values, updatedValues)
        XCTAssertEqual(store.writeAttempts, writesBefore)

        let request = try PinkhaResearchQuestionRemoval.Request(question: updated)
        let expected = try request.validatedQuestion(in: current, spaceID: "space", objectID: "doc")
        store.throwAfterNextWrite = true
        do {
            try await repository.removeQuestion(expected)
            XCTFail("The fixture interrupts the original receipt after persistence.")
        } catch is ResearchTestStore.InterruptedReceipt {}
        let remaining = try await repository.questions()
        XCTAssertEqual(remaining, [sibling])
        let writesAfterInterruptedReceipt = store.writeAttempts
        XCTAssertThrowsError(try request.validatedQuestion(in: remaining, spaceID: "space", objectID: "doc")) {
            XCTAssertEqual($0 as? PinkhaResearchError, .missingItem)
        }
        XCTAssertEqual(store.writeAttempts, writesAfterInterruptedReceipt)
    }

    func testConfirmedQuestionRemovalPreservesReadonlyUnknownAndCancelledMetadata() async throws {
        let (store, _, repository) = try environment()
        let question = try PinkhaOpenQuestion(spaceID: "space", objectID: "doc", blockID: "p1",
            text: "מידע לשימור", createdAt: Date(timeIntervalSince1970: 5300))
        try await repository.addQuestion(question)
        let originalValues = store.values
        store.readOnly = true
        do {
            try await repository.removeQuestion(question)
            XCTFail("Read-only metadata must not be removed.")
        } catch {
            XCTAssertEqual(error as? PinkhaResearchError, .readOnly)
        }
        XCTAssertEqual(store.values, originalValues)
        store.readOnly = false
        let raw = try XCTUnwrap(store.values["p1"]?[PinkhaResearchRepository.questionsKey])
        var envelope = try XCTUnwrap(JSONSerialization.jsonObject(with: Data(raw.utf8)) as? [String: Any])
        envelope["future"] = "preserve"
        let future = String(decoding: try JSONSerialization.data(withJSONObject: envelope, options: [.sortedKeys]), as: UTF8.self)
        store.values["p1"]?[PinkhaResearchRepository.questionsKey] = future
        let writesBeforeUnknown = store.writeAttempts
        do {
            try await repository.removeQuestion(question)
            XCTFail("A removal must not rewrite unknown metadata.")
        } catch {
            XCTAssertEqual(error as? PinkhaResearchError, .malformedMetadata)
        }
        XCTAssertEqual(store.values["p1"]?[PinkhaResearchRepository.questionsKey], future)
        XCTAssertEqual(store.writeAttempts, writesBeforeUnknown)

        store.values = originalValues
        store.cancelAfterNextRead = true
        let writesBeforeCancellation = store.writeAttempts
        let cancelled = Task { @MainActor in
            do {
                try await repository.removeQuestion(question)
                return false
            } catch is CancellationError {
                return true
            } catch {
                return false
            }
        }
        let refused = await cancelled.value
        XCTAssertTrue(refused)
        XCTAssertEqual(store.values, originalValues)
        XCTAssertEqual(store.writeAttempts, writesBeforeCancellation)
    }

    func testQuestionResolveReopenAndStaleEditConflictPreserveResolution() async throws {
        let (_, _, repository) = try environment()
        let initial = try PinkhaOpenQuestion(spaceID: "space", objectID: "doc", blockID: "p1",
                                             text: "כיצד מתיישבים המקורות?", createdAt: Date(timeIntervalSince1970: 1234))
        try await repository.addQuestion(initial)
        var resolved = initial
        resolved.state = .resolved
        resolved.resolution = "יישוב ראשון"
        resolved.updatedAt = Date(timeIntervalSince1970: 1235)
        try await repository.updateQuestion(resolved, expected: initial)
        var stale = initial
        stale.text = "stale overwrite"
        do {
            try await repository.updateQuestion(stale, expected: initial)
            XCTFail("Stale edit must not overwrite the resolved question.")
        } catch {
            XCTAssertEqual(error as? PinkhaResearchError, .writeConflict)
        }
        var reopened = resolved
        reopened.state = .open
        reopened.updatedAt = Date(timeIntervalSince1970: 1236)
        try await repository.updateQuestion(reopened, expected: resolved)
        let questions = try await repository.questions()
        XCTAssertEqual(questions, [reopened])
        XCTAssertEqual(questions.first?.resolution, "יישוב ראשון")
    }

    func testFiftyQuestionSavesPreserveEveryPreviousQuestion() async throws {
        let (store, _, repository) = try environment()
        var expected: [PinkhaOpenQuestion] = []
        for index in 1...50 {
            let question = try PinkhaOpenQuestion(
                spaceID: "space", objectID: "doc", blockID: "p1", text: "קושיה \(index)",
                kind: .question, createdAt: Date(timeIntervalSince1970: TimeInterval(index)))
            try await repository.addQuestion(question)
            expected.insert(question, at: 0)
            let saved = try await repository.questions()
            XCTAssertEqual(saved, expected, "After save \(index)")
        }
        XCTAssertEqual(store.writeAttempts, 50)
    }

    func testQuestionRetryAcknowledgesExactCommittedDraftWithoutDuplicateOrOverwrite() async throws {
        let (store, _, repository) = try environment()
        let draft = try PinkhaOpenQuestion(spaceID: "space", objectID: "doc", blockID: "p1",
            text: "קושיה שנשמרה", createdAt: Date(timeIntervalSince1970: 4000))
        store.throwAfterNextWrite = true
        do {
            try await repository.addQuestion(draft)
            XCTFail("The first receipt is deliberately interrupted after persistence.")
        } catch is ResearchTestStore.InterruptedReceipt {}
        try await repository.addQuestion(draft)
        let acknowledged = try await repository.questions()
        XCTAssertEqual(acknowledged, [draft])
        var changed = draft
        changed.text = "changed uncertain draft"
        do {
            try await repository.addQuestion(changed)
            XCTFail("A retry must not overwrite the committed payload with changed text.")
        } catch {
            XCTAssertEqual(error as? PinkhaResearchError, .writeConflict)
        }
        var resolved = draft
        resolved.state = .resolved
        resolved.updatedAt = Date(timeIntervalSince1970: 4001)
        store.throwAfterNextWrite = true
        do {
            try await repository.updateQuestion(resolved, expected: draft)
            XCTFail("An updated receipt can also be interrupted.")
        } catch is ResearchTestStore.InterruptedReceipt {}
        try await repository.updateQuestion(resolved, expected: draft)
        let final = try await repository.questions()
        XCTAssertEqual(final, [resolved])
    }

    func testDeletedBlockIsAbsentAndRestoredNativeFieldsRecoverQuestion() async throws {
        let (store, _, repository) = try environment()
        let question = try PinkhaOpenQuestion(spaceID: "space", objectID: "doc", blockID: "p1", text: "למה?")
        try await repository.addQuestion(question)
        let saved = store.values["p1"]
        store.live.remove("p1")
        store.values.removeValue(forKey: "p1")
        let deleted = try await repository.questions()
        XCTAssertTrue(deleted.isEmpty)
        store.live.insert("p1")
        store.values["p1"] = saved
        let restored = try await repository.questions()
        XCTAssertEqual(restored, [question])
    }

    func testNativeStructuralMoveUsesLiveBlockLocation() async throws {
        let (store, _, repository) = try environment()
        let question = try PinkhaOpenQuestion(spaceID: "space", objectID: "doc", blockID: "p1", text: "צריך עיון")
        try await repository.addQuestion(question)
        store.values["p2"] = store.values.removeValue(forKey: "p1")
        store.live.remove("p1")
        store.live.insert("p2")
        let loaded = try await repository.questions()
        XCTAssertEqual(loaded.first?.id, question.id)
        XCTAssertEqual(loaded.first?.blockID, "p2")
        var updated = try XCTUnwrap(loaded.first)
        updated.state = .resolved
        try await repository.updateQuestion(updated, expected: try XCTUnwrap(loaded.first))
    }

    func testLongDocumentQuestionsUseOneBatchRead() async throws {
        let (store, _, repository) = try environment()
        store.live.formUnion((0..<2_000).map { "block-\($0)" })
        let result = try await repository.questions()
        XCTAssertTrue(result.isEmpty)
        XCTAssertEqual(store.batchReads, 1)
        XCTAssertEqual(store.reads, 0)
    }

    func testUnknownMetadataVersionAndReadOnlyAreNotReportedSaved() async throws {
        let (store, _, repository) = try environment()
        store.values["doc"] = [PinkhaResearchRepository.basketKey: "{\"version\":2,\"value\":[]}"]
        do {
            _ = try await repository.sources()
            XCTFail("An unknown schema must not be silently rewritten.")
        } catch {
            XCTAssertEqual(error as? PinkhaResearchError, .unsupportedVersion(2))
        }
        store.values["doc"] = [:]
        store.readOnly = true
        let question = try PinkhaOpenQuestion(spaceID: "space", objectID: "doc", blockID: "p1", text: "קושיה")
        do {
            try await repository.addQuestion(question)
            XCTFail("Read-only metadata must not be written.")
        } catch {
            XCTAssertEqual(error as? PinkhaResearchError, .readOnly)
        }
        XCTAssertNil(store.values["p1"]?[PinkhaResearchRepository.questionsKey])
    }

    func testBoardPreservesCoverageAndFiltersForeignSpaceWithoutIndex() throws {
        let local = TorahRelatedDocument(id: "local", spaceID: "space", objectID: "linked",
                                         title: "מאמר", sourceReference: "Genesis 1:1", blockID: "p1")
        let other = TorahRelatedDocument(id: "foreign", spaceID: "other", objectID: "linked",
                                         title: "private", sourceReference: "Genesis 1:1")
        let snapshot = TorahRelatedDocumentsSnapshot(documents: [local, local, other], coverage: .indexedTargetsOnly,
                                                     limitations: [.indexFreshnessUnverified])
        let board = PinkhaResearchBoardProjection(spaceID: "space", sources: [], questions: [], related: snapshot)
        XCTAssertEqual(board.documents, [local])
        XCTAssertEqual(board.coverage, .indexedTargetsOnly)
        XCTAssertEqual(board.limitations, [.indexFreshnessUnverified])
    }
    /// Replay of two actual original-provider reads retained on 2026-12-04.
    /// The existing metadata fixture store exercises component persistence only;
    /// this is not native Object.Show, physical UI, or live-network acceptance.
    func testRealSefariaEditionFixturesPreserveCaptureAcrossReopenAndComparison() async throws {
        let names = ["PinkhaSefariaGenesis126Miqra20261204", "PinkhaSefariaGenesis126Taamei20261204"]
        let fixtures = try names.map { name in
            let url = try XCTUnwrap(Bundle.module.url(forResource: name, withExtension: "json")
                ?? Bundle.module.url(forResource: name, withExtension: "json", subdirectory: "Fixtures"))
            return try JSONDecoder().decode(ResearchRealEditionFixture.self, from: Data(contentsOf: url))
        }
        XCTAssertEqual(fixtures.map(\.document.version.versionTitle),
                       ["Miqra according to the Masorah", "Tanach with Ta'amei Hamikra"])
        XCTAssertEqual(fixtures.map(\.document.version.license), ["CC-BY-SA", "Public Domain"])
        XCTAssertEqual(fixtures.map(\.textUTF8SHA256), [
            "1b155366c63cdc18823e88ee73b06bb118f4a678141b8edf88e0a52fc97e1943",
            "51e1585e76b5861b65d4ca1a7d2b19e2955f9226b8806ad36f449a1d5227ccc9"
        ])
        XCTAssertNotEqual(Data(fixtures[0].transfer.text.utf8), Data(fixtures[1].transfer.text.utf8))
        XCTAssertNotEqual(fixtures[0].returnedSource.editionID, fixtures[1].returnedSource.editionID)
        let (store, associations, repository) = try environment()
        var captured: [PinkhaCollectedSource] = []
        for fixture in fixtures {
            XCTAssertEqual(fixture.fixtureFormat, 1)
            XCTAssertEqual(fixture.coreCommit, "fc4b0aca347e6ad9f9172231b3f06d0fba184fea")
            XCTAssertEqual(fixture.document.providerID, "sefaria")
            XCTAssertEqual(fixture.document.canonicalRef, "Genesis 1:26")
            XCTAssertEqual(fixture.document.resolvedSource, fixture.returnedSource)
            XCTAssertEqual(fixture.transfer.sourceContext, fixture.returnedSource)
            XCTAssertEqual(fixture.requestedSource, fixture.returnedSource)
            XCTAssertEqual(fixture.document.segments.count, 1)
            XCTAssertEqual(Data(try XCTUnwrap(fixture.document.segments.first).text.utf8),
                           Data(fixture.transfer.text.utf8))
            XCTAssertEqual(SHA256.hash(data: Data(fixture.transfer.text.utf8))
                .map { String(format: "%02x", $0) }.joined(), fixture.textUTF8SHA256)
            XCTAssertEqual(fixture.transfer.versionTitle, fixture.document.version.versionTitle)
            XCTAssertEqual(fixture.transfer.license, fixture.document.version.license)
            XCTAssertEqual(fixture.transfer.direction, fixture.document.version.direction)
            XCTAssertEqual(Data(fixture.transfer.rawProviderPayload.utf8),
                           Data(fixture.document.rawProviderPayload.utf8))
            XCTAssertNil(fixture.returnedSource.profileID)
            XCTAssertNil(fixture.returnedSource.generationID)
            XCTAssertNil(fixture.returnedSource.startLine)
            XCTAssertNil(fixture.returnedSource.endLine)
            XCTAssertEqual(fixture.unavailableSourceFields,
                           ["profileID", "generationID", "startLine", "endLine"])

            // Compare retained provider metadata, rather than replacing an
            // unavailable field with a label inferred from the requested title.
            let root = try XCTUnwrap(JSONSerialization.jsonObject(
                with: Data(fixture.document.rawProviderPayload.utf8)) as? [String: Any])
            let versions = try XCTUnwrap(root["versions"] as? [[String: Any]])
            XCTAssertEqual(versions.count, 1)
            let version = try XCTUnwrap(versions.first)
            XCTAssertEqual(version["versionTitle"] as? String, fixture.document.version.versionTitle)
            XCTAssertEqual(version["license"] as? String, fixture.document.version.license)
            XCTAssertEqual(version["language"] as? String, fixture.document.version.language)
            XCTAssertEqual(version["actualLanguage"] as? String, fixture.document.version.actualLanguage)
            XCTAssertEqual(version["languageFamilyName"] as? String, fixture.document.version.languageFamilyName)

            let association = source(fixture.transfer.canonicalRef, title: fixture.transfer.hebrewRef ?? "")
            XCTAssertThrowsError(try PinkhaCollectedSource(association: association,
                excerpt: fixture.transfer, permitsExcerptRetention: false)) {
                XCTAssertEqual($0 as? PinkhaResearchError, .excerptRetentionNotAllowed)
            }
            let item = try PinkhaCollectedSource(association: association,
                excerpt: fixture.transfer, permitsExcerptRetention: true)
            captured.append(try await repository.collect(item))
            let duplicate = try await repository.collect(try PinkhaCollectedSource(
                association: association, excerpt: fixture.transfer, permitsExcerptRetention: true))
            XCTAssertEqual(duplicate.id, captured.last?.id)
        }
        XCTAssertEqual(captured.count, 2)
        XCTAssertNotEqual(captured[0].id, captured[1].id)
        let canonicalBefore = try await associations.listDocumentAssociations(objectId: "doc", spaceId: "space")
        XCTAssertEqual(canonicalBefore.count, 1)

        // Serialize the original metadata fixture, then instantiate a fresh
        // repository. No provider is available during this replay.
        let saved = try JSONEncoder().encode(store.values)
        let reopenedStore = ResearchTestStore()
        reopenedStore.values = try JSONDecoder().decode([String: [String: String]].self, from: saved)
        let reopened = try PinkhaResearchRepository(spaceID: "space", objectID: "doc",
            store: reopenedStore, associations: associations)
        let loaded = try await reopened.sources()
        XCTAssertEqual(loaded.map(\.id), captured.map(\.id))
        XCTAssertEqual(loaded.count, 2)
        for (item, fixture) in zip(loaded, fixtures) {
            let excerpt = try XCTUnwrap(item.excerpt)
            XCTAssertEqual(excerpt, fixture.transfer)
            XCTAssertEqual(Data(excerpt.text.utf8), Data(fixture.transfer.text.utf8))
            XCTAssertEqual(Data(excerpt.rawProviderPayload.utf8), Data(fixture.transfer.rawProviderPayload.utf8))
            XCTAssertEqual(item.sourceContext, fixture.returnedSource)
            let document = try XCTUnwrap(item.capturedDocument)
            XCTAssertEqual(document.resolvedSource, fixture.returnedSource)
            XCTAssertEqual(document.version.versionTitle, fixture.document.version.versionTitle)
            XCTAssertEqual(document.version.license, fixture.document.version.license)
            XCTAssertEqual(document.version.direction, fixture.document.version.direction)
            XCTAssertEqual(Data(try XCTUnwrap(document.segments.first).text.utf8), Data(fixture.transfer.text.utf8))
            for selection in [try item.selection,
                              try item.readingSelection(document: document),
                              try item.readingSelection(document: fixture.document,
                                  preferredSegmentRef: fixture.transfer.canonicalRef)] {
                XCTAssertTrue(selection.requiresExactSource)
                XCTAssertEqual(selection.canonicalRef, fixture.transfer.canonicalRef)
                XCTAssertEqual(selection.preferredSegmentRef, fixture.transfer.canonicalRef)
                XCTAssertEqual(selection.expectedSource, fixture.returnedSource)
                XCTAssertEqual(selection.sourceContext, fixture.returnedSource)
            }
            let insertion = try item.transferForInsertion()
            XCTAssertEqual(insertion, fixture.transfer)
            XCTAssertEqual(Data(insertion.text.utf8), Data(fixture.transfer.text.utf8))
            XCTAssertEqual(Data(insertion.rawProviderPayload.utf8), Data(fixture.transfer.rawProviderPayload.utf8))
        }
        for (item, wrong) in [(loaded[0], fixtures[1]), (loaded[1], fixtures[0])] {
            XCTAssertThrowsError(try item.readingSelection(document: wrong.document)) {
                XCTAssertEqual($0 as? PinkhaResearchError, .invalidSource)
            }
        }
        let canonicalAfter = try await associations.listDocumentAssociations(objectId: "doc", spaceId: "space")
        XCTAssertEqual(canonicalAfter, canonicalBefore)
        XCTAssertEqual(reopenedStore.values, store.values)
    }

    func testResearchMutationsRefuseUnknownMetadataWithoutCAS() async throws {
        for questionPayload in [false, true] {
            for unknownAtRoot in [false, true] {
                let (store, _, repository) = try environment()
                let capture = try await repository.collect(PinkhaCollectedSource(association: source()))
                let question = try PinkhaOpenQuestion(spaceID: "space", objectID: "doc", blockID: "p1",
                    text: "קושיה קיימת", createdAt: Date(timeIntervalSince1970: 1_000))
                try await repository.addQuestion(question)
                let blockID = questionPayload ? "p1" : "doc"
                let key = questionPayload ? PinkhaResearchRepository.questionsKey : PinkhaResearchRepository.basketKey
                var envelope = try XCTUnwrap(JSONSerialization.jsonObject(
                    with: Data(try XCTUnwrap(store.values[blockID]?[key]).utf8)) as? [String: Any])
                let extra: [String: Any] = ["text": "הערה עתידית — שָׁלוֹם", "order": [1, 2], "enabled": false]
                if unknownAtRoot {
                    envelope["futureResearchNote"] = extra
                } else {
                    var rows = try XCTUnwrap(envelope["value"] as? [[String: Any]])
                    rows[0]["futureResearchNote"] = extra
                    envelope["value"] = rows
                }
                let before = String(decoding: try JSONSerialization.data(withJSONObject: envelope,
                    options: [.sortedKeys]), as: UTF8.self)
                store.values[blockID, default: [:]][key] = before
                let attempts = store.writeAttempts

                // Existing v1 projections remain readable; only a destructive rewrite is refused.
                let visibleSources = try await repository.sources()
                let visibleQuestions = try await repository.questions()
                XCTAssertEqual(visibleSources.map(\.id), [capture.id])
                XCTAssertEqual(visibleQuestions.map(\.id), [question.id])
                do {
                    if questionPayload {
                        var updated = question
                        updated.state = .resolved
                        updated.resolution = "יישוב חדש"
                        updated.updatedAt = Date(timeIntervalSince1970: 1_001)
                        try await repository.updateQuestion(updated, expected: question)
                    } else {
                        try await repository.groupSource(id: capture.id, group: "קבוצה חדשה")
                    }
                    XCTFail("A normal mutation must not erase unknown existing metadata")
                } catch {
                    XCTAssertEqual(error as? PinkhaResearchError, .malformedMetadata)
                }
                XCTAssertEqual(store.writeAttempts, attempts, "Refuse before metadata CAS")
                XCTAssertTrue(store.values[blockID]?[key]?.utf8.elementsEqual(before.utf8) == true,
                              "All original metadata bytes must remain intact")
                let afterSources = try await repository.sources()
                let afterQuestions = try await repository.questions()
                XCTAssertEqual(afterSources.first?.group, "")
                XCTAssertEqual(afterQuestions.first?.state, .open)
            }
        }
    }

    func testResearchKnownOptionalNullsRemainReadableAndMutable() async throws {
        for questionPayload in [false, true] {
            let (store, associations, repository) = try environment()
            let capture = try await repository.collect(PinkhaCollectedSource(association: source()))
            let question = try PinkhaOpenQuestion(spaceID: "space", objectID: "doc", blockID: "p1",
                text: "קושיה קיימת", createdAt: Date(timeIntervalSince1970: 2_000))
            try await repository.addQuestion(question)
            let blockID = questionPayload ? "p1" : "doc"
            let key = questionPayload ? PinkhaResearchRepository.questionsKey : PinkhaResearchRepository.basketKey
            var envelope = try XCTUnwrap(JSONSerialization.jsonObject(
                with: Data(try XCTUnwrap(store.values[blockID]?[key]).utf8)) as? [String: Any])
            var rows = try XCTUnwrap(envelope["value"] as? [[String: Any]])
            for field in questionPayload ? ["anchor"] : ["excerpt", "sourceContext"] {
                rows[0][field] = NSNull()
            }
            envelope["value"] = rows
            store.values[blockID, default: [:]][key] = String(decoding:
                try JSONSerialization.data(withJSONObject: envelope, options: [.sortedKeys]), as: UTF8.self)
            let attempts = store.writeAttempts
            if questionPayload {
                var updated = question
                updated.state = .resolved
                updated.resolution = "יישוב שנשמר"
                updated.updatedAt = Date(timeIntervalSince1970: 2_001)
                try await repository.updateQuestion(updated, expected: question)
            } else {
                try await repository.groupSource(id: capture.id, group: "קבוצה שנשמרה")
            }
            XCTAssertEqual(store.writeAttempts, attempts + 1)
            let reopened = try PinkhaResearchRepository(spaceID: "space", objectID: "doc",
                store: store, associations: associations)
            let sources = try await reopened.sources()
            let questions = try await reopened.questions()
            XCTAssertEqual(sources.map(\.id), [capture.id])
            XCTAssertEqual(questions.map(\.id), [question.id])
            if questionPayload {
                XCTAssertEqual(questions.first?.state, .resolved)
                XCTAssertEqual(questions.first?.resolution, "יישוב שנשמר")
            } else {
                XCTAssertEqual(sources.first?.group, "קבוצה שנשמרה")
                XCTAssertNil(sources.first?.excerpt)
                XCTAssertNil(sources.first?.sourceContext)
            }
        }
    }

    func testResearchCollectionRefusesUnknownMetadataBeforeAssociationMutation() async throws {
        for unknownRow in [false, true] {
            let (store, associations, repository) = try environment()
            let initial = try await repository.collect(PinkhaCollectedSource(association: source()))
            let key = PinkhaResearchRepository.basketKey
            var envelope = try XCTUnwrap(JSONSerialization.jsonObject(
                with: Data(try XCTUnwrap(store.values["doc"]?[key]).utf8)) as? [String: Any])
            let retained: [String: Any] = ["text": "נתון קיים", "enabled": true, "values": [1, 2]]
            if unknownRow {
                var rows = try XCTUnwrap(envelope["value"] as? [[String: Any]])
                rows[0]["futureCollectionField"] = retained
                envelope["value"] = rows
            } else {
                envelope["futureCollectionField"] = retained
            }
            let before = String(decoding: try JSONSerialization.data(
                withJSONObject: envelope, options: [.sortedKeys]), as: UTF8.self)
            store.values["doc", default: [:]][key] = before
            let writes = store.writeAttempts
            let upserts = await associations.upsertAttempts
            let canonical = try await associations.listDocumentAssociations(objectId: "doc", spaceId: "space")

            do {
                _ = try await repository.collect(PinkhaCollectedSource(association: source("Genesis 1:2")))
                XCTFail("Unknown collection metadata must be refused before an association is created")
            } catch {
                XCTAssertEqual(error as? PinkhaResearchError, .malformedMetadata)
            }
            let afterUpserts = await associations.upsertAttempts
            let afterCanonical = try await associations.listDocumentAssociations(objectId: "doc", spaceId: "space")
            XCTAssertEqual(afterUpserts, upserts, "Refuse before canonical association upsert")
            XCTAssertEqual(afterCanonical, canonical, "No orphan canonical relation on refusal")
            XCTAssertEqual(store.writeAttempts, writes, "Refuse before metadata CAS")
            XCTAssertTrue(store.values["doc"]?[key]?.utf8.elementsEqual(before.utf8) == true)
            let reopened = try PinkhaResearchRepository(spaceID: "space", objectID: "doc",
                store: store, associations: associations)
            let visible = try await reopened.sources()
            XCTAssertEqual(visible.map(\.id), [initial.id])
        }
    }

    func testResearchCollectionKeepsNormalWritesAndUnknownDuplicateNoWrite() async throws {
        let (store, associations, repository) = try environment()
        let first = try await repository.collect(PinkhaCollectedSource(association: source()))
        let second = try await repository.collect(PinkhaCollectedSource(association: source("Genesis 1:2")))
        let normalUpserts = await associations.upsertAttempts
        XCTAssertEqual(normalUpserts, 2)
        XCTAssertEqual(store.writeAttempts, 2)
        let reopened = try PinkhaResearchRepository(spaceID: "space", objectID: "doc",
            store: store, associations: associations)
        let visible = try await reopened.sources()
        XCTAssertEqual(visible.map(\.id), [first.id, second.id])

        let key = PinkhaResearchRepository.basketKey
        var envelope = try XCTUnwrap(JSONSerialization.jsonObject(
            with: Data(try XCTUnwrap(store.values["doc"]?[key]).utf8)) as? [String: Any])
        envelope["futureCollectionEnvelope"] = ["retained": "שורש"]
        var rows = try XCTUnwrap(envelope["value"] as? [[String: Any]])
        rows[0]["futureCollectionRow"] = ["retained": "רשומה"]
        envelope["value"] = rows
        let before = String(decoding: try JSONSerialization.data(
            withJSONObject: envelope, options: [.sortedKeys]), as: UTF8.self)
        store.values["doc", default: [:]][key] = before
        let canonical = try await associations.listDocumentAssociations(objectId: "doc", spaceId: "space")
        let duplicate = try await reopened.collect(PinkhaCollectedSource(association: source()))
        XCTAssertEqual(duplicate.id, first.id)
        let duplicateUpserts = await associations.upsertAttempts
        let afterCanonical = try await associations.listDocumentAssociations(objectId: "doc", spaceId: "space")
        XCTAssertEqual(duplicateUpserts, normalUpserts)
        XCTAssertEqual(afterCanonical, canonical)
        XCTAssertEqual(store.writeAttempts, 2)
        XCTAssertTrue(store.values["doc"]?[key]?.utf8.elementsEqual(before.utf8) == true)
    }

    func testResearchCollectionCancellationBeforeFirstWritePreservesOriginalState() async throws {
        for cancelledDuringRead in [false, true] {
            let (store, associations, repository) = try environment()
            let initial = try await repository.collect(PinkhaCollectedSource(association: source()))
            let key = PinkhaResearchRepository.basketKey
            let before = try XCTUnwrap(store.values["doc"]?[key])
            let writes = store.writeAttempts
            let upserts = await associations.upsertAttempts
            let canonical = try await associations.listDocumentAssociations(objectId: "doc", spaceId: "space")
            let incoming = try PinkhaCollectedSource(association: source("Genesis 1:2"))

            let attempt = Task { @MainActor in
                if cancelledDuringRead {
                    store.cancelAfterNextRead = true
                } else {
                    withUnsafeCurrentTask { $0?.cancel() }
                }
                do {
                    _ = try await repository.collect(incoming)
                    XCTFail("Cancelled collection must refuse its first write")
                    return false
                } catch is CancellationError {
                    return true
                } catch {
                    XCTFail("Unexpected error: \(error)")
                    return false
                }
            }
            let cancelled = await attempt.value
            XCTAssertTrue(cancelled)
            XCTAssertFalse(Task.isCancelled, "Only the owned attempt is cancelled")
            let afterUpserts = await associations.upsertAttempts
            let afterCanonical = try await associations.listDocumentAssociations(objectId: "doc", spaceId: "space")
            XCTAssertEqual(afterUpserts, upserts, "Cancellation must precede canonical upsert")
            XCTAssertEqual(afterCanonical, canonical, "Do not leave an uncollected relation")
            XCTAssertEqual(store.writeAttempts, writes, "Do not attempt metadata CAS")
            XCTAssertTrue(store.values["doc"]?[key]?.utf8.elementsEqual(before.utf8) == true)
            let reopened = try PinkhaResearchRepository(spaceID: "space", objectID: "doc",
                store: store, associations: associations)
            let visible = try await reopened.sources()
            XCTAssertEqual(visible.map(\.id), [initial.id])
        }
    }

    func testResearchCollectionCancelledDuplicateKeepsExistingNoWriteAcknowledgement() async throws {
        let (store, associations, repository) = try environment()
        let initial = try await repository.collect(PinkhaCollectedSource(association: source()))
        let key = PinkhaResearchRepository.basketKey
        let before = try XCTUnwrap(store.values["doc"]?[key])
        let writes = store.writeAttempts
        let upserts = await associations.upsertAttempts
        let duplicate = try PinkhaCollectedSource(association: source())
        let attempt = Task { @MainActor in
            withUnsafeCurrentTask { $0?.cancel() }
            return try await repository.collect(duplicate)
        }
        let acknowledgement = try await attempt.value
        XCTAssertEqual(acknowledgement.id, initial.id)
        XCTAssertFalse(Task.isCancelled)
        let afterUpserts = await associations.upsertAttempts
        XCTAssertEqual(afterUpserts, upserts)
        XCTAssertEqual(store.writeAttempts, writes)
        XCTAssertTrue(store.values["doc"]?[key]?.utf8.elementsEqual(before.utf8) == true)
    }

}

@MainActor
private final class ResearchTestStore: PinkhaResearchBatchMetadataStore {
    struct InterruptedReceipt: Error {}
    var throwAfterNextWrite = false
    var values: [String: [String: String]] = [:]
    var live: Set<String> = ["doc", "p1"]
    var readOnly = false
    var reads = 0
    var batchReads = 0
    var writeAttempts = 0
    var cancelAfterNextRead = false

    func read(blockID: String, key: String) async throws -> String? {
        reads += 1
        guard live.contains(blockID) else { throw PinkhaResearchError.missingBlock }
        if cancelAfterNextRead {
            cancelAfterNextRead = false
            withUnsafeCurrentTask { $0?.cancel() }
        }
        return values[blockID]?[key]
    }

    func compareAndSet(blockID: String, key: String, expected: String?, replacement: String?) async throws {
        writeAttempts += 1
        guard !readOnly else { throw PinkhaResearchError.readOnly }
        guard live.contains(blockID) else { throw PinkhaResearchError.missingBlock }
        guard values[blockID]?[key] == expected else { throw PinkhaResearchError.writeConflict }
        values[blockID, default: [:]][key] = replacement
        if throwAfterNextWrite {
            throwAfterNextWrite = false
            throw InterruptedReceipt()
        }
    }

    func liveBlockIDs() async throws -> Set<String> { live }

    func readMetadataForLiveBlocks(key: String) async throws -> [String: String] {
        batchReads += 1
        return values.reduce(into: [:]) { result, entry in
            if live.contains(entry.key), let raw = entry.value[key] { result[entry.key] = raw }
        }
    }
}

private actor ResearchTestAssociations: TorahAssociationRepository {
    var payload = TorahCanonicalAssociationsPayload(records: [])
    var count: Int { payload.records.count }
    var upsertAttempts = 0
    func listDocumentAssociations(objectId: String, spaceId: String) async throws -> [TorahAssociationItem] {
        TorahCanonicalAssociationCollectionPolicy.items(in: payload,
            at: .init(spaceId: spaceId, target: .object(objectId: objectId)))
    }
    func listBlockAssociations(objectId: String, blockId: String, spaceId: String) async throws -> [TorahAssociationItem] {
        TorahCanonicalAssociationCollectionPolicy.items(in: payload,
            at: .init(spaceId: spaceId, target: .block(objectId: objectId, blockId: blockId)))
    }
    func addAssociation(_ item: TorahAssociationItem, target: TorahAssociationTarget, spaceId: String) async throws -> TorahAssociationItem {
        let result = TorahCanonicalAssociationCollectionPolicy.adding(item, to: payload,
            at: .init(spaceId: spaceId, target: target))
        payload = result.payload
        return result.item
    }
    func upsertAssociation(_ item: TorahAssociationItem, target: TorahAssociationTarget, spaceId: String) async throws -> TorahAssociationItem {
        upsertAttempts += 1
        let result = TorahCanonicalAssociationCollectionPolicy.upserting(item, into: payload,
            at: .init(spaceId: spaceId, target: target))
        payload = result.payload
        return result.item
    }
    func updateAssociation(_ item: TorahAssociationItem, target: TorahAssociationTarget, spaceId: String) async throws -> TorahAssociationItem {
        let result = try TorahCanonicalAssociationCollectionPolicy.updating(item, in: payload,
            at: .init(spaceId: spaceId, target: target))
        payload = result.payload
        return result.item
    }
    func removeAssociation(associationId: String, target: TorahAssociationTarget, spaceId: String) async throws {
        payload = TorahCanonicalAssociationCollectionPolicy.removing(id: associationId, from: payload,
            at: .init(spaceId: spaceId, target: target))
    }
}

private struct ResearchRealEditionFixture: Decodable {
    let fixtureFormat: Int
    let coreCommit: String
    let requestedSource: TorahSourceReference
    let returnedSource: TorahSourceReference
    let document: TorahTextDocument
    let transfer: TorahSourceTransfer
    let textUTF8SHA256: String
    let unavailableSourceFields: [String]
}
