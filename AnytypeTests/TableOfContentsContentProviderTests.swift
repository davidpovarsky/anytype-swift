import AnytypeCore
import Combine
import Foundation
import Services
import Testing
@testable import Anytype

@Suite("Original inline table of contents", .serialized)
@MainActor
struct TableOfContentsContentProviderTests {
    @Test("The original four heading styles retain document order and hierarchy")
    func initialHeadingHierarchyAndIDs() async throws {
        let document = InlineTOCDocumentFixture(children: [
            tocText("a", "ראש", .header),
            tocText("p", "פסקה"),
            tocText("b", "שני", .header2),
            tocText("c", "שלישי", .header3),
            tocText("d", "רביעי", .header4),
            tocText("e", "ראש נוסף", .header),
            tocText("f", "דילוג דרגה", .header3)
        ])
        let provider = TableOfContentsContentProvider(document: document)
        await settleTOCDelivery()

        let items = try tocItems(provider)
        #expect(items.map(\.blockId) == ["a", "b", "c", "d", "e", "f"])
        #expect(items.map(\.title) == ["ראש", "שני", "שלישי", "רביעי", "ראש נוסף", "דילוג דרגה"])
        #expect(items.map(\.level) == [0, 1, 2, 3, 0, 1])
    }

    @Test("A general refresh promotes a paragraph while all flattened IDs stay equal")
    func generalRefreshPromotesSameIDParagraph() async throws {
        let initial = [tocText("a", "ראש", .header), tocText("p", "מקור")]
        let document = InlineTOCDocumentFixture(children: initial)
        let provider = TableOfContentsContentProvider(document: document)
        await settleTOCDelivery()
        #expect(try tocItems(provider).map(\.blockId) == ["a"])

        let refreshed = [initial[0], tocText("p", "מקור", .header2)]
        #expect(initial.map(\.id) == refreshed.map(\.id))
        document.publish(snapshot: refreshed, updates: [.general, .children])
        await settleTOCDelivery()

        let items = try tocItems(provider)
        #expect(items.map(\.blockId) == ["a", "p"])
        #expect(items.map(\.title) == ["ראש", "מקור"])
        #expect(items.map(\.level) == [0, 1])
    }

    @Test("A general refresh demotes a heading without removing its block")
    func generalRefreshDemotesSameIDHeading() async throws {
        let initial = [
            tocText("a", "ראש", .header),
            tocText("b", "כותרת שהפכה לפסקה", .header2),
            tocText("c", "מקור", .header3)
        ]
        let document = InlineTOCDocumentFixture(children: initial)
        let provider = TableOfContentsContentProvider(document: document)
        await settleTOCDelivery()

        let refreshed = [initial[0], tocText("b", "כותרת שהפכה לפסקה"), initial[2]]
        #expect(initial.map(\.id) == refreshed.map(\.id))
        document.publish(snapshot: refreshed, updates: [.general, .children])
        await settleTOCDelivery()

        let items = try tocItems(provider)
        #expect(items.map(\.blockId) == ["a", "c"])
        #expect(items.map(\.level) == [0, 1])
    }

    @Test("A general refresh updates the hierarchy of following headings")
    func generalRefreshRelevelsFollowingHeadings() async throws {
        let initial = [
            tocText("a", "א", .header),
            tocText("b", "ב", .header2),
            tocText("c", "ג", .header3),
            tocText("d", "ד", .header4)
        ]
        let document = InlineTOCDocumentFixture(children: initial)
        let provider = TableOfContentsContentProvider(document: document)
        await settleTOCDelivery()
        #expect(try tocItems(provider).map(\.level) == [0, 1, 2, 3])

        let refreshed = [initial[0], tocText("b", "ב", .header), initial[2], initial[3]]
        #expect(initial.map(\.id) == refreshed.map(\.id))
        document.publish(snapshot: refreshed, updates: [.general, .children])
        await settleTOCDelivery()

        let items = try tocItems(provider)
        #expect(items.map(\.blockId) == ["a", "b", "c", "d"])
        #expect(items.map(\.level) == [0, 0, 1, 2])
    }

    @Test("A general refresh can return the original empty TOC state")
    func generalRefreshRemovesLastHeading() async throws {
        let document = InlineTOCDocumentFixture(children: [tocText("a", "א", .header)])
        let provider = TableOfContentsContentProvider(document: document)
        await settleTOCDelivery()
        #expect(try tocItems(provider).count == 1)

        document.publish(snapshot: [tocText("a", "א")], updates: [.general, .children])
        await settleTOCDelivery()

        #expect(provider.content == .empty(Loc.TalbeOfContents.empty))
    }

    @Test("Original block events still promote, relevel and demote headings")
    func blockStyleChangesRemainObservable() async throws {
        let a = tocText("a", "א", .header)
        let c = tocText("c", "ג", .header3)
        let document = InlineTOCDocumentFixture(children: [a, tocText("b", "ב"), c])
        let provider = TableOfContentsContentProvider(document: document)
        await settleTOCDelivery()

        document.publish(snapshot: [a, tocText("b", "ב", .header2), c],
                         updates: [.block(blockId: "b"), .children])
        await settleTOCDelivery()
        #expect(try tocItems(provider).map(\.blockId) == ["a", "b", "c"])
        #expect(try tocItems(provider).map(\.level) == [0, 1, 2])

        document.publish(snapshot: [a, tocText("b", "ב", .header), c],
                         updates: [.block(blockId: "b"), .children])
        await settleTOCDelivery()
        #expect(try tocItems(provider).map(\.level) == [0, 0, 1])

        document.publish(snapshot: [a, tocText("b", "ב"), c],
                         updates: [.block(blockId: "b"), .children])
        await settleTOCDelivery()
        #expect(try tocItems(provider).map(\.blockId) == ["a", "c"])
        #expect(try tocItems(provider).map(\.level) == [0, 1])
    }

    @Test("Flattened child-ID events preserve insertion, deletion and order")
    func childIDChangesRemainObservable() async throws {
        let a = tocText("a", "א", .header)
        let b = tocText("b", "ב", .header2)
        let c = tocText("c", "ג", .header3)
        let document = InlineTOCDocumentFixture(children: [a, b])
        let provider = TableOfContentsContentProvider(document: document)
        await settleTOCDelivery()

        document.publish(snapshot: [b, a, c], updates: [.children])
        await settleTOCDelivery()
        #expect(try tocItems(provider).map(\.blockId) == ["b", "a", "c"])
        #expect(try tocItems(provider).map(\.level) == [0, 0, 1])

        document.publish(snapshot: [b, c], updates: [.children])
        await settleTOCDelivery()
        #expect(try tocItems(provider).map(\.blockId) == ["b", "c"])
        #expect(try tocItems(provider).map(\.level) == [0, 1])
    }

    @Test("A paragraph edit retains heading objects and every existing subscription")
    func paragraphEditPreservesHeadingIdentity() async throws {
        let a = tocText("a", "א", .header)
        let b = tocText("b", "ב", .header2)
        let document = InlineTOCDocumentFixture(children: [a, tocText("p", "לפני"), b])
        let provider = TableOfContentsContentProvider(document: document)
        await settleTOCDelivery()
        let before = try tocItems(provider)
        let subscriptionsBefore = document.subscriptionSnapshot
        let observation = InlineTOCObservation()
        let contentSubscription = provider.$content.dropFirst().sink { _ in
            observation.contentPublications += 1
        }
        defer { contentSubscription.cancel() }

        document.publish(snapshot: [a, tocText("p", "אחרי"), b],
                         updates: [.block(blockId: "p"), .children])
        await settleTOCDelivery()

        let after = try tocItems(provider)
        #expect(after.map(\.blockId) == ["a", "b"])
        #expect(zip(before, after).allSatisfy { original, current in original === current })
        #expect(document.subscriptionSnapshot == subscriptionsBefore)
        #expect(observation.contentPublications == 0)
    }

    @Test("A mixed paragraph and heading batch still rebuilds the heading structure")
    func mixedBlockBatchRetainsHeadingChanges() async throws {
        let a = tocText("a", "א", .header)
        let document = InlineTOCDocumentFixture(children: [a, tocText("p", "פסקה"), tocText("b", "ב")])
        let provider = TableOfContentsContentProvider(document: document)
        await settleTOCDelivery()

        document.publish(snapshot: [a, tocText("p", "פסקה חדשה"), tocText("b", "ב", .header2)],
                         updates: [.block(blockId: "p"), .block(blockId: "b"), .children])
        await settleTOCDelivery()

        let items = try tocItems(provider)
        #expect(items.map(\.blockId) == ["a", "b"])
        #expect(items.map(\.title) == ["א", "ב"])
        #expect(items.map(\.level) == [0, 1])
    }

    @Test("A regular heading text update still reaches the original content publisher")
    func headingTextBlockUpdateRemainsObservable() async throws {
        let document = InlineTOCDocumentFixture(children: [tocText("a", "לפני", .header)])
        let provider = TableOfContentsContentProvider(document: document)
        await settleTOCDelivery()
        let observation = InlineTOCObservation()
        let contentSubscription = provider.$content.dropFirst().sink { _ in
            observation.contentPublications += 1
        }
        defer { contentSubscription.cancel() }

        document.publish(snapshot: [tocText("a", "אחרי", .header)],
                         updates: [.block(blockId: "a"), .children])
        await settleTOCDelivery()

        #expect(try tocItems(provider).map(\.title) == ["אחרי"])
        #expect(observation.contentPublications > 0)
    }

    @Test("The original unhandled-title subscription retains Hebrew, niqqud and emoji")
    func unhandledTitleKeepsOriginalHeadingItem() async throws {
        let document = InlineTOCDocumentFixture(children: [tocText("a", "לפני", .header)])
        let provider = TableOfContentsContentProvider(document: document)
        await settleTOCDelivery()
        let before = try #require(tocItems(provider).first)
        let subscriptionsBefore = document.subscriptionSnapshot
        let observation = InlineTOCObservation()
        let contentSubscription = provider.$content.dropFirst().sink { _ in
            observation.contentPublications += 1
        }
        defer { contentSubscription.cancel() }
        let title = "בְּרֵאשִׁית א׳ — סוגיה 📖"

        // BaseDocument does not rebuild children for an unhandled event.
        // The original per-heading InfoContainer subscription must deliver it.
        document.publishUnhandled(tocText("a", title, .header))
        await settleTOCDelivery()

        let after = try #require(tocItems(provider).first)
        #expect(after === before)
        #expect(after.title == title)
        #expect(document.children.first?.textContent?.text == "לפני")
        #expect(document.subscriptionSnapshot == subscriptionsBefore)
        #expect(observation.contentPublications == 0)
    }

    @Test("A 2,048-paragraph document keeps all 64 heading subscriptions during edits")
    func longDocumentParagraphBurstPreservesSubscriptions() async throws {
        var blocks = [BlockInformation]()
        for index in 0..<2048 {
            if index.isMultiple(of: 32) {
                blocks.append(tocText("h\(index / 32)", "מקור \(index / 32)", .header2))
            }
            blocks.append(tocText("p\(index)", "פסקה \(index)"))
        }
        let document = InlineTOCDocumentFixture(children: blocks)
        let provider = TableOfContentsContentProvider(document: document)
        await settleTOCDelivery()
        let before = try tocItems(provider)
        #expect(before.count == 64)
        let subscriptionsBefore = document.subscriptionSnapshot
        let observation = InlineTOCObservation()
        let contentSubscription = provider.$content.dropFirst().sink { _ in
            observation.contentPublications += 1
        }
        defer { contentSubscription.cancel() }

        for index in 0..<64 {
            let id = "p\(index * 31)"
            let position = try #require(blocks.firstIndex { $0.id == id })
            blocks[position] = tocText(id, "עריכה \(index)")
            document.publish(snapshot: blocks, updates: [.block(blockId: id), .children])
        }
        await settleTOCDelivery()

        let after = try tocItems(provider)
        #expect(after.map(\.blockId) == (0..<64).map { "h\($0)" })
        #expect(after.map(\.title) == before.map(\.title))
        #expect(zip(before, after).allSatisfy { original, current in original === current })
        #expect(document.subscriptionSnapshot == subscriptionsBefore)
        #expect(observation.contentPublications == 0)
    }

    @Test("The first general refresh loads headings into an initially unopened document")
    func firstGeneralRefreshLoadsAnEmptyDocument() async throws {
        let document = InlineTOCDocumentFixture(children: [], isOpened: false)
        let provider = TableOfContentsContentProvider(document: document)
        await settleTOCDelivery()
        #expect(provider.content == .empty(Loc.TalbeOfContents.empty))

        document.publish(snapshot: [tocText("a", "מסמך חדש", .header)], updates: [.general, .children])
        await settleTOCDelivery()

        #expect(try tocItems(provider).map(\.blockId) == ["a"])
        #expect(try tocItems(provider).map(\.title) == ["מסמך חדש"])
    }

    @Test("Releasing the provider cancels its original document and heading subscriptions")
    func providerReleaseCancelsAllSubscriptions() async throws {
        let document = InlineTOCDocumentFixture(children: [
            tocText("a", "א", .header), tocText("b", "ב", .header2)
        ])
        var provider: TableOfContentsContentProvider? = TableOfContentsContentProvider(document: document)
        weak var weakProvider = provider
        await settleTOCDelivery()
        #expect(provider != nil)
        #expect(document.subscriptionSnapshot.active > 0)

        provider = nil
        await settleTOCDelivery()

        #expect(weakProvider == nil)
        #expect(document.subscriptionSnapshot.active == 0)
        #expect(document.subscriptionSnapshot.starts == document.subscriptionSnapshot.cancellations)
    }
}

private func tocText(_ id: String, _ text: String, _ style: BlockText.Style = .text) -> BlockInformation {
    .empty(id: id, content: .text(.plain(text, contentType: style)))
}

@MainActor
private func tocItems(_ provider: TableOfContentsContentProvider) throws -> [TableOfContentItem] {
    let items: [TableOfContentItem]?
    if case let .items(values) = provider.content {
        items = values
    } else {
        items = nil
    }
    return try #require(items)
}

@MainActor
private func settleTOCDelivery() async {
    // receiveOnMain schedules the provider update. Rebuilding then subscribes to
    // initial heading values, which schedules one further main-queue delivery.
    // Two explicit queue turns cover those two layers without timed sleeps.
    for _ in 0..<2 {
        await withCheckedContinuation { (continuation: CheckedContinuation<Void, Never>) in
            DispatchQueue.main.async { continuation.resume() }
        }
    }
}

@MainActor
private final class InlineTOCObservation {
    var contentPublications = 0
}

private struct InlineTOCSubscriptionSnapshot: Equatable {
    var starts = 0
    var cancellations = 0
    var active = 0
    var headingStarts = [String: Int]()
    var headingCancellations = [String: Int]()
}

/// A test event source for the original document protocol. Tests publish explicit
/// snapshots and BaseDocumentUpdate payloads; the real provider, InfoContainer,
/// block-info/children/reset extensions and Combine delivery perform all TOC work.
/// The two publisher contracts below match BaseDocument at the pinned source.
/// This is not a replacement document implementation or a Native engine test.
/// All access occurs on the serialized suite's main actor.
private final class InlineTOCDocumentFixture: BaseDocumentProtocol, @unchecked Sendable {
    private let storage = InfoContainer()
    private let syncSubject = PassthroughSubject<[BaseDocumentUpdate], Never>()
    private(set) var children: [BlockInformation]
    private(set) var isOpened: Bool
    private(set) var subscriptionSnapshot = InlineTOCSubscriptionSnapshot()

    let objectId = "inline-toc-fixture-document"
    let spaceId = "inline-toc-fixture-space"
    let detailsStorage = ObjectDetailsStorage()
    var infoContainer: any InfoContainerProtocol { storage }
    var parsedProperties: ParsedProperties { .empty }
    var isLocked: Bool { false }
    var isEmpty: Bool { children.isEmpty }
    var mode: DocumentMode { .handling }
    var details: ObjectDetails? { nil }
    var permissions: ObjectPermissions { ObjectPermissions() }
    var syncStatus: SpaceSyncStatus? { nil }

    init(children: [BlockInformation], isOpened: Bool = true) {
        self.children = children
        self.isOpened = isOpened
        for block in children {
            storage.add(block)
        }
    }

    var syncPublisher: AnyPublisher<[BaseDocumentUpdate], Never> {
        track(
            syncSubject
                .merge(with: Just(isOpened ? [.general] : []))
                .filter { $0.isNotEmpty }
                .eraseToAnyPublisher()
        )
    }

    func subscibeFor(update: [BaseDocumentUpdate]) -> AnyPublisher<[BaseDocumentUpdate], Never> {
        let blockIds = update.compactMap { value -> String? in
            if case let .block(blockId) = value { return blockId }
            return nil
        }
        return track(
            syncSubject
                .merge(with: Just(isOpened ? update : []))
                .map { syncUpdate in
                    if syncUpdate.contains(.general) {
                        return update
                    }
                    return update.filter { syncUpdate.contains($0) }
                }
                .filter { $0.isNotEmpty }
                .eraseToAnyPublisher(),
            blockIds: blockIds
        )
    }

    func publish(snapshot: [BlockInformation], updates: [BaseDocumentUpdate]) {
        let retainedIds = Set(snapshot.map(\.id))
        for block in children where !retainedIds.contains(block.id) {
            storage.remove(id: block.id)
        }
        for block in snapshot {
            storage.add(block)
        }
        children = snapshot
        isOpened = true
        syncSubject.send(updates)
    }

    func publishUnhandled(_ block: BlockInformation) {
        storage.add(block)
        syncSubject.send([.unhandled(blockId: block.id)])
    }

    private func track(
        _ publisher: AnyPublisher<[BaseDocumentUpdate], Never>,
        blockIds: [String] = []
    ) -> AnyPublisher<[BaseDocumentUpdate], Never> {
        publisher.handleEvents(
            receiveSubscription: { [weak self] _ in
                guard let self else { return }
                self.subscriptionSnapshot.starts += 1
                self.subscriptionSnapshot.active += 1
                for id in blockIds {
                    self.subscriptionSnapshot.headingStarts[id, default: 0] += 1
                }
            },
            receiveCancel: { [weak self] in
                guard let self else { return }
                self.subscriptionSnapshot.cancellations += 1
                self.subscriptionSnapshot.active -= 1
                for id in blockIds {
                    self.subscriptionSnapshot.headingCancellations[id, default: 0] += 1
                }
            }
        ).eraseToAnyPublisher()
    }

    @MainActor
    func open() async throws { throw InlineTOCLifecycleError.unexpected("open") }

    @MainActor
    func update() async throws { throw InlineTOCLifecycleError.unexpected("update") }

    @MainActor
    func close() async throws { throw InlineTOCLifecycleError.unexpected("close") }
}

private enum InlineTOCLifecycleError: Error {
    case unexpected(String)
}
