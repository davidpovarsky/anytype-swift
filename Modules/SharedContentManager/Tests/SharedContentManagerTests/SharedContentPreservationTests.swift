import XCTest
import UIKit
import UniformTypeIdentifiers
import AnytypeCore
@testable import SharedContentManager

@MainActor
final class SharedContentPreservationTests: XCTestCase {
    func testConcurrentEqualFilenamesRetainEveryOriginalByteAndName() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let storage = fixture.storage
        let originals = try (0..<32).map { index in
            try fixture.source(Data(repeating: UInt8(index), count: 4096), name: "מָקוֹר e\u{0301}.bin")
        }
        let copies = try await withThrowingTaskGroup(of: (Int, URL).self) { group in
            for (index, original) in originals.enumerated() {
                group.addTask { (index, try storage.saveFileToGroup(url: original)) }
            }
            var result: [(Int, URL)] = []
            for try await value in group { result.append(value) }
            return result
        }
        XCTAssertEqual(copies.count, 32)
        XCTAssertEqual(Set(copies.map(\.1)).count, 32)
        for (index, copy) in copies {
            XCTAssertEqual(Data(copy.lastPathComponent.utf8), Data(originals[index].lastPathComponent.utf8))
            XCTAssertEqual(try Data(contentsOf: copy), Data(repeating: UInt8(index), count: 4096))
            XCTAssertEqual(try Data(contentsOf: originals[index]), try Data(contentsOf: copy))
            XCTAssertEqual(copy.deletingLastPathComponent().deletingLastPathComponent().path, fixture.cache.path)
        }
    }

    func testClearStoragePreservesOtherFeaturesAndLegacySharedCacheFiles() throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let caches = fixture.group.appendingPathComponent("Library/Caches")
        try FileManager.default.createDirectory(at: caches, withIntermediateDirectories: true)
        let other = caches.appendingPathComponent("original-editor-cache.bin")
        let legacy = caches.appendingPathComponent("legacy-shared-image.png")
        try Data("unrelated".utf8).write(to: other)
        try Data("legacy".utf8).write(to: legacy)
        let source = try fixture.source(Data([0, 1, 255]), name: "original.bin")
        let copy = try fixture.storage.saveFileToGroup(url: source)
        try fixture.storage.clearStorage()
        XCTAssertFalse(FileManager.default.fileExists(atPath: copy.path))
        XCTAssertEqual(try Data(contentsOf: other), Data("unrelated".utf8))
        XCTAssertEqual(try Data(contentsOf: legacy), Data("legacy".utf8))
        XCTAssertEqual(try Data(contentsOf: source), Data([0, 1, 255]))
        XCTAssertNoThrow(try fixture.storage.clearStorage())
    }

    func testCopyFailureAndUnownedCleanupDoNotDeleteOtherData() throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let source = try fixture.source(Data("retain".utf8), name: "source.txt")
        XCTAssertThrowsError(try fixture.storage.saveFileToGroup(url: fixture.root.appendingPathComponent("missing.txt")))
        XCTAssertEqual(try fixture.allocatedFolders(), [])
        try fixture.storage.removeFiles(at: [source, fixture.root.appendingPathComponent("../outside")])
        XCTAssertEqual(try Data(contentsOf: source), Data("retain".utf8))
        XCTAssertThrowsError(try fixture.storage.saveFileToGroup(url: URL(string: "https://example.invalid/file")!))
    }

    func testImageNamesCannotEscapeAndEqualNamesDoNotOverwrite() throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let image = UIGraphicsImageRenderer(size: CGSize(width: 8, height: 4)).image { context in
            UIColor.red.setFill()
            context.fill(CGRect(x: 0, y: 0, width: 8, height: 4))
        }
        for name in ["../escape", "a/b", "..", ".", ""] {
            XCTAssertThrowsError(try fixture.storage.saveImageToGroup(image: image, name: name))
        }
        let a = try fixture.storage.saveImageToGroup(image: image, name: "PHOTO")
        let b = try fixture.storage.saveImageToGroup(image: image, name: "PHOTO")
        XCTAssertNotEqual(a, b)
        XCTAssertEqual(a.lastPathComponent, "PHOTO.jpg")
        XCTAssertEqual(try Data(contentsOf: a), try Data(contentsOf: b))
        XCTAssertNotNil(UIImage(contentsOfFile: a.path))
    }

    func testRealConcurrentFileProvidersPreserveOrderAndDuplicateNames() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let sources = try (0..<16).map { try fixture.source(Data("source-\($0)".utf8), name: "same.txt") }
        let providers = sources.map { NSItemProvider(item: $0 as NSURL, typeIdentifier: UTType.fileURL.identifier) }
        let result = try await fixture.importer.importData(items: SafeSendable(value: providers))
        XCTAssertEqual(result.count, sources.count)
        var urls: [URL] = []
        for (index, item) in result.enumerated() {
            guard case .file(let url) = item else { return XCTFail("File provider changed kind") }
            urls.append(url)
            XCTAssertEqual(try Data(contentsOf: url), try Data(contentsOf: sources[index]))
        }
        XCTAssertEqual(Set(urls).count, sources.count)
    }

    func testUnsupportedProviderFailsWholeImportAndRemovesOnlyNewFiles() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let oldSource = try fixture.source(Data("previous".utf8), name: "previous.txt")
        let previous = try fixture.storage.saveFileToGroup(url: oldSource)
        let source = try fixture.source(Data("new".utf8), name: "new.txt")
        let providers = [
            NSItemProvider(item: source as NSURL, typeIdentifier: UTType.fileURL.identifier),
            NSItemProvider()
        ]
        do {
            _ = try await fixture.importer.importData(items: SafeSendable(value: providers))
            XCTFail("A partial import must not be returned as success")
        } catch {
            XCTAssertTrue(error is ShareExtensionError)
        }
        XCTAssertEqual(try Data(contentsOf: previous), Data("previous".utf8))
        XCTAssertEqual(try fixture.allocatedFolders(), [previous.deletingLastPathComponent()])
    }

    func testAllExtensionItemsAndSuggestedConversationPersistInOriginalSchema() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let first = NSExtensionItem()
        first.attributedTitle = NSAttributedString(string: "כותרת מקורית")
        let firstText = "שָׁלוֹם e\u{0301} 👩🏽‍💻"
        first.attachments = [NSItemProvider(item: firstText as NSString, typeIdentifier: UTType.plainText.identifier)]
        let second = NSExtensionItem()
        let source = try fixture.source(Data([0, 2, 254]), name: "מקור.bin")
        let link = URL(string: "https://example.org/%D7%90")!
        second.attachments = [
            NSItemProvider(item: source as NSURL, typeIdentifier: UTType.fileURL.identifier),
            NSItemProvider(item: link as NSURL, typeIdentifier: UTType.url.identifier)
        ]
        let third = NSExtensionItem()
        third.attributedContentText = NSAttributedString(string: "תוכן נוסף")
        let content = try await fixture.manager.importAndSaveItems(
            items: SafeSendable(value: [first, second, third]), suggestedConversationId: "canonical-space"
        )
        XCTAssertEqual(content.title, "כותרת מקורית")
        XCTAssertEqual(content.items.count, 4)
        guard case .text(let text) = content.items[0],
              case .text(let extra) = content.items[1],
              case .file(let file) = content.items[2],
              case .url(let url) = content.items[3] else { return XCTFail("Original text-first stable order lost") }
        XCTAssertEqual(Data(text.utf8), Data(firstText.utf8))
        XCTAssertEqual(extra, "תוכן נוסף")
        XCTAssertEqual(try Data(contentsOf: file), Data([0, 2, 254]))
        XCTAssertEqual(url, link)
        XCTAssertEqual(content.debugInfo.items.count, 3)
        let stored = try await fixture.manager.getSharedContent()
        XCTAssertEqual(try encoded(stored), try encoded(content))
        XCTAssertEqual(stored.suggestedConversationId, "canonical-space")
    }

    func testAnEmptyFirstExtensionItemDoesNotDiscardLaterItems() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let later = NSExtensionItem()
        later.attachments = [NSItemProvider(item: "later" as NSString, typeIdentifier: UTType.plainText.identifier)]
        let result = try await fixture.manager.importAndSaveItems(
            items: SafeSendable(value: [NSExtensionItem(), later]), suggestedConversationId: nil
        )
        XCTAssertEqual(result.items.count, 1)
        guard case .text(let text) = result.items[0] else { return XCTFail("Later item missing") }
        XCTAssertEqual(text, "later")
    }

    func testLaterItemFailurePreservesPreviousHandoffAndCleansOnlyCurrentStaging() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let previous = try await fixture.seedPrevious()
        let newSource = try fixture.source(Data("new".utf8), name: "same.bin")
        let valid = NSExtensionItem()
        valid.attachments = [NSItemProvider(item: newSource as NSURL, typeIdentifier: UTType.fileURL.identifier)]
        let invalid = NSExtensionItem()
        invalid.attachments = [NSItemProvider()]
        do {
            _ = try await fixture.manager.importAndSaveItems(
                items: SafeSendable(value: [valid, invalid]), suggestedConversationId: "must-not-publish"
            )
            XCTFail("Expected original provider failure")
        } catch { XCTAssertTrue(error is ShareExtensionError) }
        let stored = try await fixture.manager.getSharedContent()
        XCTAssertEqual(try encoded(stored), try encoded(previous))
        guard case .file(let oldFile) = previous.items[0] else { return XCTFail("Missing original fixture") }
        XCTAssertEqual(try Data(contentsOf: oldFile), Data("previous".utf8))
        XCTAssertEqual(try fixture.allocatedFolders(), [oldFile.deletingLastPathComponent()])
    }

    func testCancellationWhileOriginalProviderLoadsCannotPublishOrClearPrevious() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let previous = try await fixture.seedPrevious()
        let started = expectation(description: "Original provider began loading")
        let gate = ProviderGate()
        let provider = NSItemProvider()
        provider.registerObject(ofClass: NSString.self, visibility: .all) { completion in
            gate.set { completion(NSString(string: "cancelled"), nil) }
            started.fulfill()
            return Progress(totalUnitCount: 1)
        }
        let item = NSExtensionItem()
        item.attachments = [provider]
        let task = Task {
            try await fixture.manager.importAndSaveItems(
                items: SafeSendable(value: [item]), suggestedConversationId: nil
            )
        }
        await fulfillment(of: [started], timeout: 5)
        task.cancel()
        gate.release()
        do {
            _ = try await task.value
            XCTFail("Cancelled import published")
        } catch { XCTAssertTrue(error is CancellationError) }
        let stored = try await fixture.manager.getSharedContent()
        XCTAssertEqual(try encoded(stored), try encoded(previous))
        guard case .file(let file) = previous.items[0] else { return XCTFail("Missing fixture") }
        XCTAssertEqual(try Data(contentsOf: file), Data("previous".utf8))
        XCTAssertEqual(try fixture.allocatedFolders(), [file.deletingLastPathComponent()])
    }

    func testReentrantImportAndClearRefuseWhileOriginalProviderIsPending() async throws {
        let fixture = try Fixture()
        defer { fixture.remove() }
        let previous = try await fixture.seedPrevious()
        let started = expectation(description: "Original provider began loading")
        let gate = ProviderGate()
        let provider = NSItemProvider()
        provider.registerObject(ofClass: NSString.self, visibility: .all) { completion in
            gate.set { completion(NSString(string: "accepted"), nil) }
            started.fulfill()
            return Progress(totalUnitCount: 1)
        }
        let item = NSExtensionItem()
        item.attachments = [provider]
        let task = Task {
            try await fixture.manager.importAndSaveItem(item: SafeSendable(value: item))
        }
        await fulfillment(of: [started], timeout: 5)
        do {
            try await fixture.manager.clearSharedContent()
            XCTFail("Cleared a live import")
        } catch { XCTAssertTrue(error is SharedContentManagerError) }
        do {
            _ = try await fixture.manager.importAndSaveItem(item: SafeSendable(value: item))
            XCTFail("Started a competing import")
        } catch { XCTAssertTrue(error is SharedContentManagerError) }
        let before = try await fixture.manager.getSharedContent()
        XCTAssertEqual(try encoded(before), try encoded(previous))
        gate.release()
        let result = try await task.value
        XCTAssertEqual(result.items.count, 1)
        guard case .text(let text) = result.items[0] else { return XCTFail("Provider text missing") }
        XCTAssertEqual(text, "accepted")
        guard case .file(let oldFile) = previous.items[0] else { return XCTFail("Missing fixture") }
        XCTAssertFalse(FileManager.default.fileExists(atPath: oldFile.path))
    }

    func testSharedDIPreservesOneOriginalActorPerProcess() {
        let first = SharingDI.shared.sharedContentManager()
        let second = SharingDI.shared.sharedContentManager()
        XCTAssertTrue(first === second)
    }

    private func encoded(_ content: SharedContent) throws -> Data {
        let encoder = JSONEncoder()
        encoder.outputFormatting = [.sortedKeys]
        return try encoder.encode(content)
    }

    private final class ProviderGate: @unchecked Sendable {
        private let lock = NSLock()
        private var action: (@Sendable () -> Void)?
        private var released = false

        func set(_ action: @escaping @Sendable () -> Void) {
            lock.lock()
            if released {
                lock.unlock()
                action()
            } else {
                self.action = action
                lock.unlock()
            }
        }

        func release() {
            lock.lock()
            released = true
            let action = self.action
            self.action = nil
            lock.unlock()
            action?()
        }
    }

    private struct Fixture {
        let root: URL
        let group: URL
        let cache: URL
        let suite: String
        let storage: SharedFileStorage
        let importer: SharedContentImporter
        let manager: SharedContentManager

        init() throws {
            let id = UUID().uuidString
            root = FileManager.default.temporaryDirectory.appendingPathComponent("OriginalShareTests-\(id)")
            group = root.appendingPathComponent("AppGroup")
            cache = group.appendingPathComponent("Library/Caches/SharedContent")
            suite = "OriginalShareTests.\(id)"
            try FileManager.default.createDirectory(at: group, withIntermediateDirectories: true)
            storage = SharedFileStorage(groupContainerURL: group)
            importer = SharedContentImporter(sharedFileStorage: storage)
            manager = SharedContentManager(
                sharedFileStorage: storage, sharedContentImporter: importer, suiteName: suite
            )
        }

        func source(_ bytes: Data, name: String) throws -> URL {
            let folder = root.appendingPathComponent("Input").appendingPathComponent(UUID().uuidString)
            try FileManager.default.createDirectory(at: folder, withIntermediateDirectories: true)
            let url = folder.appendingPathComponent(name)
            try bytes.write(to: url)
            return url
        }

        func allocatedFolders() throws -> [URL] {
            guard FileManager.default.fileExists(atPath: cache.path) else { return [] }
            return try FileManager.default.contentsOfDirectory(at: cache, includingPropertiesForKeys: nil)
                .sorted { $0.path < $1.path }
        }

        func seedPrevious() async throws -> SharedContent {
            let original = try source(Data("previous".utf8), name: "previous.bin")
            let copy = try storage.saveFileToGroup(url: original)
            let content = SharedContent(title: "Previous", items: [.file(copy)],
                debugInfo: SharedContentDebugInfo(items: []), suggestedConversationId: "previous-space")
            try await manager.saveSharedContent(content: content)
            return content
        }

        func remove() {
            UserDefaults(suiteName: suite)?.removePersistentDomain(forName: suite)
            try? FileManager.default.removeItem(at: root)
        }
    }
}
